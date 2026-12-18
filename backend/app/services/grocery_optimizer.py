from datetime import date
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household
from app.models.pantry import Ingredient, PantryInventory
from app.models.planning import GroceryList, GroceryListItem, MealPlan
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.planning import GroceryListGenerateRequest
from app.services.units import canonicalize_name, convert_quantity


def generate_smart_grocery_list(
    db: Session,
    household: Household,
    req: GroceryListGenerateRequest,
) -> GroceryList:
    """
    Generate a deduplicated, pantry-aware smart grocery list with INR cost estimates
    and essential/recommended prioritization.
    """
    budget = req.budget_inr if req.budget_inr is not None else float(household.daily_budget_inr) * 5.0
    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    ).all()

    pantry_by_key: Dict[str, PantryInventory] = {}
    for p in pantry_items:
        pantry_by_key[canonicalize_name(p.item_name)] = p

    # Collect required ingredients keyed by canonical name to prevent duplicate purchases
    aggregated: Dict[str, Dict] = {}

    def add_need(
        name: str,
        qty: float,
        unit: str,
        category: str,
        ingredient: Ingredient | None,
        priority: str,
    ) -> None:
        key = canonicalize_name(name)
        if not key:
            return
        if key not in aggregated:
            aggregated[key] = {
                "item_name": name,
                "ingredient": ingredient,
                "category": category,
                "required_quantity": float(qty),
                "unit": unit,
                "priority": priority,
            }
        else:
            existing = aggregated[key]
            converted, _ = convert_quantity(qty, unit, existing["unit"], name)
            existing["required_quantity"] += converted
            if priority == "essential":
                existing["priority"] = "essential"

    # 1. From explicitly selected recipes
    if req.recipe_ids:
        recipes = db.scalars(
            select(Recipe)
            .options(joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient))
            .where(Recipe.id.in_(req.recipe_ids))
        ).unique().all()
        for r in recipes:
            servings = req.servings_override or household.default_servings or r.base_servings
            scale = servings / max(1, r.base_servings)
            for ri in r.ingredients:
                add_need(
                    name=ri.ingredient_name,
                    qty=float(ri.quantity) * scale,
                    unit=ri.unit,
                    category=ri.ingredient.category if ri.ingredient else "pantry",
                    ingredient=ri.ingredient,
                    priority="recommended" if ri.is_optional else "essential",
                )

    # 2. From upcoming planned meals
    if req.include_upcoming_meal_plans:
        today = date.today()
        plans = db.scalars(
            select(MealPlan)
            .options(
                joinedload(MealPlan.recipe)
                .joinedload(Recipe.ingredients)
                .joinedload(RecipeIngredient.ingredient)
            )
            .where(
                MealPlan.household_id == household.id,
                MealPlan.planned_date >= today,
                MealPlan.status == "planned",
            )
        ).unique().all()
        for mp in plans:
            if mp.recipe is None:
                continue
            scale = mp.servings / max(1, mp.recipe.base_servings)
            for ri in mp.recipe.ingredients:
                add_need(
                    name=ri.ingredient_name,
                    qty=float(ri.quantity) * scale,
                    unit=ri.unit,
                    category=ri.ingredient.category if ri.ingredient else "pantry",
                    ingredient=ri.ingredient,
                    priority="essential" if not ri.is_optional else "recommended",
                )

    # 3. From low-stock pantry items
    if req.include_low_stock_pantry:
        for p in pantry_items:
            if float(p.quantity) <= float(p.min_stock_threshold):
                restock_target = max(float(p.min_stock_threshold) * 2.0, float(p.min_stock_threshold) + 100.0)
                add_need(
                    name=p.item_name,
                    qty=restock_target,
                    unit=p.unit,
                    category=p.category,
                    ingredient=p.ingredient,
                    priority="essential",
                )

    grocery_list = GroceryList(
        household_id=household.id,
        title=req.title,
        budget_inr=round(budget, 2),
        status="active",
        notes="Generated against current Smart Pantry inventory. Prices are estimated INR reference averages.",
    )
    db.add(grocery_list)
    db.flush()

    catalog_ingredients = db.scalars(select(Ingredient)).all()
    catalog_by_key = {canonicalize_name(ing.name): ing for ing in catalog_ingredients}

    for key, need in aggregated.items():
        pantry_item = pantry_by_key.get(key)
        if pantry_item is None:
            for pk, pv in pantry_by_key.items():
                if key in pk or pk in key:
                    pantry_item = pv
                    break

        avail_qty = 0.0
        if pantry_item is not None and float(pantry_item.quantity) > 0:
            avail_qty, _ = convert_quantity(
                float(pantry_item.quantity),
                pantry_item.unit,
                need["unit"],
                need["item_name"],
            )

        req_qty = round(need["required_quantity"], 2)
        missing_qty = round(max(0.0, req_qty - avail_qty), 2)
        if missing_qty <= 0:
            continue

        ing_obj = need["ingredient"] or catalog_by_key.get(key)
        if ing_obj is not None:
            qty_in_base, _ = convert_quantity(
                missing_qty, need["unit"], ing_obj.default_unit, need["item_name"]
            )
            est_cost = round(qty_in_base * float(ing_obj.avg_cost_per_base_unit_inr), 2)
        else:
            grams, _ = convert_quantity(missing_qty, need["unit"], "g", need["item_name"])
            est_cost = round(max(5.0, grams * 0.12), 2)

        db.add(
            GroceryListItem(
                grocery_list_id=grocery_list.id,
                ingredient_id=ing_obj.id if ing_obj else None,
                item_name=need["item_name"],
                category=need["category"],
                required_quantity=req_qty,
                pantry_available_quantity=round(avail_qty, 2),
                missing_quantity=missing_qty,
                unit=need["unit"],
                estimated_cost_inr=est_cost,
                priority=need["priority"],
            )
        )

    db.commit()
    db.refresh(grocery_list)
    return grocery_list
