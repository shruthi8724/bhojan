from datetime import date, datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import Ingredient, InventoryTransaction, PantryInventory
from app.models.planning import FoodWasteRecord
from app.schemas.pantry import (
    InventoryTransactionOut,
    PantryActionRequest,
    PantryItemCreate,
    PantryItemOut,
    PantryItemUpdate,
)
from app.services.kitchen_twin import compute_expiry_status
from app.services.units import canonicalize_name, convert_quantity

router = APIRouter(prefix="/pantry", tags=["Smart Pantry"])


def _estimate_freshness(
    purchase_date: Optional[date],
    actual_expiry_date: Optional[date],
    shelf_life_days: int = 14,
) -> tuple[int, str]:
    today = date.today()
    if actual_expiry_date is not None:
        days_left = (actual_expiry_date - today).days
        if days_left < 0:
            return 5, "estimated_past_actual_expiry_date"
        if days_left <= 1:
            return 25, "estimated_near_actual_expiry_date"
        if days_left <= 3:
            return 55, "estimated_from_actual_expiry_date"
        if days_left <= 7:
            return 80, "estimated_from_actual_expiry_date"
        return 95, "estimated_from_actual_expiry_date"

    if purchase_date is not None:
        age = max(0, (today - purchase_date).days)
        ratio = max(0.0, 1.0 - (age / max(1, shelf_life_days)))
        return max(10, min(100, int(round(ratio * 100)))), "estimated_from_purchase_date_and_category"

    return 85, "default_unverified_estimate"


def _to_pantry_out(item: PantryInventory) -> PantryItemOut:
    days_left, alert_level = compute_expiry_status(item.actual_expiry_date)
    is_low = float(item.quantity) <= float(item.min_stock_threshold)
    base = PantryItemOut.model_validate(item)
    base.is_low_stock = is_low
    base.days_until_actual_expiry = days_left
    base.expiry_alert_level = alert_level
    return base


def _estimate_value(item: PantryInventory, qty: float) -> float:
    if item.purchase_price_inr and float(item.quantity) > 0:
        unit_price = float(item.purchase_price_inr) / float(item.quantity)
        return round(qty * unit_price, 2)
    if item.ingredient is not None:
        converted, _ = convert_quantity(qty, item.unit, item.ingredient.default_unit, item.item_name)
        return round(converted * float(item.ingredient.avg_cost_per_base_unit_inr), 2)
    return round(qty * 0.08, 2)


