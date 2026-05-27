import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright';

import { backendDir, desktopDir, requireBackendVenv, rootDir, sleep, venvPython } from './lib.mjs';

requireBackendVenv();

const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const reportDir = join(rootDir, 'test-reports', `whisper-e2e-${stamp}`);
const screenshotDir = join(reportDir, 'screenshots');
const runtimeDir = join(reportDir, 'runtime');
mkdirSync(screenshotDir, { recursive: true });
mkdirSync(runtimeDir, { recursive: true });

const backendUrl = 'http://127.0.0.1:8000';
const aliceUrl = 'http://127.0.0.1:1420';
const bobUrl = 'http://127.0.0.1:1421';
const databasePath = join(runtimeDir, 'e2e.db');
const uploadsPath = join(runtimeDir, 'uploads');
const testPassword = 'Password123!';
const userSuffix = Date.now().toString(36);
const alice = {
  username: `alice_${userSuffix}`,
  email: `alice_${userSuffix}@example.com`,
  password: testPassword,
};
const bob = {
  username: `bob_${userSuffix}`,
  email: `bob_${userSuffix}@example.com`,
  password: testPassword,
};

const checks = [];
const screenshots = [];
const platformLabel = process.platform === 'win32' ? 'Windows' : process.platform === 'darwin' ? 'macOS' : process.platform;
const children = [];
let browser;

function record(name, status, detail = '') {
  checks.push({ name, status, detail });
  console.log(`${status} ${name}${detail ? ` - ${detail}` : ''}`);
}

function findFiles(root, predicate, files = []) {
  if (!existsSync(root)) return files;
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    const fullPath = join(root, entry.name);
    if (entry.isDirectory()) {
      findFiles(fullPath, predicate, files);
    } else if (predicate(fullPath)) {
      files.push(fullPath);
    }
  }
  return files;
}

function recordReleaseArtifacts() {
  const targetDir = join(desktopDir, 'src-tauri', 'target', 'release');

  if (process.platform === 'darwin') {
    const releaseApp = join(targetDir, 'bundle', 'macos', 'whisper-desktop.app');
    const releaseDmg = findFiles(join(targetDir, 'bundle', 'dmg'), (file) => file.endsWith('.dmg'))[0];
    record('macOS Release .app 产物', existsSync(releaseApp) ? 'PASS' : 'WARN', releaseApp);
    record('macOS Release .dmg 产物', releaseDmg ? 'PASS' : 'WARN', releaseDmg || join(targetDir, 'bundle', 'dmg'));
    return;
  }

  if (process.platform === 'win32') {
    const releaseExe = join(targetDir, 'whisper-desktop.exe');
    const setupExe = findFiles(join(targetDir, 'bundle', 'nsis'), (file) => file.endsWith('.exe'))[0];
    const msi = findFiles(join(targetDir, 'bundle', 'msi'), (file) => file.endsWith('.msi'))[0];
    record('Windows Release .exe 产物', existsSync(releaseExe) ? 'PASS' : 'WARN', releaseExe);
    record('Windows Release NSIS setup 产物', setupExe ? 'PASS' : 'WARN', setupExe || join(targetDir, 'bundle', 'nsis'));
    record('Windows Release MSI 产物', msi ? 'PASS' : 'WARN', msi || join(targetDir, 'bundle', 'msi'));
    return;
  }

  const binaries = findFiles(targetDir, (file) => file.includes('whisper-desktop'));
  record(`${platformLabel} Release 产物`, binaries.length > 0 ? 'PASS' : 'WARN', binaries.join(', ') || targetDir);
}

function startProcess(name, command, args, options) {
  const child = spawn(command, args, {
    cwd: options.cwd,
    env: { ...process.env, ...options.env },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  child.stdout.on('data', (chunk) => process.stdout.write(`[${name}] ${chunk}`));
  child.stderr.on('data', (chunk) => process.stderr.write(`[${name}] ${chunk}`));
  children.push(child);
  return child;
}

async function waitForHttp(url, label, timeoutMs = 30_000) {
  const deadline = Date.now() + timeoutMs;
  let lastError = '';
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url);
      if (response.ok) {
        record(label, 'PASS', `${url} -> ${response.status}`);
        return;
      }
      lastError = `HTTP ${response.status}`;
    } catch (error) {
      lastError = error.message;
    }
    await sleep(500);
  }
  throw new Error(`${label} did not become ready: ${lastError}`);
}

