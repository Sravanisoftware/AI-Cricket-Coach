from datetime import date, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.models.training_plan import TrainingDrill, TrainingPlan
from app.rag.chain import GeminiCoachEngine
from app.rag.retriever import retrieve_coaching_context
from app.repositories.training_repo import TrainingRepository
from app.schemas.training import DrillUpdateRequest, TrainingPlanGenerateRequest
from app.services.chat_service import format_performance_context, format_player_context
from app.services.performance_service import PerformanceService
from app.services.profile_service import ProfileService


class TrainingService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = TrainingRepository(session)
        self.profile_service = ProfileService(session)
        self.performance_service = PerformanceService(session)
        self.engine = GeminiCoachEngine()

    async def list_plans(self, user_id: UUID) -> list[TrainingPlan]:
        profile = await self.profile_service.get_or_create_default(user_id)
        return await self.repo.list_plans_for_player(profile.id)

    async def generate_plan(
        self, user_id: UUID, payload: TrainingPlanGenerateRequest
    ) -> TrainingPlan:
        profile = await self.profile_service.get_or_create_default(user_id)
        summary = await self.performance_service.get_summary(user_id, limit=10)

        retrieved_context, _ = await retrieve_coaching_context(
            self.repo.session,
            f"cricket training drills for {payload.focus_area} {profile.playing_role}",
            top_k=5,
        )

        generated = await self.engine.generate_training_plan(
            focus_area=payload.focus_area,
            days_per_week=payload.days_per_week,
            session_duration_mins=payload.session_duration_mins,
            additional_context=payload.additional_context,
            player_profile_text=format_player_context(profile),
            performance_summary_text=format_performance_context(summary),
            retrieved_context=retrieved_context,
        )

        start = date.today()
        end = start + timedelta(days=6)
        plan_data = {
            "player_id": profile.id,
            "title": generated.title[:160],
            "focus_area": payload.focus_area,
            "start_date": start,
            "end_date": end,
            "status": "active",
            "ai_rationale": generated.ai_rationale,
        }
        drills_data = [
            {
                "day_number": drill.day_number,
                "title": drill.title[:160],
                "category": drill.category[:50],
                "instructions": drill.instructions,
                "duration_mins": drill.duration_mins,
            }
            for drill in generated.drills
        ]
        return await self.repo.create_plan_with_drills(plan_data, drills_data)

    async def update_plan_status(
        self, user_id: UUID, plan_id: UUID, status: str
    ) -> TrainingPlan:
        profile = await self.profile_service.get_or_create_default(user_id)
        plan = await self.repo.get_plan_by_id(plan_id, profile.id)
        if plan is None:
            raise NotFoundException("Training plan not found.")
        return await self.repo.update_plan_status(plan, status)

    async def update_drill(
        self, user_id: UUID, drill_id: UUID, payload: DrillUpdateRequest
    ) -> TrainingDrill:
        profile = await self.profile_service.get_or_create_default(user_id)
        drill = await self.repo.get_drill_for_player(drill_id, profile.id)
        if drill is None:
            raise NotFoundException("Training drill not found.")
        return await self.repo.update_drill_completion(
            drill, payload.is_completed, payload.player_feedback
        )
