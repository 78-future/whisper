from sqlalchemy import and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.db.models import Friend, FriendRequest
from app.repositories.base_repository import BaseRepository


class FriendRepository(BaseRepository[Friend]):
    async def get_friends_by_user_id(self, db: AsyncSession, user_id: int) -> list[Friend]:
        result = await db.execute(
            select(Friend)
            .options(joinedload(Friend.friend_user))
            .where(Friend.user_id == user_id, Friend.status == "accepted")
        )
        return result.scalars().all()

    async def friendship_exists(self, db: AsyncSession, *, user_id: int, friend_id: int) -> bool:
        result = await db.execute(
            select(Friend.id).where(Friend.user_id == user_id, Friend.friend_id == friend_id)
        )
        return result.scalar_one_or_none() is not None

    async def create_bidirectional_friendship(self, db: AsyncSession, *, user_id: int, friend_id: int) -> None:
        db.add(Friend(user_id=user_id, friend_id=friend_id))
        db.add(Friend(user_id=friend_id, friend_id=user_id))
        await db.commit()

    async def delete_bidirectional_friendship(self, db: AsyncSession, *, user_id: int, friend_id: int) -> bool:
        deleted = False
        for left_id, right_id in ((user_id, friend_id), (friend_id, user_id)):
            result = await db.execute(
                delete(Friend).where(Friend.user_id == left_id, Friend.friend_id == right_id)
            )
            deleted = deleted or (result.rowcount or 0) > 0
        await db.execute(
            delete(FriendRequest).where(
                or_(
                    and_(FriendRequest.from_user_id == user_id, FriendRequest.to_user_id == friend_id),
                    and_(FriendRequest.from_user_id == friend_id, FriendRequest.to_user_id == user_id),
                )
            )
        )
        if deleted:
            await db.commit()
        return deleted

    async def get_pending_request_between(
        self,
        db: AsyncSession,
        *,
        from_user_id: int,
        to_user_id: int,
    ) -> FriendRequest | None:
        result = await db.execute(
            select(FriendRequest).where(
                or_(
                    and_(FriendRequest.from_user_id == from_user_id, FriendRequest.to_user_id == to_user_id),
                    and_(FriendRequest.from_user_id == to_user_id, FriendRequest.to_user_id == from_user_id),
                ),
                FriendRequest.status == "pending",
            )
        )
        return result.scalars().first()

    async def clear_resolved_requests_between(self, db: AsyncSession, *, user_id: int, friend_id: int) -> None:
        await db.execute(
            delete(FriendRequest).where(
                or_(
                    and_(FriendRequest.from_user_id == user_id, FriendRequest.to_user_id == friend_id),
                    and_(FriendRequest.from_user_id == friend_id, FriendRequest.to_user_id == user_id),
                ),
                FriendRequest.status.in_(["accepted", "rejected"]),
            )
        )

    async def create_friend_request(
        self,
        db: AsyncSession,
        *,
        from_user_id: int,
        to_user_id: int,
        message: str | None,
    ) -> FriendRequest:
        friend_request = FriendRequest(
            from_user_id=from_user_id,
            to_user_id=to_user_id,
            message=message,
            status="pending",
        )
        db.add(friend_request)
        await db.commit()
        await db.refresh(friend_request)
        return friend_request

    async def get_requests_for_user(
        self,
        db: AsyncSession,
        *,
        user_id: int,
        request_type: str,
    ) -> list[FriendRequest]:
        if request_type == "received":
            stmt = select(FriendRequest).where(
                FriendRequest.to_user_id == user_id,
                FriendRequest.status == "pending",
            )
        elif request_type == "sent":
            stmt = select(FriendRequest).where(
                FriendRequest.from_user_id == user_id,
                FriendRequest.status == "pending",
            )
        else:
            return []
        result = await db.execute(stmt.options(joinedload(FriendRequest.from_user)))
        return result.scalars().all()

    async def get_actionable_request(
        self,
        db: AsyncSession,
        *,
        request_id: int,
        user_id: int,
    ) -> FriendRequest | None:
        result = await db.execute(
            select(FriendRequest).where(
                FriendRequest.id == request_id,
                FriendRequest.to_user_id == user_id,
                FriendRequest.status == "pending",
            )
        )
        return result.scalars().first()


friend_repository = FriendRepository(Friend)
