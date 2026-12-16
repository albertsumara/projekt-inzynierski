from abc import ABC, abstractmethod

from app.schemas.recipe.recipe import ListRecipesRequest, ListRecipesResponse
from sqlalchemy.orm import Session


class RecipeServiceInterface(ABC):
    @abstractmethod
    def list_recipes(
        self,
        user_id: int,
        params: ListRecipesRequest,
        db: Session,
    ) -> ListRecipesResponse:
        pass
