from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Ingredient(Base):
    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    canonical_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(60), default="pantry", nullable=False, index=True)
    default_unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    avg_cost_per_base_unit_inr: Mapped[float] = mapped_column(
        Numeric(10, 4), default=0.1, nullable=False
    )  # INR per g / ml / pcs depending on default_unit
    typical_shelf_life_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    regional_names: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    allergen_tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    dietary_flags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    substitutes: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    embedding_vector: Mapped[list[float]] = mapped_column(JSONB, default=list, nullable=False)
    is_perishable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    pantry_entries: Mapped[list["PantryInventory"]] = relationship(back_populates="ingredient")
    recipe_links: Mapped[list["RecipeIngredient"]] = relationship(back_populates="ingredient")


class PantryInventory(Base):
    __tablename__ = "pantry_inventory"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="pantry", nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(12, 3), default=0.0, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    min_stock_threshold: Mapped[float] = mapped_column(Numeric(12, 3), default=100.0, nullable=False)
    purchase_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    estimated_freshness_score: Mapped[int] = mapped_column(
        Integer, default=90, nullable=False
    )  # 0-100 estimated score, explicitly distinct from actual_expiry_date
    freshness_basis: Mapped[str] = mapped_column(
        String(120), default="estimated_from_purchase_and_category", nullable=False
    )
    storage_location: Mapped[str] = mapped_column(String(60), default="pantry_shelf", nullable=False)
    purchase_price_inr: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_pantry_qty_nonneg"),
        CheckConstraint(
            "estimated_freshness_score >= 0 AND estimated_freshness_score <= 100",
            name="ck_pantry_freshness_range",
        ),
        Index("ix_pantry_household_expiry", "household_id", "actual_expiry_date"),
    )

    household: Mapped["Household"] = relationship(back_populates="pantry_items")
    ingredient: Mapped[Optional["Ingredient"]] = relationship(back_populates="pantry_entries")
    transactions: Mapped[list["InventoryTransaction"]] = relationship(
        back_populates="pantry_item", cascade="all, delete-orphan"
    )


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[int] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pantry_item_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("pantry_inventory.id", ondelete="SET NULL"), nullable=True, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    transaction_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # add, consume, adjust, discard, purchase
    quantity_delta: Mapped[float] = mapped_column(Numeric(12, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    estimated_value_inr: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    pantry_item: Mapped[Optional["PantryInventory"]] = relationship(back_populates="transactions")
