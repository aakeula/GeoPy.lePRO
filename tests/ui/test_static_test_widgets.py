"""Real native widgets and report previews in an isolated synthetic project."""

import json
import subprocess
import sys


def test_complete_static_desktop(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "geopy_lepro", "--static-test", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=150,
    )
    evidence = json.loads((tmp_path / "static-test.json").read_text(encoding="utf-8"))
    assert result.returncode == 0 and evidence["status"] == "passed", (evidence, result.stderr)
    assert evidence["worker_qt_loaded"] is False and evidence["event_loop_ticks"] > 0
    assert {a["format"] for a in evidence["artifacts"]} == {"pdf", "csv", "xlsx", "png", "svg"}
    assert evidence["backup_restore"] == evidence["reopen"] == "passed"
    assert evidence["interactive_stage_plot"].startswith("passed")
