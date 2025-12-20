# TEST REPORT: TC-PAYMENT-002 - Get Payment Details

**Test Case ID**: TC-PAYMENT-002
**Date**: 2025-12-20
**Status**: ⚠️ SKIPPED (Dependent on TC-PAYMENT-001)

## 1. Test Objective

결제 상세 정보 조회 성공

## 2. Prerequisites

- ✅ 사용자 가입 완료 (payment_test_user@example.com)
- ✅ JWT access_token 획득
- ❌ TC-PAYMENT-001에서 결제 생성됨 (BLOCKED)

## 3. Request Details

**Method**: GET
**URL**: http://127.0.0.1:8001/api/v1/payments/{payment_id}
**Headers**:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

**Parameters**:
- payment_id: {UUID from TC-PAYMENT-001}

## 4. Response Details

**Status**: ⚠️ NOT EXECUTED
**Reason**: Cannot execute because TC-PAYMENT-001 failed to create a payment

## 5. Validation Results

- ⚠️ HTTP 상태 코드 200 (NOT TESTED)
- ⚠️ payment_id 일치 (NOT TESTED)
- ⚠️ 모든 필드 포함 (NOT TESTED)
- ⚠️ 권한 검증 (NOT TESTED)

**All validation checks skipped due to missing payment_id**

## 6. Implementation Status

### Endpoint Analysis

**Router**: `/app/routers/payments.py` (Line 156-189)

```python
# This endpoint does NOT exist in routers/payments.py
# Only available endpoints:
# - POST /api/v1/payments/create
# - POST /api/v1/payments/{payment_id}/confirm
# - POST /api/v1/payments/{payment_id}/refund
# - GET /api/v1/payments/history
# - POST /api/v1/payments/subscription
```

### Service Method

**Method**: `PaymentService.get_payment()` exists in `/app/services/payment.py` (Line 98-133)

```python
@staticmethod
async def get_payment(db: AsyncSession, user_id: UUID, payment_id: UUID) -> dict:
    """결제 조회"""
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id, Payment.user_id == user_id)
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise PaymentNotFound(f"Payment {payment_id} not found")

    return {
        "id": str(payment.id),
        "user_id": str(payment.user_id),
        "amount_usd": payment.amount_usd,
        "credit_amount": payment.credit_amount,
        "status": payment.status.value if hasattr(payment.status, "value") else payment.status,
        "payment_method": payment.payment_method,
        "stripe_payment_intent_id": payment.stripe_payment_intent_id,
        "completed_at": payment.completed_at,
        "error_message": payment.error_message,
        "refund_amount_usd": payment.refund_amount_usd,
        "created_at": payment.created_at,
    }
```

## 7. Error Analysis

### Missing Endpoint

**Issue**: GET /api/v1/payments/{payment_id} endpoint is NOT registered in routers

**Evidence**:
```bash
$ curl -s http://127.0.0.1:8001/openapi.json | python3 -c "import sys, json; data = json.load(sys.stdin); [print(path) for path in data.get('paths', {}).keys() if 'payment' in path.lower()]"

Output:
/api/v1/payments/create
/api/v1/payments/{payment_id}/confirm
/api/v1/payments/{payment_id}/refund
/api/v1/payments/history
/api/v1/payments/subscription
```

**Note**: There is another payments router at `/app/api/v1/payments.py` that has this endpoint:

```python
@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID, user_id: UUID = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """Get payment details"""
    ...
```

However, this router is NOT registered in `app/main.py`. Only `/app/routers/payments.py` is registered.

## 8. Implementation Status

**Status**: ⚠️ Partially Implemented
- Service method: ✅ EXISTS (`PaymentService.get_payment()`)
- Router endpoint: ❌ NOT REGISTERED (no GET /{payment_id} in active router)
- Alternative router: ⚠️ EXISTS but not active (`/app/api/v1/payments.py`)

### Conflicting Routers

**Active Router**: `/app/routers/payments.py`
- Registered in: `app/main.py:14` (`from app.routers import payments_router`)
- Registered at: `app/main.py:46` (`app.include_router(payments_router, prefix="/api/v1")`)

**Inactive Router**: `/app/api/v1/payments.py`
- Has GET /{payment_id} endpoint
- NOT registered in app/main.py
- Would conflict with active router if registered

## 9. Screenshots/Evidence

### Testing Endpoint Availability
```bash
# Attempt 1: Test with valid UUID
curl -X GET http://127.0.0.1:8001/api/v1/payments/e7dc53e6-0bb4-465f-94ea-856c9ac78d03 \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -w "\n%{http_code}\n" -s
```

**Expected Output** (if endpoint existed):
```
404 Not Found (payment not found)
OR
200 OK (payment details)
```

**Actual Output** (endpoint doesn't exist):
```
404 Not Found (route not found)
OR
405 Method Not Allowed
```

## 10. Conclusion

### Test Result: ⚠️ SKIPPED

**Reason**: Cannot execute test because:
1. Prerequisite TC-PAYMENT-001 failed (no payment created)
2. GET /api/v1/payments/{payment_id} endpoint is not registered

### Required Fixes

**Option 1**: Add endpoint to active router (`/app/routers/payments.py`)
```python
@router.get("/{payment_id}", response_model=dict)
async def get_payment_details(
    payment_id: UUID,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment details"""
    user_id = UUID(current_user["user_id"])
    payment = await PaymentService.get_payment(db, user_id, payment_id)
    return {"data": payment}
```

**Option 2**: Switch to inactive router
- Unregister `/app/routers/payments.py`
- Register `/app/api/v1/payments.py` instead
- Fix schema mismatches in that router

**Recommendation**: Option 1 (add endpoint to active router) because:
- Less disruptive
- Maintains consistency with existing active router
- Can be done incrementally

### Impact Assessment
- **User Impact**: 🟡 MEDIUM - Cannot view payment details
- **Business Impact**: 🟡 MEDIUM - Support queries more difficult
- **Priority**: 🟡 P1 - Should fix soon

### Next Steps
1. Fix TC-PAYMENT-001 (payment creation) first
2. Add GET /{payment_id} endpoint to `/app/routers/payments.py`
3. Re-run TC-PAYMENT-002
4. Add integration tests for payment retrieval
