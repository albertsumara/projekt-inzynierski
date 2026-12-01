from enum import Enum

from pydantic import BaseModel

from app.db.models.product_db import MeasurementType
from app.schemas.common.filter import NumberFilter
from app.schemas.common.sort import SortOrder
from app.schemas.product.ingredients import Ingredients


class Product(BaseModel):
    id_ml: int
    name: str
    measurement_type: MeasurementType = MeasurementType.WEIGHT
    ingredients: Ingredients


class ProductResponse(BaseModel):
    id: int
    id_ml: int
    name: str
    measurement_type: MeasurementType
    ingredients: Ingredients


class ListProductsResponse(BaseModel):
    products: list[ProductResponse]


class AddProductRequest(BaseModel):
    product: Product


class ProductSortField(str, Enum):
    SHELF_LIFE = "shelf_life"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"
    NAME = "name"


class ProductSort(BaseModel):
    field: ProductSortField
    order: SortOrder = SortOrder.ASC


class ProductFilters(BaseModel):
    id: int | None = None
    id_ml: int | None = None
    calories: NumberFilter | None = None
    protein: NumberFilter | None = None
    carbs: NumberFilter | None = None
    fat: NumberFilter | None = None
    average_size: NumberFilter | None = None
    shelf_life: NumberFilter | None = None


class ListProductsRequest(BaseModel):
    filters: ProductFilters | None = None
    sort: ProductSort | None = None
