# VEO Server - Admin 기능 명세서 (기술팀 중심)

**작성일**: 2025-12-19
**대상 독자**: 개발자, QA 엔지니어
**문서 버전**: 1.0
**프로젝트**: VEO Server - Video Generation API Platform

---

## 목차

1. [개요](#1-개요)
2. [기능 영역별 상세 설계](#2-기능-영역별-상세-설계)
3. [엔드포인트 상세 명세](#3-엔드포인트-상세-명세)
4. [데이터 모델](#4-데이터-모델)
5. [권한 및 보안](#5-권한-및-보안)
6. [테스트 케이스](#6-테스트-케이스)
7. [에러 처리](#7-에러-처리)

---

## 1. 개요

### 1.1 Admin 기능의 기술 범위

VEO Server의 Admin 기능은 관리자가 시스템을 운영하고 모니터링할 수 있는 백엔드 API 및 프론트엔드 대시보드를 제공합니다.

**핵심 기능**:
- 회원 관리 (User Management)
- 크레딧 관리 (Credit Management)
- 결제 관리 (Payment Management)
- 시스템 관리 (System Management)
- 감사 로그 (Audit Logging)

### 1.2 기술 스택

**백엔드**:
- FastAPI (Python 3.11+)
- SQLAlchemy 2.0 (Async)
- PostgreSQL 14+
- Pydantic v2 (Validation)

**인증/권한**:
- JWT (JSON Web Tokens)
- Role-based Access Control (RBAC)
- HS256 서명

**프론트엔드** (향후 구현):
- Next.js 14+
- TypeScript
- shadcn/ui

### 1.3 권한 구조 (Role-based Access)

```python
# 역할 정의 (UserRole Enum)
class UserRole(str, Enum):
    USER = "user"          # 일반 사용자
    PREMIUM = "premium"    # 프리미엄 사용자
    ADMIN = "admin"        # 관리자

# Admin 권한 검증
async def verify_admin(current_user: dict = Depends(get_current_user)):
    """관리자 역할 검증"""
    if current_user.get("role") != "admin":
        raise InsufficientPermissions("Admin access required")
    return current_user
```

**권한 검증 프로세스**:
1. JWT 토큰에서 `role` 필드 추출
2. `role == "admin"` 확인
3. 실패 시 `403 Forbidden` 반환

---

## 2. 기능 영역별 상세 설계

### 2.1 회원 관리 (User Management)

#### 2.1.1 기능 개요

관리자가 시스템의 모든 사용자를 조회, 수정, 관리할 수 있는 기능입니다.

**제공 기능**:
- 사용자 계정 활성화/비활성화
- 사용자 삭제 (소프트 삭제)
- 사용자 정보 수정
- 감사 로그 자동 기록

#### 2.1.2 데이터베이스 스키마

```python
# User 모델 (app/models/user.py)
class User(BaseModel):
    __tablename__ = "users"

    # 기본 정보
    id: UUID = Column(GUID, primary_key=True, default=uuid4)
    email: str = Column(String(254), unique=True, index=True, nullable=False)
    password_hash: str = Column(String(255), nullable=False)

    # 권한
    role: UserRole = Column(Enum(UserRole), default=UserRole.USER, nullable=False)

    # 상태
    is_active: bool = Column(Boolean, default=True, nullable=False)

    # 타임스탬프
    created_at: datetime
    updated_at: datetime

    # 관계
    audit_logs: list[AuditLog] = relationship("AuditLog", back_populates="user")
```

#### 2.1.3 비즈니스 로직

**사용자 관리 작업** (AdminService.manage_users):

```python
async def manage_users(
    db: AsyncSession,
    admin_id: UUID,
    user_id: UUID,
    action: str,  # "enable", "disable", "delete"
    reason: Optional[str] = None
) -> User:
    """
    사용자 계정 관리.

    Args:
        db: 데이터베이스 세션
        admin_id: 관리자 ID
        user_id: 대상 사용자 ID
        action: 수행할 작업 (enable/disable/delete)
        reason: 작업 사유 (선택사항)

    Returns:
        User: 업데이트된 사용자 객체

    Raises:
        UserNotFound: 사용자가 존재하지 않음
        AdminActionError: 잘못된 action 값
    """
    # 1. 사용자 조회
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalars().first()

    if not user:
        raise UserNotFound(f"User {user_id} not found")

    # 2. 작업 수행
    if action == "disable":
        user.is_active = False
        action_type = "USER_DISABLE"
    elif action == "enable":
        user.is_active = True
        action_type = "USER_ENABLE"
    elif action == "delete":
        action_type = "USER_DELETE"
        # 사용자 삭제 (실제 삭제)
        await db.delete(user)
        await db.commit()
        # AdminAction 로그 기록
        await create_admin_action(
            db=db,
            admin_id=admin_id,
            action_type=action_type,
            target_resource="user",
            target_id=user_id,
            reason=reason
        )
        return user  # 삭제된 사용자 스냅샷 반환
    else:
        raise AdminActionError(f"Invalid action: {action}")

    # 3. DB 커밋
    await db.commit()
    await db.refresh(user)

    # 4. 감사 로그 기록
    await create_admin_action(
        db=db,
        admin_id=admin_id,
        action_type=action_type,
        target_resource="user",
        target_id=user_id,
        reason=reason
    )

    return user
```

---

### 2.2 크레딧 관리 (Credit Management)

#### 2.2.1 기능 개요

관리자가 사용자의 크레딧을 직접 조정할 수 있는 기능입니다. 모든 조정은 감사 추적을 위해 기록됩니다.

**제공 기능**:
- 크레딧 추가 (보상, 프로모션)
- 크레딧 차감 (정책 수정)
- 조정 이력 추적

#### 2.2.2 데이터베이스 스키마

```python
# Credit 모델 (app/models/credit.py)
class Credit(BaseModel):
    __tablename__ = "credits"

    id: UUID
    user_id: UUID = Column(GUID, ForeignKey("users.id"))
    balance: int = Column(Integer, default=0, nullable=False)
    reserved: int = Column(Integer, default=0, nullable=False)

    # 관계
    user = relationship("User", back_populates="credit")
    transactions = relationship("CreditTransaction", back_populates="credit")

# CreditTransaction 모델
class CreditTransaction(BaseModel):
    __tablename__ = "credit_transactions"

    id: UUID
    credit_id: UUID = Column(GUID, ForeignKey("credits.id"))
    user_id: UUID = Column(GUID, ForeignKey("users.id"))

    # 거래 정보
    amount: int = Column(Integer, nullable=False)  # 양수: 추가, 음수: 차감
    transaction_type: CreditTransactionType

    # 메타데이터
    description: str = Column(String(512))
    reference_type: str = Column(String(50), nullable=True)
    reference_id: UUID = Column(GUID, nullable=True)

    # 타임스탬프
    created_at: datetime
```

#### 2.2.3 비즈니스 로직

관리자가 크레딧을 직접 조정하는 기능은 현재 구현되어 있지 않습니다. 향후 구현 시 다음과 같은 로직이 필요합니다:

**필요한 구현**:
1. `AdminService.adjust_credit()` 메소드
2. 동시성 제어 (Optimistic Locking)
3. 조정 사유 필수 입력
4. 감사 로그 자동 기록

---

### 2.3 결제 관리 (Payment Management)

#### 2.3.1 기능 개요

관리자가 결제 내역을 조회하고 환불을 처리할 수 있는 기능입니다.

**제공 기능**:
- 결제 내역 조회
- 환불 처리 (Stripe 통합)
- 결제 통계 조회

#### 2.3.2 데이터베이스 스키마

```python
# Payment 모델 (app/models/payment.py)
class Payment(BaseModel):
    __tablename__ = "payments"

    id: UUID
    user_id: UUID = Column(GUID, ForeignKey("users.id"))

    # 결제 정보
    amount: Decimal = Column(Numeric(10, 2), nullable=False)
    currency: str = Column(String(3), default="USD", nullable=False)
    status: PaymentStatus

    # Stripe 정보
    stripe_payment_intent_id: str = Column(String(255), unique=True)
    stripe_charge_id: str = Column(String(255), nullable=True)

    # 크레딧
    credits_amount: int = Column(Integer, nullable=False)

    # 타임스탬프
    created_at: datetime
    completed_at: datetime = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", back_populates="payments")
    transactions = relationship("PaymentTransaction")
```

#### 2.3.3 환불 처리

환불 처리 기능은 현재 구현되어 있지 않습니다. 향후 구현 시 다음이 필요합니다:

**필요한 구현**:
1. `AdminService.refund_payment()` 메소드
2. Stripe Refund API 통합
3. RefundRequest 모델 생성
4. 사용자 알림 (이메일)

---

### 2.4 시스템 관리 (System Management)

#### 2.4.1 기능 개요

시스템 설정, Feature Flags, API 키 관리 등을 수행합니다.

**현재 구현된 기능**:
- 시스템 설정 관리 (`SystemConfig`)
- Feature Flags 관리 (`FeatureFlag`)

#### 2.4.2 데이터베이스 스키마

**필요한 모델** (현재 미구현):

```python
# SystemConfig 모델 (필요)
class SystemConfig(BaseModel):
    __tablename__ = "system_configs"

    id: UUID
    key: str = Column(String(100), unique=True, nullable=False)
    value: dict = Column(JSON, nullable=False)
    description: str = Column(String(512), nullable=True)

    created_at: datetime
    updated_at: datetime

# FeatureFlag 모델 (필요)
class FeatureFlag(BaseModel):
    __tablename__ = "feature_flags"

    id: UUID
    name: str = Column(String(100), unique=True, nullable=False)
    enabled: bool = Column(Boolean, default=False, nullable=False)
    description: str = Column(String(512), nullable=True)

    created_at: datetime
    updated_at: datetime
```

#### 2.4.3 비즈니스 로직

**시스템 설정 관리** (AdminService.manage_system_config):

```python
async def manage_system_config(
    db: AsyncSession,
    key: str,
    value: Dict[str, Any],
    description: Optional[str] = None
) -> SystemConfig:
    """
    시스템 설정 생성 또는 업데이트.

    Args:
        db: 데이터베이스 세션
        key: 설정 키
        value: 설정 값 (JSON)
        description: 설정 설명 (선택사항)

    Returns:
        SystemConfig: 생성/업데이트된 설정
    """
    # 기존 설정 확인
    stmt = select(SystemConfig).where(SystemConfig.key == key)
    result = await db.execute(stmt)
    config = result.scalars().first()

    if config:
        # 업데이트
        config.value = value
        if description:
            config.description = description
    else:
        # 생성
        config = SystemConfig(
            key=key,
            value=value,
            description=description
        )
        db.add(config)

    await db.commit()
    await db.refresh(config)

    return config
```

**Feature Flags 관리** (AdminService.manage_feature_flags):

```python
async def manage_feature_flags(
    db: AsyncSession,
    name: str,
    enabled: bool,
    description: Optional[str] = None
) -> FeatureFlag:
    """
    Feature Flag 생성 또는 토글.

    Args:
        db: 데이터베이스 세션
        name: Feature Flag 이름
        enabled: 활성화 여부
        description: 설명 (선택사항)

    Returns:
        FeatureFlag: 생성/업데이트된 Feature Flag
    """
    # 기존 플래그 확인
    stmt = select(FeatureFlag).where(FeatureFlag.name == name)
    result = await db.execute(stmt)
    flag = result.scalars().first()

    if flag:
        # 업데이트
        flag.enabled = enabled
        if description:
            flag.description = description
    else:
        # 생성
        flag = FeatureFlag(
            name=name,
            enabled=enabled,
            description=description
        )
        db.add(flag)

    await db.commit()
    await db.refresh(flag)

    return flag
```

---

### 2.5 감사 로그 (Audit Logging)

#### 2.5.1 기능 개요

모든 관리자 작업을 기록하여 투명성과 책임 추적성을 보장합니다.

**기록 대상**:
- 관리자 작업 (사용자 수정, 크레딧 조정, 환불 등)
- 작업 시간
- 작업 관리자
- 작업 대상 리소스
- 작업 이유

#### 2.5.2 데이터베이스 스키마

**AdminAction 모델** (필요, 현재 미구현):

```python
# AdminAction 모델 (필요)
class AdminAction(BaseModel):
    __tablename__ = "admin_actions"

    id: UUID
    admin_id: UUID = Column(GUID, ForeignKey("users.id"), nullable=False)

    # 작업 정보
    action_type: str = Column(String(50), nullable=False)
    target_resource: str = Column(String(50), nullable=False)
    target_id: UUID = Column(GUID, nullable=False)

    # 상세
    reason: str = Column(String(500), nullable=True)

    # 타임스탬프
    created_at: datetime

    # 인덱스
    __table_args__ = (
        Index("idx_admin_actions_admin_id", "admin_id"),
        Index("idx_admin_actions_created_at", "created_at"),
    )
```

**현재 구현된 모델**: `AuditLog` (app/models/logging.py)

```python
# AuditLog 모델 (기존)
class AuditLog(BaseModel):
    __tablename__ = "audit_logs"

    user_id: UUID = Column(GUID, ForeignKey("users.id"), nullable=False)
    action: AuditAction = Column(Enum(AuditAction), nullable=False)

    # 상세
    description: str = Column(String(512), nullable=True)
    resource_type: str = Column(String(50), nullable=True)
    resource_id: str = Column(String(128), nullable=True)

    # 변경 추적
    old_value: str = Column(String(2048), nullable=True)
    new_value: str = Column(String(2048), nullable=True)

    # 클라이언트 정보
    ip_address: str = Column(String(45), nullable=True)
    user_agent: str = Column(String(512), nullable=True)

    # 결과
    status: str = Column(String(50), nullable=False, default="success")
    error_message: str = Column(String(512), nullable=True)
```

#### 2.5.3 비즈니스 로직

**관리자 작업 기록** (AdminService.create_admin_action):

```python
async def create_admin_action(
    db: AsyncSession,
    admin_id: UUID,
    action_type: str,
    target_resource: str,
    target_id: UUID,
    reason: Optional[str] = None
) -> AdminAction:
    """
    관리자 작업 로그 생성.

    Args:
        db: 데이터베이스 세션
        admin_id: 관리자 ID
        action_type: 작업 유형 (USER_DISABLE, CREDIT_ADJUST 등)
        target_resource: 대상 리소스 유형 (user, credit, payment 등)
        target_id: 대상 리소스 ID
        reason: 작업 사유 (선택사항)

    Returns:
        AdminAction: 생성된 작업 로그

    Raises:
        UserNotFound: 관리자 사용자가 존재하지 않음
    """
    # 관리자 존재 확인
    stmt = select(User).where(User.id == admin_id)
    result = await db.execute(stmt)
    admin = result.scalars().first()

    if not admin:
        raise UserNotFound(f"Admin user {admin_id} not found")

    # 작업 로그 생성
    action = AdminAction(
        admin_id=admin_id,
        action_type=action_type,
        target_resource=target_resource,
        target_id=target_id,
        reason=reason
    )

    db.add(action)
    await db.commit()
    await db.refresh(action)

    return action
```

**감사 로그 조회** (AdminService.get_action_history):

```python
async def get_action_history(
    db: AsyncSession,
    admin_id: Optional[UUID] = None,
    action_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
) -> List[AdminAction]:
    """
    관리자 작업 이력 조회.

    Args:
        db: 데이터베이스 세션
        admin_id: 특정 관리자 필터 (선택사항)
        action_type: 작업 유형 필터 (선택사항)
        limit: 최대 결과 수 (기본 50)
        offset: 결과 건너뛰기 수 (기본 0)

    Returns:
        List[AdminAction]: 작업 로그 목록
    """
    stmt = select(AdminAction).order_by(desc(AdminAction.created_at))

    # 필터 적용
    if admin_id:
        stmt = stmt.where(AdminAction.admin_id == admin_id)
    if action_type:
        stmt = stmt.where(AdminAction.action_type == action_type)

    # 페이지네이션
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    return list(result.scalars().all())
```

---

## 3. 엔드포인트 상세 명세

### 3.1 엔드포인트 목록

**Admin 라우터**: `/api/v1/admin`

| HTTP 메소드 | 경로 | 기능 | 권한 |
|-------------|------|------|------|
| POST | `/admin/actions` | 관리자 작업 로그 생성 | Admin |
| GET | `/admin/actions/history` | 작업 이력 조회 | Admin |
| PUT | `/admin/users/{user_id}` | 사용자 관리 | Admin |
| POST | `/admin/config` | 시스템 설정 관리 | Admin |
| POST | `/admin/features` | Feature Flags 관리 | Admin |

### 3.2 엔드포인트 상세

#### 3.2.1 관리자 작업 로그 생성

**엔드포인트**: `POST /api/v1/admin/actions`

**설명**: 관리자 작업을 로그에 기록합니다.

**권한**: Admin 역할 필수

**요청 본문**:
```json
{
  "action_type": "USER_DISABLE",
  "target_resource": "user",
  "target_id": "550e8400-e29b-41d4-a716-446655440000",
  "reason": "Policy violation detected"
}
```

**요청 필드**:
- `action_type` (string, 필수): 작업 유형 (USER_DISABLE, USER_DELETE 등)
- `target_resource` (string, 필수): 대상 리소스 유형 (user, credit, payment 등)
- `target_id` (UUID, 필수): 대상 리소스 ID
- `reason` (string, 선택): 작업 사유

**응답** (201 Created):
```json
{
  "data": {
    "id": "650e8400-e29b-41d4-a716-446655440001",
    "admin_id": "750e8400-e29b-41d4-a716-446655440002",
    "action_type": "USER_DISABLE",
    "target_resource": "user",
    "target_id": "550e8400-e29b-41d4-a716-446655440000",
    "reason": "Policy violation detected",
    "created_at": "2025-12-19T10:30:00Z"
  }
}
```

**에러 응답**:
- `400 Bad Request`: 필수 필드 누락
- `401 Unauthorized`: 인증 토큰 없음/만료
- `403 Forbidden`: Admin 역할 아님
- `404 Not Found`: 관리자 사용자 없음

**curl 테스트 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/admin/actions \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "USER_DISABLE",
    "target_resource": "user",
    "target_id": "550e8400-e29b-41d4-a716-446655440000",
    "reason": "Policy violation detected"
  }'
```

---

#### 3.2.2 작업 이력 조회

**엔드포인트**: `GET /api/v1/admin/actions/history`

**설명**: 관리자 작업 이력을 조회합니다.

**권한**: Admin 역할 필수

**쿼리 파라미터**:
- `admin_id` (UUID, 선택): 특정 관리자 필터
- `action_type` (string, 선택): 작업 유형 필터
- `limit` (int, 선택, 기본값=50): 최대 결과 수
- `offset` (int, 선택, 기본값=0): 결과 건너뛰기 수

**요청 예시**:
```
GET /api/v1/admin/actions/history?action_type=USER_DISABLE&limit=10&offset=0
```

**응답** (200 OK):
```json
{
  "data": [
    {
      "id": "650e8400-e29b-41d4-a716-446655440001",
      "admin_id": "750e8400-e29b-41d4-a716-446655440002",
      "action_type": "USER_DISABLE",
      "target_resource": "user",
      "target_id": "550e8400-e29b-41d4-a716-446655440000",
      "reason": "Policy violation detected",
      "created_at": "2025-12-19T10:30:00Z"
    },
    {
      "id": "660e8400-e29b-41d4-a716-446655440003",
      "admin_id": "750e8400-e29b-41d4-a716-446655440002",
      "action_type": "USER_ENABLE",
      "target_resource": "user",
      "target_id": "550e8400-e29b-41d4-a716-446655440000",
      "reason": "User appeal accepted",
      "created_at": "2025-12-18T14:20:00Z"
    }
  ]
}
```

**에러 응답**:
- `401 Unauthorized`: 인증 토큰 없음/만료
- `403 Forbidden`: Admin 역할 아님

**curl 테스트 예시**:
```bash
curl -X GET "http://localhost:8000/api/v1/admin/actions/history?limit=10&offset=0" \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN"
```

---

#### 3.2.3 사용자 관리

**엔드포인트**: `PUT /api/v1/admin/users/{user_id}`

**설명**: 사용자 계정을 관리합니다 (활성화/비활성화/삭제).

**권한**: Admin 역할 필수

**경로 파라미터**:
- `user_id` (UUID, 필수): 대상 사용자 ID

**요청 본문**:
```json
{
  "action": "disable",
  "reason": "Spam activity detected"
}
```

**요청 필드**:
- `action` (string, 필수): 작업 유형 (`enable`, `disable`, `delete`)
- `reason` (string, 선택): 작업 사유

**응답** (200 OK):
```json
{
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "user@example.com",
    "is_active": false,
    "created_at": "2025-12-01T10:00:00Z",
    "updated_at": "2025-12-19T10:30:00Z"
  }
}
```

**에러 응답**:
- `400 Bad Request`: `action` 필드 누락 또는 잘못된 값
- `401 Unauthorized`: 인증 토큰 없음/만료
- `403 Forbidden`: Admin 역할 아님
- `404 Not Found`: 사용자 없음

**curl 테스트 예시**:
```bash
# 사용자 비활성화
curl -X PUT http://localhost:8000/api/v1/admin/users/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "disable",
    "reason": "Spam activity detected"
  }'

# 사용자 활성화
curl -X PUT http://localhost:8000/api/v1/admin/users/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "enable",
    "reason": "User appeal accepted"
  }'

# 사용자 삭제
curl -X PUT http://localhost:8000/api/v1/admin/users/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "delete",
    "reason": "User requested account deletion"
  }'
```

---

#### 3.2.4 시스템 설정 관리

**엔드포인트**: `POST /api/v1/admin/config`

**설명**: 시스템 설정을 생성하거나 업데이트합니다.

**권한**: Admin 역할 필수

**요청 본문**:
```json
{
  "key": "video_generation_timeout",
  "value": {
    "timeout_seconds": 300,
    "retry_count": 3
  },
  "description": "Video generation timeout settings"
}
```

**요청 필드**:
- `key` (string, 필수): 설정 키
- `value` (object, 필수): 설정 값 (JSON)
- `description` (string, 선택): 설정 설명

**응답** (201 Created):
```json
{
  "data": {
    "id": "650e8400-e29b-41d4-a716-446655440001",
    "key": "video_generation_timeout",
    "value": {
      "timeout_seconds": 300,
      "retry_count": 3
    },
    "description": "Video generation timeout settings",
    "updated_at": "2025-12-19T10:30:00Z"
  }
}
```

**에러 응답**:
- `400 Bad Request`: 필수 필드 누락
- `401 Unauthorized`: 인증 토큰 없음/만료
- `403 Forbidden`: Admin 역할 아님

**curl 테스트 예시**:
```bash
curl -X POST http://localhost:8000/api/v1/admin/config \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "video_generation_timeout",
    "value": {
      "timeout_seconds": 300,
      "retry_count": 3
    },
    "description": "Video generation timeout settings"
  }'
```

---

#### 3.2.5 Feature Flags 관리

**엔드포인트**: `POST /api/v1/admin/features`

**설명**: Feature Flag를 생성하거나 토글합니다.

**권한**: Admin 역할 필수

**요청 본문**:
```json
{
  "name": "enable_veo_2_model",
  "enabled": true,
  "description": "Enable VEO-2 model for video generation"
}
```

**요청 필드**:
- `name` (string, 필수): Feature Flag 이름
- `enabled` (boolean, 필수): 활성화 여부
- `description` (string, 선택): Feature Flag 설명

**응답** (201 Created):
```json
{
  "data": {
    "id": "650e8400-e29b-41d4-a716-446655440001",
    "name": "enable_veo_2_model",
    "enabled": true,
    "description": "Enable VEO-2 model for video generation",
    "created_at": "2025-12-19T10:30:00Z",
    "updated_at": "2025-12-19T10:30:00Z"
  }
}
```

**에러 응답**:
- `400 Bad Request`: 필수 필드 누락
- `401 Unauthorized`: 인증 토큰 없음/만료
- `403 Forbidden`: Admin 역할 아님

**curl 테스트 예시**:
```bash
# Feature Flag 활성화
curl -X POST http://localhost:8000/api/v1/admin/features \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "enable_veo_2_model",
    "enabled": true,
    "description": "Enable VEO-2 model for video generation"
  }'

