from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AICommentaryResponse(BaseModel):
    id: UUID
    match_id: UUID
    delivery_id: UUID
    commentary_text: str
    provider: str
    model_name: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
