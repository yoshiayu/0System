from __future__ import annotations

import asyncio
import json
import logging
import time
from functools import lru_cache
from typing import Any

import httpx

from app.core.settings import settings

logger = logging.getLogger(__name__)


class DifyServiceError(Exception):
    def __init__(self, message: str, error_code: str = "DIFY_REQUEST_FAILED") -> None:
        super().__init__(message)
        self.error_code = error_code


class DifyService:
    RETRY_MAX_ATTEMPTS = 3
    RETRYABLE_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}
    BACKOFF_BASE_SECONDS = 1.0
    BACKOFF_MAX_SECONDS = 8.0

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        workflow_id: str,
        app_type: str,
        timeout_seconds: float,
        response_log_max_length: int,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.workflow_id = workflow_id.strip()
        self.app_type = app_type
        self.timeout = httpx.Timeout(timeout_seconds, connect=min(10.0, timeout_seconds))
        self.response_log_max_length = max(200, response_log_max_length)

    async def execute(self, *, inputs: dict[str, Any], user: str) -> dict[str, Any]:
        if self.app_type == "workflow":
            return await self.run_workflow(inputs=inputs, user=user)
        if self.app_type == "chat":
            return await self.run_chat(inputs=inputs, user=user)
        raise DifyServiceError(
            "DIFY_APP_TYPE must be either 'workflow' or 'chat'.",
            error_code="DIFY_CONFIG_ERROR",
        )

    async def run_workflow(
        self,
        *,
        inputs: dict[str, Any],
        user: str,
        response_mode: str = "blocking",
    ) -> dict[str, Any]:
        payload = {
            "inputs": inputs,
            "response_mode": response_mode,
            "user": user,
        }
        return await self._post_json(
            "/workflows/run",
            payload,
            operation="workflow_run",
            input_keys=sorted(inputs.keys()),
        )

    async def run_chat(
        self,
        *,
        inputs: dict[str, Any],
        user: str,
        response_mode: str = "blocking",
    ) -> dict[str, Any]:
        query = inputs.get("query")
        if not isinstance(query, str) or not query.strip():
            raise DifyServiceError(
                "DIFY_APP_TYPE=chat requires 'query' in inputs.",
                error_code="DIFY_INVALID_INPUT",
            )

        chat_inputs = {key: value for key, value in inputs.items() if key != "query"}
        payload = {
            "inputs": chat_inputs,
            "query": query.strip(),
            "response_mode": response_mode,
            "user": user,
        }
        return await self._post_json(
            "/chat-messages",
            payload,
            operation="chat_message",
            input_keys=sorted(chat_inputs.keys()),
        )

    async def _post_json(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        operation: str,
        input_keys: list[str] | None = None,
    ) -> dict[str, Any]:
        self._validate_config()
        url = f"{self.base_url}{path}"
        input_keys_str = ",".join(input_keys or [])
        last_error: DifyServiceError | None = None

        for attempt in range(1, self.RETRY_MAX_ATTEMPTS + 1):
            started_at = time.perf_counter()
            logger.info(
                "dify.request operation=%s attempt=%s/%s app_type=%s workflow_id=%s url=%s input_keys=%s",
                operation,
                attempt,
                self.RETRY_MAX_ATTEMPTS,
                self.app_type,
                self.workflow_id or "not-set",
                url,
                input_keys_str,
            )

            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
                    response.raise_for_status()
            except httpx.TimeoutException as exc:
                elapsed = time.perf_counter() - started_at
                last_error = DifyServiceError("Dify API timeout.", error_code="DIFY_TIMEOUT")
                logger.exception(
                    "dify.timeout operation=%s attempt=%s/%s elapsed=%.3fs",
                    operation,
                    attempt,
                    self.RETRY_MAX_ATTEMPTS,
                    elapsed,
                )
                if self._should_retry(error_code=last_error.error_code, attempt=attempt):
                    await self._sleep_before_retry(operation=operation, attempt=attempt, error_code=last_error.error_code)
                    continue
                return self._fallback_response(operation=operation, error_code=last_error.error_code)

            except httpx.HTTPStatusError as exc:
                elapsed = time.perf_counter() - started_at
                response_text = self._truncate_text(exc.response.text)
                last_error = DifyServiceError(
                    f"Dify API returned HTTP {exc.response.status_code}.",
                    error_code="DIFY_HTTP_ERROR",
                )
                logger.error(
                    "dify.http_error operation=%s attempt=%s/%s status=%s elapsed=%.3fs body=%s",
                    operation,
                    attempt,
                    self.RETRY_MAX_ATTEMPTS,
                    exc.response.status_code,
                    elapsed,
                    response_text,
                )
                if self._is_retryable_status(exc.response.status_code) and self._should_retry(
                    error_code=last_error.error_code,
                    attempt=attempt,
                ):
                    await self._sleep_before_retry(operation=operation, attempt=attempt, error_code=last_error.error_code)
                    continue
                return self._fallback_response(operation=operation, error_code=last_error.error_code)

            except httpx.RequestError as exc:
                elapsed = time.perf_counter() - started_at
                last_error = DifyServiceError(
                    "Failed to reach Dify API.",
                    error_code="DIFY_NETWORK_ERROR",
                )
                logger.exception(
                    "dify.network_error operation=%s attempt=%s/%s elapsed=%.3fs",
                    operation,
                    attempt,
                    self.RETRY_MAX_ATTEMPTS,
                    elapsed,
                )
                if self._should_retry(error_code=last_error.error_code, attempt=attempt):
                    await self._sleep_before_retry(operation=operation, attempt=attempt, error_code=last_error.error_code)
                    continue
                return self._fallback_response(operation=operation, error_code=last_error.error_code)

            elapsed = time.perf_counter() - started_at
            try:
                data = response.json()
            except ValueError:
                last_error = DifyServiceError(
                    "Dify API returned invalid JSON.",
                    error_code="DIFY_INVALID_RESPONSE",
                )
                logger.error(
                    "dify.invalid_json operation=%s attempt=%s/%s elapsed=%.3fs body=%s",
                    operation,
                    attempt,
                    self.RETRY_MAX_ATTEMPTS,
                    elapsed,
                    self._truncate_text(response.text),
                )
                return self._fallback_response(operation=operation, error_code=last_error.error_code)

            response_summary = self._summarize_response(data)
            logger.info(
                "dify.response operation=%s attempt=%s/%s status=%s elapsed=%.3fs summary=%s",
                operation,
                attempt,
                self.RETRY_MAX_ATTEMPTS,
                response.status_code,
                elapsed,
                response_summary,
            )
            return data

        if last_error is None:
            last_error = DifyServiceError(
                "Dify API request failed unexpectedly.",
                error_code="DIFY_REQUEST_FAILED",
            )
        return self._fallback_response(operation=operation, error_code=last_error.error_code)

    def _should_retry(self, *, error_code: str, attempt: int) -> bool:
        if attempt >= self.RETRY_MAX_ATTEMPTS:
            return False
        return error_code in {"DIFY_TIMEOUT", "DIFY_NETWORK_ERROR", "DIFY_HTTP_ERROR"}

    async def _sleep_before_retry(self, *, operation: str, attempt: int, error_code: str) -> None:
        delay = min(
            self.BACKOFF_MAX_SECONDS,
            self.BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)),
        )
        logger.warning(
            "dify.retry operation=%s attempt=%s/%s next_delay=%.2fs error_code=%s",
            operation,
            attempt + 1,
            self.RETRY_MAX_ATTEMPTS,
            delay,
            error_code,
        )
        await asyncio.sleep(delay)

    def _is_retryable_status(self, status_code: int) -> bool:
        return status_code in self.RETRYABLE_STATUS_CODES

    def _fallback_response(self, *, operation: str, error_code: str) -> dict[str, Any]:
        logger.warning(
            "dify.fallback operation=%s error_code=%s reason=all_attempts_failed_or_non_retryable",
            operation,
            error_code,
        )
        return {
            "outputs": {
                "product_summary": (
                    "Dify連携失敗のため暫定出力です。要確認: 商材の提供価値、主要機能、差別化要素を再確認してください。"
                ),
                "market_hypothesis": (
                    "Dify連携失敗のため暫定出力です。要確認: 対象市場規模、競合ポジション、優先セグメントを確認してください。"
                ),
                "customer_problem_hypothesis": (
                    "Dify連携失敗のため暫定出力です。要確認: 顧客の主要課題、発生頻度、業務影響をヒアリングしてください。"
                ),
                "persona": (
                    "要確認: 意思決定者の役職、評価指標、導入判断基準。Dify連携失敗のため暫定ペルソナです。"
                ),
                "customer_journey": [
                    {
                        "stage": "認知",
                        "customer_action": "課題に関する情報収集を開始する",
                        "touchpoint": "検索・SNS・紹介",
                        "pain_point": "情報が断片的で比較しづらい",
                        "opportunity": "比較表と導入事例の提示",
                    },
                    {
                        "stage": "検討",
                        "customer_action": "候補を2〜3社に絞り評価する",
                        "touchpoint": "製品サイト・デモ",
                        "pain_point": "自社適合性を判断しづらい",
                        "opportunity": "業種別ユースケースの提示",
                    },
                    {
                        "stage": "導入判断",
                        "customer_action": "社内稟議と予算承認を進める",
                        "touchpoint": "提案書・見積",
                        "pain_point": "費用対効果の根拠不足",
                        "opportunity": "ROI試算テンプレートの提供",
                    },
                ],
                "recommended_actions": [
                    {
                        "title": "既存顧客インタビュー5件",
                        "reason": "実課題と導入障壁を短期間で把握し、提案精度を上げるため。",
                        "priority": "高",
                    },
                    {
                        "title": "競合比較表の作成",
                        "reason": "差別化ポイントを可視化し、営業説明を標準化するため。",
                        "priority": "高",
                    },
                    {
                        "title": "業種別ユースケース資料の整備",
                        "reason": "検討段階での自社適合性判断を支援するため。",
                        "priority": "中",
                    },
                    {
                        "title": "ROI試算テンプレート準備",
                        "reason": "導入判断の根拠を定量化し、稟議通過率を改善するため。",
                        "priority": "中",
                    },
                    {
                        "title": "90日実行計画の初版作成",
                        "reason": "提案後のアクションを具体化し、実行確度を高めるため。",
                        "priority": "高",
                    },
                ],
                "proposal_draft": (
                    "Dify連携失敗のため暫定提案書です。要確認項目を優先して事実確認し、"
                    "確認後に正式版へ更新してください。"
                ),
            },
            "meta": {
                "fallback_used": True,
                "fallback_reason_code": error_code,
                "operation": operation,
            },
        }

    def _summarize_response(self, response_json: dict[str, Any]) -> str:
        summary: dict[str, Any] = {}

        for key in ("event", "task_id", "workflow_run_id", "message_id", "conversation_id"):
            value = response_json.get(key)
            if value is not None:
                summary[key] = value

        data_block = response_json.get("data")
        if isinstance(data_block, dict):
            status = data_block.get("status")
            if status is not None:
                summary["status"] = status
            outputs = data_block.get("outputs")
            if isinstance(outputs, dict):
                summary["output_keys"] = sorted(outputs.keys())
                summary["output_count"] = len(outputs)

        outputs = response_json.get("outputs")
        if isinstance(outputs, dict):
            summary["output_keys"] = sorted(outputs.keys())
            summary["output_count"] = len(outputs)

        answer = response_json.get("answer")
        if isinstance(answer, str):
            summary["answer_length"] = len(answer)

        if not summary:
            summary["keys"] = sorted(response_json.keys())

        return self._truncate_text(json.dumps(summary, ensure_ascii=False))

    def _truncate_text(self, value: str) -> str:
        text = value.strip()
        if len(text) <= self.response_log_max_length:
            return text
        return f"{text[:self.response_log_max_length]}...(truncated)"

    def _validate_config(self) -> None:
        if not self.base_url:
            raise DifyServiceError("DIFY_BASE_URL is not configured.", error_code="DIFY_CONFIG_ERROR")
        if not self.api_key:
            raise DifyServiceError("DIFY_API_KEY is not configured.", error_code="DIFY_CONFIG_ERROR")
        if self.app_type == "workflow" and not self.workflow_id:
            raise DifyServiceError("DIFY_WORKFLOW_ID is not configured.", error_code="DIFY_CONFIG_ERROR")


@lru_cache
def get_dify_service() -> DifyService:
    return DifyService(
        base_url=settings.dify_base_url,
        api_key=settings.dify_api_key,
        workflow_id=settings.dify_workflow_id,
        app_type=settings.dify_app_type,
        timeout_seconds=settings.dify_timeout_seconds,
        response_log_max_length=settings.log_dify_response_max_length,
    )
