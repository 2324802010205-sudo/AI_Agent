// Open one EXISTING research result in an INSTALLED AgentScope and capture how it is rendered.
// Read-only with respect to experiment evidence: it only opens the conversation that holds the card.
//
// node scripts/capture-installed-result.mjs <installed exe> <data dir> <experiment id> <out dir> <label>
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, waitFor } from './native-harness.mjs';

const [executable, dataDir, experimentId, out, label] = process.argv.slice(2);
assert(executable && dataDir && experimentId && out && label, 'usage: exe dataDir experimentId outDir label');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = async (file) => createHash('sha256').update(await readFile(file)).digest('hex');
await mkdir(out, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
// A scratch WebView2 profile keeps the user's own profile untouched.
const profileDir = await mkdtemp(path.join(os.tmpdir(), 'agentscope-capture-'));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir });
const record = { label, executable, experimentId, captured_at: new Date().toISOString() };
try {
  const { page, backend, api } = app;
  record.executable_sha256 = await sha(executable);
  record.backend_executable = backend.executable;
  record.backend_sha256 = await sha(backend.executable);
  record.health = backend.health;
  const experiment = await api(`/experiments/${experimentId}`);
  record.model = experiment.model;
  record.state = experiment.state;
  record.conditions = Object.fromEntries(
    Object.entries(experiment.conditions).map(([name, item]) => [
      name,
      {
        raw_headline: item.assessment?.headline,
        raw_title: item.assessment?.title,
        display_case: item.display?.case ?? null,
        display_title: item.display?.title ?? null,
      },
    ]),
  );
  await page.getByRole('button', { name: 'Lịch sử & Kết quả' }).click();
  const rows = page.locator('.experiment-row');
  try {
    await rows.first().waitFor({ timeout: 15000 });
  } catch (error) {
    await page.screenshot({ path: path.join(out, `${label}-history-failure.png`) });
    record.history_text = (await page.locator('body').innerText()).slice(0, 1500);
    console.log(JSON.stringify(record, null, 2));
    throw error;
  }
  // Rows are listed newest first and show the model; match on the run's own model and time.
  const when = new Date(experiment.created_at);
  const texts = await rows.allInnerTexts();
  const index = texts.findIndex((text) => text.includes(experiment.model) && text.includes(String(when.getMinutes()).padStart(2, '0')));
  record.history_row_index = index;
  assert(index >= 0, `history row for ${experiment.model} not found in ${JSON.stringify(texts.slice(0, 4))}`);
  await rows.nth(index).getByRole('button', { name: /Mở/ }).click();
  // A conversation can hold several research cards (e.g. a cancelled run and a completed one).
  // Builds that tag cards with their run id are matched exactly; older builds by model.
  await waitFor(async () => (await page.locator('.experiment-card').count()) > 0, 20000, 'experiment card');
  const tagged = page.locator(`[data-experiment-id="${experimentId}"]`);
  const byModel = page.locator('.experiment-card').filter({ hasText: experiment.model });
  record.cards_in_conversation = await page.locator('.experiment-card').count();
  record.card_matched_by = (await tagged.count()) ? 'experiment_id' : 'model';
  const card = ((await tagged.count()) ? tagged : byModel).first();
  assert((await card.count()) > 0, 'no card for this run');
  await page.setViewportSize({ width: 1480, height: 2400 });
  await card.scrollIntoViewIfNeeded();
  record.verdicts = await card.locator(".experiment-verdict").allInnerTexts();
  record.card_text_has_raw_error_claim = /sai ngay cả khi không có Skill/.test(await card.innerText());
  // WebView2 does not render element screenshots taller than the viewport, so capture the
  // viewport at the places that matter: verdict, per-dimension panel and conclusion.
  const shots = {};
  const take = async (name, locator) => {
    if (!(await locator.count())) return;
    await locator.first().scrollIntoViewIfNeeded();
    await locator.first().evaluate((node) => node.scrollIntoView({ block: 'center' }));
    shots[name] = path.join(out, `${label}-${name}.png`);
    await page.screenshot({ path: shots[name] });
  };
  await take('verdict', card.locator('.experiment-verdict'));
  for (const summary of await card.locator('details:not([open]) > summary').all()) await summary.click().catch(() => {});
  await take('dimensions', card.getByText('Các chiều đánh giá độc lập'));
  await take('details', card.getByText('Phân loại thô (giữ nguyên)'));
  await take('conclusion', card.locator('.experiment-conclusion'));
  record.screenshots = shots;
  await writeFile(path.join(out, `${label}.json`), JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
} finally {
  await closeNormally(app);
}
