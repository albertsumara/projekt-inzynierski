from sqlalchemy.orm import Session

from app.db.repositories.recipe_repository import list_recipes
from app.errors.recipe_errors import RecipeSortRequiresUserError
from app.mappers import RecipeMapper
from app.schemas.recipe.recipe import (
    ListRecipesRequest,
    ListRecipesResponse,
    RecipeSortField,
)
from app.services.interfaces.recipe_service_interface import (
    RecipeServiceInterface,
)


class RecipeService(RecipeServiceInterface):
    @staticmethod
    def list_recipes(params: ListRecipesRequest, db: Session) -> ListRecipesResponse:
        RecipeService._validate_sort(params)
        query = RecipeMapper.to_recipe_query(params)
        return RecipeMapper.to_list_recipes_response(list_recipes(db, query))

    @staticmethod
    def _validate_sort(params: ListRecipesRequest) -> None:
        sorts_by_owned_products = (
            params.sort is not None
            and params.sort.field == RecipeSortField.OWNED_PRODUCTS_COUNT
        )
        if sorts_by_owned_products and params.user_id is None:
            raise RecipeSortRequiresUserError(
                "user_id is required to sort by owned products."
            )
