"""Ground modelling, local review and immutable investigation run orchestration."""

import copy
from uuid import uuid4

from geopy_lepro.application.projects.contracts import (
    OperationCancelled,
    ProjectError,
    ProjectSession,
)
from geopy_lepro.application.validation.service import execution_gate
from geopy_lepro.domain.ground_models import BOUNDARY_KINDS, PARAMETER_CATEGORIES
from geopy_lepro.engineering.geoprobe_py.spt import correct_spt
from geopy_lepro.engineering.geoprobe_py.stress_profiles import stress_profile
from geopy_lepro.engineering.geoprobe_py.units import convert, finite


def model_findings(model, available):
    errors = []
    try:
        if not model.get("name", "").strip() or not model.get("notes", "").strip():
            errors.append("Ground scenario needs a name and interpretation notes")
        if model.get("vertical_datum", "").casefold() in {"", "unresolved", "unknown"}:
            errors.append("Explicit vertical datum is required")
        convert(
            model.get("ground_elevation"), model.get("length_unit"), "length", "ground elevation"
        )
        layers = model.get("layers", [])
        if not 1 <= len(layers) <= 200:
            errors.append("Provide 1-200 layers")
        previous = 0.0
        identifiers = set()
        parameter_ids = set()
        for layer in layers:
            if not layer.get("id") or layer["id"] in identifiers:
                errors.append("Each layer needs a unique ID")
            identifiers.add(layer.get("id"))
            top = convert(layer.get("top"), model.get("length_unit"), "length", "layer top")
            bottom = convert(
                layer.get("bottom"), model.get("length_unit"), "length", "layer bottom"
            )
            if abs(top - previous) > 1e-10 or bottom <= top:
                errors.append(
                    "Layers must start at zero and be ordered/contiguous without overlaps"
                )
            previous = bottom
            if (
                layer.get("boundary_kind") not in BOUNDARY_KINDS
                or not layer.get("boundary_notes", "").strip()
            ):
                errors.append(
                    "Layer boundary needs observed/interpreted/interpolated "
                    "classification and notes"
                )
            if not layer.get("links"):
                errors.append(
                    "Link each layer to recorded borehole/soil/sample/laboratory evidence"
                )
            roles = []
            for parameter in layer.get("parameters", []):
                identifier = parameter.get("id")
                if not identifier or identifier in parameter_ids:
                    errors.append("Parameter records need unique persistent IDs")
                parameter_ids.add(identifier)
                if parameter.get("category") not in PARAMETER_CATEGORIES:
                    errors.append(
                        "Parameter category must remain "
                        "measured/correlated/representative/characteristic/design"
                    )
                for field in ("name", "source", "unit", "uncertainty", "notes"):
                    if not str(parameter.get(field, "")).strip():
                        errors.append(f"Parameter {identifier}: explicit {field} required")
                finite(parameter.get("value"), "parameter value")
                if parameter.get("category") == "correlated" and not parameter.get(
                    "estimate", False
                ):
                    errors.append("A correlated parameter must be explicitly labelled an estimate")
                role = parameter.get("stress_role")
                if role in {"gamma_moist", "gamma_sat"}:
                    gamma = convert(
                        parameter.get("value"), parameter.get("unit"), "unit_weight", role
                    )
                    if gamma <= 0:
                        errors.append("Selected total unit weights must be positive")
                    roles.append(role)
                for link in parameter.get("links", []):
                    if link not in available or available[link].kind not in {
                        "imported:boreholes",
                        "imported:soil_intervals",
                        "imported:samples",
                        "imported:laboratory",
                    }:
                        errors.append(f"Parameter evidence record is missing: {link}")
            if sorted(roles) != ["gamma_moist", "gamma_sat"]:
                errors.append(
                    "Select exactly one moist and one saturated total unit-weight "
                    "parameter per layer"
                )
            for link in layer.get("links", []):
                if link not in available or available[link].kind not in {
                    "imported:boreholes",
                    "imported:soil_intervals",
                    "imported:samples",
                    "imported:laboratory",
                }:
                    errors.append(f"Layer evidence record is missing: {link}")
    except (ValueError, TypeError, KeyError) as exc:
        errors.append(str(exc))
    return errors


