param([string]$Python = 'python')

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$virtualEnvironment = Join-Path $projectRoot '.venv'
$virtualPython = Join-Path $virtualEnvironment 'Scripts/python.exe'
$frontend = Join-Path $projectRoot 'frontend'
$requirements = Join-Path $projectRoot 'backend/requirements.txt'

function Invoke-Step {
    param([string]$Program, [string[]]$Arguments)

    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "'$Program' failed with exit code $LASTEXITCODE."
    }
}

if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    throw 'Install Node.js 24 LTS and open a new terminal before running setup.'
}

$checkPython = 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
if (-not (Test-Path -LiteralPath $virtualPython -PathType Leaf)) {
    if (-not (Get-Command $Python -ErrorAction SilentlyContinue)) {
        throw 'Install Python 3.11 or newer, or provide its executable with -Python.'
    }
    Invoke-Step $Python @('-c', $checkPython)
    Invoke-Step $Python @('-m', 'venv', $virtualEnvironment)
}

Invoke-Step $virtualPython @('-c', $checkPython)
Invoke-Step $virtualPython @('-m', 'pip', 'install', '--disable-pip-version-check', '-r', $requirements)

Push-Location -LiteralPath $frontend
try {
    Invoke-Step 'npm.cmd' @('ci', '--engine-strict', '--no-audit', '--no-fund')
    Invoke-Step 'npm.cmd' @('run', 'build')
} finally {
    Pop-Location
}

$envPath = Join-Path $projectRoot '.env'
if (-not (Test-Path -LiteralPath $envPath)) {
    Copy-Item -LiteralPath (Join-Path $projectRoot '.env.example') -Destination $envPath
}

& (Join-Path $PSScriptRoot 'build-launcher.ps1')
Write-Host 'Setup complete. Open PDF Toolkit.exe from the project folder.'
