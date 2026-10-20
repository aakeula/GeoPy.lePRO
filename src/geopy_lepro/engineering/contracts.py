"""Immutable, serializable contracts for the deployment diagnostic only."""

from dataclasses import dataclass
from math import isfinite
from typing import ClassVar


@dataclass(frozen=True, slots=True)
class NumericalProbeResult:
    """Evidence that bundled numerical dependencies run, not engineering advice.

    Tuples keep the in-memory snapshot immutable. ``to_dict`` deliberately emits
    only ordinary JSON values so the snapshot can cross a spawned process boundary.
    Real engineering input/result contracts belong to their later validated stages.
    """

    diagnostic_id: ClassVar[str] = "deployment.numpy_scipy.synthetic.v1"
    label: ClassVar[str] = "SYNTHETIC DEPLOYMENT DIAGNOSTIC — NOT AN ENGINEERING RESULT"
    numpy_version: str
    scipy_version: str
    input_values: tuple[float, ...]
    linear_matrix: tuple[tuple[float, ...], ...]
    linear_rhs: tuple[float, ...]
    numpy_sum: float
    scipy_solution: tuple[float, ...]
    residual_max: float

    def __post_init__(self) -> None:
        values = (
            *self.input_values,
            *(value for row in self.linear_matrix for value in row),
            *self.linear_rhs,
            self.numpy_sum,
            *self.scipy_solution,
            self.residual_max,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError("Deployment diagnostic values must be finite.")

    def to_dict(self) -> dict[str, object]:
        """Return a detached JSON-compatible snapshot with mandatory warnings."""
        return {
            "diagnostic_id": self.diagnostic_id,
            "label": self.label,
            "scope": "Dependency deployment proof using synthetic dimensionless values",
            "supports_geotechnical_design": False,
            "units": "dimensionless",
            "execution_status": "succeeded",
            "review_status": "draft",
            "numpy_version": self.numpy_version,
            "scipy_version": self.scipy_version,
            "input_values": list(self.input_values),
            "linear_matrix": [list(row) for row in self.linear_matrix],
            "linear_rhs": list(self.linear_rhs),
            "numpy_sum": self.numpy_sum,
            "scipy_solution": list(self.scipy_solution),
            "residual_max": self.residual_max,
            "warnings": [
                "Synthetic data only. No geotechnical calculation or code verification "
                "is implemented.",
                "Successful dependency execution does not validate an engineering method.",
            ],
        }
