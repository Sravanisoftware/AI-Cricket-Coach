from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.models.player_profile import PlayerProfile
from app.repositories.profile_repo import ProfileRepository
from app.schemas.profile import PlayerProfileUpsert


class ProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = ProfileRepository(session)

    async def get_or_create_default(self, user_id: UUID) -> PlayerProfile:
        profile = await self.repo.get_by_user_id(user_id)
        if profile is None:
            profile = await self.repo.upsert_for_user(
                user_id,
                {
                    "playing_role": "all_rounder",
                    "batting_style": "right_hand",
                    "bowling_style": "right_arm_medium",
                    "experience_level": "club",
                    "age_group": "adult",
                },
            )
        return profile

    async def get_profile(self, user_id: UUID) -> PlayerProfile:
        profile = await self.repo.get_by_user_id(user_id)
        if profile is None:
            raise NotFoundException("Player profile not found.")
        return profile

    async def upsert_profile(self, user_id: UUID, payload: PlayerProfileUpsert) -> PlayerProfile:
        return await self.repo.upsert_for_user(user_id, payload.model_dump())
