# VEO Server - Detailed Test Specifications

**Document Version**: 1.0
**Created**: 2025-12-07
**Author**: test-coverage (Claude Haiku 4.5)
**Status**: Complete Test Specification

---

## Overview

This document provides detailed specifications for all 95+ test cases organized by module.

---

## Part 1: Unit Tests (60 Tests)

### Module 1: Authentication Service (15 Tests)

#### Password Hashing Tests (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AU-001 | Hash password produces different hash each time | password="SecurePass123!" | hash1 ≠ hash2, both verify | Bcrypt salt |
| AU-002 | Verify correct password | password="SecurePass123!", hash=valid_bcrypt_hash | True | |
| AU-003 | Verify incorrect password | password="WrongPass", hash=valid_bcrypt_hash | False | |
| AU-004 | Verify empty password | password="", hash=valid_bcrypt_hash | False | |

#### Token Generation Tests (5)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AU-005 | Access token has required claims | user_id="uuid", role="user" | payload.user_id, exp, iat, iss present | HS256 |
| AU-006 | Access token expires in 15 minutes | user_id="uuid" | exp = now + 15min | Within 1 second tolerance |
| AU-007 | Refresh token expires in 7 days | user_id="uuid" | exp = now + 7days | Within 1 second tolerance |
| AU-008 | Token issuer is "veo-server" | user_id="uuid" | payload.iss = "veo-server" | |
| AU-009 | Token algorithm is HS256 | user_id="uuid" | header.alg = "HS256" | JWT header |

#### Token Verification Tests (5)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AU-010 | Verify valid token | token=valid_jwt | payload with claims | |
| AU-011 | Verify expired token | token=expired_jwt | TokenExpiredError raised | |
| AU-012 | Verify tampered token | token=modified_signature | TokenInvalidError raised | |
| AU-013 | Verify token missing user_id claim | token=no_user_id_claim | TokenInvalidError raised | |
| AU-014 | Verify malformed token | token="invalid.format" | TokenInvalidError raised | |

#### Password Policy Validation Tests (1)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AU-015 | Validate password policy | password="Weak1" | PasswordPolicyError raised | Min 8 chars, special char required |

---

### Module 2: Credit Service (18 Tests)

#### Balance Operations (3)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-001 | Get balance for user with credit | user_id=uuid | balance=10000 | |
| CR-002 | Get balance for new user | user_id=new_uuid | balance=0 | Initial balance |
| CR-003 | Get balance after deduction | user_id=uuid, previous_balance=10000, deducted=5000 | balance=5000 | |

#### Credit Deduction (6)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-004 | Deduct with sufficient balance | user_id=uuid, balance=10000, amount=5000 | True, balance=5000 | |
| CR-005 | Deduct insufficient balance | user_id=uuid, balance=100, amount=5000 | InsufficientCreditsError | |
| CR-006 | Deduct exact remaining balance | user_id=uuid, balance=5000, amount=5000 | True, balance=0 | Edge case |
| CR-007 | Deduct zero amount | user_id=uuid, amount=0 | InvalidAmountError | |
| CR-008 | Deduct negative amount | user_id=uuid, amount=-100 | InvalidAmountError | |
| CR-009 | Concurrent deductions don't overdraft | user_id=uuid, balance=10000, 100 concurrent requests, amount=100 each | 100 succeed, 0 fail, balance=0 | Pessimistic locking |

#### Credit Addition (2)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-010 | Add credit to user | user_id=uuid, amount=5000 | balance increases by 5000 | |
| CR-011 | Add large credit amount | user_id=uuid, amount=1000000 | balance=1000000 | |

#### Credit Restoration (2)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-012 | Restore credit on failure | user_id=uuid, deducted=1000, failed_reason="api_error" | balance restored | Compensating transaction |
| CR-013 | Restore credit is idempotent | user_id=uuid, restore_id=same_id twice | balance restored once, no double credit | |

#### Transaction History (2)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-014 | Get transactions paginated | user_id=uuid, page=1, per_page=10 | 10 transactions returned | |
| CR-015 | Get transactions by type filter | user_id=uuid, type="video_generation" | Only video generation transactions | |

