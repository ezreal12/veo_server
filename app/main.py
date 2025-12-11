"""
FastAPI application initialization.
Sets up: routers, middleware, error handlers, CORS
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.error_handler import register_exception_handlers
from app.core.middleware import RateLimitMiddleware
from app.api.v1 import auth, credits, videos, payments, webhooks

# Create FastAPI app
app = FastAPI(
    title="VEO Server API", version="1.0.0", description="Video generation API powered by VEO"
)

# Add rate limiting middleware (BEFORE CORS)
app.add_middleware(RateLimitMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
app.include_router(credits.router)
app.include_router(videos.router)
app.include_router(payments.router)
app.include_router(webhooks.router)

# Register global error handlers
register_exception_handlers(app)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok"}
