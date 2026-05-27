import { backendDir, requireBackendVenv, run, venvPython } from './lib.mjs';

requireBackendVenv();

const host = process.env.WHISPER_HOST || '0.0.0.0';
const port = process.env.WHISPER_PORT || '8000';
const corsOrigins = process.env.CORS_ORIGINS || [
  'http://localhost:1420',
  'http://127.0.0.1:1420',
  'http://localhost:1421',
  'http://127.0.0.1:1421',
  'http://tauri.localhost',
  'https://tauri.localhost',
  'tauri://localhost',
].join(',');

console.log(`Starting Whisper backend on ${host}:${port}`);
await run(venvPython, ['-m', 'uvicorn', 'app.main:app', '--host', host, '--port', port], {
  cwd: backendDir,
  env: { CORS_ORIGINS: corsOrigins },
});
