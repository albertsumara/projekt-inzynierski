from typing import List, Optional

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base_db import Base


class UserDb(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String, nullable=True)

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