async function api(path, options = {}) {
  const response = await fetch(`${backendUrl}/api/v1${path}`, options);
  const contentType = response.headers.get('content-type') || '';
  const body = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error(`${path} failed with ${response.status}: ${typeof body === 'string' ? body : JSON.stringify(body)}`);
  }
  return body;
}

async function screenshot(page, name, title) {
  const file = `${String(screenshots.length + 1).padStart(2, '0')}-${name}.png`;
  const path = join(screenshotDir, file);
  await page.screenshot({ path, fullPage: true });
  screenshots.push({ title, file: `screenshots/${file}` });
  record(`截图：${title}`, 'PASS', file);
}

async function registerViaUi(page, user, label, baseUrl) {
  await page.goto(`${baseUrl}/login`);
  await page.getByRole('button', { name: '注册' }).click();
  await page.locator('#register-username').fill(user.username);
  await page.locator('#register-email').fill(user.email);
  await page.locator('#register-password').fill(user.password);
  await page.locator('#register-confirm-password').fill(user.password);
  await page.locator('input[type="checkbox"]').check();
  await screenshot(page, `${label.toLowerCase()}-register`, `${label} 注册表单`);
  await page.getByRole('button', { name: '注册' }).click();
  await page.waitForURL('**/chat', { timeout: 12_000 });
  await page.getByText('选择一个联系人开始聊天').waitFor({ timeout: 10_000 });
  await screenshot(page, `${label.toLowerCase()}-chat-empty`, `${label} 登录后聊天页`);
  record(`${label} 注册并进入聊天页`, 'PASS', user.username);
}

async function tokenFromPage(page) {
  const token = await page.evaluate(() => window.localStorage.getItem('token'));
  if (!token) throw new Error('token missing from localStorage');
  return token;
}

async function userFromPage(page) {
  const raw = await page.evaluate(() => window.localStorage.getItem('user'));
  if (!raw) throw new Error('user missing from localStorage');
  return JSON.parse(raw);
}

function authHeaders(token) {
  return {
    Authorization: `Bearer ${token}`,
    'Content-Type': 'application/json',
  };
}

