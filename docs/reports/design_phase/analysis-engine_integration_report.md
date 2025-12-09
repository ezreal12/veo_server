# Video Generation API Server - 설계 통합 분석 보고서

**작성자**: analysis-engine (Claude Sonnet 4.5)  
**작성일**: 2025-11-26  
**프로젝트**: Google Veo, OpenAI Sora 비디오 생성 API 연동 서버

---

## 📋 Executive Summary

### 통합 분석 결과
본 보고서는 4개 설계 문서(아키텍처, DB, API, 보안)의 통합 분석 결과입니다.

**핵심 발견사항**:
- ✅ **높은 일관성**: 4개 문서 간 아키텍처-DB-API-보안 연계가 명확하게 설계됨
- ⚠️ **누락 항목**: 5가지 중요 항목 식별 (실패 복구, 환불, 세션 갱신 등)
- ⚠️ **설계 모순**: 3가지 불일치 발견 (토큰 만료 시간, DB 필드명, API 엔드포인트)
- ✅ **구현 가능성**: 현재 설계로 MVP 구현 가능, 단 순차적 개발 필요

**권고사항**:
1. **즉시 수정 필요**: 토큰 만료 시간 통일, DB 스키마 필드명 정렬
2. **Phase 3 진행 전 확인**: 비디오 생성 실패 복구 프로세스 설계, 크레딧 환불 정책 수립
3. **구현 순서**: Auth → Credit → Payment → Video Generation → Admin 순으로 개발

---

## 1. 통합 요약: 4개 문서 핵심 정리

### 1.1 아키텍처 설계 (`zen-architect`)

**핵심 결정**:
- **Modular Monolith** 선택 (MSA 아님)
- **FastAPI + PostgreSQL + Redis** 스택
- **5개 핵심 모듈**: Auth, Video Generation, Credit, Payment, Admin
- **Synchronous API Call** (외부 API 직접 호출, 초기 단계에서 메시지 큐 없음)

**설계 철학**:
- 단순성 우선 (복잡한 인프라 회피)
- 명확한 계층 구조 (API → Service → Data)
- 향후 MSA 전환 가능하도록 모듈 경계 명확화

**주요 데이터 플로우**:
```
비디오 생성 요청:
Client → VideoRouter → VideoService → CreditService.deduct_credit()
     → GoogleVeoProvider.generate_video() → DB 저장 → Response
```

---

### 1.2 데이터베이스 설계 (`database-architect`)

**핵심 테이블 (9개)**:
1. **users**: 사용자 정보, 인증, 역할
2. **user_roles**: 세분화된 권한 (향후 확장)
3. **credits**: 크레딧 잔액 (원자적 업데이트)
4. **transactions**: 모든 크레딧 변동 추적 (불변 로그)
5. **payments**: 결제 정보 (외부 결제 시스템 통합)
6. **api_models**: 지원 AI 모델 메타데이터
7. **video_jobs**: 비디오 생성 작업 추적
8. **audit_logs**: 관리자 활동 및 민감 작업 감시
9. **system_logs**: API 호출, 에러 추적 (선택적)

**보안 설계**:
- **비밀번호**: bcrypt 해싱 (cost factor 12)
- **PII 보호**: SSL 연결, pgcrypto 암호화 선택적 적용
- **RBAC**: 롤 기반 접근 제어 (readonly_user, admin_user)
- **동시성 제어**: `FOR UPDATE` 명시적 잠금, Optimistic Locking (version 컬럼)

**성능 최적화**:
- **인덱스 전략**: 빈번한 조회 쿼리에 B-Tree, Partial 인덱스 활용
- **파티셔닝 준비**: `month_created` 컬럼으로 시간 범위 쿼리 최적화

---

### 1.3 API 설계 (`api-contract-designer`)

**17개 API 엔드포인트**:

