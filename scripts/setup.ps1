$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "whisper_server\backend"
$Desktop = Join-Path $Root "whisper_desktop"

Write-Host "Setting up backend Python environment..."
Push-Location $Backend
if (-not (Test-Path "venv\Scripts\python.exe")) {
  py -3 -m venv venv
}
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Pop-Location

Write-Host "Installing desktop Node dependencies..."
Push-Location $Desktop
npm install
Pop-Location

Write-Host "Setup complete."

