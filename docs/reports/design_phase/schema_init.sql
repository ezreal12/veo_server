-- Veo Server Database Schema Initialization
-- PostgreSQL 14+
-- Created: 2025-11-26

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================================
-- 1. Users Table
-- ============================================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    username VARCHAR(100) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    full_name VARCHAR(255),
    phone VARCHAR(20),
    
    -- Account Status
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted')),
    email_verified BOOLEAN DEFAULT FALSE,
    email_verified_at TIMESTAMPTZ,
    
    -- Metadata
    last_login_at TIMESTAMPTZ,
    last_login_ip VARCHAR(45),
    login_count INT DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_status ON users(status) WHERE status != 'deleted';
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_created_at ON users(created_at DESC);

-- ============================================================================
-- 2. User Roles Table (for future multi-role support)
-- ============================================================================
CREATE TABLE user_roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_name VARCHAR(50) NOT NULL,
    granted_at TIMESTAMPTZ DEFAULT NOW(),
    granted_by UUID REFERENCES users(id) ON DELETE SET NULL,
    
    UNIQUE(user_id, role_name)
);

CREATE INDEX idx_user_roles_user_id ON user_roles(user_id);
CREATE INDEX idx_user_roles_role_name ON user_roles(role_name);

-- ============================================================================
-- 3. Credits Table
-- ============================================================================
CREATE TABLE credits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    
    -- Credit Balance (in cents to avoid floating point errors)
    total_balance BIGINT NOT NULL DEFAULT 0 CHECK (total_balance >= 0),
    available_balance BIGINT NOT NULL DEFAULT 0 CHECK (available_balance >= 0),
    reserved_balance BIGINT NOT NULL DEFAULT 0 CHECK (reserved_balance >= 0),
    
    -- Cumulative Statistics
    total_purchased BIGINT NOT NULL DEFAULT 0,
    total_used BIGINT NOT NULL DEFAULT 0,
    total_refunded BIGINT NOT NULL DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_transaction_at TIMESTAMPTZ,
    
    CONSTRAINT credits_balance_check CHECK (total_balance = available_balance + reserved_balance)
);

CREATE INDEX idx_credits_user_id ON credits(user_id);
CREATE INDEX idx_credits_available_balance ON credits(available_balance) WHERE available_balance > 0;

-- ============================================================================
-- 4. Transactions Table (Immutable Audit Log)
-- ============================================================================
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Transaction Type
    transaction_type VARCHAR(50) NOT NULL CHECK (transaction_type IN (
        'purchase', 'use', 'refund', 'adjustment', 'expiration'
    )),
    
    -- Amount
    amount BIGINT NOT NULL CHECK (amount > 0),
    previous_balance BIGINT NOT NULL,
    new_balance BIGINT NOT NULL,
    
    -- Reference Information
    reference_id VARCHAR(255),
    reference_type VARCHAR(50),
    
    -- Description
    description TEXT,
    metadata JSONB,
    
    -- Timestamps (immutable)
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transactions_user_id ON transactions(user_id);
CREATE INDEX idx_transactions_created_at ON transactions(created_at DESC);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_reference ON transactions(reference_type, reference_id);

-- ============================================================================
-- 5. Payments Table
-- ============================================================================
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Payment Information
    amount_cents BIGINT NOT NULL CHECK (amount_cents > 0),
    currency VARCHAR(3) DEFAULT 'USD',
    
    -- Payment Status
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'processing', 'completed', 'failed', 'refunded', 'cancelled'
    )),
    
    -- External Payment System Integration
    external_payment_id VARCHAR(255),
    payment_gateway VARCHAR(50),
    
    -- Additional Information
    credits_purchased BIGINT NOT NULL CHECK (credits_purchased > 0),
    exchange_rate DECIMAL(10, 6) DEFAULT 1.0,
    
    -- Error Information
    error_code VARCHAR(50),
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_payments_user_id ON payments(user_id);
CREATE INDEX idx_payments_status ON payments(status);
CREATE INDEX idx_payments_external_id ON payments(external_payment_id) WHERE external_payment_id IS NOT NULL;
CREATE INDEX idx_payments_created_at ON payments(created_at DESC);

-- ============================================================================
-- 6. API Models Table
-- ============================================================================
CREATE TABLE api_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Model Information
    provider VARCHAR(50) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    
    -- Model Specification
    description TEXT,
    version VARCHAR(50),
    max_duration_seconds INT,
    max_resolution VARCHAR(20),
    supported_formats TEXT[],
    
    -- Credit Pricing
    base_credits_per_minute BIGINT NOT NULL CHECK (base_credits_per_minute > 0),
    
    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'beta')),
    is_available BOOLEAN DEFAULT TRUE,
    
    -- Rate Limiting
    rate_limit_per_hour INT DEFAULT NULL,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    UNIQUE(provider, model_name)
);

