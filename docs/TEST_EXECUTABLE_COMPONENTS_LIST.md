# 테스트 가능한 컴포넌트 및 테스트 방법 리스트

**작성일**: 2025-12-10
**프로젝트**: VEO Server
**범위**: 현재 구현된 부분의 테스트 가능 항목

---

## 📋 빠른 참고

### 현재 상태
- ✅ **테스트 가능**: Core (1,103줄) + Utils (809줄) = 1,912줄
- ❌ **테스트 불가능**: Models, Schemas, Services, API Routes (미구현)
- ✅ **기존 테스트**: 96개 케이스, 2,432줄

### 추천 테스트 순서
1. **Core 모듈 단위 테스트** (이미 대부분 작성됨)
2. **Utils 모듈 단위 테스트** (이미 대부분 작성됨)
3. **통합 테스트** (모듈 간 상호작용)
4. **설정 검증 테스트** (환경변수, 환경별 설정)

---

## 🔷 Part 1: Core 모듈 테스트 (1,103줄)

### 1.1 exceptions.py (267줄) - 커스텀 예외 클래스

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.1.1 | `VeoException` 기본 예외 | unit test | 3개 | ⭐ |
| 1.1.2 | `BadRequestException` (400) | unit test | 3개 | ⭐ |
| 1.1.3 | `UnauthorizedException` (401) | unit test | 3개 | ⭐ |
| 1.1.4 | `ForbiddenException` (403) | unit test | 3개 | ⭐ |
| 1.1.5 | `NotFoundException` (404) | unit test | 3개 | ⭐ |
| 1.1.6 | `ConflictException` (409) | unit test | 3개 | ⭐ |
| 1.1.7 | `ValidationException` (422) | unit test | 3개 | ⭐ |
| 1.1.8 | `InternalServerException` (500) | unit test | 3개 | ⭐ |
| 1.1.9 | `TokenExpiredException` (401) | unit test | 3개 | ⭐ |
| 1.1.10 | `InvalidCredentialsException` (401) | unit test | 3개 | ⭐ |
| 1.1.11 | `PermissionDeniedException` (403) | unit test | 3개 | ⭐ |
| 1.1.12 | `ResourceNotFoundException` (404) | unit test | 3개 | ⭐ |
| 1.1.13 | `InvalidCreditAmountException` | unit test | 3개 | ⭐ |
| 1.1.14 | `InsufficientCreditException` | unit test | 3개 | ⭐ |
| 1.1.15 | `PaymentFailedException` | unit test | 3개 | ⭐ |
| 1.1.16 | `PaymentAlreadyProcessedException` | unit test | 3개 | ⭐ |
| 1.1.17 | `RefundFailedException` | unit test | 3개 | ⭐ |
| 1.1.18 | `VideoGenerationFailedException` | unit test | 3개 | ⭐ |
| 1.1.19 | `VideoNotReadyException` | unit test | 3개 | ⭐ |
| 1.1.20 | `VideoExpiredException` | unit test | 3개 | ⭐ |
| 1.1.21 | `ExternalAPIException` | unit test | 3개 | ⭐ |
| 1.1.22 | `RateLimitExceededException` | unit test | 3개 | ⭐ |
| 1.1.23 | `DatabaseException` | unit test | 3개 | ⭐ |
| 1.1.24 | `ConfigurationException` | unit test | 3개 | ⭐ |
| 1.1.25 | 예외 상속 체인 검증 | integration test | 1개 | ⭐⭐ |
| 1.1.26 | 예외 메시지 포맷 | unit test | 1개 | ⭐ |

