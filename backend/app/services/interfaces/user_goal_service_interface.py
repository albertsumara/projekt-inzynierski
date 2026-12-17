from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.schemas.user.user_goal import (
    GetUsersGoalRequest,
    SetUsersGoalRequest,
    UsersGoal,
    UsersGoalProposal,
    UsersGoalProposalRequest,
)
from app.schemas.user.user_profile import SetUsersProfileRequest, UsersProfile
from app.schemas.user.user_summary import GetUsersSummaryRequest, UsersSummaryResponse
from app.schemas.user.user_weight import (
    AddUsersWeightRequest,
    EditUsersWeightRequest,
    UsersProgressResponse,
    UsersWeight,
)


class UserGoalServiceInterface(ABC):
    @abstractmethod
    def set_users_profile(
        self,
        user_id: int,
        request: SetUsersProfileRequest,
        db: Session,
    ) -> UsersProfile:
        pass

    @abstractmethod
    def get_users_profile(self, user_id: int, db: Session) -> UsersProfile:
        pass

    @abstractmethod
    def propose_users_goal(
        self,
        user_id: int,
        request: UsersGoalProposalRequest,
        db: Session,
    ) -> UsersGoalProposal:
        pass

    @abstractmethod
    def set_users_goal(
        self,
        user_id: int,
        request: SetUsersGoalRequest,
        db: Session,
    ) -> UsersGoal:
        pass

    @abstractmethod
    def get_users_goal(
        self,
        user_id: int,
        request: GetUsersGoalRequest,
        db: Session,
    ) -> UsersGoal:
        pass

    @abstractmethod
    def add_users_weight(
        self,
        user_id: int,
        request: AddUsersWeightRequest,
        db: Session,
    ) -> UsersWeight:
        pass

    @abstractmethod
    def edit_users_weight(
        self,
        user_id: int,
        users_weight_id: int,
        request: EditUsersWeightRequest,
        db: Session,
    ) -> UsersWeight:
        pass

    @abstractmethod
    def remove_users_weight(
        self,
        user_id: int,
        users_weight_id: int,
        db: Session,
    ) -> None:
        pass

    @abstractmethod
    def get_users_progress(self, user_id: int, db: Session) -> UsersProgressResponse:
        pass

    @abstractmethod
    def get_users_summary(
        self,
        user_id: int,
        request: GetUsersSummaryRequest,
        db: Session,
    ) -> UsersSummaryResponse:
        pass
