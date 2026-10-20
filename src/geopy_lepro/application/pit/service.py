"""Experimental PIT workflows through storage, file and spawned-execution ports."""

import copy
from datetime import datetime
from pathlib import Path
from typing import Protocol

from geopy_lepro.application.designs.service import DesignExecutor
from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.engineering.piletest_py.integrity.pulse_echo import METHOD, finite, normalize

FIELDS = ("impact_id", "sample_index", "time", "value")


class PitFiles(Protocol):
    def read(self, path: Path, filename: str, cancelled, progress) -> dict: ...
    def template(self, destination: Path | None) -> Path | None: ...


class PitRepository(ProjectSession, Protocol):
    def pit_save(self, kind, payload, author, key=None, revision=0): ...
    def pit_begin(self, details, author): ...
    def pit_running(self, key, expected_revision, author): ...
    def pit_finish(self, key, result, state, author): ...
    def pit_review(self, key, revision, target, author, reason, specialist_role): ...


class PitService:
    def __init__(self, repository: PitRepository, files: PitFiles, executor: DesignExecutor):
        self.repository, self.files, self.executor = repository, files, executor

    def records(self, kind):
        return tuple(r for r in self.repository.list_records() if r.kind == "pit:" + kind)

    def _current(self, key, kind):
        r = self.repository.read_record(key)
        if not r or r.kind != kind or r.freshness != "current":
            raise ProjectError("Current " + kind + " record required")
        return r

    def save(self, kind, payload, author, key=None, revision=0):
        data = copy.deepcopy(payload)
        deps = {}
        if kind == "setup":
            install = self._current(data["installation_key"], "construction:installation")
            if (
                install.revision != data["installation_revision"]
                or install.payload["pile_uuid"] != data["pile_uuid"]
            ):
                raise ProjectError("Explicit matching pile UUID and installation revision required")
            deps[install.key] = install.revision
            if (
                data["pile_type"] != "solid_circular_concrete"
                or data["configuration"] != "uncapped_axial_head_pulse_echo"
            ):
                raise ProjectError("Unsupported PIT pile/test configuration")
            for name in (
                "test_id",
                "head_condition",
                "instrument_id",
                "contractual_procedure",
                "contractual_edition",
                "contractual_adoption_reference",
                "wave_speed_evidence",
            ):
                if not isinstance(data.get(name), str) or not data[name].strip():
                    raise ProjectError("Setup missing " + name)
            timestamp = datetime.fromisoformat(data["test_datetime"])
            if timestamp.tzinfo is None or finite(data["concrete_age_days"]) < 0:
                raise ProjectError(
                    "Explicit offset date/time and nonnegative concrete age required"
                )
            if data["withdrawn_standard_acknowledged"] is not True:
                raise ProjectError("Acknowledge contractual edition/status; no compliance inferred")
            if finite(data["length_m"]) <= 0 or finite(data["diameter_m"]) <= 0:
                raise ProjectError("Positive known geometry required for this scope")
            evidence = {a["attachment_id"]: a for a in self.repository.attachments()}
            ids = data["calibration_attachment_ids"]
            if not ids or any(i not in evidence for i in ids):
                raise ProjectError("Preserved calibration references required")
            data["evidence"] = [
                dict(attachment_id=i, filename=evidence[i]["name"], sha256=evidence[i]["sha256"])
                for i in ids
            ]
            if (
                len({i["id"] for i in data["impacts"]}) != len(data["impacts"])
                or not 1 <= len(data["impacts"]) <= 20
            ):
                raise ProjectError("1..20 uniquely identified impacts required")
            for impact in data["impacts"]:
                if impact["calibration_reference"] not in ids:
                    raise ProjectError("Each impact must reference preserved calibration evidence")
        elif kind == "profile":
            setup = self._current(data["setup_key"], "pit:setup")
            deps[setup.key] = setup.revision
            if not data.get("name") or not data.get("quality_acknowledgement"):
                raise ProjectError("Named profile and explicit quality acknowledgement required")
        elif kind == "interpretation":
            run = self._current(data["run_key"], "pit:job")
            if run.execution != "succeeded":
                raise ProjectError("Completed processing run required")
            deps[run.key] = run.revision
            for name in ("notes", "recommendations", "length_assessment", "limitations"):
                if not str(data.get(name, "")).strip():
                    raise ProjectError("Interpretation requires " + name)
            if data["length_assessment"] != "inconclusive":
                raise ProjectError("Automatic/confirmed toe length assessment unavailable")
            for evidence_key in data["evidence_keys"]:
                evidence = self.repository.read_record(evidence_key)
                if not evidence or evidence.freshness != "current":
                    raise ProjectError("Current linked evidence required")
                deps[evidence_key] = evidence.revision
            data["processing_snapshot"] = run.payload
        else:
            raise ProjectError("Use the dedicated import/processing workflow")
        old = self.repository.read_record(key) if key else None
        if old and kind == "setup" and old.payload["pile_uuid"] != data["pile_uuid"]:
            raise ProjectError("Pile UUID immutable")
        data["dependencies"] = deps
        return self.repository.pit_save(kind, data, author, key, revision)

    def begin_import(
        self, setup_key, path, author, cancelled=lambda: False, progress=lambda a, b: None
    ):
        setup = self._current(setup_key, "pit:setup")
        details = dict(
            setup_key=setup_key,
            dependencies={setup_key: setup.revision},
            state="loading",
            filename=Path(path).name,
            findings=[],
        )
        record = self.repository.pit_save("import", details, author)
        try:
            attachment = self.repository.add_attachment(Path(path), author, cancelled)
            details["evidence"] = [dict(attachment, filename=attachment["name"])]
            details["attachment_ids"] = [attachment["attachment_id"]]
            details["source_sha256"] = attachment["sha256"]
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
                findings=[str(error)],
            )
        return self.repository.pit_save("import", details, author, record.key, record.revision)

    def validate_import(self, key, sheet, mapping, decimal, author, examples_confirmed=False):
        attempt = self._current(key, "pit:import")
        data = attempt.payload
        setup = self._current(data["setup_key"], "pit:setup")
        if data["dependencies"][setup.key] != setup.revision:
            raise ProjectError("Setup changed; import against current setup")
        if (
            decimal not in {"dot", "comma"}
            or set(mapping) != set(FIELDS)
            or len(set(mapping.values())) != len(FIELDS)
        ):
            raise ProjectError("Explicit one-to-one mapping and decimal convention required")
        if "example" in sheet.lower() and not examples_confirmed:
            raise ProjectError("Explicit synthetic-example selection acknowledgement required")
        table = data["tables"][sheet]
        meta = {i["id"]: i for i in setup.payload["impacts"]}
        impacts = {
            i: dict(v, time=[], value=[], sample_index=[], lineage=[]) for i, v in meta.items()
        }
        findings = []
        source_rows = []
        for row in table["rows"]:
            entry = dict(row=row["row"], original=row["values"], issues=list(row["errors"]))
            try:
                if entry["issues"]:
                    raise ValueError("Formula/error/malformed source row")
                mapped = {f: row["values"][mapping[f]].strip() for f in FIELDS}
                if mapped["impact_id"] not in impacts:
                    raise ValueError("Unknown impact ID")

                def number(text):
                    if decimal == "comma":
                        if "." in text:
                            raise ValueError("Mixed decimal conventions")
                        text = text.replace(",", ".")
                    elif "," in text:
                        raise ValueError("Mixed decimal conventions")
                    if not text:
                        raise ValueError("Missing numeric sample")
                    value = float(text)
                    return finite(value)

                index = number(mapped["sample_index"])
                if not index.is_integer():
                    raise ValueError("Integer sample index required")
                value, time = number(mapped["value"]), number(mapped["time"])
                impact = impacts[mapped["impact_id"]]
                for metadata_field in (
                    "time_unit",
                    "signal_unit",
                    "signal_type",
                    "raw_unit",
                    "positive_direction",
                    "sensor_id",
                    "position",
                ):
                    source_value = row["values"].get(metadata_field, "").strip()
                    if source_value and source_value != str(impact[metadata_field]):
                        raise ValueError(
                            "Source "
                            + metadata_field
                            + " conflicts with saved impact metadata; resolve explicitly"
                        )
                impact["time"].append(time)
                impact["value"].append(value)
                impact["sample_index"].append(int(index))
                impact["lineage"].append(
                    dict(
                        batch_id=attempt.record_id,
                        source_sha256=data["source_sha256"],
                        sheet=sheet,
                        row=row["row"],
                    )
                )
                entry["normalized"] = dict(
                    impact_id=impact["id"],
                    sample_index=int(index),
                    time=time,
                    value=value,
                    time_unit=impact["time_unit"],
                    signal_unit=impact["signal_unit"],
                )
            except (ValueError, KeyError, TypeError) as error:
                entry["issues"].append(str(error))
            source_rows.append(entry)
            findings.extend(f"Row {row['row']}: {message}" for message in entry["issues"])
        quality = []
        for impact in impacts.values():
            try:
                _, _, flags = normalize(impact, setup.payload["quality"])
                quality.extend(dict(impact_id=impact["id"], **f) for f in flags)
            except (ValueError, KeyError, TypeError) as error:
                findings.append(impact["id"] + ": " + str(error))
        if not table["rows"]:
            findings.append("No samples")
        prior = [r for r in self.records("raw") if r.payload["setup_key"] == data["setup_key"]]
        if len(prior) > 1:
            raise ProjectError("Multiple legacy raw batches; no implicit revision target allowed")
        target = None
        if prior:
            previous = prior[0]
            exact = (
                previous.freshness == "current"
                and previous.payload.get("source_sha256") == data["source_sha256"]
                and previous.payload.get("dependencies", {}).get(setup.key) == setup.revision
                and previous.payload.get("mapping") == mapping
                and previous.payload.get("decimal") == decimal
            )
            target = dict(
                key=previous.key,
                record_id=previous.record_id,
                revision=previous.revision,
                source_sha256=previous.payload.get("source_sha256"),
                exact_duplicate=exact,
                resolution="Explicit raw revision confirmation required; "
                "old evidence/results preserved",
            )
            if exact:
                findings.append("Duplicate file and acquisition/mapping basis; no new raw revision")
        data.update(
            revision_target=target,
            state="invalid" if findings else "validated",
            ready=not findings,
            findings=findings,
            quality_findings=quality,
            source_rows=source_rows,
            impacts=list(impacts.values()),
            sheet=sheet,
            mapping=mapping,
            decimal=decimal,
            template_version=table.get("template_version"),
            mapping_version="pit-mapping-1",
        )
        return self.repository.pit_save("import", data, author, key, attempt.revision)

    def commit(self, key, author, confirm_revision=False):
        record = self._current(key, "pit:import")
        data = record.payload
        if not data.get("ready"):
            raise ProjectError("Resolve invalid or duplicate rows; no data silently excluded")
        existing = [r for r in self.records("raw") if r.payload["setup_key"] == data["setup_key"]]
        target = data.get("revision_target")
        if existing:
            if (
                len(existing) != 1
                or not target
                or existing[0].key != target["key"]
                or existing[0].revision != target["revision"]
            ):
                raise ProjectError("Raw batch changed since preview; validate again")
            if target.get("exact_duplicate"):
                raise ProjectError("Exact duplicate raw evidence/basis")
            if confirm_revision is not True:
                raise ProjectError(
                    "Review revision_target and explicitly set confirm_revision=true "
                    "before committing a correction"
                )
        elif target:
            raise ProjectError("Revision target unavailable; validate again")
        value = {k: copy.deepcopy(v) for k, v in data.items() if k != "tables"}
        value.update(
            import_key=key,
            source_import_revision=record.revision,
            dependencies=dict(data["dependencies"]),
            state="committed",
            revision_confirmation=dict(confirmed=bool(existing), previous=target),
        )
        return self.repository.pit_save(
            "raw",
            value,
            author,
            target["key"] if target else None,
            target["revision"] if target else 0,
        )

    def process(
        self,
        raw_key,
        profile_key,
        interpretation,
        author,
        cancelled=lambda: False,
        progress=lambda a, b: None,
    ):
        execution_gate(self.repository, ["pit-pulse-echo/1"])
        raw = self._current(raw_key, "pit:raw")
        profile = self._current(profile_key, "pit:profile")
        setup = self._current(raw.payload["setup_key"], "pit:setup")
        if profile.payload["setup_key"] != setup.key:
            raise ProjectError("Profile and raw test mismatch")
        deps = {
            **raw.payload["dependencies"],
            **profile.payload["dependencies"],
            raw.key: raw.revision,
            profile.key: profile.revision,
        }
        request = dict(
            geometry_length_m=setup.payload["length_m"],
            impacts=raw.payload["impacts"],
            profile=profile.payload,
            quality=setup.payload["quality"],
            interpretation=copy.deepcopy(interpretation),
        )
        details = dict(
            operation="pit_processing",
            method=METHOD,
            dependencies=deps,
            input=request,
            setup=setup.payload,
            pile_uuid=setup.payload["pile_uuid"],
            evidence=raw.payload.get("evidence", []) + setup.payload.get("evidence", []),
        )
        job = self.repository.pit_begin(details, author)
        try:
            self.repository.pit_running(job.key, job.revision, author)
            output = self.executor.execute([("PIT", request)], cancelled, progress)
            result = output["cases"][0]["result"]
            result["worker"] = output["worker"]
            state = (
                "succeeded"
                if result["status"] == "processed"
                else "cancelled"
                if result["status"] == "cancelled"
                else "failed"
            )
        except Exception as error:
            result = dict(status="failed", impacts=[], findings=[str(error)], method=METHOD)
            state = "cancelled" if isinstance(error, OperationCancelled) else "failed"
        return self.repository.pit_finish(job.key, result, state, author)
