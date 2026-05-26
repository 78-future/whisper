from datetime import datetime
from typing import Optional

from ..base import AppBaseModel, AppORMModel


class FriendBase(AppBaseModel):
    friend_id: int


class FriendCreate(AppBaseModel):
    friend_id: int


class Friend(FriendBase, AppORMModel):
    id: int
    user_id: int
    created_at: datetime


class FriendRequestCreate(AppBaseModel):
    to_user_id: int
    message: Optional[str] = None


class FriendRequestResponse(AppBaseModel):
    request_id: int
    action: str


class FriendRequestOut(AppORMModel):
    id: int
    from_user_id: int
    to_user_id: int
    status: str
    message: Optional[str] = None
    created_at: datetime
    from_user_username: str
    from_user_avatar: Optional[str] = None


class FriendOut(AppORMModel):
    id: int
    username: str
    avatar: Optional[str] = None
    status: str


class PaginatedFriendsResponse(AppBaseModel):
    items: list[FriendOut]
    total: int
    page: int
    limit: int