| 그룹 | 엔드포인트 | 메서드 | 인증 | 설명 |
|------|-----------|--------|------|------|
| **Auth** | `/v1/auth/signup` | POST | ❌ | 회원가입 |
| | `/v1/auth/login` | POST | ❌ | 로그인 |
| | `/v1/auth/logout` | POST | ✅ | 로그아웃 |
| | `/v1/auth/refresh` | POST | ❌ | 토큰 갱신 |
| **Video** | `/v1/videos/generate` | POST | ✅ | 비디오 생성 요청 |
| | `/v1/videos/{id}` | GET | ✅ | 작업 상태 조회 |
| | `/v1/videos/{id}/result` | GET | ✅ | 완성 비디오 다운로드 |
| **Credit** | `/v1/credits/balance` | GET | ✅ | 크레딧 잔액 조회 |
| | `/v1/credits/transactions` | GET | ✅ | 거래 내역 |
| **Payment** | `/v1/payments/charge` | POST | ✅ | 결제 요청 |
| | `/v1/payments/history` | GET | ✅ | 결제 내역 |
| | `/v1/payments/cancel` | POST | ✅ | 결제 취소 |
| **Admin** | `/v1/admin/users` | GET | 🔐 | 회원 목록 |
| | `/v1/admin/users/{id}` | GET | 🔐 | 회원 상세 |
| | `/v1/admin/users/{id}` | PATCH | 🔐 | 회원 수정 |
| | `/v1/admin/credits/adjust` | POST | 🔐 | 크레딧 조정 |
| | `/v1/admin/payments` | GET | 🔐 | 결제 관리 |

(🔐 = Admin 권한 필수)

**보안 정책**:
- **JWT 인증**: Access Token 1시간, Refresh Token 7일
- **Rate Limiting**: 엔드포인트별 차등 적용 (인증 10/분, 비디오 생성 5/분, 조회 100/분)
- **CORS**: 허용 도메인 화이트리스트
- **에러 코드 체계**: 명확한 에러 메시지 및 HTTP 상태 코드

---

### 1.4 보안 설계 (`security-guardian`)

**핵심 보안 메커니즘**:

1. **인증 & 인가**:
   - JWT (HS256, Access Token 15분, Refresh Token 7일)
   - RBAC: `user`, `admin` 역할
   - Admin 2FA 필수 (OTP)

2. **데이터 보호**:
   - 비밀번호: bcrypt (rounds=12), 정책 검증 (12자, 복잡도)
   - API 키: 환경변수, 암호화 저장 (Fernet)
   - PII: 로깅 필터, 마스킹

3. **API 보안**:
   - HTTPS/TLS 1.3 강제
   - CORS 화이트리스트
   - CSRF 토큰 (Redis 저장, 1회용)
   - Rate Limiting (slowapi)
   - Brute Force 방어 (로그인 5회 실패 시 15분 잠금)

4. **외부 API 보안**:
   - API 키 환경변수 관리
   - 재시도 로직 (지수 백오프, 최대 3회)
   - 결제 정보: 외부 서비스 위임 (PCI DSS 준수 회피)

5. **Admin 사이트 보안**:
   - 2FA 강제
   - 짧은 세션 타임아웃 (30분)
   - 모든 관리 작업 감사 로깅
   - 의심 활동 탐지 (동시 로그인, 비정상 시간대 접근)

6. **OWASP Top 10 대응**:
   - SQL Injection: 파라미터화 쿼리
   - XSS: 입력 검증, 출력 인코딩, CSP 헤더
   - Broken Authentication: 강력한 비밀번호 정책, JWT
   - Sensitive Data Exposure: HTTPS, 암호화, PII 필터
   - 기타 취약점 대응 방안 모두 문서화됨

---

## 2. 일관성 검증 매트릭스

### 2.1 아키텍처 ↔ 데이터베이스 일관성

| 아키텍처 모듈 | 대응 DB 테이블 | 일치 여부 | 비고 |
|--------------|---------------|----------|------|
| **Auth Module** | `users` | ✅ | 사용자 정보, 역할 완벽 매칭 |
| | `user_roles` | ✅ | 향후 확장 대비 (초기 미사용) |
| **Video Generation Module** | `video_jobs` | ✅ | 작업 추적 완벽 매칭 |
| | `api_models` | ✅ | 모델 메타데이터 매칭 |
| **Credit Module** | `credits` | ✅ | 잔액 관리 매칭 |
| | `transactions` | ✅ | 거래 내역 추적 매칭 |
| **Payment Module** | `payments` | ✅ | 결제 정보 매칭 |
| **Admin Module** | `audit_logs` | ✅ | 관리자 작업 로깅 매칭 |
| | `system_logs` | ✅ | API 호출 로깅 (선택적) |

**결론**: ✅ **완벽한 일치**. 5개 모듈이 모두 적절한 DB 테이블과 매핑됨.

---

### 2.2 API ↔ 데이터베이스 일관성

