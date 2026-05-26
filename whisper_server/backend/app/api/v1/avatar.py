import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..deps import get_db
from ...core.config import UPLOADS_DIR
from ...core.security import get_current_user
from ...db.models import User as UserModel
from ...schemas.http.user import ResponseModel, UserOut

router = APIRouter()

# 使用绝对路径存储头像
UPLOAD_DIR = os.path.join(UPLOADS_DIR, "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post('/avatar/upload', response_model=ResponseModel)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """上传用户头像"""
    try:
        # 验证文件格式
        ext = os.path.splitext(file.filename)[-1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            raise HTTPException(status_code=400, detail="仅支持jpg/jpeg/png/gif/webp格式")
        
        # 验证文件大小 (5MB)
        file_content = await file.read()
        if len(file_content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="文件大小不能超过5MB")
        
        # 生成唯一文件名
        unique_filename = f"user_{current_user.id}_{uuid.uuid4().hex[:8]}{ext}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        # 更新数据库 - 存储相对路径用于URL访问
        result = await db.execute(select(UserModel).where(UserModel.id == int(current_user.id)))
        user = result.scalars().first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        if user.avatar:
            if user.avatar.startswith('/api/v1/avatar/'):
                old_filename = user.avatar.replace('/api/v1/avatar/', '')
                old_file_path = os.path.join(UPLOAD_DIR, old_filename)
            else:
                old_file_path = user.avatar

            if os.path.exists(old_file_path):
                try:
                    os.remove(old_file_path)
                except OSError:
                    pass

        user.avatar = f"/api/v1/avatar/{unique_filename}"
        await db.commit()
        
        return ResponseModel(
            success=True,
            message="头像上传成功",
            data={
                "avatarUrl": f"/api/v1/avatar/{unique_filename}",
                "filename": unique_filename
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")

@router.get('/avatar/{filename}')
def get_avatar(filename: str):
    """获取头像文件"""
    try:
        # 验证文件名安全性
        if '..' in filename or '/' in filename or '\\' in filename:
            raise HTTPException(status_code=400, detail="无效的文件名")
        
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="头像文件不存在")
        
        return FileResponse(
            path=file_path,
            media_type="image/*",
            headers={"Cache-Control": "public, max-age=3600"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取头像失败: {str(e)}")

@router.delete('/avatar', response_model=ResponseModel)
async def delete_avatar(
    current_user: UserOut = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除用户头像"""
    try:
        result = await db.execute(select(UserModel).where(UserModel.id == int(current_user.id)))
        user = result.scalars().first()
        if user and user.avatar:
            if user.avatar.startswith('/api/v1/avatar/'):
                filename = user.avatar.replace('/api/v1/avatar/', '')
                file_path = os.path.join(UPLOAD_DIR, filename)
            else:
                file_path = user.avatar

            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    pass

            user.avatar = None
            await db.commit()
        
        return ResponseModel(
            success=True,
            message="头像删除成功"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除头像失败: {str(e)}")
