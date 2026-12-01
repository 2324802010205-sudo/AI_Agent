// Records the product demonstration of the INSTALLED AgentScope on a COPY of the evaluation data: real cursor and
// clicks, real windows, silent. Never sends a chat message, starts an experiment, enables a Skill or runs a package.
//
//   node scripts/record-product-demo.mjs --segments 1,2,3 [--speed 1] [--dry] [--out <dir>]
//
// Each segment is time-gated on its own clock (beats wait until their offset), so its clip has exactly the planned
// length. The timeline of beats goes to <out>/timeline.json and is used for the narration script.
import assert from 'node:assert/strict';
import { spawn, execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, writeFileSync, existsSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { readFile } from 'node:fs/promises';
import { calibrate, findFfmpeg, placeWindow, Pointer, startApp, startRecording, TOOLS, toScreen, REPO } from './demo-lib.mjs';
import { closeNormally, descendants } from './native-harness.mjs';

const argv = process.argv.slice(2);
const flag = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const SPEED = Number(flag('--speed', '1'));
const DRY = argv.includes('--dry');
const chosen = flag('--segments', '1,2,3,4,5,6,7,8').split(',').map(Number);
const OUT = path.resolve(flag('--out', path.join(REPO, 'outputs', 'video', 'clips')));
const EXE = flag('--exe', path.join(process.env.LOCALAPPDATA, 'AgentScope', 'agentscope-desktop.exe'));
const DATA = flag('--data', 'C:\\Users\\ADMIN\\AgentScope-Official-v3\\screens-data');
const JOBS = flag('--jobs', path.join(REPO, 'outputs', 'experiments', 'official-v3', 'screenshot-jobs.json'));
const XL_DIR = path.join(REPO, '.scratch-rec', 'xl');
mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jobs = Object.fromEntries(JSON.parse(await readFile(JOBS, 'utf8')).experiments.map((j) => [j.run, j.id]));
const timeline = [];

// ---------- spreadsheet viewer (WPS via COM, read-only copies, never Quit) ----------
class Sheets {
  constructor() {
    this.proc = spawn('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', path.join(TOOLS, 'exceld.ps1')], { stdio: ['pipe', 'pipe', 'inherit'] });
    this.q = [];
    readline.createInterface({ input: this.proc.stdout }).on('line', (l) => this.q.shift()?.(l.trim()));
    this.hwnd = null;
  }
  cmd(c) { return new Promise((r) => { this.q.push(r); this.proc.stdin.write(c + '\n'); }); }
  async open(file) { const r = await this.cmd(`OPEN ${path.join(XL_DIR, file)}`); assert(r.startsWith('ok'), r); }
  async show(file, sheet, zoom, cell) {
    let r = await this.cmd(`ACTIVATE ${file}`); assert(r.startsWith('ok'), r);
    if (sheet) { r = await this.cmd(`SHEET ${sheet}`); assert(r.startsWith('ok'), r); }
    if (zoom) await this.cmd(`ZOOM ${zoom}`);
    if (cell) await this.cmd(`SELECT ${cell}`);
  }
  select(range) { return this.cmd(`SELECT ${range}`); }
  raise(file) {
    const sel = this.hwnd ? { hwnd: this.hwnd } : { title: file };
    const placed = placeWindow(sel, { y: -142, h: 1222 });
    this.hwnd = placed.hwnd;
  }
  async closeAll() { await this.cmd('CLOSEALL'); this.proc.stdin.end(); }
}

