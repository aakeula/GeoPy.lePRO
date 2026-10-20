"""Independent status axes and benchmark comparison; no identity authentication."""

from enum import StrEnum
from math import isfinite


class SoftwareVerification(StrEnum):
    NOT_RUN = "not run"
    PASSED = "passed"
    FAILED = "failed"


class EngineeringValidation(StrEnum):
    NOT_ASSESSED = "not assessed"
    IN_PROGRESS = "in progress"
    VALIDATED = "validated within stated scope"
    UNRESOLVED = "unresolved"


class IndependentReview(StrEnum):
    NOT_REQUESTED = "not requested"
    PENDING = "pending"
    RESTRICTED = "accepted with restrictions"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


def benchmark_passes(expected, actual, absolute_tolerance, relative_tolerance):
    """Compare in declared common units using tolerances fixed in the prior package."""
    values = (expected, actual, absolute_tolerance, relative_tolerance)
    if any(
        isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v) for v in values
    ):
        raise ValueError("Finite numeric benchmark values and tolerances required")
    if absolute_tolerance < 0 or relative_tolerance < 0:
        raise ValueError("Negative tolerance")
    return abs(actual - expected) <= absolute_tolerance + relative_tolerance * abs(expected)
