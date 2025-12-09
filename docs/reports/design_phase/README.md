# Veo Server 데이터베이스 설계 패키지

## 📌 개요

Google Veo, OpenAI Sora 등 비디오 생성 API를 연동한 RESTful API 서버의 **완전한 PostgreSQL 데이터베이스 설계**입니다.

### 핵심 특징
✅ **9개 테이블** - 사용자, 크레딧, 결제, 비디오 작업, AI 모델 관리  
✅ **보안 우선** - PII 암호화, 감사 로그, 역할 기반 접근 제어  
✅ **성능 최적화** - 인덱싱 전략, 파티셔닝 준비, 동시성 제어  
✅ **확장성** - 새 AI 모델 추가, 프리미엄 사용자, 팀/조직 관리  
✅ **ACID 보증** - 트랜잭션 무결성, 크레딧 시스템 안전성  

---

## 📦 산출물 (4개 파일)

### 1. 📖 database-architect_db_design.md (1,051줄)
**완전한 데이터베이스 설계 문서**

#### 포함 내용:
- **테이블 정의** (9개): 필드, 타입, 제약조건, 인덱스 상세 설명
- **ERD 다이어그램**: 테이블 간 관계 (텍스트 기반)
- **동시성 제어**: 크레딧 차감 원자성, 비디오 작업 멱등성
- **보안 설계**: PII 보호, RBAC, 감사 로그 트리거
- **성능 최적화**: 인덱싱 전략, 쿼리 최적화 패턴
- **파티셔닝**: 월별 파티션 구현 가이드
- **마이그레이션**: 4단계 진행 계획
- **백업/복구**: 일일 백업, WAL 아카이브, PITR
- **확장 시나리오**: 새 모델, 프리미엄 사용자, 팀 관리
- **쿼리 패턴**: 로그인, 크레딧 차감, 작업 조회 등 5가지

#### 사용 대상:
- 데이터베이스 설계자
- 백엔드 개발자
- 데이터베이스 관리자

---

### 2. 🔨 schema_init.sql (366줄)
**즉시 실행 가능한 PostgreSQL 초기화 스크립트**

#### 포함 기능:
```sql
-- 1. 확장 활성화
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 2. 9개 테이블 생성 (모든 제약조건, 인덱스 포함)
CREATE TABLE users (...)
CREATE TABLE credits (...)
... (7개 추가 테이블)

-- 3. 트리거 함수 (auto-update timestamp)
CREATE TRIGGER users_update_updated_at ...

-- 4. 테스트 데이터 (API 모델 2개)
INSERT INTO api_models (...)
```

#### 빠른 시작:
```bash
# PostgreSQL 생성
createdb veo_db

# 스키마 초기화 (5분)
psql -U postgres -d veo_db -f schema_init.sql

# 검증
psql -U postgres -d veo_db -c "SELECT COUNT(*) FROM users;"
```

#### 사용 대상:
- DevOps / 인프라 엔지니어
- 로컬 개발 환경 셋업
- CI/CD 파이프라인

---

### 3. 🔄 alembic_migration_template.py (212줄)
**Alembic 마이그레이션 템플릿**

#### 포함 내용:
```python
-- 1. CREATE TABLE 예제
def upgrade():
    op.create_table('users', [...])
    op.create_index('idx_users_email', ...)
    
def downgrade():
    op.drop_table('users')

-- 2. ADD COLUMN 예제
ALTER TABLE users ADD COLUMN tier VARCHAR(20)

-- 3. Best Practices
- 한 번에 1개 테이블/기능만
- upgrade()와 downgrade() 모두 작성
- 테스트 후 커밋
```

#### 사용 대상:
- Python/FastAPI 개발자
- 마이그레이션 자동화 필요
- SQLAlchemy ORM 사용자

#### 명령어:
```bash
# 마이그레이션 파일 생성
alembic revision --autogenerate -m "description"

# 적용
alembic upgrade head

# 롤백
alembic downgrade -1
```

---

### 4. 📋 SUMMARY.md (374줄)
**실행 가능한 요약 및 빠른 참조**

#### 포함 내용:
- 테이블 구조 (9개)
- 설계 핵심 원칙 5가지
- 주요 설계 결정 (크레딧, 작업, 거래)
- 보안 고려사항
- 동시성 제어 패턴
- 성능 최적화 팁
- 확장 시나리오 3가지
- 초기화 체크리스트
- 유용한 PostgreSQL 명령어

#### 사용 대상:
- 프로젝트 리더
- 개발팀 온보딩
- 빠른 레퍼런스

