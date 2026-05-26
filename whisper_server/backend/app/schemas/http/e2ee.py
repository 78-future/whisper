from typing import Optional

from pydantic import Field

from ..base import AppBaseModel


class OneTimePreKeyIn(AppBaseModel):
    key_id: int
    public_key: str


class SignedPreKeyIn(AppBaseModel):
    key_id: int
    public_key: str
    signature: str


class E2EEKeyBundleUpload(AppBaseModel):
    identity_public_key: str
    identity_key_fingerprint: Optional[str] = None
    signed_pre_key: SignedPreKeyIn
    one_time_pre_keys: list[OneTimePreKeyIn] = Field(default_factory=list)


class E2EEKeyBundleUploadResult(AppBaseModel):
    user_id: int
    identity_public_key: str
    identity_key_fingerprint: Optional[str] = None
    signed_pre_key_id: int
    uploaded_one_time_pre_keys: int


class SignedPreKeyOut(AppBaseModel):
    key_id: int
    public_key: str
    signature: str


class OneTimePreKeyOut(AppBaseModel):
    key_id: int
    public_key: str


class E2EEPreKeyBundleOut(AppBaseModel):
    user_id: int
    username: str
    identity_public_key: str
    identity_key_fingerprint: Optional[str] = None
    signed_pre_key: SignedPreKeyOut
    one_time_pre_key: Optional[OneTimePreKeyOut] = None


class E2EEKeyBundleStatus(AppBaseModel):
    user_id: int
    identity_public_key: Optional[str] = None
    identity_key_fingerprint: Optional[str] = None
    active_signed_pre_key_id: Optional[int] = None
    available_one_time_pre_keys: int
