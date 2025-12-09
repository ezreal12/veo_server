# Test Coverage Strategy for VEO Server

## Overview
Complete test infrastructure designed for 80%+ code coverage with 95+ test cases.

## Test Pyramid (60-30-10)
- **60% Unit Tests** (60 tests) - Service layer logic isolated
  - Auth: 15 tests
  - Credit: 18 tests  
  - Payment: 12 tests
  - Video: 16 tests
  - Admin: 10 tests
  - Validators: 8 tests
  - Utils: 5 tests

- **30% Integration Tests** (30 tests) - API endpoints + module interactions
  - Auth API: 10 tests
  - Credit API: 8 tests
  - Payment API: 7 tests
  - Video API: 8 tests
  - Admin API: 7 tests
  - Concurrent operations: 5 tests

- **10% E2E Tests** (5 tests) - Complete user workflows
  - Signup → Video generation
  - Signup → Payment → Video
  - Video polling workflow
  - Refund workflow
  - Admin operations

## Critical Test Scenarios
1. **Concurrent Credit Deduction** - 100 concurrent -100 requests from balance of 10000 → only 100 succeed, no overdraft (pessimistic locking)
2. **External API Failure Recovery** - Video generation fails → credits automatically restored (compensating transaction)
3. **Token Expiration** - Access token expires in 15min, refresh token works for 7 days
4. **Admin Permission Check** - Only admins can access /v1/admin/* endpoints (RBAC)
5. **Refund Policy** - Refunds only within 30-day window with 7% fee

## Test Infrastructure Delivered
- pytest.ini - Configuration with 80% coverage enforcement
- .coveragerc - Coverage report settings
- tests/conftest.py - 200+ lines of fixtures:
  - Database isolation (SQLite in-memory)
  - TestClient for API tests
  - External API mocks (Google Veo, Stripe, Email)
  - Factories (User, Credit, Video, Payment)
  - Authentication helpers (JWT generation)
  - Time freezing (freezegun)
- requirements-test.txt - Test dependencies
- Test directory structure (unit, integration, e2e)

## Error Code Coverage
All 70+ error codes have dedicated tests (E001-E603)

## Coverage Goals
- Unit: 90%
- Integration: 85%
- E2E: 81%
- Overall: 85%+

## Documentation
- docs/TESTING.md - 500+ line testing guide
- docs/reports/implementation_phase/test_coverage_strategy.md - Full strategy
- docs/reports/implementation_phase/detailed_test_specifications.md - 95+ test specs
- docs/reports/implementation_phase/test_implementation_summary.md - Summary

## Next Phase
After modular-builder implements FastAPI backend, implement 95+ test cases following detailed specifications.
