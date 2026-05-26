from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.security import get_current_user
from ...schemas.http.e2ee import E2EEKeyBundleStatus, E2EEKeyBundleUpload, E2EEKeyBundleUploadResult, E2EEPreKeyBundleOut
from ...schemas.http.user import ResponseModel, UserOut
from ...services import e2ee_crud
from ..deps import get_db

router = APIRouter(prefix="/e2ee")


@router.post("/key-bundle", response_model=ResponseModel)
async def upload_key_bundle(
    bundle: E2EEKeyBundleUpload,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await e2ee_crud.upload_key_bundle(
        db,
        user_id=int(current_user.id),
        identity_public_key=bundle.identity_public_key,
        identity_key_fingerprint=bundle.identity_key_fingerprint,
        signed_pre_key_id=bundle.signed_pre_key.key_id,
        signed_pre_key_public=bundle.signed_pre_key.public_key,
        signed_pre_key_signature=bundle.signed_pre_key.signature,
        one_time_pre_keys=[
            key.model_dump(by_alias=False)
            for key in bundle.one_time_pre_keys
        ],
    )

    return {
        "success": True,
        "message": "E2EE key bundle uploaded",
        "data": E2EEKeyBundleUploadResult.model_validate(result).model_dump(by_alias=True),
    }


@router.get("/key-bundle/me", response_model=ResponseModel)
async def get_my_key_bundle_status(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await e2ee_crud.get_key_bundle_status(
        db,
        user_id=int(current_user.id),
    )
    return {
        "success": True,
        "data": E2EEKeyBundleStatus.model_validate(result).model_dump(by_alias=True),
    }


@router.get("/key-bundle/{user_id:int}", response_model=ResponseModel)
async def get_prekey_bundle(
    user_id: int,
    consume_one_time_key: bool = Query(True, alias="consumeOneTimeKey"),
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await e2ee_crud.get_prekey_bundle(
        db,
        owner_user_id=user_id,
        requester_user_id=int(current_user.id),
        consume_one_time_key=consume_one_time_key,
    )

    if result is None:
        raise HTTPException(status_code=404, detail="E2EE key bundle not found")

    return {
        "success": True,
        "data": E2EEPreKeyBundleOut.model_validate(result).model_dump(by_alias=True),
    }
