from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    text,
)
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base_db import Base


class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


class GoalType(str, Enum):
    LOSE = "lose"
    MAINTAIN = "maintain"
    GAIN = "gain"


ACTIVE_GOAL_INDEX = "users_goals_one_active_per_user"


class UsersGoalsDb(Base):
    __tablename__ = "users_goals"
    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="users_goals_weight_kg_positive"),
        CheckConstraint(
            "target_weight_kg IS NULL OR target_weight_kg > 0",
            name="users_goals_target_weight_kg_positive",
        ),
        CheckConstraint("calories > 0", name="users_goals_calories_positive"),
        CheckConstraint("protein >= 0", name="users_goals_protein_not_negative"),
        CheckConstraint("fat >= 0", name="users_goals_fat_not_negative"),
        CheckConstraint("carbs >= 0", name="users_goals_carbs_not_negative"),
        Index(
            ACTIVE_GOAL_INDEX,
            "id_user",
            unique=True,
            postgresql_where=text("valid_to IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        "id_user", Integer, ForeignKey("users.id"), nullable=False
    )
    goal_type: Mapped[GoalType] = mapped_column(
        SqlEnum(GoalType, name="goal_type"),
        nullable=False,
    )
    activity_level: Mapped[ActivityLevel] = mapped_column(
        SqlEnum(ActivityLevel, name="activity_level"),
        nullable=False,
    )
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    target_weight_kg: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    calories: Mapped[int] = mapped_column(Integer, nullable=False)
    protein: Mapped[int] = mapped_column(Integer, nullable=False)
    fat: Mapped[int] = mapped_column(Integer, nullable=False)
    carbs: Mapped[int] = mapped_column(Integer, nullable=False)
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    valid_to: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["UserDb"] = relationship(back_populates="users_goals")


from .user_db import UserDb
