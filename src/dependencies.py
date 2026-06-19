from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.exceptions import AuthenticationError
from src.core.security import decode_access_token
from src.database.base import get_db
from src.database.models import User
from src.database.repository import UserRepository

http_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(http_bearer)
    ],
    db: Session = Depends(get_db),
) -> User:
    """
    FastAPI dependency — extracts and validates the Bearer JWT,
    then loads the corresponding User from the database.
    Raises 401 if token is missing, invalid, or user not found.
    """
    if not credentials:
        raise AuthenticationError("Authorization header is missing")

    email = decode_access_token(credentials.credentials)
    if not email:
        raise AuthenticationError("Token is invalid or expired")

    user: User | None = UserRepository(db).get_by_email(email)
    if not user:
        raise AuthenticationError("User belonging to this token no longer exists")
    if not user.is_active:
        raise AuthenticationError("User account is deactivated")

    return user


# Convenience type alias used in route signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
DBSession = Annotated[Session, Depends(get_db)]
