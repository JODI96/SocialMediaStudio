// Rechnet aus Drehbuch und gesprochenen Sätzen den genauen Ablauf. Die Ausgabe gehört zum Stempel der Aufnahmen: ändert sie sich, werden alle Bilder neu gerendert.
const normal = w => w.toLowerCase().replace(/[^a-z0-9äöüé]/g, '');
/** Zeitpunkt: Zahl = Sekunden ab Einstellung, Text = sobald dieses Wort gesprochen wird. */
export function wann(bei, start, worte) {
  if (typeof bei === 'number') return start + bei;
  if (bei == null) return worte[0]?.start ?? start;
  const s = bei.split(' ').map(normal);
  for (let i = 0; i <= worte.length - s.length; i++) if (s.every((x, k) => normal(worte[i + k].wort).startsWith(x))) return worte[i].start;
  throw new Error(`Wort "${bei}" kommt im Satz nicht vor: ${worte.map(w => w.wort).join(' ')}`);
}
export function zeitplan(projekt, ton) {
  const fps = projekt.fps || 24, r = x => Math.round(x * fps) / fps; let t = 0, nr = 0; const aus = [];
  projekt.szenen.forEach((sz, si) => {
    const stimmung = {};
    sz.einstellungen.forEach((e, ei) => {
      const id = `${si}.${ei}`, satz = e.text ? ton[id] : null;
      const vor = e.vorlauf ?? (ei === 0 && si === 0 ? .3 : .16), nach = e.nachlauf ?? .2;
      // Ohne fertige Stimme wird die Länge geschätzt, damit Vorschau und Planung trotzdem funktionieren.
      const lang = satz ? satz.dauer : e.text ? e.text.length / 14 : 0;
      const start = t, tonStart = start + vor, dauer = r(e.text ? vor + lang + nach : e.dauer || 1.5);
      const roh = satz?.worte || (e.text ? e.text.split(' ').map((w, i, a) => ({ wort: w, start: lang * i / a.length, ende: lang * (i + .9) / a.length })) : []);
      const worte = roh.map(w => ({ wort: w.wort, start: w.start + tonStart, ende: w.ende + tonStart }));
      const vorher = { ...stimmung }; Object.assign(stimmung, e.stimmung);
      aus.push({ ...e, id, nr: nr++, szene: si, start, ende: start + dauer, dauer, tonStart, tonDatei: satz?.datei, worte, pegel: satz?.pegel || [], fertig: !e.text || !!satz,
        stimmung: { ...stimmung }, stimmungVorher: ei ? vorher : { ...stimmung }, bilder: { ...sz.bilder, ...e.bilder },
        gesten: (e.gesten || []).map(g => ({ ...g, start: wann(g.bei, start, worte) })),
        einblendungen: [e.einblendung || []].flat().map(x => ({ ...x, start: wann(x.bei, start, worte) })).map((x, i, a) => ({ ...x, ende: x.dauer ? x.start + x.dauer : a[i + 1]?.start ?? start + dauer })),
        kameras: [{ kamera: e.kamera, fahrt: e.fahrt, start }, ...(e.schnitte || []).map(k => ({ ...k, start: r(wann(k.bei, start, worte) - .04) }))].map((k, i, a) => ({ ...k, ende: a[i + 1]?.start ?? start + dauer })),
        klang: (e.klang || []).map(k => typeof k === 'string' ? { art: k, start } : { ...k, start: wann(k.nach ?? k.bei ?? 0, start, worte) + (k.plus || 0) }) });
      t = start + dauer;
    });
  });
  return { fps, dauer: t, bilder: Math.round(t * fps), einstellungen: aus };
}
