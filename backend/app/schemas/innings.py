from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class InningsCreate(BaseModel):
    match_id: UUID
    batting_team_id: UUID
    bowling_team_id: UUID
    innings_number: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_teams(self):
        if self.batting_team_id == self.bowling_team_id:
            raise ValueError(
                "Batting and bowling teams cannot be the same"
            )

        return self


class InningsScoreUpdate(BaseModel):
    total_runs: int = Field(ge=0)
    wickets: int = Field(ge=0, le=10)
    legal_balls: int = Field(ge=0)


class InningsResponse(BaseModel):
    id: UUID
    match_id: UUID
    batting_team_id: UUID
    bowling_team_id: UUID
    innings_number: int
    total_runs: int
    wickets: int
    legal_balls: int

    model_config = ConfigDict(from_attributes=True)
