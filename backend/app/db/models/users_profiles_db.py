from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
)
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base_db import Base


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class UsersProfilesDb(Base):
    __tablename__ = "users_profiles"
    __table_args__ = (
        CheckConstraint("height_cm > 0", name="users_profiles_height_cm_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        "id_user", Integer, ForeignKey("users.id"), nullable=False, unique=True
    )
    gender: Mapped[Gender] = mapped_column(
        SqlEnum(Gender, name="gender"),
        nullable=False,
    )
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    height_cm: Mapped[Decimal] = mapped_column(Numeric(4, 1), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped["UserDb"] = relationship(back_populates="users_profile")


from .user_db import UserDb