@router.get("", response_model=List[PantryItemOut])
def list_pantry_items(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    alert_only: bool = Query(default=False),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[PantryItemOut]:
    stmt = (
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    )
    if category and category.lower() != "all":
        stmt = stmt.where(PantryInventory.category == category.lower())
    rows = db.scalars(stmt.order_by(PantryInventory.actual_expiry_date.asc().nullslast(), PantryInventory.item_name.asc())).all()

    out = [_to_pantry_out(r) for r in rows]
    if q and q.strip():
        ql = q.strip().lower()
        out = [x for x in out if ql in x.item_name.lower() or ql in x.category.lower()]
    if alert_only:
        out = [
            x
            for x in out
            if x.is_low_stock or x.expiry_alert_level in ("expired", "critical", "warning")
        ]
    return out


@router.post("", response_model=PantryItemOut, status_code=status.HTTP_201_CREATED)
def add_pantry_item(
    payload: PantryItemCreate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> PantryItemOut:
    ing: Optional[Ingredient] = None
    if payload.ingredient_id is not None:
        ing = db.scalar(select(Ingredient).where(Ingredient.id == payload.ingredient_id))
    else:
        ckey = canonicalize_name(payload.item_name)
        ing = db.scalar(select(Ingredient).where(Ingredient.canonical_key == ckey))

    shelf_days = ing.typical_shelf_life_days if ing else 14
    est_score, basis = _estimate_freshness(
        payload.purchase_date, payload.actual_expiry_date, shelf_days
    )
    freshness_score = (
        payload.estimated_freshness_score if payload.estimated_freshness_score is not None else est_score
    )
    if payload.estimated_freshness_score is not None:
        basis = "user_estimated_freshness"

    item = PantryInventory(
        household_id=household.id,
        ingredient_id=ing.id if ing else None,
        item_name=payload.item_name.strip(),
        category=(payload.category or (ing.category if ing else "pantry")).lower(),
        quantity=payload.quantity,
        unit=payload.unit,
        min_stock_threshold=payload.min_stock_threshold,
        purchase_date=payload.purchase_date or date.today(),
        actual_expiry_date=payload.actual_expiry_date,
        estimated_freshness_score=freshness_score,
        freshness_basis=basis,
        storage_location=payload.storage_location,
        purchase_price_inr=payload.purchase_price_inr,
        notes=payload.notes,
    )
    db.add(item)
    db.flush()

    db.add(
        InventoryTransaction(
            household_id=household.id,
            pantry_item_id=item.id,
            ingredient_id=item.ingredient_id,
            item_name=item.item_name,
            transaction_type="add",
            quantity_delta=payload.quantity,
            unit=payload.unit,
            estimated_value_inr=payload.purchase_price_inr or 0.0,
            reason="Added to Smart Pantry",
        )
    )
    db.commit()
    loaded = db.scalar(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.id == item.id)
    )
    return _to_pantry_out(loaded)


@router.patch("/{item_id}", response_model=PantryItemOut)
def update_pantry_item(
    item_id: int,
    payload: PantryItemUpdate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> PantryItemOut:
    item = db.scalar(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.id == item_id, PantryInventory.household_id == household.id)
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pantry item not found.")

    old_qty = float(item.quantity)
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(item, k, v)

    if "estimated_freshness_score" not in updates and (
        "actual_expiry_date" in updates or "purchase_date" in updates
    ):
        shelf_days = item.ingredient.typical_shelf_life_days if item.ingredient else 14
        item.estimated_freshness_score, item.freshness_basis = _estimate_freshness(
            item.purchase_date, item.actual_expiry_date, shelf_days
        )

    new_qty = float(item.quantity)
    if abs(new_qty - old_qty) > 1e-6:
        db.add(
            InventoryTransaction(
                household_id=household.id,
                pantry_item_id=item.id,
                ingredient_id=item.ingredient_id,
                item_name=item.item_name,
                transaction_type="adjust",
                quantity_delta=round(new_qty - old_qty, 3),
                unit=item.unit,
                estimated_value_inr=0.0,
                reason="Manual inventory edit",
            )
        )

    db.commit()
    db.refresh(item)
    return _to_pantry_out(item)


@router.post("/{item_id}/consume", response_model=PantryItemOut)
def consume_pantry_item(
    item_id: int,
    payload: PantryActionRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> PantryItemOut:
    item = db.scalar(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.id == item_id, PantryInventory.household_id == household.id)
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pantry item not found.")

    current_qty = float(item.quantity)
    used_qty = min(current_qty, float(payload.quantity))
    item.quantity = round(max(0.0, current_qty - used_qty), 3)
    item.last_used_at = datetime.now(timezone.utc)

    db.add(
        InventoryTransaction(
            household_id=household.id,
            pantry_item_id=item.id,
            ingredient_id=item.ingredient_id,
            item_name=item.item_name,
            transaction_type="consume",
            quantity_delta=-used_qty,
            unit=item.unit,
            estimated_value_inr=_estimate_value(item, used_qty),
            reason=payload.reason or "Used in cooking",
        )
    )
    db.commit()
    db.refresh(item)
    return _to_pantry_out(item)


@router.post("/{item_id}/discard", response_model=PantryItemOut)
def discard_pantry_item(
    item_id: int,
    payload: PantryActionRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> PantryItemOut:
    item = db.scalar(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.id == item_id, PantryInventory.household_id == household.id)
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pantry item not found.")

    current_qty = float(item.quantity)
    discarded_qty = min(current_qty, float(payload.quantity))
    est_loss = _estimate_value(item, discarded_qty)
    item.quantity = round(max(0.0, current_qty - discarded_qty), 3)

    days_left, _ = compute_expiry_status(item.actual_expiry_date)
    was_past_expiry = days_left is not None and days_left < 0

    db.add(
        FoodWasteRecord(
            household_id=household.id,
            pantry_item_id=item.id,
            ingredient_id=item.ingredient_id,
            item_name=item.item_name,
            quantity_wasted=discarded_qty,
            unit=item.unit,
            reason=payload.waste_reason,
            estimated_loss_inr=est_loss,
            was_past_actual_expiry=was_past_expiry,
            notes=payload.reason,
        )
    )
    db.add(
        InventoryTransaction(
            household_id=household.id,
            pantry_item_id=item.id,
            ingredient_id=item.ingredient_id,
            item_name=item.item_name,
            transaction_type="discard",
            quantity_delta=-discarded_qty,
            unit=item.unit,
            estimated_value_inr=est_loss,
            reason=payload.reason or f"Discarded ({payload.waste_reason})",
        )
    )
    db.commit()
    db.refresh(item)
    return _to_pantry_out(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pantry_item(
    item_id: int,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> None:
    item = db.scalar(
        select(PantryInventory).where(
            PantryInventory.id == item_id, PantryInventory.household_id == household.id
        )
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pantry item not found.")
    db.delete(item)
    db.commit()


@router.get("/alerts/summary")
def get_pantry_alerts(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> dict:
    items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    ).all()
    out = [_to_pantry_out(i) for i in items]
    return {
        "low_stock": [x for x in out if x.is_low_stock],
        "expiring_critical": [x for x in out if x.expiry_alert_level in ("expired", "critical")],
        "expiring_warning": [x for x in out if x.expiry_alert_level == "warning"],
        "safety_disclaimer": "Actual expiry dates take precedence over estimated freshness scores. Always inspect ingredients before cooking.",
    }


@router.get("/history/transactions", response_model=List[InventoryTransactionOut])
def get_inventory_history(
    limit: int = Query(default=50, ge=1, le=200),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[InventoryTransactionOut]:
    rows = db.scalars(
        select(InventoryTransaction)
        .where(InventoryTransaction.household_id == household.id)
        .order_by(InventoryTransaction.created_at.desc())
        .limit(limit)
    ).all()
    return [InventoryTransactionOut.model_validate(r) for r in rows]