---

### 5. 🔒 security-guardian_security_design.md (1,941줄, 자동 생성)
**보안 아키텍처 및 위협 분석**

#### 포함 내용:
- 보안 위협 분석
- 완화 전략
- 암호화 구현
- 감사 및 모니터링
- 규정 준수
- 보안 체크리스트

---

## 🎯 핵심 테이블 (9개)

| # | 테이블 | 목적 | 특징 |
|---|--------|------|------|
| 1 | **users** | 회원 정보 | UUID PK, 소프트 삭제 |
| 2 | **user_roles** | 권한 관리 | 향후 다중 역할 확장 |
| 3 | **credits** | 크레딧 잔액 | 원자적 업데이트, 예약금 관리 |
| 4 | **transactions** | 거래 내역 | 불변 로그, 규정 준수 |
| 5 | **payments** | 결제 정보 | 외부 API 통합 |
| 6 | **api_models** | AI 모델 메타 | 동적 모델 추가 지원 |
| 7 | **video_jobs** | 비디오 작업 | 비동기 추적, 파티션 준비 |
| 8 | **audit_logs** | 감시 로그 | 관리자 활동 추적 |
| 9 | **system_logs** | 시스템 로그 | API 성능 모니터링 |

---

## 🚀 빠른 시작 (15분)

### 1단계: 스키마 생성 (5분)
```bash
psql -U postgres -d veo_db -f schema_init.sql
```

### 2단계: 테스트 데이터 입력 (3분)
```bash
psql -U postgres -d veo_db << SQL
INSERT INTO users (email, password_hash, username, role, status, email_verified)
VALUES ('test@example.com', 'bcrypt_hash', 'testuser', 'user', 'active', TRUE);

INSERT INTO credits (user_id, total_balance, available_balance)
SELECT id, 100000, 100000 FROM users WHERE email = 'test@example.com';
SQL
```

### 3단계: 검증 (2분)
```bash
psql -U postgres -d veo_db << SQL
SELECT u.id, u.email, c.available_balance 
FROM users u 
JOIN credits c ON u.id = c.user_id;
SQL
```

---

## 💡 주요 설계 결정

### 1. 크레딧 시스템 (동시성 안전)
```
총 크레딧 = 사용 가능 + 예약금
```
- 센트 단위 저장 (부동소수점 오류 방지)
- 행 잠금으로 오버드래프트 방지
- 예약금과 실제 사용 분리

### 2. 거래 기록 (불변성)
- 모든 크레딧 변동 기록
- 레코드 수정/삭제 불가
- 규정 준수 + 감사 추적

### 3. 비디오 작업 (비동기)
- `external_job_id`: 외부 API 추적
- `status`: 6가지 상태 관리
- 멱등성 확보 (중복 요청 안전)

### 4. 인덱싱 (필요시만)
- 로그인: `idx_users_email`
- 크레딧 조회: `idx_credits_available_balance`
- 작업 목록: `idx_video_jobs_user_status`
- **원칙**: 성능 문제 후 추가 (과도한 인덱싱 방지)

### 5. 확장성 (최소 변경)
- 새 AI 모델: `INSERT` 만 (코드 변경 없음)
- 프리미엄: `ALTER TABLE` 1개 (마이그레이션 1개)
- 팀 관리: 새 테이블 3개 (기존 테이블 수정 없음)

---

## 🔒 보안 특징

✅ **암호화**
- 비밀번호: bcrypt (단방향)
- phone: pgcrypto (선택사항)
- 모든 연결: SSL/TLS 필수

✅ **접근 제어**
- 역할 기반 (user, admin)
- PostgreSQL 롤로 시행
- 최소 권한 원칙

✅ **감사**
- 모든 관리자 활동 기록
- 변경 전/후 데이터 저장
- IP, User-Agent 추적

✅ **제약조건**
- CHECK: status, role, 크레딧 값
- UNIQUE: email, username
- FOREIGN KEY: 참조 무결성

---

## 📊 성능 최적화

### 인덱스 전략
```sql
-- 필수
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_credits_user_id ON credits(user_id);

-- 선택 (필요시)
CREATE INDEX CONCURRENTLY idx_video_jobs_month ON video_jobs(month_created);
```

### 쿼리 최적화
```sql
-- ❌ 나쁨: 함수 사용
WHERE DATE(created_at) = '2025-11-26'

-- ✅ 좋음: 범위 쿼리
WHERE created_at >= '2025-11-26' AND created_at < '2025-11-27'
```

