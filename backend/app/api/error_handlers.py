from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.errors.image_errors import ImageError
from app.errors.product_errors import (
    ProductIdMlAlreadyExistsError,
    ProductNameAlreadyExistsError,
    ProductNotFoundError,
)
from app.errors.recipe_errors import RecipeNotFoundError
from app.errors.user_errors import (
    InvalidCredentialsError,
    InvalidTokenError,
    PasswordTooLongError,
    UsernameAlreadyExistsError,
    UserNotFoundError,
    UsersGoalConflictError,
    UsersGoalNotFoundError,
    UsersMealNotFoundError,
    UsersProductNotFoundError,
    UsersProfileNotFoundError,
    UsersSummaryRangeError,
    UsersWeightAlreadyExistsError,
    UsersWeightNotFoundError,
)

# Domain error -> (HTTP status, message used when the error has none).
ERROR_RESPONSES: dict[type[Exception], tuple[int, str]] = {
    UserNotFoundError: (status.HTTP_404_NOT_FOUND, "User not found."),
    UsersProfileNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        "User's profile not found.",
    ),
    UsersGoalNotFoundError: (status.HTTP_404_NOT_FOUND, "User's goal not found."),
    UsersProductNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        "User's product not found.",
    ),
    UsersMealNotFoundError: (status.HTTP_404_NOT_FOUND, "User's meal not found."),
    UsersWeightNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        "User's weight not found.",
    ),
    ProductNotFoundError: (status.HTTP_404_NOT_FOUND, "Product not found."),
    RecipeNotFoundError: (status.HTTP_404_NOT_FOUND, "Recipe not found."),
    ProductNameAlreadyExistsError: (
        status.HTTP_409_CONFLICT,
        "Product with this name already exists.",
    ),
    ProductIdMlAlreadyExistsError: (
        status.HTTP_409_CONFLICT,
        "Product with this id_ml already exists.",
    ),
    UsersGoalConflictError: (
        status.HTTP_409_CONFLICT,
        "The goal was changed by another request. Try again.",
    ),
    UsersWeightAlreadyExistsError: (
        status.HTTP_409_CONFLICT,
        "Today's weight is already saved. Edit the existing entry instead.",
    ),
    UsersSummaryRangeError: (
        status.HTTP_400_BAD_REQUEST,
        "Invalid summary date range.",
    ),
    PasswordTooLongError: (
        status.HTTP_400_BAD_REQUEST,
        "Password must be at most 72 bytes long.",
    ),
    UsernameAlreadyExistsError: (
        status.HTTP_409_CONFLICT,
        "Username already exists.",
    ),
    InvalidCredentialsError: (
        status.HTTP_401_UNAUTHORIZED,
        "Invalid username or password.",
    ),
    InvalidTokenError: (
        status.HTTP_401_UNAUTHORIZED,
        "Could not validate credentials.",
    ),
    # Covers every ImageError subclass (format, size, content type, ...).
    ImageError: (status.HTTP_400_BAD_REQUEST, "Invalid image."),
}


def register_error_handlers(app: FastAPI) -> None:
    for error_class, (status_code, default_message) in ERROR_RESPONSES.items():
        app.add_exception_handler(
            error_class, _make_handler(status_code, default_message)
        )


def _make_handler(status_code: int, default_message: str):
    async def handler(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status_code,
            content={"detail": str(exc) or default_message},
            # 401 must tell the client which auth scheme to use.
            headers=(
                {"WWW-Authenticate": "Bearer"}
                if status_code == status.HTTP_401_UNAUTHORIZED
                else None
            ),
        )

    return handler
