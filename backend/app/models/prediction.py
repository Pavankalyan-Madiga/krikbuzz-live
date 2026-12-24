import uuid

from datetime import datetime

from sqlalchemy import (
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Prediction(Base):

    __tablename__ = "predictions"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "innings_id",
            "over_number",
            name="uq_user_innings_over_prediction"
        ),

        CheckConstraint(
            "predicted_runs >= 0",
            name="ck_prediction_runs"
        ),

        CheckConstraint(
            "predicted_wickets >= 0 AND predicted_wickets <= 10",
            name="ck_prediction_wickets"
        ),

        CheckConstraint(
            "points >= 0",
            name="ck_prediction_points"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    match_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    innings_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("innings.id", ondelete="CASCADE"),
        nullable=False
    )

    over_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    predicted_runs: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    predicted_wickets: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    actual_runs: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    actual_wickets: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    points: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    user: Mapped["User"] = relationship()

    match: Mapped["Match"] = relationship()

    innings: Mapped["Innings"] = relationship()
