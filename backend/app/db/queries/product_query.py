from dataclasses import dataclass
from enum import Enum

from app.schemas.filter import NumberFilter
from app.schemas.sort import SortOrder


class ProductSortColumn(str, Enum):
    NAME = "name"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"
    SHELF_LIFE = "shelf_life"


@dataclass(frozen=True)
class ProductQuery:
    id: int | None = None
    id_ml: int | None = None
    calories: NumberFilter | None = None
    protein: NumberFilter | None = None
    carbs: NumberFilter | None = None
    fat: NumberFilter | None = None
    average_size: NumberFilter | None = None
    shelf_life: NumberFilter | None = None
    sort_by: ProductSortColumn | None = None
    sort_order: SortOrder = SortOrder.ASC
