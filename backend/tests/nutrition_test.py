from datetime import date, timedelta
from decimal import Decimal

import pytest
from app.db.models.users_goals_db import ActivityLevel, GoalType
from app.db.models.users_profiles_db import Gender
from app.schemas.user.user_goal import ProposalWarning
from app.services.interfaces.nutrition_service_interface import BodyParameters
from app.services.nutrition_service import NutritionService

TODAY = date(2026, 12, 1)

# Male, 23 years, 180 cm, 78 kg, moderate activity:
# BMR = 10 * 78 + 6.25 * 180 - 5 * 23 + 5 = 1795, TDEE = 1795 * 1.55 = 2782.
BODY = BodyParameters(
    gender=Gender.MALE,
    age=23,
    height_cm=Decimal("180"),
    weight_kg=Decimal("78"),
    activity_level=ActivityLevel.MODERATE,
)


def _propose(goal_type, target_weight=None, days=None, body=BODY):
    return NutritionService().propose_goal(
        body,
        goal_type,
        Decimal(str(target_weight)) if target_weight is not None else None,
        TODAY + timedelta(days=days) if days is not None else None,
        TODAY,
    )


def test_maintenance_uses_tdee_and_maintenance_macros():
    proposal = _propose(GoalType.MAINTAIN)

    assert proposal.bmr == 1795
    assert proposal.tdee == 2782
    assert proposal.calorie_adjustment == 0
    assert proposal.calories == 2782
    assert proposal.protein == 125  # 1.6 g/kg
    assert proposal.fat == 93  # 30% kcal
    assert proposal.carbs == 361  # the rest
    assert proposal.estimated_target_date is None
    assert proposal.warnings == []


def test_female_bmr_uses_female_constant():
    female = BodyParameters(
        gender=Gender.FEMALE,
        age=23,
        height_cm=Decimal("180"),
        weight_kg=Decimal("78"),
        activity_level=ActivityLevel.MODERATE,
    )

    assert _propose(GoalType.MAINTAIN, body=female).bmr == 1795 - 166


def test_reduction_deficit_follows_pace():
    # 5 kg in 70 days: 5 * 7700 / 70 = 550 kcal a day.
    proposal = _propose(GoalType.LOSE, target_weight=73, days=70)

    assert proposal.calorie_adjustment == -550
    assert proposal.calories == 2232
    assert proposal.protein == 156  # 2.0 g/kg
    assert proposal.fat == 62  # 25% kcal
    assert proposal.carbs == 262
    assert proposal.estimated_target_date == TODAY + timedelta(days=70)
    assert proposal.warnings == []


def test_too_fast_reduction_is_capped_and_moves_target_date():
    # 10 kg in 30 days needs 2567 kcal a day; 1% of 78 kg a week allows 850.
    proposal = _propose(GoalType.LOSE, target_weight=68, days=30)

    assert proposal.calorie_adjustment == -850
    assert proposal.warnings == [ProposalWarning.ADJUSTMENT_CAPPED]
    assert proposal.estimated_target_date == TODAY + timedelta(days=91)


def test_too_slow_reduction_is_raised_to_minimum():
    # 1 kg in 200 days needs only 38.5 kcal a day.
    proposal = _propose(GoalType.LOSE, target_weight=77, days=200)

    assert proposal.calorie_adjustment == -100
    assert proposal.warnings == [ProposalWarning.ADJUSTMENT_RAISED]
    assert proposal.estimated_target_date == TODAY + timedelta(days=77)


def test_gain_surplus_is_rounded_to_50():
    # 2 kg in 60 days: 256.7 kcal a day -> 250.
    proposal = _propose(GoalType.GAIN, target_weight=80, days=60)

    assert proposal.calorie_adjustment == 250
    assert proposal.calories == 3032
    assert proposal.protein == 140  # 1.8 g/kg
    assert proposal.fat == 84  # 25% kcal
    assert proposal.carbs == 429
    assert proposal.warnings == []


@pytest.mark.parametrize(
    ("target_weight", "days", "surplus", "warning"),
    [
        (90, 30, 500, ProposalWarning.ADJUSTMENT_CAPPED),
        (79, 365, 150, ProposalWarning.ADJUSTMENT_RAISED),
    ],
)
def test_gain_surplus_is_kept_between_limits(target_weight, days, surplus, warning):
    proposal = _propose(GoalType.GAIN, target_weight=target_weight, days=days)

    assert proposal.calorie_adjustment == surplus
    assert proposal.warnings == [warning]


def test_calories_never_go_below_minimum():
    # Female, 60 years, 150 cm, 45 kg, sedentary: TDEE 1112 kcal is below 1200.
    small_body = BodyParameters(
        gender=Gender.FEMALE,
        age=60,
        height_cm=Decimal("150"),
        weight_kg=Decimal("45"),
        activity_level=ActivityLevel.SEDENTARY,
    )

    proposal = _propose(GoalType.LOSE, target_weight=40, days=100, body=small_body)

    assert proposal.tdee == 1112
    assert proposal.calories == 1200
    assert proposal.calorie_adjustment == 88
    assert ProposalWarning.CALORIES_FLOOR in proposal.warnings
    assert proposal.estimated_target_date is None


def test_fat_never_goes_below_minimum_per_kg():
    heavy_body = BodyParameters(
        gender=Gender.FEMALE,
        age=60,
        height_cm=Decimal("150"),
        weight_kg=Decimal("150"),
        activity_level=ActivityLevel.SEDENTARY,
    )

    proposal = _propose(GoalType.LOSE, target_weight=140, days=100, body=heavy_body)

    assert proposal.fat == 90  # 0.6 g/kg is more than 25% kcal


@pytest.mark.parametrize(
    ("value", "rounded"),
    [(120, 100), (125, 150), (174.9, 150), (550, 550)],
)
def test_round_to_step_rounds_half_up_to_50(value, rounded):
    assert NutritionService._round_to_step(value) == rounded
