# VEO Server - Testing Guide

Complete guide to running, writing, and maintaining tests for VEO Server.

---

## Quick Start

### Install Test Dependencies
```bash
pip install -r requirements-test.txt
```

### Run All Tests
```bash
pytest tests/ -v
```

### Run with Coverage Report
```bash
pytest tests/ -v --cov=app --cov-report=html
# Open htmlcov/index.html in browser
```

---

## Test Organization

### Test Pyramid
```
                 /\
                /  \         E2E Tests (10%)
               /────\        - Full user workflows
              /      \       - 5+ tests
             /        \
            /──────────\     Integration Tests (30%)
           /            \    - API endpoints
          /              \   - Module interactions
         /                \  - 30+ tests
        /──────────────────\
       /                    \ Unit Tests (60%)
      /                      \ - Service logic
     /                        \ - Validators
    /                          \ - 60+ tests
   /____________________________ \
```

### Directory Structure
```
tests/
├── conftest.py               # Shared fixtures & mocks
├── test_config.py            # Config tests
├── unit/                     # Service unit tests (60%)
│   ├── test_auth_service.py
│   ├── test_credit_service.py
│   ├── test_payment_service.py
│   ├── test_video_service.py
│   ├── test_admin_service.py
│   └── test_validators.py
├── integration/              # API integration tests (30%)
│   ├── test_auth_api.py
│   ├── test_credit_api.py
│   ├── test_payment_api.py
│   ├── test_video_api.py
│   ├── test_admin_api.py
│   └── test_concurrent_operations.py
└── e2e/                      # Full workflow tests (10%)
    ├── test_signup_to_video.py
    ├── test_payment_flow.py
    └── test_admin_workflow.py
```

---

## Running Tests

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Suite
```bash
# Unit tests only
pytest tests/unit -v

# Integration tests only
pytest tests/integration -v

# E2E tests only
pytest tests/e2e -v

# Specific test file
pytest tests/unit/test_auth_service.py -v

# Specific test class
pytest tests/unit/test_auth_service.py::TestPasswordHashing -v

# Specific test function
pytest tests/unit/test_auth_service.py::TestPasswordHashing::test_hash_password_different_each_time -v
```

### Run by Marker
```bash
# Critical tests only
pytest -m critical -v

# Exclude slow tests
pytest -m "not slow" -v

# Only async tests
pytest -m async -v
```

### Run with Coverage
```bash
# Generate HTML report
pytest tests/ --cov=app --cov-report=html
# Report: htmlcov/index.html

# Terminal report with missing lines
pytest tests/ --cov=app --cov-report=term-missing

# XML report for CI/CD
pytest tests/ --cov=app --cov-report=xml
```

### Run Tests in Parallel
```bash
# Requires pytest-xdist
pytest tests/ -n auto  # Use all CPU cores
pytest tests/ -n 4     # Use 4 workers
```

### Run Tests with Timeout
```bash
# Each test has 30 second timeout (configured in pytest.ini)
pytest tests/ --timeout=60  # Override to 60 seconds
```

---

## Writing Tests

### Test Structure (AAA Pattern)

```python
import pytest

@pytest.mark.unit
class TestExampleService:
    """Test example service."""

    async def test_example_behavior(self):
        """Test that example service behaves correctly.

        Test: feature behavior
        Given: initial conditions
        When: action taken
        Then: expected outcome
        """
        # Arrange: Setup test data
        user_id = uuid4()
        expected_balance = 10_000

        # Act: Perform action
        balance = await service.get_balance(user_id)

        # Assert: Verify outcome
        assert balance == expected_balance
```

### Using Fixtures

```python
@pytest.mark.unit
class TestAuthService:
    """Test authentication service."""

    async def test_verify_token(self, test_user, auth_headers):
        """Test token verification with fixtures."""
        # Fixtures are automatically injected
        # test_user: Pre-created test user
        # auth_headers: Valid JWT headers
        assert test_user.id is not None
        assert auth_headers["Authorization"].startswith("Bearer ")
```

### Mocking External APIs

```python
@pytest.mark.unit
async def test_video_generation_success(mock_google_veo):
    """Test video generation with mocked external API."""
    # mock_google_veo fixture automatically patches the API
    mock_google_veo.return_value = {
        "generation_id": "veo_123",
        "status": "pending",
    }

    result = await video_service.generate_video(...)

    assert result["generation_id"] == "veo_123"
    mock_google_veo.assert_called_once()
```

### Time-based Tests

```python
@pytest.mark.unit
async def test_token_expiration(test_user, frozen_time):
    """Test token expiration using frozen time."""
    from datetime import datetime, timedelta

    with frozen_time("2025-12-07 12:00:00"):
        token = create_access_token(test_user.id)
        assert is_token_valid(token)

    with frozen_time("2025-12-07 12:20:00"):  # 20 min later
        with pytest.raises(TokenExpiredError):
            verify_token(token)  # Access token expires after 15 min
```

### Parametrized Tests

```python
@pytest.mark.unit
@pytest.mark.parametrize("input_val,expected", [
    ("", ValueError),
    (None, TypeError),
    ("valid@example.com", True),
])
async def test_email_validation(input_val, expected):
    """Test email validation with multiple inputs."""
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            validate_email(input_val)
    else:
        assert validate_email(input_val) == expected
```

