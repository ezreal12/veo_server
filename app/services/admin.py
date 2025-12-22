"""
VEO Server - Admin Service

관리자 작업 기록, 사용자 관리, 시스템 설정 등 관리 관련 비즈니스 로직
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.system import AdminAction, SystemConfig, FeatureFlag
from app.core.exceptions import (
    UserNotFound,
    NotFound,
    AdminActionError,
)


class AdminService:
    """Admin service for administrative operations"""

    @staticmethod
    async def create_admin_action(
        db: AsyncSession,
        admin_id: UUID,
        action_type: str,
        target_resource: str,
        target_id: UUID,
        reason: Optional[str] = None
    ) -> AdminAction:
        """
        Create an admin action log entry.

        Args:
            db: Database session
            admin_id: ID of admin performing action
            action_type: Type of action (e.g., USER_DISABLE, USER_DELETE)
            target_resource: Resource type being acted upon
            target_id: ID of target resource
            reason: Optional reason for action

        Returns:
            AdminAction: Created admin action

        Raises:
            UserNotFound: If admin user doesn't exist
        """
        # Verify admin exists
        stmt = select(User).where(User.id == admin_id)
        result = await db.execute(stmt)
        admin = result.scalars().first()

        if not admin:
            raise UserNotFound(f"Admin user {admin_id} not found")

        # Create admin action
        action = AdminAction(
            admin_id=admin_id,
            action_type=action_type,
            target_resource=target_resource,
            target_id=target_id,
            reason=reason
        )

        db.add(action)
        await db.commit()
        await db.refresh(action)

        return action

    @staticmethod
    async def get_action_history(
        db: AsyncSession,
        admin_id: Optional[UUID] = None,
        action_type: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[AdminAction]:
        """
        Retrieve admin action history with optional filtering.

        Args:
            db: Database session
            admin_id: Filter by admin ID
            action_type: Filter by action type
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List[AdminAction]: List of admin actions
        """
        stmt = select(AdminAction).order_by(desc(AdminAction.created_at))

        # Apply filters
        if admin_id:
            stmt = stmt.where(AdminAction.admin_id == admin_id)
        if action_type:
            stmt = stmt.where(AdminAction.action_type == action_type)

        # Apply pagination
        stmt = stmt.limit(limit).offset(offset)

        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def manage_users(
        db: AsyncSession,
        admin_id: UUID,
        user_id: UUID,
        action: str,
        reason: Optional[str] = None
    ) -> User:
        """
        Manage user accounts (enable/disable/delete).

        Args:
            db: Database session
            admin_id: ID of admin performing action
            user_id: ID of user to manage
            action: Action to perform (enable/disable/delete)
            reason: Optional reason for action

        Returns:
            User: Updated user

        Raises:
            UserNotFound: If user doesn't exist
            AdminActionError: If action is invalid
        """
        # Get user
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound(f"User {user_id} not found")

        # Perform action
        if action == "disable":
            user.is_active = False
            action_type = "USER_DISABLE"
        elif action == "enable":
            user.is_active = True
            action_type = "USER_ENABLE"
        elif action == "delete":
            action_type = "USER_DELETE"

            # 삭제 전에 사용자 데이터 스냅샷 생성
            user_snapshot = {
                "id": user.id,
                "email": user.email,
                "password_hash": user.password_hash,
                "is_active": user.is_active,
                "created_at": user.created_at,
                "updated_at": user.updated_at
            }

            # Log action before deletion
            await AdminService.create_admin_action(
                db=db,
                admin_id=admin_id,
                action_type=action_type,
                target_resource="user",
                target_id=user_id,
                reason=reason
            )

            # 사용자 삭제
            await db.delete(user)
            await db.commit()

            # 스냅샷 데이터로 새 User 객체 생성 (detached instance)
            deleted_user = User(**user_snapshot)
            return deleted_user
        else:
            raise AdminActionError(f"Invalid action: {action}")

        await db.commit()
        await db.refresh(user)

        # Log action
        await AdminService.create_admin_action(
            db=db,
            admin_id=admin_id,
            action_type=action_type,
            target_resource="user",
            target_id=user_id,
            reason=reason
        )

        return user

    @staticmethod
    async def manage_system_config(
        db: AsyncSession,
        key: str,
        value: Dict[str, Any],
        description: Optional[str] = None
    ) -> SystemConfig:
        """
        Create or update system configuration.

        Args:
            db: Database session
            key: Configuration key
            value: Configuration value (JSON)
            description: Optional description

        Returns:
            SystemConfig: Created or updated configuration
        """
        # Check if config exists
        stmt = select(SystemConfig).where(SystemConfig.key == key)
        result = await db.execute(stmt)
        config = result.scalars().first()

        if config:
            # Update existing config
            config.value = value
            if description:
                config.description = description
        else:
            # Create new config
            config = SystemConfig(
                key=key,
                value=value,
                description=description
            )
            db.add(config)

        await db.commit()
        await db.refresh(config)

        return config

    @staticmethod
    async def manage_feature_flags(
        db: AsyncSession,
        name: str,
        enabled: bool,
        description: Optional[str] = None
    ) -> FeatureFlag:
        """
        Create or toggle feature flags.

        Args:
            db: Database session
            name: Feature flag name
            enabled: Whether flag is enabled
            description: Optional description

        Returns:
            FeatureFlag: Created or updated feature flag
        """
        # Check if flag exists
        stmt = select(FeatureFlag).where(FeatureFlag.name == name)
        result = await db.execute(stmt)
        flag = result.scalars().first()

        if flag:
            # Update existing flag
            flag.enabled = enabled
            if description:
                flag.description = description
        else:
            # Create new flag
            flag = FeatureFlag(
                name=name,
                enabled=enabled,
                description=description
            )
            db.add(flag)

        await db.commit()
        await db.refresh(flag)

        return flag
