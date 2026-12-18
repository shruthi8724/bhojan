from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MealPlanCreate(BaseModel):
    recipe_id: Optional[int] = None
    meal_name: str = Field(min_length=2, max_length=160)
    planned_date: date
    meal_type: str = Field(default="dinner", max_length=40)
    servings: int = Field(default=2, ge=1, le=20)
    estimated_cost_inr: float = Field(default=0.0, ge=0)
    decision_reason: Optional[str] = None


class MealPlanUpdate(BaseModel):
    status: Optional[str] = None  # planned, cooked, skipped
    servings: Optional[int] = Field(default=None, ge=1, le=20)
    planned_date: Optional[date] = None
    meal_type: Optional[str] = None


class MealPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    recipe_id: Optional[int] = None
    meal_name: str
    planned_date: date
    meal_type: str
    servings: int
    estimated_cost_inr: float
    status: str
    decision_reason: Optional[str] = None
    created_at: datetime


class GroceryListGenerateRequest(BaseModel):
    title: str = Field(default="Weekly Smart Grocery Plan", max_length=140)
    budget_inr: Optional[float] = Field(default=None, ge=0)
    recipe_ids: List[int] = Field(default_factory=list)
    include_low_stock_pantry: bool = True
    include_upcoming_meal_plans: bool = True
    servings_override: Optional[int] = Field(default=None, ge=1, le=20)


class GroceryItemAdd(BaseModel):
    item_name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="pantry", max_length=60)
    required_quantity: float = Field(gt=0)
    unit: str = Field(default="g", max_length=30)
    priority: str = Field(default="essential", max_length=20)
    estimated_cost_inr: Optional[float] = Field(default=None, ge=0)


class GroceryItemPurchaseRequest(BaseModel):
    actual_cost_inr: Optional[float] = Field(default=None, ge=0)
    add_to_pantry: bool = True
    store_name: Optional[str] = None


class GroceryListItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    grocery_list_id: int
    ingredient_id: Optional[int] = None
    item_name: str
    category: str
    required_quantity: float
    pantry_available_quantity: float
    missing_quantity: float
    unit: str
    estimated_cost_inr: float
    actual_cost_inr: Optional[float] = None
    priority: str
    is_purchased: bool
    purchased_at: Optional[datetime] = None


class GroceryListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    title: str
    budget_inr: float
    status: str
    notes: Optional[str] = None
    created_at: datetime
    items: List[GroceryListItemOut] = Field(default_factory=list)
    total_estimated_cost_inr: float = 0.0
    within_budget: bool = True


class GroceryPurchaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    item_name: str
    category: str
    quantity: float
    unit: str
    cost_inr: float
    store_name: Optional[str] = None
    purchased_at: datetime