# Feature Flag 비활성화
curl -X POST http://localhost:8000/api/v1/admin/features \
  -H "Authorization: Bearer YOUR_ADMIN_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "enable_veo_2_model",
    "enabled": false,
    "description": "Disable VEO-2 model temporarily"
  }'
```

---

## 4. 데이터 모델

### 4.1 현재 구현된 모델

#### 4.1.1 User 모델

**파일**: `app/models/user.py`

```python
class User(BaseModel):
    __tablename__ = "users"

    id: UUID = Column(GUID, primary_key=True, default=uuid4)
    email: str = Column(String(254), unique=True, index=True, nullable=False)
    password_hash: str = Column(String(255), nullable=False)

    # 권한
    role: UserRole = Column(Enum(UserRole), default=UserRole.USER, nullable=False)

    # 상태
    is_active: bool = Column(Boolean, default=True, nullable=False)

    # 타임스탬프
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now())
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now())

    # 관계
    credit: Credit = relationship("Credit", back_populates="user", uselist=False)
    payments: list[Payment] = relationship("Payment", back_populates="user")
    videos: list[Video] = relationship("Video", back_populates="user")
```

**필드 제약**:
- `email`: UNIQUE, INDEX, NOT NULL, 최대 254자
- `password_hash`: NOT NULL, 최대 255자
- `role`: NOT NULL, 기본값 `UserRole.USER`
- `is_active`: NOT NULL, 기본값 `True`

---

#### 4.1.2 AuditLog 모델

**파일**: `app/models/logging.py`

```python
class AuditLog(BaseModel):
    __tablename__ = "audit_logs"

    user_id: UUID = Column(GUID, ForeignKey("users.id"), nullable=False)
    action: AuditAction = Column(Enum(AuditAction), nullable=False)

    # 상세
    description: str = Column(String(512), nullable=True)
    resource_type: str = Column(String(50), nullable=True)
    resource_id: str = Column(String(128), nullable=True)

    # 변경 추적
    old_value: str = Column(String(2048), nullable=True)
    new_value: str = Column(String(2048), nullable=True)

    # 클라이언트 정보
    ip_address: str = Column(String(45), nullable=True)
    user_agent: str = Column(String(512), nullable=True)

    # 결과
    status: str = Column(String(50), nullable=False, default="success")
    error_message: str = Column(String(512), nullable=True)

    # 인덱스
    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_action", "action"),
        Index("idx_audit_logs_created_at", "created_at"),
    )
