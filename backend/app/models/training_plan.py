from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDTimestampMixin


class TrainingPlan(UUIDTimestampMixin, Base):
    __tablename__ = "training_plans"

    player_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    focus_area: Mapped[str] = mapped_column(String(80), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    ai_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    player = relationship("PlayerProfile", back_populates="training_plans")
    drills = relationship(
        "TrainingDrill",
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="TrainingDrill.day_number",
    )


class TrainingDrill(UUIDTimestampMixin, Base):
    __tablename__ = "training_drills"

    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("training_plans.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    duration_mins: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    player_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)

    plan = relationship("TrainingPlan", back_populates="drills")
