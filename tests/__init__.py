"""
VEO Server Test Suite

Organized by test type:
- unit/: Service layer unit tests (60% of coverage)
- integration/: API endpoint integration tests (30% of coverage)
- e2e/: End-to-end workflow tests (10% of coverage)

Run all tests:
    pytest tests/ -v

Run by type:
    pytest tests/unit -v
    pytest tests/integration -v
    pytest tests/e2e -v

Run with coverage:
    pytest tests/ --cov=app --cov-report=html
"""
