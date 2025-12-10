from fastapi import FastAPI
from app.routers import auth_router, videos_router, credits_router, payments_router, admin_router
from app.core.error_handler import setup_error_handlers

app = FastAPI(
    title="VEO Server API",
    description="Video Generation and Credit Management API",
    version="0.1.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Setup error handlers
setup_error_handlers(app)

# Register routers
app.include_router(auth_router)
app.include_router(videos_router)
app.include_router(credits_router)
app.include_router(payments_router)
app.include_router(admin_router)

@app.get("/", tags=["health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "0.1.0"
    }
