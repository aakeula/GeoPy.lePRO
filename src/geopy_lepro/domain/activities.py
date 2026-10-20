"""Shared activity provenance. No interface, persistence or renderer imports."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReviewStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    CHECKED = "checked"
    APPROVED = "approved"
    SUPERSEDED = "superseded"


class FreshnessStatus(StrEnum):
    CURRENT = "current"
    STALE = "stale"


@dataclass(frozen=True, slots=True)
class ActivitySnapshot:
    """JSON value copied at capture time, with a deterministic content hash.

    The serialized value is the immutable authority. ``payload`` returns a fresh
    copy so callers cannot change the captured activity through a nested dict.
    """

    canonical_json: str

    def __post_init__(self) -> None:
        payload = json.loads(self.canonical_json)
        if not isinstance(payload, dict):
            raise ValueError("An activity snapshot must contain a JSON object")
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        object.__setattr__(self, "canonical_json", canonical)

    @classmethod
    def capture(cls, payload: Mapping[str, Any]) -> ActivitySnapshot:
        return cls(json.dumps(dict(payload), allow_nan=False))

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.canonical_json.encode("utf-8")).hexdigest()

    @property
    def payload(self) -> dict[str, Any]:
        return json.loads(self.canonical_json)


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    reference_id: str
    description: str
    content_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class ActivityRecord:
    """A completed activity and the exact provenance its reports must retain."""

    activity_id: UUID
    project_id: UUID
    project_code: str
    project_name: str
    module: str
    activity_type: str
    entity_ids: tuple[str, ...]
    input_revision: str
    result_revision: str
    basis_revision: str
    method_versions: tuple[tuple[str, str], ...]
    configuration_versions: tuple[tuple[str, str], ...]
    software_versions: tuple[tuple[str, str], ...]
    units: tuple[tuple[str, str], ...]
    author: str
    completed_at: datetime
    execution_status: ExecutionStatus
    review_status: ReviewStatus
    freshness_status: FreshnessStatus
    evidence: tuple[EvidenceReference, ...]
    assumptions: tuple[str, ...]
    warnings: tuple[str, ...]
    unsupported_capabilities: tuple[str, ...]
    snapshot: ActivitySnapshot
    standard_editions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in (
            "project_code",
            "project_name",
            "module",
            "activity_type",
            "input_revision",
            "result_revision",
            "basis_revision",
            "author",
        ):
            if not getattr(self, field).strip():
                raise ValueError(f"{field} must be explicit")
        if self.completed_at.utcoffset() is None:
            raise ValueError("Activity completion time requires a timezone")
        for field in (
            "entity_ids",
            "evidence",
            "assumptions",
            "warnings",
            "unsupported_capabilities",
            "standard_editions",
        ):
            object.__setattr__(self, field, tuple(getattr(self, field)))
        for field in (
            "method_versions",
            "configuration_versions",
            "software_versions",
            "units",
        ):
            object.__setattr__(self, field, tuple(tuple(pair) for pair in getattr(self, field)))
        object.__setattr__(self, "execution_status", ExecutionStatus(self.execution_status))
        object.__setattr__(self, "review_status", ReviewStatus(self.review_status))
        object.__setattr__(self, "freshness_status", FreshnessStatus(self.freshness_status))
