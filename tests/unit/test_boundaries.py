"""Guard architectural dependency direction across all current/future modules."""

import ast
import importlib.util
from pathlib import Path

import pytest

SOURCE_ROOT = Path(__file__).resolve().parents[2] / "src"
PACKAGE_ROOT = SOURCE_ROOT / "geopy_lepro"
EXTERNAL_ADAPTERS = (
    "PySide6",
    "PySide2",
    "PyQt5",
    "PyQt6",
    "sqlalchemy",
    "sqlite3",
    "alembic",
    "reportlab",
    "weasyprint",
    "fpdf",
    "pypdf",
)


def _import_targets(path: Path) -> list[str]:
    """Resolve absolute and relative import statements, including package aliases."""
    relative = path.relative_to(SOURCE_ROOT).with_suffix("")
    module_parts = relative.parts[:-1] if relative.name == "__init__" else relative.parts
    package_parts = module_parts if relative.name == "__init__" else module_parts[:-1]
    package = ".".join(package_parts)
    targets = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            targets.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            target = node.module or ""
            if node.level:
                target = importlib.util.resolve_name("." * node.level + target, package)
            targets.append(target)
            targets.extend(f"{target}.{alias.name}" for alias in node.names)
    return targets


@pytest.mark.parametrize("layer", ["domain", "engineering", "application"])
def test_inner_layers_do_not_import_interface_or_storage_adapters(layer: str) -> None:
    forbidden = (*EXTERNAL_ADAPTERS, "geopy_lepro.infrastructure", "geopy_lepro.presentation")
    if layer in {"domain", "engineering"}:
        forbidden += (
            "geopy_lepro.application",
            "geopy_lepro.bootstrap",
            "geopy_lepro.__main__",
            "pathlib",
            "os",
            "shutil",
            "tempfile",
            "glob",
        )
    violations = []
    for path in (PACKAGE_ROOT / layer).rglob("*.py"):
        for target in _import_targets(path):
            if any(target == prefix or target.startswith(prefix + ".") for prefix in forbidden):
                violations.append(f"{path.relative_to(SOURCE_ROOT)} imports {target}")
    assert not violations, "Architectural boundary violations:\n" + "\n".join(violations)
