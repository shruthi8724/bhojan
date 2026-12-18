from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    household_name: Optional[str] = Field(default=None, max_length=120)
    region: str = Field(default="Telangana", max_length=80)
    daily_budget_inr: float = Field(default=300.0, ge=0)
    default_servings: int = Field(default=2, ge=1, le=20)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    default_currency: str
    preferred_language: str
    preferred_cuisines: List[str]
    daily_calorie_target: int
    daily_protein_target_g: float
    default_cooking_time_mins: int
    measurement_system: str
    ammu_tone: str
    notes: Optional[str] = None


class UserPreferenceUpdate(BaseModel):
    preferred_language: Optional[str] = None
    preferred_cuisines: Optional[List[str]] = None
    daily_calorie_target: Optional[int] = Field(default=None, ge=800, le=6000)
    daily_protein_target_g: Optional[float] = Field(default=None, ge=10, le=300)
    default_cooking_time_mins: Optional[int] = Field(default=None, ge=5, le=240)
    ammu_tone: Optional[str] = None
    notes: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    is_active: bool
    created_at: datetime
    preferences: Optional[UserPreferenceOut] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    default_household_id: Optional[int] = None
