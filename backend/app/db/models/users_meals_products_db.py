from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base_db import Base


class UsersMealsProductsDb(Base):
    __tablename__ = "users_meals_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    users_meal_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users_meals.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False
    )
    users_product_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users_products.id", ondelete="SET NULL"),
        nullable=True,
    )
    consumed_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    users_product_quantity_measurement: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    users_product_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    users_meal: Mapped["UsersMealsDb"] = relationship(
        back_populates="consumed_products"
    )
    product: Mapped["ProductDb"] = relationship()


from .product_db import ProductDb
from .users_meals_db import UsersMealsDb
