from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    short_name: str = Field(min_length=2, max_length=10)
    country: str = Field(min_length=2, max_length=100)
    logo_url: str | None = None


class TeamResponse(BaseModel):
    id: UUID
    name: str
    short_name: str
    country: str
    logo_url: str | None

    model_config = ConfigDict(from_attributes=True)
