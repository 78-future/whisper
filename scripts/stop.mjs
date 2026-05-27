import { spawnSync } from 'node:child_process';

const ports = ['8000', '1420', '1421', '8765', '8766', '9222'];

if (process.platform === 'win32') {
  const portList = ports.join(',');
  spawnSync('powershell.exe', [
    '-NoProfile',
    '-ExecutionPolicy',
    'Bypass',
    '-Command',
    `$Owners = Get-NetTCPConnection -State Listen -LocalPort ${portList} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique; foreach ($ProcessId in $Owners) { Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue }; Get-Process -Name whisper-desktop -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue`,
  ], { stdio: 'inherit' });
} else {
  for (const port of ports) {
    const found = spawnSync('lsof', ['-ti', `tcp:${port}`], { encoding: 'utf8' });
    const pids = found.stdout.trim().split(/\s+/).filter(Boolean);
    for (const pid of pids) {
      spawnSync('kill', ['-9', pid], { stdio: 'ignore' });
    }
  }
}

console.log(`Stopped Whisper ports: ${ports.join(', ')}`);
