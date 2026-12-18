from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household
from app.models.pantry import Ingredient, PantryInventory
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.decision import (
    BlockedRecipeNotice,
    DecisionRequest,
    DecisionResponse,
    DecisionScoreBreakdown,
    IngredientMatchDetail,
    MealRecommendation,
)
from app.schemas.recipe import NutritionInfoOut, RecipeInstructionOut
from app.services.kitchen_twin import build_kitchen_twin_snapshot, compute_expiry_status
from app.services.llm_service import llm_service
from app.services.units import canonicalize_name, convert_quantity

# Canonical allergen synonym expansion so declared allergies never slip through
ALLERGEN_SYNONYMS: Dict[str, List[str]] = {
    "peanut": ["peanut", "peanuts", "groundnut", "groundnuts", "moongphali", "peanut oil"],
    "dairy": ["dairy", "milk", "paneer", "curd", "yogurt", "dahi", "ghee", "butter", "cream", "cheese", "buttermilk", "khoya"],
    "gluten": ["gluten", "wheat", "atta", "maida", "suji", "rava", "semolina", "bread", "roti", "chapati", "paratha", "noodles"],
    "tree_nut": ["cashew", "kaju", "almond", "badam", "walnut", "pistachio", "pista", "tree nut"],
    "soy": ["soy", "soya", "tofu", "soy sauce", "soybean"],
    "egg": ["egg", "eggs", "anda"],
    "seafood": ["fish", "prawn", "prawns", "shrimp", "crab", "seafood"],
    "sesame": ["sesame", "til", "gingelly", "sesame oil"],
    "mustard": ["mustard", "mustard seeds", "rai", "sarson", "mustard oil"],
}


def _expand_allergen_terms(allergen_name: str) -> List[str]:
    norm = canonicalize_name(allergen_name)
    terms = {norm}
    for group, synonyms in ALLERGEN_SYNONYMS.items():
        if norm == group or norm in synonyms or any(norm in s for s in synonyms):
            terms.update(synonyms)
            terms.add(group)
    return list(terms)


def _check_recipe_allergen_conflicts(
    recipe: Recipe,
    household_allergens: List[Dict[str, str]],
) -> List[str]:
    """Return list of allergy violations. Non-empty means HARD BLOCK."""
    if not household_allergens:
        return []

    recipe_text_tokens: List[str] = [canonicalize_name(tag) for tag in (recipe.allergen_tags or [])]
    for ri in recipe.ingredients:
        recipe_text_tokens.append(canonicalize_name(ri.ingredient_name))
        if ri.ingredient is not None:
            for tag in ri.ingredient.allergen_tags or []:
                recipe_text_tokens.append(canonicalize_name(tag))

    combined_blob = " | ".join(recipe_text_tokens)
    conflicts: List[str] = []

    for entry in household_allergens:
        allergen_raw = entry["allergen"]
        member_name = entry["member"]
        expanded_terms = _expand_allergen_terms(allergen_raw)
        matched_term = next(
            (term for term in expanded_terms if term and term in combined_blob),
            None,
        )
        if matched_term:
            conflicts.append(
                f"Blocked for {member_name}'s declared '{allergen_raw}' allergy (matched '{matched_term}')"
            )
    return conflicts


def _check_dietary_compatibility(
    recipe: Recipe,
    twin: Dict[str, Any],
    vegetarian_only: Optional[bool],
) -> Tuple[bool, List[str]]:
    """Evaluate strict veg/vegan/jain/gluten-free dietary constraints."""
    warnings: List[str] = []
    require_veg = vegetarian_only if vegetarian_only is not None else twin["strict_veg_household"]
    if require_veg and not recipe.is_vegetarian:
        return False, ["Contains non-vegetarian ingredients (household requires vegetarian)"]

    if twin["strict_vegan_household"] and not recipe.is_vegan:
        return False, ["Not vegan (household requires vegan)"]

    restrictions = [r["preference"] for r in twin.get("dietary_restrictions", [])]
    ingredient_blob = " ".join(canonicalize_name(ri.ingredient_name) for ri in recipe.ingredients)

    if any("jain" in r for r in restrictions):
        if any(root in ingredient_blob for root in ("onion", "garlic", "potato", "carrot")):
            return False, ["Contains root vegetables restricted under Jain preference"]

    if any("gluten" in r for r in restrictions):
        gluten_terms = ALLERGEN_SYNONYMS["gluten"]
        if any(gt in ingredient_blob for gt in gluten_terms):
            warnings.append("Check gluten-free substitution needed for wheat/gluten ingredient.")

    if any("dairy" in r or "lactose" in r for r in restrictions):
        dairy_terms = ALLERGEN_SYNONYMS["dairy"]
        if any(dt in ingredient_blob for dt in dairy_terms):
            warnings.append("Contains dairy; consider oil/plant-based substitute.")

    return True, warnings


