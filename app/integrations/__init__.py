"""Integration modules for external services."""


# 지연 import로 변경하여 의존성 문제 방지
def _lazy_import():
    try:
        from app.integrations.google_veo import GoogleVeoClient
    except ImportError:
        GoogleVeoClient = None

    try:
        from app.integrations.stripe import StripeClient
    except ImportError:
        StripeClient = None

    return GoogleVeoClient, StripeClient


GoogleVeoClient, StripeClient = _lazy_import()

__all__ = ["GoogleVeoClient", "StripeClient"]
