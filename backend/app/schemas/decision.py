from datetime import date
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.recipe import NutritionInfoOut, RecipeInstructionOut


class DecisionRequest(BaseModel):
    servings: Optional[int] = Field(default=None, ge=1, le=20)
    budget_inr: Optional[float] = Field(default=None, ge=0)
    max_cooking_time_mins: Optional[int] = Field(default=None, ge=5, le=240)
    meal_type: Optional[str] = None  # breakfast, lunch, dinner, snack
    region_preference: Optional[str] = None
    nutrition_goal: Optional[str] = None  # balanced, high_protein, light, high_fiber
    vegetarian_only: Optional[bool] = None
    prioritize_expiring: bool = True
    selected_ingredients: List[str] = Field(default_factory=list)
    query_note: Optional[str] = None


class IngredientMatchDetail(BaseModel):
    ingredient_name: str
    required_quantity: float
    required_unit: str
    available_quantity: float
    missing_quantity: float
    status: str  # available, partial, missing
    estimated_missing_cost_inr: float
    is_expiring_soon: bool = False
    substitutes: List[str] = Field(default_factory=list)


class DecisionScoreBreakdown(BaseModel):
    pantry_coverage_score: float
    expiry_rescue_score: float
    budget_fit_score: float
    time_fit_score: float
    nutrition_fit_score: float
    cuisine_preference_score: float
    total_score: float


class MealRecommendation(BaseModel):
    recipe_id: int
    recipe_name: str
    region: str
    meal_type: str
    is_vegetarian: bool
    prep_time_mins: int
    cook_time_mins: int
    total_time_mins: int
    servings: int
    estimated_missing_cost_inr: float
    estimated_total_meal_cost_inr: float
    pantry_coverage_pct: float
    reason_for_recommendation: str
    score_breakdown: DecisionScoreBreakdown
    ingredients_available: List[IngredientMatchDetail]
    missing_ingredients: List[IngredientMatchDetail]
    expiring_ingredients_used: List[str]
    nutrition_per_serving: Optional[NutritionInfoOut] = None
    steps: List[RecipeInstructionOut]
    dietary_warnings: List[str] = Field(default_factory=list)


class BlockedRecipeNotice(BaseModel):
    recipe_id: int
    recipe_name: str
    block_reasons: List[str]


class DecisionResponse(BaseModel):
    household_id: int
    household_name: str
    constraints_applied: Dict[str, object]
    kitchen_twin_snapshot: Dict[str, object]
    primary_recommendation: Optional[MealRecommendation] = None
    alternatives: List[MealRecommendation] = Field(default_factory=list)
    blocked_for_safety_count: int = 0
    blocked_examples: List[BlockedRecipeNotice] = Field(default_factory=list)
    ai_used: bool = False
    fallback_used: bool = True
    explanation_source: str = "deterministic_decision_engine"


class SelectMealRequest(BaseModel):
    recipe_id: int
    servings: int = Field(default=2, ge=1, le=20)
    planned_date: Optional[date] = None
    meal_type: str = Field(default="dinner")
    deduct_pantry: bool = False
    add_missing_to_grocery_list: bool = True
    decision_reason: Optional[str] = None
