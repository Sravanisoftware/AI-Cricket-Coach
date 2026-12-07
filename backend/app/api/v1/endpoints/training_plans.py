from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.training_plan import TrainingDrill, TrainingPlan
from app.models.user import User
from app.schemas.training import (
    DrillUpdateRequest,
    TrainingDrillResponse,
    TrainingPlanGenerateRequest,
    TrainingPlanResponse,
    TrainingPlanStatusUpdate,
)
from app.services.training_service import TrainingService

router = APIRouter(prefix="/training-plans", tags=["Training Plans"])


@router.get("", response_model=list[TrainingPlanResponse])
async def list_training_plans(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[TrainingPlan]:
    return await TrainingService(session).list_plans(current_user.id)


@router.post("/generate", response_model=TrainingPlanResponse, status_code=status.HTTP_201_CREATED)
async def generate_training_plan(
    payload: TrainingPlanGenerateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TrainingPlan:
    return await TrainingService(session).generate_plan(current_user.id, payload)


@router.patch("/{plan_id}/status", response_model=TrainingPlanResponse)
async def update_plan_status(
    plan_id: UUID,
    payload: TrainingPlanStatusUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TrainingPlan:
    return await TrainingService(session).update_plan_status(
        current_user.id, plan_id, payload.status
    )


@router.patch("/drills/{drill_id}", response_model=TrainingDrillResponse)
async def update_drill(
    drill_id: UUID,
    payload: DrillUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> TrainingDrill:
    return await TrainingService(session).update_drill(current_user.id, drill_id, payload)
