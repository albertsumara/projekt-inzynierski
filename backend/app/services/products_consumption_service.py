import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.db.models.product_db import MeasurementType, ProductDb
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.models.users_meals_products_db import UsersMealsProductsDb
from app.db.models.users_products_db import UsersProductsDb
from app.services.interfaces.products_consumption_service_interface import (
    ConsumptionResult,
    ProductConsumption,
    ProductsConsumptionServiceInterface,
)

AMOUNT_PRECISION = Decimal("0.01")


@dataclass(frozen=True)
class _Requirement:
    product: ProductDb
    amount: Decimal


class ProductsConsumptionService(ProductsConsumptionServiceInterface):
    def consume_products_for_meal(
        self,
        recipe_products: Iterable[RecipesProductsDb],
        users_products: Iterable[UsersProductsDb],
        meal_quantity: Decimal,
    ) -> ConsumptionResult:
        requirements = self._requirements(recipe_products, meal_quantity)

        stock: dict[int, list[UsersProductsDb]] = defaultdict(list)
        for users_product in sorted(users_products, key=lambda p: (p.created_at, p.id)):
            stock[users_product.product_id].append(users_product)

        result = ConsumptionResult()
        for product_id, requirement in requirements.items():
            countable = self._is_countable(requirement.product)
            remaining_need = requirement.amount

            for users_product in stock.get(product_id, []):
                if remaining_need <= 0:
                    break

                available = self._available_amount(users_product, countable)
                taken = min(available, remaining_need)
                remaining_need -= taken

                if countable:
                    left = available - min(available, self._round_up_to_half(taken))
                else:
                    left = available - taken

                result.records.append(
                    UsersMealsProductsDb(
                        product_id=product_id,
                        users_product_id=users_product.id if left > 0 else None,
                        consumed_amount=self._round(taken),
                        users_product_quantity_measurement=(
                            users_product.quantity_measurement
                        ),
                        users_product_created_at=users_product.created_at,
                    )
                )

                if left <= 0:
                    result.exhausted_products.append(users_product)
                else:
                    self._set_available_amount(users_product, left, countable)

            result.consumptions.append(
                ProductConsumption(
                    product_id=product_id,
                    measurement_type=requirement.product.measurement_type,
                    required=requirement.amount,
                    consumed=self._round(requirement.amount - remaining_need),
                )
            )

        return result

    def restore_consumed_products(
        self,
        records: Iterable[UsersMealsProductsDb],
        existing_products: Mapping[int, UsersProductsDb],
        user_id: int,
    ) -> list[UsersProductsDb]:
        recreated: list[UsersProductsDb] = []
        for record in records:
            countable = self._is_countable(record.product)
            users_product = None
            if record.users_product_id is not None:
                users_product = existing_products.get(record.users_product_id)

            if users_product is None:
                users_product = UsersProductsDb(
                    user_id=user_id,
                    total_measurement=Decimal(0),
                    quantity_measurement=record.users_product_quantity_measurement,
                    created_at=record.users_product_created_at,
                )
                users_product.product = record.product
                recreated.append(users_product)

            current = self._available_amount(users_product, countable)
            self._set_available_amount(
                users_product, current + Decimal(record.consumed_amount), countable
            )

        return recreated

    @classmethod
    def _requirements(
        cls,
        recipe_products: Iterable[RecipesProductsDb],
        meal_quantity: Decimal,
    ) -> dict[int, _Requirement]:
        amounts: dict[int, Decimal] = defaultdict(Decimal)
        products: dict[int, ProductDb] = {}
        for recipe_product in recipe_products:
            products[recipe_product.product_id] = recipe_product.product
            amount = Decimal(recipe_product.quantity) * meal_quantity
            if not cls._is_countable(recipe_product.product):
                amount *= Decimal(recipe_product.quantity_measurement)
            amounts[recipe_product.product_id] += amount

        return {
            product_id: _Requirement(products[product_id], cls._round(amount))
            for product_id, amount in amounts.items()
        }

    @staticmethod
    def _is_countable(product: ProductDb) -> bool:
        return product.measurement_type == MeasurementType.COUNTABLE

    @staticmethod
    def _available_amount(users_product: UsersProductsDb, countable: bool) -> Decimal:
        """Pieces for countable products, g / ml otherwise."""
        total = Decimal(users_product.total_measurement)
        if countable:
            return total / Decimal(users_product.quantity_measurement)
        return total

    @classmethod
    def _set_available_amount(
        cls,
        users_product: UsersProductsDb,
        amount: Decimal,
        countable: bool,
    ) -> None:
        """Stores the new amount: pieces (rounded up to a half) or g / ml."""
        if countable:
            pieces = cls._round_up_to_half(amount)
            amount = pieces * Decimal(users_product.quantity_measurement)
        users_product.total_measurement = cls._round(amount)

    @staticmethod
    def _round(value: Decimal) -> Decimal:
        return value.quantize(AMOUNT_PRECISION, rounding=ROUND_HALF_UP)

    @staticmethod
    def _round_up_to_half(value: Decimal) -> Decimal:
        """Rounds pieces up to the nearest half: 3.4 -> 3.5, 3.7 -> 4."""
        return Decimal(math.ceil(value * 2)) / 2
