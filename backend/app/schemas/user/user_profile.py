from datetime import date as Date
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.db.models.users_profiles_db import Gender
from app.schemas.user.user_goal import UsersGoalSeed
from app.utils.dates import age_on, utc_today

MIN_AGE = 18
MAX_AGE = 120


class SetUsersProfileRequest(BaseModel):
    user_id: int | None = None
    gender: Gender
    birth_date: Date
    height_cm: Decimal = Field(gt=50, lt=300, max_digits=4, decimal_places=1)

    @field_validator("birth_date")
    @classmethod
    def validate_age(cls, birth_date: Date) -> Date:
        age = age_on(birth_date, utc_today())
        if not MIN_AGE <= age <= MAX_AGE:
            raise ValueError(f"Age must be between {MIN_AGE} and {MAX_AGE} years.")
        return birth_date


class UsersProfile(BaseModel):
    id: int
    user_id: int
    gender: Gender
    birth_date: Date
    age: int
    height_cm: float
    created_at: datetime
    updated_at: datetime


class UsersProfileSeed(BaseModel):
    user_name: str
    gender: Gender
    birth_date: Date
    height_cm: Decimal = Field(gt=50, lt=300, max_digits=4, decimal_places=1)
    goal: UsersGoalSeed
