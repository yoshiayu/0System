from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import User
from app.services import AuthService, get_auth_service


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    user_id = getattr(request.state, "auth_user_id", None)
    auth_error = getattr(request.state, "auth_error", None)

    if user_id is None:
        detail = "認証が必要です。"
        if auth_error:
            detail = f"認証に失敗しました: {auth_error}"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await auth_service.get_user_by_id(db, int(user_id))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ユーザーが存在しないか無効です。",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
