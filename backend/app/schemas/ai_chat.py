from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class AIConversationCreate(BaseModel):
    match_id: UUID | None = None

    title: str = Field(
        default="New Match Conversation",
        min_length=1,
        max_length=200
    )


class AIConversationResponse(BaseModel):
    id: UUID
    user_id: UUID
    match_id: UUID | None
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIMessageCreate(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=2000
    )


class AIMessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    provider: str | None
    model_name: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIConversationDetailResponse(BaseModel):
    id: UUID
    user_id: UUID
    match_id: UUID | None
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[AIMessageResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
