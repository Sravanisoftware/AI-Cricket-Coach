from collections import Counter
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.models.performance_log import PerformanceLog
from app.repositories.performance_repo import PerformanceRepository
from app.schemas.performance import PerformanceLogCreate, PerformanceSummaryResponse
from app.services.profile_service import ProfileService


class PerformanceService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = PerformanceRepository(session)
        self.profile_service = ProfileService(session)

    async def create_log(self, user_id: UUID, payload: PerformanceLogCreate) -> PerformanceLog:
        profile = await self.profile_service.get_or_create_default(user_id)
        return await self.repo.create(profile.id, payload.model_dump())

    async def list_logs(self, user_id: UUID, limit: int = 30, offset: int = 0) -> list[PerformanceLog]:
        profile = await self.profile_service.get_or_create_default(user_id)
        return await self.repo.list_for_player(profile.id, limit=limit, offset=offset)

    async def delete_log(self, user_id: UUID, log_id: UUID) -> None:
        profile = await self.profile_service.get_or_create_default(user_id)
        log = await self.repo.get_by_id_for_player(log_id, profile.id)
        if log is None:
            raise NotFoundException("Performance log not found.")
        await self.repo.delete(log)

    async def get_summary(self, user_id: UUID, limit: int = 15) -> PerformanceSummaryResponse:
        logs = await self.list_logs(user_id, limit=limit, offset=0)
        total_runs = sum(log.runs_scored or 0 for log in logs)
        total_balls = sum(log.balls_faced or 0 for log in logs)
        strike_rate = round((total_runs / total_balls) * 100, 2) if total_balls > 0 else None

        total_overs = round(sum(log.overs_bowled or 0.0 for log in logs), 1)
        total_wickets = sum(log.wickets_taken or 0 for log in logs)
        total_conceded = sum(log.runs_conceded or 0 for log in logs)
        economy = round(total_conceded / total_overs, 2) if total_overs > 0 else None

        rpe_values = [log.rpe_score for log in logs if log.rpe_score is not None]
        avg_rpe = round(sum(rpe_values) / len(rpe_values), 1) if rpe_values else None

        dismissals = [
            log.dismissal_type.strip()
            for log in logs
            if log.dismissal_type and log.dismissal_type.strip()
        ]
        common_dismissals = [item for item, _ in Counter(dismissals).most_common(3)]
        recent_notes = [
            f"{log.session_date}: {log.self_reflection.strip()}"
            for log in logs[:5]
            if log.self_reflection and log.self_reflection.strip()
        ]

        return PerformanceSummaryResponse(
            total_sessions=len(logs),
            total_runs=total_runs,
            total_balls_faced=total_balls,
            batting_strike_rate=strike_rate,
            total_overs=total_overs,
            total_wickets=total_wickets,
            bowling_economy=economy,
            average_rpe=avg_rpe,
            common_dismissals=common_dismissals,
            recent_notes=recent_notes,
        )
