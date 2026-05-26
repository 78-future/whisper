from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.db.models import User
from app.repositories.user_repository import user_repository
from app.schemas.http.auth import UserCreate, UserLogin

class UserService:
    async def register_user(self, db: AsyncSession, *, user_in: UserCreate) -> User:
        """
        用户注册业务逻辑。
        """
        existing_user = await user_repository.get_by_username(db, username=user_in.username)
        if existing_user:
            raise HTTPException(status_code=400, detail="用户名已存在")
        
        existing_user = await user_repository.get_by_email(db, email=user_in.email)
        if existing_user:
            raise HTTPException(status_code=400, detail="邮箱已被注册")

        return await user_repository.create(db, obj_in=user_in)

    async def authenticate_user(self, db: AsyncSession, *, user_in: UserLogin) -> User:
        """
        用户认证业务逻辑。
        """
        user = await user_repository.get_by_username(db, username=user_in.username)
        if not user:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        if not verify_password(user_in.password, user.password_hash):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        
        return user

    async def get_user(self, db: AsyncSession, *, user_id: int) -> User | None:
        return await user_repository.get(db, user_id)

    async def search_users(self, db: AsyncSession, query: str, page: int = 1, limit: int = 20):
        """
        搜索用户业务逻辑。
        """
        query = query.strip()
        if not query:
            return {
                "items": [],
                "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}
            }

        result = await db.execute(
            select(User).where(
                or_(User.username == query, User.email == query)
            )
        )
        user = result.scalars().first()

        if user:
            return {
                "items": [{
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "avatar": getattr(user, "avatar", None)
                }],
                "pagination": {"page": 1, "limit": 1, "total": 1, "totalPages": 1}
            }

        return {
            "items": [],
            "pagination": {"page": page, "limit": limit, "total": 0, "totalPages": 0}
        }

user_service = UserService()
