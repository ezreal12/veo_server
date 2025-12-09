# VEO Server - Comprehensive Test Coverage Strategy

**Document Version**: 1.0
**Created**: 2025-12-07
**Author**: test-coverage (Claude Haiku 4.5)
**Project**: Google Veo, OpenAI Sora Integration - Video Generation API Server
**Status**: Test Strategy & Implementation Plan

---

## Executive Summary

This document provides the complete testing strategy for VEO Server, covering 80%+ code coverage with a strategic focus on critical business logic, error handling, and integration points.

**Testing Pyramid**:
- **60% Unit Tests** (60+ tests) - Service layer business logic
- **30% Integration Tests** (30+ tests) - API endpoints and module interactions
- **10% E2E Tests** (5+ tests) - Complete user workflows

**Total Target**: 95+ test cases with 80%+ code coverage

---

## Table of Contents

1. [Testing Philosophy](#testing-philosophy)
2. [Test Architecture](#test-architecture)
3. [Module-by-Module Test Plan](#module-by-module-test-plan)
4. [Critical Test Scenarios](#critical-test-scenarios)
5. [Mock & Fixture Strategy](#mock--fixture-strategy)
6. [Test Data Management](#test-data-management)
7. [Coverage Goals](#coverage-goals)
8. [CI/CD Integration](#cicd-integration)

---

## Testing Philosophy

### Principles

1. **Test Real Business Scenarios** - Not implementation details
2. **Focus on Risk** - Critical paths first (auth, credit, payments)
3. **Strategic Coverage** - 80% is better than 100% with slow tests
4. **Fast Feedback** - Unit tests < 100ms, integration tests < 1s
5. **Maintainability** - Tests are documentation, keep them clear

### Coverage Target Breakdown

```
Target: 80% Overall Coverage

By Layer:
- Core/Config:     100% (non-negotiable)
- Services:        85%  (business logic)
- Models:          70%  (mostly scaffolding)
- Schemas:         50%  (mostly validation)
- API Routers:     80%  (all paths)
- Integrations:    75%  (with mocks)
- Utils:           70%  (helpers)
```

---

## Test Architecture

### Directory Structure

```
tests/
├── __init__.py
├── conftest.py                          # Pytest fixtures & configuration
├── test_config.py                       # App configuration tests
│
├── unit/                                # Unit tests (60% of coverage)
│   ├── __init__.py
│   ├── test_auth_service.py             # Auth business logic (15 tests)
│   ├── test_credit_service.py           # Credit management (18 tests)
│   ├── test_payment_service.py          # Payment processing (12 tests)
│   ├── test_video_service.py            # Video generation logic (16 tests)
│   ├── test_admin_service.py            # Admin operations (10 tests)
│   ├── test_validators.py               # Validators (8 tests)
│   └── test_utils.py                    # Utility functions (5 tests)
│
├── integration/                         # Integration tests (30% of coverage)
│   ├── __init__.py
│   ├── test_auth_api.py                 # Auth endpoints (10 tests)
│   ├── test_credit_api.py               # Credit endpoints (8 tests)
│   ├── test_payment_api.py              # Payment endpoints (7 tests)
│   ├── test_video_api.py                # Video endpoints (8 tests)
│   ├── test_admin_api.py                # Admin endpoints (7 tests)
│   └── test_concurrent_operations.py    # Concurrency tests (5 tests)
│
└── e2e/                                 # End-to-end tests (10% of coverage)
    ├── __init__.py
    ├── test_signup_to_video.py          # Full signup → video flow
    ├── test_payment_flow.py             # Full payment → credit flow
    └── test_admin_workflow.py           # Full admin operations

Configuration:
├── pytest.ini                           # Pytest configuration
├── .coveragerc                          # Coverage configuration
└── requirements-test.txt                # Test dependencies
```

---

## Module-by-Module Test Plan

### Module 1: Authentication (Auth)

**Scope**: Signup, login, logout, token refresh, permission checks

#### Unit Tests (15 tests)

```python
TestAuthService:
  1. test_hash_password_different_each_time()
  2. test_verify_password_correct()
  3. test_verify_password_incorrect()
  4. test_verify_password_empty()

  5. test_create_access_token_has_claims()
  6. test_create_access_token_expires_in_15_min()
  7. test_create_refresh_token_expires_in_7_days()
  8. test_verify_token_valid()
  9. test_verify_token_expired()
  10. test_verify_token_invalid_signature()
  11. test_verify_token_missing_claims()

  12. test_validate_password_policy_too_short()
  13. test_validate_password_policy_no_special_char()
  14. test_validate_password_policy_strong()
  15. test_validate_email_format_invalid()
```

**Critical Scenarios**:
- ✅ Password hashing produces different hash each time (bcrypt salt)
- ✅ Token expiration is enforced (15min for access, 7day for refresh)
- ✅ Invalid tokens are rejected (tampered, expired, wrong secret)
- ✅ Password policy is validated (min 8 chars, special char required)

#### Integration Tests (10 tests)

```python
TestAuthAPI:
  1. test_signup_success_201()
     - Response: 201, user created, tokens issued

  2. test_signup_duplicate_email_409()
     - Response: 409 CONFLICT

  3. test_signup_invalid_email_400()
     - Response: 400 VALIDATION_ERROR

  4. test_signup_weak_password_400()
     - Response: 400 WEAK_PASSWORD

  5. test_login_success_200()
     - Response: 200, access + refresh tokens

  6. test_login_invalid_password_401()
     - Response: 401 INVALID_CREDENTIALS

  7. test_login_user_not_found_401()
     - Response: 401 INVALID_CREDENTIALS

  8. test_logout_success_200()
     - Token added to blacklist (Redis)

  9. test_refresh_token_valid_200()
     - Response: 200, new access token

  10. test_refresh_token_expired_401()
      - Response: 401 TOKEN_EXPIRED
```

**Error Code Coverage**:
- ✅ `E001_INVALID_EMAIL`
- ✅ `E002_WEAK_PASSWORD`
- ✅ `E003_USER_EXISTS`
- ✅ `E101_INVALID_CREDENTIALS`
- ✅ `E102_TOKEN_EXPIRED`
- ✅ `E103_TOKEN_INVALID`
- ✅ `E104_TOKEN_REVOKED`

---

### Module 2: Credit System (Credit)

**Scope**: Balance queries, deduction, restoration, transaction history, refunds

#### Unit Tests (18 tests)

```python
TestCreditService:
  1. test_get_balance_success()

  2. test_deduct_credit_sufficient_balance()
  3. test_deduct_credit_insufficient_balance()
  4. test_deduct_credit_exact_balance()
  5. test_deduct_credit_zero_amount()

  6. test_add_credit_success()
  7. test_add_credit_large_amount()

  8. test_concurrent_deduction_no_overdraft()
     - 100 concurrent requests, only 100 succeed (balance=10000, cost=100)

  9. test_restore_credit_success()
  10. test_restore_credit_already_restored()  # Idempotency

  11. test_transaction_immutable()
      - Cannot modify completed transaction

  12. test_get_transactions_paginated()
  13. test_get_transactions_filter_by_type()

  14. test_refund_eligible_within_30_days()
  15. test_refund_ineligible_after_30_days()
  16. test_refund_with_usage_fee_applied()
  17. test_refund_no_usage_full_refund()

  18. test_credit_cache_invalidation()
      - Cache invalidated after balance change
```

**Critical Scenarios**:
- ✅ Concurrent deductions don't cause overdraft (pessimistic locking)
- ✅ Credit restoration is idempotent (no duplicate credits)
- ✅ Transactions are immutable audit logs
- ✅ Refund policy enforced (30-day window, 7% fee for used credits)
- ✅ Cache invalidated on balance changes

#### Integration Tests (8 tests)

```python
TestCreditAPI:
  1. test_get_balance_unauthorized_401()
  2. test_get_balance_success_200()
  3. test_get_balance_zero_initial()

  4. test_get_transactions_paginated()
  5. test_get_transactions_filter_type()

  6. test_request_refund_success_200()
  7. test_request_refund_ineligible_409()
  8. test_request_refund_fee_deducted()
```

**Error Code Coverage**:
- ✅ `E201_INSUFFICIENT_CREDITS`
- ✅ `E202_CREDIT_RESTORE_FAILED`
- ✅ `E301_REFUND_INELIGIBLE`
- ✅ `E302_REFUND_ALREADY_PROCESSED`

---

### Module 3: Payment (Payment)

**Scope**: Payment intent creation, confirmation, webhook handling, refunds

#### Unit Tests (12 tests)

```python
TestPaymentService:
  1. test_create_payment_intent_success()
  2. test_create_payment_amount_too_low_error()
  3. test_create_payment_amount_too_high_error()

  4. test_confirm_payment_success_adds_credit()
  5. test_confirm_payment_declined_no_credit()
  6. test_confirm_payment_network_error()

  7. test_cancel_payment_within_24h_allowed()
  8. test_cancel_payment_after_24h_denied()
  9. test_cancel_payment_idempotent()

  10. test_webhook_payment_succeeded_idempotent()
  11. test_webhook_invalid_signature_rejected()
  12. test_stripe_retry_backoff_logic()
```

**Critical Scenarios**:
- ✅ Payment → Credit mapping correct (e.g., $10 = 10,000 credits)
- ✅ Failed payments don't add credit
- ✅ Webhooks are idempotent (same event, same result)
- ✅ Only 24h cancellation window allowed
- ✅ Invalid webhook signatures rejected

#### Integration Tests (7 tests)

```python
TestPaymentAPI:
  1. test_charge_success_201()
  2. test_charge_invalid_amount_400()
  3. test_charge_card_declined_402()
  4. test_charge_network_error_500()

  5. test_cancel_payment_success_200()
  6. test_cancel_payment_too_late_409()

  7. test_get_payment_history_paginated()
```

**Error Code Coverage**:
- ✅ `E401_PAYMENT_FAILED`
- ✅ `E402_INSUFFICIENT_FUNDS`
- ✅ `E403_PAYMENT_DECLINED`
- ✅ `E404_PAYMENT_TIMEOUT`
- ✅ `E405_WEBHOOK_INVALID`

---

### Module 4: Video Generation (Video)

**Scope**: Video request submission, status polling, result retrieval, file lifecycle

#### Unit Tests (16 tests)

```python
TestVideoService:
  1. test_generate_video_success_pending()
  2. test_generate_video_invalid_model_error()
  3. test_generate_video_insufficient_credit_error()
  4. test_generate_video_cost_calculation()

  5. test_external_api_call_success()
  6. test_external_api_timeout()
  7. test_external_api_rate_limit()
  8. test_external_api_retry_backoff()

  9. test_credit_restore_on_api_failure()
     - Compensating transaction

  10. test_get_status_pending()
  11. test_get_status_processing()
  12. test_get_status_completed_with_url()
  13. test_get_status_failed_with_error()

  14. test_download_result_success()
  15. test_download_result_expired_410()
  16. test_video_file_cleanup_after_retention()
```

**Critical Scenarios**:
- ✅ Video cost calculated correctly (model + duration + resolution)
- ✅ Credit deducted before API call
- ✅ Credit restored if API fails (compensating transaction)
- ✅ Status transitions correct (pending → processing → completed/failed)
- ✅ Results expire after retention period (default: 7 days)
- ✅ External API failures trigger retry with backoff

#### Integration Tests (8 tests)

```python
TestVideoAPI:
  1. test_generate_video_success_202()
     - Response: 202, job_id returned

  2. test_generate_video_unauthorized_401()
  3. test_generate_video_insufficient_credit_402()
  4. test_generate_video_invalid_model_400()

  5. test_get_status_pending_200()
  6. test_get_status_not_found_404()

  7. test_download_result_success_200()
  8. test_download_result_expired_410()
```

**Error Code Coverage**:
- ✅ `E501_VIDEO_GENERATION_FAILED`
- ✅ `E502_INVALID_MODEL`
- ✅ `E503_INVALID_DURATION`
- ✅ `E504_API_TIMEOUT`
- ✅ `E505_JOB_NOT_FOUND`
- ✅ `E506_RESULT_EXPIRED`

---

### Module 5: Administration (Admin)

**Scope**: User management, credit adjustment, payment oversight, audit logging

#### Unit Tests (10 tests)

```python
TestAdminService:
  1. test_list_users_paginated()
  2. test_get_user_details_success()
  3. test_update_user_success()
  4. test_delete_user_soft_delete()

  5. test_adjust_credit_add()
  6. test_adjust_credit_deduct()
  7. test_adjust_credit_audit_logged()

  8. test_list_payments_filtered()
  9. test_revoke_payment_success()

  10. test_admin_2fa_otp_generation()
```

**Critical Scenarios**:
- ✅ Only admins can access endpoints (permission check)
- ✅ Credit adjustments are audited
- ✅ Admin login requires 2FA (OTP)
- ✅ Soft deletes preserve data

#### Integration Tests (7 tests)

```python
TestAdminAPI:
  1. test_list_users_admin_200()
  2. test_list_users_user_403()
     - Non-admin cannot access

  3. test_get_user_details_200()
  4. test_update_user_200()
  5. test_delete_user_200()

  6. test_adjust_credit_200()
  7. test_admin_2fa_login_required()
```

**Error Code Coverage**:
- ✅ `E601_FORBIDDEN`
- ✅ `E602_RESOURCE_NOT_FOUND`
- ✅ `E603_INVALID_OTP`

---

## Critical Test Scenarios

### Scenario 1: Concurrent Credit Deduction (High Priority)

**Test Name**: `test_concurrent_credit_deduction_no_overdraft`

**Setup**:
- User balance: 10,000 credits
- Concurrent requests: 100
- Cost per request: 100 credits

**Expected**: Only 100 succeed (balance/cost), 0 overdrafts

**Implementation**:
```python
async def test_concurrent_credit_deduction_no_overdraft():
    user_id = uuid4()
    await credit_service.add_credit(user_id, 10_000)

    tasks = [
        credit_service.deduct_credit(user_id, 100, "test")
        for _ in range(100)
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    successes = sum(1 for r in results if isinstance(r, bool) and r)
    balance = await credit_service.get_balance(user_id)

    assert successes == 100
    assert balance == 0  # All consumed
```

### Scenario 2: External API Failure → Credit Restoration (Critical)

**Test Name**: `test_external_api_failure_credit_restore`

**Setup**:
- Initial balance: 5,000
- Video cost: 1,000
- External API returns error

**Expected**:
- Credit deducted initially
- Credit restored when API fails
- Final balance: 5,000

**Implementation**:
```python
async def test_external_api_failure_credit_restore():
    user_id = uuid4()
    await credit_service.add_credit(user_id, 5_000)

    with patch("integrations.google_veo.generate") as mock:
        mock.side_effect = ExternalAPIError("API down")

        with pytest.raises(APIException):
            await video_service.generate_video(
                user_id,
                VideoRequest(prompt="test", model="google-veo-2")
            )

    balance = await credit_service.get_balance(user_id)
    assert balance == 5_000  # Restored
```

### Scenario 3: Token Expiration & Refresh (High Priority)

**Test Name**: `test_token_expiration_and_refresh`

**Setup**:
- Access token TTL: 15 minutes
- Refresh token TTL: 7 days
- Time freeze: control time

**Expected**:
- Access token expires after 15 min
- Refresh token generates new access token
- Old access token rejected after expiration

**Implementation**:
```python
async def test_token_expiration_and_refresh():
    user = await auth_service.signup("user@example.com", "SecurePass123!")
    access_token = user.tokens.access_token
    refresh_token = user.tokens.refresh_token

    with freeze_time("2025-12-07 12:00:00"):
        # Token valid
        payload = auth_service.verify_token(access_token)
        assert payload["user_id"]

    with freeze_time("2025-12-07 12:20:00"):
        # Token expired (15 min passed)
        with pytest.raises(TokenExpiredError):
            auth_service.verify_token(access_token)

        # Refresh generates new token
        new_tokens = await auth_service.refresh_token(refresh_token)
        assert new_tokens.access_token
```

### Scenario 4: Refund Policy Enforcement (Medium Priority)

**Test Name**: `test_refund_policy_30_day_window`

**Setup**:
- Payment: $100 on day 1
- Used credits: 50% of payment
- Request refund on day 31

**Expected**: Refund denied (outside 30-day window)

**Implementation**:
```python
async def test_refund_policy_30_day_window():
    user_id = uuid4()

    with freeze_time("2025-12-07"):
        payment = await payment_service.charge(user_id, 10_000)  # $100
        await credit_service.deduct_credit(user_id, 5_000, "video")  # 50% used

    with freeze_time("2026-01-07"):  # Day 31
        with pytest.raises(RefundIneligibleError):
            await payment_service.request_refund(user_id, payment.id)
```

### Scenario 5: Admin Permission Check (High Priority)

**Test Name**: `test_admin_permission_enforcement`

**Setup**:
- User account (role: user)
- Admin account (role: admin)
- Both access admin endpoint

**Expected**: User denied, Admin allowed

**Implementation**:
```python
async def test_admin_permission_enforcement():
    user = await auth_service.signup("user@example.com", "Pass123!")
    admin = await auth_service.signup("admin@example.com", "Pass123!")
    await db.update_user_role(admin.id, "admin")

    # User denied
    response = client.get(
        "/v1/admin/users",
        headers={"Authorization": f"Bearer {user.tokens.access_token}"}
    )
    assert response.status_code == 403

    # Admin allowed
    response = client.get(
        "/v1/admin/users",
        headers={"Authorization": f"Bearer {admin.tokens.access_token}"}
    )
    assert response.status_code == 200
```

---

## Mock & Fixture Strategy

### External API Mocking

```python
# conftest.py

@pytest.fixture
def mock_google_veo(mocker):
    """Mock Google Veo API"""
    return mocker.patch("integrations.google_veo.generate")

@pytest.fixture
def mock_stripe(mocker):
    """Mock Stripe API"""
    return mocker.patch("stripe.PaymentIntent.create")

@pytest.fixture
def mock_email(mocker):
    """Mock email service"""
    return mocker.patch("services.email.send")
```

### Database Fixture

```python
@pytest.fixture
async def db():
    """Isolated database for each test"""
    # Create test database
    test_db = TestDatabase()
    async with test_db.engine.connect() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield test_db

    # Cleanup
    async with test_db.engine.connect() as conn:
        await conn.run_sync(Base.metadata.drop_all)
```

### Redis Fixture

```python
@pytest.fixture
async def redis_mock(mocker):
    """Mock Redis for cache/session tests"""
    redis = mocker.AsyncMock()
    redis.get = AsyncMock()
    redis.set = AsyncMock()
    redis.delete = AsyncMock()
    return redis
```

---

## Test Data Management

### User Factory

```python
from factory import Factory

class UserFactory(Factory):
    class Meta:
        model = User

    id = factory.LazyFunction(uuid4)
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    username = factory.Sequence(lambda n: f"user{n}")
    password_hash = factory.LazyFunction(lambda: hash_password("SecurePass123!"))
    role = "user"
    status = "active"
```

### Credit Factory

```python
class CreditFactory(Factory):
    class Meta:
        model = Credit

    user_id = factory.SubFactory(UserFactory)
    available_balance = 10_000
    reserved_balance = 0
    total_balance = 10_000
```

### Video Job Factory

```python
class VideoJobFactory(Factory):
    class Meta:
        model = VideoJob

    user_id = factory.SubFactory(UserFactory)
    external_job_id = factory.Faker("uuid4")
    prompt = factory.Faker("sentence")
    model = "google-veo-2"
    status = "pending"
    created_at = factory.LazyFunction(datetime.utcnow)
```

---

## Coverage Goals

### Target Breakdown

| Module | Unit Coverage | Integration Coverage | E2E Coverage | Total Target |
|--------|---------------|----------------------|--------------|--------------|
| Auth | 90% | 85% | 80% | 85% |
| Credit | 95% | 90% | 85% | 90% |
| Payment | 88% | 82% | 78% | 83% |
| Video | 92% | 88% | 85% | 88% |
| Admin | 85% | 80% | 75% | 80% |
| **TOTAL** | **90%** | **85%** | **81%** | **85%** |

### Enforcement

```bash
# pytest.ini
[pytest]
# Coverage < 80% fails build
addopts = --cov=app --cov-report=html --cov-fail-under=80
```

---

## CI/CD Integration

### GitHub Actions Workflow

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: 3.11

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-test.txt

      - name: Run unit tests
        run: pytest tests/unit -v --cov=app

      - name: Run integration tests
        run: pytest tests/integration -v --cov=app

      - name: Run E2E tests
        run: pytest tests/e2e -v --cov=app

      - name: Generate coverage report
        run: coverage report --fail-under=80

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## Test Execution Guide

### Run All Tests
```bash
pytest tests/ -v --cov=app --cov-report=html
```

### Run by Suite
```bash
# Unit tests only
pytest tests/unit -v

# Integration tests only
pytest tests/integration -v

# E2E tests only
pytest tests/e2e -v

# Specific module
pytest tests/unit/test_auth_service.py -v
```

### Run with Markers
```bash
# Only critical tests
pytest -m critical -v

# Exclude slow tests
pytest -m "not slow" -v
```

### Coverage Report
```bash
pytest --cov=app --cov-report=html --cov-report=term-missing
# Open htmlcov/index.html in browser
```

---

## Success Criteria

✅ **Phase Completion** requires:
1. 80% overall code coverage
2. All 95+ tests passing
3. All error codes tested
4. All 5 modules tested
5. Concurrent operations verified
6. External API failures handled
7. Test execution < 30 seconds (unit), < 60 seconds (integration)

---

**Document**: VEO Server - Test Coverage Strategy v1.0
**Status**: FINAL
**Effective Date**: 2025-12-07
**Testing Start**: 2025-12-07
**Target Completion**: 2025-12-14