async function run() {
  rmSync(databasePath, { force: true });
  rmSync(uploadsPath, { recursive: true, force: true });

  startProcess('backend', venvPython, ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'], {
    cwd: backendDir,
    env: {
      DATABASE_URL: `sqlite:///${databasePath}`,
      UPLOADS_DIR: uploadsPath,
      CORS_ORIGINS: `${aliceUrl},${bobUrl},http://localhost:1420,http://localhost:1421`,
    },
  });
  startProcess('signal-alice', venvPython, ['scripts/signal_bridge.py', 'serve', '--host', '127.0.0.1', '--port', '8765', '--state-dir', join(runtimeDir, 'signal-alice')], {
    cwd: desktopDir,
  });
  startProcess('signal-bob', venvPython, ['scripts/signal_bridge.py', 'serve', '--host', '127.0.0.1', '--port', '8766', '--state-dir', join(runtimeDir, 'signal-bob')], {
    cwd: desktopDir,
  });
  startProcess('web-alice', 'npm', ['run', 'dev', '--', '--host', '127.0.0.1', '--port', '1420'], {
    cwd: desktopDir,
    env: {
      VITE_API_BASE_URL: backendUrl,
      VITE_WS_BASE_URL: 'ws://127.0.0.1:8000',
      VITE_SIGNAL_RUNTIME_URL: 'http://127.0.0.1:8765',
    },
  });
  startProcess('web-bob', 'npm', ['run', 'dev', '--', '--host', '127.0.0.1', '--port', '1421'], {
    cwd: desktopDir,
    env: {
      VITE_API_BASE_URL: backendUrl,
      VITE_WS_BASE_URL: 'ws://127.0.0.1:8000',
      VITE_SIGNAL_RUNTIME_URL: 'http://127.0.0.1:8766',
    },
  });

  await waitForHttp(`${backendUrl}/docs`, '后端 Swagger 可访问');
  await waitForHttp('http://127.0.0.1:8765/health', 'Alice Signal Runtime 可访问');
  await waitForHttp('http://127.0.0.1:8766/health', 'Bob Signal Runtime 可访问');
  await waitForHttp(`${aliceUrl}/login`, 'Alice Web 客户端可访问');
  await waitForHttp(`${bobUrl}/login`, 'Bob Web 客户端可访问');

  browser = await chromium.launch({
    headless: true,
    args: [
      '--use-fake-ui-for-media-stream',
      '--use-fake-device-for-media-stream',
    ],
  });
  const aliceContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const bobContext = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await aliceContext.grantPermissions(['camera', 'microphone'], { origin: aliceUrl });
  await bobContext.grantPermissions(['camera', 'microphone'], { origin: bobUrl });
  const setupPage = await aliceContext.newPage();
  const alicePage = await aliceContext.newPage();
  const bobPage = await bobContext.newPage();

  await setupPage.goto(`${aliceUrl}/server-setup`);
  await setupPage.locator('input[placeholder*="192.168.1.20"]').fill('127.0.0.1');
  await setupPage.getByRole('button', { name: '测试连接' }).click();
  await setupPage.getByText('连接成功，可以保存。').waitFor({ timeout: 8_000 });
  await screenshot(setupPage, 'server-setup-success', '服务器配置页连接成功');
  record('服务器地址自动派生 API/WebSocket', 'PASS', '127.0.0.1 -> http/ws :8000');

  await registerViaUi(alicePage, alice, 'Alice', aliceUrl);
  await registerViaUi(bobPage, bob, 'Bob', bobUrl);

  const aliceToken = await tokenFromPage(alicePage);
  const bobToken = await tokenFromPage(bobPage);
  const aliceUser = await userFromPage(alicePage);
  const bobUser = await userFromPage(bobPage);
  record('登录态写入本地存储', 'PASS', `Alice id=${aliceUser.id}; Bob id=${bobUser.id}`);

  await api('/contacts/request', {
    method: 'POST',
    headers: authHeaders(aliceToken),
    body: JSON.stringify({ to_user_id: Number(bobUser.id), message: 'E2E contact request' }),
  });
  const requests = await api('/requests?request_type=received', {
    headers: { Authorization: `Bearer ${bobToken}` },
  });
  const pending = requests.data.find((item) => item.status === 'pending' && Number(item.from_user_id) === Number(aliceUser.id));
  if (!pending) throw new Error('Bob did not receive Alice friend request');
  await api('/requests/handle', {
    method: 'POST',
    headers: authHeaders(bobToken),
    body: JSON.stringify({ request_id: pending.id, action: 'accept' }),
  });
  record('好友申请与联系人关系', 'PASS', `${alice.username} -> ${bob.username}`);

  await alicePage.reload();
  await bobPage.reload();
  await alicePage.getByText(bob.username).waitFor({ timeout: 12_000 });
  await bobPage.getByText(alice.username).waitFor({ timeout: 12_000 });
  await screenshot(alicePage, 'alice-contact-list', 'Alice 联系人列表');
  await screenshot(bobPage, 'bob-contact-list', 'Bob 联系人列表');

  await alicePage.getByText(bob.username).click();
  await alicePage.locator('textarea.message-textarea').fill(`E2E encrypted hello ${userSuffix}`);
  await screenshot(alicePage, 'alice-before-send', 'Alice 发送文本前');
  await alicePage.locator('button.send-btn').click();
  await alicePage.locator('.message-text', { hasText: `E2E encrypted hello ${userSuffix}` }).waitFor({ timeout: 10_000 });
  await bobPage.getByText(alice.username).click();
  await bobPage.locator('.message-text', { hasText: `E2E encrypted hello ${userSuffix}` }).waitFor({ timeout: 15_000 });
  await screenshot(bobPage, 'bob-received-message', 'Bob 收到实时文本消息');
  record('WebSocket + E2EE 文本消息链路', 'PASS', `E2E encrypted hello ${userSuffix}`);

  const history = await api(`/messages/history/${aliceUser.id}`, {
    headers: { Authorization: `Bearer ${bobToken}` },
  });
  const encryptedHistory = Array.isArray(history) && history.some((message) => (
    String(message.encryptedContent || message.encrypted_content || '').includes('signal_message')
  ));
  if (!encryptedHistory) throw new Error('Message history does not include Signal encrypted envelope');
  record('后端保存 Signal envelope 而非明文', 'PASS', 'history contains signal_message envelope');

  const filePayload = new FormData();
  filePayload.append('file', new Blob(['Whisper E2E file content'], { type: 'text/plain' }), 'whisper-e2e.txt');
  filePayload.append('to_id', String(bobUser.id));
  filePayload.append('encrypted_content', 'e2e-file-envelope');
  filePayload.append('message_type', 'file');
  const fileResponse = await fetch(`${backendUrl}/api/v1/upload/file`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${aliceToken}` },
    body: filePayload,
  });
  if (!fileResponse.ok) throw new Error(`file upload failed: ${fileResponse.status} ${await fileResponse.text()}`);
  record('文件上传接口', 'PASS', 'whisper-e2e.txt');

  const pngBytes = Uint8Array.from([
    137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82,
    0, 0, 0, 1, 0, 0, 0, 1, 8, 4, 0, 0, 0, 181, 28, 12, 2,
    0, 0, 0, 11, 73, 68, 65, 84, 120, 156, 99, 250, 207, 0, 0,
    2, 7, 1, 2, 154, 28, 49, 113, 0, 0, 0, 0, 73, 69, 78, 68,
    174, 66, 96, 130,
  ]);
  const imagePayload = new FormData();
  imagePayload.append('file', new Blob([pngBytes], { type: 'image/png' }), 'whisper-e2e.png');
  imagePayload.append('to_id', String(bobUser.id));
  imagePayload.append('encrypted_content', 'e2e-image-envelope');
  imagePayload.append('message_type', 'image');
  const imageResponse = await fetch(`${backendUrl}/api/v1/upload/image`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${aliceToken}` },
    body: imagePayload,
  });
  if (!imageResponse.ok) throw new Error(`image upload failed: ${imageResponse.status} ${await imageResponse.text()}`);
  record('图片上传接口', 'PASS', 'whisper-e2e.png');

  await alicePage.goto(`${aliceUrl}/chat`);
  await alicePage.getByTitle('设置').last().click();
  await alicePage.getByText('退出登录').waitFor({ timeout: 8_000 });
  await screenshot(alicePage, 'settings-page', '设置页');
  record('设置页与登出入口', 'PASS');

  await alicePage.goto(`${aliceUrl}/steganography`);
  await alicePage.getByText('图像隐写术工具').waitFor({ timeout: 8_000 });
  await alicePage.locator('.tab-button', { hasText: '嵌入信息' }).waitFor({ timeout: 8_000 });
  await alicePage.locator('.tab-button', { hasText: '提取信息' }).waitFor({ timeout: 8_000 });
  await screenshot(alicePage, 'steganography-page', '图像隐写术工具页');
  record('隐写工具页可访问', 'PASS', '前端页面可用');

  const sourceImage = readFileSync(join(desktopDir, 'src-tauri', 'icons', 'icon.png'));
  const stegoSecret = `hidden-${userSuffix}`;
  const embedPayload = new FormData();
  embedPayload.append('image', new Blob([sourceImage], { type: 'image/png' }), 'icon.png');
  embedPayload.append('secret_message', stegoSecret);
  embedPayload.append('password', 'stego-pass');
  const embedResponse = await fetch(`${backendUrl}/api/steganography/embed`, {
    method: 'POST',
    body: embedPayload,
  });
  if (!embedResponse.ok) throw new Error(`steganography embed failed: ${embedResponse.status} ${await embedResponse.text()}`);
  const stegoImage = await embedResponse.blob();
  const extractPayload = new FormData();
  extractPayload.append('image', stegoImage, 'stego.png');
  extractPayload.append('password', 'stego-pass');
  const extractResponse = await fetch(`${backendUrl}/api/steganography/extract`, {
    method: 'POST',
    body: extractPayload,
  });
  if (!extractResponse.ok) throw new Error(`steganography extract failed: ${extractResponse.status} ${await extractResponse.text()}`);
  const extractResult = await extractResponse.json();
  if (extractResult.secret_message !== stegoSecret) {
    throw new Error(`steganography round trip mismatch: ${JSON.stringify(extractResult)}`);
  }
  record('隐写后端嵌入/提取闭环', 'PASS', stegoSecret);

  const voicePage = await aliceContext.newPage();
  voicePage.on('dialog', (dialog) => dialog.accept());
  await voicePage.goto(`${aliceUrl}/voice-call/${bobUser.id}`);
  await voicePage.locator('.voice-call-page').waitFor({ timeout: 5_000 });
  const audioPermission = await voicePage.evaluate(async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    return true;
  });
  if (!audioPermission) throw new Error('microphone permission smoke check failed');
  await screenshot(voicePage, 'voice-call-page', '语音通话页面与麦克风权限');
  record('语音通话页面与麦克风权限', 'PASS', '已授权 fake microphone 并完成 getUserMedia');

  const videoPage = await bobContext.newPage();
  videoPage.on('dialog', (dialog) => dialog.accept());
  await videoPage.goto(`${bobUrl}/video-call/${aliceUser.id}`);
  await videoPage.locator('.video-call-container').waitFor({ timeout: 5_000 });
  const videoPermission = await videoPage.evaluate(async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: true });
    stream.getTracks().forEach((track) => track.stop());
    return true;
  });
  if (!videoPermission) throw new Error('camera/microphone permission smoke check failed');
  await screenshot(videoPage, 'video-call-page', '视频通话页面与摄像头/麦克风权限');
  record('视频通话页面与摄像头/麦克风权限', 'PASS', '已授权 fake camera/microphone 并完成 getUserMedia');

  recordReleaseArtifacts();
}

