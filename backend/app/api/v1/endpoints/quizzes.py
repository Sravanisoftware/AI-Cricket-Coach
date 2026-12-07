from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.quiz import (
    QuizAttemptResponse,
    QuizAttemptSummary,
    QuizGenerateRequest,
    QuizResponse,
    QuizSubmitRequest,
)
from app.services.quiz_service import QuizService

router = APIRouter(prefix="/quizzes", tags=["Coaching Quizzes"])


@router.get("", response_model=list[QuizResponse])
async def list_quizzes(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[QuizResponse]:
    return await QuizService(session).list_quizzes(current_user.id)


@router.get("/attempts", response_model=list[QuizAttemptSummary])
async def list_quiz_attempts(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[QuizAttemptSummary]:
    return await QuizService(session).list_attempts(current_user.id)


@router.post("/generate", response_model=QuizResponse, status_code=status.HTTP_201_CREATED)
async def generate_quiz(
    payload: QuizGenerateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizResponse:
    return await QuizService(session).generate_quiz(current_user.id, payload)


@router.get("/{quiz_id}", response_model=QuizResponse)
async def get_quiz(
    quiz_id: UUID,
    _: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizResponse:
    return await QuizService(session).get_quiz(quiz_id)


@router.post("/{quiz_id}/submit", response_model=QuizAttemptResponse)
async def submit_quiz(
    quiz_id: UUID,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> QuizAttemptResponse:
    return await QuizService(session).submit_quiz(current_user.id, quiz_id, payload)
