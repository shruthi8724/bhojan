from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household
from app.models.pantry import InventoryTransaction, PantryInventory
from app.models.planning import FoodWasteRecord, GroceryPurchase, MealPlan
from app.models.recipe import Recipe
from app.schemas.analytics import AnalyticsOverview
from app.services.kitchen_twin import compute_expiry_status
from app.services.nutrition_service import analyze_recipe_nutrition


def build_analytics_overview(db: Session, household: Household) -> AnalyticsOverview:
    today = date.today()
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    ).all()

    category_counts: Counter[str] = Counter()
    low_stock_count = 0
    expiring_critical = 0
    expiring_warning = 0
    expired_count = 0
    estimated_pantry_value = 0.0

    for item in pantry_items:
        category_counts[item.category] += 1
        if float(item.quantity) <= float(item.min_stock_threshold):
            low_stock_count += 1
        _, lvl = compute_expiry_status(item.actual_expiry_date, today)
        if lvl == "expired":
            expired_count += 1
        elif lvl == "critical":
            expiring_critical += 1
        elif lvl == "warning":
            expiring_warning += 1

        val = float(item.purchase_price_inr) if item.purchase_price_inr is not None else 0.0
        if val == 0.0 and item.ingredient is not None:
            val = float(item.quantity) * float(item.ingredient.avg_cost_per_base_unit_inr)
        estimated_pantry_value += val

    purchases = db.scalars(
        select(GroceryPurchase)
        .where(GroceryPurchase.household_id == household.id)
        .order_by(GroceryPurchase.purchased_at.asc())
    ).all()
    monthly_spend = round(
        sum(float(p.cost_inr) for p in purchases if p.purchased_at >= month_start), 2
    )
    monthly_budget = float(household.monthly_grocery_budget_inr)

    # Monthly / weekly spending trend (last 6 weeks or months)
    trend_buckets: Dict[str, float] = defaultdict(float)
    for p in purchases:
        bucket = p.purchased_at.strftime("%Y-%m")
        trend_buckets[bucket] += float(p.cost_inr)
    spending_trends = [
        {"period": period, "spend_inr": round(val, 2), "data_type": "tracked_actual"}
        for period, val in sorted(trend_buckets.items())[-6:]
    ]

    waste_records = db.scalars(
        select(FoodWasteRecord).where(FoodWasteRecord.household_id == household.id)
    ).all()
    monthly_waste_records = [w for w in waste_records if w.recorded_at >= month_start]
    monthly_waste_inr = round(sum(float(w.estimated_loss_inr) for w in monthly_waste_records), 2)

    txns = db.scalars(
        select(InventoryTransaction)
        .where(InventoryTransaction.household_id == household.id)
        .order_by(InventoryTransaction.created_at.desc())
    ).all()
    usage_counter: Counter[str] = Counter()
    for t in txns:
        if t.transaction_type == "consume":
            usage_counter[t.item_name] += 1
    frequently_used = [
        {"item_name": name, "consume_events": cnt}
        for name, cnt in usage_counter.most_common(6)
    ]

    meal_plans = db.scalars(
        select(MealPlan)
        .options(
            joinedload(MealPlan.recipe).joinedload(Recipe.ingredients),
            joinedload(MealPlan.recipe).joinedload(Recipe.nutrition),
        )
        .where(MealPlan.household_id == household.id)
        .order_by(MealPlan.planned_date.desc())
    ).unique().all()

    cooked_meals = [m for m in meal_plans if m.status == "cooked"]
    planned_meals = [m for m in meal_plans if m.status == "planned"]

    # Estimated savings: home-cooked meals compared against conservative ₹180/serving restaurant baseline minus estimated home meal cost
    est_home_savings = 0.0
    for m in cooked_meals:
        restaurant_baseline = m.servings * 180.0
        est_home_savings += max(0.0, restaurant_baseline - float(m.estimated_cost_inr))

    # Nutrition averages across recent cooked/planned meals
    recent_meals = meal_plans[:7]
    cal_sum = 0.0
    pro_sum = 0.0
    carb_sum = 0.0
    fat_sum = 0.0
    counted_meals = 0
    for m in recent_meals:
        if m.recipe is not None:
            analysis = analyze_recipe_nutrition(db, m.recipe, requested_servings=1)
            ps = analysis.per_serving
            cal_sum += ps["calories_kcal"]
            pro_sum += ps["protein_g"]
            carb_sum += ps["carbs_g"]
            fat_sum += ps["fat_g"]
            counted_meals += 1

    avg_cal = round(cal_sum / counted_meals, 1) if counted_meals else 0.0
    avg_pro = round(pro_sum / counted_meals, 1) if counted_meals else 0.0
    avg_carb = round(carb_sum / counted_meals, 1) if counted_meals else 0.0
    avg_fat = round(fat_sum / counted_meals, 1) if counted_meals else 0.0

    return AnalyticsOverview(
        pantry_overview={
            "total_items": len(pantry_items),
            "low_stock_items": low_stock_count,
            "by_category": dict(category_counts),
            "estimated_inventory_value_inr": round(estimated_pantry_value, 2),
        },
        expiry_alerts_summary={
            "expired_count": expired_count,
            "critical_within_2_days": expiring_critical,
            "warning_within_5_days": expiring_warning,
        },
        monthly_grocery_spend={
            "tracked_spend_inr": monthly_spend,
            "monthly_budget_inr": monthly_budget,
            "budget_utilization_pct": round((monthly_spend / monthly_budget) * 100.0, 1)
            if monthly_budget > 0
            else 0.0,
            "purchase_records_this_month": len(
                [p for p in purchases if p.purchased_at >= month_start]
            ),
        },
        food_waste_summary={
            "measured_discard_events_this_month": len(monthly_waste_records),
            "estimated_waste_loss_inr_this_month": monthly_waste_inr,
            "all_time_discard_events": len(waste_records),
        },
        frequently_used_ingredients=frequently_used,
        estimated_savings={
            "estimated_home_cooking_savings_inr": round(est_home_savings, 2),
            "cooked_meals_counted": len(cooked_meals),
            "methodology": "Estimated using cooked meal records vs ₹180/serving outside-food baseline minus estimated home ingredient cost.",
            "is_estimated": True,
        },
        meal_history_summary={
            "total_meal_plans": len(meal_plans),
            "cooked_count": len(cooked_meals),
            "upcoming_planned_count": len(planned_meals),
            "recent_meals": [
                {
                    "id": m.id,
                    "meal_name": m.meal_name,
                    "planned_date": m.planned_date.isoformat(),
                    "meal_type": m.meal_type,
                    "status": m.status,
                    "estimated_cost_inr": float(m.estimated_cost_inr),
                }
                for m in meal_plans[:6]
            ],
        },
        nutrition_summary={
            "meals_analyzed": counted_meals,
            "avg_calories_per_serving": avg_cal,
            "avg_protein_g_per_serving": avg_pro,
            "avg_carbs_g_per_serving": avg_carb,
            "avg_fat_g_per_serving": avg_fat,
            "is_estimated": True,
        },
        spending_trends=spending_trends,
        data_transparency_note=(
            "Pantry counts, grocery purchase amounts, and discard counts reflect tracked database records. "
            "Inventory valuation, waste INR losses, nutrition figures, and home-cooking savings are clearly labeled estimates."
        ),
    )
