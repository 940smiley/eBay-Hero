$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\apps\api'; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\apps\web'; npm run dev"
Write-Host "Started API and Web."
