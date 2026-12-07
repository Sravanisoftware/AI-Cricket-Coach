from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.quiz import Quiz, QuizAttempt


class QuizRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_quiz(self, data: dict) -> Quiz:
        quiz = Quiz(**data)
        self.session.add(quiz)
        await self.session.commit()
        await self.session.refresh(quiz)
        return quiz

    async def get_quiz_by_id(self, quiz_id: UUID) -> Quiz | None:
        stmt = select(Quiz).where(Quiz.id == quiz_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_quizzes(self, user_id: UUID | None = None, limit: int = 20) -> list[Quiz]:
        stmt = select(Quiz)
        if user_id is not None:
            stmt = stmt.where((Quiz.user_id == user_id) | (Quiz.user_id.is_(None)))
        stmt = stmt.order_by(desc(Quiz.created_at)).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_attempt(self, data: dict) -> QuizAttempt:
        attempt = QuizAttempt(**data)
        self.session.add(attempt)
        await self.session.commit()
        await self.session.refresh(attempt)
        return attempt

    async def list_attempts_for_user(self, user_id: UUID, limit: int = 20) -> list[QuizAttempt]:
        stmt = (
            select(QuizAttempt)
            .options(selectinload(QuizAttempt.quiz))
            .where(QuizAttempt.user_id == user_id)
            .order_by(desc(QuizAttempt.created_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
