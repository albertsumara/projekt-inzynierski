from collections.abc import Iterable
from datetime import date

from sqlalchemy import Date, cast, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models.users_goals_db import UsersGoalsDb
from app.db.models.users_profiles_db import UsersProfilesDb
from app.db.models.users_weights_db import UsersWeightsDb


def get_users_profile(db: Session, user_id: int) -> UsersProfilesDb | None:
    return db.query(UsersProfilesDb).filter(UsersProfilesDb.user_id == user_id).first()


def save_users_profile(db: Session, users_profile: UsersProfilesDb) -> UsersProfilesDb:
    try:
        db.add(users_profile)
        db.commit()
        db.refresh(users_profile)
        return users_profile
    except SQLAlchemyError:
        db.rollback()
        raise


def get_active_users_goal(db: Session, user_id: int) -> UsersGoalsDb | None:
    return (
        db.query(UsersGoalsDb)
        .filter(
            UsersGoalsDb.user_id == user_id,
            UsersGoalsDb.valid_to.is_(None),
        )
        .first()
    )


def get_users_goal_for_day(
    db: Session,
    user_id: int,
    day: date,
) -> UsersGoalsDb | None:
    """When the goal changed during the day, the newest one is returned."""
    return (
        db.query(UsersGoalsDb)
        .filter(
            UsersGoalsDb.user_id == user_id,
            cast(UsersGoalsDb.valid_from, Date) <= day,
            or_(
                UsersGoalsDb.valid_to.is_(None),
                cast(UsersGoalsDb.valid_to, Date) >= day,
            ),
        )
        .order_by(UsersGoalsDb.valid_from.desc(), UsersGoalsDb.id.desc())
        .first()
    )


def list_users_goals_between(
    db: Session,
    user_id: int,
    date_from: date,
    date_to: date,
) -> list[UsersGoalsDb]:
    """Goals valid on at least one day of the range, oldest first."""
    return (
        db.query(UsersGoalsDb)
        .filter(
            UsersGoalsDb.user_id == user_id,
            cast(UsersGoalsDb.valid_from, Date) <= date_to,
            or_(
                UsersGoalsDb.valid_to.is_(None),
                cast(UsersGoalsDb.valid_to, Date) >= date_from,
            ),
        )
        .order_by(UsersGoalsDb.valid_from.asc(), UsersGoalsDb.id.asc())
        .all()
    )


def add_users_goal(
    db: Session,
    users_goal: UsersGoalsDb,
    closed_goals: Iterable[UsersGoalsDb] = (),
    users_weight: UsersWeightsDb | None = None,
) -> UsersGoalsDb:
    try:
        for closed_goal in closed_goals:
            db.add(closed_goal)
        if users_weight is not None:
            db.add(users_weight)
        db.add(users_goal)
        db.commit()
        db.refresh(users_goal)
        return users_goal
    except SQLAlchemyError:
        db.rollback()
        raise


def list_users_goals(db: Session, user_id: int) -> list[UsersGoalsDb]:
    return (
        db.query(UsersGoalsDb)
        .filter(UsersGoalsDb.user_id == user_id)
        .order_by(UsersGoalsDb.valid_from.asc(), UsersGoalsDb.id.asc())
        .all()
    )


def save_users_weight(db: Session, users_weight: UsersWeightsDb) -> UsersWeightsDb:
    try:
        db.add(users_weight)
        db.commit()
        db.refresh(users_weight)
        return users_weight
    except SQLAlchemyError:
        db.rollback()
        raise


def delete_users_weight(db: Session, users_weight: UsersWeightsDb) -> None:
    try:
        db.delete(users_weight)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def get_users_weight(
    db: Session,
    user_id: int,
    users_weight_id: int,
) -> UsersWeightsDb | None:
    return (
        db.query(UsersWeightsDb)
        .filter(
            UsersWeightsDb.id == users_weight_id,
            UsersWeightsDb.user_id == user_id,
        )
        .first()
    )


def get_users_weight_for_day(
    db: Session,
    user_id: int,
    day: date,
) -> UsersWeightsDb | None:
    return (
        db.query(UsersWeightsDb)
        .filter(UsersWeightsDb.user_id == user_id, UsersWeightsDb.date == day)
        .first()
    )


def get_latest_users_weight(db: Session, user_id: int) -> UsersWeightsDb | None:
    return (
        db.query(UsersWeightsDb)
        .filter(UsersWeightsDb.user_id == user_id)
        .order_by(UsersWeightsDb.date.desc())
        .first()
    )


def list_users_weights(db: Session, user_id: int) -> list[UsersWeightsDb]:
    return (
        db.query(UsersWeightsDb)
        .filter(UsersWeightsDb.user_id == user_id)
        .order_by(UsersWeightsDb.date.asc())
        .all()
    )
