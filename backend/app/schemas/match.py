from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MatchCreate(BaseModel):
    home_team_id: UUID
    away_team_id: UUID

    match_type: str = Field(
        min_length=2,
        max_length=30
    )

    venue: str = Field(
        min_length=2,
        max_length=200
    )

    start_time: datetime

    @field_validator("match_type", "venue")
    @classmethod
    def validate_text_fields(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("start_time must include a timezone")

        return value


class MatchStatusUpdate(BaseModel):
    status: str = Field(
        min_length=2,
        max_length=30
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        value = value.strip().lower()

        allowed_statuses = [
            "scheduled",
            "live",
            "completed",
            "abandoned"
        ]

        if value not in allowed_statuses:
            raise ValueError(
                "Status must be scheduled, live, completed or abandoned"
            )

        return value


class MatchResponse(BaseModel):
    id: UUID

    home_team_id: UUID
    away_team_id: UUID

    home_team_name: str | None = None
    away_team_name: str | None = None

    match_type: str
    venue: str
    status: str
    start_time: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
