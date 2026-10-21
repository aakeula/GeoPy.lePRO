"""Read-only source review and approved upload inventory; never print secret values."""

import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/source-audit"
patterns = {
    "private-key": r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----",
    "github-token": r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
    "openai-key": r"\bsk-(?:proj-|svcacct-|org-)?[A-Za-z0-9_-]{24,}",
    "aws-access-key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "credential-url": r"https?://[^\s/:@]+:[^\s/@]+@",
    "credential-assignment": (
        r"""(?i)(?:api_?key|access_?token|refresh_?token|client_secret|password)"""
        r"""\s*[:=]\s*["'][^"'\r\n]{6,}["']"""
    ),
}
compiled = {name: re.compile(p) for name, p in patterns.items()}
safe_suffixes = {
    ".py",
    ".md",
    ".json",
    ".csv",
    ".mjs",
    ".toml",
    ".lock",
    ".txt",
    ".ps1",
    ".spec",
    ".iss",
    ".xlsx",
    ".ico",
    ".png",
}
allowed_roots = {"src", "tests", "docs", "document", "examples", "packaging", "tools"}
allowed_top = {
    ".gitignore",
    ".gitattributes",
    ".python-version",
    "AGENTS.md",
    "README.md",
    "THIRD_PARTY_NOTICES.md",
    "pyproject.toml",
    "requirements.lock",
}


def paths(*args):
    p = subprocess.run(["git", "ls-files", *args, "-z"], cwd=ROOT, check=True, capture_output=True)
    return [s.decode("utf-8") for s in p.stdout.split(b"\0") if s]


def audit():
    OUT.mkdir(parents=True, exist_ok=True)
    tracked = paths("--cached")
    candidates = sorted(set(tracked + paths("--others", "--exclude-standard")))
    findings = []
    inventory = []
    for name in candidates:
        p = ROOT / name
        if p.is_symlink():
            findings.append(dict(file=name, rule="symlink-needs-review"))
            continue
        if name not in allowed_top and Path(name).parts[0] not in allowed_roots:
            findings.append(dict(file=name, rule="unexpected-source-root"))
        if p.suffix not in safe_suffixes and name not in allowed_top:
            findings.append(dict(file=name, rule="unexpected-file-type"))
        data = p.read_bytes()
        if len(data) > 10 * 1024 * 1024:
            findings.append(dict(file=name, rule="large-file"))
        sources = []
        if p.suffix == ".xlsx":
            with zipfile.ZipFile(io.BytesIO(data)) as book:
                for member in book.namelist():
                    if "vbaProject" in member or "externalLinks/" in member:
                        findings.append(
                            dict(file=name, rule="spreadsheet-active-or-external-content")
                        )
                    if member.endswith(".xml"):
                        sources.append((member, book.read(member).decode("utf-8")))
        elif p.suffix not in {".ico", ".png"}:
            try:
                sources = [("", data.decode("utf-8-sig"))]
            except UnicodeDecodeError:
                findings.append(dict(file=name, rule="unexpected-binary-text"))
        for part, content in sources:
            for rule, pattern in compiled.items():
                for hit in pattern.finditer(content):
                    findings.append(
                        dict(
                            file=name,
                            part=part,
                            rule=rule,
                            line=content[: hit.start()].count("\n") + 1,
                        )
                    )
        inventory.append(
            dict(
                path=name,
                size=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
                tracked=name in tracked,
            )
        )
    report = dict(
        root=str(ROOT),
        tracked_count=len(tracked),
        candidate_count=len(candidates),
        total_bytes=sum(i["size"] for i in inventory),
        by_root=dict(Counter(Path(i["path"]).parts[0] for i in inventory)),
        by_extension=dict(Counter(Path(i["path"]).suffix for i in inventory)),
        findings=findings,
        files=inventory,
    )
    (OUT / "source-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (OUT / "reviewed-paths.nul").write_bytes(
        b"".join(i["path"].encode("utf-8") + b"\0" for i in inventory)
    )
    print(json.dumps({k: v for k, v in report.items() if k != "files"}, indent=2))
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(audit())
