from typing import Optional

from pydantic import AliasChoices, Field

from ..base import AppBaseModel


class OfferRequest(AppBaseModel):
    target_user_id: int
    offer: dict


class AnswerRequest(AppBaseModel):
    target_user_id: int
    answer: dict = Field(
        ...,
        validation_alias=AliasChoices("answer", "offer"),
        serialization_alias="answer",
    )


class IceCandidateRequest(AppBaseModel):
    target_user_id: int
    candidate: dict


class SignalingForwardEvent(AppBaseModel):
    type: str
    from_user_id: int = Field(
        ...,
        validation_alias=AliasChoices("fromUserId", "from_id", "fromId"),
        serialization_alias="fromUserId",
    )
    to_user_id: int = Field(
        ...,
        validation_alias=AliasChoices("toUserId", "to_id", "toId"),
        serialization_alias="toUserId",
    )
    payload: Optional[dict] = None
    call_id: Optional[str] = Field(
        None,
        validation_alias=AliasChoices("callId", "call_id"),
        serialization_alias="callId",
    )
    offer: Optional[dict] = None
    answer: Optional[dict] = None
    candidate: Optional[dict] = None
    reason: Optional[str] = None
