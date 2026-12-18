from typing import List, Optional

from pydantic import BaseModel


class IngredientNutritionBreakdown(BaseModel):
    ingredient_name: str
    quantity: float
    unit: str
    estimated_grams: float
    calories_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sugar_g: float
    sodium_mg: float
    source: str


class RecipeNutritionAnalysis(BaseModel):
    recipe_id: int
    recipe_name: str
    requested_servings: int
    base_servings: int
    per_serving: dict
    whole_recipe: dict
    ingredient_breakdown: List[IngredientNutritionBreakdown]
    data_source: str
    is_estimated: bool = True
    disclaimer: str = (
        "Nutritional values are estimates derived from Indian Food Composition reference tables and standard assumptions. "
        "BHOJAN is not a medical diagnostic or clinical nutrition platform."
    )


class DailyNutritionSummary(BaseModel):
    target_date: str
    meals_count: int
    meals: List[dict]
    totals: dict
    calorie_target: int
    protein_target_g: float
    disclaimer: str
