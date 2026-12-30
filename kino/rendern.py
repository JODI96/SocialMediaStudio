"""Rendert einen Block eines Kino-Projekts mit Blender.

blender -b --factory-startup --python kino/rendern.py -- <projekt> <block> <zielordner> [--bilder 10,20,30] [--proben 32] [--klein 50]
Meldet jedes fertige Bild mit einer Zeile, die mit @ beginnt. Vorhandene Bilder werden nicht noch einmal gerendert.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
import bild
import importlib
from figuren import mund
from welt import WURZEL, Bahn, klemme

a = argparse.ArgumentParser()
a.add_argument("projekt"), a.add_argument("block"), a.add_argument("ziel")
a.add_argument("--bilder"), a.add_argument("--nur-bauen", action="store_true"), a.add_argument("--proben", type=int, default=32), a.add_argument("--klein", type=int, default=100), a.add_argument("--schritt", type=int, default=1), a.add_argument("--versatz", type=int, default=0)
a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
plan = json.loads((WURZEL / "projekte" / a.projekt / "zeitplan.json").read_text(encoding="utf-8"))
szenen = importlib.import_module(json.loads((WURZEL / "projekte" / a.projekt / "projekt.json").read_text(encoding="utf-8")).get("kulissen", "szenen"))
FPS = plan["fps"]


class Ablauf:
    def __init__(self):
        self.e = plan["einstellungen"]
        self.namen = {e["bild"]: e["nr"] for e in self.e}

    def nummer(self, name):
        return self.namen[name]

    def t(self, nr):
        return self.e[nr]["start"]

    def dauer(self, nr):
        return self.e[nr]["dauer"]

    def nr(self, t):
        return next((e["nr"] for e in self.e if t < e["ende"] - 1e-6), self.e[-1]["nr"])

    def wort(self, nr, w):
        n = lambda x: "".join(c for c in x.lower() if c.isalnum())
        return next(x["start"] for x in self.e[nr]["worte"] if n(x["wort"]) == n(w))

    def mund(self, wer, t):
        e = self.e[self.nr(t)]
        return mund(e["worte"], e["pegel"], t, e["tonStart"], FPS) if e.get("wer") == wer else (0.0, 0.0)


c, B = Ablauf(), Bahn()
name, bau, bilder = next(x for x in szenen.BLOECKE if x[0] == a.block)
nrn = [c.nummer(b) for b in bilder]
von, bis = round(c.t(nrn[0]) * FPS), round((c.t(nrn[-1]) + c.dauer(nrn[-1])) * FPS)
K = bild.Kamera(B)
stelle = bau(c, B, K, nrn)
schnitte, vorher = {round(c.t(n) * FPS) for n in nrn}, -9
wunsch = [int(x) for x in a.bilder.split(",")] if a.bilder else list(range(von + a.versatz, bis, a.schritt))
for b in (range(von, bis) if not a.bilder else sorted({x + d for x in wunsch for d in (-1, 0, 1) if von <= x + d < bis})):
    if b - 1 != vorher or b in schnitte:  # nach einem Schnitt zuerst die neue Kamera bestimmen, sonst schauen alle noch zur alten
        B.stumm = True
        stelle(b, b / FPS)
        B.stumm = False
    stelle(b, b / FPS)
    vorher = b
B.schreibe()
# An harten Schnitten darf die Bewegungsunschärfe nicht über den Schnitt wischen
bild.einrichten(round(1080 * a.klein / 100), round(1920 * a.klein / 100), a.proben, FPS)
ziel = Path(a.ziel)
ziel.mkdir(parents=True, exist_ok=True)
s = bpy.context.scene
print("@" + json.dumps({"block": name, "von": von, "bis": bis, "bereit": True}), flush=True)
if a.nur_bauen:
    print("GEBAUT", name, von, bis, len(bpy.data.objects), flush=True)
    sys.exit(0)
for b in wunsch:
    f = ziel / f"{b:05d}.jpg"
    if f.exists() and not a.bilder:
        continue
    t = time.time()
    s.render.use_motion_blur = b not in schnitte and b + 1 not in schnitte
    s.frame_set(b)
    s.render.filepath = str(f.with_suffix(".tmp.jpg"))
    bpy.ops.render.render(write_still=True)
    f.with_suffix(".tmp.jpg").replace(f)
    print("@" + json.dumps({"bild": b, "sek": round(time.time() - t, 2)}), flush=True)
