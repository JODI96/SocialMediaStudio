// Liefert Oberfläche und Projekte aus. Unterstützt Teilabrufe, damit Videos spulbar sind.
import { createReadStream, promises as fs } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const WURZEL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPEN = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', mjs: 'text/javascript', css: 'text/css; charset=utf-8',
  json: 'application/json; charset=utf-8', png: 'image/png', jpg: 'image/jpeg', svg: 'image/svg+xml', wav: 'audio/wav',
  mp3: 'audio/mpeg', mp4: 'video/mp4' };
const WEGE = [['/projekte/', 'projekte/'], ['/ui/', 'studio/ui/']];

export async function datei(req, res) {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (p === '/') p = '/ui/index.html';
  const w = WEGE.find(([v]) => p.startsWith(v));
  const ziel = w && path.resolve(WURZEL, w[1], p.slice(w[0].length));
  if (!ziel || !ziel.startsWith(path.resolve(WURZEL, w[1]))) { res.writeHead(404).end('nicht gefunden'); return; }
  let s; try { s = await fs.stat(ziel); } catch { res.writeHead(404).end('nicht gefunden'); return; }
  if (!s.isFile()) { res.writeHead(404).end('nicht gefunden'); return; }
  const kopf = { 'Content-Type': TYPEN[path.extname(ziel).slice(1).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-cache',
    'Accept-Ranges': 'bytes', 'Last-Modified': s.mtime.toUTCString() };
  if (req.headers['if-modified-since'] === kopf['Last-Modified']) { res.writeHead(304).end(); return; }
  const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
  if (m) {
    const von = m[1] ? +m[1] : Math.max(0, s.size - +m[2]), bis = m[1] && m[2] ? Math.min(+m[2], s.size - 1) : s.size - 1;
    if (von > bis) { res.writeHead(416, { 'Content-Range': `bytes */${s.size}` }).end(); return; }
    res.writeHead(206, { ...kopf, 'Content-Range': `bytes ${von}-${bis}/${s.size}`, 'Content-Length': bis - von + 1 });
    createReadStream(ziel, { start: von, end: bis }).pipe(res);
  } else { res.writeHead(200, { ...kopf, 'Content-Length': s.size }); createReadStream(ziel).pipe(res); }
}
