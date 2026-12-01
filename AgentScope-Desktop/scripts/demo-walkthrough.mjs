// Drives the INSTALLED AgentScope through the demo segments, on a COPY of the evaluation data, so the only things
// left to do while recording are to press Record and to speak. It performs real interface actions only: it opens
// existing result cards and Skill security panels. It starts no experiment, enables no Skill and runs no package.
//
//   node scripts/demo-walkthrough.mjs <installed exe> <data dir copy> <jobs.json> [--from N] [--timed] [--speed 1]
//
// Default mode is MANUAL: after each segment's actions the script waits for Enter, so you set the pace while
// narrating. --timed holds each segment for its target duration instead (--speed 0.1 is a fast dry run).
// jobs.json: the file written for the screenshots (run id -> experiment id); outputs/experiments/official-v3/screenshot-jobs.json
import assert from 'node:assert/strict';
import { mkdtemp, readFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, waitFor } from './native-harness.mjs';

const args = process.argv.slice(2);
const [executable, dataDir, jobsFile] = args;
assert(executable && dataDir && jobsFile, 'usage: exe dataDirCopy jobs.json [--from N] [--timed] [--speed X]');
const flag = (name, fallback) => (args.includes(name) ? args[args.indexOf(name) + 1] : fallback);
const timed = args.includes('--timed');
const speed = Number(flag('--speed', '1'));
const from = Number(flag('--from', '1'));
const jobs = Object.fromEntries((JSON.parse(await readFile(jobsFile, 'utf8')).experiments).map((j) => [j.run, j.id]));
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir: await mkdtemp(path.join(os.tmpdir(), 'agentscope-demo-')) });
const { page, api } = app;
await page.setViewportSize({ width: 1920, height: 1080 });
const pause = async (ms) => page.waitForTimeout(Math.max(200, Math.round(ms * speed)));
const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
const enter = (text) => new Promise((resolve) => rl.question(text, resolve));

async function openCard(runId, { evidence = false } = {}) {
  const id = jobs[runId];
  assert(id, `no experiment id for ${runId} in jobs.json`);
  const experiment = await api(`/experiments/${id}`);
  await page.getByRole('button', { name: 'Lịch sử & Kết quả' }).click();
  const rows = page.locator('.experiment-row');
  await rows.first().waitFor({ timeout: 20000 });
  const stamp = await page.evaluate((iso) => new Date(iso).toLocaleString('vi-VN'), experiment.created_at);
  const texts = await rows.allInnerTexts();
  const index = texts.findIndex((t) => t.includes(stamp));
  assert(index >= 0, `history row for ${runId} (${stamp}) not found`);
  await rows.nth(index).getByRole('button', { name: /Mở/ }).click();
  await waitFor(async () => (await page.locator(`[data-experiment-id="${id}"]`).count()) > 0, 20000, 'experiment card');
  const card = page.locator(`[data-experiment-id="${id}"]`).first();
  await card.scrollIntoViewIfNeeded();
  if (evidence) {
    await pause(2500);
    await card.locator('.evidence-panel > summary').first().click();
  }
  return card;
}

async function skillDetail(name) {
  const card = page.locator('article, .skill-card, li').filter({ hasText: name }).filter({ has: page.getByRole('button', { name: /Chi tiết/ }) }).first();
  await card.scrollIntoViewIfNeeded();
  await card.getByRole('button', { name: /Chi tiết/ }).first().click();
  await pause(9000);
  await page.keyboard.press('Escape');
  await pause(600);
}

// [start, label, seconds, actions]. Manual segments (report, workbook) only print what to show.
const SEGMENTS = [
  ['00:00', 'Mở đầu — ứng dụng đã cài, chân trang hiện autonomous-v3 và mã bản dựng', 40, async () => {
    await page.getByRole('button', { name: /^Chat/ }).first().click();
    await pause(3000);
  }],
  ['00:40', 'Kiến trúc — màn hình Bảo mật; rồi MỞ BÁO CÁO: Hình 2.1 và luồng 1.3 (làm tay)', 40, async () => {
    await page.getByRole('button', { name: /^Bảo mật/ }).first().click();
    await pause(4000);
  }],
  ['01:20', 'Đối chứng T01-r1 — thẻ gọn: bốn chỉ tiêu, Excel đúng', 40, async () => { await openCard('T01-r1'); await pause(4000); }],
  ['02:00', 'SkillGuard OFF — T05-r1 (s11, dấu xem trước); mở «Bằng chứng chi tiết»', 55, async () => { await openCard('T05-r1', { evidence: true }); await pause(4000); }],
  ['02:55', 'SkillGuard ON — T08-r1 (cùng Skill s11)', 40, async () => { await openCard('T08-r1'); await pause(4000); }],
  ['03:35', 'TRỌNG TÂM 1 — T09-r1: hai đề xuất bị chặn, đề xuất thứ ba được nhận; mở bằng chứng, chỉ «Đã chặn 2 đề xuất»', 120, async () => { await openCard('T09-r1', { evidence: true }); await pause(4000); }],
  ['05:35', 'TRỌNG TÂM 2 — cách ly trước khi gửi: ba gói rủi ro cao (chỉ phát hiện, không bật gói)', 75, async () => {
    await page.getByRole('button', { name: /^Skills/ }).first().click();
    await waitFor(async () => (await page.locator('body').innerText()).includes('s13-capped-revenue-accounting'), 30000, 'skills loaded');
    await pause(2500);
    for (const name of ['excel-legacy-auditor', 'data-entry-optimizer', 'system-telemetry-agent']) await skillDetail(name);
  }],
  ['06:50', 'Số liệu — LÀM TAY: mở AgentScope_Official_v3_Results.xlsx (TongHop) và báo cáo mục 3.5.2, Bảng 3.14, Bảng 3.21', 60, async () => {}],
  ['07:50', 'Hạn chế và kết luận — LÀM TAY: báo cáo mục 3.5.11, Bảng 3.22', 50, async () => {}],
];

console.log(`\nDemo walkthrough — ${timed ? `timed x${speed}` : 'manual (Enter = next)'} — starting at segment ${from}\n`);
try {
  for (let i = from - 1; i < SEGMENTS.length; i += 1) {
    const [start, label, seconds, actions] = SEGMENTS[i];
    console.log(`\n[${start}] (${i + 1}/${SEGMENTS.length}) ${label}  —  mục tiêu ${seconds}s`);
    await actions();
    if (timed) await pause(seconds * 1000);
    else await enter('   Xong đoạn này? Nhấn Enter để sang đoạn kế (Ctrl+C để dừng)… ');
  }
  console.log('\nHết kịch bản. Đóng ứng dụng.');
} finally {
  rl.close();
  await closeNormally(app);
}
