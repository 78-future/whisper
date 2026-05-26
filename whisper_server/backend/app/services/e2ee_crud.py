from __future__ import annotations

from datetime import datetime
from typing import Any, Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from ..db.models import Friend, Message, OneTimePreKey, SignedPreKey, User


async def get_contact_list(
    db: AsyncSession,
    *,
    user_id: int,
    page: int = 1,
    limit: int = 50,
) -> dict[str, Any]:
    result = await db.execute(
        select(Friend)
        .options(joinedload(Friend.friend_user))
        .where(Friend.user_id == user_id, Friend.status == "accepted")
        .order_by(Friend.created_at.desc())
    )
    friendships = result.scalars().all()
    items = [
        {
            "id": friendship.friend_user.id,
            "username": friendship.friend_user.username,
            "avatar": friendship.friend_user.avatar,
            "status": friendship.friend_user.status,
        }
        for friendship in friendships
        if friendship.friend_user is not None
    ]
    total = len(items)
    start = max(page - 1, 0) * limit
    end = start + limit
    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "limit": limit,
    }


async def upload_key_bundle(
    db: AsyncSession,
    *,
    user_id: int,
    identity_public_key: str,
    identity_key_fingerprint: str | None = None,
    signed_pre_key_id: int,
    signed_pre_key_public: str,
    signed_pre_key_signature: str,
    one_time_pre_keys: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    user = await db.get(User, user_id)
    if user is None:
        raise ValueError("user not found")

    user.identity_public_key = identity_public_key
    user.identity_key_fingerprint = identity_key_fingerprint

    current_signed_pre_keys = await db.execute(
        select(SignedPreKey).where(SignedPreKey.user_id == user_id, SignedPreKey.is_active.is_(True))
    )
    for current_key in current_signed_pre_keys.scalars().all():
        current_key.is_active = False
        current_key.rotated_at = datetime.utcnow()

    signed_pre_key_result = await db.execute(
        select(SignedPreKey).where(
            SignedPreKey.user_id == user_id,
            SignedPreKey.key_id == signed_pre_key_id,
        )
    )
    signed_pre_key = signed_pre_key_result.scalars().first()
    if signed_pre_key is None:
        signed_pre_key = SignedPreKey(
            user_id=user_id,
            key_id=signed_pre_key_id,
            public_key=signed_pre_key_public,
            signature=signed_pre_key_signature,
            is_active=True,
        )
        db.add(signed_pre_key)
    else:
        signed_pre_key.public_key = signed_pre_key_public
        signed_pre_key.signature = signed_pre_key_signature
        signed_pre_key.is_active = True
        signed_pre_key.rotated_at = None

    created_one_time_key_count = 0
    for key in one_time_pre_keys:
        key_id = int(key["key_id"])
        public_key = str(key["public_key"])
        existing_key_result = await db.execute(
            select(OneTimePreKey).where(
                OneTimePreKey.user_id == user_id,
                OneTimePreKey.key_id == key_id,
            )
        )
        existing_key = existing_key_result.scalars().first()
        if existing_key is None:
            db.add(
                OneTimePreKey(
                    user_id=user_id,
                    key_id=key_id,
                    public_key=public_key,
                )
            )
            created_one_time_key_count += 1
            continue
        existing_key.public_key = public_key
        existing_key.is_consumed = False
        existing_key.consumed_by_user_id = None
        existing_key.consumed_at = None

    await db.commit()
    return {
        "user_id": user_id,
        "identity_public_key": user.identity_public_key,
        "identity_key_fingerprint": user.identity_key_fingerprint,
        "signed_pre_key_id": signed_pre_key_id,
        "uploaded_one_time_pre_keys": created_one_time_key_count,
    }


async def get_prekey_bundle(
    db: AsyncSession,
    *,
    owner_user_id: int,
    requester_user_id: int | None = None,
    consume_one_time_key: bool = True,
) -> dict[str, Any] | None:
    user_result = await db.execute(select(User).where(User.id == owner_user_id))
    user = user_result.scalars().first()
    if user is None or not user.identity_public_key:
        return None

    signed_pre_key_result = await db.execute(
        select(SignedPreKey)
        .where(SignedPreKey.user_id == owner_user_id, SignedPreKey.is_active.is_(True))
        .order_by(SignedPreKey.created_at.desc())
    )
    signed_pre_key = signed_pre_key_result.scalars().first()
    if signed_pre_key is None:
        return None

    one_time_pre_key_result = await db.execute(
        select(OneTimePreKey)
        .where(OneTimePreKey.user_id == owner_user_id, OneTimePreKey.is_consumed.is_(False))
        .order_by(OneTimePreKey.created_at.asc())
    )
    one_time_pre_key = one_time_pre_key_result.scalars().first()

    one_time_pre_key_payload: dict[str, Any] | None = None
    if one_time_pre_key is not None:
        if consume_one_time_key:
            delete_result = await db.execute(
                delete(OneTimePreKey).where(
                    OneTimePreKey.id == one_time_pre_key.id,
                    OneTimePreKey.is_consumed.is_(False),
                )
            )
            if delete_result.rowcount == 1:
                one_time_pre_key_payload = {
                    "key_id": one_time_pre_key.key_id,
                    "public_key": one_time_pre_key.public_key,
                }
                await db.commit()
            else:
                await db.rollback()
                one_time_pre_key_payload = None
        else:
            one_time_pre_key_payload = {
                "key_id": one_time_pre_key.key_id,
                "public_key": one_time_pre_key.public_key,
            }

    return {
        "user_id": user.id,
        "username": user.username,
        "identity_public_key": user.identity_public_key,
        "identity_key_fingerprint": user.identity_key_fingerprint,
        "signed_pre_key": {
            "key_id": signed_pre_key.key_id,
            "public_key": signed_pre_key.public_key,
            "signature": signed_pre_key.signature,
        },
        "one_time_pre_key": one_time_pre_key_payload,
    }


async def get_key_bundle_status(
    db: AsyncSession,
    *,
    user_id: int,
) -> dict[str, Any]:
    user = await db.get(User, user_id)
    if user is None:
        raise ValueError("user not found")

    signed_pre_key_result = await db.execute(
        select(SignedPreKey)
        .where(SignedPreKey.user_id == user_id, SignedPreKey.is_active.is_(True))
        .order_by(SignedPreKey.created_at.desc())
    )
    signed_pre_key = signed_pre_key_result.scalars().first()

    available_one_time_pre_keys = await db.scalar(
        select(func.count(OneTimePreKey.id)).where(
            OneTimePreKey.user_id == user_id,
            OneTimePreKey.is_consumed.is_(False),
        )
    )

    return {
        "user_id": user_id,
        "identity_public_key": user.identity_public_key,
        "identity_key_fingerprint": user.identity_key_fingerprint,
        "active_signed_pre_key_id": signed_pre_key.key_id if signed_pre_key else None,
        "available_one_time_pre_keys": int(available_one_time_pre_keys or 0),
    }


async def store_relay_message(
    db: AsyncSession,
    *,
    from_user_id: int,
    to_user_id: int,
    ciphertext: str,
    message_type: str = "text",
    delivered: bool = False,
    file_path: str | None = None,
    file_name: str | None = None,
) -> Message:
    message = Message(
        from_id=from_user_id,
        to_id=to_user_id,
        encrypted_content=ciphertext,
        message_type=message_type,
        status="delivered" if delivered else "sent",
        delivered=delivered,
        file_path=file_path,
        file_name=file_name,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message
