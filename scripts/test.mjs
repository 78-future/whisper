import { backendDir, desktopDir, requireBackendVenv, run, venvPython } from './lib.mjs';

requireBackendVenv();

await run('npm', ['run', 'test:contract'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'test:config'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'test:signal'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'build'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run(venvPython, ['-m', 'pytest'], {
  cwd: backendDir,
  shell: process.platform === 'win32',
});