def _build_pantry_lookup(pantry_items: List[PantryInventory]) -> Dict[str, PantryInventory]:
    lookup: Dict[str, PantryInventory] = {}
    for item in pantry_items:
        if float(item.quantity) <= 0:
            continue
        key = canonicalize_name(item.item_name)
        lookup[key] = item
        if item.ingredient is not None:
            lookup[canonicalize_name(item.ingredient.name)] = item
            for reg_val in (item.ingredient.regional_names or {}).values():
                lookup[canonicalize_name(str(reg_val))] = item
    return lookup


def _find_pantry_match(
    ingredient_name: str,
    ingredient_id: Optional[int],
    pantry_items: List[PantryInventory],
    lookup: Dict[str, PantryInventory],
) -> Optional[PantryInventory]:
    if ingredient_id is not None:
        for p in pantry_items:
            if p.ingredient_id == ingredient_id and float(p.quantity) > 0:
                return p
    key = canonicalize_name(ingredient_name)
    if key in lookup:
        return lookup[key]
    for p_key, p_item in lookup.items():
        if key in p_key or p_key in key:
            return p_item
    return None


def _estimate_ingredient_cost_inr(
    missing_qty: float,
    unit: str,
    ingredient_name: str,
    ingredient_obj: Optional[Ingredient],
) -> float:
    if missing_qty <= 0:
        return 0.0
    if ingredient_obj is not None:
        base_unit = ingredient_obj.default_unit
        qty_in_base, _ = convert_quantity(missing_qty, unit, base_unit, ingredient_name)
        return round(max(0.0, qty_in_base * float(ingredient_obj.avg_cost_per_base_unit_inr)), 2)

    # Sensible conservative fallback INR pricing per unit when item is custom/unlinked
    converted_g, _ = convert_quantity(missing_qty, unit, "g", ingredient_name)
    return round(max(1.0, converted_g * 0.12), 2)


