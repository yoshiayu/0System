from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Proposal
from app.schemas import ProposalGenerateRequest, ProposalGenerateResponse
from app.services.dify_service import DifyService, DifyServiceError, get_dify_service

logger = logging.getLogger(__name__)


class ProposalServiceError(Exception):
    def __init__(self, message: str, error_code: str = "PROPOSAL_GENERATION_FAILED") -> None:
        super().__init__(message)
        self.error_code = error_code


class ProposalService:
    def __init__(self, dify_service: DifyService) -> None:
        self._dify_service = dify_service

    async def generate_and_save_proposal(
        self,
        request: ProposalGenerateRequest,
        db: AsyncSession,
        user_id: int,
    ) -> ProposalGenerateResponse:
        input_hash = self._build_input_hash(request)

        cached = await self._find_cached_proposal(
            db=db,
            user_id=user_id,
            input_hash=input_hash,
        )
        if cached is not None:
            logger.info(
                "proposal.cache_hit user_id=%s input_hash=%s proposal_id=%s",
                user_id,
                input_hash,
                cached.id,
            )
            return ProposalGenerateResponse.model_validate(cached, from_attributes=True)

        logger.info("proposal.cache_miss user_id=%s input_hash=%s", user_id, input_hash)
        generated = await self.generate_proposal(request)
        return await self._save_generated_proposal(
            db=db,
            request=request,
            generated=generated,
            user_id=user_id,
            input_hash=input_hash,
        )

    async def list_proposals(self, db: AsyncSession, *, user_id: int, limit: int = 100) -> list[Proposal]:
        try:
            stmt = (
                select(Proposal)
                .where(Proposal.user_id == user_id)
                .order_by(Proposal.created_at.desc(), Proposal.id.desc())
                .limit(limit)
            )
            result = await db.execute(stmt)
            return list(result.scalars().all())
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch proposal history.")
            raise ProposalServiceError(
                "提案履歴の取得に失敗しました。",
                error_code="DB_READ_FAILED",
            ) from exc

    async def get_proposal_by_id(self, db: AsyncSession, proposal_id: int, *, user_id: int) -> Proposal | None:
        try:
            stmt = (
                select(Proposal)
                .where(
                    Proposal.id == proposal_id,
                    Proposal.user_id == user_id,
                )
                .limit(1)
            )
            result = await db.execute(stmt)
            return result.scalars().first()
        except SQLAlchemyError as exc:
            logger.exception("Failed to fetch proposal detail. proposal_id=%s", proposal_id)
            raise ProposalServiceError(
                "提案詳細の取得に失敗しました。",
                error_code="DB_READ_FAILED",
            ) from exc

    async def generate_proposal(self, request: ProposalGenerateRequest) -> ProposalGenerateResponse:
        try:
            inputs = request.model_dump()
            if self._dify_service.app_type == "chat":
                inputs["query"] = self._build_chat_query(request)

            dify_response = await self._dify_service.execute(
                inputs=inputs,
                user=self._build_user_id(request),
            )

            return self._to_proposal_response(dify_response)
        except DifyServiceError as exc:
            logger.exception("Dify call failed: error_code=%s", exc.error_code)
            raise ProposalServiceError(f"Dify連携に失敗しました: {exc}", error_code=exc.error_code) from exc
        except ValidationError as exc:
            logger.exception("Dify response validation failed.")
            raise ProposalServiceError(
                "Difyレスポンスの整形に失敗しました。",
                error_code="INVALID_DIFY_RESPONSE",
            ) from exc
        except ProposalServiceError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error in proposal generation.")
            raise ProposalServiceError("提案生成に失敗しました。") from exc

    async def _save_generated_proposal(
        self,
        *,
        db: AsyncSession,
        request: ProposalGenerateRequest,
        generated: ProposalGenerateResponse,
        user_id: int,
        input_hash: str,
    ) -> ProposalGenerateResponse:
        payload = generated.model_dump(exclude={"id"})
        proposal = Proposal(
            user_id=user_id,
            input_hash=input_hash,
            project_name=request.project_name,
            company_name=request.company_name,
            product_name=request.product_name,
            product_description=request.product_description,
            target_customer=request.target_customer,
            competitors=request.competitors,
            goal=request.goal,
            notes=request.notes,
            product_summary=payload["product_summary"],
            market_hypothesis=payload["market_hypothesis"],
            customer_problem_hypothesis=payload["customer_problem_hypothesis"],
            persona=payload["persona"],
            customer_journey=payload["customer_journey"],
            recommended_actions=payload["recommended_actions"],
            proposal_draft=payload["proposal_draft"],
        )
        try:
            db.add(proposal)
            await db.commit()
            await db.refresh(proposal)
        except SQLAlchemyError as exc:
            await db.rollback()
            logger.exception("Failed to persist proposal.")
            raise ProposalServiceError(
                "提案結果の保存に失敗しました。",
                error_code="DB_SAVE_FAILED",
            ) from exc

        return generated.model_copy(update={"id": proposal.id})

    async def _find_cached_proposal(
        self,
        *,
        db: AsyncSession,
        user_id: int,
        input_hash: str,
    ) -> Proposal | None:
        try:
            stmt = (
                select(Proposal)
                .where(
                    Proposal.input_hash == input_hash,
                    Proposal.user_id == user_id,
                )
                .order_by(Proposal.updated_at.desc(), Proposal.id.desc())
                .limit(1)
            )
            result = await db.execute(stmt)
            return result.scalars().first()
        except SQLAlchemyError as exc:
            logger.exception("Failed to check proposal cache.")
            raise ProposalServiceError(
                "提案キャッシュの確認に失敗しました。",
                error_code="DB_READ_FAILED",
            ) from exc

    def _build_input_hash(self, request: ProposalGenerateRequest) -> str:
        canonical_payload = {
            "project_name": request.project_name.strip(),
            "company_name": request.company_name.strip(),
            "product_name": request.product_name.strip(),
            "product_description": request.product_description.strip(),
            "target_customer": request.target_customer.strip(),
            "competitors": [item.strip() for item in request.competitors],
            "goal": request.goal.strip(),
            "notes": request.notes.strip(),
        }
        canonical_json = json.dumps(
            canonical_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    def _to_proposal_response(self, dify_response: dict[str, Any]) -> ProposalGenerateResponse:
        outputs = self._extract_outputs(dify_response)

        return ProposalGenerateResponse(
            product_summary=self._get_required_text(outputs, "product_summary"),
            market_hypothesis=self._get_required_text(outputs, "market_hypothesis"),
            customer_problem_hypothesis=self._get_required_text(
                outputs,
                "customer_problem_hypothesis",
            ),
            persona=self._get_required_text(outputs, "persona"),
            customer_journey=self._normalize_customer_journey(outputs.get("customer_journey")),
            recommended_actions=self._normalize_recommended_actions(
                outputs.get("recommended_actions")
            ),
            proposal_draft=self._get_required_text(outputs, "proposal_draft"),
        )

    def _extract_outputs(self, dify_response: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(dify_response, dict):
            raise ProposalServiceError(
                "Difyレスポンスの形式が不正です。",
                error_code="INVALID_DIFY_RESPONSE",
            )

        data = dify_response.get("data")
        if isinstance(data, dict):
            status = data.get("status")
            if isinstance(status, str) and status and status != "succeeded":
                error_message = self._coerce_to_text(data.get("error"), "Dify workflow execution failed.")
                raise ProposalServiceError(
                    f"Difyワークフロー実行に失敗しました: {error_message}",
                    error_code="DIFY_WORKFLOW_FAILED",
                )

            outputs = data.get("outputs")
            if isinstance(outputs, dict):
                return outputs

        raw_outputs = dify_response.get("outputs")
        if isinstance(raw_outputs, dict):
            return raw_outputs

        answer = dify_response.get("answer")
        if isinstance(answer, str):
            parsed = self._try_parse_json(answer)
            if isinstance(parsed, dict):
                return parsed

        raise ProposalServiceError(
            "Difyレスポンスからoutputsを取得できませんでした。",
            error_code="INVALID_DIFY_RESPONSE",
        )

    def _get_required_text(self, outputs: dict[str, Any], key: str) -> str:
        if key not in outputs:
            raise ProposalServiceError(
                f"Difyレスポンスに必須キーがありません: {key}",
                error_code="INVALID_DIFY_RESPONSE",
            )
        return self._coerce_to_text(outputs[key], f"{key} is empty.")

    def _normalize_customer_journey(self, raw_value: Any) -> list[dict[str, str]]:
        value = self._normalize_json_like_value(raw_value)
        if not isinstance(value, list) or not value:
            raise ProposalServiceError(
                "customer_journey must be a non-empty list.",
                error_code="INVALID_DIFY_RESPONSE",
            )

        normalized: list[dict[str, str]] = []
        for item in value:
            if not isinstance(item, dict):
                raise ProposalServiceError(
                    "Each customer_journey item must be an object.",
                    error_code="INVALID_DIFY_RESPONSE",
                )
            normalized.append(
                {
                    "stage": self._pick_text(item, ["stage", "phase", "step"], "不明"),
                    "customer_action": self._pick_text(
                        item, ["customer_action", "action"], "顧客行動が未定義"
                    ),
                    "touchpoint": self._pick_text(
                        item, ["touchpoint", "channel"], "接点が未定義"
                    ),
                    "pain_point": self._pick_text(
                        item, ["pain_point", "issue", "problem"], "課題が未定義"
                    ),
                    "opportunity": self._pick_text(
                        item, ["opportunity", "insight"], "機会が未定義"
                    ),
                }
            )

        return normalized

    def _normalize_recommended_actions(self, raw_value: Any) -> list[dict[str, str]]:
        value = self._normalize_json_like_value(raw_value)
        if not isinstance(value, list) or not value:
            raise ProposalServiceError(
                "recommended_actions must be a non-empty list.",
                error_code="INVALID_DIFY_RESPONSE",
            )

        normalized: list[dict[str, str]] = []
        for item in value:
            if not isinstance(item, dict):
                raise ProposalServiceError(
                    "Each recommended_actions item must be an object.",
                    error_code="INVALID_DIFY_RESPONSE",
                )
            normalized.append(
                {
                    "title": self._pick_text(item, ["title", "name", "action"], "施策タイトル未定義"),
                    "reason": self._pick_text(
                        item, ["reason", "rationale", "description"], "施策理由が未定義"
                    ),
                    "priority": self._pick_text(item, ["priority"], "Medium"),
                }
            )

        return normalized

    def _normalize_json_like_value(self, value: Any) -> Any:
        if isinstance(value, str):
            parsed = self._try_parse_json(value)
            return parsed if parsed is not None else value
        return value

    def _pick_text(self, source: dict[str, Any], keys: list[str], fallback: str) -> str:
        for key in keys:
            if key in source:
                text = self._coerce_to_text(source[key], fallback)
                if text:
                    return text
        return fallback

    def _coerce_to_text(self, value: Any, fallback: str) -> str:
        if isinstance(value, str):
            text = value.strip()
            return text if text else fallback
        if value is None:
            return fallback
        if isinstance(value, (dict, list)):
            text = json.dumps(value, ensure_ascii=False)
            return text if text.strip() else fallback
        return str(value).strip() or fallback

    def _try_parse_json(self, value: str) -> Any | None:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None

    def _build_chat_query(self, request: ProposalGenerateRequest) -> str:
        return (
            "以下の案件情報をもとに、"
            "product_summary / market_hypothesis / customer_problem_hypothesis / "
            "persona / customer_journey / recommended_actions / proposal_draft を含むJSONを返してください。\n"
            f"project_name: {request.project_name}\n"
            f"company_name: {request.company_name}\n"
            f"product_name: {request.product_name}\n"
            f"product_description: {request.product_description}\n"
            f"target_customer: {request.target_customer}\n"
            f"competitors: {', '.join(request.competitors)}\n"
            f"goal: {request.goal}\n"
            f"notes: {request.notes}"
        )

    def _build_user_id(self, request: ProposalGenerateRequest) -> str:
        raw = f"{request.company_name}-{request.project_name}".lower()
        safe = "".join(ch if ch.isalnum() else "-" for ch in raw)
        collapsed = "-".join(part for part in safe.split("-") if part)
        return collapsed[:64] or "proposal-user"


def get_proposal_service() -> ProposalService:
    return ProposalService(dify_service=get_dify_service())
