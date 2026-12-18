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
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    household_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("households.id", ondelete="CASCADE"), nullable=True, index=True
    )  # NULL => built-in BHOJAN curated Indian culinary knowledge base
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    region: Mapped[str] = mapped_column(String(80), default="Pan-Indian", nullable=False, index=True)
    cuisine_type: Mapped[str] = mapped_column(String(80), default="Indian", nullable=False)
    meal_type: Mapped[str] = mapped_column(String(40), default="lunch", nullable=False, index=True)
    cooking_method: Mapped[str] = mapped_column(String(80), default="stovetop", nullable=False)
    is_vegetarian: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_vegan: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    prep_time_mins: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    cook_time_mins: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    base_servings: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(30), default="easy", nullable=False)
    dietary_tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    allergen_tags: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    culinary_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_type: Mapped[str] = mapped_column(String(40), default="curated", nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    embedding_vector: Mapped[list[float]] = mapped_column(JSONB, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("base_servings >= 1", name="ck_recipe_servings_pos"),
        CheckConstraint("prep_time_mins >= 0 AND cook_time_mins >= 0", name="ck_recipe_time_nonneg"),
    )

    ingredients: Mapped[list["RecipeIngredient"]] = relationship(
        back_populates="recipe", cascade="all, delete-orphan"
    )
    instructions: Mapped[list["RecipeInstruction"]] = relationship(
        back_populates="recipe",
        order_by="RecipeInstruction.step_number",
        cascade="all, delete-orphan",
    )
    nutrition: Mapped[Optional["NutritionInfo"]] = relationship(
        back_populates="recipe",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="NutritionInfo.recipe_id",
    )


class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    ingredient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="g", nullable=False)
    preparation_note: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    substitute_suggestions: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="ingredients")
    ingredient: Mapped[Optional["Ingredient"]] = relationship(back_populates="recipe_links")


class RecipeInstruction(Base):
    __tablename__ = "recipe_instructions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    instruction_text: Mapped[str] = mapped_column(Text, nullable=False)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timer_label: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    copilot_tip: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    recipe: Mapped["Recipe"] = relationship(back_populates="instructions")


class NutritionInfo(Base):
    __tablename__ = "nutrition_info"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), unique=True, nullable=True, index=True
    )
    ingredient_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingredients.id", ondelete="CASCADE"), unique=True, nullable=True, index=True
    )
    basis: Mapped[str] = mapped_column(
        String(30), default="per_serving", nullable=False
    )  # per_serving or per_100g
    calories_kcal: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    protein_g: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    fat_g: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    fiber_g: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    sugar_g: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    sodium_mg: Mapped[float] = mapped_column(Numeric(10, 2), default=0.0, nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(160),
        default="IFCT / ICMR-NIN Indian Food Composition Tables & USDA Reference Estimates",
        nullable=False,
    )
    is_estimated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assumptions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    recipe: Mapped[Optional["Recipe"]] = relationship(
        back_populates="nutrition", foreign_keys=[recipe_id]
    )
