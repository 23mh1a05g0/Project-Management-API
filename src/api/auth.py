from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.dependencies import DBSession
from src.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from src.schemas.user import UserResponse
from src.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(payload: RegisterRequest, db: DBSession):
    """
    Create a new user account.

    - **email**: Must be a valid, unique email address
    - **password**: Must be at least 8 characters
    """
    return AuthService(db).register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Login and obtain a JWT token",
)
def login(payload: LoginRequest, db: DBSession):
    """
    Authenticate with email and password.

    Returns a **Bearer** JWT token to use in the `Authorization` header
    for all subsequent authenticated requests.
    """
    return AuthService(db).login(payload)