def run_kitchen_decision_engine(
    db: Session,
    household: Household,
    req: DecisionRequest,
) -> DecisionResponse:
    """
    Central Household Digital Kitchen Twin + Kitchen Decision Engine.
    Deterministic backend math for inventory matching, unit conversions, INR budgets,
    expiry rescue, and allergy blocking; optional LLM enrichment for natural explanations.
    """
    today = date.today()
    twin = build_kitchen_twin_snapshot(db, household)

    servings = req.servings or household.default_servings or 2
    budget_inr = req.budget_inr if req.budget_inr is not None else float(household.daily_budget_inr)
    max_time = req.max_cooking_time_mins or 45

    pantry_items = db.scalars(
        select(PantryInventory)
        .options(joinedload(PantryInventory.ingredient))
        .where(PantryInventory.household_id == household.id)
    ).all()
    pantry_lookup = _build_pantry_lookup(pantry_items)

    recipes = db.scalars(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
            joinedload(Recipe.instructions),
            joinedload(Recipe.nutrition),
        )
        .where(or_(Recipe.household_id.is_(None), Recipe.household_id == household.id))
    ).unique().all()

    selected_tokens = [canonicalize_name(x) for x in req.selected_ingredients if x.strip()]
    household_allergens = twin.get("allergens", [])
    preferred_cuisines = [c.lower() for c in twin["household"].get("preferred_cuisines", [])]
    region_pref = (req.region_preference or household.region or "").lower()

    candidates: List[MealRecommendation] = []
    blocked_examples: List[BlockedRecipeNotice] = []

    for recipe in recipes:
        # 1. HARD ALLERGY CHECK (Never recommend a recipe violating a declared allergy)
        allergen_conflicts = _check_recipe_allergen_conflicts(recipe, household_allergens)
        if allergen_conflicts:
            blocked_examples.append(
                BlockedRecipeNotice(
                    recipe_id=recipe.id,
                    recipe_name=recipe.name,
                    block_reasons=allergen_conflicts,
                )
            )
            continue

        # 2. DIETARY COMPATIBILITY CHECK
        diet_ok, diet_warnings = _check_dietary_compatibility(recipe, twin, req.vegetarian_only)
        if not diet_ok:
            blocked_examples.append(
                BlockedRecipeNotice(
                    recipe_id=recipe.id,
                    recipe_name=recipe.name,
                    block_reasons=diet_warnings,
                )
            )
            continue

        # Optional meal_type filter
        if req.meal_type and req.meal_type.lower() != "all":
            if recipe.meal_type.lower() != req.meal_type.lower():
                continue

        # 3. DETERMINISTIC INVENTORY, QUANTITY & BUDGET CALCULATIONS
        scale_factor = servings / max(1, recipe.base_servings)
        available_list: List[IngredientMatchDetail] = []
        missing_list: List[IngredientMatchDetail] = []
        expiring_used: List[str] = []

        total_required_weight = 0.0
        covered_weight = 0.0
        missing_cost_inr = 0.0
        total_meal_cost_inr = 0.0
        selected_hits = 0

        for ri in recipe.ingredients:
            req_qty = round(float(ri.quantity) * scale_factor, 2)
            req_unit = ri.unit
            weight = 0.4 if ri.is_optional else 1.0
            total_required_weight += weight

            if selected_tokens and any(
                tok in canonicalize_name(ri.ingredient_name) for tok in selected_tokens
            ):
                selected_hits += 1

            pantry_match = _find_pantry_match(
                ri.ingredient_name, ri.ingredient_id, pantry_items, pantry_lookup
            )

            # Full recipe value estimate
            full_item_cost = _estimate_ingredient_cost_inr(
                req_qty, req_unit, ri.ingredient_name, ri.ingredient
            )
            total_meal_cost_inr += full_item_cost

            avail_in_req_unit = 0.0
            is_expiring = False
            if pantry_match is not None:
                converted_avail, _ = convert_quantity(
                    float(pantry_match.quantity),
                    pantry_match.unit,
                    req_unit,
                    ri.ingredient_name,
                )
                avail_in_req_unit = round(max(0.0, converted_avail), 2)
                days_left, alert_lvl = compute_expiry_status(pantry_match.actual_expiry_date, today)
                if alert_lvl in ("critical", "warning") or pantry_match.estimated_freshness_score <= 55:
                    is_expiring = True
                    if pantry_match.item_name not in expiring_used:
                        expiring_used.append(pantry_match.item_name)

            missing_qty = round(max(0.0, req_qty - avail_in_req_unit), 2)
            item_missing_cost = _estimate_ingredient_cost_inr(
                missing_qty, req_unit, ri.ingredient_name, ri.ingredient
            )
            missing_cost_inr += item_missing_cost

            if avail_in_req_unit >= req_qty:
                status_str = "available"
                covered_weight += weight
            elif avail_in_req_unit > 0:
                status_str = "partial"
                covered_weight += weight * min(1.0, avail_in_req_unit / max(0.01, req_qty))
            else:
                status_str = "missing"

            subs = list(ri.substitute_suggestions or [])
            if not subs and ri.ingredient is not None:
                subs = list(ri.ingredient.substitutes or [])

            detail = IngredientMatchDetail(
                ingredient_name=ri.ingredient_name,
                required_quantity=req_qty,
                required_unit=req_unit,
                available_quantity=min(req_qty, avail_in_req_unit),
                missing_quantity=missing_qty,
                status=status_str,
                estimated_missing_cost_inr=item_missing_cost,
                is_expiring_soon=is_expiring,
                substitutes=subs,
            )
            if status_str == "available":
                available_list.append(detail)
            elif status_str == "partial":
                available_list.append(detail)
                missing_list.append(detail)
            else:
                missing_list.append(detail)

        # If user selected specific ingredients, boost or skip non-matching if strict
        if selected_tokens and selected_hits == 0:
            continue

        pantry_coverage_pct = round(
            (covered_weight / max(0.01, total_required_weight)) * 100.0, 1
        )
        missing_cost_inr = round(missing_cost_inr, 2)
        total_meal_cost_inr = round(total_meal_cost_inr, 2)
        total_time = recipe.prep_time_mins + recipe.cook_time_mins

        # 4. EXPLAINABLE SCORING MODEL (0 - 100 scale per factor)
        pantry_score = pantry_coverage_pct

        expiry_score = 100.0 if (req.prioritize_expiring and expiring_used) else (45.0 if not expiring_used else 65.0)
        if expiring_used:
            expiry_score = min(100.0, 70.0 + len(expiring_used) * 15.0)

        if budget_inr <= 0:
            budget_score = 100.0 if missing_cost_inr == 0 else 20.0
        elif missing_cost_inr <= budget_inr:
            budget_score = 100.0 - (missing_cost_inr / max(1.0, budget_inr)) * 25.0
        else:
            over_ratio = (missing_cost_inr - budget_inr) / max(1.0, budget_inr)
            budget_score = max(0.0, 50.0 - over_ratio * 50.0)

        if total_time <= max_time:
            time_score = 100.0 - (total_time / max(1, max_time)) * 20.0
        else:
            over_mins = total_time - max_time
            time_score = max(0.0, 55.0 - over_mins * 1.5)

        nutrition_score = _score_nutrition_fit(recipe, req.nutrition_goal or "balanced")

        cuisine_score = 65.0
        rec_region = recipe.region.lower()
        if region_pref and region_pref in rec_region:
            cuisine_score = 95.0
        elif any(c in rec_region or c in recipe.cuisine_type.lower() for c in preferred_cuisines):
            cuisine_score = 90.0

        selected_bonus = (selected_hits / max(1, len(selected_tokens))) * 18.0 if selected_tokens else 0.0

        total_score = round(
            0.35 * pantry_score
            + 0.20 * budget_score
            + 0.18 * time_score
            + 0.12 * expiry_score
            + 0.10 * nutrition_score
            + 0.05 * cuisine_score
            + selected_bonus,
            2,
        )

        # Build deterministic explanation
        reason_parts = [
            f"{pantry_coverage_pct:.0f}% of required ingredients are already in your pantry",
            f"estimated extra spend is ₹{missing_cost_inr:.0f} (budget ₹{budget_inr:.0f})",
            f"ready in {total_time} mins (limit {max_time} mins)",
        ]
        if expiring_used:
            reason_parts.append(f"rescues expiring items: {', '.join(expiring_used)}")
        if diet_warnings:
            reason_parts.append(f"note: {diet_warnings[0]}")

        reason_text = (
            f"Selected {recipe.name} ({recipe.region}) because "
            + "; ".join(reason_parts)
            + "."
        )

        nutrition_out = None
        if recipe.nutrition is not None:
            nutrition_out = NutritionInfoOut.model_validate(recipe.nutrition)

        steps_out = [RecipeInstructionOut.model_validate(s) for s in recipe.instructions]

        candidates.append(
            MealRecommendation(
                recipe_id=recipe.id,
                recipe_name=recipe.name,
                region=recipe.region,
                meal_type=recipe.meal_type,
                is_vegetarian=recipe.is_vegetarian,
                prep_time_mins=recipe.prep_time_mins,
                cook_time_mins=recipe.cook_time_mins,
                total_time_mins=total_time,
                servings=servings,
                estimated_missing_cost_inr=missing_cost_inr,
                estimated_total_meal_cost_inr=total_meal_cost_inr,
                pantry_coverage_pct=pantry_coverage_pct,
                reason_for_recommendation=reason_text,
                score_breakdown=DecisionScoreBreakdown(
                    pantry_coverage_score=round(pantry_score, 2),
                    expiry_rescue_score=round(expiry_score, 2),
                    budget_fit_score=round(budget_score, 2),
                    time_fit_score=round(time_score, 2),
                    nutrition_fit_score=round(nutrition_score, 2),
                    cuisine_preference_score=round(cuisine_score, 2),
                    total_score=total_score,
                ),
                ingredients_available=available_list,
                missing_ingredients=missing_list,
                expiring_ingredients_used=expiring_used,
                nutrition_per_serving=nutrition_out,
                steps=steps_out,
                dietary_warnings=diet_warnings,
            )
        )

    candidates.sort(key=lambda c: c.score_breakdown.total_score, reverse=True)
    primary = candidates[0] if candidates else None
    alternatives = candidates[1:5]

    ai_used = False
    fallback_used = True
    explanation_source = "deterministic_decision_engine"

    # Optional LLM narrative enhancement of the top recommendation (never alters deterministic numbers)
    if primary is not None:
        llm_resp = llm_service.generate(
            system_prompt=(
                "You are Ammu, the warm, practical Indian household kitchen companion inside BHOJAN. "
                "Write a concise 2-sentence explanation for why the recommended dish fits the family's real pantry, budget in INR, and cooking time. "
                "Do not invent any numbers or ingredients outside the provided facts."
            ),
            user_prompt=(
                f"Household: {household.name} ({household.region}), Servings: {servings}, Budget: ₹{budget_inr}, Max Time: {max_time} mins. "
                f"Top Dish: {primary.recipe_name}, Coverage: {primary.pantry_coverage_pct}%, "
                f"Extra Cost: ₹{primary.estimated_missing_cost_inr}, Total Time: {primary.total_time_mins} mins, "
                f"Expiring items used: {primary.expiring_ingredients_used}. "
                f"Deterministic summary: {primary.reason_for_recommendation}"
            ),
            fallback_text=primary.reason_for_recommendation,
        )
        primary.reason_for_recommendation = llm_resp.text
        ai_used = llm_resp.ai_used
        fallback_used = llm_resp.fallback_used
        explanation_source = llm_resp.provider

    return DecisionResponse(
        household_id=household.id,
        household_name=household.name,
        constraints_applied={
            "servings": servings,
            "budget_inr": budget_inr,
            "max_cooking_time_mins": max_time,
            "meal_type": req.meal_type or "all",
            "nutrition_goal": req.nutrition_goal or "balanced",
            "prioritize_expiring": req.prioritize_expiring,
            "selected_ingredients": req.selected_ingredients,
        },
        kitchen_twin_snapshot={
            "pantry_count": twin["pantry_count"],
            "expiring_soon_count": len(twin["expiring_soon"]),
            "allergens_enforced": [a["allergen"] for a in household_allergens],
            "strict_veg_household": twin["strict_veg_household"],
        },
        primary_recommendation=primary,
        alternatives=alternatives,
        blocked_for_safety_count=len(blocked_examples),
        blocked_examples=blocked_examples[:5],
        ai_used=ai_used,
        fallback_used=fallback_used,
        explanation_source=explanation_source,
    )


def _score_nutrition_fit(recipe: Recipe, goal: str) -> float:
    n = recipe.nutrition
    if n is None:
        return 65.0
    g = goal.lower().strip()
    cal = float(n.calories_kcal)
    prot = float(n.protein_g)
    fiber = float(n.fiber_g)

    if g in ("high_protein", "protein"):
        return min(100.0, 45.0 + prot * 2.5)
    if g in ("light", "low_calorie", "weight_loss"):
        return max(30.0, 100.0 - max(0.0, cal - 280.0) * 0.15)
    if g in ("high_fiber", "fiber", "gut_health"):
        return min(100.0, 45.0 + fiber * 6.0)

    # Balanced meal: good protein + moderate calories + decent fiber
    score = 70.0
    if 250 <= cal <= 550:
        score += 15.0
    if prot >= 10:
        score += 10.0
    if fiber >= 4:
        score += 5.0
    return min(100.0, score)