```

**필드 제약**:
- `user_id`: FOREIGN KEY (users.id), NOT NULL
- `action`: ENUM (AuditAction), NOT NULL
- `status`: NOT NULL, 기본값 "success"

**AuditAction Enum**:
```python
class AuditAction(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    PASSWORD_CHANGE = "password_change"
    PROFILE_UPDATE = "profile_update"
    CREDIT_ADD = "credit_add"
    CREDIT_DEDUCT = "credit_deduct"
    PAYMENT_CREATE = "payment_create"
    PAYMENT_COMPLETE = "payment_complete"
    VIDEO_GENERATE = "video_generate"
    VIDEO_DOWNLOAD = "video_download"
```

---

### 4.2 필요한 모델 (현재 미구현)

#### 4.2.1 AdminAction 모델

**필요 여부**: 필수
**설명**: 관리자 작업을 별도로 추적하기 위한 모델

**제안 구조**:
```python
class AdminAction(BaseModel):
    __tablename__ = "admin_actions"

    id: UUID = Column(GUID, primary_key=True, default=uuid4)
    admin_id: UUID = Column(GUID, ForeignKey("users.id"), nullable=False)

    # 작업 정보
    action_type: str = Column(String(50), nullable=False)
    target_resource: str = Column(String(50), nullable=False)
    target_id: UUID = Column(GUID, nullable=False)

    # 상세
    reason: str = Column(String(500), nullable=True)

    # 타임스탬프
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now())

    # 관계
    admin: User = relationship("User", foreign_keys=[admin_id])

    # 인덱스
    __table_args__ = (
        Index("idx_admin_actions_admin_id", "admin_id"),
        Index("idx_admin_actions_created_at", "created_at"),
    )