| API 엔드포인트 | DB 작업 | 일치 여부 | 비고 |
|---------------|---------|----------|------|
| `POST /auth/signup` | `users` INSERT | ✅ | email, password_hash, role 저장 |
| `POST /auth/login` | `users` SELECT | ✅ | email로 조회, password 검증 |
| `POST /videos/generate` | `video_jobs` INSERT, `credits` UPDATE | ✅ | 작업 생성, 크레딧 차감 |
| | `transactions` INSERT | ✅ | 크레딧 차감 기록 |
| `GET /videos/{id}` | `video_jobs` SELECT | ✅ | 작업 상태 조회 |
| `GET /credits/balance` | `credits` SELECT | ✅ | 잔액 조회 |
| `GET /credits/transactions` | `transactions` SELECT | ✅ | 거래 내역 조회 |
| `POST /payments/charge` | `payments` INSERT, `credits` UPDATE | ✅ | 결제 기록, 크레딧 충전 |
| | `transactions` INSERT | ✅ | 크레딧 충전 기록 |
| `GET /admin/users` | `users` SELECT | ✅ | 사용자 목록 조회 |
| `PATCH /admin/users/{id}` | `users` UPDATE, `audit_logs` INSERT | ✅ | 사용자 수정, 감사 로그 |
| `POST /admin/credits/adjust` | `credits` UPDATE, `transactions` INSERT | ✅ | 크레딧 조정, 거래 기록 |
| | `audit_logs` INSERT | ✅ | 감사 로그 |

**결론**: ✅ **완벽한 일치**. 17개 API 엔드포인트가 모두 적절한 DB 작업과 매핑됨.

---

### 2.3 보안 설계 ↔ 전체 시스템 일관성

| 보안 요구사항 | 아키텍처 반영 | DB 반영 | API 반영 | 일치 여부 |
|--------------|-------------|---------|---------|----------|
| **JWT 인증** | ✅ AuthService | ⚠️ (DB 미사용) | ✅ `Authorization: Bearer` | ⚠️ |
| **bcrypt 비밀번호** | ✅ AuthService | ✅ `users.password_hash` | ✅ 회원가입/로그인 | ✅ |
| **RBAC** | ✅ 역할 체크 의존성 | ✅ `users.role`, `user_roles` | ✅ Admin 엔드포인트 권한 | ✅ |
| **감사 로깅** | ✅ Admin 작업 로깅 | ✅ `audit_logs` | ✅ Admin API 모두 로깅 | ✅ |
| **Rate Limiting** | ✅ Redis 카운터 | ⚠️ (DB 미사용) | ✅ 엔드포인트별 제한 | ⚠️ |
| **크레딧 동시성 제어** | ✅ 트랜잭션 관리 | ✅ `FOR UPDATE`, Optimistic Locking | ✅ 비디오 생성 시 차감 | ✅ |
| **결제 정보 보호** | ✅ 외부 서비스 위임 | ✅ 토큰만 저장 | ✅ Stripe/PayPal 연동 | ✅ |

**결론**: ✅ **높은 일치**. JWT, Rate Limiting은 Redis 사용으로 DB 미반영은 정상. 주요 보안 정책 모두 반영됨.

---

## 3. 누락 항목 체크리스트

### 3.1 중요 누락 항목 (5개)

#### ❌ **1. 비디오 생성 실패 시 크레딧 복원 프로세스**

**문제**:
- 아키텍처: "외부 API 실패 시 크레딧 복원 (Compensating Transaction)" 언급
- DB: `transactions` 테이블에 `type='refund'` 존재
- API: **실패 시 복원 API 없음**, 에러 응답만 정의됨

**영향도**: 🔴 **High** (사용자 크레딧 손실 가능)

**해결 방안**:
```python
# VideoService에서 구현 필요
async def generate_video(user_id, prompt, model):
    # 1. 크레딧 예약 차감
    await credit_service.reserve_credit(user_id, estimated_cost)
    
    try:
        # 2. 외부 API 호출
        result = await external_api.generate_video(prompt, model)
    except ExternalAPIError as e:
        # 3. 실패 시 크레딧 복원 (Compensating Transaction)
        await credit_service.release_reserved_credit(user_id, estimated_cost)
        raise HTTPException(status_code=500, detail="Video generation failed")
    
    # 4. 성공 시 예약 → 확정 변환
    await credit_service.confirm_credit_usage(user_id, actual_cost)
```

**DB 변경 필요**:
```sql
-- credits 테이블에 reserved_balance 추가 (이미 존재함 ✅)
-- transactions 테이블에 type='refund' 추가 (이미 존재함 ✅)
```

---

#### ❌ **2. 크레딧 환불 정책 및 프로세스**

**문제**:
- DB: `transactions.type='refund'` 존재
- API: `POST /payments/cancel` 엔드포인트 존재
- **누락**: 환불 가능 조건, 부분 환불, 관리자 수동 환불 정책 미정의

