# SocialMediaStudio

Macht aus einem Drehbuch ein fertiges Hochkant-Video für TikTok und Reels: Stimme, 3D-Bilder, Untertitel, Klänge und Schnitt. Alles läuft lokal, eine kleine Weboberfläche zeigt jedes Bild live, während es gerendert wird.

![Standbild aus dem Projekt "kurve"](stilprobe/kurve.jpg)

## So funktioniert es

1. `projekte/<name>/projekt.json` enthält das Drehbuch, `kino/szenen_<name>.py` die Kulissen.
2. `ton/` spricht jeden Satz mehrmals, prüft ihn mit Spracherkennung und mischt den Ton.
3. `kino/` rendert die Bilder mit Blender und setzt Untertitel und Quellen dazu.
4. `studio/` steuert den Ablauf und zeigt ihn im Browser.

Die ausführliche Anleitung steht in [LIESMICH.md](LIESMICH.md), die Belege zu jedem Video in `projekte/<name>/quellen.md`.

## Einrichten

Entwickelt unter Windows mit einer NVIDIA-Grafikkarte. Nicht im Repo, weil zu gross oder von anderen:

| Was | Wohin |
| --- | --- |
| [Node.js](https://nodejs.org) und [ffmpeg](https://ffmpeg.org) | normal installieren, beide müssen im Pfad liegen |
| [Blender 4.5 LTS](https://www.blender.org/download/lts/4-5/) (benutzt: 4.5.18) | `werkzeuge/blender45/` |
| Modell `Qwen/Qwen3-TTS-12Hz-1.7B-Base` von Hugging Face | `ton/modelle/Base/` |
| Modell `openbmb/VoxCPM2` von Hugging Face | `ton/modelle/VoxCPM2/` |

Danach mit [uv](https://docs.astral.sh/uv/) die beiden Python-Umgebungen und die Node-Pakete anlegen:

```
uv sync --project ton/umgebung
uv sync --project ton/umgebung_vox
npm install
node studio/server.mjs
```

Fertige Videos, Vorlagen-Reels und Kanal-Dateien, die in `LIESMICH.md` erwähnt sind, gehören nicht zum Repo.

## Hinweis

Stimmen und Bilder sind künstlich erzeugt. Die Schrift Poppins steht unter der OFL (Lizenz in `bibliothek/schriften`). Das Projekt entstand zusammen mit [Claude Code](https://claude.com/claude-code).
