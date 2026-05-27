import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { rootDir, sleep } from './lib.mjs';

const apiRoot = (process.env.WHISPER_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const durationMs = Number(process.env.WHISPER_STABILITY_DURATION_MS || 10 * 60 * 1000);
const intervalMs = Number(process.env.WHISPER_STABILITY_INTERVAL_MS || 10 * 1000);
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const reportDir = join(rootDir, 'test-reports', `stability-${stamp}`);
const reportPath = join(reportDir, 'Whisper-Stability-Watch.md');
mkdirSync(reportDir, { recursive: true });

const samples = [];
const deadline = Date.now() + durationMs;

while (Date.now() < deadline) {
  const started = Date.now();
  try {
    const response = await fetch(`${apiRoot}/api/v1/ping`, {
      signal: AbortSignal.timeout(Math.min(intervalMs, 10000)),
    });
    samples.push({
      at: new Date().toISOString(),
      ok: response.ok,
      status: response.status,
      ms: Date.now() - started,
    });
  } catch (error) {
    samples.push({
      at: new Date().toISOString(),
      ok: false,
      error: error.message,
      ms: Date.now() - started,
    });
  }
  await sleep(Math.min(intervalMs, Math.max(0, deadline - Date.now())));
}

const failures = samples.filter((sample) => !sample.ok);
const latencies = samples.filter((sample) => sample.ok).map((sample) => sample.ms);
const summary = {
  apiRoot,
  durationMs,
  intervalMs,
  samples: samples.length,
  failures: failures.length,
  averageMs: latencies.length
    ? Math.round(latencies.reduce((sum, value) => sum + value, 0) / latencies.length)
    : 0,
  maxMs: latencies.length ? Math.max(...latencies) : 0,
};

writeFileSync(
  reportPath,
  [
    '# Whisper Stability Watch',
    '',
    `- Result: ${failures.length === 0 ? 'PASS' : 'FAIL'}`,
    `- API: ${apiRoot}`,
    `- Duration: ${Math.round(durationMs / 1000)}s`,
    `- Interval: ${Math.round(intervalMs / 1000)}s`,
    `- Samples: ${samples.length}`,
    `- Failures: ${failures.length}`,
    `- Average latency: ${summary.averageMs}ms`,
    `- Max latency: ${summary.maxMs}ms`,
    '',
    '```json',
    JSON.stringify(samples, null, 2),
    '```',
    '',
  ].join('\n'),
);

console.log(`STABILITY_REPORT=${reportPath}`);
console.log(JSON.stringify(summary, null, 2));

if (failures.length > 0) {
  process.exit(1);
}
