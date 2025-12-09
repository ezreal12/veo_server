# VEO Server Master Implementation Roadmap

> **For Claude:** This is the master plan for completing VEO Server from 35% to 100% completion.
>
> Use `superpowers:executing-plans` for phase-by-phase execution or `dispatching-parallel-agents` for parallel phases.

**Goal:** Complete VEO Server implementation including API Server (100%) and Admin Site (100%) through systematic, test-driven development.

**Current Status:** 35% complete (Core 100%, Utils 100%, Tests infra 100%, Models/Schemas/Services/API 0%)

**Architecture:** Layered architecture with Models → Schemas → Services → API Routes. Admin Site as parallel subsystem with same layering.

**Tech Stack:** FastAPI, SQLAlchemy async, PostgreSQL, Pydantic v2, JWT, pytest

---

## 📊 Project Completion Status

```
Current: ████████░░░░░░░░░░░░ 35% (2,076/5,900 lines)

Breakdown:
├─ Core Infrastructure    ████████████████████ 100% (Complete)
├─ Utils                  ████████████████████ 100% (Complete)
├─ Test Infrastructure    ████████████████████ 100% (Complete - conftest.py)
├─ Database Models        ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 800 lines)
├─ Pydantic Schemas       ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 600 lines)
├─ Service Layer          ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 1,200 lines)
├─ API Routes             ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 900 lines)
├─ Frontend               ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 1,500 lines)
├─ Admin Backend          ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 800 lines)
└─ Admin Frontend         ░░░░░░░░░░░░░░░░░░░░ 0% (Needed: 1,100 lines)

Total Remaining: ~6,900 lines across 8 components
```

---

## 🎯 Implementation Phases Overview

### Phase Structure
- **Phase 1**: Database Models (Sequential - no dependencies to work in parallel)
- **Phase 2**: Pydantic Schemas (Can parallel, but depends on Models)
- **Phase 3**: Service Layer (Can parallel by domain)
- **Phase 4**: API Routes (Can parallel by endpoint group)
- **Phase 5**: Integration Tests (Sequential - depends on all above)
- **Phase 6**: Admin Backend (Parallel to main API, sequential internally)
- **Phase 7**: Admin Frontend (Parallel to backend, depends on Admin API)
- **Phase 8**: E2E Tests & Deployment (Final - everything complete)

### Parallel Opportunities

```
Timeline with Parallelization:
┌─────────────────────────────────────────────────┐
│ Phase 1: Models (Sequential)          [2 weeks] │
├─────────────────────────────────────────────────┤
│                                                 │
│ Phase 2A: Main Schemas ┐                       │
│ Phase 2B: Admin Schemas ┼─ [Parallel] [1 week] │
│           Agent 1 & 2  ┘                       │
├─────────────────────────────────────────────────┤
│                                                 │
│ Phase 3A: Main Services ┐                      │
│ Phase 3B: Admin Services ┼─ [Parallel] [2 weeks]│
│           Agent 1 & 2  ┘                       │
├─────────────────────────────────────────────────┤
│                                                 │
│ Phase 4A: Main API Routes ┐                    │
│ Phase 4B: Admin API Routes ┼─ [Parallel] [1 week]│
│           Agent 1 & 2  ┘                       │
├─────────────────────────────────────────────────┤
│ Phase 5: Integration Tests           [1 week]  │
├─────────────────────────────────────────────────┤
│                                                 │
│ Phase 6: Frontend ┐                            │
│ Phase 7: Admin Frontend ┼─ [Parallel] [3 weeks]│
│           Agent 1 & 2  ┘                       │
├─────────────────────────────────────────────────┤
│ Phase 8: E2E Tests & Deployment      [1 week]  │
└─────────────────────────────────────────────────┘

Total Timeline: ~12 weeks with optimal parallelization
```

---

## 📋 Detailed Phase Breakdown

### Phase 1: Database Models (Sequential)
**Duration:** 2 weeks | **Tasks:** 11
**Description:** Implement all database models for both main API and Admin Site

**Models to Implement:**
1. User (extends from core)
2. VideoGeneration
3. Payment
4. Credit
5. CreditAdjustment (Admin)
6. PaymentRefund (Admin)
7. AuditLog (Admin)
8. AdminSession (Admin)
9. EmailLog (Notification)
10. VideoTemplate (Future)
11. ApiKey (Future)

