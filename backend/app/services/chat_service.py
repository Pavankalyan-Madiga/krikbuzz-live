import logging
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, func

from app.core.database import AsyncSessionLocal

from app.models.chat_message import ChatMessage
from app.models.moderation_log import ModerationLog
from app.models.match import Match
from app.models.match_event import MatchEvent
from app.models.user import User

from app.services.chat_moderation_service import moderate_chat_message
from app.services.websocket_manager import manager


logger = logging.getLogger(__name__)


async def send_chat_message(
    db,
    match_id: UUID,
    user_id: UUID,
    message: str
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

    chat_message = ChatMessage(
        match_id=match_id,
        user_id=user_id,
        message=message.strip(),
        status="pending"
    )

    db.add(chat_message)

    try:
        await db.commit()
        await db.refresh(chat_message)

    except Exception:
        await db.rollback()
        raise

    return {
        "chat_message": chat_message,
        "moderation_status": "pending",
        "moderation_reason": None,
        "provider": "pending"
    }


async def process_chat_moderation(
    chat_message_id: str,
    match_id: str
):
    event_message = None

    try:
        async with AsyncSessionLocal() as db:
            message_uuid = UUID(chat_message_id)
            match_uuid = UUID(match_id)

            result = await db.execute(
                select(ChatMessage).where(
                    ChatMessage.id == message_uuid,
                    ChatMessage.match_id == match_uuid
                )
            )

            chat_message = result.scalar_one_or_none()

            if (
                chat_message is None
                or chat_message.status != "pending"
            ):
                return

            user_result = await db.execute(
                select(User).where(
                    User.id == chat_message.user_id
                )
            )

            user = user_result.scalar_one_or_none()

            if user is None:
                logger.error(
                    "User not found for chat message %s",
                    chat_message_id
                )
                return

            moderation = await moderate_chat_message(
                chat_message.message
            )

            moderation_status = moderation["moderation_status"]
            moderation_reason = moderation["reason"]
            moderation_provider = moderation["provider"]

            chat_message.status = (
                "visible"
                if moderation_status == "approved"
                else "hidden"
            )

            moderation_log = ModerationLog(
                chat_message_id=chat_message.id,
                moderation_status=moderation_status,
                reason=moderation_reason,
                provider=moderation_provider
            )

            db.add(moderation_log)

            match_result = await db.execute(
                select(Match)
                .where(Match.id == match_uuid)
                .with_for_update()
            )

            match = match_result.scalar_one_or_none()

            if match is None:
                raise ValueError(
                    "Match not found during moderation"
                )

            max_event_result = await db.execute(
                select(
                    func.max(MatchEvent.sequence_number)
                ).where(
                    MatchEvent.match_id == match_uuid
                )
            )

            last_event_number = max_event_result.scalar_one()

            event_sequence = (
                1
                if last_event_number is None
                else last_event_number + 1
            )

            if moderation_status == "approved":
                event_type = "chat_message"

                payload = {
                    "chat_message_id": str(chat_message.id),
                    "user_id": str(chat_message.user_id),
                    "username": user.full_name or "Cricket Fan",
                    "message": chat_message.message,
                    "status": "visible"
                }

            else:
                event_type = "chat_moderation_result"

                payload = {
                    "chat_message_id": str(chat_message.id),
                    "user_id": str(chat_message.user_id),
                    "status": "hidden",
                    "moderation_status": "rejected",
                    "reason": moderation_reason
                }

            chat_event = MatchEvent(
                match_id=match_uuid,
                sequence_number=event_sequence,
                event_type=event_type,
                payload=payload
            )

            db.add(chat_event)

            await db.commit()
            await db.refresh(chat_event)

            event_message = {
                "sequence_number": chat_event.sequence_number,
                "event_type": chat_event.event_type,
                "payload": chat_event.payload,
                "created_at": chat_event.created_at.isoformat()
            }

        if event_message is not None:
            await manager.broadcast(
                match_id,
                event_message
            )

    except Exception:
        logger.exception(
            "Background moderation failed for chat message %s",
            chat_message_id
        )

        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(ChatMessage).where(
                        ChatMessage.id == UUID(chat_message_id)
                    )
                )

                chat_message = result.scalar_one_or_none()

                if (
                    chat_message
                    and chat_message.status == "pending"
                ):
                    chat_message.status = "hidden"
                    await db.commit()

        except Exception:
            logger.exception(
                "Could not safely hide failed chat message %s",
                chat_message_id
            )


async def get_match_chat_history(
    db,
    match_id: UUID,
    limit: int = 50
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
        select(ChatMessage)
        .where(
            ChatMessage.match_id == match_id,
            ChatMessage.status == "visible"
        )
        .order_by(
            ChatMessage.created_at.desc()
        )
        .limit(limit)
    )

    return list(reversed(result.scalars().all()))
