from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.performance_log import PerformanceLog
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.performance import (
    PerformanceLogCreate,
    PerformanceLogResponse,
    PerformanceSummaryResponse,
)
from app.services.performance_service import PerformanceService

router = APIRouter(prefix="/performance", tags=["Performance Tracking"])


@router.post("", response_model=PerformanceLogResponse, status_code=status.HTTP_201_CREATED)
async def create_performance_log(
    payload: PerformanceLogCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PerformanceLog:
    return await PerformanceService(session).create_log(current_user.id, payload)


@router.get("", response_model=list[PerformanceLogResponse])
async def list_performance_logs(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[PerformanceLog]:
    return await PerformanceService(session).list_logs(current_user.id, limit=limit, offset=offset)


@router.get("/summary", response_model=PerformanceSummaryResponse)
async def get_performance_summary(
    limit: int = Query(default=15, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PerformanceSummaryResponse:
    return await PerformanceService(session).get_summary(current_user.id, limit=limit)


@router.delete("/{log_id}", response_model=MessageResponse)
async def delete_performance_log(
    log_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> MessageResponse:
    await PerformanceService(session).delete_log(current_user.id, log_id)
    return MessageResponse(message="Performance log deleted.")
