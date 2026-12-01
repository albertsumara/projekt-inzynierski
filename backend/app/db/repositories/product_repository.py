from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, contains_eager, joinedload

from app.db.filters import apply_number_filter
from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import ProductDb
from app.db.queries.common import SortOrder
from app.db.queries.product_query import ProductQuery, ProductSortColumn


def add_product(db: Session, product: ProductDb) -> ProductDb:
    try:
        db.add(product)
        db.commit()
        db.refresh(product)
        return product
    except SQLAlchemyError:
        db.rollback()
        raise


def get_product_by_id(db: Session, product_id: int) -> ProductDb | None:
    query = (
        select(ProductDb)
        .options(joinedload(ProductDb.ingredients))
        .where(ProductDb.id == product_id)
    )
    return db.execute(query).unique().scalar_one_or_none()


def get_product_by_ml(db: Session, id_ml: int) -> ProductDb | None:
    query = select(ProductDb).where(ProductDb.id_ml == id_ml)
    return db.execute(query).scalar_one_or_none()


def get_products_by_ml_ids(
    db: Session,
    ids_ml: Collection[int],
    *,
    with_ingredients: bool = False,
) -> list[ProductDb]:
    if not ids_ml:
        return []

    query = select(ProductDb).where(ProductDb.id_ml.in_(ids_ml))
    if with_ingredients:
        query = query.options(joinedload(ProductDb.ingredients))
    return list(db.execute(query).scalars().all())


def get_product_ml_ids(db: Session) -> set[int]:
    query = select(ProductDb.id_ml)
    return set(db.execute(query).scalars().all())


def list_products(db: Session, params: ProductQuery) -> list[ProductDb]:
    query = (
        db.query(ProductDb)
        .join(ProductDb.ingredients)
        .options(contains_eager(ProductDb.ingredients))
    )

    if params.id is not None:
        query = query.filter(ProductDb.id == params.id)

    if params.id_ml is not None:
        query = query.filter(ProductDb.id_ml == params.id_ml)

    number_filters = (
        (IngredientsDb.calories, params.calories),
        (IngredientsDb.protein, params.protein),
        (IngredientsDb.carbs, params.carbs),
        (IngredientsDb.fat, params.fat),
        (IngredientsDb.average_size, params.average_size),
        (IngredientsDb.shelf_life, params.shelf_life),
    )
    for column, number_filter in number_filters:
        if number_filter is not None:
            query = apply_number_filter(query, column, number_filter)

    if params.sort_by is not None:
        sort_columns = {
            ProductSortColumn.NAME: ProductDb.name,
            ProductSortColumn.CALORIES: IngredientsDb.calories,
            ProductSortColumn.PROTEIN: IngredientsDb.protein,
            ProductSortColumn.CARBS: IngredientsDb.carbs,
            ProductSortColumn.FAT: IngredientsDb.fat,
            ProductSortColumn.SHELF_LIFE: IngredientsDb.shelf_life,
        }

        column = sort_columns[params.sort_by]
        if params.sort_order == SortOrder.ASC:
            query = query.order_by(column.asc())
        else:
            query = query.order_by(column.desc())

    return query.all()
