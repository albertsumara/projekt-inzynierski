from datetime import date as Date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.user import (
    AddMealToUserRequest,
    AddProductToUserRequest,
    ListUsersMealsRequest,
    ListUsersMealsResponse,
    ListUsersProductsRequest,
    ListUsersProductsResponse,
    RemoveUsersMealRequest,
    UsersMeal,
)
from app.services.interfaces.user_service_interface import UserServiceInterface
from app.services.user_service import UserService


class UserRouter:
    def __init__(self, service: UserServiceInterface | None = None):
        self.service = service if service is not None else UserService()
        self.router = APIRouter()

        self.router.post("/user/product", status_code=201)(self.add_users_product)
        self.router.post(
            "/user/meal",
            status_code=201,
            response_model=UsersMeal,
        )(self.add_users_meal)
        self.router.get(
            "/user/meals",
            response_model=ListUsersMealsResponse,
        )(self.list_users_meals)
        self.router.post(
            "/user/products",
            response_model=ListUsersProductsResponse,
        )(self.list_users_products)
        self.router.delete(
            "/user/product/{users_product_id}",
            status_code=204,
        )(self.remove_users_product)
        self.router.delete(
            "/user/meal/{users_meal_id}",
            status_code=204,
        )(self.remove_users_meal)

    def add_users_product(
        self,
        db: Annotated[Session, Depends(get_db)],
        request: AddProductToUserRequest,
    ):
        return self.service.add_users_product(request, db)

    def list_users_products(
        self,
        db: Annotated[Session, Depends(get_db)],
        params: ListUsersProductsRequest,
    ):
        return self.service.list_users_products(params, db)

    def remove_users_product(
        self,
        users_product_id: int,
        db: Annotated[Session, Depends(get_db)],
    ):
        return self.service.remove_users_product(users_product_id, db)

    def add_users_meal(
        self,
        request: AddMealToUserRequest,
        db: Annotated[Session, Depends(get_db)],
    ):
        return self.service.add_users_meal(request, db)

    def remove_users_meal(
        self,
        users_meal_id: int,
        db: Annotated[Session, Depends(get_db)],
        restore_products: bool = True,
    ):
        request = RemoveUsersMealRequest(
            users_meal_id=users_meal_id,
            restore_products=restore_products,
        )
        return self.service.remove_users_meal(request, db)

    def list_users_meals(
        self,
        user_id: int,
        date: Date,
        db: Annotated[Session, Depends(get_db)],
    ):
        request = ListUsersMealsRequest(user_id=user_id, date=date)
        return self.service.list_users_meals(request, db)

    def get_router(self) -> APIRouter:
        return self.router
