from collections.abc import Iterable
from decimal import Decimal

from app.db.models import UserDb, UsersProductsDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.queries.users_product_query import (
    UsersProductListItem,
    UsersProductQuery,
    UsersProductSortColumn,
)
from app.mappers.measurement_mapper import MeasurementMapper
from app.mappers.query_mapper import QueryMapper
from app.schemas.user.auth import AuthUserResponse, RegisterRequest
from app.schemas.user.user_meal import (
    AddMealToUserRequest,
    ConsumedProduct,
    ListUsersMealsResponse,
    UsersMeal,
)
from app.schemas.user.user_product import (
    AddProductToUserRequest,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
    UsersProduct,
    UsersProductsFilters,
)
from app.services.interfaces.products_consumption_service_interface import (
    ProductConsumption,
)


class UserMapper:
    @staticmethod
    def to_user_db(request: RegisterRequest, password_hash: str) -> UserDb:
        return UserDb(name=request.name, password_hash=password_hash)

    @staticmethod
    def to_auth_user_response(user: UserDb) -> AuthUserResponse:
        return AuthUserResponse(id=user.id, name=user.name)

    @staticmethod
    def to_add_users_product(
        user_id: int,
        request: AddProductToUserRequest,
        default_unit_measurement: float,
    ) -> UsersProductsDb:
        unit_measurement = Decimal(
            str(
                request.quantity_measurement
                if request.quantity_measurement is not None
                else default_unit_measurement
            )
        )
        return UsersProductsDb(
            user_id=user_id,
            product_id=request.product_id,
            quantity_measurement=unit_measurement,
            total_measurement=Decimal(request.quantity) * unit_measurement,
        )

    @staticmethod
    def to_add_users_meal(user_id: int, request: AddMealToUserRequest):
        users_meal = UsersMealsDb(
            user_id=user_id,
            recipe_id=request.recipe_id,
        )
        if request.quantity is not None:
            users_meal.quantity = Decimal(str(request.quantity))
        return users_meal

    @staticmethod
    def to_users_meal(
        users_meal: UsersMealsDb,
        consumptions: Iterable[ProductConsumption] | None = None,
    ) -> UsersMeal:
        return UsersMeal(
            id=users_meal.id,
            user_id=users_meal.user_id,
            recipe_id=users_meal.recipe_id,
            quantity=float(users_meal.quantity),
            created_at=users_meal.created_at,
            consumed_products=(
                [UserMapper.to_consumed_product(item) for item in consumptions]
                if consumptions is not None
                else None
            ),
        )

    @staticmethod
    def to_consumed_product(consumption: ProductConsumption) -> ConsumedProduct:
        return ConsumedProduct(
            product_id=consumption.product_id,
            unit=MeasurementMapper.to_unit(consumption.measurement_type),
            required_amount=float(consumption.required),
            consumed_amount=float(consumption.consumed),
            missing_amount=float(consumption.missing),
        )

    @staticmethod
    def to_list_users_meals_response(
        users_meals: list[UsersMealsDb],
    ) -> ListUsersMealsResponse:
        return ListUsersMealsResponse(
            users_meals=[UserMapper.to_users_meal(meal) for meal in users_meals]
        )

    @staticmethod
    def to_users_product_query(
        user_id: int,
        request: ListUsersProductsRequest,
    ) -> UsersProductQuery:
        filters = request.filters or UsersProductsFilters()
        sort = request.sort

        return UsersProductQuery(
            user_id=user_id,
            id=filters.id,
            name=filters.name,
            shelf_life_left=QueryMapper.to_number_filter(filters.shelf_life_left),
            quantity=QueryMapper.to_number_filter(filters.quantity),
            calories=QueryMapper.to_number_filter(filters.calories),
            protein=QueryMapper.to_number_filter(filters.protein),
            carbs=QueryMapper.to_number_filter(filters.carbs),
            fat=QueryMapper.to_number_filter(filters.fat),
            sort_by=UsersProductSortColumn(sort.field.value) if sort else None,
            sort_order=QueryMapper.to_sort_order(sort.order if sort else None),
        )

    @staticmethod
    def to_users_product(data: UsersProductListItem) -> UsersProduct:
        product = data.users_product.product
        return UsersProduct(
            id=data.users_product.id,
            product_id=data.users_product.product_id,
            product_name=product.name,
            measurement=MeasurementMapper.to_unit(product.measurement_type),
            shelf_life_left=data.shelf_life_left,
            quantity=data.quantity,
            quantity_measurement=round(data.quantity_measurement, 2),
            total_measurement=round(data.total_measurement, 2),
        )

    @staticmethod
    def to_list_users_products_response(
        data: Iterable[UsersProductListItem],
    ) -> ListUsersProductsResponse:
        return ListUsersProductsResponse(
            users_products=[UserMapper.to_users_product(item) for item in data]
        )
