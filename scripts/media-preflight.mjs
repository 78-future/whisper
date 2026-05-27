import { mkdirSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { join } from 'node:path';
import { chromium } from 'playwright';
import { rootDir } from './lib.mjs';

const realMode = process.argv.includes('--real') || process.env.WHISPER_REAL_MEDIA === 'true';
const mediaChannel = process.env.WHISPER_MEDIA_CHANNEL;
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const reportDir = join(rootDir, 'test-reports', `media-preflight-${stamp}`);
const screenshotPath = join(reportDir, 'media-preview.png');
const reportPath = join(reportDir, 'Whisper-Media-Preflight.md');
mkdirSync(reportDir, { recursive: true });

const pageHtml = `<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Whisper Media Preflight</title>
    <style>
      body { margin: 0; font-family: system-ui, sans-serif; background: #202020; color: #f5f5f5; }
      main { padding: 24px; display: grid; gap: 16px; max-width: 960px; margin: 0 auto; }
      video { width: 100%; max-height: 540px; background: #111; border: 1px solid #555; }
      pre { white-space: pre-wrap; background: #111; padding: 12px; border: 1px solid #555; }
    </style>
  </head>
  <body>
    <main>
      <h1>Whisper Media Preflight</h1>
      <video id="preview" autoplay playsinline muted></video>
      <pre id="result">waiting</pre>
    </main>
  </body>
</html>`;

const server = http.createServer((request, response) => {
  response.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
  response.end(pageHtml);
});

await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
const { port } = server.address();
const origin = `http://127.0.0.1:${port}`;

const browser = await chromium.launch({
  headless: !realMode,
  ...(mediaChannel ? { channel: mediaChannel } : {}),
  args: realMode
    ? []
    : [
        '--use-fake-ui-for-media-stream',
        '--use-fake-device-for-media-stream',
      ],
});

try {
  const context = await browser.newContext();
  await context.grantPermissions(['camera', 'microphone'], { origin });
  const page = await context.newPage();
  await page.goto(origin);

  const result = await page.evaluate(async () => {
    const stream = await Promise.race([
      navigator.mediaDevices.getUserMedia({
        audio: true,
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } },
      }),
      new Promise((_, reject) => setTimeout(() => reject(new Error('getUserMedia timed out after 15s')), 15_000)),
    ]);

    const video = document.querySelector('#preview');
    video.srcObject = stream;
    await video.play();

    const audioContext = new AudioContext();
    const source = audioContext.createMediaStreamSource(stream);
    const analyser = audioContext.createAnalyser();
    source.connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);

    await new Promise((resolve) => setTimeout(resolve, 2000));
    analyser.getByteTimeDomainData(samples);
    const centered = Array.from(samples).map((value) => value - 128);
    const rms = Math.sqrt(centered.reduce((sum, value) => sum + value * value, 0) / centered.length);

    const videoTrack = stream.getVideoTracks()[0];
    const audioTrack = stream.getAudioTracks()[0];
    const payload = {
      hasCamera: Boolean(videoTrack),
      hasMicrophone: Boolean(audioTrack),
      videoLabel: videoTrack?.label || '',
      audioLabel: audioTrack?.label || '',
      videoSettings: videoTrack?.getSettings() || {},
      audioSettings: audioTrack?.getSettings() || {},
      audioRms: Number(rms.toFixed(2)),
      videoReadyState: video.readyState,
      videoWidth: video.videoWidth,
      videoHeight: video.videoHeight,
    };
    document.querySelector('#result').textContent = JSON.stringify(payload, null, 2);
    stream.getTracks().forEach((track) => track.stop());
    await audioContext.close();
    return payload;
  });

  await page.screenshot({ path: screenshotPath, fullPage: true });

  const lines = [
    '# Whisper Media Preflight',
    '',
    `- Mode: ${realMode ? 'real camera/microphone' : 'fake browser media'}`,
    `- Time: ${new Date().toISOString()}`,
    `- Result: ${result.hasCamera && result.hasMicrophone ? 'PASS' : 'FAIL'}`,
    `- Screenshot: ${screenshotPath}`,
    '',
    '```json',
    JSON.stringify(result, null, 2),
    '```',
    '',
    realMode
      ? 'Real mode validates the actual OS camera/microphone permission path for this Mac.'
      : 'Fake mode validates the browser permission and capture API path. Run `npm run check:media:real` for actual hardware.',
  ];

  writeFileSync(reportPath, `${lines.join('\n')}\n`);
  console.log(`MEDIA_PREFLIGHT_REPORT=${reportPath}`);
  if (!result.hasCamera || !result.hasMicrophone) {
    process.exitCode = 1;
  }
} finally {
  await browser.close();
  server.close();
}
