from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Query,
    status
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User

from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatMessageSubmitResponse
)

from app.services.chat_service import (
    send_chat_message,
    process_chat_moderation,
    get_match_chat_history
)


router = APIRouter(
    prefix="/chat",
    tags=["Realtime Fan Chat"]
)


@router.post(
    "/{match_id}/messages",
    response_model=ChatMessageSubmitResponse,
    status_code=status.HTTP_202_ACCEPTED
)
async def create_chat_message(
    match_id: UUID,
    message_data: ChatMessageCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await send_chat_message(
        db=db,
        match_id=match_id,
        user_id=current_user.id,
        message=message_data.message
    )

    background_tasks.add_task(
        process_chat_moderation,
        str(result["chat_message"].id),
        str(match_id)
    )

    return result


@router.get(
    "/{match_id}/messages",
    response_model=list[ChatMessageResponse]
)
async def get_chat_messages(
    match_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await get_match_chat_history(
        db=db,
        match_id=match_id,
        limit=limit
    )
