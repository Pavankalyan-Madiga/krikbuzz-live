from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.innings import Innings
from app.models.match import Match
from app.models.prediction import Prediction
from app.models.user import User

from app.schemas.prediction import MatchPredictionResponse


async def submit_prediction(
    db: AsyncSession,
    user_id: UUID,
    innings_id: UUID,
    predicted_runs: int,
    predicted_wickets: int
):
    try:
        innings_result = await db.execute(
            select(Innings)
            .where(Innings.id == innings_id)
            .with_for_update()
        )

        innings = innings_result.scalar_one_or_none()

        if innings is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Innings not found"
            )

        match_result = await db.execute(
            select(Match).where(
                Match.id == innings.match_id
            )
        )

        match = match_result.scalar_one_or_none()

        if match is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found"
            )

        if innings.wickets >= 10 or innings.legal_balls >= 120:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This innings has already ended"
            )

        over_number = innings.legal_balls // 6

        if innings.legal_balls % 6 != 0:
            over_number += 1

        existing_result = await db.execute(
            select(Prediction).where(
                Prediction.user_id == user_id,
                Prediction.innings_id == innings_id,
                Prediction.over_number == over_number
            )
        )

        existing_prediction = existing_result.scalar_one_or_none()

        if existing_prediction is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already submitted a prediction for this over"
            )

        prediction = Prediction(
            user_id=user_id,
            match_id=match.id,
            innings_id=innings.id,
            over_number=over_number,
            predicted_runs=predicted_runs,
            predicted_wickets=predicted_wickets
        )

        db.add(prediction)

        await db.commit()
        await db.refresh(prediction)

        return prediction

    except HTTPException:
        await db.rollback()
        raise

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A prediction for this over already exists"
        )

    except Exception:
        await db.rollback()
        raise


async def get_match_predictions(
    db: AsyncSession,
    match_id: UUID
):
    match_result = await db.execute(
        select(Match.id).where(
            Match.id == match_id
        )
    )

    if match_result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found"
        )

    result = await db.execute(
        select(
            Prediction,
            User.full_name
        )
        .join(
            User,
            User.id == Prediction.user_id
        )
        .where(
            Prediction.match_id == match_id
        )
        .order_by(
            Prediction.submitted_at.desc()
        )
    )

    rows = result.all()

    predictions = []

    for prediction, full_name in rows:
        predictions.append(
            MatchPredictionResponse(
                id=prediction.id,
                user_id=prediction.user_id,
                full_name=full_name,
                match_id=prediction.match_id,
                innings_id=prediction.innings_id,
                over_number=prediction.over_number,
                predicted_runs=prediction.predicted_runs,
                predicted_wickets=prediction.predicted_wickets,
                actual_runs=prediction.actual_runs,
                actual_wickets=prediction.actual_wickets,
                points=prediction.points,
                submitted_at=prediction.submitted_at
            )
        )

    return predictions


async def get_my_match_predictions(
    db: AsyncSession,
    match_id: UUID,
    user_id: UUID
):
    result = await db.execute(
        select(Prediction)
        .where(
            Prediction.match_id == match_id,
            Prediction.user_id == user_id
        )
        .order_by(
            Prediction.submitted_at.desc()
        )
    )

    return result.scalars().all()
