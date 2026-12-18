from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    preferences: Mapped[Optional["UserPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    households: Mapped[list["Household"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    ai_conversations: Mapped[list["AIConversation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    default_currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(30), default="en", nullable=False)
    preferred_cuisines: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    daily_calorie_target: Mapped[int] = mapped_column(Integer, default=2000, nullable=False)
    daily_protein_target_g: Mapped[float] = mapped_column(Numeric(8, 2), default=60.0, nullable=False)
    default_cooking_time_mins: Mapped[int] = mapped_column(Integer, default=35, nullable=False)
    measurement_system: Mapped[str] = mapped_column(String(20), default="metric_indian", nullable=False)
    ammu_tone: Mapped[str] = mapped_column(String(40), default="warm_family", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="preferences")
