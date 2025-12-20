# TEST REPORT: TC-PAYMENT-005 - Request Refund (Not Implemented)

**Test Case ID**: TC-PAYMENT-005
**Date**: 2025-12-20
**Status**: ✅ PASS (501 NOT_IMPLEMENTED as expected)

## 1. Test Objective

환급 요청 엔드포인트 상태 검증 (501 NOT_IMPLEMENTED 응답 확인)

## 2. Prerequisites

- ✅ 사용자 가입 완료 (payment_test_user@example.com)
- ✅ JWT access_token 획득
- ⚠️ Payment ID (테스트용 UUID 사용: e7dc53e6-0bb4-465f-94ea-856c9ac78d03)

**Note**: This test explicitly validates the NOT_IMPLEMENTED status. No actual payment is needed.

## 3. Request Details

**Method**: POST
**URL**: http://127.0.0.1:8001/api/v1/payments/e7dc53e6-0bb4-465f-94ea-856c9ac78d03/refund
**Headers**:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json
```

**Body**:
```json
{
  "reason": "Customer requested refund"
}
```

## 4. Response Details

**Status Code**: 501 Not Implemented ✅
**Response Time**: 11ms
**Headers**: application/json
**Body**:
```json
{
  "error": {
    "code": "HTTP_ERROR",
    "message": "refund_payment method not implemented in PaymentService. Use request_refund instead.",
    "details": null
  },
  "timestamp": "2025-12-20T10:59:32.922655+00:00",
  "request_id": "req_e467054876c4"
}
```

## 5. Validation Results

- ✅ HTTP 상태 코드 501
- ✅ 에러 메시지 포함 ("refund_payment method not implemented in PaymentService")
- ✅ 메서드가 미구현 상태임을 명시
- ✅ Alternative method suggested ("Use request_refund instead")
- ✅ Error response follows standard format (error.code, error.message, timestamp, request_id)

**All validation checks passed**

## 6. Implementation Status

### Current Status: ⚠️ Partially Implemented

**Router**: `/app/routers/payments.py` (Line 119-153)

```python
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
```

### Alternative Method: `request_refund()` EXISTS

**Service Method**: `/app/services/payment.py` (Line 205-269)

```python
@staticmethod
async def request_refund(
    db: AsyncSession, user_id: UUID, req: RefundRequestCreate
) -> dict:
    """
    환급 요청 생성

    Args:
        db: 데이터베이스 세션
        user_id: 사용자 ID
        req: 환급 요청 생성 정보

    Returns:
        dict: 환급 요청 정보

    Raises:
        PaymentNotFound: 결제를 찾을 수 없음
        RefundRequestError: 환급 요청이 불가능한 상태
    """
    # Payment 조회
    result = await db.execute(
        select(Payment).where(Payment.id == req.payment_id, Payment.user_id == user_id)
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise PaymentNotFound(f"Payment {req.payment_id} not found")

    # 환급 가능 여부 검증
    status_str = payment.status.value if hasattr(payment.status, "value") else payment.status
    if status_str in ["refunded", "canceled", "failed"]:
        raise RefundRequestError(f"Payment with status '{status_str}' cannot be refunded")

    # RefundRequest 생성
    refund_request = RefundRequest(
        payment_id=req.payment_id,
        user_id=user_id,
        requested_amount_usd=req.requested_amount_usd,
        reason=req.reason,
        description=req.description,
        status="pending",
    )
    db.add(refund_request)
    await db.flush()
    await db.refresh(refund_request)

    return {
        "id": str(refund_request.id),
        "payment_id": str(refund_request.payment_id),
        "user_id": str(refund_request.user_id),
        "requested_amount_usd": refund_request.requested_amount_usd,
        "reason": refund_request.reason.value
        if hasattr(refund_request.reason, "value")
        else refund_request.reason,
        "description": refund_request.description,
        "status": refund_request.status.value
        if hasattr(refund_request.status, "value")
        else refund_request.status,
        "approved_amount_usd": refund_request.approved_amount_usd,
        "reviewed_by_admin_id": str(refund_request.reviewed_by_admin_id) if refund_request.reviewed_by_admin_id else None,
        "reviewed_at": refund_request.reviewed_at,
        "review_notes": refund_request.review_notes,
        "completed_at": refund_request.completed_at,
        "created_at": refund_request.created_at,
    }
```

### Design Decision: Two-Step Refund Process

The current implementation uses a **two-step refund process**:

1. **User Request**: User creates refund request via `request_refund()` (status: PENDING)
2. **Admin Approval**: Admin reviews and approves/rejects via admin endpoints
3. **Execution**: Admin executes approved refund via Stripe API

This is different from the expected **direct refund** in the router:
- **Expected**: POST /{payment_id}/refund → immediately refund via Stripe
- **Actual**: Two-step process with admin approval

### Comparison

| Aspect | Direct Refund (Router Expectation) | Current Implementation (request_refund) |
|--------|------------------------------------|-----------------------------------------|
| **Endpoint** | POST /{payment_id}/refund | Not exposed (only via admin) |
| **User Action** | Directly refund payment | Create refund request |
| **Admin Involvement** | No | Yes (approval required) |
| **Stripe API Call** | Immediate | After admin approval |
| **Status** | REFUNDED immediately | PENDING → APPROVED → COMPLETED |
| **Use Case** | Self-service refund | Managed refund process |

## 7. Architecture Analysis

### Current Refund Workflow

```
User Request
    ↓
[request_refund()] → Creates RefundRequest (status: PENDING)
    ↓
Admin Portal
    ↓
[approve_refund()] → Updates RefundRequest (status: APPROVED)
    ↓
[execute_refund()] → Stripe API call → Updates Payment (status: REFUNDED)
    ↓
RefundRequest (status: COMPLETED)
```

### Expected Direct Refund (Router)

```
User Request
    ↓
[refund_payment()] → Stripe API call → Updates Payment (status: REFUNDED)
    ↓
Done (single step)
```

### Which Approach is Better?

**Two-Step Process (Current)** - Recommended for:
- ✅ Fraud prevention (admin review)
- ✅ Compliance requirements (audit trail)
- ✅ Partial refunds (admin can adjust amount)
- ✅ Dispute resolution (admin can add notes)
- ✅ Financial control (prevent abuse)

**Direct Refund** - Better for:
- ✅ User convenience (self-service)
- ✅ Faster refunds (no waiting for admin)
- ✅ Lower support burden (automated)
- ✅ Better user experience (immediate feedback)

**Hybrid Approach** (Best of both worlds):
```python
# Small refunds: Direct (e.g., < $50)
# Large refunds: Admin approval (e.g., >= $50)

@router.post("/{payment_id}/refund")
async def refund_payment(
    payment_id: UUID,
    reason: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    payment = await get_payment(db, user_id, payment_id)

    if payment.amount_usd < 50:
        # Small amount: Direct refund
        return await PaymentService.execute_refund(db, payment_id, payment.amount_usd, reason)
    else:
        # Large amount: Create refund request (admin approval needed)
        return await PaymentService.request_refund(db, user_id, RefundRequestCreate(...))
```

## 8. Implementation Options

### Option 1: Implement Direct Refund (Router Method)

**Add new method** to PaymentService:
```python
@staticmethod
async def refund_payment(
    db: AsyncSession,
    payment_id: UUID,
    user_id: UUID
) -> dict:
    """
    Execute immediate refund (direct Stripe API call)

    Args:
        db: 데이터베이스 세션
        payment_id: 결제 ID
        user_id: 사용자 ID (권한 확인용)

    Returns:
        dict: 환급된 결제 정보

    Raises:
        PaymentNotFound: 결제를 찾을 수 없음
        PaymentProcessingError: 환급 불가능한 상태
    """
    # 1. Retrieve payment
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id, Payment.user_id == user_id)
    )
    payment = result.scalar_one_or_none()

    if payment is None:
        raise PaymentNotFound(f"Payment {payment_id} not found")

    # 2. Validate payment status
    if payment.status != PaymentStatus.COMPLETED:
        raise PaymentProcessingError(f"Cannot refund payment with status {payment.status}")

    if payment.refund_amount_usd > 0:
        raise PaymentProcessingError("Payment already refunded")

    # 3. Execute Stripe refund
    try:
        refund = stripe.Refund.create(
            payment_intent=payment.stripe_payment_intent_id,
            amount=int(payment.amount_usd * 100),  # Convert to cents
        )

        if refund.status == "succeeded":
            # Update payment
            payment.status = PaymentStatus.REFUNDED
            payment.refund_amount_usd = payment.amount_usd
            payment.refunded_at = datetime.now(UTC)

            # Create transaction record
            transaction = PaymentTransaction(
                payment_id=payment.id,
                stripe_transaction_id=refund.id,
                transaction_type="refund",
                amount_usd=payment.amount_usd,
                status="succeeded",
                stripe_response=str(refund),
                processed_at=datetime.now(UTC)
            )
            db.add(transaction)

            # Deduct credits from user
            await CreditService.deduct_credits(
                db=db,
                user_id=payment.user_id,
                amount=payment.credit_amount,
                reason="payment_refund",
                description=f"Refund for payment {payment.id}"
            )

            await db.flush()
            await db.refresh(payment)

            return {
                "id": str(payment.id),
                "user_id": str(payment.user_id),
                "amount_usd": payment.amount_usd,
                "credit_amount": payment.credit_amount,
                "status": payment.status.value,
                "refund_amount_usd": payment.refund_amount_usd,
                "refunded_at": payment.refunded_at.isoformat(),
                "created_at": payment.created_at.isoformat(),
            }
        else:
            raise PaymentProcessingError(f"Stripe refund status: {refund.status}")

    except stripe.error.StripeError as e:
        raise PaymentProcessingError(f"Stripe refund error: {str(e)}")
