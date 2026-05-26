from typing import Literal, Optional

from pydantic import AliasChoices, Field

from ..base import AppBaseModel
from ..http.message import Message


class ChatMessagePayload(AppBaseModel):
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to"),
        serialization_alias="toId",
    )
    encrypted_content: str
    message_type: str = "text"
    file_path: Optional[str] = None
    file_name: Optional[str] = None


class TypingEventPayload(AppBaseModel):
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to"),
        serialization_alias="toId",
    )
    is_typing: bool = Field(
        ...,
        validation_alias=AliasChoices("isTyping", "is_typing"),
        serialization_alias="isTyping",
    )


class ScreenshotAlertPayload(AppBaseModel):
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to"),
        serialization_alias="toId",
    )


class ErrorEvent(AppBaseModel):
    type: Literal["error"] = "error"
    message: str


class MessageEvent(AppBaseModel):
    type: Literal["message"] = "message"
    data: Message


class TypingEventData(AppBaseModel):
    from_id: int = Field(
        ...,
        validation_alias=AliasChoices("fromId", "from_id", "from"),
        serialization_alias="fromId",
    )
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to_id", "to"),
        serialization_alias="toId",
    )
    is_typing: bool = Field(
        ...,
        validation_alias=AliasChoices("isTyping", "is_typing"),
        serialization_alias="isTyping",
    )


class TypingEvent(AppBaseModel):
    type: Literal["typing"] = "typing"
    data: TypingEventData


class ScreenshotAlertEventData(AppBaseModel):
    from_id: int = Field(
        ...,
        validation_alias=AliasChoices("fromId", "from_id", "from"),
        serialization_alias="fromId",
    )
    to_id: int = Field(
        ...,
        validation_alias=AliasChoices("toId", "to_id", "to"),
        serialization_alias="toId",
    )


class ScreenshotAlertEvent(AppBaseModel):
    type: Literal["screenshot_alert"] = "screenshot_alert"
    data: ScreenshotAlertEventData
