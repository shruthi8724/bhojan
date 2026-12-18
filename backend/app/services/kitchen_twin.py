from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household, HouseholdMember
from app.models.pantry import InventoryTransaction, PantryInventory
from app.models.planning import FoodWasteRecord, GroceryPurchase, MealPlan


def compute_expiry_status(actual_expiry_date: date | None, today: date | None = None) -> tuple[int | None, str]:
    if actual_expiry_date is None:
        return None, "unrecorded"
    ref = today or date.today()
    days = (actual_expiry_date - ref).days
    if days < 0:
        return days, "expired"
    if days <= 2:
        return days, "critical"
    if days <= 5:
        return days, "warning"
    return days, "normal"


def build_kitchen_twin_snapshot(db: Session, household: Household) -> Dict[str, Any]:
    """
    Build the live Household Digital Kitchen Twin from real PostgreSQL records.
    Aggregates inventory, freshness/expiry alerts, member dietary rules & allergens,
    budgets, recent consumption, purchases, and upcoming meal plans.
    """
    today = date.today()
    members = db.scalars(
        select(HouseholdMember)
        .options(
            joinedload(HouseholdMember.allergens),
            joinedload(HouseholdMember.dietary_preferences),
        )
        .where(
            HouseholdMember.household_id == household.id,
            HouseholdMember.is_active.is_(True),
        )
    ).unique().all()

    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
        .order_by(PantryInventory.actual_expiry_date.asc().nullslast())
    ).all()

    all_allergens: List[Dict[str, str]] = []
    all_restrictions: List[Dict[str, str]] = []
    member_diets: List[str] = []
    member_cuisines: List[str] = list(household.preferred_cuisines or [])
    member_nutrition_goals: List[str] = []

    for m in members:
        member_diets.append(m.diet_type.lower())
        for c in m.preferred_cuisines or []:
            if c not in member_cuisines:
                member_cuisines.append(c)
        for g in m.nutrition_goals or []:
            if g not in member_nutrition_goals:
                member_nutrition_goals.append(g)
        for a in m.allergens:
            all_allergens.append(
                {
                    "member": m.name,
                    "allergen": a.allergen_name.lower().strip(),
                    "severity": a.severity,
                }
            )
        for d in m.dietary_preferences:
            all_restrictions.append(
                {
                    "member": m.name,
                    "preference": d.preference_name.lower().strip(),
                    "strictness": d.strictness,
                }
            )

    expiring_soon: List[Dict[str, Any]] = []
    expired_items: List[Dict[str, Any]] = []
    low_stock_items: List[Dict[str, Any]] = []
    pantry_summary: List[Dict[str, Any]] = []
    estimated_pantry_value = 0.0

    for item in pantry_items:
        qty = float(item.quantity)
        days_left, alert_level = compute_expiry_status(item.actual_expiry_date, today)
        is_low = qty <= float(item.min_stock_threshold)

        item_val = float(item.purchase_price_inr) if item.purchase_price_inr is not None else 0.0
        if item_val == 0.0 and item.ingredient is not None:
            item_val = qty * float(item.ingredient.avg_cost_per_base_unit_inr)
        estimated_pantry_value += item_val

        entry = {
            "id": item.id,
            "name": item.item_name,
            "category": item.category,
            "quantity": qty,
            "unit": item.unit,
            "actual_expiry_date": item.actual_expiry_date.isoformat() if item.actual_expiry_date else None,
            "days_until_actual_expiry": days_left,
            "expiry_alert_level": alert_level,
            "estimated_freshness_score": item.estimated_freshness_score,
            "is_low_stock": is_low,
        }
        pantry_summary.append(entry)

        if alert_level == "expired":
            expired_items.append(entry)
        elif alert_level in ("critical", "warning"):
            expiring_soon.append(entry)

        if is_low:
            low_stock_items.append(entry)

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent_txns = db.scalars(
        select(InventoryTransaction)
        .where(
            InventoryTransaction.household_id == household.id,
            InventoryTransaction.created_at >= week_ago,
        )
        .order_by(InventoryTransaction.created_at.desc())
        .limit(20)
    ).all()

    upcoming_plans = db.scalars(
        select(MealPlan)
        .where(
            MealPlan.household_id == household.id,
            MealPlan.planned_date >= today,
            MealPlan.status == "planned",
        )
        .order_by(MealPlan.planned_date.asc())
        .limit(10)
    ).all()

    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_purchases = db.scalars(
        select(GroceryPurchase).where(
            GroceryPurchase.household_id == household.id,
            GroceryPurchase.purchased_at >= month_start,
        )
    ).all()
    month_spend_inr = round(sum(float(p.cost_inr) for p in month_purchases), 2)

    month_waste = db.scalars(
        select(FoodWasteRecord).where(
            FoodWasteRecord.household_id == household.id,
            FoodWasteRecord.recorded_at >= month_start,
        )
    ).all()
    month_waste_inr = round(sum(float(w.estimated_loss_inr) for w in month_waste), 2)

    # Household requires vegetarian if every active member is veg/vegan/eggetarian-free veg
    strict_veg_household = bool(member_diets) and all(
        d in ("vegetarian", "vegan", "jain") for d in member_diets
    )
    strict_vegan_household = bool(member_diets) and all(d == "vegan" for d in member_diets)

    return {
        "household": {
            "id": household.id,
            "name": household.name,
            "region": household.region,
            "daily_budget_inr": float(household.daily_budget_inr),
            "monthly_grocery_budget_inr": float(household.monthly_grocery_budget_inr),
            "default_servings": household.default_servings,
            "preferred_cuisines": member_cuisines,
        },
        "members": [
            {
                "id": m.id,
                "name": m.name,
                "age_group": m.age_group,
                "diet_type": m.diet_type,
                "spice_tolerance": m.spice_tolerance,
                "allergens": [a.allergen_name for a in m.allergens],
                "restrictions": [d.preference_name for d in m.dietary_preferences],
            }
            for m in members
        ],
        "allergens": all_allergens,
        "dietary_restrictions": all_restrictions,
        "strict_veg_household": strict_veg_household,
        "strict_vegan_household": strict_vegan_household,
        "nutrition_goals": member_nutrition_goals,
        "pantry_count": len(pantry_items),
        "pantry_items": pantry_summary,
        "expiring_soon": expiring_soon,
        "expired_items": expired_items,
        "low_stock_items": low_stock_items,
        "estimated_pantry_value_inr": round(estimated_pantry_value, 2),
        "month_grocery_spend_inr": month_spend_inr,
        "month_waste_loss_inr": month_waste_inr,
        "upcoming_meal_plans": [
            {
                "id": mp.id,
                "meal_name": mp.meal_name,
                "planned_date": mp.planned_date.isoformat(),
                "meal_type": mp.meal_type,
                "servings": mp.servings,
            }
            for mp in upcoming_plans
        ],
        "recent_transactions_count": len(recent_txns),
    }