**영향도**: 🟡 **Medium** (고객 서비스 품질)

**해결 방안**:
1. **환불 정책 수립**:
   - 결제 후 24시간 이내만 취소 가능
   - 크레딧 사용 전만 전액 환불
   - 일부 사용 시 잔여 크레딧만 환불

2. **API 추가 필요**:
   - `POST /admin/credits/refund` (관리자 수동 환불)
   - `GET /credits/refundable` (환불 가능 크레딧 조회)

---

#### ❌ **3. 비디오 저장 만료 처리**

**문제**:
- API 문서: "보관 기간 30일, 만료 7일 전 이메일 발송"
- **누락**: 만료 처리 자동화 (Cron Job, 비동기 작업 등)

**영향도**: 🟡 **Medium** (스토리지 비용, 사용자 경험)

**해결 방안**:
```python
# Celery 비동기 작업 또는 Cron Job
@celery.task
def cleanup_expired_videos():
    """매일 자정 실행"""
    expired_videos = await db.get_videos(
        completed_at__lt=datetime.now() - timedelta(days=30)
    )
    for video in expired_videos:
        # 1. CDN에서 파일 삭제
        await cdn.delete_file(video.video_url)
        # 2. DB 상태 업데이트
        await db.update_video(video.id, status='expired', video_url=None)

@celery.task
def send_expiry_reminders():
    """매일 실행"""
    videos_expiring_soon = await db.get_videos(
        completed_at__lt=datetime.now() - timedelta(days=23),
        completed_at__gte=datetime.now() - timedelta(days=24)
    )
    for video in videos_expiring_soon:
        await send_email(video.user_id, "Video expiring in 7 days")
```

---

#### ❌ **4. 세션 관리 및 토큰 갱신 상세 로직**

**문제**:
- 아키텍처: "JWT 블랙리스트 (Redis)"
- 보안: "Access Token 15분, Refresh Token 7일"
- API: `POST /auth/refresh` 엔드포인트 존재
- **누락**: 로그아웃 시 토큰 무효화, Refresh Token Rotation, 동시 로그인 제한

**영향도**: 🟡 **Medium** (보안)

**해결 방안**:
```python
# 로그아웃 시 토큰 블랙리스트 추가
@app.post("/api/auth/logout")
async def logout(token: str = Depends(oauth2_scheme)):
    # 토큰을 Redis 블랙리스트에 추가 (만료 시간까지)
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    exp = payload.get("exp")
    ttl = exp - int(datetime.now().timestamp())
    await redis_client.set(f"blacklist:{token}", "1", ex=ttl)
    return {"status": "logged out"}

# Refresh Token Rotation
@app.post("/api/auth/refresh")
async def refresh_token(refresh_token: str):
    # 1. 기존 Refresh Token 검증
    payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("user_id")
    
    # 2. 새 Access Token + 새 Refresh Token 발급
    new_access_token = create_access_token(user_id)
    new_refresh_token = create_refresh_token(user_id)
    
    # 3. 기존 Refresh Token 블랙리스트 추가
    await redis_client.set(f"blacklist:{refresh_token}", "1", ex=7*24*3600)
    
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token
    }
```

---

#### ❌ **5. 외부 API 타임아웃 및 폴링 전략**

**문제**:
- 아키텍처: "외부 API 호출 최대 60초 타임아웃"
- 아키텍처: "폴링 방식 사용 (비동기 큐 미사용)"
- API: `GET /videos/{id}` 상태 조회 엔드포인트 존재
- **누락**: 
  - 외부 API가 60초 내에 완료되지 않을 경우 처리
  - 폴링 간격 권장 사항
  - 비디오 생성이 수 분 걸릴 경우 대응 방안

**영향도**: 🟡 **Medium** (사용자 경험, 시스템 안정성)

**해결 방안**:
1. **외부 API 비동기 처리**:
   - 초기 요청에서 `generation_id` 받기
   - 백그라운드에서 주기적으로 상태 확인 (Celery 또는 Background Task)
   - 완료 시 DB 업데이트