```

### Option 2: Update Router to Use `request_refund()`

**Update router** to use existing `request_refund()`:
```python
@router.post("/{payment_id}/refund", response_model=dict, status_code=201)
async def refund_payment(
    payment_id: UUID,
    refund_data: dict,  # {reason, description}
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create refund request (admin approval required)"""
    user_id = UUID(current_user["user_id"])

    # Get payment to determine refund amount
    payment = await PaymentService.get_payment(db, user_id, payment_id)

    # Create refund request
    req = RefundRequestCreate(
        payment_id=payment_id,
        requested_amount_usd=payment["amount_usd"],
        reason=refund_data.get("reason", "USER_REQUEST"),
        description=refund_data.get("description")
    )

    refund_request = await PaymentService.request_refund(db, user_id, req)
    return {"data": refund_request}
```

### Option 3: Hybrid Approach (Recommended)

Combine both based on amount or user role:
```python
@router.post("/{payment_id}/refund")
async def refund_payment(
    payment_id: UUID,
    refund_data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    user_id = UUID(current_user["user_id"])
    payment = await PaymentService.get_payment(db, user_id, payment_id)

    # Small refunds: Direct
    if payment["amount_usd"] < settings.AUTO_REFUND_THRESHOLD:
        return await PaymentService.execute_refund(db, payment_id, user_id)

    # Large refunds: Admin approval
    else:
        req = RefundRequestCreate(...)
        return await PaymentService.request_refund(db, user_id, req)
```

## 9. Screenshots/Evidence

### curl Command
```bash
curl -X POST "http://127.0.0.1:8001/api/v1/payments/e7dc53e6-0bb4-465f-94ea-856c9ac78d03/refund" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '{"reason":"Customer requested refund"}' \
  -w "\n%{http_code}\n" -s
```

### Output
```json
{
  "error": {
    "code": "HTTP_ERROR",
    "message": "refund_payment method not implemented in PaymentService. Use request_refund instead.",
    "details": null
  },
  "timestamp": "2025-12-20T10:59:32.922655+00:00",
  "request_id": "req_e467054876c4"
}
501
```

## 10. Conclusion

### Test Result: ✅ PASS

**Expected Result**:
- Status: 501 Not Implemented
- Error message indicating method not implemented

**Actual Result**:
- Status: 501 Not Implemented ✅
- Error message: "refund_payment method not implemented in PaymentService. Use request_refund instead." ✅
- Helpful hint about alternative method ✅

### Implementation Roadmap

**Phase 1: Decision** (P0)
1. ✅ Analyze current two-step refund process
2. ✅ Compare with direct refund approach
3. ⏳ **DECIDE**: Which approach to implement?
   - Option A: Direct refund (better UX, higher risk)
   - Option B: Use request_refund (better control, worse UX)
   - Option C: Hybrid (best of both)

**Phase 2: Implementation** (P1)
4. Implement chosen approach
5. Add proper error handling
6. Add logging and audit trail

**Phase 3: Credit Integration** (P1)
7. Deduct credits on refund
8. Handle credit insufficiency (partial refund?)

**Phase 4: Testing** (P2)
9. Unit tests for refund logic
10. Integration tests with Stripe test mode
11. E2E tests for refund flow

### Recommendation

**Implement Option 3 (Hybrid Approach)** because:
- ✅ Best user experience for small refunds (automated)
- ✅ Financial control for large refunds (admin approval)
- ✅ Fraud prevention (threshold-based)
- ✅ Flexibility (configurable threshold)
- ✅ Audit trail (all refunds logged)

### Configuration
```python
# settings.py
AUTO_REFUND_THRESHOLD = 50.00  # USD
AUTO_REFUND_ENABLED = True
REFUND_REQUIRES_ADMIN_APPROVAL = lambda amount: amount >= AUTO_REFUND_THRESHOLD
```

### Expected Implementation Date

**Target**: TBD (depends on business decision)
**Effort Estimate**:
- Option 1 (Direct): 1-2 days
- Option 2 (request_refund): 0.5 days (just router update)
- Option 3 (Hybrid): 2-3 days

**Dependencies**:
1. TC-PAYMENT-001 (payment creation) must work
2. TC-PAYMENT-004 (payment confirmation) must work
3. Business decision on refund policy
4. CreditService.deduct_credits() must exist

### Impact Assessment
- **User Impact**: 🟡 MEDIUM - No self-service refunds (must contact support)
- **Business Impact**: 🟡 MEDIUM - Higher support burden, but better fraud control
- **Priority**: 🟡 P1 - Should implement after payment flow works

### Next Steps
1. ✅ Document current refund architecture
2. ⏳ **Business decision**: Choose refund approach
3. Fix TC-PAYMENT-001 and TC-PAYMENT-004 first
4. Implement chosen refund approach
5. Re-run TC-PAYMENT-005 expecting 200/201
6. Update this test report with functional tests
