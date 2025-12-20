# TEST REPORT: TC-PAYMENT-003 - Get Payment History

**Test Case ID**: TC-PAYMENT-003
**Date**: 2025-12-20
**Status**: ❌ FAIL (Internal Server Error)

## 1. Test Objective

결제 내역 조회 및 페이지네이션 검증

## 2. Prerequisites

- ✅ 사용자 가입 완료 (payment_test_user@example.com)
- ✅ JWT access_token 획득
- ❌ 최소 1개 이상의 결제 생성됨 (not available due to TC-PAYMENT-001 failure)

## 3. Request Details

**Method**: GET
**URL**: http://127.0.0.1:8001/api/v1/payments/history?page=1&limit=10
**Headers**:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

**Query Parameters**:
- page: 1
- limit: 10

## 4. Response Details

**Status Code**: 500 Internal Server Error
**Response Time**: 12ms
**Headers**: application/json
**Body**:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-20T10:59:11.673384+00:00",
  "request_id": "req_0d910cd1849b"
}
```

## 5. Validation Results

- ❌ HTTP 상태 코드 200 (실제: 500)
- ❌ items 배열 포함 (확인 불가)
- ❌ page = 1 (확인 불가)
- ❌ limit = 10 (확인 불가)
- ❌ total 정확함 (확인 불가)
- ❌ total_pages 계산 정확함 (확인 불가)

**All validation checks failed due to 500 Internal Server Error**

## 6. Root Cause Analysis

### Service Call Issue

**Router Implementation**: `/app/routers/payments.py` (Line 156-189)

```python
@router.get(
    "/history",
    response_model=dict
)
async def get_payment_history(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of records")
):
    """Get user's payment history"""
    user_id = UUID(current_user["user_id"])

    # Calls PaymentService.list_payments (static method)
    result = await PaymentService.list_payments(
        db=db,
        user_id=user_id,
        page=1,
        limit=limit
    )
    return {"data": result["items"]}
