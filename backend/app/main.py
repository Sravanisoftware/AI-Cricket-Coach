from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, request_id_ctx, setup_logging
from app.core.rate_limit import limiter
from app.db.init_db import run_startup_seeding
from app.rag.embeddings import get_embedding_model

settings = get_settings()
setup_logging(settings.LOG_LEVEL)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "Starting AI Cricket Coach API",
        extra={"extra_data": {"environment": settings.ENVIRONMENT, "model": settings.GEMINI_MODEL}},
    )
    if settings.ENVIRONMENT != "test":
        try:
            get_embedding_model()
        except Exception as exc:
            logger.warning(
                "Could not pre-warm embedding model at startup",
                extra={"extra_data": {"error": str(exc)}},
            )
        try:
            await run_startup_seeding()
        except Exception as exc:
            logger.warning(
                "Startup seeding skipped (ensure migrations have been applied)",
                extra={"extra_data": {"error": str(exc)}},
            )
    yield
    logger.info("Shutting down AI Cricket Coach API")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid4())
        token = request_id_ctx.set(req_id)
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            return response
        finally:
            request_id_ctx.reset(token)

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