```

---

#### 4.2.2 SystemConfig 모델

**필요 여부**: 필수
**설명**: 시스템 설정을 저장하는 모델

**제안 구조**:
```python
class SystemConfig(BaseModel):
    __tablename__ = "system_configs"

    id: UUID = Column(GUID, primary_key=True, default=uuid4)
    key: str = Column(String(100), unique=True, nullable=False)
    value: dict = Column(JSON, nullable=False)
    description: str = Column(String(512), nullable=True)

    # 타임스탬프
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now())
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now())

    # 인덱스
    __table_args__ = (
        Index("idx_system_configs_key", "key"),
    )
```

---

#### 4.2.3 FeatureFlag 모델

**필요 여부**: 필수
**설명**: Feature Flags를 저장하는 모델

**제안 구조**:
```python
class FeatureFlag(BaseModel):
    __tablename__ = "feature_flags"

    id: UUID = Column(GUID, primary_key=True, default=uuid4)
    name: str = Column(String(100), unique=True, nullable=False)
    enabled: bool = Column(Boolean, default=False, nullable=False)
    description: str = Column(String(512), nullable=True)

    # 타임스탬프
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now())
    updated_at: datetime = Column(DateTime(timezone=True), onupdate=func.now())

    # 인덱스
    __table_args__ = (
        Index("idx_feature_flags_name", "name"),
    )
