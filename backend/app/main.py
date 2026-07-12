from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.billing_routes import router as billing_router
from app.api.platform_routes import platform_router
from app.api.routes import router
from app.core.config import get_settings
from app.db.database import SessionLocal, init_db
from app.services.rate_limit import RateLimitMiddleware
from app.services.users import ensure_default_users
from app.services.vector_memory import ensure_collection


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="AI-powered OESCanada Education Forest game API for web, XR, and MR clients.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)

app.include_router(router, prefix=settings.api_prefix)
app.include_router(billing_router, prefix=settings.api_prefix)
app.include_router(platform_router, prefix=settings.api_prefix)


@app.on_event("startup")
def startup() -> None:
    init_db()
    ensure_collection()
    with SessionLocal() as db:
        ensure_default_users(db)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}
