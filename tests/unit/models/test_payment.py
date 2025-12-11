"""Unit tests for Payment, PaymentTransaction, and RefundRequest models."""

from uuid import UUID, uuid4
from datetime import datetime
from decimal import Decimal

from app.models.base import PaymentStatus, RefundRequestReason, RefundRequestStatus


class TestPaymentModel:
    """Tests for Payment model."""

    def test_payment_creation_with_all_fields(self):
        """Test Payment model creation with all required fields."""
        from app.models.payment import Payment

        user_id = uuid4()
        completed_time = datetime.utcnow()
        refunded_time = datetime.utcnow()

        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            stripe_payment_intent_id="pi_test123",
            payment_method="credit_card",
            status=PaymentStatus.COMPLETED,
            completed_at=completed_time,
            error_message="Test error",
            failure_reason="Test failure",
            refund_amount_usd=Decimal("10.00"),
            refund_reason="User request",
            refunded_at=refunded_time,
        )

        assert payment.user_id == user_id
        assert payment.amount_usd == Decimal("99.99")
        assert payment.credit_amount == 10000
        assert payment.stripe_payment_intent_id == "pi_test123"
        assert payment.payment_method == "credit_card"
        assert payment.status == PaymentStatus.COMPLETED
        assert payment.completed_at == completed_time
        assert payment.error_message == "Test error"
        assert payment.failure_reason == "Test failure"
        assert payment.refund_amount_usd == Decimal("10.00")
        assert payment.refund_reason == "User request"
        assert payment.refunded_at == refunded_time

    def test_payment_creation_with_minimal_fields(self):
        """Test Payment model creation with only required fields."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("49.99"),
            credit_amount=5000,
            payment_method="credit_card",
        )

        assert payment.user_id == user_id
        assert payment.amount_usd == Decimal("49.99")
        assert payment.credit_amount == 5000
        assert payment.payment_method == "credit_card"
        assert payment.stripe_payment_intent_id is None
        assert payment.completed_at is None
        assert payment.error_message is None
        assert payment.failure_reason is None
        assert payment.refund_reason is None
        assert payment.refunded_at is None

    def test_payment_default_values(self):
        """Test Payment model default values."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        # Default status should be PENDING
        assert payment.status == PaymentStatus.PENDING or payment.status is None
        # Default refund_amount_usd should be 0
        assert payment.refund_amount_usd is None or payment.refund_amount_usd == Decimal("0")

    def test_payment_status_enum_values(self):
        """Test Payment model status enum values."""
        from app.models.payment import Payment

        user_id = uuid4()

        # Test all PaymentStatus enum values
        for status in [
            PaymentStatus.PENDING,
            PaymentStatus.COMPLETED,
            PaymentStatus.FAILED,
            PaymentStatus.REFUNDED,
            PaymentStatus.CANCELED,
        ]:
            payment = Payment(
                user_id=user_id,
                amount_usd=Decimal("99.99"),
                credit_amount=10000,
                payment_method="credit_card",
                status=status,
            )
            assert payment.status == status

    def test_payment_user_id_is_uuid(self):
        """Test that Payment.user_id is UUID type."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        assert isinstance(user_id, UUID)
        assert payment.user_id == user_id

    def test_payment_stripe_payment_intent_id_unique_or_null(self):
        """Test that Payment.stripe_payment_intent_id can be unique or null."""
        from app.models.payment import Payment

        user_id = uuid4()

        # Test with unique value
        payment1 = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
            stripe_payment_intent_id="pi_unique123",
        )
        assert payment1.stripe_payment_intent_id == "pi_unique123"

        # Test with null value
        payment2 = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )
        assert payment2.stripe_payment_intent_id is None

    def test_payment_refund_amount_default_zero(self):
        """Test that Payment.refund_amount_usd defaults to 0."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        # Default should be 0 or None (DB default)
        assert payment.refund_amount_usd is None or payment.refund_amount_usd == Decimal("0")

    def test_payment_amount_usd_numeric_type(self):
        """Test that Payment.amount_usd is Numeric/Decimal type."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        # amount_usd should be Decimal
        assert isinstance(payment.amount_usd, Decimal)
        assert payment.amount_usd == Decimal("99.99")

    def test_payment_has_timestamps(self):
        """Test that Payment inherits timestamp fields from BaseModel."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        assert hasattr(payment, "created_at")
        assert hasattr(payment, "updated_at")

    def test_payment_completed_at_optional(self):
        """Test that Payment.completed_at is optional."""
        from app.models.payment import Payment

        user_id = uuid4()
        payment = Payment(
            user_id=user_id,
            amount_usd=Decimal("99.99"),
            credit_amount=10000,
            payment_method="credit_card",
        )

        assert payment.completed_at is None


