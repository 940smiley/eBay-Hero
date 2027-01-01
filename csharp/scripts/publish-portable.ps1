[CmdletBinding()]
param([switch]$DryRun)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
Set-ProjectProcessEnvironment
$repo = Resolve-Path (Join-Path $PSScriptRoot '..')
$releaseRoot = if ($env:EA_RELEASE_ROOT) { $env:EA_RELEASE_ROOT } else { Join-Path $repo 'artifacts\release\windows' }
$publishRoot = Join-Path $releaseRoot 'publish'
$portableRoot = Join-Path $publishRoot 'eBay-Assistance-win-x64'
$zipPath = Join-Path $releaseRoot 'eBay-Assistance-win-x64-portable.zip'

if ($DryRun) {
    Write-Host "Would publish portable app to $portableRoot"
    Write-Host "Would create $zipPath"
    exit 0
}

Push-Location $repo
try {
    New-Item -ItemType Directory -Force -Path $releaseRoot, $publishRoot | Out-Null
    if (Test-Path -LiteralPath $portableRoot) { Remove-Item -LiteralPath $portableRoot -Recurse -Force }
    & dotnet publish .\src\eBayHero.App\eBayHero.App.csproj -c Release -r win-x64 --self-contained true -o $portableRoot
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & dotnet publish .\tools\eBayHero.Cli\eBayHero.Cli.csproj -c Release -r win-x64 --self-contained true -o (Join-Path $portableRoot 'tools\cli')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & dotnet publish .\tools\eBayHero.Migrator\eBayHero.Migrator.csproj -c Release -r win-x64 --self-contained true -o (Join-Path $portableRoot 'tools\migrator')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    $repoRoot = Resolve-Path (Join-Path $repo '..')
    Copy-Item -LiteralPath (Join-Path $repoRoot 'docs') -Destination (Join-Path $portableRoot 'docs') -Recurse -Force
    Copy-Item -LiteralPath .\scripts -Destination (Join-Path $portableRoot 'scripts') -Recurse -Force
    if (Test-Path -LiteralPath .\config) { Copy-Item -LiteralPath .\config -Destination (Join-Path $portableRoot 'config') -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $repoRoot 'README.md') -Destination $portableRoot -Force
    Copy-Item -LiteralPath (Join-Path $repoRoot 'VERSION.txt') -Destination $portableRoot -Force
    $manifest = [ordered]@{
        name = 'eBay Hero'
        version = (Get-Content -LiteralPath (Join-Path $repoRoot 'VERSION.txt') | Select-Object -First 1).Trim()
        createdUtc = (Get-Date).ToUniversalTime().ToString('o')
        runtime = 'win-x64 self-contained'
        entryPoints = @('eBayHero.App.exe', 'scripts\eBayHero-ControlCenter.ps1', 'tools\cli\eBayHero.Cli.exe', 'tools\migrator\eBayHero.Migrator.exe')
    } | ConvertTo-Json -Depth 5
    Set-Content -LiteralPath (Join-Path $portableRoot 'release-manifest.json') -Value $manifest -Encoding UTF8
    if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
    Compress-Archive -Path (Join-Path $portableRoot '*') -DestinationPath $zipPath -Force
    $hash = Get-CompatibleFileHash -Algorithm SHA256 -LiteralPath $zipPath
    Set-Content -LiteralPath ($zipPath + '.sha256') -Value "$($hash.Hash)  $(Split-Path -Leaf $zipPath)" -Encoding ASCII
    Write-Host "Portable package: $zipPath"
} finally {
    Pop-Location
}

