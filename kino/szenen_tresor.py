"""Nachtstil: gesichtslose Figuren, ein Licht, ein riesiges Symbol. Film "Sie stehlen, was niemand lesen kann".

Die weisse Figur ist der Zuschauer ("DU"). Alles andere ist dunkel. c.t(nr) Beginn, c.wort(nr, "Wort") Zeitpunkt eines Wortes.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from figuren import glied, richte
from szenen_smoothie import WEG, Szene, lampen, maschine, schloss
from welt import *

R = math.radians
DUNKEL, GOLD = "#51617f", "#ffb03a"


# ---------- Bausteine ----------
def vereine(name, teile, stoffe):
    """Mehrere Netze zu einem einzigen: [(netz, lage, stoffnummer)]. Macht Mengen schnell."""
    bm = bmesh.new()
    for m, mx, nr in teile:
        n = len(bm.faces)
        k = m.copy()
        k.transform(mx)
        bm.from_mesh(k)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]:
            f.material_index, f.smooth = nr, True
        bpy.data.meshes.remove(k)
    aus = bpy.data.meshes.new(name)
    bm.to_mesh(aus)
    bm.free()
    for s in stoffe:
        aus.materials.append(s)
    return aus


def reif(name, profil, n=96):
    """Offener Ring aus einem Querschnitt [(z, radius), ...], innen wirklich leer (loft würde ihn zudecken)."""
    p, f, k = [], [], len(profil)
    for i in range(n):
        a = 2 * math.pi * i / n
        p += [(r * math.cos(a), r * math.sin(a), z) for z, r in profil]
        f += [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for j in range(k)]
    m = netz(name, p, f)
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(m)
    bm.free()
    return m


class Figur:
    """Glatte Figur ohne Gesicht, 1.76 m. Schaut nach -Y. Masse der Hände und Füsse wie bei figuren.Mensch."""
    OA, UA, OS, US = .285, .275, .40, .39

    def __init__(self, name, B, mat, gross=1.0, fein=1.0):
        n = int(28 * fein)
        self.B, self.gross, self.name = B, gross, name
        self.netze = dict(
            kopf=kugel("k", .150, .146, .162, n + 12, n), hals=kapsel("h", .16, .050, .058, n, 5),
            rumpf=loft("r", [(-.120, .04, .04), (-.105, .100, .066), (-.04, .143, .086), (.04, .140, .088), (.14, .124, .085), (.27, .130, .088), (.40, .158, .092), (.475, .150, .086), (.525, .095, .066), (.545, .04, .035)], n + 8),
            oa=kapsel("o", self.OA, .050, .043, n, 6), ua=kapsel("u", self.UA, .043, .036, n, 6), hand=kugel("d", .046, .034, .066, n, 14),
            os=kapsel("s", self.OS, .071, .056, n, 6), us=kapsel("t", self.US, .056, .043, n, 6), fuss=kapsel("f", .13, .046, .042, n, 6))
        self.mat, self.teile = mat, {}

    def baue(self):
        for k in ("kopf", "hals", "rumpf"):
            self.teile[k] = objekt(self.name + k, self.netze[k], self.mat)
        for k in ("oa", "ua", "hand", "os", "us", "fuss"):
            for s in "lr":
                self.teile[k + s] = objekt(self.name + k + s, self.netze[k].copy(), self.mat)
        self.haut()
        return self

    def haut(self):
        """Alle Teile zu einer einzigen glatten Haut verschmelzen, in jedem Bild neu. Keine Nähte an den Gelenken."""
        g = bpy.data.node_groups.new(self.name + "haut", "GeometryNodeTree")
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        alle, aus = g.nodes.new("GeometryNodeJoinGeometry"), g.nodes.new("NodeGroupOutput")
        for o in self.teile.values():
            n = g.nodes.new("GeometryNodeObjectInfo")
            n.transform_space = "RELATIVE"
            n.inputs["Object"].default_value = o
            g.links.new(n.outputs["Geometry"], alle.inputs[0])
            o.hide_render = True
        g.links.new(alle.outputs[0], aus.inputs[0])
        h = objekt(self.name + "haut", bpy.data.meshes.new("leer"), self.mat)
        h.modifiers.new("teile", "NODES").node_group = g
        m = h.modifiers.new("neu", "REMESH")
        m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", .0095 * self.gross, True
        m = h.modifiers.new("glatt", "SMOOTH")
        m.factor, m.iterations = .5, 14
        # Das Netz entsteht in jedem Bild neu. Haben zwei Netze zufällig gleich viele Punkte, verwischt die
        # Bewegungsunschärfe sie falsch (Löcher). Lose, unsichtbare Punkte machen die Anzahl immer verschieden.
        g = bpy.data.node_groups.new(self.name + "zahl", "GeometryNodeTree")
        for r in ("INPUT", "OUTPUT"):
            g.interface.new_socket("Geometry", in_out=r, socket_type="NodeSocketGeometry")
        N = lambda art, **w: [n := g.nodes.new(art), [setattr(n, k, v) for k, v in w.items()]][0]
        ein, aus, zeit, linie, alle = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeInputSceneTime"), N("GeometryNodeMeshLine"), N("GeometryNodeJoinGeometry")
        mal, rest = N("ShaderNodeMath", operation="MULTIPLY"), N("ShaderNodeMath", operation="MODULO")
        mal.inputs[1].default_value, rest.inputs[1].default_value = 20000, 30011
        linie.inputs["Offset"].default_value = (0, 0, 0)
        g.links.new(zeit.outputs["Frame"], mal.inputs[0]), g.links.new(mal.outputs[0], rest.inputs[0]), g.links.new(rest.outputs[0], linie.inputs["Count"])
        g.links.new(linie.outputs[0], alle.inputs[0]), g.links.new(ein.outputs[0], alle.inputs[0]), g.links.new(alle.outputs[0], aus.inputs[0])
        h.modifiers.new("zahl", "NODES").node_group = g

    def lagen(self, **p):
        q = dict(huefte=(0, 0, 0), beug=0, kipp=0, dreh=0, nick=0, kopf_dreh=0, kopf_kipp=0, hl=(.20, .03, .84), hr=(.20, .03, .84), el=(1, .4, 0), er=(1, .4, 0), fussl=(.09, 0, 0), fussr=(.09, 0, 0), knie=.1, handl=0, handr=0)
        q.update(p)
        e, h = {}, V((q["huefte"][0], -q["huefte"][1], .87 + q["huefte"][2]))
        r = e["rumpf"] = Matrix.Translation(h) @ lage((0, 0, 0), (q["beug"], q["kipp"], q["dreh"]))
        nacken = r @ V((0, .0, .50))
        rot = lage((0, 0, 0), (q["nick"], q["kopf_kipp"], q["kopf_dreh"]))
        e["kopf"] = Matrix.Translation(nacken + V((0, 0, .06))) @ rot @ Matrix.Translation((0, -.012, .178))
        e["hals"] = richte(nacken + (e["kopf"] @ V((0, .01, -.10)) - nacken) * 1.0, (nacken - e["kopf"] @ V((0, .01, -.10))).normalized())
        for s, v in (("l", 1), ("r", -1)):
            f = q["fuss" + s]
            hu = h + V((v * .072, 0, -.03))
            kn, fu, d0, d1, _ = glied(hu, V((v * f[0], -f[1], .06 + f[2])), self.OS, self.US, (v * q["knie"], -1, .1))
            e["os" + s], e["us" + s] = richte(hu, d0), richte(kn, d1)
            e["fuss" + s] = lage(fu + V((0, .03, -.012)), (R(-88), 0, v * .12))
            sch = r @ V((v * .150, 0, .425))
            x = q["h" + s]
            pol = q["e" + s]
            el, ha, d0, d1, pp = glied(sch, V((v * x[0], -x[1], x[2])), self.OA, self.UA, (v * pol[0], pol[1], pol[2]))
            e["oa" + s], e["ua" + s] = richte(sch, d0, pp), richte(el, d1, pp)
            e["hand" + s] = richte(ha, d1, pp) @ Matrix.Translation((0, 0, -.035))
        return e

    def stelle(self, b, wo, **p):
        W = wo if isinstance(wo, Matrix) else Matrix.Translation(wo[:3]) @ Matrix.Rotation(R(wo[3]), 4, "Z") @ Matrix.Scale(self.gross, 4)
        aus = {k: W @ m for k, m in self.lagen(**p).items()}
        for k, m in aus.items():
            self.B.setze(self.teile[k], b, m)
        return aus


TIPPEN = dict(hr=(.055, .27, 1.13), hl=(.055, .28, 1.10), er=(1, .5, -.6), el=(1, .5, -.6), nick=.48, beug=.05)


def handy(name="handy", glut=5.0):
    """Handy, Bildschirm nach -Y."""
    return vereine(name, [(kiste("k", .105, .014, .205, .014, 3), lage((0, 0, 0)), 0), (kiste("s", .094, .004, .190, .010, 2), lage((0, -.008, 0)), 1)],
                   [stoff("handyschwarz", "#0c0f16", .3, lack=.5), stoff("schirm", "#d6e8ff", .4, glut=glut, glutfarbe="#8ec4ff")])


# Handy in den Händen, Bildschirm zum Gesicht
IN_HAND = lage((0, -.345, 1.145), (R(-38), 0, math.pi))


def leute(anzahl, von=1.6, bis=44, frei=.62, samen=4, breite=3.2, oeffnung=.55):
    """Eine Menge mit Handys, alle schauen nach hinten (+Y). Gibt die Plätze zurück."""
    z = np.random.default_rng(samen)
    mats = [stoff("menge", DUNKEL, .6), stoff("handyschwarz", "#0c0f16", .3, lack=.5), stoff("schirm", "#d6e8ff", .4, glut=5, glutfarbe="#8ec4ff")]
    netze = []
    for i in range(6):
        f = Figur(f"vor{i}", None, None, 1, .62)
        p = {**TIPPEN, "nick": z.uniform(.30, .62), "beug": z.uniform(.0, .10), "kipp": z.uniform(-.05, .05), "kopf_dreh": z.uniform(-.15, .15), "fussl": (.10, z.uniform(-.06, .08), 0), "fussr": (.10, z.uniform(-.06, .08), 0)}
        if i % 3 == 2:
            p["hl"], p["el"] = (.21, .03, .84), (1, .4, 0)
        t = [(f.netze[k.rstrip("lr") if k not in ("hals",) and k not in f.netze else k], m, 0) for k, m in f.lagen(**p).items()]
        h = handy()
        netze.append(vereine(f"mensch{i}", t + [(kiste("k", .105, .014, .205, .014, 2), IN_HAND, 1), (kiste("s", .094, .004, .190, .008, 1), IN_HAND @ lage((0, -.008, 0)), 2)], mats))
        bpy.data.meshes.remove(h)
    wo = []
    for _ in range(anzahl):
        for _ in range(30):
            y = z.uniform(von, bis)
            x = z.uniform(-1, 1) * (breite + max(0, y) * oeffnung)
            if (abs(x) > frei or y > 5) and all((x - a) ** 2 + (y - b) ** 2 > .62 for a, b in wo):
                wo.append((x, y))
                break
    for i, (x, y) in enumerate(wo):
        g = z.uniform(.93, 1.07)
        o = objekt("person", netze[int(z.integers(6))], ort=(x, y, 0))
        o.rotation_quaternion = Matrix.Rotation(R(180 + z.uniform(-20, 20)), 3, "Z").to_quaternion()
        o.scale = (g, g, g)
    return wo


def umschlag(name="umschlag", glut=2.6, farbe_="#fff0cf"):
    """Brief als ein Netz: 34 x 22 cm, Vorderseite nach -Y. Stoffe: Papier, Falz, Siegel."""
    falz = netz("f", [(-.155, -.0135, .098), (.155, -.0135, .098), (0, -.0135, -.022)], [(0, 2, 1)])
    innen = netz("i", [(-.140, -.0150, .099), (.140, -.0150, .099), (0, -.0150, -.008)], [(0, 2, 1)])
    return vereine(name, [(kiste("p", .34, .022, .22, .010, 1), lage((0, 0, 0)), 0), (falz, lage((0, 0, 0)), 1), (innen, lage((0, 0, 0)), 0), (kugel("s", .024, .008, .024, 14, 6), lage((0, -.015, -.010)), 2)],
                   [stoff(name + "p", farbe_, .55, glut=glut, glutfarbe="#ffca70"), stoff(name + "f", "#b98438", .7, glut=glut * .12, glutfarbe="#ff9a22"), stoff("siegelrot", "#d3182b", .35, glut=.5, glutfarbe="#ff2a2a")])


def nacht(kraft=.30, boden="#0d1424", spiegel=.5):
    himmel("#16233f", "#04060d", kraft)
    objekt("boden", kiste("b", 500, 500, .1, 0), stoff("nachtboden", boden, .32, spiegel=spiegel), ort=(0, 0, -.05))


def du_label(eltern=None, ort=(0, 0, 2.06), gross=.26):
    return schrift("dutext", "DU", gross, stoff("dut", "#ffffff", .5, glut=2.4), ort, tief=.006, eltern=eltern)


def du_stoff():
    return stoff("du", "#f4f7ff", .45, glut=.10)


def mitgeh(b, B, handyobj, teile, W):
    B.setze(handyobj, b, W @ IN_HAND)


def bogen(a, c, e, q):
    return V(a) * (1 - q) ** 2 + V(c) * (2 * q * (1 - q)) + V(e) * q * q


# ---------- 1. Der Platz: alle Nachrichten fliegen in den Tresor ----------
def menge(c, B, K, nr):
    S = Szene(c, B, K)
    nacht()
    wo = leute(430)
    TOR = V((0, 62, 31))
    stahl, tief = stoff("tresorstahl", "#4b5a78", .28, metall=.9), stoff("tief", "#1a2236", .5, metall=.6)
    gold, heiss = stoff("glutgold", GOLD, .4, glut=2.2, glutfarbe="#ff8a12"), stoff("heiss", "#fff0c8", .4, glut=9, glutfarbe="#ffd890")
    tor = leer("tor", TOR)
    tor.rotation_quaternion = Matrix.Rotation(R(99), 3, "X").to_quaternion()
    tor.scale = (1.32,) * 3
    objekt("ring", reif("r", [(-10, 13.6), (-1.6, 14.0), (-1.2, 14.2), (.7, 14.2), (1.1, 13.9), (1.2, 13.4), (1.2, 10.7), (1.1, 10.4), (.7, 10.05), (.2, 10.0), (-10, 10.0)], 160), stahl, tor)
    for i, (r, t) in enumerate(((9.9, -1.6), (8.6, -3.0), (7.2, -4.6), (5.6, -6.4), (4.0, -8.4))):  # Tunnel in die Tiefe
        objekt("stufe", reif("s", [(t - .5, r), (t + .45, r), (t + .5, r - .06), (t + .5, r - .9), (t + .45, r - .96), (t - .5, r - .96)], 120), stahl if i % 2 else tief, tor)
        objekt("licht", reif("s", [(t + .49, r - .60), (t + .56, r - .62), (t + .56, r - .76), (t + .49, r - .78)], 120), gold, tor)
    objekt("mitte", kugel("m", 3.0, 3.0, .4, 48, 20), heiss, tor, (0, 0, -9.4))
    objekt("rueckwand", kugel("m", 9.9, 9.9, .2, 64, 12), tief, tor, (0, 0, -9.8))
    innen = punkt("innen", (0, 66, 31.6), 26000, "#ff9c36", 3, schatten=False)
    for i in range(24):
        a = i * math.pi / 12
        objekt("bolzen", loft("b", [(1.0, .46, .46), (1.75, .46, .46), (1.9, .32, .32), (1.92, .05, .05)], 28), stahl, tor, (12.2 * math.cos(a), 12.2 * math.sin(a), 0))
    fl = leer("fluegel", (18.4, 58, 32))
    fl.rotation_quaternion = (Matrix.Rotation(R(-50), 3, "Z") @ Matrix.Rotation(R(96), 3, "X")).to_quaternion()
    fl.scale = (1.2,) * 3
    objekt("tuer", loft("t", [(-1.4, 9.4, 9.4), (-1.0, 10.2, 10.2), (1.0, 10.2, 10.2), (1.4, 9.4, 9.4), (1.45, 7.2, 7.2), (1.0, 7.0, 7.0), (1.0, .5, .5)], 140), stahl, fl, (10.4, 0, 0))
    rohr("rad", [(10.4 + 4.2 * math.cos(a), 4.2 * math.sin(a), 2.9) for a in np.linspace(0, 2 * math.pi, 60)], .36, tief, fl)
    objekt("nabe", kugel("n", 1.1, 1.1, .7, 32, 16), stahl, fl, (10.4, 0, 2.6))
    for i in range(5):
        a = i * 2 * math.pi / 5
        rohr(f"speiche{i}", [(10.4, 0, 2.6), (10.4 + 4.2 * math.cos(a), 4.2 * math.sin(a), 2.9)], .27, tief, fl)
    netz_, z = umschlag(), np.random.default_rng(8)
    strom = []
    for k in range(760):
        x, y = wo[int(z.integers(len(wo)))]
        s, m = V((x, y + .4, 1.4)), V((x * .72 + z.uniform(-1.5, 1.5), y + (62 - y) * z.uniform(.22, .42), 5 + 10 * z.random()))
        a, r = z.uniform(0, 6.28), 8.0 * math.sqrt(z.random())
        ziel = TOR + V((r * math.cos(a), 3, r * math.sin(a)))
        strom.append((objekt("brief", netz_), s, m, ziel, z.random(), z.uniform(.13, .20), z.uniform(-1.6, 1.6, 3), z.uniform(.7, 1.1)))
    spot("tresorlicht", (0, 55, 31), (0, 6, 0), 180000, 74, "#ffae4a", .7, 3)
    spot("dulicht", (0, -1.4, 9), (0, .1, .8), 1500, 17, "#eaf2ff", .55, .15)
    flaeche("kante", (-6, 9, 7), (0, 0, 1), 500, 4, "#5f8dff"), flaeche("vorn", (3, -5, 4), (0, 2, 1), 90, 3, "#7fa4ff")
    flaeche("ringl", (-16, 40, 16), (0, 62, 31), 30000, 10, "#7fa8ff"), flaeche("ringr", (20, 38, 44), (8, 60, 31), 24000, 10, "#9db8ff"), flaeche("tuerl", (4, 40, 26), (20, 58, 31), 14000, 8, "#ffb866")
    strahl("kegel", (0, 60, 31), (0, 8, 0), 9, 13, "#ffb45a", .035)
    du, tel = Figur("DU", B, du_stoff()).baue(), objekt("dutel", handy("dutel", 7))
    label = du_label(gross=.40)
    mein = objekt("mein", umschlag("meinbrief", 3.4, "#ffffff"))
    los, ende = S.W("menge", "Nachrichten") - .25, S.T("menge") + S.L("menge")

    def stelle(b, t):
        x = t - S.T("menge")
        W = Matrix.Rotation(math.pi, 4, "Z")
        tipp = .012 * math.sin(t * 23) * (t < los)
        blick = sanft((t - los - .1) / .5)
        p = {**TIPPEN, "hr": (.055, .27, 1.13 + tipp), "hl": (.055, .28, 1.10 - tipp), "nick": mische(.48, -.30, blick), "huefte": (.012 * math.sin(t * 1.3), 0, 0)}
        du.stelle(b, W, **p)
        B.setze(tel, b, W @ IN_HAND)
        frei_ = sanft((t - los) / .5)
        for o, s, m, ziel, ph, v, d, g in strom:
            q = (x * v * 1.25 + ph) % 1
            qq = q ** 1.35
            gr = max(WEG, g * mische(.8, 2.0, qq) * min(1, max(0, q - .012) / .04) * (1 - stufe(q, .955, .045)))
            ort = bogen(s, m, ziel, qq)
            w = ort - V((0, -5.3, 1.22))  # rund um das DU bleibt der Himmel frei, solange die Kamera steht
            nah = max(abs(w.x / w.y) / .115, abs(w.z / w.y - .168) / .070)
            gr = max(WEG, gr * mische(stufe(nah, 1, .25), 1, frei_))
            B.setze(o, b, lage(ort, (d[0] * .5 + d[1] * x * .8, d[2] * .5 + d[0] * x * .6, d[1] * .5 + math.sin(x + ph * 9) * .5), gr))
        # Die eigene Nachricht: die Kamera fliegt ihr nach
        f = klemme((t - los) / (ende - los))
        ff = f * f * (1.9 - .9 * f)
        start, knick, ziel = V((0, .42, 1.25)), V((0, 14, 16.0)), TOR + V((0, 7, -.4))
        s = t - los
        B.setze(mein, b, lage(bogen(start, knick, ziel, klemme(ff * 1.0 + .075 * min(1, max(0, s) / .5))), (.12 * math.sin(t * 5), .22 * math.sin(t * 3.1), .3 * math.sin(t * 2.3)), max(WEG, mische(.8, 3.4, ff) * feder(klemme(s / .30)) if s > 0 else 0)))
        B.setze(label, b, lage((0, 0, 2.03 + .01 * math.sin(t * 2.5)), (R(90), 0, 0)))
        kw = V((0, -5.3 + .12 * x, 1.22))
        fk = klemme((ff - .02) / .98)
        von = bogen(kw, (0, 7, 15.0), TOR + V((0, 1.0, -.3)), fk)
        nach = V((0, 12, 6.0)).lerp(TOR + V((0, 14, .6)), sanft(fk * 1.7))
        K.stelle(b, t, von, nach, mische(24, 28, fk), 7.0, (0, 0, 1.3) if fk < .02 else von + (nach - von).normalized() * mische(5.5, 14, fk), rolle=.10 * math.sin(fk * math.pi), hand=.6)
    return stelle


# ---------- 2. Im Tresor: Schloss zu, Licht aus, warten auf die Maschine ----------
def tresor(c, B, K, nr, plan=None):
    """plan(S) liefert für andere Filme eigene Zeiten und Kamera, siehe szenen_schloss.py."""
    S = Szene(c, B, K)
    P = plan(S) if plan else {}
    nacht(.16, "#0b101c", .6)
    z = np.random.default_rng(3)
    # Wand aus Schliessfächern
    fach = []
    for i in range(44):
        a = R(-100 + i * 200 / 43)
        for h in range(11):
            m = Matrix.Translation((17 * math.sin(a), 2 + 17 * math.cos(a), .75 + h * 1.35)) @ Matrix.Rotation(-a, 4, "Z")
            fach.append((kiste("f", 1.22, .35, 1.24, .05, 1), m, 0))
            fach.append((kugel("g", .075, .06, .075, 10, 6), m @ lage((.38, -.20, 0)), 1))
            fach.append((kiste("n", .34, .02, .12, .01, 1), m @ lage((-.25, -.185, .32)), 1))
    objekt("faecher", vereine("faecher", fach, [stoff("fach", "#33415f", .34, metall=.75), stoff("fachgriff", "#c98f35", .3, metall=.9)]), glatt=False)
    # Berg aus Briefen, viele mit Schloss
    pm, schl = umschlag("berg", 1.0), []
    gold, teile = [stoff("bergschloss", "#d99a22", .3, metall=.8)], []
    for i in range(1500):
        r, a = 4.3 * math.sqrt(z.random()), z.uniform(0, 6.28)
        h = 1.75 * max(0, 1 - r / 4.3) ** 1.15
        mx = lage((r * math.cos(a), r * math.sin(a), h + z.uniform(.0, .10)), (R(-72) + z.uniform(-.45, .45), z.uniform(-.35, .35), a + math.pi / 2 + z.uniform(-.9, .9)), z.uniform(.95, 1.35))
        teile.append((pm, mx))
        if i % 4 == 0 and r > .5:
            schl += [(kiste("s", .10, .045, .082, .012, 1), mx @ lage((0, -.035, -.015)), 0), (reif("b", [(-.007, .036), (-.007, .023), (.007, .023), (.007, .036)], 12), mx @ lage((0, -.035, .035), (R(90), 0, 0)), 0)]
    berg = bpy.data.objects.new("berg", vereine_gleich("bergnetz", teile))
    bpy.context.scene.collection.objects.link(berg)
    objekt("bergschloesser", vereine("bs", schl, gold), glatt=False)
    objekt("kern", loft("k", [(0, 4.1, 4.1), (.35, 3.2, 3.2), (.8, 2.1, 2.1), (1.3, 1.0, 1.0), (1.62, .3, .3), (1.65, .02, .02)], 48), stoff("bergkern", "#2a2013", .9))
    mein = objekt("mein", umschlag("meinbrief", 1.6, "#ffffff"))
    sch = schloss("meins")
    buegel = bpy.data.objects["meinsb"]
    ruhe = Matrix.Translation((0, -.42, 2.06)) @ lage((0, 0, 0), (R(-20), R(-4), 0), 2.5)
    # Diebe mit Hut, Rücken zur Kamera
    schwarz, hut = stoff("dieb", "#33405f", .55), stoff("hut", "#1c2436", .6)
    diebe = []
    for i, x in enumerate((-2.22, -1.48, -.74, .74, 1.48, 2.22)):
        d = Figur(f"dieb{i}", B, schwarz).baue()
        for n, r in (("krempe", [(.075, .15, .15), (.076, .25, .26), (.084, .255, .265), (.092, .15, .15)]), ("krone", [(.08, .158, .158), (.20, .146, .150), (.245, .12, .13), (.25, .02, .02)])):
            objekt(d.name + n, loft(n, r, 40), hut, d.teile["kopf"])
        y = -5.0 - .45 * abs(x) * .3
        objekt("hocker", loft("h", [(0, .24, .24), (.02, .25, .25), (.05, .10, .10), (.40, .08, .08), (.42, .21, .21), (.47, .21, .21), (.48, .18, .18)], 32), stoff("hocker", "#232c42", .4, metall=.6), ort=(x, y, 0))
        diebe.append((d, x, y, z.random() * 6))
    # Die Maschine hängt im Dunkeln über dem Berg
    q, lampe = maschine((0, 7.5, .9), B)
    q.scale = (2.7,) * 3
    for o in list(bpy.data.objects):
        if o.name.startswith("qhalm"):
            bpy.data.objects.remove(o)
    ml = [flaeche("ma", (-6, 0, 3), (0, 7.5, 7), 1, 5, "#ffd9a0"), spot("mb", (5, -1, 13), (0, 7.5, 6), 1, 60, "#ffcf8a", .6, 1), flaeche("mc", (0, 13, 9), (0, 7.5, 7), 1, 5, "#7f9dff")]
    mk = (620, 6200, 900)
    gm = bpy.data.materials["qgold"].node_tree
    warm = [punkt("w1", (0, -1.2, 3.1), 1, "#ffb45a", .5, schatten=False), punkt("w2", (0, 0, 4.4), 1, "#ffa640", .8)]
    flaeche("kalt", (-7, -3, 7), (0, 0, 1), 420, 4, "#6f95ff"), flaeche("kalt2", (7, 3, 8), (0, 0, 1), 420, 4, "#86a5ff")
    for v in (-1, 1):
        flaeche("rueck", (v * 5.5, -2.2, 4.6), (v * 1.4, -5.2, 1), 330, 2.2, "#8fb0ff").data.specular_factor = .15
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith(("kalt", "rueck")):
            o.data.energy *= P.get("hell", 1)
    frei = [(objekt("frei", umschlag("freibrief", 2.2)), z.uniform(0, 6.28), .3 + 2.8 * math.sqrt(z.random()), z.uniform(0, .9), z.uniform(.7, 1.3), z.uniform(-1, 1, 3)) for _ in range(90)]
    if P:
        aus, masch, auf, zu, t0, t_uhr = (P[k] for k in ("aus", "masch", "auf", "zu", "t0", "uhr"))
    else:
        aus, masch, auf = S.W("wertlos", "wertlos"), S.W("warten", "Maschine"), S.W("warten", "öffnet") + .12
        zu, t0, t_uhr = S.T("wertlos") + .42, S.T("wertlos"), S.W("warten", "warten") - .25
    pb = pm.materials[0].node_tree
    mb = bpy.data.materials["meinbriefp"].node_tree

    def stelle(b, t):
        x = t - t0
        an = stufe(t, masch - .05, .22)
        offen = stufe(t, auf, .18, raus)
        licht = 1 - .97 * stufe(t, aus - .05, .55)
        B.wert(pb, 'nodes["Principled BSDF"].inputs[28].default_value', b, .62 * licht + .60 * offen)
        B.wert(mb, 'nodes["Principled BSDF"].inputs[28].default_value', b, 1.0 * licht + .05 + 2.2 * offen)
        flack = 1 if t < aus or licht < .05 else (.45 if int(t * 21) % 3 == 0 else 1)
        for o, k in zip(warm, (120, 420)):
            B.wert(o.data, "energy", b, k * (licht * flack + 1.1 * offen) + .01)
        zuck = an * (1 if t > masch + .30 or int(t * 24) % 3 else .25)
        for o, k in zip(ml, mk):
            B.wert(o.data, "energy", b, .01 + k * max(zuck, P.get("rest", 0)))
        B.wert(gm, 'nodes["Principled BSDF"].inputs[28].default_value', b, .10 * zuck)
        lampen(B, lampe, b, .02 + zuck * (4.2 + 1.2 * math.sin(t * 16)))
        # Brief fällt auf den Berg, das Schloss schnappt zu
        s = klemme((x + .12) / .34)
        hoch = 3.4 * (1 - s) ** 1.6 + .10 * math.exp(-max(0, x - .22) * 9) * abs(math.sin((x - .22) * 16)) * (x > .22)
        steig = 0
        B.setze(mein, b, Matrix.Translation((0, 0, hoch + steig)) @ ruhe @ lage((0, 0, 0), ((1 - s) * 2.2, (1 - s) * .8, 0), 1 if x > -.12 else WEG))
        k = klemme((t - zu + .30) / .22)
        hub = .058 * (1 - stufe(t, zu - .04, .07)) + .062 * offen
        B.setze(sch, b, Matrix.Translation((0, -(1 - k) * 1.1, hoch * (k < .01))) @ ruhe @ lage((0, -.05, -.012), (0, R(16) * offen * math.sin(min(1, (t - auf) * 3) * math.pi) if t > auf else 0, 0), max(WEG, 1.18 * feder(k))))
        B.setze(buegel, b, lage((-.0 + .034 * 0, 0, hub), (0, 0, 0)) @ Matrix.Translation((-.034, 0, 0)) @ Matrix.Rotation(R(62) * offen, 4, "Z") @ Matrix.Translation((.034, 0, 0)))
        for o, a, r, ph, v, d in frei:
            s = t - auf - .05 - ph * .5
            if s <= 0:
                B.setze(o, b, lage((0, 0, -9), gross=WEG))
            else:
                h = 1.75 * max(0, 1 - r / 4.3) + .15 + v * (2.0 * s + 1.4 * s * s)
                B.setze(o, b, lage((r * math.cos(a + .5 * s) * (1 - .12 * s), r * math.sin(a + .5 * s) * (1 - .12 * s), h), (d[0] + s * 1.5, d[1] + s, d[2] + s * 2), feder(klemme(s / .25)) * 1.25))
        for i, (d, dx, y, ph) in enumerate(diebe):
            wach = stufe(t, masch + .12 + .05 * abs(i - 2.5), .30)  # alle Köpfe gehen hoch
            nb = .30 * math.sin(t * .9 + ph) * (1 - wach)
            wipp = max(0, math.sin(t * 7 + ph)) * .05 * (i in (1, 4)) * (1 - wach)
            uhr = (i == 3) * stufe(t, t_uhr, .3) * (1 - stufe(t, masch, .2))  # einer schaut auf die Uhr
            d.stelle(b, (dx, y, 0, 180 - dx * 4), huefte=(0, 0, -.33), beug=mische(.26, .05, wach), nick=mische(.30, -.42, wach) + .25 * uhr, kopf_dreh=nb - .5 * uhr, fussl=(.15, .36, wipp), fussr=(.15, .34, 0), knie=.25,
                     hl=(.15, .30, mische(.62, .95, uhr)), hr=(.15, .30, .62), el=(1, .3, -.2), er=(1, .3, -.2))
        if P:
            return P["kamera"](b, t, K)
        # Kamera: nah am Brief, dann rückwärts zwischen den Dieben hindurch
        f = sanft((t - S.T("warten") + .20) / 2.3)
        v0 = mische(V((.55, -3.6, 3.0)), V((.12, -2.75, 2.42)), sanft(x / 1.9))
        von = bogen(v0, (0, -8.0, 1.7), (0, -11.9, 1.95), f)
        nach = V((0, -.35, 2.05)).lerp(V((0, 3, 3.3)), f).lerp(V((0, 4.5, 4.9)), sanft((t - masch + .25) / 1.0))
        stoss = .05 * math.exp(-max(0, t - zu) * 9) * (t > zu) + .05 * math.exp(-max(0, t - masch) * 4) * (t > masch)
        K.stelle(b, t, von, nach, mische(38, 25, f), mische(3.2, 9, f), V((0, -.45, 2.05)).lerp(V((0, 0, 2)), f), beben=stoss, hand=.6)
    return stelle


def vereine_gleich(name, teile):
    """Viele Kopien desselben Netzes, direkt über Zahlenfelder (schnell)."""
    m0 = teile[0][0]
    n = len(m0.vertices)
    p = np.empty(n * 3, np.float32)
    m0.vertices.foreach_get("co", p)
    p = np.c_[p.reshape(-1, 3), np.ones(n)]
    fl, idx = [tuple(f.vertices) for f in m0.polygons], [f.material_index for f in m0.polygons]
    pkt, f2 = [], []
    for i, (_, mx) in enumerate(teile):
        pkt.append((p @ np.array(mx).T)[:, :3])
        f2 += [tuple(v + i * n for v in f) for f in fl]
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.concatenate(pkt).tolist(), [], f2)
    m.polygons.foreach_set("material_index", idx * len(teile))
    for s in m0.materials:
        m.materials.append(s)
    m.update()
    return m


# ---------- 3. Die Warnung: Sirene über der Stadt, alle schauen aufs Handy ----------
def nsa(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.26)
    leute(360, von=.9, bis=34, frei=.75, samen=11, breite=2.4)
    TU = V((0, 27, 0))
    stahl, rot = stoff("turm", "#47557a", .32, metall=.8), stoff("alarm", "#ff2a1f", .4, glut=16, glutfarbe="#ff1a10")
    for v in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        rohr("bein", [(v[0] * 3.0, 27 + v[1] * 3.0, 0), (v[0] * .8, 27 + v[1] * .8, 13.6)], .22, stahl)
    for i in range(7):
        h, r0, r1 = i * 1.95, mische(3.0, .8, i * 1.95 / 13.6), mische(3.0, .8, min(1, (i + 1) * 1.95 / 13.6))
        for v in (1, -1):
            rohr("strebe", [(-v * r0, 27 - r0, h), (v * r1, 27 - r1, h + 1.95)], .10, stahl)
        rohr("quer", [(-r0, 27 - r0, h), (r0, 27 - r0, h)], .10, stahl)
    trichter = [(0, .35), (.3, .50), (1.4, .95), (2.6, 1.9), (3.1, 2.7), (3.2, 2.75), (3.2, 2.62), (3.1, 2.52), (2.5, 1.7), (1.4, .8), (.6, .4), (0, .2)]
    for i, (dreh, kipp) in enumerate(((0, 100), (82, 92), (-82, 92))):
        w = leer(f"horn{i}", (TU.x, TU.y, 15.2))
        w.rotation_quaternion = (Matrix.Rotation(R(dreh), 3, "Z") @ Matrix.Rotation(R(kipp), 3, "X")).to_quaternion()
        objekt("trichter", reif("t", trichter, 72), stahl, w, (0, 0, .5))
        objekt("innen", loft("t", [(.9, .02, .02), (.92, .5, .5), (1.4, .78, .78)], 48), rot, w, (0, 0, .5))
    objekt("kuppel", loft("k", [(0, .8, .8), (.9, .75, .75), (1.4, .5, .5), (1.6, .05, .05)], 40), rot, ort=(0, 27, 17.4))
    kegel = leer("kegel", (0, 27, 18.1))
    for v in (1, -1):
        o = strahl("lk", (0, 0, 0), (v * 46, 0, -4), .4, 6.5, "#ff3a2a", .16)
        o.parent = kegel
    lichter = [spot("rl", (0, 25.5, 17.5), (0, 0, 0), 1, 95, "#ff3020", .8, 1.2), flaeche("rv", (5, 12, 9), (0, 27, 13), 1, 5, "#ff5a40")]
    wellen = [objekt(f"welle{i}", reif("w", [(-.02, 1), (0, 1.022), (.02, 1), (0, .985)], 120), stoff("welle", "#ff6a55", .5, glut=2.4, glutfarbe="#ff4030")) for i in range(5)]
    flaeche("tk", (-13, 14, 12), (0, 27, 12), 5200, 7, "#7fa8ff"), flaeche("kante", (-6, 9, 7), (0, 0, 1), 500, 4, "#5f8dff"), flaeche("vorn", (3, -5, 4), (0, 2, 1), 110, 3, "#7fa4ff")
    spot("dulicht", (0, -1.4, 9), (0, .1, .8), 1500, 17, "#eaf2ff", .55, .15)
    du, tel, label = Figur("DU", B, du_stoff()).baue(), objekt("dutel", handy("dutel", 7)), du_label()
    warnt = S.W("nsa", "warnt")

    def stelle(b, t):
        x, u = t - S.T("nsa"), (t - S.T("nsa")) / S.L("nsa")
        W = Matrix.Rotation(math.pi, 4, "Z")
        hoch = stufe(t, S.T("nsa") + .30, .25) * (1 - stufe(t, warnt + .30, .30))  # kurz hochschauen, dann weitertippen
        du.stelle(b, W, **{**TIPPEN, "nick": mische(.48, -.34, hoch), "hr": (.055, .27, 1.13 + .012 * math.sin(t * 23) * (1 - hoch)), "hl": (.055, .28, 1.10 - .012 * math.sin(t * 23) * (1 - hoch))})
        B.setze(tel, b, W @ IN_HAND)
        B.setze(label, b, lage((0, 0, 2.06), (R(90), 0, 0)))
        puls = .5 + .5 * math.sin(x * 2 * math.pi * 1.6 - 1.2)
        B.wert(rot.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, 5 + 15 * puls)
        B.wert(lichter[0].data, "energy", b, 9000 + 52000 * puls), B.wert(lichter[1].data, "energy", b, 500 + 3000 * puls)
        B.setze(kegel, b, Matrix.Translation((0, 27, 18.1)) @ Matrix.Rotation(x * 3.4 + .5, 4, "Z"))
        for i, o in enumerate(wellen):
            q = (x * .95 + i / 5) % 1
            B.setze(o, b, Matrix.Translation(V((0, 23.3, 14.6)) + V((0, -17 * q, -2.6 * q))) @ Matrix.Rotation(R(100), 4, "X") @ Matrix.Scale(max(WEG, (2.4 + 5.6 * q) * (1 if q < .93 else max(0, (1 - q) / .07))), 4))
        K.stelle(b, t, mische(V((.0, -5.6, 1.05)), V((.0, -4.5, 1.30)), sanft(u)), (0, 14, mische(7.0, 6.6, u)), mische(24, 26, u), 8, (0, 0, 1.4), rolle=.02 * math.sin(x * 3), beben=.006)
    return stelle


# ---------- 4. Zehn Jahre später liest ein Fremder ----------
def riese(c, B, K, nr, wort=("liest", "Fremder")):
    S = Szene(c, B, K)
    nacht(.22, "#0d1424", .15)
    G = 9.0
    dunkel = stoff("riese", "#3a4763", .62)
    ri = Figur("riese", B, dunkel, G, 1.6).baue()
    du, tel = Figur("DU", B, du_stoff()).baue(), objekt("dutel", handy("dutel", 7))
    label = du_label(ort=(0, 0, 2.06))
    # Der Zettel: untere Hälfte fest, obere klappt auf
    pap, tinte = stoff("zettel", "#fff1d2", .7, glut=.34, glutfarbe="#ffcf86"), stoff("tinte", "#101a33", .8)
    zet, deck = leer("zet"), leer("deck")
    deck.parent = zet
    BR, HO = 2.7, 1.45
    objekt("unten", kiste("u", BR, .05, HO, .05, 3), pap, zet, (0, 0, -HO / 2))
    objekt("oben", kiste("u", BR, .05, HO, .05, 3), pap, deck, (0, 0, HO / 2))
    schrift("ok", "ok", 1.12, tinte, (0, -.032, -HO / 2 + .06), eltern=zet, tief=.008)
    schrift("kopfz", "DEINE NACHRICHT", .20, stoff("tinte2", "#8a6a3c", .8), (0, -.032, HO / 2 + .28), eltern=deck, tief=.004)
    rohr("strich", [(-.95, -.034, HO / 2 - .02), (.95, -.034, HO / 2 - .02)], .014, stoff("tinte2", "#8a6a3c", .8), deck)
    brief_ = punkt("briefl", (0, 0, 0), 1, "#ffc47a", .8)
    rand = [flaeche("ra", (-15, 16, 17), (0, 5, 8), 1, 9, "#6f9bff"), flaeche("rb", (15, 15, 15), (0, 5, 8), 1, 9, "#7f8dff"), flaeche("rc", (6, -14, 5), (0, 5, 8), 1, 8, "#4f6fd0")]
    rk = (27000, 23000, 2600)
    dl = [spot("dulicht", (-.6, -2.6, 9), (0, 0, .8), 1500, 18, "#eaf2ff", .6, .15), spot("dulicht2", (.8, -4.4, 9), (0, -6.4, .8), 1, 17, "#eaf2ff", .6, .15)]
    for o in (flaeche("kante", (-3, 3, 3.4), (0, 0, 1.2), 150, 2, "#5f8dff"), flaeche("kante2", (3, 2.4, 3.0), (0, 0, 1.2), 90, 2, "#ff9a50"), *rand):
        o.data.specular_factor = 0  # sonst spiegeln sich die Lampen als Flecken im Boden
    schein = punkt("schein", (0, -.42, 1.28), 5, "#8ec4ff", .08, schatten=False)
    liest, fremd = S.W("fremder", wort[0]), S.W("fremder", wort[1])
    auf = c.e[c.nummer("ok")]["worte"][-1]["ende"] + .45
    RI = (0, 6.2, 0, 0)

    def stelle(b, t):
        e = S.bild(t)
        x, u = t - S.T(e), (t - S.T(e)) / S.L(e)
        da = stufe(t, liest - .15, .9)
        for o, k in zip(rand, rk):
            B.wert(o.data, "energy", b, .01 + k * da * (1 if e == "fremder" else .22))
        # Riese: hockt über DU, hält den Zettel, beugt sich vor
        vor = stufe(t, fremd - .5, 1.0)
        merk = stufe(t, auf + .45, .35)
        atem = .010 * math.sin(t * 1.5)
        rp = dict(huefte=(0, -.12, -.40 + atem), beug=mische(.42, .56, vor), nick=mische(.42, .62, vor) - .10 * merk, kopf_kipp=.26 * merk, kopf_dreh=.02, fussl=(.22, .16, 0), fussr=(.22, .16, 0), knie=.75,
                  hl=(.175, .50, mische(.86, .70, e == "ok") + atem), hr=(.175, .50, mische(.86, .70, e == "ok") + atem), el=(1, -.1, -.5), er=(1, -.1, -.5))
        te = ri.stelle(b, RI, **rp)
        m = (te["handl"].to_translation() + te["handr"].to_translation()) / 2
        kl = stufe(t, auf - .10, .32, raus)
        Z = Matrix.Translation(m + (V((0, .15, .62)) if e == "fremder" else V((0, -.05, .25)))) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(R(-38 if e == "fremder" else -66), 4, "X")
        B.setze(zet, b, Z)
        B.setze(deck, b, lage((0, -.055 * (1 - kl), 0), (R(180) * (1 - kl), 0, 0)))
        B.setze(brief_, b, Matrix.Translation(Z @ V((0, -2.3, .4) if e == "ok" else (0, -1.0, -.5))))  # nah am Blatt, sonst steckt die Lampe im Kopf
        B.wert(brief_.data, "energy", b, .01 + da * mische(420 if e == "ok" else 130, 640, kl))
        # DU tippt, merkt am Schluss etwas und zuckt mit den Schultern
        hoch = stufe(t, auf + .30, .30) if e == "ok" else 0
        W = Matrix.Identity(4) if e == "fremder" else Matrix.Translation((0, -6.4, 0)) @ Matrix.Rotation(math.pi, 4, "Z")  # am Schluss schaut er zum Riesen hoch
        B.wert(dl[0].data, "energy", b, 1500 if e == "fremder" else .01), B.wert(dl[1].data, "energy", b, .01 if e == "fremder" else 2600)
        tp = .012 * math.sin(t * 23) * (1 - hoch)
        p = {**TIPPEN, "hr": (.055, .27, 1.13 + tp), "hl": (.055, .28, 1.10 - tp), "nick": mische(.48, -.75, hoch)}
        du.stelle(b, W, **p)
        B.setze(tel, b, W @ IN_HAND)
        B.setze(label, b, lage((0, 0, 2.06), (R(90), 0, 0)) if e == "fremder" else lage((0, 0, -5), gross=WEG))
        if e == "fremder":
            f = sanft((t - liest + .30) / (S.T(e) + S.L(e) - liest - .1))
            von = bogen(V((.42, -2.35, 1.42)) + V((-.06, .10, 0)) * x, (0, -5.5, 1.0), (0, -8.7, 1.5), f)
            K.stelle(b, t, von, V((.02, 0, 1.36)).lerp(V((0, 3.5, 5.75)), f), mische(40, 22, f), mische(2.6, 9, f), V((0, -.1, 1.45)).lerp(V((0, 1, 6)), f), hand=.7)
        else:
            ko, zm = te["kopf"].to_translation(), Z.to_translation()
            f = sanft((t - S.T(e)) / (auf - S.T(e) + .5))
            von = ko + mische(V((.60, -1.45, 3.4)), V((.25, -1.85, 2.75)), f)
            K.stelle(b, t, von, zm + mische(V((0, -1.5, 0)), V((0, -.62, .1)), f), mische(23, 26, f), 11, zm, hand=.7)
    return stelle


BLOECKE = [("platz", menge, ["menge"]), ("tresor", tresor, ["wertlos", "warten"]), ("sirene", nsa, ["nsa"]), ("riese", riese, ["fremder", "ok"])]
