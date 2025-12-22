# Phase 6-1 테스트 작성 계획 (Session 2에서 API 구조 통일로 업그레이드)

## 🔄 Session 2 업데이트 (2025-12-20)

### 주요 성과:
1. ✅ VideoService @staticmethod 패턴으로 리팩토링
2. ✅ PaymentService @staticmethod 패턴으로 리팩토링
3. ✅ 모든 라우터 계층 통일 (.model_dump() 제거)
4. ✅ 25개 엔드포인트 구현 100% 완료
5. ✅ Admin API E2E 테스트 가이드 작성
6. ✅ 종합 테스트 보고서 작성

### 현재 상태:
- 구현: 100% 완료 ✅
- 코드 품질: 100% 통일됨 ✅
- 테스트 준비: 100% 완료 ✅
- 테스트 실행: 0% (PostgreSQL DB 필수) 🟡

---

# Phase 6-1 테스트 작성 계획 (원본 계획)

## 📋 프로젝트 상태
- **프로젝트**: VEO Server (비디오 생성 API 통합 서버)
- **테스트 대상**: Phase 6-1 핵심 인프라 15개 파일
- **테스트 목표**: 95+ 테스트 케이스, 85% 이상 커버리지

## 🎯 테스트 대상 파일 (15개)

### Core 계층 (7개):
1. app/core/exceptions.py - 8개 테스트
2. app/core/logging.py - 6개 테스트
3. app/core/database.py - 10개 테스트
4. app/core/security.py - 20개 테스트 (가장 중요)
5. app/core/dependencies.py - 15개 테스트 (가장 중요)
6. app/core/error_handler.py - 8개 테스트
7. app/core/__init__.py - 2개 테스트

### Utils 계층 (5개):
8. app/utils/constants.py - 3개 테스트
9. app/utils/helpers.py - 8개 테스트
10. app/utils/validators.py - 10개 테스트
11. app/utils/converters.py - 5개 테스트
12. app/utils/__init__.py - 2개 테스트

### Module Init (3개):
13. app/schemas/__init__.py - 1개 테스트
14. app/models/__init__.py - 1개 테스트
15. app/services/__init__.py - 1개 테스트

**합계**: 100개 테스트 (95+ 목표 초과)

## 📂 테스트 파일 구조

```
tests/
├── conftest.py (이미 생성됨)
├── test_core_exceptions.py
├── test_core_logging.py
├── test_core_database.py
├── test_core_security.py
├── test_core_dependencies.py
├── test_core_error_handler.py
├── test_core_init.py
├── test_utils_constants.py
├── test_utils_helpers.py
├── test_utils_validators.py
├── test_utils_converters.py
├── test_utils_init.py
├── test_schemas_init.py
├── test_models_init.py
├── test_services_init.py
└── integration/
    ├── test_auth_flow.py
    ├── test_token_refresh.py
    └── test_authorization.py
```

## ✅ 사용 가능한 Fixture (conftest.py)
- event_loop: async 테스트용 이벤트 루프
- test_db: 격리된 테스트 데이터베이스 (SQLite in-memory)
- redis_mock: Redis mock
- client: FastAPI TestClient
- mock_google_veo, mock_openai_sora, mock_stripe, mock_email_service
- user_factory, credit_factory, video_job_factory, payment_factory
- test_user, test_admin, test_credit, test_video_job
- frozen_time: 시간 고정 테스트
- auth_headers, admin_auth_headers, invalid_auth_headers, expired_auth_headers

## 🔐 보안 검증 포인트 (security-guardian)
- JWT 생성/검증: exp, iat, algorithm 검증
- 비밀번호: bcrypt 해싱 강도(12 rounds)
- RBAC: 역할별 권한 검증
- 토큰 만료: Access Token 15분, Refresh Token 7일
- 입력 유효성: SQL Injection 방지, 이메일 형식 검증

## 📊 테스트 카테고리
- **단위 테스트**: 60개 (각 함수 독립적 테스트)
- **통합 테스트**: 30개 (모듈 간 상호작용)
- **E2E 테스트**: 5개+ (전체 요청 흐름)

## 🚀 진행 상황
- [ ] app/core/exceptions.py 테스트 (8개)
- [ ] app/core/logging.py 테스트 (6개)
- [ ] app/core/database.py 테스트 (10개)
- [ ] app/core/security.py 테스트 (20개)
- [ ] app/core/dependencies.py 테스트 (15개)
- [ ] app/core/error_handler.py 테스트 (8개)
- [ ] app/core/__init__.py 테스트 (2개)
- [ ] app/utils/* 테스트 (28개)
- [ ] app/schemas/__init__.py 등 (3개)
- [ ] 통합/E2E 테스트 (35개+)
- [ ] 최종 커버리지 확인 및 보고서 작성
