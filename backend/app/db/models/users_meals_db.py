from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base_db import Base


class UsersMealsDb(Base):
    __tablename__ = "users_meals"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="users_meals_quantity_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        "id_user", Integer, ForeignKey("users.id"), nullable=False
    )
    recipe_id: Mapped[int] = mapped_column(
        "id_recipe", Integer, ForeignKey("recipes.id"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, server_default=text("1")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["UserDb"] = relationship(back_populates="users_meals")

    recipe: Mapped["RecipeDb"] = relationship(back_populates="users_meals")

    consumed_products: Mapped[list["UsersMealsProductsDb"]] = relationship(
        back_populates="users_meal",
        cascade="all, delete-orphan",
    )


from .recipe_db import RecipeDb
from .user_db import UserDb
from .users_meals_products_db import UsersMealsProductsDb
