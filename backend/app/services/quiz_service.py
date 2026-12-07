from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, NotFoundException
from app.models.quiz import Quiz
from app.rag.chain import GeminiCoachEngine
from app.rag.retriever import retrieve_coaching_context
from app.repositories.quiz_repo import QuizRepository
from app.schemas.quiz import (
    QuizAttemptResponse,
    QuizAttemptSummary,
    QuizGenerateRequest,
    QuizQuestionPublic,
    QuizQuestionReview,
    QuizResponse,
    QuizSubmitRequest,
)


def to_public_quiz(quiz: Quiz) -> QuizResponse:
    questions = [
        QuizQuestionPublic(
            id=int(q["id"]),
            question=q["question"],
            options=q["options"],
        )
        for q in quiz.questions_json
    ]
    return QuizResponse(
        id=quiz.id,
        title=quiz.title,
        category=quiz.category,
        difficulty=quiz.difficulty,
        questions=questions,
        created_at=quiz.created_at,
    )


class QuizService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = QuizRepository(session)
        self.engine = GeminiCoachEngine()

    async def generate_quiz(self, user_id: UUID, payload: QuizGenerateRequest) -> QuizResponse:
        retrieved_context, _ = await retrieve_coaching_context(
            self.repo.session,
            f"cricket {payload.category} coaching concepts rules and drills",
            category=payload.category,
            top_k=5,
        )
        generated = await self.engine.generate_quiz(
            category=payload.category,
            difficulty=payload.difficulty,
            num_questions=payload.num_questions,
            retrieved_context=retrieved_context,
        )

        questions_data = [q.model_dump() for q in generated.questions]
        quiz = await self.repo.create_quiz(
            {
                "user_id": user_id,
                "title": generated.title[:200],
                "category": payload.category,
                "difficulty": payload.difficulty,
                "questions_json": questions_data,
            }
        )
        return to_public_quiz(quiz)

    async def list_quizzes(self, user_id: UUID) -> list[QuizResponse]:
        quizzes = await self.repo.list_quizzes(user_id=user_id)
        return [to_public_quiz(q) for q in quizzes]

    async def get_quiz(self, quiz_id: UUID) -> QuizResponse:
        quiz = await self.repo.get_quiz_by_id(quiz_id)
        if quiz is None:
            raise NotFoundException("Quiz not found.")
        return to_public_quiz(quiz)

    async def submit_quiz(
        self, user_id: UUID, quiz_id: UUID, payload: QuizSubmitRequest
    ) -> QuizAttemptResponse:
        quiz = await self.repo.get_quiz_by_id(quiz_id)
        if quiz is None:
            raise NotFoundException("Quiz not found.")

        questions = quiz.questions_json
        if len(payload.answers) != len(questions):
            raise AppException(
                f"Expected {len(questions)} answers, received {len(payload.answers)}.",
                code="INVALID_QUIZ_SUBMISSION",
            )

        score = 0
        review: list[QuizQuestionReview] = []
        for idx, q in enumerate(questions):
            selected = payload.answers[idx]
            correct = int(q["correct_index"])
            is_correct = selected == correct
            if is_correct:
                score += 1
            review.append(
                QuizQuestionReview(
                    id=int(q["id"]),
                    question=q["question"],
                    options=q["options"],
                    selected_index=selected,
                    correct_index=correct,
                    is_correct=is_correct,
                    explanation=q["explanation"],
                    source_title=q.get("source_title"),
                )
            )

        attempt = await self.repo.create_attempt(
            {
                "quiz_id": quiz.id,
                "user_id": user_id,
                "answers_json": payload.answers,
                "score": score,
                "total_questions": len(questions),
            }
        )
        percentage = round((score / len(questions)) * 100, 1) if questions else 0.0

        return QuizAttemptResponse(
            id=attempt.id,
            quiz_id=quiz.id,
            score=score,
            total_questions=len(questions),
            percentage=percentage,
            review=review,
            created_at=attempt.created_at,
        )

    async def list_attempts(self, user_id: UUID) -> list[QuizAttemptSummary]:
        attempts = await self.repo.list_attempts_for_user(user_id)
        return [
            QuizAttemptSummary(
                id=a.id,
                quiz_id=a.quiz_id,
                quiz_title=a.quiz.title if a.quiz else "Cricket Quiz",
                category=a.quiz.category if a.quiz else "general",
                score=a.score,
                total_questions=a.total_questions,
                created_at=a.created_at,
            )
            for a in attempts
        ]
