from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user

from app.schemas.ai_chat import (
    AIConversationCreate,
    AIConversationResponse,
    AIConversationDetailResponse,
    AIMessageCreate,
    AIMessageResponse
)

from app.services.ai_chat_service import (
    create_conversation,
    get_user_conversations,
    get_conversation_details,
    send_message
)


router = APIRouter(
    prefix="/ai-chat",
    tags=["Ask the Match AI"]
)


@router.post(
    "/conversations",
    response_model=AIConversationResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_ai_conversation(
    conversation_data: AIConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    conversation = await create_conversation(
        db=db,
        user_id=current_user.id,
        match_id=conversation_data.match_id,
        title=conversation_data.title
    )

    return conversation


@router.get(
    "/conversations",
    response_model=list[AIConversationResponse]
)
async def list_ai_conversations(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    conversations = await get_user_conversations(
        db=db,
        user_id=current_user.id
    )

    return conversations


@router.get(
    "/conversations/{conversation_id}",
    response_model=AIConversationDetailResponse
)
async def get_ai_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    conversation = await get_conversation_details(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )

    return conversation


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AIMessageResponse,
    status_code=status.HTTP_201_CREATED
)
async def send_ai_message(
    conversation_id: UUID,
    message_data: AIMessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    message = await send_message(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id,
        content=message_data.content
    )

    return message
