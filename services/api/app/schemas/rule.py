from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RuleStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


class RiskLevel(int, Enum):
    CAN_EAT = 0
    EAT_SOON = 1
    CAUTION_OR_MORE_INFO = 2
    NOT_RECOMMENDED = 3
    DISCARD = 4
    SEEK_PROFESSIONAL_HELP = 5


class EvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str
    title: str
    source_type: str
    summary: str
    url: str | None = None


class ReviewInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer: str
    reviewed_at: str
    notes: str


class RuleDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: RiskLevel
    risk_label: str
    decision: str
    suggestions: list[str] = Field(min_length=1)


class RuleTestCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    input: dict[str, Any]
    expected: dict[str, Any]


class RuleSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    version: str
    status: RuleStatus
    review_status: ReviewStatus
    scenario: str
    priority: int
    conditions: dict[str, Any]
    decision: RuleDecision
    reason: dict[str, Any]
    evidence: list[EvidenceItem] = Field(min_length=1)
    review: ReviewInfo
    tests: list[RuleTestCase] = Field(min_length=1)

    @field_validator("id", "version", "scenario")
    @classmethod
    def required_strings_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("priority")
    @classmethod
    def priority_must_be_non_negative(cls, value: int) -> int:
        if value < 0:
            raise ValueError("must be greater than or equal to 0")
        return value

    @field_validator("conditions", "reason")
    @classmethod
    def required_maps_must_not_be_empty(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("must not be empty")
        return value

    @model_validator(mode="after")
    def pending_rules_must_not_look_reviewed(self) -> "RuleSchema":
        if self.status == RuleStatus.PENDING and self.review_status == ReviewStatus.REVIEWED:
            raise ValueError("pending rules cannot have review_status=reviewed")
        return self

    @property
    def is_production_ready(self) -> bool:
        return self.status == RuleStatus.ACTIVE and self.review_status == ReviewStatus.REVIEWED
