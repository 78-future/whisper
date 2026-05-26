from ..base import AppBaseModel
from .user import UserBase, UserOut


class UserCreate(UserBase):
    password: str


class UserLogin(AppBaseModel):
    username: str
    password: str


class TokenData(AppBaseModel):
    token: str
    user: UserOut


class TokenPayload(AppBaseModel):
    user_id: int
    username: str | None = None


class ForgotPasswordRequest(AppBaseModel):
    email: str


class VerifyCodeRequest(AppBaseModel):
    email: str
    code: str


class ResetPasswordRequest(AppBaseModel):
    email: str
    code: str
    new_password: str
