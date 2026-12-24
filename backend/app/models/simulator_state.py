import uuid

from datetime import datetime

from sqlalchemy import (
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SimulatorState(Base):

    __tablename__ = "simulator_states"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    match_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    current_innings_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("innings.id", ondelete="SET NULL"),
        nullable=True
    )

    next_delivery_number: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
        nullable=False
    )

    is_running: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False
    )

    simulator_data: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
