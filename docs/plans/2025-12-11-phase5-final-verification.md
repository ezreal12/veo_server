# Phase 5: Integration & Rate Limiting - 최종 검증 체크리스트

## 📋 5개 병렬 에이전트 작업 현황

### Agent 1: Rate Limiting Middleware
- [ ] `app/core/middleware/rate_limit.py` 구현 (300줄)
  - [ ] RateLimitMiddleware 클래스
  - [ ] User-based rate limiting
  - [ ] 429 Too Many Requests 응답
  - [ ] 인메모리 또는 Redis 카운터

- [ ] `tests/unit/middleware/test_rate_limit.py` (20개 테스트)
  - [ ] 정상 요청 허용 테스트
  - [ ] 한도 초과 시 429 반환 테스트
  - [ ] 리셋 로직 검증
  - [ ] 다양한 엔드포인트별 제한값 검증

- [ ] `app/main.py` 수정
  - [ ] RateLimitMiddleware 등록

### Agent 2: Stripe Payment API Integration
- [ ] `app/integrations/stripe.py` 구현 (200줄)
  - [ ] StripeClient 클래스
  - [ ] create_payment_intent() 메소드
  - [ ] confirm_payment() 메소드
  - [ ] refund() 메소드
  - [ ] 에러 처리

- [ ] `tests/unit/integrations/test_stripe.py` (15개 테스트)
  - [ ] Mock Stripe API 응답
  - [ ] create_payment_intent 성공/실패
  - [ ] confirm_payment 성공/실패
  - [ ] refund 성공/실패

- [ ] `app/services/payment.py` 수정
  - [ ] StripeClient 통합
  - [ ] PaymentService 업데이트

### Agent 3: Google Veo API Integration
- [ ] `app/integrations/google_veo.py` 구현 (300줄)
  - [ ] GoogleVeoClient 클래스
  - [ ] generate_video() 메소드
  - [ ] get_job_status() 메소드
  - [ ] download_video() 메소드
  - [ ] 재시도 로직

- [ ] `tests/unit/integrations/test_google_veo.py` (20개 테스트)
  - [ ] Mock Google Veo API 응답
  - [ ] 재시도 로직 테스트
  - [ ] 타임아웃 처리

- [ ] `app/services/video.py` 수정
  - [ ] GoogleVeoClient 통합
  - [ ] VideoService 업데이트

### Agent 4: Webhook Handlers
- [ ] `app/api/v1/webhooks.py` 구현 (200줄)
  - [ ] POST /api/v1/webhooks/stripe
  - [ ] POST /api/v1/webhooks/veo
  - [ ] Webhook 서명 검증 (HMAC)
  - [ ] 멱등성 보장

- [ ] `tests/unit/api/v1/test_webhooks.py` (20개 테스트)
  - [ ] Stripe webhook 처리
  - [ ] Google Veo webhook 처리
  - [ ] 서명 검증
  - [ ] 중복 요청 처리
  - [ ] 멱등성 검증

### Agent 5: Database Migrations SQL
- [ ] Alembic 마이그레이션 파일
  - [ ] 13개 테이블 생성 검증
  - [ ] 43개 인덱스 생성 검증
  - [ ] Foreign key 제약조건 검증
  - [ ] Enum 타입 생성 검증

- [ ] 마이그레이션 실행 검증
  - [ ] alembic upgrade head 성공
  - [ ] alembic downgrade base 성공
  - [ ] 모든 테이블 생성 확인
  - [ ] 모든 인덱스 생성 확인

---

## 🧪 최종 테스트 검증

### 전체 테스트 실행
```bash
source venv/bin/activate
python -m pytest tests/ -v --cov=app --cov-report=html --cov-report=term
```

### 기대 결과
- [ ] **총 테스트**: 342+ 기존 + ~75개 신규 = 417+개
- [ ] **PASS율**: 100%
- [ ] **커버리지**: 80% 이상 달성
  - [ ] Phase 1 (Models): 100%
  - [ ] Phase 2 (Schemas): 100%
  - [ ] Phase 3 (Services): 96%+
  - [ ] Phase 4 (API Routes): 95%+
  - [ ] Phase 5 (Integration + Middleware): 90%+

