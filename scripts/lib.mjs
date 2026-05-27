import { spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const rootDir = resolve(dirname(fileURLToPath(import.meta.url)), '..');
export const backendDir = join(rootDir, 'whisper_server', 'backend');
export const desktopDir = join(rootDir, 'whisper_desktop');
export const isWindows = process.platform === 'win32';
export const venvPython = join(backendDir, 'venv', isWindows ? 'Scripts/python.exe' : 'bin/python');

export function commandExists(command) {
  const checker = isWindows ? 'where' : 'command';
  const args = isWindows ? [command] : ['-v', command];
  return spawnSync(checker, args, { stdio: 'ignore', shell: !isWindows }).status === 0;
}

export function systemPythonCommand() {
  if (process.env.PYTHON) return { command: process.env.PYTHON, args: [] };
  if (isWindows && commandExists('py')) return { command: 'py', args: ['-3'] };
  if (commandExists('python3')) return { command: 'python3', args: [] };
  if (commandExists('python')) return { command: 'python', args: [] };
  throw new Error('Python 3 was not found. Install Python 3.11+ and make it available on PATH.');
}

export function requireBackendVenv() {
  if (!existsSync(venvPython)) {
    throw new Error('Backend virtual environment not found. Run `npm run setup` first.');
  }
}

export function run(command, args = [], options = {}) {
  return new Promise((resolveRun, rejectRun) => {
    const child = spawn(command, args, {
      cwd: options.cwd || rootDir,
      env: { ...process.env, ...options.env },
      stdio: options.stdio || 'inherit',
      shell: options.shell ?? false,
    });

    child.on('error', rejectRun);
    child.on('exit', (code, signal) => {
      if (code === 0) {
        resolveRun();
        return;
      }
      rejectRun(new Error(`${command} ${args.join(' ')} failed with ${signal || code}`));
    });
  });
}

export function spawnManaged(command, args = [], options = {}) {
  return spawn(command, args, {
    cwd: options.cwd || rootDir,
    env: { ...process.env, ...options.env },
    stdio: 'inherit',
    shell: options.shell ?? false,
  });
}

export function sleep(ms) {
  return new Promise((resolveSleep) => setTimeout(resolveSleep, ms));
}
