import { commandExists, backendDir, desktopDir, requireBackendVenv, sleep, spawnManaged, venvPython } from './lib.mjs';

requireBackendVenv();

const children = [];
const args = new Set(process.argv.slice(2));
const withTauri = !args.has('--web-only') && !args.has('--no-tauri');

function start(name, command, commandArgs, options = {}) {
  console.log(`Starting ${name}...`);
  const child = spawnManaged(command, commandArgs, options);
  children.push(child);
  child.on('exit', (code, signal) => {
    if (code && code !== 0) {
      console.error(`${name} exited with ${signal || code}`);
    }
  });
}

function shutdown() {
  for (const child of children) {
    if (!child.killed) child.kill();
  }
}

process.on('SIGINT', () => {
  shutdown();
  process.exit(130);
});
process.on('SIGTERM', () => {
  shutdown();
  process.exit(143);
});
process.on('exit', shutdown);

const corsOrigins = 'http://localhost:1420,http://127.0.0.1:1420,http://localhost:1421,http://127.0.0.1:1421';

start('backend', venvPython, ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'], {
  cwd: backendDir,
  env: { CORS_ORIGINS: corsOrigins },
});

await sleep(1500);

start('Signal bridge Alice', venvPython, ['scripts/signal_bridge.py', 'serve', '--host', '127.0.0.1', '--port', '8765', '--state-dir', '.signal_state_alice'], {
  cwd: desktopDir,
});
start('Signal bridge Bob', venvPython, ['scripts/signal_bridge.py', 'serve', '--host', '127.0.0.1', '--port', '8766', '--state-dir', '.signal_state_bob'], {
  cwd: desktopDir,
});
start('Bob browser frontend', 'npm', ['run', 'dev', '--', '--host', '127.0.0.1', '--port', '1421'], {
  cwd: desktopDir,
  shell: process.platform === 'win32',
  env: {
    VITE_API_BASE_URL: 'http://127.0.0.1:8000',
    VITE_WS_BASE_URL: 'ws://127.0.0.1:8000',
    VITE_SIGNAL_RUNTIME_URL: 'http://127.0.0.1:8766',
  },
});

if (withTauri) {
  if (commandExists('cargo')) {
    start('Alice Tauri desktop', 'npm', ['run', 'tauri', '--', 'dev'], {
      cwd: desktopDir,
      shell: process.platform === 'win32',
      env: {
        WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: '--remote-debugging-port=9222 --remote-allow-origins=*',
      },
    });
  } else {
    console.warn('Rust/Cargo was not found, so Tauri dev was skipped. Install Rust or run with --web-only.');
  }
}

console.log('Whisper development stack is running.');
console.log('Bob browser frontend: http://127.0.0.1:1421/login');
console.log('Backend Swagger: http://127.0.0.1:8000/docs');

await new Promise(() => {});
