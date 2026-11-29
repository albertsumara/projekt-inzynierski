from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from app.db.models.product_db import MeasurementType
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.models.users_meals_products_db import UsersMealsProductsDb
from app.db.models.users_products_db import UsersProductsDb


@dataclass(frozen=True)
class ProductConsumption:
    product_id: int
    measurement_type: MeasurementType
    required: Decimal
    consumed: Decimal

    @property
    def missing(self) -> Decimal:
        return self.required - self.consumed


@dataclass
class ConsumptionResult:
    consumptions: list[ProductConsumption] = field(default_factory=list)
    records: list[UsersMealsProductsDb] = field(default_factory=list)
    exhausted_products: list[UsersProductsDb] = field(default_factory=list)


class ProductsConsumptionServiceInterface(ABC):
    @abstractmethod
    def consume_products_for_meal(
        self,
        recipe_products: Iterable[RecipesProductsDb],
        users_products: Iterable[UsersProductsDb],
        meal_quantity: Decimal,
    ) -> ConsumptionResult:
        pass

    @abstractmethod
    def restore_consumed_products(
        self,
        records: Iterable[UsersMealsProductsDb],
        existing_products: Mapping[int, UsersProductsDb],
        user_id: int,
    ) -> list[UsersProductsDb]:
        pass
