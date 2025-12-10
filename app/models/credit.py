"""
VEO Server - Credit Models

Credit and CreditTransaction models for user credit management.
"""

from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime, Enum
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base
from app.models.types import GUID


class TransactionType(str, enum.Enum):
    """크레딧 거래 유형"""
    PURCHASE = "PURCHASE"
    USAGE = "USAGE"
    REFUND = "REFUND"


class Credit(Base):
    """사용자 크레딧 잔액 모델"""
    __tablename__ = "credits"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False, unique=True, index=True)

    available_credits = Column(Float, nullable=False, default=0.0)
    reserved_credits = Column(Float, nullable=False, default=0.0)
    total_spent = Column(Float, nullable=False, default=0.0)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="credits")
    transactions = relationship("CreditTransaction", back_populates="credit", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Credit(id={self.id}, user_id={self.user_id}, available={self.available_credits})>"


class CreditTransaction(Base):
    """크레딧 거래 기록 모델"""
    __tablename__ = "credit_transactions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    credit_id = Column(GUID, ForeignKey("credits.id"), nullable=False, index=True)

    amount = Column(Float, nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    reference_id = Column(String(255), nullable=True)  # 참조 ID (결제 ID, 비디오 생성 ID 등)

    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # 관계
    credit = relationship("Credit", back_populates="transactions")

    def __repr__(self):
        return f"<CreditTransaction(id={self.id}, type={self.type}, amount={self.amount})>"
