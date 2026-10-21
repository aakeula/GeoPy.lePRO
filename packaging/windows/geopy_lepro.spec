import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

if sys.platform != "win32":
    raise SystemExit("Build this deployment proof on Windows x64")

# Desktop tool runtimes can put Poppler/other native DLLs on PATH. In particular,
# Poppler's ICU has versioned exports incompatible with Qt's Windows ICU imports.
# Resolve OS libraries against the supported Windows 11 installation instead.
os.environ["PATH"] = os.pathsep.join(
    (str(Path(sys.executable).parent), str(Path(os.environ["SystemRoot"]) / "System32"))
)

root = Path(SPECPATH).resolve().parents[1]
datas = collect_data_files("reportlab")
datas += [(str(root / "src/geopy_lepro/resources/app.ico"), "geopy_lepro/resources")]
datas += [(str(path), "geopy_lepro/resources/images")
          for path in (root / "src/geopy_lepro/resources/images").glob("*.png")]
datas += collect_data_files("tzdata")
datas += [(str(root / "src/geopy_lepro/resources/validation"), "geopy_lepro/resources/validation")]
datas += [(str(path), "geopy_lepro/resources/import_templates")
          for path in (root / "src/geopy_lepro/resources/import_templates").glob("*.xlsx")]
for package in ("geopy-lepro", "PySide6", "numpy", "scipy", "reportlab", "pillow", "charset-normalizer"):
    datas += copy_metadata(package)
for package in ("openpyxl", "et-xmlfile", "defusedxml", "tzdata"):
    datas += copy_metadata(package)
datas += [(str(root / "THIRD_PARTY_NOTICES.md"), ".")]
datas += [(str(root / "output/licenses"), "licenses")]

a = Analysis(
    [str(root / "packaging/windows/launcher.py")],
    pathex=[str(root / "src")], binaries=[], datas=datas,
    hiddenimports=["matplotlib.backends.backend_agg", "matplotlib.backends.backend_svg"], hooksconfig={"matplotlib": {"backends": ["Agg", "SVG"]}}, hookspath=[], runtime_hooks=[],
    excludes=["tkinter", "pandas", "pytest", "PySide6.QtWebEngineCore"],
    noarchive=False,
)

# PyInstaller's Qt runtime hook imports QtCore even before our entry point runs.
# Dispatch frozen multiprocessing children before that hook, retaining the
# upstream multiprocessing compatibility behavior rather than duplicating it.
mp_hooks = [entry for entry in a.scripts if entry[0] == "pyi_rth_multiprocessing"]
if len(mp_hooks) != 1:
    raise SystemExit("Expected exactly one PyInstaller multiprocessing runtime hook")
a.scripts = mp_hooks + [
    ("geopy_worker_bootstrap", str(root / "packaging/windows/worker_bootstrap.py"), "PYSOURCE")
] + [entry for entry in a.scripts if entry not in mp_hooks]

# These are OS components on Windows 11. Never redistribute a different tool's
# ICU or UCRT/API-set shims ahead of the native OS versions. Keep the MSVC
# redistributable DLLs required by Python/Qt/NumPy/SciPy.
def is_foreign_os_library(entry):
    name = Path(entry[0]).name.lower()
    return (
        name in {"icuuc.dll", "icuin.dll", "icu.dll", "ucrtbase.dll"}
        or name.startswith("icudt") and name.endswith(".dll")
        or name.startswith("api-ms-win-") and name.endswith(".dll")
    )

a.binaries = [entry for entry in a.binaries if not is_foreign_os_library(entry)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="GeoPy.lePRO",
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    console=False, disable_windowed_traceback=False,
    icon=str(root / "src/geopy_lepro/resources/app.ico"),
    version=str(root / "packaging/windows/version_info.txt"),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="GeoPy.lePRO")
