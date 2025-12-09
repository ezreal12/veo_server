-- Migration: Extend Payments table for refunds
-- Author: Database Architect
-- Date: 2025-12-07
-- Version: 1.0

BEGIN TRANSACTION;

ALTER TABLE payments ADD COLUMN (
    refund_amount_cents BIGINT DEFAULT 0 CHECK (refund_amount_cents >= 0),
    refund_fee_cents BIGINT DEFAULT 0 CHECK (refund_fee_cents >= 0),
    refund_status VARCHAR(50) DEFAULT NULL CHECK (refund_status IN ('pending', 'processing', 'completed', 'failed', 'rejected')),
    refund_reason VARCHAR(255),
    external_refund_id VARCHAR(255),
    refund_requested_at TIMESTAMPTZ,
    refund_processed_at TIMESTAMPTZ,
    refund_completed_at TIMESTAMPTZ
);

CREATE INDEX idx_payments_refund_status ON payments(refund_status) 
    WHERE refund_status IS NOT NULL;

COMMIT;
