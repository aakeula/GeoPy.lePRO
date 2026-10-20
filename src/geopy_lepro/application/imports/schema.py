"""Versioned import vocabulary shared by templates, validation and presentation."""

from dataclasses import dataclass

TEMPLATE_VERSION = "geopy-import-1"
VALIDATOR_VERSION = "record-validation-1"


@dataclass(frozen=True)
class Field:
    name: str
    kind: str = "text"
    required: bool = True
    description: str = ""


@dataclass(frozen=True)
class Dataset:
    key: str
    title: str
    route: str
    fields: tuple[Field, ...]
    example: tuple[str, ...]
    link: tuple[str, str] | None = None


def fields(spec):
    return tuple(Field(*item) for item in spec)


COMMON = fields(
    [
        ("record_id", "id", True, "Unique dataset display ID. Corrections keep this ID."),
    ]
)
LENGTH = fields([("length_unit", "unit", False, "m, mm or ft; blank uses confirmed batch unit.")])
COORD = fields(
    [
        ("easting", "number", True, "Recorded easting, in length_unit."),
        ("northing", "number", True, "Recorded northing, in length_unit."),
        (
            "level",
            "number",
            True,
            "Recorded elevation, in length_unit and confirmed vertical datum.",
        ),
    ]
)
DEPTH = fields(
    [
        ("top_depth", "positive", True, "Top depth below ground, in length_unit; zero allowed."),
        ("bottom_depth", "positive", True, "Bottom depth below ground; must exceed top_depth."),
    ]
)

