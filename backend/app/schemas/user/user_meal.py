from datetime import date as Date
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common.measurement import MeasurementUnit


class AddMealToUserRequest(BaseModel):
    user_id: int | None = None
    recipe_id: int
    quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    consume_products: bool = False


class ListUsersMealsRequest(BaseModel):
    user_id: int
    date: Date


class RemoveUsersMealRequest(BaseModel):
    users_meal_id: int
    restore_products: bool = True


class ConsumedProduct(BaseModel):
    product_id: int
    unit: MeasurementUnit
    required_amount: float
    consumed_amount: float
    missing_amount: float


class UsersMeal(BaseModel):
    id: int
    user_id: int
    recipe_id: int
    quantity: float
    created_at: datetime
    consumed_products: list[ConsumedProduct] | None = None


class ListUsersMealsResponse(BaseModel):
    users_meals: list[UsersMeal]


class UsersMealSeed(BaseModel):
    user_name: str
    recipe_name: str
    quantity: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    days_ago: int = Field(default=0, ge=0)
