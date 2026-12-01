// Helpers for recording the product demo: real OS cursor (smooth), safety guard, window placement,
// calibration of page coordinates to screen pixels, ffmpeg segment recorder.
import { spawn, execFileSync } from 'node:child_process';
import { mkdtemp } from 'node:fs/promises';
import { readdirSync } from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { fileURLToPath } from 'node:url';
import { launch, pause } from './native-harness.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
export const REPO = path.resolve(here, '..', '..');
export const TOOLS = path.join(REPO, 'outputs', 'video', 'tools');
const winPath = (p) => p.replace(/^\/mnt\/([a-z])\//, (_, d) => `${d.toUpperCase()}:\\`).replace(/\//g, '\\');
export const W = 1920;
export const H = 1080;

export function ps(file, args = []) {
  return execFileSync('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', file, ...args], { encoding: 'utf8', timeout: 90000 }).trim();
}

export function placeWindow(selector, { topmost = true, y = 0, h = H } = {}) {
  const who = selector.pid ? ['-ProcId', String(selector.pid)] : selector.hwnd ? ['-Hwnd', String(selector.hwnd)] : ['-Title', selector.title];
  const args = [...who, '-X', '0', '-Y', String(y), '-W', String(W), '-H', String(h)];
  if (topmost) args.push('-Topmost');
  const out = ps(path.join(TOOLS, 'winctl.ps1'), args);
  const m = /hwnd=(\d+) client=(-?\d+),(-?\d+),(-?\d+),(-?\d+)/.exec(out);
  if (!m) throw new Error(`winctl: ${out}`);
  return { hwnd: m[1], rect: m.slice(2).map(Number) };
}

export class Pointer {
  constructor() {
    this.proc = spawn('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', path.join(TOOLS, 'inputd.ps1')], { stdio: ['pipe', 'pipe', 'inherit'] });
    this.rl = readline.createInterface({ input: this.proc.stdout });
    this.queue = [];
    this.rl.on('line', (l) => this.queue.shift()?.(l.trim()));
    this.guard = null; // expected top-level hwnd under the cursor before any click
  }
  send(line) {
    return new Promise((resolve) => {
      this.queue.push(resolve);
      this.proc.stdin.write(line + '\n');
    });
  }
  async move(x, y, ms = 900) {
    const r = await this.send(`M ${Math.round(x)} ${Math.round(y)} ${ms}`);
    const [cx, cy] = r.split(' ').slice(1).map(Number);
    if (Math.abs(cx - Math.round(x)) > 8 || Math.abs(cy - Math.round(y)) > 8) throw new Error(`cursor is not where it was put (${cx},${cy} instead of ${Math.round(x)},${Math.round(y)}): something else is moving the mouse`);
    return r;
  }
  async probe(x, y) { const [hwnd, pid, cls] = (await this.send(`U ${Math.round(x)} ${Math.round(y)}`)).replace(/^ok /, '').split(':'); return { hwnd, pid: Number(pid), cls }; }
  async pidOf(hwnd) { return Number((await this.send(`I ${hwnd}`)).replace(/^ok /, '')); }
  async under(x, y) { return (await this.send(`H ${Math.round(x)} ${Math.round(y)}`)).split(' ')[1]; }
  async click() {
    const [x, y] = (await this.send('P')).split(' ').slice(1).map(Number);
    if (this.guard) {
      const h = await this.under(x, y);
      if (h !== this.guard) throw new Error(`click refused: window under cursor ${h} is not the expected ${this.guard}`);
    }
    await this.send('C');
  }
  async above(front, allowed, pids = [0]) { return (await this.send(`L ${front} ${allowed.join(',')} ${pids.join(',')}`)).replace(/^ok /, ''); }
  async wheel(n) { return this.send(`W ${n}`); }
  async close() { try { await this.send('Q'); } catch {} this.proc.kill(); }
}

// Launch the installed app on a data directory and put it at 0,0 W×H.
export async function startApp({ executable, dataDir }) {
  const server = net.createServer();
  await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
  const cdpPort = server.address().port;
  await new Promise((resolve) => server.close(resolve));
  const app = await launch({ executable, root: path.join(REPO, 'AgentScope-Desktop'), dataDir, cdpPort, profileDir: await mkdtemp(path.join(os.tmpdir(), 'agentscope-rec-')) });
  const placed = placeWindow({ pid: app.native.pid });
  app.hwnd = placed.hwnd;
  await pause(1200);
  return app;
}

// Map page (CSS px, viewport-relative) to screen px by moving the real cursor and reading the DOM event.
export async function calibrate(app, pointer) {
  const { page } = app;
  await page.evaluate(() => { window.__m = null; addEventListener('mousemove', (e) => { window.__m = [e.clientX, e.clientY]; }, { capture: true }); });
  await pointer.move(640, 420, 250);
  await pointer.move(702, 502, 350);
  await pause(400);
  const m = await page.evaluate(() => window.__m);
  if (!m) throw new Error('page did not receive the real mouse move');
  const dpr = await page.evaluate(() => devicePixelRatio);
  const snap = (v) => (Math.abs(v) < 3 ? 0 : v);
  const cal = { dpr, dx: snap(702 - m[0] * dpr), dy: snap(502 - m[1] * dpr), viewport: await page.evaluate(() => [innerWidth, innerHeight]) };
  return cal;
}

export const toScreen = (cal, x, y) => [cal.dx + x * cal.dpr, cal.dy + y * cal.dpr];

// ffmpeg screen capture of the top-left W×H region at 30 fps into a high-quality intermediate.
export function findFfmpeg() {
  const base = path.join(process.env.LOCALAPPDATA, 'Microsoft', 'WinGet', 'Packages');
  const pkg = readdirSync(base).find((d) => d.startsWith('Gyan.FFmpeg_'));
  const build = readdirSync(path.join(base, pkg)).find((d) => d.startsWith('ffmpeg-'));
  return path.join(base, pkg, build, 'bin', 'ffmpeg.exe');
}
export function startRecording(ffmpeg, outFile) {
  const args = ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'gdigrab', '-framerate', '30', '-offset_x', '0', '-offset_y', '0', '-video_size', `${W}x${H}`, '-draw_mouse', '1', '-i', 'desktop',
    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '14', '-pix_fmt', 'yuv420p', '-progress', 'pipe:1', outFile];
  const proc = spawn(ffmpeg, args, { stdio: ['pipe', 'pipe', 'pipe'] });
  let started;
  const ready = new Promise((resolve) => { started = resolve; });
  let err = '';
  proc.stderr.on('data', (d) => { err += d; });
  proc.stdout.on('data', (d) => { if (/frame=\d+/.test(String(d))) started(Date.now()); });
  return {
    proc,
    ready,
    async stop() {
      proc.stdin.write('q');
      await new Promise((resolve) => proc.once('exit', resolve));
      return err;
    },
  };
}
