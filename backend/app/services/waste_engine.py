from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household
from app.models.pantry import PantryInventory
from app.models.planning import FoodWasteRecord
from app.models.recipe import Recipe
from app.schemas.waste import WastePreventionReport, WasteRescueRecommendation
from app.services.kitchen_twin import build_kitchen_twin_snapshot, compute_expiry_status
from app.services.units import canonicalize_name


def build_waste_prevention_report(db: Session, household: Household) -> WastePreventionReport:
    today = date.today()
    twin = build_kitchen_twin_snapshot(db, household)
    household_allergen_terms = {a["allergen"] for a in twin.get("allergens", [])}

    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(
            PantryInventory.household_id == household.id,
            PantryInventory.quantity > 0,
        )
        .order_by(PantryInventory.actual_expiry_date.asc().nullslast())
    ).all()

    recipes = db.scalars(
        select(Recipe)
        .options(joinedload(Recipe.ingredients))
        .where(or_(Recipe.household_id.is_(None), Recipe.household_id == household.id))
    ).unique().all()

    # Filter safe recipes (never recommend recipes containing household allergens)
    safe_recipes: List[Recipe] = []
    for r in recipes:
        tags_and_ings = " ".join(
            [canonicalize_name(t) for t in (r.allergen_tags or [])]
            + [canonicalize_name(ri.ingredient_name) for ri in r.ingredients]
        )
        if any(a in tags_and_ings for a in household_allergen_terms):
            continue
        safe_recipes.append(r)

    expiring_recs: List[WasteRescueRecommendation] = []
    unused_items: List[Dict[str, Any]] = []
    stale_cutoff = datetime.now(timezone.utc) - timedelta(days=10)

    for item in pantry_items:
        days_left, alert_lvl = compute_expiry_status(item.actual_expiry_date, today)
        item_key = canonicalize_name(item.item_name)

        if alert_lvl in ("critical", "warning", "expired") or item.estimated_freshness_score <= 55:
            matched_recipes: List[Dict[str, Any]] = []
            for r in safe_recipes:
                if any(
                    item_key in canonicalize_name(ri.ingredient_name)
                    or canonicalize_name(ri.ingredient_name) in item_key
                    for ri in r.ingredients
                ):
                    matched_recipes.append(
                        {
                            "recipe_id": r.id,
                            "recipe_name": r.name,
                            "region": r.region,
                            "total_time_mins": r.prep_time_mins + r.cook_time_mins,
                        }
                    )
            expiring_recs.append(
                WasteRescueRecommendation(
                    pantry_item_id=item.id,
                    item_name=item.item_name,
                    quantity=float(item.quantity),
                    unit=item.unit,
                    actual_expiry_date=item.actual_expiry_date.isoformat()
                    if item.actual_expiry_date
                    else None,
                    days_remaining=days_left,
                    estimated_freshness_score=item.estimated_freshness_score,
                    suggested_recipes=matched_recipes[:4],
                )
            )

        if (item.last_used_at is None and item.created_at <= stale_cutoff) or (
            item.last_used_at is not None and item.last_used_at <= stale_cutoff
        ):
            unused_items.append(
                {
                    "pantry_item_id": item.id,
                    "item_name": item.item_name,
                    "quantity": float(item.quantity),
                    "unit": item.unit,
                    "category": item.category,
                    "days_since_added_or_used": max(
                        10, (datetime.now(timezone.utc) - (item.last_used_at or item.created_at)).days
                    ),
                }
            )

    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    all_waste = db.scalars(
        select(FoodWasteRecord)
        .where(FoodWasteRecord.household_id == household.id)
        .order_by(FoodWasteRecord.recorded_at.desc())
    ).all()

    monthly_waste = [w for w in all_waste if w.recorded_at >= month_start]
    monthly_loss_inr = round(sum(float(w.estimated_loss_inr) for w in monthly_waste), 2)
    reason_counts = Counter(w.reason for w in monthly_waste)
    item_waste_counts = Counter(w.item_name for w in all_waste)

    recommendations: List[str] = []
    if expiring_recs:
        names = ", ".join(e.item_name for e in expiring_recs[:3])
        recommendations.append(
            f"Prioritize cooking with {names} over the next 48 hours using the suggested rescue recipes."
        )
    if item_waste_counts:
        top_wasted, count = item_waste_counts.most_common(1)[0]
        recommendations.append(
            f"'{top_wasted}' has been discarded {count} time(s). Buy smaller pack sizes or freeze portions right after purchase."
        )
    if unused_items:
        recommendations.append(
            f"{len(unused_items)} pantry item(s) have gone unused for 10+ days. Review them before your next grocery order."
        )
    if not recommendations:
        recommendations.append(
            "Your pantry waste indicators are healthy. Keep recording actual expiry dates on perishables."
        )

    return WastePreventionReport(
        expiring_soon_items=expiring_recs,
        frequently_unused_items=unused_items,
        monthly_waste_stats={
            "measured_discard_events_this_month": len(monthly_waste),
            "total_all_time_discard_events": len(all_waste),
            "estimated_monthly_loss_inr": monthly_loss_inr,
            "by_reason": dict(reason_counts),
            "most_wasted_items": [
                {"item_name": name, "discard_events": cnt}
                for name, cnt in item_waste_counts.most_common(5)
            ],
        },
        purchasing_recommendations=recommendations,
    )
