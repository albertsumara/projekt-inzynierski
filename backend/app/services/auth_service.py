import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError
from sqlalchemy.orm import Session

from app.db.models.user_db import USERS_NAME_LOWER_KEY
from app.db.repositories.user_repository import (
    add_user,
    get_user_by_id,
    get_user_by_name,
)
from app.errors.user_errors import (
    InvalidCredentialsError,
    InvalidTokenError,
    PasswordTooLongError,
    UserDbError,
    UsernameAlreadyExistsError,
    UserNotFoundError,
)
from app.mappers import UserMapper
from app.schemas.user.auth import AuthUserResponse, RegisterRequest, TokenResponse
from app.services.interfaces.auth_service_interface import AuthServiceInterface
from app.utils.database import raise_for_constraint

# Development-only fallback; the value is also set in backend/.env and .env.test.
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
# bcrypt only takes the first 72 bytes of a password into account.
MAX_PASSWORD_BYTES = 72


class AuthService(AuthServiceInterface):
    @staticmethod
    def register(request: RegisterRequest, db: Session) -> AuthUserResponse:
        if not AuthService._password_fits_bcrypt(request.password):
            raise PasswordTooLongError()

        user = UserMapper.to_user_db(
            request, AuthService._hash_password(request.password)
        )
        try:
            user = add_user(db, user)
        except SQLAlchemyIntegrityError as e:
            raise_for_constraint(
                e,
                {
                    "users_name_key": UsernameAlreadyExistsError,
                    USERS_NAME_LOWER_KEY: UsernameAlreadyExistsError,
                },
            )
            raise UserDbError("Database error.") from e
        return UserMapper.to_auth_user_response(user)

    @staticmethod
    def login(username: str, password: str, db: Session) -> TokenResponse:
        user = get_user_by_name(db, username.strip())
        if user is None or not AuthService._verify_password(
            password, user.password_hash
        ):
            raise InvalidCredentialsError()
        return TokenResponse(access_token=AuthService._create_access_token(user.id))

    @staticmethod
    def get_user_id_from_token(token: str, db: Session) -> int:
        user_id = AuthService._decode_access_token(token)
        if get_user_by_id(db, user_id) is None:
            raise InvalidTokenError()
        return user_id

    @staticmethod
    def get_user(user_id: int, db: Session) -> AuthUserResponse:
        user = get_user_by_id(db, user_id)
        if user is None:
            raise UserNotFoundError("User not found.")
        return UserMapper.to_auth_user_response(user)

    @staticmethod
    def _password_fits_bcrypt(password: str) -> bool:
        return len(password.encode("utf-8")) <= MAX_PASSWORD_BYTES

    @staticmethod
    def _hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        # bcrypt raises for longer passwords; such a password can never match.
        if not AuthService._password_fits_bcrypt(password):
            return False
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

    @staticmethod
    def _create_access_token(user_id: int) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
        return jwt.encode(
            {"sub": str(user_id), "exp": expire}, SECRET_KEY, algorithm=ALGORITHM
        )

    @staticmethod
    def _decode_access_token(token: str) -> int:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return int(payload["sub"])
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as error:
            raise InvalidTokenError() from error
