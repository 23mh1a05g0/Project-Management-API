from sqlalchemy.orm import Session

from src.core.exceptions import AuthenticationError, ConflictError
from src.core.security import create_access_token, hash_password, verify_password
from src.database.models import User
from src.database.repository import UserRepository
from src.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from src.schemas.user import UserResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def register(self, payload: RegisterRequest) -> UserResponse:
        """Register a new user. Raises ConflictError if email is already taken."""
        existing = self.repo.get_by_email(payload.email)
        if existing:
            raise ConflictError(f"Email '{payload.email}' is already registered")

        hashed = hash_password(payload.password)
        user = self.repo.create_user(email=payload.email, hashed_password=hashed)
        return UserResponse.model_validate(user)

    def login(self, payload: LoginRequest) -> TokenResponse:
        """Authenticate user and return a JWT access token."""
        user: User | None = self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")

        token = create_access_token(subject=user.email)
        return TokenResponse(access_token=token)
