from datetime import date as Date
from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field, model_validator

from app.db.models.users_goals_db import ActivityLevel, GoalType
from app.utils.dates import utc_today


class ProposalWarning(str, Enum):
    ADJUSTMENT_CAPPED = "adjustment_capped"
    ADJUSTMENT_RAISED = "adjustment_raised"
    CALORIES_FLOOR = "calories_floor"


class GoalParameters(BaseModel):
    weight_kg: Decimal = Field(gt=20, lt=400, max_digits=5, decimal_places=2)
    activity_level: ActivityLevel
    goal_type: GoalType
    target_weight_kg: Decimal | None = Field(
        default=None, gt=20, lt=400, max_digits=5, decimal_places=2
    )
    target_date: Date | None = None

    @model_validator(mode="after")
    def validate_target(self):
        if self.goal_type == GoalType.MAINTAIN:
            self.target_weight_kg = None
            self.target_date = None
            return self

        if self.target_weight_kg is None or self.target_date is None:
            raise ValueError(
                "target_weight_kg and target_date are required to lose or gain weight."
            )
        if self.target_date <= utc_today():
            raise ValueError("target_date must be in the future.")
        if self.goal_type == GoalType.LOSE and self.target_weight_kg >= self.weight_kg:
            raise ValueError("target_weight_kg must be lower than weight_kg.")
        if self.goal_type == GoalType.GAIN and self.target_weight_kg <= self.weight_kg:
            raise ValueError("target_weight_kg must be higher than weight_kg.")
        return self


class UsersGoalProposalRequest(GoalParameters):
    user_id: int | None = None


class UsersGoalProposal(BaseModel):
    goal_type: GoalType
    bmr: int
    tdee: int
    calorie_adjustment: int
    calories: int
    protein: int
    fat: int
    carbs: int
    estimated_target_date: Date | None
    warnings: list[ProposalWarning]


class SetUsersGoalRequest(GoalParameters):
    user_id: int | None = None
    calories: int = Field(gt=0, lt=10_000)
    protein: int = Field(ge=0, lt=1_000)
    fat: int = Field(ge=0, lt=1_000)
    carbs: int = Field(ge=0, lt=2_000)


class UsersGoal(BaseModel):
    id: int
    user_id: int
    goal_type: GoalType
    activity_level: ActivityLevel
    weight_kg: float
    target_weight_kg: float | None
    target_date: Date | None
    calories: int
    protein: int
    fat: int
    carbs: int
    valid_from: datetime
    valid_to: datetime | None


class GetUsersGoalRequest(BaseModel):
    user_id: int
    date: Date | None = None


class UsersGoalSeed(BaseModel):
    weight_kg: Decimal = Field(gt=20, lt=400, max_digits=5, decimal_places=2)
    activity_level: ActivityLevel
    days_ago: int = Field(default=0, ge=0)
