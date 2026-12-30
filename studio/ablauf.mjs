// Der Weg vom Drehbuch zum fertigen Video. Jeder Schritt meldet live ans Studio, was gerade passiert.
import { spawn } from 'node:child_process';
import { promises as fs, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { WURZEL } from './dateien.mjs';
import { lade, ordner, plan, pruefe } from './projekte.mjs';

export const SCHRITTE = [['drehbuch', 'Drehbuch prüfen'], ['stimme', 'Stimmen sprechen'], ['mischung', 'Ton mischen'], ['aufnahme', 'Bilder rendern'], ['export', 'Video fertigstellen']];
const PYTHON = path.join(WURZEL, 'ton/umgebung/.venv/Scripts/python.exe');

export class Ablauf {
  constructor(sende) { this.sende = sende; this.stand = { laeuft: false }; this.protokoll = []; this.kinder = new Set(); }
  melde(text, art = 'info') { const z = { zeit: Date.now(), text, art }; this.protokoll.push(z); if (this.protokoll.length > 400) this.protokoll.shift(); this.sende({ ...z, art: 'protokoll', stufe: art }); console.log(`[${new Date().toLocaleTimeString('de-CH')}] ${text}`); }
  setze(x) { Object.assign(this.stand, x); this.sende({ art: 'stand', stand: this.stand }); }

  async mache(id, { ab = 'drehbuch' } = {}) {
    if (this.stand.laeuft) throw new Error('Es läuft schon eine Aufnahme');
    ordner(id); this.abbruch = false; const p = await lade(id);
    this.setze({ laeuft: true, projekt: id, titel: p.titel, schritt: null, fertig: [], fehler: null, start: Date.now(), einstellung: null, bild: 0, bilder: 0, anteil: 0, text: '' });
    this.melde(`Projekt "${p.titel}" gestartet`);
    try {
      let los = false;
      for (const [s, name] of SCHRITTE) {
        if (s === ab) los = true; if (!los) { this.stand.fertig.push(s); continue; }
        if (this.abbruch) throw new Error('Abgebrochen');
        this.setze({ schritt: s, anteil: 0, text: name }); this.melde(name, 'schritt');
        await this['_' + s](id, p); this.stand.fertig.push(s); this.setze({});
      }
      this.setze({ laeuft: false, schritt: null, text: 'Fertig', anteil: 1 }); this.melde(`Fertig in ${Math.round((Date.now() - this.stand.start) / 1000)} Sekunden`, 'gut');
    } catch (e) { const t = this.abbruch ? 'Abgebrochen' : e.message; this.setze({ laeuft: false, fehler: t, text: t }); this.melde(t, 'fehler'); throw e; } finally { this.sende({ art: 'projekte' }); }
  }
  async stopp() { this.abbruch = true; for (const k of this.kinder) k.kill(); }

  _lauf(befehl, args, beiMeldung) {
    return new Promise((ok, no) => {
      const k = spawn(befehl, args, { cwd: WURZEL, windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }); this.kinder.add(k); let rest = '', fehler = '';
      k.stdout.setEncoding('utf8'); k.stdout.on('data', d => { const z = (rest + d).split(/\r?\n/); rest = z.pop(); for (const l of z) if (l.startsWith('@')) beiMeldung?.(JSON.parse(l.slice(1))); });
      k.stderr.setEncoding('utf8'); k.stderr.on('data', d => { fehler = (fehler + d).slice(-3000); }); k.on('error', no);
      k.on('close', c => { this.kinder.delete(k); c === 0 ? ok() : no(new Error(`${path.basename(args[0] || befehl)} ist gescheitert: ${fehler.trim().split('\n').slice(-4).join(' | ')}`)); });
    });
  }
  async _drehbuch(id, p) {
    const f = await pruefe(id); if (f.length) throw new Error('Drehbuch: ' + f.join(' · '));
    this.melde(`${p.szenen.length} Szenen, ${p.szenen.reduce((n, s) => n + s.einstellungen.length, 0)} Einstellungen, keine Fehler`);
  }
  async _stimme(id) {
    await this._lauf(PYTHON, ['ton/sprechen.py', id], m => {
      if (m.schritt === 'stimme' && m.offen === 0) this.melde('Alle Sätze sind schon gesprochen');
      else if (m.schritt === 'stimme' && m.offen) this.melde(`${m.offen} Sätze neu, Stimmen werden geladen`);
      else if (m.schritt === 'stimme') this.setze({ anteil: (m.nr - 1) / m.von, text: `${m.wer}: ${m.text}` });
      else if (m.schritt === 'stimme_fertig') { this.setze({ anteil: m.nr / m.von }); this.melde(`${m.text}  (${m.dauer} s, Verständlichkeit ${Math.round(m.guete * 100)} %)`, m.guete < .85 ? 'warnung' : 'info'); }
    });
    const fehlt = (await plan(id)).einstellungen.filter(e => !e.fertig); if (fehlt.length) throw new Error(`Stimme fehlt: ${fehlt.map(e => e.text).join(' / ')}`);
  }
  async _mischung(id) { const z = await plan(id); await fs.writeFile(path.join(ordner(id), 'zeitplan.json'), JSON.stringify(z)); await this._lauf(PYTHON, ['ton/mischen.py', id]); this.melde(`Ton gemischt, ${z.dauer.toFixed(1)} Sekunden`); }

  /** Blender rendert Block für Block, jedes fertige Bild geht live ans Studio. */
  async _aufnahme(id, p) {
    const z = await plan(id), o = path.join(ordner(id), 'aufnahme'), roh = path.join(o, 'roh'); await fs.mkdir(path.join(o, 'bilder'), { recursive: true });
    // Hat sich Drehbuch, Stimme oder Kulisse geändert, sind alte Bilder wertlos.
    const stempel = createHash('sha1').update(JSON.stringify(z, (k, w) => ['zahl', 'quelle', 'betont', 'begriff', 'untertitel_bis', 'untertitel_y'].includes(k) ? undefined : w)); // Schrift kommt erst beim Export dazu
    const kulissen = p.kulissen || 'szenen';
    for (const f of new Set(['welt', 'figuren', 'szenen', kulissen, 'bild', 'rendern'])) stempel.update(await fs.readFile(path.join(WURZEL, 'kino', f + '.py')));
    const marke = path.join(o, 'stempel.txt'), jetzt = stempel.digest('hex'), alt = await fs.readFile(marke, 'utf8').catch(() => '');
    if (alt !== jetzt) { await fs.rm(roh, { recursive: true, force: true }); await fs.writeFile(marke, jetzt); } await fs.mkdir(roh, { recursive: true });
    const text = await fs.readFile(path.join(WURZEL, 'kino', kulissen + '.py'), 'utf8'), bloecke = [...text.slice(text.indexOf('BLOECKE = [')).matchAll(/\("(\w+)", \w+, \[/g)].map(m => m[1]);
    let fertig = (await fs.readdir(roh)).filter(f => /^\d{5}\.jpg$/.test(f)).length; const schon = fertig, t0 = Date.now(); let letzte = -1; this.setze({ bilder: z.bilder });
    for (const b of bloecke) { if (this.abbruch) throw new Error('Abgebrochen'); this.setze({ text: `Baue Kulisse "${b}"` });
      await this._lauf(path.join(WURZEL, 'werkzeuge/blender45/blender.exe'), ['-b', '--factory-startup', '--python-exit-code', '3', '--python', 'kino/rendern.py', '--', id, b, roh], async m => {
        if (m.bild === undefined) return; fertig++; const e = z.einstellungen.find(e => m.bild / z.fps < e.ende - 1e-6) || z.einstellungen.at(-1), bps = (fertig - schon) / ((Date.now() - t0) / 1000);
        if (e.nr !== letzte) { letzte = e.nr; this.melde(`Szene ${e.szene + 1} · ${p.szenen[e.szene].name}${e.text ? ` · ${e.wer}: ${e.text}` : ''}`); }
        this.setze({ bild: m.bild + 1, einstellung: e.nr, anteil: fertig / z.bilder, bps: +bps.toFixed(2), rest: Math.round((z.bilder - fertig) / bps), text: e.text || 'Zwischenbild' });
        const jpg = await fs.readFile(path.join(roh, String(m.bild).padStart(5, '0') + '.jpg')).catch(() => null); if (!jpg) return; this.sendeBild?.(jpg);
        if (m.bild === Math.floor((e.start + e.dauer * .55) * z.fps)) { await fs.writeFile(path.join(o, 'bilder', `${e.nr}.jpg`), jpg); this.sende({ art: 'kachel', projekt: id, nr: e.nr }); } }); }
    const da = (await fs.readdir(roh)).filter(f => /^\d{5}\.jpg$/.test(f)).length; if (da !== z.bilder) throw new Error(`Aufnahme unvollständig (${da}/${z.bilder})`); this.setze({ bild: z.bilder, anteil: 1 });
  }
  async _export(id, p) {
    const o = ordner(id), e = path.join(o, 'export'), ziel = path.join(e, `${id}.mp4`); await fs.mkdir(e, { recursive: true });
    await this._lauf(PYTHON, ['kino/fertig.py', id, path.join(o, 'aufnahme/roh'), ziel]);
    const nr = p.titelbild ?? 0, k = path.join(o, 'aufnahme/bilder', `${nr}.jpg`); if (existsSync(k)) await fs.copyFile(k, path.join(e, 'titelbild.jpg'));
    this.melde(`Gespeichert: ${path.relative(WURZEL, ziel)}`, 'gut');
  }

}
