[CmdletBinding()]
param(
    [string]$QgisDir = $(if ($env:QGIS_DIR) { $env:QGIS_DIR } else { 'D:\QGIS3.44.11' }),
    [string]$DistPath = 'dist',
    [switch]$DebugConsole
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$qgisRoot = (Resolve-Path -LiteralPath $QgisDir).Path
$qgisPython = Get-ChildItem -LiteralPath (Join-Path $qgisRoot 'apps') -Directory -Filter 'Python3*' |
    Sort-Object Name -Descending |
    ForEach-Object { Join-Path $_.FullName 'python.exe' } |
    Where-Object { Test-Path -LiteralPath $_ } |
    Select-Object -First 1
if (-not $qgisPython) {
    throw "QGIS bundled Python was not found under $qgisRoot\apps."
}

$buildVenv = Join-Path $env:TEMP 'geofabric-build-venv'
$venvPython = Join-Path $buildVenv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $qgisPython -m venv $buildVenv --system-site-packages
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$env:PYTHONNOUSERSITE = '1'
& $venvPython -m pip install --disable-pip-version-check `
    'pyinstaller>=6.0,<7.0' `
    'langchain>=0.3' `
    'langchain-openai>=0.2' `
    'langchain-core>=0.3' `
    'langchain-classic>=1.0,<2.0' `
    'openai>=1.0'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$qgisPrefix = Join-Path $qgisRoot 'apps\qgis-ltr'
$qtBin = Join-Path $qgisRoot 'apps\Qt5\bin'
$env:PATH = @(
    (Join-Path $qgisPrefix 'bin')
    $qtBin
    (Join-Path $qgisRoot 'bin')
    $env:PATH
) -join [IO.Path]::PathSeparator
$env:PYTHONHOME = $null
$env:PYTHONPATH = Join-Path $qgisPrefix 'python'
$env:GEOFABRIC_BUILD_CONSOLE = $(if ($DebugConsole) { '1' } else { '0' })

Push-Location $projectRoot
try {
    & $venvPython -m PyInstaller --noconfirm --clean `
        --distpath $DistPath `
        --workpath 'build' `
        'build.spec'
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

$exePath = Join-Path $projectRoot (Join-Path $DistPath 'GeoFabric\GeoFabric.exe')
Write-Host "GeoFabric build completed: $exePath"
