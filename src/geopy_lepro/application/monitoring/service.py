"""Revision-aware monitoring orchestration through project/file ports."""

import copy
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.domain.activities import ActivitySnapshot
from geopy_lepro.domain.ground_models import require_transition
from geopy_lepro.domain.monitoring import (
    FIELDS,
    METHOD,
    canonical_unit,
    number,
    observation_valid,
    point_valid,
    required,
    timestamp,
)
from geopy_lepro.engineering.geomonitor_py.movements import process


class MonitoringFiles(Protocol):
    def read(self, path: Path, filename: str, cancelled, progress) -> dict: ...
    def template(self, destination: Path | None) -> Path | None: ...


class MonitoringService:
    def __init__(self, repository: ProjectSession, files: MonitoringFiles):
        self.repository, self.files = repository, files

    def records(self, kind=None):
        return tuple(
            r
            for r in self.repository.list_records()
            if r.kind.startswith("monitor:") and (kind is None or r.kind == "monitor:" + kind)
        )

    def get(self, key, kind):
        r = self.repository.read_record(key)
        if not r or r.kind != "monitor:" + kind:
            raise ProjectError("Select an existing monitoring " + kind)
        return r

    def evidence(self, data):
        ids = list(data.get("attachment_ids", [])) + list(data.get("benchmark_attachment_ids", []))
        return self.repository.validation_check_evidence(ids) if ids else []

    def _prepare(self, kind, payload, key=None):
        if not isinstance(payload, dict):
            raise ProjectError("Monitoring inputs must be a JSON object")
        data, deps = copy.deepcopy(payload), {}
        self.evidence(data)
        old = self.get(key, kind) if key else None
        if old and not data.get("revision_reason"):
            raise ProjectError("Corrections/configuration revisions require an explicit reason")
        if kind == "point":
            point_valid(data)
            required(data, ("link_source",))
            if data["linked_type"] == "project" and data["linked_id"] != self.repository.project_id:
                raise ProjectError("Linked project must be this project UUID")
            if (
                data["linked_type"] == "pile"
                and data["linked_id"] not in self.repository.quality().piles()
            ):
                raise ProjectError("Select an existing persistent pile UUID")
            for r in self.records("point"):
                if r.key != key and r.payload["point_id"].casefold() == data["point_id"].casefold():
                    raise ProjectError("Duplicate monitoring point ID")
            immutable = (
                "point_id",
                "series_id",
                "quantity",
                "unit",
                "sign",
                "datum",
                "crs",
                "benchmark",
                "scalar_quantity",
            )
            if old and any(old.payload.get(f) != data.get(f) for f in immutable):
                raise ProjectError(
                    "Identity/reference changes require a recorded new instrument series"
                )
            if old and old.payload["state"] != "planned" and data["state"] == "planned":
                raise ProjectError("An installed/retired instrument cannot become a planned point")
        elif kind == "observation":
            point = self.get(data.get("point_key"), "point")
            data["value"] = observation_valid(data, point.payload)
            deps[point.key] = point.revision
            if point.payload.get("series_started_at") and timestamp(data["timestamp"]) < timestamp(
                point.payload["series_started_at"]
            ):
                raise ProjectError("Reading precedes instrument/reference change event")
            identity = (data["point_key"], data["series_id"], timestamp(data["timestamp"]))
            for r in self.records("observation"):
                d = r.payload
                if (
                    r.key != key
                    and (d["point_key"], d["series_id"], timestamp(d["timestamp"])) == identity
                ):
                    raise ProjectError(
                        "Duplicate point/series/UTC timestamp; "
                        "correct the original revision explicitly"
                    )
            if old and any(
                old.payload[f] != data[f] for f in ("point_key", "series_id", "timestamp")
            ):
                raise ProjectError(
                    "Observation identity is immutable; record an exclusion/correction reason"
                )
            data["point_snapshot"] = point.payload
            data["lineage"] = (
                old.payload["lineage"]
                if old
                else data.get("lineage", dict(source="manual", original=copy.deepcopy(payload)))
            )
        elif kind == "baseline":
            obs = self.get(data.get("observation_key"), "observation")
            p = self.get(obs.payload["point_key"], "point")
            if (
                p.payload["state"] != "installed"
                or obs.payload["quality"] != "good"
                or obs.payload["value"] is None
                or obs.payload["series_id"] != p.payload["series_id"]
            ):
                raise ProjectError("Select a good nonmissing observation in the current series")
            required(data, ("version", "source", "stability_assumption"))
            data.update(
                point_key=p.key,
                series_id=p.payload["series_id"],
                observation_revision=obs.revision,
                timestamp=obs.payload["timestamp"],
                value=obs.payload["value"],
                unit=canonical_unit(p.payload),
            )
            deps = {obs.key: obs.revision, p.key: p.revision}
            if old and old.payload["version"] == data["version"]:
                raise ProjectError("Baseline revisions require a new version label")
        elif kind == "threshold":
            required(
                data,
                (
                    "version",
                    "metric",
                    "unit",
                    "direction",
                    "value",
                    "time_window",
                    "source",
                    "responsible_engineer",
                    "response",
                    "level",
                ),
            )
            if (
                data["metric"] not in {"reading", "change", "rate", "differential"}
                or data["direction"] not in {"greater", "less", "absolute_greater"}
                or type(data.get("inclusive")) is not bool
            ):
                raise ProjectError("Explicit supported metric/direction/boundary required")
            if data["level"] not in {"alert", "action"}:
                raise ProjectError("Explicit alert/action level required")
            if data["direction"] == "absolute_greater" and number(data["value"]) < 0:
                raise ProjectError("Absolute threshold must be nonnegative")
            number(data["value"])
            window = {
                "reading": "instant",
                "change": "selected_baseline",
                "rate": "consecutive_good_interval",
                "differential": "exact_epoch",
            }[data["metric"]]
            if data["time_window"] != window:
                raise ProjectError("Explicit supported time window required: " + window)
            keys = data.get("point_keys", [])
            if len(keys) != (2 if data["metric"] == "differential" else 1) or len(set(keys)) != len(
                keys
            ):
                raise ProjectError("Select one point, or two distinct differential points")
            for k in keys:
                p = self.get(k, "point")
                deps[k] = p.revision
                expected_unit = canonical_unit(p.payload) + (
                    "/day" if data["metric"] == "rate" else ""
                )
                if data["unit"] != expected_unit:
                    raise ProjectError(
                        "Threshold must use explicit canonical unit " + expected_unit
                    )
            if data["metric"] != "reading":
                bkeys = data.get("baseline_keys", [])
                if len(bkeys) != len(keys):
                    raise ProjectError("Exact selected baseline(s) required")
                for point_key, bkey in zip(keys, bkeys, strict=True):
                    b = self.get(bkey, "baseline")
                    if b.payload["point_key"] != point_key or b.freshness != "current":
                        raise ProjectError("Threshold baseline is incompatible or stale")
                    deps[bkey] = b.revision
            if old and old.payload["version"] == data["version"]:
                raise ProjectError("Threshold edits require a new version label and new review")
        elif kind == "configuration":
            if type(data.get("automatic")) is not bool or number(data.get("interval_minutes")) < 1:
                raise ProjectError("Explicit automatic flag and interval >=1 minute required")
            required(data, ("version", "purpose"))
            for k in data.get("baseline_keys", []):
                r = self.get(k, "baseline")
                deps[k] = r.revision
            for k in data.get("threshold_keys", []):
                r = self.get(k, "threshold")
                deps[k] = r.revision
            for pair in data.get("comparisons", []):
                for k in (pair["a"], pair["b"]):
                    r = self.get(k, "point")
                    deps[k] = r.revision
            if old and old.payload["version"] == data["version"]:
                raise ProjectError("Processing configuration edits require a new version")
        else:
            raise ProjectError("Unsupported editable monitoring record")
        data["dependencies"] = deps
        return data

    def save(self, kind, payload, author, key=None, revision=0):
        try:
            data = self._prepare(kind, payload, key)
        except (ValueError, KeyError, TypeError) as error:
            raise ProjectError(str(error)) from None
        key = key or "monitor:" + kind + ":" + str(uuid4())
        return self.repository.monitor_write([(key, kind, data, revision)], author)[0]

    def change_series(
        self,
        point_key,
        revision,
        event_type,
        effective_at,
        reason,
        changes,
        author,
        attachment_ids=(),
    ):
        if (
            event_type not in {"instrument_replacement", "recalibration", "reference_change"}
            or not reason.strip()
        ):
            raise ProjectError("Explicit instrument/reference event and reason required")
        p = self.get(point_key, "point")
        if p.revision != revision:
            raise ProjectError("Reload the current point revision")
        timestamp(effective_at)
        if any(
            timestamp(o.payload["timestamp"]) >= timestamp(effective_at)
            for o in self.records("observation")
            if o.payload["point_key"] == point_key
            and o.payload["series_id"] == p.payload["series_id"]
        ):
            raise ProjectError("Change event must follow existing readings in the previous series")
        data = dict(
            p.payload,
            **changes,
            series_id=str(uuid4()),
            series_started_at=effective_at,
            revision_reason=reason,
        )
        if data["point_id"] != p.payload["point_id"]:
            raise ProjectError("Point ID cannot change during replacement")
        point_valid(data)
        self.evidence(data)
        event = dict(
            event_type=event_type,
            effective_at=effective_at,
            reason=reason,
            old_series=p.payload["series_id"],
            new_series=data["series_id"],
            point_key=point_key,
            attachment_ids=list(attachment_ids),
            old_point=p.payload,
            new_point=data,
            dependencies={},
        )
        self.evidence(event)
        return self.repository.monitor_write(
            [
                (point_key, "point", data, revision),
                ("monitor:series_event:" + str(uuid4()), "series_event", event, 0),
            ],
            author,
        )

    def review(self, key, revision, target, author, reason):
        r = self.get(key, "threshold")
        if r.revision != revision:
            raise ProjectError("Reload threshold before review")
        try:
            require_transition(r.review, target, author, reason)
        except ValueError as error:
            raise ProjectError(str(error)) from None
        d = r.payload
        if target != "superseded":
            if r.freshness != "current":
                raise ProjectError("Stale thresholds require a new configuration revision")
            if target == "checked" and author == d.get("submitted_by"):
                raise ProjectError("Different attributed checker required")
            if target == "approved" and (
                author != d["responsible_engineer"]
                or not d.get("attachment_ids")
                or not d.get("checked_by")
            ):
                raise ProjectError(
                    "Responsible engineer, checked disposition and review evidence required"
                )
        if target == "submitted":
            d["submitted_by"] = author
        if target == "checked":
            d["checked_by"] = author
        d.update(review_reason=reason, revision_reason=reason, reviewed_by=author)
        self.evidence(d)
        return self.repository.monitor_write(
            [(key, "threshold", d, revision)], author, review=target
        )[0]

    def evaluate(
        self,
        as_of,
        baseline_keys,
        threshold_keys,
        comparisons,
        author,
        cancelled=lambda: False,
        configuration=None,
    ):
        timestamp(as_of)
        gate = execution_gate(self.repository, [METHOD])
        selected = (
            list(self.records("point"))
            + list(self.records("observation"))
            + list(self.records("series_event"))
        )
        baselines = {}
        for key in baseline_keys:
            b = self.get(key, "baseline")
            if b.freshness != "current" or b.payload["point_key"] in baselines:
                raise ProjectError("Select exactly one current baseline per point")
            obs = self.get(b.payload["observation_key"], "observation")
            if obs.revision != b.payload["observation_revision"] or timestamp(
                b.payload["timestamp"]
            ) > timestamp(as_of):
                raise ProjectError(
                    "Baseline reading changed or lies after processing time; reselect explicitly"
                )
            baselines[b.payload["point_key"]] = dict(b.payload, key=b.key, revision=b.revision)
            selected.append(b)
        thresholds = []
        for key in threshold_keys:
            t = self.get(key, "threshold")
            if t.freshness != "current" or t.review == "superseded":
                raise ProjectError("Select current nonsuperseded threshold revisions")
            for bk in t.payload.get("baseline_keys", []):
                b = self.get(bk, "baseline")
                if (
                    baselines.get(b.payload["point_key"], {}).get("key") != bk
                    or t.payload["dependencies"].get(bk) != b.revision
                ):
                    raise ProjectError(
                        "Processing baseline differs from threshold basis; "
                        "revise threshold explicitly"
                    )
            thresholds.append(dict(t.payload, key=t.key, revision=t.revision, review=t.review))
            selected.append(t)
        model = dict(
            series_events=[
                dict(r.payload, key=r.key, revision=r.revision)
                for r in selected
                if r.kind == "monitor:series_event"
            ],
            as_of=as_of,
            points={
                r.key: dict(r.payload, key=r.key, revision=r.revision)
                for r in selected
                if r.kind == "monitor:point"
            },
            observations=[
                dict(r.payload, key=r.key, revision=r.revision)
                for r in selected
                if r.kind == "monitor:observation"
            ],
            baselines=baselines,
            thresholds=thresholds,
            comparisons=copy.deepcopy(comparisons),
        )
        if cancelled():
            raise OperationCancelled("Monitoring processing cancelled")
        try:
            result = process(model)
        except (ValueError, KeyError) as error:
            raise ProjectError(str(error)) from None
        events = []
        for candidate in result["event_candidates"]:
            identity = ActivitySnapshot.capture(dict(method=METHOD, candidate=candidate)).sha256
            events.append(
                (
                    "monitor:event:" + identity,
                    "event",
                    dict(candidate, status="open", history=[], identity=identity, dependencies={}),
                    0,
                )
            )
        deps = {r.key: r.revision for r in selected}
        if configuration:
            deps[configuration.key] = configuration.revision
        deps["project"] = self.repository.read_record("project").revision
        data = dict(
            operation="monitoring_processing_and_threshold_evaluation",
            build_id=self.repository.validation_reviews().build_id,
            input=model,
            result=result,
            dependencies=deps,
            execution_gate=gate,
            processed_at=datetime.now(UTC).isoformat(),
            event_keys=[e[0] for e in events],
        )
        run_key = "monitor:run:" + str(uuid4())
        return self.repository.monitor_commit((run_key, "run", data, 0), events, author, cancelled)

    def evaluate_configuration(self, key, as_of, author, cancelled=lambda: False):
        r = self.get(key, "configuration")
        if r.freshness != "current":
            raise ProjectError(
                "Processing configuration is stale; "
                "explicitly revise after baseline/threshold changes"
            )
        d = r.payload
        return self.evaluate(
            as_of,
            d.get("baseline_keys", []),
            d.get("threshold_keys", []),
            d.get("comparisons", []),
            author,
            cancelled,
            r,
        )

    def automatic_due(self, as_of):
        configurations = self.records("configuration")
        if not configurations:
            return None
        r = max(configurations, key=lambda r: r.updated_at)
        if not r.payload["automatic"]:
            return None
        runs = [v for v in self.records("run") if r.key in v.payload["dependencies"]]
        if (
            not runs
            or (
                timestamp(as_of)
                - timestamp(max(runs, key=lambda v: v.created_at).payload["processed_at"])
            ).total_seconds()
            >= number(r.payload["interval_minutes"]) * 60
        ):
            return r.key
        return None

    def respond(self, event_key, revision, action, reason, disposition, author, attachment_ids=()):
        event = self.get(event_key, "event")
        if event.revision != revision:
            raise ProjectError("Reload event before response")
        allowed = {
            "open": {"acknowledge", "investigate"},
            "acknowledged": {"investigate"},
            "investigating": {"disposition"},
            "disposition_recorded": {"investigate", "close"},
            "closed": set(),
        }
        data = event.payload
        if action not in allowed[data["status"]] or not reason.strip():
            raise ProjectError("Explicit allowed event response and reason required")
        if action in {"disposition", "close"} and not disposition.strip():
            raise ProjectError("Attributed engineering disposition required")
        if action == "close":
            p = self.get(data["point_key"], "point")
            authority = (
                data["assessment"]
                .get("threshold", {})
                .get("responsible_engineer", p.payload["responsible_person"])
            )
            if author != authority or not attachment_ids:
                raise ProjectError("Responsible person and evidence required for explicit closure")
        evidence = dict(attachment_ids=list(attachment_ids))
        self.evidence(evidence)
        data["history"].append(
            dict(
                action=action,
                reason=reason,
                disposition=disposition,
                author=author,
                timestamp=datetime.now(UTC).isoformat(),
                **evidence,
            )
        )
        data.update(
            status={
                "acknowledge": "acknowledged",
                "investigate": "investigating",
                "disposition": "disposition_recorded",
                "close": "closed",
            }[action],
            revision_reason=reason,
        )
        data["attachment_ids"] = list(set(data.get("attachment_ids", []) + list(attachment_ids)))
        return self.repository.monitor_write([(event.key, "event", data, revision)], author)[0]

    def start_import(self, path, author, cancelled=lambda: False):
        d = dict(
            operation="monitoring_import_attempt",
            filename=path.name,
            source_sha256=None,
            attachment_ids=[],
            tables={},
            findings=[],
            state="selected",
            template_version="external/unidentified",
            mapping_version="monitoring-map-1",
            dependencies={},
        )
        try:
            a = self.repository.add_attachment(path, author, cancelled)
            d.update(source_sha256=a["sha256"], attachment_ids=[a["attachment_id"]])
            d["tables"] = self.files.read(
                self.repository.attachment_path(a["attachment_id"]),
                path.name,
                cancelled,
                lambda *_: None,
            )
        except Exception as error:
            d.update(
                state="cancelled" if isinstance(error, OperationCancelled) else "failed",
                findings=[str(error)],
            )
        return self.repository.monitor_write(
            [("monitor:import:" + str(uuid4()), "import", d, 0)], author
        )[0]

    def validate_import(self, key, revision, sheet, mapping, confirmed, exclusions, author):
        if not isinstance(mapping, dict) or not isinstance(exclusions, dict):
            raise ProjectError("Column mappings and explicit row exclusions must be JSON objects")
        r = self.get(key, "import")
        if r.revision != revision or r.payload["state"] == "committed":
            raise ProjectError("Reload an uncommitted import attempt")
        d = r.payload
        table = d["tables"].get(sheet)
        if not table or table.get("error") or not table.get("rows"):
            raise ProjectError("Select a nonempty data sheet")
        if set(mapping) - set(FIELDS) or any(v not in table["headers"] for v in mapping.values()):
            raise ProjectError("Mapping must reference explicit columns in this sheet")
        points = {r.payload["point_id"]: r for r in self.records("point")}
        seen, rows, dependencies = set(), [], {}
        valid_numbers = {str(row["row"]) for row in table["rows"]}
        if set(exclusions) - valid_numbers or any(not str(v).strip() for v in exclusions.values()):
            raise ProjectError("Exclusions require a real row number and explicit reason")
        for row in table["rows"]:
            values = {k: row["values"].get(v, "") for k, v in mapping.items()}
            findings = list(row["errors"])
            try:
                if not confirmed:
                    raise ValueError(
                        "Explicit timestamp offsets, dot decimals, units "
                        "and datum confirmation required"
                    )
                p = points.get(values.get("point_id"))
                if not p:
                    raise ValueError("Unknown monitoring point ID")
                values["point_key"] = p.key
                values["attachment_ids"] = [
                    i for i in values.get("attachment_ids", "").split(";") if i
                ]
                values["attachment_ids"] = list(
                    dict.fromkeys(values["attachment_ids"] + d["attachment_ids"])
                )
                values["lineage"] = dict(
                    file=d["filename"],
                    sha256=d["source_sha256"],
                    sheet=sheet,
                    row=row["row"],
                    batch=key,
                    mapping=mapping,
                    original=row["values"],
                )
                values = self._prepare("observation", values)
                identity = (p.key, values["series_id"], timestamp(values["timestamp"]))
                if identity in seen:
                    raise ValueError("Duplicate point/series/UTC timestamp within file")
                if str(row["row"]) not in exclusions:
                    seen.add(identity)
                    dependencies[p.key] = p.revision
            except (ValueError, ProjectError, KeyError, TypeError) as error:
                findings.append(str(error))
            rows.append(
                dict(
                    row=row["row"],
                    original=row["values"],
                    normalized=values,
                    findings=findings,
                    excluded=str(row["row"]) in exclusions,
                    exclusion_reason=exclusions.get(str(row["row"]), ""),
                )
            )
        d.update(
            sheet=sheet,
            mapping=mapping,
            confirmed=confirmed,
            rows=rows,
            dependencies=dependencies,
            exclusions=exclusions,
            template_version=table.get("template_version", "external/unidentified"),
            state="validated",
            findings=[
                f"row {r['row']}: {f}" for r in rows if not r["excluded"] for f in r["findings"]
            ],
            revision_reason="Explicit import validation/resolution",
        )
        return self.repository.monitor_write([(key, "import", d, revision)], author)[0]

    def commit_import(self, key, revision, author, cancelled=lambda: False):
        r = self.get(key, "import")
        d = r.payload
        if r.revision != revision or d["state"] != "validated" or d["findings"]:
            raise ProjectError("Validate and explicitly resolve every row before committing")
        entries = []
        for row in d["rows"]:
            if not row["excluded"]:
                values = self._prepare("observation", row["normalized"])
                entries.append(("monitor:observation:" + str(uuid4()), "observation", values, 0))
        if not entries:
            raise ProjectError("No included valid observations; exclusions remain reportable")
        d.update(
            state="committed",
            operation="monitoring_import_completion",
            included=len(entries),
            excluded=sum(r["excluded"] for r in d["rows"]),
            revision_reason="Confirmed transactional import",
        )
        entries.append((key, "import", d, revision))
        try:
            return self.repository.monitor_write(entries, author, cancelled)[-1]
        except OperationCancelled:
            self.cancel_import(key, revision, author)
            raise

    def cancel_import(self, key, revision, author):
        r = self.get(key, "import")
        if r.payload["state"] == "committed":
            raise ProjectError("Committed imports cannot be cancelled")
        d = dict(r.payload, state="cancelled", revision_reason="User cancelled import")
        return self.repository.monitor_write([(key, "import", d, revision)], author)[0]
