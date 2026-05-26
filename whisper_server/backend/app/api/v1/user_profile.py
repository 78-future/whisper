from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from ..deps import get_db
from ...schemas.http.user import (
    ResponseModel,
    UserOut,
    UserProfileCreate,
    UserProfileOut,
    UserProfileUpdate,
    UserProfileWithUserInfo,
)
from ...services.user_profile_service import UserProfileService
from ...core.security import get_current_user

router = APIRouter()

@router.get("/profile", response_model=UserProfileOut)
async def get_user_profile(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取当前用户的个人信息"""
    try:
        user_id = int(current_user.id)
        profile = await UserProfileService.get_user_profile(db, user_id)
        
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户个人信息不存在"
            )
        
        return profile
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取个人信息失败: {str(e)}"
        )

@router.get("/profile/{user_id}", response_model=UserProfileWithUserInfo)
async def get_user_profile_by_id(
    user_id: int,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取指定用户的个人信息"""
    try:
        profile = await UserProfileService.get_user_profile(db, user_id)
        
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户个人信息不存在"
            )
        
        return profile
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取个人信息失败: {str(e)}"
        )

@router.post("/profile", response_model=ResponseModel)
async def create_user_profile(
    profile_data: UserProfileCreate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """创建用户个人信息"""
    try:
        user_id = int(current_user.id)
        profile = await UserProfileService.create_user_profile(db, user_id, profile_data)
        
        return ResponseModel(
            success=True,
            message="个人信息创建成功",
            data={"profile_id": profile.id}
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建个人信息失败: {str(e)}"
        )

@router.put("/profile", response_model=ResponseModel)
async def update_user_profile(
    profile_data: UserProfileUpdate,
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新用户个人信息"""
    try:
        user_id = int(current_user.id)
        profile = await UserProfileService.update_user_profile(db, user_id, profile_data)
        
        return ResponseModel(
            success=True,
            message="个人信息更新成功",
            data={"profile_id": profile.id}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"更新个人信息失败: {str(e)}"
        )

@router.delete("/profile", response_model=ResponseModel)
async def delete_user_profile(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """删除用户个人信息"""
    try:
        user_id = int(current_user.id)
        success = await UserProfileService.delete_user_profile(db, user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户个人信息不存在"
            )
        
        return ResponseModel(
            success=True,
            message="个人信息删除成功"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除个人信息失败: {str(e)}"
        )
