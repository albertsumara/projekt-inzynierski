from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError
from sqlalchemy.orm import Session

from app.db.models.users_goals_db import ACTIVE_GOAL_INDEX, GoalType, UsersGoalsDb
from app.db.models.users_profiles_db import UsersProfilesDb
from app.db.repositories.user_goal_repository import (
    add_users_goal,
    delete_users_weight,
    get_active_users_goal,
    get_latest_users_weight,
    get_users_goal_for_day,
    get_users_profile,
    get_users_weight,
    get_users_weight_for_day,
    list_users_goals,
    list_users_goals_between,
    list_users_weights,
    save_users_profile,
    save_users_weight,
)
from app.db.repositories.user_repository import sum_users_meals_nutrition_by_day
from app.errors.user_errors import (
    UserDbError,
    UserNotFoundError,
    UsersGoalConflictError,
    UsersGoalNotFoundError,
    UsersProfileNotFoundError,
    UsersSummaryRangeError,
    UsersWeightAlreadyExistsError,
    UsersWeightNotFoundError,
)
from app.mappers import UserGoalMapper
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
from app.services.interfaces.nutrition_service_interface import (
    NutritionServiceInterface,
)
from app.services.interfaces.user_goal_service_interface import (
    UserGoalServiceInterface,
)
from app.services.nutrition_service import NutritionService
from app.utils.database import raise_for_constraint, violated_constraint
from app.utils.dates import utc_today

MAX_SUMMARY_DAYS = 366


