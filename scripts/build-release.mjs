import { commandExists, desktopDir, run } from './lib.mjs';

if (!commandExists('cargo')) {
  console.error('Rust/Cargo was not found. Install Rust with rustup before building the Tauri release.');
  process.exit(1);
}

await run('npm', ['run', 'test:contract'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'test:config'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'test:signal'], { cwd: desktopDir, shell: process.platform === 'win32' });
await run('npm', ['run', 'tauri', '--', 'build'], { cwd: desktopDir, shell: process.platform === 'win32' });

console.log('Release build complete.');
