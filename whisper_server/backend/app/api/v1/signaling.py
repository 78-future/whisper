from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..deps import get_db
from ...core.security import get_current_user
from ...schemas.http.user import UserOut
from ...schemas.ws.signaling import AnswerRequest, IceCandidateRequest, OfferRequest
from ...services import signaling_service

router = APIRouter()


@router.post('/signaling/offer')
async def send_offer(body: OfferRequest, current_user: UserOut = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await signaling_service.save_signaling_message(db, int(current_user.id), body.target_user_id, 'offer', body.offer)
    return {"success": True, "message": "Offer发送成功"}

@router.post('/signaling/answer')
async def send_answer(body: AnswerRequest, current_user: UserOut = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await signaling_service.save_signaling_message(db, int(current_user.id), body.target_user_id, 'answer', body.answer)
    return {"success": True, "message": "Answer发送成功"}

@router.post('/signaling/ice-candidate')
async def send_ice(body: IceCandidateRequest, current_user: UserOut = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await signaling_service.save_signaling_message(db, int(current_user.id), body.target_user_id, 'ice-candidate', body.candidate)
    return {"success": True, "message": "ICE Candidate发送成功"}

@router.get('/signaling/pending')
async def get_pending(current_user: UserOut = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return {"success": True, "data": await signaling_service.get_pending_signaling(db, int(current_user.id))}