#### Refund Policy (3)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| CR-016 | Refund eligible within 30 days | user_id=uuid, payment_date=today | refund_amount = amount * 0.93 | 7% fee |
| CR-017 | Refund ineligible after 30 days | user_id=uuid, payment_date=31_days_ago | RefundIneligibleError | |
| CR-018 | Refund already processed | user_id=uuid, refund_id=already_refunded | RefundAlreadyProcessedError | Idempotency |

---

### Module 3: Payment Service (12 Tests)

#### Payment Intent Creation (3)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| PA-001 | Create payment intent success | user_id=uuid, amount=10000 | intent_id, client_secret returned | Stripe mock |
| PA-002 | Create payment amount too low | user_id=uuid, amount=50 | ValidationError | Min: $1 (100 cents) |
| PA-003 | Create payment amount too high | user_id=uuid, amount=99999999 | ValidationError | Max: $10000 |

#### Payment Confirmation (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| PA-004 | Confirm payment success adds credit | user_id=uuid, amount=10000 | payment.status="succeeded", credit added | |
| PA-005 | Confirm payment declined | user_id=uuid, card="declined" | PaymentDeclinedError, no credit added | |
| PA-006 | Confirm payment network error | user_id=uuid, network_error=true | PaymentNetworkError | Retry logic |
| PA-007 | Confirm payment idempotent | user_id=uuid, payment_id=same twice | Credit added once | |

#### Payment Cancellation (2)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| PA-008 | Cancel payment within 24h allowed | user_id=uuid, payment_age=12h | status="cancelled" | |
| PA-009 | Cancel payment after 24h denied | user_id=uuid, payment_age=25h | PaymentCancellationDeniedError | |

#### Webhook Handling (3)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| PA-010 | Webhook payment_intent.succeeded idempotent | webhook_event={"type": "payment_intent.succeeded"} | Credit added once, no duplicates | |
| PA-011 | Webhook invalid signature rejected | webhook_signature=invalid | WebhookVerificationError | |
| PA-012 | Stripe API retry with backoff | api_error=transient, retry_count=3 | Success on attempt 3 | Exponential backoff |

---

### Module 4: Video Service (16 Tests)

#### Video Generation Request (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| VI-001 | Generate video success | user_id=uuid, prompt="test", model="google-veo-2" | job_id returned, status="pending" | Credit deducted |
| VI-002 | Generate invalid model | user_id=uuid, model="invalid" | InvalidModelError | |
| VI-003 | Generate insufficient credit | user_id=uuid, balance=100, cost=5000 | InsufficientCreditsError | |
| VI-004 | Cost calculation correct | user_id=uuid, model="google-veo-2", duration=10, resolution="1080p" | cost = correct formula | |

#### External API Integration (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| VI-005 | External API call succeeds | mock_api=success | generation_id returned | |
| VI-006 | External API timeout | mock_api=timeout, retry_count=3 | ExternalAPIError after 3 retries | Exponential backoff |
| VI-007 | External API rate limit | mock_api=rate_limit | Retry after backoff | 429 status |
| VI-008 | Credit restore on API failure | user_id=uuid, balance_before=5000, api_error=true | balance restored to 5000 | Compensating transaction |

#### Video Status Polling (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| VI-009 | Get status pending | job_id=uuid, status="pending" | status="pending" returned | |
| VI-010 | Get status processing | job_id=uuid, status="processing", progress=50 | status="processing", progress=50 | |
| VI-011 | Get status completed | job_id=uuid, status="completed" | status="completed", video_url returned | |
| VI-012 | Get status failed | job_id=uuid, status="failed" | status="failed", error_message returned | |

#### Result Download & Lifecycle (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| VI-013 | Download result success | job_id=uuid, status="completed" | file downloaded successfully | |
| VI-014 | Download result not found | job_id=invalid_uuid | NotFoundError (404) | |
| VI-015 | Download result expired | job_id=uuid, created_at=8_days_ago | ExpiredError (410) | 7-day retention |
| VI-016 | Video file cleanup after retention | job_id=uuid, created_at=8_days_ago | File deleted, status="archived" | Scheduled task |

---

