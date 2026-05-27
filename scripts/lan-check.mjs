import net from 'node:net';

const explicitBaseUrl = process.env.WHISPER_API_ROOT;
const parsedBaseUrl = explicitBaseUrl ? new URL(explicitBaseUrl) : null;
const host =
  parsedBaseUrl?.hostname ||
  process.argv[2] ||
  process.env.WHISPER_SERVER_HOST ||
  '127.0.0.1';
const port = Number(
  process.env.WHISPER_SERVER_PORT ||
  parsedBaseUrl?.port ||
  (parsedBaseUrl?.protocol === 'https:' ? 443 : 8000),
);
const baseUrl = explicitBaseUrl || `http://${host}:${port}`;

function checkTcp() {
  return new Promise((resolve) => {
    const socket = net.createConnection({ host, port, timeout: 5000 });
    socket.once('connect', () => {
      socket.destroy();
      resolve({ ok: true });
    });
    socket.once('timeout', () => {
      socket.destroy();
      resolve({ ok: false, error: 'timeout' });
    });
    socket.once('error', (error) => {
      resolve({ ok: false, error: error.message });
    });
  });
}

async function checkHttp(path) {
  const started = Date.now();
  try {
    const response = await fetch(`${baseUrl}${path}`, { signal: AbortSignal.timeout(7000) });
    return {
      ok: response.ok,
      status: response.status,
      ms: Date.now() - started,
      text: await response.text(),
    };
  } catch (error) {
    return { ok: false, error: error.message, ms: Date.now() - started };
  }
}

const tcp = await checkTcp();
const ping = await checkHttp('/api/v1/ping');
const docs = await checkHttp('/docs');

console.log(`# Whisper LAN check`);
console.log(`target=${baseUrl}`);
console.log(`TCP ${host}:${port}: ${tcp.ok ? 'PASS' : `FAIL (${tcp.error})`}`);
console.log(`/api/v1/ping: ${ping.ok ? `PASS (${ping.status}, ${ping.ms}ms)` : `FAIL (${ping.status || ping.error})`}`);
console.log(`/docs: ${docs.ok ? `PASS (${docs.status}, ${docs.ms}ms)` : `FAIL (${docs.status || docs.error})`}`);

if (!tcp.ok || !ping.ok || !docs.ok) {
  console.log('\nWindows server firewall command:');
  console.log('  powershell -ExecutionPolicy Bypass -File .\\scripts\\open-windows-firewall.ps1');
  console.log('\nmacOS server firewall: allow incoming connections for Python/uvicorn or temporarily disable firewall for validation.');
  process.exit(1);
}
