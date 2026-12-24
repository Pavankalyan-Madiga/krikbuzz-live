from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User

from app.schemas.prediction import (
    PredictionCreate,
    PredictionResponse,
    MatchPredictionResponse,
    LeaderboardEntryResponse
)

from app.services.prediction_submission_service import (
    submit_prediction,
    get_match_predictions,
    get_my_match_predictions
)

from app.services.leaderboard_service import (
    get_match_leaderboard
)


router = APIRouter(
    prefix="/predictions",
    tags=["Predictions"]
)


@router.post(
    "",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_prediction(
    prediction_data: PredictionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    prediction = await submit_prediction(
        db=db,
        user_id=current_user.id,
        innings_id=prediction_data.innings_id,
        predicted_runs=prediction_data.predicted_runs,
        predicted_wickets=prediction_data.predicted_wickets
    )

    return prediction


@router.get(
    "/match/{match_id}",
    response_model=list[MatchPredictionResponse]
)
async def get_all_match_predictions(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_match_predictions(
        db=db,
        match_id=match_id
    )


@router.get(
    "/my/{match_id}",
    response_model=list[PredictionResponse]
)
async def get_my_predictions(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_my_match_predictions(
        db=db,
        match_id=match_id,
        user_id=current_user.id
    )


@router.get(
    "/leaderboard/{match_id}",
    response_model=list[LeaderboardEntryResponse]
)
async def get_leaderboard(
    match_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_match_leaderboard(
        db=db,
        match_id=match_id
    )
