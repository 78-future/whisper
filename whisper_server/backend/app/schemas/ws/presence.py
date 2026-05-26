from typing import Literal, Optional

from ..base import AppBaseModel


class HeartbeatRequest(AppBaseModel):
    timestamp: Optional[str] = None


class UserStatusResponse(AppBaseModel):
    user_id: int
    username: str
    status: str
    last_seen: Optional[str]
    has_connection: bool
    last_heartbeat: Optional[str]


class HeartbeatResponseEvent(AppBaseModel):
    type: Literal["heartbeat_response"] = "heartbeat_response"
    timestamp: int
