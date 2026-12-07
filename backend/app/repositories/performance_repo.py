from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.performance_log import PerformanceLog


class PerformanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, player_id: UUID, data: dict) -> PerformanceLog:
        log = PerformanceLog(player_id=player_id, **data)
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log

    async def list_for_player(
        self, player_id: UUID, limit: int = 30, offset: int = 0
    ) -> list[PerformanceLog]:
        stmt = (
            select(PerformanceLog)
            .where(PerformanceLog.player_id == player_id)
            .order_by(desc(PerformanceLog.session_date), desc(PerformanceLog.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id_for_player(self, log_id: UUID, player_id: UUID) -> PerformanceLog | None:
        stmt = select(PerformanceLog).where(
            PerformanceLog.id == log_id, PerformanceLog.player_id == player_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete(self, log: PerformanceLog) -> None:
        await self.session.delete(log)
        await self.session.commit()
