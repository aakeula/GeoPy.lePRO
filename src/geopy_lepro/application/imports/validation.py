"""Deterministic record validation and normalization, without I/O or calculations."""

import re
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .schema import DATASETS, LENGTH_FIELDS, entity_key


def number(text, decimal):
    pattern = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)" if decimal == "." else r"[+-]?(?:\d+(?:,\d*)?|,\d+)"
    if not re.fullmatch(pattern, text):
        raise ValueError("Use confirmed decimal separator without thousands separators")
    try:
        value = Decimal(text.replace(",", "."))
        if not value.is_finite():
            raise ValueError("A finite number is required")
        return value
    except InvalidOperation as exc:
        raise ValueError("Invalid number") from exc


def normalized_date(text, order):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return date.fromisoformat(text).isoformat()
    formats = {"DMY": "%d/%m/%Y", "MDY": "%m/%d/%Y"}
    if order not in formats:
        raise ValueError("Ambiguous date: select DMY/MDY explicitly or supply ISO YYYY-MM-DD")
    return datetime.strptime(text, formats[order]).date().isoformat()


def validate(
    table, dataset, config, existing, cancelled=lambda: False, progress=lambda *args: None
):
    """Return every row, including rejected/excluded rows; no silent filtering."""
    from geopy_lepro.application.projects.contracts import OperationCancelled

    schema = DATASETS[dataset]
    mapping = config.get("mapping", {})
    global_errors = []
    if not config.get("references_confirmed"):
        global_errors.append("Explicitly confirm source units and reference interpretation")
    if table.get("error"):
        global_errors.append(table["error"])
    if config.get("decimal") not in {".", ","}:
        global_errors.append("Confirm decimal separator explicitly")
    if config.get("date_order") not in {"ISO", "DMY", "MDY"}:
        global_errors.append("Confirm date format explicitly")
    if any(f.name in LENGTH_FIELDS for f in schema.fields):
        if config.get("length_unit") not in {"m", "mm", "ft"}:
            global_errors.append("Confirm batch length unit: m, mm or ft")
        for ref in ("coordinate_reference", "vertical_datum"):
            if config.get(ref, "").strip().casefold() in {"", "unresolved", "unknown"}:
                global_errors.append(
                    f"Explicit {ref.replace('_', ' ')} is required; no transformation is performed"
                )
    for field in schema.fields:
        if field.required and mapping.get(field.name) not in table["headers"]:
            global_errors.append(f"Map required field: {field.name}")
    used = [value for value in mapping.values() if value]
    if len(used) != len(set(used)):
        global_errors.append("One source column cannot map to multiple fields")
    rows = []
    seen = set()
    decisions = config.get("decisions", {})
    if any(int(row) not in {item["row"] for item in table["rows"]} for row in decisions):
        global_errors.append("Resolution refers to a row outside the selected sheet")
    for index, original in enumerate(table["rows"]):
        if cancelled():
            raise OperationCancelled("Validation cancelled; no data committed")
        decision = decisions.get(str(original["row"]), {})
        raw = original["values"]
        inputs = {f.name: str(raw.get(mapping.get(f.name), "")).strip() for f in schema.fields}
        edits = decision.get("edits", {})
        inputs.update({key: str(value).strip() for key, value in edits.items() if key in inputs})
        errors = list(original.get("errors", []))
        for reference in ("coordinate_reference", "vertical_datum"):
            recorded = raw.get(reference, "").strip()
            if recorded and recorded != config.get(reference):
                errors.append(
                    f"Mixed {reference}: split the batch or correct the source explicitly"
                )
        values = {}
        unit = inputs.get("length_unit") or config.get("length_unit", "")
        if any(f.name in LENGTH_FIELDS for f in schema.fields) and unit not in {"m", "mm", "ft"}:
            errors.append("Unrecognized row length_unit; resolve mixed units explicitly")
        for field in schema.fields:
            value = inputs[field.name]
            try:
                if not value:
                    values[field.name] = None
                    if field.required:
                        raise ValueError("Required value is blank")
                elif field.kind == "id":
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value):
                        raise ValueError(
                            "ID must be 1–80 ASCII letters/digits/._-, starting with letter/digit"
                        )
                    values[field.name] = value
                elif field.kind in {"number", "positive", "integer", "result"}:
                    numeric = number(value, config.get("decimal", "."))
                    if field.kind in {"positive", "integer"} and numeric < 0:
                        raise ValueError("Negative value is not permitted")
                    if field.kind == "integer" and numeric != numeric.to_integral_value():
                        raise ValueError("Whole number required")
                    if field.name in LENGTH_FIELDS and unit in {"m", "mm", "ft"}:
                        numeric *= {
                            "m": Decimal(1),
                            "mm": Decimal("0.001"),
                            "ft": Decimal("0.3048"),
                        }[unit]
                    values[field.name] = str(numeric)
                elif field.kind == "date":
                    values[field.name] = normalized_date(value, config.get("date_order"))
                elif field.kind == "time":
                    values[field.name] = time.fromisoformat(value).isoformat()
                elif field.kind == "status":
                    if value.casefold() not in {"measured", "not_tested", "refusal"}:
                        raise ValueError("Use measured, not_tested or refusal explicitly")
                    values[field.name] = value.casefold()
                else:
                    values[field.name] = value
            except (ValueError, InvalidOperation) as exc:
                errors.append(f"{field.name}: {exc}")
        if "length_unit" in inputs:
            values["length_unit"] = "m"

        def numeric(name, values=values):
            value = values.get(name)
            try:
                return Decimal(value) if value is not None else None
            except InvalidOperation:
                return None

        if all(numeric(name) is not None for name in ("top_depth", "bottom_depth")):
            if numeric("bottom_depth") <= numeric("top_depth"):
                errors.append("bottom_depth must exceed top_depth")
        if dataset == "design_piles":
            if numeric("diameter") is not None and numeric("diameter") <= 0:
                errors.append("diameter must be greater than zero")
            if (
                numeric("toe_level") is not None
                and numeric("level") is not None
                and numeric("toe_level") >= numeric("level")
            ):
                errors.append("toe_level must be below head level")
        if dataset in {"spt", "laboratory", "groundwater"}:
            names = {
                "spt": ("blows", "penetration"),
                "laboratory": ("value",),
                "groundwater": ("depth",),
            }[dataset]
            status = values.get("status")
            if status == "measured" and any(values.get(name) is None for name in names):
                errors.append("Measured status requires recorded numeric values")
            if status == "not_tested" and any(values.get(name) is not None for name in names):
                errors.append("not_tested must have blank measured values, not zero")
            if (
                status == "refusal"
                and dataset == "spt"
                and (
                    any(values.get(name) is None for name in names)
                    or not values.get("refusal_note")
                )
            ):
                errors.append(
                    "Refusal requires actual blows/penetration and refusal_note; no inferred N"
                )
        if dataset == "spt":
            if numeric("increment") is not None and numeric("increment") < 1:
                errors.append("increment must be positive")
            energy, energy_unit = numeric("energy_value"), values.get("energy_unit")
            if energy is not None and (
                energy_unit not in {"percent", "fraction"}
                or energy > (100 if energy_unit == "percent" else 1)
            ):
                errors.append("energy_value requires percent (0–100) or fraction (0–1)")
        if dataset == "laboratory" and values.get("result_unit") not in {
            "%",
            "kPa",
            "MPa",
            "kN/m3",
            "kg/m3",
            "mm",
            "1",
        }:
            errors.append("Unsupported result_unit; resolve explicitly (no inferred test units)")
        if dataset == "groundwater" and values.get("timezone"):
            try:
                ZoneInfo(values["timezone"])
            except (ZoneInfoNotFoundError, ValueError):
                errors.append("Unknown observation timezone")
        identifier = values.get("record_id", "") or ""
        key = entity_key(dataset, identifier)
        current = existing.get(key)
        excluded = bool(decision.get("exclude"))
        if excluded and not decision.get("reason", "").strip():
            errors.append("An exclusion requires a reason")
            excluded = False
        if not excluded:
            if identifier.casefold() in seen:
                errors.append(
                    "Duplicate ID within selected file; exclude or explicitly correct one row"
                )
            seen.add(identifier.casefold())
            if current and decision.get("action") != "revise":
                errors.append(
                    "Existing ID: explicitly choose revision or exclude; no silent overwrite"
                )
        if (edits or (current and decision.get("action") == "revise")) and not decision.get(
            "reason", ""
        ).strip():
            errors.append("Source-value corrections require a reason")
        refs = {}
        if schema.link and values.get(schema.link[0]):
            link_key = entity_key(schema.link[1], values[schema.link[0]])
            linked = existing.get(link_key)
            if not linked:
                errors.append(f"Missing linked {schema.link[1]}: {values[schema.link[0]]}")
            else:
                refs[schema.link[0]] = {
                    "record_id": linked["record_id"],
                    "revision": linked["revision"],
                }
        rows.append(
            {
                "row": original["row"],
                "raw": raw,
                "normalized": values,
                "errors": errors,
                "excluded": excluded,
                "reason": decision.get("reason", ""),
                "edits": edits,
                "key": key,
                "expected_revision": current["revision"] if current else 0,
                "linked_records": refs,
            }
        )
        progress(index + 1, len(table["rows"]))
    # Reject overlapping soil intervals including previously stored intervals.
    if dataset == "soil_intervals":
        intervals = []
        changed = {r["key"] for r in rows if not r["excluded"]}
        for key, record in existing.items():
            if key.startswith("entity:soil_intervals:") and key not in changed:
                intervals.append((None, record["payload"]["values"]))
        intervals += [(row, row["normalized"]) for row in rows if not row["excluded"]]
        groups = {}
        for row, value in intervals:
            if not all(
                value.get(k) is not None for k in ("borehole_id", "top_depth", "bottom_depth")
            ):
                continue
            top, bottom = Decimal(value["top_depth"]), Decimal(value["bottom_depth"])
            if bottom > top:
                groups.setdefault(value["borehole_id"].casefold(), []).append((top, bottom, row))
        for group in groups.values():
            if cancelled():
                raise OperationCancelled("Interval validation cancelled; no records committed")
            group.sort(key=lambda item: (item[0], item[1]))
            previous_bottom = None
            for index, (top, bottom, row) in enumerate(group):
                if cancelled():
                    raise OperationCancelled("Interval validation cancelled; no records committed")
                overlaps = (previous_bottom is not None and previous_bottom > top) or (
                    index + 1 < len(group) and group[index + 1][0] < bottom
                )
                if row is not None and overlaps:
                    row["errors"].append(
                        "Overlapping soil intervals; resolve or exclude explicitly"
                    )
                previous_bottom = (
                    max(previous_bottom, bottom) if previous_bottom is not None else bottom
                )
    included = [r for r in rows if not r["excluded"]]
    ready = bool(included) and not global_errors and not any(r["errors"] for r in included)
    return {
        "rows": rows,
        "errors": global_errors,
        "ready": ready,
        "row_count": len(rows),
        "included_count": len(included),
        "excluded_count": len(rows) - len(included),
        "rejected_count": sum(bool(r["errors"]) and not r["excluded"] for r in rows),
    }
