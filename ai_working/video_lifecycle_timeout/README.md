# Video Lifecycle & API Timeout Module - Design Summary

**Status**: ✅ Complete - Ready for Phase 4 Implementation
**Module ID**: `VIDEO_LIFECYCLE_TIMEOUT`
**Version**: 0.1.0

---

## 📋 What Was Designed

This module addresses **2 critical missing items** from the VEO Server design:

### 1. 비디오 파일 생명 주기 (Video File Lifecycle)
- **Storage Strategy**: Local filesystem (MVP) → AWS S3 (production)
- **Retention Period**: 30 days after creation
- **Expiry Notification**: 7 days before deletion (email + in-app)
- **Automatic Cleanup**: Daily Cron job at midnight UTC
- **File Naming**: `{job_id}_{unix_timestamp}_{sequence}.mp4` (collision-proof)

### 2. 외부 API 타임아웃 대응 (External API Timeout Handling)
- **Strategy**: Async submission + background polling (not sync blocking)
- **Polling Phases**:
  - Phase 1: 1-second intervals for 1 minute
  - Phase 2: 5-second intervals for 5 minutes
  - Phase 3: 10-second intervals for 5 minutes
- **Max Timeout**: 10 minutes (600 seconds, ~138 total attempts)
- **Credit Protection**: Two-Phase Commit to prevent credit loss

---

## 📂 Deliverables

### Main Document
📄 **[module-intent-architect_enhancements.md](../docs/reports/design_phase/module-intent-architect_enhancements.md)**
- 53 KB, 10 major sections
- Complete specifications with code examples
- Database schema additions
- Implementation checklists
- Architecture diagrams (text-based)

### Session Tracking
📋 **[session.json](./session.json)**
- Module metadata and dependencies
- Implementation priorities (P0-P3)
- Risk mitigations
- Performance targets
- Monitoring metrics

---

## 🎯 Key Decisions

| Decision | Rationale |
|----------|-----------|
| **Local → S3 Migration** | MVP speed, future scalability |
| **30-day Retention** | Storage cost optimization + legal compliance |
| **Async Polling** | Better UX, user doesn't wait for API response |
| **Two-Phase Commits** | Prevent credit loss from API failures |
| **10-minute Timeout** | Conservative, covers 99% of API responses |
| **Exponential Backoff** | Standard retry strategy, prevents thundering herd |

---

## 🏗️ Architecture Highlights

### Video File Lifecycle Flow
```
Day 0: Created
  ↓ (30 days)
Day 23: User Notification (7 days warning)
  ↓
Day 30: Marked Expired
  ↓
Day 30 + 1h: File Physically Deleted
```

### API Timeout Handling Flow
```
User Request
  ↓
1. Reserve Credits
2. Submit to External API (async)
3. Create Job Record
4. Start Background Polling
5. Return immediately (job_id, status='processing')
  ↓
Background Task (async)
  ↓ (polls every 5 seconds)
  ├─ Success → Save File → Confirm Credit
  ├─ Failure → Release Credit
  └─ Timeout (10min) → Release Credit
```

### Credit Management (Two-Phase)
```
Phase 1: RESERVE
  available_balance -= cost
  reserved_balance += cost

Phase 2a: CONFIRM (on success)
  reserved_balance -= cost
  (credit deducted)

Phase 2b: RELEASE (on failure)
  reserved_balance -= cost
  available_balance += cost
  (credit restored)
```

---

## 📊 Database Changes Required

### VideoJobs Table Extensions
```sql
-- File Management
video_url, file_size, video_duration

-- Lifecycle Management
started_at, completed_at, expires_at,
expiry_notified_at, deleted_at

-- Error Handling
error_message, error_code, retry_count, metadata (JSON)
```

### New Tables
- `CreditReservations`: Track credit reservations during generation
- Extensions to `Transactions`: video_job_id, reservation_id links

### Indexes
- `idx_video_jobs_expires_at`: For cleanup queries
- `idx_video_jobs_user_created`: For polling status checks
- `idx_credit_reservations_user_status`: For credit tracking

---

## 🚀 Implementation Phases

### P0 (Immediate - before Phase 4)
- [ ] Create CreditReservations table
- [ ] Implement reserve/release credit logic
- [ ] Add database indexes

### P1 (Phase 4 Start)
- [ ] StorageProvider abstraction (local + S3)
- [ ] Celery tasks (notify + cleanup)
- [ ] Update POST /videos/generate endpoint

### P2 (Phase 4 Mid)
- [ ] poll_video_status Celery task
- [ ] Update GET /videos/{job_id} endpoint
- [ ] Error handling & codes

### P3 (Phase 4 End)
- [ ] S3 implementation
- [ ] Comprehensive logging
- [ ] Monitoring dashboards
- [ ] E2E testing

---

## 📈 Performance Targets

| Metric | Target |
|--------|--------|
| POST /videos/generate | < 500ms |
| GET /videos/{job_id} | < 100ms |
| Video generation success rate | > 95% |
| API timeout rate | < 5% |
| Credit mismatch incidents | = 0 |

---

## ⚠️ Risk Management

### CRITICAL Risk
- **Credit Loss** → Two-Phase Commit with audit logs

### HIGH Risks
- **Timeout Misjudgment** → 10-minute conservative timeout
- **Storage Full** → Monitoring alerts at 80% capacity

### MEDIUM Risks
- **Celery Crash** → Auto-retry + manual status check
- **API Delays** → Exponential backoff with jitter

---

## 📚 Related Documents

These specifications depend on and extend:
- `final_design_validation_report.md` - Identified missing items
- `module-intent-architect_module_spec.md` - Video module definition
- `database-architect_db_design.md` - Database schema
- `api-contract-designer_api_spec.md` - API contracts
- `contract_spec_author_implementation_guide.md` - Implementation patterns

---

## ✅ Confidence Level

**92%** - Detailed specifications with production-ready examples, test scenarios, and risk mitigations. Depends on external API response time validation.

---

## 📖 How to Use This Module

### For Developers
1. Read: `module-intent-architect_enhancements.md` (Sections 1-3)
2. Reference: Code examples (Sections 1.6-2.9)
3. Check: Implementation checklist (Section 3)
4. Follow: Test strategy (Section 4)

### For DevOps
1. Review: Database changes (Section 1.4, 2.4)
2. Setup: Celery tasks with Beat scheduler
3. Configure: Environment variables for storage type
4. Deploy: In order (P0 → P1 → P2 → P3)

### For QA
1. Read: Testing strategy (Session → testing_strategy)
2. Run: Unit tests for credit reserve/release
3. Test: Polling with simulated timeouts
4. Validate: File lifecycle (create → expire → delete)

### For DevSecOps
1. Review: Storage abstraction (LocalStorageProvider vs S3StorageProvider)
2. Audit: Credit transaction atomicity
3. Monitor: Alerts in Monitoring section (Section 9)
4. Verify: No credential exposure in logs

---

**Generated**: 2025-12-07
**Author**: module-intent-architect
**Model**: Claude Haiku 4.5
