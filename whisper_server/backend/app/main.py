from contextlib import asynccontextmanager
import logging

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, WebSocket
from fastapi.exception_handlers import RequestValidationError
from fastapi.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR

# 加载环境变量
load_dotenv()

from .api.steganography import router as steganography_router
from .api.v1.routers import api_routers as routers_v1
from .api.ws.events import websocket_endpoint
from .api.ws.manager import ConnectionManager, manager
from .core.config import APP_HOST, APP_PORT, CORS_ORIGINS, UPLOADS_DIR
from .core.security import decode_access_token
from .db.database import engine, get_db
from .db.models import Base, User
from .services.user_states_update import (
    cleanup_user_presence_service,
    initialize_user_presence_service,
)


logger = logging.getLogger(__name__)

# 创建 ConnectionManager 单例
# connection_manager = ConnectionManager() # manager已经从websocket.manager导入，无需重复创建

# 定义一个依赖项，用于获取 ConnectionManager 实例
def get_connection_manager():
    return manager


def get_allowed_origins() -> list[str]:
    if CORS_ORIGINS:
        return CORS_ORIGINS

    return [
        "http://localhost:1420",
        "http://127.0.0.1:1420",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ]

async def reset_all_users_offline(db: AsyncSession):
    """重置所有用户状态为离线
    
    在服务器启动时调用，确保数据库中的用户状态正确
    """
    try:
        stmt = update(User).where(User.status == 'online').values(status='offline')
        result = await db.execute(stmt)
        await db.commit()
        logger.info("应用启动时已重置 %s 个在线用户状态", result.rowcount)
    except Exception as e:
        logger.exception("重置用户状态失败: %s", str(e))
        await db.rollback()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("服务启动中")

    user_states_service = initialize_user_presence_service(manager)

    try:
        async with engine.begin() as conn:
            # await conn.run_sync(Base.metadata.drop_all) # 可选：取消注释以在每次启动时清空数据库
            await conn.run_sync(Base.metadata.create_all)

        async for db in get_db():
            try:
                # 重置所有用户状态为离线（服务器重启时）
                await reset_all_users_offline(db)
            finally:
                await db.close()

        await user_states_service.start_heartbeat_monitor()
        
        logger.info("用户状态服务初始化成功")
    except Exception as e:
        logger.exception("数据库或用户状态服务初始化失败: %s", str(e))
    
    yield
    
    # 清理用户状态服务
    try:
        await cleanup_user_presence_service()
        logger.info("用户状态服务清理完成")
    except Exception as e:
        logger.exception("用户状态服务清理失败: %s", str(e))
    
    logger.info("服务已关闭")

app = FastAPI(lifespan=lifespan)

# 添加禁用图片API日志的中间件


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# 注册API路由
app.include_router(routers_v1)
app.include_router(steganography_router)


app.mount("/static", StaticFiles(directory=str(UPLOADS_DIR)), name="static")


@app.websocket("/ws/{user_id}")
async def websocket_route(
    websocket: WebSocket, 
    user_id: int, 
    manager: ConnectionManager = Depends(get_connection_manager),
    db: AsyncSession = Depends(get_db)
):
    # 从query参数获取token进行验证
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    try:
        token_payload = decode_access_token(token)
    except Exception:
        await websocket.close(code=1008)
        return
    
    # 验证用户ID是否匹配
    try:
        stmt = select(User).where(User.id == token_payload.user_id, User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()
        if not user:
            await websocket.close(code=1008)
            return
    except Exception as e:
        logger.exception("WebSocket 用户验证失败: %s", str(e))
        await websocket.close(code=1008)
        return
    
    # 将db会话传递给websocket_endpoint
    await websocket_endpoint(websocket, user_id, manager, db)

ERROR_CODE_MAP = {
    401: "UNAUTHORIZED",
    404: "NOT_FOUND",
    422: "BAD_REQUEST",
    500: "INTERNAL_SERVER_ERROR"
}

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    code = ERROR_CODE_MAP.get(exc.status_code, str(exc.status_code))
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "error": code
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "请求参数错误",
            "error": "BAD_REQUEST",
            "details": exc.errors()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    error_traceback = traceback.format_exc()
    logger.error(
        "未处理异常，请求路径: %s, 异常类型: %s, 异常信息: %s\n%s",
        request.url,
        type(exc).__name__,
        str(exc),
        error_traceback,
    )
    
    return JSONResponse(
        status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": f"服务器内部错误: {str(exc)}",
            "error": "INTERNAL_SERVER_ERROR"
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=True)
