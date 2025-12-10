"""
VEO Server - User Models

사용자 계정 및 프로필 관련 SQLAlchemy ORM 모델
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base
from app.models.types import GUID


class User(Base):
    """
    사용자 계정 모델

    사용자 인증 정보와 기본 계정 정보를 저장합니다.

    Attributes:
        id (UUID): 사용자 고유 식별자
        email (str): 이메일 주소 (unique, indexed)
        password_hash (str): bcrypt 해시된 비밀번호
        created_at (datetime): 계정 생성일시
        updated_at (datetime): 계정 수정일시
        is_active (bool): 계정 활성화 상태

    Relationships:
        profile: 사용자 프로필 (1:1)
        roles: 사용자 역할 목록 (1:M)
        audit_logs: 감사 로그 목록 (1:M)
    """
    __tablename__ = "users"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, nullable=False, default=True)

    # 관계
    profile = relationship("UserProfile", uselist=False, back_populates="user", cascade="all, delete-orphan")
    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

    # 다른 모듈과의 관계
    credits = relationship("Credit", uselist=False, back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", cascade="all, delete-orphan")
    payment_methods = relationship("PaymentMethod", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, is_active={self.is_active})>"


class UserProfile(Base):
    """
    사용자 프로필 모델

    사용자의 개인 정보 및 프로필 데이터를 저장합니다.

    Attributes:
        id (UUID): 프로필 고유 식별자
        user_id (UUID): 사용자 ID (FK)
        name (str): 사용자 이름
        phone (str): 전화번호 (optional)
        avatar_url (str): 프로필 이미지 URL (optional)
        company (str): 회사명 (optional)
        created_at (datetime): 프로필 생성일시
        updated_at (datetime): 프로필 수정일시

    Relationships:
        user: 사용자 계정 (M:1)
    """
    __tablename__ = "user_profiles"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False, unique=True)

    name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    company = Column(String(200), nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="profile")

    def __repr__(self) -> str:
        return f"<UserProfile(id={self.id}, user_id={self.user_id}, name={self.name})>"


class Role(Base):
    """
    역할 정의 모델

    시스템 내 사용자 역할(USER, ADMIN, MODERATOR 등)을 정의합니다.

    Attributes:
        id (UUID): 역할 고유 식별자
        name (str): 역할 이름 (unique)
        description (str): 역할 설명 (optional)
        permissions (dict): 권한 목록 (JSON)
        created_at (datetime): 역할 생성일시

    Relationships:
        user_roles: 사용자 역할 매핑 목록 (1:M)
    """
    __tablename__ = "roles"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(500), nullable=True)
    permissions = Column(JSON, nullable=False, default=dict)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # 관계
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Role(id={self.id}, name={self.name})>"


class UserRole(Base):
    """
    사용자 역할 매핑 모델 (다대다 관계)

    사용자와 역할 간의 다대다 관계를 구현합니다.
    한 사용자는 여러 역할을 가질 수 있습니다.

    Attributes:
        id (UUID): 매핑 고유 식별자
        user_id (UUID): 사용자 ID (FK)
        role_id (UUID): 역할 ID (FK)
        assigned_at (datetime): 역할 할당일시
        assigned_by (UUID): 할당한 관리자 ID (optional)

    Relationships:
        user: 사용자 계정 (M:1)
        role: 역할 정의 (M:1)
    """
    __tablename__ = "user_roles"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    role_id = Column(GUID, ForeignKey("roles.id"), nullable=False)

    assigned_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    assigned_by = Column(GUID, nullable=True)  # 관리자 ID

    # 관계
    user = relationship("User", back_populates="roles")
    role = relationship("Role", back_populates="user_roles")

    def __repr__(self) -> str:
        return f"<UserRole(user_id={self.user_id}, role_id={self.role_id})>"


class AuditLog(Base):
    """
    감사 로그 모델

    사용자 및 시스템의 주요 액션을 기록합니다.
    보안, 규정 준수, 디버깅 목적으로 사용됩니다.

    Attributes:
        id (UUID): 로그 고유 식별자
        user_id (UUID): 사용자 ID (FK, optional - 시스템 액션은 null)
        action (str): 액션 타입 (CREATE, UPDATE, DELETE, LOGIN, etc.)
        resource_type (str): 리소스 타입 (User, Video, Payment, etc.)
        resource_id (UUID): 리소스 ID (optional)
        changes (dict): 변경 내역 (JSON, optional)
        ip_address (str): 요청 IP 주소 (optional)
        user_agent (str): 요청 User-Agent (optional)
        timestamp (datetime): 로그 생성일시

    Relationships:
        user: 사용자 계정 (M:1, optional)
    """
    __tablename__ = "audit_logs"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=True)  # 시스템 액션은 null

    action = Column(String(50), nullable=False, index=True)
    resource_type = Column(String(50), nullable=False, index=True)
    resource_id = Column(GUID, nullable=True)

    changes = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 지원
    user_agent = Column(String(500), nullable=True)

    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # 관계
    user = relationship("User", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, action={self.action}, resource_type={self.resource_type})>"
