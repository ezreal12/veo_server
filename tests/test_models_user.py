"""
VEO Server - User Models Test Suite

User, UserProfile, Role, UserRole, AuditLog 모델 테스트
"""

import pytest
from datetime import datetime
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.user import User, UserProfile, Role, UserRole, AuditLog
from app.core.security import hash_password


# ============================================================================
# User Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_user_creation(test_db):
    """사용자 생성 테스트"""
    async with test_db() as session:
        user = User(
            email="test@example.com",
            password_hash=hash_password("Pass123!"),
            is_active=True
        )

        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 검증
        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.is_active is True
        assert user.created_at is not None
        assert user.updated_at is not None
        assert isinstance(user.created_at, datetime)


@pytest.mark.asyncio
async def test_user_email_uniqueness(test_db):
    """사용자 이메일 유니크 제약 테스트"""
    async with test_db() as session:
        user1 = User(
            email="duplicate@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user1)
        await session.commit()

    # 중복 이메일로 두 번째 사용자 생성 시도
    async with test_db() as session:
        user2 = User(
            email="duplicate@example.com",
            password_hash=hash_password("Pass456!")
        )
        session.add(user2)

        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_user_default_values(test_db):
    """사용자 기본값 테스트"""
    async with test_db() as session:
        user = User(
            email="defaults@example.com",
            password_hash=hash_password("Pass123!")
        )

        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 기본값 검증
        assert user.is_active is True
        assert user.created_at is not None
        assert user.updated_at is not None


# ============================================================================
# UserProfile Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_user_profile_creation(test_db):
    """사용자 프로필 생성 테스트"""
    async with test_db() as session:
        user = User(
            email="with_profile@example.com",
            password_hash=hash_password("Pass123!")
        )
        profile = UserProfile(
            name="John Doe",
            phone="01012345678",
            company="Acme Inc"
        )

        user.profile = profile
        session.add(user)
        await session.commit()
        await session.refresh(user)
        await session.refresh(profile)

        # 검증
        assert profile.id is not None
        assert profile.user_id == user.id
        assert profile.name == "John Doe"
        assert profile.phone == "01012345678"
        assert profile.company == "Acme Inc"

        # Eager load the relationship
        from sqlalchemy.orm import selectinload
        stmt = select(User).where(User.id == user.id).options(selectinload(User.profile))
        result = await session.execute(stmt)
        loaded_user = result.scalar_one()

        assert loaded_user.profile is not None
        assert loaded_user.profile.name == "John Doe"


@pytest.mark.asyncio
async def test_user_profile_relationship(test_db):
    """사용자-프로필 관계 테스트"""
    async with test_db() as session:
        user = User(
            email="relationship@example.com",
            password_hash=hash_password("Pass123!")
        )
        profile = UserProfile(
            name="Jane Smith",
            phone="01098765432"
        )

        user.profile = profile
        session.add(user)
        await session.commit()

        # ID 저장
        user_id = user.id

    # 새 세션에서 조회
    async with test_db() as session:
        from sqlalchemy.orm import selectinload
        stmt = select(User).where(User.id == user_id).options(selectinload(User.profile))
        result = await session.execute(stmt)
        loaded_user = result.scalar_one()

        # 관계 검증
        assert loaded_user.profile is not None
        assert loaded_user.profile.name == "Jane Smith"
        assert loaded_user.profile.user_id == user_id


@pytest.mark.asyncio
async def test_user_profile_cascade_delete(test_db):
    """사용자 삭제 시 프로필 cascade 삭제 테스트"""
    async with test_db() as session:
        user = User(
            email="cascade@example.com",
            password_hash=hash_password("Pass123!")
        )
        profile = UserProfile(name="Cascade Test")
        user.profile = profile

        session.add(user)
        await session.commit()

        user_id = user.id
        profile_id = profile.id

    # 사용자 삭제
    async with test_db() as session:
        stmt = select(User).where(User.id == user_id)
        result = await session.execute(stmt)
        user_to_delete = result.scalar_one()

        await session.delete(user_to_delete)
        await session.commit()

    # 프로필도 삭제되었는지 확인
    async with test_db() as session:
        stmt = select(UserProfile).where(UserProfile.id == profile_id)
        result = await session.execute(stmt)
        profile_after_delete = result.scalar_one_or_none()

        assert profile_after_delete is None


# ============================================================================
# Role Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_role_creation(test_db):
    """역할 생성 테스트"""
    async with test_db() as session:
        role = Role(
            name="ADMIN",
            description="Administrator role",
            permissions={"users": ["read", "write", "delete"], "videos": ["read", "write"]}
        )

        session.add(role)
        await session.commit()
        await session.refresh(role)

        # 검증
        assert role.id is not None
        assert role.name == "ADMIN"
        assert role.description == "Administrator role"
        assert "users" in role.permissions
        assert role.permissions["users"] == ["read", "write", "delete"]


@pytest.mark.asyncio
async def test_role_name_uniqueness(test_db):
    """역할 이름 유니크 제약 테스트"""
    async with test_db() as session:
        role1 = Role(name="USER", permissions={})
        session.add(role1)
        await session.commit()

    async with test_db() as session:
        role2 = Role(name="USER", permissions={})
        session.add(role2)

        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_role_default_permissions(test_db):
    """역할 기본 권한 테스트"""
    async with test_db() as session:
        role = Role(name="GUEST")
        session.add(role)
        await session.commit()
        await session.refresh(role)

        # 기본값 검증
        assert role.permissions == {}


# ============================================================================
# UserRole Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_user_role_creation(test_db):
    """사용자 역할 매핑 생성 테스트"""
    async with test_db() as session:
        user = User(
            email="role_test@example.com",
            password_hash=hash_password("Pass123!")
        )
        role = Role(name="USER", permissions={"videos": ["read"]})

        user_role = UserRole(assigned_by=uuid4())
        user_role.user = user
        user_role.role = role

        session.add(user_role)
        await session.commit()
        await session.refresh(user_role)

        # 검증
        assert user_role.id is not None
        assert user_role.user_id == user.id
        assert user_role.role_id == role.id
        assert user_role.assigned_at is not None
        assert user_role.assigned_by is not None


@pytest.mark.asyncio
async def test_user_multiple_roles(test_db):
    """사용자 다중 역할 할당 테스트"""
    async with test_db() as session:
        user = User(
            email="multi_role@example.com",
            password_hash=hash_password("Pass123!")
        )
        role_user = Role(name="USER", permissions={})
        role_admin = Role(name="ADMIN", permissions={})

        user_role1 = UserRole()
        user_role1.user = user
        user_role1.role = role_user

        user_role2 = UserRole()
        user_role2.user = user
        user_role2.role = role_admin

        session.add_all([user_role1, user_role2])
        await session.commit()

        user_id = user.id

    # 새 세션에서 조회
    async with test_db() as session:
        from sqlalchemy.orm import selectinload
        stmt = select(User).where(User.id == user_id).options(selectinload(User.roles).selectinload(UserRole.role))
        result = await session.execute(stmt)
        loaded_user = result.scalar_one()

        # 검증
        assert len(loaded_user.roles) == 2
        role_names = {ur.role.name for ur in loaded_user.roles}
        assert role_names == {"USER", "ADMIN"}


# ============================================================================
# AuditLog Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_audit_log_creation(test_db):
    """감사 로그 생성 테스트"""
    async with test_db() as session:
        user = User(
            email="audit@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()

        log = AuditLog(
            user_id=user.id,
            action="CREATE",
            resource_type="Video",
            resource_id=uuid4(),
            changes={"title": "Test Video", "duration": 30},
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0"
        )

        session.add(log)
        await session.commit()
        await session.refresh(log)

        # 검증
        assert log.id is not None
        assert log.user_id == user.id
        assert log.action == "CREATE"
        assert log.resource_type == "Video"
        assert log.changes["title"] == "Test Video"
        assert log.ip_address == "192.168.1.1"


@pytest.mark.asyncio
async def test_audit_log_system_action(test_db):
    """시스템 액션 감사 로그 테스트 (user_id null)"""
    async with test_db() as session:
        log = AuditLog(
            user_id=None,  # 시스템 액션
            action="SYSTEM_CLEANUP",
            resource_type="TempFiles",
            changes={"deleted_count": 100}
        )

        session.add(log)
        await session.commit()
        await session.refresh(log)

        # 검증
        assert log.id is not None
        assert log.user_id is None
        assert log.action == "SYSTEM_CLEANUP"


@pytest.mark.asyncio
async def test_audit_log_user_relationship(test_db):
    """감사 로그 - 사용자 관계 테스트"""
    async with test_db() as session:
        user = User(
            email="audit_rel@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()

        log1 = AuditLog(user_id=user.id, action="LOGIN", resource_type="User")
        log2 = AuditLog(user_id=user.id, action="LOGOUT", resource_type="User")

        session.add_all([log1, log2])
        await session.commit()

        user_id = user.id

    # 새 세션에서 조회
    async with test_db() as session:
        from sqlalchemy.orm import selectinload
        stmt = select(User).where(User.id == user_id).options(selectinload(User.audit_logs))
        result = await session.execute(stmt)
        loaded_user = result.scalar_one()

        # 검증
        assert len(loaded_user.audit_logs) == 2
        actions = {log.action for log in loaded_user.audit_logs}
        assert actions == {"LOGIN", "LOGOUT"}


@pytest.mark.asyncio
async def test_audit_log_cascade_delete(test_db):
    """사용자 삭제 시 감사 로그 cascade 삭제 테스트"""
    async with test_db() as session:
        user = User(
            email="audit_cascade@example.com",
            password_hash=hash_password("Pass123!")
        )
        log = AuditLog(user_id=user.id, action="TEST", resource_type="Test")
        user.audit_logs.append(log)

        session.add(user)
        await session.commit()

        user_id = user.id
        log_id = log.id

    # 사용자 삭제
    async with test_db() as session:
        stmt = select(User).where(User.id == user_id)
        result = await session.execute(stmt)
        user_to_delete = result.scalar_one()

        await session.delete(user_to_delete)
        await session.commit()

    # 감사 로그도 삭제되었는지 확인
    async with test_db() as session:
        stmt = select(AuditLog).where(AuditLog.id == log_id)
        result = await session.execute(stmt)
        log_after_delete = result.scalar_one_or_none()

        assert log_after_delete is None
