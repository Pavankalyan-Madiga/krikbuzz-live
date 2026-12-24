import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AICommentary(Base):

    __tablename__ = "ai_commentary"

    __table_args__ = (
        UniqueConstraint(
            "delivery_id",
            name="uq_ai_commentary_delivery"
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

    delivery_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("deliveries.id", ondelete="CASCADE"),
        nullable=False
    )

    commentary_text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    provider: Mapped[str] = mapped_column(
        String(30),
        default="groq",
        server_default="groq",
        nullable=False
    )

    model_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    match: Mapped["Match"] = relationship()

    delivery: Mapped["Delivery"] = relationship()
