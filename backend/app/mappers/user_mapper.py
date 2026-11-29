from collections.abc import Iterable
from decimal import Decimal

from app.db.models import UserDb, UsersProductsDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.queries.users_product_query import (
    UsersProductListItem,
    UsersProductQuery,
    UsersProductSortColumn,
)
from app.schemas.sort import SortOrder
from app.schemas.user import (
    AddMealToUserRequest,
    AddProductToUserRequest,
    ListUsersMealsResponse,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
    UsersMeal,
    UsersProduct,
    UsersProductsFilters,
)


class UserMapper:
    @staticmethod
    def to_create_user(data) -> UserDb:
        return UserDb(name=data.name)

    @staticmethod
    def to_add_users_product(request: AddProductToUserRequest):
        return UsersProductsDb(
            user_id=request.user_id,
            product_id=request.product_id,
            quantity=request.quantity,
            quantity_measurement=request.quantity_measurement,
        )

    @staticmethod
    def to_add_users_meal(request: AddMealToUserRequest):
        users_meal = UsersMealsDb(
            user_id=request.user_id,
            recipe_id=request.recipe_id,
        )
        if request.quantity is not None:
            users_meal.quantity = Decimal(str(request.quantity))
        return users_meal

    @staticmethod
    def to_users_meal(users_meal: UsersMealsDb) -> UsersMeal:
        return UsersMeal(
            id=users_meal.id,
            user_id=users_meal.user_id,
            recipe_id=users_meal.recipe_id,
            quantity=float(users_meal.quantity),
            created_at=users_meal.created_at,
        )

    @staticmethod
    def to_list_users_meals_response(
        users_meals: list[UsersMealsDb],
    ) -> ListUsersMealsResponse:
        return ListUsersMealsResponse(
            users_meals=[UserMapper.to_users_meal(meal) for meal in users_meals]
        )

    @staticmethod
    def to_users_product_query(request: ListUsersProductsRequest) -> UsersProductQuery:
        filters = request.filters or UsersProductsFilters()
        sort = request.sort

        return UsersProductQuery(
            user_id=request.user_id,
            id=filters.id,
            name=filters.name,
            shelf_life_left=filters.shelf_life_left,
            quantity=filters.quantity,
            calories=filters.calories,
            protein=filters.protein,
            carbs=filters.carbs,
            fat=filters.fat,
            sort_by=UsersProductSortColumn(sort.field.value) if sort else None,
            sort_order=sort.order if sort else SortOrder.ASC,
        )

    @staticmethod
    def to_users_product(data: UsersProductListItem) -> UsersProduct:
        return UsersProduct(
            id=data.users_product.id,
            product_id=data.users_product.product_id,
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
