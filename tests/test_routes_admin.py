"""
Tests for Admin Router Endpoints

Complete test suite for 5 admin endpoints with success/error cases
15+ test cases covering all scenarios including admin permissions
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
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


@pytest_asyncio.fixture
async def admin_user_with_token(db_session: AsyncSession):
    """Create admin user with access token"""
    admin = User(
        email="admin@example.com",
        password_hash=hash_password("AdminPass123"),
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Create admin token
    token = create_access_token(user_id=str(admin.id), role="admin")

    return {"user": admin, "token": token}


@pytest_asyncio.fixture
async def normal_user_with_token(db_session: AsyncSession):
    """Create normal user with access token"""
    user = User(
        email="user@example.com",
        password_hash=hash_password("UserPass123"),
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create normal user token (no admin role)
    token = create_access_token(user_id=str(user.id), role="user")

    return {"user": user, "token": token}


@pytest_asyncio.fixture
async def target_user(db_session: AsyncSession):
    """Create target user for admin actions"""
    user = User(
        email="target@example.com",
        password_hash=hash_password("TargetPass123"),
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    return user


class TestCreateAdminAction:
    """Tests for POST /admin/actions endpoint"""

    @pytest.mark.asyncio
    async def test_create_action_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test admin successfully creates action log"""
        token = admin_user_with_token["token"]

        response = await test_client.post(
            "/admin/actions",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action_type": "USER_DISABLE",
                "target_resource": "user",
                "target_id": str(target_user.id),
                "reason": "Terms violation"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["action_type"] == "USER_DISABLE"
        assert data["data"]["target_resource"] == "user"
        assert data["data"]["reason"] == "Terms violation"
        assert "id" in data["data"]

    @pytest.mark.asyncio
    async def test_create_action_not_admin(
        self,
        test_client: AsyncClient,
        normal_user_with_token: dict,
        target_user: User
    ):
        """Test non-admin user cannot create action log"""
        token = normal_user_with_token["token"]

        response = await test_client.post(
            "/admin/actions",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action_type": "USER_DISABLE",
                "target_resource": "user",
                "target_id": str(target_user.id)
            }
        )

        assert response.status_code == 403
        data = response.json()
        assert "error" in data

    @pytest.mark.asyncio
    async def test_create_action_no_token(
        self,
        test_client: AsyncClient,
        target_user: User
    ):
        """Test create action fails without authentication"""
        response = await test_client.post(
            "/admin/actions",
            json={
                "action_type": "USER_DISABLE",
                "target_resource": "user",
                "target_id": str(target_user.id)
            }
        )

        assert response.status_code == 403