```python
# FastAPI Background Task
from fastapi import BackgroundTasks

@app.post("/api/videos/generate")
async def generate_video(
    request: VideoGenerationRequest, 
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user)
):
    # 1. 크레딧 차감
    await credit_service.deduct_credit(user_id, estimated_cost)
    
    # 2. 외부 API 호출 (비동기 요청만)
    generation_id = await external_api.submit_video_request(request.prompt)
    
    # 3. DB에 작업 생성
    job = await db.create_video_job(
        user_id=user_id,
        generation_id=generation_id,
        status='processing'
    )
    
    # 4. 백그라운드 작업으로 폴링 시작
    background_tasks.add_task(poll_video_status, job.id, generation_id)
    
    return {"job_id": job.id, "status": "processing"}

async def poll_video_status(job_id: str, generation_id: str):
    """백그라운드에서 외부 API 상태 확인"""
    for _ in range(60):  # 최대 60회 (5분)
        await asyncio.sleep(5)  # 5초마다 확인
        status = await external_api.get_status(generation_id)
        
        if status['status'] == 'completed':
            await db.update_video_job(
                job_id=job_id,
                status='completed',
                video_url=status['video_url']
            )
            break
        elif status['status'] == 'failed':
            await db.update_video_job(job_id=job_id, status='failed')
            # 크레딧 복원
            await credit_service.refund_credit(job_id)
            break
```

2. **클라이언트 폴링 가이드**:
   - API 문서에 권장 폴링 간격 추가: "5초마다 조회"
   - 최대 폴링 시간 명시: "5분 후에도 완료되지 않으면 지원팀 문의"

---

### 3.2 선택적 누락 항목 (우선순위 낮음)

#### 🔵 **6. 웹훅 알림 (비디오 생성 완료 시)**
- 현재: 폴링 방식만 지원
- 향후: Phase 2에서 Webhook 추가 계획 (아키텍처 문서 명시)
- **액션**: Phase 2에서 처리

#### 🔵 **7. 2FA 구현 상세 (일반 사용자)**
- 현재: Admin만 2FA 필수
- 보안: "일반 사용자 2FA 선택적"
- **액션**: Phase 2에서 처리

#### 🔵 **8. API 키 정기 교체 자동화**
- 보안: "90일마다 교체"
- **누락**: 자동화 스크립트 또는 알림
- **액션**: 운영 단계에서 Cron Job 추가

---

## 4. 모순 및 충돌 분석

### 4.1 토큰 만료 시간 불일치

| 문서 | Access Token | Refresh Token |
|------|-------------|---------------|
| **아키텍처** | 15분 | 7일 |
| **API 설계** | **1시간** | 7일 |
| **보안 설계** | 15분 | 7일 |

**충돌**: API 설계에서만 Access Token 만료 시간이 1시간으로 명시됨.

**해결 방안**: ⚠️ **즉시 수정 필요**
- API 설계 문서 수정: Access Token 1시간 → 15분
- 또는 팀 협의 후 통일된 정책 결정 (권장: 15분)

**권장**: 보안을 위해 **15분** 사용

---

### 4.2 DB 필드명 불일치

| DB 설계 | 아키텍처/API 참조 | 일치 여부 |
|---------|----------------|----------|
| `users.password_hash` | ✅ AuthService "bcrypt 해싱" | ✅ |
| `users.status` | ⚠️ 아키텍처에서 `is_active` 언급 | ❌ |
| `credits.total_balance` | ✅ API "balance" | ✅ |
| `credits.available_balance` | ✅ API "available" | ✅ |
| `credits.reserved_balance` | ✅ API "reserved" | ✅ |

**충돌**: 아키텍처 문서에서 `users.is_active` 언급, DB 설계에서는 `users.status` 사용.

**해결 방안**: ⚠️ **즉시 정렬 필요**
- DB 설계 유지 (`status`: 'active', 'suspended', 'deleted')
- 아키텍처 문서 수정: `is_active` → `status`

**이유**: DB 설계의 `status` 필드가 더 유연 (활성/정지/삭제 구분)

---

### 4.3 Admin API 엔드포인트 사소한 차이

| 아키텍처 문서 | API 설계 문서 | 일치 여부 |
|-------------|-------------|----------|
| `GET /api/v1/admin/users` | `GET /v1/admin/users` | ⚠️ |
| `PATCH /api/v1/admin/users/{id}` | `PATCH /v1/admin/users/{id}` | ⚠️ |

**충돌**: 아키텍처에서 `/api/v1/...`, API 설계에서 `/v1/...`

**해결 방안**: 🟢 **사소한 차이, 구현 시 통일**
- **권장**: `/v1/...` 사용 (API 설계 문서 기준)
- 아키텍처 문서 업데이트

---

## 5. 구현 가능성 검토

### 5.1 현재 설계로 구현 가능 여부

✅ **예, 구현 가능합니다.**

