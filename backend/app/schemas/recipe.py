from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RecipeIngredientIn(BaseModel):
    ingredient_id: Optional[int] = None
    ingredient_name: str = Field(min_length=1, max_length=120)
    quantity: float = Field(gt=0)
    unit: str = Field(default="g", max_length=30)
    preparation_note: Optional[str] = None
    is_optional: bool = False
    substitute_suggestions: List[str] = Field(default_factory=list)


class RecipeIngredientOut(RecipeIngredientIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class RecipeInstructionIn(BaseModel):
    step_number: int = Field(ge=1)
    instruction_text: str = Field(min_length=3)
    duration_minutes: Optional[int] = Field(default=None, ge=0)
    timer_label: Optional[str] = None
    copilot_tip: Optional[str] = None


class RecipeInstructionOut(RecipeInstructionIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class NutritionInfoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    basis: str
    calories_kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sugar_g: float
    sodium_mg: float
    data_source: str
    is_estimated: bool
    assumptions: Optional[str] = None


class RecipeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = ""
    region: str = Field(default="Pan-Indian", max_length=80)
    cuisine_type: str = Field(default="Indian", max_length=80)
    meal_type: str = Field(default="lunch", max_length=40)
    cooking_method: str = Field(default="stovetop", max_length=80)
    is_vegetarian: bool = True
    is_vegan: bool = False
    prep_time_mins: int = Field(default=10, ge=0)
    cook_time_mins: int = Field(default=20, ge=0)
    base_servings: int = Field(default=2, ge=1, le=20)
    difficulty: str = Field(default="easy", max_length=30)
    dietary_tags: List[str] = Field(default_factory=list)
    allergen_tags: List[str] = Field(default_factory=list)
    culinary_notes: Optional[str] = None
    ingredients: List[RecipeIngredientIn] = Field(min_length=1)
    instructions: List[RecipeInstructionIn] = Field(min_length=1)


class RecipeParseTextRequest(BaseModel):
    raw_text: str = Field(min_length=15)
    default_region: str = Field(default="Pan-Indian", max_length=80)
    default_meal_type: str = Field(default="lunch", max_length=40)
    save_to_library: bool = False


class RecipeImportUrlRequest(BaseModel):
    url: str = Field(min_length=8, max_length=500)
    save_to_library: bool = False


class RecipeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: Optional[int] = None
    name: str
    slug: str
    description: str
    region: str
    cuisine_type: str
    meal_type: str
    cooking_method: str
    is_vegetarian: bool
    is_vegan: bool
    prep_time_mins: int
    cook_time_mins: int
    total_time_mins: int = 0
    base_servings: int
    difficulty: str
    dietary_tags: List[str]
    allergen_tags: List[str]
    culinary_notes: Optional[str] = None
    source_type: str
    source_url: Optional[str] = None
    is_favorite: bool
    created_at: datetime
    ingredients: List[RecipeIngredientOut] = Field(default_factory=list)
    instructions: List[RecipeInstructionOut] = Field(default_factory=list)
    nutrition: Optional[NutritionInfoOut] = None


class RecipeParseResponse(BaseModel):
    success: bool
    extracted_recipe: Optional[RecipeCreate] = None
    saved_recipe: Optional[RecipeOut] = None
    warnings: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    extraction_method: str = "deterministic_parser"
