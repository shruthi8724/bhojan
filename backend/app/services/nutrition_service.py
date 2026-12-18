from datetime import date
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.household import Household
from app.models.pantry import Ingredient
from app.models.planning import MealPlan
from app.models.recipe import NutritionInfo, Recipe
from app.schemas.nutrition import (
    DailyNutritionSummary,
    IngredientNutritionBreakdown,
    RecipeNutritionAnalysis,
)
from app.services.units import canonicalize_name, to_estimated_grams

# Fallback reference per-100g IFCT/USDA estimates for common Indian ingredients if DB nutrition row is absent
FALLBACK_PER_100G: Dict[str, Dict[str, float]] = {
    "rice": {"cal": 356, "pro": 7.1, "carb": 79.0, "fat": 0.6, "fib": 1.3, "sug": 0.1, "sod": 5},
    "potato": {"cal": 77, "pro": 2.0, "carb": 17.5, "fat": 0.1, "fib": 2.2, "sug": 0.8, "sod": 6},
    "tomato": {"cal": 18, "pro": 0.9, "carb": 3.9, "fat": 0.2, "fib": 1.2, "sug": 2.6, "sod": 5},
    "onion": {"cal": 40, "pro": 1.1, "carb": 9.3, "fat": 0.1, "fib": 1.7, "sug": 4.2, "sod": 4},
    "toor dal": {"cal": 343, "pro": 22.3, "carb": 62.8, "fat": 1.5, "fib": 15.0, "sug": 2.5, "sod": 18},
    "moong dal": {"cal": 347, "pro": 24.0, "carb": 60.0, "fat": 1.2, "fib": 16.0, "sug": 2.0, "sod": 15},
    "paneer": {"cal": 265, "pro": 18.3, "carb": 3.4, "fat": 20.8, "fib": 0.0, "sug": 2.5, "sod": 35},
    "oil": {"cal": 884, "pro": 0.0, "carb": 0.0, "fat": 100.0, "fib": 0.0, "sug": 0.0, "sod": 0},
    "ghee": {"cal": 900, "pro": 0.0, "carb": 0.0, "fat": 99.5, "fib": 0.0, "sug": 0.0, "sod": 0},
    "curd": {"cal": 61, "pro": 3.5, "carb": 4.7, "fat": 3.3, "fib": 0.0, "sug": 4.7, "sod": 46},
    "atta": {"cal": 341, "pro": 12.1, "carb": 69.4, "fat": 1.7, "fib": 11.3, "sug": 0.4, "sod": 4},
    "poha": {"cal": 350, "pro": 6.6, "carb": 77.3, "fat": 1.2, "fib": 0.7, "sug": 0.2, "sod": 10},
    "rava": {"cal": 360, "pro": 12.7, "carb": 72.8, "fat": 1.1, "fib": 3.9, "sug": 0.5, "sod": 2},
    "egg": {"cal": 143, "pro": 12.6, "carb": 0.7, "fat": 9.5, "fib": 0.0, "sug": 0.4, "sod": 142},
    "chicken": {"cal": 165, "pro": 31.0, "carb": 0.0, "fat": 3.6, "fib": 0.0, "sug": 0.0, "sod": 74},
    "salt": {"cal": 0, "pro": 0.0, "carb": 0.0, "fat": 0.0, "fib": 0.0, "sug": 0.0, "sod": 38758},
    "spice": {"cal": 280, "pro": 9.0, "carb": 55.0, "fat": 6.0, "fib": 18.0, "sug": 2.0, "sod": 30},
}


def _lookup_ingredient_per_100g(
    db: Session,
    ingredient: Ingredient | None,
    ingredient_name: str,
) -> tuple[Dict[str, float], str]:
    if ingredient is not None:
        n = db.scalar(select(NutritionInfo).where(NutritionInfo.ingredient_id == ingredient.id))
        if n is not None:
            return (
                {
                    "cal": float(n.calories_kcal),
                    "pro": float(n.protein_g),
                    "carb": float(n.carbs_g),
                    "fat": float(n.fat_g),
                    "fib": float(n.fiber_g),
                    "sug": float(n.sugar_g),
                    "sod": float(n.sodium_mg),
                },
                n.data_source,
            )

    key = canonicalize_name(ingredient_name)
    for token, vals in FALLBACK_PER_100G.items():
        if token in key:
            return vals, "IFCT / USDA Category Reference Estimate"

    return (
        {"cal": 85, "pro": 2.5, "carb": 14.0, "fat": 1.5, "fib": 2.5, "sug": 2.0, "sod": 15},
        "Generic Culinary Ingredient Estimate",
    )


