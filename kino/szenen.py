"""Die Bilder des Films "Wer gewinnt den KI-Kampf?".

Jede Funktion baut eine Kulisse und gibt eine Funktion zurück, die für jedes Bild alles stellt.
Das orange Kabel liegt in jeder Szene: Es führt am Schluss zu Viktors Kraftwerk.
c = Ablauf: c.t(nr) Beginn, c.wort(nr, "Wort") Zeitpunkt eines Wortes, c.mund(wer, t) Lippen. t zählt ab Beginn des Films.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from figuren import HAENDE as H, MIENE as M, SITZT, Mensch, Roboter, blende, pose, posenspur
from welt import *

R = math.radians
ORANGE = "#ff6a00"


# ---------- Requisiten ----------
def kabel(punkte, radius=.05, glut=1.15, name="kabel"):
    """Das leuchtende Stromkabel mit dunklem Mantel und glühendem Kern-Streifen."""
    o = rohr(name, punkte, radius, stoff("kabelglut", ORANGE, .4, glut=glut))
    return o


def tasse(name="Tasse"):
    weiss = stoff("porzellan", "#f4f1ea", .18, lack=.8)
    o = objekt(name, loft("tasse", [(0, .024, .024), (.003, .030, .030), (.012, .033, .033), (.05, .040, .040), (.085, .043, .043), (.088, .042, .042), (.086, .038, .038), (.05, .035, .035), (.018, .028, .028), (.016, .002, .002)], 40), weiss)
    g = rohr(name + "g", [(.036, 0, .068), (.066, 0, .070), (.072, 0, .042), (.056, 0, .020), (.034, 0, .022)], .0062, weiss, o)
    objekt(name + "k", kugel("k", .036, .036, .002, 24, 6), stoff("kaffee", "#1d0d05", .1), o, (0, 0, .072))
    return o


def sessel(name, ort, dreh, hexwert="#5b1015"):
    """Viktors Ohrensessel. Sitzhöhe .40"""
    leder, holz, gold = stoff("leder" + hexwert, hexwert, .34, lack=.35, korn=.12, korngroesse=45), stoff("sesselholz", "#2a1509", .35, lack=.4), stoff("messing", "#c98f35", .28, metall=1)
    w = leer(name, ort)
    w.rotation_quaternion = Matrix.Rotation(R(dreh), 3, "Z").to_quaternion()
    t = lambda n, m, mat, mx: setattr(objekt(name + n, m, mat, w), "matrix_local", mx)
    t("sitz", kiste("s", .60, .58, .18, .06, 5), leder, lage((0, .0, .31)))
    t("polster", kiste("s", .50, .54, .12, .05, 5), leder, lage((0, -.02, .40)))
    t("lehne", kiste("s", .62, .17, .92, .08, 6), leder, lage((0, .30, .80), (R(-9), 0, 0)))
    for v in (1, -1):
        t(f"arm{v}", kiste("s", .13, .60, .30, .055, 5), leder, lage((v * .335, 0, .46)))
        t(f"rolle{v}", kapsel("r", .56, .075, .075), leder, lage((v * .335, .28, .61), (R(-90), 0, 0)))
        t(f"ohr{v}", kiste("s", .09, .22, .44, .04, 5), leder, lage((v * .315, .22, 1.02), (R(-9), 0, R(v * 8))))
        for y in (-.24, .26):
            t(f"bein{v}{y}", kapsel("b", .17, .032, .018), holz, lage((v * .25, y, .19)))
        for i in range(5):
            t(f"niete{v}{i}", kugel("n", .011, .006, .011, 10, 6), gold, lage((v * .335 + (i - 2) * .021, -.302, .585 - abs(i - 2) ** 2 * .008)))
    for x in (-.15, 0, .15):
        for z in (.72, .92, 1.10):
            t(f"knopf{x}{z}", kugel("n", .015, .008, .015, 12, 6), gold, lage((x, .205 + (z - .8) * .155, z)))
    return w


def spreche(c, wer, t, p):
    """Legt die Lippenbewegung über eine Pose."""
    o, b = c.mund(wer, t)
    p = dict(p)
    p["mund"] = max(p["mund"] * (.4 if o > .02 else 1), o)
    p["breit"] = p["breit"] * .5 + b * .8
    if o > .02:
        p["nick"] += o * .05
        p["braue_l"] += o * .12
        p["braue_r"] += o * .12
    return p


HALTEN = Matrix.Translation((-.0, -.052, -.066))


def tasse_an_hand(B, b, tas, teile, kipp=0.0, seite="r"):
    """Hält die Tasse in der Hand: folgt der Hand, bleibt aber aufrecht und kippt nur beim Trinken."""
    p = teile["hand_" + seite] @ HALTEN.to_translation()
    vorn = (teile["rumpf"].to_3x3() @ V((0, -1, 0)))
    w = math.atan2(vorn.x, -vorn.y)
    B.setze(tas, b, Matrix.Translation(p) @ Matrix.Rotation(w, 4, "Z") @ Matrix.Rotation(-kipp, 4, "X") @ Matrix.Translation((0, 0, -.045)) @ Matrix.Rotation(R(200), 4, "Z"))


class Menge:
    """Viele kleine Zuschauer aus wenigen Netzen: jeder hüpft anders."""

    FARBEN = [("#7d2a33", "#e0a889"), ("#2e4d7a", "#8a5a3c"), ("#5a5f78", "#f0c4a4"), ("#a86a28", "#c48a66"), ("#3f6b57", "#e8b08e"), ("#6a4a86", "#5e3b28")]

    def __init__(self, orte, bahn, samen=1, gross=1.0):
        self.bahn, z = bahn, np.random.default_rng(samen)
        self.netze = []
        for i, (ober, haut) in enumerate(self.FARBEN):
            ms, mh, mk = stoff("mo" + ober, ober, .8), stoff("mh" + haut, haut, .6), stoff(f"mk{i % 3}", ("#1c130d", "#5a3214", "#c9a15a")[i % 3], .8)
            for arme in (0, 1):
                bm = bmesh.new()
                def dazu(m, mx, idx):
                    n = len(bm.faces)
                    m.transform(mx)
                    bm.from_mesh(m)
                    bm.faces.ensure_lookup_table()
                    for f in bm.faces[n:]:
                        f.material_index, f.smooth = idx, True
                    bpy.data.meshes.remove(m)
                dazu(loft("r", [(0, .10, .08), (.02, .15, .11), (.4, .17, .12), (.62, .19, .12), (.70, .10, .08), (.73, .02, .02)], 14), lage((0, 0, .45)), 0)
                dazu(loft("b", [(0, .12, .09), (.5, .14, .1)], 12), lage(), 2)
                dazu(kugel("k", .145, .145, .17, 16, 10), lage((0, 0, 1.38)), 1)
                dazu(kugel("h", .152, .150, .13, 14, 8), lage((0, .03, 1.45)), 2)
                for v in (1, -1):
                    if arme:
                        dazu(kapsel("a", .5, .05, .045, 8, 3), lage((v * .19, 0, 1.08), (R(180), R(v * 16), 0)), 0)
                        dazu(kugel("f", .06, n=8, k=6), lage((v * .345, 0, 1.62)), 1)
                    else:
                        dazu(kapsel("a", .45, .05, .045, 8, 3), lage((v * .2, 0, 1.08), (0, R(v * -9), 0)), 0)
                m = bpy.data.meshes.new("zuschauer")
                bm.to_mesh(m)
                bm.free()
                for x in (ms, mh, mk):
                    m.materials.append(x)
                self.netze.append(m)
        self.leute = []
        for k, (x, y, h, w) in enumerate(orte):
            o = objekt(f"z{samen}_{k}", self.netze[int(z.integers(len(self.netze)))])
            self.leute.append((o, V((x, y, h)), w, z.random() * 9, gross * (.92 + .16 * z.random()), .6 + .8 * z.random()))

    def stelle(self, b, t, jubel=1.0):
        for o, p, w, ph, g, mut in self.leute:
            h = abs(math.sin(t * 5.2 * (.85 + .1 * mut) + ph)) ** 1.5 * .22 * jubel * mut
            self.bahn.setze(o, b, Matrix.Translation(p + V((0, 0, h))) @ Matrix.Rotation(w + math.sin(t * 2 + ph) * .15, 4, "Z") @ Matrix.Rotation(math.sin(t * 4 + ph) * .05 * jubel, 4, "Y") @ Matrix.Scale(g, 4))


# ---------- 1. Arena ----------
def arena_kulisse(B, menge=True, tafel=True):
    himmel("#0c1a22", "#020306", .35)
    boden, matte, seil = stoff("aboden", "#0c1519", .6, spiegel=.25), stoff("matte", "#c9bfa6", .75, korn=.08, korngroesse=12), {}
    objekt("boden", kiste("b", 120, 120, .1, 0), boden, ort=(0, 0, -.05))
    objekt("podest", kiste("b", 17, 15, 1.7, .08, 3, True), stoff("podest", "#16242b", .5, metall=.3), ort=(0, 0, 0))
    objekt("matte", kiste("b", 16.4, 14.4, .16, .06, 3, True), matte, ort=(0, 0, 1.66))
    for i, c in enumerate(("#c8201c", "#efe9da", "#1d55c9")):
        z = 3.0 + i * 1.05
        ecke = [(-7.7, -6.7, z), (7.7, -6.7, z), (7.7, 6.7, z), (-7.7, 6.7, z), (-7.7, -6.7, z)]
        for a, e in zip(ecke, ecke[1:]):
            rohr("seil", [a, tuple((V(a) + V(e)) / 2 + V((0, 0, -.12))), e], .075, stoff("seil" + c, c, .45, glut=.25))
    for x in (-7.7, 7.7):
        for y in (-6.7, 6.7):
            objekt("pfosten", kapsel("p", 4.2, .24, .24), stoff("pfosten", "#30363f", .3, metall=.9), ort=(x, y, 5.9))
            objekt("polster", kiste("p", .75, .75, 2.7, .2, 4), stoff("ecke" + str(x > 0), "#1d55c9" if x > 0 else "#c8201c", .5), ort=(x * .97, y * .97, 4.05))
    # Leinwand hinten
    objekt("tafel", kiste("t", 15, .6, 5.4, .15), stoff("tafelr", "#11161c", .4, metall=.6), ort=(0, 17, 15.5))
    objekt("tafels", kiste("t", 14.2, .1, 4.7, .05), stoff("tafels", "#0a1512", .3, glut=.4, glutfarbe="#0f2c26"), ort=(0, 16.68, 15.5))
    if tafel:
        schrift("t1", "KI-KAMPF", 2.5, stoff("tafelgelb", "#ffc534", .5, glut=2.6), (0, 16.6, 16.3))
    schrift("t2", "USA  :  CHINA" if tafel else "VORSPRUNG", 1.05, stoff("tafelweiss", "#e8fff4", .5, glut=1.8), (0, 16.6, 14.3 if tafel else 17.0))
    # Tribünen und Publikum
    for i in range(6):
        objekt("rang", kiste("r", 64, 2.2, 1.25 * (i + 1), 0, 1, True), stoff("rang", "#101c22", .7), ort=(0, 12.0 + i * 2.2, 0))
    m = None
    if menge:
        z = np.random.default_rng(3)
        orte = [(x + z.uniform(-.25, .25), 11.8 + i * 2.2, 1.25 * (i + 1), z.uniform(-.25, .25) - x * .02) for i in range(6) for x in np.arange(-17 + .4 * (i % 2), 17, 1.25)]
        m = Menge(orte, B, 5, 1.35)
    # Licht: zwei harte Kegel von oben, warm und kalt
    for i, (x, h) in enumerate(((-7, "#ffd8a0"), (7, "#9fd0ff"), (-2.5, "#ffd8a0"), (2.5, "#9fd0ff"))):
        strahl(f"strahl{i}", (x, 3, 23), (x * .35, 0, 1.8), .5, 4.2, h, .10)
        objekt("strahler", kugel("s", .62, .62, .22), stoff("strahler" + h, h, .5, glut=5), ort=(x, 3, 23.05))
    spot("haupt", (-6, -9, 21), (0, 0, 5), 42000, 42, "#ffdcae", .5, .7)
    spot("kalt", (12, 4, 19), (0, 0, 6), 32000, 45, "#6fb0ff", .5, .7)
    spot("warmhinten", (-12, 8, 16), (0, 0, 7), 26000, 50, "#ff8a3c", .5, .7)
    flaeche("publikum", (0, 8, 17), (0, 18, 5), 2600, 9, "#5fa9b8", schatten=False)
    # Das Kabel: aus dem Podest heraus nach vorn, unter Viktors Sessel durch
    kabel([(3.2, -7.4, 1.2), (3.2, -7.75, .6), (3.0, -8.4, .07), (1.8, -10, .06), (2.5, -12.4, .06), (.8, -14.2, .06), (-.4, -16.5, .06), (2, -22, .06), (0, -40, .06)], .075)
    return m


def roboter(B):
    return Roboter("rot", "#c8201c", "USA", B, 4.3), Roboter("blau", "#1f58cf", "CHINA", B, 4.3, "#7ee0ff")


def boxe(b, t, a, c, wucht=1.0, x=2.5, schlag=None):
    """Schlagabtausch: abwechselnd Schwinger, mit Ausholen und Einschlag."""
    takt = .92
    for wer, o, v, versatz in ((a, "a", -1, 0), (c, "c", 1, takt / 2)):
        u = ((t + versatz) / takt) % 1
        n = int((t + versatz) / takt)
        s = spur(u, (0, 0), (.30, -.35), (.46, 1.0, lambda q: q ** 2.2), (.60, .92), (1, 0))
        g = spur(((t + versatz + takt / 2) / takt) % 1, (0, 0), (.44, 0), (.52, 1, raus), (1, 0)) * wucht
        links = n % 2 == 0
        ziel, deck = (.10, .42 + .36 * s, 1.18 + .32 * max(0, s)), (.17, .40 - .06 * s, 1.30)
        p = dict(hl=ziel if links else deck, hr=deck if links else ziel, dreh=(-.55 if links else .55) * s, beug=.16 + .10 * s - .22 * g, nick=.05 - .30 * g, kopf_dreh=.35 * g * (1 if links else -1), kopf_kipp=.16 * g,
                 huefte=(.02 * math.sin(t * 5), .06 * s - .07 * g, -.05 + .025 * math.sin(t * 6.8 + v)), auge=.35 if g > .4 else .9, auge_dreh=.35, mund=.8 + .5 * g)
        wer.stelle(b, t, p, (v * x, 0, 1.82, 48 if v < 0 else -48))


def arena(c, B, K, nr):
    menge = arena_kulisse(B)
    a, k = roboter(B)
    n, v = Mensch("Nico", "nico", B), Mensch("Viktor", "viktor", B)
    # Die zwei sitzen und stehen vor dem Ring
    vo, no = (1.05, -12.2, 0, 14), (-.55, -12.0, 0, -4)
    sessel("sessel", (vo[0], vo[1], 0), vo[3])
    tas = tasse()
    flaeche("gesicht", (-1.6, -16.2, 3.0), (.3, -12, 1.2), 210, 1.5, "#ffd7a8")
    flaeche("kantenlicht", (3.4, -9.4, 3.4), (.4, -12.2, 1.2), 330, 1.4, "#ff8b3a")
    flaeche("kantenkalt", (-3.4, -9.6, 3.2), (.1, -12.2, 1.2), 230, 1.4, "#5fa8ff")
    flaeche("rampe", (-1.5, -11, 8.5), (0, 0, 7.4), 1500, 3, "#ffe2bd")
    T = c.t
    vk, nk = lambda: V((vo[0] - .02, vo[1] - .1, 1.22)), V((no[0], no[1], 1.46))

    def stelle(b, t):
        e = c.nr(t)
        x = t - T(e)
        kam = K.von if hasattr(K, "von") else V((0, -16, 1.4))
        boxe(b, t + .22, a, k)
        menge.stelle(b, t)
        # Viktor
        i = c.nummer
        ich = c.wort(i("loge"), "Ich")
        trink = spur(t, (T(i("loge")) + .05, 1.0), (ich - .18, .0))
        vp = posenspur(t, (0, pose(SITZT, H["tasse_ruhe"], M["gelangweilt"], hr=(.17, .33, .76))), (ich - .30, pose(SITZT, H["tasse_ruhe"], M["arrogant"], hr=(.17, .33, .76), nick=-.05), .3),
                       (T(i("duo")) + .3, pose(SITZT, H["tasse_ruhe"], M["gelangweilt"], hr=(.17, .33, .76)), .3), (c.wort(i("duo_viktor"), "rate") - .2, pose(SITZT, H["tasse_ruhe"], M["spott"], hr=(.17, .33, .76), kopf_kipp=-.10), .28))
        if trink > 0:
            vp = blende(vp, pose(SITZT, H["tasse_trinken"], M["gelangweilt"], hr=(.115, .285, 1.02), nick=-.08), trink)
        vb = (0, 0, 7) if e <= i("faust") else (kam if e in (i("loge"),) and t > ich - .32 else nk if e == i("duo_viktor") else V((0, -2, 6)) if t < ich - .32 else nk)
        teile = v.stelle(b, t, spreche(c, "viktor", t, vp), vo, vb)
        tasse_an_hand(B, b, tas, teile, trink * .5)
        # Nico
        d = T(i("duo"))
        np_ = posenspur(t, (0, pose(H["arme_hoch"], M["begeistert"], hl=(.40, .05, 1.62 + .05 * math.sin(t * 11)), hr=(.40, .05, 1.62 + .05 * math.sin(t * 11 + 1)))), (T(i("loge")) + .1, pose(H["haengt"], M["verwirrt"]), .3),
                        (d + .05, pose(H["zeigen_r"], M["geschockt"], beug=.10, hr=(.10, .52, 1.12)), .22, feder), (c.wort(i("duo"), "nicht") - .1, pose(H["fragen"], M["verwirrt"], beug=.06), .25, feder),
                        (T(i("duo_viktor")) + .1, pose(H["haengt"], M["verwirrt"], kopf_kipp=.12), .3))
        nb = V((0, 0, 7)) if t < T(i("loge")) - .3 else vk()
        n.stelle(b, t, spreche(c, "nico", t, np_), no, nb)
        # Kamera
        if e == i("faust"):
            u = raus(x / c.dauer(e), 2)
            K.stelle(b, t, mische(V((-.3, -8.6, 7.3)), V((.15, -16.6, 1.55)), sanft(x / c.dauer(e) * 1.02)), mische(V((0, 0, 7.9)), V((.25, -3, 5.0)), sanft(x / c.dauer(e))), mische(31, 30, u), 5.6, (0, -1, 6) if x < 1 else (0, -8, 3), beben=.10 * max(0, 1 - x * 1.4) + .02)
        elif e == i("loge"):
            K.stelle(b, t, mische(V((.72, -14.7, 1.28)), V((.80, -14.15, 1.27)), sanft(x / c.dauer(e))), (1.02, -12.2, 1.10), 58, 2.2, vk())
        elif e == i("duo"):
            K.stelle(b, t, mische(V((.75, -15.3, 1.34)), V((.55, -14.8, 1.40)), sanft(x / c.dauer(e))), (-.34, -12, 1.22), 50, 2.8, nk)
        else:
            K.stelle(b, t, mische(V((.62, -14.5, 1.24)), V((.70, -14.1, 1.25)), sanft(x / c.dauer(e))), (1.02, -12.2, 1.12), 62, 2.2, vk())
    return stelle


def amerika(c, B, K, nr):
    """Die zwei Riesen Nase an Nase. Nico wettet, die Kamera fliegt durch den Spalt."""
    menge = arena_kulisse(B, tafel=False)
    a, k = roboter(B)
    n = Mensch("Nico", "nico", B)
    v = Mensch("Viktor", "viktor", B)
    v.stelle(1, 0, pose(), (0, -60, 0, 0))
    no = (-1.0, -2.4, 1.82, 0)
    flaeche("gesicht", (-2.4, -6.0, 4.6), (-1.0, -2.4, 3.2), 110, 1.5, "#ffd7a8")
    flaeche("kante", (1.2, -.6, 5.0), (-1.0, -2.4, 3), 220, 1.2, "#ff8b3a")
    i = c.nummer
    e0, e1 = i("amerika"), i("spalt")
    w27 = c.wort(e1, "2,7")
    hoch = 1.82 + 4.3 * 1.66
    zahl = schrift("zahl", "2,7 %", 3.6, stoff("zahlg", "#ffb81f", .4, glut=2.4), (0, 0, 0), tief=.10, fase=.015)

    def stelle(b, t):
        e, x = c.nr(t), t - c.t(c.nr(t))
        menge.stelle(b, t, .8)
        naehe = spur(t, (c.t(e1), 0), (c.t(e1) + .55, 1, rein), )
        d = mische(2.5, 1.62, naehe)
        stoss = math.exp(-max(0, t - c.t(e1) - .55) * 6) * math.sin(max(0, t - c.t(e1) - .55) * 40) * .05
        druck = .02 * math.sin(t * 17)
        for wer, s in ((a, -1), (k, 1)):
            wer.stelle(b, t, dict(hl=(.30, .16 + .05 * naehe, .92), hr=(.30, .16 + .05 * naehe, .92), beug=.10 + .22 * naehe + stoss, nick=.10 * naehe, dreh=0, huefte=(0, 0, -.03 + .012 * math.sin(t * 5 + s)), auge=mische(.9, .42, naehe), auge_dreh=.42, mund=.9,
                                     kopf_kipp=druck * naehe), (s * (d + .30), 0, 1.82, -s * mische(50, 56, naehe)))
        np_ = posenspur(t, (0, pose(H["haengt"], M["neutral"])), (c.t(e0) + .05, pose(H["zeigen_r"], M["begeistert"], hr=(.42, .22, 1.55), fr=(.35, .2, 1), pr=(0, -1, 0), beug=-.05), .22, feder))
        n.stelle(b, t, spreche(c, "nico", t, np_), no, V((-.4, -6.5, 3.0)) if e == e0 else V((0, 0, 9)))
        # Zahl auf der Tafel
        z = feder(klemme((t - w27 + .10) / .35), 2.2) if t > w27 - .10 else 0
        # Spalt aus der echten Lage der Bildschirme
        ecken = [V((q * .22, w * .17, .16)) for q in (-1, 1) for w in (-1, 1)]
        sa, sk = max((a.letzte["kopf"] @ q for q in ecken), key=lambda q: q.x), min((k.letzte["kopf"] @ q for q in ecken), key=lambda q: q.x)
        mitte = (sa + sk) / 2
        B.setze(zahl, b, Matrix.Translation((0, 16.4, 14.6)) @ Matrix.Scale(max(1e-4, z), 4) @ Matrix.Rotation(R(90), 4, "X"))
        if e == e0:
            K.stelle(b, t, mische(V((-.35, -6.5, 2.75)), V((-.45, -6.15, 2.8)), sanft(x / c.dauer(e))), (-.75, -2.4, 3.45), 38, 2.8, (no[0], no[1], 3.3))
        else:
            u = x / c.dauer(e)
            von = spur(x, (0, V((-1.5, -15.5, 4.6))), (.9, V((-.5, -11.8, 8.2))), (c.dauer(e), V((.35, -8.6, mitte.z + .35)), lambda q: q))
            K.stelle(b, t, von, spur(x, (0, V((0, 0, 7.2))), (.9, V((0, 0, mitte.z + .5))), (c.dauer(e), V((0, 0, mitte.z + 1.1)))), spur(x, (0, 34), (.9, 40), (c.dauer(e), 42)), 5.6, (0, -1, mitte.z), rolle=.03 * math.sin(x), beben=.12 * math.exp(-abs(x - .58) * 8))
    return stelle


# ---------- 2. Geld ----------
def geldnetz():
    """Ein gebündeltes Notenpaket."""
    gruen, band, rand = stoff("geld", "#2f8f56", .7, korn=.15, korngroesse=20), stoff("banderole", "#f0e3bd", .7), stoff("geldrand", "#bfe0c2", .8)
    bm = bmesh.new()
    def dazu(m, idx):
        n = len(bm.faces)
        bm.from_mesh(m)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]:
            f.material_index = idx
        bpy.data.meshes.remove(m)
    dazu(kiste("g", 1.6, .8, .30, .035, 2), 0)
    dazu(kiste("g", .30, .815, .315, .035, 2), 1)
    for v in (1, -1):
        for z in (-.07, 0, .07):
            m = kiste("r", 1.45, .004, .012, 0)
            m.transform(lage((0, v * .4015, z)))
            dazu(m, 2)
    m = bpy.data.meshes.new("geld")
    bm.to_mesh(m)
    bm.free()
    for x in (gruen, band, rand):
        m.materials.append(x)
    m.shade_auto_smooth() if hasattr(m, "shade_auto_smooth") else None
    return m


def geld(c, B, K, nr):
    himmel("#1c3a35", "#03060b", .5)
    objekt("boden", kiste("b", 300, 300, .1, 0), stoff("gboden", "#0f2622", .6, spiegel=.2), ort=(0, 0, -.05))
    i = c.nummer
    e0, e1, e2 = i("geld_nico"), i("tuerme"), i("wofuer")
    netz_, z = geldnetz(), np.random.default_rng(4)
    werte = (("AMAZON", 176, "#ff9d2e"), ("ALPHABET", 132, "#54a0ff"), ("MICROSOFT", 106, "#4fd07a"), ("META", 83, "#5b7bff"))
    pakete, gipfel = [], []
    start = c.wort(e1, "zahlen") - .1
    fertig = c.wort(e1, "Milliarden") + .25
    for j, (name, w, h) in enumerate(werte):
        x, y, stapel = (-5.4 + j * 3.6), 6 + (j % 2) * 1.6, int(w / 176 * 44)
        for s in range(stapel):
            for q in (-1, 1):
                o = objekt(f"paket{j}_{s}_{q}", netz_, glatt=False)
                d = (s % 2) * R(90)
                p = V((x + (q * .42 if s % 2 else 0), y + (0 if s % 2 else q * .42), .16 + s * .305))
                pakete.append((o, p, d + z.uniform(-.05, .05), start + (fertig - start) * (s / 44) ** .85 + z.uniform(0, .05) + j * .03))
        gipfel.append((x, y, stapel, name))
        objekt("schild" + name, kiste("s", 2.9, .16, .78, .06), stoff("schildg", "#0a1311", .3, lack=.5), ort=(x, y - 1.55, .62))
        schrift("sch" + name, name, .40, stoff("schrift" + name, h, .5, glut=3.4), (x, y - 1.645, .62))
        spot("sp" + name, (x - 2, y - 7, 17), (x, y, 6), 9000, 44, "#ffe0b0", .6, .5)
        strahl("st" + name, (x, y + 1, 24), (x, y, 0), .3, 2.6, "#ffdf9f", .07)
    flaeche("turmlicht", (-9, -9, 13), (0, 7, 7), 5200, 6, "#d8ffe6", schatten=False)
    # flatternde Noten
    schein = kiste("n", .42, .19, .004, 0)
    ms = stoff("schein", "#3fae6a", .7, glut=.12)
    schein.materials.append(ms)
    noten = [(objekt(f"note{q}", schein, glatt=False), V((z.uniform(-7, 7), z.uniform(-1.5, 9), 0)), z.uniform(0, 14), z.uniform(1.1, 2.0), z.uniform(0, 6)) for q in range(110)]
    n = Mensch("Nico", "nico", B)
    no = (-.35, -3.0, 0, 6)
    flaeche("gesicht", (-1.9, -6.6, 3.1), (-.3, -3, 1.2), 190, 1.4, "#ffdcae")
    flaeche("kante", (1.8, -.8, 3.2), (-.3, -3, 1.3), 320, 1.2, "#64ffa8")
    flaeche("kante2", (-2.6, -.6, 2.6), (-.3, -3, 1.3), 220, 1.2, "#ff8b3a")
    kabel([(9, -7, .06), (4, -5.2, .06), (1.7, -3.9, .06), (.9, -2.4, .06), (2.0, .4, .06), (1.6, 3, .06), (.2, 5, .06), (.3, 10, .06), (0, 40, .06)], .07)
    vik = Mensch("Viktor", "viktor", B)
    vik.stelle(1, 0, pose(), (0, -60, 0, 0))

    def stelle(b, t):
        e, x = c.nr(t), t - c.t(c.nr(t))
        for o, p, d, wann in pakete:
            u = (t - wann) / .32
            if u <= 0:
                B.setze(o, b, lage((p.x, p.y, -9), (0, 0, d), .001 + 0))
                continue
            f = klemme(u)
            quetsch = 1 - .25 * math.sin(klemme((u - 1) / .5) * math.pi) if u > 1 else 1
            B.setze(o, b, lage((p.x, p.y, p.z + (1 - f * f) * 7), (0, 0, d + (1 - f) * .8), (1, 1, quetsch)))
        for o, p, ph, tempo, r in noten:
            h = 15 - ((t * tempo + ph) % 14.5)
            B.setze(o, b, lage((p.x + math.sin(t * 1.4 + ph) * .7, p.y + math.cos(t * 1.1 + ph) * .5, h if t > start else -20), (math.sin(t * 3 + r) * .9, math.cos(t * 2.3 + r) * .8, r + t * 1.2)))
        wf = c.t(e2)
        p = posenspur(t, (0, pose(H["haengt"], M["neutral"])), (c.t(e0) + .02, pose(H["zeigen_r"], M["stolz"], hr=(.40, .26, 1.34), fr=(.12, .15, 1), pr=(0, 1, 0)), .22, feder), (start, pose(H["haengt"], M["geschockt"], beug=-.12, nick=-.25), .5),
                      (wf - .05, pose(H["fragen"], M["verwirrt"], beug=.05), .25, feder))
        dreh = spur(t, (start - .1, 0), (start + .35, 160), (wf - .22, 160), (wf + .05, 8))
        n.stelle(b, t, spreche(c, "nico", t, p), (no[0], no[1], 0, no[3] + dreh), V((-.6, -7, 1.6)) if t < start or t > wf - .15 else V((0, 6, mische(3, 11, sanft((t - start) / 2)))))
        if e == e0:
            K.stelle(b, t, mische(V((-.75, -6.4, 1.35)), V((-.65, -5.95, 1.38)), sanft(x / c.dauer(e))), (-.25, -3, 1.18), 46, 2.4, (no[0], no[1], 1.4))
        elif e == e1:
            u = x / c.dauer(e)
            K.stelle(b, t, spur(u, (0, V((-1.2, -9.2, 1.0))), (1, V((1.2, -13.6, 2.2)))), spur(u, (0, V((-.2, 2, 2.6))), (.55, V((0, 6, 6.4))), (1, V((0, 6, 5.4)))), mische(25, 24, u), 8, (0, 4, 4), beben=.012)
        else:
            K.stelle(b, t, mische(V((-.3, -6.1, 1.42)), V((-.33, -5.7, 1.42)), sanft(x / c.dauer(e))), (-.33, -3, 1.24), 50, 2.2, (no[0], no[1], 1.4))
    return stelle


# ---------- 3. Strom ----------
def strom(c, B, K, nr):
    """Ein Meer aus Häusern. Der Riese wird eingesteckt, und die Lichter gehen in einer Welle aus."""
    w = himmel("#2b5d80", "#050914", .55)
    i = c.nummer
    e0 = i("haeuser")
    objekt("boden", kiste("b", 900, 900, .1, 0), stoff("sboden", "#0a1a22", .7), ort=(0, 0, -.05))
    ein = c.wort(e0, "zwei") - .05
    welle = 46.0  # Meter pro Sekunde
    # Ein Haus: Körper, Dach, Fenster. Die Fenster gehen je nach Abstand zum Rechenzentrum aus.
    def haus(k):
        wand, dach = stoff(f"wand{k}", ("#d8c7a4", "#b9c4c0", "#cfa98a")[k], .8), stoff(f"dach{k}", ("#7a2f27", "#3a4450", "#5d3a22")[k], .7)
        bm = bmesh.new()
        def dazu(m, mx, idx):
            q = len(bm.faces)
            m.transform(mx)
            bm.from_mesh(m)
            bm.faces.ensure_lookup_table()
            for f in bm.faces[q:]:
                f.material_index = idx
            bpy.data.meshes.remove(m)
        hoch = (1.7, 2.3, 1.9)[k]
        dazu(kiste("w", 2.2, 2.6, hoch, .03, 1, True), lage(), 0)
        d = netz("d", [(-1.3, -1.5, 0), (1.3, -1.5, 0), (1.3, 1.5, 0), (-1.3, 1.5, 0), (0, -1.5, 1.25), (0, 1.5, 1.25)], [(0, 1, 4), (2, 3, 5), (1, 2, 5, 4), (3, 0, 4, 5), (0, 3, 2, 1)])
        dazu(d, lage((0, 0, hoch)), 1)
        dazu(kiste("s", .28, .28, .8, .02, 1), lage((.6, .4, hoch + 1.0)), 1)
        for x in (-.55, .55):
            for zz in ([.95] if k != 1 else [.75, 1.65]):
                dazu(kiste("f", .52, .04, .52, 0), lage((x, -1.31, zz)), 2)
                dazu(kiste("f", .04, .52, .52, 0), lage((1.11, x, zz)), 2)
                dazu(kiste("f", .04, .52, .52, 0), lage((-1.11, x, zz)), 2)
        m = bpy.data.meshes.new(f"haus{k}")
        bm.to_mesh(m)
        bm.free()
        for x in (wand, dach, fensterstoff):
            m.materials.append(x)
        return m
    fensterstoff = bpy.data.materials.new("fenster")
    fensterstoff.use_nodes = True
    nn, l = fensterstoff.node_tree.nodes, fensterstoff.node_tree.links
    bs = nn["Principled BSDF"]
    bs.inputs["Base Color"].default_value = farbe("#1a1408")
    bs.inputs["Emission Color"].default_value = farbe("#ffb347")
    info, sub, laenge, wert, minus, clamp, mal, zufall = nn.new("ShaderNodeObjectInfo"), nn.new("ShaderNodeVectorMath"), nn.new("ShaderNodeVectorMath"), nn.new("ShaderNodeValue"), nn.new("ShaderNodeMath"), nn.new("ShaderNodeMapRange"), nn.new("ShaderNodeMath"), nn.new("ShaderNodeMath")
    zentrum = V((0, 70, 0))
    sub.operation, laenge.operation, minus.operation, mal.operation, zufall.operation = "SUBTRACT", "LENGTH", "SUBTRACT", "MULTIPLY", "MULTIPLY_ADD"
    sub.inputs[1].default_value = zentrum
    wert.name = "welle"
    l.new(info.outputs["Location"], sub.inputs[0]), l.new(sub.outputs[0], laenge.inputs[0])
    l.new(info.outputs["Random"], zufall.inputs[0]), l.new(laenge.outputs["Value"], zufall.inputs[2])
    zufall.inputs[1].default_value = 7
    l.new(zufall.outputs[0], minus.inputs[0]), l.new(wert.outputs[0], minus.inputs[1])
    l.new(minus.outputs[0], clamp.inputs["Value"])
    clamp.inputs["From Min"].default_value, clamp.inputs["From Max"].default_value = 0, 2.5
    l.new(clamp.outputs[0], mal.inputs[0])
    mal.inputs[1].default_value = 3.4
    l.new(mal.outputs[0], bs.inputs["Emission Strength"])
    netze, z = [haus(k) for k in range(3)], np.random.default_rng(8)
    for reihe in range(46):
        y = -14 + reihe * 4.3
        for sp in range(-24, 25):
            x = sp * 3.7 + (reihe % 2) * 1.8
            if abs(x) > 14 + (y + 14) * .62 + 5 or math.hypot(x, (y - 70)) < 19 or abs(x - weg(y)) < 2.6 or (y < 1 and abs(x) < 4.2):
                continue
            o = objekt("haus", netze[int(z.integers(3))], ort=(x + z.uniform(-.4, .4), y + z.uniform(-.5, .5), 0), glatt=False)
            o.rotation_quaternion = Matrix.Rotation(z.uniform(-.12, .12) + (R(90) if z.random() < .3 else 0), 3, "Z").to_quaternion()
            g = z.uniform(.88, 1.15)
            o.scale = (g, g, g)
    # Rechenzentrum: schwarzer Riese mit tausend Lämpchen
    dunkel = stoff("rz", "#0b1016", .28, metall=.7, lack=.4)
    objekt("rz", kiste("rz", 24, 14, 38, .5, 3, True), dunkel, ort=(0, 74, 0))
    lampen_an = bpy.data.materials.new("rzlicht")
    lampen_an.use_nodes = True
    lb = lampen_an.node_tree.nodes["Principled BSDF"]
    lb.inputs["Base Color"].default_value = farbe("#0a1512")
    lb.inputs["Emission Color"].default_value = farbe("#39ffb4")
    bm = bmesh.new()
    for r_ in range(26):
        objekt("rille", kiste("r", 22.6, .3, .9, .08, 2), stoff("rzr", "#151d26", .35, metall=.8), ort=(0, 66.95, 3 + r_ * 1.32))
        for s_ in range(34):
            if z.random() < .62:
                m = kiste("l", .34, .08, .20, 0)
                m.transform(lage((-10.4 + s_ * .63, 66.74, 3 + r_ * 1.32)))
                bm.from_mesh(m)
                bpy.data.meshes.remove(m)
    m = bpy.data.meshes.new("lampen")
    bm.to_mesh(m)
    bm.free()
    objekt("lampen", m, lampen_an, glatt=False)
    schrift("rzt", "KI", 9, stoff("rzschrift", "#d9fff0", .5, glut=0), (0, 66.7, 43.5), tief=.4)
    kt = schrift("rzki", "KI", 11, stoff("rzschrift2", "#4dffc0", .5, glut=2.2), (0, 66.4, 20), tief=.3)
    bpy.data.objects["rzt"].hide_render = True
    # Kabel zum Riesen, durch das ganze Dorf
    kabel([(weg(y) * 1.0, y, .12) for y in np.linspace(-40, 66, 40)], .30)
    kl = punkt("rzglut", (0, 48, 16), 0, "#39ffb4", 4)
    stern = stoff("stern", "#cfe4ff", .5, glut=3)
    for q in range(150):
        w_, h_ = z.uniform(-.75, .75), z.uniform(.16, 1.0)
        r_ = 420
        objekt("stern", kugel("s", z.uniform(.35, .95), n=8, k=6), stern, ort=(r_ * math.sin(w_) * math.cos(h_), r_ * math.cos(w_) * math.cos(h_), r_ * math.sin(h_)))
    objekt("mondk", kugel("m", 17), stoff("mondk", "#fff1cf", .8, glut=1.1), ort=(-88, 400, 225))
    flaeche("mond", (-60, -30, 70), (0, 50, 0), 60000, 24, "#7fb0ff")
    flaeche("kabelschein", (0, 20, 5), (0, 20, 0), 900, 30, ORANGE, schatten=False)
    # Nico vorne auf einem Dach
    n = Mensch("Nico", "nico", B)
    objekt("dachvorn", kiste("d", 5, 2.6, .5, .08), stoff("dv", "#3a2a24", .8), ort=(0, -13.2, 5.2))
    flaeche("nk", (2.4, -11.2, 8.6), (0, -13.4, 6.9), 260, 1.2, "#6dffc4")
    flaeche("ng", (-2.6, -17, 8.4), (0, -13.4, 6.7), 160, 1.6, "#ffcf9a")
    vik = Mensch("Viktor", "viktor", B)
    vik.stelle(1, 0, pose(), (0, -160, 0, 0))

    def stelle(b, t):
        x, L = t - c.t(e0), c.dauer(e0)
        s = t - ein
        B.wert(fensterstoff.node_tree, 'nodes["welle"].outputs[0].default_value', b, max(-5, s * welle + 10))
        an = spur(s, (-.02, .12), (.0, 1.0), (.08, .25), (.16, 1.3), (.5, 1.0)) * (1 + .1 * math.sin(t * 40))
        B.wert(lampen_an.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, 4 * an)
        B.wert(kl.data, "energy", b, 26000 * (an if s > 0 else .02))
        p = posenspur(t, (0, pose(H["haengt"], M["verwirrt"])), (ein, pose(H["an_kopf"] if "an_kopf" in H else H["arme_hoch"], M["geschockt"], hl=(.20, -.02, 1.60), hr=(.20, -.02, 1.60), fl=(-.9, 0, .6), fr=(-.9, 0, .6), beug=-.08), .35, feder))
        n.stelle(b, t, p, (.55, -13.2, 5.45, 176), V((0, 70, 18)))
        von = spur(x, (0, V((-1.5, -2, 2.1))), (L * .55, V((.0, -13.2, 11.5))), (L, V((.05, -18.6, 8.0))))
        nach = spur(x, (0, V((0, 60, 17))), (L * .55, V((0, 60, 13))), (L, V((0, 50, 9.5))))
        K.stelle(b, t, von, nach, spur(x, (0, 24), (L * .5, 27), (L, 30)), 8, (.55, -13.2, 7) if x > L * .8 else (0, 50, 10), beben=.05 * math.exp(-max(0, s) * 4) * (s > 0))
    return stelle


def weg(y):
    return 3.2 * math.sin(y * .085) * klemme((62 - y) / 25)


# ---------- 4. Jobs ----------
def jobs(c, B, K, nr):
    """Ein Büro voller junger Leute auf Falltüren. Jede fünfte geht auf. Und dann noch eine."""
    himmel("#23323f", "#070a10", .55)
    i = c.nummer
    e0, e1, e2 = i("buero"), i("falltuer"), i("glueck")
    platte, spalt, deckel = stoff("jplatte", "#2a4a50", .45), stoff("jspalt", "#05080a", .9), stoff("jdeckel", "#386068", .5, spiegel=.3)
    feld = 1.9
    nx, ny = 7, 9
    z = np.random.default_rng(12)
    mitte = (0, 0)
    alle = [(q, r_) for r_ in range(ny) for q in range(-(nx // 2), nx // 2 + 1)]
    andere = [f for f in alle if f != mitte]
    # rund 19 von 100 fallen: 12 von 62 Plätzen
    vorn = [f for f in andere if f[1] < 7]
    faellt = [andere[int(k)] for k in z.permutation(len(andere))[:12]]
    faellt = [f if f not in ((0, 1),) else (1, 4) for f in faellt]
    w19 = c.wort(e1, "19")
    wann = {f: w19 - .12 + k * .075 for k, f in enumerate(sorted(set(faellt), key=lambda f: f[1] * 3 + abs(f[0])))}
    ende = c.wort(e2, "da") + .55
    wann[mitte] = ende + .55
    def P(f):
        return V((f[0] * feld, f[1] * feld, 0))
    # Boden als Raster mit Löchern: Stege statt einer Platte, darunter ist es dunkel
    for q in range(-(nx // 2) - 6, nx // 2 + 8):
        objekt("stegx", kiste("s", .16, (ny + 12) * feld, .30, .02, 2), platte, ort=((q - .5) * feld, (ny / 2) * feld, -.15))
    for r_ in range(-6, ny + 7):
        objekt("stegy", kiste("s", (nx + 13) * feld, .16, .299, .02, 2), platte, ort=(0, (r_ - .5) * feld, -.15))
    fest = kiste("f", feld - .15, feld - .15, .16, .02, 2)
    for q in range(-(nx // 2) - 6, nx // 2 + 7):
        for r_ in range(-6, ny + 6):
            if (q, r_) not in alle:
                objekt("fest", fest, deckel, ort=(q * feld, r_ * feld, -.08))
    objekt("schacht", kiste("s", 60, 60, .1, 0), spalt, ort=(0, 8, -14))
    klappe = kiste("k", (feld - .17) / 2, feld - .17, .10, .015, 2)
    klappen = {}
    warn = stoff("jwarn", "#ffb52e", .5)
    for f in alle:
        kl = []
        for v in (1, -1):
            o = objekt(f"klappe{f}{v}", klappe, deckel)
            s = objekt(f"streif{f}{v}", kiste("s", .05, feld - .3, .012, 0), warn, o, (-v * ((feld - .17) / 4 - .05), 0, .052))
            kl.append((o, v))
        klappen[f] = kl
    # Leute an Pulten
    haut, haar = ("#e0a889", "#8a5a3c", "#f0c4a4", "#c48a66", "#5e3b28"), ("#1c130d", "#5a3214", "#c9a15a", "#7a2a18")
    ober = ("#3c6ea8", "#a83c4a", "#4c8a64", "#8a6ab0", "#b98a3c", "#5a6478")
    tisch, bild_ = kiste("t", .95, .46, .045, .012, 2), kiste("b", .46, .03, .30, .012, 2)
    mt, ms, mb = stoff("jtisch", "#caa57a", .55), stoff("jschirm", "#10151a", .35), stoff("jbild", "#7ff0ff", .5, glut=2.6)
    leute = []
    for k, f in enumerate(andere):
        m = Mensch(f"L{k}", dict(haut=haut[int(z.integers(5))], ober=ober[int(z.integers(6))], hose=("#2a3550", "#3a3a40", "#4a4030")[k % 3], schuh="#e6e2d8" if k % 2 else "#22242f", haar=haar[int(z.integers(4))]), B, z.uniform(.94, 1.04), True)
        t_ = leer(f"pult{k}")
        t_.rotation_mode = "QUATERNION"
        objekt("tisch", tisch, mt, t_, (0, -.42, .80))
        for v in (1, -1):
            objekt("fuss", kapsel("tb", .72, .02, .02, 8, 3), ms, t_, (v * .42, -.42, .77))
        objekt("schirm", bild_, ms, t_, (0, -.55, 1.02))
        o = objekt("sbild", kiste("sb", .41, .008, .25, 0), mb, t_, (0, -.532, 1.02))
        leute.append((f, m, t_, z.random() * 10))
    n = Mensch("Nico", "nico", B)
    vik = Mensch("Viktor", "viktor", B)
    vik.stelle(1, 0, pose(), (0, -160, 0, 0))
    for x in (-5.5, 0, 5.5):
        for y in (1, 9, 17):
            objekt("lampe", kiste("l", 2.6, .5, .08, .03), stoff("jlampe", "#fff3dd", .5, glut=5), ort=(x, y, 7.0))
            flaeche("deckenlicht", (x, y, 6.8), (x, y, 0), 210, 2.4, "#ffe9c8")
    flaeche("ng", (-1.7, -3.9, 2.7), (0, 0, 1.2), 130, 1.4, "#ffdcae")
    flaeche("nk", (2.0, 2.0, 3.2), (0, 0, 1.2), 240, 1.0, "#ff8b3a")
    punkt("schachtlicht", (0, 6, -7), 900, "#ff5a20", 2)
    kabel([(-14, -2.2, .06), (-5, -2.0, .06), (-1.6, -1.25, .06), (0, -1.05, .06), (1.8, -1.25, .06), (5, -.9, .06), (6.4, 3, .06), (6.0, 9, .06), (7, 24, .06)], .055)
    T = c.t

    def stelle(b, t):
        e, x = c.nr(t), t - T(c.nr(t))
        for f, kl in klappen.items():
            auf = 0
            if f in wann:
                s = t - wann[f]
                auf = spur(s, (0, 0), (.16, 1.0, lambda q: q * q), (.26, .86), (.36, .97)) if s > 0 else 0
            p = P(f)
            for o, v in kl:
                kante = V((p.x + v * (feld - .17) / 2, p.y, -.05))
                B.setze(o, b, Matrix.Translation(kante) @ Matrix.Rotation(-v * auf * R(88) * -1, 4, "Y") @ Matrix.Translation((-v * (feld - .17) / 4, 0, 0)))
        for f, m, pult, ph in leute:
            fall = t - wann[f] - .10 if f in wann else -1
            dz, kipp = (-.5 * 15 * fall * fall, fall * 1.6) if fall > 0 else (0, 0)
            dz = max(dz, -13)
            p = P(f)
            tip = .012 * math.sin(t * 13 + ph)
            q = pose(H["haengt"], hl=(.13, .42, .90 + tip), hr=(.13, .42, .90 - tip), fl=(0, 1, -.1), fr=(0, 1, -.1), pl=(0, 0, -1), pr=(0, 0, -1), nick=.14)
            if fall > -.05 and f in wann:
                q = blende(q, pose(H["arme_hoch"], hl=(.45, .1, 1.75), hr=(.45, .1, 1.75), nick=-.3, fussl=(.2, .15, .1), fussr=(.2, -.15, .1)), sanft((fall + .05) / .15))
            W = Matrix.Translation(p + V((0, 0, dz))) @ Matrix.Rotation(kipp * .3, 4, "X") @ Matrix.Scale(m.gross, 4)
            m.stelle(b, t, q, W, p + V((0, -.6, 1.0)))
            B.setze(pult, b, Matrix.Translation(p + V((0, 0, max(-13, dz * 1.1)))) @ Matrix.Rotation(-kipp * .5, 4, "X"))
        # Nico: stolz, dann der Moment in der Luft
        da = wann[mitte]
        s = t - da
        gl = c.wort(e2, "Glück")
        p = posenspur(t, (0, pose(H["haengt"], M["neutral"])), (T(e0) + .02, pose(H["fragen"], M["begeistert"]), .25, feder), (c.wort(e0, "Also") - .1, pose(H["daumen_selbst"], M["stolz"], beug=-.06), .25, feder), (T(e1) + .15, pose(H["haengt"], M["verwirrt"]), .3),
                      (w19 + .1, pose(H["haengt"], M["geschockt"], beug=-.05), .25), (gl - .25, pose(H["daumen_selbst"], M["stolz"], beug=-.07), .3, feder), (da - .42, pose(H["haengt"], M["verwirrt"], nick=.05), .18), (da + .10, pose(H["fragen"], M["geschockt"], nick=-.05), .16), (da + .42, pose(H["arme_hoch"], M["geschockt"], hl=(.40, .1, 1.78), hr=(.40, .1, 1.78), nick=-.35, fussl=(.18, .1, .12), fussr=(.18, -.1, .05)), .14))
        fall = max(0, s - .50)  # erst schweben, dann fallen
        dz = -.5 * 26 * fall * fall
        kam = K.von if hasattr(K, "von") else V((0, -4, 1.4))
        blick = kam if e != e1 else V((0, 9, 1.0)) if False else (V((2, 6, .5)) if t > w19 else kam)
        if da - .42 < t < da + .12:
            blick = V((0, -1.1, .2))
        dreh = spur(t, (w19, 0), (w19 + .3, 150), (gl - .35, 150), (gl - .1, 0))
        n.stelle(b, t, spreche(c, "nico", t, p), (0, 0, max(-13, dz), dreh), blick)
        if e == e0:
            K.stelle(b, t, mische(V((-.55, -3.9, 1.40)), V((-.35, -3.4, 1.42)), sanft(x / c.dauer(e))), (0, 0, 1.17), 42, 2.6, (0, -.1, 1.42))
        elif e == e1:
            u = sanft(x / (w19 - T(e1) + .3))
            K.stelle(b, t, mische(V((-.35, -3.4, 1.5)), V((-3.6, -6.2, 7.6)), u) + V((x * .12, 0, 0)), mische(V((0, 1, 1.2)), V((0, 5.4, .2)), u), mische(38, 31, u), 5.6, mische(V((0, 0, 1.3)), V((0, 5, .5)), u), beben=.018 * (t > w19))
        else:
            u = sanft(x / 1.2)
            K.stelle(b, t, mische(V((.30, -3.75, 1.30)), V((.22, -3.35, 1.32)), u) + V((0, 0, spur(s, (.5, 0), (1.0, .35)))), (0, 0, 1.16 + spur(s, (.52, 0), (.80, -.75), (1.1, -.9))), spur(s, (-.4, 42), (.12, 50, feder), (.55, 44)), 3.2, (0, -.1, 1.4))
    return stelle


# ---------- 5. Kraftwerk ----------
def werk(c, B, K, nr):
    """Nico liegt am Boden neben dem Kabel. Die Kamera folgt dem Kabel bis zu Viktors Sessel."""
    w = himmel("#1a2a36", "#030409", .4)
    i = c.nummer
    e0, e1, e2, e3 = i("boden"), i("werk"), i("werk_nico"), i("stecker")
    boden = stoff("wboden", "#13222a", .42, spiegel=.3)
    objekt("boden", kiste("b", 400, 400, .1, 0), boden, ort=(0, 0, -.05))
    glut = bpy.data.materials.new("wglut")
    glut.use_nodes = True
    gb = glut.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value, gb.inputs["Emission Color"].default_value = farbe("#3a1a08"), farbe(ORANGE)
    # Kabelweg von Nico (bei y = -34) bis zur Steckdose neben Viktors Sessel
    ende = V((.63, -.27, .600))  # Buchse oben auf der Säule neben der Armlehne
    pfad = [(-6, -44, .06), (-1.4, -37, .06), (-.95, -34, .06), (-.6, -30, .06), (1.8, -24, .06), (-1.2, -17, .06), (.8, -10, .06), (1.9, -5, .06), (1.65, -2.4, .06), (1.25, -1.1, .06), (1.02, -.62, .10)]
    rohr("kabel", pfad, .055, glut)
    # Das Kraftwerk: Schornsteine, Halle, leuchtende Schrift
    wand, stein = stoff("wwand", "#33404a", .6, korn=.06, korngroesse=2), stoff("wstein", "#6d4a3c", .75, korn=.1, korngroesse=2)
    objekt("halle", kiste("h", 30, 12, 9, .25, 3, True), wand, ort=(0, 18, 0))
    objekt("dach", kiste("h", 31, 13, .8, .2, 3, True), stoff("wdach", "#1d272e", .5, metall=.5), ort=(0, 18, 9))
    for x in (-10.5, 10.5):
        objekt("turm", loft("t", [(0, 4.2, 4.2), (4, 3.6, 3.6), (9, 3.0, 3.0), (14, 2.75, 2.75), (18, 2.9, 2.9), (20, 3.15, 3.15), (20.1, 2.9, 2.9), (17, 2.6, 2.6)], 56), stoff("wturm", "#8d959a", .75, korn=.05, korngroesse=2), ort=(x, 24, 0))
    fm = bpy.data.materials.new("wfenster")
    fm.use_nodes = True
    fb = fm.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value, fb.inputs["Emission Color"].default_value = farbe("#2a1a08"), farbe("#ff9a2e")
    fen = [objekt("fenster", kiste("f", 1.5, .1, 4.4, .03), fm, ort=(-12.6 + q * 2.8, 11.97, 4.2)) for q in range(10)]
    tm = bpy.data.materials.new("wschrift")
    tm.use_nodes = True
    tb = tm.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value, tb.inputs["Emission Color"].default_value = farbe("#40280a"), farbe("#ffb52e")
    schrift("sw", "VIKTOR", 3.9, tm, (0, 11.6, 13.4), tief=.04)
    schrift("sw2", "STROM AG", 1.62, tm, (0, 11.6, 10.85), tief=.03)
    for x in (-5, 0, 5):
        objekt("traeger", kiste("t", .3, .3, 1.6, .04), stoff("wtr", "#20282e", .4, metall=.8), ort=(x, 12.0, 10.2))
    # Hinten klein: die zwei Riesen kämpfen weiter
    a, k = Roboter("rot", "#c8201c", "USA", B, 3.0), Roboter("blau", "#1f58cf", "CHINA", B, 3.0, "#7ee0ff")
    # Vorne: Teppich, Sessel, Tisch mit Steckdose
    objekt("teppich", kiste("t", 4.2, 3.4, .03, .012, 2), stoff("teppich", "#5a141a", .95, korn=.3, korngroesse=60), ort=(0, -.2, .015))
    vo = (0, 0, 0, 4)
    sessel("sessel", vo[:3], vo[3])
    kasten = stoff("wkasten", "#1b2329", .35, metall=.6, lack=.3)
    objekt("saeule", kiste("s", .30, .34, .57, .035, 4, True), kasten, ort=(ende.x, ende.y, 0))
    objekt("dose", kiste("s", .21, .19, .03, .010, 3), stoff("wdose", "#efe9da", .4), ort=(ende.x, ende.y, .583))
    for v in (1, -1):
        objekt("loch", kugel("l", .013, .013, .006, 12, 8), stoff("wloch", "#050505", .8), ort=(ende.x + v * .036, ende.y, .598))
    # Stecker: Nullpunkt an der Buchse, Stifte nach unten, Kabel seitlich hinaus
    st = leer("stecker")
    gelb = stoff("wstecker", "#ffb52e", .35, lack=.5)
    objekt("st1", kiste("s", .155, .078, .095, .024, 5), gelb, st, (0, 0, .050))
    objekt("st2", kiste("s", .175, .094, .018, .008, 3), stoff("wsteckerr", "#16191c", .4), st, (0, 0, .012))
    objekt("st3", kapsel("s", .06, .034, .036), stoff("wsteckerr", "#16191c", .4), st, (.072, 0, .045)).rotation_quaternion = Matrix.Rotation(R(-90), 3, "Y").to_quaternion()
    for v in (1, -1):
        objekt("stift", kapsel("s", .062, .010, .010, 12, 4), stoff("messing", "#c98f35", .28, metall=1), st, (v * .036, 0, .004))
    glieder = [objekt(f"kg{q}", kapsel("k", .10, .030, .030, 14, 5), glut) for q in range(16)]
    n, v = Mensch("Nico", "nico", B), Mensch("Viktor", "viktor", B)
    tas = tasse()
    licht = [flaeche("vg", (-1.9, -3.6, 2.7), (0, 0, 1.0), 170, 1.4, "#ffdcae"), flaeche("vk", (1.9, 2.0, 3.2), (0, 0, 1.1), 300, 1.1, "#ff8b3a"), flaeche("vb", (-2.6, 1.6, 2.6), (0, 0, 1.1), 180, 1.1, "#5fa8ff"),
             flaeche("ng", (-2.4, -37.2, 2.5), (-.1, -34, .5), 130, 1.2, "#ffdcae"), flaeche("nk", (1.8, -32.4, 2.6), (0, -34, .4), 190, 1.0, "#5fa8ff"), flaeche("hw", (0, -2, 16), (0, 14, 6), 5200, 9, "#ff9f55"), flaeche("hr", (0, 30, 30), (0, 40, 8), 9000, 14, "#8fb8ff"),
             punkt("kabelglut", (-.75, -33.6, .25), 5, ORANGE, .2), punkt("dosenglut", (1.02, -.75, .35), 5, ORANGE, .1)]
    kraft = [x.data.energy for x in licht]
    # Schwaches blaues Restlicht, damit man im Dunkeln noch Viktors Umriss sieht
    T = c.t
    aus = c.wort(e3, "Feierabend") + .62
    vk = V((0, -.12, 1.24))
    hand_am_stecker = c.wort(e3, "Dann") - .45
    beine = dict(huefte=(0, 0, -.27), fussl=(.13, .40, 0), fussr=(.15, .34, 0), knie=.18)

    def folge(u):
        """Punkt auf dem Kabelweg, u von 0 bis 1."""
        p = [V(q) for q in pfad[2:]]
        x = klemme(u) * (len(p) - 1)
        j = min(int(x), len(p) - 2)
        f = x - j
        p0, p1, p2, p3 = p[max(0, j - 1)], p[j], p[j + 1], p[min(len(p) - 1, j + 2)]
        return .5 * ((2 * p1) + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)

    def stelle(b, t):
        e, x = c.nr(t), t - T(c.nr(t))
        tot = t > aus
        s = t - aus
        an = 1 if not tot else spur(s, (0, 1), (.03, .1), (.07, .7), (.10, .0))
        puls = 1 + .25 * math.sin(t * 7)
        B.wert(glut.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, 1.15 * an * puls)
        B.wert(fm.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, .85 * an)
        B.wert(tm.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, 1.7 * an)
        for q, (l_, k0) in enumerate(zip(licht, kraft)):
            B.wert(l_.data, "energy", b, k0 * (an * (.45 if e == e2 and q in (0, 1) else 1) if q != 2 else mische(3.4, 1, an)))
        B.wert(w.node_tree, 'nodes["Background"].inputs[1].default_value', b, mische(.16, .4, an))
        # Riesen im Hintergrund: ohne Strom sacken sie zusammen
        schlaff = sanft(s / .5) if tot else 0
        for wer, sv in ((a, -1), (k, 1)):
            u = (t * 1.1 + (.5 if sv > 0 else 0)) % 1
            hieb = spur(u, (0, 0), (.3, -.3), (.46, 1, rein), (1, 0)) * (1 - schlaff)
            wer.stelle(b, t, dict(hl=(.14, .42 + .34 * hieb - .3 * schlaff, 1.2 - .75 * schlaff), hr=(.16, .38 - .3 * schlaff, 1.24 - .78 * schlaff), beug=.14 + .55 * schlaff, nick=.6 * schlaff, auge=mische(1, .06, schlaff), mund=1 - schlaff, huefte=(0, 0, -.05 - .12 * schlaff), dreh=-.4 * hieb), (sv * 2.3 + (-15 if False else 0), 6.6, 0, 90 if sv < 0 else -90) if False else (sv * 1.75 - 7.6, 9.0, 0, 90 if sv < 0 else -90))
            B.wert(wer.hell.node_tree, 'nodes["Principled BSDF"].inputs[28].default_value', b, 9 * (1 - schlaff))
        # Nico: liegt auf dem Bauch, stützt sich auf. Ab dem Werk steht er neben dem Sessel.
        if e == e0:
            auf = sanft((x - .15) / .55)
            q = pose(H["haengt"], M["verwirrt"], M["besorgt"], hl=(.24, .22, 1.62), hr=(.22, .24, 1.60), fl=(0, .2, 1), fr=(0, .2, 1), pl=(0, 1, 0), pr=(0, 1, 0), el=(1, .1, -.2), er=(1, .1, -.2), nick=mische(-.35, -.95, auf), beug=-.10 - .12 * auf, fussl=(.12, -.10, .05), fussr=(.14, .02, .02), griff_l=.2, griff_r=.2)
            W = Matrix.Translation((.35, -33.35, .125)) @ Matrix.Rotation(R(-14), 4, "Z") @ Matrix.Rotation(R(84), 4, "X") @ Matrix.Translation((0, 0, -1.0))
            n.stelle(b, t, spreche(c, "nico", t, q), W)
        else:
            q = posenspur(t, (0, pose(H["haengt"], M["geschockt"])), (T(e2) + .02, pose(H["fragen"], M["besorgt"], beug=.08), .22, feder), (c.wort(e2, "keine") - .1, pose(H["fragen"], M["verwirrt"], hl=(.34, .40, 1.10), hr=(.34, .40, 1.10)), .2), (T(e3) + .1, pose(H["haengt"], M["besorgt"]), .3))
            n.stelle(b, t, spreche(c, "nico", t, q), (-1.45, -.75, 0, 52), vk if t < hand_am_stecker + .3 else V((.63, -.3, .75)))
        # Viktor: trinkt, sagt es, greift zum Stecker
        satz = c.wort(e1, "Alle")
        trink = spur(t, (satz - .75, 1), (satz - .15, 0)) if t < T(e3) else spur(s, (.55, 0), (1.05, 1))
        zug = spur(t, (hand_am_stecker, 0), (hand_am_stecker + .45, 1), (aus - .16, 1), (aus + .02, 2, rein), (aus + .4, 1.9))
        hub = klemme(zug - 1)
        st_ort = ende + V((-.03, -.05, .235)) * hub
        q = posenspur(t, (0, pose(SITZT, H["tasse_ruhe"], M["gelangweilt"], hr=(.17, .33, .76))), (c.wort(e1, "Ich") - .25, pose(SITZT, H["tasse_ruhe"], M["spott"], hr=(.17, .33, .76), kopf_kipp=-.08), .3), (T(e2) + .1, pose(SITZT, H["tasse_ruhe"], M["gelangweilt"], hr=(.17, .33, .76)), .3),
                      (c.wort(e3, "Feierabend") - .15, pose(SITZT, H["tasse_ruhe"], M["spott"], hr=(.17, .33, .76)), .25))
        if trink > 0:
            q = blende(q, pose(SITZT, H["tasse_trinken"], M["gelangweilt"], hr=(.115, .285, 1.02), nick=-.08), trink)
        if zug > 0:
            lok = Matrix.Rotation(R(-vo[3]), 4, "Z") @ (st_ort + V((-.012, .086, .122)))
            q = blende(q, dict(q, hl=(lok.x, -lok.y, lok.z), fl=(.10, 1, -.16), pl=(0, -.16, -1), griff_l=.62, kipp=.05, dreh=.06, el=(1, -.5, .1)), sanft(min(1, zug)))
        blick = (K.von if hasattr(K, "von") else V((0, -4, 1.4))) if e != e2 and not (e == e3 and t < c.wort(e3, "Dann") - .05) else V((-1.45, -.75, 1.45))
        teile = v.stelle(b, t, spreche(c, "viktor", t, q), vo, blick)
        tasse_an_hand(B, b, tas, teile, trink * .5)
        # Stecker und bewegliches Kabelstück als Kette zwischen Kabelende und Stecker
        B.setze(st, b, Matrix.Translation(st_ort) @ Matrix.Rotation(R(-14) * hub, 4, "Y") @ Matrix.Rotation(R(-10) * hub, 4, "X"))
        p0, p3 = V(pfad[-1]), st_ort + V((.125, 0, .045 + .03 * hub))
        p1, p2 = p0 + V((-.06, .22, .02)), p3 + V((.20, 0, -.02))
        kette = [p0 * (1 - u) ** 3 + p1 * 3 * u * (1 - u) ** 2 + p2 * 3 * u * u * (1 - u) + p3 * u ** 3 for u in np.linspace(0, 1, 17)]
        for o, g, h in zip(glieder, kette, kette[1:]):
            d = h - g
            B.setze(o, b, Matrix.Translation(g) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length / .10, 1)))
        # Kamera
        L = c.dauer(e)
        if e == e0:
            K.stelle(b, t, mische(V((.62, -35.9, .52)), V((.50, -35.55, .56)), sanft(x / L)), (.12, -33.9, .40), 40, 2.4, (.05, -34.15, .45))
        elif e == e1:
            flug = satz - .20 - T(e1)
            u = sanft(x / flug)
            if x < flug:
                p, vorn = folge(u * .93), folge(min(1, u * .93 + .13))
                ziel, zziel = V((-.35, -3.7, 1.42)), V((.12, 0, 1.12))
                m = sanft((u - .72) / .28)
                K.stelle(b, t, mische(p + V((0, -.7, .42)), ziel, m), mische(vorn + V((0, .6, .25)), zziel, m), mische(20, 44, m), mische(5.6, 3.2, m), mische(vorn, vk, m), rolle=.16 * math.sin(u * 9) * (1 - m), hand=.4)
            else:
                g = sanft((t - c.wort(e1, "Ich") + .25) / 1.2)
                K.stelle(b, t, mische(V((-.35, -3.7, 1.42)), V((-.10, -4.5, .78)), g), mische(V((.12, 0, 1.12)), V((.10, 0, 1.95)), g), mische(44, 27, g), 4.5, vk)
        elif e == e2:
            K.stelle(b, t, mische(V((.55, -3.3, 1.42)), V((.35, -3.1, 1.44)), sanft(x / L)), (-1.28, -.75, 1.24), 52, 2.4, (-1.45, -.8, 1.45))
        else:
            nahe = sanft((t - hand_am_stecker - .1) / .5) * (1 - sanft((t - aus - .12) / .5) * .4)
            K.stelle(b, t, mische(V((.15, -3.7, 1.35)), V((.44, -3.0, 1.16)), nahe), mische(V((.05, 0, 1.12)), V((.29, -.1, .93)), nahe), mische(47, 50, nahe), 3.6, vk, beben=.03 * math.exp(-max(0, s) * 7) * tot)
    return stelle


# Welche Kulisse zu welchen Bildern gehört. Jeder Block wird einzeln gerendert.
BLOECKE = [("arena", arena, ["faust", "loge", "duo", "duo_viktor"]), ("amerika", amerika, ["amerika", "spalt"]), ("geld", geld, ["geld_nico", "tuerme", "wofuer"]), ("strom", strom, ["haeuser"]),
           ("jobs", jobs, ["buero", "falltuer", "glueck"]), ("werk", werk, ["boden", "werk", "werk_nico", "stecker"])]
