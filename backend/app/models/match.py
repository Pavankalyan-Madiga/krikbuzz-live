import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Match(Base):

    __tablename__ = "matches"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    home_team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False
    )

    away_team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False
    )

    match_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    venue: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="scheduled",
        server_default="scheduled",
        nullable=False
    )

    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    home_team: Mapped["Team"] = relationship(
        foreign_keys=[home_team_id]
    )

    away_team: Mapped["Team"] = relationship(
        foreign_keys=[away_team_id]
    )

    innings: Mapped[list["Innings"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan"
    )
