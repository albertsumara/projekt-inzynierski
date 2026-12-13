from datetime import date as Date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.user_db import UserDb
from app.schemas.user.user_goal import (
    GetUsersGoalRequest,
    SetUsersGoalRequest,
    UsersGoal,
    UsersGoalProposal,
    UsersGoalProposalRequest,
)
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
from app.schemas.user.user_profile import SetUsersProfileRequest, UsersProfile
from app.schemas.user.user_summary import GetUsersSummaryRequest, UsersSummaryResponse
from app.schemas.user.user_weight import (
    AddUsersWeightRequest,
    EditUsersWeightRequest,
    UsersProgressResponse,
    UsersWeight,
)
from app.services.auth_service import get_current_user
from app.services.interfaces.user_goal_service_interface import (
    UserGoalServiceInterface,
)
from app.services.interfaces.user_service_interface import UserServiceInterface
from app.services.user_goal_service import UserGoalService
from app.services.user_service import UserService


class UserRouter:
    def __init__(
        self,
        service: UserServiceInterface | None = None,
        goal_service: UserGoalServiceInterface | None = None,
    ):
        self.service = service if service is not None else UserService()
        self.goal_service = (
            goal_service if goal_service is not None else UserGoalService()
        )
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
        self.router.put(
            "/user/profile",
            response_model=UsersProfile,
        )(self.set_users_profile)
        self.router.get(
            "/user/profile",
            response_model=UsersProfile,
        )(self.get_users_profile)
        self.router.post(
            "/user/goal/proposal",
            response_model=UsersGoalProposal,
        )(self.propose_users_goal)
        self.router.post(
            "/user/goal",
            status_code=201,
            response_model=UsersGoal,
        )(self.set_users_goal)
        self.router.get(
            "/user/goal",
            response_model=UsersGoal,
        )(self.get_users_goal)
        self.router.post(
            "/user/weight",
            status_code=201,
            response_model=UsersWeight,
        )(self.add_users_weight)
        self.router.put(
            "/user/weight/{users_weight_id}",
            response_model=UsersWeight,
        )(self.edit_users_weight)
        self.router.delete(
            "/user/weight/{users_weight_id}",
            status_code=204,
        )(self.remove_users_weight)
        self.router.get(
            "/user/progress",
            response_model=UsersProgressResponse,
        )(self.get_users_progress)
        self.router.get(
            "/user/summary",
            response_model=UsersSummaryResponse,
        )(self.get_users_summary)

    def add_users_product(
        self,
        db: Annotated[Session, Depends(get_db)],
        request: AddProductToUserRequest,
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.service.add_users_product(request, db)

    def list_users_products(
        self,
        db: Annotated[Session, Depends(get_db)],
        params: ListUsersProductsRequest,
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        params.user_id = current_user.id
        return self.service.list_users_products(params, db)

    def remove_users_product(
        self,
        users_product_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        return self.service.remove_users_product(users_product_id, db)

    def add_users_meal(
        self,
        request: AddMealToUserRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.service.add_users_meal(request, db)

    def remove_users_meal(
        self,
        users_meal_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
        restore_products: bool = True,
    ):
        request = RemoveUsersMealRequest(
            users_meal_id=users_meal_id,
            restore_products=restore_products,
        )
        return self.service.remove_users_meal(request, db)

    def list_users_meals(
        self,
        date: Date,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request = ListUsersMealsRequest(user_id=current_user.id, date=date)
        return self.service.list_users_meals(request, db)

    def set_users_profile(
        self,
        request: SetUsersProfileRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.goal_service.set_users_profile(request, db)

    def get_users_profile(
        self,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        return self.goal_service.get_users_profile(current_user.id, db)

    def propose_users_goal(
        self,
        request: UsersGoalProposalRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.goal_service.propose_users_goal(request, db)

    def set_users_goal(
        self,
        request: SetUsersGoalRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.goal_service.set_users_goal(request, db)

    def get_users_goal(
        self,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
        date: Date | None = None,
    ):
        request = GetUsersGoalRequest(user_id=current_user.id, date=date)
        return self.goal_service.get_users_goal(request, db)

    def add_users_weight(
        self,
        request: AddUsersWeightRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        request.user_id = current_user.id
        return self.goal_service.add_users_weight(request, db)

    def edit_users_weight(
        self,
        users_weight_id: int,
        request: EditUsersWeightRequest,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        return self.goal_service.edit_users_weight(users_weight_id, request, db)

    def remove_users_weight(
        self,
        users_weight_id: int,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        self.goal_service.remove_users_weight(users_weight_id, db)

    def get_users_progress(
        self,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        return self.goal_service.get_users_progress(current_user.id, db)

    def get_users_summary(
        self,
        date_from: Date,
        db: Annotated[Session, Depends(get_db)],
        current_user: Annotated[UserDb, Depends(get_current_user)],
        date_to: Date | None = None,
    ):
        request = GetUsersSummaryRequest(
            user_id=current_user.id,
            date_from=date_from,
            date_to=date_to,
        )
        return self.goal_service.get_users_summary(request, db)

    def get_router(self) -> APIRouter:
        return self.router