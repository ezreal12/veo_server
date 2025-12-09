# VEO Server - Test Implementation Checklist

**Created**: 2025-12-07
**Role**: test-coverage (Test Coverage Specialist)
**Status**: ✅ INFRASTRUCTURE COMPLETE - Ready for Test Implementation

---

## Phase 1: Infrastructure Setup ✅ COMPLETE

### Configuration Files
- [x] `pytest.ini` - Pytest configuration
- [x] `.coveragerc` - Coverage reporting configuration
- [x] `requirements-test.txt` - Test dependencies

### Test Directory Structure
- [x] `tests/` - Main test directory
- [x] `tests/__init__.py` - Test package initialization
- [x] `tests/conftest.py` - 450+ lines of fixtures, mocks, factories
- [x] `tests/unit/` - Unit test directory
- [x] `tests/unit/__init__.py` - Unit test package
- [x] `tests/integration/` - Integration test directory
- [x] `tests/integration/__init__.py` - Integration test package
- [x] `tests/e2e/` - E2E test directory
- [x] `tests/e2e/__init__.py` - E2E test package

### Test Fixtures & Infrastructure
- [x] Database isolation fixture
- [x] FastAPI TestClient fixture
- [x] AsyncIO fixtures
- [x] Mock fixtures (Google Veo, Stripe, Email)
- [x] Test data factories (User, Credit, Video, Payment)
- [x] Authentication helpers (JWT, token generation)
- [x] Time freezing support (freezegun)
- [x] Redis mock fixture

### Documentation
- [x] `docs/TESTING.md` - 500+ line testing guide
- [x] `docs/reports/implementation_phase/test_coverage_strategy.md`
- [x] `docs/reports/implementation_phase/detailed_test_specifications.md`
- [x] `docs/reports/implementation_phase/test_implementation_summary.md`
- [x] `TEST_COVERAGE_DELIVERY.md` - Delivery report

---

## Phase 2: Unit Tests (60 Tests) - PENDING

### Authentication Service (15 Tests)
- [ ] **AU-001**: Hash password produces different hash each time
- [ ] **AU-002**: Verify correct password
- [ ] **AU-003**: Verify incorrect password
- [ ] **AU-004**: Verify empty password
- [ ] **AU-005**: Access token has required claims
- [ ] **AU-006**: Access token expires in 15 minutes
- [ ] **AU-007**: Refresh token expires in 7 days
- [ ] **AU-008**: Token issuer is "veo-server"
- [ ] **AU-009**: Token algorithm is HS256
- [ ] **AU-010**: Verify valid token
- [ ] **AU-011**: Verify expired token
- [ ] **AU-012**: Verify tampered token
- [ ] **AU-013**: Verify token missing user_id claim
- [ ] **AU-014**: Verify malformed token
- [ ] **AU-015**: Validate password policy

**File**: `tests/unit/test_auth_service.py` (placeholder created)

### Credit Service (18 Tests)
- [ ] **CR-001**: Get balance for user with credit
- [ ] **CR-002**: Get balance for new user
- [ ] **CR-003**: Get balance after deduction
- [ ] **CR-004**: Deduct with sufficient balance
- [ ] **CR-005**: Deduct insufficient balance
- [ ] **CR-006**: Deduct exact remaining balance
- [ ] **CR-007**: Deduct zero amount
- [ ] **CR-008**: Deduct negative amount
- [ ] **CR-009**: Concurrent deductions don't overdraft
- [ ] **CR-010**: Add credit to user
- [ ] **CR-011**: Add large credit amount
- [ ] **CR-012**: Restore credit on failure
- [ ] **CR-013**: Restore credit is idempotent
- [ ] **CR-014**: Get transactions paginated
- [ ] **CR-015**: Get transactions by type filter
- [ ] **CR-016**: Refund eligible within 30 days
- [ ] **CR-017**: Refund ineligible after 30 days
- [ ] **CR-018**: Refund already processed

**File**: `tests/unit/test_credit_service.py` (to be created)

### Payment Service (12 Tests)
- [ ] **PA-001**: Create payment intent success
- [ ] **PA-002**: Create payment amount too low
- [ ] **PA-003**: Create payment amount too high
- [ ] **PA-004**: Confirm payment success adds credit
- [ ] **PA-005**: Confirm payment declined
- [ ] **PA-006**: Confirm payment network error
- [ ] **PA-007**: Confirm payment idempotent
- [ ] **PA-008**: Cancel payment within 24h allowed
- [ ] **PA-009**: Cancel payment after 24h denied
- [ ] **PA-010**: Webhook payment_intent.succeeded idempotent
- [ ] **PA-011**: Webhook invalid signature rejected
- [ ] **PA-012**: Stripe API retry with backoff

**File**: `tests/unit/test_payment_service.py` (to be created)

