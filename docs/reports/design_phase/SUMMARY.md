# Veo Server 데이터베이스 설계 - 산출물 요약

## 📦 제출된 산출물

### 1. **database-architect_db_design.md** (주 문서)
   - **내용**: 완전한 데이터베이스 설계 문서
   - **크기**: ~2000줄
   - **범위**:
     - 9개 테이블의 상세 정의 (필드, 타입, 제약, 인덱스)
     - ERD (텍스트 기반) 다이어그램
     - 테이블 간 관계 설명
     - 주요 쿼리 패턴 (5가지)
     - 동시성 제어 메커니즘 (크레딧 차감, 비디오 작업)
     - 보안 설계 (PII 보호, RBAC, 감사 로그)
     - 성능 최적화 전략 (인덱싱, 파티셔닝)
     - 마이그레이션 전략 (4단계)
     - 백업/복구 전략
     - 확장 시나리오 3가지

### 2. **schema_init.sql**
   - **내용**: PostgreSQL 14+ 호환 초기 스키마
   - **기능**:
     - 모든 9개 테이블 생성 (DROP 명령 불필요)
     - 전체 인덱스 생성
     - 트리거 함수 (auto-update timestamp)
     - 테스트 데이터 (API 모델 2개)
   - **사용법**: `psql veo_db < schema_init.sql`

### 3. **alembic_migration_template.py**
   - **내용**: Alembic 마이그레이션 템플릿
   - **포함**:
     - 마이그레이션 기본 구조
     - 3가지 예제 (CREATE TABLE, ADD COLUMN 등)
     - Best Practices 가이드
     - 주의사항 (CAUTION)

---

## 🎯 설계 핵심

### 테이블 구조 (9개)

| # | 테이블 | 목적 | 주요 필드 |
|---|--------|------|---------|
| 1 | **users** | 회원 정보 | id, email, password_hash, role, status |
| 2 | **user_roles** | 권한 관리 (향후 확장) | user_id, role_name |
| 3 | **credits** | 크레딧 잔액 | user_id, total_balance, available_balance, reserved_balance |
| 4 | **transactions** | 거래 내역 (불변) | user_id, transaction_type, amount, reference_id |
| 5 | **payments** | 결제 정보 | user_id, amount_cents, status, external_payment_id |
| 6 | **api_models** | AI 모델 메타데이터 | provider, model_name, base_credits_per_minute |
| 7 | **video_jobs** | 비디오 생성 작업 | user_id, model_id, status, estimated_credits, external_job_id |
| 8 | **audit_logs** | 감시 로그 | actor_id, action, resource_type, old_values, new_values |
| 9 | **system_logs** | 시스템 로그 | endpoint, user_id, http_status, response_time_ms |

### 설계 원칙

1. **단순성**: 명확하고 이해하기 쉬운 구조
2. **ACID**: 트랜잭션 무결성 100% 보증
3. **확장성**: 새 모델 추가 시 최소 변경 (INSERT만)
4. **보안**: PII 암호화, 감사 로그, 역할 기반 접근
5. **성능**: 인덱싱 전략, 파티셔닝 준비

---

## 🔑 주요 설계 결정

### 1. 크레딧 시스템 설계

```
총 크레딧 = 사용 가능 크레딧 + 예약 크레딧
available_balance + reserved_balance = total_balance
```

**장점**:
- 동시성 안전 (행 잠금으로 오버드래프트 방지)
- 예약금 관리 가능
- 센트 단위 저장 (부동소수점 오류 없음)

### 2. 비디오 작업 추적

- `estimated_credits`: 사전 예약
- `actual_credits_used`: 최종 청구
- `external_job_id`: 비동기 작업 추적
- `status`: 6가지 상태 (pending → completed/failed)

### 3. 거래 기록 (불변성)

- 모든 크레딧 변동은 `transactions` 테이블에 기록
- 레코드 수정/삭제 불가 (CREATE만)
- 규정 준수 + 감사 추적 가능