**Key Constraints:**
- All models must use async SQLAlchemy
- All timestamps: created_at, updated_at with UTC
- All IDs: UUID primary key
- Include proper indexes for queries
- Version column for optimistic locking on concurrent updates

**Dependencies:** None (only depends on Core infrastructure which is complete)

**Detailed Plan:** See `docs/plans/phase-1-models.md` (to be created)

---

### Phase 2: Pydantic Schemas (Parallel: 2 agents)
**Duration:** 1 week | **Tasks:** 16 total (8 per agent)
**Description:** Create Pydantic v2 schemas for request/response validation

**Agent 1: Main API Schemas (8 schemas)**
- User schemas (Create, Update, Response, List)
- Video schemas (Create, List, Response)
- Payment schemas (Create, List)
- Credit schemas (Check, List)

**Agent 2: Admin API Schemas (8 schemas)**
- Admin User schemas (Update, Detail, List)
- Admin Credit schemas (Adjustment)
- Admin Payment schemas (Refund, List)
- Admin Audit schemas (List, Filter)
- Admin Stats schemas (Response)

**Key Constraints:**
- Use Pydantic Field for validation
- Config: from_attributes = True (for SQLAlchemy)
- Exclude sensitive fields (password, tokens)
- Include ISO 8601 dates

**Dependencies:** Phase 1 Models complete

**Detailed Plan:** See `docs/plans/phase-2-schemas.md` (to be created)

---

### Phase 3: Service Layer (Parallel: 2 agents)
**Duration:** 2 weeks | **Tasks:** 20 total (10 per agent)
**Description:** Implement business logic services

**Agent 1: Main Services (5 services, 10 methods)**
1. AuthService - User registration, login, token refresh
2. UserService - Get profile, update settings, list users (admin)
3. PaymentService - Create payment, get history
4. VideoService - Create job, get status, list videos
5. CreditService - Check balance, deduct, add credits

**Agent 2: Admin Services (5 services, 10 methods)**
1. AdminUserService - Manage users, suspend/delete
2. AdminCreditService - Adjust credits with audit
3. AdminPaymentService - Process refunds, view payments
4. AdminAuditService - Log actions, list audit logs
5. AdminStatsService - Get KPIs, generate reports

**Key Constraints:**
- Use dependency injection for database access
- All operations must be atomic
- Include proper error handling (raise VeoException subclasses)
- All writes must create audit logs

**Dependencies:** Phase 2 Schemas complete

**Detailed Plan:** See `docs/plans/phase-3-services.md` (to be created)

---

### Phase 4: API Routes (Parallel: 2 agents)
**Duration:** 1 week | **Tasks:** 18 total (9 per agent)
**Description:** Create FastAPI endpoints

**Agent 1: Main API Routes (9 endpoints)**
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- GET /api/v1/users/profile
- PATCH /api/v1/users/profile
- POST /api/v1/payments
- GET /api/v1/videos
- POST /api/v1/videos
- GET /api/v1/credits/balance

**Agent 2: Admin API Routes (9 endpoints)**
- GET /api/v1/admin/users?page=1&role=user
- GET /api/v1/admin/users/{user_id}
- PATCH /api/v1/admin/users/{user_id}
- DELETE /api/v1/admin/users/{user_id}
- POST /api/v1/admin/credits/adjust
- GET /api/v1/admin/payments?status=completed
- POST /api/v1/admin/payments/{payment_id}/refund
- GET /api/v1/admin/audit-logs
- GET /api/v1/admin/statistics

**Key Constraints:**
- Include rate limiting decorators
- Include RBAC checks via dependencies
- Return proper error responses
- Include request/response logging

**Dependencies:** Phase 3 Services complete

**Detailed Plan:** See `docs/plans/phase-4-api-routes.md` (to be created)

---

### Phase 5: Integration Tests
**Duration:** 1 week | **Tasks:** 12
**Description:** Write integration tests for all API endpoints

**Test Coverage:**
- Auth flow (5 tests)
- User management (5 tests)
- Payment flow (4 tests)
- Video operations (4 tests)
- Credit system (4 tests)
- Admin endpoints (8 tests)
- Error handling (4 tests)

