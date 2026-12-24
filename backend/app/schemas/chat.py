from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ChatMessageCreate(BaseModel):
    message: str = Field(min_length=1, max_length=500)


class ChatMessageResponse(BaseModel):
    id: UUID
    match_id: UUID
    user_id: UUID
    message: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessageSubmitResponse(BaseModel):
    chat_message: ChatMessageResponse
    moderation_status: str
    moderation_reason: str | None = None
    provider: str


class ModerationResult(BaseModel):
    moderation_status: str
    reason: str | None = None
    provider: str
