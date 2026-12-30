"""Sucht Teile, die innerhalb einer Einstellung von einem Bild zum nächsten springen. Rendert nichts.
blender -b --factory-startup --python kino/ruckel.py -- <projekt> <block> <zielordner> --nur-bauen
Meldet SPRUNG mit Bildnummer und Einstellung. Steht nur GEPRUEFT da, ist alles ruhig."""
import sys
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
sys.path.insert(0, str(ORDNER))
import numpy as np
import welt

TEILE = ("kopf", "hand_", "rumpf", "fuss_", "unterarm", "Kamera", "tasse", "beute", "handy", "brief", "karte", "lupe", "zettel", "bart", "qwurzel")
G = {"__name__": "__main__", "__file__": str(ORDNER / "rendern.py")}


def pruefe(self):
    c, fps, fund = G["c"], G["FPS"], {}
    for name, (_, lage) in self.lage.items():
        if not any(t in name for t in TEILE):
            continue
        b, p, s = [x for x, _ in lage], np.array([tuple(m @ welt.V((0, -.15, .1))) for _, m in lage]), [m.to_scale().x for _, m in lage]
        if len(set(b)) != len(b):
            print("DOPPELT", name)
        shot, d = [c.nr(x / fps) for x in b], np.linalg.norm(np.diff(p, axis=0), axis=1)
        for i in range(1, len(d)):
            if shot[i] != shot[i + 1] or min(s[i], s[i + 1]) < .05:
                continue
            n = [d[j] for j in (i - 1, i + 1) if j < len(d) and shot[j] == shot[j + 1]]
            if d[i] > .05 and d[i] > 2.5 * max(n, default=0) + .02:
                fund.setdefault((int(b[i + 1]), c.e[shot[i + 1]]["bild"]), []).append(f"{name} {d[i]:.2f}")
    for k, v in sorted(fund.items()):
        print("SPRUNG", k, v[:6])
    print("GEPRUEFT", G["name"], len(self.lage), flush=True)
    sys.exit(0)


welt.Bahn.schreibe = pruefe
exec(compile((ORDNER / "rendern.py").read_text(encoding="utf-8"), G["__file__"], "exec"), G)
