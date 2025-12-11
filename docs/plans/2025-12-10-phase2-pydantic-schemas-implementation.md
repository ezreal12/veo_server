# Phase 2: Pydantic Schemas 구현 계획

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents 또는 superpowers:subagent-driven-development로 이 계획을 구현하세요.

**Goal:** SQLAlchemy ORM 모델에 대한 30개 Pydantic 스키마를 TDD 방식으로 구현하여 API 요청/응답 검증

**Architecture:**
- Pydantic v2 기반 데이터 검증
- 각 스키마는 해당 모델과 매핑
- Request/Response/List 패턴으로 구성
- Field validator로 비즈니스 로직 검증
- 6개 파일로 나누어 관리 (auth, user, credit, video, payment, admin)

**Tech Stack:** Pydantic v2, FastAPI (향후), Python 3.11+

---

## Task 분류 (6개 그룹, 병렬 가능)

### 그룹 1: Authentication (3개) - 에이전트 1
- UserSignupRequest
- UserLoginRequest
- TokenResponse

### 그룹 2: User (4개) - 에이전트 2
- UserResponse
- UserUpdateRequest
- UserProfileResponse
- UserListResponse

### 그룹 3: Credit (4개) - 에이전트 3
- CreditResponse
- CreditTransactionResponse
- CreditPurchaseRequest
- CreditHistoryResponse

### 그룹 4: Video (6개) - 에이전트 4
- VideoCreateRequest
- VideoResponse
- VideoListResponse
- VideoJobResponse
- VideoDownloadResponse
- VideoFilterRequest

### 그룹 5: Payment (5개) - 에이전트 5
- PaymentCreateRequest
- PaymentResponse
- RefundRequestCreate
- RefundRequestResponse
- (Pagination 포함)

### 그룹 6: Admin + Error (8개) - 에이전트 6
- AdminDashboardResponse
- AdminUserListResponse
- AdminVideoListResponse
- AdminPaymentListResponse
- AdminSystemStatsResponse
- AdminAuditLogResponse
- PaginatedResponse
- ErrorResponse

---

## Task 1: Authentication Schemas (3개)

**Files:**
- Create: `app/schemas/auth.py`
- Test: `tests/unit/schemas/test_auth.py`
- Modify: `app/schemas/__init__.py`

### Step 1: 테스트 작성

**File:** `tests/unit/schemas/test_auth.py`

```python
import pytest
from pydantic import ValidationError
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse

class TestUserSignupRequest:
    def test_valid_signup_request(self):
        """모든 필드가 유효할 때"""
        data = {
            "email": "user@example.com",
            "username": "testuser",
            "password": "SecurePass123!",
            "first_name": "Test",
            "last_name": "User"
        }
        schema = UserSignupRequest(**data)
        assert schema.email == "user@example.com"
        assert schema.username == "testuser"

    def test_invalid_email(self):
        """이메일 형식 검증"""
        data = {
            "email": "invalid-email",
            "username": "testuser",
            "password": "SecurePass123!"
        }
        with pytest.raises(ValidationError):
            UserSignupRequest(**data)

    def test_password_minimum_length(self):
        """비밀번호 최소 길이 검증"""
        data = {
            "email": "user@example.com",
            "username": "testuser",
            "password": "short"
        }
        with pytest.raises(ValidationError):
            UserSignupRequest(**data)

    def test_required_fields(self):
        """필수 필드 검증"""
        with pytest.raises(ValidationError):
            UserSignupRequest(email="user@example.com")

class TestUserLoginRequest:
    def test_valid_login_request(self):
        """유효한 로그인 요청"""
        data = {
            "email": "user@example.com",
            "password": "Password123!"
        }
        schema = UserLoginRequest(**data)
        assert schema.email == "user@example.com"

    def test_invalid_email_format(self):
        """잘못된 이메일 형식"""
        data = {
            "email": "not-an-email",
            "password": "Password123!"
        }
        with pytest.raises(ValidationError):
            UserLoginRequest(**data)

class TestTokenResponse:
    def test_valid_token_response(self):
        """토큰 응답 생성"""
        data = {
            "access_token": "eyJhbGciOiJIUzI1NiIs...",
            "token_type": "bearer",
            "expires_in": 3600,
            "user_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        schema = TokenResponse(**data)
        assert schema.token_type == "bearer"

    def test_token_type_enum(self):
        """token_type는 'bearer' 만 허용"""
        data = {
            "access_token": "token123",
            "token_type": "invalid",
            "expires_in": 3600,
            "user_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(ValidationError):
            TokenResponse(**data)
```

