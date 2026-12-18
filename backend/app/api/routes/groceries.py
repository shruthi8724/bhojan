from datetime import date, datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import Ingredient, InventoryTransaction, PantryInventory
from app.models.planning import GroceryList, GroceryListItem, GroceryPurchase
from app.schemas.planning import (
    GroceryItemAdd,
    GroceryItemPurchaseRequest,
    GroceryListGenerateRequest,
    GroceryListItemOut,
    GroceryListOut,
    GroceryPurchaseOut,
)
from app.services.grocery_optimizer import generate_smart_grocery_list
from app.services.units import canonicalize_name, convert_quantity

router = APIRouter(prefix="/groceries", tags=["Smart Grocery Optimizer"])


def _to_list_out(glist: GroceryList) -> GroceryListOut:
    out = GroceryListOut.model_validate(glist)
    total = round(sum(float(i.estimated_cost_inr) for i in glist.items), 2)
    out.total_estimated_cost_inr = total
    out.within_budget = total <= float(glist.budget_inr)
    return out


@router.get("/lists", response_model=List[GroceryListOut])
def get_grocery_lists(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[GroceryListOut]:
    rows = db.scalars(
        select(GroceryList)
        .options(joinedload(GroceryList.items))
        .where(GroceryList.household_id == household.id)
        .order_by(GroceryList.created_at.desc())
    ).unique().all()
    return [_to_list_out(r) for r in rows]


@router.post("/lists/generate", response_model=GroceryListOut, status_code=status.HTTP_201_CREATED)
def generate_list(
    payload: GroceryListGenerateRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> GroceryListOut:
    glist = generate_smart_grocery_list(db, household, payload)
    loaded = db.scalar(
        select(GroceryList).options(joinedload(GroceryList.items)).where(GroceryList.id == glist.id)
    )
    return _to_list_out(loaded)


@router.post("/lists/{list_id}/items", response_model=GroceryListItemOut, status_code=status.HTTP_201_CREATED)
def add_item_to_list(
    list_id: int,
    payload: GroceryItemAdd,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> GroceryListItemOut:
    glist = db.scalar(
        select(GroceryList)
        .options(joinedload(GroceryList.items))
        .where(GroceryList.id == list_id, GroceryList.household_id == household.id)
    )
    if not glist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery list not found.")

    key = canonicalize_name(payload.item_name)
    # Prevent duplicate purchases by merging into existing unpurchased item if present
    existing = next(
        (i for i in glist.items if not i.is_purchased and canonicalize_name(i.item_name) == key),
        None,
    )
    if existing:
        added_qty, _ = convert_quantity(payload.required_quantity, payload.unit, existing.unit, payload.item_name)
        existing.required_quantity = round(float(existing.required_quantity) + added_qty, 2)
        existing.missing_quantity = round(
            max(0.0, float(existing.required_quantity) - float(existing.pantry_available_quantity)), 2
        )
        db.commit()
        db.refresh(existing)
        return GroceryListItemOut.model_validate(existing)

    pantry_item = db.scalar(
        select(PantryInventory).where(
            PantryInventory.household_id == household.id,
            PantryInventory.item_name.ilike(f"%{payload.item_name}%"),
        )
    )
    avail = 0.0
    if pantry_item:
        avail, _ = convert_quantity(float(pantry_item.quantity), pantry_item.unit, payload.unit, payload.item_name)

    missing = round(max(0.0, payload.required_quantity - avail), 2)
    ing = db.scalar(select(Ingredient).where(Ingredient.canonical_key == key))
    est_cost = payload.estimated_cost_inr
    if est_cost is None:
        if ing:
            base_qty, _ = convert_quantity(missing, payload.unit, ing.default_unit, payload.item_name)
            est_cost = round(base_qty * float(ing.avg_cost_per_base_unit_inr), 2)
        else:
            est_cost = round(max(5.0, missing * 0.1), 2)

    item = GroceryListItem(
        grocery_list_id=glist.id,
        ingredient_id=ing.id if ing else None,
        item_name=payload.item_name.strip(),
        category=payload.category,
        required_quantity=payload.required_quantity,
        pantry_available_quantity=round(avail, 2),
        missing_quantity=missing,
        unit=payload.unit,
        estimated_cost_inr=est_cost,
        priority=payload.priority,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return GroceryListItemOut.model_validate(item)


@router.post("/items/{item_id}/purchase", response_model=GroceryListItemOut)
def mark_item_purchased(
    item_id: int,
    payload: GroceryItemPurchaseRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> GroceryListItemOut:
    item = db.scalar(
        select(GroceryListItem)
        .join(GroceryList, GroceryListItem.grocery_list_id == GroceryList.id)
        .where(GroceryListItem.id == item_id, GroceryList.household_id == household.id)
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grocery item not found.")

    cost = payload.actual_cost_inr if payload.actual_cost_inr is not None else float(item.estimated_cost_inr)
    item.is_purchased = True
    item.actual_cost_inr = cost
    item.purchased_at = datetime.now(timezone.utc)

    qty_bought = float(item.missing_quantity) if float(item.missing_quantity) > 0 else float(item.required_quantity)
    db.add(
        GroceryPurchase(
            household_id=household.id,
            ingredient_id=item.ingredient_id,
            item_name=item.item_name,
            category=item.category,
            quantity=qty_bought,
            unit=item.unit,
            cost_inr=cost,
            store_name=payload.store_name,
        )
    )

    if payload.add_to_pantry:
        pantry_match = db.scalar(
            select(PantryInventory).where(
                PantryInventory.household_id == household.id,
                PantryInventory.item_name.ilike(item.item_name),
            )
        )
        if pantry_match:
            add_qty, _ = convert_quantity(qty_bought, item.unit, pantry_match.unit, item.item_name)
            pantry_match.quantity = round(float(pantry_match.quantity) + add_qty, 3)
            pantry_match.purchase_date = date.today()
            pantry_match.purchase_price_inr = cost
        else:
            ing = (
                db.scalar(select(Ingredient).where(Ingredient.id == item.ingredient_id))
                if item.ingredient_id
                else None
            )
            shelf_days = ing.typical_shelf_life_days if ing else 14
            pantry_match = PantryInventory(
                household_id=household.id,
                ingredient_id=item.ingredient_id,
                item_name=item.item_name,
                category=item.category,
                quantity=qty_bought,
                unit=item.unit,
                purchase_date=date.today(),
                actual_expiry_date=date.today() + timedelta(days=shelf_days) if shelf_days <= 30 else None,
                estimated_freshness_score=95,
                freshness_basis="purchased_via_grocery_optimizer",
                purchase_price_inr=cost,
            )
            db.add(pantry_match)
            db.flush()

        db.add(
            InventoryTransaction(
                household_id=household.id,
                pantry_item_id=pantry_match.id,
                ingredient_id=item.ingredient_id,
                item_name=item.item_name,
                transaction_type="purchase",
                quantity_delta=qty_bought,
                unit=item.unit,
                estimated_value_inr=cost,
                reason="Purchased via Smart Grocery Optimizer",
            )
        )

    db.commit()
    db.refresh(item)
    return GroceryListItemOut.model_validate(item)


@router.get("/purchases", response_model=List[GroceryPurchaseOut])
def list_purchases(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[GroceryPurchaseOut]:
    rows = db.scalars(
        select(GroceryPurchase)
        .where(GroceryPurchase.household_id == household.id)
        .order_by(GroceryPurchase.purchased_at.desc())
        .limit(100)
    ).all()
    return [GroceryPurchaseOut.model_validate(r) for r in rows]
