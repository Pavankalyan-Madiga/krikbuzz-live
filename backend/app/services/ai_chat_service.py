import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from groq import AsyncGroq
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.ai_conversation import AIConversation
from app.models.ai_message import AIMessage
from app.models.match import Match
from app.services.match_context_service import get_match_context


logger = logging.getLogger(__name__)

client = AsyncGroq(
    api_key=settings.GROQ_API_KEY or "missing-api-key"
)


async def create_conversation(
    db: AsyncSession,
    user_id: UUID,
    match_id: UUID | None,
    title: str
):
    if match_id is not None:
        match_result = await db.execute(
            select(Match).where(Match.id == match_id)
        )

        match = match_result.scalar_one_or_none()

        if match is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found"
            )

    conversation = AIConversation(
        user_id=user_id,
        match_id=match_id,
        title=title
    )

    db.add(conversation)

    await db.commit()
    await db.refresh(conversation)

    return conversation


async def get_user_conversations(
    db: AsyncSession,
    user_id: UUID
):
    result = await db.execute(
        select(AIConversation)
        .where(AIConversation.user_id == user_id)
        .order_by(AIConversation.updated_at.desc())
    )

    return result.scalars().all()


async def get_conversation_details(
    db: AsyncSession,
    conversation_id: UUID,
    user_id: UUID
):
    result = await db.execute(
        select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.user_id == user_id
        )
    )

    conversation = result.scalar_one_or_none()

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    message_result = await db.execute(
        select(AIMessage)
        .where(
            AIMessage.conversation_id == conversation_id
        )
        .order_by(AIMessage.created_at.asc())
    )

    messages = message_result.scalars().all()

    return {
        "id": conversation.id,
        "user_id": conversation.user_id,
        "match_id": conversation.match_id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": messages
    }


async def send_message(
    db: AsyncSession,
    conversation_id: UUID,
    user_id: UUID,
    content: str
):
    conversation_result = await db.execute(
        select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.user_id == user_id
        )
    )

    conversation = conversation_result.scalar_one_or_none()

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    if not settings.GROQ_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is not configured"
        )

    match_context = None

    if conversation.match_id is not None:
        match_context = await get_match_context(
            db=db,
            match_id=conversation.match_id
        )

    user_message = AIMessage(
        conversation_id=conversation.id,
        role="user",
        content=content
    )

    db.add(user_message)

    conversation.updated_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(user_message)

    history_result = await db.execute(
        select(AIMessage)
        .where(
            AIMessage.conversation_id == conversation.id
        )
        .order_by(AIMessage.created_at.desc())
        .limit(12)
    )

    history = list(reversed(history_result.scalars().all()))

    messages = [
        {
            "role": "system",
            "content": (
                "You are Krikbuzz Live Match AI, a knowledgeable "
                "cricket assistant. Answer questions using the "
                "provided match context and conversation history. "
                "Never invent scores, players, statistics, or events. "
                "If information is unavailable, clearly say so. "
                "Keep answers clear, useful, and conversational."
            )
        }
    ]

    if match_context is not None:
        messages.append({
            "role": "system",
            "content": (
                "Current match context from the database:\n"
                f"{match_context}"
            )
        })

    for message in history:
        messages.append({
            "role": message.role,
            "content": message.content
        })

    try:
        response = await client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=messages,
            temperature=0.4,
            max_completion_tokens=1024,
            reasoning_effort="low",
            include_reasoning=False
        )

        answer = response.choices[0].message.content

        if not answer or not answer.strip():
            raise ValueError("Groq returned an empty response")

        answer = answer.strip()

    except Exception as error:
        logger.exception(
            "Groq AI chat generation failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate an AI response. Please try again."
        )

    ai_message = AIMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=answer,
        provider="groq",
        model_name=settings.GROQ_MODEL
    )

    db.add(ai_message)

    conversation.updated_at = datetime.now(timezone.utc)

    try:
        await db.commit()
        await db.refresh(ai_message)

    except Exception:
        await db.rollback()

        logger.exception("Failed to save AI response")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI response generated but could not be saved"
        )

    return ai_message
