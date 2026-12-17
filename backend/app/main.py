from collections import defaultdict, deque
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, conversations, documents, eval, listen, orgs, studio, voice, workspace
from app.core.config import get_settings
from app.database.base import init_db

settings = get_settings()

# Simple in-memory per-IP sliding-window rate limiter
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    _ = settings.storage_path
    yield


app = FastAPI(
    title="ZENO AI Backend API",
    version="1.0.0",
    description="ZENO AI – Intelligent Personal and Business Executive Assistant (Multi-Agent & Listen & Explain API)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= settings.RATE_LIMIT_PER_MINUTE:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded. Please retry shortly."},
        )
    bucket.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "ai_provider": settings.AI_PROVIDER,
        "fallback_enabled": settings.AI_FALLBACK_TO_OFFLINE,
        "database_dialect": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
    }


app.include_router(auth.router, prefix="/api")
app.include_router(orgs.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(studio.router, prefix="/api")
app.include_router(listen.router, prefix="/api")
app.include_router(workspace.router, prefix="/api")
app.include_router(eval.router, prefix="/api")
app.include_router(voice.router, prefix="/api")
