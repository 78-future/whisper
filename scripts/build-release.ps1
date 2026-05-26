$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Desktop = Join-Path $Root "whisper_desktop"
$CargoBin = Join-Path $env:USERPROFILE ".cargo\bin"

Push-Location $Desktop
$env:Path = "$CargoBin;$env:Path"

npm run test:contract
npm run test:config
npm run test:signal
npm run tauri -- build

Pop-Location

Write-Host "Release build complete."
Write-Host "MSI output: whisper_desktop\src-tauri\target\release\bundle\msi"
