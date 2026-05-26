from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import SecurityEvent


async def log_event(db: AsyncSession, user_id: int, event_type: str, detail: str = None):
    event = SecurityEvent(user_id=user_id, event_type=event_type, detail=detail, timestamp=datetime.utcnow())
    db.add(event)
    await db.commit()
    return True


async def get_events(db: AsyncSession, user_id: int, limit: int = 20):
    result = await db.execute(
        select(SecurityEvent)
        .where(SecurityEvent.user_id == user_id)
        .order_by(SecurityEvent.timestamp.desc())
        .limit(limit)
    )
    events = result.scalars().all()

    return [
        {
            "eventType": e.event_type,
            "detail": e.detail,
            "timestamp": e.timestamp
        } for e in events
    ]
