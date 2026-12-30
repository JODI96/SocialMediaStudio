// Nimmt ein Projekt über das laufende Studio auf, damit die Oberfläche alles live zeigt.   node studio/machen.mjs <projekt> [--ab schritt]
import { spawn } from 'node:child_process';
import path from 'node:path';
import WebSocket from 'ws';
import { WURZEL } from './dateien.mjs';
const [id] = process.argv.slice(2), i = process.argv.indexOf('--ab'), ab = i > 0 ? process.argv[i + 1] : 'drehbuch', url = `http://127.0.0.1:${process.env.STUDIO_PORT || 4600}`;
if (!id) { console.error('Projektname fehlt'); process.exit(1); }
const lebt = () => fetch(url + '/api/stand').then(r => r.ok, () => false);
if (!await lebt()) { spawn(process.execPath, [path.join(WURZEL, 'studio/server.mjs')], { cwd: WURZEL, detached: true, stdio: 'ignore', windowsHide: true }).unref(); for (let n = 0; n < 30 && !await lebt(); n++) await new Promise(ok => setTimeout(ok, 200)); }
const ws = new WebSocket(url.replace('http', 'ws') + '/live', { origin: url }); await new Promise((ok, no) => { ws.on('open', ok); ws.on('error', no); }); let los = false;
ws.on('message', (d, bin) => { if (bin) return; const m = JSON.parse(d); if (m.art === 'protokoll') console.log(m.text); if (m.art === 'stand') { if (m.stand.laeuft) los = true; else if (los) process.exit(m.stand.fehler ? 1 : 0); } });
const r = await fetch(`${url}/api/projekte/${id}/machen`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ab }) }).then(r => r.json()); if (r.fehler) { console.error(r.fehler); process.exit(1); }
