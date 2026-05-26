$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "whisper_server\backend"
$Desktop = Join-Path $Root "whisper_desktop"
$BackendPython = Join-Path $Backend "venv\Scripts\python.exe"

if (-not (Test-Path $BackendPython)) {
  throw "Backend virtual environment not found. Run .\scripts\setup.ps1 first."
}

& (Join-Path $PSScriptRoot "stop.ps1")

$Cors = "http://localhost:1420,http://127.0.0.1:1420,http://localhost:1421,http://127.0.0.1:1421"

Start-Process powershell.exe -WorkingDirectory $Backend -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "`$Host.UI.RawUI.WindowTitle='Whisper Backend'; `$env:CORS_ORIGINS='$Cors'; .\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
)

Start-Sleep -Seconds 2

Start-Process powershell.exe -WorkingDirectory $Desktop -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "`$Host.UI.RawUI.WindowTitle='Whisper Signal Bridge Alice'; & '$BackendPython' 'scripts\signal_bridge.py' serve --host 127.0.0.1 --port 8765 --state-dir '.signal_state_alice'"
)

Start-Process powershell.exe -WorkingDirectory $Desktop -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "`$Host.UI.RawUI.WindowTitle='Whisper Signal Bridge Bob'; & '$BackendPython' 'scripts\signal_bridge.py' serve --host 127.0.0.1 --port 8766 --state-dir '.signal_state_bob'"
)

Start-Process powershell.exe -WorkingDirectory $Desktop -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "`$Host.UI.RawUI.WindowTitle='Whisper Frontend Bob'; `$env:VITE_API_BASE_URL='http://127.0.0.1:8000'; `$env:VITE_WS_BASE_URL='ws://127.0.0.1:8000'; `$env:VITE_SIGNAL_RUNTIME_URL='http://127.0.0.1:8766'; npm run dev -- --host 127.0.0.1 --port 1421"
)

$CargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
Start-Process powershell.exe -WorkingDirectory $Desktop -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-Command",
  "`$Host.UI.RawUI.WindowTitle='Whisper Tauri Alice'; `$env:Path='$CargoBin;' + `$env:Path; `$env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS='--remote-debugging-port=9222 --remote-allow-origins=*'; npm run tauri -- dev"
)

Write-Host "Started Whisper development stack."
Write-Host "Bob browser frontend: http://127.0.0.1:1421/login"
Write-Host "Alice Tauri frontend: http://127.0.0.1:1420/login"