class InvestigationService:
    def __init__(self, repository: ProjectSession):
        self.repository = repository

    def records(self, kind=None):
        return tuple(
            r
            for r in self.repository.list_records()
            if r.kind.startswith("ground:") and (kind is None or r.kind == "ground:" + kind)
        )

    def _context(self):
        return {r.key: r for r in self.repository.list_records()}

    def save_model(self, key, payload, expected_revision, author):
        model = copy.deepcopy(payload)
        available = self._context()
        findings = model_findings(model, available)
        dependencies = {"design_basis": available["design_basis"].revision}
        for layer in model.get("layers", []):
            links = list(layer.get("links", []))
            links += [link for p in layer.get("parameters", []) for link in p.get("links", [])]
            for link in links:
                if link in available:
                    dependencies[link] = available[link].revision
        model.update(findings=findings, dependencies=dependencies)
        return self.repository.workflow_save(
            key or "ground:model:" + str(uuid4()), "model", model, expected_revision, author
        )

    def save_water(self, key, payload, expected_revision, author):
        water = copy.deepcopy(payload)
        available = self._context()
        findings = []
        model = available.get(water.get("model_key"))
        if not model or model.kind != "ground:model":
            findings.append("Choose an existing ground-model scenario")
        if not water.get("name", "").strip():
            findings.append("Groundwater scenario needs an explicit name")
        if water.get("model") not in {"hydrostatic", "perched", "artesian", "nonhydrostatic"}:
            findings.append("Specify groundwater condition explicitly")
        if not water.get("assumption", "").strip() or not water.get("source", "").strip():
            findings.append("Scenario interpretation and water-unit-weight source are required")
        try:
            depth = convert(water.get("depth"), water.get("length_unit"), "length", "water depth")
            gamma = convert(
                water.get("unit_weight"),
                water.get("unit_weight_unit"),
                "unit_weight",
                "water unit weight",
            )
            if gamma <= 0:
                findings.append("Water unit weight must be positive")
            if water.get("model") == "hydrostatic" and depth < 0:
                findings.append("Above-ground water is not supported by the hydrostatic profile")
            if model:
                ground = convert(
                    model.payload.get("ground_elevation"),
                    model.payload.get("length_unit"),
                    "length",
                    "ground elevation",
                )
                reference = convert(
                    water.get("reference_ground_elevation"),
                    water.get("length_unit"),
                    "length",
                    "water reference",
                )
                if abs(ground - reference) > 1e-10 or water.get(
                    "vertical_datum"
                ) != model.payload.get("vertical_datum"):
                    findings.append(
                        "Groundwater reference ground level/datum must match the selected "
                        "ground model"
                    )
        except ValueError as exc:
            findings.append(str(exc))
        if not water.get("observation_links") and not water.get("design_basis", "").strip():
            findings.append(
                "Link dated observations or record an explicit independent design-scenario basis"
            )
        dependencies = {"design_basis": available["design_basis"].revision}
        if model:
            dependencies[model.key] = model.revision
        for link in water.get("observation_links", []):
            observation = available.get(link)
            if not observation or observation.kind != "imported:groundwater":
                findings.append(f"Missing groundwater observation: {link}")
            else:
                dependencies[link] = observation.revision
        water.update(findings=findings, dependencies=dependencies)
        return self.repository.workflow_save(
            key or "ground:water:" + str(uuid4()), "water", water, expected_revision, author
        )

    def review(self, key, expected_revision, target, author, reason):
        return self.repository.workflow_review(key, expected_revision, target, author, reason)

    def _synthetic_gate(self, methods):
        execution_gate(self.repository, methods)

    def run_spt(self, keys, configuration, author, cancelled=lambda: False):
        self._synthetic_gate(
            ["spt-explicit-v1"]
            + (["spt-cn-sand-sqrt-v1"] if configuration.get("overburden") else [])
        )
        context = self._context()
        sources = [context[key] for key in keys if key in context]
        request = copy.deepcopy(configuration)
        rows = [r.payload["values"] for r in sources]
        rows.sort(key=lambda r: float(r.get("increment") or 0))
        request["increments"] = rows
        dependencies = {r.key: r.revision for r in sources}
        dependencies["design_basis"] = context["design_basis"].revision
        if cancelled():
            raise OperationCancelled("SPT correction cancelled before calculation")
        result = correct_spt(request)
        if (
            len(sources) != len(keys)
            or any(r.kind != "imported:spt" for r in sources)
            or len({(r.get("borehole_id"), r.get("test_id"), r.get("depth")) for r in rows}) != 1
        ):
            result.update(
                status="incomplete",
                raw_n=None,
                n60=None,
                n1_60=None,
                diagnostics=["Select records from exactly one complete borehole/test/depth"],
            )
        if rows:
            result["rows"] = [
                {
                    "depth_m": finite(rows[0].get("depth"), "SPT depth"),
                    "raw_n": result["raw_n"],
                    "n60": result["n60"],
                    "n1_60": result["n1_60"],
                }
            ]
        raw_evidence = [r.payload for r in sources]
        details = {
            "operation": "spt_correction",
            "result": result,
            "input": request,
            "source_evidence": raw_evidence,
            "dependencies": dependencies,
            "label": "SYNTHETIC VERIFICATION ONLY · PRELIMINARY · Not engineering validated",
        }
        return self.repository.commit_investigation_run(details, author, cancelled)

    def run_spt_profile(self, keys, configuration, author, cancelled=lambda: False):
        """One explicit configuration across selected tests; evidence and steps remain per test."""
        self._synthetic_gate(
            ["spt-explicit-v1"]
            + (["spt-cn-sand-sqrt-v1"] if configuration.get("overburden") else [])
        )
        context = self._context()
        sources = [
            context[key] for key in keys if key in context and context[key].kind == "imported:spt"
        ]
        groups = {}
        for record in sources:
            values = record.payload["values"]
            groups.setdefault(
                (values["borehole_id"], values["test_id"], values["depth"]), []
            ).append(values)
        tests = []
        for group, rows in sorted(
            groups.items(), key=lambda item: (item[0][0], float(item[0][2]), item[0][1])
        ):
            if cancelled():
                raise OperationCancelled("SPT profile cancelled; no partial result saved")
            request = dict(
                configuration, increments=sorted(rows, key=lambda row: float(row["increment"]))
            )
            normalization_ambiguous = (
                configuration.get("overburden") is not None and len(groups) > 1
            )
            if normalization_ambiguous:
                request.pop("overburden", None)
            computed = correct_spt(request)
            if normalization_ambiguous:
                computed["status"] = "incomplete"
                computed["diagnostics"].append(
                    "Normalization needs test-specific effective stress: select one test"
                )
            tests.append(
                {
                    "borehole": group[0],
                    "test": group[1],
                    "depth_m": float(group[2]),
                    "result": computed,
                }
            )
        result = {
            "method": "spt-explicit-v1",
            "method_version": "1",
            "status": "succeeded"
            if tests
            and len(sources) == len(keys)
            and all(t["result"]["status"] == "succeeded" for t in tests)
            else "incomplete",
            "tests": tests,
            "rows": [
                {
                    "depth_m": t["depth_m"],
                    "raw_n": t["result"]["raw_n"],
                    "n60": t["result"]["n60"],
                    "n1_60": t["result"]["n1_60"],
                }
                for t in tests
            ],
            "equations": tests[0]["result"]["equations"] if tests else [],
            "references": tests[0]["result"]["references"] if tests else [],
            "diagnostics": [f"{t['test']}: {d}" for t in tests for d in t["result"]["diagnostics"]],
            "warnings": [
                (
                    "SYNTHETIC VERIFICATION ONLY. One explicitly confirmed factor "
                    "configuration across the selected tests."
                )
            ],
        }
        deps = {r.key: r.revision for r in sources}
        deps["design_basis"] = context["design_basis"].revision
        details = {
            "operation": "spt_profile",
            "result": result,
            "input": configuration,
            "source_evidence": [r.payload for r in sources],
            "dependencies": deps,
            "scenario": "Recorded SPT profile; no interpolation between boreholes",
            "label": "SYNTHETIC VERIFICATION ONLY · PRELIMINARY",
        }
        return self.repository.commit_investigation_run(details, author, cancelled)

    def run_stress(self, model_key, water_key, depths, author, cancelled=lambda: False):
        self._synthetic_gate(["stress-hydrostatic-1d-v1"])
        context = self._context()
        model_record, water_record = context[model_key], context[water_key]
        model, water = model_record.payload, water_record.payload
        if (
            model_record.kind != "ground:model"
            or water_record.kind != "ground:water"
            or water.get("model_key") != model_key
        ):
            raise ProjectError("Select a matching ground and groundwater scenario")
        dependencies = {
            **model.get("dependencies", {}),
            **water.get("dependencies", {}),
            model_key: model_record.revision,
            water_key: water_record.revision,
        }
        layers = []
        for layer in model.get("layers", []):
            roles = {
                p.get("stress_role"): p for p in layer.get("parameters", []) if p.get("stress_role")
            }
            moist, saturated = roles.get("gamma_moist", {}), roles.get("gamma_sat", {})
            # Convert each explicitly selected parameter independently; kernel owns arithmetic.
            try:
                gamma = convert(moist.get("value"), moist.get("unit"), "unit_weight", "moist gamma")
                gamma_sat = convert(
                    saturated.get("value"), saturated.get("unit"), "unit_weight", "saturated gamma"
                )
            except ValueError:
                gamma, gamma_sat = None, None
            layers.append(
                {
                    "id": layer.get("id"),
                    "top": layer.get("top"),
                    "bottom": layer.get("bottom"),
                    "gamma_moist": gamma,
                    "gamma_sat": gamma_sat,
                    "unit_weight_unit": "kN/m3",
                    "source": moist.get("source", "") + "; " + saturated.get("source", ""),
                }
            )
        approved = model_record.review == water_record.review == "approved"
        fresh = model_record.freshness == water_record.freshness == "current"
        request = {
            "layers": layers,
            "water": water,
            "ground_elevation": model.get("ground_elevation"),
            "vertical_datum": model.get("vertical_datum"),
            "length_unit": model.get("length_unit"),
            "depths": depths,
            "review_state": "approved" if approved else "draft",
            "freshness": "current" if fresh else "stale",
        }
        if cancelled():
            raise OperationCancelled("Stress calculation cancelled before execution")
        result = stress_profile(request)
        details = {
            "operation": "stress_profile",
            "result": result,
            "input": request,
            "model_snapshot": model,
            "water_snapshot": water,
            "dependencies": dependencies,
            "label": "SYNTHETIC VERIFICATION ONLY · PRELIMINARY · Not engineering validated",
            "scenario": model.get("name", "") + " / " + water.get("name", ""),
        }
        return self.repository.commit_investigation_run(details, author, cancelled)

    def borehole_log(self, borehole_key):
        context = self._context()
        borehole = context[borehole_key]
        if borehole.kind != "imported:boreholes":
            raise ProjectError("Choose an imported borehole")
        identifier = borehole.payload["values"]["record_id"].casefold()
        records = [
            r
            for r in context.values()
            if r.kind.startswith("imported:")
            and str(r.payload.get("values", {}).get("borehole_id", "")).casefold() == identifier
        ]
        dependencies = {r.key: r.revision for r in [borehole, *records]}
        rows = [
            {
                "dataset": r.payload["dataset"],
                "uuid": r.record_id,
                "revision": r.revision,
                **r.payload["values"],
            }
            for r in records
        ]
        return {
            "operation": "borehole_log",
            "dependencies": dependencies,
            "borehole": borehole.payload,
            "rows": rows,
            "scenario": (
                "Observed borehole record; boundaries are observations, not interpolated sections"
            ),
            "label": "Recorded observations · Unreviewed / no automatic interpretation",
        }

    def record_borehole_log(self, key, author):
        return self.repository.commit_investigation_run(
            self.borehole_log(key), author, lambda: False
        )