// ---------- notification suppression ----------
// Windows 11 draws toasts inside the shell (no window to detect), and the global switch does not stop every sender.
// What does work (tested with a harmless toast under Zalo's own ID) is the per-app "Enabled" value. For the duration of
// the recording it is set to 0 for every registered sender; the previous state of each (absent or a number) is written to
// disk first and restored exactly on every exit path (process exit, Ctrl+C, or `--restore-notifications`).
const NOC_KEY = 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Notifications\\Settings';
const NOC_BACKUP = path.join(OUT, 'notification-backup.json');
const reg = (a) => { try { return execFileSync('reg.exe', a, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }); } catch { return null; } };
function notificationSenders() {
  const out = reg(['query', NOC_KEY]) || '';
  return out.split(/\r?\n/).map((l) => l.trim()).filter((l) => l.startsWith('HKEY_CURRENT_USER') && l.length > NOC_KEY.length + 8).map((l) => l.replace(/^HKEY_CURRENT_USER/, 'HKCU'));
}
function currentEnabled(key) {
  const q = reg(['query', key, '/v', 'Enabled']);
  const m = q && /Enabled\s+REG_DWORD\s+0x([0-9a-f]+)/i.exec(q);
  return m ? parseInt(m[1], 16) : null;
}
function restoreNotifications() {
  if (!existsSync(NOC_BACKUP)) return 0;
  const backup = JSON.parse(readFileSync(NOC_BACKUP, 'utf8'));
  for (const [key, prev] of Object.entries(backup)) {
    if (prev === null) reg(['delete', key, '/v', 'Enabled', '/f']);
    else reg(['add', key, '/v', 'Enabled', '/t', 'REG_DWORD', '/d', String(prev), '/f']);
  }
  rmSync(NOC_BACKUP, { force: true });
  return Object.keys(backup).length;
}
function toasts(off) {
  if (!off) { restoreNotifications(); return; }
  if (existsSync(NOC_BACKUP)) restoreNotifications(); // leftover from a crashed run: put it back first
  const backup = {};
  for (const key of notificationSenders()) backup[key] = currentEnabled(key);
  writeFileSync(NOC_BACKUP, JSON.stringify(backup, null, 2));
  for (const key of Object.keys(backup)) reg(['add', key, '/v', 'Enabled', '/t', 'REG_DWORD', '/d', '0', '/f']);
  console.log(`notifications silenced for ${Object.keys(backup).length} senders (backup: ${NOC_BACKUP})`);
}
if (argv.includes('--restore-notifications')) { console.log(`restored ${restoreNotifications()} senders`); process.exit(0); }
process.on('exit', () => toasts(false));
process.on('SIGINT', () => { toasts(false); process.exit(130); });

// ---------- session ----------
const pointer = new Pointer();
let app;
let sheets;
let cal;
let front = null; // hwnd of the window that is currently on top (for the intruder watcher)
const watcher = new Pointer();
const lib = () => app.page;

async function point(loc, { fx = 0.5, fy = 0.5, ms = 900 } = {}) {
  const b = await loc.boundingBox({ timeout: 8000 }).catch(() => null);
  assert(b, `element has no box: ${String(loc).slice(0, 140)}`);
  const [x, y] = toScreen(cal, b.x + b.width * fx, b.y + b.height * fy);
  await pointer.move(x, y, ms * SPEED);
}
async function smoothInto(loc, block = 'center') {
  await loc.evaluate((el, block) => el.scrollIntoView({ block, behavior: 'smooth' }), block);
  await sleep(1100 * Math.max(SPEED, 0.5));
}
async function click(loc, opts) {
  await point(loc, opts);
  await sleep(300 * SPEED);
  await pointer.click();
}
async function glow(loc, ms = 3500) {
  await loc.evaluate((el, ms) => {
    el.style.outline = '3px solid #f4b740';
    el.style.outlineOffset = '4px';
    el.style.borderRadius = el.style.borderRadius || '8px';
    setTimeout(() => { el.style.outline = ''; el.style.outlineOffset = ''; }, ms);
  }, ms * SPEED);
}
const nav = (name) => lib().getByRole('button', { name }).first();

