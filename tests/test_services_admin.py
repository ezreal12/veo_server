"""
Tests for AdminService

관리자 작업 기록, 사용자 관리, 시스템 설정 등 관리 서비스 테스트
"""

import pytest
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.admin import AdminService
from app.models.user import User
from app.models.system import AdminAction, SystemConfig, FeatureFlag
from app.core.exceptions import (
    UserNotFound,
    NotFound,
    AdminActionError,
)


@pytest.mark.asyncio
async def test_create_admin_action_success(db_session: AsyncSession):
    """Test successful admin action creation"""
    # Create admin user first
    admin = User(
        id=uuid4(),
        email="admin@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Create admin action
    result = await AdminService.create_admin_action(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DISABLE",
        target_resource="user",
        target_id=uuid4(),
        reason="Violation of terms"
    )

    assert result is not None
    assert result.admin_id == admin.id
    assert result.action_type == "USER_DISABLE"
    assert result.target_resource == "user"
    assert result.reason == "Violation of terms"


@pytest.mark.asyncio
async def test_create_admin_action_invalid_admin(db_session: AsyncSession):
    """Test admin action creation with non-existent admin"""
    with pytest.raises(UserNotFound):
        await AdminService.create_admin_action(
            db=db_session,
            admin_id=uuid4(),  # Non-existent admin
            action_type="USER_DISABLE",
            target_resource="user",
            target_id=uuid4(),
            reason="Test"
        )


@pytest.mark.asyncio
async def test_get_action_history_success(db_session: AsyncSession):
    """Test retrieving admin action history"""
    # Create admin user
    admin = User(
        id=uuid4(),
        email="admin2@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Create multiple admin actions
    action1 = await AdminService.create_admin_action(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DISABLE",
        target_resource="user",
        target_id=uuid4(),
        reason="Reason 1"
    )
    action2 = await AdminService.create_admin_action(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DELETE",
        target_resource="user",
        target_id=uuid4(),
        reason="Reason 2"
    )

    # Get action history
    result = await AdminService.get_action_history(
        db=db_session,
        admin_id=admin.id,
        limit=10,
        offset=0
    )

    assert len(result) == 2
    assert result[0].action_type in ["USER_DISABLE", "USER_DELETE"]
    assert result[1].action_type in ["USER_DISABLE", "USER_DELETE"]


@pytest.mark.asyncio
async def test_get_action_history_with_filter(db_session: AsyncSession):
    """Test retrieving admin action history with action_type filter"""
    # Create admin user
    admin = User(
        id=uuid4(),
        email="admin3@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Create different action types
    await AdminService.create_admin_action(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DISABLE",
        target_resource="user",
        target_id=uuid4()
    )
    await AdminService.create_admin_action(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DELETE",
        target_resource="user",
        target_id=uuid4()
    )

    # Get filtered history
    result = await AdminService.get_action_history(
        db=db_session,
        admin_id=admin.id,
        action_type="USER_DISABLE",
        limit=10,
        offset=0
    )

    assert len(result) == 1
    assert result[0].action_type == "USER_DISABLE"


@pytest.mark.asyncio
async def test_manage_users_disable(db_session: AsyncSession):
    """Test disabling a user"""
    # Create target user
    user = User(
        id=uuid4(),
        email="target@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create admin
    admin = User(
        id=uuid4(),
        email="admin4@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Disable user
    result = await AdminService.manage_users(
        db=db_session,
        admin_id=admin.id,
        user_id=user.id,
        action="disable",
        reason="Test suspension"
    )

    assert result.is_active is False

    # Verify admin action was logged
    stmt = select(AdminAction).where(AdminAction.admin_id == admin.id)
    actions = (await db_session.execute(stmt)).scalars().all()
    assert len(actions) == 1
    assert actions[0].action_type == "USER_DISABLE"


@pytest.mark.asyncio
async def test_manage_users_enable(db_session: AsyncSession):
    """Test enabling a user"""
    # Create disabled user
    user = User(
        id=uuid4(),
        email="disabled@example.com",
        password_hash="hashed",
        is_active=False
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create admin
    admin = User(
        id=uuid4(),
        email="admin5@example.com",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)

    # Enable user
    result = await AdminService.manage_users(
        db=db_session,
        admin_id=admin.id,
        user_id=user.id,
        action="enable"
    )

    assert result.is_active is True


@pytest.mark.asyncio
async def test_manage_system_config_create(db_session: AsyncSession):
    """Test creating system configuration"""
    config = await AdminService.manage_system_config(
        db=db_session,
        key="max_video_duration",
        value={"seconds": 300},
        description="Maximum video duration in seconds"
    )

    assert config.key == "max_video_duration"
    assert config.value == {"seconds": 300}
    assert config.description == "Maximum video duration in seconds"


@pytest.mark.asyncio
async def test_manage_system_config_update(db_session: AsyncSession):
    """Test updating existing system configuration"""
    # Create initial config
    await AdminService.manage_system_config(
        db=db_session,
        key="max_video_duration",
        value={"seconds": 300}
    )

    # Update config
    updated = await AdminService.manage_system_config(
        db=db_session,
        key="max_video_duration",
        value={"seconds": 600},
        description="Updated max duration"
    )

    assert updated.value == {"seconds": 600}
    assert updated.description == "Updated max duration"


@pytest.mark.asyncio
async def test_manage_feature_flags_create(db_session: AsyncSession):
    """Test creating feature flag"""
    flag = await AdminService.manage_feature_flags(
        db=db_session,
        name="new_ui_enabled",
        enabled=True,
        description="Enable new UI features"
    )

    assert flag.name == "new_ui_enabled"
    assert flag.enabled is True
    assert flag.description == "Enable new UI features"


@pytest.mark.asyncio
async def test_manage_feature_flags_toggle(db_session: AsyncSession):
    """Test toggling feature flag"""
    # Create flag
    await AdminService.manage_feature_flags(
        db=db_session,
        name="beta_features",
        enabled=False
    )

    # Toggle flag
    toggled = await AdminService.manage_feature_flags(
        db=db_session,
        name="beta_features",
        enabled=True,
        description="Beta features enabled"
    )

    assert toggled.enabled is True
    assert toggled.description == "Beta features enabled"
