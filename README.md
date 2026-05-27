# Whisper

Whisper is a desktop chat prototype built from a FastAPI backend and a Vue/Tauri desktop client. It supports accounts, contacts, real-time messaging, file/image upload, local desktop storage, and Signal-style end-to-end encrypted text messages.

This repository is a monorepo:

```text
whisper_server/      FastAPI backend, WebSocket relay, upload APIs, E2EE key-bundle APIs
whisper_desktop/     Vue 3 frontend, Tauri desktop shell, Signal bridge client scripts
scripts/             Portable helper scripts for local development and packaging
```

## Requirements

- Windows 10/11 or macOS
- Python 3.11+
- Node.js 20+
- Rust via rustup, with `cargo` available in your shell
- Microsoft WebView2 Runtime on Windows

The root `npm run ...` commands are cross-platform and work on both macOS and Windows. The PowerShell scripts under `scripts/*.ps1` are kept for Windows users who prefer the original workflow.

## Quick Start

Open a terminal in the repository root.

Install dependencies:

```bash
npm run setup
```

Start the backend, two Signal bridges, Bob's browser frontend, and Alice's Tauri desktop app:

```bash
npm run start:dev
```

If Rust/Cargo is not installed yet and you only want the browser development frontend, run:

```bash
npm run start:dev -- --web-only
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

```bash
npm run stop
```

## Three-Device Testing

For a real LAN test, use one machine as the backend server and install the Release desktop app on the two client machines.

On the server machine:

```bash
npm run setup
npm run start:server
```

`start:server` listens on `0.0.0.0:8000`, so other machines on the same network can reach it.

Find the server IP on Windows with:

```powershell
Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.IPv4Address } | Select-Object -ExpandProperty IPv4Address
```

Find the server IP on macOS with:

```bash
ipconfig getifaddr en0
```

On each client machine:

1. Install the Release package for that operating system.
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

```bash
cd whisper_server/backend
./venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

LAN backend:

```bash
cd whisper_server/backend
./venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Alice Signal bridge:

```bash
cd whisper_desktop
../whisper_server/backend/venv/bin/python scripts/signal_bridge.py serve --host 127.0.0.1 --port 8765 --state-dir .signal_state_alice
```

Bob Signal bridge:

```bash
cd whisper_desktop
../whisper_server/backend/venv/bin/python scripts/signal_bridge.py serve --host 127.0.0.1 --port 8766 --state-dir .signal_state_bob
```

Bob browser frontend:

```bash
cd whisper_desktop
export VITE_API_BASE_URL='http://127.0.0.1:8000'
export VITE_WS_BASE_URL='ws://127.0.0.1:8000'
export VITE_SIGNAL_RUNTIME_URL='http://127.0.0.1:8766'
npm run dev -- --host 127.0.0.1 --port 1421
```

Alice Tauri desktop:

```bash
cd whisper_desktop
npm run tauri -- dev
```

On Windows manual commands, use `\` path separators, `.\venv\Scripts\python.exe`, and `$env:NAME='value'` for environment variables. The root `npm run ...` commands avoid these differences.

## Build

Run checks and create a desktop bundle for the current operating system:

```bash
npm run build:release
```

Windows outputs include:

```text
whisper_desktop\src-tauri\target\release\whisper-desktop.exe
whisper_desktop\src-tauri\target\release\bundle\msi\
whisper_desktop\src-tauri\target\release\bundle\nsis\
```

macOS outputs are generated under:

```text
whisper_desktop/src-tauri/target/release/bundle/macos/
whisper_desktop/src-tauri/target/release/bundle/dmg/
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
For WebRTC outside a simple LAN, provide TURN configuration before building the release app:

```bash
export VITE_ICE_SERVERS_JSON='[
  {"urls":"stun:stun.l.google.com:19302"},
  {"urls":"turn:chat.example.com:3478","username":"whisper","credential":"turn-password"}
]'
```

## Cross-Platform Commands

Run these from the repository root:

```bash
npm run setup          # install backend Python deps and desktop Node deps
npm run start:server   # LAN backend on 0.0.0.0:8000
npm run start:dev      # local backend, Signal bridges, browser frontend, Tauri dev app
npm run stop           # stop common Whisper development ports
npm run test           # frontend tests, frontend production build, backend pytest
npm run test:e2e:report # browser/Tauri-style local E2E report with screenshots
npm run check:lan -- 192.168.1.20 # validate a real LAN server from a client
npm run check:media:real # validate real camera/microphone permission and capture
npm run check:windows # validate Windows prerequisites on a Windows host
npm run verify:smtp    # send a real SMTP verification email
npm run test:load      # concurrent users/messages pressure test
npm run test:stability # long-running backend availability watch
npm run build:release  # Tauri release build for the current OS
```

Release artifacts are OS-specific. Build Windows installers on Windows, and build macOS app bundles on macOS.

Windows release outputs:

```text
whisper_desktop\src-tauri\target\release\whisper-desktop.exe
whisper_desktop\src-tauri\target\release\bundle\msi\
whisper_desktop\src-tauri\target\release\bundle\nsis\
```

## Validation

Useful checks:

```bash
npm run test
npm run test:e2e:report
```

Backend smoke check:

```bash
curl -I http://127.0.0.1:8000/docs
```
