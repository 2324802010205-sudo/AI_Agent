import assert from 'node:assert/strict';
import { createHash, randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect } from '@playwright/test';
import { closeNormally, launch } from './native-harness.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const executable = process.env.AGENTSCOPE_NATIVE_EXE;
const expectedSidecar = process.env.AGENTSCOPE_EXPECT_BACKEND_ARTIFACT;
assert(executable && expectedSidecar, 'Set the installed executable and expected Backend artifact');
const dataDir = path.join(root, 'artifacts', `installed-deployment-${randomUUID()}`);
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const app = await launch({ executable, root, dataDir, cdpPort });
try {
  const { page, backend } = app;
  const hash = async (file) => createHash('sha256').update(await readFile(file)).digest('hex');
  const build = `sha256:${await hash(expectedSidecar)}`;
  assert.equal(path.resolve(backend.executable).toLowerCase(), path.join(path.dirname(executable), 'agentscope-backend.exe').toLowerCase());
  assert.equal(`sha256:${await hash(backend.executable)}`, build);
  assert.equal(backend.health.backend_build_id, build);
  const identity = page.getByTestId('deployment-identity');
  await expect(identity).toContainText('autonomous-v4');
  await expect(identity).toHaveAttribute('title', build);
  for (const mode of ['Unprotected Model Test', 'Protected Test', 'So sánh cả hai', 'Chat thường']) {
    const option = page.getByRole('radio', { name: mode, exact: true });
    await option.click();
    await expect(option).toBeChecked();
  }

  const waitForGet = (route) => page.waitForResponse((response) =>
    new URL(response.url()).pathname === `/api${route}` && response.request().method() === 'GET' && response.ok());
  const routes = [];
  async function open(control, paths) {
    const observed = paths.map(waitForGet);
    await control.click();
    await Promise.all(observed);
    routes.push(...paths);
  }

  await open(page.getByRole('button', { name: 'Lịch sử & Kết quả' }), ['/experiments']);
  const functional = page.getByText('Đối chứng chức năng Gemini', { exact: true });
  await open(functional, ['/research/functional']);
  await open(page.getByText('Bằng chứng nghiên cứu đã nhập', { exact: true }), ['/research/evidence-imports']);
  await page.getByText('Kiểm thử SkillGuard offline', { exact: true }).click();
  await open(page.getByRole('button', { name: 'Chạy kiểm tra offline' }), ['/research/offline-checks']);
  await open(page.getByRole('button', { name: 'Nghiên cứu nâng cao' }), ['/isolated-lab/status', '/isolated-lab/trials']);
  await expect(page.getByTestId('research-entry-protocol')).toHaveText('isolated-acp-studies');
  await open(page.getByRole('tab', { name: /Đánh giá PI/ }), ['/evaluation/status', '/evaluation']);
  await expect(page.getByTestId('research-entry-protocol')).toHaveText('answer-integrity');
  await open(page.getByRole('tab', { name: /Lab nghiên cứu/ }), ['/lab/status', '/lab/plans']);
  await expect(page.getByTestId('research-entry-protocol')).toHaveText('vm-security-research');
  await page.getByRole('button', { name: 'Cài đặt', exact: true }).click();
  await expect(page.getByText(build, { exact: true })).toBeVisible();
  await expect(page.getByText(backend.health.mcp_server_sha256, { exact: true })).toBeVisible();

  // A stale build is rejected by the installed API before assessing the submission.
  const blocked = await page.evaluate(async (base) => {
    const connection = await window.__TAURI_INTERNALS__.invoke('backend_connection');
    const response = await fetch(`${base}/api/experiments`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${connection.token}`,
        'Content-Type': 'application/json',
        'X-AgentScope-Research-Protocol': 'autonomous-v4',
        'X-AgentScope-Backend-Build': 'stale-build',
      },
      body: '{}',
    });
    return response.status;
  }, backend.base);
  assert.equal(blocked, 409);
  console.log(JSON.stringify({ executable, backend: backend.executable, build, health: backend.health, routes, staleBuildStatus: blocked }, null, 2));
} finally {
  await closeNormally(app);
}