class UserGoalService(UserGoalServiceInterface):
    def __init__(self, nutrition_service: NutritionServiceInterface | None = None):
        self.nutrition_service = (
            nutrition_service if nutrition_service is not None else NutritionService()
        )

    @staticmethod
    def set_users_profile(
        user_id: int,
        request: SetUsersProfileRequest,
        db: Session,
    ) -> UsersProfile:
        users_profile = get_users_profile(db, user_id)
        if users_profile is None:
            return UserGoalService._create_users_profile(user_id, request, db)
        return UserGoalService._update_users_profile(users_profile, request, db)

    @staticmethod
    def _create_users_profile(
        user_id: int,
        request: SetUsersProfileRequest,
        db: Session,
    ) -> UsersProfile:
        users_profile = UserGoalMapper.to_users_profile_db(request, user_id)
        try:
            users_profile = save_users_profile(db, users_profile)
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(
                e,
                {"users_profiles_id_user_fkey": UserNotFoundError},
            )
            raise UserDbError("Database error.") from e
        return UserGoalMapper.to_users_profile(users_profile, utc_today())

    @staticmethod
    def _update_users_profile(
        users_profile: UsersProfilesDb,
        request: SetUsersProfileRequest,
        db: Session,
    ) -> UsersProfile:
        UserGoalMapper.update_users_profile_db(users_profile, request)
        users_profile = save_users_profile(db, users_profile)
        return UserGoalMapper.to_users_profile(users_profile, utc_today())

    @staticmethod
    def get_users_profile(user_id: int, db: Session) -> UsersProfile:
        users_profile = UserGoalService._require_profile(db, user_id)
        return UserGoalMapper.to_users_profile(users_profile, utc_today())

    def propose_users_goal(
        self,
        user_id: int,
        request: UsersGoalProposalRequest,
        db: Session,
    ) -> UsersGoalProposal:
        users_profile = self._require_profile(db, user_id)
        today = utc_today()
        proposal = self.nutrition_service.propose_goal(
            UserGoalMapper.to_body_parameters(
                users_profile, request.weight_kg, request.activity_level, today
            ),
            request.goal_type,
            request.target_weight_kg,
            request.target_date,
            today,
        )
        return UserGoalMapper.to_users_goal_proposal(proposal)

    def set_users_goal(
        self,
        user_id: int,
        request: SetUsersGoalRequest,
        db: Session,
    ) -> UsersGoal:
        self._require_profile(db, user_id)
        now = datetime.now(timezone.utc)

        closed_goals = []
        active_goal = get_active_users_goal(db, user_id)
        if active_goal is not None:
            active_goal.valid_to = now
            closed_goals.append(active_goal)

        today = now.date()
        users_weight = get_users_weight_for_day(db, user_id, today)
        if users_weight is None:
            users_weight = UserGoalMapper.to_users_weight_db(
                user_id,
                AddUsersWeightRequest(weight_kg=request.weight_kg),
                today,
            )
        else:
            users_weight.weight_kg = request.weight_kg

        try:
            users_goal = add_users_goal(
                db,
                UserGoalMapper.to_users_goal_db(user_id, request, valid_from=now),
                closed_goals,
                users_weight,
            )
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(e, {ACTIVE_GOAL_INDEX: UsersGoalConflictError})
            raise UserDbError("Database error.") from e
        return UserGoalMapper.to_users_goal(users_goal)

    def get_users_goal(
        self,
        user_id: int,
        request: GetUsersGoalRequest,
        db: Session,
    ) -> UsersGoal:
        today = utc_today()
        self._switch_expired_goal_to_maintenance(db, user_id, today)

        users_goal = get_users_goal_for_day(db, user_id, request.date or today)
        if users_goal is None:
            raise UsersGoalNotFoundError("User's goal not found.")
        return UserGoalMapper.to_users_goal(users_goal)

    @staticmethod
    def add_users_weight(
        user_id: int,
        request: AddUsersWeightRequest,
        db: Session,
    ) -> UsersWeight:
        """Saves today's weight, once a day. The goal is not touched."""
        today = utc_today()
        if get_users_weight_for_day(db, user_id, today) is not None:
            raise UsersWeightAlreadyExistsError()

        try:
            users_weight = save_users_weight(
                db, UserGoalMapper.to_users_weight_db(user_id, request, today)
            )
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(
                e,
                {
                    "users_weights_id_user_fkey": UserNotFoundError,
                    "users_weights_id_user_date_key": UsersWeightAlreadyExistsError,
                },
            )
            raise UserDbError("Database error.") from e
        return UserGoalMapper.to_users_weight(users_weight)

    @staticmethod
    def edit_users_weight(
        user_id: int,
        users_weight_id: int,
        request: EditUsersWeightRequest,
        db: Session,
    ) -> UsersWeight:
        """Corrects the user's own weight entry. No new goal is proposed."""
        users_weight = get_users_weight(db, user_id, users_weight_id)
        if users_weight is None:
            raise UsersWeightNotFoundError("User's weight not found.")

        users_weight.weight_kg = request.weight_kg
        return UserGoalMapper.to_users_weight(save_users_weight(db, users_weight))

    @staticmethod
    def remove_users_weight(user_id: int, users_weight_id: int, db: Session) -> None:
        """Deletes the user's own weight entry. The goal is not touched."""
        users_weight = get_users_weight(db, user_id, users_weight_id)
        if users_weight is None:
            raise UsersWeightNotFoundError("User's weight not found.")

        delete_users_weight(db, users_weight)

    def get_users_progress(self, user_id: int, db: Session) -> UsersProgressResponse:
        self._switch_expired_goal_to_maintenance(db, user_id, utc_today())
        return UserGoalMapper.to_users_progress_response(
            list_users_goals(db, user_id),
            list_users_weights(db, user_id),
        )

    def get_users_summary(
        self,
        user_id: int,
        request: GetUsersSummaryRequest,
        db: Session,
    ) -> UsersSummaryResponse:
        date_from = request.date_from
        date_to = request.date_to or date_from
        self._validate_summary_range(date_from, date_to)

        self._switch_expired_goal_to_maintenance(db, user_id, utc_today())

        eaten_by_day = {
            item.day: item
            for item in sum_users_meals_nutrition_by_day(
                db, user_id, date_from, date_to
            )
        }
        goals = list_users_goals_between(db, user_id, date_from, date_to)

        days = []
        day = date_from
        while day <= date_to:
            days.append(
                UserGoalMapper.to_users_daily_summary(
                    day, self._goal_for_day(goals, day), eaten_by_day.get(day)
                )
            )
            day += timedelta(days=1)
        return UsersSummaryResponse(days=days)

    @staticmethod
    def _validate_summary_range(date_from: date, date_to: date) -> None:
        if date_to < date_from:
            raise UsersSummaryRangeError("date_to must not be earlier than date_from.")
        if (date_to - date_from).days >= MAX_SUMMARY_DAYS:
            raise UsersSummaryRangeError(
                f"The range can cover at most {MAX_SUMMARY_DAYS} days."
            )

    @staticmethod
    def _goal_for_day(goals: list[UsersGoalsDb], day: date) -> UsersGoalsDb | None:
        for users_goal in reversed(goals):
            starts = users_goal.valid_from.date()
            ends = users_goal.valid_to.date() if users_goal.valid_to else None
            if starts <= day and (ends is None or ends >= day):
                return users_goal
        return None

    def _switch_expired_goal_to_maintenance(
        self,
        db: Session,
        user_id: int,
        today: date,
    ) -> None:
        users_goal = get_active_users_goal(db, user_id)
        if (
            users_goal is None
            or users_goal.target_date is None
            or users_goal.target_date >= today
        ):
            return

        users_profile = get_users_profile(db, user_id)
        if users_profile is None:
            return

        weight_kg = self._last_known_weight(db, users_goal)
        switch_day = users_goal.target_date + timedelta(days=1)
        switched_at = datetime.combine(switch_day, time.min, tzinfo=timezone.utc)

        proposal = self.nutrition_service.propose_goal(
            UserGoalMapper.to_body_parameters(
                users_profile, weight_kg, users_goal.activity_level, switch_day
            ),
            GoalType.MAINTAIN,
            None,
            None,
            switch_day,
        )
        users_goal.valid_to = switched_at
        try:
            add_users_goal(
                db,
                UserGoalMapper.to_proposed_users_goal_db(
                    user_id,
                    weight_kg,
                    users_goal.activity_level,
                    proposal,
                    valid_from=switched_at,
                ),
                [users_goal],
            )
        except SQLAlchemyIntegrityError as e:
            if violated_constraint(e) != ACTIVE_GOAL_INDEX:
                raise

    @staticmethod
    def _last_known_weight(db: Session, users_goal: UsersGoalsDb) -> Decimal:
        latest_weight = get_latest_users_weight(db, users_goal.user_id)
        if (
            latest_weight is not None
            and latest_weight.date >= users_goal.valid_from.date()
        ):
            return latest_weight.weight_kg
        return users_goal.weight_kg

    @staticmethod
    def _require_profile(db: Session, user_id: int) -> UsersProfilesDb:
        users_profile = get_users_profile(db, user_id)
        if users_profile is None:
            raise UsersProfileNotFoundError("User's profile not found.")
        return users_profile
