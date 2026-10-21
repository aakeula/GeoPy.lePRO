"""Run real synthetic journeys in isolated application processes, source or frozen.

Every process must exit successfully AND publish matching current evidence. No
engineering approval or clean-machine result can be inferred by this runner.
"""

import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

from geopy_lepro import __version__

PROOFS = {
    "self": "self-test.json",
    "release": "release-test.json",
    "import": "import-test.json",
    "validation": "proof.json",
    "settlement": "settlement-proof.json",
    "pit": "pit-proof.json",
    "group": "group-proof.json",
    "structural": "structural-proof.json",
    "monitoring": "monitoring-proof.json",
    "quality": "quality-test.json",
}


def accepted(result, version, frozen):
    return (
        result.get("status") == "passed"
        and result.get("version") == version
        and result.get("frozen") is frozen
    )


def run(output, executable=None, selected=None):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    command = [str(executable.resolve())] if executable else [sys.executable, "-m", "geopy_lepro"]
    evidence = dict(
        version=__version__,
        command=command,
        platform=platform.platform(),
        classification="DEMONSTRATION/DEVELOPMENT",
        clean_windows="NOT PERFORMED",
        engineering_acceptance="PENDING",
        journeys=[],
        status="running",
    )
    failed = False
    for name in selected or PROOFS:
        destination = output / name
        start = time.perf_counter()
        with (output / (name + ".log")).open("w", encoding="utf-8") as log:
            try:
                process = subprocess.run(
                    command + ["--" + name + "-test", str(destination)],
                    stdout=log,
                    stderr=log,
                    timeout=600,
                    check=False,
                )
                result = json.loads((destination / PROOFS[name]).read_text("utf-8"))
                passed = process.returncode == 0 and accepted(result, __version__, bool(executable))
                item = dict(
                    journey=name,
                    exit_code=process.returncode,
                    passed=passed,
                    evidence=str(destination / PROOFS[name]),
                )
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                item = dict(journey=name, passed=False, error=str(exc))
        item["seconds"] = round(time.perf_counter() - start, 3)
        evidence["journeys"].append(item)
        failed |= not item["passed"]
        evidence["status"] = "failed" if failed else "running"
        (output / "qualification.json").write_text(json.dumps(evidence, indent=2), "utf-8")
        print(json.dumps(item), flush=True)
    evidence["status"] = "failed" if failed else "passed software journeys only"
    (output / "qualification.json").write_text(json.dumps(evidence, indent=2), "utf-8")
    return int(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--journey", choices=PROOFS, action="append")
    args = parser.parse_args()
    raise SystemExit(run(args.output, args.executable, args.journey))
