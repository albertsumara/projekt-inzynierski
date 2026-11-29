from datetime import date as Date
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.filter import NumberFilter
from app.schemas.measurement import MeasurementUnit
from app.schemas.sort import SortOrder


class AddProductToUserRequest(BaseModel):
    user_id: int
    product_id: int
    quantity: int = Field(default=1, gt=0)
    quantity_measurement: float | None = Field(default=None, gt=0)


class AddMealToUserRequest(BaseModel):
    user_id: int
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


class User(BaseModel):
    name: str


class UsersProductSeed(BaseModel):
    user_name: str
    id_ml: int
    quantity: int = Field(default=1, gt=0)
    quantity_measurement: float | None = Field(default=None, gt=0)


class UsersProductsSortField(str, Enum):
    SHELF_LIFE_LEFT = "shelf_life_left"
    CREATED_AT = "created_at"
    QUANTITY = "quantity"
    QUANTITY_MEASUREMENT = "quantity_measurement"
    TOTAL_MEASUREMENT = "total_measurement"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"


class UsersProductSort(BaseModel):
    field: UsersProductsSortField
    order: SortOrder = SortOrder.ASC


class UsersProductsFilters(BaseModel):
    id: int | None = None
    name: str | None = None
    shelf_life_left: NumberFilter | None = None
    quantity: NumberFilter | None = None
    calories: NumberFilter | None = None
    protein: NumberFilter | None = None
    fat: NumberFilter | None = None
    carbs: NumberFilter | None = None


class UsersProduct(BaseModel):
    id: int
    product_id: int
    product_name: str
    measurement: MeasurementUnit
    shelf_life_left: int
    quantity: float
    quantity_measurement: float
    total_measurement: float


class ListUsersProductsRequest(BaseModel):
    user_id: int
    filters: UsersProductsFilters | None = None
    sort: UsersProductSort | None = None


class ListUsersProductsResponse(BaseModel):
    users_products: list[UsersProduct]
