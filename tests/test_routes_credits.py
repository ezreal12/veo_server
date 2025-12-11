"""
Tests for Credits Router Endpoints

Complete test suite for 4 credit endpoints with success/error cases
Minimum 15 test cases covering all scenarios
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from app.main import app
from app.models.user import User
from app.models.credit import Credit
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


@pytest_asyncio.fixture
async def test_user_with_credits(db_session: AsyncSession):
    """Create test user with credit account"""
    user = User(
        email="credituser@example.com",
        password_hash=hash_password("TestPass123"),
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create credit account for user
    credit = Credit(
        user_id=user.id,
        available_credits=100.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()
    await db_session.refresh(credit)

    # Create access token
    token = create_access_token(user_id=str(user.id))

    return {"user": user, "credit": credit, "token": token}


class TestGetCreditBalance:
    """Tests for GET /credits/balance endpoint"""

    @pytest.mark.asyncio
    async def test_get_balance_success(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test successfully get user's credit balance"""
        token = test_user_with_credits["token"]

        response = await test_client.get(
            "/credits/balance",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["available_credits"] == 100.0
        assert data["data"]["reserved_credits"] == 0.0
        assert data["data"]["total_spent"] == 0.0
        assert "user_id" in data["data"]

    @pytest.mark.asyncio
    async def test_get_balance_no_token(self, test_client: AsyncClient):
        """Test get balance fails without authentication token"""
        response = await test_client.get("/credits/balance")
        assert response.status_code == 403  # Missing auth header

    @pytest.mark.asyncio
    async def test_get_balance_invalid_token(self, test_client: AsyncClient):
        """Test get balance fails with invalid token"""
        response = await test_client.get(
            "/credits/balance",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_balance_credit_not_found(
        self,
        test_client: AsyncClient,
        db_session: AsyncSession
    ):
        """Test get balance fails when user has no credit account"""
        # Create user without credit account
        user = User(
            email="nocredit@example.com",
            password_hash=hash_password("TestPass123"),
            is_active=True
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        token = create_access_token(user_id=str(user.id))

        response = await test_client.get(
            "/credits/balance",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "CREDIT_NOT_FOUND"


class TestAddCredits:
    """Tests for POST /credits/add endpoint"""

    @pytest.mark.asyncio
    async def test_add_credits_success(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test successfully add credits to user account"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/add",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "amount": 50.0,
                "reference_id": "payment_test_123"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["amount"] == 50.0
        assert data["data"]["type"] == "PURCHASE"
        assert data["data"]["reference_id"] == "payment_test_123"
        assert "id" in data["data"]

    @pytest.mark.asyncio
    async def test_add_credits_negative_amount(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test add credits fails with negative amount"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/add",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "amount": -10.0,
                "reference_id": "invalid_test"
            }
        )
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_add_credits_no_token(self, test_client: AsyncClient):
        """Test add credits fails without authentication"""
        response = await test_client.post(
            "/credits/add",
            json={"amount": 50.0, "reference_id": "test"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_add_credits_missing_fields(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test add credits fails with missing required fields"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/add",
            headers={"Authorization": f"Bearer {token}"},
            json={"amount": 50.0}  # Missing reference_id
        )
        assert response.status_code == 422


class TestUseCredits:
    """Tests for POST /credits/use endpoint"""

    @pytest.mark.asyncio
    async def test_use_credits_success(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test successfully use credits for video generation"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/use",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "amount": 10.0,
                "reference_id": "video_gen_456"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["amount"] == 10.0
        assert data["data"]["type"] == "USAGE"
        assert data["data"]["reference_id"] == "video_gen_456"

    @pytest.mark.asyncio
    async def test_use_credits_insufficient_balance(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test use credits fails with insufficient balance"""
        token = test_user_with_credits["token"]

        # Try to use more than available (100.0)
        response = await test_client.post(
            "/credits/use",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "amount": 150.0,
                "reference_id": "video_gen_fail"
            }
        )

        assert response.status_code == 409
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "INSUFFICIENT_CREDIT"

    @pytest.mark.asyncio
    async def test_use_credits_negative_amount(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test use credits fails with negative amount"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/use",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "amount": -5.0,
                "reference_id": "invalid"
            }
        )
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_use_credits_no_token(self, test_client: AsyncClient):
        """Test use credits fails without authentication"""
        response = await test_client.post(
            "/credits/use",
            json={"amount": 10.0, "reference_id": "test"}
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_use_credits_missing_fields(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test use credits fails with missing required fields"""
        token = test_user_with_credits["token"]

        response = await test_client.post(
            "/credits/use",
            headers={"Authorization": f"Bearer {token}"},
            json={"amount": 10.0}  # Missing reference_id
        )
        assert response.status_code == 422


class TestGetCreditHistory:
    """Tests for GET /credits/history endpoint"""

    @pytest.mark.asyncio
    async def test_get_history_success(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test successfully get credit transaction history"""
        token = test_user_with_credits["token"]

        # Add some transactions first
        await test_client.post(
            "/credits/add",
            headers={"Authorization": f"Bearer {token}"},
            json={"amount": 25.0, "reference_id": "pay_1"}
        )
        await test_client.post(
            "/credits/use",
            headers={"Authorization": f"Bearer {token}"},
            json={"amount": 5.0, "reference_id": "video_1"}
        )

        # Get history
        response = await test_client.get(
            "/credits/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) >= 2
        # Most recent first
        assert data["data"][0]["type"] == "USAGE"
        assert data["data"][1]["type"] == "PURCHASE"

    @pytest.mark.asyncio
    async def test_get_history_with_limit(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test get history with custom limit parameter"""
        token = test_user_with_credits["token"]

        # Add multiple transactions
        for i in range(5):
            await test_client.post(
                "/credits/add",
                headers={"Authorization": f"Bearer {token}"},
                json={"amount": 10.0, "reference_id": f"pay_{i}"}
            )

        # Get history with limit=3
        response = await test_client.get(
            "/credits/history?limit=3",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 3

    @pytest.mark.asyncio
    async def test_get_history_empty(
        self,
        test_client: AsyncClient,
        test_user_with_credits: dict
    ):
        """Test get history returns empty list for new user"""
        token = test_user_with_credits["token"]

        response = await test_client.get(
            "/credits/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == 0

    @pytest.mark.asyncio
    async def test_get_history_no_token(self, test_client: AsyncClient):
        """Test get history fails without authentication"""
        response = await test_client.get("/credits/history")
        assert response.status_code == 403