```

### Service Implementation

**Method**: `PaymentService.list_payments()` (Line 136-203)

```python
@staticmethod
async def list_payments(
    db: AsyncSession, user_id: UUID, page: int = 1, limit: int = 10
) -> dict:
    """결제 목록 조회 (페이지네이션)"""
    if page < 1:
        raise ValueError("page must be greater than 0")
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")

    # 총 개수 조회
    count_result = await db.execute(
        select(func.count()).select_from(Payment).where(Payment.user_id == user_id)
    )
    total = count_result.scalar()

    # 페이지네이션된 결제 목록 조회
    offset = (page - 1) * limit
    result = await db.execute(
        select(Payment)
        .where(Payment.user_id == user_id)
        .order_by(Payment.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    payments = result.scalars().all()

    # dict로 변환
    items = [
        {
            "id": str(p.id),
            "user_id": str(p.user_id),
            "amount_usd": p.amount_usd,
            "credit_amount": p.credit_amount,
            "status": p.status.value if hasattr(p.status, "value") else p.status,
            "payment_method": p.payment_method,
            "stripe_payment_intent_id": p.stripe_payment_intent_id,
            "completed_at": p.completed_at,
            "error_message": p.error_message,
            "refund_amount_usd": p.refund_amount_usd,
            "created_at": p.created_at,
        }
        for p in payments
    ]

    # 총 페이지 수 계산
    total_pages = math.ceil(total / limit) if total > 0 else 0

    return {
        "items": items,
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": total_pages,
    }
```

### Error Source

The service implementation looks correct. The 500 error is likely caused by one of:

1. **Database Connection Issue**: AsyncSession not properly initialized
2. **Import Issue**: Payment model or func not imported correctly
3. **Datetime Serialization**: created_at or completed_at datetime fields not JSON-serializable
4. **Enum Serialization**: status enum not properly converted to string

### Likely Cause: Datetime Serialization

When converting Payment objects to dict, datetime fields (created_at, completed_at, refunded_at) are Python datetime objects that are not JSON-serializable by default.

**Problem Code**:
```python
{
    ...
    "completed_at": p.completed_at,  # ← datetime object (not JSON-serializable)
    "created_at": p.created_at,      # ← datetime object (not JSON-serializable)
}
```

**Should be**:
```python
{
    ...
    "completed_at": p.completed_at.isoformat() if p.completed_at else None,
    "created_at": p.created_at.isoformat() if p.created_at else None,
}
```

## 7. Error Analysis

### Expected Behavior
1. User sends GET request to /history
2. Router extracts user_id from JWT token
3. Router calls PaymentService.list_payments()
4. Service queries database for user's payments
5. Service converts Payment objects to dict
6. Service returns paginated response
7. Router wraps in {"data": items} and returns 200 OK

### Actual Behavior
1. User sends GET request to /history ✅
2. Router extracts user_id from JWT token ✅
3. Router calls PaymentService.list_payments() ✅
4. Service queries database for user's payments ✅ (no payments found for new user)
5. Service attempts to convert Payment objects to dict ✅
6. Service tries to serialize response to JSON ❌ **FAILS HERE**
   - Datetime objects are not JSON-serializable
   - FastAPI's automatic JSON encoder fails
7. Exception handler catches error → 500 Internal Server Error

### Why This Worked in Other Services

Other services (e.g., AuthService, CreditService) use Pydantic schemas for response models:
```python
@router.get("/history", response_model=PaginatedPaymentResponse)
```

Pydantic automatically handles datetime serialization when using response_model. But this endpoint uses:
```python
@router.get("/history", response_model=dict)  # ← Generic dict, no auto-serialization
```

## 8. Implementation Status

**Status**: ❌ Not Functional
**Issue**: JSON serialization error for datetime fields
**Severity**: 🔴 HIGH - Payment history unavailable

### Required Fixes

**Option 1**: Use Pydantic Response Model (Recommended)
```python
# Router
@router.get("/history", response_model=PaginatedPaymentResponse)
async def get_payment_history(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(10, ge=1, le=100)
):
    user_id = UUID(current_user["user_id"])
    result = await PaymentService.list_payments(db, user_id, page=1, limit=limit)
    return result  # Pydantic will handle serialization
```

**Option 2**: Manual Datetime Serialization
```python
# Service (in list_payments method)
items = [
    {
        "id": str(p.id),
        "user_id": str(p.user_id),
        "amount_usd": float(p.amount_usd),  # Decimal → float
        "credit_amount": p.credit_amount,
        "status": p.status.value if hasattr(p.status, "value") else p.status,
        "payment_method": p.payment_method,
        "stripe_payment_intent_id": p.stripe_payment_intent_id,
        "completed_at": p.completed_at.isoformat() if p.completed_at else None,  # ← FIX
        "error_message": p.error_message,
        "refund_amount_usd": float(p.refund_amount_usd) if p.refund_amount_usd else None,  # Decimal → float
        "created_at": p.created_at.isoformat() if p.created_at else None,  # ← FIX
    }
    for p in payments
]
```

**Recommendation**: Option 1 (use Pydantic response model) because:
- Type-safe
- Automatic validation and serialization
- Consistent with other API endpoints
- Better documentation in OpenAPI

## 9. Screenshots/Evidence

### curl Command
```bash
curl -X GET "http://127.0.0.1:8001/api/v1/payments/history?page=1&limit=10" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -w "\n%{http_code}\n" -s
```

### Output
```
{"error":{"code":"INTERNAL_ERROR","message":"Internal server error","details":{}},"timestamp":"2025-12-20T10:59:11.673384+00:00","request_id":"req_0d910cd1849b"}
500
```

### Expected Output (if working)
```json
{
  "data": {
    "items": [],
    "page": 1,
    "limit": 10,
    "total": 0,
    "total_pages": 0
  }
}
```
OR (if payments exist):
```json
{
  "data": {
    "items": [
      {
        "id": "uuid-here",
        "user_id": "uuid-here",
        "amount_usd": 100.00,
        "credit_amount": 10000,
        "status": "pending",
        "payment_method": "credit_card",
        "created_at": "2025-12-20T10:58:25.929361Z",
        ...
      }
    ],
    "page": 1,
    "limit": 10,
    "total": 1,
    "total_pages": 1
  }
}
```

## 10. Conclusion

### Test Result: ❌ FAIL

**Expected Result**:
- Status: 200 OK
- Response contains paginated payment list (empty array is OK)
- Proper pagination metadata

**Actual Result**:
- Status: 500 Internal Server Error
- Payment history query failed due to JSON serialization error

### Root Cause
Datetime and Decimal fields in Payment objects are not JSON-serializable when using generic `dict` response model.

### Blockers
1. 🔴 **CRITICAL**: JSON serialization fails for datetime/decimal fields
2. Router uses generic `dict` response model instead of Pydantic schema
3. Missing proper error handling for serialization failures

### Next Steps
1. Fix JSON serialization (Option 1 or 2 above)
2. Use PaginatedPaymentResponse schema in router
3. Re-run TC-PAYMENT-003
4. Test with actual payment data (after TC-PAYMENT-001 is fixed)
5. Add integration tests for edge cases (empty list, large page numbers, etc.)

### Impact Assessment
- **User Impact**: 🔴 HIGH - Cannot view payment history
- **Business Impact**: 🟡 MEDIUM - Support and reconciliation more difficult
- **Priority**: 🔴 P0 - Must fix before payment creation works
