from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipe_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True
    )
    meal_name: Mapped[str] = mapped_column(String(160), nullable=False)
    planned_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    meal_type: Mapped[str] = mapped_column(String(40), default="dinner", nullable=False)
    servings: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    estimated_cost_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="planned", nullable=False
    )  # planned, cooked, skipped
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    household: Mapped["Household"] = relationship(back_populates="meal_plans")
    recipe: Mapped[Optional["Recipe"]] = relationship()


class GroceryList(Base):
    __tablename__ = "grocery_lists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    budget_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=1000.0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    household: Mapped["Household"] = relationship(back_populates="grocery_lists")
    items: Mapped[list["GroceryListItem"]] = relationship(
        back_populates="grocery_list", cascade="all, delete-orphan"
    )


class GroceryListItem(Base):
    __tablename__ = "grocery_list_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    grocery_list_id: Mapped[int] = mapped_column(
        ForeignKey("grocery_lists.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="pantry", nullable=False)
    required_quantity: Mapped[float] = mapped_column(Numeric(12, 3), default=0.0, nullable=False)
    pantry_available_quantity: Mapped[float] = mapped_column(
        Numeric(12, 3), default=0.0, nullable=False
    )
    missing_quantity: Mapped[float] = mapped_column(Numeric(12, 3), default=0.0, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    estimated_cost_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    actual_cost_inr: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    priority: Mapped[str] = mapped_column(
        String(20), default="essential", nullable=False
    )  # essential, recommended, optional
    is_purchased: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    purchased_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    grocery_list: Mapped["GroceryList"] = relationship(back_populates="items")


class GroceryPurchase(Base):
    __tablename__ = "grocery_purchases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="pantry", nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    cost_inr: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    store_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    purchased_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (CheckConstraint("cost_inr >= 0", name="ck_purchase_cost_nonneg"),)

    household: Mapped["Household"] = relationship(back_populates="grocery_purchases")


class FoodWasteRecord(Base):
    __tablename__ = "food_waste_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pantry_item_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("pantry_inventory.id", ondelete="SET NULL"), nullable=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity_wasted: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    reason: Mapped[str] = mapped_column(
        String(80), default="expired", nullable=False
    )  # expired, spoiled, leftover_unused, over_purchased
    estimated_loss_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    was_past_actual_expiry: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    household: Mapped["Household"] = relationship(back_populates="waste_records")


class CookingSession(Base):
    __tablename__ = "cooking_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False
    )
    servings: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    current_step: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="in_progress", nullable=False
    )  # in_progress, completed, paused
    active_timers: Mapped[list[dict]] = mapped_column(JSONB, default=list, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    household: Mapped["Household"] = relationship(back_populates="cooking_sessions")
    recipe: Mapped["Recipe"] = relationship()
