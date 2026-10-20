"""The composition-root proof drives real widgets, worker callbacks and previews."""

import json
import subprocess
import sys


def test_complete_synthetic_construction_desktop(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "geopy_lepro", "--construction-test", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    evidence = json.loads((tmp_path / "construction-test.json").read_text(encoding="utf-8"))
    assert result.returncode == 0 and evidence["status"] == "passed", (evidence, result.stderr)
    assert {a["format"] for a in evidence["artifacts"]} == {"pdf", "csv", "xlsx", "png", "svg"}
    assert evidence["paired_curve_points"] == 2 and evidence["reopen"] == "passed"
