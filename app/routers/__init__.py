from app.routers.auth import router as auth_router
from app.routers.videos import router as videos_router
from app.routers.credits import router as credits_router
from app.routers.payments import router as payments_router
from app.routers.admin import router as admin_router

__all__ = [
    "auth_router",
    "videos_router",
    "credits_router",
    "payments_router",
    "admin_router"
]
