import logging
from typing import Any
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from ..deps import get_db
from ...api.ws.manager import manager as websocket_manager
from ...core.security import create_access_token, get_current_user
from ...db.database import get_db as get_background_db
from ...schemas.http.auth import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    VerifyCodeRequest,
)
from ...schemas.http.user import ResponseModel, UserOut
from ...services.password_reset_service import PasswordResetService
from ...services.user_service import user_service
from ...services.user_states_update import UserPresenceService, get_user_presence_service


logger = logging.getLogger(__name__)

router = APIRouter()

async def force_logout_user(user_id: int, username: str, user_presence_service: UserPresenceService):
    """
    在后台执行的强制下线任务
    """
    logger.info("开始强制下线用户 %s (ID: %s)", username, user_id)
    try:
        await websocket_manager.send_json_to_user(
            {
                "type": "force_logout",
                "data": {"reason": "您已在其他设备登录"}
            },
            user_id,
        )

        if websocket_manager.is_user_connected(user_id):
            await websocket_manager.disconnect(user_id, 1000, "Forced logout")

        async for db in get_background_db():
            try:
                await user_presence_service.user_logout(db, user_id)
            finally:
                await db.close()

        await websocket_manager.broadcast_user_status(user_id, "offline")
        logger.info("用户 %s (ID: %s) 的旧会话已成功终止", username, user_id)
    except Exception as e:
        logger.exception("执行强制下线任务失败: %s", e)

@router.post("/auth/login", response_model=ResponseModel)
async def login(
    background_tasks: BackgroundTasks,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
    user_presence_service: UserPresenceService = Depends(get_user_presence_service),
) -> Any:
    """
    用户登录
    """
    user = await user_service.authenticate_user(
        db=db,
        user_in=UserLogin(username=form_data.username, password=form_data.password),
    )

    if user_presence_service.is_user_online(user.id):
        background_tasks.add_task(
            force_logout_user, user.id, user.username, user_presence_service
        )

    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username}
    )

    # 将 user ORM 模型转换为 Pydantic 模型，再转换为 dict
    user_out = UserOut.model_validate(user)

    return {
        "success": True,
        "message": "Login successful",
        "data": {
            "token": access_token,
            "user": user_out.model_dump(by_alias=True),
        },
    }

@router.post('/auth/register', response_model=ResponseModel)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    user = await user_service.register_user(db=db, user_in=user_in)
    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username}
    )
    # 将 user ORM 模型转换为 Pydantic 模型，再转换为 dict
    user_out = UserOut.model_validate(user)
    return {
        "success": True, 
        "message": "注册成功", 
        "data": {
            "token": access_token,
            "user": user_out.model_dump(by_alias=True)
        }
    }

@router.get('/auth/me', response_model=UserOut)
async def get_me(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 从数据库获取最新的用户信息，确保头像等信息是最新的
    user = await user_service.get_user(db, user_id=int(current_user.id))
    if user:
        return user
    raise HTTPException(status_code=404, detail="User not found")

@router.post('/auth/logout')
def logout():
    # JWT无状态，前端只需丢弃token即可
    return {"success": True, "message": "退出登录成功"}

@router.post('/auth/refresh')
async def refresh_token(current_user: UserOut = Depends(get_current_user)):
    token = create_access_token({"sub": current_user.id, "username": current_user.username})
    return {"success": True, "data": {"token": token}}

@router.get('/users/search')
async def user_search(
    q: str,
    page: int = 1,
    limit: int = 20,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return {"success": True, "data": await user_service.search_users(db, q, page, limit)}

# 密码重置相关API
@router.post('/auth/forgot-password')
async def forgot_password(request: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """发送密码重置验证码"""
    return await PasswordResetService.send_reset_code(db, request.email)

@router.post('/auth/verify-reset-code')
async def verify_reset_code(request: VerifyCodeRequest, db: AsyncSession = Depends(get_db)):
    """验证重置验证码"""
    return await PasswordResetService.verify_reset_code(db, request.email, request.code)

@router.post('/auth/reset-password')
async def reset_password(request: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """重置密码"""
    return await PasswordResetService.reset_password(db, request.email, request.code, request.new_password)
