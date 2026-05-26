from fastapi import APIRouter

from . import (
    auth,
    avatar,
    e2ee,
    friends,
    messages,
    security,
    signaling,
    upload,
    user_profile,
    user_status,
)


api_routers = APIRouter(prefix="/api/v1")

api_routers.include_router(auth.router, tags=["auth"])
api_routers.include_router(friends.router, tags=["friends"])
api_routers.include_router(messages.router, tags=["messages"])
api_routers.include_router(e2ee.router, tags=["e2ee"])
api_routers.include_router(signaling.router, tags=["signaling"])
api_routers.include_router(avatar.router, tags=["avatar"])
api_routers.include_router(security.router, tags=["security"])
api_routers.include_router(user_status.router, tags=["user-status"])
api_routers.include_router(user_profile.router, tags=["user-profile"])
api_routers.include_router(upload.router, tags=["upload"])


@api_routers.get("/ping", tags=["system"])
async def ping():
    return {"status": "ok", "msg": "pong"}
