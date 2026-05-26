const { spawn } = require('node:child_process');

const mode = process.argv[2] || 'build';
const args = mode === 'dev'
  ? ['run', 'dev', '--', '--host', '127.0.0.1', '--port', '1420']
  : ['run', 'build'];
const command = process.platform === 'win32' ? 'cmd.exe' : 'npm';
const commandArgs = process.platform === 'win32' ? ['/C', 'npm', ...args] : args;
const env = Object.fromEntries(
  Object.entries(process.env).filter(([key, value]) => (
    key &&
    !key.startsWith('=') &&
    !key.includes('\0') &&
    value !== undefined &&
    !String(value).includes('\0')
  )),
);

const child = spawn(command, commandArgs, {
  stdio: 'inherit',
  env: {
    ...env,
    VITE_API_BASE_URL: 'http://127.0.0.1:8000',
    VITE_WS_BASE_URL: 'ws://127.0.0.1:8000',
    VITE_SIGNAL_RUNTIME_URL: 'http://127.0.0.1:8765',
  },
});

child.on('error', (error) => {
  console.error(error);
  process.exit(1);
});

child.on('exit', (code) => {
  process.exit(code ?? 1);
});
