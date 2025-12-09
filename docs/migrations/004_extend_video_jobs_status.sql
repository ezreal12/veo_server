-- Migration: Extend video_jobs status values
-- Author: Database Architect
-- Date: 2025-12-07

BEGIN TRANSACTION;

ALTER TABLE video_jobs DROP CONSTRAINT video_jobs_status_check;

ALTER TABLE video_jobs ADD CONSTRAINT video_jobs_status_check
    CHECK (status IN (
        'pending', 'reserved', 'queued', 'processing', 'completed', 'failed', 'cancelled'
    ));

COMMIT;
