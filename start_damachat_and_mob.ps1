# Start DAMA chat backend plus the mobile frontend.

param(
    [switch]$Diy,
    [switch]$Global,
    [string]$ChatSqlitePath = "C:\Users\ADMIN\Desktop\damadev\data\work\streaming\pipeline.sqlite3"
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .\.venv\Scripts\Activate.ps1
}

if (-not $env:DAMA_RUNTIME) { $env:DAMA_RUNTIME = "local" }
if (-not $env:DAMA_CHAT_SQLITE_PATH) { $env:DAMA_CHAT_SQLITE_PATH = $ChatSqlitePath }

if ($Diy) {
    if (-not $env:DAMA_DIY_AUTH) { $env:DAMA_DIY_AUTH = "1" }
    if (-not $env:DAMA_SESSION_SECRET) { $env:DAMA_SESSION_SECRET = "local-dev-only-change-in-production" }
    if (-not $env:DAMA_SESSION_HTTPS_ONLY) { $env:DAMA_SESSION_HTTPS_ONLY = "0" }
}

$backendHost = if ($Global) { "0.0.0.0" } else { "127.0.0.1" }
$backendPort = if ($env:PORT) { $env:PORT } else { 8000 }

Write-Host "Starting DAMA backend on http://$backendHost`:$backendPort"
Start-Process powershell -WindowStyle Hidden -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location 'C:\Users\ADMIN\Desktop\damachat'; if (Test-Path .\.venv\Scripts\Activate.ps1) { .\.venv\Scripts\Activate.ps1 }; if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Host 'Backend deps missing. Run: pip install -r requirements.txt' }; python -m uvicorn an1_app.main:app --app-dir lang --reload --host $backendHost --port $backendPort"
)

Write-Host "Starting DAMA mobile frontend in damamob"
Start-Process powershell -WindowStyle Hidden -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location 'C:\Users\ADMIN\Desktop\damamob'; if (-not (Test-Path .\node_modules)) { Write-Host 'Frontend deps missing. Run: npm install' }; npm run dev"
)

if ($Diy) {
    Write-Host "DIY auth enabled. Open the backend landing page after signing in."
}

Write-Host "Started both apps."

