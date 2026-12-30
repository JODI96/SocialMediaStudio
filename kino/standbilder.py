"""Rendert Standbilder aller Einstellungen klein und legt sie auf einen Bogen, zum Anschauen vor der grossen Aufnahme.
ton/umgebung/.venv/Scripts/python.exe kino/standbilder.py <projekt> <zielordner> [block,block:bild+bild|alle] [anteile .15,.6] [klein 33] [proben 12]"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

W = Path(__file__).resolve().parent.parent
projekt, ziel, wahl, anteile, klein, proben = (sys.argv[1:] + ["alle", ".15,.6", "33", "12"][len(sys.argv) - 3:])[:6]
ziel, o = Path(ziel).resolve(), W / "projekte" / projekt
plan = json.loads((o / "zeitplan.json").read_text(encoding="utf-8"))
t = (W / "kino" / (json.loads((o / "projekt.json").read_text(encoding="utf-8")).get("kulissen", "szenen") + ".py")).read_text(encoding="utf-8")
bloecke = {m[0]: re.findall(r'"(\w+)"', m[1]) for m in re.findall(r'\("(\w+)", \w+, \[(.*?)\]\)', t[t.index("BLOECKE = ["):], re.S)}
bild, alle = {e["bild"]: e for e in plan["einstellungen"]}, set()
for w in bloecke if wahl == "alle" else wahl.split(","):  # ein Blender nach dem andern, sonst reicht der Speicher nicht
    name, _, nur = w.partition(":")
    f = sorted({round((bild[s]["start"] + float(a) * bild[s]["dauer"]) * plan["fps"]) for s in (nur.split("+") if nur else bloecke[name]) for a in anteile.split(",")})
    for n in f:
        (ziel / f"{n:05d}.jpg").unlink(missing_ok=True)  # rendern.py überspringt vorhandene Bilder
    r = subprocess.run([str(W / "werkzeuge/blender45/blender.exe"), "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(W / "kino/rendern.py"), "--", projekt, name, str(ziel), "--bilder", ",".join(map(str, f)), "--klein", klein, "--proben", proben], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=W)
    print(name, "ok" if r.returncode == 0 else "FEHLER\n" + (r.stdout + r.stderr)[-2500:], flush=True)
    alle |= set(f)
b = [n for n in sorted(alle) if (ziel / f"{n:05d}.jpg").exists()]
if not b:
    sys.exit("Keine Bilder entstanden")
bogen = Image.new("RGB", (min(8, len(b)) * 288, -(-len(b) // 8) * 512))
for i, n in enumerate(b):
    im, e = Image.open(ziel / f"{n:05d}.jpg").resize((288, 512)), next(x for x in plan["einstellungen"] if n / plan["fps"] < x["ende"])
    ImageDraw.Draw(im).text((6, 6), f"{e['bild']} {n}", fill="yellow", stroke_width=2, stroke_fill="black")
    bogen.paste(im, (i % 8 * 288, i // 8 * 512))
bogen.save(ziel / "bogen.jpg", quality=88)
print("Bogen", ziel / "bogen.jpg")