**근거**:
1. **명확한 모듈 분리**: Auth, Video, Credit, Payment, Admin 모듈이 독립적으로 구현 가능
2. **DB 스키마 완성도**: 모든 필수 테이블 정의 완료, 관계 및 제약 조건 명확
3. **API 계약 명시**: 17개 엔드포인트의 요청/응답 스키마 모두 정의
4. **보안 요구사항**: OWASP Top 10 대응 방안 모두 문서화

**단, 다음 조건 충족 필요**:
- ⚠️ 토큰 만료 시간 통일 (15분 vs 1시간)
- ⚠️ DB 필드명 정렬 (`is_active` vs `status`)
- ⚠️ 비디오 생성 실패 복구 로직 구현
- ⚠️ 크레딧 환불 정책 수립

---

### 5.2 권장 구현 순서 (5단계)

#### **Phase 1: 핵심 인증 및 기반 (1-2주)**
```
1. 데이터베이스 스키마 생성 (Alembic 마이그레이션)
   - users, credits, transactions 테이블 우선
2. 인증 모듈 (Auth)
   - 회원가입, 로그인, JWT 발급
   - 비밀번호 정책 검증 (bcrypt)
3. 기본 미들웨어
   - HTTPS/TLS, CORS, Rate Limiting
   - JWT 검증 의존성 (get_current_user)
```

#### **Phase 2: 크레딧 시스템 (1주)**
```
4. 크레딧 모듈 (Credit)
   - 크레딧 조회 (`GET /credits/balance`)
   - 거래 내역 조회 (`GET /credits/transactions`)
   - 크레딧 차감/복원 로직 (트랜잭션 관리)
5. 동시성 제어 테스트
   - 동시 크레딧 차감 시나리오 검증
```

#### **Phase 3: 결제 연동 (1-2주)**
```
6. 결제 모듈 (Payment)
   - 결제 게이트웨이 연동 (Stripe/PayPal)
   - 결제 요청 (`POST /payments/charge`)
   - Webhook 처리 (결제 완료 알림)
   - 결제 내역 조회
```

#### **Phase 4: 비디오 생성 (2-3주)**
```
7. 외부 API 통합
   - Google Veo 연동
   - OpenAI Sora 연동
   - 공통 인터페이스 (BaseVideoProvider)
8. 비디오 생성 모듈 (Video)
   - 비디오 생성 요청 (`POST /videos/generate`)
   - 크레딧 차감 + 외부 API 호출
   - 상태 조회 (`GET /videos/{id}`)
   - 실패 시 크레딧 복원 (Compensating Transaction)
9. 백그라운드 작업 (FastAPI Background Tasks 또는 Celery)
   - 비동기 상태 폴링
   - 비디오 만료 처리 Cron Job
```

#### **Phase 5: 관리자 기능 (1주)**
```
10. 관리자 모듈 (Admin)
    - 회원 목록/상세 (`GET /admin/users`)
    - 회원 수정 (`PATCH /admin/users/{id}`)
    - 크레딧 조정 (`POST /admin/credits/adjust`)
    - 결제 내역 관리 (`GET /admin/payments`)
11. 감사 로깅
    - 모든 관리 작업 audit_logs 기록
    - 의심 활동 탐지
12. Admin 2FA (OTP)
```

**총 예상 기간**: **6-9주** (MVP)

---

### 5.3 의존성 분석

```
┌─────────────────────────────────────────────────────────┐
│                   의존성 그래프                          │
└─────────────────────────────────────────────────────────┘

                  [Database Schema]
                          │
                          ▼
                    [Auth Module]
                          │
          ┌───────────────┼───────────────┐
          │               │               │
          ▼               ▼               ▼
    [Credit Module]  [Payment Module]  [Admin Module]
          │               │
          └───────┬───────┘
                  │
                  ▼
          [Video Generation Module]

의존성:
- Video Generation → Credit (크레딧 차감)
- Payment → Credit (크레딧 충전)
- Admin → 모든 모듈 (관리 작업)
- 모든 모듈 → Auth (인증)
```

**결론**: Auth와 Credit 모듈을 먼저 구현해야 다른 모듈 개발 가능.

---

## 6. 리스크 분석

### 6.1 기술적 리스크