### Module 5: Admin Service (10 Tests)

#### User Management (4)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AD-001 | List users paginated | admin_user=true, page=1 | 10 users returned | Permission required |
| AD-002 | Get user details | admin_user=true, user_id=uuid | User details returned | |
| AD-003 | Update user | admin_user=true, user_id=uuid, name="new name" | User updated, audit logged | |
| AD-004 | Delete user (soft delete) | admin_user=true, user_id=uuid | User.deleted_at set, data preserved | |

#### Credit Adjustment (3)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AD-005 | Adjust credit add | admin_user=true, user_id=uuid, amount=1000 | Credit added, transaction recorded | Audit log |
| AD-006 | Adjust credit deduct | admin_user=true, user_id=uuid, amount=500 | Credit deducted, transaction recorded | Audit log |
| AD-007 | Adjust credit audit logged | admin_user=true, action="adjust" | Audit log entry created with admin_id, reason | |

#### Payment Management (2)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AD-008 | List payments filtered | admin_user=true, status="failed" | Only failed payments returned | |
| AD-009 | Revoke payment | admin_user=true, payment_id=uuid | Payment.status="revoked", reason logged | |

#### Admin Authentication (1)

| Test ID | Test Name | Input | Expected | Notes |
|---------|-----------|-------|----------|-------|
| AD-010 | Admin login requires 2FA | email=admin@example.com, password=correct | OTP sent, login incomplete until verified | |

---

## Part 2: Integration Tests (30 Tests)

### Module 1: Auth API (10 Tests)

| Test ID | Test Name | Method | Endpoint | Status | Assertions |
|---------|-----------|--------|----------|--------|------------|
| I-AU-001 | Signup valid | POST | /v1/auth/signup | 201 | user_id, access_token, refresh_token |
| I-AU-002 | Signup duplicate email | POST | /v1/auth/signup | 409 | error_code="E003_USER_EXISTS" |
| I-AU-003 | Signup invalid email | POST | /v1/auth/signup | 400 | error_code="E001_INVALID_EMAIL" |
| I-AU-004 | Signup weak password | POST | /v1/auth/signup | 400 | error_code="E002_WEAK_PASSWORD" |
| I-AU-005 | Login success | POST | /v1/auth/login | 200 | access_token, refresh_token |
| I-AU-006 | Login invalid password | POST | /v1/auth/login | 401 | error_code="E101_INVALID_CREDENTIALS" |
| I-AU-007 | Login user not found | POST | /v1/auth/login | 401 | error_code="E101_INVALID_CREDENTIALS" |
| I-AU-008 | Logout success | POST | /v1/auth/logout | 200 | Token blacklisted |
| I-AU-009 | Refresh token valid | POST | /v1/auth/refresh | 200 | New access_token issued |
| I-AU-010 | Refresh token expired | POST | /v1/auth/refresh | 401 | error_code="E102_TOKEN_EXPIRED" |

### Module 2: Credit API (8 Tests)

| Test ID | Test Name | Method | Endpoint | Status | Assertions |
|---------|-----------|--------|----------|--------|------------|
| I-CR-001 | Get balance unauthorized | GET | /v1/credits/balance | 401 | Missing token |
| I-CR-002 | Get balance success | GET | /v1/credits/balance | 200 | balance field present |
| I-CR-003 | Get balance zero initial | GET | /v1/credits/balance | 200 | balance=0 for new user |
| I-CR-004 | Get transactions paginated | GET | /v1/credits/transactions | 200 | Pagination metadata |
| I-CR-005 | Get transactions filter | GET | /v1/credits/transactions?type=payment | 200 | Only payment type |
| I-CR-006 | Request refund success | POST | /v1/credits/refund | 200 | refund_amount calculated |
| I-CR-007 | Request refund ineligible | POST | /v1/credits/refund | 409 | error_code="E301_REFUND_INELIGIBLE" |
| I-CR-008 | Refund fee applied | POST | /v1/credits/refund | 200 | refund_amount = payment * 0.93 |

### Module 3: Payment API (7 Tests)

