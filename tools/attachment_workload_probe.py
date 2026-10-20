"""One GiB of synthetic attachment bytes, streamed through backup and restore."""

import json
import shutil
import sys
import time
import tracemalloc
from pathlib import Path

from geopy_lepro.infrastructure.persistence.projects import LocalProjectGateway
from geopy_lepro.infrastructure.reporting import create_report_service


def run(out):
    if shutil.disk_usage(out).free < 3 * 1024**3:
        raise RuntimeError("Need at least3GiB free for this bounded synthetic test")
    gateway = LocalProjectGateway(out / "settings", create_report_service())
    session = gateway.open(out / "SYN-performance.ngfproj", "SYN stream test")
    results = dict(
        status="running",
        scope="compressible synthetic bytes; not site evidence",
        attachments=[],
        clean_machine="NOT PERFORMED",
    )
    tracemalloc.start()
    try:
        for label in ("A", "B"):
            path = (out / ("SYNTHETIC-512MiB-" + label + ".bin")).resolve()
            assert path.parent == out.resolve()
            block = (("SYNTHETIC-" + label + "-").encode() * 100000)[: 1024**2]
            start = time.perf_counter()
            with path.open("xb") as stream:
                for _ in range(512):
                    stream.write(block)
            attached = session.add_attachment(path, "SYN stream test")
            assert attached["size"] == 512 * 1024**2
            results["attachments"].append(
                dict(
                    id=attached["attachment_id"],
                    sha256=attached["sha256"],
                    bytes=attached["size"],
                    create_attach_seconds=time.perf_counter() - start,
                )
            )
            # Only this explicitly generated source is removed; immutable originals
            # remain in project objects and the verified package.
            path.unlink()
        start = time.perf_counter()
        archive = session.backup(out / "SYN-1GiB-backup.ngfpack")
        results["backup_seconds"] = time.perf_counter() - start
        start = time.perf_counter()
        restored = gateway.restore(archive, out / "SYN-1GiB-restored.ngfproj", "SYN stream test")
        results["restore_seconds"] = time.perf_counter() - start
        results["peak_traced_python_bytes"] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        copied = gateway.open(restored, "SYN stream verification")
        try:
            originals = {a["attachment_id"]: a for a in copied.attachments()}
            assert all(originals[a["id"]]["sha256"] == a["sha256"] for a in results["attachments"])
            assert len(copied.static_tests().records("setup")) == 50
            assert len(copied.list_imported()) == 22100
        finally:
            copied.close()
        results.update(
            status="passed",
            total_attachment_bytes=1024**3,
            memory_scope="tracemalloc Python allocations; not total native process RAM",
        )
    finally:
        session.close()
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        (out / "attachment-workload.json").write_text(json.dumps(results, indent=2), "utf-8")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
