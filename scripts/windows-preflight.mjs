import { existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { commandExists, rootDir } from './lib.mjs';

const checks = [];

function check(name, ok, detail = '') {
  checks.push({ name, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` - ${detail}` : ''}`);
}

function commandVersion(command, args = ['--version']) {
  const result = spawnSync(command, args, {
    encoding: 'utf8',
    shell: process.platform === 'win32',
  });
  return result.status === 0 ? (result.stdout || result.stderr).trim().split('\n')[0] : '';
}

if (process.platform !== 'win32') {
  console.log('SKIP Windows preflight: this script must run on Windows to validate Windows prerequisites.');
  process.exit(0);
}

check('Node.js', commandExists('node'), commandVersion('node', ['--version']));
check('npm', commandExists('npm'), commandVersion('npm', ['--version']));
check('Python launcher py', commandExists('py'), commandVersion('py', ['-3', '--version']));
check('Cargo/Rust', commandExists('cargo'), commandVersion('cargo', ['--version']));
check('PowerShell', commandExists('powershell.exe'), commandVersion('powershell.exe', ['-NoProfile', '-Command', '$PSVersionTable.PSVersion.ToString()']));

const webviewResult = spawnSync(
  'powershell.exe',
  [
    '-NoProfile',
    '-ExecutionPolicy',
    'Bypass',
    '-Command',
    [
      '$paths = @(',
      "'$env:ProgramFiles(x86)\\Microsoft\\EdgeWebView\\Application',",
      "'$env:ProgramFiles\\Microsoft\\EdgeWebView\\Application',",
      "'$env:LOCALAPPDATA\\Microsoft\\EdgeWebView\\Application'",
      ');',
      '$found = $false;',
      'foreach ($path in $paths) { if (Test-Path $path) { $found = $true } }',
      'if ($found) { exit 0 } else { exit 1 }',
    ].join(' '),
  ],
  { encoding: 'utf8' },
);
check('Microsoft WebView2 Runtime', webviewResult.status === 0, 'required by Tauri on Windows');

check('Windows setup script', existsSync(join(rootDir, 'scripts', 'setup.ps1')));
check('Windows start server script', existsSync(join(rootDir, 'scripts', 'start-server.ps1')));
check('Windows build script', existsSync(join(rootDir, 'scripts', 'build-release.ps1')));
check('Windows firewall helper', existsSync(join(rootDir, 'scripts', 'open-windows-firewall.ps1')));

const failures = checks.filter((item) => !item.ok);
if (failures.length > 0) {
  process.exit(1);
}
