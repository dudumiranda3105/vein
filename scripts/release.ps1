#Requires -Version 5.1
<#
.SYNOPSIS
    Checks, tests and packages VEIN into dist/vein-<version>-windows-x64.zip.
.EXAMPLE
    pwsh scripts/release.ps1
#>
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$version = ((Get-Content package.blood) | Select-String '^\s*version:\s*"(.+)"').Matches[0].Groups[1].Value
$name = "vein-$version-windows-x64"
$stage = "dist\$name"

function Step($cmd) {
    Write-Host "> $cmd"
    Invoke-Expression $cmd
    if ($LASTEXITCODE -ne 0) { throw "failed: $cmd" }
}

Step "blood check"
Step "blood test"
Step "blood test --fuzz 5s --engine vm"

if (Test-Path dist) { Remove-Item dist -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null

Step "blood build --release vein.main -o $stage\vein.exe"
Step "python scripts\embed_icon.py $stage\vein.exe packaging\vein.ico"

& "$stage\vein.exe" --version
if ($LASTEXITCODE -ne 0) { throw "vein.exe --version failed" }

Copy-Item README.md, LICENSE, packaging\vein.ico $stage
Copy-Item packaging\fonts\OFL.txt "$stage\FONTS-OFL.txt"

$hash = (Get-FileHash "$stage\vein.exe" -Algorithm SHA256).Hash.ToLower()
"$hash  vein.exe" | Set-Content "$stage\SHA256SUMS.txt" -Encoding ASCII

Compress-Archive -Path "$stage\*" -DestinationPath "dist\$name.zip" -Force
Write-Host "dist\$name.zip  sha256(vein.exe)=$hash"
