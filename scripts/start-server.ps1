$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "whisper_server\backend"
$BackendPython = Join-Path $Backend "venv\Scripts\python.exe"

if (-not (Test-Path $BackendPython)) {
  throw "Backend virtual environment not found. Run .\scripts\setup.ps1 first."
}

$env:CORS_ORIGINS = @(
  "http://localhost:1420",
  "http://127.0.0.1:1420",
  "http://tauri.localhost",
  "https://tauri.localhost",
  "tauri://localhost"
) -join ","

Push-Location $Backend
try {
  & $BackendPython -m uvicorn app.main:app --host 0.0.0.0 --port 8000
} finally {
  Pop-Location
}
