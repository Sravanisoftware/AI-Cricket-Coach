from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.profile_repo import ProfileRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.user_repo = UserRepository(session)
        self.profile_repo = ProfileRepository(session)
        self.settings = get_settings()

    async def register(self, payload: RegisterRequest) -> tuple[User, TokenResponse]:
        existing = await self.user_repo.get_by_email(payload.email)
        if existing is not None:
            raise ConflictException("An account with this email already exists.")

        user = await self.user_repo.create(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            role=payload.role,
        )
        # Create default player profile immediately so onboarding & coaching work smoothly.
        await self.profile_repo.upsert_for_user(
            user.id,
            {
                "playing_role": "all_rounder",
                "batting_style": "right_hand",
                "bowling_style": "right_arm_medium",
                "experience_level": "club",
                "age_group": "adult",
            },
        )
        tokens = self._issue_tokens(user)
        return user, tokens

    async def login(self, payload: LoginRequest) -> tuple[User, TokenResponse]:
        user = await self.user_repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedException("This account has been deactivated.")
        return user, self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        claims = decode_token(refresh_token, expected_type="refresh")
        user_id = UUID(claims["sub"])
        user = await self.user_repo.get_by_id(user_id)
        if user is None or not user.is_active:
            raise UnauthorizedException("User account is no longer active.")
        return self._issue_tokens(user)

    def _issue_tokens(self, user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(str(user.id), user.role),
            refresh_token=create_refresh_token(str(user.id), user.role),
            expires_in=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
