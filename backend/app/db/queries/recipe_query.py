from dataclasses import dataclass
from enum import Enum

from app.db.models.recipe_db import RecipeDb, RecipeDifficulty
from app.schemas.filter import NumberFilter
from app.schemas.sort import SortOrder


class RecipeSortColumn(str, Enum):
    NAME = "name"
    TIME = "time"
    DIFFICULTY = "difficulty"
    PRODUCTS_COUNT = "products_count"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"
    TOTAL_WEIGHT = "total_weight"
    OWNED_PRODUCTS_COUNT = "owned_products_count"


@dataclass(frozen=True)
class RecipeQuery:
    user_id: int | None = None
    id: int | None = None
    name: str | None = None
    time: NumberFilter | None = None
    difficulties: tuple[RecipeDifficulty, ...] = ()
    is_vegetarian: bool | None = None
    is_gluten_free: bool | None = None
    products_count: NumberFilter | None = None
    product_ids: frozenset[int] = frozenset()
    match_all_products: bool = False
    calories: NumberFilter | None = None
    protein: NumberFilter | None = None
    carbs: NumberFilter | None = None
    fat: NumberFilter | None = None
    sort_by: RecipeSortColumn | None = None
    sort_order: SortOrder = SortOrder.ASC


@dataclass(frozen=True)
class RecipeListItem:
    recipe: RecipeDb
    calories: float
    protein: float
    carbs: float
    fat: float
    owned_product_ids: list[int] | None = None