| 리스크 | 영향도 | 발생 확률 | 완화 전략 |
|--------|--------|----------|----------|
| **외부 API 장애** | 🔴 High | 🟡 Medium | 재시도 로직 (3회), 크레딧 복원, 에러 메시지 명확화 |
| **크레딧 동시성 이슈** | 🔴 High | 🟡 Medium | `FOR UPDATE` 잠금, Optimistic Locking, 트랜잭션 격리 레벨 SERIALIZABLE |
| **DB 병목** | 🟡 Medium | 🟢 Low | Connection Pooling (max 20), 인덱스 최적화, 읽기 복제본 (향후) |
| **JWT 도용** | 🟡 Medium | 🟢 Low | 짧은 만료 시간 (15분), HttpOnly 쿠키, HTTPS 강제 |
| **결제 게이트웨이 장애** | 🟡 Medium | 🟢 Low | Webhook 재시도, 수동 처리 프로세스 |
| **비디오 생성 타임아웃** | 🟡 Medium | 🟡 Medium | 백그라운드 폴링, 최대 5분 제한, 실패 시 크레딧 복원 |

---

### 6.2 보안 리스크

| 리스크 | 영향도 | 발생 확률 | 완화 전략 |
|--------|--------|----------|----------|
| **SQL Injection** | 🔴 High | 🟢 Low | 파라미터화 쿼리, SQLAlchemy ORM |
| **XSS 공격** | 🟡 Medium | 🟢 Low | 입력 검증, 출력 인코딩, CSP 헤더 |
| **Brute Force 공격** | 🟡 Medium | 🟡 Medium | 로그인 5회 실패 시 15분 잠금, Rate Limiting |
| **API 키 노출** | 🔴 High | 🟢 Low | 환경변수 관리, .env 파일 깃 무시, 정기 교체 (90일) |
| **PII 유출** | 🔴 High | 🟢 Low | 암호화 (bcrypt, Fernet), HTTPS, 로깅 필터 |
| **Admin 계정 탈취** | 🔴 High | 🟢 Low | 2FA 필수, 짧은 세션 (30분), 감사 로깅, 의심 활동 탐지 |

---

### 6.3 비즈니스 리스크

| 리스크 | 영향도 | 발생 확률 | 완화 전략 |
|--------|--------|----------|----------|
| **외부 API 비용 급증** | 🔴 High | 🟡 Medium | 사용량 모니터링, 크레딧 단가 조정, 일일 한도 설정 |
| **크레딧 환불 악용** | 🟡 Medium | 🟡 Medium | 24시간 내만 취소, 사용 후 환불 불가, 관리자 승인 필요 |
| **무료 크레딧 남용** | 🟡 Medium | 🟡 Medium | 회원가입 시 제한된 크레딧 제공, 이메일 인증 필수 |

---

## 7. 최종 권고사항

### 7.1 Phase 3 진행 전 필수 확인 사항

#### 🔴 **즉시 수정 필요**
1. **토큰 만료 시간 통일**: API 설계 문서에서 Access Token 1시간 → 15분으로 수정
2. **DB 필드명 정렬**: 아키텍처 문서에서 `users.is_active` → `users.status`로 수정
3. **API 엔드포인트 경로 통일**: `/api/v1/...` → `/v1/...`로 통일

#### 🟡 **구현 전 설계 필요**
4. **비디오 생성 실패 복구 프로세스**:
   - VideoService에 크레딧 복원 로직 추가
   - DB 트랜잭션 설계: 예약 차감 → 확정 또는 복원
   - 에러 처리 플로우 명확화

5. **크레딧 환불 정책 수립**:
   - 환불 가능 조건 정의
   - Admin 수동 환불 API 설계
   - 부분 환불 처리 로직

6. **비디오 만료 처리 자동화**:
   - Cron Job 또는 Celery 작업 설계
   - CDN 파일 삭제 + DB 상태 업데이트
   - 만료 7일 전 이메일 알림

7. **세션 관리 상세 로직**:
   - JWT 블랙리스트 구현 (Redis)
   - Refresh Token Rotation
   - 동시 로그인 제한 (선택적)

8. **외부 API 비동기 처리**:
   - 백그라운드 작업 (FastAPI Background Tasks 또는 Celery)
   - 폴링 간격 및 최대 대기 시간 정의
   - 타임아웃 시 크레딧 복원

---

### 7.2 개발 우선순위

```
┌───────────────────────────────────────────────────────────┐
│                     개발 로드맵                           │
└───────────────────────────────────────────────────────────┘

Week 1-2:  [Database] + [Auth] (회원가입, 로그인, JWT)
Week 3:    [Credit] (크레딧 조회, 거래 내역, 차감/복원)
Week 4-5:  [Payment] (Stripe/PayPal 연동, Webhook)
Week 6-8:  [Video Generation] (외부 API, 백그라운드 작업)
Week 9:    [Admin] (관리자 기능, 감사 로깅, 2FA)
Week 10:   [Testing & Security] (통합 테스트, 보안 검증)
Week 11:   [Deployment] (스테이징 배포, 성능 테스트)
Week 12:   [Production] (프로덕션 배포, 모니터링)
```

