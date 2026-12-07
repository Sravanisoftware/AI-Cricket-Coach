from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.training_plan import TrainingDrill, TrainingPlan


class TrainingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_plan_with_drills(
        self, plan_data: dict, drills_data: list[dict]
    ) -> TrainingPlan:
        plan = TrainingPlan(**plan_data)
        for drill_item in drills_data:
            plan.drills.append(TrainingDrill(**drill_item))
        self.session.add(plan)
        await self.session.commit()
        return await self.get_plan_by_id(plan.id, plan.player_id)  # type: ignore[return-value]

    async def list_plans_for_player(self, player_id: UUID) -> list[TrainingPlan]:
        stmt = (
            select(TrainingPlan)
            .options(selectinload(TrainingPlan.drills))
            .where(TrainingPlan.player_id == player_id)
            .order_by(desc(TrainingPlan.created_at))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_plan_by_id(self, plan_id: UUID, player_id: UUID) -> TrainingPlan | None:
        stmt = (
            select(TrainingPlan)
            .options(selectinload(TrainingPlan.drills))
            .where(TrainingPlan.id == plan_id, TrainingPlan.player_id == player_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_plan_status(self, plan: TrainingPlan, status: str) -> TrainingPlan:
        plan.status = status
        await self.session.commit()
        return await self.get_plan_by_id(plan.id, plan.player_id)  # type: ignore[return-value]

    async def get_drill_for_player(
        self, drill_id: UUID, player_id: UUID
    ) -> TrainingDrill | None:
        stmt = (
            select(TrainingDrill)
            .join(TrainingPlan, TrainingDrill.plan_id == TrainingPlan.id)
            .where(TrainingDrill.id == drill_id, TrainingPlan.player_id == player_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_drill_completion(
        self, drill: TrainingDrill, is_completed: bool, player_feedback: str | None
    ) -> TrainingDrill:
        drill.is_completed = is_completed
        drill.completed_at = datetime.now(UTC) if is_completed else None
        if player_feedback is not None:
            drill.player_feedback = player_feedback
        await self.session.commit()
        await self.session.refresh(drill)
        return drill
