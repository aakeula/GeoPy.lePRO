"""Import use cases through storage/file ports; UI only supplies explicit choices."""

from pathlib import Path
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import OperationCancelled, ProjectError

from .schema import DATASETS, TEMPLATE_VERSION, VALIDATOR_VERSION
from .validation import validate


class ImportFiles(Protocol):
    def read(self, path: Path, filename: str, cancelled, progress) -> dict: ...
    def template(self, dataset: str, destination: Path | None) -> Path | None: ...
    def preview_export(self, path: Path, format: str) -> list[list[str]]: ...


class ImportService:
    def __init__(self, session, files: ImportFiles):
        self.session = session
        self.files = files

    def start(self, path, author, cancelled=lambda: False, progress=lambda *args: None):
        batch = str(uuid4())
        details = {
            "batch_id": batch,
            "filename": Path(path).name,
            "dataset": "not selected",
            "template_version": TEMPLATE_VERSION,
            "validator_version": VALIDATOR_VERSION,
            "completion_status": "started",
            "rows": [],
            "warnings": [],
            "row_count": 0,
        }
        # Persist an attempt before any external read, including malformed/denied files.
        self.session.record_import_attempt(details, author)
        try:
            if cancelled():
                raise OperationCancelled("Import cancelled before reading source")
            evidence = self.session.add_attachment(Path(path), author, cancelled)
            details.update(
                {"source_sha256": evidence["sha256"], "attachment_id": evidence["attachment_id"]}
            )
            tables = self.files.read(
                self.session.attachment_path(evidence["attachment_id"]),
                Path(path).name,
                cancelled,
                progress,
            )
            details.update(completion_status="loaded", tables=tables)
        except Exception as exc:
            details.update(
                completion_status="cancelled" if isinstance(exc, OperationCancelled) else "failed",
                errors=[f"{type(exc).__name__}: {exc}"],
            )
        self.session.record_import_attempt(details, author)
        return details

    def validate(
        self,
        attempt,
        dataset,
        sheet,
        config,
        author,
        cancelled=lambda: False,
        progress=lambda *args: None,
    ):
        if dataset not in DATASETS or sheet not in attempt.get("tables", {}):
            raise ProjectError("Select a supported dataset and source sheet")
        details = {key: value for key, value in attempt.items() if key != "tables"}
        details.update(
            dataset=dataset,
            sheet=sheet,
            config=config,
            source_table=attempt["tables"][sheet],
            template_version=config.get("template_version", "external/unidentified"),
        )
        existing = self.session.import_context()
        details["context"] = {key: value["revision"] for key, value in existing.items()}
        try:
            details.update(
                validate(details["source_table"], dataset, config, existing, cancelled, progress)
            )
            if "Synthetic" in sheet and not config.get("synthetic_examples_confirmed"):
                details["errors"].append("Confirm intentional import of synthetic examples")
                details["ready"] = False
            details["completion_status"] = "validated" if details["ready"] else "rejected"
        except OperationCancelled as exc:
            details.update(completion_status="cancelled", ready=False, errors=[str(exc)], rows=[])
        details["warnings"] = [
            (
                "Record validation only; no SPT correction, correlation, survey "
                "comparison or foundation calculation."
            ),
            "Original source values remain immutable; normalized lengths are in metres.",
        ]
        activity = self.session.record_import_attempt(details, author)
        details["activity_id"] = str(activity.activity_id)
        return details

    def commit(self, validation, author, cancelled=lambda: False, progress=lambda *args: None):
        return self.session.commit_import(validation["activity_id"], author, cancelled, progress)

    def cancel(self, attempt, author):
        details = {key: value for key, value in attempt.items() if key != "tables"}
        details.update(completion_status="cancelled", ready=False)
        return self.session.record_import_attempt(details, author)

    def profiles(self):
        return {
            r.key.removeprefix("mapping:"): dict(
                r.payload, profile_revision=r.revision, profile_id=r.record_id
            )
            for r in self.session.list_records()
            if r.key.startswith("mapping:")
        }

    def save_profile(self, name, dataset, config, author):
        if not name.strip():
            raise ProjectError("Mapping profile name is required")
        key = "mapping:" + name.strip()
        old = self.session.read_record(key)
        safe_config = {key: value for key, value in config.items() if key != "decisions"}
        safe_config["references_confirmed"] = False
        safe_config["synthetic_examples_confirmed"] = False
        return self.session.save_record(
            key,
            "import_mapping",
            {"dataset": dataset, "config": safe_config, "version": TEMPLATE_VERSION},
            old.revision if old else 0,
            author,
        )

    def template(self, dataset, destination):
        return self.files.template(dataset, destination)

    def preview_export(self, report):
        return self.files.preview_export(report.artifact_path, report.manifest.format)
