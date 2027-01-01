$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))

Push-Location "$root\apps\api"
python -m compileall app tests
Pop-Location

Push-Location "$root\apps\web"
npm ci
npm run lint
npm run build
npm audit --audit-level=moderate
Pop-Location

Write-Host "API compile and web lint/build/audit checks completed."
