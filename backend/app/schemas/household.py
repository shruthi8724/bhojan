from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class DietaryPreferenceIn(BaseModel):
    preference_name: str = Field(min_length=1, max_length=80)
    preference_type: str = Field(default="restriction", max_length=40)
    strictness: str = Field(default="strict", max_length=30)
    notes: Optional[str] = None


class DietaryPreferenceOut(DietaryPreferenceIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class AllergenIn(BaseModel):
    allergen_name: str = Field(min_length=1, max_length=80)
    severity: str = Field(default="severe", max_length=30)
    notes: Optional[str] = None


class AllergenOut(AllergenIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class HouseholdMemberCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    age_group: str = Field(default="adult", max_length=40)
    diet_type: str = Field(default="vegetarian", max_length=40)
    spice_tolerance: str = Field(default="medium", max_length=30)
    food_preferences: List[str] = Field(default_factory=list)
    preferred_cuisines: List[str] = Field(default_factory=list)
    nutrition_goals: List[str] = Field(default_factory=list)
    calorie_target: Optional[int] = Field(default=None, ge=400, le=5000)
    dietary_preferences: List[DietaryPreferenceIn] = Field(default_factory=list)
    allergens: List[AllergenIn] = Field(default_factory=list)


class HouseholdMemberUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    age_group: Optional[str] = None
    diet_type: Optional[str] = None
    spice_tolerance: Optional[str] = None
    food_preferences: Optional[List[str]] = None
    preferred_cuisines: Optional[List[str]] = None
    nutrition_goals: Optional[List[str]] = None
    calorie_target: Optional[int] = Field(default=None, ge=400, le=5000)
    dietary_preferences: Optional[List[DietaryPreferenceIn]] = None
    allergens: Optional[List[AllergenIn]] = None


class HouseholdMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    name: str
    age_group: str
    diet_type: str
    spice_tolerance: str
    food_preferences: List[str]
    preferred_cuisines: List[str]
    nutrition_goals: List[str]
    calorie_target: Optional[int] = None
    is_active: bool
    dietary_preferences: List[DietaryPreferenceOut] = Field(default_factory=list)
    allergens: List[AllergenOut] = Field(default_factory=list)


class HouseholdCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    region: str = Field(default="Telangana", max_length=80)
    city: Optional[str] = Field(default=None, max_length=80)
    daily_budget_inr: float = Field(default=300.0, ge=0)
    monthly_grocery_budget_inr: float = Field(default=9000.0, ge=0)
    default_servings: int = Field(default=2, ge=1, le=20)
    preferred_cuisines: List[str] = Field(default_factory=list)
    kitchen_notes: Optional[str] = None


class HouseholdUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    region: Optional[str] = None
    city: Optional[str] = None
    daily_budget_inr: Optional[float] = Field(default=None, ge=0)
    monthly_grocery_budget_inr: Optional[float] = Field(default=None, ge=0)
    default_servings: Optional[int] = Field(default=None, ge=1, le=20)
    preferred_cuisines: Optional[List[str]] = None
    kitchen_notes: Optional[str] = None


class HouseholdOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_user_id: int
    name: str
    region: str
    city: Optional[str] = None
    daily_budget_inr: float
    monthly_grocery_budget_inr: float
    default_servings: int
    preferred_cuisines: List[str]
    kitchen_notes: Optional[str] = None
    created_at: datetime
    members: List[HouseholdMemberOut] = Field(default_factory=list)
