import uuid

from datetime import datetime

from sqlalchemy import (
    Integer,
    Boolean,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Delivery(Base):

    __tablename__ = "deliveries"

    __table_args__ = (
        UniqueConstraint(
            "innings_id",
            "delivery_number",
            name="uq_innings_delivery_number"
        ),
        CheckConstraint(
            "total_runs >= 0",
            name="ck_delivery_total_runs"
        ),
        CheckConstraint(
            "batter_runs >= 0",
            name="ck_delivery_batter_runs"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    innings_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("innings.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    delivery_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    over_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    ball_in_over: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    striker_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("players.id"),
        nullable=False
    )

    non_striker_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("players.id"),
        nullable=False
    )

    bowler_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("players.id"),
        nullable=False
    )

    batter_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    extra_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    total_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    extra_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    is_legal: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    wicket_type: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True
    )

    dismissed_player_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("players.id"),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    innings: Mapped["Innings"] = relationship()

    striker: Mapped["Player"] = relationship(
        foreign_keys=[striker_id]
    )

    non_striker: Mapped["Player"] = relationship(
        foreign_keys=[non_striker_id]
    )

    bowler: Mapped["Player"] = relationship(
        foreign_keys=[bowler_id]
    )

    dismissed_player: Mapped["Player | None"] = relationship(
        foreign_keys=[dismissed_player_id]
    )
