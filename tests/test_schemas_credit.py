"""
Tests for credit schemas.

Credit balance and transaction schemas for validation and serialization.
"""

import pytest
from pydantic import ValidationError
from uuid import UUID, uuid4
from datetime import datetime


@pytest.mark.unit
def test_credit_read_valid():
    """Test valid CreditRead schema.

    Test: CreditRead validation
    Given: valid credit data
    When: creating CreditRead
    Then: all fields validated correctly
    """
    from app.schemas.credit import CreditRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": "550e8400-e29b-41d4-a716-446655440001",
        "available_credits": 100.5,
        "reserved_credits": 20.0,
        "total_spent": 50.75,
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    credit = CreditRead(**data)
    assert credit.user_id == UUID("550e8400-e29b-41d4-a716-446655440001")
    assert credit.available_credits == 100.5
    assert credit.reserved_credits == 20.0
    assert credit.total_spent == 50.75


@pytest.mark.unit
def test_credit_read_negative_credits_fails():
    """Test CreditRead rejects negative credits.

    Test: negative credits validation
    Given: negative available_credits
    When: creating CreditRead
    Then: ValidationError raised
    """
    from app.schemas.credit import CreditRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": "550e8400-e29b-41d4-a716-446655440001",
        "available_credits": -10.0,
        "reserved_credits": 0.0,
        "total_spent": 0.0
    }
    with pytest.raises(ValidationError):
        CreditRead(**data)


@pytest.mark.unit
def test_credit_update_valid():
    """Test valid CreditUpdate schema.

    Test: CreditUpdate with optional fields
    Given: partial credit update data
    When: creating CreditUpdate
    Then: only provided fields set
    """
    from app.schemas.credit import CreditUpdate

    data = {
        "available_credits": 150.0
    }
    update = CreditUpdate(**data)
    assert update.available_credits == 150.0
    assert update.reserved_credits is None
    assert update.total_spent is None


@pytest.mark.unit
def test_credit_update_all_none_valid():
    """Test CreditUpdate with all None values.

    Test: empty update
    Given: no update fields
    When: creating CreditUpdate
    Then: all fields are None
    """
    from app.schemas.credit import CreditUpdate

    update = CreditUpdate()
    assert update.available_credits is None
    assert update.reserved_credits is None
    assert update.total_spent is None


@pytest.mark.unit
def test_credit_transaction_create_valid():
    """Test valid CreditTransactionCreate schema.

    Test: transaction creation
    Given: valid transaction data
    When: creating CreditTransactionCreate
    Then: all fields validated correctly
    """
    from app.schemas.credit import CreditTransactionCreate

    data = {
        "credit_id": "550e8400-e29b-41d4-a716-446655440000",
        "amount": 100.0,
        "type": "PURCHASE",
        "reference_id": "order_12345"
    }
    transaction = CreditTransactionCreate(**data)
    assert transaction.credit_id == UUID("550e8400-e29b-41d4-a716-446655440000")
    assert transaction.amount == 100.0
    assert transaction.type == "PURCHASE"
    assert transaction.reference_id == "order_12345"


@pytest.mark.unit
def test_credit_transaction_create_invalid_type():
    """Test CreditTransactionCreate rejects invalid type.

    Test: invalid transaction type
    Given: invalid type value
    When: creating CreditTransactionCreate
    Then: ValidationError raised
    """
    from app.schemas.credit import CreditTransactionCreate

    data = {
        "credit_id": "550e8400-e29b-41d4-a716-446655440000",
        "amount": 100.0,
        "type": "INVALID_TYPE",
        "reference_id": "order_12345"
    }
    with pytest.raises(ValidationError):
        CreditTransactionCreate(**data)


@pytest.mark.unit
def test_credit_transaction_create_zero_amount_fails():
    """Test CreditTransactionCreate rejects zero amount.

    Test: zero amount validation
    Given: amount = 0
    When: creating CreditTransactionCreate
    Then: ValidationError raised
    """
    from app.schemas.credit import CreditTransactionCreate

    data = {
        "credit_id": "550e8400-e29b-41d4-a716-446655440000",
        "amount": 0.0,
        "type": "PURCHASE"
    }
    with pytest.raises(ValidationError):
        CreditTransactionCreate(**data)


@pytest.mark.unit
def test_credit_transaction_read_valid():
    """Test valid CreditTransactionRead schema.

    Test: transaction read
    Given: valid transaction read data
    When: creating CreditTransactionRead
    Then: all fields validated correctly
    """
    from app.schemas.credit import CreditTransactionRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "credit_id": "550e8400-e29b-41d4-a716-446655440001",
        "amount": 100.0,
        "type": "USAGE",
        "reference_id": "video_gen_789",
        "timestamp": datetime.now(),
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    transaction = CreditTransactionRead(**data)
    assert transaction.type == "USAGE"
    assert transaction.amount == 100.0
    assert transaction.reference_id == "video_gen_789"


@pytest.mark.unit
def test_credit_transaction_read_optional_reference_id():
    """Test CreditTransactionRead with None reference_id.

    Test: optional reference_id
    Given: transaction without reference_id
    When: creating CreditTransactionRead
    Then: reference_id is None
    """
    from app.schemas.credit import CreditTransactionRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "credit_id": "550e8400-e29b-41d4-a716-446655440001",
        "amount": 50.0,
        "type": "REFUND",
        "reference_id": None,
        "timestamp": datetime.now()
    }
    transaction = CreditTransactionRead(**data)
    assert transaction.reference_id is None
