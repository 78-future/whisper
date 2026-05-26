from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..deps import get_db
from ...core.security import get_current_user
from ...schemas.http.user import UserOut
from ...services import security_event_service

router = APIRouter()

@router.get('/security/events')
async def get_security_events(limit: int = 20, current_user: UserOut = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return {"success": True, "data": await security_event_service.get_events(db, int(current_user.id), limit)}