### Video Service (16 Tests)
- [ ] **VI-001**: Generate video success
- [ ] **VI-002**: Generate invalid model
- [ ] **VI-003**: Generate insufficient credit
- [ ] **VI-004**: Cost calculation correct
- [ ] **VI-005**: External API call succeeds
- [ ] **VI-006**: External API timeout
- [ ] **VI-007**: External API rate limit
- [ ] **VI-008**: Credit restore on API failure
- [ ] **VI-009**: Get status pending
- [ ] **VI-010**: Get status processing
- [ ] **VI-011**: Get status completed
- [ ] **VI-012**: Get status failed
- [ ] **VI-013**: Download result success
- [ ] **VI-014**: Download result not found
- [ ] **VI-015**: Download result expired
- [ ] **VI-016**: Video file cleanup after retention

**File**: `tests/unit/test_video_service.py` (to be created)

### Admin Service (10 Tests)
- [ ] **AD-001**: List users paginated
- [ ] **AD-002**: Get user details
- [ ] **AD-003**: Update user
- [ ] **AD-004**: Delete user (soft delete)
- [ ] **AD-005**: Adjust credit add
- [ ] **AD-006**: Adjust credit deduct
- [ ] **AD-007**: Adjust credit audit logged
- [ ] **AD-008**: List payments filtered
- [ ] **AD-009**: Revoke payment
- [ ] **AD-010**: Admin login requires 2FA

**File**: `tests/unit/test_admin_service.py` (to be created)

---

## Phase 3: Integration Tests (30 Tests) - PENDING

### Auth API (10 Tests)
- [ ] **I-AU-001**: Signup valid (201)
- [ ] **I-AU-002**: Signup duplicate email (409)
- [ ] **I-AU-003**: Signup invalid email (400)
- [ ] **I-AU-004**: Signup weak password (400)
- [ ] **I-AU-005**: Login success (200)
- [ ] **I-AU-006**: Login invalid password (401)
- [ ] **I-AU-007**: Login user not found (401)
- [ ] **I-AU-008**: Logout success (200)
- [ ] **I-AU-009**: Refresh token valid (200)
- [ ] **I-AU-010**: Refresh token expired (401)

**File**: `tests/integration/test_auth_api.py` (to be created)

### Credit API (8 Tests)
- [ ] **I-CR-001**: Get balance unauthorized (401)
- [ ] **I-CR-002**: Get balance success (200)
- [ ] **I-CR-003**: Get balance zero initial (200)
- [ ] **I-CR-004**: Get transactions paginated (200)
- [ ] **I-CR-005**: Get transactions filter (200)
- [ ] **I-CR-006**: Request refund success (200)
- [ ] **I-CR-007**: Request refund ineligible (409)
- [ ] **I-CR-008**: Refund fee applied (200)

**File**: `tests/integration/test_credit_api.py` (to be created)

### Payment API (7 Tests)
- [ ] **I-PA-001**: Charge success (201)
- [ ] **I-PA-002**: Charge invalid amount (400)
- [ ] **I-PA-003**: Charge card declined (402)
- [ ] **I-PA-004**: Charge network error (500)
- [ ] **I-PA-005**: Cancel payment success (200)
- [ ] **I-PA-006**: Cancel payment too late (409)
- [ ] **I-PA-007**: Get payment history (200)

**File**: `tests/integration/test_payment_api.py` (to be created)

### Video API (8 Tests)
- [ ] **I-VI-001**: Generate video success (202)
- [ ] **I-VI-002**: Generate unauthorized (401)
- [ ] **I-VI-003**: Generate insufficient credit (402)
- [ ] **I-VI-004**: Generate invalid model (400)
- [ ] **I-VI-005**: Get status pending (200)
- [ ] **I-VI-006**: Get status not found (404)
- [ ] **I-VI-007**: Download result success (200)
- [ ] **I-VI-008**: Download result expired (410)

**File**: `tests/integration/test_video_api.py` (to be created)

### Admin API (7 Tests)
- [ ] **I-AD-001**: List users admin (200)
- [ ] **I-AD-002**: List users non-admin (403)
- [ ] **I-AD-003**: Get user details (200)
- [ ] **I-AD-004**: Update user (200)
- [ ] **I-AD-005**: Delete user (200)
- [ ] **I-AD-006**: Adjust credit (200)
- [ ] **I-AD-007**: Admin 2FA login required (202)

**File**: `tests/integration/test_admin_api.py` (to be created)

### Concurrent Operations (5 Tests)
- [ ] **I-CC-001**: Concurrent signups same email
- [ ] **I-CC-002**: Concurrent credit deductions
- [ ] **I-CC-003**: Concurrent video requests
- [ ] **I-CC-004**: Concurrent payment confirms
- [ ] **I-CC-005**: Concurrent admin adjustments

**File**: `tests/integration/test_concurrent_operations.py` (to be created)

---

## Phase 4: E2E Tests (5 Tests) - PENDING

