"""
Credit management API endpoints.
Routes:
  GET /api/v1/credits/balance
  GET /api/v1/credits/transactions
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.credit import CreditResponse, CreditHistoryResponse
from app.services.credit import CreditService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import CreditNotFound

router = APIRouter(prefix="/api/v1/credits", tags=["credits"])


@router.get("/balance", response_model=CreditResponse)
async def get_balance(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's credit balance"""
    try:
        service = CreditService(db)
        return await service.get_balance(user_id)
    except CreditNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.detail)
        )


@router.get("/transactions", response_model=CreditHistoryResponse)
async def get_transactions(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get user's credit transaction history with pagination"""
    service = CreditService(db)
    return await service.get_transactions(user_id, page, limit)
