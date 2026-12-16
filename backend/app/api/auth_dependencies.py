from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.auth_service import AuthService

# Reads "Authorization: Bearer <token>"; a missing header gives 401.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

auth_service = AuthService()


def get_current_user_id(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> int:
    """The logged-in user's id, taken only from the verified token."""
    return auth_service.get_user_id_from_token(token, db)


CurrentUserId = Annotated[int, Depends(get_current_user_id)]
