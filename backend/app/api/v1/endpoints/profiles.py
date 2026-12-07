from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db_session
from app.models.player_profile import PlayerProfile
from app.models.user import User
from app.schemas.profile import PlayerProfileResponse, PlayerProfileUpsert
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profile", tags=["Player Profile"])


@router.get("", response_model=PlayerProfileResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PlayerProfile:
    return await ProfileService(session).get_or_create_default(current_user.id)


@router.put("", response_model=PlayerProfileResponse)
async def upsert_my_profile(
    payload: PlayerProfileUpsert,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> PlayerProfile:
    return await ProfileService(session).upsert_profile(current_user.id, payload)
