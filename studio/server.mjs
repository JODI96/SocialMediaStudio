// SocialMediaStudio: Webserver, Schnittstelle fürs UI und Live-Bild.   node studio/server.mjs
import http from 'node:http';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { WebSocketServer } from 'ws';
import { datei } from './dateien.mjs';
import { Ablauf, SCHRITTE } from './ablauf.mjs';
import * as projekte from './projekte.mjs';

const PORT = +(process.env.STUDIO_PORT || 4600), zuschauer = new Set();
const sende = m => { const s = JSON.stringify(m); for (const z of zuschauer) if (z.readyState === 1) z.send(s); };
const ablauf = new Ablauf(sende);
let letztesBild = null; ablauf.sendeBild = jpg => { letztesBild = jpg; for (const z of zuschauer) if (z.readyState === 1 && z.bufferedAmount < 9e5) z.send(jpg); };
const json = (res, d, c = 200) => { res.writeHead(c, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(JSON.stringify(d)); };
const koerper = req => new Promise((ok, no) => { let s = ''; req.on('data', d => { s += d; if (s.length > 2e6) req.destroy(); }); req.on('end', () => { try { ok(s ? JSON.parse(s) : {}); } catch (e) { no(e); } }); });
const eigen = req => [`127.0.0.1:${PORT}`, `localhost:${PORT}`].includes(req.headers.host) && (!req.headers.origin || [`http://127.0.0.1:${PORT}`, `http://localhost:${PORT}`].includes(req.headers.origin));

const server = http.createServer(async (req, res) => {
  try {
    if (!eigen(req)) return json(res, { fehler: 'Nur lokal erreichbar' }, 403);
    const p = new URL(req.url, 'http://x').pathname; if (!p.startsWith('/api/')) return await datei(req, res);
    const [, , was, id, tat] = p.split('/'), post = req.method === 'POST';
    if (was === 'stand') return json(res, { stand: ablauf.stand, protokoll: ablauf.protokoll.slice(-80), schritte: SCHRITTE });
    if (was === 'abbrechen' && post) { await ablauf.stopp(); return json(res, { ok: true }); }
    if (was === 'projekte') {
      if (!id) return json(res, post ? { id: await projekte.neu(await koerper(req)) } : await projekte.liste());
      if (tat === 'zeitplan') return json(res, await projekte.plan(id));
      if (tat === 'pruefen') return json(res, { fehler: await projekte.pruefe(id) });
      if (tat === 'machen' && post) { const o = await koerper(req); if (ablauf.stand.laeuft) return json(res, { fehler: 'Es läuft schon eine Aufnahme' }, 409); projekte.ordner(id); ablauf.mache(id, o).catch(() => {}); return json(res, { ok: true }); }
      if (tat === 'ordner' && post) { spawn('explorer.exe', [path.join(projekte.ordner(id), 'export')], { detached: true }).unref(); return json(res, { ok: true }); }
      return json(res, await projekte.lade(id));
    }
    json(res, { fehler: 'Unbekannt' }, 404);
  } catch (e) { if (!res.headersSent) json(res, { fehler: e.message }, 400); else res.end(); }
});
const ws = new WebSocketServer({ noServer: true, maxPayload: 32e6 });
server.on('upgrade', (req, s, kopf) => { const p = new URL(req.url, 'http://x').pathname; if (!eigen(req) || p !== '/live') return s.destroy();
  ws.handleUpgrade(req, s, kopf, c => {
    zuschauer.add(c); c.on('close', () => zuschauer.delete(c)); c.send(JSON.stringify({ art: 'stand', stand: ablauf.stand })); if (letztesBild) c.send(letztesBild);
  }); });
server.on('error', e => { console.error(e.code === 'EADDRINUSE' ? `Das Studio läuft schon: http://localhost:${PORT}` : e.message); process.exit(1); });
server.listen(PORT, '127.0.0.1', () => { console.log(`SocialMediaStudio: http://localhost:${PORT}`); if (process.argv.includes('--oeffnen')) spawn('cmd', ['/c', 'start', '', `http://localhost:${PORT}`], { windowsHide: true }); });
