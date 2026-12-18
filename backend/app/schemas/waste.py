from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class WasteRecordCreate(BaseModel):
    pantry_item_id: Optional[int] = None
    item_name: str = Field(min_length=1, max_length=120)
    quantity_wasted: float = Field(gt=0)
    unit: str = Field(default="g", max_length=30)
    reason: str = Field(default="expired", max_length=80)
    estimated_loss_inr: Optional[float] = Field(default=None, ge=0)
    was_past_actual_expiry: bool = False
    notes: Optional[str] = None


class WasteRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    pantry_item_id: Optional[int] = None
    item_name: str
    quantity_wasted: float
    unit: str
    reason: str
    estimated_loss_inr: float
    was_past_actual_expiry: bool
    notes: Optional[str] = None
    recorded_at: datetime


class WasteRescueRecommendation(BaseModel):
    pantry_item_id: int
    item_name: str
    quantity: float
    unit: str
    actual_expiry_date: Optional[str] = None
    days_remaining: Optional[int] = None
    estimated_freshness_score: int
    suggested_recipes: List[dict]


class WastePreventionReport(BaseModel):
    expiring_soon_items: List[WasteRescueRecommendation]
    frequently_unused_items: List[dict]
    monthly_waste_stats: dict
    purchasing_recommendations: List[str]
    measurement_transparency_note: str = (
        "Wasted quantities are based on recorded discards; INR financial loss is estimated from item purchase price or ingredient catalog averages."
    )
