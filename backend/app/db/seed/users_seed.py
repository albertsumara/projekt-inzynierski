import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from paths import (
    USERS_MEALS_SEED_PATH,
    USERS_PRODUCTS_SEED_PATH,
    USERS_PROFILES_SEED_PATH,
    USERS_SEED_PATH,
)
from sqlalchemy.orm import Session

from app.db.models.recipe_db import RecipeDb
from app.db.models.user_db import UserDb
from app.db.models.users_goals_db import GoalType
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.models.users_profiles_db import UsersProfilesDb
from app.db.repositories.product_repository import (
    get_product_by_ml,
    get_product_ml_ids,
)
from app.db.repositories.user_repository import get_user_by_name
from app.mappers.user_goal_mapper import UserGoalMapper
from app.schemas.user.auth import RegisterRequest
from app.schemas.user.user import User
from app.schemas.user.user_meal import UsersMealSeed
from app.schemas.user.user_product import UsersProductSeed
from app.schemas.user.user_profile import UsersProfileSeed
from app.services.auth_service import AuthService
from app.services.nutrition_service import NutritionService


def seed_users(db: Session) -> None:
    try:
        seed_users_data = _seed_users(db)
        if seed_users_data:
            db.flush()
        _seed_users_products(db)
        _seed_users_profiles(db)
        _seed_users_meals(db)
        db.commit()
    except Exception:
        db.rollback()
        raise


def _seed_users(db: Session) -> bool:
    with USERS_SEED_PATH.open("r", encoding="utf-8") as file:
        users_data = json.load(file)

    auth_service = AuthService()
    added_user = False

    for user_data in users_data:
        user = User.model_validate(user_data)
        if get_user_by_name(db, user.name) is not None:
            continue

        # Real registration: same validation and password hashing as the API.
        auth_service.register(
            RegisterRequest(name=user.name, password=user.password), db
        )
        added_user = True

    return added_user


def _seed_users_products(db: Session) -> None:
    with USERS_PRODUCTS_SEED_PATH.open("r", encoding="utf-8") as file:
        users_products_data = json.load(file)

    users_by_name = {
        name: user_id for name, user_id in db.query(UserDb.name, UserDb.id).all()
    }
    existing_ids_ml = get_product_ml_ids(db)

    for product_data in users_products_data:
        seed = UsersProductSeed.model_validate(product_data)

        if seed.user_name not in users_by_name:
            raise ValueError(f"Seed user '{seed.user_name}' does not exist")

        if seed.id_ml not in existing_ids_ml:
            raise ValueError(f"Seed product id_ml={seed.id_ml} does not exist")

        product = get_product_by_ml(db, seed.id_ml)
        if product is None:
            raise ValueError(f"Seed product id_ml={seed.id_ml} does not exist")
        user_id = users_by_name[seed.user_name]

        already_seeded = (
            db.query(UsersProductsDb)
            .filter(
                UsersProductsDb.user_id == user_id,
                UsersProductsDb.product_id == product.id,
            )
            .first()
        )
        if already_seeded is not None:
            continue

        unit_measurement = Decimal(
            str(
                seed.quantity_measurement
                if seed.quantity_measurement is not None
                else product.ingredients.average_size
            )
        )
        db.add(
            UsersProductsDb(
                user_id=user_id,
                product_id=product.id,
                quantity_measurement=unit_measurement,
                total_measurement=Decimal(seed.quantity) * unit_measurement,
            )
        )


def _seed_users_profiles(db: Session) -> None:
    with USERS_PROFILES_SEED_PATH.open("r", encoding="utf-8") as file:
        users_profiles_data = json.load(file)

    users_by_name = {
        name: user_id for name, user_id in db.query(UserDb.name, UserDb.id).all()
    }
    seeded_user_ids = {
        user_id for (user_id,) in db.query(UsersProfilesDb.user_id).all()
    }
    nutrition_service = NutritionService()
    now = datetime.now(timezone.utc)

    for profile_data in users_profiles_data:
        seed = UsersProfileSeed.model_validate(profile_data)

        if seed.user_name not in users_by_name:
            raise ValueError(f"Seed user '{seed.user_name}' does not exist")

        user_id = users_by_name[seed.user_name]
        if user_id in seeded_user_ids:
            continue

        users_profile = UserGoalMapper.to_users_profile_db(seed, user_id)
        valid_from = now - timedelta(days=seed.goal.days_ago)
        proposal = nutrition_service.propose_goal(
            UserGoalMapper.to_body_parameters(
                users_profile,
                seed.goal.weight_kg,
                seed.goal.activity_level,
                valid_from.date(),
            ),
            GoalType.MAINTAIN,
            None,
            None,
            valid_from.date(),
        )
        db.add(users_profile)
        db.add(
            UserGoalMapper.to_proposed_users_goal_db(
                user_id,
                seed.goal.weight_kg,
                seed.goal.activity_level,
                proposal,
                valid_from=valid_from,
            )
        )
        seeded_user_ids.add(user_id)


def _seed_users_meals(db: Session) -> None:
    with USERS_MEALS_SEED_PATH.open("r", encoding="utf-8") as file:
        users_meals_data = json.load(file)

    users_by_name = {
        name: user_id for name, user_id in db.query(UserDb.name, UserDb.id).all()
    }
    recipes_by_name = {
        name: recipe_id
        for name, recipe_id in db.query(RecipeDb.name, RecipeDb.id).all()
    }
    now = datetime.now(timezone.utc)

    for meal_data in users_meals_data:
        seed = UsersMealSeed.model_validate(meal_data)

        if seed.user_name not in users_by_name:
            raise ValueError(f"Seed user '{seed.user_name}' does not exist")

        if seed.recipe_name not in recipes_by_name:
            raise ValueError(f"Seed recipe '{seed.recipe_name}' does not exist")

        user_id = users_by_name[seed.user_name]
        recipe_id = recipes_by_name[seed.recipe_name]

        already_seeded = (
            db.query(UsersMealsDb)
            .filter(
                UsersMealsDb.user_id == user_id,
                UsersMealsDb.recipe_id == recipe_id,
            )
            .first()
        )
        if already_seeded is not None:
            continue

        users_meal = UsersMealsDb(
            user_id=user_id,
            recipe_id=recipe_id,
            created_at=now - timedelta(days=seed.days_ago),
        )
        if seed.quantity is not None:
            users_meal.quantity = seed.quantity
        db.add(users_meal)
