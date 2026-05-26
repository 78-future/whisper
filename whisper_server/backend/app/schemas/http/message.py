from datetime import datetime, timezone
from typing import Optional

from pydantic import AliasChoices, Field, field_serializer

from ..base import AppBaseModel, AppORMModel


class MessageBase(AppBaseModel):
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to"),
        serialization_alias="toId",
    )
    encrypted_content: str
    message_type: str = "text"


class MessageCreate(MessageBase):
    pass


class Message(MessageBase, AppORMModel):
    id: int
    from_id: int = Field(
        ...,
        validation_alias=AliasChoices("fromId", "from"),
        serialization_alias="fromId",
    )
    file_path: Optional[str] = None
    file_name: Optional[str] = None
    timestamp: datetime
    delivered: bool = False

    @field_serializer("timestamp", mode="plain")
    @classmethod
    def serialize_timestamp(cls, v) -> int:
        if isinstance(v, datetime):
            # naive datetime (来自 utcnow) 强制视为 UTC，避免 .timestamp() 按本地时区推导
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            return int(v.timestamp() * 1000)
        if isinstance(v, (int, float)):
            return int(v)
        return 0