DATASETS = {
    d.key: d
    for d in (
        Dataset(
            "boreholes",
            "Borehole locations",
            "investigation",
            COMMON
            + COORD
            + fields(
                [
                    ("date", "date", True, "Drilling date; ISO YYYY-MM-DD recommended."),
                    ("method", "text", True, "Recorded investigation/drilling method."),
                    ("logger", "text", False, "Recorded logger attribution."),
                ]
            )
            + LENGTH,
            (
                "SYN-BH01",
                "100",
                "200",
                "10",
                "2026-10-17",
                "Synthetic drilling",
                "Synthetic logger",
                "m",
            ),
        ),
        Dataset(
            "soil_intervals",
            "Soil-description intervals",
            "investigation",
            COMMON
            + fields(
                [
                    ("borehole_id", "id", True, "Existing borehole display ID."),
                ]
            )
            + DEPTH
            + fields(
                [
                    ("description", "text", True, "Original description; no inferred parameters."),
                ]
            )
            + LENGTH,
            ("SYN-I01", "SYN-BH01", "0", "1.5", "SYNTHETIC description only", "m"),
            ("borehole_id", "boreholes"),
        ),
        Dataset(
            "samples",
            "Samples",
            "investigation",
            COMMON
            + fields(
                [
                    ("borehole_id", "id", True, "Existing borehole display ID."),
                ]
            )
            + DEPTH
            + fields(
                [
                    ("sample_type", "text", True, "Recorded sampling type."),
                    ("date", "date", True, "Sampling date."),
                ]
            )
            + LENGTH,
            ("SYN-S01", "SYN-BH01", "0.5", "1", "Synthetic disturbed sample", "2026-10-17", "m"),
            ("borehole_id", "boreholes"),
        ),
        Dataset(
            "spt",
            "Raw SPT increments",
            "investigation",
            COMMON
            + fields(
                [
                    ("borehole_id", "id", True, "Existing borehole display ID."),
                    ("test_id", "id", True, "Groups raw increments in one SPT test."),
                    ("increment", "integer", True, "Positive increment sequence; not an N value."),
                    ("depth", "positive", True, "Recorded test depth, in length_unit."),
                    (
                        "penetration",
                        "positive",
                        False,
                        "Actual penetration in length_unit; required when measured/refusal.",
                    ),
                    (
                        "blows",
                        "integer",
                        False,
                        "Raw blow count, zero allowed; never synthesized from refusal.",
                    ),
                    (
                        "status",
                        "status",
                        True,
                        "measured, refusal or not_tested; blank is distinct.",
                    ),
                    ("hammer", "text", True, "Recorded hammer type/ID."),
                    (
                        "energy_value",
                        "positive",
                        False,
                        "Recorded energy only; no correction performed.",
                    ),
                    (
                        "energy_unit",
                        "text",
                        False,
                        "percent or fraction; explicit if energy_value exists.",
                    ),
                    ("rod_length", "positive", False, "Recorded rod length in length_unit."),
                    (
                        "borehole_diameter",
                        "positive",
                        False,
                        "Recorded hole diameter in length_unit.",
                    ),
                    ("sampler", "text", True, "Recorded sampler configuration."),
                    (
                        "refusal_note",
                        "text",
                        False,
                        "Required for refusal; preserve criterion/evidence as text.",
                    ),
                ]
            )
            + LENGTH,
            (
                "SYN-SPT01-1",
                "SYN-BH01",
                "SYN-SPT01",
                "1",
                "1.5",
                "0.05",
                "50",
                "refusal",
                "Synthetic hammer",
                "",
                "",
                "3",
                "0.15",
                "Synthetic sampler",
                "SYNTHETIC recorded refusal, no inferred N",
                "m",
            ),
            ("borehole_id", "boreholes"),
        ),
        Dataset(
            "laboratory",
            "Laboratory results",
            "investigation",
            COMMON
            + fields(
                [
                    ("sample_id", "id", True, "Existing sample display ID."),
                    ("test", "text", True, "Recorded test designation/name."),
                    (
                        "value",
                        "result",
                        False,
                        "Numeric result or blank; status must describe availability.",
                    ),
                    (
                        "result_unit",
                        "text",
                        True,
                        "Explicit result unit: %, kPa, MPa, kN/m3, kg/m3, mm or 1.",
                    ),
                    ("status", "status", True, "measured, refusal or not_tested."),
                    ("date", "date", True, "Test date."),
                    (
                        "method_reference",
                        "text",
                        True,
                        "Recorded method/edition reference, not a compliance claim.",
                    ),
                ]
            ),
            (
                "SYN-L01",
                "SYN-S01",
                "Synthetic water content",
                "12",
                "%",
                "measured",
                "2026-10-17",
                "Synthetic demonstration, no validated method",
            ),
            ("sample_id", "samples"),
        ),
        Dataset(
            "groundwater",
            "Groundwater observations",
            "investigation",
            COMMON
            + fields(
                [
                    ("borehole_id", "id", True, "Existing borehole display ID."),
                    ("date", "date", True, "Observation date; time stored separately."),
                    (
                        "time",
                        "time",
                        False,
                        "24-hour HH:MM[:SS], interpreted in recorded timezone.",
                    ),
                    ("timezone", "text", True, "Recorded observation timezone, e.g. Africa/Lagos."),
                    (
                        "depth",
                        "number",
                        False,
                        "Water depth from measurement reference; negative artesian values allowed.",
                    ),
                    (
                        "status",
                        "status",
                        True,
                        "measured or not_tested; refusal retained if explicitly recorded.",
                    ),
                    (
                        "measurement_reference",
                        "text",
                        True,
                        "e.g. top of casing; must be explicitly recorded.",
                    ),
                    (
                        "reference_level",
                        "number",
                        True,
                        "Measurement reference elevation in confirmed datum.",
                    ),
                ]
            )
            + LENGTH,
            (
                "SYN-GW01",
                "SYN-BH01",
                "2026-10-17",
                "12:00",
                "Africa/Lagos",
                "1.2",
                "measured",
                "Synthetic casing top",
                "10.2",
                "m",
            ),
            ("borehole_id", "boreholes"),
        ),
        Dataset(
            "design_piles",
            "Design pile coordinates",
            "design",
            COMMON
            + COORD
            + fields(
                [
                    (
                        "diameter",
                        "positive",
                        True,
                        "Recorded circular geometry only; >0 in length_unit.",
                    ),
                    (
                        "toe_level",
                        "number",
                        True,
                        "Design toe elevation in confirmed datum; below level.",
                    ),
                    ("pile_type", "text", True, "Recorded pile type; no solver enabled."),
                ]
            )
            + LENGTH,
            ("SYN-P01", "110", "210", "10", "0.6", "-10", "Synthetic bored circular", "m"),
        ),
        Dataset(
            "survey_piles",
            "Surveyed pile coordinates",
            "quality",
            COMMON
            + fields(
                [
                    (
                        "pile_id",
                        "id",
                        True,
                        "Existing DESIGN pile display ID; surveyed record remains separate.",
                    ),
                ]
            )
            + COORD
            + fields(
                [
                    ("date", "date", True, "Survey date."),
                    (
                        "survey_reference",
                        "text",
                        True,
                        "Survey benchmark/control and measurement reference.",
                    ),
                    (
                        "uncertainty",
                        "positive",
                        False,
                        "Recorded positional uncertainty in length_unit.",
                    ),
                ]
            )
            + LENGTH,
            (
                "SYN-SUR01",
                "SYN-P01",
                "110.01",
                "210.02",
                "10.01",
                "2026-10-17",
                "Synthetic control point",
                "0.005",
                "m",
            ),
            ("pile_id", "design_piles"),
        ),
    )
}

LENGTH_FIELDS = {
    "easting",
    "northing",
    "level",
    "top_depth",
    "bottom_depth",
    "depth",
    "penetration",
    "rod_length",
    "borehole_diameter",
    "diameter",
    "toe_level",
    "reference_level",
    "uncertainty",
}


def entity_key(dataset, identifier):
    return f"entity:{dataset}:{identifier.casefold()}"
