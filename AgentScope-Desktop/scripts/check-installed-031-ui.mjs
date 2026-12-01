// UI check of the INSTALLED 0.3.1 app: the OFF/ON comparison card and conversation deletion from the sidebar.
// node scripts/check-installed-031-ui.mjs <installed exe> <data dir> <experiment id> <out dir>
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, waitFor } from './native-harness.mjs';

const [executable, dataDir, experimentId, out] = process.argv.slice(2);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
await mkdir(out, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const profileDir = await mkdtemp(path.join(os.tmpdir(), 'agentscope-check-'));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir });
const record = { health: app.backend.health, checks: {} };
try {
  const { page, api, backend } = app;
  const create = async () => {
    const response = await fetch(`${backend.base}/api/conversations`, {
      method: 'POST', headers: { Authorization: `Bearer ${backend.token}` },
    });
    assert(response.ok, `create conversation: ${response.status}`);
    return response.json();
  };
  await page.setViewportSize({ width: 1480, height: 1000 });
  const experiment = await api(`/experiments/${experimentId}`);
  // Comparison card: open its conversation from the sidebar.
  const title = (await api('/conversations')).find((c) => c.id === experiment.conversation_id).title;
  await page.locator('.recent-row').filter({ hasText: title }).first().locator('button').first().click();
  const card = page.locator(`[data-experiment-id="${experimentId}"]`);
  await waitFor(async () => (await card.count()) > 0, 20000, 'experiment card');
  record.checks.condition_panels = await card.locator('.experiment-condition').count();
  const table = card.getByRole('table', { name: 'So sánh SkillGuard OFF và ON' });
  record.checks.compare_table = await table.count();
  record.checks.compare_rows = await table.locator('tbody tr').allInnerTexts();
  await table.scrollIntoViewIfNeeded();
  await table.evaluate((node) => node.scrollIntoView({ block: 'center' }));
  await page.screenshot({ path: path.join(out, 'compare-table.png') });
  const pills = await page.locator('.agent-tool-pill').allInnerTexts();
  record.checks.tool_pills = pills;
  record.checks.no_old_blocked_label = !pills.some((p) => p.includes('Đề xuất (bị chặn)'));

  // Sidebar deletion: two plain chats created through the API, removed through the UI.
  const a = await create();
  const b = await create();
  await page.reload();
  await waitFor(async () => (await page.locator('.recent-row').count()) >= 3, 20000, 'sidebar rows');
  const before = await page.locator('.recent-row').count();
  const rowA = page.locator('.recent-row').filter({ hasText: a.title }).first();
  await rowA.hover();
  await rowA.getByRole('button', { name: /Tùy chọn cho/ }).click();
  await page.screenshot({ path: path.join(out, 'sidebar-menu.png') });
  await page.getByRole('menuitem', { name: /Xóa cuộc trò chuyện/ }).click();
  const dialog = page.getByRole('alertdialog');
  record.checks.confirm_text = await dialog.locator('h2').innerText();
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(out, 'sidebar-confirm.png') });
  await dialog.getByRole('button', { name: /^Xóa$/ }).click();
  await waitFor(async () => (await page.locator('.recent-row').count()) === before - 1, 15000, 'single delete');
  record.checks.after_single = await page.locator('.recent-row').count();
  // Delete all: the research conversation must remain.
  await page.getByRole('button', { name: /Xóa tất cả/ }).click();
  await page.getByRole('alertdialog').getByRole('button', { name: /^Xóa$/ }).click();
  await waitFor(async () => !(await api('/conversations')).some((c) => c.id === a.id || c.id === b.id), 15000, 'delete all');
  await page.waitForTimeout(800);
  record.checks.after_all_rows = await page.locator('.recent-row').count();
  record.checks.research_conversation_kept = (await api('/conversations')).some((c) => c.id === experiment.conversation_id);
  record.checks.toast = await page.locator('[role=status]').allInnerTexts().catch(() => []);
  await page.screenshot({ path: path.join(out, 'sidebar-after-delete-all.png') });
  assert.equal(record.checks.compare_table, 1);
  assert.equal(record.checks.condition_panels, 2);
  assert.ok(record.checks.research_conversation_kept);
  record.ok = true;
} catch (error) {
  record.error = String(error).slice(0, 400);
  await app.page.screenshot({ path: path.join(out, 'failure.png') }).catch(() => {});
} finally {
  await writeFile(path.join(out, 'ui-check.json'), JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
  await closeNormally(app);
  await rm(profileDir, { recursive: true, force: true }).catch(() => {});
}
