$ErrorActionPreference = "Stop"

$rules = @(
  @{ Name = "Whisper Backend 8000"; Port = 8000 },
  @{ Name = "Whisper Public HTTP 80"; Port = 80 },
  @{ Name = "Whisper Public HTTPS 443"; Port = 443 }
)

foreach ($rule in $rules) {
  $existing = Get-NetFirewallRule -DisplayName $rule.Name -ErrorAction SilentlyContinue
  if (-not $existing) {
    New-NetFirewallRule `
      -DisplayName $rule.Name `
      -Direction Inbound `
      -Protocol TCP `
      -LocalPort $rule.Port `
      -Action Allow | Out-Null
  }
}

Write-Host "Whisper TCP firewall rules are present."
