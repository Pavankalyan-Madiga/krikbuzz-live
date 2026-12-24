from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PlayerCreate(BaseModel):
    team_id: UUID
    full_name: str = Field(min_length=2, max_length=100)
    role: str = Field(min_length=2, max_length=30)
    batting_style: str | None = None
    bowling_style: str | None = None
    jersey_number: int | None = Field(default=None, ge=1)


class PlayerResponse(BaseModel):
    id: UUID
    team_id: UUID
    full_name: str
    role: str
    batting_style: str | None
    bowling_style: str | None
    jersey_number: int | None

    model_config = ConfigDict(from_attributes=True)
