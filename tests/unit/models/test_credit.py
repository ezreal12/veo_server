"""Unit tests for Credit and CreditTransaction models."""

from uuid import UUID, uuid4
from datetime import datetime

from app.models.base import CreditTransactionType


class TestCreditModel:
    """Tests for Credit model."""

    def test_credit_creation_with_all_fields(self):
        """Test Credit model creation with all required fields."""
        from app.models.credit import Credit

        user_id = uuid4()
        last_transaction_time = datetime.utcnow()

        credit = Credit(
            user_id=user_id,
            total_purchased=10000,
            total_spent=3000,
            total_refunded=500,
            current_balance=7500,
            version=1,
            last_transaction_at=last_transaction_time,
        )

        assert credit.user_id == user_id
        assert credit.total_purchased == 10000
        assert credit.total_spent == 3000
        assert credit.total_refunded == 500
        assert credit.current_balance == 7500
        assert credit.version == 1
        assert credit.last_transaction_at == last_transaction_time

    def test_credit_creation_with_minimal_fields(self):
        """Test Credit model creation with only required fields."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id)

        assert credit.user_id == user_id
        # Check defaults (these are applied at DB level, so may be None until
        # saved)
        assert credit.total_purchased is None or credit.total_purchased == 0
        assert credit.total_spent is None or credit.total_spent == 0
        assert credit.total_refunded is None or credit.total_refunded == 0
        assert credit.current_balance is None or credit.current_balance == 0
        assert credit.version is None or credit.version == 0
        assert credit.last_transaction_at is None

    def test_credit_default_values(self):
        """Test Credit model default values."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id)

        # Default values are defined in the model, but applied at DB level
        assert credit.total_purchased is None or credit.total_purchased == 0
        assert credit.total_spent is None or credit.total_spent == 0
        assert credit.total_refunded is None or credit.total_refunded == 0
        assert credit.current_balance is None or credit.current_balance == 0
        assert credit.version is None or credit.version == 0

    def test_credit_version_field(self):
        """Test Credit model version field for optimistic locking."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id, version=0)

        assert hasattr(credit, "version")
        assert credit.version == 0 or credit.version is None

    def test_credit_user_id_is_uuid(self):
        """Test that Credit.user_id is UUID type."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id)

        assert isinstance(user_id, UUID)
        assert credit.user_id == user_id

    def test_credit_has_timestamps(self):
        """Test that Credit inherits timestamp fields from BaseModel."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id)

        assert hasattr(credit, "created_at")
        assert hasattr(credit, "updated_at")

    def test_credit_optimistic_locking_pattern(self):
        """Test Credit model supports optimistic locking pattern."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(
            user_id=user_id,
            total_purchased=1000,
            current_balance=1000,
            version=0)

        # Verify version field exists and can be incremented
        assert credit.version == 0
        credit.version = 1
        assert credit.version == 1

    def test_credit_balance_calculation_pattern(self):
        """Test Credit balance calculation pattern.

        Formula: total_purchased - total_spent + total_refunded
        """
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(
            user_id=user_id,
            total_purchased=10000,
            total_spent=3000,
            total_refunded=500,
            current_balance=7500,  # 10000 - 3000 + 500
        )

        # Verify the balance matches the calculation
        expected_balance = credit.total_purchased - \
            credit.total_spent + credit.total_refunded
        assert credit.current_balance == expected_balance

    def test_credit_reserved_credits_field(self):
        """Test Credit model has reserved_credits field."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id, reserved_credits=1000)

        assert hasattr(credit, "reserved_credits")
        assert credit.reserved_credits == 1000

    def test_credit_reserved_credits_default(self):
        """Test Credit model reserved_credits default value."""
        from app.models.credit import Credit

        user_id = uuid4()
        credit = Credit(user_id=user_id)

        # Default value is 0 (applied at DB level, so may be None until saved)
        assert credit.reserved_credits is None or credit.reserved_credits == 0

    def test_credit_biginteger_fields(self):
        """Test Credit model uses BigInteger for numeric fields."""
        from app.models.credit import Credit
        from sqlalchemy import BigInteger

        # Check column types
        assert isinstance(Credit.total_purchased.type, BigInteger)
        assert isinstance(Credit.total_spent.type, BigInteger)
        assert isinstance(Credit.total_refunded.type, BigInteger)
        assert isinstance(Credit.current_balance.type, BigInteger)
        assert isinstance(Credit.reserved_credits.type, BigInteger)


class TestCreditTransactionModel:
    """Tests for CreditTransaction model."""

    def test_credit_transaction_creation_with_all_fields(self):
        """Test CreditTransaction model creation with all fields."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        reversed_by_id = uuid4()
        completed_time = datetime.utcnow()

        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=5000,
            reason="Payment for credit purchase",
            reference_id="payment_123",
            reference_type="payment",
            status="completed",
            completed_at=completed_time,
            is_reversed=False,
            reversed_by_transaction_id=reversed_by_id,
        )

        assert transaction.user_id == user_id
        assert transaction.transaction_type == CreditTransactionType.CHARGE
        assert transaction.amount == 5000
        assert transaction.reason == "Payment for credit purchase"
        assert transaction.reference_id == "payment_123"
        assert transaction.reference_type == "payment"
        assert transaction.status == "completed"
        assert transaction.completed_at == completed_time
        assert transaction.is_reversed is False
        assert transaction.reversed_by_transaction_id == reversed_by_id

    def test_credit_transaction_creation_with_minimal_fields(self):
        """Test CreditTransaction model creation with only required fields."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=100,
            status="pending",
        )

        assert transaction.user_id == user_id
        assert transaction.transaction_type == CreditTransactionType.DEDUCT
        assert transaction.amount == 100
        assert transaction.status == "pending"
        assert transaction.reason is None
        assert transaction.reference_id is None
        assert transaction.reference_type is None
        assert transaction.completed_at is None
        assert transaction.is_reversed is None or transaction.is_reversed is False
        assert transaction.reversed_by_transaction_id is None

    def test_credit_transaction_transaction_type_enum(self):
        """Test CreditTransaction with all transaction types."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Test CHARGE
        tx_charge = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=5000,
            status="completed",
        )
        assert tx_charge.transaction_type == CreditTransactionType.CHARGE

        # Test DEDUCT
        tx_deduct = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=100,
            status="completed",
        )
        assert tx_deduct.transaction_type == CreditTransactionType.DEDUCT

        # Test REFUND
        tx_refund = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.REFUND,
            amount=200,
            status="completed",
        )
        assert tx_refund.transaction_type == CreditTransactionType.REFUND

        # Test BONUS
        tx_bonus = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.BONUS,
            amount=1000,
            status="completed",
        )
        assert tx_bonus.transaction_type == CreditTransactionType.BONUS

        # Test ADMIN_ADJUST
        tx_admin = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.ADMIN_ADJUST,
            amount=500,
            status="completed",
        )
        assert tx_admin.transaction_type == CreditTransactionType.ADMIN_ADJUST

        # Test RESERVE
        tx_reserve = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.RESERVE,
            amount=300,
            status="pending",
        )
        assert tx_reserve.transaction_type == CreditTransactionType.RESERVE

        # Test CONFIRM
        tx_confirm = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CONFIRM,
            amount=300,
            status="completed",
        )
        assert tx_confirm.transaction_type == CreditTransactionType.CONFIRM

        # Test RELEASE
        tx_release = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.RELEASE,
            amount=300,
            status="completed",
        )
        assert tx_release.transaction_type == CreditTransactionType.RELEASE

    def test_credit_transaction_amount_positive(self):
        """Test CreditTransaction amount is always positive."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=100,  # Always positive, direction is determined by transaction_type
            status="completed",
        )

        assert transaction.amount == 100
        assert transaction.amount > 0

    def test_credit_transaction_is_reversed_default(self):
        """Test CreditTransaction is_reversed default value."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
        )

        # Default should be False (or None until DB save)
        assert transaction.is_reversed is None or transaction.is_reversed is False

    def test_credit_transaction_reversed_by_tracking(self):
        """Test CreditTransaction reversed_by_transaction_id for reverse transaction tracking."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        original_transaction_id = uuid4()

        # Original transaction
        original_tx = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=500,
            status="completed",
            is_reversed=False,
        )

        # Reverse transaction
        _ = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.REFUND,
            amount=500,
            status="completed",
            is_reversed=False,
        )

        # Mark original as reversed
        original_tx.is_reversed = True
        original_tx.reversed_by_transaction_id = original_transaction_id

        assert original_tx.is_reversed is True
        assert original_tx.reversed_by_transaction_id == original_transaction_id

    def test_credit_transaction_has_timestamps(self):
        """Test that CreditTransaction inherits timestamp fields from BaseModel."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
        )

        assert hasattr(transaction, "created_at")
        assert hasattr(transaction, "updated_at")

    def test_credit_transaction_user_id_is_uuid(self):
        """Test that CreditTransaction.user_id is UUID type."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
        )

        assert isinstance(user_id, UUID)
        assert transaction.user_id == user_id

    def test_credit_transaction_reference_id_optional(self):
        """Test CreditTransaction reference_id is optional."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Without reference_id
        tx_no_ref = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.BONUS,
            amount=100,
            status="completed",
        )
        assert tx_no_ref.reference_id is None

        # With reference_id
        tx_with_ref = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=5000,
            reference_id="payment_456",
            status="completed",
        )
        assert tx_with_ref.reference_id == "payment_456"

    def test_credit_transaction_reason_optional(self):
        """Test CreditTransaction reason is optional."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Without reason
        tx_no_reason = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=50,
            status="completed",
        )
        assert tx_no_reason.reason is None

        # With reason
        tx_with_reason = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.ADMIN_ADJUST,
            amount=100,
            reason="Customer service adjustment",
            status="completed",
        )
        assert tx_with_reason.reason == "Customer service adjustment"

    def test_credit_transaction_status_field(self):
        """Test CreditTransaction model has status field."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="pending",
        )

        assert hasattr(transaction, "status")
        assert transaction.status == "pending"

    def test_credit_transaction_status_values(self):
        """Test CreditTransaction status can have different values."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Test different status values
        statuses = ["pending", "completed", "failed", "canceled"]
        for status_value in statuses:
            tx = CreditTransaction(
                user_id=user_id,
                transaction_type=CreditTransactionType.CHARGE,
                amount=1000,
                status=status_value,
            )
            assert tx.status == status_value

    def test_credit_transaction_completed_at_field(self):
        """Test CreditTransaction model has completed_at field."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        completed_time = datetime.utcnow()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
            completed_at=completed_time,
        )

        assert hasattr(transaction, "completed_at")
        assert transaction.completed_at == completed_time

    def test_credit_transaction_completed_at_optional(self):
        """Test CreditTransaction completed_at is optional."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Without completed_at (pending transaction)
        tx_pending = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.RESERVE,
            amount=500,
            status="pending",
        )
        assert tx_pending.completed_at is None

        # With completed_at (completed transaction)
        completed_time = datetime.utcnow()
        tx_completed = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
            completed_at=completed_time,
        )
        assert tx_completed.completed_at == completed_time

    def test_credit_transaction_reference_type_field(self):
        """Test CreditTransaction model has reference_type field."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.CHARGE,
            amount=1000,
            status="completed",
            reference_id="ref_123",
            reference_type="payment",
        )

        assert hasattr(transaction, "reference_type")
        assert transaction.reference_type == "payment"

    def test_credit_transaction_reference_type_optional(self):
        """Test CreditTransaction reference_type is optional."""
        from app.models.credit import CreditTransaction

        user_id = uuid4()

        # Without reference_type
        tx_no_type = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.BONUS,
            amount=100,
            status="completed",
        )
        assert tx_no_type.reference_type is None

        # With reference_type
        tx_with_type = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=500,
            status="completed",
            reference_id="video_123",
            reference_type="video",
        )
        assert tx_with_type.reference_type == "video"

    def test_credit_transaction_biginteger_amount(self):
        """Test CreditTransaction model uses BigInteger for amount field."""
        from app.models.credit import CreditTransaction
        from sqlalchemy import BigInteger

        # Check column type
        assert isinstance(CreditTransaction.amount.type, BigInteger)
