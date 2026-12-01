from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.db.models.users_goals_db import ActivityLevel, GoalType
from app.db.models.users_profiles_db import Gender
from app.schemas.user.user_goal import ProposalWarning


@dataclass(frozen=True)
class BodyParameters:
    gender: Gender
    age: int
    height_cm: Decimal
    weight_kg: Decimal
    activity_level: ActivityLevel


@dataclass(frozen=True)
class GoalProposal:
    goal_type: GoalType
    bmr: int
    tdee: int
    calorie_adjustment: int
    calories: int
    protein: int
    fat: int
    carbs: int
    estimated_target_date: date | None = None
    warnings: list[ProposalWarning] = field(default_factory=list)


class NutritionServiceInterface(ABC):
    @abstractmethod
    def propose_goal(
        self,
        body: BodyParameters,
        goal_type: GoalType,
        target_weight_kg: Decimal | None,
        target_date: date | None,
        today: date,
    ) -> GoalProposal:
        pass
