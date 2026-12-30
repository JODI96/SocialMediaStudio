# SocialMediaStudio

Hier entstehen die Lernvideos für den Tech-Kanal. Aus einem Drehbuch rendert Blender Bild für Bild ein fertiges Video, das Studio zeigt dabei alles live.

**Es gibt nur diesen einen Weg.** Die erste Fassung (3D-Spiel im Browser mit Café, Boxhalle und realistischen Figuren) wurde am 30.12.2026 auf Wunsch entfernt und soll nicht wieder gebaut werden.

## Filme

Das fertige Video liegt immer in `projekte/<name>/export/`, dazu Titelbild und Beschreibung.

| Projekt | Thema | Stil |
| --- | --- | --- |
| `kurve` | Birch und Swinnerton-Dyer, KI-Beweis | **aktueller Stil, Vorlage für neue Filme**: Nacht, rötlich, Stimme `sie`, auf den Takt |
| `schloss` | Verschlüsselung und Quantencomputer | Nacht, blau, Stimme `sie` |
| `tresor` | Kurzfassung zum selben Thema | erster Film im Nachtstil |
| `smoothie` | Verschlüsselung mit Viktor und Nico | alter bunter Stil, abgelehnt |
| `ki-kampf-kino` | Welche KI ist die beste | alter bunter Stil, abgelehnt |

`kino/szenen_kurve.py` braucht `szenen_schloss.py`, `szenen_tresor.py` und `szenen_smoothie.py`. Diese Dateien also nicht löschen.

## Starten

`studio.bat` doppelklicken. Das Studio öffnet sich unter http://localhost:4600.

- **Live** zeigt jedes Bild, während es gerendert wird. Rechts steht, was gerade passiert.
- **Fertiges Video** zeigt das Ergebnis. **Ordner öffnen** bringt dich zur Datei.

Von der Kommandozeile: `node studio/machen.mjs kurve` (das Studio zeigt dabei alles mit an). Mit `--ab export` wird nur ab diesem Schritt neu gemacht. Schritte: `drehbuch`, `stimme`, `mischung`, `aufnahme`, `export`.

Nach Änderungen am Code in `studio/` muss das Studio neu gestartet werden.

## Musik

Das fertige Video hat Stimme und einzelne Effekte, aber keine Musik und kein Hintergrundgeräusch. Drei Wege:

- Musik direkt in TikTok, Instagram oder im Schnittprogramm darüberlegen. `kurve` ist auf "Matryoshka II" geschnitten (145 BPM), das Lied beginnt bei Sekunde 0.
- `ton/umgebung/.venv/Scripts/python.exe ton/musik_dazu.py <projekt> <lieddatei>` macht eine zweite Fassung mit Musik, die Fassung ohne bleibt.
- Eine Datei `musik.mp3` in den Projektordner legen und ab `mischung` neu machen. Dann mischt das Studio sie leise darunter und senkt sie ab, sobald jemand spricht.

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `projekte/` | Ein Ordner pro Video: `projekt.json` (Drehbuch), `ton/`, `aufnahme/`, `export/` |
| `kino/` | Figuren, Kulissen, Kamera, Untertitel (Blender) |
| `ton/` | Stimmen sprechen, Klänge, Mischung |
| `studio/` | Server, Oberfläche, Zeitplan und Ablauf der Aufnahme |
| `bibliothek/` | Stimmen und Schriften |
| `vorlagen/` | Für den Stil zählen die neun Reels `SaveInta*`. `reel_cafe` und `reel_sommer` gehörten zur entfernten ersten Fassung |
| `stilprobe/` | Freigegebene Standbilder der Nachtfilme |
| `kanal/` | Bio, Profilbild und Archiv |

## Drehbuch

```json
{ "bild": "dreieck", "wer": "sie", "text": "Ein Dreieck mit Fläche sechs? Drei, vier, fünf. Leicht.",
  "vorlauf": 0.1, "nachlauf": 0.2, "betont": ["Leicht"], "klang": [{ "art": "ding", "bei": "Leicht", "laut": 0.5 }] }
```

- `bild` ist die Einstellung. Was dort zu sehen ist, steht in der Kulissendatei. Ganz oben in `projekt.json` steht, welche gilt: `"kulissen": "szenen_kurve"` heisst `kino/szenen_kurve.py`. Die Liste `BLOECKE` am Ende der Datei ordnet die Bilder zu.
- `bei` ist ein gesprochenes Wort oder eine Zahl in Sekunden. Klänge und Einblendungen hängen damit am Wort, auch wenn sich der Satz ändert.
- `sprich`: andere Schreibweise nur für die Stimme (zum Beispiel ausgeschriebene Zahlen).
- `zahl`, `quelle`, `betont` und `begriff` (Fachwort oben im Bild) sind Schrift und kommen erst beim Export dazu. `untertitel_y` schiebt den Untertitel einer Einstellung nach unten oder oben (normal 1395).
- `kasten` ganz oben ist die Farbe der Textkästen (zum Beispiel `"1C0C34"`, Reihenfolge Blau, Grün, Rot).
- `auswahl` spricht jeden Satz mehrmals und nimmt die beste Aufnahme. Nur geänderte Sätze werden neu gesprochen.
- Klänge stehen in `ton/klaenge.py`. Ein neuer ist jeweils eine neue Funktion.

Das Studio prüft das Drehbuch vor jeder Aufnahme und sagt genau, wo etwas nicht stimmt.

Abgebrochene Aufnahmen machen dort weiter, wo sie waren. Ändern sich Drehbuch, Ton-Einträge oder Kulissen, rendert das Studio alle Bilder neu.

## Prüfen

- Alle Einstellungen klein auf einem Bogen: `ton/umgebung/.venv/Scripts/python.exe kino/standbilder.py <projekt> <zielordner>`
- Springende Teile suchen: `werkzeuge/blender45/blender.exe -b --factory-startup --python kino/ruckel.py -- <projekt> <block> <zielordner> --nur-bauen`
- Ton prüfen (Rauschen, Pausen, Lautheit, jeder Satz): `ton/umgebung/.venv/Scripts/python.exe ton/pruefen.py <projekt> [vergleichsprojekt]`
- Einzelne Bilder: `werkzeuge/blender45/blender.exe -b --factory-startup --python kino/rendern.py -- <projekt> <block> <zielordner> --bilder 10,20 --klein 50`
- Figuren gross ansehen: `werkzeuge/blender45/blender.exe -b --factory-startup --python kino/pruefstand.py -- <zielordner>`

## Rechte

- Schrift: Poppins (OFL, Lizenz liegt in `bibliothek/schriften`).
- Stimmen: künstlich entworfen, keine Kopie einer echten Person. Die Erzählerin `sie` und Viktor sprechen mit VoxCPM2 (Apache-2.0, eigene Umgebung `ton/umgebung_vox`, Einstellung `"modell": "vox"` in der `stimme.json`), Nico mit Qwen3-TTS.
- Klänge und Figuren: selbst erzeugt.
