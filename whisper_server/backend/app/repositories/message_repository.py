from sqlalchemy import or_, and_
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Message
from app.repositories.base_repository import BaseRepository


class MessageRepository(BaseRepository[Message]):
    async def create_relay_message(
        self,
        db: AsyncSession,
        *,
        from_id: int,
        to_id: int,
        encrypted_content: str,
        message_type: str = "text",
        file_path: str | None = None,
        file_name: str | None = None,
        delivered: bool = False,
    ) -> Message:
        return await self.create(
            db,
            obj_in={
                "from_id": from_id,
                "to_id": to_id,
                "encrypted_content": encrypted_content,
                "message_type": message_type,
                "status": "delivered" if delivered else "sent",
                "delivered": delivered,
                "file_path": file_path,
                "file_name": file_name,
            },
        )

    async def get_history_with_user(
        self,
        db: AsyncSession,
        *,
        user_id: int,
        friend_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Message]:
        result = await db.execute(
            select(Message)
            .where(
                or_(
                    and_(Message.from_id == user_id, Message.to_id == friend_id),
                    and_(Message.from_id == friend_id, Message.to_id == user_id),
                )
            )
            .order_by(Message.timestamp.asc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_undelivered_for_user(self, db: AsyncSession, *, user_id: int) -> list[Message]:
        result = await db.execute(
            select(Message)
            .where(Message.to_id == user_id, Message.delivered.is_(False))
            .order_by(Message.timestamp.asc())
        )
        return result.scalars().all()


message_repository = MessageRepository(Message)
