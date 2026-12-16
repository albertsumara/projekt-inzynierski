from sqlalchemy.orm import Session

from app.db.repositories.recipe_repository import list_recipes
from app.mappers import RecipeMapper
from app.schemas.recipe.recipe import ListRecipesRequest, ListRecipesResponse
from app.services.interfaces.recipe_service_interface import (
    RecipeServiceInterface,
)


class RecipeService(RecipeServiceInterface):
    @staticmethod
    def list_recipes(
        user_id: int,
        params: ListRecipesRequest,
        db: Session,
    ) -> ListRecipesResponse:
        # The user always comes from the token, so matching against the pantry
        # (owned products, sorting by them) is always for the logged-in user.
        query = RecipeMapper.to_recipe_query(user_id, params)
        return RecipeMapper.to_list_recipes_response(list_recipes(db, query))
