"""Compare archived code to source without executing packaged application modules."""

import argparse
import hashlib
import json
import types
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader


def normalized(code):
    return code.replace(
        co_filename="",
        co_consts=tuple(
            normalized(c) if isinstance(c, types.CodeType) else c for c in code.co_consts
        ),
    )


def verify(executable, source, output):
    pyz = CArchiveReader(str(executable)).open_embedded_archive("PYZ.pyz")
    results = []
    for path in source.rglob("*.py"):
        module = ".".join(path.with_suffix("").relative_to(source.parent).parts)
        if module.endswith(".__init__"):
            module = module[:-9]
        if module not in pyz.toc:
            continue
        expected = compile(path.read_bytes(), str(path), "exec", optimize=0)
        actual = pyz.extract(module)
        results.append(
            dict(
                module=module,
                match=normalized(expected) == normalized(actual),
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        )
    output.write_text(
        json.dumps(
            dict(
                executable=str(executable.resolve()),
                executable_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
                modules=results,
            ),
            indent=2,
        ),
        "utf-8",
    )
    assert results and all(r["match"] for r in results), "Frozen source mismatch; rebuild"
    print(f"{len(results)} frozen modules match current source")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify(args.executable, args.source, args.output)