### 4. 인덱싱 전략

| 테이블 | 인덱스 | 기준 |
|--------|--------|------|
| users | email, username | 로그인 (매번) |
| credits | available_balance | 크레딧 확인 |
| video_jobs | (user_id, status) | 사용자 작업 조회 |
| transactions | (user_id, created_at DESC) | 거래 내역 |

**원칙**: 성능 문제 발생 후 인덱스 추가 (과도한 인덱싱 방지)

### 5. 파티셔닝 준비

- `month_created` 컬럼 (GENERATED)
- 1년 후 대용량 거래 시 월별 파티션 도입
- 기존 코드 변경 없음

---

## 🔒 보안 고려사항

### 1. PII 보호
- 비밀번호: bcrypt 단방향 암호화
- phone 필드: pgcrypto 사용 가능
- 모든 연결: SSL/TLS 필수

### 2. 역할 기반 접근 (RBAC)
```sql
CREATE ROLE admin_user;
GRANT SELECT, UPDATE ON public.users TO admin_user;
```

### 3. 감사 로그
- 모든 관리자 활동 기록
- 변경 전/후 데이터 저장
- 사용자 IP, User-Agent 추적

### 4. 제약 조건
- CHECK: status, role, 크레딧 값
- UNIQUE: email, username, (user_id, role_name)
- FOREIGN KEY: 데이터 무결성

---

## ⚙️ 동시성 제어

### 크레딧 차감 (원자성 보증)

```sql
BEGIN TRANSACTION;
SELECT * FROM credits WHERE user_id = ? FOR UPDATE;  -- 행 잠금
-- 잔액 확인 후 UPDATE
COMMIT;
```

**결과**: 동시 요청도 안전하게 처리

### 비디오 작업 (멱등성)

```sql
UPDATE video_jobs
SET status = 'completed'
WHERE id = ? AND status NOT IN ('completed', 'failed');
```

**결과**: 중복 업데이트 자동 무시

---

## 📊 성능 최적화

### 1. 쿼리 최적화 패턴

```sql
-- ❌ 나쁨
WHERE DATE(created_at) = '2025-11-26'

-- ✅ 좋음
WHERE created_at >= '2025-11-26' AND created_at < '2025-11-27'
```

