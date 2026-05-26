from datetime import datetime
from typing import Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import Message
from ..repositories.message_repository import message_repository
from ..schemas.http.message import MessageCreate


class MessageService:
    async def create_message(self, db: AsyncSession, *, message_in: MessageCreate, from_user_id: int) -> Message:
        return await message_repository.create_relay_message(
            db,
            from_id=from_user_id,
            to_id=message_in.to_id,
            encrypted_content=message_in.encrypted_content,
            message_type=message_in.message_type,
        )

    async def send_message(
        self,
        db: AsyncSession,
        *,
        from_id: int,
        to_id: int,
        encrypted_content: str,
        message_type: str = "text",
        file_path: str | None = None,
        file_name: str | None = None,
        recipient_online: bool = False,
    ) -> Message:
        return await message_repository.create_relay_message(
            db,
            from_id=from_id,
            to_id=to_id,
            encrypted_content=encrypted_content,
            message_type=message_type,
            file_path=file_path,
            file_name=file_name,
            delivered=recipient_online,
        )

    async def get_message_history(
        self,
        db: AsyncSession,
        *,
        user_id: int,
        friend_id: int,
        skip: int,
        limit: int,
    ) -> list[Message]:
        return await message_repository.get_history_with_user(
            db,
            user_id=user_id,
            friend_id=friend_id,
            skip=skip,
            limit=limit,
        )

    async def delete_message(self, db: AsyncSession, user_id: int, message_id: int) -> Tuple[bool, str]:
        message = await message_repository.get(db, id=message_id)
        if not message:
            return False, "消息不存在"
        if message.from_id != user_id and message.to_id != user_id:
            return False, "无权限删除该消息"
        await message_repository.remove(db, id=message_id)
        return True, "消息删除成功"

    async def get_undelivered_messages(self, db: AsyncSession, user_id: int) -> list[Message]:
        return await message_repository.get_undelivered_for_user(db, user_id=user_id)

    async def mark_message_delivered(self, db: AsyncSession, message: Message) -> None:
        message.delivered = True
        message.status = "delivered"
        if message.delivered_at is None:
            message.delivered_at = datetime.utcnow()
        await db.commit()

    async def mark_messages_delivered(self, db: AsyncSession, messages: list[Message]) -> None:
        if not messages:
            return

        for message in messages:
            message.delivered = True
            message.status = "delivered"
            if message.delivered_at is None:
                message.delivered_at = datetime.utcnow()

        await db.commit()


message_service = MessageService()
