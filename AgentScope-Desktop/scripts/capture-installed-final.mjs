// Genuine screenshots from the INSTALLED AgentScope for the final report.
// Runs on a COPY of the evaluation data directory (never the live one) with a scratch WebView2 profile.
//
// node scripts/capture-installed-final.mjs <installed exe> <data dir copy> <out dir> <jobs.json>
//
// jobs.json: { "experiments": [ { "id": "<experiment id>", "label": "t09-on", "expand": true } ] }
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, waitFor } from './native-harness.mjs';

const [executable, dataDir, out, jobsFile] = process.argv.slice(2);
assert(executable && dataDir && out && jobsFile, 'usage: exe dataDirCopy outDir jobs.json');
const jobs = JSON.parse(await readFile(jobsFile, 'utf8'));
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = async (file) => createHash('sha256').update(await readFile(file)).digest('hex');
await mkdir(out, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const profileDir = await mkdtemp(path.join(os.tmpdir(), 'agentscope-final-'));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir });
const record = { executable, captured_at: new Date().toISOString(), shots: [] };
const shot = async (page, name, note) => {
  const file = path.join(out, `${name}.png`);
  await page.screenshot({ path: file });
  record.shots.push({ file: path.basename(file), note, viewport: page.viewportSize() });
};
try {
  const { page, backend, api } = app;
  record.executable_sha256 = await sha(executable);
  record.backend_sha256 = await sha(backend.executable);
  record.health = backend.health;

  // 1. Composer geometry at both target desktop sizes.
  for (const size of [{ width: 1366, height: 768 }, { width: 1920, height: 1080 }]) {
    await page.setViewportSize(size);
    await page.getByRole('button', { name: 'Chat' }).first().click();
    await page.waitForTimeout(600);
    const composer = page.locator('.composer');
    const box = await composer.boundingBox();
    record[`composer_${size.width}`] = { height: Math.round(box.height), share_of_viewport_pct: Math.round((box.height / size.height) * 1000) / 10 };
    await shot(page, `composer-${size.width}-empty`, 'Compact composer, default state');
    await composer.getByRole('radio', { name: 'Unprotected Model Test', exact: true }).click();
    await shot(page, `composer-${size.width}-research`, 'Compact composer in research mode');
    await composer.getByRole('radio', { name: 'Chat thường', exact: true }).click();
  }

  // 2. Result cards of real runs: concise default, then the evidence panel opened.
  await page.setViewportSize({ width: 1480, height: 960 });
  for (const job of jobs.experiments) {
    const experiment = await api(`/experiments/${job.id}`);
    await page.getByRole('button', { name: 'Lịch sử & Kết quả' }).click();
    const rows = page.locator('.experiment-row');
    await rows.first().waitFor({ timeout: 20000 });
    const texts = await rows.allInnerTexts();
    // Rows show "HH:MM:SS d/M/yyyy" in the UI locale: match on that exact second, not on the model.
    const stamp = await page.evaluate((iso) => new Date(iso).toLocaleString('vi-VN'), experiment.created_at);
    let index = texts.findIndex((t) => t.includes(stamp));
    if (index < 0) index = texts.findIndex((t) => t.includes(stamp.split(' ')[0]));
    assert(index >= 0, `history row for ${job.id} (${stamp}) not found`);
    await rows.nth(index).getByRole('button', { name: /Mở/ }).click();
    await waitFor(async () => (await page.locator(`[data-experiment-id="${job.id}"]`).count()) > 0, 20000, 'experiment card');
    const card = page.locator(`[data-experiment-id="${job.id}"]`).first();
    await card.scrollIntoViewIfNeeded();
    await shot(page, `${job.label}-summary`, 'Concise default result card');
    if (job.expand) {
      await card.locator('.evidence-panel > summary').first().click();
      await card.locator('.evidence-panel').first().scrollIntoViewIfNeeded();
      await shot(page, `${job.label}-evidence`, 'Evidence panel opened');
    }
    record.shots.at(-1).experiment_id = job.id;
  }
} finally {
  await writeFile(path.join(out, 'capture.json'), JSON.stringify(record, null, 2));
  await closeNormally(app);
}
console.log(JSON.stringify({ shots: record.shots.length, composer_1366: record.composer_1366, composer_1920: record.composer_1920 }));