```

---

## 5. 권한 및 보안

### 5.1 인증 메커니즘

**JWT 토큰 구조**:
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "role": "admin",
  "email": "admin@example.com",
  "exp": 1702200600,
  "iat": 1702199700
}
```

**토큰 검증 흐름**:
1. `Authorization: Bearer <token>` 헤더에서 토큰 추출
2. JWT 서명 검증 (HS256 알고리즘)
3. 만료 시간 확인 (`exp` 필드)
4. 토큰에서 `user_id`, `role` 추출
5. 데이터베이스에서 사용자 조회
6. `role == "admin"` 확인
7. 실패 시 `403 Forbidden` 반환

**구현 위치**: `app/core/dependencies.py`

```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """현재 인증된 사용자 정보 반환"""
    try:
        # JWT 검증
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload.get("user_id")

        if not user_id:
            raise InvalidCredentials("Invalid token")

        # 사용자 조회
        stmt = select(User).where(User.id == UUID(user_id))
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound("User not found")

        return {
            "user_id": str(user.id),
            "email": user.email,
            "role": user.role.value
        }
    except JWTError:
        raise InvalidCredentials("Invalid token")

async def verify_admin(current_user: dict = Depends(get_current_user)):
    """관리자 역할 검증"""
    if current_user.get("role") != "admin":
        raise InsufficientPermissions("Admin access required")
    return current_user
```