### 파티셔닝 (미래)
- 현재: 단일 테이블 (간단)
- 1년 후: 월별 파티션 (거래량 증가 시)
- `month_created` 컬럼 준비됨

---

## 🔄 마이그레이션 전략

### Phase 1: 초기 배포
```bash
psql veo_db < schema_init.sql
```

### Phase 2: Alembic 도입
```bash
alembic init alembic
alembic stamp head
```

### Phase 3: 점진적 변경
```bash
alembic revision --autogenerate -m "add_user_tier"
alembic upgrade head
```

### 원칙
- ✓ 작고, 역가능하며, 테스트된 변경
- ✓ 한 번에 1개 기능만
- ✓ downgrade() 로직 필수
- ✗ 여러 변경을 1개 마이그레이션에 섞기 금지

---

## 💾 백업 전략

### 일일 백업 (CRON)
```bash
0 0 * * * pg_dump veo_db | gzip > /backup/veo_db_$(date +%Y%m%d).sql.gz
```

### WAL 아카이브 (선택사항)
```ini
archive_mode = on
archive_command = 'cp %p /backup/wal/%f'
```

### 복구 테스트 (분기별)
1. 복구본 생성
2. `SELECT COUNT(*)`로 행 수 검증
3. `REINDEX`로 무결성 확인

---

## 📋 배포 체크리스트

### 프로덕션 배포 전
- [ ] PostgreSQL 14+ 설치
- [ ] `schema_init.sql` 실행 완료
- [ ] SSL/TLS 인증서 설정
- [ ] 백업 정책 수립
- [ ] 롤 및 권한 설정
- [ ] 모니터링 대시보드 준비

### 정기 유지보수
- [ ] 월 1회: `VACUUM ANALYZE`
- [ ] 분기 1회: 백업 복구 테스트
- [ ] 분기 1회: 느린 쿼리 분석

---

## 📚 읽는 순서

### 신규 개발자
1. **SUMMARY.md** (5분) - 전체 그림
2. **database-architect_db_design.md** (15분) - 테이블 상세
3. **schema_init.sql** (5분) - 실제 SQL

### 데이터베이스 관리자
1. **database-architect_db_design.md** - 설계 철학
2. **보안** 섹션 - 보안 설정
3. **마이그레이션** 섹션 - 변경 절차

### DevOps 엔지니어
1. **schema_init.sql** - 초기화
2. **마이그레이션 전략** - CI/CD 연동
3. **백업 전략** - 운영 절차

---

## 🔗 관련 자료

### 설계 원칙
- 📖 `@ai_context/DATABASE_PHILOSOPHY.md` - 데이터베이스 철학
- 📖 `@ai_context/IMPLEMENTATION_PHILOSOPHY.md` - 구현 철학

### 추가 문서 (향후 작성)
- API Contract Design - REST API 엔드포인트
- Security Guidelines - 상세 보안 가이드
- Monitoring Guide - 성능 모니터링
- Disaster Recovery - 장애 복구 절차

---

## 🤔 자주 묻는 질문

**Q: 왜 UUID를 사용하나?**
A: 분산 시스템에서 ID 충돌 방지, 예측 불가능 (보안), 샤딩에 유리.

**Q: 센트 단위 저장 이유?**
A: 부동소수점 연산 오류 방지. 예: $10.50 = 1050 센트.

**Q: 크레딧과 거래 테이블 구분 이유?**
A: 크레딧은 현재 잔액, 거래는 이력 추적. 두 관점 모두 필요.

**Q: 파티셔닝은 지금 하나?**
A: 아니요. 단순성 우선. 거래 데이터 증가 후 도입.

**Q: 암호화는 필수?**
A: password_hash는 필수. phone은 규정에 따라 선택.

---

## 📞 지원

### 설계 변경 필요 시
1. 해당 섹션 검토 (`database-architect_db_design.md`)
2. 마이그레이션 영향 검토
3. 기존 데이터 호환성 확인

### 성능 문제 발생 시
1. `EXPLAIN ANALYZE` 실행
2. 느린 쿼리 식별
3. 필요시 인덱스 추가 (측정 기반)

---

## 📄 라이선스 및 버전

- **버전**: 1.0
- **작성일**: 2025-11-26
- **상태**: 설계 완료, 즉시 구현 가능
- **PostgreSQL**: 14+
- **Python**: 3.8+ (Alembic용)

---

**마지막 업데이트**: 2025-11-26  
**설계자**: Database Architect
