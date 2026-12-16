from collections.abc import Collection, Iterable
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy import Date, cast, func
from sqlalchemy.engine import Row
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, contains_eager, joinedload, selectinload
from sqlalchemy.sql.elements import ColumnElement

from app.db.filters import apply_number_filter
from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import ProductDb
from app.db.models.user_db import UserDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_meals_products_db import UsersMealsProductsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.queries.common import SortOrder
from app.db.queries.users_product_query import (
    UsersProductListItem,
    UsersProductQuery,
    UsersProductSortColumn,
)
from app.db.queries.users_summary_query import DailyNutritionItem
from app.db.repositories.recipe_repository import (
    RecipeAggregateField,
    get_recipe_stats,
)

SECONDS_PER_DAY = 24 * 60 * 60


def get_user_by_id(db: Session, user_id: int) -> UserDb | None:
    return db.query(UserDb).filter(UserDb.id == user_id).first()


def get_user_by_name(db: Session, name: str) -> UserDb | None:
    return db.query(UserDb).filter(func.lower(UserDb.name) == name.lower()).first()


def add_user(db: Session, user: UserDb) -> UserDb:
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except SQLAlchemyError:
        db.rollback()
        raise


def add_users_product(
    db: Session,
    users_product: UsersProductsDb,
) -> UsersProductsDb:
    try:
        db.add(users_product)
        db.commit()
        db.refresh(users_product)
        return users_product
    except SQLAlchemyError:
        db.rollback()
        raise


def add_users_meal(
    db: Session,
    users_meal: UsersMealsDb,
    exhausted_products: Iterable[UsersProductsDb] = (),
) -> UsersMealsDb:
    try:
        for users_product in exhausted_products:
            db.delete(users_product)
        db.add(users_meal)
        db.commit()
        db.refresh(users_meal)
        return users_meal
    except SQLAlchemyError:
        db.rollback()
        raise


def get_users_products_by_product_ids(
    db: Session,
    user_id: int,
    product_ids: Collection[int],
) -> list[UsersProductsDb]:
    if not product_ids:
        return []

    return (
        db.query(UsersProductsDb)
        .options(joinedload(UsersProductsDb.product).joinedload(ProductDb.ingredients))
        .filter(
            UsersProductsDb.user_id == user_id,
            UsersProductsDb.product_id.in_(product_ids),
        )
        .order_by(UsersProductsDb.created_at.asc(), UsersProductsDb.id.asc())
        .all()
    )


class UsersProductAggregateField(str, Enum):
    ID = "id"
    PRODUCT_ID = "product_id"
    SHELF_LIFE_LEFT = "shelf_life_left"
    CREATED_AT = "created_at"
    QUANTITY = "quantity"
    QUANTITY_MEASUREMENT = "quantity_measurement"
    TOTAL_MEASUREMENT = "total_measurement"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"


def get_users_product_by_id(
    db: Session,
    user_id: int,
    users_product_id: int,
) -> UsersProductsDb | None:
    """Only the owner's entry is found; another user's entry acts as missing."""
    return (
        db.query(UsersProductsDb)
        .filter(
            UsersProductsDb.id == users_product_id,
            UsersProductsDb.user_id == user_id,
        )
        .first()
    )


def delete_users_product(db: Session, user_id: int, users_product_id: int) -> bool:
    users_product = get_users_product_by_id(db, user_id, users_product_id)
    if users_product is None:
        return False

    try:
        db.delete(users_product)
        db.commit()
        return True
    except SQLAlchemyError:
        db.rollback()
        raise


def get_users_meal_by_id(
    db: Session,
    user_id: int,
    users_meal_id: int,
) -> UsersMealsDb | None:
    """Only the owner's meal is found; another user's meal acts as missing."""
    return (
        db.query(UsersMealsDb)
        .options(
            selectinload(UsersMealsDb.consumed_products)
            .joinedload(UsersMealsProductsDb.product)
            .joinedload(ProductDb.ingredients)
        )
        .filter(UsersMealsDb.id == users_meal_id, UsersMealsDb.user_id == user_id)
        .first()
    )


def delete_users_meal(
    db: Session,
    users_meal: UsersMealsDb,
    recreated_products: Iterable[UsersProductsDb] = (),
):
    try:
        db.add_all(recreated_products)
        db.delete(users_meal)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def get_users_products_by_ids(
    db: Session,
    users_product_ids: Collection[int],
) -> list[UsersProductsDb]:
    if not users_product_ids:
        return []

    return (
        db.query(UsersProductsDb)
        .options(joinedload(UsersProductsDb.product).joinedload(ProductDb.ingredients))
        .filter(UsersProductsDb.id.in_(users_product_ids))
        .all()
    )


def list_users_meals(db: Session, user_id: int, day: date) -> list[UsersMealsDb]:
    return (
        db.query(UsersMealsDb)
        .filter(
            UsersMealsDb.user_id == user_id,
            cast(UsersMealsDb.created_at, Date) == day,
        )
        .order_by(UsersMealsDb.created_at.asc(), UsersMealsDb.id.asc())
        .all()
    )