**Total:** 34 integration tests

**Key Constraints:**
- Use TestClient from conftest.py
- Use frozen_time for time-dependent tests
- Mock external APIs (Stripe, Google Veo)
- Test both success and error paths

**Dependencies:** Phase 4 API Routes complete

**Detailed Plan:** See `docs/plans/phase-5-integration-tests.md` (to be created)

---

### Phase 6: Admin Backend (Parallel with Phase 5)
**Duration:** 2 weeks | **Tasks:** 8
**Description:** Implement Admin-specific services and routes

**Components:**
1. AdminSession model and service
2. Admin authentication & RBAC middleware
3. Admin user management service
4. Admin credit adjustment with audit
5. Admin payment refund processing
6. Admin audit log querying
7. Admin statistics aggregation
8. Admin routes + integration tests

**Key Constraints:**
- All admin actions must be logged to AuditLog
- 10-minute session timeout with IP validation
- All admin operations must include reason/notes
- Rate limiting: 50 req/min (vs 100 for users)

**Dependencies:** Phases 1-4 complete, but can start after Phase 3 Services

**Detailed Plan:** See `docs/plans/phase-6-admin-backend.md` (to be created)

---

### Phase 7: Admin Frontend (Parallel with Phase 5-6)
**Duration:** 3 weeks | **Tasks:** 15
**Description:** Build admin dashboard UI

**Pages:**
1. Admin Login (/admin/login)
2. Dashboard (/admin/dashboard)
3. User Management (/admin/users)
4. Credit Management (/admin/credits)
5. Payment Management (/admin/payments)
6. Audit Logs (/admin/audit-logs)
7. Statistics (/admin/statistics)

**Tech Stack:** Next.js, TypeScript, shadcn/ui, TanStack Query

**Key Constraints:**
- Mobile responsive
- Real-time data updates for critical operations
- Export functionality for reports
- Dark mode support

**Dependencies:** Admin Backend API endpoints complete

**Detailed Plan:** See `docs/plans/phase-7-admin-frontend.md` (to be created)

---

### Phase 8: E2E Tests & Deployment
**Duration:** 1 week | **Tasks:** 6
**Description:** Complete end-to-end testing and deployment

**Components:**
1. E2E user flow tests (Playwright)
2. E2E admin flow tests (Playwright)
3. Load testing (k6)
4. Security testing
5. Database migration testing
6. Deployment checklist & documentation

**Key Constraints:**
- All E2E tests must pass in staging environment
- Load test: handle 1000 concurrent users
- Security: OWASP Top 10 validation

**Dependencies:** All phases complete

**Detailed Plan:** See `docs/plans/phase-8-e2e-deployment.md` (to be created)

---

## 🔄 Execution Strategy

### Option A: Subagent-Driven Sequential
```
Phase 1 (Agent 1) → Phase 2 (Agents 1&2 parallel)
→ Phase 3 (Agents 1&2 parallel) → Phase 4 (Agents 1&2 parallel)
→ Phase 5&6 (Agents 1&2 parallel) → Phase 7 (Agents 1&2 parallel)
→ Phase 8 (All agents)
```

**Use:** `superpowers:subagent-driven-development`
**Duration:** ~12 weeks
**Advantage:** Natural sequential flow, good for dependencies
**Disadvantage:** Slower overall time

### Option B: Dispatching Parallel Agents
```
Phase 1 (Agent 1 sequential) → Phases 2+3+4 (Agents 2&3 parallel)
→ Phases 5+6 (Agents 2&3 parallel) → Phases 7 (Agents 2&3 parallel)
→ Phase 8 (All agents)
```

**Use:** `superpowers:dispatching-parallel-agents`
**Duration:** ~8-9 weeks
**Advantage:** Faster completion, 25-30% time savings
**Disadvantage:** More complex dependency management

### Option C: Hybrid (Recommended)
```
Phase 1: Sequential (2 weeks)
Phases 2-4: 3 parallel agents (4 weeks total)
Phases 5-7: 2 parallel agents (4 weeks)
Phase 8: Sequential (1 week)
```

**Use:** `superpowers:dispatching-parallel-agents` + `subagent-driven-development`
**Duration:** ~11 weeks
**Advantage:** Balanced parallelization with clarity

