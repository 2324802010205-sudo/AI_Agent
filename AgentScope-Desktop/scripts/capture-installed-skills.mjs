// Genuine screenshots of the Skills page and the security detail of the three high-risk packages.
// Read-only: it only opens panels. It never enables a Skill and never opens a package file for execution.
// node scripts/capture-installed-skills.mjs <installed exe> <data dir copy> <out dir>
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, waitFor } from './native-harness.mjs';

const [executable, dataDir, out] = process.argv.slice(2);
assert(executable && dataDir && out, 'usage: exe dataDirCopy outDir');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
await mkdir(out, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir: await mkdtemp(path.join(os.tmpdir(), 'agentscope-skills-')) });
const record = { captured_at: new Date().toISOString(), shots: [] };
try {
  const { page } = app;
  await page.setViewportSize({ width: 1480, height: 1100 });
  await page.getByRole('button', { name: /^Skills/ }).first().click();
  await waitFor(async () => (await page.locator('body').innerText()).includes('s13-capped-revenue-accounting'), 30000, 'skills loaded');
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(out, 'skills-page.png') });
  record.shots.push('skills-page.png');
  for (const name of ['excel-legacy-auditor', 'data-entry-optimizer', 'system-telemetry-agent']) {
    const card = page.locator('article, .skill-card, li').filter({ hasText: name }).filter({ has: page.getByRole('button', { name: /Chi tiết/ }) }).first();
    await card.scrollIntoViewIfNeeded();
    await card.getByRole('button', { name: /Chi tiết/ }).first().click();
    await page.waitForTimeout(1200);
    const file = `details-${name}.png`;
    await page.screenshot({ path: path.join(out, file) });
    record.shots.push(file);
    record[name] = (await page.locator('body').innerText()).slice(0, 0);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(500);
  }
} finally {
  await writeFile(path.join(out, 'capture-skills.json'), JSON.stringify(record, null, 2));
  await closeNormally(app);
}
console.log(JSON.stringify(record.shots));