### Workflow Tests
- [ ] **E2E-001**: Signup → Video generation
- [ ] **E2E-002**: Signup → Payment → Video
- [ ] **E2E-003**: Video polling workflow
- [ ] **E2E-004**: Refund workflow
- [ ] **E2E-005**: Admin operations

**Files**:
- `tests/e2e/test_signup_to_video.py` (to be created)
- `tests/e2e/test_payment_flow.py` (to be created)
- `tests/e2e/test_admin_workflow.py` (to be created)

---

## Phase 5: Coverage Verification - PENDING

### Coverage Goals
- [ ] Overall coverage ≥ 80%
- [ ] Auth coverage ≥ 85%
- [ ] Credit coverage ≥ 90%
- [ ] Payment coverage ≥ 83%
- [ ] Video coverage ≥ 88%
- [ ] Admin coverage ≥ 80%

### Execution
- [ ] Run: `pytest tests/ -v`
- [ ] Report: `pytest --cov=app --cov-report=html`
- [ ] Enforce: `pytest --cov=app --cov-fail-under=80`

---

## Error Code Coverage - PENDING

### All 70+ Error Codes Must Be Tested

#### Authentication (7)
- [ ] E001_INVALID_EMAIL
- [ ] E002_WEAK_PASSWORD
- [ ] E003_USER_EXISTS
- [ ] E101_INVALID_CREDENTIALS
- [ ] E102_TOKEN_EXPIRED
- [ ] E103_TOKEN_INVALID
- [ ] E104_TOKEN_REVOKED

#### Credit (4)
- [ ] E201_INSUFFICIENT_CREDITS
- [ ] E202_CREDIT_RESTORE_FAILED
- [ ] E301_REFUND_INELIGIBLE
- [ ] E302_REFUND_ALREADY_PROCESSED

#### Payment (5)
- [ ] E401_PAYMENT_FAILED
- [ ] E402_INSUFFICIENT_FUNDS
- [ ] E403_PAYMENT_DECLINED
- [ ] E404_PAYMENT_TIMEOUT
- [ ] E405_WEBHOOK_INVALID

#### Video (6)
- [ ] E501_VIDEO_GENERATION_FAILED
- [ ] E502_INVALID_MODEL
- [ ] E503_INVALID_DURATION
- [ ] E504_API_TIMEOUT
- [ ] E505_JOB_NOT_FOUND
- [ ] E506_RESULT_EXPIRED

#### Admin (3)
- [ ] E601_FORBIDDEN
- [ ] E602_RESOURCE_NOT_FOUND
- [ ] E603_INVALID_OTP

---

## Critical Test Scenarios - PENDING

- [ ] **Concurrent Credit Deduction**: 100 concurrent -100 requests from balance of 10,000 → only 100 succeed, no overdraft
- [ ] **External API Failure Recovery**: Video generation fails → credits automatically restored
- [ ] **Token Expiration**: Access token expires in 15min, refresh token works for 7 days
- [ ] **Admin Permission Check**: Only admins can access /v1/admin/* endpoints
- [ ] **Refund Policy**: Refunds only within 30-day window with 7% fee

---

## Quality Metrics - TARGET

| Metric | Target | Status |
|--------|--------|--------|
| Total Tests | 95+ | Infrastructure ready |
| Coverage | 80%+ | To be measured |
| Unit Tests | 60 | To be implemented |
| Integration Tests | 30 | To be implemented |
| E2E Tests | 5 | To be implemented |
| Error Codes | 70+ | All specs ready |
| Execution Time | < 3 min | To be measured |
| Concurrent Scenarios | 5+ | Specs ready |

---

## Testing Guide

### Run All Tests
```bash
pytest tests/ -v
```

### Run by Type
```bash
pytest tests/unit -v               # Unit tests
pytest tests/integration -v        # Integration tests
pytest tests/e2e -v                # E2E tests
```

### Generate Coverage Report
```bash
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html
```

### Run Specific Test
```bash
pytest tests/unit/test_auth_service.py::TestPasswordHashing::test_hash_password_different_each_time -v
```

---

## Documentation References

- **Testing Guide**: `docs/TESTING.md` (500+ lines)
- **Test Coverage Strategy**: `docs/reports/implementation_phase/test_coverage_strategy.md` (2,000+ lines)
- **Detailed Specifications**: `docs/reports/implementation_phase/detailed_test_specifications.md` (1,500+ lines)
- **Implementation Summary**: `docs/reports/implementation_phase/test_implementation_summary.md` (800+ lines)

---

## Notes

- Fixtures are provided in `tests/conftest.py` (450+ lines)
- Mock external APIs: Google Veo, Stripe, Email
- Test data factories: User, Credit, Video, Payment
- Database isolation: In-memory SQLite per test
- Time control: freezegun for deterministic tests
- All infrastructure is ready - only tests need implementation

---

**Status**: ✅ Infrastructure Complete
**Created**: 2025-12-07
**Next**: Implement 95+ test cases following specifications

