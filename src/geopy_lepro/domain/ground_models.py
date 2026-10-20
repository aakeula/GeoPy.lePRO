"""Ground-model review/category invariants, independent of renderers and storage."""

PARAMETER_CATEGORIES = ("measured", "correlated", "representative", "characteristic", "design")
BOUNDARY_KINDS = ("observed", "interpreted", "interpolated")
REVIEW_TRANSITIONS = {
    "draft": ("submitted",),
    "submitted": ("checked", "superseded"),
    "checked": ("approved", "superseded"),
    "approved": ("superseded",),
    "superseded": (),
}


def require_transition(current, target, author, reason):
    if target not in REVIEW_TRANSITIONS.get(current, ()):
        raise ValueError(f"Review transition {current} -> {target} is unavailable")
    if not author.strip() or not reason.strip():
        raise ValueError("Named local reviewer and reason are required")