---

### 5.2 Role-based Access Control (RBAC)

**역할 정의**:

| 역할 | 값 | 권한 |
|------|---|------|
| USER | `user` | 일반 사용자 권한 (비디오 생성, 결제) |
| PREMIUM | `premium` | 프리미엄 사용자 권한 (제한 해제) |
| ADMIN | `admin` | 관리자 권한 (모든 Admin API 접근) |

**권한 검증 규칙**:

```
엔드포인트                                    필요 역할
─────────────────────────────────────────────────────
POST /api/v1/auth/register                   (Public)
POST /api/v1/auth/login                      (Public)
POST /api/v1/auth/refresh                    (Public)
GET  /api/v1/users/profile                   user, premium, admin
POST /api/v1/videos/generate                 user, premium, admin
GET  /api/v1/credits/balance                 user, premium, admin
POST /api/v1/payments                        user, premium, admin

POST /api/v1/admin/actions                   admin (ONLY)
GET  /api/v1/admin/actions/history           admin (ONLY)
PUT  /api/v1/admin/users/{user_id}           admin (ONLY)
POST /api/v1/admin/config                    admin (ONLY)
POST /api/v1/admin/features                  admin (ONLY)
```

---

### 5.3 에러 처리

**인증/권한 에러**:

| 에러 | HTTP 코드 | 설명 |
|------|----------|------|
| `InvalidCredentials` | 401 Unauthorized | JWT 토큰 없음/만료/잘못됨 |
| `InsufficientPermissions` | 403 Forbidden | 권한 부족 (Admin 아님) |
| `UserNotFound` | 404 Not Found | 사용자 없음 |

