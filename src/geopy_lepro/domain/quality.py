"""Explicit survey metadata and QA workflow contracts, without I/O or formulas."""

from datetime import date

from geopy_lepro.domain.static_tests import finite

SURVEY_FIELDS = (
    "point_id",
    "pile_id",
    "role",
    "point_kind",
    "easting",
    "northing",
    "level",
    "unit",
    "crs",
    "horizontal_datum",
    "vertical_datum",
    "reference_level",
    "survey_date",
    "surveyor",
    "uncertainty",
    "source",
)
ROLES = {"design", "surveyed", "revised_design"}
CATEGORIES = {
    "design",
    "design_position",
    "installation",
    "concrete",
    "material",
    "static_test",
    "integrity_test",
    "survey",
    "inspection",
    "structural_review",
    "departure",
}
EVIDENCE_STATES = {"missing", "pending", "incomplete", "inconclusive", "reviewed", "accepted"}
DECISIONS = {
    "further_investigation",
    "additional_testing",
    "redesign",
    "repair",
    "replacement",
    "accept_with_justification",
}


def survey_findings(row):
    findings = []
    for field in SURVEY_FIELDS:
        if row.get(field) in (None, "") or (
            isinstance(row.get(field), str) and not row[field].strip()
        ):
            findings.append("Missing survey " + field)
    if row.get("role") not in ROLES:
        findings.append("Explicit design/surveyed/revised_design role required")
    if row.get("point_kind") not in {"head", "shaft"}:
        findings.append("Explicit head/shaft-centre point kind required")
    if row.get("unit") not in {"m", "mm", "ft"}:
        findings.append("Explicit supported coordinate unit required")
    for field in ("easting", "northing", "level", "uncertainty"):
        try:
            value = finite(row.get(field), field)
            if field == "uncertainty" and value < 0:
                raise ValueError("Nonnegative stated measurement uncertainty required")
        except ValueError as error:
            findings.append(str(error))
    for field in ("crs", "horizontal_datum", "vertical_datum", "reference_level"):
        if str(row.get(field, "")).strip().casefold() in {
            "",
            "unknown",
            "unresolved",
            "not established",
        }:
            findings.append("Unresolved reference " + field)
    try:
        date.fromisoformat(str(row.get("survey_date", "")))
    except ValueError:
        findings.append("Unambiguous ISO survey date YYYY-MM-DD required")
    return findings


def point_identity(row):
    return str(row.get("role", "")).strip().casefold(), str(
        row.get("point_id", "")
    ).strip().casefold()