| Test ID | Test Name | Method | Endpoint | Status | Assertions |
|---------|-----------|--------|----------|--------|------------|
| I-PA-001 | Charge success | POST | /v1/payments/charge | 201 | payment_id, client_secret |
| I-PA-002 | Charge invalid amount | POST | /v1/payments/charge | 400 | error_code="E401_INVALID_AMOUNT" |
| I-PA-003 | Charge card declined | POST | /v1/payments/charge | 402 | error_code="E403_PAYMENT_DECLINED" |
| I-PA-004 | Charge network error | POST | /v1/payments/charge | 500 | error_code="E404_PAYMENT_TIMEOUT" |
| I-PA-005 | Cancel payment success | POST | /v1/payments/{id}/cancel | 200 | status="cancelled" |
| I-PA-006 | Cancel payment too late | POST | /v1/payments/{id}/cancel | 409 | error_code="E402_CANCELLATION_DENIED" |
| I-PA-007 | Get payment history | GET | /v1/payments | 200 | Paginated payment list |

### Module 4: Video API (8 Tests)

| Test ID | Test Name | Method | Endpoint | Status | Assertions |
|---------|-----------|--------|----------|--------|------------|
| I-VI-001 | Generate video success | POST | /v1/videos/generate | 202 | job_id, status="pending" |
| I-VI-002 | Generate unauthorized | POST | /v1/videos/generate | 401 | Missing token |
| I-VI-003 | Generate insufficient credit | POST | /v1/videos/generate | 402 | error_code="E201_INSUFFICIENT_CREDITS" |
| I-VI-004 | Generate invalid model | POST | /v1/videos/generate | 400 | error_code="E502_INVALID_MODEL" |
| I-VI-005 | Get status pending | GET | /v1/videos/{id} | 200 | status="pending" |
| I-VI-006 | Get status not found | GET | /v1/videos/invalid | 404 | error_code="E505_JOB_NOT_FOUND" |
| I-VI-007 | Download result success | GET | /v1/videos/{id}/result | 200 | video_url returned |
| I-VI-008 | Download result expired | GET | /v1/videos/{id}/result | 410 | error_code="E506_RESULT_EXPIRED" |

### Module 5: Admin API (7 Tests)

| Test ID | Test Name | Method | Endpoint | Status | Assertions |
|---------|-----------|--------|----------|--------|------------|
| I-AD-001 | List users admin | GET | /v1/admin/users | 200 | User list returned |
| I-AD-002 | List users non-admin | GET | /v1/admin/users | 403 | error_code="E601_FORBIDDEN" |
| I-AD-003 | Get user details | GET | /v1/admin/users/{id} | 200 | User details |
| I-AD-004 | Update user | PUT | /v1/admin/users/{id} | 200 | User updated |
| I-AD-005 | Delete user | DELETE | /v1/admin/users/{id} | 200 | deleted_at set |
| I-AD-006 | Adjust credit | POST | /v1/admin/credits/adjust | 200 | Balance changed, audit logged |
| I-AD-007 | Admin 2FA login required | POST | /v1/admin/login | 202 | OTP required |

### Concurrent Operations (5 Tests)

| Test ID | Test Name | Scenario | Expected | Notes |
|---------|-----------|----------|----------|-------|
| I-CC-001 | Concurrent signups same email | 2 parallel signups | Only 1 succeeds | |
| I-CC-002 | Concurrent credit deductions | 100 parallel -100 credits | Balance decreases atomically | No overdraft |
| I-CC-003 | Concurrent video requests | 10 parallel requests | 10 job_ids returned | Credit deducted correctly |
| I-CC-004 | Concurrent payment confirms | 2 parallel confirms | Payment processed once | Idempotency |
| I-CC-005 | Concurrent admin adjustments | 2 parallel +1000 credits | Audit log both, balance +2000 | |

---

## Part 3: E2E Tests (5 Tests)

### Workflow 1: Signup → Video Generation (E2E-001)

**Scenario**: New user signs up, checks balance, generates video

**Steps**:
1. POST /v1/auth/signup → 201, access_token
2. GET /v1/credits/balance → 200, balance=0
3. POST /v1/videos/generate → 402 (insufficient credit)

**Expected Outcome**:
- ✅ User created
- ✅ Initial balance is 0
- ✅ Cannot generate video without credits

