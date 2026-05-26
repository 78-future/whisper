from datetime import datetime
from typing import Optional

from pydantic import AliasChoices, Field

from ..base import AppBaseModel, AppORMModel


class UserBase(AppBaseModel):
    username: str
    email: str
    avatar: Optional[str] = Field(
        None,
        validation_alias=AliasChoices("avatar", "avatarUrl"),
        serialization_alias="avatarUrl",
    )


class UserOut(AppORMModel):
    id: int = Field(
        ...,
        validation_alias=AliasChoices("id", "userId"),
        serialization_alias="userId",
    )
    username: str
    email: str
    avatar: Optional[str] = None
    created_at: datetime


class ResponseModel(AppBaseModel):
    success: bool
    message: Optional[str] = None
    data: Optional[dict] = None
    error: Optional[str] = None


class UserProfileBase(AppBaseModel):
    birthday: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    hobbies: Optional[str] = None
    signature: Optional[str] = None
    display_name: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(UserProfileBase):
    pass


class UserProfileOut(UserProfileBase, AppORMModel):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class UserProfileWithUserInfo(UserProfileBase, AppORMModel):
    id: int
    user_id: int
    username: str
    email: str
    avatar: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class KeyBase(AppBaseModel):
    public_key: str


class KeyCreate(KeyBase):
    pass


class Key(KeyBase, AppORMModel):
    id: int
    user_id: int
    fingerprint: str
    updated_at: datetime
