"""
Tests for Authentication Router Endpoints

Complete test suite for 6 auth endpoints with success/error cases
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.main import app
from app.models.user import User
from app.core.security import create_access_token, hash_password
from app.core.database import get_db


@pytest_asyncio.fixture
async def test_client(db_session: AsyncSession):
    """Create test client with database session override"""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    # Clean up
    app.dependency_overrides.clear()


class TestAuthRegister:
    """Tests for POST /auth/register endpoint"""

    @pytest.mark.asyncio
    async def test_register_user_success(self, test_client: AsyncClient):
        """Test successful user registration"""
        response = await test_client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePassword123",
                "username": "newuser"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["email"] == "newuser@example.com"
        assert data["data"]["username"] == "newuser"
        assert "id" in data["data"]
        assert "password" not in data["data"]

    @pytest.mark.asyncio
    async def test_register_user_duplicate_email(self, test_client: AsyncClient):
        """Test registration fails with duplicate email"""
        # First registration
        first_response = await test_client.post(
            "/auth/register",
            json={"email": "existing@example.com", "password": "Pass12345", "username": "existing"}
        )
        # Debug: check if first registration succeeded
        assert first_response.status_code == 201, f"First registration failed: {first_response.json()}"

        # Second registration with same email
        response = await test_client.post(
            "/auth/register",
            json={"email": "existing@example.com", "password": "Pass45678", "username": "existing2"}
        )
        assert response.status_code == 409
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "USER_ALREADY_EXISTS"

    @pytest.mark.asyncio
    async def test_register_user_invalid_email(self, test_client: AsyncClient):
        """Test registration fails with invalid email"""
        response = await test_client.post(
            "/auth/register",
            json={"email": "not-an-email", "password": "Pass123", "username": "test"}
        )
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_register_user_short_password(self, test_client: AsyncClient):
        """Test registration fails with short password"""
        response = await test_client.post(
            "/auth/register",
            json={"email": "test@example.com", "password": "short", "username": "test"}
        )
        assert response.status_code == 422  # Validation error


class TestAuthLogin:
    """Tests for POST /auth/login endpoint"""

    @pytest.mark.asyncio
    async def test_login_user_success(self, test_client: AsyncClient):
        """Test successful login"""
        # Register first
        await test_client.post(
            "/auth/register",
            json={"email": "user@example.com", "password": "SecurePass123", "username": "user"}
        )

        # Login
        response = await test_client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "SecurePass123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_user_wrong_password(self, test_client: AsyncClient):
        """Test login fails with wrong password"""
        # Register first
        await test_client.post(
            "/auth/register",
            json={"email": "user2@example.com", "password": "CorrectPass123", "username": "user2"}
        )

        # Login with wrong password
        response = await test_client.post(
            "/auth/login",
            json={"email": "user2@example.com", "password": "WrongPass123"}
        )
        assert response.status_code == 401
        data = response.json()
        assert "error" in data

    @pytest.mark.asyncio
    async def test_login_user_not_found(self, test_client: AsyncClient):
        """Test login fails with non-existent user"""
        response = await test_client.post(
            "/auth/login",
            json={"email": "nonexistent@example.com", "password": "Pass123"}
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "USER_NOT_FOUND"


class TestAuthGetMe:
    """Tests for GET /auth/me endpoint"""

    @pytest.mark.asyncio
    async def test_get_current_user_success(self, test_client: AsyncClient):
        """Test get current user endpoint"""
        # Register and login
        await test_client.post(
            "/auth/register",
            json={"email": "me@example.com", "password": "Pass12345", "username": "meuser"}
        )
        login_response = await test_client.post(
            "/auth/login",
            json={"email": "me@example.com", "password": "Pass12345"}
        )
        token = login_response.json()["data"]["access_token"]

        # Get current user
        response = await test_client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["email"] == "me@example.com"

    @pytest.mark.asyncio
    async def test_get_current_user_no_token(self, test_client: AsyncClient):
        """Test get current user fails without token"""
        response = await test_client.get("/auth/me")
        assert response.status_code == 403  # Missing auth header

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self, test_client: AsyncClient):
        """Test get current user fails with invalid token"""
        response = await test_client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        assert response.status_code == 401


class TestAuthRefresh:
    """Tests for POST /auth/refresh endpoint"""

    @pytest.mark.asyncio
    async def test_refresh_token_success(self, test_client: AsyncClient):
        """Test token refresh"""
        # Register and login
        await test_client.post(
            "/auth/register",
            json={"email": "refresh@example.com", "password": "Pass12345", "username": "refresh"}
        )
        login_response = await test_client.post(
            "/auth/login",
            json={"email": "refresh@example.com", "password": "Pass12345"}
        )
        refresh_token = login_response.json()["data"]["refresh_token"]

        # Refresh
        response = await test_client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "access_token" in data["data"]

    @pytest.mark.asyncio
    async def test_refresh_token_invalid(self, test_client: AsyncClient):
        """Test refresh fails with invalid token"""
        response = await test_client.post(
            "/auth/refresh",
            json={"refresh_token": "invalid_refresh_token"}
        )
        assert response.status_code == 401


class TestAuthLogout:
    """Tests for POST /auth/logout endpoint"""

    @pytest.mark.asyncio
    async def test_logout_user_success(self, test_client: AsyncClient):
        """Test logout endpoint"""
        # Register and login
        await test_client.post(
            "/auth/register",
            json={"email": "logout@example.com", "password": "Pass12345", "username": "logout"}
        )
        login_response = await test_client.post(
            "/auth/login",
            json={"email": "logout@example.com", "password": "Pass12345"}
        )
        token = login_response.json()["data"]["access_token"]

        # Logout
        response = await test_client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_logout_user_no_token(self, test_client: AsyncClient):
        """Test logout fails without token"""
        response = await test_client.post("/auth/logout")
        assert response.status_code == 403  # Missing auth header


class TestAuthVerifyAdmin:
    """Tests for GET /auth/admin/verify endpoint"""

    @pytest.mark.asyncio
    async def test_verify_admin_success(self, test_client: AsyncClient, db_session: AsyncSession):
        """Test admin verification"""
        # Create admin user manually
        admin_user = User(
            email="admin@example.com",
            password_hash=hash_password("AdminPass123"),
            is_active=True
        )
        db_session.add(admin_user)
        await db_session.commit()
        await db_session.refresh(admin_user)

        # Create admin token
        token = create_access_token(user_id=str(admin_user.id), role="admin")

        response = await test_client.get(
            "/auth/admin/verify",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["role"] == "admin"

    @pytest.mark.asyncio
    async def test_verify_admin_not_admin(self, test_client: AsyncClient):
        """Test admin verification fails for non-admin user"""
        # Register normal user and login
        await test_client.post(
            "/auth/register",
            json={"email": "normaluser@example.com", "password": "Pass12345", "username": "normal"}
        )
        login_response = await test_client.post(
            "/auth/login",
            json={"email": "normaluser@example.com", "password": "Pass12345"}
        )
        token = login_response.json()["data"]["access_token"]

        # Try to verify as admin
        response = await test_client.get(
            "/auth/admin/verify",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403
