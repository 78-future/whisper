import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import SignalingMessage

async def save_signaling_message(db: AsyncSession, from_user_id: int, to_user_id: int, msg_type: str, data: dict):
    msg = SignalingMessage(
        from_user_id=from_user_id,
        to_user_id=to_user_id,
        msg_type=msg_type,
        data=json.dumps(data),
        timestamp=datetime.utcnow(),
        is_handled=False
    )
    db.add(msg)
    await db.commit()
    return True

async def get_pending_signaling(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(SignalingMessage).where(
            SignalingMessage.to_user_id == user_id,
            SignalingMessage.is_handled.is_(False),
        )
    )
    msgs = result.scalars().all()
    result = []
    for m in msgs:
        result.append({
            "id": m.id,
            "type": m.msg_type,
            "from_id": m.from_user_id,
            "to_id": m.to_user_id,
            "fromUserId": m.from_user_id,
            "toUserId": m.to_user_id,
            "payload": json.loads(m.data),
            "data": json.loads(m.data),
            "timestamp": m.timestamp.isoformat() if m.timestamp else None
        })
        m.is_handled = True
    await db.commit()
    return result
