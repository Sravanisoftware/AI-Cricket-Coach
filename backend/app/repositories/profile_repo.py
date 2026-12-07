from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player_profile import PlayerProfile


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_user_id(self, user_id: UUID) -> PlayerProfile | None:
        stmt = select(PlayerProfile).where(PlayerProfile.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_for_user(self, user_id: UUID, data: dict) -> PlayerProfile:
        profile = await self.get_by_user_id(user_id)
        if profile is None:
            profile = PlayerProfile(user_id=user_id, **data)
            self.session.add(profile)
        else:
            for key, value in data.items():
                setattr(profile, key, value)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile
