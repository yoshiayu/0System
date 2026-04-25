from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import ErrorResponse, LoginRequest, LoginResponse, UserResponse
from app.services import AuthService, AuthServiceError, get_auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="ログインしてJWTトークンを取得する",
    responses={
        401: {"model": ErrorResponse, "description": "認証失敗"},
        500: {"model": ErrorResponse, "description": "サーバーエラー"},
    },
)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
):
    try:
        user = await auth_service.authenticate_user(
            db,
            username=request.username,
            password=request.password,
        )
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="ユーザー名またはパスワードが正しくありません。",
                headers={"WWW-Authenticate": "Bearer"},
            )

        access_token, expires_in = auth_service.create_access_token(user)
        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user=UserResponse(id=user.id, username=user.username),
        )
    except HTTPException:
        raise
    except AuthServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"認証処理に失敗しました: {exc}",
        ) from exc


@router.get(
    "/me",
    response_model=UserResponse,
    summary="ログインユーザー情報を取得する",
    responses={401: {"model": ErrorResponse, "description": "認証失敗"}},
)
async def me(current_user: User = Depends(get_current_user)):
    return UserResponse(id=current_user.id, username=current_user.username)
