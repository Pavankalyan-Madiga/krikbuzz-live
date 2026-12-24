import uuid

from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Player(Base):

    __tablename__ = "players"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    team_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    batting_style: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    bowling_style: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    jersey_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    team: Mapped["Team"] = relationship(
        back_populates="players"
    )
