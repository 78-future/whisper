$ErrorActionPreference = "SilentlyContinue"

$Ports = @(8000, 1420, 1421, 8765, 8766, 9222)
$Owners = Get-NetTCPConnection -State Listen -LocalPort $Ports -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique

foreach ($ProcessId in $Owners) {
  Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
}

Get-Process -Name whisper-desktop -ErrorAction SilentlyContinue |
  Stop-Process -Force -ErrorAction SilentlyContinue

Write-Host "Stopped Whisper ports: $($Ports -join ', ')"

