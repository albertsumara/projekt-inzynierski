from datetime import date
from enum import Enum
from typing import Any

from sqlalchemy import Date, cast, func
from sqlalchemy.engine import Row
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import ProductDb
from app.db.models.users_meals_db import UsersMealsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.queries.users_product_query import (
    UsersProductListItem,
    UsersProductQuery,
    UsersProductSortColumn,
)
from app.schemas.sort import SortOrder
from app.utils.filters import apply_number_filter

SECONDS_PER_DAY = 24 * 60 * 60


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
) -> UsersMealsDb:
    try:
        db.add(users_meal)
        db.commit()
        db.refresh(users_meal)
        return users_meal
    except SQLAlchemyError:
        db.rollback()
        raise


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
    users_product_id: int,
) -> UsersProductsDb | None:
    return (
        db.query(UsersProductsDb).filter(UsersProductsDb.id == users_product_id).first()
    )


def delete_users_product(db: Session, users_product_id: int) -> bool:
    users_product = get_users_product_by_id(db, users_product_id)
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
    users_meal_id: int,
) -> UsersMealsDb | None:
    return db.query(UsersMealsDb).filter(UsersMealsDb.id == users_meal_id).first()


def delete_users_meal(db: Session, users_meal_id: int) -> bool:
    users_meal = get_users_meal_by_id(db, users_meal_id)
    if users_meal is None:
        return False

    try:
        db.delete(users_meal)
        db.commit()
        return True
    except SQLAlchemyError:
        db.rollback()
        raise


def list_users_meals(db: Session, day: date) -> list[UsersMealsDb]:
    return (
        db.query(UsersMealsDb)
        .filter(cast(UsersMealsDb.created_at, Date) == day)
        .order_by(UsersMealsDb.created_at.asc(), UsersMealsDb.id.asc())
        .all()
    )


def list_users_products(
    db: Session,
    params: UsersProductQuery,
) -> list[UsersProductListItem]:
    quantity_measurement = func.coalesce(
        UsersProductsDb.quantity_measurement,
        IngredientsDb.average_size,
        0,
    )
    quantity = func.coalesce(UsersProductsDb.quantity, 1)
    total_measurement = quantity_measurement * quantity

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
        quantity=int(values[UsersProductAggregateField.QUANTITY.value]),
        quantity_measurement=float(
            values[UsersProductAggregateField.QUANTITY_MEASUREMENT.value]
        ),
        total_measurement=float(
            values[UsersProductAggregateField.TOTAL_MEASUREMENT.value]
        ),
    )