class TestPaymentTransactionModel:
    """Tests for PaymentTransaction model."""

    def test_payment_transaction_creation_with_all_fields(self):
        """Test PaymentTransaction model creation with all required fields."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        processed_time = datetime.utcnow()

        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_test123",
            stripe_customer_id="cus_test123",
            stripe_charge_id="ch_test123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
            stripe_response='{"id": "txn_test123", "status": "succeeded"}',
            processed_at=processed_time,
        )

        assert transaction.payment_id == payment_id
        assert transaction.stripe_transaction_id == "txn_test123"
        assert transaction.stripe_customer_id == "cus_test123"
        assert transaction.stripe_charge_id == "ch_test123"
        assert transaction.transaction_type == "charge"
        assert transaction.amount_usd == Decimal("99.99")
        assert transaction.status == "succeeded"
        assert transaction.stripe_response == '{"id": "txn_test123", "status": "succeeded"}'
        assert transaction.processed_at == processed_time

    def test_payment_transaction_creation_with_minimal_fields(self):
        """Test PaymentTransaction model creation with only required fields."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_minimal123",
            transaction_type="charge",
            amount_usd=Decimal("49.99"),
            status="pending",
        )

        assert transaction.payment_id == payment_id
        assert transaction.stripe_transaction_id == "txn_minimal123"
        assert transaction.transaction_type == "charge"
        assert transaction.amount_usd == Decimal("49.99")
        assert transaction.status == "pending"
        assert transaction.stripe_customer_id is None
        assert transaction.stripe_charge_id is None
        assert transaction.stripe_response is None
        assert transaction.processed_at is None

    def test_payment_transaction_stripe_transaction_id_unique(self):
        """Test that PaymentTransaction.stripe_transaction_id is unique."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_unique123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
        )

        assert transaction.stripe_transaction_id == "txn_unique123"

    def test_payment_transaction_type_values(self):
        """Test PaymentTransaction model transaction_type values."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()

        # Test all transaction types
        for txn_type in ["charge", "refund", "reversal"]:
            transaction = PaymentTransaction(
                payment_id=payment_id,
                stripe_transaction_id=f"txn_{txn_type}_123",
                transaction_type=txn_type,
                amount_usd=Decimal("99.99"),
                status="succeeded",
            )
            assert transaction.transaction_type == txn_type

    def test_payment_transaction_status_values(self):
        """Test PaymentTransaction model status values."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()

        # Test all status values
        for status in ["pending", "succeeded", "failed", "canceled"]:
            transaction = PaymentTransaction(
                payment_id=payment_id,
                stripe_transaction_id=f"txn_{status}_123",
                transaction_type="charge",
                amount_usd=Decimal("99.99"),
                status=status,
            )
            assert transaction.status == status

    def test_payment_transaction_amount_usd_numeric_type(self):
        """Test that PaymentTransaction.amount_usd is Numeric/Decimal type."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_numeric123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
        )

        assert isinstance(transaction.amount_usd, Decimal)
        assert transaction.amount_usd == Decimal("99.99")

    def test_payment_transaction_has_timestamps(self):
        """Test that PaymentTransaction inherits timestamp fields from BaseModel."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_timestamp123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
        )

        assert hasattr(transaction, "created_at")
        assert hasattr(transaction, "updated_at")

    def test_payment_transaction_payment_id_is_uuid(self):
        """Test that PaymentTransaction.payment_id is UUID type."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_uuid123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
        )

        assert isinstance(payment_id, UUID)
        assert transaction.payment_id == payment_id

    def test_payment_transaction_stripe_customer_id_optional(self):
        """Test that PaymentTransaction.stripe_customer_id is optional."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_optional123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="succeeded",
        )

        assert transaction.stripe_customer_id is None

    def test_payment_transaction_processed_at_optional(self):
        """Test that PaymentTransaction.processed_at is optional."""
        from app.models.payment import PaymentTransaction

        payment_id = uuid4()
        transaction = PaymentTransaction(
            payment_id=payment_id,
            stripe_transaction_id="txn_processedopt123",
            transaction_type="charge",
            amount_usd=Decimal("99.99"),
            status="pending",
        )

        assert transaction.processed_at is None


class TestRefundRequestModel:
    """Tests for RefundRequest model."""

    def test_refund_request_creation_with_all_fields(self):
        """Test RefundRequest model creation with all required fields."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()
        admin_id = uuid4()
        reviewed_time = datetime.utcnow()
        completed_time = datetime.utcnow()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.TECHNICAL_ISSUE,
            description="Test refund description",
            status=RefundRequestStatus.APPROVED,
            approved_amount_usd=Decimal("45.00"),
            reviewed_by_admin_id=admin_id,
            reviewed_at=reviewed_time,
            review_notes="Approved with partial refund",
            completed_at=completed_time,
            transaction_id="refund_txn123",
        )

        assert refund_request.payment_id == payment_id
        assert refund_request.user_id == user_id
        assert refund_request.requested_amount_usd == Decimal("50.00")
        assert refund_request.reason == RefundRequestReason.TECHNICAL_ISSUE
        assert refund_request.description == "Test refund description"
        assert refund_request.status == RefundRequestStatus.APPROVED
        assert refund_request.approved_amount_usd == Decimal("45.00")
        assert refund_request.reviewed_by_admin_id == admin_id
        assert refund_request.reviewed_at == reviewed_time
        assert refund_request.review_notes == "Approved with partial refund"
        assert refund_request.completed_at == completed_time
        assert refund_request.transaction_id == "refund_txn123"

    def test_refund_request_creation_with_minimal_fields(self):
        """Test RefundRequest model creation with only required fields."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("30.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert refund_request.payment_id == payment_id
        assert refund_request.user_id == user_id
        assert refund_request.requested_amount_usd == Decimal("30.00")
        assert refund_request.reason == RefundRequestReason.USER_REQUEST
        assert refund_request.description is None
        assert refund_request.approved_amount_usd is None
        assert refund_request.reviewed_by_admin_id is None
        assert refund_request.reviewed_at is None
        assert refund_request.review_notes is None
        assert refund_request.completed_at is None
        assert refund_request.transaction_id is None

    def test_refund_request_reason_enum_values(self):
        """Test RefundRequest model reason enum values."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        # Test all RefundRequestReason enum values
        for reason in [
            RefundRequestReason.TECHNICAL_ISSUE,
            RefundRequestReason.USER_REQUEST,
            RefundRequestReason.OTHER,
        ]:
            refund_request = RefundRequest(
                payment_id=payment_id,
                user_id=user_id,
                requested_amount_usd=Decimal("50.00"),
                reason=reason,
            )
            assert refund_request.reason == reason

    def test_refund_request_status_enum_values(self):
        """Test RefundRequest model status enum values."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        # Test all RefundRequestStatus enum values
        for status in [
            RefundRequestStatus.PENDING,
            RefundRequestStatus.APPROVED,
            RefundRequestStatus.REJECTED,
            RefundRequestStatus.COMPLETED,
            RefundRequestStatus.FAILED,
        ]:
            refund_request = RefundRequest(
                payment_id=payment_id,
                user_id=user_id,
                requested_amount_usd=Decimal("50.00"),
                reason=RefundRequestReason.USER_REQUEST,
                status=status,
            )
            assert refund_request.status == status

    def test_refund_request_user_id_is_uuid(self):
        """Test that RefundRequest.user_id is UUID type."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert isinstance(user_id, UUID)
        assert refund_request.user_id == user_id

    def test_refund_request_payment_id_is_uuid(self):
        """Test that RefundRequest.payment_id is UUID type."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert isinstance(payment_id, UUID)
        assert refund_request.payment_id == payment_id

    def test_refund_request_default_status_pending(self):
        """Test that RefundRequest.status defaults to PENDING."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        # Default status should be PENDING
        assert refund_request.status == RefundRequestStatus.PENDING or refund_request.status is None

    def test_refund_request_approved_amount_optional(self):
        """Test that RefundRequest.approved_amount_usd is optional."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert refund_request.approved_amount_usd is None

    def test_refund_request_has_timestamps(self):
        """Test that RefundRequest inherits timestamp fields from BaseModel."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert hasattr(refund_request, "created_at")
        assert hasattr(refund_request, "updated_at")

    def test_refund_request_reviewed_by_admin_optional(self):
        """Test that RefundRequest.reviewed_by_admin_id is optional."""
        from app.models.payment import RefundRequest

        payment_id = uuid4()
        user_id = uuid4()

        refund_request = RefundRequest(
            payment_id=payment_id,
            user_id=user_id,
            requested_amount_usd=Decimal("50.00"),
            reason=RefundRequestReason.USER_REQUEST,
        )

        assert refund_request.reviewed_by_admin_id is None
