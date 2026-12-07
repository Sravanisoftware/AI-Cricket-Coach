from datetime import date
from uuid import UUID

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, UUIDTimestampMixin


class PerformanceLog(UUIDTimestampMixin, Base):
    __tablename__ = "performance_logs"
    __table_args__ = (Index("ix_performance_logs_player_date", "player_id", "session_date"),)

    player_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("player_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
    session_type: Mapped[str] = mapped_column(String(30), default="nets", nullable=False)
    runs_scored: Mapped[int | None] = mapped_column(Integer, nullable=True)
    balls_faced: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dismissal_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    overs_bowled: Mapped[float | None] = mapped_column(Float, nullable=True)
    wickets_taken: Mapped[int | None] = mapped_column(Integer, nullable=True)
    runs_conceded: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rpe_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    self_reflection: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra_metrics: Mapped[dict | None] = mapped_column(JSONBType, nullable=True)

    player = relationship("PlayerProfile", back_populates="performance_logs")
