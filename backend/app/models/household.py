from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Household(Base):
    __tablename__ = "households"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str] = mapped_column(String(80), default="Telangana", nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    daily_budget_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=300.0, nullable=False)
    monthly_grocery_budget_inr: Mapped[float] = mapped_column(
        Numeric(10, 2), default=9000.0, nullable=False
    )
    default_servings: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    preferred_cuisines: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    kitchen_notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("daily_budget_inr >= 0", name="ck_household_daily_budget_nonneg"),
        CheckConstraint("default_servings >= 1", name="ck_household_servings_pos"),
    )

    owner: Mapped["User"] = relationship(back_populates="households")
    members: Mapped[list["HouseholdMember"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    pantry_items: Mapped[list["PantryInventory"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    meal_plans: Mapped[list["MealPlan"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    grocery_lists: Mapped[list["GroceryList"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    grocery_purchases: Mapped[list["GroceryPurchase"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    waste_records: Mapped[list["FoodWasteRecord"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    cooking_sessions: Mapped[list["CookingSession"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    ai_conversations: Mapped[list["AIConversation"]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )


class HouseholdMember(Base):
    __tablename__ = "household_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    age_group: Mapped[str] = mapped_column(String(40), default="adult", nullable=False)
    diet_type: Mapped[str] = mapped_column(String(40), default="vegetarian", nullable=False)
    spice_tolerance: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    food_preferences: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    preferred_cuisines: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    nutrition_goals: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    calorie_target: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    household: Mapped["Household"] = relationship(back_populates="members")
    dietary_preferences: Mapped[list["DietaryPreference"]] = relationship(
        back_populates="member", cascade="all, delete-orphan"
    )
    allergens: Mapped[list["Allergen"]] = relationship(
        back_populates="member", cascade="all, delete-orphan"
    )


class DietaryPreference(Base):
    __tablename__ = "dietary_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("household_members.id", ondelete="CASCADE"), nullable=False, index=True
    )
    preference_name: Mapped[str] = mapped_column(String(80), nullable=False)
    preference_type: Mapped[str] = mapped_column(String(40), default="restriction", nullable=False)
    strictness: Mapped[str] = mapped_column(String(30), default="strict", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    __table_args__ = (
        UniqueConstraint("member_id", "preference_name", name="uq_member_dietary_pref"),
    )

    member: Mapped["HouseholdMember"] = relationship(back_populates="dietary_preferences")


class Allergen(Base):
    __tablename__ = "allergens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("household_members.id", ondelete="CASCADE"), nullable=False, index=True
    )
    allergen_name: Mapped[str] = mapped_column(String(80), nullable=False)
    severity: Mapped[str] = mapped_column(String(30), default="severe", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    __table_args__ = (
        UniqueConstraint("member_id", "allergen_name", name="uq_member_allergen"),
    )

    member: Mapped["HouseholdMember"] = relationship(back_populates="allergens")
