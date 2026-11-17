"""Versioned JSON boundary shared by the API, dashboard and future scorers."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["tombstones", "ghosts", "bus_factor", "cobwebs"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Finding(Record):
    id: str
    category: Category
    title: str
    path: str
    path_bytes_base64: str
    line: int | None = Field(default=None, ge=1)
    symbol: str | None = None
    certainty: Literal["heuristic", "suspected_unused"]
    status: Literal["completed", "incomplete"]
    method: str
    evidence: dict[str, Any]
    limitations: list[str] = Field(default_factory=list)


class Check(Record):
    category: Category
    path: str
    language: str
    capability: Literal["complete", "partial", "experimental", "unavailable"]
    status: Literal["completed", "incomplete", "skipped", "failed"]
    eligible: int = Field(ge=0)
    assessed: int = Field(ge=0)
    flagged: int = Field(ge=0)
    reason: str | None = None

    @model_validator(mode="after")
    def consistent_counts(self):
        if self.flagged > self.assessed or self.assessed > self.eligible:
            raise ValueError("Coverage counts must satisfy flagged <= assessed <= eligible.")
        return self


class ScoreComponent(Record):
    category: Category
    eligible: int = Field(ge=0)
    assessed: int = Field(ge=0)
    flagged: int = Field(ge=0)
    signal: float | None = Field(default=None, ge=0, le=100)
    base_weight: float = Field(ge=0, le=1)
    effective_weight: float = Field(ge=0, le=1)
    reason: str | None = None


class Score(Record):
    value: float | None = Field(default=None, ge=0, le=100)
    reason: str | None = None
    formula_version: str
    provisional: bool
    comparability: Literal["complete", "limited"]
    components: list[ScoreComponent]

    @model_validator(mode="after")
    def unavailable_reason(self):
        if self.value is None and not self.reason:
            raise ValueError("An unavailable score requires an explanation.")
        return self


class Repository(Record):
    url: str
    commit_id: str | None
    resolved_ref: str | None
    history: Literal["full", "limited", "unknown"]
    history_scope: str
    fixture: bool


class Report(Record):
    schema_version: Literal["1.0"] = "1.0"
    analyzer_version: str = "0.2.0"
    run_id: str
    started_at: datetime
    completed_at: datetime
    reference_time: datetime
    status: Literal["completed", "partial"]
    repository: Repository
    settings: dict[str, Any]
    findings: list[Finding]
    coverage: list[Check]
    score: Score
    warnings: list[str]
    errors: list[str]
    file_evidence: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_findings(self):
        if len({finding.id for finding in self.findings}) != len(self.findings):
            raise ValueError("Finding IDs must be unique.")
        return self
