import { existsSync } from 'node:fs';

import { backendDir, desktopDir, run, systemPythonCommand, venvPython } from './lib.mjs';

const python = systemPythonCommand();

if (!existsSync(venvPython)) {
  console.log('Creating backend Python virtual environment...');
  await run(python.command, [...python.args, '-m', 'venv', 'venv'], { cwd: backendDir });
}

console.log('Installing backend Python dependencies...');
await run(venvPython, ['-m', 'pip', 'install', '--upgrade', 'pip'], { cwd: backendDir });
await run(venvPython, ['-m', 'pip', 'install', '-r', 'requirements.txt'], { cwd: backendDir });

console.log('Installing desktop Node dependencies...');
await run('npm', ['install'], { cwd: desktopDir, shell: process.platform === 'win32' });

console.log('Setup complete.');
