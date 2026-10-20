"""Explicit synthetic source files committed through the real import service."""

import csv

from geopy_lepro.application.imports.schema import DATASETS
from geopy_lepro.application.projects.contracts import ProjectError


def seed_investigation(session, author):
    if not session.read_record("project").payload.get("synthetic"):
        raise ProjectError("Synthetic fixtures cannot be inserted into an actual project")
    if session.list_imported():
        raise ProjectError(
            "Use a fresh synthetic project; fixtures never overwrite existing imported records"
        )
    from uuid import uuid4

    folder = session.root / "recovery" / ("synthetic-" + uuid4().hex[:8])
    folder.mkdir()
    try:
        service = session.imports()
        for dataset in (
            "boreholes",
            "soil_intervals",
            "samples",
            "laboratory",
            "groundwater",
            "spt",
        ):
            schema = DATASETS[dataset]
            rows = [list(schema.example)]
            if dataset == "soil_intervals":
                rows[0][3] = "5"
            if dataset == "spt":
                fields = [f.name for f in schema.fields]
                baseline = dict(zip(fields, schema.example, strict=True))
                rows = []
                for test, depth, counts in (
                    ("SYN-SPT-A", "1.5", (5, 14, 16)),
                    ("SYN-SPT-B", "3.5", (6, 10, 10)),
                ):
                    for index, blows in enumerate(counts, 1):
                        entry = dict(
                            baseline,
                            record_id=f"{test}-{index}",
                            test_id=test,
                            depth=depth,
                            increment=str(index),
                            penetration="0.15",
                            blows=str(blows),
                            status="measured",
                            energy_value="80",
                            energy_unit="percent",
                            refusal_note="",
                        )
                        rows.append([entry[field] for field in fields])
                refused = dict(
                    baseline, record_id="SYN-REFUSAL-1", test_id="SYN-REFUSAL", depth="4.5"
                )
                rows.append([refused[field] for field in fields])
            path = folder / (dataset + "_SYNTHETIC.csv")
            with path.open("w", newline="", encoding="utf-8-sig") as stream:
                csv.writer(stream).writerows([[f.name for f in schema.fields], *rows])
            attempt = service.start(path, author)
            config = {
                "mapping": {f.name: f.name for f in schema.fields},
                "length_unit": "m",
                "decimal": ".",
                "date_order": "ISO",
                "coordinate_reference": "Synthetic local grid",
                "vertical_datum": "Synthetic datum",
                "references_confirmed": True,
                "template_version": "geopy-import-1",
                "synthetic_examples_confirmed": True,
            }
            validation = service.validate(attempt, dataset, "CSV", config, author)
            if not validation["ready"]:
                raise ProjectError(str(validation.get("errors")) + str(validation.get("rows")))
            service.commit(validation, author)
    finally:
        # Delete only files created by this fixture, within its checked recovery folder.
        if folder.resolve().is_relative_to((session.root / "recovery").resolve()):
            for path in folder.iterdir():
                if path.is_file():
                    path.unlink()
            folder.rmdir()
    return {
        "model_evidence": "entity:soil_intervals:syn-i01",
        "water_evidence": ["entity:groundwater:syn-gw01"],
    }
