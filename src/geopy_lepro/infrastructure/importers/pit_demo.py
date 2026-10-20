"""Explicit synthetic evidence generation, separate from actual project data."""

import csv

from geopy_lepro.application.construction.demo import installation
from geopy_lepro.application.pit import demo
from geopy_lepro.application.projects.contracts import ProjectError


def seed(session, author):
    if not session.read_record("project").payload.get("synthetic") or any(
        r.kind.startswith(("design:", "pit:")) for r in session.list_records()
    ):
        raise ProjectError("Seed only an empty SYNTHETIC project; use existing evidence otherwise")
    design = session.design_save(
        "design:input:SYN-PIT-DEMO",
        dict(
            pile=dict(
                id="SYN-PIT-P1",
                diameter=0.6,
                length=10.0,
                head_level=10.0,
                toe_level=0.0,
                unit="m",
                datum="SYN datum",
            ),
            dependencies={},
            findings=["SYNTHETIC geometry only; no capacity assessment"],
        ),
        0,
        author,
    )
    installed = session.construction().save("installation", installation(design), author)
    path = session.root / "recovery" / "SYN-calibration-PIT.txt"
    path.write_text(
        "SYNTHETIC calibration placeholder; NOT an instrument certificate", encoding="utf-8"
    )
    attachment = session.add_attachment(path, author)
    source = session.root / "recovery" / "SYN-PIT-signals.csv"
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["impact_id", "sample_index", "time", "value"])
        writer.writeheader()
        writer.writerows(demo.rows())
    return dict(
        installation_key=installed.key,
        calibration_attachment_id=attachment["attachment_id"],
        source=str(source),
    )
