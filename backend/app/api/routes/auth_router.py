from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.auth_dependencies import CurrentUserId
from app.db.database import get_db
from app.schemas.user.auth import AuthUserResponse, RegisterRequest, TokenResponse
from app.services.auth_service import AuthService
from app.services.interfaces.auth_service_interface import AuthServiceInterface


class AuthRouter:
    def __init__(self, service: AuthServiceInterface | None = None):
        self.service = service if service is not None else AuthService()
        self.router = APIRouter()

        self.router.post(
            "/auth/register",
            status_code=status.HTTP_201_CREATED,
            response_model=AuthUserResponse,
        )(self.register)
        self.router.post(
            "/auth/login",
            response_model=TokenResponse,
        )(self.login)
        self.router.get(
            "/auth/me",
            response_model=AuthUserResponse,
        )(self.me)

    def register(
        self,
        request: RegisterRequest,
        db: Annotated[Session, Depends(get_db)],
    ):
        return self.service.register(request, db)

    def login(
        self,
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db: Annotated[Session, Depends(get_db)],
    ):
        return self.service.login(form_data.username, form_data.password, db)

    def me(
        self,
        user_id: CurrentUserId,
        db: Annotated[Session, Depends(get_db)],
    ):
        return self.service.get_user(user_id, db)

    def get_router(self) -> APIRouter:
        return self.router
