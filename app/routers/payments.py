"""
VEO Server - Payments Router

결제, 환불, 구독 관리 관련 API 엔드포인트
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.payment import PaymentCreate, PaymentRead, SubscriptionRead
from app.services.payment import PaymentService

router = APIRouter(
    prefix="/payments",
    tags=["payments"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        404: {"description": "Payment not found"}
    }
)


@router.post(
    "/create",
    response_model=dict,
    status_code=201,
    responses={404: {"description": "User not found"}}
)
async def create_payment(
    payment_data: PaymentCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new payment

    Requires: Valid JWT access token

    Request body:
    - **user_id**: User ID (UUID)
    - **payment_method_id**: Payment method ID (UUID)
    - **amount**: Payment amount (Decimal, must be positive)
    - **currency**: Currency code (USD/EUR/KRW)

    Returns:
    - **id**: Payment ID
    - **user_id**: User ID
    - **payment_method_id**: Payment method ID
    - **amount**: Payment amount
    - **currency**: Currency code
    - **status**: Payment status (PENDING)
    - **created_at**: Creation timestamp
    """
    payment = await PaymentService.create_payment(
        db=db,
        user_id=UUID(current_user["user_id"]),
        req=payment_data
    )
    return {"data": payment}


@router.post(
    "/{payment_id}/confirm",
    response_model=dict,
    responses={
        404: {"description": "Payment not found"},
        502: {"description": "Payment processing error"}
    }
)
async def confirm_payment(
    payment_id: UUID,
    confirm_data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Confirm and process a payment

    Requires: Valid JWT access token

    Request body:
    - **stripe_payment_intent_id**: Stripe payment intent ID

    Returns:
    - **id**: Payment ID
    - **status**: Payment status (COMPLETED)
    - **stripe_payment_intent_id**: Stripe payment intent ID
    - **updated_at**: Update timestamp

    Raises:
    - **404**: Payment not found
    - **502**: Payment already completed or failed
    """
    stripe_payment_intent_id = confirm_data.get("stripe_payment_intent_id")

    if not stripe_payment_intent_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stripe payment intent ID is required"
        )

    # TODO: confirm_payment 메소드가 PaymentService에 존재하지 않음
    # payment = await PaymentService.confirm_payment(
    #     db,
    #     payment_id,
    #     stripe_payment_intent_id
    # )
    # return {"data": payment}
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="confirm_payment method not implemented in PaymentService"
    )


@router.post(
    "/{payment_id}/refund",
    response_model=dict,
    responses={
        404: {"description": "Payment not found"},
        400: {"description": "Refund request error"}
    }
)
async def refund_payment(
    payment_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Refund a completed payment

    Requires: Valid JWT access token

    Returns:
    - **id**: Payment ID
    - **status**: Payment status (REFUNDED)
    - **updated_at**: Update timestamp

    Raises:
    - **404**: Payment not found
    - **400**: Payment is not in completed status
    """
    # TODO: refund_payment 메소드가 PaymentService에 존재하지 않음
    # 대신 request_refund 사용 가능 (RefundRequestCreate 필요)
    # payment = await PaymentService.refund_payment(db, payment_id)
    # return {"data": payment}
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="refund_payment method not implemented in PaymentService. Use request_refund instead."
    )


@router.get(
    "/history",
    response_model=dict
)
async def get_payment_history(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of records")
):
    """
    Get user's payment history

    Requires: Valid JWT access token

    Query parameters:
    - **limit**: Maximum number of records to return (default: 10, max: 100)

    Returns:
    - **data**: List of payment records (most recent first)
    """
    user_id = UUID(current_user["user_id"])
    # TODO: get_payment_history 메소드가 PaymentService에 존재하지 않음
    # 대신 list_payments 사용 가능
    # payments = await PaymentService.get_payment_history(db, user_id, limit)
    # return {"data": payments}

    # 임시로 list_payments 사용 (page=1, limit=limit)
    result = await PaymentService.list_payments(
        db=db,
        user_id=user_id,
        page=1,
        limit=limit
    )
    return {"data": result["items"]}


@router.post(
    "/subscription",
    response_model=dict,
    responses={
        201: {"description": "Subscription created"},
        200: {"description": "Subscription updated"},
        404: {"description": "User not found"}
    }
)
async def manage_subscription(
    subscription_data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Manage user subscription (create, cancel, upgrade, downgrade)

    Requires: Valid JWT access token

    Request body:
    - **action**: Action to perform (create/cancel/upgrade/downgrade)
    - **plan_type**: Plan type (FREE/PRO/ENTERPRISE) - required for create/upgrade/downgrade

    Returns:
    - **id**: Subscription ID
    - **user_id**: User ID
    - **plan_type**: Plan type
    - **status**: Subscription status
    - **current_period_end**: Current billing period end date

    Raises:
    - **404**: User not found
    """
    user_id = UUID(current_user["user_id"])
    action = subscription_data.get("action")
    plan_type = subscription_data.get("plan_type")

    if not action:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Action is required"
        )

    if action not in ["create", "cancel", "upgrade", "downgrade"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid action. Must be: create, cancel, upgrade, or downgrade"
        )

    if action in ["create", "upgrade", "downgrade"] and not plan_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"plan_type is required for {action} action"
        )

    # TODO: manage_subscription 메소드가 PaymentService에 존재하지 않음
    # subscription = await PaymentService.manage_subscription(
    #     db,
    #     user_id,
    #     action,
    #     plan_type
    # )
    # response_status = 201 if action == "create" else 200
    # return JSONResponse(
    #     status_code=response_status,
    #     content={"data": subscription}
    # )
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="manage_subscription method not implemented in PaymentService"
    )
