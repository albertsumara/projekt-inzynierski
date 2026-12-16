from decimal import Decimal

from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError
from sqlalchemy.orm import Session

from app.db.repositories.product_repository import get_product_by_id
from app.db.repositories.recipe_repository import get_recipe_products
from app.db.repositories.user_goal_repository import get_active_users_goal
from app.db.repositories.user_repository import (
    add_users_meal,
    add_users_product,
    delete_users_meal,
    delete_users_product,
    get_user_by_id,
    get_users_meal_by_id,
    get_users_products_by_ids,
    get_users_products_by_product_ids,
    list_users_meals,
    list_users_products,
)
from app.errors.product_errors import ProductNotFoundError
from app.errors.recipe_errors import RecipeNotFoundError
from app.errors.user_errors import (
    UserDbError,
    UserNotFoundError,
    UsersGoalNotFoundError,
    UsersMealNotFoundError,
    UsersProductNotFoundError,
)
from app.mappers import UserMapper
from app.schemas.user.user_meal import (
    AddMealToUserRequest,
    ListUsersMealsRequest,
    ListUsersMealsResponse,
    RemoveUsersMealRequest,
    UsersMeal,
)
from app.schemas.user.user_product import (
    AddProductToUserRequest,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
)
from app.services.interfaces.products_consumption_service_interface import (
    ProductsConsumptionServiceInterface,
)
from app.services.interfaces.user_service_interface import UserServiceInterface
from app.services.products_consumption_service import ProductsConsumptionService
from app.utils.database import raise_for_constraint


class UserService(UserServiceInterface):
    def __init__(
        self,
        consumption_service: ProductsConsumptionServiceInterface | None = None,
    ):
        self.consumption_service = (
            consumption_service
            if consumption_service is not None
            else ProductsConsumptionService()
        )

    @staticmethod
    def list_users_products(
        user_id: int,
        params: ListUsersProductsRequest,
        db: Session,
    ) -> ListUsersProductsResponse:
        query = UserMapper.to_users_product_query(user_id, params)
        items = list_users_products(db, query)
        return UserMapper.to_list_users_products_response(items)

    @staticmethod
    def add_users_product(user_id: int, request: AddProductToUserRequest, db: Session):
        product = get_product_by_id(db, request.product_id)
        if product is None:
            raise ProductNotFoundError("Product not found.")

        new_product_to_user = UserMapper.to_add_users_product(
            user_id,
            request,
            default_unit_measurement=product.ingredients.average_size,
        )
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
    def remove_users_product(user_id: int, users_product_id: int, db: Session):
        # Another user's entry is not found, so it gives the same 404 as a missing one.
        if not delete_users_product(db, user_id, users_product_id):
            raise UsersProductNotFoundError("User's product not found.")

    def add_users_meal(
        self,
        user_id: int,
        request: AddMealToUserRequest,
        db: Session,
    ) -> UsersMeal:
        self._require_goal(db, user_id)
        new_meal_to_user = UserMapper.to_add_users_meal(user_id, request)

        consumption = None
        if request.consume_products:
            recipe_products = get_recipe_products(db, request.recipe_id)
            users_products = get_users_products_by_product_ids(
                db,
                user_id,
                {recipe_product.product_id for recipe_product in recipe_products},
            )
            consumption = self.consumption_service.consume_products_for_meal(
                recipe_products,
                users_products,
                meal_quantity=request.quantity or Decimal(1),
            )
            new_meal_to_user.consumed_products = consumption.records

        try:
            users_meal = add_users_meal(
                db,
                new_meal_to_user,
                consumption.exhausted_products if consumption else (),
            )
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
        return UserMapper.to_users_meal(
            users_meal,
            consumption.consumptions if consumption else None,
        )

    @staticmethod
    def list_users_meals(
        user_id: int,
        request: ListUsersMealsRequest,
        db: Session,
    ) -> ListUsersMealsResponse:
        rows = list_users_meals(db, user_id, request.date)
        return UserMapper.to_list_users_meals_response(rows)

    def remove_users_meal(
        self,
        user_id: int,
        request: RemoveUsersMealRequest,
        db: Session,
    ):
        # Another user's meal is not found, so it gives the same 404 as a missing one.
        users_meal = get_users_meal_by_id(db, user_id, request.users_meal_id)
        if users_meal is None:
            raise UsersMealNotFoundError("User's meal not found.")

        recreated_products = []
        if request.restore_products and users_meal.consumed_products:
            existing_products = {
                users_product.id: users_product
                for users_product in get_users_products_by_ids(
                    db,
                    {
                        record.users_product_id
                        for record in users_meal.consumed_products
                        if record.users_product_id is not None
                    },
                )
            }
            recreated_products = self.consumption_service.restore_consumed_products(
                users_meal.consumed_products,
                existing_products,
                users_meal.user_id,
            )

        delete_users_meal(db, users_meal, recreated_products)

    @staticmethod
    def _require_goal(db: Session, user_id: int) -> None:
        """Meals can only be added once the user has set a nutrition goal."""
        if get_user_by_id(db, user_id) is None:
            raise UserNotFoundError("User not found.")
        if get_active_users_goal(db, user_id) is None:
            raise UsersGoalNotFoundError(
                "User's goal not found. Set a goal before adding meals."
            )
