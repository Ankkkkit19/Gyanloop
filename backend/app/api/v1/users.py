from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import hash_password, verify_password
from app.core.storage import ALLOWED_IMAGE_TYPES, storage_service, validate_and_read_upload
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, ProfileUpdateRequest, UserPublic

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserPublic)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserPublic)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() or None
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.post("/me/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return {"message": "Password changed successfully."}


@router.post("/me/avatar", response_model=UserPublic)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    data, content_type, safe_name = await validate_and_read_upload(
        file, allowed_types=ALLOWED_IMAGE_TYPES, max_mb=3
    )
    key = await storage_service.save_file("avatars", data, safe_name, content_type)
    current_user.avatar_key = key
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.get("/me/avatar")
async def get_my_avatar(current_user: User = Depends(get_current_user)):
    if not current_user.avatar_key:
        raise HTTPException(status_code=404, detail="No avatar uploaded.")
    data = await storage_service.read_file(current_user.avatar_key)
    media_type = "image/png" if current_user.avatar_key.endswith(".png") else "image/jpeg"
    return Response(content=data, media_type=media_type)
