from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PredictionCreate(BaseModel):
    innings_id: UUID
    predicted_runs: int = Field(ge=0, le=100)
    predicted_wickets: int = Field(ge=0, le=10)


class PredictionResponse(BaseModel):
    id: UUID
    user_id: UUID
    match_id: UUID
    innings_id: UUID
    over_number: int
    predicted_runs: int
    predicted_wickets: int
    actual_runs: int | None
    actual_wickets: int | None
    points: int
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MatchPredictionResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    match_id: UUID
    innings_id: UUID
    over_number: int
    predicted_runs: int
    predicted_wickets: int
    actual_runs: int | None
    actual_wickets: int | None
    points: int
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeaderboardEntryResponse(BaseModel):
    user_id: UUID
    full_name: str
    total_points: int
    correct_predictions: int
    total_predictions: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
