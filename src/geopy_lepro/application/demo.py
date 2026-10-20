"Synthetic interface fixtures only. No engineering results or project persistence."

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoPage:
    route: str
    title: str
    description: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    field_label: str
    unit: str
    value: str
    caution: str


DEMO_NAME = "SYN-001 · Coastal site demonstration"
DEMO_WARNING = "SYNTHETIC · Layout demonstration only · Session edits are not saved to a project"

PAGES = (
    DemoPage(
        "overview",
        "Overview",
        "A connected view of investigation, design and site evidence.",
        ("Record ID", "Record type", "Readiness", "Evidence"),
        (
            ("BH-S01", "Borehole", "Incomplete", "Synthetic log reference"),
            ("P-S01", "Bored pile", "Not evaluated", "No test record"),
            ("P-S02", "Bored pile", "Incomplete", "Survey datum unresolved"),
        ),
        "Demonstration ground level",
        "m",
        "4.20",
        "No engineering readiness assessment has run.",
    ),
    DemoPage(
        "project",
        "Project & Standards",
        "Define the design basis before engineering work.",
        ("Reference ID", "Requirement", "Edition", "Adoption"),
        (
            ("BAS-S01", "Design basis", "Unresolved", "Not adopted"),
            ("REF-S01", "Investigation specification", "Unresolved", "Not reviewed"),
        ),
        "Reference ground level",
        "m",
        "4.20",
        "Authority, datum and adopted editions are unresolved.",
    ),
    DemoPage(
        "investigation",
        "Investigation",
        "Explore synthetic boreholes and source observations.",
        ("Borehole ID", "Depth (m)", "Description", "Source"),
        (
            ("BH-S01", "18.0", "Synthetic borehole", "LOG-S01"),
            ("BH-S02", "24.0", "Synthetic borehole", "LOG-S02"),
            ("BH-S03", "15.0", "Synthetic borehole", "LOG-S03"),
        ),
        "Observation depth",
        "m",
        "6.00",
        "SPT corrections, stress calculations and imports are not implemented.",
    ),
    DemoPage(
        "ground",
        "Ground Model",
        "Keep observations, interpretations and approved parameters distinct.",
        ("Layer ID", "Top (m)", "Base (m)", "Interpretation"),
        (
            ("LY-S01", "0.0", "3.0", "Synthetic description; unreviewed"),
            ("LY-S02", "3.0", "12.0", "Synthetic description; unreviewed"),
        ),
        "Illustrative layer boundary",
        "m",
        "3.00",
        "No ground model or characteristic parameters have been approved.",
    ),
    DemoPage(
        "design",
        "Foundation Design",
        "Prepare inputs without implying a validated design capability.",
        ("Pile ID", "Diameter (mm)", "Length (m)", "Assessment"),
        (("P-S01", "600", "18.0", "Not evaluated"), ("P-S02", "750", "24.0", "Not evaluated")),
        "Illustrative pile diameter",
        "mm",
        "600",
        "Axial, settlement, structural and group calculations are not implemented.",
    ),
    DemoPage(
        "construction",
        "Construction",
        "Bring installation records and inspection evidence together.",
        ("Pile ID", "Record", "Inspection", "Concrete tickets"),
        (
            ("P-S01", "Synthetic installation draft", "Missing", "Not entered"),
            ("P-S02", "Synthetic installation draft", "Missing", "Not entered"),
        ),
        "Illustrative recorded depth",
        "m",
        "18.00",
        "No reconciliation or construction acceptance has been performed.",
    ),
    DemoPage(
        "testing",
        "Testing",
        "Separate raw readings, interpretation and engineering acceptance.",
        ("Test ID", "Pile ID", "Test type", "Interpretation"),
        (
            ("SLT-S01", "P-S01", "Compression test placeholder", "Not performed"),
            ("PIT-S01", "P-S02", "Integrity testing (later release)", "Unavailable"),
        ),
        "Illustrative load entry",
        "kN",
        "0",
        "No test readings, capacity interpretations or acceptance outcomes exist.",
    ),
    DemoPage(
        "quality",
        "As-Built & QA",
        "Track survey references, evidence gaps and unresolved issues.",
        ("Issue ID", "Pile ID", "Evidence gap", "Disposition"),
        (
            ("QA-S01", "P-S01", "Testing evidence missing", "Open (synthetic)"),
            ("QA-S02", "P-S02", "Survey datum unresolved", "Open (synthetic)"),
        ),
        "Illustrative survey uncertainty",
        "mm",
        "5",
        "No deviation, tolerance or structural acceptance check has run.",
    ),
    DemoPage(
        "monitoring",
        "Monitoring",
        "Maintain explicit baselines, references and missing observations.",
        ("Instrument ID", "Location", "Baseline", "Threshold basis"),
        (
            ("MON-S01", "Synthetic reference point A", "Not established", "Not configured"),
            ("MON-S02", "Synthetic reference point B", "Not established", "Not configured"),
        ),
        "Illustrative reading",
        "mm",
        "0",
        "No movement analysis or alert assessment has been performed.",
    ),
    DemoPage(
        "audit",
        "Audit & Files",
        "Make evidence provenance and unavailable attachments visible.",
        ("Reference ID", "Description", "Attachment", "Provenance"),
        (
            ("LOG-S01", "Synthetic borehole log reference", "No real file", "Layout fixture"),
            ("BAS-S01", "Synthetic basis reference", "No real file", "Layout fixture"),
        ),
        "Illustrative attachment size",
        "MB",
        "0",
        "Project attachment storage, audit trails and hashes await Prompt 3.",
    ),
)

ROUTES = tuple((page.route, page.title) for page in PAGES[:-1]) + (
    ("reports", "Reports"),
    ("audit", "Audit & Files"),
)