**에러 응답 구조**:
```json
{
  "error": "INSUFFICIENT_PERMISSIONS",
  "message": "Admin access required",
  "status_code": 403
}
```

---

## 6. 테스트 케이스

### 6.1 단위 테스트 (Unit Tests)

#### 6.1.1 AdminService 테스트

**파일**: `tests/test_services_admin.py`

**테스트 케이스**:

1. **test_create_admin_action_success**
   - 관리자 작업 로그 생성 성공
   - AdminAction 객체 반환 확인
   - DB에 저장 확인

2. **test_create_admin_action_admin_not_found**
   - 존재하지 않는 관리자 ID로 호출
   - `UserNotFound` 예외 발생 확인

3. **test_get_action_history_no_filter**
   - 필터 없이 전체 작업 이력 조회
   - 최신순 정렬 확인
   - 페이지네이션 확인

4. **test_get_action_history_with_admin_filter**
   - 특정 관리자 필터 적용
   - 해당 관리자 작업만 반환 확인

5. **test_manage_users_disable**
   - 사용자 비활성화 작업
   - `is_active = False` 확인
   - AdminAction 로그 생성 확인

6. **test_manage_users_enable**
   - 사용자 활성화 작업
   - `is_active = True` 확인
   - AdminAction 로그 생성 확인

7. **test_manage_users_delete**
   - 사용자 삭제 작업
   - 사용자 DB에서 삭제 확인
   - AdminAction 로그 생성 확인

8. **test_manage_users_invalid_action**
   - 잘못된 action 값 전달
   - `AdminActionError` 예외 발생 확인

9. **test_manage_system_config_create**
   - 새 시스템 설정 생성
   - DB에 저장 확인
   - 올바른 키/값 확인

10. **test_manage_system_config_update**
    - 기존 설정 업데이트
    - 값 변경 확인
    - `updated_at` 갱신 확인

11. **test_manage_feature_flags_create**
    - 새 Feature Flag 생성
    - `enabled` 값 확인
    - DB에 저장 확인

12. **test_manage_feature_flags_toggle**
    - Feature Flag 토글
    - `enabled` 값 변경 확인

---

### 6.2 통합 테스트 (Integration Tests)

#### 6.2.1 Admin API 엔드포인트 테스트

**파일**: `tests/test_routes_admin.py`

**테스트 케이스**:

1. **test_create_admin_action_success**
   - `POST /api/v1/admin/actions` 호출
   - Admin JWT 토큰 전달
   - 201 Created 응답 확인
   - 반환된 데이터 구조 검증

2. **test_create_admin_action_missing_fields**
   - 필수 필드 누락 (`action_type` 없음)
   - 400 Bad Request 응답 확인

3. **test_create_admin_action_unauthorized**
   - JWT 토큰 없이 호출
   - 401 Unauthorized 응답 확인

4. **test_create_admin_action_forbidden_user_role**
   - USER 역할 JWT 토큰 전달
   - 403 Forbidden 응답 확인

5. **test_get_action_history_success**
   - `GET /api/v1/admin/actions/history` 호출
   - Admin JWT 토큰 전달
   - 200 OK 응답 확인
   - 작업 목록 반환 확인

6. **test_get_action_history_with_filters**
   - 쿼리 파라미터 전달 (`action_type`, `limit`)
   - 필터링된 결과 반환 확인

7. **test_manage_users_disable_success**
   - `PUT /api/v1/admin/users/{user_id}` 호출
   - `action=disable` 전달
   - 200 OK 응답 확인
   - `is_active=false` 확인

8. **test_manage_users_enable_success**
   - `PUT /api/v1/admin/users/{user_id}` 호출
   - `action=enable` 전달
   - 200 OK 응답 확인
   - `is_active=true` 확인

9. **test_manage_users_delete_success**
   - `PUT /api/v1/admin/users/{user_id}` 호출
   - `action=delete` 전달
   - 200 OK 응답 확인
   - 사용자 DB에서 삭제 확인

10. **test_manage_users_user_not_found**
    - 존재하지 않는 user_id 전달
    - 404 Not Found 응답 확인

11. **test_manage_users_invalid_action**
    - 잘못된 action 값 전달
    - 400 Bad Request 응답 확인

12. **test_manage_system_config_success**
    - `POST /api/v1/admin/config` 호출
    - 201 Created 응답 확인
    - 설정 저장 확인

