from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal

from app.db.models.users_goals_db import ActivityLevel, UsersGoalsDb
from app.db.models.users_profiles_db import UsersProfilesDb
from app.db.models.users_weights_db import UsersWeightsDb
from app.db.queries.users_summary_query import DailyNutritionItem
from app.schemas.user.user_goal import SetUsersGoalRequest, UsersGoal, UsersGoalProposal
from app.schemas.user.user_profile import (
    SetUsersProfileRequest,
    UsersProfile,
    UsersProfileSeed,
)
from app.schemas.user.user_summary import (
    NutritionTargets,
    NutritionTotals,
    UsersDailySummary,
)
from app.schemas.user.user_weight import (
    AddUsersWeightRequest,
    UsersProgressResponse,
    UsersWeight,
)
from app.services.interfaces.nutrition_service_interface import (
    BodyParameters,
    GoalProposal,
)
from app.utils.dates import age_on


class UserGoalMapper:
    @staticmethod
    def to_users_profile_db(
        request: SetUsersProfileRequest | UsersProfileSeed,
        user_id: int,
    ) -> UsersProfilesDb:
        return UsersProfilesDb(
            user_id=user_id,
            gender=request.gender,
            birth_date=request.birth_date,
            height_cm=request.height_cm,
        )

    @staticmethod
    def update_users_profile_db(
        users_profile: UsersProfilesDb,
        request: SetUsersProfileRequest,
    ):
        users_profile.gender = request.gender
        users_profile.birth_date = request.birth_date
        users_profile.height_cm = request.height_cm

    @staticmethod
    def to_users_profile(users_profile: UsersProfilesDb, today: date) -> UsersProfile:
        return UsersProfile(
            id=users_profile.id,
            user_id=users_profile.user_id,
            gender=users_profile.gender,
            birth_date=users_profile.birth_date,
            age=age_on(users_profile.birth_date, today),
            height_cm=float(users_profile.height_cm),
            created_at=users_profile.created_at,
            updated_at=users_profile.updated_at,
        )

    @staticmethod
    def to_body_parameters(
        users_profile: UsersProfilesDb,
        weight_kg: Decimal,
        activity_level: ActivityLevel,
        day: date,
    ) -> BodyParameters:
        return BodyParameters(
            gender=users_profile.gender,
            age=age_on(users_profile.birth_date, day),
            height_cm=Decimal(users_profile.height_cm),
            weight_kg=Decimal(weight_kg),
            activity_level=activity_level,
        )

    @staticmethod
    def to_users_goal_proposal(proposal: GoalProposal) -> UsersGoalProposal:
        return UsersGoalProposal(
            goal_type=proposal.goal_type,
            bmr=proposal.bmr,
            tdee=proposal.tdee,
            calorie_adjustment=proposal.calorie_adjustment,
            calories=proposal.calories,
            protein=proposal.protein,
            fat=proposal.fat,
            carbs=proposal.carbs,
            estimated_target_date=proposal.estimated_target_date,
            warnings=list(proposal.warnings),
        )

    @staticmethod
    def to_users_goal_db(
        user_id: int,
        request: SetUsersGoalRequest,
        valid_from: datetime,
    ) -> UsersGoalsDb:
        return UsersGoalsDb(
            user_id=user_id,
            goal_type=request.goal_type,
            activity_level=request.activity_level,
            weight_kg=request.weight_kg,
            target_weight_kg=request.target_weight_kg,
            target_date=request.target_date,
            calories=request.calories,
            protein=request.protein,
            fat=request.fat,
            carbs=request.carbs,
            valid_from=valid_from,
        )

    @staticmethod
    def to_proposed_users_goal_db(
        user_id: int,
        weight_kg: Decimal,
        activity_level: ActivityLevel,
        proposal: GoalProposal,
        valid_from: datetime,
    ) -> UsersGoalsDb:
        return UsersGoalsDb(
            user_id=user_id,
            goal_type=proposal.goal_type,
            activity_level=activity_level,
            weight_kg=weight_kg,
            target_weight_kg=None,
            target_date=None,
            calories=proposal.calories,
            protein=proposal.protein,
            fat=proposal.fat,
            carbs=proposal.carbs,
            valid_from=valid_from,
        )

    @staticmethod
    def to_users_goal(users_goal: UsersGoalsDb) -> UsersGoal:
        return UsersGoal(
            id=users_goal.id,
            user_id=users_goal.user_id,
            goal_type=users_goal.goal_type,
            activity_level=users_goal.activity_level,
            weight_kg=float(users_goal.weight_kg),
            target_weight_kg=(
                float(users_goal.target_weight_kg)
                if users_goal.target_weight_kg is not None
                else None
            ),
            target_date=users_goal.target_date,
            calories=users_goal.calories,
            protein=users_goal.protein,
            fat=users_goal.fat,
            carbs=users_goal.carbs,
            valid_from=users_goal.valid_from,
            valid_to=users_goal.valid_to,
        )

    @staticmethod
    def to_users_weight_db(
        user_id: int,
        request: AddUsersWeightRequest,
        day: date,
    ) -> UsersWeightsDb:
        return UsersWeightsDb(
            user_id=user_id,
            weight_kg=request.weight_kg,
            date=day,
        )

    @staticmethod
    def to_users_weight(users_weight: UsersWeightsDb) -> UsersWeight:
        return UsersWeight(
            id=users_weight.id,
            user_id=users_weight.user_id,
            weight_kg=float(users_weight.weight_kg),
            date=users_weight.date,
            created_at=users_weight.created_at,
            updated_at=users_weight.updated_at,
        )

    @staticmethod
    def to_users_daily_summary(
        day: date,
        users_goal: UsersGoalsDb | None,
        eaten: DailyNutritionItem | None,
    ) -> UsersDailySummary:
        return UsersDailySummary(
            date=day,
            goal=(
                NutritionTargets(
                    calories=users_goal.calories,
                    protein=users_goal.protein,
                    fat=users_goal.fat,
                    carbs=users_goal.carbs,
                )
                if users_goal is not None
                else None
            ),
            eaten=NutritionTotals(
                calories=round(eaten.calories, 2) if eaten else 0,
                protein=round(eaten.protein, 2) if eaten else 0,
                fat=round(eaten.fat, 2) if eaten else 0,
                carbs=round(eaten.carbs, 2) if eaten else 0,
            ),
        )

    @staticmethod
    def to_users_progress_response(
        users_goals: Iterable[UsersGoalsDb],
        users_weights: Iterable[UsersWeightsDb],
    ) -> UsersProgressResponse:
        return UsersProgressResponse(
            users_goals=[UserGoalMapper.to_users_goal(goal) for goal in users_goals],
            users_weights=[
                UserGoalMapper.to_users_weight(weight) for weight in users_weights
            ],
        )
