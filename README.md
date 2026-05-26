# Whisper

Whisper is a desktop chat prototype built from a FastAPI backend and a Vue/Tauri desktop client. It supports accounts, contacts, real-time messaging, file/image upload, local desktop storage, and Signal-style end-to-end encrypted text messages.

This repository is a monorepo:

```text
whisper_server/      FastAPI backend, WebSocket relay, upload APIs, E2EE key-bundle APIs
whisper_desktop/     Vue 3 frontend, Tauri desktop shell, Signal bridge client scripts
scripts/             Portable helper scripts for local development and packaging
```

## Requirements

- Windows 10/11
- Python 3.11+
- Node.js 20+
- Rust via rustup, with `cargo` available in your shell
- Microsoft WebView2 Runtime

The app can be adapted for macOS/Linux, but the helper scripts in this repo are PowerShell scripts intended for Windows.

## Quick Start

Open PowerShell in the repository root.

Install dependencies:

```powershell
.\scripts\setup.ps1
```

Start the backend, two Signal bridges, Bob's browser frontend, and Alice's Tauri desktop app:

```powershell
.\scripts\start-dev.ps1
```

Default local addresses:

```text
Backend API:          http://127.0.0.1:8000/api/v1
Backend Swagger:      http://127.0.0.1:8000/docs
Alice Signal bridge:  http://127.0.0.1:8765
Bob Signal bridge:    http://127.0.0.1:8766
Alice Tauri dev app:  http://127.0.0.1:1420
Bob browser frontend: http://127.0.0.1:1421/login
```

Demo accounts used during development:

```text
alice / alice123456
bob   / bob123456
```

Stop all local Whisper services:

```powershell
.\scripts\stop.ps1
```

## Three-Device Testing

For a real LAN test, use one machine as the backend server and install the Release desktop app on the two client machines.

On the server machine:

```powershell
.\scripts\setup.ps1
.\scripts\start-server.ps1
```

`start-server.ps1` listens on `0.0.0.0:8000`, so other machines on the same network can reach it. Find the server IP with:

```powershell
Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address } | Select-Object -ExpandProperty IPv4Address
```

On each client machine:

1. Install the Windows Release package.
2. Open Whisper.
3. Enter the real server IP, for example `192.168.1.20`.
4. Click **Test connection**.
5. Click **Save and continue**.
6. Log in with different accounts.

The app derives these runtime addresses from the IP:

```text
API:       http://SERVER_IP:8000
WebSocket: ws://SERVER_IP:8000
```

The saved server setting lives in the user's local app storage. To change it later, use **Server settings** on the login page or **Change server** in settings.

## Manual Startup

Backend:

```powershell
cd whisper_server\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

LAN backend:

```powershell
cd whisper_server\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Alice Signal bridge:

```powershell
cd whisper_desktop
..\whisper_server\backend\venv\Scripts\python.exe scripts\signal_bridge.py serve --host 127.0.0.1 --port 8765 --state-dir .signal_state_alice
```

Bob Signal bridge:

```powershell
cd whisper_desktop
..\whisper_server\backend\venv\Scripts\python.exe scripts\signal_bridge.py serve --host 127.0.0.1 --port 8766 --state-dir .signal_state_bob
```

Bob browser frontend:

```powershell
cd whisper_desktop
$env:VITE_API_BASE_URL='http://127.0.0.1:8000'
$env:VITE_WS_BASE_URL='ws://127.0.0.1:8000'
$env:VITE_SIGNAL_RUNTIME_URL='http://127.0.0.1:8766'
npm run dev -- --host 127.0.0.1 --port 1421
```

Alice Tauri desktop:

```powershell
cd whisper_desktop
npm run tauri -- dev
```

## Build

Run checks and create a Windows desktop bundle:

```powershell
.\scripts\build-release.ps1
```

The Windows executable is generated under:

```text
whisper_desktop\src-tauri\target\release\whisper-desktop.exe
```

The MSI installer is generated under:

```text
whisper_desktop\src-tauri\target\release\bundle\msi\
```

The NSIS setup executable is generated under:

```text
whisper_desktop\src-tauri\target\release\bundle\nsis\
```

## Encryption Notes

Text messages are encrypted before being sent to the backend. The backend stores a Signal envelope in `encryptedContent` and does not need plaintext to relay or persist the message.

For browser development, the client uses the local HTTP Signal bridge (`scripts/signal_bridge.py`). The installed Tauri desktop app can fall back to its bundled Rust Signal runtime when no local HTTP bridge is running.

File and image uploads are sent through the upload API and are not currently Signal-encrypted.

## Configuration

The helper scripts use relative paths from the repository root. Installed Release clients use the server setup screen, so users do not need to edit paths or rebuild the app.

For development builds, you can still override the backend with environment variables before starting the desktop client:

```powershell
$env:VITE_API_BASE_URL='http://your-backend-host:8000'
$env:VITE_WS_BASE_URL='ws://your-backend-host:8000'
```

For public deployment, use HTTPS/WSS and a production database instead of local SQLite.

## Validation

Useful checks:

```powershell
cd whisper_desktop
npm run test:contract
npm run test:config
npm run test:signal
npm run build
npm run tauri -- build --no-bundle
```

Backend smoke check:

```powershell
Invoke-WebRequest http://127.0.0.1:8000/docs
```