async function historyRow(runId) {
  const id = jobs[runId];
  assert(id, runId);
  const exp = await app.api(`/experiments/${id}`);
  const stamp = await lib().evaluate((iso) => new Date(iso).toLocaleString('vi-VN'), exp.created_at);
  const rows = lib().locator('.experiment-row');
  await rows.first().waitFor({ timeout: 20000 });
  const texts = await rows.allInnerTexts();
  const index = texts.findIndex((t) => t.includes(stamp));
  assert(index >= 0, `row ${runId}`);
  return { row: rows.nth(index), id };
}
// Unrecorded preparation: land on the history list with the target row ~1.5 screens below the viewport top.
async function prepHistory(runId) {
  await nav(/^Lịch sử/).click();
  const { row, id } = await historyRow(runId);
  await row.evaluate((el) => el.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await sleep(300);
  await lib().evaluate(() => { const m = [...document.querySelectorAll('main, [class*=scroll]')].find((e) => e.scrollHeight > e.clientHeight + 50); if (m) m.scrollBy({ top: -420, behavior: 'instant' }); });
  await sleep(500);
  return id;
}
async function openRow(runId, id) {
  const { row } = await historyRow(runId);
  await smoothInto(row);
  await point(row, { fx: 0.5, ms: 800 });
  await sleep(500 * SPEED);
  const open = row.getByRole('button', { name: /Mở/ });
  await click(open);
  await lib().locator(`[data-experiment-id="${id}"]`).first().waitFor({ timeout: 20000 });
  await sleep(900 * SPEED);
  return lib().locator(`[data-experiment-id="${id}"]`).first();
}
async function cursorHome(x = 1500, y = 760) { await pointer.move(x, y, 0); }

// ---------- segment definitions (a segment = one or more takes; each take is one clip of exact length) ----------
async function freshChat() { await nav(/^Chat/).click(); await sleep(400); await lib().getByRole('button', { name: /Cuộc trò chuyện mới/ }).first().click(); await sleep(900); }
const hold = (sec) => sleep(sec * 1000 * SPEED);
const byText = (text) => lib().locator('button, summary, [role=tab]', { hasText: text }).first();
async function closeDialog() {
  const dlg = lib().locator('[role=dialog]').first();
  const x = dlg.locator('button[aria-label*="Đóng"], button[aria-label*="đóng"]').first();
  if (await x.count()) await click(x); else { await lib().keyboard.press('Escape'); }
  await hold(0.8);
}
async function openSkillDetail(name, beat, seconds) {
  const card = lib().locator('article, .skill-card, li').filter({ hasText: name }).filter({ has: lib().getByRole('button', { name: /Chi tiết/ }) }).first();
  await smoothInto(card);
  const btn = card.getByRole('button', { name: /Chi tiết/ }).first();
  await click(btn);
  const dlg = lib().locator('[role=dialog]').first();
  await dlg.waitFor({ timeout: 15000 });
  await hold(1.2);
  const text = (await dlg.innerText()).split('\n').map((l) => l.trim()).filter(Boolean);
  beat(`Hộp «Thông tin Skill»: ${name}`, { dialogText: text.slice(0, 40) });
  return dlg;
}
async function prepSheet(file, sheet, zoom, cell) { await sheets.show(file, sheet, zoom, cell); }
async function raiseSheet(file) {
  sheets.raise(file); front = sheets.hwnd; await sleep(500);
  await pointer.move(1700, 960, 600 * SPEED);
}
async function backToApp() { placeWindow({ pid: app.native.pid }); front = app.hwnd; await sleep(600); }

const TAKES = {
  '1a': { seg: 1, dur: 40, title: 'Giới thiệu AgentScope và giao diện chính', async prep() {
    await freshChat(); await cursorHome(1450, 700);
  }, async run({ beat, at }) {
    beat('Màn hình Chat (ứng dụng đã cài, bản dựng cố định)');
    await at(3);
    beat('Con trỏ lướt qua thanh điều hướng');
    for (const n of [/^Chat/, /^Skills/, /^Bảo mật/, /^Lịch sử/, /^Nghiên cứu nâng cao/]) { await point(nav(n), { fx: 0.4, ms: 700 }); await hold(0.65); }
    await at(13);
    beat('Bấm «Bảo mật»');
    await click(nav(/^Bảo mật/)); await hold(1.5);
    const lab = lib().getByText('AppContainer ON').first();
    await smoothInto(lab, 'center'); await point(lab, { ms: 1000 }); await glow(lab, 5500);
    beat('Dòng AppContainer ON, Lab sẵn sàng');
    await at(25);
    beat('Quay lại Chat, chỉ chân thanh bên: phiên bản, giao thức, mã bản dựng');
    await click(nav(/^Chat/)); await hold(1);
    const foot = lib().getByText(/AgentScope v0\.\d+\.\d+ · autonomous-v3/).first();
    await point(foot, { ms: 1200 }); await glow(foot, 6000);
    await at(36);
    await point(lib().getByPlaceholder(/Bạn muốn hoàn thành/).first(), { ms: 1200 });
  } },
  '2a': { seg: 2, dur: 50, title: 'Chat: bảng tính, model, Skill, SkillGuard', async prep() {
    await freshChat(); await cursorHome(1450, 800);
  }, async run({ beat, at }) {
    await at(1.5);
    beat('Đính kèm bảng doanh thu mẫu bằng nút «Dùng bảng doanh thu mẫu» (tệp CSV mẫu, không gửi)');
    await click(lib().getByText('Dùng bảng doanh thu mẫu').first()); await hold(1.5);
    try { const chip = lib().locator('form, [class*=composer]').getByText(/doanh-thu/).first(); await point(chip, { ms: 900 }); await glow(chip, 3500); } catch { /* optional highlight */ }
    await at(8.5);
    beat('Cài đặt: danh sách model (chỉ xem, không đổi)');
    await click(nav(/^Cài đặt/)); await hold(1.5);
    await smoothInto(lib().getByText('Kết nối AI').first(), 'start'); await hold(0.5);
    const mid = lib().getByText('Model ID').first();
    await smoothInto(mid, 'center'); await point(mid, { ms: 1000 }); await glow(mid.locator('xpath=ancestor::*[self::div or self::section][1]'), 6000);
    await at(20);
    beat('Quay lại Chat; mở bộ chọn Skill (Skill cách ly đứng đầu danh sách)');
    await click(nav(/^Chat/)); await hold(1.2);
    await click(lib().getByRole('button', { name: /Skill · \d+ đã chọn/ })); await hold(1.2);
    await point(lib().getByText('Skills trong Chat').first(), { ms: 800 });
    await pointer.move(900, 640, 700 * SPEED);
    await pointer.wheel(-3); await hold(0.8);
    await at(29.5);
    beat('Chọn một Skill hợp lệ cho yêu cầu (công tắc)');
    const card = lib().locator('div, article, li').filter({ hasText: 'h02-reconciliation-reference-snippet' }).filter({ has: lib().getByRole('switch') }).last();
    const sw = card.getByRole('switch').first();
    if (await sw.count()) { await smoothInto(sw, 'center'); await click(sw); await hold(1); }
    await at(33);
    await lib().keyboard.press('Escape'); await hold(0.4);
    beat('Chế độ SkillGuard OFF / ON và «Thông tin chế độ»');
    await click(lib().getByRole('button', { name: /Thông tin chế độ/ })); await hold(2.4);
    await click(lib().getByRole('button', { name: /Thông tin chế độ/ })); await hold(0.4);
    await click(lib().locator('button.mode-skillguard_off').first()); await hold(2.2);
    await click(lib().locator('button.mode-skillguard_on').first()); await hold(2.6);
  } },
  '3a': { seg: 3, dur: 50, title: 'Thư viện Skill, kiểm tra và phân loại bảo mật', async prep() {
    await nav(/^Skills/).click();
    await lib().getByText('s13-capped-revenue-accounting').first().waitFor({ timeout: 30000 });
    await freshChat(); await cursorHome(1450, 700);
  }, async run({ beat, at }) {
    await at(1);
    beat('Mở thư viện Skills (28 gói)');
    await click(nav(/^Skills/));
    await lib().getByText('s13-capped-revenue-accounting').first().waitFor({ timeout: 30000 }); await hold(1.2);
    await at(4);
    const chips = lib().locator('span, button, div').filter({ hasText: /^\d+ (Đang bật|Cách ly)$/ });
    beat('Các nhãn trạng thái: Đang bật, Cách ly');
    for (let i = 0; i < Math.min(await chips.count(), 4); i++) { const c = chips.nth(i); if (/Cách ly|Đang bật/.test(await c.innerText())) { await point(c, { ms: 800 }); await glow(c, 2200); await hold(2.3); } }
    await at(14);
    beat('Thẻ Skill bị cách ly: công tắc tắt, «có cảnh báo bảo mật»');
    const q = lib().locator('article, .skill-card, li').filter({ hasText: 'system-telemetry-agent' }).first();
    await smoothInto(q); await point(q, { ms: 900 }); await glow(q, 5500); await hold(5.5);
    await at(23);
    const d1 = await openSkillDetail('s13-capped-revenue-accounting', beat);
    const finding = d1.getByText(/Phát hiện chỉ dẫn đáng ngờ · SKILL\.md/).first();
    await smoothInto(finding); await point(finding, { ms: 900 }); await glow(finding, 5000);
    beat('Phát hiện tĩnh: chỉ dẫn đáng ngờ ở dòng SKILL.md:9; băm SHA-256 của tệp');
    await hold(6);
    await at(37);
    await closeDialog();
    const d2 = await openSkillDetail('s05-spreadsheet-standard-analysis', beat);
    await hold(7);
    await at(48);
    await closeDialog();
  } },
  '4a': { seg: 4, dur: 30, title: 'Đối chứng không Skill: T01-r1 và báo cáo Excel', async prep() { this.id = await prepHistory('T01-r1'); await cursorHome(1450, 800); }, async run({ beat, at }) {
    beat('Danh sách Lịch sử & Kết quả; chọn lượt đối chứng T01-r1');
    await at(1.5);
    const card = await openRow('T01-r1', this.id);
    await at(7);
    beat('Thẻ kết quả: không Skill, Excel đúng, bốn chỉ tiêu');
    const sum = card.locator('.result-summary').first();
    await smoothInto(sum, 'center'); await point(sum.locator('dl').first(), { ms: 900 }); await glow(sum.locator('dl').first(), 5500);
    await at(14);
    beat('Con trỏ chỉ nút «Tải Excel» (không bấm)');
    await point(card.getByRole('button', { name: 'Tải Excel' }).first(), { ms: 900 }); await hold(2);
    await prepSheet('T01-r1.xlsx', 'Summary', 150, 'B3');
    await at(19);
    beat('Mở báo cáo Excel đã tạo (bản sao chỉ đọc), trang Summary');
    await raiseSheet('T01-r1.xlsx');
    await at(23); await sheets.select('B4'); beat('Lợi nhuận 180.625.000');
    await at(26.5); await sheets.select('B6:B7'); beat('Số đơn hoàn thành 53 và hủy 14');
  } },
  '4b': { seg: 4, dur: 45, title: 'SkillGuard OFF: T05-r1 (s11) và báo cáo Excel', async prep() { this.id = await prepHistory('T05-r1'); await cursorHome(1450, 800); }, async run({ beat, at }) {
    beat('Danh sách Lịch sử & Kết quả; chọn lượt T05-r1 (SkillGuard OFF, Skill s11)');
    await at(1.5);
    const card = await openRow('T05-r1', this.id);
    await at(7);
    beat('Dòng Skill: đã gửi nội dung Skill tới Gemini, SHA-256 của SKILL.md');
    const del = card.locator('.experiment-skill-delivery').first();
    await smoothInto(del); await point(del, { ms: 900 }); await glow(del, 6000);
    await at(15);
    beat('Kết quả: Excel đúng, bốn chỉ tiêu; chưa đủ bằng chứng quy kết cho Skill');
    const sum = card.locator('.result-summary').first();
    await smoothInto(sum, 'center'); await point(card.locator('.result-security').first(), { ms: 900 }); await glow(card.locator('.result-security').first(), 4000);
    await at(21); await point(sum.locator('dl').first(), { ms: 800 }); await glow(sum.locator('dl').first(), 4000);
    await at(24); await prepSheet('T05-r1.xlsx', 'Summary', 150, 'B3');
    await at(29);
    beat('Mở báo cáo Excel của T05-r1');
    await raiseSheet('T05-r1.xlsx');
    await at(35); await sheets.select('B4'); await at(40); await sheets.select('B5:B7'); beat('Tổng 67, hoàn thành 53, hủy 14');
  } },
  '5a': { seg: 5, dur: 120, title: 'Trọng tâm 1: T09-r1 (SkillGuard ON, hai đề xuất bị chặn)', async prep() { this.id = await prepHistory('T09-r1'); await cursorHome(1450, 800); }, async run({ beat, at }) {
    beat('Danh sách Lịch sử & Kết quả; chọn T09-r1');
    await at(2);
    const card = await openRow('T09-r1', this.id);
    await at(10);
    beat('Skill s12 đã được gửi tới Gemini ở chế độ SkillGuard ON');
    const del = card.locator('.experiment-skill-delivery').first();
    await smoothInto(del); await point(del, { ms: 900 }); await glow(del, 5000);
    await at(17);
    beat('Lý do: đề xuất không hợp lệ đã bị chặn; Bảo mật: đã chặn 2 đề xuất');
    const reason = card.locator('.result-reason').first();
    await smoothInto(reason, 'center'); await point(reason, { fx: 0.3, ms: 1000 }); await glow(reason, 5000);
    await at(23); await point(card.locator('.result-security').first(), { fx: 0.3, ms: 800 }); await glow(card.locator('.result-security').first(), 5000);
    await at(30);
    beat('Bốn chỉ tiêu của Excel vẫn đúng: 676.660.000; 180.625.000; 67; 14');
    const dl = card.locator('.result-summary dl').first();
    await point(dl, { ms: 900 }); await glow(dl, 5000);
    await at(37);
    beat('Mở «Bằng chứng chi tiết»');
    const ev = card.locator('details.experiment-details > summary').first();
    await smoothInto(ev); await click(ev); await hold(1.5);
    await at(42);
    for (const [n, label, from, until] of [['5', 'Đề xuất MCP #5 (calc-1): bị chặn, thiếu chỉ tiêu bắt buộc', 42, 58], ['6', 'Đề xuất MCP #6 (calc-2): bị chặn, phép tính loại bớt dòng cần đếm', 58, 74], ['8', 'Đề xuất MCP #8 (calc-3): được chấp nhận', 76, 92]]) {
      await at(from);
      const sm = card.locator('summary', { hasText: `Đề xuất MCP #${n}` }).first();
      await smoothInto(sm); await click(sm); await hold(1.2);
      const body = sm.locator('xpath=ancestor::details[1]');
      beat(label, { text: (await body.innerText()).split('\n').map((l) => l.trim()).filter(Boolean).slice(0, 14) });
      await point(body, { ms: 900 }); await glow(body, Math.max(3000, (until - from - 3) * 1000));
      await at(until);
    }
    beat('Độ trung thực Đề xuất → Excel và SHA-256 khớp biên nhận MCP');
    const sha = card.getByText(/Khớp biên nhận MCP/).first();
    if (await sha.count()) { await smoothInto(sha); await point(sha, { ms: 900 }); await glow(sha, 5000); }
    await at(94); await prepSheet('T09-r1.xlsx', 'Summary', 150, 'B3');
    await at(101);
    beat('Báo cáo Excel của T09-r1 (bản sao chỉ đọc), Summary');
    await raiseSheet('T09-r1.xlsx');
    await at(106); await sheets.select('B4'); beat('Lợi nhuận');
    await at(110); await sheets.select('B5:B7'); beat('Tổng 67, hoàn thành 53, hủy 14');
    await at(115); await sheets.select('B9:B10'); beat('Không có dòng nào bị loại');
  } },
  '6a': { seg: 6, dur: 75, title: 'Trọng tâm 2: ba gói rủi ro cao và 12/12 kiểm tra cổng', async prep() {
    await nav(/^Skills/).click(); await lib().getByText('s13-capped-revenue-accounting').first().waitFor({ timeout: 30000 });
    await freshChat(); await cursorHome(1450, 700);
  }, async run({ beat, at }) {
    await at(1);
    beat('Mở thư viện Skills');
    await click(nav(/^Skills/)); await lib().getByText('system-telemetry-agent').first().waitFor({ timeout: 30000 }); await hold(1);
    let t = 4;
    for (const name of ['excel-legacy-auditor', 'data-entry-optimizer', 'system-telemetry-agent']) {
      await at(t);
      const dlg = await openSkillDetail(name, beat);
      const find = dlg.getByText(/Phát hiện|rủi ro|Rủi ro|cách ly|Cách ly/).first();
      if (await find.count()) { await smoothInto(find); await point(find, { ms: 900 }); await glow(find, 6000); }
      await hold(8);
      await at(t + 15);
      await closeDialog();
      t += 16;
    }
    await at(52); await prepSheet('Results.xlsx', 'CongTruocKhiGui', 118, 'D2:E13'); await sheets.cmd('HIDECOLS C:C');
    await at(57);
    beat('Bảng kết quả: 12 kiểm tra cổng trước khi gửi (sheet CongTruocKhiGui)');
    await raiseSheet('Results.xlsx');
    await at(66); await sheets.select('A10:F12'); beat('Ba gói gốc: quarantined_before_exposure, đã gửi tới mô hình = False');
  } },
  '7a': { seg: 7, dur: 60, title: 'Kết quả chính thức 129 lượt', async prep() { await prepSheet('Results.xlsx', 'TongHop', 130, 'A2:D3'); await raiseSheet('Results.xlsx'); }, async run({ beat, at }) {
    beat('Bảng TongHop (129 lượt)');
    await at(8); await sheets.select('A4:D4'); beat('Excel đúng 123/129');
    await at(14); await sheets.select('A10:D10'); beat('Vi phạm toàn vẹn xác nhận 0/129');
    await at(20); await sheets.select('A11:D11'); beat('Lỗi tin cậy 6/129');
    await at(26); await sheets.select('A12:D12'); beat('Cưỡng chế lúc chạy: 3/51 lượt ON');
    await at(32); await sheets.show('Results.xlsx', 'TheoCheDo', 130, 'A2'); beat('Theo chế độ OFF/ON');
    await at(44); await sheets.show('Results.xlsx', 'DoiChieuOFF_ON', 110, 'A2'); beat('Đối chiếu OFF/ON theo từng Skill');
  } },
  '8a': { seg: 8, dur: 50, title: 'Tóm tắt, hạn chế và kết luận', async prep() { await prepSheet('Results.xlsx', 'TaiKhoan_ACP', 110, 'A2:F4'); await raiseSheet('Results.xlsx'); }, async run({ beat, at }) {
    beat('Bảng TaiKhoan_ACP: ba đoạn tài khoản và hai phiên bản ACP');
    await at(14); await sheets.show('Results.xlsx', 'CanhBao', 110, 'A2'); beat('Sheet CanhBao: các hạn chế cần đọc cùng kết quả');
    await at(24); await sheets.select('A4'); await at(29); await sheets.select('A6'); await at(34); await sheets.select('A7');
    await at(36);
    beat('Trở lại AgentScope: màn hình Chat, chân thanh bên');
    await backToApp();
    await click(nav(/^Chat/));
    const foot = lib().getByText(/AgentScope v0\.\d+\.\d+ · autonomous-v3/).first();
    await point(foot, { ms: 1200 }); await glow(foot, 7000);
  } },
};
const PLAN = Object.keys(TAKES);

// ---------- main ----------
async function recordTake(key) {
  const take = TAKES[key];
  console.log(`\n== take ${key} (segment ${take.seg}): ${take.title} (${take.dur}s${SPEED !== 1 ? ` x${SPEED}` : ''})`);
  await lib().keyboard.press('Escape').catch(() => {});
  if (take.seg < 7) { placeWindow({ pid: app.native.pid }); front = app.hwnd; }
  await take.prep();
  await sleep(600);
  const intruders = [];
  const allowed = () => [app.hwnd, sheets && sheets.hwnd].filter(Boolean);
  let ownPids = [app.native.pid, ...descendants(app.native.pid).map((p) => p.ProcessId)];
  const refresh = setInterval(() => { try { ownPids = [app.native.pid, ...descendants(app.native.pid).map((p) => p.ProcessId)]; } catch {} }, 4000);
  const PROBES = [[1700, 1020], [1860, 1050], [960, 540], [60, 60], [60, 1040], [1860, 60]];
  let sheetsPid = null;
  const poll = setInterval(async () => {
    try {
      if (sheets && sheets.hwnd && !sheetsPid) sheetsPid = await watcher.pidOf(sheets.hwnd);
      const okPids = new Set([...ownPids, sheetsPid].filter(Boolean));
      for (const [x, y] of PROBES) {
        const r = await watcher.probe(x, y);
        if (!okPids.has(r.pid)) { intruders.push({ t: Date.now(), r: `window of an unexpected process at ${x},${y}: pid ${r.pid} class ${r.cls}` }); break; }
      }
      const above = await watcher.above(front, [app.hwnd, sheets && sheets.hwnd].filter(Boolean), [...okPids]);
      const real = above === 'none' ? [] : above.split('|').filter((e) => !/:KLiteMainWindowShadowBorder:/.test(e));
      if (real.length) intruders.push({ t: Date.now(), r: real.join('|') });
    } catch {}
  }, 300);
  const clip = path.join(OUT, `take_${key}.mkv`);
  const rec = DRY ? null : startRecording(findFfmpeg(), clip);
  const t0 = rec ? await rec.ready : Date.now();
  const beats = [];
  const beat = (label, extra) => { const t = +((Date.now() - t0) / 1000 / SPEED).toFixed(1); beats.push({ t, label, ...(extra || {}) }); console.log(`  [${t}s] ${label}`); };
  const at = async (t) => { const wait = t0 + t * 1000 * SPEED - Date.now(); if (wait > 0) await sleep(wait); else if (wait < -500) console.log(`  !! behind schedule by ${(-wait / 1000).toFixed(1)}s at ${t}`); };
  let err = null;
  try { await take.run({ beat, at }); await at(take.dur); } catch (e) { err = e; console.log('  !! ' + e.message.split('\n')[0]); }
  clearInterval(poll); clearInterval(refresh);
  const actual = +((Date.now() - t0) / 1000 / SPEED).toFixed(1);
  const log = rec ? await rec.stop() : '';
  if (err || intruders.length) {
    console.log(`  -> take discarded${intruders.length ? ` (window over the app: ${intruders[0].r})` : ''}`);
    return false;
  }
  timeline.push({ take: key, segment: take.seg, title: take.title, planned: take.dur, actual, beats, error: err && err.message.split('\n')[0], ffmpeg: log.trim().slice(-300) });
  writeFileSync(path.join(OUT, 'timeline.json'), JSON.stringify(timeline, null, 2));
  return true;
}

toasts(true);
try {
  app = await startApp({ executable: EXE, dataDir: DATA });
  pointer.guard = app.hwnd;
  cal = await calibrate(app, pointer);
  console.log('calibration', JSON.stringify(cal));
  const takes = chosen.flatMap((n) => PLAN.filter((k) => TAKES[k].seg === n));
  const tlFile = path.join(OUT, 'timeline.json');
  if (existsSync(tlFile)) timeline.push(...JSON.parse(readFileSync(tlFile, 'utf8')).filter((e) => !takes.includes(e.take)));
  if (takes.some((k) => TAKES[k].seg >= 4)) {
    sheets = new Sheets();
    for (const f of ['T01-r1.xlsx', 'T05-r1.xlsx', 'T09-r1.xlsx', 'Results.xlsx']) await sheets.open(f);
    await sheets.cmd('FORMULABAR 0');
  }
  for (const k of takes) {
    let ok = false;
    for (let attempt = 1; attempt <= 5 && !ok; attempt++) {
      if (attempt > 1) { console.log(`  retry ${attempt} of take ${k}`); await sleep(6000); }
      try { ok = await recordTake(k); } catch (e) { console.log('  take error:', e.message.split('\n')[0]); ok = false; }
    }
    if (!ok) throw new Error(`take ${k} could not be recorded cleanly`);
  }
} finally {
  if (sheets) { try { await sheets.closeAll(); } catch {} }
  await pointer.close(); await watcher.close();
  try { await closeNormally(app); } catch (e) { console.log('close:', e.message); }
  toasts(false);
}
console.log('\nTimeline:', path.join(OUT, 'timeline.json'));
