from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class MeetingCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=10000)
    starts_at: datetime
    ends_at: datetime | None = None
    participant_user_ids: list[int] = Field(default_factory=list, max_length=500)

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value


class MeetingResponse(BaseModel):
    id: int
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime | None
    status: Literal["scheduled", "waiting", "active", "completed", "cancelled"]
    meeting_link: str
    host_user_id: int
    created_at: datetime


class MeetingParticipantResponse(BaseModel):
    user_id: int
    role: Literal["host", "co_host", "participant"]
    removed_at: datetime | None
    blocked_rejoin: bool


class MeetingRemoveParticipant(BaseModel):
    blocked_rejoin: bool = True


class NotificationResponse(BaseModel):
    id: int
    kind: str
    title: str
    body: str | None
    resource_type: str | None
    resource_id: int | None
    is_read: bool
    created_at: datetime


class AIMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class AIMessageResponse(BaseModel):
    id: int
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: datetime


class AIConversationCreate(BaseModel):
    title: str = Field(default="NexaWork Assistant", min_length=1, max_length=255)


class AIConversationResponse(BaseModel):
    id: int
    title: str
    created_at: datetime


class SearchResult(BaseModel):
    type: str
    id: int
    title: str
    snippet: str | None = None

