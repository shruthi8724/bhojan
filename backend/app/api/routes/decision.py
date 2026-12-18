from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import InventoryTransaction, PantryInventory
from app.models.planning import GroceryList, GroceryListItem, MealPlan
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.decision import DecisionRequest, DecisionResponse, SelectMealRequest
from app.services.decision_engine import (
    _build_pantry_lookup,
    _estimate_ingredient_cost_inr,
    _find_pantry_match,
    run_kitchen_decision_engine,
)
from app.services.units import convert_quantity

router = APIRouter(prefix="/decision", tags=["Kitchen Decision Engine"])


@router.post("/recommend", response_model=DecisionResponse)
def recommend_meals(
    payload: DecisionRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> DecisionResponse:
    return run_kitchen_decision_engine(db, household, payload)


@router.post("/select-meal")
def select_meal(
    payload: SelectMealRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> dict:
    recipe = db.scalar(
        select(Recipe)
        .options(joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient))
        .where(
            Recipe.id == payload.recipe_id,
            or_(Recipe.household_id.is_(None), Recipe.household_id == household.id),
        )
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")

    scale = payload.servings / max(1, recipe.base_servings)
    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    ).all()
    lookup = _build_pantry_lookup(pantry_items)

    missing_items = []
    deducted_items = []
    est_cost = 0.0

    for ri in recipe.ingredients:
        req_qty = float(ri.quantity) * scale
        match = _find_pantry_match(ri.ingredient_name, ri.ingredient_id, pantry_items, lookup)
        est_cost += _estimate_ingredient_cost_inr(req_qty, ri.unit, ri.ingredient_name, ri.ingredient)

        avail = 0.0
        if match is not None:
            avail, _ = convert_quantity(float(match.quantity), match.unit, ri.unit, ri.ingredient_name)
            if payload.deduct_pantry and avail > 0:
                deduct_in_pantry_unit, _ = convert_quantity(
                    min(req_qty, avail), ri.unit, match.unit, ri.ingredient_name
                )
                used = min(float(match.quantity), round(deduct_in_pantry_unit, 3))
                match.quantity = round(max(0.0, float(match.quantity) - used), 3)
                match.last_used_at = datetime.now(timezone.utc)
                db.add(
                    InventoryTransaction(
                        household_id=household.id,
                        pantry_item_id=match.id,
                        ingredient_id=match.ingredient_id,
                        item_name=match.item_name,
                        transaction_type="consume",
                        quantity_delta=-used,
                        unit=match.unit,
                        estimated_value_inr=0.0,
                        reason=f"Cooked {recipe.name}",
                    )
                )
                deducted_items.append(match.item_name)

        missing = max(0.0, req_qty - avail)
        if missing > 0:
            missing_items.append(
                {
                    "ri": ri,
                    "req_qty": round(req_qty, 2),
                    "avail_qty": round(avail, 2),
                    "missing_qty": round(missing, 2),
                    "est_cost": _estimate_ingredient_cost_inr(
                        missing, ri.unit, ri.ingredient_name, ri.ingredient
                    ),
                }
            )

    meal_plan = MealPlan(
        household_id=household.id,
        recipe_id=recipe.id,
        meal_name=recipe.name,
        planned_date=payload.planned_date or date.today(),
        meal_type=payload.meal_type,
        servings=payload.servings,
        estimated_cost_inr=round(est_cost, 2),
        status="cooked" if payload.deduct_pantry else "planned",
        decision_reason=payload.decision_reason
        or f"Selected via BHOJAN Kitchen Decision Engine for {payload.servings} servings.",
    )
    db.add(meal_plan)
    db.flush()

    created_grocery_list_id = None
    if payload.add_missing_to_grocery_list and missing_items:
        glist = GroceryList(
            household_id=household.id,
            title=f"Missing for {recipe.name}",
            budget_inr=float(household.daily_budget_inr),
            status="active",
        )
        db.add(glist)
        db.flush()
        created_grocery_list_id = glist.id
        for m in missing_items:
            ri = m["ri"]
            db.add(
                GroceryListItem(
                    grocery_list_id=glist.id,
                    ingredient_id=ri.ingredient_id,
                    item_name=ri.ingredient_name,
                    category=ri.ingredient.category if ri.ingredient else "pantry",
                    required_quantity=m["req_qty"],
                    pantry_available_quantity=m["avail_qty"],
                    missing_quantity=m["missing_qty"],
                    unit=ri.unit,
                    estimated_cost_inr=m["est_cost"],
                    priority="essential" if not ri.is_optional else "recommended",
                )
            )

    db.commit()
    return {
        "meal_plan_id": meal_plan.id,
        "status": meal_plan.status,
        "deducted_pantry_items": deducted_items,
        "created_grocery_list_id": created_grocery_list_id,
        "missing_items_count": len(missing_items),
    }
