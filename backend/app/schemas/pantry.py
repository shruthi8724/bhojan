from datetime import date, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class IngredientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="pantry", max_length=60)
    default_unit: str = Field(default="g", max_length=30)
    avg_cost_per_base_unit_inr: float = Field(default=0.1, ge=0)
    typical_shelf_life_days: int = Field(default=14, ge=1, le=1095)
    regional_names: Dict[str, str] = Field(default_factory=dict)
    allergen_tags: List[str] = Field(default_factory=list)
    dietary_flags: List[str] = Field(default_factory=list)
    substitutes: List[str] = Field(default_factory=list)
    is_perishable: bool = True


class IngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    canonical_key: str
    category: str
    default_unit: str
    avg_cost_per_base_unit_inr: float
    typical_shelf_life_days: int
    regional_names: Dict[str, str]
    allergen_tags: List[str]
    dietary_flags: List[str]
    substitutes: List[str]
    is_perishable: bool


class PantryItemCreate(BaseModel):
    ingredient_id: Optional[int] = None
    item_name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="pantry", max_length=60)
    quantity: float = Field(ge=0)
    unit: str = Field(default="g", max_length=30)
    min_stock_threshold: float = Field(default=100.0, ge=0)
    purchase_date: Optional[date] = None
    actual_expiry_date: Optional[date] = None
    estimated_freshness_score: Optional[int] = Field(default=None, ge=0, le=100)
    storage_location: str = Field(default="pantry_shelf", max_length=60)
    purchase_price_inr: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = None


class PantryItemUpdate(BaseModel):
    item_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    category: Optional[str] = None
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    min_stock_threshold: Optional[float] = Field(default=None, ge=0)
    purchase_date: Optional[date] = None
    actual_expiry_date: Optional[date] = None
    estimated_freshness_score: Optional[int] = Field(default=None, ge=0, le=100)
    storage_location: Optional[str] = None
    purchase_price_inr: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = None


class PantryActionRequest(BaseModel):
    quantity: float = Field(gt=0)
    reason: Optional[str] = Field(default=None, max_length=255)
    waste_reason: str = Field(default="expired", max_length=80)


class PantryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    ingredient_id: Optional[int] = None
    item_name: str
    category: str
    quantity: float
    unit: str
    min_stock_threshold: float
    purchase_date: Optional[date] = None
    actual_expiry_date: Optional[date] = None
    estimated_freshness_score: int
    freshness_basis: str
    storage_location: str
    purchase_price_inr: Optional[float] = None
    notes: Optional[str] = None
    last_used_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    # Computed safety & alert metadata
    is_low_stock: bool = False
    days_until_actual_expiry: Optional[int] = None
    expiry_alert_level: str = "normal"  # expired, critical, warning, normal, unrecorded
    safety_notice: str = (
        "Freshness score is an estimate only. Always inspect food and verify actual expiry dates before consuming."
    )


class InventoryTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    pantry_item_id: Optional[int] = None
    item_name: str
    transaction_type: str
    quantity_delta: float
    unit: str
    estimated_value_inr: float
    reason: Optional[str] = None
    created_at: datetime
