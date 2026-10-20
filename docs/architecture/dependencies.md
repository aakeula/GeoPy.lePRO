# Prompt 1 dependency baseline

Target: CPython 3.12 x64, Windows 11 x64. The interpreter available in this
development environment is the bundled CPython 3.12.14, AMD64, MSC v.1944.
No system `python`, `py`, `uv`, or `pip` command was found on PATH initially.
An isolated `.venv` is used rather than modifying the bundled runtime.

| Dependency | Selected version | Purpose |
| --- | --- | --- |
| PySide6 / Qt / Shiboken | 6.10.2 | Qt Widgets and native embedded Qt PDF preview |
| NumPy | 2.3.5 | Synthetic numerical deployment diagnostic |
| SciPy | 1.16.3 | Synthetic linear solve and native library deployment proof |
| ReportLab | 4.4.9 | Qt-independent PDF renderer with packaged TrueType fonts |
| PyInstaller | 6.19.0 | Windows one-folder executable spike |
| pytest | 9.0.2 | Headless, contract, report, UI and entrypoint checks |
| pypdf | 6.10.0 | Test-only PDF content validation |
| Ruff | 0.15.1 | Lint and format checks |
| setuptools | 84.0.0 | Reproducible editable build backend |

These are a deliberately pinned compatibility baseline, not a claim that the
versions are the newest available. Exact transitive versions are captured in
`requirements.lock` after installation. SQLAlchemy/Alembic, Pint, Pydantic,
Matplotlib and spreadsheet dependencies are deferred until their feature stages.
SQLite project storage starts in Prompt 3.

## Official documentation checked on 17 October 2026

- [Qt for Python getting started](https://doc.qt.io/qtforpython-6/gettingstarted.html)
  requires Python 3.10+ and recommends isolated environments; Qt wheels include Qt.
- [Qt for Python release notes](https://doc.qt.io/qtforpython-6/release_notes/pyside6_release_notes.html)
  identify the 6.10.2 release. Actual Windows wheels and installed metadata confirm
  platform/interpreter suitability; tests establish the exercised combinations.
- [NumPy 2.3.5 release notes](https://numpy.org/doc/stable/release/2.3.5-notes.html)
  support Python 3.11-3.14, including Python 3.12.
- [SciPy 1.16.0 requirements](https://docs.scipy.org/doc/scipy/release/1.16.0-notes.html)
  establish the 1.16-series Python/NumPy baseline; the selected
  [1.16.3 patch notes](https://docs.scipy.org/doc/scipy/release/1.16.3-notes.html)
  and installed wheel metadata are retained as the compatibility evidence.
- [ReportLab open-source installation](https://docs.reportlab.com/install/open_source_installation/)
  documents the Python PDF toolkit. PDF generation needs no HTML/browser/Office
  runtime. Pillow and native dependencies still require packaging verification.
- [PyInstaller requirements](https://pyinstaller.org/en/stable/requirements.html)
  include Windows and windowed apps. Its
  [multiprocessing guidance](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#multi-processing)
  requires `freeze_support()` before worker execution. This repository calls it
  before parsing application arguments or importing Qt.

Compatibility claims are restricted to the exercised probes; no geotechnical
method is validated by a successful dependency check. See the Prompt 1 verification
record for actual outcomes, transient install failures and clean-machine gaps.

## Prompt 4 additions

Runtime pins: openpyxl 3.1.5, et-xmlfile 2.0.0, defusedxml 0.7.1 and tzdata 2025.2.
The repository virtual environment exercises these versions; the editable application
is 0.4.0.dev1. No bundled runtime directories were changed intentionally. Timezone
data is pinned for offline Windows validation and does not claim current global
political timezone policy. Revalidate the pin before deployment where relevant.

The [openpyxl security documentation](https://openpyxl.readthedocs.io/en/stable/)
recommends defusedxml for XML attacks. The [reader API](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.reader.excel.html)
provides read_only, data_only and keep_links controls. The adapter uses read-only,
formula-visible, non-link-preserving reads plus its own archive/relationship limits.
Formula cells are rejected rather than evaluated or replaced with cached values.
Version pins and bundled compatibility are established by actual tests, not an
assertion that the documentation's stable version label is the installed patch.

The template builder uses the bundled Node artifact-tool for static resource
creation; that authoring tool is not an application runtime dependency. The app
copies bundled templates and reads/writes supported XLSX without Node or Office.
License notices for all four additions are included by the updated collector.

## Prompt 5 plotting baseline

Matplotlib 3.10.8 was installed in the repository virtual environment and pinned
for Agg PNG/SVG rendering of stored values. Added wheel dependencies: contourpy
1.4.0, cycler 0.12.1, fonttools 4.67.0, kiwisolver 1.5.1, pyparsing 3.3.3,
python-dateutil 2.9.0.post0, six 1.17.0. The collector includes their installed
metadata/licenses. The PyInstaller hook selects Agg and SVG; no Matplotlib GUI backend is
used. Qt displays registered PNG/SVG artifacts. Earlier deferral statements above
record historical decisions; Matplotlib and spreadsheet dependencies are now used.
