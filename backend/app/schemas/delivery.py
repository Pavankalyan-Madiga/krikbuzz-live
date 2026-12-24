from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


class DeliveryCreate(BaseModel):
    innings_id: UUID

    striker_id: UUID
    non_striker_id: UUID
    bowler_id: UUID

    batter_runs: int = Field(default=0, ge=0, le=6)
    extra_runs: int = Field(default=0, ge=0)

    extra_type: str | None = None

    wicket_type: str | None = None
    dismissed_player_id: UUID | None = None

    @model_validator(mode="after")
    def validate_delivery(self):

        # Striker and non-striker must be different
        if self.striker_id == self.non_striker_id:
            raise ValueError(
                "Striker and non-striker must be different players"
            )

        # Bowler cannot be a batting player
        if self.bowler_id in [
            self.striker_id,
            self.non_striker_id
        ]:
            raise ValueError(
                "Bowler cannot be the striker or non-striker"
            )

        # Validate extra types
        allowed_extras = [
            "wide",
            "no_ball",
            "bye",
            "leg_bye",
            "penalty"
        ]

        if self.extra_type is not None:
            self.extra_type = self.extra_type.strip().lower()

            if self.extra_type not in allowed_extras:
                raise ValueError(
                    "Invalid extra type"
                )

        if self.extra_runs > 0 and self.extra_type is None:
            raise ValueError(
                "extra_type is required when extra_runs is greater than zero"
            )

        if self.extra_runs == 0 and self.extra_type is not None:
            raise ValueError(
                "extra_type must be null when extra_runs is zero"
            )

        if self.extra_type == "wide" and self.batter_runs != 0:
            raise ValueError(
                "Batter runs must be zero on a wide delivery"
            )

        if self.extra_type in ["wide", "no_ball"]:
            if self.extra_runs < 1:
                raise ValueError(
                    "Wide and no-ball deliveries must include at least one extra run"
                )

        if self.extra_type == "penalty":
            if self.batter_runs != 0:
                raise ValueError(
                    "Batter runs must be zero for penalty runs"
                )

        # Validate wicket types
        allowed_wickets = [
            "bowled",
            "caught",
            "lbw",
            "run_out",
            "stumped",
            "hit_wicket",
            "retired_out",
            "obstructing_field"
        ]

        if self.wicket_type is not None:
            self.wicket_type = self.wicket_type.strip().lower()

            if self.wicket_type not in allowed_wickets:
                raise ValueError(
                    "Invalid wicket type"
                )

        # Validate dismissed player
        if self.wicket_type is None and self.dismissed_player_id is not None:
            raise ValueError(
                "dismissed_player_id requires a wicket_type"
            )

        if self.wicket_type is not None and self.dismissed_player_id is None:
            raise ValueError(
                "dismissed_player_id is required when a wicket occurs"
            )

        if self.dismissed_player_id is not None:
            if self.dismissed_player_id not in [
                self.striker_id,
                self.non_striker_id
            ]:
                raise ValueError(
                    "Dismissed player must be the striker or non-striker"
                )

        # These dismissal types must dismiss the striker
        if self.wicket_type in [
            "bowled",
            "caught",
            "lbw",
            "stumped",
            "hit_wicket"
        ]:
            if self.dismissed_player_id != self.striker_id:
                raise ValueError(
                    "This dismissal type must dismiss the striker"
                )

        return self


class DeliveryResponse(BaseModel):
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

    model_config = ConfigDict(from_attributes=True)
