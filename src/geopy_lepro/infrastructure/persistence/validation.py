"""Managed immutable validation events, evidence integrity and build fingerprints."""

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

from geopy_lepro import __version__
from geopy_lepro.application.projects.contracts import ProjectError, encode_activity
from geopy_lepro.application.validation.service import NOTICE, ValidationService
from geopy_lepro.domain.activities import EvidenceReference, ExecutionStatus

from .files import digest


def validation_build_id():
    """Explicit source/build identity, evaluated on request rather than at import time."""
    root = Path(__file__).resolve().parents[2]
    hasher = hashlib.sha256()
    import sys
    from importlib.metadata import version

    hasher.update(sys.version.encode())
    for dependency in ("numpy", "scipy"):
        hasher.update((dependency + version(dependency)).encode())
    sources = sorted(root.rglob("*.py"))
    for source in sources:
        hasher.update(source.relative_to(root).as_posix().encode())
        hasher.update(source.read_bytes())
    if not sources:
        # Frozen releases bind to the executable itself when sources are absent.
        import sys

        hasher.update(Path(sys.executable).read_bytes())
    return __version__ + ":sha256:" + hasher.hexdigest()


class ValidationPersistence:
    def validation_reviews(self):
        return ValidationService(self, validation_build_id())

    def validation_example_data(self, author):
        path = (
            Path(__file__).resolve().parents[2]
            / "resources/validation/synthetic_spt_benchmark.json"
        )
        data = json.loads(path.read_text(encoding="utf-8"))
        attachment = self.add_attachment(path, author)
        data["evidence_ids"] = [attachment["attachment_id"]]
        data["benchmarks"][0]["source_evidence_id"] = attachment["attachment_id"]
        return data

    def validation_result_evidence(self, data, author):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(prefix="geopy-validation-") as directory:
            path = Path(directory) / "software-verification-results.json"
            path.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
            return self.add_attachment(path, author)

    def validation_check_evidence(self, attachment_ids):
        attachments = {a["attachment_id"]: a for a in self.attachments()}
        result = []
        for identifier in dict.fromkeys(attachment_ids):
            attachment = attachments.get(identifier)
            if not attachment or digest(self.attachment_path(identifier)) != attachment["sha256"]:
                raise ProjectError("Missing or altered managed evidence: " + str(identifier))
            result.append(dict(attachment))
        return result

    def validation_write(self, kind, payload, author):
        def write():
            self._batch = self._workflow_batch = self._validation_batch = True
            try:
                with self.db:
                    if kind != "dossier":
                        self.db.execute(
                            "UPDATE activities SET freshness='stale' WHERE record_id IN "
                            "(SELECT record_id FROM records WHERE kind='validation:dossier')"
                        )
                        self.db.execute(
                            "UPDATE records SET freshness='stale' WHERE kind='validation:dossier'"
                        )
                    record = self._save(
                        "validation:" + kind + ":" + str(uuid4()),
                        "validation:" + kind,
                        payload,
                        0,
                        author,
                        "Declared benchmark units; no implicit conversion",
                    )
                    self.db.execute(
                        "UPDATE records SET execution='succeeded' WHERE key=?", (record.key,)
                    )
                    record = self._read(record.key)
                    self.db.execute(
                        "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=1",
                        (json.dumps(record.__dict__), record.record_id),
                    )
                    activity = self._activity(
                        "validation_" + kind,
                        dict(record=payload, record_key=record.key, operation="validation_" + kind),
                        record.record_id,
                        record.revision,
                        author,
                        ExecutionStatus.SUCCEEDED,
                        module="validation_reviews",
                    )
                    evidence = list(
                        {
                            e["attachment_id"]: e
                            for e in (
                                payload.get("evidence", [])
                                + payload.get("method_basis", {}).get("evidence", [])
                            )
                        }.values()
                    )
                    activity = replace(
                        activity,
                        units=(
                            (
                                "Validation metadata",
                                "Statuses dimensionless; benchmark units per case",
                            ),
                        ),
                        method_versions=(
                            (
                                payload.get("method_id", "validation-evidence-framework"),
                                payload.get("method_version", "1"),
                            ),
                        ),
                        configuration_versions=(
                            ("validation-framework", "1"),
                            ("build_id", payload.get("build_id", "see bound package")),
                        ),
                        warnings=(
                            NOTICE,
                            (
                                "Recorded evidence is attributed locally; "
                                "no automatic engineering certification."
                            ),
                        ),
                        evidence=tuple(
                            EvidenceReference(e["attachment_id"], e["name"], e["sha256"])
                            for e in evidence
                        ),
                    )
                    self.db.execute(
                        "UPDATE activities SET payload=? WHERE activity_id=?",
                        (encode_activity(activity), str(activity.activity_id)),
                    )
                    return record
            finally:
                self._batch = self._workflow_batch = self._validation_batch = False

        return self._call(write)
