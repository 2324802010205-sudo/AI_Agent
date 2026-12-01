// Assembles the recorded takes into the final silent MP4: exact take lengths, plain cuts, a short fade-in at the
// start and fade-out at the end, two-pass H.264 (yuv420p, 30 fps, 1920x1080), then verifies with ffprobe/ffmpeg.
//
//   node scripts/assemble-demo.mjs --clips <dir with take_*.mkv + timeline.json> --out <mp4> [--kbps 1250]
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, statSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import path from 'node:path';
import { findFfmpeg, REPO } from './demo-lib.mjs';

const argv = process.argv.slice(2);
const flag = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const CLIPS = path.resolve(flag('--clips', path.join(REPO, 'outputs', 'video', 'clips')));
const OUT = path.resolve(flag('--out', path.join(REPO, 'outputs', 'video', 'AgentScope_Demo.mp4')));
const KBPS = Number(flag('--kbps', '1250'));
const ff = findFfmpeg();
const probe = ff.replace('ffmpeg.exe', 'ffprobe.exe');
const timeline = JSON.parse(readFileSync(path.join(CLIPS, 'timeline.json'), 'utf8'));
const order = ['1a', '2a', '3a', '4a', '4b', '5a', '6a', '7a', '8a'];
const byTake = Object.fromEntries(timeline.map((t) => [t.take, t]));
const takes = order.map((k) => { assert(byTake[k], `take ${k} missing from timeline`); return byTake[k]; });
function assert(c, m) { if (!c) throw new Error(m); }
const total = takes.reduce((s, t) => s + t.planned, 0);

// absolute timeline for the narration script
let offset = 0;
const abs = takes.map((t) => { const o = offset; offset += t.planned; return { take: t.take, segment: t.segment, title: t.title, start: o, end: o + t.planned, beats: t.beats.map((b) => ({ ...b, at: +(o + b.t).toFixed(1) })) }; });
mkdirSync(path.dirname(OUT), { recursive: true });
writeFileSync(path.join(path.dirname(OUT), 'demo_timeline.json'), JSON.stringify({ total, takes: abs }, null, 2));

const inputs = takes.flatMap((t) => ['-t', String(t.planned), '-i', path.join(CLIPS, `take_${t.take}.mkv`)]);
const prep = takes.map((_, i) => `[${i}:v]fps=30,scale=1920:1080:flags=lanczos,format=yuv420p,setsar=1[v${i}]`).join(';');
const cat = `${takes.map((_, i) => `[v${i}]`).join('')}concat=n=${takes.length}:v=1:a=0[c];[c]fade=t=in:st=0:d=0.6,fade=t=out:st=${total - 0.9}:d=0.9[v]`;
const graph = `${prep};${cat}`;
const common = ['-hide_banner', '-loglevel', 'error', '-y', ...inputs, '-filter_complex', graph, '-map', '[v]', '-an', '-r', '30', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-b:v', `${KBPS}k`, '-maxrate', `${Math.round(KBPS * 1.6)}k`, '-bufsize', `${KBPS * 3}k`, '-g', '60', '-x264-params', 'aq-mode=3:deblock=-1,-1'];
const passlog = path.join(CLIPS, 'x264pass');
console.log(`assembling ${takes.length} takes, ${total}s, ${KBPS} kb/s -> ${OUT}`);
execFileSync(ff, [...common, '-pass', '1', '-passlogfile', passlog, '-f', 'null', 'NUL'], { stdio: 'inherit' });
execFileSync(ff, [...common, '-pass', '2', '-passlogfile', passlog, '-movflags', '+faststart', OUT], { stdio: 'inherit' });
for (const f of ['x264pass-0.log', 'x264pass-0.log.mbtree']) rmSync(path.join(CLIPS, f), { force: true });

// verification
const info = JSON.parse(execFileSync(probe, ['-v', 'error', '-show_entries', 'stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,duration,nb_frames:format=duration,size,bit_rate', '-of', 'json', OUT], { encoding: 'utf8' }));
const v = info.streams[0];
const mb = statSync(OUT).size / 1e6;
const dur = Number(info.format.duration);
let decodeErrors = '';
try { execFileSync(ff, ['-v', 'error', '-i', OUT, '-f', 'null', '-'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }); } catch (e) { decodeErrors = String(e.stderr || e.message); }
const report = { file: OUT, codec: v.codec_name, profile: v.profile, resolution: `${v.width}x${v.height}`, fps: v.r_frame_rate, pix_fmt: v.pix_fmt, frames: Number(v.nb_frames), duration_s: +dur.toFixed(2), size_mb: +mb.toFixed(1), bitrate_kbps: Math.round(Number(info.format.bit_rate) / 1000), decode_errors: decodeErrors.trim() || 'none', audio_streams: 0 };
console.log(report);
writeFileSync(path.join(path.dirname(OUT), 'demo_verification.json'), JSON.stringify(report, null, 2));
assert(dur < 600 && mb < 100, 'violates < 10 min or < 100 MB');
