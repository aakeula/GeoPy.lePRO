param([string]$Compiler = "$PSScriptRoot\..\..\output\build-tools\InnoSetup7\ISCC.exe")
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
Push-Location $repo
try {
    & .\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
    if ($LASTEXITCODE) { throw 'Package metadata installation failed' }
    & .\.venv\Scripts\python.exe tools\collect_third_party_notices.py
    if ($LASTEXITCODE) { throw 'Dependency notices incomplete' }
    & .\.venv\Scripts\python.exe -m PyInstaller packaging\windows\geopy_lepro.spec --noconfirm
    if ($LASTEXITCODE) { throw 'Frozen build failed' }
    if (!(Test-Path -LiteralPath $Compiler)) { throw 'Install pinned Inno Setup 7.1.0 x64; see README' }
    & $Compiler packaging\windows\installer.iss
    if ($LASTEXITCODE) { throw 'Installer compilation failed' }
    Get-FileHash output\release\GeoPy.lePRO-0.10.0-demo-Setup.exe -Algorithm SHA256 |
        Format-List | Out-File output\release\installer-sha256.txt
} finally { Pop-Location }
