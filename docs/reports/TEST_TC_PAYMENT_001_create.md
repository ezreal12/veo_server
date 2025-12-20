# TEST REPORT: TC-PAYMENT-001 - Create Payment

**Test Case ID**: TC-PAYMENT-001
**Date**: 2025-12-20
**Status**: ❌ FAIL (Schema Mismatch)

## 1. Test Objective

결제 요청 생성 성공 및 PaymentIntent 생성 검증

## 2. Prerequisites

- ✅ 사용자 가입 완료 (payment_test_user@example.com)
- ✅ JWT access_token 획득
- ✅ 서버 실행 중 (http://127.0.0.1:8001)

## 3. Request Details

**Method**: POST
**URL**: http://127.0.0.1:8001/api/v1/payments/create
**Headers**:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

**Body**:
```json
{
  "user_id": "2a94405d-ba31-4b8c-8a32-33336f503b15",
  "payment_method_id": "ac60603a-5b33-48f7-9b8e-919bfcafe752",
  "amount": 100.00,
  "currency": "USD"
}
```

## 4. Response Details

**Status Code**: 500 Internal Server Error
**Response Time**: 18ms
**Headers**: application/json
**Body**:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-20T10:58:25.929361+00:00",
  "request_id": "req_312101cbc1f2"
}
```

## 5. Validation Results

- ❌ HTTP 상태 코드 201 (실제: 500)
- ❌ payment_id (UUID) 생성됨 (생성 실패)
- ❌ amount = 100.00 (확인 불가)
- ❌ currency = "USD" (확인 불가)
- ❌ status = "pending" (확인 불가)
- ❌ payment_method = "card" (확인 불가)

**All validation checks failed due to 500 Internal Server Error**

## 6. Root Cause Analysis

### Schema Mismatch Issue

**Problem**: 라우터 스키마와 서비스 구현 간 필드 불일치

#### Router Schema (app/routers/payments.py)
```python
# Uses: PaymentCreate schema (app/schemas/payment.py:39-44)
class PaymentCreate(BaseSchema):
    user_id: UUID
    payment_method_id: UUID
    amount: Decimal  # ← Schema expects "amount"
    currency: Literal["USD", "EUR", "KRW"] = "USD"
```

#### Service Implementation (app/services/payment.py:30-51)
```python
async def create_payment(db: AsyncSession, user_id: UUID, req: PaymentCreateRequest) -> dict:
    try:
        intent = stripe.PaymentIntent.create(
            amount=int(req.amount_usd * 100),  # ← Service expects "amount_usd"
            currency="usd",
            metadata={"user_id": str(user_id), "credit_amount": req.credit_amount},  # ← Also expects "credit_amount"
        )
    except stripe.error.StripeError as e:
        raise PaymentProcessingError(str(e))

    payment = Payment(
        user_id=user_id,
        amount_usd=req.amount_usd,  # ← Service uses "amount_usd"
        credit_amount=req.credit_amount,  # ← Service uses "credit_amount"
        payment_method=req.payment_method,  # ← Service uses "payment_method" (not payment_method_id)
        ...
    )
```

### Expected Schema (based on Service)
```python
class PaymentCreateRequest(BaseSchema):
    amount_usd: Decimal  # NOT "amount"
    credit_amount: int   # Missing in current schema
    payment_method: str  # NOT "payment_method_id"
```

### Actual Schema (current)
```python
class PaymentCreate(BaseSchema):
    user_id: UUID
    payment_method_id: UUID
    amount: Decimal
    currency: Literal["USD", "EUR", "KRW"]
```

## 7. Error Analysis

### Error Flow
1. Request arrives with schema: `{user_id, payment_method_id, amount, currency}`
2. Pydantic validates request successfully (schema matches OpenAPI)
3. Router calls `PaymentService.create_payment(db, user_id, req)`
4. Service tries to access `req.amount_usd` → **AttributeError** (no such field)
5. Exception handler catches error → Returns 500 Internal Server Error

### OpenAPI Spec Confirmation
```json
{
  "properties": {
    "user_id": {"type": "string", "format": "uuid"},
    "payment_method_id": {"type": "string", "format": "uuid"},
    "amount": {"type": "number", "exclusiveMinimum": 0.0},
    "currency": {"type": "string", "enum": ["USD", "EUR", "KRW"], "default": "USD"}
  },
  "required": ["user_id", "payment_method_id", "amount"]
}
```

## 8. Implementation Status

**Status**: ❌ Not Functional
**Issue**: Schema mismatch between router and service
**Severity**: **CRITICAL** - Payment creation completely broken

### Required Fixes

**Option 1**: Update PaymentCreate schema to match service expectations
```python
class PaymentCreate(BaseSchema):
    """Schema for payment creation"""
    amount_usd: Decimal = Field(..., decimal_places=2, gt=0)
    credit_amount: int = Field(..., gt=0)
    payment_method: str = Field(..., max_length=50)
```

**Option 2**: Update PaymentService to match current schema
```python
async def create_payment(db: AsyncSession, user_id: UUID, req: PaymentCreate) -> dict:
    # Convert amount to USD cents
    amount_cents = int(req.amount * 100)

    # Calculate credit_amount from amount (needs business logic)
    credit_amount = calculate_credits_from_amount(req.amount, req.currency)

    intent = stripe.PaymentIntent.create(
        amount=amount_cents,
        currency=req.currency.lower(),
        metadata={"user_id": str(user_id), "credit_amount": credit_amount},
    )

    payment = Payment(
        user_id=user_id,
        amount_usd=req.amount,  # Use amount field
        credit_amount=credit_amount,
        payment_method=...,  # Need to fetch from payment_method_id
        ...
    )
```

**Recommendation**: Option 2 (update service) is preferred because:
- Current schema is more RESTful and user-friendly
- Separates payment method ID from payment method type
- Supports multiple currencies properly
- Follows standard payment API design patterns

## 9. Screenshots/Evidence

### curl Command
```bash
curl -X POST http://127.0.0.1:8001/api/v1/payments/create \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "2a94405d-ba31-4b8c-8a32-33336f503b15",
    "payment_method_id": "ac60603a-5b33-48f7-9b8e-919bfcafe752",
    "amount": 100.00,
    "currency": "USD"
  }' \
  -w "\n%{http_code}\n" -s
```

### Output
```
{"error":{"code":"INTERNAL_ERROR","message":"Internal server error","details":{}},"timestamp":"2025-12-20T10:58:25.929361+00:00","request_id":"req_312101cbc1f2"}
500
```

## 10. Conclusion

### Test Result: ❌ FAIL

**Expected Result**:
- Status: 201 Created
- Response contains payment object with id, user_id, amount, currency, status="pending"

**Actual Result**:
- Status: 500 Internal Server Error
- Payment creation failed due to schema mismatch

### Blockers
1. **CRITICAL**: Schema mismatch between `/app/routers/payments.py` (uses PaymentCreate) and `/app/services/payment.py` (expects amount_usd, credit_amount)
2. Missing payment_method resolution logic (payment_method_id → payment_method string)
3. Missing credit_amount calculation logic

### Next Steps
1. Fix schema mismatch (choose Option 1 or 2 above)
2. Implement payment_method lookup from payment_method_id
3. Implement credit_amount calculation logic
4. Re-run TC-PAYMENT-001 after fixes
5. Update integration tests to match corrected schema

### Impact Assessment
- **User Impact**: 🔴 HIGH - Payment creation completely unavailable
- **Business Impact**: 🔴 CRITICAL - No revenue generation possible
- **Priority**: 🔴 P0 - Must fix immediately
