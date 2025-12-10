"""
Authentication endpoint tests.
Tests: register, login, refresh-token
"""

import pytest
import json
from uuid import UUID


class TestAuthRegister:
    """Test user registration endpoint"""

    def test_register_valid_user(self, client, test_db):
        """Test successful user registration"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "SecurePassword123!",
                "first_name": "John",
                "last_name": "Doe"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert data["role"] == "user"
        assert "id" in data
        assert "password" not in data  # Should never return password

    def test_register_duplicate_email(self, client, test_user):
        """Test registration with duplicate email fails"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user.email,  # Duplicate
                "username": "different_user",
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 409
        data = response.json()
        assert data["status_code"] == 409
        assert ("already exists" in data["message"].lower() or
                "already registered" in data["message"].lower())

    def test_register_duplicate_username(self, client, test_user):
        """Test registration with duplicate username fails"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "different@example.com",
                "username": test_user.username,  # Duplicate
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 409
        data = response.json()
        assert data["status_code"] == 409

    def test_register_invalid_email(self, client):
        """Test registration with invalid email format"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "invalid-email",  # Invalid
                "username": "testuser",
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 422

    def test_register_weak_password(self, client):
        """Test registration with weak password"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "weak"  # Less than 8 chars
            }
        )

        assert response.status_code == 422


class TestAuthLogin:
    """Test user login endpoint"""

    def test_login_valid_credentials(self, client, test_user):
        """Test successful login returns JWT token"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert "access_token" in data
        assert data["expires_in"] == 900  # 15 minutes

    def test_login_invalid_email(self, client):
        """Test login with non-existent email"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "SomePassword123!"
            }
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401
        assert "invalid" in data["message"].lower()

    def test_login_wrong_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "WrongPassword123!"  # Wrong password
            }
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401


class TestAuthRefreshToken:
    """Test token refresh endpoint"""

    def test_refresh_token_valid(self, client, test_user):
        """Test token refresh with valid token"""
        # First login to get token
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )

        token = login_response.json()["access_token"]

        # Then refresh
        response = client.post(
            "/api/v1/auth/refresh-token",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_refresh_token_invalid(self, client):
        """Test refresh with invalid token"""
        response = client.post(
            "/api/v1/auth/refresh-token",
            headers={"Authorization": "Bearer invalid.token.here"}
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401