### 2. 인덱스 사용률 모니터링

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
```

### 3. 파티셔닝 타이밍

- **현재**: 단일 테이블 (간단함)
- **1년 후**: 월별 파티션 (거래량 증가 시)
- **자동화**: CRON으로 새 파티션 생성

---

## 🚀 확장 시나리오

### 시나리오 1: 새 AI 모델 추가 ✅ 즉시 지원
```sql
INSERT INTO api_models (provider, model_name, base_credits_per_minute)
VALUES ('anthropic', 'claude-video', 600);
```
→ 기존 코드 변경 없음

### 시나리오 2: 프리미엄 사용자 구분
```sql
ALTER TABLE users ADD COLUMN tier VARCHAR(20) DEFAULT 'free';
ALTER TABLE api_models ADD COLUMN min_tier VARCHAR(20);
```
→ 1 마이그레이션으로 구현

### 시나리오 3: 팀/조직 관리
```sql
CREATE TABLE organizations (...);
CREATE TABLE organization_members (...);
ALTER TABLE users ADD COLUMN primary_org_id UUID;
```
→ 새 테이블 3개 추가 (기존 테이블 수정 없음)

---

## 🔄 마이그레이션 전략

### Phase 1: 초기 배포
```bash
psql veo_db < schema_init.sql
```

### Phase 2: Alembic 도입 (선택사항)
```bash
alembic init alembic
# 기존 스키마를 baseline으로 설정
alembic stamp head
```

### Phase 3: 이후 변경사항
```bash
alembic revision --autogenerate -m "add_user_tier"
alembic upgrade head
```

### 마이그레이션 원칙
- ✓ 작고, 역가능하며, 테스트된 변경
- ✓ 한 번에 1개 테이블/기능만
- ✓ downgrade() 로직 필수 포함
- ✗ 여러 변경사항을 1개 마이그레이션에 섞기 금지

---

## 💾 백업 및 복구

### 일일 백업
```bash
0 0 * * * pg_dump veo_db | gzip > /backup/veo_db_$(date +%Y%m%d).sql.gz
```

### WAL 아카이브 (선택사항)
```ini
archive_mode = on
archive_command = 'cp %p /backup/wal/%f'
```

### 복구 테스트 (분기별)
1. 백업 복구본에 데이터 복원
2. `SELECT COUNT(*)` 검증
3. `REINDEX DATABASE`로 무결성 확인

---

## 📋 초기화 체크리스트

### 배포 전 ✓
- [ ] PostgreSQL 14+ 설치
- [ ] `schema_init.sql` 실행 완료
- [ ] SSL/TLS 인증서 설정
- [ ] 백업 정책 수립
- [ ] 롤 및 권한 설정
- [ ] 모니터링 대시보드 준비

### 운영 중 정기 작업
- [ ] 월 1회: `VACUUM ANALYZE`
- [ ] 분기 1회: 백업 복구 테스트
- [ ] 분기 1회: 느린 쿼리 분석 (pgBadger)

---

## 📚 관련 문서 (향후 작성)

1. **API Contract Design** - REST API 엔드포인트
2. **Security Guidelines** - 인증, 암호화, 감시
3. **Migration Guide** - 단계별 마이그레이션
4. **Monitoring Guide** - 성능 모니터링
5. **Disaster Recovery** - 장애 복구 절차

---

## 📞 지원

### 설계 변경 필요 시
1. 이 문서의 해당 섹션 검토
2. 마이그레이션 전략 참고
3. 기존 데이터와의 호환성 확인

### 성능 문제 발생 시
1. `EXPLAIN ANALYZE` 실행
2. 느린 쿼리 식별
3. 필요시 인덱스 추가 (측정 기반)

---

**최종 상태**: ✅ 설계 완료  
**작성일**: 2025-11-26  
**버전**: 1.0

---

## 빠른 시작

### 1. 스키마 생성 (5분)
```bash
psql -U postgres -d veo_db -f schema_init.sql
```

### 2. 초기 데이터 입력
```bash
# API 모델은 schema_init.sql에 포함됨
# 필요시 추가 모델 INSERT
psql -U postgres -d veo_db -c "
  INSERT INTO api_models (provider, model_name, display_name, base_credits_per_minute)
  VALUES ('anthropic', 'new-model', 'New Model', 700);
"
```

### 3. 테스트 사용자 생성
```bash
psql -U postgres -d veo_db << SQL
INSERT INTO users (email, password_hash, username, role, status, email_verified)
VALUES 
  ('test@example.com', 'bcrypt_hash_here', 'testuser', 'user', 'active', TRUE);

INSERT INTO credits (user_id, total_balance, available_balance)
SELECT id, 10000, 10000 FROM users WHERE email = 'test@example.com';
SQL
```

### 4. 쿼리 테스트
```bash
psql -U postgres -d veo_db << SQL
SELECT u.id, u.email, c.available_balance 
FROM users u 
JOIN credits c ON u.id = c.user_id 
WHERE u.status = 'active';
SQL
```

---

## 유용한 PostgreSQL 명령

```bash
# 데이터베이스 연결
psql -U postgres -d veo_db

# 테이블 목록
\dt

# 테이블 구조
\d users

# 인덱스 목록
\di

# 쿼리 실행 계획
EXPLAIN ANALYZE SELECT * FROM users WHERE email = 'test@example.com';

# 통계 수집
ANALYZE users;

# 테이블 크기
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables;
```

