from uuid import UUID

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDTimestampMixin


class PlayerProfile(UUIDTimestampMixin, Base):
    __tablename__ = "player_profiles"

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    playing_role: Mapped[str] = mapped_column(String(40), default="all_rounder", nullable=False)
    batting_style: Mapped[str] = mapped_column(String(30), default="right_hand", nullable=False)
    bowling_style: Mapped[str] = mapped_column(
        String(50), default="right_arm_medium", nullable=False
    )
    experience_level: Mapped[str] = mapped_column(String(30), default="club", nullable=False)
    age_group: Mapped[str] = mapped_column(String(30), default="adult", nullable=False)
    injury_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    primary_goals: Mapped[str | None] = mapped_column(Text, nullable=True)

    user = relationship("User", back_populates="player_profile")
    performance_logs = relationship(
        "PerformanceLog", back_populates="player", cascade="all, delete-orphan"
    )
    training_plans = relationship(
        "TrainingPlan", back_populates="player", cascade="all, delete-orphan"
    )
