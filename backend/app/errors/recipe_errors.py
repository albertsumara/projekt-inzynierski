class RecipeError(Exception):
    """Base exception for recipe validation errors."""


class RecipeDbError(RecipeError):
    """Base exception for recipe database errors."""


class RecipeNotFoundError(RecipeDbError):
    """Raised when a recipe with the given ID does not exist."""


class RecipeSortRequiresUserError(RecipeError):
    """Raised when sorting by user's products is requested without a user ID."""
