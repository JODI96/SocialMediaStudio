"""Die Bilder des Films "Warum klaut der meine Nachricht?" (Verschlüsselung als Smoothie).

Drei Kulissen: Küche mit Riesenmixer, Kühlhalle voller Smoothies, Labor mit dem goldenen Quantencomputer.
c.t(nr) Beginn, c.wort(nr, "Wort") Zeitpunkt eines Wortes, c.mund(wer, t) Lippen. t zählt ab Beginn des Films.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from figuren import HAENDE as H, MIENE as M, SITZT, Mensch, Roboter, blende, pose, posenspur
from szenen import sessel, spreche, tasse, tasse_an_hand
from welt import *

R = math.radians
ROSA, BLAU = "#ff3f86", "#2f7dff"
WEG = 1e-4  # so klein, dass man es nicht sieht


# ---------- Dieb ----------
class Dieb(Mensch):
    """Trenchcoat, Hut, Schnauz. alt = nach zehn Jahren Warten mit Bart bis zum Boden."""

    def _haare(self, viktor):  # unter dem Hut schaut nur hinten etwas Haar hervor
        f = "#e9e6df" if self.alt else "#1d140e"
        self.teil("haar", kugel("h", .160, .148, .165, 36, 22), stoff("diebhaar" + f, f, .85, korn=.25, korngroesse=60), "kopf", lage((0, .040, .004)))

    def __init__(self, name, B, gross=1.0, einfach=False, alt=False):
        self.alt = alt
        super().__init__(name, dict(haut="#dba385", ober="#b98a4c", hose="#26262c", schuh="#15110d"), B, gross, einfach)
        n = 28 if einfach else 48
        band, filz, guertel = stoff("hutband", "#1a1512", .6), stoff("filz", "#5b4128", .85, korn=.2, korngroesse=70), stoff("guertel", "#4a2d17", .5, lack=.2)
        hut = lage((0, .008, .012), (R(-9), 0, 0))
        self.teil("krempe", loft("kr", [(.098, .15, .155), (.099, .262, .282), (.105, .268, .288), (.112, .260, .280), (.120, .15, .155)], n), filz, "kopf", hut)
        self.teil("krone", loft("ko", [(.10, .172, .177), (.13, .171, .176), (.21, .158, .166), (.262, .138, .150), (.280, .115, .130), (.283, .06, .10), (.272, .02, .05)], n), filz, "kopf", hut)
        self.teil("hutband", loft("hb", [(.113, .15, .15), (.114, .176, .181), (.150, .174, .179), (.151, .15, .15)], n), band, "kopf", hut)
        # Mantel: Schoss, Gürtel, aufgestellter Kragen
        self.teil("schoss", loft("sch", [(-.255, .05, .05), (-.25, .232, .215, 2.3), (-.24, .240, .222, 2.3), (-.12, .212, .182, 2.3), (0, .183, .146, 2.3), (.09, .168, .127, 2.3), (.095, .10, .08)], n), self.ober, "rumpf", lage())
        self.teil("guertel", loft("g", [(.050, .12, .1), (.052, .180, .138, 2.3), (.092, .177, .135, 2.3), (.094, .12, .1)], n), guertel, "rumpf", lage())
        self.teil("schnalle", kiste("s", .055, .014, .052, .008), stoff("messing", "#c98f35", .28, metall=1), "rumpf", lage((0, -.139, .072)))
        self.teil("kragen", loft("k", [(.42, .10, .08), (.43, .152, .108), (.48, .128, .112), (.555, .150, .142), (.560, .144, .136), (.50, .10, .09)], n), self.ober, "rumpf", lage())
        if not einfach:
            hell = stoff("mantelhell", "#cda061", .74, korn=.16, korngroesse=70)
            for v in (1, -1):
                p = [(.050, .455), (.125, .44), (.120, .33), (.012, .19), (.004, .21)]
                self._aufkleber(f"revers{v}", [(v * x, z) for x, z in (p if v == 1 else reversed(p))], hell, .003, .009)
                for z in (.24, .16):
                    self.teil(f"knopf{v}{z}", kugel("k", .013, .007, .013, 14, 8), band, "rumpf", lage((v * .062, self._vorn(v * .062, z) - .005, z)))
            weiss = stoff("bartweiss", "#e9e6df", .85, korn=.3, korngroesse=60)
            haar = weiss if alt else stoff("diebhaar", "#1d140e", .8)
            if alt:
                bpy.data.materials["braue" + name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = farbe("#e9e6df")
            # Schnauz aus zwei geschwungenen Hälften
            for v in (1, -1):
                t = [(kugel("s", .0150 * (1 - .72 * u) * (1.6 if alt else 1), .010, .0125 * (1 - .66 * u) * (1.6 if alt else 1), 12, 8), lage((v * (.004 + u * (.078 if alt else .072)), -.170 + .040 * u * u, -.046 - .014 * math.sin(u * 3) + .046 * u ** 3))) for u in np.linspace(0, 1, 13)]
                o = verschmelze(f"{name}schnauz{v}", t, haar, .003, 4)
                o.parent = self.teile["kopf"]
            if alt:
                straehnen = []
                for j in range(-4, 5):  # neun Strähnen, oben so breit wie das Kinn, unten ein Zipfel auf dem Boden
                    for u in np.linspace(0, 1, 46):
                        breit = mische(.030, .038, math.sin(min(1, u * 2.2) * math.pi / 2)) * (1 - .78 * max(0, u - .35) / .65)
                        straehnen.append((kugel("b", .024 * (1 - .35 * u), .024 * (1 - .35 * u), .030, 10, 7), lage((j * breit + .014 * math.sin(u * 9 + j * 1.3) + .03 * math.sin(u * 3.2), -.10 * math.sin(min(1, u * 5) * math.pi / 2) - .015 * math.cos(j * .4) - .045 * u - .9 * max(0, u - .93), .045 * (1 - (j / 4) ** 2) * -(1 - u) + .040 * (j / 4) ** 2 - u * 1.20))))
                self.bart = verschmelze(name + "bart", straehnen, weiss, .009, 3)

    def stelle(self, b, t, p, wo, blick=None):
        e = super().stelle(b, t, p, wo, blick)
        if self.alt:
            k = e["kopf"]
            vorn = e["rumpf"].to_3x3() @ V((0, -1, 0))
            w = math.atan2(vorn.x, -vorn.y)
            self.bahn.setze(self.bart, b, Matrix.Translation(k @ V((0, -.105, -.105))) @ Matrix.Rotation(w + .03 * math.sin(t * 1.7), 4, "Z") @ Matrix.Rotation(.015 * math.sin(t * 1.3), 4, "Y"))
        return e


def blicke(t, *punkte):
    """Blickziel über die Zeit: (Zeit, Punkt), ... Der Kopf dreht sich in 0.22 s hin, statt zu springen."""
    p = V(punkte[0][1])
    for z, q in punkte[1:]:
        p = p.lerp(V(q), sanft((t - z) / .22))
    return p


def renn(t, f=1.9, weit=.21, heb=.12):
    """Schnelles Tippeln."""
    a = 2 * math.pi * f * t
    return dict(fussl=(.085, weit * math.sin(a), heb * max(0, math.cos(a))), fussr=(.085, -weit * math.sin(a), heb * max(0, -math.cos(a))), huefte=(0, 0, .018 * abs(math.cos(a)) - .03), dreh=.10 * math.sin(a), beug=.10, knie=.06)


TRAGEN = dict(hl=(.165, .335, .98), hr=(.165, .335, .98), fl=(-.1, 1, .15), fr=(-.1, 1, .15), pl=(-1, 0, 0), pr=(-1, 0, 0), griff_l=.12, griff_r=.12, el=(1, -.3, -.6), er=(1, -.3, -.6))


# ---------- Requisiten ----------
def glasstoff():
    if "becherglas" in bpy.data.materials:
        return bpy.data.materials["becherglas"]
    m = stoff("becherglas", "#dff4ff", .05, glas=True, lack=1)
    m.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .16
    return m


def schloss(name, eltern=None, gross=1.0):
    """Kleines goldenes Vorhängeschloss: das Zeichen für verschlüsselt."""
    w = leer(name, eltern=eltern)
    gold = stoff("schlossgold", "#ffbe2e", .28, metall=.75, lack=.6)
    o = objekt(name + "k", kiste("s", .115, .045, .092, .016, 4), gold, w, (0, 0, 0))
    b = rohr(name + "b", [(-.034, 0, .03), (-.034, 0, .078), (-.024, 0, .104), (0, 0, .112), (.024, 0, .104), (.034, 0, .078), (.034, 0, .03)], .0095, stoff("schlossbuegel", "#e9edf2", .2, metall=1), w)
    objekt(name + "l", kugel("l", .013, .005, .013, 14, 8), stoff("schlossloch", "#1a1206", .7), w, (0, -.0225, .006))
    objekt(name + "m", kiste("l", .009, .006, .030, .002), stoff("schlossloch", "#1a1206", .7), w, (0, -.0225, -.012))
    for x in (w,):
        x.scale = (gross,) * 3
    return w


def becher(name, hexwert=ROSA, mit_schloss=True, glut=.18, halm=True):
    """Grosser Smoothie-Becher, 46 cm hoch. Nullpunkt unten in der Mitte."""
    w = leer(name)
    objekt(name + "s", loft("s", [(.018, .02, .02), (.02, .088, .088), (.05, .094, .094), (.36, .130, .130), (.372, .128, .128), (.380, .115, .115), (.383, .03, .03)], 40), stoff("saft" + hexwert, hexwert, .32, glut=glut, lack=.5), w)
    objekt(name + "g", loft("g", [(0, .05, .05), (.002, .098, .098), (.012, .102, .102), (.44, .148, .148), (.458, .150, .150), (.462, .146, .146), (.455, .142, .142)], 48), glasstoff(), w)
    objekt(name + "f", loft("f", [(0, .03, .03), (.001, .096, .096), (.012, .099, .099), (.016, .09, .09)], 40), stoff("becherfuss", "#eaf6ff", .1, lack=1), w)
    if halm:
        weiss = stoff("halm", "#fff6ea", .5)
        rohr(name + "h", [(.03, .02, .10), (.085, .03, .42), (.112, .035, .56), (.17, .038, .60)], .0125, weiss, w)
    if mit_schloss:
        s = schloss(name + "schl", w)
        s.location = (0, -.150, .20)
        s.rotation_quaternion = Matrix.Rotation(R(-7), 3, "X").to_quaternion()
    return w


def banane(name, gross=1.0):
    t = []
    for u in np.linspace(-1, 1, 25):
        a = u * R(58)
        r = .062 * (1 - abs(u) ** 5 * .72)
        t.append((kugel("b", r, r * .94, r, 16, 10), lage((.30 * math.sin(a), 0, -.30 * math.cos(a) + .24))))
    o = verschmelze(name, t, stoff("banane", "#ffcf1f", .45, korn=.04, korngroesse=20), .008, 3)
    spitze = stoff("bananespitze", "#4a2f12", .8)
    for u in (-1, 1):
        a = u * R(63)
        objekt(name + "sp", kapsel("s", .05 if u > 0 else .012, .020, .017, 12, 5), spitze, o, (.30 * math.sin(a), 0, -.30 * math.cos(a) + .24)).rotation_quaternion = Matrix.Rotation(R(-58 - 90 if u > 0 else 58 + 90) * 1, 3, "Y").to_quaternion()
    w = leer(name + "w")
    o.parent = w
    o.scale = (gross,) * 3
    return w


def erdbeere(name, gross=1.0):
    w = leer(name)
    o = objekt(name + "e", loft("e", [(-.13, .01, .01), (-.12, .032, .032), (-.06, .078, .078), (.0, .102, .102), (.05, .098, .098), (.075, .06, .06), (.08, .01, .01)], 28), stoff("erdbeere", "#e3182d", .3, lack=.5, korn=.25, korngroesse=26), w)
    o.scale = (gross,) * 3
    for i in range(6):
        a = i * math.pi / 3
        k = objekt(name + "b", kugel("b", .052, .020, .009, 12, 8), stoff("blatt", "#3fa045", .6), o, (.045 * math.cos(a), .045 * math.sin(a), .080))
        k.rotation_quaternion = (Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(R(14), 3, "Y")).to_quaternion()
    return w


def brief(name):
    """Geschlossener Umschlag, 56 cm breit. Vorderseite zeigt nach -Y."""
    w = leer(name)
    papier, falz, rot = stoff("papier", "#fff3d6", .7, glut=.12), stoff("falz", "#d9bd86", .8), stoff("siegel", "#d3182b", .35, lack=.6)
    objekt(name + "p", kiste("b", .56, .035, .38, .014, 3), papier, w)
    objekt(name + "d", netz("d", [(-.265, -.0195, .172), (.265, -.0195, .172), (0, -.0195, -.035)], [(0, 2, 1)]), falz, w, glatt=False)
    objekt(name + "d2", netz("d", [(-.245, -.0215, .173), (.245, -.0215, .173), (0, -.0215, -.018)], [(0, 2, 1)]), papier, w, glatt=False)
    objekt(name + "s", kugel("s", .040, .014, .040, 24, 10), rot, w, (0, -.024, -.018))
    return w


def telefon(name, art="chat"):
    """Riesenhandy, 2 m hoch. Bildschirm zeigt nach -Y."""
    w = leer(name)
    objekt(name + "k", kiste("k", 1.04, .10, 2.04, .13, 7), stoff("handyrand", "#1b1f27", .25, metall=.8, lack=.5), w)
    objekt(name + "s", kiste("s", .94, .02, 1.92, .085, 6), stoff("handyschirm" + art, "#0d2b3a" if art == "chat" else "#f2f5fb", .35, glut=.55, glutfarbe="#12384c" if art == "chat" else "#e8eefb"), w, (0, -.046, 0))
    objekt(name + "n", kiste("n", .26, .012, .05, .02, 4), stoff("handyrand", "#1b1f27"), w, (0, -.060, .88))
    y = -.064
    if art == "chat":
        for x, z, b, h, f in ((-.14, .58, .50, .17, "#2c4b5c"), (.16, .34, .46, .13, "#1fae6b"), (-.18, .12, .40, .13, "#2c4b5c")):
            objekt(name + "b", kiste("b", b, .02, h, .05, 4), stoff("blase" + f, f, .5, glut=.6), w, (x, y, z))
            for i in range(2 if h > .15 else 1):
                objekt(name + "l", kiste("l", b * (.72 - .22 * i), .008, .020, .008, 2), stoff("blasentext", "#e8f4f8", .6, glut=.9), w, (x - b * .06 * i, y - .012, z + (.035 - .06 * i if h > .15 else 0)))
        objekt(name + "f", kiste("f", .80, .02, .15, .06, 4), stoff("eingabe", "#17394a", .5, glut=.5), w, (0, y, -.76))
        objekt(name + "g", kugel("g", .062, .016, .062, 28, 12), stoff("senden", "#1fdc84", .4, glut=1.4), w, (.33, y - .012, -.76))
    else:
        dunkel, gruen, grau = stoff("utext", "#121a2a", .6), stoff("uknopf", "#15b866", .4, glut=.7), stoff("uknopf2", "#c9d1e0", .5, glut=.25)
        kreis = objekt(name + "r", kugel("r", .19, .018, .19, 40, 12), stoff("ukreis", BLAU, .4, glut=.9), w, (0, y, .42))
        weiss = stoff("uweiss", "#ffffff", .5, glut=1.2)
        rohr(name + "pf", [(0, y - .024, .33), (0, y - .024, .50)], .020, weiss, w, False)
        rohr(name + "pf2", [(-.075, y - .024, .435), (0, y - .024, .512), (.075, y - .024, .435)], .020, weiss, w, False)
        schrift(name + "t1", "Update bereit", .118, dunkel, (0, y + .008, .06), eltern=w, tief=.004)
        objekt(name + "k1", kiste("k", .76, .03, .20, .08, 5), gruen, w, (0, y, -.30))
        schrift(name + "t2", "INSTALLIEREN", .088, weiss, (0, y - .018, -.30), eltern=w, tief=.003)
        objekt(name + "k2", kiste("k", .76, .03, .20, .08, 5), grau, w, (0, y, -.60))
        schrift(name + "t3", "SPÄTER", .088, dunkel, (0, y - .018, -.60), eltern=w, tief=.003)
    return w


class Mixer:
    """Riesenmixer: Sockel .75 m, Krug 1.45 m hoch. fuell 0..1, dreh in Radiant."""
    BODEN, HOCH = .86, 1.40

    def __init__(self, ort, B, hexwert=ROSA):
        self.ort, self.B = V(ort), B
        creme, chrom, dunkel = stoff("mixcreme", "#f3e3c0", .35, lack=.6), stoff("mixchrom", "#c9d2d8", .16, metall=1), stoff("mixdunkel", "#20262c", .4)
        x, y = ort[:2]
        objekt("mxs", loft("s", [(0, .60, .60, 3), (.02, .66, .66, 3), (.10, .67, .67, 3), (.50, .56, .56, 2.6), (.68, .47, .47), (.72, .42, .42)], 56), creme, ort=(x, y, 0))
        objekt("mxr", loft("r", [(.70, .3, .3), (.705, .455, .455), (.80, .470, .470), (.84, .44, .44), (.85, .3, .3)], 56), chrom, ort=(x, y, 0))
        self.knopf = objekt("mxk", loft("k", [(0, .13, .13), (.02, .135, .135), (.06, .115, .115), (.065, .02, .02)], 36), chrom)
        self.zeiger = objekt("mxz", kiste("z", .022, .075, .02, .006), stoff("mixrot", "#e0231f", .4, glut=.6), self.knopf, (0, .055, .064))
        for i, h in enumerate(("#37d67a", "#ffb52e", "#ff4336")):
            objekt("mxl", kugel("l", .030, .018, .030, 18, 10), stoff("mixlampe" + h, h, .4, glut=2.0), ort=(x + (i - 1) * .13 + .0, y - .615, .52))
        krug = [(self.BODEN - .02, .30, .30), (self.BODEN, .40, .40, 2.4), (self.BODEN + .10, .44, .44, 2.4), (self.BODEN + self.HOCH, .58, .58, 2.4), (self.BODEN + self.HOCH + .02, .595, .595, 2.4), (self.BODEN + self.HOCH + .03, .585, .585, 2.4), (self.BODEN + self.HOCH + .01, .565, .565, 2.4)]
        m = loft("krug", krug, 64)
        bm = bmesh.new()  # oben offen
        bm.from_mesh(m)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES_ONLY")
        bm.to_mesh(m)
        bm.free()
        objekt("mxkrug", m, glasstoff(), ort=(x, y, 0))
        rohr("mxgriff", [(x - .50, y, 2.06), (x - .84, y, 2.04), (x - .90, y, 1.62), (x - .80, y, 1.22), (x - .42, y, 1.14)], .055, creme)
        for i in range(5):
            z = self.BODEN + .28 + i * .22
            objekt("mxstrich", kiste("s", .13 if i % 2 else .20, .012, .016, .003), stoff("mixstrich", "#ffffff", .5, glut=.6), ort=(x - .22, y - .448 - .10 * (z - self.BODEN) / self.HOCH, z))
        self.messer = leer("messer", (x, y, self.BODEN + .10))
        for k in range(4):
            q = objekt("mm", kiste("m", .30, .06, .014, .006), chrom, self.messer, glatt=False)
            q.matrix_local = Matrix.Rotation(k * math.pi / 2, 4, "Z") @ lage((.17, 0, .02 + .03 * (k % 2)), (0, R(-14 if k % 2 else 10), 0))
        # Saft mit Trichter in der Mitte und Schlieren, die mitdrehen
        nr, n = 14, 64
        p = [(0, 0, 0)]
        self.saft = objekt("mxsaft", loft("saft", [(0, .30, .30, 2.4), (.01, .375, .375, 2.4), (.10, .415, .415, 2.4), (1.0, .513, .513, 2.4), (1.03, .48, .48, 2.3), (1.0, .36, .36), (.93, .20, .20), (.84, .07, .07), (.82, .01, .01)], 64), stoff("mixsaft", hexwert, .28, glut=.20, lack=.6))
        self.schlieren = leer("schlieren")
        for k in range(7):
            a0, z0 = k * 2 * math.pi / 7, .10 + .115 * k
            pkt = []
            for u in np.linspace(0, 1, 12):
                a, z = a0 + u * 2.1, z0 + .13 * u
                r = mische(.417, .512, klemme((z - .10) / .9)) + .002
                ca, sa = math.cos(a), math.sin(a)
                pkt.append((r * math.copysign(abs(ca) ** (2 / 2.4), ca), r * math.copysign(abs(sa) ** (2 / 2.4), sa), z))
            rohr("schl", pkt, .017 + .008 * (k % 3), stoff("schliere%d" % (k % 3), ("#ffc2d8", "#ffd84a", "#c51c5a")[k % 3], .4, glut=.25), self.schlieren)

    def stelle(self, b, t, fuell, dreh, ruettel=0.0, an=0.0):
        z = self.ort + V((rausche(t * 21, 5) * ruettel, rausche(t * 23, 6) * ruettel, 0))
        f = max(WEG, fuell)
        self.B.setze(self.saft, b, Matrix.Translation(z + V((0, 0, self.BODEN + .02))) @ Matrix.Diagonal((1 if f > .01 else WEG, 1 if f > .01 else WEG, f, 1)))
        self.B.setze(self.schlieren, b, Matrix.Translation(z + V((0, 0, self.BODEN + .02))) @ Matrix.Rotation(dreh, 4, "Z") @ Matrix.Diagonal((1 if f > .3 else WEG, 1 if f > .3 else WEG, f, 1)))
        self.B.setze(self.messer, b, Matrix.Translation(z + V((0, 0, self.BODEN + .10))) @ Matrix.Rotation(dreh * 2.3, 4, "Z"))
        self.B.setze(self.knopf, b, Matrix.Translation(self.ort + V((0, -.625, .29))) @ Matrix.Rotation(R(80), 4, "X") @ Matrix.Rotation(R(mische(50, -60, an)), 4, "Z"))


def maschine(ort, B, name="q"):
    """Der Quantencomputer: goldener Kronleuchter, wie die echten. Gibt Wurzel und Lampenstoff zurück."""
    w = leer(name + "wurzel", ort)
    gold, kupfer, stahl = stoff("qgold", "#ffb840", .26, metall=.82, glut=.10), stoff("qkupfer", "#e07a3c", .28, metall=1), stoff("qstahl", "#dfe6ee", .2, metall=1)
    lampe = bpy.data.materials.new(name + "lampe")
    lampe.use_nodes = True
    lb = lampe.node_tree.nodes["Principled BSDF"]
    lb.inputs["Base Color"].default_value, lb.inputs["Emission Color"].default_value = farbe("#0a1a20"), farbe("#59e6ff")
    stufen = [(3.55, 1.10), (2.95, .95), (2.42, .80), (1.96, .64), (1.58, .48)]
    for i, (z, r) in enumerate(stufen):
        objekt(name + "p", loft("p", [(-.035, r * .9, r * .9), (-.03, r, r), (.03, r, r), (.035, r * .9, r * .9)], 72), gold, w, (0, 0, z))
        objekt(name + "pr", loft("p", [(-.012, r, r), (-.01, r + .012, r + .012), (.01, r + .012, r + .012), (.012, r, r)], 72), lampe, w, (0, 0, z))
        if i + 1 < len(stufen):
            z2, r2 = stufen[i + 1]
            for k in range(6):
                a = k * math.pi / 3 + .3 * i
                objekt(name + "s", kapsel("s", z - z2, .022, .022, 14, 4), stahl if k % 2 else gold, w, (r2 * .86 * math.cos(a), r2 * .86 * math.sin(a), z))
            for k in range(8):  # feine Koaxkabel mit Schlaufe
                a = k * math.pi / 4 + .2
                ra = r2 * .60
                rohr(name + "k", [(ra * math.cos(a), ra * math.sin(a), z), (ra * 1.05 * math.cos(a), ra * 1.05 * math.sin(a), mische(z, z2, .3)), (ra * 1.45 * math.cos(a + .25), ra * 1.45 * math.sin(a + .25), mische(z, z2, .5)), (ra * 1.05 * math.cos(a), ra * 1.05 * math.sin(a), mische(z, z2, .7)), (ra * math.cos(a), ra * math.sin(a), z2)], .012, kupfer, w)
    objekt(name + "topf", loft("t", [(0, .05, .05), (.01, .22, .22), (.34, .24, .24), (.36, .20, .20), (.365, .02, .02)], 48), gold, w, (0, 0, 1.20))
    objekt(name + "ring", loft("t", [(0, .24, .24), (.005, .252, .252), (.05, .252, .252), (.055, .24, .24)], 48), lampe, w, (0, 0, 1.34))
    objekt(name + "haupt", kapsel("h", 3.2, .16, .16), stahl, w, (0, 0, 6.7))
    halm = rohr(name + "halm", [(0, 0, 1.24), (0, 0, 1.0), (.10, -.02, .80), (.06, -.01, .55), (.03, 0, .24)], .022, stoff("qhalm", "#f4f8ff", .3, lack=.6), w)
    return w, lampe


HALMWEG = [V((.03, 0, .24)), V((.06, -.01, .52)), V((.085, -.018, .78)), V((.02, -.004, 1.0)), V((0, 0, 1.24))]


def lampen(B, m, b, kraft, hexwert=None):
    n = m.node_tree
    B.wert(n, 'nodes["Principled BSDF"].inputs[28].default_value', b, kraft)
    if hexwert:
        for i, x in enumerate(hexwert):
            B.wert(n, 'nodes["Principled BSDF"].inputs[27].default_value', b, x, i)


def nah_viktor(K, b, t, vo, u, scharf, mm=58, seite=1):
    """Halbnah auf Viktor im Sessel."""
    x, y = vo[:2]
    K.stelle(b, t, mische(V((x - .33 * seite, y - 2.55, 1.28)), V((x - .25 * seite, y - 2.05, 1.27)), sanft(u)), (x - .03, y, 1.10), mm, 2.4, scharf)


def nah_nico(K, b, t, no, u, scharf, mm=50, seite=1, hoch=0.0):
    x, y, z = no[:3]
    K.stelle(b, t, mische(V((x + 1.0 * seite, y - 3.3, z + 1.34 + hoch)), V((x + .82 * seite, y - 2.8, z + 1.40 + hoch)), sanft(u)), (x + .12 * seite, y, z + 1.20), mm, 2.8, scharf)


SITZ = dict(hr=(.17, .33, .76))


class Szene:
    """Kürzel, die jede Kulisse braucht."""

    def __init__(self, c, B, K):
        self.c, self.B, self.K = c, B, K

    def T(self, bild):
        return self.c.t(self.c.nummer(bild))

    def W(self, bild, wort):
        return self.c.wort(self.c.nummer(bild), wort)

    def L(self, bild):
        return self.c.dauer(self.c.nummer(bild))

    def bild(self, t):
        return self.c.e[self.c.nr(t)]["bild"]

    def viktor(self, vo):
        self.vo = vo
        self.v, self.tas = Mensch("Viktor", "viktor", self.B), tasse()
        sessel("sessel", (vo[0], vo[1], 0), vo[3])
        x, y = vo[:2]
        flaeche("vgesicht", (x - 2.0, y - 3.9, 2.9), (x - .1, y, 1.15), 165, 1.5, "#ffdcb0")
        flaeche("vkante", (x + 1.9, y + 1.9, 3.1), (x, y, 1.15), 260, 1.2, "#ff8b3a")
        self.vk = V((x - .02, y - .1, 1.22))

    def stelle_viktor(self, b, t, p, blick, trink=0.0):
        p = dict(p)
        if trink > 0:
            p = blende(p, pose(SITZT, H["tasse_trinken"], M["gelangweilt"], hr=(.115, .285, 1.02), nick=-.08), trink)
        teile = self.v.stelle(b, t, spreche(self.c, "viktor", t, p), self.vo, blick)
        tasse_an_hand(self.B, b, self.tas, teile, trink * .5)

    def kam(self):
        return self.K.von if hasattr(self.K, "von") else V((0, -8, 1.4))


def sitz(miene, **k):
    return pose(SITZT, H["tasse_ruhe"], M[miene], **{**SITZ, **k})


def an_hand(B, b, ding, teile, wo, dreh=0.0, gross=1.0, hoch=.74, vor=.345):
    """Becher zwischen beiden Händen vor der Brust."""
    W = teile["W"] if "W" in teile else None
    m = (teile["hand_l"].to_translation() + teile["hand_r"].to_translation()) / 2
    v = teile["rumpf"].to_3x3() @ V((0, -1, 0))
    w = math.atan2(v.x, -v.y)
    B.setze(ding, b, Matrix.Translation(m + V((math.sin(w) * .055, -math.cos(w) * .055, -.24 * gross))) @ Matrix.Rotation(w + dreh, 4, "Z") @ Matrix.Scale(gross, 4))


# ---------- 1. Küche ----------
def kueche(c, B, K, nr):
    S = Szene(c, B, K)
    T, W, L = S.T, S.W, S.L
    himmel("#28505a", "#0a1420", .5)
    hell, petrol = stoff("fliese1", "#efe2c4", .32, spiegel=.45), stoff("fliese2", "#1f6d70", .32, spiegel=.45)
    fl = kiste("f", .985, .985, .06, .012, 2)
    fl2 = fl.copy()
    fl.materials.append(hell), fl2.materials.append(petrol)
    objekt("unterboden", kiste("u", 40, 40, .05, 0), stoff("fuge", "#12363a", .8), ort=(0, 0, -.06))
    for x in range(-8, 9):
        for y in range(-11, 7):
            objekt("fliese", fl if (x + y) % 2 else fl2, ort=(x, y, -.03))
    wand, holz, weiss = stoff("kwand", "#2f8f8c", .7, korn=.05, korngroesse=4), stoff("kholz", "#a5673a", .5, korn=.12, korngroesse=12), stoff("kweiss", "#f5ead2", .4, lack=.4)
    objekt("wand", kiste("w", 20, .3, 7, 0), wand, ort=(0, 6.2, 3.5))
    for v in (1, -1):
        objekt("wands", kiste("w", .3, 20, 7, 0), wand, ort=(v * 5.6, -3.5, 3.5))
    # Fliesenspiegel und Küchenzeile
    for x in range(-9, 10):
        for z in range(3):
            objekt("kachel", kiste("k", .54, .05, .30, .02, 2), stoff("kachel%d" % ((x + z) % 2), ("#f1e3c1", "#e7d3a4")[(x + z) % 2], .25, lack=.6), ort=(x * .57 + (z % 2) * .285, 6.03, 1.42 + z * .325))
    objekt("zeile", kiste("z", 11, 1.0, 1.02, .03, 3, True), weiss, ort=(0, 5.45, 0))
    objekt("platte", kiste("p", 11.2, 1.12, .09, .03, 3), holz, ort=(0, 5.42, 1.07))
    for x in range(-5, 6):
        objekt("tuer", kiste("t", .92, .05, .80, .03, 3), stoff("ktuer", "#e8623a", .45, lack=.3), ort=(x * 1.0, 4.93, .52))
        objekt("griff", kapsel("g", .22, .016, .016, 12, 4), stoff("messing", "#c98f35", .28, metall=1), ort=(x * 1.0 + .34, 4.87, .63))
    z = np.random.default_rng(2)
    for h in (3.0, 4.0):
        for s in (-3.1, 3.1):
            objekt("bord", kiste("b", 2.7, .5, .08, .02), holz, ort=(s, 5.8, h))
            for i in range(7):
                f = ("#ffcf1f", "#e3182d", "#7bc043", "#ff8b2e", "#8e5bd0", "#f1e3c1")[int(z.integers(6))]
                g = z.uniform(.8, 1.15)
                objekt("dose", loft("d", [(0, .10, .10), (.01, .125, .125), (.34 * g, .125, .125), (.36 * g, .09, .09), (.42 * g, .09, .09), (.425 * g, .02, .02)], 24), stoff("dose" + f, f, .3, lack=.6), ort=(s - 1.1 + i * .365, 5.74, h + .04))
    # Fenster mit Mond
    objekt("fenster", kiste("f", 2.4, .08, 2.3, .05), stoff("fensternacht", "#16324f", .3, glut=.7, glutfarbe="#1d4a78"), ort=(0, 6.03, 3.75))
    objekt("mond", kugel("m", .34, .03, .34), stoff("mondk", "#fff1cf", .8, glut=2.2), ort=(.55, 5.97, 4.25))
    for a, bb, d, h in ((0, 3.75, .09, 2.4), (0, 3.75, 2.5, .09), (0, 4.93, 2.6, .12), (0, 2.57, 2.7, .14), (-1.22, 3.75, .12, 2.4), (1.22, 3.75, .12, 2.4)):
        objekt("rahmen", kiste("r", d, .14, h, .02), weiss, ort=(a, 5.94, bb))
    for x, y in ((-2.6, .6), (0, -.6), (2.6, .6), (-1.6, -5.2), (1.8, -5.4)):
        objekt("schirm", loft("s", [(0, .40, .40), (.02, .41, .41), (.22, .16, .16), (.30, .05, .05), (.31, .01, .01)], 40), stoff("kschirm", "#ffb52e", .4, lack=.4), ort=(x, y, 4.2))
        objekt("birne", kugel("b", .13), stoff("kbirne", "#fff0cf", .4, glut=9), ort=(x, y, 4.20))
        objekt("draht", kapsel("d", 3, .012, .012, 8, 3), stoff("mixdunkel", "#20262c", .4), ort=(x, y, 7.4))
        punkt("pl", (x, y, 3.95), 150, "#ffd29a", .25, schatten=False)  # Schatten kommen von den Flächenlichtern, hier kosten sie nur Zeit
    mx = V((.30, 2.2, 0))
    mix = Mixer(mx, B)
    flaeche("mixl", (-2.2, -1.6, 4.4), (.3, 2.2, 1.6), 420, 1.8, "#ffe6c4")
    flaeche("mixk", (2.8, 4.4, 3.8), (.3, 2.2, 1.7), 330, 1.4, "#74d6ff")
    flaeche("lauf", (-1.8, -6.6, 3.4), (0, -2.2, 1.2), 300, 2.2, "#ffe0bc")
    flaeche("laufk", (2.4, 1.0, 3.6), (0, -2.2, 1.2), 320, 1.4, "#ff9a4a")
    # Handy und Zutaten
    tel = telefon("handy")
    post, post2 = brief("brief"), None
    bananen, beeren = [banane(f"ban{i}", .95) for i in range(2)], [erdbeere(f"erd{i}", 1.25) for i in range(5)]
    tropfen = [objekt(f"tr{i}", kugel("t", .030 + .02 * (i % 3), n=16, k=10), stoff("saft" + ROSA, ROSA, .32, glut=.18, lack=.5)) for i in range(26)]
    # Tritt für Nico neben dem Mixer
    kist, leiste = stoff("kiste", "#c98a4a", .7, korn=.15, korngroesse=10), stoff("kisteh", "#a96c34", .7)
    for i, (dx, br) in enumerate(((1.10, .80), (1.06, .74), (.96, .62))):  # der wackligste Tritt der Welt
        objekt("tritt", kiste("t", br, .70, .47, .03, 3, True), kist, ort=(mx.x + dx, mx.y, i * .49)).rotation_quaternion = Matrix.Rotation(R((3, -4, 2)[i]), 3, "Z").to_quaternion()
        for h in (.07, .40):
            objekt("latte", kiste("l", br + .03, .73, .07, .015), leiste, ort=(mx.x + dx, mx.y, i * .49 + h)).rotation_quaternion = Matrix.Rotation(R((3, -4, 2)[i]), 3, "Z").to_quaternion()
    steht = (mx.x + .87, mx.y - .02, 1.46, 0)
    d, n = Dieb("Dieb", B), Mensch("Nico", "nico", B)
    S.viktor((1.15, -6.4, 0, 14))
    gl = becher("beute")
    klecks = objekt("klecks", kugel("k", .062, .050, .080, 24, 14), stoff("saft" + ROSA, ROSA, .32, glut=.18, lack=.5))
    no3 = (-.55, -6.1, 0, -4)
    smoothie, macht = W("mixer", "Smoothie"), W("mixer", "macht")
    raus_ = W("banane", "rausholen")
    viel = W("banane", "viel")

    def stelle(b, t):
        e = S.bild(t)
        x, u = t - T(e), (t - T(e)) / L(e)
        # --- Dieb rennt mit dem Becher davon, Nico hinterher ---
        lauf = t - T("klau")
        r = renn(t, 2.1)
        if e == "klau":
            wd = (mische(.26, .20, u), mische(-1.7, -4.2, u), 0, 4 * math.sin(t * 5))
            wn = (mische(-.50, -.46, u), mische(-.35, -2.75, u), 0, 6)
            bd, bn = S.kam(), V((wd[0], wd[1], 1.3)) if x > .9 else S.kam()
        else:
            q = klemme(x / 1.8)
            wd = (mische(1.9, -3.4, q), -3.5, 0, -88)
            wn = (mische(3.6, -2.0, q), -3.3, 0, -88)
            bd, bn = V((-6, -4, 1.3)), V((wd[0], -3.5, 1.3))
        pd = pose(M["spott"], TRAGEN, r, nick=-.02, laecheln=1.0, lid_l=.62, lid_r=.62, braue_l=.15, braue_r=.45, braue_dl=.30, braue_dr=.30)
        teile = d.stelle(b, t, pd, wd if e in ("klau", "lass") else (0, -60, 0, 0), bd)
        an_hand(B, b, gl, teile, wd)
        # --- Nico ---
        if e in ("klau", "lass"):
            pn = pose(M["geschockt"], renn(t + .2, 2.2, .23), hl=(.24, .46, 1.32 + .05 * math.sin(t * 13)), hr=(.24, .46, 1.30 + .05 * math.sin(t * 13 + 2)), fl=(0, 1, .3), fr=(0, 1, .3), pl=(0, 0, -1), pr=(0, 0, -1), griff_l=.1, griff_r=.1)
            wo, blick = wn, bn
        elif e == "heisst":
            pn = posenspur(t, (0, pose(M["geschockt"], beug=.10)), (T(e) + .05, pose(H["fragen"], M["verwirrt"], beug=.06), .25, feder))
            wo, blick = no3, S.vk
        elif e == "mixer":
            pn, wo, blick = pose(), (0, -60, 0, 0), None
        else:
            # Arm bis zum Ellbogen im Krug, dann kommt nur Matsch heraus
            tief = 1 - stufe(t, viel - .28, .34, raus)
            such = math.sin(t * 9) * .06
            arm = pose(M["besorgt"], hr=(.47 + such, .10 + .6 * such, .70), fr=(-.2, .1, -1), pr=(0, 1, 0), er=(.75, .1, 1), griff_r=.3, hl=(.30, .12, .80), kipp=-.16, schulter=.6, laecheln=-.3)
            matsch = pose(M["verwirrt"], hr=(.23, .38, 1.24), fr=(0, .25, 1), pr=(0, -1, -.1), er=(1, -.2, -.6), griff_r=.12, hl=(.30, .12, .80), kopf_kipp=.10)
            pn = blende(matsch, arm, tief)
            wo = steht
            blick = blicke(t, (0, (mx.x + .35, mx.y - .2, 2.0)), (viel - .22, (steht[0] - .20, mx.y - .8, 2.62)), (viel + .60, S.kam()))
        tn = n.stelle(b, t, spreche(c, "nico", t, pn), wo, blick)
        kl = e == "banane"
        B.setze(klecks, b, (tn["hand_r"] @ lage((0, 0, -.045))) if kl else lage((0, 0, -9), gross=WEG))
        # --- Viktor ---
        such_ = W("lass", "Sie")
        pv = posenspur(t, (0, sitz("gelangweilt")), (such_ - .15, sitz("arrogant", nick=-.03), .3), (T("heisst"), sitz("gelangweilt"), .3))
        tr = spur(t, (T("lass"), 1), (W("lass", "Lass") - .12, 0)) if t < T("heisst") else 0
        S.stelle_viktor(b, t, pv, blicke(t, (0, (-2.0, -9, 1.2)), (such_ - .25, S.kam())) if e == "lass" else S.kam(), tr)
        # --- Mixer, Handy, Zutaten ---
        los = smoothie - .10
        an = stufe(t, los, .25)
        dreh = 0 if t < los else (t - los) * 15 * min(1, (t - los) / .5)
        fuell = spur(t, (los + .10, 0), (los + .55, 1.20, raus))
        if e in ("klau", "lass", "heisst"):
            fuell, dreh, an = .62, t * 9, 1
        stopp = stufe(t, W("banane", "Die") - .15, .5)
        if e == "banane":
            tb = W("banane", "Die") - .15
            dreh = (min(t, tb) - los) * 15 + (0 if t < tb else 15 * .25 * (1 - math.exp(-(t - tb) * 3))) + .4 * math.sin(t * 3) * stopp
            an = 1 - stopp
        mix.stelle(b, t, fuell, dreh, .018 * an * (t > los or e in ("klau", "lass", "heisst")), an)
        sicht = e == "mixer"
        # Handy schwebt links über dem Mixer und spuckt den Brief aus
        stoss = math.exp(-max(0, t - macht) * 7) * (t > macht)
        B.setze(tel, b, lage((mx.x - .62 + rausche(t * .5, 3) * .03, mx.y + .75, 3.05 + .03 * math.sin(t * 2.2)), (R(-6), R(6) + stoss * .10, R(20)), 1.0 if sicht else WEG))
        s = (t - macht) / .62
        von, nach = V((mx.x - .55, mx.y + .45, 3.05)), V((mx.x - .02, mx.y - .16, 1.86))
        if not sicht or s < 0:
            B.setze(post, b, lage((0, 0, -9), gross=WEG))
        else:
            q = klemme(s)
            p = von.lerp(nach, q) + V((0, -.35 * math.sin(q * math.pi), 1.05 * math.sin(q * math.pi) * (1 - q * .35)))
            weg_ = 1 - stufe(t, los + .05, .30)
            wirbel = max(0, t - los) * 17
            B.setze(post, b, Matrix.Translation(V((mx.x, mx.y, 0))) @ Matrix.Rotation(wirbel, 4, "Z") @ Matrix.Translation(p - V((mx.x, mx.y, 0))) @ lage((0, 0, 0), (-.10 - .15 * q, q * (2 * math.pi + .22), .10), max(WEG, 1.12 * feder(klemme(s / .35)) * weg_)))
        for i, o in enumerate(bananen + beeren):
            a, rr = i * 2.4 + .6, (.14 if i < 2 else .22)
            zz = Mixer.BODEN + (.40 + .20 * i if i < 2 else .28 + .13 * (i - 2))
            wirbel = max(0, t - los) * (16 + i)
            g = (1 - stufe(t, los + .08 + .02 * i, .28)) if sicht else 0
            huepf = .10 * math.exp(-max(0, t - macht - .60) * 6) * abs(math.sin((t - macht - .60) * 14 + i)) * (t > macht + .60)
            B.setze(o, b, Matrix.Translation((mx.x, mx.y, zz + huepf)) @ Matrix.Rotation(a + wirbel, 4, "Z") @ lage((rr, 0, 0), (.5 + i, .4 * i, i), max(WEG, g)))
        for i, o in enumerate(tropfen):
            s = t - los - .12 - .012 * (i % 7)
            a = i * 2.399
            if e == "mixer" and 0 < s < 1.0:
                p = V((mx.x + math.cos(a) * (.15 + s * (.55 + .5 * (i % 4) / 4)), mx.y + math.sin(a) * (.15 + s * .7), 2.15 + s * (2.6 + (i % 5) * .35) - 4.9 * s * s))
                B.setze(o, b, lage(p, gross=1.1))
            elif e == "banane" and t > viel - .20 and i < 7:  # tropft von der Hand
                s = (t - viel + .20 + i * .23) % 1.0
                h = tn["hand_r"].to_translation()
                B.setze(o, b, lage(h + V((.02 * math.sin(i), -.01, -.05 - 4.9 * s * s)), gross=max(WEG, .55 * (1 - s * .5) * (t > viel - .2 + i * .1))))
            else:
                B.setze(o, b, lage((0, 0, -9), gross=WEG))
        # --- Kamera ---
        if e == "klau":
            K.stelle(b, t, mische(V((-.08, -5.1, 1.16)), V((-.02, -6.75, 1.12)), u), (mische(.06, .04, u), wd[1] + .2, mische(1.24, 1.20, u)), 36, 3.4, (wd[0], wd[1] - .1, 1.3), rolle=.02 * math.sin(t * 6), beben=.010)
        elif e == "lass":
            nah_viktor(K, b, t, S.vo, u, S.vk)
        elif e == "heisst":
            nah_nico(K, b, t, no3, u, (no3[0], no3[1], 1.45))
        elif e == "mixer":
            K.stelle(b, t, mische(V((-.55, -3.9, 2.25)), V((.02, -3.0, 1.95)), sanft(u)), mische(V((.02, 2.2, 2.45)), V((.26, 2.2, 1.90)), sanft((t - macht) / .8)), 35, 4.5, (mx.x, mx.y - .3, 2), beben=.022 * an * (t > los))
        else:
            w = sanft((t - W("banane", "Die") + .35) / .7)
            K.stelle(b, t, mische(V((.10, -2.6, 1.80)), V((.60, -2.3, 2.62)), w) + V((0, .25 * u, 0)), mische(V((.30, 2.2, 1.60)), V((.74, 2.2, 2.25)), w), mische(36, 38, w), 4.0, (mx.x + .6 * w, mx.y - .35, 2.2), beben=.014 * an)
    return stelle


# ---------- 2. Kühlhalle ----------
FARBEN = ("#ff3f86", "#ff8b2e", "#ffd12e", "#6fd14a", "#8e5bd0", "#35c4e8", "#e3182d")


def regal(samen):
    """Ein Regalstück, 4 m lang, 7 Böden, voller gefrorener Becher. Ein einziges Netz."""
    z = np.random.default_rng(samen)
    bm = bmesh.new()

    def dazu(m, mx, idx):
        n = len(bm.faces)
        m.transform(mx)
        bm.from_mesh(m)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]:
            f.material_index, f.smooth = idx, idx > 1
        bpy.data.meshes.remove(m)
    for x in (-1.96, 1.96):
        for y in (-.36, .36):
            dazu(kiste("p", .07, .07, 7.6, 0, 1, True), lage((x, y, 0)), 0)
    for h in range(7):
        dazu(kiste("b", 4.0, .84, .06, 0), lage((0, 0, .22 + h * 1.04)), 0)
        for k in range(9):
            if z.random() < .06:
                continue
            g = z.uniform(.92, 1.08)
            ort = (-1.74 + k * .435 + z.uniform(-.03, .03), z.uniform(-.16, -.08), .25 + h * 1.04)
            dazu(loft("s", [(0, .09, .09), (.01, .115, .115), (.52 * g, .155, .155), (.54 * g, .12, .12)], 14), lage(ort), 2 + int(z.integers(len(FARBEN))))
            dazu(loft("d", [(0, .10, .10), (.005, .168, .168), (.05, .168, .168), (.09, .08, .08), (.095, .01, .01)], 14), lage((ort[0], ort[1], ort[2] + .53 * g)), 1)
    m = bpy.data.meshes.new(f"regal{samen}")
    bm.to_mesh(m)
    bm.free()
    for x in [stoff("regalstahl", "#5c7690", .35, metall=.7), stoff("frost", "#e6f6ff", .55, glut=.12)] + [stoff("eis" + f, f, .35, glut=.55, lack=.4) for f in FARBEN]:
        m.materials.append(x)
    return m


def kuehlhalle(B, anfang=-26, ende=130):
    himmel("#5f9fc4", "#0a2036", .42)
    objekt("eisboden", kiste("b", 60, 260, .1, 0), stoff("eisboden", "#7fa9c4", .22, spiegel=.6), ort=(0, 60, -.05))
    for x in (-.9, .9):
        objekt("linie", kiste("l", .05, 260, .006, 0), stoff("eislinie", "#dff4ff", .5, glut=.5), ort=(x * 1.45, 60, .004))
    netze = [regal(i) for i in range(5)]
    for i, y in enumerate(np.arange(anfang, ende, 4.08)):
        for v in (1, -1):
            o = objekt("regal", netze[(i * 2 + (v > 0)) % 5], ort=(v * 2.65, y, 0), glatt=False)
            o.rotation_quaternion = Matrix.Rotation(R(-90 if v < 0 else 90), 3, "Z").to_quaternion() if False else Matrix.Rotation(R(90 if v < 0 else -90), 3, "Z").to_quaternion()
    for i, y in enumerate(np.arange(-24, 128, 6)):
        objekt("roehre", kiste("r", .22, 2.6, .08, .03), stoff("eisroehre", "#e8f8ff", .4, glut=7), ort=(0, y, 7.9))
        if y < 44:
            flaeche("rl", (0, y, 7.7), (0, y, 0), 420, 2.0, "#bfe6ff", 3.2, schatten=y < 14)
    objekt("ferne", kiste("f", 14, .1, 12, 0), stoff("eisferne", "#bfe9ff", .5, glut=1.6), ort=(0, 131, 5))
    z = np.random.default_rng(9)
    fl = kugel("fl", .012, n=8, k=6)
    fl.materials.append(stoff("flocke", "#ffffff", .6, glut=.7))
    return [(objekt(f"flocke{i}", fl), V((z.uniform(-2.0, 2.0), z.uniform(-9, 9), 0)), z.uniform(0, 5), z.uniform(.25, .5)) for i in range(130)]


def schneie(B, b, t, flocken, mitte=0.0, ab=-99):
    """ab: davor (näher an der Kamera) fällt nichts, damit keine Flocke gross vor dem Bild hängt."""
    for o, p, ph, v in flocken:
        y = p.y + mitte + .1 * math.cos(t * .7 + ph)
        B.setze(o, b, lage((p.x + .12 * math.sin(t * .8 + ph * 3), y, 4.6 - (t * v + ph) % 4.6), gross=1 if p.y + mitte > ab else WEG))


def eissockel(ort):
    objekt("sockel", loft("s", [(0, .36, .36, 4), (.02, .38, .38, 4), (.72, .30, .30, 4), (.76, .33, .33, 4), (.80, .33, .33, 4), (.81, .28, .28, 4)], 48), stoff("sockel", "#a9cfe4", .25, lack=.7, korn=.05, korngroesse=8), ort=ort)


def halle(c, B, K, nr):
    """Der Dieb friert den Becher ein, setzt sich hin und wartet. Regale bis zum Horizont."""
    S = Szene(c, B, K)
    T, W, L = S.T, S.W, S.L
    flocken = kuehlhalle(B)
    d, n = Dieb("Dieb", B), Mensch("Nico", "nico", B)
    gl = becher("beute")
    so = V((.42, 1.0, 0))
    eissockel(so)
    objekt("hocker", kiste("h", .46, .42, .42, .04, 3, True), stoff("kiste", "#c98a4a", .7, korn=.15, korngroesse=10), ort=(-.46, 1.06, 0))
    eis = objekt("eisblock", kiste("e", .40, .40, .60, .05, 4, True), stoff("eisblock", "#d8f3ff", .08, glas=True, lack=1))
    eis.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0
    eis.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .34
    kristalle = []
    for i in range(9):
        a = i * 2 * math.pi / 9
        kristalle.append((objekt(f"kr{i}", loft("k", [(0, .05, .05), (.10 + .05 * (i % 3), .035, .035), (.17 + .07 * (i % 3), .002, .002)], 6), stoff("kristall", "#eafaff", .1, lack=1, glut=.15), glatt=False), so + V((.27 * math.cos(a), .27 * math.sin(a), .79)), a))
    flaeche("hg", (-1.6, -2.6, 3.0), (0, 1, 1.1), 170, 1.6, "#ffe9d2")
    flaeche("hk", (1.6, 3.4, 3.0), (0, 1, 1.2), 220, 1.2, "#6fd0ff")
    no = (-.35, -3.4, 0, 4)
    flaeche("ng", (-1.7, -7.0, 2.9), (-.3, -3.4, 1.2), 150, 1.5, "#ffe2c0")
    flaeche("nk", (1.7, -1.4, 3.0), (-.3, -3.4, 1.3), 230, 1.2, "#5fc4ff")
    friert, wartet = W("halle", "friert"), W("halle", "wartet")

    def stelle(b, t):
        e = S.bild(t)
        x, u = t - T(e), (t - T(e)) / L(e)
        schneie(B, b, t, flocken, -1.5, {"warum": -4.6, "worauf": -3.2}.get(e, -.8))
        # Nico zittert
        z = .012 * math.sin(t * 47)
        arme = dict(hl=(.02, .20, 1.00 + z), hr=(.02, .23, .93 - z), fl=(-1, .1, .35), fr=(-1, .1, .35), pl=(0, 1, 0), pr=(0, 1, 0), el=(1, -.2, -.5), er=(1, -.2, -.5), griff_l=.3, griff_r=.3, schulter=.8)
        pn = pose(M["verwirrt"], arme, dreh=z * 1.5)
        n.stelle(b, t, spreche(c, "nico", t, pn), no if e != "halle" else (0, -60, 0, 0), S.kam() if e != "halle" else None)
        # Dieb: stellt ab, setzt sich, wartet
        s = t - T("halle")
        if e == "warum":
            q = klemme(u)
            wd, pd = (mische(-.02, .16, q), mische(-1.6, .2, q), 0, 180), pose(M["spott"], TRAGEN, renn(t, 1.7, .16, .09))
            teile = d.stelle(b, t, pd, wd, V((.4, 9, 1.2)))
            an_hand(B, b, gl, teile, wd)
            frost = 0
        else:
            frost = stufe(t, friert - .05, .45, raus)
            setzt = stufe(t, friert + .45, .45) if e == "halle" else 1
            steh = pose(M["stolz"], hl=(.05, .42, 1.06), hr=(.42, .36, 1.02), fl=(0, 1, 0), fr=(0, 1, 0), pl=(0, 0, -1), pr=(-1, 0, 0), dreh=-.3)
            hock = pose(M["stolz"], H["schoss"], huefte=(0, 0, -.27), fussl=(.12, .36, 0), fussr=(.12, .34, 0), knie=.10, beug=.04, hl=(.13, .36, .60), hr=(.13, .36, .60))
            pd = blende(steh, hock, setzt)
            pd["lid_l"], pd["lid_r"] = mische(.8, .62, setzt), mische(.8, .62, setzt)
            d.stelle(b, t, pd, (-.46, mische(.62, .96, setzt), 0, 14), blicke(t, (0, (.42, .4, 1.05)), (wartet - .3, S.kam())))
            B.setze(gl, b, Matrix.Translation(so + V((0, 0, .81))))
        g = max(WEG, frost)
        B.setze(eis, b, Matrix.Translation(so + V((0, 0, .805))) @ Matrix.Diagonal((g ** .3 if frost > .01 else WEG, g ** .3 if frost > .01 else WEG, g, 1)))
        for i, (o, p, a) in enumerate(kristalle):
            k = feder(klemme((t - friert - .10 - .035 * i) / .25)) if e != "warum" else 0
            B.setze(o, b, Matrix.Translation(p) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(R(28), 4, "Y") @ Matrix.Scale(max(WEG, k), 4))
        # Kamera
        if e == "warum":
            nah_nico(K, b, t, no, u, (no[0], no[1], 1.45), 46)
        elif e == "worauf":
            K.stelle(b, t, mische(V((-.05, -6.1, 1.42)), V((-.12, -5.55, 1.44)), sanft(u)), (-.30, -3.4, 1.27), 50, 2.6, (no[0], no[1], 1.45))
        else:
            f = sanft((t - wartet + .35) / (T("halle") + L("halle") - wartet + .25))
            von = V((-.03, -2.35 + .25 * sanft(x / 1.4), 1.30)).lerp(V((.0, -20.5, 5.4)), f) + V((0, 0, 1.0 * math.sin(f * math.pi)))
            K.stelle(b, t, von, V((-.04, 1.0, 1.08)).lerp(V((0, 12, 2.6)), f), mische(40, 27, f), mische(3.2, 9, f), mische(V((0, .9, 1.1)), V((0, 0, 2)), f))
    return stelle


def marsch(c, B, K, nr):
    """Eine Kolonne von Dieben trägt Becher in die Halle."""
    S = Szene(c, B, K)
    flocken = kuehlhalle(B)
    z = np.random.default_rng(6)
    leute = []
    for i in range(9):
        for v in (1, -1):
            k = i * 2 + (v > 0)
            m = Dieb(f"D{k}", B, z.uniform(.95, 1.06), einfach=i > 1)
            g = becher(f"mb{k}", FARBEN[k * 3 % 7], mit_schloss=i < 4, halm=i < 4)
            leute.append((m, g, v * .62, i * 1.45 + (.5 if v > 0 else 0), z.random() * 3))
    flaeche("hg", (-1.5, -5.2, 3.2), (0, -1, 1.1), 260, 2.0, "#ffe6c8")
    flaeche("hk", (0, 4.6, 4.6), (0, 0, 1.2), 420, 2.0, "#6fd0ff")
    jetzt = S.W("marsch", "jetzt")

    def stelle(b, t):
        x, u = t - S.T("marsch"), (t - S.T("marsch")) / S.L("marsch")
        schneie(B, b, t, flocken, -1, -4.2)
        for m, g, sx, y0, ph in leute:
            wo = (sx, y0 - .2 - x * .95, 0, 0)
            r = renn(t, 1.55, .19, .13)  # alle im Gleichschritt
            p = pose(M["spott"], TRAGEN, r, laecheln=1.0, lid_l=.62, lid_r=.62, braue_l=.15, braue_r=.45, braue_dl=.30, braue_dr=.30)
            teile = m.stelle(b, t, p, wo, V((sx * .3, -7, 1.25)))
            an_hand(B, b, g, teile, wo, .15 * math.sin(ph))
        K.stelle(b, t, mische(V((.0, -4.6, 1.05)), V((.0, -6.9, 2.9)), sanft(u * 1.05)), mische(V((0, 0, 1.12)), V((0, 2.4, 1.05)), sanft(u)), mische(33, 31, u), 5.0, (0, -.6 - x * .9, 1.2), beben=.007)
    return stelle


# ---------- 3. Labor ----------
def buehne(B):
    himmel("#2a2350", "#05060f", .42)
    objekt("lboden", kiste("b", 200, 200, .1, 0), stoff("lboden", "#1c1a38", .28, spiegel=.45), ort=(0, 0, -.05))
    objekt("podest", loft("p", [(0, 2.5, 2.5), (.02, 2.55, 2.55), (.16, 2.55, 2.55), (.18, 2.5, 2.5)], 96), stoff("lpodest", "#2b2856", .35, lack=.4), ort=(0, 2.4, 0))
    objekt("lring", loft("p", [(.06, 2.5, 2.5), (.062, 2.575, 2.575), (.11, 2.575, 2.575), (.112, 2.5, 2.5)], 96), stoff("lring", "#7f6bff", .4, glut=4.5), ort=(0, 2.4, 0))
    for i in range(15):
        a = R(-68 + i * 9.7)
        x, y = 9.5 * math.sin(a), 2.4 + 9.5 * math.cos(a)
        objekt("saeule", kiste("s", .55, .35, 9, .08, 3, True), stoff("lsaeule", "#25224a", .45, metall=.3), ort=(x, y, 0)).rotation_quaternion = Matrix.Rotation(-a, 3, "Z").to_quaternion()
        objekt("streif", kiste("s", .07, .02, 6.8, .008, 2, True), stoff("lstreif%d" % (i % 2), ("#6a5bff", "#ff5fa8")[i % 2], .4, glut=3.2), ort=(x - .19 * math.sin(a), y - .19 * math.cos(a), .7)).rotation_quaternion = Matrix.Rotation(-a, 3, "Z").to_quaternion()
    for x, h in ((-3.4, "#8b7bff"), (3.4, "#ff7fb4"), (0, "#ffe2ae")):
        strahl("lstr", (x, 3.6, 11), (x * .30, 2.4, .2), .28, 1.9, h, .11)
    spot("lgold", (-3.6, -2.6, 7.5), (0, 2.4, 2.8), 3200, 48, "#ffe2b4", .6, .5)
    spot("lgold2", (4.2, .4, 6.5), (0, 2.4, 2.8), 2600, 48, "#ffb27a", .6, .5)
    flaeche("lunten", (0, -1.0, .5), (0, 2.4, 3.2), 480, 3.0, "#ffe6bf")
    flaeche("lseite", (-3.8, .6, 3.4), (0, 2.4, 2.8), 420, 2.4, "#fff0d8")
    flaeche("lhinten", (0, 6.8, 5.6), (0, 2.4, 2.6), 900, 3.0, "#8b7bff")


def labor(c, B, K, nr):
    S = Szene(c, B, K)
    T, W, L = S.T, S.W, S.L
    buehne(B)
    qo = V((0, 2.4, 1.02))
    q, lampe = maschine(qo, B)
    objekt("tisch", loft("t", [(0, .34, .34), (.02, .36, .36), (.62, .26, .26), (.66, .40, .40), (.70, .40, .40), (.71, .36, .36)], 48), stoff("ltisch", "#e9e4f5", .3, lack=.5), ort=(0, 2.4, .18))
    alt_, neu_ = becher("altglas", halm=False), becher("neuglas", BLAU, halm=False, glut=.35)
    # Gitter aus Lichtpunkten um den neuen Becher
    gitter = leer("gitter")
    gp, gs = stoff("gitterp", "#9fe8ff", .4, glut=5), stoff("gitters", "#4fb4ff", .4, glut=1.6)
    kn = kugel("k", .013, n=12, k=8)
    kn.materials.append(gp)
    for i in range(4):
        for j in range(4):
            for k in range(5):
                if i in (0, 3) or j in (0, 3):
                    objekt("gk", kn, None, gitter, ((i - 1.5) * .135, (j - 1.5) * .135, .02 + k * .12))
    for k in range(5):
        for v in (-1.5, 1.5):
            objekt("gs", kapsel("s", .405, .0035, .0035, 8, 3), gs, gitter, (-.2025, v * .135, .02 + k * .12)).rotation_quaternion = Matrix.Rotation(R(-90), 3, "Y").to_quaternion()
            objekt("gs", kapsel("s", .405, .0035, .0035, 8, 3), gs, gitter, (v * .135, -.2025, .02 + k * .12)).rotation_quaternion = Matrix.Rotation(R(90), 3, "X").to_quaternion()
    for i in range(4):
        for v in (-1.5, 1.5):
            for a, bb in (((i - 1.5), v), (v, (i - 1.5))):
                objekt("gs", kapsel("s", .48, .0035, .0035, 8, 3), gs, gitter, (a * .135, bb * .135, .50))
    ban, erd, post = banane("zban", 1.15), erdbeere("zerd", 1.7), brief("zbrief")
    perlen = [objekt(f"perle{i}", kugel("p", .034, n=16, k=10), stoff("saft" + ROSA, ROSA, .32, glut=.18, lack=.5)) for i in range(5)]
    perlen2 = [objekt(f"perleb{i}", kugel("p", .034, n=16, k=10), stoff("saft" + BLAU, BLAU, .32, glut=.35, lack=.5)) for i in range(5)]
    frage = [schrift(f"fr{i}", "?", (.62, .44, .50)[i], stoff("fragez", "#ff4d4d", .4, glut=3.0), tief=.03) for i in range(3)]
    tel = telefon("uhandy", "update")
    n = Mensch("Nico", "nico", B)
    S.viktor((1.20, -4.2, 0, 14))
    no = (-.62, -4.0, 0, -4)
    flaeche("ng", (-2.2, -7.6, 3.0), (-.6, -4.0, 1.2), 170, 1.5, "#ffdcb4")
    flaeche("nk", (-2.6, -2.0, 3.0), (-.6, -4.0, 1.3), 260, 1.2, "#9a7bff")
    # KI mit altem Rezept
    ro = V((-7.0, -4.0, 0))
    ki = Roboter("ki", "#eef0f6", "KI", B, .92, "#59e6ff")
    karte = leer("karte", ro + V((.44, .55, 1.42)))
    objekt("kp", kiste("k", 1.32, .05, 1.86, .03, 3), stoff("rezept", "#fff1cf", .75, glut=.10), karte)
    schrift("kt", "ALTES REZEPT", .148, stoff("rtinte", "#3a2413", .8), (0, -.030, .74), eltern=karte, tief=.003)
    zeilen = []
    for i in range(7):
        breit = (.98, .80, 1.04, .90, .70, .98, .62)[i]
        objekt("kz", kiste("z", breit, .008, .050, .012, 2), stoff("rtinte2", "#a88660", .8), karte, (-.52 + breit / 2, -.030, .50 - i * .19))
    rot = stoff("rrot", "#ff2a2a", .4, glut=2.2)
    ringe = []
    for i, (x, z, rx) in enumerate(((.0, .12, .62), (-.12, -.26, .50))):
        w = leer(f"ring{i}", eltern=karte)
        rohr(f"rr{i}", [(rx * math.cos(a) * (1 + .03 * math.sin(3 * a)), 0, .105 * math.sin(a)) for a in np.linspace(.4, 2 * math.pi + .75, 40)], .013, rot, w)
        ringe.append((w, V((x, -.055, z))))
    lupe = leer("lupe")
    rohr("lr", [(.158 * math.cos(a), 0, .158 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)], .020, stoff("lupenring", "#ffb840", .25, metall=.8, glut=.1), lupe)
    objekt("lg", kugel("g", .152, .152, .012, 40, 10), glasstoff(), lupe).rotation_quaternion = Matrix.Rotation(R(90), 3, "X").to_quaternion()
    objekt("ls", kapsel("s", .26, .022, .026), stoff("kisteh", "#a96c34", .7), lupe, (0, 0, -.17))
    flaeche("kg", (ro.x - 1.6, ro.y - 3.4, 3.2), (ro.x + .1, ro.y, 1.2), 270, 1.8, "#ffe8cc")
    flaeche("kk", (ro.x + 2.4, ro.y + 2.0, 3.2), (ro.x + .2, ro.y, 1.3), 260, 1.4, "#8b7bff")
    der, jede, zutat = W("quanten", "Der"), W("quanten", "jede"), W("quanten", "Zutat")
    das, nicht, update = W("neu", "Das"), W("neu", "nicht"), W("neu", "Update")
    schwach, klickt = W("ki", "Schwächen"), W("klick", "wegklicke")
    hk = [farbe("#59e6ff")[:3], farbe("#ff3a2a")[:3]]
    tel_n = V((no[0] + .82, no[1] - .02, 1.24))  # Handy neben Nico

    def strecke(u):
        u = klemme(u) * (len(HALMWEG) - 1)
        j = min(int(u), len(HALMWEG) - 2)
        return HALMWEG[j].lerp(HALMWEG[j + 1], u - j)

    def stelle(b, t):
        e = S.bild(t)
        x, u = t - T(e), (t - T(e)) / L(e)
        neu = t >= T("neu") - .01
        # --- Maschine ---
        saugt = (der - .1 < t < zutat + .6) or (das - .1 < t < nicht + .05)
        fehler = stufe(t, nicht - .08, .15) * (1 - stufe(t, T("klick") - .01, .01))
        zitter = (.004 if saugt else 0) + .022 * fehler * math.exp(-max(0, t - nicht) * 1.2)
        B.setze(q, b, Matrix.Translation(qo + V((rausche(t * 25, 1), rausche(t * 27, 2), 0)) * zitter * 2.2) @ Matrix.Rotation(rausche(t * 19, 4) * zitter * 1.5, 4, "Y"))
        lampen(B, lampe, b, (3.0 + (2.6 * math.sin(t * 24) if saugt else .5 * math.sin(t * 2.4))) * (1 if fehler < .5 else (1.5 if (t * 6) % 1 < .55 else .15)), [mische(a, d, fehler) for a, d in zip(*hk)])
        B.setze(alt_, b, lage((0, 2.4, .89), gross=WEG if neu else 1))
        B.setze(neu_, b, lage((0, 2.4, .89), (0, 0, 0), 1 if neu else WEG))
        gg = feder(klemme((t - W("neu", "Neues") - .05) / .45)) if neu else 0
        B.setze(gitter, b, lage((0, 2.4, .90), (0, 0, t * .5), max(WEG, gg)))
        for i in range(5):
            f = ((t - der) * .9 + i / 5) % 1
            an = 1 if der - .1 < t < zutat + .5 else 0
            B.setze(perlen[i], b, lage(qo + strecke(f), gross=max(WEG, an)))
            f = ((t - das) * .9 + i / 5) % 1
            an = 1 if das - .1 < t < nicht else 0
            B.setze(perlen2[i], b, lage(qo + strecke(f), gross=max(WEG, an)))
        # Zutaten springen einzeln heraus und kreisen
        for i, (o, wann, z, r) in enumerate(((ban, jede, 1.62, .92), (erd, (jede + zutat) / 2 + .02, 2.16, .86), (post, zutat + .05, 1.62, .86))):
            s = t - wann
            if s < 0 or neu or e not in ("quanten",):
                B.setze(o, b, lage((0, 0, -9), gross=WEG))
                continue
            a = (R(-146), R(-52), R(-44))[i] + .10 * s
            k = raus(s / .45)
            ziel = V((0, 2.4, 0)) + V((r * math.cos(a), r * math.sin(a), z + .04 * math.sin(t * 2.4 + i)))
            B.setze(o, b, Matrix.Translation(qo.lerp(ziel, k) + V((0, 0, .5 * math.sin(k * math.pi)))) @ lage((0, 0, 0), (.1 * math.sin(t * 2 + i), .16 * math.sin(t * 1.7 + i), (1 - k) * 6 + .25 * math.sin(t + i)), max(WEG, feder(klemme(s / .35)))))
        for i, o in enumerate(frage):
            s = t - nicht - .06 - .10 * i
            zu = 1 - stufe(t, update - .30, .2)
            p = V(((-.95, .92, .55)[i], 1.35, (2.15, 2.45, 3.10)[i] + .05 * math.sin(t * 3 + i)))
            B.setze(o, b, Matrix.Translation(p) @ Matrix.Rotation(R((12, -10, 8)[i]) + .08 * math.sin(t * 4 + i), 4, "Y") @ Matrix.Rotation(R(90), 4, "X") @ Matrix.Scale(max(WEG, feder(klemme(s / .28), 2.4) * zu if s > 0 and e == "neu" else 0), 4))
        # --- Handy mit Update ---
        if e == "neu" and t > update - .35:
            k = feder(klemme((t - update + .30) / .45), 1.2)
            B.setze(tel, b, lage((.20, mische(-2.4, -1.95, k), mische(-1.2, 1.66, k)), (R(-4), 0, R(-9 + 3 * math.sin(t * 2))), .62))
        elif e in ("klick", "genau"):
            druck = math.exp(-max(0, t - klickt - .10) * 9) * (t > klickt + .10)
            wegf = stufe(t, klickt + .42, .35, rein)
            B.setze(tel, b, lage((tel_n.x + 2.4 * wegf, tel_n.y, tel_n.z + .015 * math.sin(t * 2)), (R(-2) - .05 * druck, .5 * wegf, R(-8))))
        else:
            B.setze(tel, b, lage((0, 0, -9), gross=WEG))
        # --- KI liest das alte Rezept ---
        da = e == "ki"
        noch = W("ki", "Aber")
        gefunden = stufe(t, schwach - .12, .18)
        zx = mische(-.38, .42, .5 + .5 * math.sin(t * 2.7)) * (1 - gefunden)
        zz = mische(.50, -.45, klemme((t - noch) / max(.5, schwach - noch)))
        lk = ro + V((.44, .55, 1.42)) + V((zx, -.17, mische(zz, .12, gefunden)))
        rp = dict(hl=(.34, .30, 1.10), hr=(.26, .30, 1.15), beug=.10, dreh=-.45, kopf_dreh=-.55 + .5 * gefunden * 1, nick=.05 - .1 * gefunden, auge=1.0 + .45 * gefunden, mund=.6 + .8 * gefunden, huefte=(0, 0, -.03 + .02 * math.sin(t * 5)))
        if gefunden > 0:
            rp["hl"] = tuple(mische(p, q_, gefunden) for p, q_ in zip((.34, .30, 1.10), (.42, .22, 1.85)))
        ki.stelle(b, t, rp, (ro.x - .44, ro.y - .1, 0, 6) if da else (0, -60, 0, 0))
        B.setze(lupe, b, lage(lk, (0, R(16), 0), 1 if da else WEG))
        for i, (w, p) in enumerate(ringe):
            B.setze(w, b, lage(p, (0, R(2 - 4 * i), 0), max(WEG, feder(klemme((t - schwach + .05 - .22 * i) / .28), 2.0))))
        # --- Nico ---
        pn = posenspur(t, (0, pose(M["verwirrt"])), (T("scifi") + .05, pose(H["fragen"], M["geschockt"], beug=.05), .25, feder), (W("scifi", "ScienceFiction") - .05, pose(H["fragen"], M["spott"], hl=(.42, .30, 1.12), hr=(.42, .30, 1.12)), .25),
                       (T("wasmach") + .02, pose(H["daumen_selbst"], M["besorgt"], beug=.04), .28, feder), (T("klick") - .05, pose(H["haengt"], M["verwirrt"]), .03),
                       (klickt - .22, pose(H["zeigen_r"], M["verwirrt"], hl=(.47, .22, .72), fl=(1, -.45, -.12), pl=(0, -.4, -1), griff_l=1.0, zeig_l=1.0, el=(.3, .2, -1), hr=(.30, .04, .66), fr=(0, .15, -1), pr=(-1, 0, 0), griff_r=.45, zeig_r=0), .22),
                       (klickt + .45, pose(H["haengt"], M["besorgt"], laecheln=-.4), .3))
        blick = S.vk if e in ("scifi", "wasmach", "genau") else S.kam()
        if e == "klick":
            blick = blicke(t, (0, S.kam()), (klickt - .40, (tel_n.x - .1, tel_n.y - .4, .75)), (klickt + .40, S.vk))
        n.stelle(b, t, spreche(c, "nico", t, pn), no if e in ("scifi", "wasmach", "klick", "genau") else (0, -60, 0, 0), blick)
        # --- Viktor ---
        g0 = T("genau")
        pv = posenspur(t, (0, sitz("gelangweilt")), (g0 + .10, sitz("arrogant"), .3), (W("genau", "das") + .1, sitz("spott", kopf_kipp=-.08), .3))
        ende_ = c.e[c.nummer("genau")]["worte"][-1]["ende"]
        S.stelle_viktor(b, t, pv, blicke(t, (0, (-.6, -5.4, 1.4)), (W("genau", "Genau") - .20, S.kam())) if e == "genau" else V((-.6, -4.2, 1.4)), spur(t, (ende_ + .12, 0), (ende_ + .50, 1)) if e == "genau" else 0)
        # --- Kamera ---
        if e == "quanten":
            f = sanft(x / (der - T(e) + .1))
            w = sanft((t - der + .1) / 1.0)
            von = mische(mische(V((-.9, -3.4, 1.0)), V((-.3, -4.1, 1.35)), f), V((.12, -3.1, 1.95)), w)
            nach = mische(mische(V((0, 2.4, 4.4)), V((0, 2.4, 3.0)), f), V((0, 2.4, 1.95)), w)
            K.stelle(b, t, von, nach, mische(mische(28, 31, f), 40, w), 5.0, (0, 1.9, 2), beben=.03 * math.exp(-x * 5))
        elif e in ("scifi", "wasmach"):
            nah_nico(K, b, t, no, u, (no[0], no[1], 1.45))
        elif e == "ki":
            K.stelle(b, t, mische(V((ro.x + .35, ro.y - 4.8, 1.50)), V((ro.x + .20, ro.y - 3.9, 1.48)), sanft((t - T(e)) / (schwach - T(e) + .2))), mische(V((ro.x + .11, ro.y + .2, 1.30)), V((ro.x + .17, ro.y + .2, 1.40)), sanft(u)), 37, 4.5, (ro.x + .4, ro.y + .2, 1.5))
        elif e == "neu":
            w, f = sanft((t - das + .25) / .8), sanft((t - update + .45) / .5)
            K.stelle(b, t, mische(mische(V((.35, -.05, 1.38)), V((.05, -3.7, 1.75)), w), V((.10, -4.2, 1.70)), f), mische(mische(V((0, 2.4, 1.14)), V((0, 2.4, 2.05)), w), V((.16, 0, 1.62)), f), mische(mische(50, 38, w), 42, f), mische(3.0, 5.0, w), mische(mische(V((0, 2.25, 1.15)), V((0, 2.2, 2)), w), V((.2, -2.0, 1.6)), f))
        elif e == "klick":
            K.stelle(b, t, mische(V((.05, -7.9, 1.36)), V((.00, -7.5, 1.34)), sanft(u)), (-.18, -4.0, 1.17), 43, 4.0, (no[0], no[1] - .1, 1.4))
        else:
            nah_viktor(K, b, t, S.vo, u, S.vk)
    return stelle


# ---------- 4. Zehn Jahre später ----------
def spaeter(c, B, K, nr):
    S = Szene(c, B, K)
    T, W, L = S.T, S.W, S.L
    flocken = kuehlhalle(B)
    so = V((.36, 1.0, 0))
    eissockel(so)
    q, lampe = maschine(so + V((0, 0, .93)), B)
    gl = becher("beute", halm=False)
    B.setze(gl, 1, Matrix.Translation(so + V((0, 0, .81))))
    d = Dieb("Dieb", B, alt=True)
    n = Mensch("Nico", "nico", B)
    S.viktor((.80, -4.3, 0, 12))
    no = (-.70, -4.3, 0, 8)
    z = np.random.default_rng(5)
    # Eiszapfen am Hut und Schneehaufen: er sitzt schon lange da
    for i in range(7):
        a = R(-70 + i * 23)
        objekt("zapfen", loft("z", [(-.05 - .03 * (i % 3), .002, .002), (0, .010, .010)], 10), stoff("kristall", "#eafaff", .1, lack=1, glut=.15), d.teile["kopf"], (.250 * math.sin(a), .008 - .268 * math.cos(a), .062 + .035 * math.cos(a)))
    objekt("schneehut", kugel("s", .125, .135, .045, 32, 12), stoff("schnee", "#f4fbff", .8, korn=.2, korngroesse=30), d.teile["kopf"], (0, .055, .287))
    for i in range(10):
        a = z.uniform(0, 6.28)
        objekt("haufen", kugel("h", z.uniform(.12, .30), z.uniform(.12, .26), z.uniform(.04, .09), 20, 10), stoff("schnee", "#f4fbff", .8, korn=.2, korngroesse=30), ort=(-.70 + .55 * math.cos(a), 1.05 + .5 * math.sin(a), 0))
    zettel = leer("zettel")
    objekt("zp", kiste("z", .92, .012, .58, .008, 2), stoff("zettelp", "#f2e2b4", .85), zettel)
    tinte = stoff("ztinte", "#0a1330", .9)
    schrift("z1", "Bin in", .150, tinte, (0, -.0075, .165), eltern=zettel, tief=.001)
    schrift("z2", "5 Minuten da!", .125, tinte, (0, -.0075, -.02), eltern=zettel, tief=.001)
    rohr("z3", [(-.30, -.010, -.155), (-.1, -.010, -.135), (.1, -.010, -.160), (.30, -.010, -.140)], .006, stoff("rrot", "#ff2a2a", .4, glut=.4), zettel)
    flaeche("hg", (-1.7, -2.6, 2.9), (-.4, 1, 1.1), 190, 1.6, "#ffe9d2")
    flaeche("hk", (-2.0, 3.0, 3.0), (-.5, 1, 1.2), 200, 1.2, "#6fd0ff")
    spot("gold", (-1.7, -3.4, 5.5), (.36, 1, 2.6), 1300, 50, "#ffe2b4", .6, .4)
    flaeche("ng", (-2.0, -7.4, 2.9), (-.4, -3.9, 1.2), 165, 1.5, "#ffe2c0")
    konfetti = [(objekt(f"kf{i}", kiste("k", .05, .004, .03, 0), stoff("kf%d" % (i % 4), ("#ffcf1f", "#ff3f86", "#35c4e8", "#6fd14a")[i % 4], .5, glut=.5), glatt=False), z.uniform(-1, 1), z.uniform(1.8, 4.2), z.uniform(-1.4, .2), z.uniform(0, 6)) for i in range(60)]
    aus = T("zettel") + .12
    um = c.e[c.nummer("gelogen")]["worte"][-1]["ende"] + .75
    dp = (-.56, .86, 0, 48)
    dq = (.02, -.75, 0, 4)

    def stelle(b, t):
        e = S.bild(t)
        x, u = t - T(e), (t - T(e)) / L(e)
        schneie(B, b, t, flocken, -2.0, {"zehn": -.9, "zettel": -.3}.get(e, -6.2))
        ratter = stufe(t, W("zehn", "gewartet") - .1, .3) * (1 - stufe(t, aus, .15))
        B.setze(q, b, Matrix.Translation(so + V((0, 0, .93)) + V((rausche(t * 25, 1), rausche(t * 27, 2), 0)) * .035 * ratter))
        lampen(B, lampe, b, 2.2 + ratter * 4 * (.5 + .5 * math.sin(t * 38)))
        # Der Dieb: hoffnungsvoll, dann liest er den Zettel, dann kippt er steif um
        liest = W("zettel", "da") - .1
        hoff = pose(M["begeistert"], hl=(.14, .34, 1.02), hr=(.14, .34, 1.02), fl=(-.5, .3, 1), fr=(-.5, .3, 1), pl=(-1, 0, 0), pr=(-1, 0, 0), griff_l=.5, griff_r=.5, beug=.05)
        warte = pose(M["besorgt"], lid_l=.55, lid_r=.55, beug=.07)
        leer_ = pose(M["geschockt"], mund=0, laecheln=-.9, lid_l=1.1, lid_r=1.1)
        pd = posenspur(t, (0, warte), (W("zehn", "Jahre") + .1, hoff, .4), (liest, leer_, .35))
        fall = klemme((t - um) / .52)
        kipp = R(88) * fall ** 2.2
        W0 = Matrix.Translation(V(dq[:3])) @ Matrix.Rotation(R(dq[3]), 4, "Z") @ Matrix.Rotation(-kipp, 4, "X")
        if e != "gelogen":
            blick = blicke(t, (0, (.30, -1.2, 1.35)), (W("zehn", "Jahre"), (.36, .75, 1.55)), (aus + .12, (.02, -.4, 1.12)), (W("zettel", "da") + .30, (-.05, -3.2, 1.5)))
            d.stelle(b, t, pd, dp, blick)
        else:
            d.stelle(b, t if t < um else um, leer_, W0, (0, -7, 1.5) if t < um else (0, -7, 1.5))
        # Zettel schiesst heraus und bleibt vor der Kamera stehen
        s = t - aus
        k = raus(s / .55)
        wende = math.pi * (1 - sanft((t - W("zettel", "Bin") + .24) / .34))  # zuerst die leere Rückseite, bei "Bin" dreht er sich um
        p0, p1 = so + V((0, -.2, 2.2)), V((.09, -.62, 1.02))
        if s < 0:
            B.setze(zettel, b, lage((0, 0, -9), gross=WEG))
        elif e == "zettel":
            B.setze(zettel, b, Matrix.Translation(p0.lerp(p1, k) + V((0, 0, .45 * math.sin(k * math.pi)))) @ lage((0, 0, 0), ((1 - k) * 5 + .04 * math.sin(t * 2), .05 * math.sin(t * 1.6) - .03, (1 - k) * 3 + wende), mische(.25, 1, k)))
        else:
            B.setze(zettel, b, lage((.62, -.55, .02), (R(-90), 0, .3), .7))
        for o, vx, vz, vy, ph in konfetti:
            s2 = s - .02
            if 0 < s2 < 2.6 and e == "zettel":
                w = 1 - math.exp(-s2 * 1.6)
                B.setze(o, b, lage((so.x + vx * 1.5 * w, .7 + vy * 1.3 * w, 2.3 + vz * .6 * w - .75 * s2 * s2 * .8), (ph + s2 * 7, ph * 2 + s2 * 5, ph)))
            else:
                B.setze(o, b, lage((0, 0, -9), gross=WEG))
        # Nico und Viktor davor
        g = W("gelogen", "War")
        pn = posenspur(t, (0, pose(M["neutral"])), (g - .24, pose(H["fragen"], M["neutral"], schulter=1.0, braue_l=.7, braue_r=.7, laecheln=-.35, hl=(.36, .30, 1.05), hr=(.36, .30, 1.05)), .34), (um + .10, pose(H["haengt"], M["neutral"], braue_l=.3, braue_r=.3), .35))
        da = e == "gelogen"
        n.stelle(b, t, spreche(c, "nico", t, pn), no if da else (0, -60, 0, 0), blicke(t, (0, S.kam()), (um + .35, (.0, -.7, .4))))
        S.stelle_viktor(b, t, sitz("arrogant" if t > um + .5 else "gelangweilt"), S.kam(), spur(t, (um + .55, 0), (um + .95, 1)))
        # Kamera
        if e == "zehn":
            f = sanft((t - W("zehn", "Jahre")) / 1.3)
            K.stelle(b, t, mische(V((-.95, -2.35, .72)), V((-.30, -3.55, 1.60)), sanft(u)), mische(V((-.55, .9, .86)), V((-.02, 1.0, 1.62)), sanft(u)), mische(40, 34, sanft(u)), 4.0, (-.5, .8, 1.2))
        elif e == "zettel":
            K.stelle(b, t, mische(V((-.14, -3.55, 1.60)), V((-.06, -3.05, 1.52)), sanft(u)), mische(V((-.02, 1.0, 1.75)), V((-.04, .2, 1.27)), sanft(x / .5)), mische(35, 39, sanft(u)), 5.0, mische(V((.2, .8, 2)), p1, sanft(x / .45)))
        else:
            K.stelle(b, t, mische(V((-.02, -9.0, 1.62)), V((.0, -8.5, 1.58)), sanft(u)), (.02, -3.0, 1.10), 36, 7.5, (no[0], no[1] + .3, 1.4), beben=.035 * math.exp(-max(0, t - um - .52) * 9) * (t > um + .52))
    return stelle


# Welche Kulisse zu welchen Bildern gehört. Jeder Block wird einzeln gerendert.
BLOECKE = [("kueche", kueche, ["klau", "lass", "heisst", "mixer", "banane"]), ("halle", halle, ["warum", "halle", "worauf"]), ("labor", labor, ["quanten", "scifi", "ki"]), ("marsch", marsch, ["marsch"]),
           ("rezept", labor, ["wasmach", "neu", "klick", "genau"]), ("spaeter", spaeter, ["zehn", "zettel", "gelogen"])]
