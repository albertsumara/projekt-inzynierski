from abc import ABC, abstractmethod

from app.schemas.user.user_meal import (
    AddMealToUserRequest,
    ListUsersMealsRequest,
    ListUsersMealsResponse,
    RemoveUsersMealRequest,
)
from app.schemas.user.user_product import (
    AddProductToUserRequest,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
)
from sqlalchemy.orm import Session


class UserServiceInterface(ABC):
    @abstractmethod
    def list_users_products(
        self,
        user_id: int,
        params: ListUsersProductsRequest,
        db: Session,
    ) -> ListUsersProductsResponse:
        pass

    @abstractmethod
    def add_users_product(
        self,
        user_id: int,
        request: AddProductToUserRequest,
        db: Session,
    ):
        pass

    @abstractmethod
    def add_users_meal(
        self,
        user_id: int,
        request: AddMealToUserRequest,
        db: Session,
    ):
        pass

    @abstractmethod
    def remove_users_product(self, user_id: int, users_product_id: int, db: Session):
        pass

    @abstractmethod
    def remove_users_meal(
        self,
        user_id: int,
        request: RemoveUsersMealRequest,
        db: Session,
    ):
        pass

    @abstractmethod
    def list_users_meals(
        self,
        user_id: int,
        request: ListUsersMealsRequest,
        db: Session,
    ) -> ListUsersMealsResponse:
        pass
