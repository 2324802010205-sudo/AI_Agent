// Drive the INSTALLED AgentScope's Chat composer Skill picker and record what it shows.
// Read-only unless --select is given: --select only changes request-level selection (client
// state); it never enables, disables, imports or removes a library Skill.
//
// node scripts/capture-installed-skill-picker.mjs <exe> <data dir> <out dir> <label> <skill name> [--select]
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, mkdir, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch } from './native-harness.mjs';

const [executable, dataDir, out, label, skillName, flag] = process.argv.slice(2);
assert(executable && dataDir && out && label && skillName, 'usage: exe dataDir outDir label skillName [--select]');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = async (file) => createHash('sha256').update(await readFile(file)).digest('hex');
await mkdir(out, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const profileDir = await mkdtemp(path.join(os.tmpdir(), 'agentscope-picker-'));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir });
const record = { label, executable, skillName, steps: [] };
try {
  const { page, backend } = app;
  record.executable_sha256 = await sha(executable);
  record.backend_sha256 = await sha(backend.executable);
  record.backend_build_id = backend.health.backend_build_id;
  await page.setViewportSize({ width: 1480, height: 1000 });
  await page.getByRole('button', { name: 'Cuộc trò chuyện mới' }).first().click();
  const trigger = page.locator('.skill-manager-trigger');
  await trigger.waitFor({ timeout: 20000 });
  const state = async (step) => {
    const panel = page.getByRole('dialog', { name: 'Quản lý Skill' });
    const row = panel.locator('li').filter({ hasText: skillName }).first();
    const open = (await panel.count()) > 0;
    const entry = {
      step,
      composer_count_text: (await trigger.innerText()).trim(),
      chips: await page.locator('.selected-skills .skill-chip, .selected-skills > *').allInnerTexts().catch(() => []),
      chip_group_present: (await page.getByRole('group', { name: 'Skill đã chọn cho yêu cầu' }).count()) > 0,
      picker_open: open,
    };
    if (open && (await row.count())) {
      entry.row_text = (await row.innerText()).replace(/\s+/g, ' ');
      entry.switch_checked = await row.getByRole('switch').getAttribute('aria-checked');
      entry.row_buttons = await row.getByRole('button').allInnerTexts();
      entry.row_selected_attr = await row.getAttribute('data-selected');
    }
    record.steps.push(entry);
    return entry;
  };
  await state('initial');
  await page.screenshot({ path: path.join(out, `${label}-1-zero.png`) });
  await trigger.click();
  await state('picker-open');
  await page.screenshot({ path: path.join(out, `${label}-2-picker.png`) });
  if (flag === '--select') {
    const row = page.getByRole('dialog', { name: 'Quản lý Skill' }).locator('li').filter({ hasText: skillName }).first();
    await row.getByRole('switch').click();
    await page.waitForTimeout(800);
    await state('after-one-click-on-switch');
    await page.screenshot({ path: path.join(out, `${label}-3-one-selected.png`) });
    await page.keyboard.press('Escape');
    await state('picker-closed');
    await page.screenshot({ path: path.join(out, `${label}-4-composer-chip.png`) });
    const chip = page.getByRole('group', { name: 'Skill đã chọn cho yêu cầu' }).getByRole('button').first();
    if (await chip.count()) {
      await chip.click();
      await page.waitForTimeout(500);
      await state('after-chip-removed');
      await page.screenshot({ path: path.join(out, `${label}-5-chip-removed.png`) });
    }
  }
  await writeFile(path.join(out, `${label}.json`), JSON.stringify(record, null, 2));
  console.log(JSON.stringify(record, null, 2));
} finally {
  await closeNormally(app);
}
