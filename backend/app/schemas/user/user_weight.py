from datetime import date as Date
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.user.user_goal import UsersGoal


class AddUsersWeightRequest(BaseModel):
    user_id: int | None = None
    weight_kg: Decimal = Field(gt=20, lt=400, max_digits=5, decimal_places=2)


class EditUsersWeightRequest(BaseModel):
    weight_kg: Decimal = Field(gt=20, lt=400, max_digits=5, decimal_places=2)


class UsersWeight(BaseModel):
    id: int
    user_id: int
    weight_kg: float
    date: Date
    created_at: datetime
    updated_at: datetime


class UsersProgressResponse(BaseModel):
    users_goals: list[UsersGoal]
    users_weights: list[UsersWeight]