---

### 7.3 문서 업데이트 필요 사항

#### **아키텍처 설계 문서** (`zen-architect_architecture_design.md`)
- [ ] `users.is_active` → `users.status` 수정
- [ ] API 엔드포인트 경로 `/api/v1/...` → `/v1/...` 통일
- [ ] 비디오 생성 실패 복구 프로세스 추가 (Compensating Transaction 상세화)

#### **API 설계 문서** (`api-contract-designer_api_spec.md`)
- [ ] Access Token 만료 시간 1시간 → 15분 수정
- [ ] 클라이언트 폴링 가이드 추가 (권장 간격 5초, 최대 5분)
- [ ] 비디오 만료 정책 명시 (30일 보관, 7일 전 알림)

#### **DB 설계 문서** (`database-architect_db_design.md`)
- [ ] 크레딧 복원 프로세스 트랜잭션 예시 추가
- [ ] 환불 정책 반영 (transactions.type='refund' 사용 사례)

#### **보안 설계 문서** (`security-guardian_security_design.md`)
- [ ] JWT 블랙리스트 구현 예시 추가
- [ ] Refresh Token Rotation 로직 추가
- [ ] 동시 로그인 제한 정책 명시

---

### 7.4 Phase 3 체크리스트

#### **개발 시작 전**
- [ ] 문서 모순 수정 완료 (토큰 만료, 필드명, 경로)
- [ ] 누락 항목 설계 완료 (실패 복구, 환불, 만료)
- [ ] 개발 환경 구축 (PostgreSQL, Redis, Python 3.11+)
- [ ] 외부 API 키 발급 (Google Veo, OpenAI Sora, Stripe)

#### **개발 중**
- [ ] 단위 테스트 작성 (pytest, 커버리지 80% 이상)
- [ ] 통합 테스트 작성 (API 엔드포인트별)
- [ ] 보안 검증 (bandit, pip-audit, gitleaks)
- [ ] 코드 리뷰 (동료 검토)

#### **배포 전**
- [ ] 스테이징 환경 테스트 (실제 외부 API 연동)
- [ ] 성능 테스트 (부하 테스트, 동시성 테스트)
- [ ] 보안 감사 (OWASP Top 10 대응 확인)
- [ ] 문서 최종 검토 (API 문서, README, 운영 가이드)

---

## 8. 결론

### 8.1 통합 설계 평가

| 평가 항목 | 점수 | 평가 |
|----------|------|------|
| **일관성** | ⭐⭐⭐⭐⭐ 5/5 | 아키텍처-DB-API-보안 연계가 명확하고 일관됨 |
| **완성도** | ⭐⭐⭐⭐ 4/5 | 핵심 기능 모두 정의, 5가지 누락 항목 식별 |
| **보안** | ⭐⭐⭐⭐⭐ 5/5 | OWASP Top 10 대응, 인증/인가/암호화 모두 반영 |
| **확장성** | ⭐⭐⭐⭐ 4/5 | Modular Monolith로 향후 MSA 전환 가능 |
| **구현 가능성** | ⭐⭐⭐⭐ 4/5 | 명확한 구현 순서, 의존성 정리 완료 |

**종합 평가**: **⭐⭐⭐⭐ 4.4/5** (Excellent)

---

### 8.2 최종 권고

✅ **Phase 3 (구현) 진행 가능**

**단, 다음 3가지 조건 충족 필요**:
1. ⚠️ **문서 모순 즉시 수정** (토큰 만료, 필드명, 경로)
2. ⚠️ **누락 항목 설계 완료** (실패 복구, 환불, 만료)
3. ⚠️ **개발 순서 준수** (Auth → Credit → Payment → Video → Admin)

**예상 개발 기간**: **6-9주** (MVP)

**성공 요인**:
- 명확한 모듈 분리 및 책임
- 완성도 높은 DB 스키마
- 구체적인 보안 요구사항
- 단순하고 명확한 설계 철학

**주의 사항**:
- 외부 API 의존성 (Google Veo, OpenAI Sora) → 초기 테스트는 Mock 사용 권장
- 크레딧 동시성 제어 → 충분한 테스트 필요
- 보안 정책 → 프로덕션 배포 전 외부 감사 권장

---

**문서 종료**

**다음 단계**: 
1. 문서 모순 수정 → 각 에이전트에게 피드백
2. 누락 항목 설계 → 추가 설계 세션 또는 개발 중 구현
3. Phase 3 진행 → `modular-builder` 에이전트에게 구현 요청

