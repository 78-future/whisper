from sqlalchemy.ext.asyncio import AsyncSession

from ..db import models
from ..repositories.friend_repository import friend_repository


async def get_friends(db: AsyncSession, user_id: int, page: int = 1, limit: int = 50):
    friendships = await friend_repository.get_friends_by_user_id(db, user_id)
    items = []
    for friendship in friendships:
        friend_user = friendship.friend_user
        if not friend_user:
            continue
        items.append(
            {
                "id": friend_user.id,
                "username": friend_user.username,
                "email": friend_user.email,
                "avatar": friend_user.avatar,
                "status": friend_user.status,
                "last_seen": friend_user.last_seen,
                "created_at": friendship.created_at,
                "online": friend_user.status == "online",
            }
        )
    total = len(items)
    start = max(page - 1, 0) * limit
    end = start + limit
    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "limit": limit,
    }


async def remove_friend(db: AsyncSession, user_id: int, friend_id: int):
    return await friend_repository.delete_bidirectional_friendship(
        db,
        user_id=user_id,
        friend_id=friend_id,
    )


async def send_friend_request(db: AsyncSession, from_user_id: int, to_user_id: int, message: str = None):
    target_user = await db.get(models.User, to_user_id)
    if not target_user:
        return {"success": False, "message": "用户不存在"}
    if from_user_id == to_user_id:
        return {"success": False, "message": "不能添加自己为好友"}
    if await friend_repository.friendship_exists(db, user_id=from_user_id, friend_id=to_user_id):
        return {"success": False, "message": "已经是好友"}
    if await friend_repository.friendship_exists(db, user_id=to_user_id, friend_id=from_user_id):
        return {"success": False, "message": "已经是好友"}
    pending_request = await friend_repository.get_pending_request_between(
        db,
        from_user_id=from_user_id,
        to_user_id=to_user_id,
    )
    if pending_request:
        return {"success": False, "message": "已有待处理的好友申请"}
    await friend_repository.clear_resolved_requests_between(
        db,
        user_id=from_user_id,
        friend_id=to_user_id,
    )
    friend_request = await friend_repository.create_friend_request(
        db,
        from_user_id=from_user_id,
        to_user_id=to_user_id,
        message=message,
    )
    return {"success": True, "message": "好友申请已发送", "data": {"request_id": friend_request.id}}


async def get_friend_requests(db: AsyncSession, user_id: int, request_type: str = "received"):
    requests = await friend_repository.get_requests_for_user(
        db,
        user_id=user_id,
        request_type=request_type,
    )
    return [
        {
            "id": req.id,
            "from_user_id": req.from_user_id,
            "to_user_id": req.to_user_id,
            "status": req.status,
            "message": req.message,
            "created_at": req.created_at,
            "from_user_username": req.from_user.username if req.from_user else None,
            "from_user_avatar": req.from_user.avatar if req.from_user else None,
        }
        for req in requests
    ]


async def handle_friend_request(db: AsyncSession, request_id: int, user_id: int, action: str):
    friend_request = await friend_repository.get_actionable_request(
        db,
        request_id=request_id,
        user_id=user_id,
    )
    if not friend_request:
        return None
    if action == "accept":
        if not await friend_repository.friendship_exists(
            db,
            user_id=friend_request.from_user_id,
            friend_id=friend_request.to_user_id,
        ):
            await friend_repository.create_bidirectional_friendship(
                db,
                user_id=friend_request.from_user_id,
                friend_id=friend_request.to_user_id,
            )
        friend_request.status = "accepted"
    elif action == "reject":
        friend_request.status = "rejected"
    else:
        return None
    await db.commit()
    await db.refresh(friend_request)
    return friend_request

class FriendService:
    async def get_friends(
        self,
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        limit: int = 50,
    ):
        return await get_friends(
            db,
            user_id=user_id,
            page=page,
            limit=limit,
        )

    async def send_friend_request(self, db: AsyncSession, from_user_id: int, to_user_id: int, message: str = None):
        return await send_friend_request(db, from_user_id, to_user_id, message)

    async def remove_friend(self, db: AsyncSession, user_id: int, friend_id: int):
        return await remove_friend(db, user_id, friend_id)

    async def get_friend_requests(self, db: AsyncSession, user_id: int, request_type: str = 'received'):
        return await get_friend_requests(db, user_id, request_type)

    async def handle_friend_request(self, db: AsyncSession, request_id: int, user_id: int, action: str):
        return await handle_friend_request(db, request_id, user_id, action)


friend_service = FriendService()
