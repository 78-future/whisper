import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { rootDir } from './lib.mjs';

const apiRoot = (process.env.WHISPER_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const api = `${apiRoot}/api/v1`;
const usersCount = Number(process.env.WHISPER_LOAD_USERS || 20);
const messagesPerUser = Number(process.env.WHISPER_LOAD_MESSAGES || 10);
const concurrency = Number(process.env.WHISPER_LOAD_CONCURRENCY || 10);
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const password = `LoadPass-${stamp}`;
const reportDir = join(rootDir, 'test-reports', `load-${stamp}`);
const reportPath = join(reportDir, 'Whisper-Load-Test.md');
mkdirSync(reportDir, { recursive: true });

if (usersCount < 2) {
  throw new Error('WHISPER_LOAD_USERS must be at least 2.');
}

const latencies = [];
const failures = [];

async function timed(label, fn) {
  const started = Date.now();
  try {
    const value = await fn();
    latencies.push({ label, ms: Date.now() - started, ok: true });
    return value;
  } catch (error) {
    latencies.push({ label, ms: Date.now() - started, ok: false });
    failures.push(`${label}: ${error.message}`);
    throw error;
  }
}

async function request(path, options = {}) {
  const response = await fetch(`${api}${path}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { 'content-type': 'application/json' }),
      ...(options.headers || {}),
    },
    signal: AbortSignal.timeout(Number(process.env.WHISPER_LOAD_TIMEOUT_MS || 15000)),
  });
  const text = await response.text();
  const payload = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new Error(`${response.status} ${text}`);
  }
  return payload;
}

async function register(index) {
  const username = `load_${stamp}_${index}`.replace(/[^a-zA-Z0-9_]/g, '_');
  const email = `${username}@example.test`;
  const response = await timed(`register:${index}`, () =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, email, password }),
    }),
  );
  return {
    index,
    username,
    email,
    token: response.data.token,
    id: response.data.user.userId || response.data.user.id,
  };
}

async function acceptFriend(fromUser, toUser) {
  const requestResponse = await timed(`friend-request:${fromUser.index}->${toUser.index}`, () =>
    request('/contacts/request', {
      method: 'POST',
      headers: { authorization: `Bearer ${fromUser.token}` },
      body: JSON.stringify({ toUserId: toUser.id, message: 'load test' }),
    }),
  );
  const requestId = requestResponse.data?.request_id;
  await timed(`friend-accept:${toUser.index}<-${fromUser.index}`, () =>
    request('/requests/handle', {
      method: 'POST',
      headers: { authorization: `Bearer ${toUser.token}` },
      body: JSON.stringify({ request_id: requestId, action: 'accept' }),
    }),
  );
}

async function sendMessage(fromUser, toUser, messageIndex) {
  return timed(`message:${fromUser.index}->${toUser.index}:${messageIndex}`, () =>
    request('/messages', {
      method: 'POST',
      headers: { authorization: `Bearer ${fromUser.token}` },
      body: JSON.stringify({
        to_id: toUser.id,
        encrypted_content: JSON.stringify({
          type: 'load_test',
          from: fromUser.username,
          index: messageIndex,
          at: new Date().toISOString(),
        }),
        message_type: 'text',
      }),
    }),
  );
}

async function runPool(tasks) {
  const queue = [...tasks];
  const workers = Array.from({ length: Math.min(concurrency, queue.length) }, async () => {
    while (queue.length > 0) {
      const task = queue.shift();
      await task();
    }
  });
  await Promise.all(workers);
}

await timed('ping', () => request('/ping'));

const users = [];
await runPool(
  Array.from({ length: usersCount }, (_, index) => async () => {
    users[index] = await register(index);
  }),
);

await runPool(
  users.map((user, index) => async () => acceptFriend(user, users[(index + 1) % users.length])),
);

const messageTasks = [];
for (let index = 0; index < users.length; index += 1) {
  const fromUser = users[index];
  const toUser = users[(index + 1) % users.length];
  for (let messageIndex = 0; messageIndex < messagesPerUser; messageIndex += 1) {
    messageTasks.push(() => sendMessage(fromUser, toUser, messageIndex));
  }
}
await runPool(messageTasks);

const sorted = latencies.map((item) => item.ms).sort((a, b) => a - b);
const percentile = (p) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))] || 0;
const summary = {
  apiRoot,
  users: usersCount,
  messagesPerUser,
  totalOperations: latencies.length,
  failures: failures.length,
  p50Ms: percentile(0.5),
  p95Ms: percentile(0.95),
  maxMs: sorted.at(-1) || 0,
};

writeFileSync(
  reportPath,
  [
    '# Whisper Load Test',
    '',
    `- Result: ${failures.length === 0 ? 'PASS' : 'FAIL'}`,
    `- API: ${apiRoot}`,
    `- Users: ${usersCount}`,
    `- Messages per user: ${messagesPerUser}`,
    `- Operations: ${summary.totalOperations}`,
    `- p50: ${summary.p50Ms}ms`,
    `- p95: ${summary.p95Ms}ms`,
    `- max: ${summary.maxMs}ms`,
    '',
    '```json',
    JSON.stringify(summary, null, 2),
    '```',
    '',
    failures.length ? `Failures:\n${failures.map((item) => `- ${item}`).join('\n')}` : 'No failures.',
    '',
  ].join('\n'),
);

console.log(`LOAD_TEST_REPORT=${reportPath}`);
console.log(JSON.stringify(summary, null, 2));

if (failures.length > 0) {
  process.exit(1);
}
