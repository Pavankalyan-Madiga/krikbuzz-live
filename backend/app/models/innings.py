import uuid

from sqlalchemy import (
    Integer,
    ForeignKey,
    UniqueConstraint
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Innings(Base):

    __tablename__ = "innings"

    __table_args__ = (
        UniqueConstraint(
            "match_id",
            "innings_number",
            name="uq_match_innings_number"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    match_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    batting_team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False
    )

    bowling_team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id"),
        nullable=False
    )

    innings_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    total_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    wickets: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    legal_balls: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    match: Mapped["Match"] = relationship(
        back_populates="innings"
    )

    batting_team: Mapped["Team"] = relationship(
        foreign_keys=[batting_team_id]
    )

    bowling_team: Mapped["Team"] = relationship(
        foreign_keys=[bowling_team_id]
    )