### Step 2: 테스트 실행 (실패 확인)

```bash
cd /home/ubuntu/veo_server
pytest tests/unit/schemas/test_auth.py -v
```

**예상 결과:**
```
ERROR tests/unit/schemas/test_auth.py - ModuleNotFoundError: No module named 'app.schemas'
```

### Step 3: 스키마 파일 생성 및 구현

**File:** `app/schemas/__init__.py` (새 파일)

```python
"""Pydantic schemas for API requests/responses"""

from .auth import UserSignupRequest, UserLoginRequest, TokenResponse

__all__ = [
    "UserSignupRequest",
    "UserLoginRequest",
    "TokenResponse",
]
```

**File:** `app/schemas/auth.py` (새 파일)

```python
"""Authentication schemas"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID

class UserSignupRequest(BaseModel):
    """사용자 회원가입 요청"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    first_name: Optional[str] = Field(None, max_length=128)
    last_name: Optional[str] = Field(None, max_length=128)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "username": "johndoe",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe"
            }
        }

class UserLoginRequest(BaseModel):
    """사용자 로그인 요청"""
    email: EmailStr
    password: str = Field(..., min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }

class TokenResponse(BaseModel):
    """토큰 응답"""
    access_token: str
    token_type: str = Field(default="bearer", pattern="^bearer$")
    expires_in: int = Field(..., gt=0)
    user_id: UUID

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }
```

### Step 4: 테스트 실행 (성공 확인)

```bash
pytest tests/unit/schemas/test_auth.py -v
```

**예상 결과:**
```
7 passed in 0.45s
```

### Step 5: Commit

```bash
git add app/schemas/__init__.py app/schemas/auth.py tests/unit/schemas/test_auth.py
git commit -m "feat(schemas): add authentication schemas (signup, login, token)"
```

---

## Task 2: User Schemas (4개)

**Files:**
- Create: `app/schemas/user.py`
- Test: `tests/unit/schemas/test_user.py`
- Modify: `app/schemas/__init__.py`

### Step 1: 테스트 작성

**File:** `tests/unit/schemas/test_user.py`

```python
import pytest
from datetime import datetime
from uuid import UUID
from pydantic import ValidationError
from app.schemas.user import (
    UserResponse,
    UserUpdateRequest,
    UserProfileResponse,
    UserListResponse
)

class TestUserResponse:
    def test_valid_user_response(self):
        """유효한 사용자 응답"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "role": "user",
            "is_email_verified": True,
            "created_at": datetime.now().isoformat()
        }
        schema = UserResponse(**data)
        assert schema.username == "testuser"

class TestUserUpdateRequest:
    def test_valid_update(self):
        """유효한 사용자 업데이트"""
        data = {
            "first_name": "Updated",
            "last_name": "Name"
        }
        schema = UserUpdateRequest(**data)
        assert schema.first_name == "Updated"

    def test_partial_update(self):
        """부분 업데이트 (모든 필드 선택사항)"""
        schema = UserUpdateRequest()
        assert schema.first_name is None

class TestUserProfileResponse:
    def test_valid_profile(self):
        """유효한 프로필 응답"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "first_name": "Test",
            "last_name": "User",
            "avatar_url": "https://example.com/avatar.jpg",
            "current_credits": 1000,
            "role": "user",
            "created_at": datetime.now().isoformat()
        }
        schema = UserProfileResponse(**data)
        assert schema.current_credits == 1000

class TestUserListResponse:
    def test_valid_list(self):
        """유효한 사용자 목록"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "role": "user",
            "created_at": datetime.now().isoformat()
        }
        schema = UserListResponse(**data)
        assert schema.username == "testuser"
```

### Step 2-5: 나머지 단계

[동일한 패턴으로 스키마 구현 및 테스트]

---

## Task 3-6: 나머지 스키마 그룹

[동일한 패턴 적용]

---

## 병렬 실행 지침

### 에이전트 1: Authentication (Task 1)
- 3개 스키마 구현
- 7개 테스트 PASS