### 회귀 테스트
- [ ] 기존 테스트 모두 PASS
- [ ] 새로운 테스트 모두 PASS
- [ ] 통합 테스트 PASS
- [ ] e2e 테스트 PASS

---

## 📈 코드 품질 검증

### 라인 수 확인
- [ ] Rate Limiting: ~300줄
- [ ] Stripe: ~200줄 + 테스트 15개
- [ ] Google Veo: ~300줄 + 테스트 20개
- [ ] Webhooks: ~200줄 + 테스트 20개
- [ ] DB Migrations: Alembic 파일

**총 신규 코드**: ~1,200줄 (목표 달성)

### 코드 스타일 검증
- [ ] Black 포맷팅
- [ ] Flake8 린팅
- [ ] Type hints 완벽
- [ ] Docstrings 작성
- [ ] 600줄 제한 준수

---

## 🔗 통합 검증

### API 엔드포인트 확인
```bash
# 기존 엔드포인트 (13개)
curl http://localhost:8000/api/v1/auth/register
curl http://localhost:8000/api/v1/auth/login
curl http://localhost:8000/api/v1/credits/balance
curl http://localhost:8000/api/v1/videos
curl http://localhost:8000/api/v1/payments

# 신규 엔드포인트
curl http://localhost:8000/api/v1/webhooks/stripe
curl http://localhost:8000/api/v1/webhooks/veo
```

### Rate Limiting 확인
- [ ] 정상 요청: 200 OK
- [ ] 한도 초과: 429 Too Many Requests
- [ ] 재시도: Retry-After 헤더 확인

### Webhook 검증
- [ ] Stripe webhook 수신 및 처리
- [ ] Google Veo webhook 수신 및 처리
- [ ] 멱등성 확인 (중복 요청 안전)

---

## 📊 성과 측정

### Phase 5 완료 지표
| 항목 | 목표 | 달성 |
|------|------|------|
| **총 코드 라인** | ~1,200줄 | ? |
| **테스트 개수** | 75개 | ? |
| **테스트 PASS율** | 100% | ? |
| **전체 커버리지** | 80%+ | ? |
| **에이전트 수** | 5개 | ✅ 5개 |
| **병렬 완료** | 모두 | ? |

### 프로젝트 전체 진행률
```
Phase 1 (Models): 100% ✅
Phase 2 (Schemas): 100% ✅
Phase 3 (Services): 100% ✅
Phase 4 (API Routes): 100% ✅
Phase 5 (Integration): 0% → 100% (진행 중)

전체: 68.7% → 100% (목표)
```

---

## ✅ 완료 조건

Phase 5가 **완료**로 간주되려면:

1. ✅ **모든 5개 에이전트 완료**
   - [ ] Agent 1: Rate Limiting
   - [ ] Agent 2: Stripe
   - [ ] Agent 3: Google Veo
   - [ ] Agent 4: Webhooks
   - [ ] Agent 5: DB Migrations

2. ✅ **모든 테스트 PASS (100%)**
   - [ ] 기존 342개 테스트
   - [ ] 신규 75개+ 테스트

3. ✅ **커버리지 80% 달성**
   - [ ] 목표 완료

4. ✅ **회귀 테스트 없음**
   - [ ] 기존 기능 모두 작동

5. ✅ **최종 git commit**
   - [ ] 모든 변경사항 커밋
   - [ ] 배포 준비 완료

---

## 🚀 다음 단계

Phase 5 완료 후:
1. OpenAI Sora API 통합 (선택)
2. 프로덕션 배포 준비
3. 문서 생성 (Swagger)
4. Frontend 통합

---

**마지막 업데이트**: 2025-12-11
**에이전트 ID**: af4c5cb, a3ccf27, ad1c652, a3a361b, a3afd61
**예상 완료**: 2025-12-11 (약 20-30분)
