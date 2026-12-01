from datetime import date as Date

from pydantic import BaseModel


class GetUsersSummaryRequest(BaseModel):
    user_id: int
    date_from: Date
    date_to: Date | None = None


class NutritionTargets(BaseModel):
    calories: int
    protein: int
    fat: int
    carbs: int


class NutritionTotals(BaseModel):
    calories: float
    protein: float
    fat: float
    carbs: float


class UsersDailySummary(BaseModel):
    date: Date
    goal: NutritionTargets | None
    eaten: NutritionTotals


class UsersSummaryResponse(BaseModel):
    days: list[UsersDailySummary]
