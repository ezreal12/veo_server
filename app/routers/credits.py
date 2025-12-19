"""
VEO Server - Credits Router

Credit balance and transaction management endpoints.
Provides 4 endpoints for credit operations with authentication required.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID
from decimal import Decimal

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.credit import CreditRead, CreditTransactionRead
from app.services.credit import CreditService
from app.core.exceptions import CreditNotFound, InsufficientCredit

router = APIRouter(
    prefix="/credits",
    tags=["credits"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        404: {"description": "Credit record not found"},
        409: {"description": "Insufficient credits"}
    }
)


@router.get(
    "/balance",
    response_model=dict,
    status_code=200,
    responses={
        200: {"description": "Credit balance retrieved successfully"},
        404: {"description": "Credit account not found"}
    }
)
async def get_credit_balance(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's credit balance

    Retrieves the current credit balance for the authenticated user.
    Requires valid JWT access token.

    **Returns:**
    - **user_id**: User's UUID
    - **available_credits**: Credits available for use
    - **reserved_credits**: Credits reserved for ongoing operations
    - **total_spent**: Total credits spent historically
    - **created_at**: Account creation timestamp
    - **updated_at**: Last update timestamp

    **Raises:**
    - **401 Unauthorized**: Invalid or missing authentication token
    - **404 Not Found**: User's credit account not found
    """
    user_id = UUID(current_user["user_id"])
    credit = await CreditService.get_user_credit(db, user_id)
    return {"data": credit.model_dump()}


@router.post(
    "/add",
    response_model=dict,
    status_code=201,
    responses={
        201: {"description": "Credits added successfully"},
        404: {"description": "Credit account not found"},
        422: {"description": "Invalid input - negative amount"}
    }
)
async def add_credits(
    credit_data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Add credits to user account

    Creates a PURCHASE transaction and increases the user's available credit balance.
    Typically called after successful payment processing.
    Requires valid JWT access token.

    **Request Body:**
    - **amount**: Amount of credits to add (must be positive float)
    - **reference_id**: Reference identifier (e.g., payment ID, transaction ID)

    **Returns:**
    - **id**: Transaction ID (UUID)
    - **credit_id**: Associated credit account ID
    - **amount**: Amount of credits added
    - **type**: Transaction type (always "PURCHASE")
    - **reference_id**: Reference identifier provided
    - **timestamp**: Transaction timestamp

    **Raises:**
    - **401 Unauthorized**: Invalid or missing authentication token
    - **404 Not Found**: User's credit account not found
    - **422 Validation Error**: Invalid amount (negative or zero)
    """
    user_id = UUID(current_user["user_id"])
    amount = float(credit_data.get("amount", 0))
    reference_id = credit_data.get("reference_id")

    if amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Amount must be positive"
        )

    if not reference_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Reference ID is required"
        )

    transaction = await CreditService.add_credits(
        db=db,
        user_id=user_id,
        amount=amount,
        reference_id=reference_id
    )
    return {"data": transaction.model_dump()}


@router.post(
    "/use",
    response_model=dict,
    status_code=200,
    responses={
        200: {"description": "Credits used successfully"},
        404: {"description": "Credit account not found"},
        409: {"description": "Insufficient credit balance"},
        422: {"description": "Invalid input - negative amount"}
    }
)
async def use_credits(
    credit_data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Deduct credits from user account

    Creates a USAGE transaction and decreases the user's available credit balance.
    Used when user generates videos or consumes other paid services.
    Validates sufficient balance before deduction.
    Requires valid JWT access token.

    **Request Body:**
    - **amount**: Amount of credits to use (must be positive float)
    - **reference_id**: Reference identifier (e.g., video generation ID)

    **Returns:**
    - **id**: Transaction ID (UUID)
    - **credit_id**: Associated credit account ID
    - **amount**: Amount of credits used
    - **type**: Transaction type (always "USAGE")
    - **reference_id**: Reference identifier provided
    - **timestamp**: Transaction timestamp

    **Raises:**
    - **401 Unauthorized**: Invalid or missing authentication token
    - **404 Not Found**: User's credit account not found
    - **409 Conflict**: Insufficient credit balance
    - **422 Validation Error**: Invalid amount (negative or zero)
    """
    user_id = UUID(current_user["user_id"])
    amount = float(credit_data.get("amount", 0))
    reference_id = credit_data.get("reference_id")

    if amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Amount must be positive"
        )

    if not reference_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Reference ID is required"
        )

    transaction = await CreditService.use_credits(
        db=db,
        user_id=user_id,
        amount=amount,
        reference_id=reference_id
    )
    return {"data": transaction.model_dump()}


@router.get(
    "/history",
    response_model=dict,
    status_code=200,
    responses={
        200: {"description": "Transaction history retrieved successfully"}
    }
)
async def get_credit_history(
    limit: int = Query(default=10, ge=1, le=100, description="Maximum number of transactions to return"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get credit transaction history

    Retrieves the user's credit transaction history with pagination.
    Returns transactions ordered by timestamp (most recent first).
    Requires valid JWT access token.

    **Query Parameters:**
    - **limit**: Maximum number of transactions to return (default: 10, min: 1, max: 100)

    **Returns:**
    List of transaction objects, each containing:
    - **id**: Transaction ID (UUID)
    - **credit_id**: Associated credit account ID
    - **amount**: Transaction amount
    - **type**: Transaction type ("PURCHASE", "USAGE", or "REFUND")
    - **reference_id**: Reference identifier
    - **timestamp**: Transaction timestamp

    **Raises:**
    - **401 Unauthorized**: Invalid or missing authentication token
    """
    user_id = UUID(current_user["user_id"])
    transactions = await CreditService.get_credit_history(
        db=db,
        user_id=user_id,
        limit=limit
    )

    # Convert list of Pydantic models to list of dicts
    transaction_list = [t.model_dump() for t in transactions]
    return {"data": transaction_list}
