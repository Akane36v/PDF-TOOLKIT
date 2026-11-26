param([ValidateRange(1, 65535)][int]$Port = 8000)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$virtualPython = Join-Path $projectRoot '.venv/Scripts/python.exe'

if (-not (Test-Path -LiteralPath $virtualPython -PathType Leaf)) {
    throw 'Run scripts\setup.bat from the project folder first.'
}

Push-Location -LiteralPath (Join-Path $projectRoot 'backend')
try {
    & $virtualPython -m app --port $Port
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
