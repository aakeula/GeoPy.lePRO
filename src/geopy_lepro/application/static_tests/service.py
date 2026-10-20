"""Test orchestration through storage/file/executor ports, no Qt or concrete I/O."""

import copy
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.domain.static_tests import setup_findings, validate_readings
from geopy_lepro.engineering.piletest_py.static.comparison import compare_prediction

TEMPLATE_VERSION = "static-readings-1"
BASE_FIELDS = (
    "id",
    "timestamp",
    "stage",
    "event",
    "branch",
    "load",
    "load_unit",
    "load_source",
    "reference",
    "control_observations",
    "observations",
    "interruption",
)


class StaticFiles(Protocol):
    def read(self, path: Path, filename: str, cancelled, progress) -> dict: ...
    def template(self, destination: Path | None, gauges: list[str]) -> Path | None: ...


class StaticExecutor(Protocol):
    def execute(self, request: dict, cancelled, progress) -> dict: ...


class StaticTestService:
    def __init__(self, repository: ProjectSession, files: StaticFiles, executor: StaticExecutor):
        self.repository, self.files, self.executor = repository, files, executor

    def records(self, kind=None):
        return tuple(
            r
            for r in self.repository.list_records()
            if r.kind.startswith("static:") and (kind is None or r.kind == "static:" + kind)
        )

    def related(self, setup_key, kind):
        return next(
            (r for r in self.records(kind) if r.payload.get("setup_key") == setup_key), None
        )

    def save(self, kind, payload, author, key=None, revision=0):
        if kind not in {"setup", "settings", "requirements"}:
            raise ProjectError("Unsupported editable test record")
        data = copy.deepcopy(payload)
        dependencies = {}
        findings = []
        if kind == "setup":
            installation = self.repository.record_revision(
                data.get("installation_key"), int(data.get("installation_revision", 0))
            )
            design = self.repository.record_revision(
                data.get("design_key"), int(data.get("design_revision", 0))
            )
            if (
                not installation
                or installation.kind != "construction:installation"
                or not design
                or design.kind != "design:input"
            ):
                raise ProjectError("Choose saved installation and design revisions")
            reference = self.repository.construction().pile_reference(design.key, design.revision)
            if installation.payload["pile_uuid"] != reference["pile_uuid"]:
                raise ProjectError("Test design and installation refer to different pile UUIDs")
            data.update(
                design_uuid=design.record_id,
                installation_uuid=installation.record_id,
                pile_uuid=reference["pile_uuid"],
                design_snapshot=design.payload,
                installation_snapshot=installation.payload,
            )
            dependencies = {
                r.key: self.repository.read_record(r.key).revision for r in (installation, design)
            }
            findings = setup_findings(data)
            attachments = {a["attachment_id"] for a in self.repository.attachments()}
            for instrument in data.get("instruments", []):
                if instrument.get("calibration_attachment_id") not in attachments:
                    findings.append("Missing calibration original for " + str(instrument.get("id")))
            data["attachment_ids"] = list(
                dict.fromkeys(
                    data.get("attachment_ids", [])
                    + [
                        i["calibration_attachment_id"]
                        for i in data.get("instruments", [])
                        if i.get("calibration_attachment_id") in attachments
                    ]
                )
            )
        else:
            setup = self.repository.read_record(data.get("setup_key", ""))
            if not setup or setup.kind != "static:setup":
                raise ProjectError("Select an existing static test setup")
            data["pile_uuid"] = setup.payload["pile_uuid"]
            dependencies[setup.key] = setup.revision
        data.update(dependencies=dependencies, findings=findings)
        if not key and kind in {"settings", "requirements"}:
            previous = self.related(data["setup_key"], kind)
            if previous:
                raise ProjectError("Load and revise the existing test configuration")
        return self.repository.static_save(
            key or "static:" + kind + ":" + str(uuid4()), kind, data, revision, author
        )

    def start_import(
        self, setup_key, path, author, cancelled=lambda: False, progress=lambda *args: None
    ):
        setup = self.repository.read_record(setup_key)
        if not setup or setup.kind != "static:setup":
            raise ProjectError("Select a saved test setup before import")
        details = dict(
            setup_key=setup_key,
            pile_uuid=setup.payload["pile_uuid"],
            filename=Path(path).name,
            template_version=TEMPLATE_VERSION,
            state="started",
            attachment_ids=[],
            dependencies={setup.key: setup.revision},
        )
        record = self.repository.static_save(
            "static:import:" + str(uuid4()), "import", details, 0, author
        )
        try:
            if cancelled():
                raise OperationCancelled("Static import cancelled")
            attachment = self.repository.add_attachment(Path(path), author, cancelled)
            details.update(
                attachment_ids=[attachment["attachment_id"]], source_sha256=attachment["sha256"]
            )
            details["tables"] = self.files.read(
                self.repository.attachment_path(attachment["attachment_id"]),
                Path(path).name,
                cancelled,
                progress,
            )
            details["state"] = "loaded"
        except Exception as error:
            details.update(
                state="cancelled" if isinstance(error, OperationCancelled) else "failed",
                findings=[dict(severity="error", message=f"{type(error).__name__}: {error}")],
            )
        return self.repository.static_save(record.key, "import", details, record.revision, author)

    def validate_import(self, key, sheet, configuration, author):
        attempt = self.repository.read_record(key)
        data = attempt.payload
        setup = self.repository.read_record(data["setup_key"])
        if data.get("dependencies", {}).get(setup.key) != setup.revision:
            raise ProjectError(
                "Setup changed; start a fresh import against current instrument units"
            )
        if sheet not in data.get("tables", {}):
            raise ProjectError("Choose an available source sheet")
        table = data["tables"][sheet]
        config = copy.deepcopy(configuration)
        if (
            not config.get("units_confirmed")
            or not config.get("references_confirmed")
            or config.get("decimal") not in {"dot", "comma"}
        ):
            raise ProjectError(
                "Explicit units/reference and decimal convention confirmation required"
            )
        if "synthetic" in sheet.casefold() and (
            not config.get("synthetic_examples_confirmed")
            or not self.repository.read_record("project").payload.get("synthetic")
        ):
            raise ProjectError(
                "Synthetic example sheets require a synthetic project and explicit consent"
            )
        rows = []
        dispositions = []
        findings = []
        gauges = [
            i["id"] for i in setup.payload.get("instruments", []) if i.get("kind") == "displacement"
        ]
        existing = self.related(setup.key, "readings")
        current = existing.payload["rows"] if existing else []
        for source in table.get("rows", []):
            raw = source["values"]
            decision = config.get("decisions", {}).get(str(source["row"]), {})
            if decision.get("action") == "exclude":
                if not str(decision.get("reason", "")).strip():
                    raise ProjectError("Every excluded source row needs a reason")
                dispositions.append(
                    dict(row=source["row"], original=raw, excluded=True, reason=decision["reason"])
                )
                continue
            mapped = {k: raw.get(config.get("mapping", {}).get(k, ""), "") for k in BASE_FIELDS}
            mapped["gauges"] = {
                g: raw.get(config.get("mapping", {}).get("gauge:" + g, ""), "") for g in gauges
            }
            mapped["instrument_basis"] = {
                i["id"]: {k: i[k] for k in ("kind", "unit", "positive")}
                for i in setup.payload.get("instruments", [])
            }
            if config["decimal"] == "comma":
                for container, names in ((mapped, ["load"]), (mapped["gauges"], gauges)):
                    for name in names:
                        value = str(container[name])
                        if "." in value and "," in value:
                            findings.append(
                                dict(
                                    row=source["row"],
                                    severity="error",
                                    message="Ambiguous mixed decimal separators",
                                )
                            )
                        container[name] = value.replace(",", ".")
            mapped["lineage"] = dict(
                filename=data["filename"],
                sha256=data.get("source_sha256"),
                sheet=sheet,
                row=source["row"],
                batch_id=attempt.record_id,
                original=raw,
            )
            for message in source.get("errors", []):
                findings.append(dict(row=source["row"], severity="error", message=message))
            rows.append(mapped)
            dispositions.append(
                dict(row=source["row"], original=raw, mapped=mapped, excluded=False)
            )
        validation = validate_readings(current + rows, setup.payload)
        findings.extend(validation["findings"])
        if table.get("error"):
            findings.append(dict(severity="error", message=table["error"]))
        if not rows:
            findings.append(
                dict(severity="error", message="No included rows; no empty import commit")
            )
        data.update(
            state="validated",
            template_version=table.get("template_version", "external/unidentified"),
            mapping_version="static-column-mapping-1",
            validator_version="static-reading-validator-1",
            sheet=sheet,
            configuration=config,
            source_rows=dispositions,
            rows=rows,
            normalized_preview=validation["normalized"][len(current) :],
            findings=findings,
            ready=not findings,
            readings_revision=existing.revision if existing else 0,
            readings_key=existing.key if existing else "static:readings:" + str(uuid4()),
        )
        return self.repository.static_save(key, "import", data, attempt.revision, author)

    def manual(self, setup_key, rows, author):
        setup = self.repository.read_record(setup_key)
        if not setup or setup.kind != "static:setup":
            raise ProjectError("Select a saved static setup")
        rows = copy.deepcopy(rows)
        for row in rows:
            row["instrument_basis"] = {
                i["id"]: {k: i[k] for k in ("kind", "unit", "positive")}
                for i in setup.payload.get("instruments", [])
            }
        previous = self.related(setup_key, "readings")
        current = previous.payload["rows"] if previous else []
        validation = validate_readings(current + rows, setup.payload)
        data = dict(
            setup_key=setup_key,
            pile_uuid=setup.payload["pile_uuid"],
            filename="Manual entry",
            state="validated",
            rows=copy.deepcopy(rows),
            findings=validation["findings"],
            ready=bool(rows) and not validation["findings"],
            normalized_preview=validation["normalized"][len(current) :],
            source_rows=[dict(row=i + 1, original=r, excluded=False) for i, r in enumerate(rows)],
            dependencies={setup.key: setup.revision},
            readings_revision=previous.revision if previous else 0,
            readings_key=previous.key if previous else "static:readings:" + str(uuid4()),
            template_version=TEMPLATE_VERSION,
        )
        return self.repository.static_save(
            "static:import:" + str(uuid4()), "import", data, 0, author
        )

    def commit(self, key, author, cancelled=lambda: False):
        return self.repository.static_commit_import(key, author, cancelled)

    def revalidate_originals(self, setup_key, author, reason):
        setup = self.repository.read_record(setup_key)
        readings = self.related(setup_key, "readings")
        if not setup or not readings or not reason.strip():
            raise ProjectError(
                "Saved originals, current setup and explicit revalidation reason required"
            )
        findings = validate_readings(readings.payload["rows"], setup.payload)["findings"]
        if findings:
            raise ProjectError("Originals cannot be relinked: " + str(findings))
        return self.repository.static_revalidate(
            readings.key, readings.revision, setup.key, setup.revision, author, reason
        )

    def run(self, setup_key, author, cancelled=lambda: False, progress=lambda *args: None):
        setup = self.repository.read_record(setup_key)
        readings = self.related(setup_key, "readings")
        settings = self.related(setup_key, "settings")
        requirements = self.related(setup_key, "requirements")
        if not setup or not readings or not settings:
            raise ProjectError("Saved setup, readings and explicit processing settings required")
        dependencies = {r.key: r.revision for r in (setup, readings, settings, requirements) if r}
        gate = execution_gate(
            self.repository,
            ["static-compression-processing-v1"]
            + [i["method"] for i in settings.payload.get("interpretations", [])],
        )
        request = dict(
            synthetic=self.repository.read_record("project").payload.get("synthetic") is True,
            experimental_preliminary=gate["mode"] == "EXPERIMENTAL PRELIMINARY",
            setup=setup.payload,
            readings=readings.payload["rows"],
            settings=settings.payload,
            requirements=requirements.payload if requirements else {},
        )
        prediction = self.repository.read_record(settings.payload.get("design_prediction_key", ""))
        if prediction and prediction.kind == "design:job":
            dependencies[prediction.key] = prediction.revision
            request["prediction"] = dict(
                uuid=prediction.record_id,
                revision=prediction.revision,
                payload=prediction.payload,
                freshness=prediction.freshness,
                review=prediction.review,
            )
        details = dict(
            operation="static_interpretation"
            if settings.payload.get("interpretations")
            else "static_processing",
            setup_key=setup.key,
            pile_uuid=setup.payload["pile_uuid"],
            input=request,
            dependencies=dependencies,
            attachment_ids=list(
                dict.fromkeys(
                    setup.payload.get("attachment_ids", [])
                    + readings.payload.get("attachment_ids", [])
                )
            ),
        )
        job = self.repository.static_begin(details, author)
        try:
            if any(
                r.freshness != "current" for r in (setup, readings, settings, requirements) if r
            ):
                raise ProjectError(
                    "Source is stale; explicitly reload and revise current settings/references"
                )
            self.repository.static_running(job.key, job.revision, author)
            result = self.executor.execute(request, cancelled, progress)
            if cancelled():
                raise OperationCancelled("Static test cancelled before commit")
            result["design_comparison"] = compare_prediction(
                request["setup"], request.get("prediction")
            )
            state = (
                "succeeded"
                if result.get("execution_completeness") == "complete_observations"
                else "failed"
            )
        except (OperationCancelled, RuntimeError, ValueError, ProjectError, OSError) as error:
            state = "cancelled" if isinstance(error, OperationCancelled) else "failed"
            result = dict(
                status=state,
                execution_completeness="incomplete",
                engineering_acceptance="pending_engineering_review",
                processed=[],
                interpretations=[],
                findings=[dict(severity="error", message=str(error))],
                plots=[],
                warnings=["No successful partial interpretation issued"],
            )
        return self.repository.static_finish(job.key, result, state, author)

    def review(self, key, revision, target, author, reason):
        return self.repository.static_review(key, revision, target, author, reason)

    def initiate_design_revision(self, run_key, author, reason):
        run = self.repository.read_record(run_key)
        if (
            not run
            or run.kind != "static:run"
            or run.review != "approved"
            or run.freshness != "current"
            or not reason.strip()
        ):
            raise ProjectError(
                "Current locally approved test finding and explicit revision reason required"
            )
        setup = self.repository.read_record(run.payload["setup_key"])
        design = self.repository.read_record(setup.payload["design_key"])
        payload = design.payload
        payload["triggered_by_static_test"] = dict(
            run_uuid=run.record_id, revision=run.revision, reason=reason
        )
        payload["notes"] = str(payload.get("notes", "")) + "\nStatic-test finding: " + reason
        return self.repository.designs().save(design.key, payload, design.revision, author)
