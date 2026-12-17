from typing import List, Optional

from sqlalchemy import Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base_db import Base

USERS_NAME_LOWER_KEY = "users_name_lower_key"


class UserDb(Base):
    __tablename__ = "users"
    __table_args__ = (
        # Usernames are unique case-insensitively ("test_name" and "Test_Name" are one name).
        Index(USERS_NAME_LOWER_KEY, text("lower(name)"), unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)

    users_products: Mapped[List["UsersProductsDb"]] = relationship(
        back_populates="user"
    )
    users_meals: Mapped[List["UsersMealsDb"]] = relationship(back_populates="user")
    users_profile: Mapped[Optional["UsersProfilesDb"]] = relationship(
        back_populates="user",
        uselist=False,
    )
    users_goals: Mapped[List["UsersGoalsDb"]] = relationship(back_populates="user")
    users_weights: Mapped[List["UsersWeightsDb"]] = relationship(back_populates="user")


from .users_goals_db import UsersGoalsDb
from .users_meals_db import UsersMealsDb
from .users_products_db import UsersProductsDb
from .users_profiles_db import UsersProfilesDb
from .users_weights_db import UsersWeightsDb
