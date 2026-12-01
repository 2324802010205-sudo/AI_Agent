// Starts the INSTALLED AgentScope on a data directory, writes its API address and token for
// AgentScope-Backend/scripts/check_generic_v4.py, and keeps the app open until the stop file appears.
//   node scripts/launch-installed-api.mjs <exe> <data dir> <api.json> <stop file>
import { existsSync } from 'node:fs';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { closeNormally, launch, pause } from './native-harness.mjs';

const [executable, dataDir, apiFile, stopFile] = process.argv.slice(2);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
await mkdir(dataDir, { recursive: true });
const server = net.createServer();
await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
const cdpPort = server.address().port;
await new Promise((resolve) => server.close(resolve));
const profileDir = await mkdtemp(path.join(os.tmpdir(), 'agentscope-check-'));
const app = await launch({ executable, root, dataDir, cdpPort, profileDir });
await writeFile(apiFile, JSON.stringify({ base: app.backend.base + '', token: app.backend.token, health: app.backend.health }));
console.log('installed app ready:', app.backend.base, JSON.stringify(app.backend.health));
while (!existsSync(stopFile)) await pause(2000);
await closeNormally(app);
await rm(profileDir, { recursive: true, force: true }).catch(() => {});
console.log('closed');
