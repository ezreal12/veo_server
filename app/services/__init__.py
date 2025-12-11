"""
VEO Server - Services Module

비즈니스 로직 서비스 계층
"""


# 지연 import로 변경하여 의존성 문제 방지
def _lazy_import():
    try:
        from .auth import AuthService
    except ImportError:
        AuthService = None

    try:
        from .credit import CreditService
    except ImportError:
        CreditService = None

    try:
        from .video import VideoService
    except ImportError:
        VideoService = None

    try:
        from .payment import PaymentService
    except ImportError:
        PaymentService = None

    return AuthService, CreditService, VideoService, PaymentService


AuthService, CreditService, VideoService, PaymentService = _lazy_import()

__all__ = [
    "AuthService",
    "CreditService",
    "VideoService",
    "PaymentService",
]
