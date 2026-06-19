"""
Unit tests for the authentication service.

Tests password hashing, JWT operations, and registration/login business logic
independent of the database (uses test DB session from conftest).
"""
import pytest
from unittest.mock import MagicMock, patch

from src.core.security import hash_password, verify_password, create_access_token, decode_access_token
from src.core.exceptions import ConflictError, AuthenticationError
from src.services.auth_service import AuthService
from src.schemas.auth import RegisterRequest, LoginRequest


# ---------------------------------------------------------------------------
# Security utilities
# ---------------------------------------------------------------------------


class TestPasswordHashing:
    def test_hash_is_not_plain_text(self):
        hashed = hash_password("mysecretpassword")
        assert hashed != "mysecretpassword"

    def test_verify_correct_password(self):
        hashed = hash_password("mysecretpassword")
        assert verify_password("mysecretpassword", hashed) is True

    def test_reject_wrong_password(self):
        hashed = hash_password("mysecretpassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_different_hashes_for_same_password(self):
        """bcrypt salts ensure two hashes of the same password differ."""
        h1 = hash_password("same_password")
        h2 = hash_password("same_password")
        assert h1 != h2


class TestJWT:
    def test_create_and_decode_token(self):
        token = create_access_token(subject="user@example.com")
        assert token is not None
        decoded = decode_access_token(token)
        assert decoded == "user@example.com"

    def test_invalid_token_returns_none(self):
        result = decode_access_token("not.a.valid.token")
        assert result is None

    def test_tampered_token_returns_none(self):
        token = create_access_token(subject="user@example.com")
        tampered = token[:-5] + "XXXXX"
        assert decode_access_token(tampered) is None


# ---------------------------------------------------------------------------
# AuthService business logic
# ---------------------------------------------------------------------------


class TestAuthService:
    def test_register_new_user(self, db_session):
        service = AuthService(db_session)
        payload = RegisterRequest(email="new@example.com", password="securepassword123")
        user_response = service.register(payload)

        assert user_response.email == "new@example.com"
        assert user_response.is_active is True
        assert user_response.id is not None

    def test_register_duplicate_email_raises_conflict(self, db_session):
        service = AuthService(db_session)
        payload = RegisterRequest(email="dup@example.com", password="securepassword123")
        service.register(payload)

        with pytest.raises(ConflictError):
            service.register(payload)

    def test_login_valid_credentials(self, db_session):
        service = AuthService(db_session)
        service.register(RegisterRequest(email="login@example.com", password="mypassword99"))

        token_response = service.login(LoginRequest(email="login@example.com", password="mypassword99"))
        assert token_response.access_token is not None
        assert token_response.token_type == "bearer"

    def test_login_wrong_password_raises_auth_error(self, db_session):
        service = AuthService(db_session)
        service.register(RegisterRequest(email="wrongpass@example.com", password="correctpass"))

        with pytest.raises(AuthenticationError):
            service.login(LoginRequest(email="wrongpass@example.com", password="wrongpass"))

    def test_login_nonexistent_user_raises_auth_error(self, db_session):
        service = AuthService(db_session)
        with pytest.raises(AuthenticationError):
            service.login(LoginRequest(email="ghost@example.com", password="password123"))

    def test_password_min_length_validation(self):
        with pytest.raises(Exception):
            RegisterRequest(email="x@example.com", password="short")
