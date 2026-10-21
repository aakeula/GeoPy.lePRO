"""Serialized repositories for model revisions, dependencies, reviews and immutable runs."""

import json
from dataclasses import replace
from uuid import uuid4

from geopy_lepro.application.investigation.service import InvestigationService
from geopy_lepro.application.projects.contracts import (
    DraftRecord,
    ProjectError,
    StaleRevision,
    encode_activity,
)
from geopy_lepro.domain.activities import (
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)
from geopy_lepro.domain.ground_models import require_transition

from .packages import check_cancel


class InvestigationPersistence:
    def seed_investigation_demo(self, author):
        from geopy_lepro.infrastructure.importers.investigation_demo import seed_investigation

        return seed_investigation(self, author)

    def investigation(self):
        return InvestigationService(self)

    def _propagate_investigation_stale(self, changed_key):
        pending = [changed_key]
        seen = set()
        while pending:
            key = pending.pop()
            if key in seen:
                continue
            seen.add(key)
            for row in self.db.execute(
                "SELECT key FROM records WHERE kind LIKE 'ground:%' OR kind "
                "LIKE 'design:%' OR kind LIKE 'construction:%' OR kind LIKE 'static:%' "
                "OR kind LIKE 'qa:%' OR kind LIKE 'settlement:%' "
                "OR kind LIKE 'group:%' OR kind LIKE 'pit:%' OR kind LIKE 'structural:%' "
                "OR kind LIKE 'monitor:%'"
            ).fetchall():
                record = self._read(row[0])
                if record.key == key or record.freshness == "stale":
                    continue
                if key in record.payload.get("dependencies", {}):
                    self.db.execute(
                        "UPDATE records SET freshness='stale' WHERE key=?", (record.key,)
                    )
                    self.db.execute(
                        "UPDATE activities SET freshness='stale' WHERE record_id=?",
                        (record.record_id,),
                    )
                    pending.append(record.key)

    def _assert_dependencies(self, dependencies):
        for key, revision in dependencies.items():
            current = self._read(key)
            if not current or current.revision != revision or current.freshness != "current":
                raise StaleRevision(
                    f"Dependency {key} changed or is stale. Reload/review/recalculate explicitly."
                )

    def _workflow_activity(
        self, record, details, author, operation, execution=ExecutionStatus.SUCCEEDED, module=None
    ):
        from geopy_lepro import __version__

        module = module or ("investigation" if record.kind == "ground:run" else "ground_model")
        result = details.get("result", {})
        evidence = []
        for dependency in details.get("dependency_snapshots", {}).values():
            lineage = dependency.get("payload", {}).get("lineage", {})
            if lineage.get("source_sha256"):
                evidence.append(
                    EvidenceReference(
                        lineage["attachment_id"], lineage["filename"], lineage["source_sha256"]
                    )
                )
        unique = {item.reference_id: item for item in evidence}
        base = self._activity(
            operation, details, record.record_id, record.revision, author, execution, module=module
        )
        warnings = [
            (
                "Independent engineering method reviewer/acceptance pending; no "
                "production method is enabled."
            ),
            "Local review names are unverified attribution, not authenticated signatures.",
        ]
        if self._read("project").payload.get("synthetic"):
            warnings.append("SYNTHETIC PROJECT / VERIFICATION ONLY. Not a design deliverable.")
        warnings.extend(result.get("warnings", []))
        activity = replace(
            base,
            review_status=ReviewStatus(record.review),
            freshness_status=FreshnessStatus(record.freshness),
            input_revision=ActivitySnapshot.capture(details.get("dependencies", {})).sha256,
            method_versions=tuple(tuple(item) for item in result.get("methods", []))
            or (
                (
                    result.get(
                        "method",
                        "pile-design-record"
                        if module == "design"
                        else "ground-model-record-review",
                    ),
                    result.get("method_version", "1"),
                ),
            ),
            configuration_versions=(
                ("pile-design-workflow" if module == "design" else "investigation-workflow", "1"),
                (
                    "input_snapshot_sha256",
                    ActivitySnapshot.capture(
                        details.get("input", details.get("record", {}))
                    ).sha256,
                ),
            ),
            software_versions=(("GeoPy.lePRO", __version__),),
            units=(
                ("Geometry", "m/m2; original input units preserved"),
                ("Resistance/actions", "kN"),
                ("Stress/unit resistance", "kPa"),
            )
            if module == "design"
            else (
                (
                    "Depth/elevation",
                    "calculation outputs m, depth down / elevation up; "
                    "input units retained per field",
                ),
                ("Stress", "kPa"),
                ("Total unit weight", "kN/m3"),
                ("SPT", "blows per 0.30 m; factors dimensionless"),
            ),
            assumptions=tuple(result.get("equations", []))
            + (
                (
                    "Only recorded scenario/revisions are represented; export never "
                    "reruns a calculation."
                ),
            ),
            warnings=tuple(dict.fromkeys(warnings)),
            evidence=tuple(unique.values()),
            unsupported_capabilities=tuple(
                details.get(
                    "unsupported_checks",
                    [
                        (
                            "Settlement/structural/group/lateral/uplift/downdrag/rock and "
                            "formal code verification unavailable"
                        )
                    ],
                )
            )
            if module == "design"
            else (
                "Pile resistance/settlement and formal standards checks are outside this activity.",
                "Empirical soil-property correlations and cross-sections unavailable.",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def _dependency_snapshots(self, dependencies):
        captured = {}
        for key, revision in dependencies.items():
            current = self._read(key)
            if not current:
                continue
            row = self.db.execute(
                "SELECT snapshot FROM revisions WHERE record_id=? AND revision=?",
                (current.record_id, revision),
            ).fetchone()
            if not row:
                raise StaleRevision("Requested source revision is unavailable: " + key)
            original = DraftRecord(**json.loads(row[0]))
            captured[key] = dict(
                uuid=original.record_id,
                revision=original.revision,
                review=original.review,
                freshness=original.freshness,
                payload=original.payload,
                current_revision=current.revision,
                current_freshness=current.freshness,
            )
        return captured

    def _save_workflow(self, key, kind, payload, expected_revision, author, state="draft"):
        self._batch = True
        self._workflow_batch = True
        try:
            record = self._save(
                key,
                "ground:" + kind,
                payload,
                expected_revision,
                author,
                "explicit parameter units",
            )
            self.db.execute("UPDATE records SET review=? WHERE key=?", (state, key))
            record = self._read(key)
            import json

            # Only the newly inserted revision is finalized within this transaction.
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            return record
        finally:
            self._batch = False
            self._workflow_batch = False

    def workflow_save(self, key, kind, payload, expected_revision, author):
        def save():
            if kind not in {"model", "water"} or not key.startswith("ground:" + kind + ":"):
                raise ProjectError("Invalid ground-model record type/key")
            old = self._read(key)
            content = dict(payload, review_state="draft")
            if old and old.review != "draft":
                content["supersedes_revision"] = old.revision
            with self.db:
                record = self._save_workflow(key, kind, content, expected_revision, author)
                details = {
                    "operation": kind + "_saved",
                    "record": content,
                    "dependencies": content.get("dependencies", {}),
                    "dependency_snapshots": self._dependency_snapshots(
                        content.get("dependencies", {})
                    ),
                }
                self._workflow_activity(record, details, author, kind + "_saved")
                self.fault("ground_before_commit")
            return record

        return self._call(save)

    def workflow_review(self, key, expected_revision, target, author, reason):
        def review():
            current = self._read(key)
            if not current or current.kind not in {"ground:model", "ground:water"}:
                raise ProjectError(
                    "Only ground-model and water-scenario records have local review transitions"
                )
            if current.revision != expected_revision:
                raise StaleRevision("Review form revision changed; reload")
            require_transition(current.review, target, author, reason)
            content = current.payload
            if target != "superseded":
                if content.get("findings"):
                    raise ProjectError(
                        "Resolve model/scenario findings before submission or approval"
                    )
                self._assert_dependencies(content.get("dependencies", {}))
                if current.freshness != "current":
                    raise ProjectError(
                        "Stale inputs cannot be approved; create a revised draft with "
                        "refreshed evidence"
                    )
                if current.kind == "ground:water":
                    model = self._read(content["model_key"])
                    if model.review != "approved":
                        raise ProjectError(
                            "Locally approve the ground model before reviewing its water scenario"
                        )
                if target == "checked" and author == content.get("submitted_by"):
                    raise ProjectError(
                        "Enter a different named local checker; this is not authentication"
                    )
            updated = dict(content, review_state=target, review_reason=reason, reviewed_by=author)
            if target == "submitted":
                updated["submitted_by"] = author
            with self.db:
                record = self._save_workflow(
                    key,
                    current.kind.removeprefix("ground:"),
                    updated,
                    expected_revision,
                    author,
                    target,
                )
                details = {
                    "operation": "review_" + target,
                    "record": updated,
                    "previous_revision": expected_revision,
                    "previous_review": current.review,
                    "dependencies": updated.get("dependencies", {}),
                    "dependency_snapshots": self._dependency_snapshots(
                        updated.get("dependencies", {})
                    ),
                }
                self._workflow_activity(record, details, author, "review_" + target)
                self.fault("ground_before_commit")
            return record

        return self._call(review)

    def commit_investigation_run(self, details, author, cancelled):
        def commit():
            key = "ground:run:" + str(uuid4())
            check_cancel(cancelled)
            self._assert_dependencies(details.get("dependencies", {}))
            captured = dict(
                details,
                dependency_snapshots=self._dependency_snapshots(details.get("dependencies", {})),
            )
            with self.db:
                record = self._save_workflow(key, "run", captured, 0, author)
                complete = details.get("result", {}).get("status", "succeeded") == "succeeded"
                activity = self._workflow_activity(
                    record,
                    captured,
                    author,
                    details["operation"],
                    ExecutionStatus.SUCCEEDED if complete else ExecutionStatus.FAILED,
                )
                check_cancel(cancelled)
                self.fault("investigation_before_commit")
            return activity

        return self._call(commit)
