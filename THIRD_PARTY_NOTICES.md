# GeoPy.lePRO third-party notices

This bootstrap uses the components below. Copyright belongs to their respective
authors. Exact installed versions and copied license texts are recorded by
`tools/collect_third_party_notices.py` in `output/licenses/manifest.json`. Preserve
the collected license files with a frozen build. This register is an inventory,
not a completed distribution audit or a grant of rights for GeoPy.lePRO.

The GeoPy.lePRO application distribution license is **undecided**. No application
LICENSE is assigned at this stage. Public distribution requires review of the
actual bundled binaries, third-party components, license texts, source provision,
and intended distribution model.

| Component | Bootstrap version | License/notice reference |
|---|---|---|
| CPython | 3.12.14, Windows x64 runtime used for the proof | PSF License Version 2 and historical/incorporated-software notices in the runtime's LICENSE.txt; [Python license documentation](https://docs.python.org/3.12/license.html) |
| PySide6, Essentials, Addons, shiboken6; Qt libraries | 6.10.2 | Qt for Python community licensing and each included Qt module's terms; [Qt for Python](https://doc.qt.io/qtforpython-6.10/), [Qt 6.10 licensing](https://doc.qt.io/qt-6.10/licensing.html) |
| NumPy | 2.3.5 | BSD-3-Clause plus bundled third-party notices, including wheel-specific numerical libraries; see collected wheel license files |
| SciPy | 1.16.3 | BSD-3-Clause plus bundled third-party notices, including wheel-specific numerical libraries; see collected wheel license files |
| ReportLab open-source toolkit | 4.4.9 | BSD-style license, packaged font licenses, and other notices; [ReportLab licensing](https://docs.reportlab.com/developerfaqs/#13-licensing) |
| Pillow | 13.0.0 | MIT-CMU (installed metadata) and bundled codec/library notices; use the installed wheel's complete license files |
| charset-normalizer | 3.5.2 | MIT (installed metadata); see installed distribution notice |
| openpyxl | 3.1.5 | MIT/Expat; installed wheel license included in collected notices |
| et-xmlfile | 2.0.0 | MIT; installed wheel license included in collected notices |
| defusedxml | 0.7.1 | PSF license; installed wheel license included in collected notices |
| tzdata | 2025.2 | Apache-2.0 Python package and IANA timezone notices; collected wheel licenses |
| PyInstaller bootloader/build tool | 6.19.0 | GPL with its stated bootloader/distribution exception; inspect collected license and exception texts, and [PyInstaller license](https://pyinstaller.org/en/stable/license.html) |

Development-only test and lint tools are recorded in the dependency lock. Their
presence in the development environment does not imply that they are shipped in
the desktop bundle. The generated manifest also inventories PyInstaller because
its bootloader is part of a frozen executable.

## Qt distribution review remains open

The packaging proof uses shared Qt libraries from community PySide6 wheels. Qt
states that community licensing varies by module and that Qt includes additional
third-party code. Retain the applicable license and copyright notices and identify
the actual shipped modules. A directory bundle alone does not demonstrate that
all obligations have been fulfilled. [Qt 6.10 licensing](https://doc.qt.io/qt-6.10/licensing.html)

For an LGPL distribution, the release review must address corresponding library
source or a valid source offer, recipient rights to replace/relink the libraries
and run modified versions, required installation information, and terms that do
not restrict those rights. The collector supplies notices only; it does not supply
source code, an offer, or verified relinking instructions. Commercial Qt licensing
has not been selected. This records unresolved distribution work and is not legal
guidance. [Qt's LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations)

## Fonts, native libraries, and standards

ReportLab's bundled fonts and Pillow's native image components retain their own
notices. NumPy/SciPy wheel notices and Python's incorporated-software notices must
also be retained. The collector searches installed wheel records for licenses,
copyright files, notices, and metadata; this cannot establish a complete binary
inventory or replace the Qt third-party attribution review.

No copyrighted engineering standard texts or reviewed factor tables are bundled.
Later method implementations must refer to authorized sources without copying
licensed standards into application resources or reports.

Prompt 5 adds Matplotlib 3.10.8 (including fonts/native wheel components), contourpy
1.4.0, cycler 0.12.1, fonttools 4.67.0, kiwisolver 1.5.1, pyparsing 3.3.3,
python-dateutil 2.9.0.post0 and six 1.17.0. Their installed wheel metadata and
license/notice texts are inventoried under `output/licenses`. Preserve all bundled
font and incorporated-software notices. This inventory is not a completed public
distribution license review.


## Prompt 8 Qt Charts inventory

The static-test workspace imports PySide6.QtCharts and bundles Qt6Charts.
Qt documents this module as commercial or GPLv3, rather than the LGPL option
available for some other Qt modules. Its Qt6.10 documentation also marks it
deprecated. See [Qt Charts6.10 module licensing and status](https://doc.qt.io/qt-6.10/qtcharts-index.html).
This development proof does not choose the application's distribution license.
Before distributing it, resolve the module-specific licensing obligations or replace
the chart adapter with a suitably reviewed alternative. The normalized stored plot
specifications are independent of this UI adapter; report figures already use Matplotlib.
The existing notice collector and a successful local bundle are not distribution clearance.
