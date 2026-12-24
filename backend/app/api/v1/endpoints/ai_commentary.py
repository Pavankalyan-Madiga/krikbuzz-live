from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.models.ai_commentary import AICommentary
from app.schemas.ai_commentary import AICommentaryResponse


router = APIRouter(
    prefix="/ai-commentary",
    tags=["AI Match Commentary"]
)


@router.get(
    "/matches/{match_id}",
    response_model=list[AICommentaryResponse]
)
async def get_match_commentary(
    match_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = (
        select(AICommentary)
        .where(AICommentary.match_id == match_id)
        .order_by(AICommentary.created_at.desc())
        .limit(limit)
    )

    result = await db.execute(query)

    commentary = list(result.scalars().all())

    # Return oldest-to-newest among the selected latest entries.
    commentary.reverse()

    return commentary
