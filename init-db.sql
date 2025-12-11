-- Create main database (already created by POSTGRES_DB env var)
-- This file creates additional test database

-- Create test database
CREATE DATABASE veo_test_db;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE veo_db TO postgres;
GRANT ALL PRIVILEGES ON DATABASE veo_test_db TO postgres;
