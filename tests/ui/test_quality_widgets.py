"""Real QA forms, wizard, native charts, report previews and durable evidence."""

import json
import subprocess
import sys


def test_complete_synthetic_quality_desktop(tmp_path):
    completed = subprocess.run(
        [sys.executable, "-m", "geopy_lepro", "--quality-test", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=150,
    )
    evidence = json.loads((tmp_path / "quality-test.json").read_text(encoding="utf-8"))
    assert completed.returncode == 0 and evidence["status"] == "passed", (
        evidence,
        completed.stderr,
    )
    assert {r["format"] for r in evidence["artifacts"]} == {"pdf", "csv", "xlsx", "png", "svg"}
    assert evidence["readiness"] == "incomplete"
    assert evidence["plan_consistency"].startswith("passed")
    assert evidence["reopen"] == evidence["backup_restore"] == "passed"
