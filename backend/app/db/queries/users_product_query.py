from dataclasses import dataclass
from enum import Enum

from app.db.models.users_products_db import UsersProductsDb
from app.schemas.filter import NumberFilter
from app.schemas.sort import SortOrder


class UsersProductSortColumn(str, Enum):
    SHELF_LIFE_LEFT = "shelf_life_left"
    CREATED_AT = "created_at"
    QUANTITY = "quantity"
    QUANTITY_MEASUREMENT = "quantity_measurement"
    TOTAL_MEASUREMENT = "total_measurement"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"


@dataclass(frozen=True)
class UsersProductQuery:
    user_id: int
    id: int | None = None
    name: str | None = None
    shelf_life_left: NumberFilter | None = None
    quantity: NumberFilter | None = None
    calories: NumberFilter | None = None
    protein: NumberFilter | None = None
    carbs: NumberFilter | None = None
    fat: NumberFilter | None = None
    sort_by: UsersProductSortColumn | None = None
    sort_order: SortOrder = SortOrder.ASC


@dataclass(frozen=True)
class UsersProductListItem:
    users_product: UsersProductsDb
    shelf_life_left: int
    quantity: float
    quantity_measurement: float
    total_measurement: float
