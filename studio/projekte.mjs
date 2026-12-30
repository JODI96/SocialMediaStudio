// Projekte lesen, anlegen, prüfen. Ein Projekt ist ein Ordner in projekte/ mit einer projekt.json.
import { promises as fs, existsSync } from 'node:fs';
import path from 'node:path';
import { WURZEL } from './dateien.mjs';
import { zeitplan } from './zeitplan.mjs';

export const ORT = path.join(WURZEL, 'projekte');
const lies = async p => JSON.parse(await fs.readFile(p, 'utf8'));
export function ordner(id) { if (!/^[a-z0-9-]+$/.test(id || '')) throw new Error('Ungültiger Projektname'); const o = path.join(ORT, id); if (!existsSync(path.join(o, 'projekt.json'))) throw new Error(`Projekt "${id}" gibt es nicht`); return o; }
export const lade = id => lies(path.join(ordner(id), 'projekt.json'));

export async function plan(id) {
  const o = ordner(id), p = await lade(id), ton = {};
  try {
    for (const [k, v] of Object.entries(await lies(path.join(o, 'ton/verzeichnis.json')))) {
      const [si, ei] = k.split('.').map(Number), e = p.szenen[si]?.einstellungen[ei];
      try { const d = await lies(path.join(o, 'ton', v + '.json')); if (e?.text === d.text && e.wer === d.wer) ton[k] = { ...d, datei: v + '.wav' }; } catch { /* Satz noch nicht gesprochen */ }
    }
  } catch { /* noch kein Ton */ }
  return zeitplan(p, ton);
}
export async function liste() {
  const aus = [];
  for (const id of await fs.readdir(ORT)) {
    try {
      const o = ordner(id), p = await lade(id), v = path.join(o, 'export', `${id}.mp4`), s = existsSync(v) && await fs.stat(v);
      aus.push({ id, titel: p.titel, thema: p.thema, format: p.format, szenen: p.szenen.length, einstellungen: p.szenen.reduce((n, x) => n + x.einstellungen.length, 0),
        video: s ? { url: `/projekte/${id}/export/${id}.mp4?${+s.mtime}`, zeit: +s.mtime, mb: +(s.size / 1e6).toFixed(1) } : null, bild: existsSync(path.join(o, 'export/titelbild.jpg')) ? `/projekte/${id}/export/titelbild.jpg` : null,
        geaendert: +(await fs.stat(path.join(o, 'projekt.json'))).mtime });
    } catch (e) { aus.push({ id, fehler: e.message }); }
  }
  return aus.sort((a, b) => (b.geaendert || 0) - (a.geaendert || 0));
}
export async function neu({ titel, thema = '' }) {
  if (!titel?.trim()) throw new Error('Bitte einen Titel angeben');
  const id = titel.toLowerCase().replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
  const o = path.join(ORT, id); if (existsSync(o)) throw new Error('Ein Projekt mit diesem Namen gibt es schon');
  await fs.mkdir(o, { recursive: true });
  // Kulissen baut man danach in kino/szenen_<name>.py, Vorbild ist kino/szenen_kurve.py
  await fs.writeFile(path.join(o, 'projekt.json'), JSON.stringify({ titel: titel.trim(), thema: thema.trim(), art: 'kino', kulissen: `szenen_${id.replace(/-/g, '_')}`, sprache: 'de', format: 'hochkant', fps: 24, auswahl: 6, titelbild: 0,
    szenen: [{ name: 'Haken', raum: 'nacht', einstellungen: [{ bild: 'haken', wer: 'sie', text: 'Hier steht der erste Satz.' }] }] }, null, 1));
  return id;
}
/** Findet Fehler im Drehbuch, bevor Zeit in Stimme und Aufnahme fliesst. */
export async function pruefe(id) {
  const k = await lade(id), f = [], name = k.kulissen || 'szenen', datei = path.join(WURZEL, 'kino', name + '.py');
  if (k.art !== 'kino') return ['In projekt.json fehlt "art": "kino"'];
  if (!existsSync(datei)) return [`Die Kulissen fehlen noch: kino/${name}.py`];
  const text = await fs.readFile(datei, 'utf8'), da = new Set([...text.slice(text.indexOf('BLOECKE = [')).matchAll(/"(\w+)"/g)].map(m => m[1]));
  for (const s of k.szenen) for (const e of s.einstellungen) if (!da.has(e.bild)) f.push(`${s.name}: Bild "${e.bild}" gibt es in kino/${name}.py nicht`);
  try { await plan(id); } catch (e) { f.push(e.message); }
  return f;
}
