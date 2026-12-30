"""Profilbild mit Viktor:  blender -b --factory-startup --python kino/profilbild.py -- <zielordner> [groesse] [farbe:haltung ...]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from welt import *
from figuren import *
import bild
ziel, *rest = sys.argv[sys.argv.index("--") + 1:]
gross = int(rest[0]) if rest else 1080
wahl = rest[1:] or ["petrol:spott"]
FARBE = {"nacht": ("#07182b", "#3fd8ff"), "gelb": ("#ffb000", "#ffd070"), "rot": ("#d3180f", "#ff8a5a"), "petrol": ("#00897b", "#7ff0dd")}
HALTUNG = {"kuehl": (pose(MIENE["gelangweilt"]), (0, 0, 0, 8), (0, -2.7, 1.46), (0, 0, 1.455), 108),
           "spott": (pose(MIENE["spott"]), (0, 0, 0, 8), (0, -2.7, 1.46), (0, 0, 1.455), 108)}
B = Bahn()
himmel("#554a40", "#30343c", .7)
flaeche("haupt", (-1.7, -2.6, 2.7), (0, 0, 1.4), 120, 1.4, "#fff0dc")
flaeche("fuell", (2.4, -2.4, 1.5), (0, 0, 1.3), 38, 2.2, "#cfe2ff")
kante = [flaeche("kante_l", (-1.4, 1.5, 2.2), (0, 0, 1.45), 110, .8), flaeche("kante_r", (1.5, 1.5, 2.0), (0, 0, 1.4), 130, .8)]
v = Mensch("Viktor", "viktor", B)
k = bild.Kamera(B)
waende = {f: objekt("wand_" + f, kiste("w_" + f, 14, .1, 14, 0), stoff("wand_" + f, FARBE[f][0], 1, glut=.85, glutfarbe=FARBE[f][0]), ort=(0, 4, 1.4)) for f in {w.split(":")[0] for w in wahl}}
for i, w in enumerate(wahl, 1):
    p, wo, von, nach, mm = HALTUNG[w.split(":")[1]]
    v.stelle(i, 1.4, p, wo, von)
    k.stelle(i, 0, von, nach, mm, 11, (0, -.2, 1.45), hand=0)
klammer = stoff("klammer", "#ffffff", .5, glut=1.6, glutfarbe="#ffe08a")
for n, r in (("auf", -1), ("zu", 1)):
    rohr("klammer_" + n, [(r * .262, .25, 1.60), (r * .392, .25, 1.445), (r * .262, .25, 1.29)], .024, klammer, glatt=False)
B.schreibe()
bild.einrichten(gross, gross, 64, wisch=0, glut=.06)
for i, w in enumerate(wahl, 1):
    f = w.split(":")[0]
    for n, o in waende.items():
        o.hide_render = n != f
    for l in kante:
        (getattr(l, "data", l)).color = farbe(FARBE[f][1])[:3]
    bpy.context.scene.frame_set(i)
    bpy.context.scene.render.filepath = f"{ziel}/{w.replace(':', '_')}.png"
    bpy.context.scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("FERTIG", w, flush=True)
