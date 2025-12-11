from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import InsufficientPermissions
from app.services.admin import AdminService

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        403: {"description": "Forbidden - admin access required"}
    }
)


async def verify_admin(current_user: dict = Depends(get_current_user)):
    """Verify user has admin role"""
    if current_user.get("role") != "admin":
        raise InsufficientPermissions("Admin access required")
    return current_user


@router.post(
    "/actions",
    response_model=dict,
    status_code=201,
    dependencies=[Depends(verify_admin)],
    responses={403: {"description": "Admin access required"}}
)
async def create_admin_action(
    action_data: dict,
    current_user: dict = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create admin action log entry

    Requires: Valid JWT access token with admin role

    Request body:
    - **action_type**: Type of action (e.g., USER_DISABLE, USER_DELETE)
    - **target_resource**: Resource type being acted upon
    - **target_id**: ID of target resource
    - **reason**: Optional reason for action

    Returns:
    - **id**: Action log ID
    - **admin_id**: ID of admin who performed action
    - **action_type**: Type of action
    - **target_resource**: Resource type
    - **target_id**: Target resource ID
    - **reason**: Reason for action
    - **created_at**: Timestamp
    """
    admin_id = UUID(current_user["user_id"])
    action_type = action_data.get("action_type")
    target_resource = action_data.get("target_resource")
    target_id = UUID(action_data.get("target_id"))
    reason = action_data.get("reason")

    if not action_type or not target_resource or not target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="action_type, target_resource, and target_id are required"
        )

    action = await AdminService.create_admin_action(
        db=db,
        admin_id=admin_id,
        action_type=action_type,
        target_resource=target_resource,
        target_id=target_id,
        reason=reason
    )

    return {
        "data": {
            "id": str(action.id),
            "admin_id": str(action.admin_id),
            "action_type": action.action_type,
            "target_resource": action.target_resource,
            "target_id": str(action.target_id),
            "reason": action.reason,
            "created_at": action.created_at.isoformat()
        }
    }


@router.get(
    "/actions/history",
    response_model=dict,
    dependencies=[Depends(verify_admin)],
    responses={403: {"description": "Admin access required"}}
)
async def get_action_history(
    admin_id: Optional[str] = None,
    action_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Get admin action history

    Requires: Valid JWT access token with admin role

    Query parameters:
    - **admin_id**: Filter by admin ID (optional)
    - **action_type**: Filter by action type (optional)
    - **limit**: Maximum number of results (default: 50)
    - **offset**: Number of results to skip (default: 0)

    Returns:
    - List of admin actions with details
    """
    admin_uuid = UUID(admin_id) if admin_id else None

    actions = await AdminService.get_action_history(
        db=db,
        admin_id=admin_uuid,
        action_type=action_type,
        limit=limit,
        offset=offset
    )

    return {
        "data": [
            {
                "id": str(action.id),
                "admin_id": str(action.admin_id),
                "action_type": action.action_type,
                "target_resource": action.target_resource,
                "target_id": str(action.target_id),
                "reason": action.reason,
                "created_at": action.created_at.isoformat()
            }
            for action in actions
        ]
    }


@router.put(
    "/users/{user_id}",
    response_model=dict,
    status_code=200,
    dependencies=[Depends(verify_admin)],
    summary="Manage user account",
    description="Enable, disable, or delete a user account",
    responses={
        403: {"description": "Admin access required"},
        404: {"description": "User not found"}
    }
)
async def manage_users(
    user_id: UUID,
    manage_data: dict,
    current_user: dict = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Manage user accounts (enable/disable/delete)

    Requires: Valid JWT access token with admin role

    Path parameters:
    - **user_id**: ID of user to manage

    Request body:
    - **action**: Action to perform (enable/disable/delete)
    - **reason**: Optional reason for action

    Returns:
    - Updated user information
    """
    admin_id = UUID(current_user["user_id"])
    action = manage_data.get("action")
    reason = manage_data.get("reason")

    if not action:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="action is required"
        )

    user = await AdminService.manage_users(
        db=db,
        admin_id=admin_id,
        user_id=user_id,
        action=action,
        reason=reason
    )

    return {
        "data": {
            "id": str(user.id),
            "email": user.email,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat()
        }
    }


@router.post(
    "/config",
    response_model=dict,
    status_code=201,
    dependencies=[Depends(verify_admin)],
    responses={403: {"description": "Admin access required"}}
)
async def manage_system_config(
    config_data: dict,
    current_user: dict = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create or update system configuration

    Requires: Valid JWT access token with admin role

    Request body:
    - **key**: Configuration key
    - **value**: Configuration value (JSON)
    - **description**: Optional description

    Returns:
    - Created or updated configuration
    """
    key = config_data.get("key")
    value = config_data.get("value")
    description = config_data.get("description")

    if not key or value is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="key and value are required"
        )

    config = await AdminService.manage_system_config(
        db=db,
        key=key,
        value=value,
        description=description
    )

    return {
        "data": {
            "id": str(config.id),
            "key": config.key,
            "value": config.value,
            "description": config.description,
            "updated_at": config.updated_at.isoformat()
        }
    }


@router.post(
    "/features",
    response_model=dict,
    status_code=201,
    dependencies=[Depends(verify_admin)],
    responses={403: {"description": "Admin access required"}}
)
async def manage_feature_flags(
    feature_data: dict,
    current_user: dict = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Create or toggle feature flags

    Requires: Valid JWT access token with admin role

    Request body:
    - **name**: Feature flag name
    - **enabled**: Whether flag is enabled (boolean)
    - **description**: Optional description

    Returns:
    - Created or updated feature flag
    """
    name = feature_data.get("name")
    enabled = feature_data.get("enabled")
    description = feature_data.get("description")

    if not name or enabled is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="name and enabled are required"
        )

    flag = await AdminService.manage_feature_flags(
        db=db,
        name=name,
        enabled=enabled,
        description=description
    )

    return {
        "data": {
            "id": str(flag.id),
            "name": flag.name,
            "enabled": flag.enabled,
            "description": flag.description,
            "created_at": flag.created_at.isoformat(),
            "updated_at": flag.updated_at.isoformat()
        }
    }
