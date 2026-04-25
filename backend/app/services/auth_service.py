from __future__ import annotations

from datetime import timedelta
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SecurityError, create_jwt_token, decode_jwt_token, hash_password, verify_password
from app.core.settings import settings
from app.models import User


class AuthServiceError(Exception):
    def __init__(self, message: str, error_code: str = "AUTH_FAILED") -> None:
        super().__init__(message)
        self.error_code = error_code


class AuthService:
    def __init__(
        self,
        *,
        jwt_secret_key: str,
        jwt_algorithm: str,
        jwt_access_token_expire_minutes: int,
        bootstrap_username: str,
        bootstrap_password: str,
    ) -> None:
        self.jwt_secret_key = jwt_secret_key
        self.jwt_algorithm = jwt_algorithm
        self.jwt_access_token_expire_minutes = jwt_access_token_expire_minutes
        self.bootstrap_username = bootstrap_username.strip()
        self.bootstrap_password = bootstrap_password

    async def authenticate_user(
        self,
        db: AsyncSession,
        *,
        username: str,
        password: str,
    ) -> User | None:
        user = await self.get_user_by_username(db, username=username)
        if user is None or not user.is_active:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def get_user_by_id(self, db: AsyncSession, user_id: int) -> User | None:
        try:
            return await db.get(User, user_id)
        except SQLAlchemyError as exc:
            raise AuthServiceError("ユーザー取得に失敗しました。", error_code="AUTH_DB_READ_FAILED") from exc

    async def get_user_by_username(self, db: AsyncSession, *, username: str) -> User | None:
        try:
            stmt = select(User).where(User.username == username).limit(1)
            result = await db.execute(stmt)
            return result.scalars().first()
        except SQLAlchemyError as exc:
            raise AuthServiceError("ユーザー取得に失敗しました。", error_code="AUTH_DB_READ_FAILED") from exc

    def create_access_token(self, user: User) -> tuple[str, int]:
        expires_minutes = self.jwt_access_token_expire_minutes
        token = create_jwt_token(
            secret_key=self.jwt_secret_key,
            algorithm=self.jwt_algorithm,
            subject=user.username,
            user_id=user.id,
            expires_delta=timedelta(minutes=expires_minutes),
        )
        return token, expires_minutes * 60

    def decode_access_token(self, token: str) -> dict:
        try:
            return decode_jwt_token(
                token=token,
                secret_key=self.jwt_secret_key,
                algorithm=self.jwt_algorithm,
            )
        except SecurityError as exc:
            raise AuthServiceError(str(exc), error_code=exc.error_code) from exc

    async def ensure_bootstrap_user(self, db: AsyncSession) -> None:
        if not self.bootstrap_username or not self.bootstrap_password:
            return

        existing = await self.get_user_by_username(db, username=self.bootstrap_username)
        if existing is not None:
            return

        new_user = User(
            username=self.bootstrap_username,
            password_hash=hash_password(self.bootstrap_password),
            is_active=True,
        )
        try:
            db.add(new_user)
            await db.commit()
        except SQLAlchemyError as exc:
            await db.rollback()
            raise AuthServiceError(
                "初期ユーザー作成に失敗しました。",
                error_code="AUTH_DB_WRITE_FAILED",
            ) from exc


@lru_cache
def get_auth_service() -> AuthService:
    return AuthService(
        jwt_secret_key=settings.jwt_secret_key,
        jwt_algorithm=settings.jwt_algorithm,
        jwt_access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        bootstrap_username=settings.auth_bootstrap_username,
        bootstrap_password=settings.auth_bootstrap_password,
    )
