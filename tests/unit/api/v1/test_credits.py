"""
Credit management endpoint tests.
Tests: balance, transactions with pagination
"""

import pytest
from uuid import uuid4


class TestGetBalance:
    """Test GET /api/v1/credits/balance endpoint"""

    @pytest.mark.asyncio
    async def test_get_balance_valid(self, client, test_user, test_db):
        """Test successful credit balance retrieval"""
        # Login to get token
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # Get balance
        response = client.get(
            "/api/v1/credits/balance",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == str(test_user.id)
        assert data["current_balance"] == 10000
        assert data["total_purchased"] == 10000
        assert data["total_spent"] == 0
        assert data["total_refunded"] == 0
        assert data["reserved_credits"] == 0

    @pytest.mark.asyncio
    async def test_get_balance_unauthorized(self, client):
        """Test balance retrieval without authentication"""
        response = client.get("/api/v1/credits/balance")

        assert response.status_code == 403  # Missing Authorization header
        # FastAPI HTTPBearer returns 403 for missing credentials


class TestGetTransactions:
    """Test GET /api/v1/credits/transactions endpoint"""

    @pytest.mark.asyncio
    async def test_get_transactions_valid(self, client, test_user, test_db):
        """Test successful transaction history retrieval"""
        # Login to get token
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # Get transactions
        response = client.get(
            "/api/v1/credits/transactions",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data
        assert "total_count" in data
        assert "page" in data
        assert "page_size" in data
        assert data["page"] == 1
        assert data["page_size"] == 20  # Default limit
        assert isinstance(data["transactions"], list)

    @pytest.mark.asyncio
    async def test_get_transactions_pagination(self, client, test_user, test_db):
        """Test transaction pagination with custom page and limit"""
        # Login to get token
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # Get transactions with pagination
        response = client.get(
            "/api/v1/credits/transactions?page=1&limit=10",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 1
        assert data["page_size"] == 10

        # Test edge case: page=2 with no data
        response2 = client.get(
            "/api/v1/credits/transactions?page=2&limit=10",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response2.status_code == 200
        data2 = response2.json()
        assert data2["page"] == 2
        assert len(data2["transactions"]) == 0

    @pytest.mark.asyncio
    async def test_get_transactions_unauthorized(self, client):
        """Test transactions retrieval without authentication"""
        response = client.get("/api/v1/credits/transactions")

        assert response.status_code == 403  # Missing Authorization header
