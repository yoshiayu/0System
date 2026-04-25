from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas import (
    ErrorResponse,
    ProposalDetailResponse,
    ProposalGenerateRequest,
    ProposalGenerateResponse,
    ProposalHistoryItemResponse,
)
from app.services import ProposalService, ProposalServiceError, get_proposal_service

router = APIRouter(prefix="/api/proposals", tags=["proposals"])


@router.post(
    "/generate",
    response_model=ProposalGenerateResponse,
    summary="提案内容を生成する（Dify連携）",
    responses={
        400: {"model": ErrorResponse, "description": "入力または生成処理エラー"},
        502: {"model": ErrorResponse, "description": "Dify連携エラー"},
        500: {"model": ErrorResponse, "description": "サーバーエラー"},
    },
)
async def generate_proposal(
    request: ProposalGenerateRequest,
    service: ProposalService = Depends(get_proposal_service),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return await service.generate_and_save_proposal(request, db, user_id=current_user.id)
    except ProposalServiceError as exc:
        status_code = 400
        if exc.error_code in {
            "DIFY_TIMEOUT",
            "DIFY_HTTP_ERROR",
            "DIFY_NETWORK_ERROR",
            "DIFY_INVALID_RESPONSE",
            "DIFY_WORKFLOW_FAILED",
            "INVALID_DIFY_RESPONSE",
        }:
            status_code = 502
        if exc.error_code in {"DIFY_CONFIG_ERROR", "DB_SAVE_FAILED"}:
            status_code = 500

        error = ErrorResponse(detail=str(exc), error_code=exc.error_code)
        return JSONResponse(status_code=status_code, content=error.model_dump())
    except Exception:
        error = ErrorResponse(detail="予期しないエラーが発生しました。", error_code="INTERNAL_SERVER_ERROR")
        return JSONResponse(status_code=500, content=error.model_dump())


@router.get(
    "",
    response_model=list[ProposalHistoryItemResponse],
    summary="提案履歴一覧を取得する",
    responses={
        500: {"model": ErrorResponse, "description": "サーバーエラー"},
    },
)
async def list_proposals(
    service: ProposalService = Depends(get_proposal_service),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        records = await service.list_proposals(db=db, user_id=current_user.id)
        return [ProposalHistoryItemResponse.model_validate(item, from_attributes=True) for item in records]
    except ProposalServiceError as exc:
        error = ErrorResponse(detail=str(exc), error_code=exc.error_code)
        return JSONResponse(status_code=500, content=error.model_dump())
    except Exception:
        error = ErrorResponse(detail="予期しないエラーが発生しました。", error_code="INTERNAL_SERVER_ERROR")
        return JSONResponse(status_code=500, content=error.model_dump())


@router.get(
    "/{proposal_id}",
    response_model=ProposalDetailResponse,
    summary="提案詳細を取得する",
    responses={
        404: {"model": ErrorResponse, "description": "データが存在しない"},
        500: {"model": ErrorResponse, "description": "サーバーエラー"},
    },
)
async def get_proposal_detail(
    proposal_id: int,
    service: ProposalService = Depends(get_proposal_service),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        record = await service.get_proposal_by_id(
            db=db,
            proposal_id=proposal_id,
            user_id=current_user.id,
        )
        if record is None:
            error = ErrorResponse(detail="対象の提案が見つかりません。", error_code="NOT_FOUND")
            return JSONResponse(status_code=404, content=error.model_dump())

        return ProposalDetailResponse.model_validate(record, from_attributes=True)
    except ProposalServiceError as exc:
        error = ErrorResponse(detail=str(exc), error_code=exc.error_code)
        return JSONResponse(status_code=500, content=error.model_dump())
    except Exception:
        error = ErrorResponse(detail="予期しないエラーが発生しました。", error_code="INTERNAL_SERVER_ERROR")
        return JSONResponse(status_code=500, content=error.model_dump())