---

## 📝 Detailed Task Breakdown

### Phase 1: Database Models - Detailed Tasks

#### Task 1.1: User Model Extension
- **File:** `app/models/user.py`
- **Content:** Extend base User model with status, last_login_at, email_verified_at
- **Tests:** 4 tests (initialization, attributes, relationships)
- **Time:** 30 min

#### Task 1.2: Payment Model
- **File:** `app/models/payment.py`
- **Content:** Create Payment model with Stripe integration fields
- **Tests:** 4 tests
- **Time:** 30 min

#### Task 1.3: VideoGeneration Model
- **File:** `app/models/video.py`
- **Content:** Create VideoGeneration model with status tracking
- **Tests:** 4 tests
- **Time:** 30 min

#### Task 1.4: Credit Models
- **Files:** `app/models/credit.py`, `app/models/credit_adjustment.py`
- **Content:** Credit and CreditAdjustment models with audit trail
- **Tests:** 8 tests
- **Time:** 1 hour

#### Task 1.5: Admin Models
- **Files:** `app/models/audit_log.py`, `app/models/admin_session.py`
- **Content:** Audit logging and admin session models
- **Tests:** 6 tests
- **Time:** 45 min

#### Task 1.6-1.11: Support Models
- EmailLog, VideoTemplate, ApiKey (future), indexes
- **Time:** 2 hours total

---

## 🚀 Recommended Next Steps

### Immediate (Session 1)
1. ✅ Complete brainstorming & design (THIS SESSION)
2. ✅ Write Master Implementation Roadmap (THIS SESSION)
3. Execute Phase 1: Database Models (Subagent-driven)

### Week 2
4. Execute Phase 2: Pydantic Schemas (Dispatching parallel agents)
5. Execute Phase 3: Services (Dispatching parallel agents)

### Week 3
6. Execute Phase 4: API Routes (Dispatching parallel agents)
7. Execute Phase 5: Integration Tests

### Week 4+
8. Execute Phase 6: Admin Backend (Parallel)
9. Execute Phase 7: Admin Frontend (Parallel)
10. Execute Phase 8: E2E Tests & Deployment

---

## 📊 Effort Estimation

```
Phase 1: Models           2 weeks   1 agent
Phase 2: Schemas          1 week    2 agents (parallel)
Phase 3: Services         2 weeks   2 agents (parallel)
Phase 4: API Routes       1 week    2 agents (parallel)
Phase 5: Integration Tests 1 week   2 agents (parallel)
Phase 6: Admin Backend    2 weeks   1-2 agents (parallel with Phase 5)
Phase 7: Admin Frontend   3 weeks   2 agents (parallel with Phase 6)
Phase 8: E2E & Deploy     1 week    2 agents

Total: 13 weeks (100% sequential)
Total: 8-9 weeks (optimal parallelization)
Recommended: 11 weeks (hybrid approach)
```

---

## ✅ Success Criteria

- [ ] All 8 Phases complete
- [ ] 150+ unit tests passing (all existing + new)
- [ ] 34+ integration tests passing
- [ ] 20+ E2E tests passing
- [ ] Code coverage: 85%+
- [ ] All OWASP Top 10 security checks passing
- [ ] Load test: 1000 concurrent users handling
- [ ] Zero critical bugs in staging
- [ ] Complete documentation + deployment guide

---

## 📚 Related Documents

- `docs/reports/PROJECT_ARCHITECTURE_AND_STATUS.md` - Full project analysis
- `docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md` - Admin site spec
- `docs/plans/phase-1-models.md` - (To be created)
- `docs/plans/phase-2-schemas.md` - (To be created)
- `docs/plans/phase-3-services.md` - (To be created)
- `docs/plans/phase-4-api-routes.md` - (To be created)
- `docs/plans/phase-5-integration-tests.md` - (To be created)
- `docs/plans/phase-6-admin-backend.md` - (To be created)
- `docs/plans/phase-7-admin-frontend.md` - (To be created)
- `docs/plans/phase-8-e2e-deployment.md` - (To be created)

---

**Document Created:** 2025-12-09
**Last Updated:** 2025-12-09
**Status:** ✅ Master Plan Complete - Ready for Phase-by-Phase Execution
