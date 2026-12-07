from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db_session
from app.rag.vector_store import check_vector_store_health
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", response_model=HealthResponse)
async def liveness_probe() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness_probe(session: AsyncSession = Depends(get_db_session)) -> JSONResponse:
    settings = get_settings()
    db_status = "ok"
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"

    vector_ok, chunk_count = await check_vector_store_health(session)
    vector_status = f"ok ({chunk_count} chunks)" if vector_ok else "unavailable"

    overall_ok = db_status == "ok" and vector_ok
    payload = ReadinessResponse(
        status="ready" if overall_ok else "degraded",
        database=db_status,
        vector_store=vector_status,
        gemini_configured=settings.is_gemini_configured,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload.model_dump(),
    )
