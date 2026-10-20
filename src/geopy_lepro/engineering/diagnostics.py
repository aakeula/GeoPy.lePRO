"""Small deterministic NumPy/SciPy probe for desktop deployment qualification."""

from geopy_lepro.engineering.contracts import NumericalProbeResult


def run_numerical_probe() -> dict[str, object]:
    """Run synthetic arithmetic without importing Qt or application services.

    This module-level callable is picklable by Windows' spawn process model.
    It deliberately has no project, file, database or user-interface dependency.
    The linear system has the independently evident solution x=2, y=3:
    3*2 + 3 = 9 and 2 + 2*3 = 8.
    """
    import numpy as np
    import scipy
    from scipy.linalg import solve

    values = np.array([1.0, 2.0, 3.0, 4.0], dtype=np.float64)
    matrix = np.array([[3.0, 1.0], [1.0, 2.0]], dtype=np.float64)
    rhs = np.array([9.0, 8.0], dtype=np.float64)
    solution = solve(matrix, rhs, assume_a="pos", check_finite=True)
    result = NumericalProbeResult(
        numpy_version=np.__version__,
        scipy_version=scipy.__version__,
        input_values=tuple(float(value) for value in values),
        linear_matrix=tuple(tuple(float(value) for value in row) for row in matrix),
        linear_rhs=tuple(float(value) for value in rhs),
        numpy_sum=float(np.sum(values)),
        scipy_solution=tuple(float(value) for value in solution),
        residual_max=float(np.max(np.abs(matrix @ solution - rhs))),
    )
    return result.to_dict()
