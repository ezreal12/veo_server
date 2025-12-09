-- Migration: Extend transaction types for credit restoration
-- Author: Database Architect
-- Date: 2025-12-07

BEGIN TRANSACTION;

ALTER TABLE transactions DROP CONSTRAINT transactions_transaction_type_check;

ALTER TABLE transactions ADD CONSTRAINT transactions_transaction_type_check
    CHECK (transaction_type IN (
        'purchase', 'use', 'refund', 'adjustment', 'expiration',
        'reservation', 'restoration', 'confirmation'
    ));

COMMIT;
