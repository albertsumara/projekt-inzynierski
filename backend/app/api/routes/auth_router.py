from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.user_db import UserDb
from app.schemas.user.auth import AuthUserResponse, RegisterRequest, TokenResponse
from app.services.auth_service import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)


class AuthRouter:
    def __init__(self):
        self.router = APIRouter(prefix="/auth")
        self.router.post(
            "/register",
            status_code=status.HTTP_201_CREATED,
            response_model=AuthUserResponse,
        )(self.register)
        self.router.post(
            "/login",
            response_model=TokenResponse,
        )(self.login)
        self.router.get(
            "/me",
            response_model=AuthUserResponse,
        )(self.me)

    def register(
        self,
        request: RegisterRequest,
        db: Annotated[Session, Depends(get_db)],
    ):
        existing = db.query(UserDb).filter(UserDb.name == request.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username already exists",
            )

        user = UserDb(
            name=request.name,
            password_hash=hash_password(request.password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return AuthUserResponse(id=user.id, name=user.name)

    def login(
        self,
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        db: Annotated[Session, Depends(get_db)],
    ):
        user = db.query(UserDb).filter(UserDb.name == form_data.username).first()
        if (
            not user
            or not user.password_hash
            or not verify_password(form_data.password, user.password_hash)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = create_access_token(user_id=user.id, username=user.name)
        return TokenResponse(access_token=token)

    def me(
        self,
        current_user: Annotated[UserDb, Depends(get_current_user)],
    ):
        return AuthUserResponse(id=current_user.id, name=current_user.name)

    def get_router(self) -> APIRouter:
        return self.router