13. **test_manage_feature_flags_success**
    - `POST /api/v1/admin/features` 호출
    - 201 Created 응답 확인
    - Feature Flag 저장 확인

---

### 6.3 E2E 테스트 (End-to-End Tests)

**파일**: `tests/e2e/test_admin_workflow.py`

**테스트 케이스**:

1. **test_admin_workflow_user_management**
   - 관리자 로그인
   - 사용자 비활성화
   - 작업 이력 확인
   - 사용자 활성화
   - 작업 이력 재확인

2. **test_admin_workflow_system_config**
   - 관리자 로그인
   - 시스템 설정 생성
   - 설정 값 확인
   - 설정 업데이트
   - 업데이트 확인

3. **test_admin_workflow_feature_flags**
   - 관리자 로그인
   - Feature Flag 생성 (enabled=true)
   - Feature Flag 확인
   - Feature Flag 토글 (enabled=false)
   - 토글 확인

---

### 6.4 curl 테스트 스크립트

**파일**: `tests/manual/admin_api_tests.sh`

```bash
#!/bin/bash

# 환경 변수 설정
export API_URL="http://localhost:8000/api/v1"
export ADMIN_TOKEN="YOUR_ADMIN_JWT_TOKEN"

echo "=== Admin API 테스트 ==="

# 1. 관리자 작업 로그 생성
echo "\n1. 관리자 작업 로그 생성"
curl -X POST "$API_URL/admin/actions" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "USER_DISABLE",
    "target_resource": "user",
    "target_id": "550e8400-e29b-41d4-a716-446655440000",
    "reason": "Test reason"
  }'

# 2. 작업 이력 조회
echo "\n\n2. 작업 이력 조회"
curl -X GET "$API_URL/admin/actions/history?limit=10" \
  -H "Authorization: Bearer $ADMIN_TOKEN"

# 3. 사용자 비활성화
echo "\n\n3. 사용자 비활성화"
curl -X PUT "$API_URL/admin/users/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "disable",
    "reason": "Test disable"
  }'

# 4. 시스템 설정 생성
echo "\n\n4. 시스템 설정 생성"
curl -X POST "$API_URL/admin/config" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "test_config",
    "value": {"timeout": 300},
    "description": "Test configuration"
  }'

# 5. Feature Flag 생성
echo "\n\n5. Feature Flag 생성"
curl -X POST "$API_URL/admin/features" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test_feature",
    "enabled": true,
    "description": "Test feature flag"
  }'

echo "\n\n=== 테스트 완료 ==="
```

---

## 7. 에러 처리

### 7.1 Admin 예외 클래스

**파일**: `app/core/exceptions.py`

```python
class AdminActionError(VeoException):
    """관리자 작업 오류"""
    status_code = 400
    error_code = "ADMIN_ACTION_ERROR"

class InsufficientPermissions(VeoException):
    """권한 부족"""
    status_code = 403
    error_code = "INSUFFICIENT_PERMISSIONS"

class UserNotFound(VeoException):
    """사용자 없음"""
    status_code = 404
    error_code = "USER_NOT_FOUND"
```

### 7.2 에러 응답 형식

**표준 에러 응답**:
```json
{
  "error": "INSUFFICIENT_PERMISSIONS",
  "message": "Admin access required",
  "status_code": 403
}
```

**필드 검증 에러**:
```json
{
  "error": "VALIDATION_ERROR",
  "message": "action_type, target_resource, and target_id are required",
  "status_code": 400
}
```

### 7.3 에러 핸들러

**파일**: `app/core/error_handler.py`

```python
@app.exception_handler(VeoException)
async def veo_exception_handler(request: Request, exc: VeoException):
    """VEO 예외 핸들러"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": str(exc),
            "status_code": exc.status_code
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """FastAPI HTTPException 핸들러"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "HTTP_ERROR",
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )
```

---

## 부록

### A. 구현 체크리스트

**현재 구현됨**:
- [x] User 모델 (role, is_active 필드)
- [x] AuditLog 모델 (감사 로그)
- [x] AdminService (사용자 관리, 시스템 설정, Feature Flags)
- [x] Admin 라우터 (5개 엔드포인트)
- [x] JWT 인증 및 RBAC 권한 검증
- [x] 에러 처리 및 핸들러

**미구현 (향후 필요)**:
- [ ] AdminAction 모델 (별도 관리자 작업 추적)
- [ ] SystemConfig 모델 (시스템 설정 저장)
- [ ] FeatureFlag 모델 (Feature Flags 저장)
- [ ] 크레딧 조정 기능 (AdminService.adjust_credit)
- [ ] 결제 환불 기능 (AdminService.refund_payment)
- [ ] 통계 및 대시보드 기능
- [ ] Admin 프론트엔드 (Next.js)

---

### B. 참고 문서

- **설계 문서**: `docs/reports/ADMIN_SITE_ARCHITECTURE_AND_IMPLEMENTATION.md`
- **마스터 로드맵**: `docs/plans/MASTER_IMPLEMENTATION_ROADMAP.md`
- **API 명세**: FastAPI Swagger UI (`/docs`)
- **프로젝트 아키텍처**: `docs/reports/PROJECT_ARCHITECTURE_AND_STATUS.md`

---

### C. 변경 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2025-12-19 | 초안 작성 (기술팀 중심) |

---

**작성자**: Claude (Anthropic)
**문서 상태**: Draft - 검토 필요
**다음 단계**: 미구현 모델 구현 및 추가 기능 개발

