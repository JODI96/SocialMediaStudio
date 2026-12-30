// Oberfläche des Studios: zeigt live, was gerade gerendert wird, und steuert die Projekte.
const $ = s => document.querySelector(s);
const el = (tag, eig = {}, ...kinder) => { const e = Object.assign(document.createElement(tag), eig); e.append(...kinder.filter(k => k != null)); return e; };
const hole = async (weg, daten) => { const r = await fetch('/api/' + weg, daten === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(daten) }); const j = await r.json(); if (j.fehler && !Array.isArray(j.fehler)) throw new Error(j.fehler); return j; };
const zeit = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const FORMAT = { hochkant: ['9/16', 'Hochkant 1080 × 1920'], quer: ['16/9', 'Quer 1920 × 1080'], quadrat: ['1/1', 'Quadrat 1080 × 1080'] };
const NAME = { sie: 'Erzählerin', viktor: 'Viktor', nico: 'Nico' };
let projekte = [], projekt = null, plan = null, stand = {}, schritte = [], sicht = 'live', hatBild = false;

function zeigeProjekte() {
  $('#projekte').replaceChildren(...projekte.map(p => { const b = el('button', { onclick: () => waehle(p.id) }, el('span', { className: 'bild' }), el('span', {}, p.titel || p.id, el('small', { textContent: p.fehler || (stand.laeuft && stand.projekt === p.id ? 'Wird aufgenommen' : p.video ? 'Video fertig' : 'Drehbuch') })));
    if (p.bild) b.firstChild.style.backgroundImage = `url("${p.bild}?${p.video?.zeit}")`; b.setAttribute('aria-current', projekt?.id === p.id); return b; }));
}
async function ladeProjekte() { projekte = await hole('projekte'); zeigeProjekte(); }
async function waehle(id) {
  const [p, z] = await Promise.all([hole(`projekte/${id}`), hole(`projekte/${id}/zeitplan`)]); projekt = { ...p, id }; plan = z;
  const [v, text] = FORMAT[p.format] || FORMAT.hochkant; const [vb, vh] = v.split('/'); document.documentElement.style.setProperty('--verhaeltnis', v); document.documentElement.style.setProperty('--faktor', vb / vh);
  $('#titel').textContent = p.titel; $('#angaben').textContent = `${text}, ${zeit(z.dauer)} Minuten, ${p.szenen.length} Szenen, ${z.einstellungen.length} Einstellungen`;
  zeigeProjekte(); zeigeDrehbuch(); const i = projekte.find(x => x.id === id);
  setzeSicht(stand.laeuft && stand.projekt === id ? 'live' : i?.video ? 'video' : 'live'); zeigeStand();
}
const kachel = nr => `url("/projekte/${projekt.id}/aufnahme/bilder/${nr}.jpg?${Date.now()}")`;
function zeigeDrehbuch() {
  const teile = [], leiste = []; let sz = -1;
  for (const e of plan.einstellungen) {
    const neu = e.szene !== sz; if (neu) { sz = e.szene; teile.push(el('p', { className: 'szene' }, `${sz + 1}. ${projekt.szenen[sz].name} `, el('span', { textContent: projekt.szenen[sz].raum }))); }
    const s = el('button', { className: 'satz', onclick: () => springe(e.start + .05) }, el('span', { className: 'bild' }), el('span', {}, el('small', { textContent: `${zeit(e.start)}  ${NAME[e.wer] || (e.wer ?? 'ohne Text')}` }), e.text || 'Stille')); s.dataset.nr = e.nr; s.firstChild.style.backgroundImage = kachel(e.nr); teile.push(s);
    const b = el('button', { className: `${e.wer || ''}${neu && sz ? ' schnitt' : ''}`, title: e.text || 'ohne Text', textContent: e.text || '', onclick: () => springe(e.start + .05) }); b.style.flex = `${e.dauer} 1 0`; leiste.push(b);
  }
  $('#drehbuch').replaceChildren(...teile); $('#zeitleiste').replaceChildren(...leiste, el('i')); marke(0, false);
}
let markiert = -1;
function marke(t, folgen = true) {
  if (!plan) return; const e = plan.einstellungen.find(x => t < x.ende) || plan.einstellungen.at(-1), b = $('#zeitleiste').children[e.nr], i = $('#zeitleiste i');
  if (b && i) i.style.left = `${b.offsetLeft + b.offsetWidth * Math.min(1, (t - e.start) / e.dauer)}px`;
  if (markiert !== e.nr || !folgen) { markiert = e.nr; document.querySelectorAll('.satz').forEach(s => { const j = +s.dataset.nr === e.nr; s.classList.toggle('jetzt', j); if (j && folgen) { const k = $('#drehbuch'); k.scrollTop = s.offsetTop - k.offsetTop - k.clientHeight / 2; } }); }
}
function setzeSicht(s) {
  sicht = s; document.querySelectorAll('[data-sicht]').forEach(b => b.setAttribute('aria-selected', b.dataset.sicht === s)); const v = projekte.find(x => x.id === projekt?.id)?.video, laeuft = stand.laeuft;
  $('#live').hidden = s !== 'live'; $('#video').hidden = s !== 'video' || !v; if (s !== 'video') $('#video').pause();
  let leer = ''; if (s === 'live' && !hatBild) leer = laeuft ? 'Gleich erscheint hier das erste Bild.' : 'Sobald eine Aufnahme läuft, siehst du hier jedes Bild live.'; if (s === 'video' && !v) leer = 'Noch kein fertiges Video.';
  if (s === 'video' && v && $('#video').dataset.url !== v.url) { $('#video').dataset.url = v.url; $('#video').src = v.url; }
  $('#leer').textContent = leer;
}
function springe(t) { if (sicht === 'video' && !$('#video').hidden) $('#video').currentTime = t; marke(t, false); }
function zeigeStand() {
  const s = stand, l = !!s.laeuft; $('#machen').disabled = !projekt || l; $('#abbrechen').hidden = !l; $('#rec').hidden = !(l && s.schritt === 'aufnahme'); $('#oeffnen').hidden = !projekte.find(p => p.id === projekt?.id)?.video;
  $('#jetzt').textContent = s.text || 'Bereit'; $('#jetzt').className = s.fehler ? 'fehler' : ''; $('#fuellung').style.width = `${(s.anteil || 0) * 100}%`;
  $('#zahlen').textContent = l && s.schritt === 'aufnahme' && s.bild ? `Bild ${s.bild} von ${s.bilder}, ${s.bps} Bilder pro Sekunde, noch ${zeit(s.rest || 0)}` : '';
  $('#schritte').replaceChildren(...schritte.map(([id, name]) => { const f = s.fertig?.includes(id), j = s.schritt === id; return el('li', { className: j ? (s.fehler ? 'fehler' : 'jetzt') : f ? 'fertig' : '' }, name, el('span', { textContent: j ? (s.fehler ? 'Fehler' : `${Math.round((s.anteil || 0) * 100)} %`) : f ? 'fertig' : '' })); }));
  if (l && s.schritt === 'aufnahme' && s.projekt === projekt?.id && plan) marke(s.bild / plan.fps);
}
function schreibe(z) { const k = $('#protokoll'), unten = k.scrollHeight - k.scrollTop - k.clientHeight < 40; k.append(el('p', { className: z.art === 'protokoll' ? '' : z.art }, el('time', { textContent: new Date(z.zeit).toLocaleTimeString('de-CH') }), z.text)); while (k.children.length > 400) k.firstChild.remove(); if (unten) k.scrollTop = k.scrollHeight; }

