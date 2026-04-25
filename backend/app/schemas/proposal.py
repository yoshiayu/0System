from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


def _normalize_text(value: str, field_name: str, min_length: int) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty.")
    if len(normalized) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters.")
    return normalized


class ProposalGenerateRequest(BaseModel):
    project_name: str = Field(..., description="案件名")
    company_name: str = Field(..., description="企業名")
    product_name: str = Field(..., description="商品・サービス名")
    product_description: str = Field(..., description="商品説明")
    target_customer: str = Field(..., description="想定顧客")
    competitors: list[str] = Field(..., min_length=1, description="競合リスト")
    goal: str = Field(..., description="提案の目的")
    notes: str = Field(..., description="補足情報")

    @field_validator(
        "project_name",
        "company_name",
        "product_name",
        "target_customer",
        "goal",
        mode="before",
    )
    @classmethod
    def validate_short_text_fields(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=2)

    @field_validator("product_description", "notes", mode="before")
    @classmethod
    def validate_long_text_fields(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=10)

    @field_validator("competitors", mode="before")
    @classmethod
    def validate_competitors(cls, value: list[str]) -> list[str]:
        if not isinstance(value, list):
            raise TypeError("competitors must be a list of strings.")

        normalized_items: list[str] = []
        for raw_item in value:
            if not isinstance(raw_item, str):
                raise TypeError("each competitor must be a string.")
            normalized = raw_item.strip()
            if len(normalized) < 2:
                raise ValueError("each competitor must be at least 2 characters.")
            normalized_items.append(normalized)

        if not normalized_items:
            raise ValueError("competitors must contain at least one item.")

        return normalized_items


class CustomerJourneyStep(BaseModel):
    stage: str = Field(..., description="ジャーニーの段階")
    customer_action: str = Field(..., description="顧客行動")
    touchpoint: str = Field(..., description="接点")
    pain_point: str = Field(..., description="課題")
    opportunity: str = Field(..., description="打ち手の機会")

    @field_validator("*", mode="before")
    @classmethod
    def validate_step_fields(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=2)


class RecommendedAction(BaseModel):
    title: str = Field(..., description="施策名")
    reason: str = Field(..., description="施策の根拠")
    priority: str = Field(..., description="優先度")

    @field_validator("title", "priority", mode="before")
    @classmethod
    def validate_short_fields(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=2)

    @field_validator("reason", mode="before")
    @classmethod
    def validate_reason(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=10)


class ProposalGenerateResponse(BaseModel):
    id: int | None = Field(default=None, description="保存された提案ID")
    product_summary: str = Field(..., description="商品理解")
    market_hypothesis: str = Field(..., description="市場理解")
    customer_problem_hypothesis: str = Field(..., description="顧客課題仮説")
    persona: str = Field(..., description="ペルソナ")
    customer_journey: list[CustomerJourneyStep] = Field(..., min_length=1, description="顧客導線")
    recommended_actions: list[RecommendedAction] = Field(..., min_length=1, description="推奨施策")
    proposal_draft: str = Field(..., description="提案書下書き")

    @field_validator(
        "product_summary",
        "market_hypothesis",
        "customer_problem_hypothesis",
        "persona",
        "proposal_draft",
        mode="before",
    )
    @classmethod
    def validate_response_text_fields(cls, value: str, info) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{info.field_name} must be a string.")
        return _normalize_text(value, info.field_name, min_length=10)


class ProposalHistoryItemResponse(BaseModel):
    id: int = Field(..., description="提案ID")
    project_name: str = Field(..., description="案件名")
    company_name: str = Field(..., description="企業名")
    product_name: str = Field(..., description="商材名")
    created_at: datetime = Field(..., description="作成日時")


class ProposalDetailResponse(BaseModel):
    id: int = Field(..., description="提案ID")
    project_name: str = Field(..., description="案件名")
    company_name: str = Field(..., description="企業名")
    product_name: str = Field(..., description="商材名")
    product_description: str = Field(..., description="商材説明")
    target_customer: str = Field(..., description="対象顧客")
    competitors: list[str] = Field(..., description="競合情報")
    goal: str = Field(..., description="目的")
    notes: str = Field(..., description="補足情報")
    product_summary: str = Field(..., description="商品理解まとめ")
    market_hypothesis: str = Field(..., description="市場仮説")
    customer_problem_hypothesis: str = Field(..., description="顧客課題仮説")
    persona: str = Field(..., description="ペルソナ")
    customer_journey: list[CustomerJourneyStep] = Field(..., description="カスタマージャーニー")
    recommended_actions: list[RecommendedAction] = Field(..., description="推奨施策")
    proposal_draft: str = Field(..., description="提案書下書き")
    created_at: datetime = Field(..., description="作成日時")
    updated_at: datetime = Field(..., description="更新日時")


class ErrorResponse(BaseModel):
    detail: str = Field(..., description="エラー内容")
    error_code: str = Field(..., description="エラーコード")


# Backward compatible aliases
ProposalGenerationRequest = ProposalGenerateRequest
ProposalGenerationResponse = ProposalGenerateResponse
