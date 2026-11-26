$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $PSScriptRoot 'windows/Launcher.cs'
$output = Join-Path $projectRoot 'PDF Toolkit.exe'
$frameworks = 'Microsoft.NET/Framework64', 'Microsoft.NET/Framework'
$compiler = $frameworks | ForEach-Object {
    Join-Path $env:WINDIR "$_/v4.0.30319/csc.exe"
} | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1

if (-not $compiler) {
    throw 'The Windows .NET Framework 4 compiler was not found.'
}

$compilerArguments = @(
    '/nologo', '/target:winexe', '/optimize+', '/codepage:65001', "/out:$output",
    '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll', $source
)
& $compiler @compilerArguments
if ($LASTEXITCODE -ne 0) {
    throw 'Launcher compilation failed. Close any running copy of PDF Toolkit.exe and try again.'
}

Write-Host "Built $output"
