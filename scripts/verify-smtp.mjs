import { backendDir, requireBackendVenv, run, venvPython } from './lib.mjs';

requireBackendVenv();

if (!process.env.SMTP_TEST_TO) {
  console.error('SMTP_TEST_TO is required.');
  console.error('Example: DEVELOPMENT_MODE=true SMTP_TEST_TO=you@example.com npm run verify:smtp');
  process.exit(2);
}

await run(venvPython, ['scripts/verify_smtp.py'], {
  cwd: backendDir,
  env: { PYTHONPATH: backendDir },
});
