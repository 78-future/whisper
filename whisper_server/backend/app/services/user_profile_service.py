from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import User, UserProfile
from ..schemas.http.user import UserProfileCreate, UserProfileUpdate

class UserProfileService:
    """用户个人信息服务类"""
    
    @staticmethod
    async def get_user_profile(db: AsyncSession, user_id: int) -> Optional[dict]:
        """获取用户个人信息（包含用户基本信息）"""
        result = await db.execute(
            select(UserProfile, User)
            .join(User, UserProfile.user_id == User.id)
            .where(UserProfile.user_id == user_id)
        )
        profile_row = result.first()
        
        if not profile_row:
            user_result = await db.execute(select(User).where(User.id == user_id))
            user = user_result.scalars().first()
            if user:
                return {
                    'id': 0,
                    'user_id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'avatar': user.avatar,
                    'birthday': None,
                    'age': None,
                    'gender': None,
                    'hobbies': None,
                    'signature': None,
                    'display_name': None,
                    'created_at': user.created_at,
                    'updated_at': user.created_at
                }
            return None
        
        profile, user = profile_row
        return {
            'id': profile.id,
            'user_id': profile.user_id,
            'username': user.username,
            'email': user.email,
            'avatar': user.avatar,
            'birthday': profile.birthday,
            'age': profile.age,
            'gender': profile.gender,
            'hobbies': profile.hobbies,
            'signature': profile.signature,
            'display_name': profile.display_name,
            'created_at': profile.created_at,
            'updated_at': profile.updated_at
        }
    
    @staticmethod
    async def create_user_profile(db: AsyncSession, user_id: int, profile_data: UserProfileCreate) -> UserProfile:
        """创建用户个人信息"""
        result = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id))
        existing_profile = result.scalars().first()
        if existing_profile:
            raise ValueError("用户个人信息已存在")
        
        db_profile = UserProfile(
            user_id=user_id,
            birthday=profile_data.birthday,
            age=profile_data.age,
            gender=profile_data.gender,
            hobbies=profile_data.hobbies,
            signature=profile_data.signature,
            display_name=profile_data.display_name
        )
        
        db.add(db_profile)
        await db.commit()
        await db.refresh(db_profile)
        return db_profile
    
    @staticmethod
    async def update_user_profile(db: AsyncSession, user_id: int, profile_data: UserProfileUpdate) -> Optional[UserProfile]:
        """更新用户个人信息"""
        result = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id))
        db_profile = result.scalars().first()
        if not db_profile:
            return await UserProfileService.create_user_profile(
                db,
                user_id,
                UserProfileCreate(**profile_data.model_dump())
            )
        
        update_data = profile_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(db_profile, field):
                setattr(db_profile, field, value)
        
        db_profile.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(db_profile)
        return db_profile
    
    @staticmethod
    async def delete_user_profile(db: AsyncSession, user_id: int) -> bool:
        """删除用户个人信息"""
        result = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id))
        db_profile = result.scalars().first()
        if db_profile:
            await db.delete(db_profile)
            await db.commit()
            return True
        return False