### Workflow 2: Signup → Payment → Video (E2E-002)

**Scenario**: User signs up, charges payment, credits added, generates video

**Steps**:
1. POST /v1/auth/signup → 201
2. GET /v1/credits/balance → balance=0
3. POST /v1/payments/charge (amount=$100) → 201
4. GET /v1/credits/balance → balance=100000 (10000 credits per dollar)
5. POST /v1/videos/generate → 202, job_id
6. GET /v1/videos/{id} → status="pending"

**Expected Outcome**:
- ✅ Payment processed
- ✅ Credits automatically added
- ✅ Video generation succeeds
- ✅ Job tracking works

### Workflow 3: Video Polling Workflow (E2E-003)

**Scenario**: Video generation with status polling

**Steps**:
1. Generate video → 202, job_id, status="pending"
2. Poll status → "pending"
3. Simulate external API completion
4. Poll status → "completed", video_url
5. Download result → 200, file

**Expected Outcome**:
- ✅ Polling returns correct status transitions
- ✅ Completion detected
- ✅ Result downloadable

### Workflow 4: Refund Workflow (E2E-004)

**Scenario**: User requests refund within eligibility window

**Steps**:
1. Charge $100 → balance=100000
2. Generate video (cost=5000) → balance=95000
3. Request refund within 30 days
4. Refund processed with 7% fee → (100*100 - 5000) * 0.93 = 8865

**Expected Outcome**:
- ✅ Refund processed
- ✅ Fee applied correctly
- ✅ Balance updated

### Workflow 5: Admin Operations (E2E-005)

**Scenario**: Admin logs in, manages users and credits

**Steps**:
1. Admin login (2FA) → OTP required
2. Admin verify OTP → access_token
3. GET /v1/admin/users → 200, user list
4. POST /v1/admin/credits/adjust → 200, credit adjusted
5. GET /v1/admin/audit-logs → 200, audit entry created

**Expected Outcome**:
- ✅ 2FA required
- ✅ Admin operations work
- ✅ Audit logging complete

---

## Error Code Coverage

All 70+ error codes must be tested:

### Authentication Errors
- ✅ E001_INVALID_EMAIL
- ✅ E002_WEAK_PASSWORD
- ✅ E003_USER_EXISTS
- ✅ E101_INVALID_CREDENTIALS
- ✅ E102_TOKEN_EXPIRED
- ✅ E103_TOKEN_INVALID
- ✅ E104_TOKEN_REVOKED

### Credit Errors
- ✅ E201_INSUFFICIENT_CREDITS
- ✅ E202_CREDIT_RESTORE_FAILED
- ✅ E301_REFUND_INELIGIBLE
- ✅ E302_REFUND_ALREADY_PROCESSED

### Payment Errors
- ✅ E401_PAYMENT_FAILED
- ✅ E402_INSUFFICIENT_FUNDS
- ✅ E403_PAYMENT_DECLINED
- ✅ E404_PAYMENT_TIMEOUT
- ✅ E405_WEBHOOK_INVALID

### Video Errors
- ✅ E501_VIDEO_GENERATION_FAILED
- ✅ E502_INVALID_MODEL
- ✅ E503_INVALID_DURATION
- ✅ E504_API_TIMEOUT
- ✅ E505_JOB_NOT_FOUND
- ✅ E506_RESULT_EXPIRED

### Admin Errors
- ✅ E601_FORBIDDEN
- ✅ E602_RESOURCE_NOT_FOUND
- ✅ E603_INVALID_OTP

---

## Coverage Summary

**Total Test Cases**: 95+

| Category | Count | Coverage % |
|----------|-------|-----------|
| Unit Tests | 60 | 60% |
| Integration Tests | 30 | 30% |
| E2E Tests | 5 | 10% |
| **TOTAL** | **95** | **100%** |

**Coverage Target**: 80%+
**Execution Time Target**: < 2 minutes
**Critical Tests**: 20+
**Concurrent Tests**: 5

---

**Document**: VEO Server - Detailed Test Specifications v1.0
**Status**: FINAL
**Effective Date**: 2025-12-07