def sum_users_meals_nutrition_by_day(
    db: Session,
    user_id: int,
    date_from: date,
    date_to: date,
) -> list[DailyNutritionItem]:
    recipe_stats = get_recipe_stats(db)
    meal_day = cast(UsersMealsDb.created_at, Date)
    fields = (
        RecipeAggregateField.CALORIES,
        RecipeAggregateField.PROTEIN,
        RecipeAggregateField.FAT,
        RecipeAggregateField.CARBS,
    )
    rows = (
        db.query(
            meal_day.label("day"),
            *(
                func.sum(
                    func.coalesce(recipe_stats.c[field.value], 0)
                    * UsersMealsDb.quantity
                ).label(field.value)
                for field in fields
            ),
        )
        .outerjoin(
            recipe_stats,
            recipe_stats.c[RecipeAggregateField.RECIPE_ID.value]
            == UsersMealsDb.recipe_id,
        )
        .filter(
            UsersMealsDb.user_id == user_id,
            meal_day >= date_from,
            meal_day <= date_to,
        )
        .group_by(meal_day)
        .all()
    )
    return [
        DailyNutritionItem(
            day=row.day,
            calories=float(row.calories),
            protein=float(row.protein),
            fat=float(row.fat),
            carbs=float(row.carbs),
        )
        for row in rows
    ]


def users_product_quantity() -> ColumnElement[Decimal]:
    return UsersProductsDb.total_measurement / UsersProductsDb.quantity_measurement


def list_users_products(
    db: Session,
    params: UsersProductQuery,
) -> list[UsersProductListItem]:
    quantity_measurement = UsersProductsDb.quantity_measurement
    total_measurement = UsersProductsDb.total_measurement
    quantity = users_product_quantity()

    shelf_life_left = func.greatest(
        IngredientsDb.shelf_life
        - func.floor(
            func.extract(
                "epoch",
                func.now() - UsersProductsDb.created_at,
            )
            / SECONDS_PER_DAY
        ),
        0,
    )

    nutrition_columns = {
        UsersProductAggregateField.CALORIES.value: func.coalesce(
            IngredientsDb.calories, 0
        )
        * total_measurement
        / 100,
        UsersProductAggregateField.PROTEIN.value: func.coalesce(
            IngredientsDb.protein, 0
        )
        * total_measurement
        / 100,
        UsersProductAggregateField.CARBS.value: func.coalesce(IngredientsDb.carbs, 0)
        * total_measurement
        / 100,
        UsersProductAggregateField.FAT.value: func.coalesce(IngredientsDb.fat, 0)
        * total_measurement
        / 100,
    }

    query = (
        db.query(
            UsersProductsDb,
            shelf_life_left.label(UsersProductAggregateField.SHELF_LIFE_LEFT.value),
            quantity.label(UsersProductAggregateField.QUANTITY.value),
            quantity_measurement.label(
                UsersProductAggregateField.QUANTITY_MEASUREMENT.value
            ),
            total_measurement.label(UsersProductAggregateField.TOTAL_MEASUREMENT.value),
            *(column.label(field) for field, column in nutrition_columns.items()),
        )
        .join(ProductDb, ProductDb.id == UsersProductsDb.product_id)
        .outerjoin(IngredientsDb, IngredientsDb.product_id == ProductDb.id)
        .options(contains_eager(UsersProductsDb.product))
        .filter(UsersProductsDb.user_id == params.user_id)
    )

    if params.id is not None:
        query = query.filter(UsersProductsDb.id == params.id)

    if params.name is not None:
        query = query.filter(ProductDb.name.icontains(params.name, autoescape=True))

    if params.shelf_life_left is not None:
        query = apply_number_filter(query, shelf_life_left, params.shelf_life_left)

    if params.quantity is not None:
        query = apply_number_filter(query, quantity, params.quantity)

    for field, column in nutrition_columns.items():
        number_filter = getattr(params, field)
        if number_filter is not None:
            query = apply_number_filter(query, column, number_filter)

    if params.sort_by is not None:
        sort_columns = {
            UsersProductSortColumn.SHELF_LIFE_LEFT: shelf_life_left,
            UsersProductSortColumn.CREATED_AT: UsersProductsDb.created_at,
            UsersProductSortColumn.QUANTITY: quantity,
            UsersProductSortColumn.QUANTITY_MEASUREMENT: quantity_measurement,
            UsersProductSortColumn.TOTAL_MEASUREMENT: total_measurement,
            UsersProductSortColumn.CALORIES: nutrition_columns[
                UsersProductAggregateField.CALORIES.value
            ],
            UsersProductSortColumn.PROTEIN: nutrition_columns[
                UsersProductAggregateField.PROTEIN.value
            ],
            UsersProductSortColumn.CARBS: nutrition_columns[
                UsersProductAggregateField.CARBS.value
            ],
            UsersProductSortColumn.FAT: nutrition_columns[
                UsersProductAggregateField.FAT.value
            ],
        }

        column = sort_columns[params.sort_by]
        if params.sort_order == SortOrder.ASC:
            query = query.order_by(column.asc(), UsersProductsDb.id.asc())
        else:
            query = query.order_by(column.desc(), UsersProductsDb.id.asc())

    return [_to_users_product_list_item(row) for row in query.all()]


def _to_users_product_list_item(row: Row[Any]) -> UsersProductListItem:
    values = row._mapping
    return UsersProductListItem(
        users_product=row[0],
        shelf_life_left=int(values[UsersProductAggregateField.SHELF_LIFE_LEFT.value]),
        quantity=round(float(values[UsersProductAggregateField.QUANTITY.value]), 2),
        quantity_measurement=float(
            values[UsersProductAggregateField.QUANTITY_MEASUREMENT.value]
        ),
        total_measurement=float(
            values[UsersProductAggregateField.TOTAL_MEASUREMENT.value]
        ),
    )
