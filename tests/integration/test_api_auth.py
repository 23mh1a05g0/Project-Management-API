"""
Integration tests for authentication API endpoints.
Tests the full HTTP request/response cycle including DB interaction.
"""
import pytest


class TestRegisterEndpoint:
    def test_register_success_returns_201(self, client):
        response = client.post(
            "/api/auth/register",
            json={"email": "newuser@example.com", "password": "strongpassword"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["is_active"] is True
        assert "id" in data
        assert "hashed_password" not in data  # Never exposed

    def test_register_duplicate_email_returns_409(self, client):
        payload = {"email": "dup@example.com", "password": "password123"}
        client.post("/api/auth/register", json=payload)
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 409
        assert "already registered" in response.json()["detail"].lower()

    def test_register_invalid_email_returns_422(self, client):
        response = client.post(
            "/api/auth/register",
            json={"email": "not-an-email", "password": "password123"},
        )
        assert response.status_code == 422

    def test_register_short_password_returns_422(self, client):
        response = client.post(
            "/api/auth/register",
            json={"email": "valid@example.com", "password": "short"},
        )
        assert response.status_code == 422

    def test_register_missing_fields_returns_422(self, client):
        response = client.post("/api/auth/register", json={})
        assert response.status_code == 422


class TestLoginEndpoint:
    def test_login_success_returns_token(self, client, registered_user):
        response = client.post(
            "/api/auth/login",
            json={"email": "pytest@example.com", "password": "pytest_password123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 20

    def test_login_wrong_password_returns_401(self, client, registered_user):
        response = client.post(
            "/api/auth/login",
            json={"email": "pytest@example.com", "password": "wrongpassword"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_user_returns_401(self, client):
        response = client.post(
            "/api/auth/login",
            json={"email": "ghost@example.com", "password": "password123"},
        )
        assert response.status_code == 401

    def test_login_missing_fields_returns_422(self, client):
        response = client.post("/api/auth/login", json={"email": "only@example.com"})
        assert response.status_code == 422


class TestGetMeEndpoint:
    def test_get_me_authenticated_returns_user(self, client, auth_headers, registered_user):
        response = client.get("/api/users/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "pytest@example.com"

    def test_get_me_no_token_returns_401(self, client):
        response = client.get("/api/users/me")
        assert response.status_code == 401

    def test_get_me_invalid_token_returns_401(self, client):
        response = client.get(
            "/api/users/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert response.status_code == 401
