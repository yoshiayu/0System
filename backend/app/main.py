from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.logging import configure_logging
from app.core.settings import settings
from app.db import AsyncSessionLocal, init_db
from app.middleware import AuthContextMiddleware, RequestLoggingMiddleware
from app.services import get_auth_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    auth_service = get_auth_service()
    async with AsyncSessionLocal() as db:
        await auth_service.ensure_bootstrap_user(db)
    yield


def create_application() -> FastAPI:
    configure_logging(level=settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        openapi_url=f"{settings.api_prefix}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.backend_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(AuthContextMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    app.include_router(api_router)
    return app


app = create_application()