**합계**: 26개 테스트 (약 1-2시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_exceptions.py
def test_bad_request_exception_creation():
    """BadRequestException이 올바르게 생성되는지 확인"""
    exc = BadRequestException("Invalid input")
    assert exc.status_code == 400
    assert exc.message == "Invalid input"
    assert isinstance(exc, VeoException)

def test_unauthorized_exception_token_expired():
    """TokenExpiredException이 올바르게 생성되는지 확인"""
    exc = TokenExpiredException("Token has expired")
    assert exc.status_code == 401
    assert "expired" in exc.message.lower()

def test_insufficient_credit_exception():
    """InsufficientCreditException 테스트"""
    exc = InsufficientCreditException(required=100, current=50)
    assert exc.status_code == 400
    assert "100" in str(exc.detail)
```

---

### 1.2 security.py (238줄) - JWT & bcrypt 인증/보안

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.2.1 | `hash_password()` - 정상 해싱 | unit test | 2개 | ⭐ |
| 1.2.2 | `hash_password()` - 빈 문자열 | unit test | 1개 | ⭐ |
| 1.2.3 | `verify_password()` - 올바른 비밀번호 | unit test | 1개 | ⭐ |
| 1.2.4 | `verify_password()` - 잘못된 비밀번호 | unit test | 1개 | ⭐ |
| 1.2.5 | `verify_password()` - None 입력 | unit test | 1개 | ⭐ |
| 1.2.6 | `create_access_token()` - 기본 생성 | unit test | 2개 | ⭐⭐ |
| 1.2.7 | `create_access_token()` - 만료 시간 설정 | unit test | 2개 | ⭐⭐ |
| 1.2.8 | `create_access_token()` - 커스텀 데이터 | unit test | 2개 | ⭐⭐ |
| 1.2.9 | `decode_access_token()` - 유효한 토큰 | unit test | 1개 | ⭐⭐ |
| 1.2.10 | `decode_access_token()` - 만료된 토큰 | unit test | 1개 | ⭐⭐ |
| 1.2.11 | `decode_access_token()` - 손상된 토큰 | unit test | 1개 | ⭐⭐ |
| 1.2.12 | `decode_access_token()` - 잘못된 서명 | unit test | 1개 | ⭐⭐ |
| 1.2.13 | `decode_access_token()` - None 토큰 | unit test | 1개 | ⭐ |
| 1.2.14 | `create_refresh_token()` | unit test | 2개 | ⭐⭐ |
| 1.2.15 | `decode_refresh_token()` | unit test | 2개 | ⭐⭐ |
| 1.2.16 | JWT 토큰 라운드트립 (생성→검증) | integration test | 1개 | ⭐⭐ |
| 1.2.17 | bcrypt 해싱 라운드트립 (해싱→검증) | integration test | 1개 | ⭐⭐ |
| 1.2.18 | 비밀번호 해싱 보안 (같은 비밀번호 다른 해시) | unit test | 1개 | ⭐⭐ |

**합계**: 18개 테스트 (약 3-4시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_security.py
import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token

def test_hash_password_creates_hash():
    """비밀번호 해싱이 정상적으로 작동하는지 확인"""
    password = "SecurePassword123!"
    hashed = hash_password(password)

    # 해시는 원본과 달라야 함
    assert hashed != password
    # 해시는 bcrypt 형식이어야 함
    assert hashed.startswith("$2b$")

def test_verify_password_correct():
    """올바른 비밀번호 검증"""
    password = "SecurePassword123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True

def test_verify_password_incorrect():
    """잘못된 비밀번호 검증"""
    password = "SecurePassword123!"
    wrong_password = "WrongPassword456!"
    hashed = hash_password(password)

    assert verify_password(wrong_password, hashed) is False

@pytest.mark.asyncio
async def test_create_access_token():
    """JWT 액세스 토큰 생성"""
    data = {"sub": "user@example.com", "role": "user"}
    token = await create_access_token(data, expires_delta=None)

    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 0

@pytest.mark.asyncio
async def test_decode_access_token():
    """JWT 액세스 토큰 디코딩"""
    data = {"sub": "user@example.com", "role": "user"}
    token = await create_access_token(data)

    decoded = await decode_access_token(token)
    assert decoded["sub"] == "user@example.com"
    assert decoded["role"] == "user"

@pytest.mark.asyncio
async def test_decode_expired_token():
    """만료된 토큰 디코딩 실패"""
    from datetime import timedelta

    data = {"sub": "user@example.com"}
    # 음수 만료 시간 = 즉시 만료
    token = await create_access_token(data, expires_delta=timedelta(seconds=-1))

    with pytest.raises(TokenExpiredException):
        await decode_access_token(token)
```

---

### 1.3 config.py (137줄) - 설정 관리

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.3.1 | `Settings` 클래스 초기화 | unit test | 1개 | ⭐ |
| 1.3.2 | 기본값 설정 | unit test | 3개 | ⭐ |
| 1.3.3 | 환경변수 오버라이드 | unit test | 3개 | ⭐ |
| 1.3.4 | 필수 필드 검증 | unit test | 2개 | ⭐⭐ |
| 1.3.5 | DATABASE_URL 생성 | unit test | 2개 | ⭐⭐ |
| 1.3.6 | REDIS_URL 생성 | unit test | 2개 | ⭐⭐ |
| 1.3.7 | JWT_ALGORITHM 검증 | unit test | 1개 | ⭐ |
| 1.3.8 | 타임아웃 값 검증 | unit test | 1개 | ⭐ |
| 1.3.9 | 개발 vs 프로덕션 설정 차이 | integration test | 1개 | ⭐⭐ |
| 1.3.10 | 설정 파일 로드 | integration test | 1개 | ⭐⭐ |

**합계**: 10개 테스트 (약 1-2시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_config.py
import os
from app.core.config import Settings

def test_settings_initialization():
    """Settings 초기화 테스트"""
    settings = Settings()

    # 기본값 확인
    assert settings.app_env in ["development", "test", "production"]
    assert settings.app_debug is not None
    assert settings.jwt_algorithm == "HS256"

def test_settings_from_env():
    """환경변수로 설정 오버라이드"""
    os.environ["APP_ENV"] = "test"
    os.environ["APP_DEBUG"] = "false"

    settings = Settings()

    assert settings.app_env == "test"
    assert settings.app_debug is False

def test_database_url_construction():
    """DATABASE_URL 생성 테스트"""
    os.environ["POSTGRES_HOST"] = "localhost"
    os.environ["POSTGRES_PORT"] = "5432"
    os.environ["POSTGRES_DB"] = "veo_test"
    os.environ["POSTGRES_USER"] = "postgres"
    os.environ["POSTGRES_PASSWORD"] = "password"

    settings = Settings()

    assert "postgresql+asyncpg" in settings.database_url
    assert "localhost" in settings.database_url
    assert "veo_test" in settings.database_url
```

---

### 1.4 database.py (90줄) - 데이터베이스 연결

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.4.1 | `engine` 생성 | unit test | 1개 | ⭐⭐ |
| 1.4.2 | `async_session_maker` 생성 | unit test | 1개 | ⭐⭐ |
| 1.4.3 | `get_db()` 의존성 함수 | unit test | 2개 | ⭐⭐ |
| 1.4.4 | 비동기 세션 컨텍스트 | unit test | 1개 | ⭐⭐⭐ |
| 1.4.5 | 데이터베이스 연결 테스트 | integration test | 1개 | ⭐⭐⭐ |

**합계**: 5개 테스트 (약 2-3시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_database.py
import pytest
from sqlalchemy import text
from app.core.database import engine, async_session_maker, get_db

@pytest.mark.asyncio
async def test_engine_creation():
    """SQLAlchemy 엔진 생성 확인"""
    assert engine is not None
    # 엔진이 AsyncEngine 타입인지 확인
    from sqlalchemy.ext.asyncio import AsyncEngine
    assert isinstance(engine, AsyncEngine)

@pytest.mark.asyncio
async def test_async_session_maker():
    """비동기 세션 팩토리 확인"""
    async with async_session_maker() as session:
        assert session is not None
        # 세션이 활성화되어 있는지 확인
        assert session.is_active

@pytest.mark.asyncio
async def test_database_connection():
    """데이터베이스 실제 연결 테스트"""
    async with async_session_maker() as session:
        result = await session.execute(text("SELECT 1"))
        assert result is not None
```

---

### 1.5 dependencies.py (168줄) - FastAPI 의존성 주입

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.5.1 | `get_current_user()` - 유효한 토큰 | unit test | 2개 | ⭐⭐⭐ |
| 1.5.2 | `get_current_user()` - 토큰 없음 | unit test | 1개 | ⭐⭐⭐ |
| 1.5.3 | `get_current_user()` - 만료된 토큰 | unit test | 1개 | ⭐⭐⭐ |
| 1.5.4 | `get_current_user()` - 잘못된 토큰 | unit test | 1개 | ⭐⭐⭐ |
| 1.5.5 | `get_current_admin()` - 관리자 권한 | unit test | 2개 | ⭐⭐⭐ |
| 1.5.6 | `get_current_admin()` - 일반 사용자 | unit test | 1개 | ⭐⭐⭐ |
| 1.5.7 | `get_db()` 세션 제공 | unit test | 1개 | ⭐⭐ |
| 1.5.8 | 의존성 체인 (multiple dependencies) | integration test | 1개 | ⭐⭐⭐ |

**합계**: 8개 테스트 (약 3-4시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_dependencies.py
import pytest
from fastapi import Depends
from app.core.dependencies import get_current_user, get_current_admin
from app.core.exceptions import UnauthorizedException, ForbiddenException
from app.core.security import create_access_token

@pytest.mark.asyncio
async def test_get_current_user_valid_token():
    """유효한 토큰으로 현재 사용자 조회"""
    data = {"sub": "user@example.com", "role": "user"}
    token = await create_access_token(data)

    # mock request 생성
    from unittest.mock import MagicMock
    request = MagicMock()
    request.headers = {"Authorization": f"Bearer {token}"}

    user = await get_current_user(request)
    assert user is not None

@pytest.mark.asyncio
async def test_get_current_user_no_token():
    """토큰 없이 현재 사용자 조회 - 실패"""
    from unittest.mock import MagicMock
    request = MagicMock()
    request.headers = {}

    with pytest.raises(UnauthorizedException):
        await get_current_user(request)

@pytest.mark.asyncio
async def test_get_current_admin_success():
    """관리자 권한 확인 - 성공"""
    data = {"sub": "admin@example.com", "role": "admin"}
    token = await create_access_token(data)

    from unittest.mock import MagicMock
    request = MagicMock()
    request.headers = {"Authorization": f"Bearer {token}"}

    admin = await get_current_admin(request)
    assert admin is not None

@pytest.mark.asyncio
async def test_get_current_admin_denied():
    """관리자 권한 확인 - 거부 (일반 사용자)"""
    data = {"sub": "user@example.com", "role": "user"}
    token = await create_access_token(data)

    from unittest.mock import MagicMock
    request = MagicMock()
    request.headers = {"Authorization": f"Bearer {token}"}

    with pytest.raises(ForbiddenException):
        await get_current_admin(request)
```

---

### 1.6 logging.py (93줄) - 로깅 시스템

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.6.1 | 로거 초기화 | unit test | 1개 | ⭐ |
| 1.6.2 | 로그 레벨 설정 | unit test | 4개 | ⭐ |
| 1.6.3 | 구조화된 로깅 (JSON) | unit test | 2개 | ⭐⭐ |
| 1.6.4 | 로그 포맷 | unit test | 1개 | ⭐ |
| 1.6.5 | 커스텀 필드 추가 | unit test | 1개 | ⭐⭐ |

**합계**: 5개 테스트 (약 1-2시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_logging.py
import logging
from app.core.logging import setup_logging, get_logger

def test_logger_creation():
    """로거 생성 테스트"""
    logger = get_logger("test_module")
    assert logger is not None
    assert isinstance(logger, logging.Logger)

def test_logging_levels():
    """로그 레벨 설정 테스트"""
    logger = get_logger("test_module")

    # 모든 로그 레벨 테스트
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")

    # 실제 로그가 출력되는지 확인 필요 (caplog fixture 사용)

def test_structured_logging(caplog):
    """구조화된 로깅 테스트"""
    logger = get_logger("test_module")

    with caplog.at_level(logging.INFO):
        logger.info("Test", extra={"user_id": "123", "action": "login"})

    # 로그가 JSON 형식인지 확인
    assert "user_id" in caplog.text or "123" in caplog.text
```

---

### 1.7 error_handler.py (110줄) - 글로벌 에러 처리

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 1.7.1 | VeoException 핸들러 | unit test | 3개 | ⭐⭐ |
| 1.7.2 | HTTPException 핸들러 | unit test | 3개 | ⭐⭐ |
| 1.7.3 | RequestValidationError 핸들러 | unit test | 3개 | ⭐⭐ |
| 1.7.4 | 일반 Exception 핸들러 | unit test | 2개 | ⭐⭐ |
| 1.7.5 | 에러 응답 포맷 | unit test | 1개 | ⭐ |

**합계**: 5개 테스트 (약 2-3시간)

**테스트 코드 작성 예시**:
```python
# tests/test_core_error_handler.py
from fastapi import FastAPI
from starlette.testclient import TestClient
from app.core.error_handler import setup_error_handlers
from app.core.exceptions import BadRequestException

def test_error_handler_veo_exception():
    """VeoException 핸들러 테스트"""
    app = FastAPI()
    setup_error_handlers(app)

    @app.get("/test")
    async def test_endpoint():
        raise BadRequestException("Test error message")

    client = TestClient(app)
    response = client.get("/test")

    assert response.status_code == 400
    assert "Test error message" in response.json()["detail"]

def test_error_response_format():
    """에러 응답 포맷 테스트"""
    app = FastAPI()
    setup_error_handlers(app)

    @app.get("/test")
    async def test_endpoint():
        raise BadRequestException("Invalid request")

    client = TestClient(app)
    response = client.get("/test")

    data = response.json()
    assert "detail" in data
    assert "error_code" in data or "status_code" in data
```

---

## 🔷 Part 2: Utils 모듈 테스트 (809줄)

### 2.1 constants.py (124줄) - 상수 정의

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 2.1.1 | 상수 존재 확인 | unit test | 10개 | ⭐ |
| 2.1.2 | USER_ROLES 유효성 | unit test | 1개 | ⭐ |
| 2.1.3 | VIDEO_MODELS 유효성 | unit test | 1개 | ⭐ |
| 2.1.4 | VIDEO_RESOLUTIONS 유효성 | unit test | 1개 | ⭐ |
| 2.1.5 | VIDEO_DURATIONS 유효성 | unit test | 1개 | ⭐ |
| 2.1.6 | PAYMENT_STATUS 유효성 | unit test | 1개 | ⭐ |
| 2.1.7 | 상수 중복 확인 | unit test | 1개 | ⭐ |

**합계**: 7개 테스트 (약 1시간)

**테스트 코드 작성 예시**:
```python
# tests/test_utils_constants.py
from app.utils.constants import USER_ROLES, VIDEO_MODELS, VIDEO_RESOLUTIONS, PAYMENT_STATUS

def test_user_roles_exist():
    """USER_ROLES 상수 존재 확인"""
    assert hasattr(USER_ROLES, 'USER')
    assert hasattr(USER_ROLES, 'ADMIN')
    assert hasattr(USER_ROLES, 'MODERATOR')

def test_video_models_valid():
    """VIDEO_MODELS의 유효한 값 확인"""
    valid_models = ['GOOGLE_VEO', 'OPENAI_SORA']

    # 실제 상수가 유효한 값을 포함하는지 확인
    for model in valid_models:
        assert hasattr(VIDEO_MODELS, model) or model in VIDEO_MODELS.values()

def test_payment_status_values():
    """PAYMENT_STATUS 값 확인"""
    expected_statuses = ['PENDING', 'COMPLETED', 'FAILED', 'REFUNDED']

    for status in expected_statuses:
        assert hasattr(PAYMENT_STATUS, status) or status in PAYMENT_STATUS.values()

def test_no_duplicate_constants():
    """상수 중복 확인"""
    all_constants = []

    for const in [USER_ROLES, VIDEO_MODELS, VIDEO_RESOLUTIONS, PAYMENT_STATUS]:
        all_constants.extend(const.values() if hasattr(const, 'values') else const)

    # 중복 확인
    assert len(all_constants) == len(set(all_constants))
```

---

### 2.2 validators.py (169줄) - 입력 검증

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 2.2.1 | `validate_email()` - 유효한 이메일 | unit test | 5개 | ⭐ |
| 2.2.2 | `validate_email()` - 잘못된 이메일 | unit test | 5개 | ⭐ |
| 2.2.3 | `validate_password()` - 유효한 비밀번호 | unit test | 3개 | ⭐ |
| 2.2.4 | `validate_password()` - 약한 비밀번호 | unit test | 5개 | ⭐⭐ |
| 2.2.5 | `validate_credit_amount()` - 유효한 금액 | unit test | 3개 | ⭐ |
| 2.2.6 | `validate_credit_amount()` - 잘못된 금액 | unit test | 3개 | ⭐ |
| 2.2.7 | `validate_video_duration()` - 유효한 길이 | unit test | 3개 | ⭐ |
| 2.2.8 | `validate_video_duration()` - 잘못된 길이 | unit test | 3개 | ⭐ |
| 2.2.9 | `validate_video_model()` - 유효한 모델 | unit test | 2개 | ⭐ |
| 2.2.10 | `validate_video_model()` - 잘못된 모델 | unit test | 1개 | ⭐ |

**합계**: 30개 테스트 (약 3-4시간)

**테스트 코드 작성 예시**:
```python
# tests/test_utils_validators.py
import pytest
from app.utils.validators import (
    validate_email, validate_password, validate_credit_amount,
    validate_video_duration, validate_video_model
)
from app.core.exceptions import ValidationException

def test_validate_email_valid():
    """유효한 이메일 검증"""
    valid_emails = [
        "user@example.com",
        "john.doe@company.co.uk",
        "test+tag@example.com"
    ]

    for email in valid_emails:
        assert validate_email(email) is True

def test_validate_email_invalid():
    """잘못된 이메일 검증"""
    invalid_emails = [
        "invalid",
        "user@",
        "@example.com",
        "user @example.com"
    ]

    for email in invalid_emails:
        assert validate_email(email) is False

def test_validate_password_strong():
    """강력한 비밀번호 검증"""
    strong_passwords = [
        "SecurePassword123!",
        "MyP@ssw0rd2025",
        "Complex#Pass9999"
    ]

    for password in strong_passwords:
        assert validate_password(password) is True

def test_validate_password_weak():
    """약한 비밀번호 검증"""
    weak_passwords = [
        "123456",           # 숫자만
        "password",         # 소문자만
        "PASSWORD",         # 대문자만
        "Pass123",          # 특수문자 없음
        "P@ss"              # 8자 미만
    ]

    for password in weak_passwords:
        assert validate_password(password) is False

def test_validate_credit_amount_valid():
    """유효한 크레딧 금액 검증"""
    valid_amounts = [1, 10, 100, 1000]

    for amount in valid_amounts:
        assert validate_credit_amount(amount) is True

def test_validate_credit_amount_invalid():
    """잘못된 크레딧 금액 검증"""
    invalid_amounts = [0, -10, 0.5]  # 0 이하, 소수점

    for amount in invalid_amounts:
        assert validate_credit_amount(amount) is False

def test_validate_video_duration_valid():
    """유효한 비디오 길이 검증"""
    valid_durations = [5, 10, 15, 30, 60]

    for duration in valid_durations:
        assert validate_video_duration(duration) is True

def test_validate_video_duration_invalid():
    """잘못된 비디오 길이 검증"""
    invalid_durations = [0, 3, 120, -5]

    for duration in invalid_durations:
        assert validate_video_duration(duration) is False
```

---

### 2.3 converters.py (259줄) - 타입 변환

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 2.3.1 | `to_uuid()` - 유효한 UUID | unit test | 3개 | ⭐ |
| 2.3.2 | `to_uuid()` - 잘못된 UUID | unit test | 3개 | ⭐ |
| 2.3.3 | `to_int()` - 문자열 → 정수 | unit test | 3개 | ⭐ |
| 2.3.4 | `to_int()` - 실패 케이스 | unit test | 2개 | ⭐ |
| 2.3.5 | `to_float()` - 문자열 → 실수 | unit test | 3개 | ⭐ |
| 2.3.6 | `to_float()` - 실패 케이스 | unit test | 2개 | ⭐ |
| 2.3.7 | `to_bool()` - 문자열 → 불린 | unit test | 4개 | ⭐ |
| 2.3.8 | `to_datetime()` - 문자열 → datetime | unit test | 3개 | ⭐⭐ |
| 2.3.9 | `to_date()` - 문자열 → date | unit test | 3개 | ⭐⭐ |
| 2.3.10 | `datetime_to_timestamp()` | unit test | 2개 | ⭐ |
| 2.3.11 | `timestamp_to_datetime()` | unit test | 2개 | ⭐ |

**합계**: 28개 테스트 (약 3-4시간)

**테스트 코드 작성 예시**:
```python
# tests/test_utils_converters.py
import uuid
from datetime import datetime, date
from app.utils.converters import (
    to_uuid, to_int, to_float, to_bool, to_datetime, to_date,
    datetime_to_timestamp, timestamp_to_datetime
)

def test_to_uuid_valid():
    """유효한 UUID 변환"""
    valid_uuids = [
        str(uuid.uuid4()),
        "550e8400-e29b-41d4-a716-446655440000"
    ]

    for uuid_str in valid_uuids:
        result = to_uuid(uuid_str)
        assert isinstance(result, uuid.UUID)

def test_to_uuid_invalid():
    """잘못된 UUID 변환"""
    invalid_uuids = ["not-a-uuid", "123456", ""]

    for invalid in invalid_uuids:
        with pytest.raises(ValueError):
            to_uuid(invalid)

def test_to_int():
    """문자열 → 정수 변환"""
    assert to_int("123") == 123
    assert to_int("-456") == -456
    assert to_int("0") == 0

def test_to_float():
    """문자열 → 실수 변환"""
    assert to_float("123.45") == 123.45
    assert to_float("123") == 123.0
    assert to_float("-45.67") == -45.67

def test_to_bool():
    """문자열 → 불린 변환"""
    true_values = ["true", "True", "TRUE", "1", "yes", "Yes"]
    false_values = ["false", "False", "FALSE", "0", "no", "No"]

    for val in true_values:
        assert to_bool(val) is True

    for val in false_values:
        assert to_bool(val) is False

def test_datetime_conversions():
    """datetime ↔ timestamp 변환"""
    now = datetime.now()

    # datetime → timestamp → datetime
    timestamp = datetime_to_timestamp(now)
    assert isinstance(timestamp, float) or isinstance(timestamp, int)

    converted_back = timestamp_to_datetime(timestamp)
    # 초 단위로 비교 (밀리초 오차 무시)
    assert abs((now - converted_back).total_seconds()) < 1
```

---

### 2.4 helpers.py (257줄) - 헬퍼 함수

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 2.4.1 | `generate_uuid()` | unit test | 2개 | ⭐ |
| 2.4.2 | `generate_transaction_id()` | unit test | 2개 | ⭐ |
| 2.4.3 | `hash_value()` - SHA256 | unit test | 2개 | ⭐ |
| 2.4.4 | `get_current_timestamp()` | unit test | 2개 | ⭐ |
| 2.4.5 | `format_datetime()` | unit test | 3개 | ⭐ |
| 2.4.6 | `calculate_expiry_date()` | unit test | 3개 | ⭐ |
| 2.4.7 | `deep_merge_dicts()` | unit test | 3개 | ⭐⭐ |
| 2.4.8 | `chunk_list()` | unit test | 3개 | ⭐ |
| 2.4.9 | `get_nested_value()` | unit test | 4개 | ⭐⭐ |
| 2.4.10 | `filter_dict()` | unit test | 2개 | ⭐ |
| 2.4.11 | `retry_on_exception()` 데코레이터 | unit test | 3개 | ⭐⭐⭐ |
| 2.4.12 | `timer_decorator()` 데코레이터 | unit test | 2개 | ⭐⭐ |

**합계**: 32개 테스트 (약 4-5시간)

**테스트 코드 작성 예시**:
```python
# tests/test_utils_helpers.py
import uuid
from datetime import datetime, timedelta
from app.utils.helpers import (
    generate_uuid, generate_transaction_id, hash_value,
    get_current_timestamp, format_datetime, calculate_expiry_date,
    deep_merge_dicts, chunk_list, get_nested_value, filter_dict,
    retry_on_exception, timer_decorator
)

def test_generate_uuid():
    """UUID 생성"""
    uuid1 = generate_uuid()
    uuid2 = generate_uuid()

    assert isinstance(uuid1, (str, uuid.UUID))
    assert isinstance(uuid2, (str, uuid.UUID))
    assert uuid1 != uuid2  # 각각 다른 UUID

def test_generate_transaction_id():
    """거래 ID 생성"""
    tx_id1 = generate_transaction_id()
    tx_id2 = generate_transaction_id()

    assert isinstance(tx_id1, str)
    assert isinstance(tx_id2, str)
    assert tx_id1 != tx_id2
    assert len(tx_id1) > 10

def test_hash_value():
    """SHA256 해싱"""
    value = "test_value"
    hash1 = hash_value(value)
    hash2 = hash_value(value)

    # 같은 입력 → 같은 해시
    assert hash1 == hash2
    # SHA256은 64자 길이
    assert len(hash1) == 64

def test_deep_merge_dicts():
    """딕셔너리 깊은 병합"""
    dict1 = {"a": 1, "b": {"c": 2}}
    dict2 = {"b": {"d": 3}, "e": 4}

    result = deep_merge_dicts(dict1, dict2)

    assert result["a"] == 1
    assert result["b"]["c"] == 2
    assert result["b"]["d"] == 3
    assert result["e"] == 4

def test_chunk_list():
    """리스트 분할"""
    items = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    chunks = chunk_list(items, 3)

    assert len(list(chunks)) == 3
    chunks = chunk_list(items, 3)
    assert next(chunks) == [1, 2, 3]

def test_get_nested_value():
    """중첩 딕셔너리 값 조회"""
    data = {"user": {"profile": {"name": "John"}}}

    assert get_nested_value(data, "user.profile.name") == "John"
    assert get_nested_value(data, "user.email", default="unknown") == "unknown"

def test_retry_on_exception():
    """재시도 데코레이터"""
    call_count = 0

    @retry_on_exception(max_retries=3)
    def flaky_function():
        nonlocal call_count
        call_count += 1
        if call_count < 2:
            raise ValueError("Temporary error")
        return "success"

    result = flaky_function()
    assert result == "success"
    assert call_count == 2  # 1번 실패, 1번 성공
```

---

## 🔷 Part 3: 통합 테스트

### 3.1 기존 통합 테스트 (4개)

#### 테스트 가능한 항목

| # | 항목 | 테스트 파일 | 상태 | 난이도 |
|---|------|-----------|------|--------|
| 3.1.1 | 인증 플로우 | `test_auth_flow.py` | ✅ 구현됨 | ⭐⭐⭐ |
| 3.1.2 | 인증 통합 | `test_auth_integration.py` | ✅ 구현됨 | ⭐⭐⭐ |
| 3.1.3 | 에러 처리 | `test_error_handling.py` | ✅ 구현됨 | ⭐⭐ |
| 3.1.4 | Utils 통합 | `test_utils_integration.py` | ✅ 구현됨 | ⭐⭐ |

**상태**: 4개 파일 존재, 내용 상세 검토 필요

**추천**: 기존 통합 테스트 실행 → 결과 분석 → 추가 테스트 작성

---

### 3.2 추가 통합 테스트 (권장)

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 | 구현 상태 |
|---|------|-----------|----------|--------|---------|
| 3.2.1 | Core + Utils 통합 | integration test | 3개 | ⭐⭐ | ⏳ 계획 |
| 3.2.2 | 설정 + 데이터베이스 | integration test | 2개 | ⭐⭐ | ⏳ 계획 |
| 3.2.3 | 보안 + 의존성 | integration test | 2개 | ⭐⭐⭐ | ⏳ 계획 |
| 3.2.4 | 에러 처리 + 로깅 | integration test | 2개 | ⭐⭐ | ⏳ 계획 |

**합계**: 9개 추가 통합 테스트 (약 2-3시간)

---

## 🔷 Part 4: 설정 및 환경 테스트

### 4.1 환경변수 검증

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 4.1.1 | 필수 환경변수 존재 | unit test | 1개 | ⭐ |
| 4.1.2 | 기본값 설정 | unit test | 1개 | ⭐ |
| 4.1.3 | 환경별 설정 (.env.test) | unit test | 1개 | ⭐ |
| 4.1.4 | 보안 민감 정보 | unit test | 1개 | ⭐⭐ |

**합계**: 4개 테스트 (약 1시간)

---

### 4.2 의존성 검증

#### 테스트 가능한 항목

| # | 항목 | 테스트 방법 | 예상 케이스 | 난이도 |
|---|------|-----------|----------|--------|
| 4.2.1 | 모든 import 가능성 | unit test | 1개 | ⭐ |
| 4.2.2 | 버전 호환성 | integration test | 1개 | ⭐ |
| 4.2.3 | 순환 의존성 없음 | unit test | 1개 | ⭐ |

**합계**: 3개 테스트 (약 1시간)

---

## 📊 전체 테스트 통계

### 현재 상태
- ✅ **기존 테스트**: 96개 (Core + Utils 단위 테스트)
- ✅ **기존 통합 테스트**: 4개 (인증, 에러 처리 등)

### 추천 추가 테스트
- **Core 모듈**: 76개 (예외, 보안, 설정, DB, 의존성, 로깅, 에러 처리)
- **Utils 모듈**: 97개 (상수, 검증, 변환, 헬퍼)
- **통합 테스트**: 13개
- **설정/환경**: 7개

### 전체 테스트 계획
| 카테고리 | 현재 | 추천 | 합계 |
|---------|------|------|------|
| **Core** | 52개 | 76개 | 128개 |
| **Utils** | 44개 | 97개 | 141개 |
| **통합** | 4개 | 13개 | 17개 |
| **설정** | 0개 | 7개 | 7개|
| **합계** | 96개 | 193개 | **289개** |

---

## ⏱️ 예상 소요 시간

| 모듈 | 단계 | 시간 | 누계 |
|------|------|------|------|
| **Core** | 예외 처리 | 1-2h | 1-2h |
| | 보안 | 3-4h | 4-6h |
| | 설정 | 1-2h | 5-8h |
| | DB + 의존성 | 4-5h | 9-13h |
| | 로깅 + 에러 | 2-3h | 11-16h |
| **Utils** | 상수 + 검증 | 4-5h | 15-21h |
| | 변환 + 헬퍼 | 7-9h | 22-30h |
| **통합** | 기존 검증 | 1-2h | 23-32h |
| | 추가 통합 | 2-3h | 25-35h |
| **설정** | 환경 + 의존성 | 2-3h | 27-38h |
| **예상 합계** | | **27-38시간** | |

---

## 🚀 빠른 시작 가이드

### 1단계: 기존 테스트 실행 (30분)
```bash
# 현재 96개 테스트 실행
pytest tests/ -v --cov=app --cov-report=html

# 커버리지 확인 (55.90% → 목표 85%+)
open htmlcov/index.html
```

### 2단계: Core 모듈 추가 테스트 (6-8시간)
```bash
# 우선순위: 보안(3-4h) → 의존성(3-4h) → 기타(2-3h)
pytest tests/test_core_security.py -v
pytest tests/test_core_dependencies.py -v
```

### 3단계: Utils 모듈 추가 테스트 (8-12시간)
```bash
# 우선순위: 검증(3-4h) → 변환(4-5h) → 헬퍼(4-6h)
pytest tests/test_utils_validators.py -v
pytest tests/test_utils_converters.py -v
pytest tests/test_utils_helpers.py -v
```

### 4단계: 통합 테스트 (2-3시간)
```bash
# 기존 통합 테스트 검증
pytest tests/integration/ -v

# 추가 통합 테스트 작성
# tests/integration/test_core_utils_integration.py 등
```

### 5단계: 커버리지 목표 달성 (1시간)
```bash
# 커버리지 85%+ 달성 확인
pytest tests/ --cov=app --cov-report=term-missing --cov-report=html
```

---

## 📝 테스트 작성 체크리스트

### Core 모듈
- [ ] exceptions.py - 26개 예외 클래스 테스트
- [ ] security.py - JWT 및 bcrypt 테스트
- [ ] config.py - 설정 로드 및 검증 테스트
- [ ] database.py - DB 연결 테스트
- [ ] dependencies.py - 의존성 주입 테스트
- [ ] logging.py - 로깅 시스템 테스트
- [ ] error_handler.py - 에러 처리 테스트

### Utils 모듈
- [ ] constants.py - 상수 유효성 테스트
- [ ] validators.py - 입력 검증 테스트
- [ ] converters.py - 타입 변환 테스트
- [ ] helpers.py - 헬퍼 함수 테스트

### 통합 및 설정
- [ ] 기존 통합 테스트 검증
- [ ] 추가 통합 테스트 작성
- [ ] 환경변수 검증
- [ ] 의존성 호환성 검증

---

## 🎯 다음 단계

1. **즉시 수행**:
   - [ ] 기존 96개 테스트 실행
   - [ ] 커버리지 보고서 생성

2. **1-2주 내**:
   - [ ] Core 모듈 76개 추가 테스트 작성
   - [ ] Utils 모듈 97개 추가 테스트 작성

3. **2-3주 내**:
   - [ ] 통합 테스트 13개 추가
   - [ ] 커버리지 85%+ 달성

---

**이 리스트는 현재 구현된 부분(Core + Utils)만 포함합니다.**
**Models, Schemas, Services, API Routes는 구현 후 테스트 가능합니다.**
