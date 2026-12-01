from enum import Enum
from typing import Any

from sqlalchemy import func
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy.sql.selectable import Subquery

from app.db.filters import apply_number_filter
from app.db.models.ingredients_db import IngredientsDb
from app.db.models.product_db import ProductDb
from app.db.models.recipe_db import RecipeDb
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.models.users_products_db import UsersProductsDb
from app.db.queries.common import SortOrder
from app.db.queries.recipe_query import (
    RecipeListItem,
    RecipeQuery,
    RecipeSortColumn,
)


class RecipeAggregateField(str, Enum):
    RECIPE_ID = "recipe_id"
    PRODUCTS_COUNT = "products_count"
    TOTAL_WEIGHT = "total_weight"
    CALORIES = "calories"
    PROTEIN = "protein"
    CARBS = "carbs"
    FAT = "fat"
    OWNED_PRODUCTS_COUNT = "owned_products_count"
    OWNED_PRODUCT_IDS = "owned_product_ids"


def get_recipe_products(db: Session, recipe_id: int) -> list[RecipesProductsDb]:
    return (
        db.query(RecipesProductsDb)
        .options(joinedload(RecipesProductsDb.product))
        .filter(RecipesProductsDb.recipe_id == recipe_id)
        .all()
    )


def list_recipes(db: Session, params: RecipeQuery) -> list[RecipeListItem]:
    recipe_stats = get_recipe_stats(db)
    nutrition_fields = (
        RecipeAggregateField.CALORIES,
        RecipeAggregateField.PROTEIN,
        RecipeAggregateField.CARBS,
        RecipeAggregateField.FAT,
    )
    products_count = func.coalesce(
        recipe_stats.c[RecipeAggregateField.PRODUCTS_COUNT.value], 0
    )

    owned_stats = None
    owned_products_count = None
    if params.user_id is not None:
        owned_stats = get_owned_products_stats(db, params.user_id)
        owned_products_count = func.coalesce(
            owned_stats.c[RecipeAggregateField.OWNED_PRODUCTS_COUNT.value], 0
        )

    query = (
        db.query(
            RecipeDb,
            *(
                func.coalesce(recipe_stats.c[field.value], 0).label(field.value)
                for field in nutrition_fields
            ),
            *(
                [
                    owned_stats.c[RecipeAggregateField.OWNED_PRODUCT_IDS.value].label(
                        RecipeAggregateField.OWNED_PRODUCT_IDS.value
                    )
                ]
                if owned_stats is not None
                else []
            ),
        )
        .options(
            selectinload(RecipeDb.recipes_products).joinedload(
                RecipesProductsDb.product
            )
        )
        .outerjoin(
            recipe_stats,
            recipe_stats.c[RecipeAggregateField.RECIPE_ID.value] == RecipeDb.id,
        )
    )
    if owned_stats is not None:
        query = query.outerjoin(
            owned_stats,
            owned_stats.c[RecipeAggregateField.RECIPE_ID.value] == RecipeDb.id,
        )

    if params.id is not None:
        query = query.filter(RecipeDb.id == params.id)

    if params.name is not None:
        query = query.filter(RecipeDb.name.icontains(params.name, autoescape=True))

    if params.time is not None:
        query = apply_number_filter(query, RecipeDb.time, params.time)

    if params.products_count is not None:
        query = apply_number_filter(query, products_count, params.products_count)

    for field in nutrition_fields:
        number_filter = getattr(params, field.value)
        if number_filter is not None:
            query = apply_number_filter(
                query,
                func.coalesce(recipe_stats.c[field.value], 0),
                number_filter,
            )

    if params.difficulties:
        query = query.filter(RecipeDb.difficulty.in_(params.difficulties))

    if params.is_vegetarian is not None:
        query = query.filter(RecipeDb.is_vegetarian == params.is_vegetarian)

    if params.is_gluten_free is not None:
        query = query.filter(RecipeDb.is_gluten_free == params.is_gluten_free)

    if params.product_ids:
        products_query = db.query(RecipesProductsDb.recipe_id).filter(
            RecipesProductsDb.product_id.in_(params.product_ids)
        )

        if params.match_all_products:
            products_query = products_query.group_by(
                RecipesProductsDb.recipe_id
            ).having(
                func.count(func.distinct(RecipesProductsDb.product_id))
                == len(params.product_ids)
            )
        else:
            products_query = products_query.distinct()

        query = query.filter(RecipeDb.id.in_(products_query))

    if params.sort_by is not None:
        sort_columns = {
            RecipeSortColumn.NAME: RecipeDb.name,
            RecipeSortColumn.TIME: RecipeDb.time,
            RecipeSortColumn.DIFFICULTY: RecipeDb.difficulty,
            RecipeSortColumn.PRODUCTS_COUNT: products_count,
            RecipeSortColumn.CALORIES: func.coalesce(
                recipe_stats.c[RecipeAggregateField.CALORIES.value], 0
            ),
            RecipeSortColumn.PROTEIN: func.coalesce(
                recipe_stats.c[RecipeAggregateField.PROTEIN.value], 0
            ),
            RecipeSortColumn.CARBS: func.coalesce(
                recipe_stats.c[RecipeAggregateField.CARBS.value], 0
            ),
            RecipeSortColumn.FAT: func.coalesce(
                recipe_stats.c[RecipeAggregateField.FAT.value], 0
            ),
            RecipeSortColumn.TOTAL_WEIGHT: func.coalesce(
                recipe_stats.c[RecipeAggregateField.TOTAL_WEIGHT.value], 0
            ),
        }
        if owned_products_count is not None:
            sort_columns[RecipeSortColumn.OWNED_PRODUCTS_COUNT] = owned_products_count

        column = sort_columns[params.sort_by]
        if params.sort_order == SortOrder.ASC:
            query = query.order_by(column.asc(), RecipeDb.id.asc())
        else:
            query = query.order_by(column.desc(), RecipeDb.id.asc())

    includes_owned_products = owned_stats is not None
    return [_to_recipe_list_item(row, includes_owned_products) for row in query.all()]


