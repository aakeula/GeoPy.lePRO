"""Transactional QA evidence, local review and immutable activity reporting."""

import json
from dataclasses import replace

from geopy_lepro.application.projects.contracts import ProjectError, StaleRevision, encode_activity
from geopy_lepro.application.quality.service import QualityService
from geopy_lepro.domain.activities import (
    ActivitySnapshot,
    EvidenceReference,
    ExecutionStatus,
    FreshnessStatus,
    ReviewStatus,
)
from geopy_lepro.domain.ground_models import require_transition
from geopy_lepro.domain.quality import point_identity
from geopy_lepro.infrastructure.importers.survey_files import SurveyImportFiles

from .packages import check_cancel


class QualityPersistence:
    def quality(self):
        return QualityService(self, SurveyImportFiles())

    def _qa_invalidate(self, kind, key):
        numerical = (
            kind.startswith(("qa:basis", "qa:survey", "qa:profile", "design:", "imported:"))
            or key == "project"
        )
        changes = numerical or kind.startswith(
            (
                "qa:requirements",
                "qa:evidence",
                "qa:issue",
                "qa:run",
                "construction:",
                "static:",
                "pit:",
            )
        )
        if not changes:
            return
        kinds = ("qa:run", "qa:dossier") if numerical else ("qa:dossier",)
        for selected in kinds:
            for row in self.db.execute(
                "SELECT key,record_id FROM records WHERE kind=?", (selected,)
            ).fetchall():
                self.db.execute("UPDATE records SET freshness='stale' WHERE key=?", (row[0],))
                self.db.execute(
                    "UPDATE activities SET freshness='stale' WHERE record_id=?", (row[1],)
                )

    def _save_qa(self, key, kind, payload, revision, author, review="draft"):
        self._batch = self._workflow_batch = True
        try:
            record = self._save(
                key, "qa:" + kind, payload, revision, author, "m; source units/datums preserved"
            )
            execution = payload.get("execution", "succeeded")
            self.db.execute(
                "UPDATE records SET execution=?,review=? WHERE key=?", (execution, review, key)
            )
            record = self._read(key)
            self.db.execute(
                "UPDATE revisions SET snapshot=? WHERE record_id=? AND revision=?",
                (json.dumps(record.__dict__), record.record_id, record.revision),
            )
            return record
        finally:
            self._batch = self._workflow_batch = False

    def _qa_activity(self, record, author, operation=None):
        from geopy_lepro import __version__

        payload = record.payload
        details = dict(
            payload,
            operation=operation or payload.get("operation", record.kind + "_saved"),
            record=payload,
            dependency_snapshots=self._dependency_snapshots(payload.get("dependencies", {})),
        )
        base = self._activity(
            details["operation"],
            details,
            record.record_id,
            record.revision,
            author,
            ExecutionStatus(record.execution),
            module="quality",
        )
        ids = set(payload.get("attachment_ids", []))
        for source in details["dependency_snapshots"].values():
            ids.update(source["payload"].get("attachment_ids", []))
        attachments = {r["attachment_id"]: r for r in self.db.execute("SELECT * FROM attachments")}
        entities = [record.record_id] + payload.get("affected_piles", [])
        if payload.get("pile_uuid"):
            entities.append(payload["pile_uuid"])
        warnings = [
            "Draft QA record/dossier; no automatic foundation certification",
            "Typed local acknowledgements are unverified attribution, not "
            "authenticated digital signatures",
            "Live numerical reconciliation pending named independent engineering acceptance",
            *payload.get("result", {}).get("warnings", []),
        ]
        if self._read("project").payload.get("synthetic"):
            warnings.append("SYNTHETIC PROJECT / VERIFICATION ONLY")
        profile_versions = tuple(
            (
                "profile:" + str(p["key"]),
                str(p["version"]) + " / r" + str(p["revision"]) + " / " + p["review"],
            )
            for p in payload.get("result", {}).get("tolerance_profiles", [])
        )
        activity = replace(
            base,
            entity_ids=tuple(dict.fromkeys(entities)),
            review_status=ReviewStatus(record.review),
            freshness_status=FreshnessStatus(record.freshness),
            input_revision=ActivitySnapshot.capture(payload.get("dependencies", {})).sha256,
            method_versions=(
                (
                    "cartesian-as-built-v1" if record.kind == "qa:run" else "qa-evidence-workflow",
                    "1",
                ),
            ),
            configuration_versions=(
                ("qa-workflow", "1"),
                (
                    "tolerance_profile",
                    str(payload.get("input", {}).get("profile", {}).get("version", "not selected"))
                    if payload.get("input", {}).get("profile")
                    else "see dossier profile versions"
                    if profile_versions
                    else "not selected",
                ),
            )
            + profile_versions,
            software_versions=(("GeoPy.lePRO", __version__),),
            units=(
                ("Coordinates/deviations", "m; original units retained"),
                ("Inclination", "ratio/degrees if suitable shaft measurements"),
            ),
            assumptions=tuple(payload.get("result", {}).get("equations", []))
            + ("Stored snapshots; no export recalculation",),
            warnings=tuple(dict.fromkeys(warnings)),
            evidence=tuple(
                EvidenceReference(k, attachments[k]["name"], attachments[k]["sha256"])
                for k in sorted(ids)
                if k in attachments
            ),
            unsupported_capabilities=(
                "Dynamic testing unavailable; experimental PIT is not automatic QA acceptance",
                "Formal structural/cap acceptance and validated redistribution unavailable",
                "No head-only inclination or automatic remedy/certification",
            ),
        )
        self.db.execute(
            "UPDATE activities SET payload=? WHERE activity_id=?",
            (encode_activity(activity), str(activity.activity_id)),
        )
        return activity

    def qa_write(self, entries, author, cancelled=lambda: False):
        def write():
            saved = []
            with self.db:
                for key, kind, payload, revision in entries:
                    check_cancel(cancelled)
                    old = self._read(key)
                    if not key.startswith("qa:" + kind + ":") or (old and old.kind != "qa:" + kind):
                        raise ProjectError("QA record identity/kind is immutable")
                    if old and kind not in {"import"} and not payload.get("revision_reason"):
                        raise ProjectError("QA revisions require an explicit reason")
                    for dependency, expected in payload.get("dependencies", {}).items():
                        current = self._read(dependency)
                        if not current or current.revision != expected:
                            raise StaleRevision("Source changed before QA commit: " + dependency)
                    if kind == "survey":
                        for row in self.db.execute(
                            "SELECT key FROM records WHERE kind='qa:survey'"
                        ).fetchall():
                            other = self._read(row[0])
                            if other.key != key and point_identity(other.payload) == point_identity(
                                payload
                            ):
                                raise ProjectError("Duplicate survey point; no silent replacement")
                    record = self._save_qa(key, kind, payload, revision, author)
                    self._qa_activity(record, author)
                    saved.append(record)
                check_cancel(cancelled)
                self.fault("qa_before_commit")
            return tuple(saved)

        return self._call(write)

    def qa_review(self, key, revision, target, author, reason):
        def review():
            old = self._read(key)
            if (
                not old
                or old.revision != revision
                or old.kind
                not in {
                    "qa:basis",
                    "qa:survey",
                    "qa:profile",
                    "qa:requirements",
                    "qa:evidence",
                    "qa:dossier",
                }
            ):
                raise StaleRevision("Reload a reviewable QA record")
            try:
                require_transition(old.review, target, author, reason)
            except ValueError as error:
                raise ProjectError(str(error)) from None
            data = old.payload
            if target != "superseded":
                self._assert_dependencies(data.get("dependencies", {}))
                if old.freshness != "current" or data.get("findings"):
                    raise ProjectError("Resolve incomplete/stale evidence before local review")
                if target == "checked" and author == data.get("submitted_by"):
                    raise ProjectError("A different named local checker is required")
            if target == "submitted":
                data["submitted_by"] = author
            data.update(review_reason=reason, reviewed_by=author, revision_reason=reason)
            with self.db:
                record = self._save_qa(key, old.kind.split(":")[1], data, revision, author, target)
                self._qa_activity(record, author, "qa_review_" + target)
            return record

        return self._call(review)
