// Macht ein Bildschirmfoto der Studio-Oberfläche.   node studio/ansehen.mjs ziel.png [breite hoehe] [klick-auswahl]
import { chromium } from 'playwright';
const [ziel, b = 1500, h = 900, klick] = process.argv.slice(2);
const br = await chromium.launch(), s = await br.newPage({ viewport: { width: +b, height: +h } });
s.on('pageerror', e => console.log('FEHLER', e.message));
await s.goto(`http://localhost:${process.env.STUDIO_PORT || 4600}`); await s.waitForTimeout(1200);
if (klick) { await s.click(klick); await s.waitForTimeout(1500); }
await s.screenshot({ path: ziel }); await br.close();