### 에이전트 2: User (Task 2)
- 4개 스키마 구현
- 10개 테스트 PASS

### 에이전트 3: Credit (Task 3)
- 4개 스키마 구현
- 10개 테스트 PASS

### 에이전트 4: Video (Task 4)
- 6개 스키마 구현
- 15개 테스트 PASS

### 에이전트 5: Payment (Task 5)
- 5개 스키마 구현
- 12개 테스트 PASS

### 에이전트 6: Admin + Error (Task 6)
- 8개 스키마 구현
- 20개 테스트 PASS

---

## 전체 통합 (Task 7)

**목표:** 모든 스키마 최종 통합 및 검증

### Step 1: 모든 스키마 export 확인

**File:** `app/schemas/__init__.py` (최종 버전)

```python
"""Pydantic schemas for API requests/responses"""

from .auth import UserSignupRequest, UserLoginRequest, TokenResponse
from .user import UserResponse, UserUpdateRequest, UserProfileResponse, UserListResponse
from .credit import (
    CreditResponse, CreditTransactionResponse,
    CreditPurchaseRequest, CreditHistoryResponse
)
from .video import (
    VideoCreateRequest, VideoResponse, VideoListResponse,
    VideoJobResponse, VideoDownloadResponse, VideoFilterRequest
)
from .payment import (
    PaymentCreateRequest, PaymentResponse,
    RefundRequestCreate, RefundRequestResponse
)
from .admin import (
    AdminDashboardResponse, AdminUserListResponse, AdminVideoListResponse,
    AdminPaymentListResponse, AdminSystemStatsResponse, AdminAuditLogResponse
)
from .common import PaginatedResponse, ErrorResponse

__all__ = [
    # Auth
    "UserSignupRequest", "UserLoginRequest", "TokenResponse",
    # User
    "UserResponse", "UserUpdateRequest", "UserProfileResponse", "UserListResponse",
    # Credit
    "CreditResponse", "CreditTransactionResponse", "CreditPurchaseRequest", "CreditHistoryResponse",
    # Video
    "VideoCreateRequest", "VideoResponse", "VideoListResponse",
    "VideoJobResponse", "VideoDownloadResponse", "VideoFilterRequest",
    # Payment
    "PaymentCreateRequest", "PaymentResponse", "RefundRequestCreate", "RefundRequestResponse",
    # Admin
    "AdminDashboardResponse", "AdminUserListResponse", "AdminVideoListResponse",
    "AdminPaymentListResponse", "AdminSystemStatsResponse", "AdminAuditLogResponse",
    # Common
    "PaginatedResponse", "ErrorResponse",
]
```

### Step 2: 전체 테스트 실행

```bash
pytest tests/unit/schemas/ -v --tb=short
```

**예상 결과:**
```
75 passed in X.XXs (모든 테스트 PASS)
```

### Step 3: Import 검증

```bash
python -c "from app.schemas import *; print('All schemas imported successfully')"
```

**예상 결과:**
```
All schemas imported successfully
```

### Step 4: Commit

```bash
git add app/schemas/__init__.py tests/unit/schemas/
git commit -m "feat(schemas): complete all 30 pydantic schemas with 100% test coverage"
```

---

## 검증 기준

**성공 조건:**
- ✅ 30개 스키마 모두 구현
- ✅ 75개 이상의 테스트 모두 PASS
- ✅ 100% 스키마 코드 커버리지
- ✅ 모든 스키마 export 가능
- ✅ 모든 필드 검증 규칙 적용
- ✅ 예제 (Config.json_schema_extra) 포함

**실패 조건:**
- ❌ 테스트 미충족
- ❌ Import 오류
- ❌ 필드 타입 오류
- ❌ 검증 로직 누락

---

## 예상 결과

```
Phase 2 완료 후:

✅ 30개 Pydantic 스키마
✅ 75+개 테스트 모두 PASS
✅ 100% 코드 커버리지
✅ 600+줄 스키마 코드
✅ 6개 스키마 파일
✅ 준비 완료: Phase 3 (FastAPI Endpoints)
```

---

**계획 작성일**: 2025-12-10
**예상 소요 시간**: 3-5일
**병렬 처리**: 6개 에이전트 동시 실행 가능
