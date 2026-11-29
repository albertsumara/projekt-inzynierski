from datetime import date

from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError
from sqlalchemy.orm import Session

from app.db.repositories.user_repository import (
    add_users_meal,
    add_users_product,
    delete_users_meal,
    delete_users_product,
    list_users_meals,
    list_users_products,
)
from app.errors.product_errors import ProductNotFoundError
from app.errors.recipe_errors import RecipeNotFoundError
from app.errors.user_errors import (
    UserDbError,
    UserNotFoundError,
    UsersMealNotFoundError,
    UsersProductNotFoundError,
)
from app.mappers import UserMapper
from app.schemas.user import (
    AddMealToUserRequest,
    AddProductToUserRequest,
    ListUsersMealsResponse,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
    UsersMeal,
)
from app.services.interfaces.user_service_interface import UserServiceInterface
from app.utils.database import raise_for_constraint


class UserService(UserServiceInterface):
    @staticmethod
    def list_users_products(
        params: ListUsersProductsRequest,
        db: Session,
    ) -> ListUsersProductsResponse:
        query = UserMapper.to_users_product_query(params)
        items = list_users_products(db, query)
        return UserMapper.to_list_users_products_response(items)

    @staticmethod
    def add_users_product(request: AddProductToUserRequest, db: Session):
        new_product_to_user = UserMapper.to_add_users_product(request)
        try:
            return add_users_product(db, new_product_to_user)
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(
                e,
                {"users_products_id_user_fkey": UserNotFoundError},
            )
            raise_for_constraint(
                e,
                {"users_products_id_product_fkey": ProductNotFoundError},
            )
            raise UserDbError("Database error.") from e

    @staticmethod
    def remove_users_product(users_product_id: int, db: Session):
        if not delete_users_product(db, users_product_id):
            raise UsersProductNotFoundError("User's product not found.")

    @staticmethod
    def add_users_meal(request: AddMealToUserRequest, db: Session) -> UsersMeal:
        new_meal_to_user = UserMapper.to_add_users_meal(request)
        try:
            users_meal = add_users_meal(db, new_meal_to_user)
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(
                e,
                {"users_meals_id_user_fkey": UserNotFoundError},
            )
            raise_for_constraint(
                e,
                {"users_meals_id_recipe_fkey": RecipeNotFoundError},
            )
            raise UserDbError("Database error.") from e
        return UserMapper.to_users_meal(users_meal)

    @staticmethod
    def list_users_meals(day: date, db: Session) -> ListUsersMealsResponse:
        rows = list_users_meals(db, day)
        return UserMapper.to_list_users_meals_response(rows)

    @staticmethod
    def remove_users_meal(users_meal_id: int, db: Session):
        if not delete_users_meal(db, users_meal_id):
            raise UsersMealNotFoundError("User's meal not found.")
