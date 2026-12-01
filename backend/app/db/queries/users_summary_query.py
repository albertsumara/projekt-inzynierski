from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DailyNutritionItem:
    day: date
    calories: float
    protein: float
    fat: float
    carbs: float
