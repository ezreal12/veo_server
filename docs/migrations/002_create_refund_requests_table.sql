-- Migration: Create refund_requests table
-- Author: Database Architect
-- Date: 2025-12-07
-- Version: 1.0

BEGIN TRANSACTION;

CREATE TABLE refund_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payment_id UUID NOT NULL REFERENCES payments(id) ON DELETE RESTRICT,
    refund_amount_cents BIGINT NOT NULL CHECK (refund_amount_cents > 0),
    refund_fee_cents BIGINT NOT NULL DEFAULT 0 CHECK (refund_fee_cents >= 0),
    net_refund_cents BIGINT NOT NULL CHECK (net_refund_cents = refund_amount_cents - refund_fee_cents),
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'processing', 'completed', 'failed', 'rejected')),
    validation_passed BOOLEAN NOT NULL DEFAULT TRUE,
    validation_errors JSONB,
    reason_code VARCHAR(50),
    reason_text TEXT,
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approval_comment TEXT,
    approved_at TIMESTAMPTZ,
    rejection_reason TEXT,
    rejection_code VARCHAR(50),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refund_requests_user_id ON refund_requests(user_id);
CREATE INDEX idx_refund_requests_payment_id ON refund_requests(payment_id);
CREATE INDEX idx_refund_requests_status ON refund_requests(status);
CREATE INDEX idx_refund_requests_created_at ON refund_requests(created_at DESC);

CREATE TRIGGER refund_requests_update_updated_at
BEFORE UPDATE ON refund_requests
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

COMMIT;
