param(
    [string]$Compiler = "$PSScriptRoot\..\..\output\build-tools\InnoSetup7\ISCC.exe",
    [switch]$InstallerOnly
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..").Path
Push-Location $repo
try {
    $version = (& .\.venv\Scripts\python.exe -c 'import geopy_lepro; print(geopy_lepro.__version__)').Trim()
    if ($LASTEXITCODE -or $version -notmatch '^\d+\.\d+\.\d+\.dev\d+$') { throw 'Invalid development version' }
    $bundle = Join-Path $repo "dist\$version\GeoPy.lePRO"
    $deliverables = Join-Path $repo "output\release\deliverables-$version"
    $buildStamp = Get-Date -Format 'yyyyMMdd-HHmmss-ffff'
    if (!$InstallerOnly) {
        & .\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
        if ($LASTEXITCODE) { throw 'Package metadata installation failed' }
        & .\.venv\Scripts\python.exe tools\collect_third_party_notices.py
        if ($LASTEXITCODE) { throw 'Dependency notices incomplete' }
        & .\.venv\Scripts\python.exe -m PyInstaller packaging\windows\geopy_lepro.spec --noconfirm --distpath "dist\$version" --workpath "build\$version\$buildStamp"
        if ($LASTEXITCODE) { throw 'Frozen build failed' }
    }
    & .\.venv\Scripts\python.exe tools\verify_frozen_source.py "$bundle\GeoPy.lePRO.exe" src\geopy_lepro "output\release\source-match-$version.json"
    if ($LASTEXITCODE) { throw 'Frozen source mismatch; no installer may be issued' }
    & .\.venv\Scripts\python.exe tools\prepare_release.py --bundle $bundle --destination $deliverables
    if ($LASTEXITCODE) { throw 'Release staging failed' }
    if (!(Test-Path -LiteralPath $Compiler)) { throw 'Install pinned Inno Setup 7.1.0 x64; see README' }
    & $Compiler "/DBuildVersion=$version" "/DBundleDir=$bundle" "/DDeliverablesDir=$deliverables" packaging\windows\installer.iss
    if ($LASTEXITCODE) { throw 'Installer compilation failed' }
    & .\.venv\Scripts\python.exe tools\prepare_release.py --bundle $bundle --destination $deliverables --archive
    if ($LASTEXITCODE) { throw 'Artifact checksums failed' }
} finally { Pop-Location }