### Testing Concurrent Operations

```python
@pytest.mark.unit
@pytest.mark.concurrent
async def test_concurrent_credit_deduction():
    """Test concurrent credit operations don't cause overdraft."""
    user_id = uuid4()
    await credit_service.add_credit(user_id, 10_000)

    # Create 100 concurrent deduction tasks
    tasks = [
        credit_service.deduct_credit(user_id, 100)
        for _ in range(100)
    ]

    # Run all tasks concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Verify only 100 succeeded (no overdraft)
    successes = sum(1 for r in results if r is True)
    balance = await credit_service.get_balance(user_id)

    assert successes == 100
    assert balance == 0
```

---

## Testing Best Practices

### DO

✅ **Do write focused tests** - Test one behavior per test
```python
# Good
async def test_deduct_credit_insufficient():
    """Test that deduction fails with insufficient balance."""
    pass

async def test_deduct_credit_sufficient():
    """Test that deduction succeeds with sufficient balance."""
    pass
```

❌ **Don't combine multiple behaviors**
```python
# Bad
async def test_deduct_credit():
    """Test credit deduction."""
    # Tests both success AND failure
    pass
```

✅ **Do use descriptive test names** - Name should describe the behavior
```python
# Good
async def test_signup_duplicate_email_returns_409_conflict():
    pass
```

❌ **Don't use ambiguous names**
```python
# Bad
async def test_signup():
    pass
```

✅ **Do mock external dependencies** - Only test your code
```python
# Good
def test_video_generation(mock_google_veo):
    mock_google_veo.return_value = {"id": "123"}
    result = generate_video(...)
```

❌ **Don't call real external APIs**
```python
# Bad
def test_video_generation():
    result = video_service.generate_video(...)  # Actually calls Google Veo!
```

✅ **Do use fixtures for common setup** - Reduce duplication
```python
# Good
def test_signup(test_user):
    assert test_user.id is not None

def test_login(test_user):
    assert test_user.id is not None
```

❌ **Don't repeat setup code**
```python
# Bad
def test_signup():
    user = User(...)  # Duplicate setup
    assert user.id

def test_login():
    user = User(...)  # Duplicate setup
    assert user.id
```

✅ **Do test error cases** - Test what can go wrong
```python
# Good - Tests both success AND failure
async def test_deduct_credit_sufficient():
    pass

async def test_deduct_credit_insufficient():
    pass
```

❌ **Don't test only happy path**
```python
# Bad - Only tests success
async def test_deduct_credit():
    pass
```

✅ **Do use assertions clearly** - One assertion per behavior
```python
# Good
assert balance == expected_balance
assert token is not None
```

❌ **Don't use vague assertions**
```python
# Bad
assert result
assert status
```

---

## Coverage Goals

### Target Breakdown

| Module | Target | Rationale |
|--------|--------|-----------|
| Auth | 85% | Critical security |
| Credit | 90% | Financial criticality |
| Payment | 83% | Payment processing |
| Video | 88% | Core business logic |
| Admin | 80% | Management features |
| **Overall** | **80%** | Minimum viable |

### Checking Coverage

```bash
# View coverage report
pytest tests/ --cov=app --cov-report=term-missing

# Generate HTML report
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html

# Check specific module
pytest tests/ --cov=app.services --cov-report=term-missing
```

---

## CI/CD Integration

### GitHub Actions

The test suite runs automatically on:
- Push to main/develop
- Pull requests
- Manual trigger

### Test Results

- ✅ All tests must pass
- ✅ Coverage must be ≥ 80%
- ✅ No warnings or errors
- ✅ Execution time < 5 minutes

### Local Pre-Commit

```bash
#!/bin/bash
# .git/hooks/pre-commit

pytest tests/ -q --cov=app --cov-fail-under=80
if [ $? -ne 0 ]; then
    echo "Tests failed! Commit aborted."
    exit 1
fi
```

---

## Troubleshooting

### Tests Failing Locally

```bash
# Check Python version (must be 3.11+)
python --version

# Reinstall dependencies
pip install -r requirements.txt
pip install -r requirements-test.txt

# Clear pytest cache
pytest --cache-clear

# Run with verbose output
pytest tests/ -vv -s
```

### Coverage Not Updating

```bash
# Clear coverage data
coverage erase

# Regenerate report
pytest tests/ --cov=app --cov-report=html
```

### Async Test Issues

```bash
# Ensure pytest-asyncio is installed
pip install pytest-asyncio

# Check pytest.ini has asyncio_mode = auto
cat pytest.ini
```

### Mock Not Working

```bash
# Check mock patch path is correct
# Format: "module.path.to.function"

# Example: If mocking app.integrations.google_veo.generate_video
@pytest.fixture
def mock_api(mocker):
    return mocker.patch("app.integrations.google_veo.generate_video")
```

---

## Additional Resources

### Documentation
- [Pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- [SQLAlchemy Testing](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)

### Related Files
- `pytest.ini` - Pytest configuration
- `.coveragerc` - Coverage configuration
- `tests/conftest.py` - Shared fixtures
- `requirements-test.txt` - Test dependencies

---

**Last Updated**: 2025-12-07
**Version**: 1.0
