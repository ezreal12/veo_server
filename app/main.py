"""
FastAPI application initialization.
Sets up: routers, middleware, error handlers, CORS
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers from main's structure
from app.routers import (
    auth_router,
    videos_router,
    credits_router,
    payments_router,
    admin_router
)

# Import error handler and middleware from dev_b
from app.core.error_handler import register_exception_handlers
from app.core.middleware import RateLimitMiddleware

# Create FastAPI app
app = FastAPI(
    title="VEO Server API",
    version="1.0.0",
    description="Video generation API powered by VEO"
)

# Add rate limiting middleware BEFORE CORS (dev_b's approach)
# This ensures rate limits are checked first
app.add_middleware(RateLimitMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers with /api/v1 prefix
app.include_router(auth_router, prefix="/api/v1")
app.include_router(credits_router, prefix="/api/v1")
app.include_router(videos_router, prefix="/api/v1")
app.include_router(payments_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")

# Register global error handlers (main's function, dev_b's content)
register_exception_handlers(app)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