class TestGetActionHistory:
    """Tests for GET /admin/actions/history endpoint"""

    @pytest.mark.asyncio
    async def test_get_history_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test admin successfully retrieves action history"""
        token = admin_user_with_token["token"]

        # Create some actions first
        await test_client.post(
            "/admin/actions",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action_type": "USER_DISABLE",
                "target_resource": "user",
                "target_id": str(target_user.id)
            }
        )

        # Get history
        response = await test_client.get(
            "/admin/actions/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) >= 1

    @pytest.mark.asyncio
    async def test_get_history_with_pagination(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test get history with limit and offset parameters"""
        token = admin_user_with_token["token"]

        # Create multiple actions
        for i in range(5):
            await test_client.post(
                "/admin/actions",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "action_type": "USER_DISABLE",
                    "target_resource": "user",
                    "target_id": str(target_user.id)
                }
            )

        # Get history with limit=3
        response = await test_client.get(
            "/admin/actions/history?limit=3&offset=0",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 3

    @pytest.mark.asyncio
    async def test_get_history_not_admin(
        self,
        test_client: AsyncClient,
        normal_user_with_token: dict
    ):
        """Test non-admin cannot access action history"""
        token = normal_user_with_token["token"]

        response = await test_client.get(
            "/admin/actions/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_history_empty(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test get history returns empty list when no actions"""
        token = admin_user_with_token["token"]

        response = await test_client.get(
            "/admin/actions/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["data"], list)


class TestManageUsers:
    """Tests for PUT /admin/users/{user_id} endpoint"""

    @pytest.mark.asyncio
    async def test_disable_user_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test admin successfully disables user"""
        token = admin_user_with_token["token"]

        response = await test_client.put(
            f"/admin/users/{target_user.id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "disable",
                "reason": "Policy violation"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["is_active"] is False

    @pytest.mark.asyncio
    async def test_enable_user_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test admin successfully enables user"""
        token = admin_user_with_token["token"]

        response = await test_client.put(
            f"/admin/users/{target_user.id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "enable",
                "reason": "Appeal approved"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["is_active"] is True

    @pytest.mark.asyncio
    async def test_delete_user_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User,
        db_session: AsyncSession
    ):
        """
        Test admin successfully deletes user.

        Verifies:
        1. API returns 200 status
        2. Response contains deleted user info
        3. User is actually deleted from database
        4. AdminAction is logged
        """
        token = admin_user_with_token["token"]
        admin_id = admin_user_with_token["user"].id
        user_id = str(target_user.id)

        # API 요청: 사용자 삭제
        response = await test_client.put(
            f"/admin/users/{user_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "delete",
                "reason": "Spam account"
            }
        )

        # 검증 1: 상태 코드 200
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.json()}"

        # 검증 2: 응답 데이터
        data = response.json()
        assert "data" in data
        deleted_user_data = data["data"]

        # 검증 3: 반환된 사용자 정보
        assert deleted_user_data["id"] == user_id
        assert deleted_user_data["email"] == target_user.email

        # 검증 4: DB에서 실제로 삭제되었는지 확인
        from sqlalchemy import select
        stmt = select(User).where(User.id == target_user.id)
        result = await db_session.execute(stmt)
        deleted_user = result.scalars().first()
        assert deleted_user is None, "User should be deleted from database"

        # 검증 5: AdminAction 로그 생성 확인
        from app.models.system import AdminAction
        admin_action_stmt = select(AdminAction).where(
            AdminAction.admin_id == admin_id,
            AdminAction.target_id == target_user.id,
            AdminAction.action_type == "USER_DELETE"
        )
        admin_action_result = await db_session.execute(admin_action_stmt)
        admin_action = admin_action_result.scalars().first()
        assert admin_action is not None, "AdminAction should be logged"
        assert admin_action.reason == "Spam account"

    @pytest.mark.asyncio
    async def test_manage_users_invalid_action(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict,
        target_user: User
    ):
        """Test manage users fails with invalid action"""
        token = admin_user_with_token["token"]

        response = await test_client.put(
            f"/admin/users/{target_user.id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "invalid_action"
            }
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_manage_users_not_admin(
        self,
        test_client: AsyncClient,
        normal_user_with_token: dict,
        target_user: User
    ):
        """Test non-admin cannot manage users"""
        token = normal_user_with_token["token"]

        response = await test_client.put(
            f"/admin/users/{target_user.id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "disable"
            }
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_manage_users_user_not_found(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test manage users fails with non-existent user"""
        token = admin_user_with_token["token"]
        fake_user_id = str(uuid4())

        response = await test_client.put(
            f"/admin/users/{fake_user_id}",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "disable"
            }
        )

        assert response.status_code == 404


class TestManageSystemConfig:
    """Tests for POST /admin/config endpoint"""

    @pytest.mark.asyncio
    async def test_create_config_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test admin successfully creates system config"""
        token = admin_user_with_token["token"]

        response = await test_client.post(
            "/admin/config",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "key": "max_video_length",
                "value": {"seconds": 300},
                "description": "Maximum video generation length"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["key"] == "max_video_length"
        assert data["data"]["value"]["seconds"] == 300

    @pytest.mark.asyncio
    async def test_update_config_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test admin successfully updates existing config"""
        token = admin_user_with_token["token"]

        # Create config first
        await test_client.post(
            "/admin/config",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "key": "rate_limit",
                "value": {"requests_per_hour": 100}
            }
        )

        # Update config
        response = await test_client.post(
            "/admin/config",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "key": "rate_limit",
                "value": {"requests_per_hour": 200}
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["value"]["requests_per_hour"] == 200

    @pytest.mark.asyncio
    async def test_manage_config_not_admin(
        self,
        test_client: AsyncClient,
        normal_user_with_token: dict
    ):
        """Test non-admin cannot manage system config"""
        token = normal_user_with_token["token"]

        response = await test_client.post(
            "/admin/config",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "key": "test_key",
                "value": {"test": "value"}
            }
        )

        assert response.status_code == 403


class TestManageFeatureFlags:
    """Tests for POST /admin/features endpoint"""

    @pytest.mark.asyncio
    async def test_create_feature_flag_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test admin successfully creates feature flag"""
        token = admin_user_with_token["token"]

        response = await test_client.post(
            "/admin/features",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "new_ui_design",
                "enabled": True,
                "description": "Enable new UI design"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["name"] == "new_ui_design"
        assert data["data"]["enabled"] is True

    @pytest.mark.asyncio
    async def test_toggle_feature_flag_success(
        self,
        test_client: AsyncClient,
        admin_user_with_token: dict
    ):
        """Test admin successfully toggles feature flag"""
        token = admin_user_with_token["token"]

        # Create flag first
        await test_client.post(
            "/admin/features",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "beta_feature",
                "enabled": False
            }
        )

        # Toggle flag
        response = await test_client.post(
            "/admin/features",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "beta_feature",
                "enabled": True
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["enabled"] is True

    @pytest.mark.asyncio
    async def test_manage_features_not_admin(
        self,
        test_client: AsyncClient,
        normal_user_with_token: dict
    ):
        """Test non-admin cannot manage feature flags"""
        token = normal_user_with_token["token"]

        response = await test_client.post(
            "/admin/features",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "test_feature",
                "enabled": True
            }
        )

        assert response.status_code == 403
