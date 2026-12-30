"""Zeigt die Figuren gross zum Prüfen:  blender -b --factory-startup --python kino/pruefstand.py -- <zielordner> [ansicht ...]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from welt import *
from figuren import *
import bild
ziel, *wahl = sys.argv[sys.argv.index("--") + 1:]
B = Bahn()
himmel("#1b2a30", "#05070c", .5)
objekt("boden", kiste("b", 30, 30, .1, 0), stoff("boden", "#1b3a3a", .6), ort=(0, 0, -.05))
flaeche("haupt", (-2.2, -3.4, 3.4), (0, 0, 1.1), 260, 1.6, "#ffd9ad")
flaeche("fuell", (3.2, -2.6, 1.8), (0, 0, 1), 60, 2.4, "#6fb4ff")
flaeche("kante", (1.5, 3.2, 3), (0, 0, 1.3), 300, 1.2, "#ff9a4a")
v, n = Mensch("Viktor", "viktor", B), Mensch("Nico", "nico", B)
r1, r2 = Roboter("rot", "#c8201c", "USA", B, 1), Roboter("blau", "#1d55c9", "CHINA", B, 1, "#7ee0ff")
k = bild.Kamera(B)
A = {
 "ganz": (pose(HAENDE["tasse_ruhe"], MIENE["arrogant"]), (-.5, 0, 0, 8), (0, -5, 1.4), pose(HAENDE["fragen"], MIENE["verwirrt"]), (.5, 0, 0, -8), (0, -5, 1.4), (0, -5.2, 1.25), (0, 0, .92), 62),
 "nah": (pose(MIENE["spott"]), (-.28, 0, 0, 0), (0, -4, 1.45), pose(MIENE["begeistert"], mund=.8), (.28, 0, 0, 0), (0, -4, 1.4), (0, -2.6, 1.5), (0, 0, 1.42), 105),
 "seite": (pose(MIENE["gelangweilt"]), (-.3, 0, 0, 65), (3, 0, 1.45), pose(MIENE["geschockt"]), (.3, 0, 0, -65), (-3, 0, 1.4), (0, -2.6, 1.5), (0, 0, 1.42), 95),
 "hand": (pose(HAENDE["tasse_trinken"], MIENE["gelangweilt"]), (-.42, 0, 0, 10), (.3, -3, 1.5), pose(HAENDE["daumen_selbst"], MIENE["stolz"]), (.36, 0, 0, -10), (0, -4, 1.4), (0, -2.9, 1.35), (0, 0, 1.25), 80),
 "sitz": (pose(SITZT, HAENDE["tasse_ruhe"], MIENE["gelangweilt"], hr=(.17, .30, .72)), (-.55, 0, 0, 30), (-3, -5, 1.4), pose(HAENDE["arme_hoch"], MIENE["geschockt"]), (.5, 0, 0, -30), (3, -5, 1.4), (0, -5.2, 1.4), (0, 0, .98), 58),
 "zeig": (pose(HAENDE["zeigen_r"], MIENE["arrogant"]), (-.5, 0, 0, 25), (3, -5, 1.4), pose(HAENDE["faust_r"], MIENE["begeistert"]), (.5, 0, 0, -20), (3, -5, 1.4), (0, -4.4, 1.4), (0, 0, 1.1), 62),
 "robo": None}
wahl = wahl or list(A)
for i, w in enumerate(wahl, 1):
    x = A[w]
    if x:
        v.stelle(i, 1.4, x[0], x[1], x[2]); n.stelle(i, 1.4, x[3], x[4], x[5]); k.stelle(i, 0, *x[6:9], 9, (0, -.2, x[7][2] + .2))
        r1.stelle(i, 0, {}, (-90, 0, 0, 35)); r2.stelle(i, 0, {}, (90, 0, 0, -35))
    else:
        v.stelle(i, 1, pose(), (90, 0, 0, 0)); n.stelle(i, 1, pose(), (90, 3, 0, 0))
        r1.stelle(i, 0, {}, (-.6, 0, 0, 35)); r2.stelle(i, 0, dict(hr=(.1, .55, 1.35)), (.6, 0, 0, -35)); k.stelle(i, 0, (0, -5.6, 1.4), (0, 0, .98), 58, 11)
if len(wahl) == 1:  # eine Animation braucht zwei Punkte
    pass
B.schreibe()
bild.einrichten(1200, 860, 32, wisch=0)
for i, w in enumerate(wahl, 1):
    bpy.context.scene.frame_set(i); bpy.context.scene.render.filepath = f"{ziel}/p_{w}.jpg"
    t = time.time(); bpy.ops.render.render(write_still=True); print("FERTIG", w, round(time.time() - t, 1), "s", flush=True)
