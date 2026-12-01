import math
from datetime import date, timedelta
from decimal import Decimal

from app.db.models.users_goals_db import ActivityLevel, GoalType
from app.db.models.users_profiles_db import Gender
from app.schemas.user.user_goal import ProposalWarning
from app.services.interfaces.nutrition_service_interface import (
    BodyParameters,
    GoalProposal,
    NutritionServiceInterface,
)

ACTIVITY_FACTORS = {
    ActivityLevel.SEDENTARY: 1.2,
    ActivityLevel.LIGHT: 1.375,
    ActivityLevel.MODERATE: 1.55,
    ActivityLevel.ACTIVE: 1.725,
    ActivityLevel.VERY_ACTIVE: 1.9,
}

PROTEIN_G_PER_KG = {
    GoalType.LOSE: 2.0,
    GoalType.MAINTAIN: 1.6,
    GoalType.GAIN: 1.8,
}
FAT_CALORIES_SHARE = {
    GoalType.LOSE: 0.25,
    GoalType.MAINTAIN: 0.30,
    GoalType.GAIN: 0.25,
}
MIN_FAT_G_PER_KG = 0.6

MIN_CALORIES = {
    Gender.MALE: 1500,
    Gender.FEMALE: 1200,
}

KCAL_PER_G_PROTEIN = 4
KCAL_PER_G_CARBS = 4
KCAL_PER_G_FAT = 9
KCAL_PER_KG_OF_BODY_WEIGHT = 7700

ADJUSTMENT_STEP = 50
MIN_DEFICIT = 100
MAX_DEFICIT = 1000
MAX_WEEKLY_LOSS_SHARE = 0.01
MIN_SURPLUS = 150
MAX_SURPLUS = 500


class NutritionService(NutritionServiceInterface):
    def propose_goal(
        self,
        body: BodyParameters,
        goal_type: GoalType,
        target_weight_kg: Decimal | None,
        target_date: date | None,
        today: date,
    ) -> GoalProposal:
        weight = float(body.weight_kg)
        bmr = self._bmr(body)
        tdee = round(bmr * ACTIVITY_FACTORS[body.activity_level])

        warnings: list[ProposalWarning] = []
        adjustment = 0
        if goal_type != GoalType.MAINTAIN:
            adjustment, adjustment_warning = self._calorie_adjustment(
                goal_type,
                weight,
                float(target_weight_kg),
                max(1, (target_date - today).days),
            )
            if adjustment_warning is not None:
                warnings.append(adjustment_warning)

        calories = tdee + adjustment
        min_calories = MIN_CALORIES[body.gender]
        if calories < min_calories:
            calories = min_calories
            warnings.append(ProposalWarning.CALORIES_FLOOR)
        adjustment = calories - tdee

        protein = round(PROTEIN_G_PER_KG[goal_type] * weight)
        fat = round(
            max(
                FAT_CALORIES_SHARE[goal_type] * calories / KCAL_PER_G_FAT,
                MIN_FAT_G_PER_KG * weight,
            )
        )
        carbs = max(
            0,
            round(
                (calories - protein * KCAL_PER_G_PROTEIN - fat * KCAL_PER_G_FAT)
                / KCAL_PER_G_CARBS
            ),
        )

        return GoalProposal(
            goal_type=goal_type,
            bmr=round(bmr),
            tdee=tdee,
            calorie_adjustment=adjustment,
            calories=calories,
            protein=protein,
            fat=fat,
            carbs=carbs,
            estimated_target_date=self._estimated_target_date(
                goal_type, weight, target_weight_kg, adjustment, today
            ),
            warnings=warnings,
        )

    @staticmethod
    def _bmr(body: BodyParameters) -> float:
        """Mifflin-St Jeor equation."""
        bmr = 10 * float(body.weight_kg) + 6.25 * float(body.height_cm) - 5 * body.age
        return bmr + 5 if body.gender == Gender.MALE else bmr - 161

    @classmethod
    def _calorie_adjustment(
        cls,
        goal_type: GoalType,
        weight: float,
        target_weight: float,
        days: int,
    ) -> tuple[int, ProposalWarning | None]:
        """Daily deficit (negative) or surplus (positive), rounded to 50 kcal."""
        needed = abs(target_weight - weight) * KCAL_PER_KG_OF_BODY_WEIGHT / days
        amount = cls._round_to_step(needed)

        if goal_type == GoalType.LOSE:
            weekly_loss_limit = (
                weight * MAX_WEEKLY_LOSS_SHARE * KCAL_PER_KG_OF_BODY_WEIGHT / 7
            )
            low = MIN_DEFICIT
            high = min(MAX_DEFICIT, cls._floor_to_step(weekly_loss_limit))
        else:
            low, high = MIN_SURPLUS, MAX_SURPLUS

        warning = None
        if amount > high:
            amount = high
            warning = ProposalWarning.ADJUSTMENT_CAPPED
        elif amount < low:
            amount = low
            warning = ProposalWarning.ADJUSTMENT_RAISED

        return (-amount if goal_type == GoalType.LOSE else amount), warning

    @staticmethod
    def _estimated_target_date(
        goal_type: GoalType,
        weight: float,
        target_weight_kg: Decimal | None,
        adjustment: int,
        today: date,
    ) -> date | None:
        if goal_type == GoalType.MAINTAIN or target_weight_kg is None:
            return None

        moves_towards_target = (goal_type == GoalType.LOSE and adjustment < 0) or (
            goal_type == GoalType.GAIN and adjustment > 0
        )
        if not moves_towards_target:
            return None

        energy = abs(float(target_weight_kg) - weight) * KCAL_PER_KG_OF_BODY_WEIGHT
        return today + timedelta(days=math.ceil(energy / abs(adjustment)))

    @staticmethod
    def _round_to_step(value: float) -> int:
        """Rounds half up to the nearest step: 120 -> 100, 125 -> 150."""
        return int(math.floor(value / ADJUSTMENT_STEP + 0.5)) * ADJUSTMENT_STEP

    @staticmethod
    def _floor_to_step(value: float) -> int:
        return int(math.floor(value / ADJUSTMENT_STEP)) * ADJUSTMENT_STEP