let malt = false;
async function zeigeBild(blob) { if (malt) return; malt = true; try { const b = await createImageBitmap(blob), c = $('#live'); if (c.width !== b.width || c.height !== b.height) { c.width = b.width; c.height = b.height; } c.getContext('2d').drawImage(b, 0, 0); b.close(); if (!hatBild) { hatBild = true; if (sicht === 'live') $('#leer').textContent = ''; } } finally { malt = false; } }
function verbinde() {
  const ws = new WebSocket(`ws://${location.host}/live`); ws.binaryType = 'blob';
  ws.onmessage = async ({ data }) => {
    if (typeof data !== 'string') return zeigeBild(data); const m = JSON.parse(data);
    if (m.art === 'stand') { const vorher = stand; stand = m.stand; if (stand.laeuft && !vorher.laeuft) { if (projekt?.id !== stand.projekt) await waehle(stand.projekt); setzeSicht('live'); zeigeProjekte(); }
      if (vorher.schritt !== stand.schritt && stand.schritt === 'aufnahme' && projekt?.id === stand.projekt) { plan = await hole(`projekte/${projekt.id}/zeitplan`); zeigeDrehbuch(); } zeigeStand(); }
    if (m.art === 'protokoll') schreibe({ ...m, art: m.stufe || 'info' });
    if (m.art === 'kachel' && m.projekt === projekt?.id) { const b = document.querySelector(`.satz[data-nr="${m.nr}"] .bild`); if (b) b.style.backgroundImage = kachel(m.nr); }
    if (m.art === 'projekte') { await ladeProjekte(); if (projekt && !stand.fehler) await waehle(projekt.id); }
  };
  ws.onclose = () => { $('#jetzt').textContent = 'Verbindung zum Studio verloren, verbinde neu'; setTimeout(verbinde, 1500); };
}
document.querySelectorAll('[data-sicht]').forEach(b => b.onclick = () => setzeSicht(b.dataset.sicht));
$('#video').ontimeupdate = e => sicht === 'video' && marke(e.target.currentTime);
const tun = f => async () => { try { await f(); } catch (e) { schreibe({ zeit: Date.now(), text: e.message, art: 'fehler' }); } };
$('#machen').onclick = tun(() => hole(`projekte/${projekt.id}/machen`, {}));
$('#abbrechen').onclick = tun(() => hole('abbrechen', {})); $('#oeffnen').onclick = tun(() => hole(`projekte/${projekt.id}/ordner`, {}));
$('#neu').onclick = () => { $('#dialogfehler').textContent = ''; $('#dialog').showModal(); }; $('#zu').onclick = () => $('#dialog').close();
$('#dialog form').onsubmit = async e => { e.preventDefault(); try { const { id } = await hole('projekte', Object.fromEntries(new FormData(e.target))); $('#dialog').close(); e.target.reset(); await ladeProjekte(); await waehle(id); } catch (x) { $('#dialogfehler').textContent = x.message; } };
{ const s = await hole('stand'); stand = s.stand; schritte = s.schritte; s.protokoll.forEach(schreibe); await ladeProjekte(); zeigeStand(); const id = stand.projekt || projekte.find(p => !p.fehler)?.id; if (id) await waehle(id); verbinde(); }
