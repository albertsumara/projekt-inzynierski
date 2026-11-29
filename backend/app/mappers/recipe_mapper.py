from collections.abc import Iterable

from app.db.models.product_db import MeasurementType, ProductDb
from app.db.models.recipe_db import RecipeDb
from app.db.models.recipe_db import RecipeDifficulty as DbRecipeDifficulty
from app.db.models.recipes_products_db import RecipesProductsDb
from app.db.queries.recipe_query import (
    RecipeListItem,
    RecipeQuery,
    RecipeSortColumn,
)
from app.schemas.recipe import (
    ListRecipesRequest,
    ListRecipesResponse,
    Recipe,
    RecipeDifficulty,
    RecipeFilters,
    RecipeNutrition,
    RecipeResponse,
    RecipeSeed,
    RecipeSeedProduct,
    RecipesProduct,
)
from app.schemas.sort import SortOrder


class RecipeMapper:
    @staticmethod
    def to_db_difficulty(difficulty: RecipeDifficulty) -> DbRecipeDifficulty:
        return DbRecipeDifficulty[difficulty.name]

    @staticmethod
    def to_recipe_query(request: ListRecipesRequest) -> RecipeQuery:
        filters = request.filters or RecipeFilters()
        sort = request.sort

        return RecipeQuery(
            user_id=request.user_id,
            id=filters.id,
            name=filters.name,
            time=filters.time,
            difficulties=tuple(
                RecipeMapper.to_db_difficulty(difficulty)
                for difficulty in filters.difficulty or ()
            ),
            is_vegetarian=filters.is_vegetarian,
            is_gluten_free=filters.is_gluten_free,
            products_count=filters.products_count,
            product_ids=frozenset(filters.product_ids or ()),
            match_all_products=filters.match_all_products,
            calories=filters.calories,
            protein=filters.protein,
            carbs=filters.carbs,
            fat=filters.fat,
            sort_by=RecipeSortColumn(sort.field.value) if sort else None,
            sort_order=sort.order if sort else SortOrder.ASC,
        )

    @staticmethod
    def to_recipe(data: RecipeDb) -> Recipe:
        return Recipe(
            id=data.id,
            name=data.name,
            time=data.time,
            difficulty=RecipeDifficulty(data.difficulty.value),
            recipes_products=[
                RecipeMapper.to_recipe_product(recipe_product)
                for recipe_product in data.recipes_products
            ],
            is_vegetarian=data.is_vegetarian,
            is_gluten_free=data.is_gluten_free,
            instruction=data.instruction,
        )

    @staticmethod
    def to_recipe_product(data: RecipesProductsDb) -> RecipesProduct:
        return RecipesProduct(
            product_id=data.product_id,
            product_name=data.product.name,
            quantity_measurement=float(data.quantity_measurement),
            quantity=data.quantity,
            measurement=RecipeMapper.to_measurement_unit(data.product),
        )

    @staticmethod
    def to_measurement_unit(product: ProductDb) -> str:
        if product.measurement_type == MeasurementType.COUNTABLE:
            return "pcs"
        elif product.measurement_type == MeasurementType.VOLUME:
            return "ml"
        return "g"

    @staticmethod
    def to_recipe_db(
        data: RecipeSeed,
        products: dict[int, ProductDb],
    ) -> RecipeDb:
        return RecipeDb(
            name=data.name,
            time=data.time,
            difficulty=RecipeMapper.to_db_difficulty(data.difficulty),
            is_vegetarian=data.is_vegetarian,
            is_gluten_free=data.is_gluten_free,
            instruction=data.instruction,
            recipes_products=[
                RecipeMapper.to_recipes_product_db(
                    ingredient, products[ingredient.id_ml]
                )
                for ingredient in data.ingredients
            ],
        )

    @staticmethod
    def to_recipes_product_db(
        data: RecipeSeedProduct,
        product: ProductDb,
    ) -> RecipesProductsDb:
        quantity_measurement = data.quantity_measurement
        if quantity_measurement is None:
            quantity_measurement = product.ingredients.average_size

        return RecipesProductsDb(
            product=product,
            quantity_measurement=round(quantity_measurement, 2),
            quantity=data.quantity,
        )

    @staticmethod
    def to_recipe_nutrition(data: RecipeListItem) -> RecipeNutrition:
        return RecipeNutrition(
            calories=round(data.calories, 2),
            protein=round(data.protein, 2),
            carbs=round(data.carbs, 2),
            fat=round(data.fat, 2),
        )

    @staticmethod
    def to_recipe_response(data: RecipeListItem) -> RecipeResponse:
        return RecipeResponse(
            recipe=RecipeMapper.to_recipe(data.recipe),
            recipe_nutrition=RecipeMapper.to_recipe_nutrition(data),
            owned_product_ids=data.owned_product_ids,
        )

    @staticmethod
    def to_list_recipes_response(
        data: Iterable[RecipeListItem],
    ) -> ListRecipesResponse:
        return ListRecipesResponse(
            recipes=[RecipeMapper.to_recipe_response(row) for row in data]
        )