def _to_recipe_list_item(
    row: Row[Any], includes_owned_products: bool
) -> RecipeListItem:
    values = row._mapping
    owned_product_ids = None
    if includes_owned_products:
        owned_product_ids = sorted(
            values[RecipeAggregateField.OWNED_PRODUCT_IDS.value] or []
        )

    return RecipeListItem(
        recipe=row[0],
        calories=float(values[RecipeAggregateField.CALORIES.value]),
        protein=float(values[RecipeAggregateField.PROTEIN.value]),
        carbs=float(values[RecipeAggregateField.CARBS.value]),
        fat=float(values[RecipeAggregateField.FAT.value]),
        owned_product_ids=owned_product_ids,
    )


def get_recipe_stats(db: Session) -> Subquery:
    ingredient_weight = (
        RecipesProductsDb.quantity_measurement * RecipesProductsDb.quantity
    )
    nutrient_columns = (
        (RecipeAggregateField.CALORIES, IngredientsDb.calories),
        (RecipeAggregateField.PROTEIN, IngredientsDb.protein),
        (RecipeAggregateField.CARBS, IngredientsDb.carbs),
        (RecipeAggregateField.FAT, IngredientsDb.fat),
    )
    nutrient_totals = [
        func.sum(func.coalesce(nutrient_column, 0) * ingredient_weight / 100).label(
            field.value
        )
        for field, nutrient_column in nutrient_columns
    ]

    return (
        db.query(
            RecipesProductsDb.recipe_id.label(RecipeAggregateField.RECIPE_ID.value),
            func.count(func.distinct(RecipesProductsDb.product_id)).label(
                RecipeAggregateField.PRODUCTS_COUNT.value
            ),
            func.sum(ingredient_weight).label(RecipeAggregateField.TOTAL_WEIGHT.value),
            *nutrient_totals,
        )
        .join(ProductDb, ProductDb.id == RecipesProductsDb.product_id)
        .outerjoin(IngredientsDb, IngredientsDb.product_id == ProductDb.id)
        .group_by(RecipesProductsDb.recipe_id)
        .subquery()
    )


def get_owned_products_stats(db: Session, user_id: int) -> Subquery:
    users_product_ids = (
        db.query(UsersProductsDb.product_id)
        .filter(UsersProductsDb.user_id == user_id)
        .distinct()
        .subquery()
    )

    return (
        db.query(
            RecipesProductsDb.recipe_id.label(RecipeAggregateField.RECIPE_ID.value),
            func.count(func.distinct(RecipesProductsDb.product_id)).label(
                RecipeAggregateField.OWNED_PRODUCTS_COUNT.value
            ),
            func.array_agg(func.distinct(RecipesProductsDb.product_id)).label(
                RecipeAggregateField.OWNED_PRODUCT_IDS.value
            ),
        )
        .join(
            users_product_ids,
            users_product_ids.c.product_id == RecipesProductsDb.product_id,
        )
        .group_by(RecipesProductsDb.recipe_id)
        .subquery()
    )