CREATE INDEX idx_api_models_provider ON api_models(provider);
CREATE INDEX idx_api_models_status ON api_models(status);
CREATE INDEX idx_api_models_available ON api_models(is_available) WHERE is_available = TRUE;

-- ============================================================================
-- 7. Video Jobs Table
-- ============================================================================
CREATE TABLE video_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    model_id UUID NOT NULL REFERENCES api_models(id) ON DELETE RESTRICT,
    
    -- Job Information
    prompt TEXT NOT NULL,
    
    -- Input Parameters
    duration_seconds INT NOT NULL CHECK (duration_seconds > 0),
    resolution VARCHAR(20),
    output_format VARCHAR(10),
    
    -- Credit Information
    estimated_credits BIGINT NOT NULL CHECK (estimated_credits > 0),
    actual_credits_used BIGINT,
    
    -- Job Status
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'queued', 'processing', 'completed', 'failed', 'cancelled'
    )),
    progress_percent INT DEFAULT 0 CHECK (progress_percent >= 0 AND progress_percent <= 100),
    
    -- Result Information
    output_url VARCHAR(2048),
    result_metadata JSONB,
    
    -- Error Information
    error_code VARCHAR(50),
    error_message TEXT,
    
    -- External API Tracking
    external_job_id VARCHAR(255),
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    -- Partitioning column
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED
);

CREATE INDEX idx_video_jobs_user_id ON video_jobs(user_id);
CREATE INDEX idx_video_jobs_status ON video_jobs(status);
CREATE INDEX idx_video_jobs_created_at ON video_jobs(created_at DESC);
CREATE INDEX idx_video_jobs_external_id ON video_jobs(external_job_id) WHERE external_job_id IS NOT NULL;
CREATE INDEX idx_video_jobs_user_status ON video_jobs(user_id, status);
CREATE INDEX idx_video_jobs_month ON video_jobs(month_created);

-- ============================================================================
-- 8. Audit Logs Table
-- ============================================================================
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    
    -- Actor Information
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_role VARCHAR(20),
    
    -- Action Information
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(255),
    
    -- Change Data
    old_values JSONB,
    new_values JSONB,
    
    -- Request Information
    ip_address VARCHAR(45),
    user_agent TEXT,
    
    -- Status
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Partitioning column
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED
);

CREATE INDEX idx_audit_logs_actor_id ON audit_logs(actor_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_logs_month ON audit_logs(month_created);

-- ============================================================================
-- 9. System Logs Table (Optional)
-- ============================================================================
CREATE TABLE system_logs (
    id BIGSERIAL PRIMARY KEY,
    
    -- Request Information
    endpoint VARCHAR(255),
    method VARCHAR(10),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    -- Response
    http_status INT,
    response_time_ms INT,
    
    -- Error
    error_type VARCHAR(100),
    error_message TEXT,
    
    -- Metadata
    ip_address VARCHAR(45),
    
    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    month_created VARCHAR(7) GENERATED ALWAYS AS (TO_CHAR(created_at, 'YYYY-MM')) STORED
);

CREATE INDEX idx_system_logs_created_at ON system_logs(created_at DESC);
CREATE INDEX idx_system_logs_user_id ON system_logs(user_id);
CREATE INDEX idx_system_logs_month ON system_logs(month_created);

-- ============================================================================
-- Trigger Functions for Audit Logging
-- ============================================================================

-- Function: Update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply update trigger to users
CREATE TRIGGER users_update_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- Apply update trigger to credits
CREATE TRIGGER credits_update_updated_at
BEFORE UPDATE ON credits
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- Apply update trigger to api_models
CREATE TRIGGER api_models_update_updated_at
BEFORE UPDATE ON api_models
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- Test Data (for development only)
-- ============================================================================

-- Insert API Models
INSERT INTO api_models (provider, model_name, display_name, base_credits_per_minute, status, description)
VALUES 
    ('google', 'veo-1', 'Google Veo 1.0', 500, 'active', 'Google Veo video generation model'),
    ('openai', 'sora', 'OpenAI Sora', 800, 'beta', 'OpenAI Sora video generation model (beta)');

-- ============================================================================
-- End of Schema Initialization
-- ============================================================================
