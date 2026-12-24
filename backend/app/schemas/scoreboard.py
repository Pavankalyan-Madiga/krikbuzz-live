from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ScoreboardInnings(BaseModel):
    id: UUID
    innings_number: int

    batting_team_id: UUID
    batting_team_name: str
    batting_team_short_name: str

    bowling_team_id: UUID
    bowling_team_name: str
    bowling_team_short_name: str

    total_runs: int
    wickets: int
    legal_balls: int

    overs: str
    run_rate: float
    total_extras: int

    model_config = ConfigDict(from_attributes=True)


class ScoreboardDelivery(BaseModel):
    id: UUID
    innings_id: UUID

    delivery_number: int
    over_number: int
    ball_in_over: int

    striker_id: UUID
    non_striker_id: UUID
    bowler_id: UUID

    batter_runs: int
    extra_runs: int
    total_runs: int

    extra_type: str | None
    is_legal: bool

    wicket_type: str | None
    dismissed_player_id: UUID | None

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MatchScoreboard(BaseModel):
    match_id: UUID
    match_type: str
    venue: str
    status: str
    start_time: datetime

    home_team_id: UUID
    home_team_name: str
    home_team_short_name: str

    away_team_id: UUID
    away_team_name: str
    away_team_short_name: str

    innings: list[ScoreboardInnings]
    recent_deliveries: list[ScoreboardDelivery]
