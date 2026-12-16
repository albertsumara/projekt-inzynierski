from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.schemas.user.auth import AuthUserResponse, RegisterRequest, TokenResponse


class AuthServiceInterface(ABC):
    @abstractmethod
    def register(self, request: RegisterRequest, db: Session) -> AuthUserResponse:
        pass

    @abstractmethod
    def login(self, username: str, password: str, db: Session) -> TokenResponse:
        pass

    @abstractmethod
    def get_user_id_from_token(self, token: str, db: Session) -> int:
        pass

    @abstractmethod
    def get_user(self, user_id: int, db: Session) -> AuthUserResponse:
        pass