def analyze_recipe_nutrition(
    db: Session,
    recipe: Recipe,
    requested_servings: int | None = None,
) -> RecipeNutritionAnalysis:
    servings = requested_servings or recipe.base_servings or 2
    scale = servings / max(1, recipe.base_servings)

    breakdown: List[IngredientNutritionBreakdown] = []
    totals = {
        "calories_kcal": 0.0,
        "protein_g": 0.0,
        "carbs_g": 0.0,
        "fat_g": 0.0,
        "fiber_g": 0.0,
        "sugar_g": 0.0,
        "sodium_mg": 0.0,
    }

    for ri in recipe.ingredients:
        scaled_qty = float(ri.quantity) * scale
        est_grams = to_estimated_grams(scaled_qty, ri.unit, ri.ingredient_name)
        per_100g, src = _lookup_ingredient_per_100g(db, ri.ingredient, ri.ingredient_name)
        factor = est_grams / 100.0

        cal = round(per_100g["cal"] * factor, 1)
        pro = round(per_100g["pro"] * factor, 1)
        carb = round(per_100g["carb"] * factor, 1)
        fat = round(per_100g["fat"] * factor, 1)
        fib = round(per_100g["fib"] * factor, 1)
        sug = round(per_100g["sug"] * factor, 1)
        sod = round(per_100g["sod"] * factor, 1)

        totals["calories_kcal"] += cal
        totals["protein_g"] += pro
        totals["carbs_g"] += carb
        totals["fat_g"] += fat
        totals["fiber_g"] += fib
        totals["sugar_g"] += sug
        totals["sodium_mg"] += sod

        breakdown.append(
            IngredientNutritionBreakdown(
                ingredient_name=ri.ingredient_name,
                quantity=round(scaled_qty, 2),
                unit=ri.unit,
                estimated_grams=round(est_grams, 1),
                calories_kcal=cal,
                protein_g=pro,
                carbs_g=carb,
                fat_g=fat,
                fiber_g=fib,
                sugar_g=sug,
                sodium_mg=sod,
                source=src,
            )
        )

    # If recipe has curated NutritionInfo and calculated totals are empty, fallback to curated
    if totals["calories_kcal"] == 0 and recipe.nutrition is not None:
        n = recipe.nutrition
        per_serving = {
            "calories_kcal": round(float(n.calories_kcal), 1),
            "protein_g": round(float(n.protein_g), 1),
            "carbs_g": round(float(n.carbs_g), 1),
            "fat_g": round(float(n.fat_g), 1),
            "fiber_g": round(float(n.fiber_g), 1),
            "sugar_g": round(float(n.sugar_g), 1),
            "sodium_mg": round(float(n.sodium_mg), 1),
        }
        whole = {k: round(v * servings, 1) for k, v in per_serving.items()}
    else:
        whole = {k: round(v, 1) for k, v in totals.items()}
        per_serving = {k: round(v / max(1, servings), 1) for k, v in totals.items()}

    return RecipeNutritionAnalysis(
        recipe_id=recipe.id,
        recipe_name=recipe.name,
        requested_servings=servings,
        base_servings=recipe.base_servings,
        per_serving=per_serving,
        whole_recipe=whole,
        ingredient_breakdown=breakdown,
        data_source=(
            recipe.nutrition.data_source
            if recipe.nutrition is not None
            else "IFCT / ICMR-NIN Indian Food Composition Tables & USDA Reference Estimates"
        ),
        is_estimated=True,
    )


def get_daily_nutrition_summary(
    db: Session,
    household: Household,
    target_date: date,
    calorie_target: int = 2000,
    protein_target_g: float = 60.0,
) -> DailyNutritionSummary:
    plans = db.scalars(
        select(MealPlan)
        .options(
            joinedload(MealPlan.recipe).joinedload(Recipe.ingredients),
            joinedload(MealPlan.recipe).joinedload(Recipe.nutrition),
        )
        .where(
            MealPlan.household_id == household.id,
            MealPlan.planned_date == target_date,
        )
        .order_by(MealPlan.id.asc())
    ).unique().all()

    totals = {
        "calories_kcal": 0.0,
        "protein_g": 0.0,
        "carbs_g": 0.0,
        "fat_g": 0.0,
        "fiber_g": 0.0,
        "sugar_g": 0.0,
        "sodium_mg": 0.0,
    }
    meal_rows: List[Dict[str, Any]] = []

    for mp in plans:
        if mp.recipe is not None:
            analysis = analyze_recipe_nutrition(db, mp.recipe, requested_servings=1)
            per_serv = analysis.per_serving
        else:
            per_serv = {k: 0.0 for k in totals}

        for k in totals:
            totals[k] = round(totals[k] + per_serv[k], 1)

        meal_rows.append(
            {
                "meal_plan_id": mp.id,
                "meal_name": mp.meal_name,
                "meal_type": mp.meal_type,
                "status": mp.status,
                "servings": mp.servings,
                "per_serving_nutrition": per_serv,
            }
        )

    return DailyNutritionSummary(
        target_date=target_date.isoformat(),
        meals_count=len(meal_rows),
        meals=meal_rows,
        totals=totals,
        calorie_target=calorie_target,
        protein_target_g=protein_target_g,
        disclaimer=(
            "Daily totals sum estimated per-serving nutrition from planned/cooked meals. "
            "Values are culinary estimates, not clinical or medical advice."
        ),
    )