function writeReport(error) {
  const passCount = checks.filter((check) => check.status === 'PASS').length;
  const warnCount = checks.filter((check) => check.status === 'WARN').length;
  const failCount = checks.filter((check) => check.status === 'FAIL').length + (error ? 1 : 0);
  const status = error ? 'FAILED' : 'PASSED';
  const lines = [
    `# Whisper ${platformLabel} E2E 测试报告`,
    '',
    `- 测试时间: ${new Date().toLocaleString('zh-CN', { hour12: false })}`,
    `- 测试环境: ${platformLabel} / Node ${process.version}`,
    `- 后端: ${backendUrl}`,
    `- Alice 客户端: ${aliceUrl}`,
    `- Bob 客户端: ${bobUrl}`,
    `- 测试数据库: ${databasePath}`,
    `- 总结: ${status}; PASS ${passCount}; WARN ${warnCount}; FAIL ${failCount}`,
    '',
    '## 验证项',
    '',
    '| 状态 | 验证内容 | 说明 |',
    '| --- | --- | --- |',
    ...checks.map((check) => `| ${check.status} | ${check.name} | ${String(check.detail || '').replaceAll('|', '\\|')} |`),
  ];

  if (error) {
    lines.push(`| FAIL | E2E 执行 | ${String(error.stack || error.message).replaceAll('\n', '<br>').replaceAll('|', '\\|')} |`);
  }

  lines.push(
    '',
    '## 截图证明',
    '',
    ...screenshots.flatMap((shot) => [`### ${shot.title}`, '', `![${shot.title}](${shot.file})`, '']),
    '## 覆盖范围说明',
    '',
    `- 覆盖: 后端启动、Swagger、Signal Runtime、服务器配置页、双客户端注册登录、联系人申请/接受、联系人列表、实时文本消息、Signal envelope 持久化、文件上传、图片上传、设置页、隐写工具入口、隐写后端嵌入/提取闭环、语音/视频页面、摄像头/麦克风授权 smoke test、${platformLabel} Release 产物存在性。`,
    '- 限制: 自动化使用 Chromium fake media device 验证浏览器权限和页面入口；真实物理摄像头/麦克风质量、两台真实设备之间的 WebRTC 媒体互通仍建议人工复核。',
    '- 备注: 自动化报告使用独立临时 SQLite 数据库和临时上传目录，不污染日常开发数据。'
  );

  const reportPath = join(reportDir, 'Whisper-E2E-Test-Report.md');
  writeFileSync(reportPath, `${lines.join('\n')}\n`, 'utf8');
  console.log(`REPORT_PATH=${reportPath}`);
}

async function cleanup() {
  if (browser) await browser.close().catch(() => {});
  for (const child of children.reverse()) {
    if (!child.killed) child.kill('SIGTERM');
  }
  await sleep(500);
  for (const child of children) {
    if (!child.killed) child.kill('SIGKILL');
  }
}

try {
  await run();
  writeReport();
} catch (error) {
  record('E2E 执行', 'FAIL', error.message);
  writeReport(error);
  process.exitCode = 1;
} finally {
  await cleanup();
}
