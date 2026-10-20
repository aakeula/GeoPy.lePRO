"""Measured service workload; explicitly not a full UI/performance qualification."""

import csv
import json
import platform
import time
from pathlib import Path
from uuid import uuid4

from geopy_lepro.application.construction.demo import installation
from geopy_lepro.application.imports.schema import DATASETS
from geopy_lepro.application.static_tests import demo
from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    gateway = LocalProjectGateway(output / "settings", create_report_service())
    session = gateway.create(
        output / "SYN-performance.ngfproj",
        dict(name="SYNTHETIC performance", code="SYN-PERF", synthetic=True),
        "SYN Operator",
    )
    evidence = dict(
        platform=platform.platform(),
        timings={},
        status="running",
        scope="service import only; not paginated UI/startup/cancellation target proof",
        unperformed=["50 static tests", "1GiB attachment workload", "full UI target qualification"],
    )
    try:
        for dataset, count in (
            ("boreholes", 100),
            ("soil_intervals", 20000),
            ("design_piles", 2000),
        ):
            schema = DATASETS[dataset]
            fields = [f.name for f in schema.fields]
            path = output / (dataset + "-SYN.csv")
            with path.open("w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                for index in range(count):
                    row = dict(zip(fields, schema.example, strict=True))
                    row["record_id"] = f"SYN-{dataset}-{index}"
                    if dataset == "soil_intervals":
                        row.update(
                            borehole_id=f"SYN-boreholes-{index // 200}",
                            top_depth=str((index % 200) / 100),
                            bottom_depth=str((index % 200 + 1) / 100),
                        )
                    writer.writerow(row)
            start = time.perf_counter()
            service = session.imports()
            attempt = service.start(path, "SYN Operator")
            validation = service.validate(
                attempt,
                dataset,
                "CSV",
                dict(
                    mapping={f: f for f in fields},
                    length_unit="m",
                    decimal=".",
                    date_order="ISO",
                    coordinate_reference="SYN local",
                    vertical_datum="SYN datum",
                    references_confirmed=True,
                    synthetic_examples_confirmed=True,
                    template_version="geopy-import-1",
                ),
                "SYN Operator",
            )
            assert validation["ready"], str(validation.get("errors")) + str(validation["rows"][:1])
            service.commit(validation, "SYN Operator")
            evidence["timings"][dataset] = dict(
                rows=count, import_seconds=time.perf_counter() - start
            )
        start = time.perf_counter()
        rows = session.list_imported()
        evidence["timings"]["list_22100_records"] = time.perf_counter() - start
        assert len(rows) == 22100
        design = session.design_save(
            "design:input:" + str(uuid4()),
            dict(
                pile=dict(
                    id="SYN-static-perf",
                    diameter=0.6,
                    length=10,
                    head_level=10,
                    toe_level=0,
                    unit="m",
                    datum="SYN datum",
                ),
                dependencies={},
                findings=["SYN data-volume fixture; not engineering acceptance"],
            ),
            0,
            "SYN",
        )
        data = installation(design)
        data["actual"]["diameter"] = 0.6
        installed = session.construction().save("installation", data, "SYN")
        original = output / "SYN-calibration.txt"
        original.write_text("SYN data-volume evidence; no calibration certificate", "utf-8")
        attachment = session.add_attachment(original, "SYN")
        api = session.static_tests()
        start = time.perf_counter()
        for index in range(50):
            setup = demo.setup(installed, design, attachment["attachment_id"])
            setup["test_id"] = "SYN-PERF-ST" + str(index)
            record = api.save("setup", setup, "SYN")
            attempt = api.manual(record.key, demo.readings(), "SYN")
            assert attempt.payload["ready"], attempt.payload["findings"]
            api.commit(attempt.key, "SYN")
        assert len(api.records("setup")) == 50
        evidence["timings"]["static_record_workload"] = dict(
            tests=50,
            readings=600,
            seconds=time.perf_counter() - start,
            scope="draft setups/readings; no solver/UI timing claim",
        )
        evidence["unperformed"].remove("50 static tests")
        evidence["status"] = "passed service workload; UI targets unqualified"
    except Exception as exc:
        evidence.update(status="failed", error=f"{type(exc).__name__}: {exc}")
    finally:
        session.close()
        (output / "performance.json").write_text(json.dumps(evidence, indent=2), "utf-8")


if __name__ == "__main__":
    import sys

    run(Path(sys.argv[1]))
