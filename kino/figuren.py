"""Die Figuren: Viktor, Nico, Statisten und die zwei Roboter. Feste Teile an Gelenken, wie bei Knetanimation.

Eine Pose ist ein Wörterbuch aus Zahlen. Zwischen Posen wird überblendet, darum gibt es keine Sprünge.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from welt import (V, kapsel, kiste, klemme, kugel, lage, leer, loft, mische, netz, objekt, rausche, sanft, stoff, verschmelze)

R = math.radians


def vnetz(*a, **k):
    """Verschmolzene Form als Netz, ohne dass das Hilfsobjekt in der Szene liegen bleibt."""
    o = verschmelze(*a, **k)
    m = o.data
    bpy.data.objects.remove(o)
    return m


# ---------- Posen ----------
# Hände: Ort (zur Seite, nach vorn, hoch) ab Mitte zwischen den Füssen; finger = Richtung der Finger, flaeche = wohin die Handfläche zeigt.
GRUND = dict(
    huefte=(0, 0, 0), beug=0.0, dreh=0.0, kipp=0.0, schulter=0.0, nick=0.0, kopf_dreh=0.0, kopf_kipp=0.0,
    hl=(.30, .04, .66), hr=(.30, .04, .66), fl=(0, .15, -1), fr=(0, .15, -1), pl=(-1, 0, 0), pr=(-1, 0, 0), griff_l=.45, griff_r=.45, zeig_l=0.0, zeig_r=0.0,
    el=(.5, -1, 0), er=(.5, -1, 0), fussl=(.11, .02, 0), fussr=(.11, -.02, 0), fussdreh=.25, knie=.12,
    braue_l=0.0, braue_r=0.0, braue_dl=0.0, braue_dr=0.0, lid_l=.72, lid_r=.72, unten=0.0, laecheln=0.0, schief=0.0, mund=0.0, breit=0.0, blick_x=0.0, blick_z=0.0)

HAENDE = {
    "haengt": {},
    "schoss": dict(hl=(.15, .34, .60), hr=(.15, .34, .60), fl=(-.4, 1, -.1), fr=(-.4, 1, -.1), pl=(0, 0, -1), pr=(0, 0, -1), griff_l=.35, griff_r=.35, el=(1, -.6, -.3), er=(1, -.6, -.3)),
    "tasse_ruhe": dict(hr=(.17, .37, .84), fr=(-.55, 1, 0), pr=(-1, -.5, 0), griff_r=.95, er=(1, -.3, -.8)),
    "tasse_trinken": dict(hr=(.10, .30, 1.27), fr=(-.75, .6, .12), pr=(-.6, -.7, 0), griff_r=.95, er=(1, -.1, -.6)),
    "arme_hoch": dict(hl=(.42, .06, 1.72), hr=(.42, .06, 1.72), fl=(.15, 0, 1), fr=(.15, 0, 1), pl=(0, 1, 0), pr=(0, 1, 0), griff_l=.1, griff_r=.1, el=(1, .2, -.3), er=(1, .2, -.3)),
    "fragen": dict(hl=(.40, .34, 1.02), hr=(.40, .34, 1.02), fl=(.6, 1, .15), fr=(.6, 1, .15), pl=(0, 0, 1), pr=(0, 0, 1), griff_l=.12, griff_r=.12, el=(.5, -.8, -.7), er=(.5, -.8, -.7)),
    "zeigen_r": dict(hr=(.26, .50, 1.18), fr=(-.05, 1, .05), pr=(-.3, 0, -1), griff_r=1.0, zeig_r=1.0, er=(.6, -.6, -.8)),
    "daumen_selbst": dict(hl=(.13, .25, 1.02), hr=(.13, .25, 1.02), fl=(-1, .1, .1), fr=(-1, .1, .1), pl=(0, -1, 0), pr=(0, -1, 0), griff_l=1.0, griff_r=1.0, el=(1, .2, -.2), er=(1, .2, -.2)),
    "faust_r": dict(hr=(.30, .22, 1.42), fr=(0, .1, 1), pr=(-1, 0, 0), griff_r=1.0, er=(.8, -.2, -.8)),
}
SITZT = dict(huefte=(0, 0, -.27), fussl=(.13, .40, 0), fussr=(.15, .34, 0), knie=.18, beug=.04, **HAENDE["schoss"])

MIENE = {
    "neutral": {},
    "gelangweilt": dict(lid_l=.42, lid_r=.42, braue_l=-.05, braue_r=-.05, laecheln=-.25),
    "arrogant": dict(lid_l=.45, lid_r=.52, braue_l=-.25, braue_r=.75, braue_dl=.10, braue_dr=-.10, schief=.6, unten=.15),
    "spott": dict(lid_l=.40, lid_r=.50, braue_l=-.1, braue_r=.9, braue_dr=-.15, schief=1.0, laecheln=.35, unten=.35),
    "begeistert": dict(lid_l=1.0, lid_r=1.0, braue_l=.8, braue_r=.8, laecheln=.9, breit=.35, unten=.2),
    "verwirrt": dict(lid_l=.95, lid_r=.75, braue_l=.9, braue_r=-.15, braue_dl=-.15, braue_dr=.12, laecheln=-.35),
    "geschockt": dict(lid_l=1.25, lid_r=1.25, braue_l=1.2, braue_r=1.2, braue_dl=-.12, braue_dr=-.12, mund=.6, breit=-.25),
    "stolz": dict(lid_l=.6, lid_r=.6, braue_l=.5, braue_r=.5, laecheln=1.0, breit=.4, unten=.4),
    "besorgt": dict(lid_l=1.0, lid_r=1.0, braue_l=.5, braue_r=.5, braue_dl=-.32, braue_dr=-.32, laecheln=-.7),
}


def pose(*teile, **mehr):
    p = dict(GRUND)
    for t in teile:
        p.update(t)
    p.update(mehr)
    return p


def blende(a, b, u):
    return {k: tuple(mische(x, y, u) for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else mische(a[k], b[k], u) for k in a}


def posenspur(t, *punkte):
    """(zeit, pose, dauer[, art]): beginnt zur Zeit und braucht dauer Sekunden, um in der neuen Pose anzukommen."""
    p = punkte[0][1]
    for q in punkte[1:]:
        if t < q[0]:
            break
        p = blende(p, q[1], (q[3] if len(q) > 3 else sanft)((t - q[0]) / q[2]))
    return p


# ---------- Lippen ----------
#            offen, breit
LAUT = {"a": (.95, .1), "ä": (.7, .35), "e": (.5, .45), "i": (.28, .6), "o": (.7, -.55), "ö": (.5, -.6), "u": (.32, -.8), "ü": (.28, -.8), "y": (.28, -.6), "ei": (.85, .3), "au": (.85, -.1),
        "m": (0, 0), "b": (0, 0), "p": (0, 0), "f": (.1, .2), "v": (.1, .2), "w": (.1, .15), "l": (.3, .1), "n": (.2, .15), "d": (.2, .1), "t": (.2, .15), "s": (.14, .4), "z": (.14, .4),
        "sch": (.22, -.55), "ch": (.22, .1), "r": (.3, 0), "k": (.25, .1), "g": (.25, .1), "h": (.4, 0), "j": (.2, .3)}
ZAHL = {"2,7": "zweikommasieben", "500": "fünfhundert", "19": "neunzehn"}


def laute(wort):
    w = "".join(c for c in ZAHL.get(wort.strip(".,!?"), wort).lower() if c.isalpha())
    aus = []
    while w:
        n = next((n for n in (3, 2, 1) if w[:n] in LAUT), 0)
        if n and (not aus or aus[-1] != w[:n]):
            aus.append(w[:n])
        w = w[n or 1:]
    return aus


def mund(worte, pegel, t, ton_start, fps=24):
    """Öffnung und Breite des Mundes zur Zeit t: Form aus den Lauten, Kraft aus der echten Lautstärke."""
    i = (t - ton_start) * fps
    laut = 0
    if 0 <= i < len(pegel) - 1:
        laut = mische(pegel[int(i)], pegel[int(i) + 1], i % 1)
    offen = breit = 0
    for w in worte:
        if not w["start"] - .08 < t < w["ende"] + .1:
            continue
        ls = laute(w["wort"])
        gew = [1.7 if x[0] in "aeiouäöüy" else .8 for x in ls]
        g, p = sum(gew) or 1, w["start"]
        for x, k in zip(ls, gew):
            d = (w["ende"] - w["start"]) * k / g
            naehe = sanft(1 - abs(t + .03 - p - d / 2) / max(.06, d * .95))
            if naehe > 0:
                o, b = LAUT[x]
                offen = max(offen, o * naehe)
                breit += b * naehe
            p += d
    return offen * klemme(.35 + .75 * laut), klemme(breit, -.9, .7)


# ---------- Bausteine ----------
def drehung(a1, b1, a2, b2):
    """Drehung, die das Achsenpaar (a1, b1) auf (a2, b2) legt."""
    def basis(a, b):
        x = V(a).normalized()
        z = x.cross(V(b))
        z = z.normalized() if z.length > 1e-5 else x.orthogonal().normalized()
        return Matrix((x, z.cross(x), z)).transposed()
    return (basis(a2, b2) @ basis(a1, b1).transposed()).to_4x4()


def glied(a, ziel, l0, l1, pol):
    """Zwei Knochen vom Punkt a zum Ziel. Gibt Gelenk, Ende und beide Richtungen zurück."""
    zu = ziel - a
    d = min(zu.length, (l0 + l1) * .998)
    r = zu.normalized()
    c = klemme((l0 * l0 + d * d - l1 * l1) / (2 * l0 * d), -1, 1)
    p = V(pol) - r * V(pol).dot(r)
    p = p.normalized() if p.length > 1e-4 else r.orthogonal().normalized()
    knick = a + (r * c + p * math.sqrt(1 - c * c)) * l0
    return knick, a + r * d, (knick - a).normalized(), (a + r * d - knick).normalized(), p


def richte(ort, runter, vorn=(0, -1, 0)):
    """Glied, das im Modell nach -Z zeigt, in Richtung runter stellen."""
    return Matrix.Translation(ort) @ drehung((0, 0, -1), (0, -1, 0), runter, vorn)


class Mensch:
    """Knetfigur, 1.75 m gross. art = 'viktor', 'nico' oder Farben für Statisten."""

    def __init__(self, name, art, bahn, gross=1.0, einfach=False):
        self.name, self.art, self.bahn, self.gross, self.einfach = name, art, bahn, gross, einfach
        self.teile = {}
        viktor, nico = art == "viktor", art == "nico"
        haut = {"viktor": "#d99a78", "nico": "#e8a883"}.get(art) if isinstance(art, str) else art.get("haut", "#8d8fa6")
        ober = {"viktor": "#141d38", "nico": "#e2521a"}.get(art) if isinstance(art, str) else art.get("ober", "#4b5068")
        hose = {"viktor": "#111830", "nico": "#2c4a78"}.get(art) if isinstance(art, str) else art.get("hose", "#33374a")
        schuh = {"viktor": "#0b0907", "nico": "#f2eee6"}.get(art) if isinstance(art, str) else art.get("schuh", "#22242f")
        self.haut = stoff(f"haut{haut}", haut, .48, haut=.25, korn=.05, korngroesse=25)
        self.ober = stoff(f"ober{ober}", ober, .74, korn=.16, korngroesse=70)
        self.hose = stoff(f"hose{hose}", hose, .78, korn=.14, korngroesse=70)
        self.schuh = stoff(f"schuh{schuh}", schuh, .3 if viktor else .5, lack=.6 if viktor else 0)
        self.l_arm, self.l_bein = (.26, .245), (.325, .325)
        self.schulter_x = .195 if viktor else .18
        self._koerper(viktor, nico)
        self._kopf(viktor, nico)
        if viktor:
            self._anzug()
        if nico:
            self._pulli()

    def teil(self, name, mesh, mat, eltern=None, mx=None):
        o = objekt(f"{self.name}.{name}", mesh, mat)
        if eltern:
            o.parent = self.teile[eltern] if isinstance(eltern, str) else eltern
            if mx is not None:
                o.matrix_local = mx
        else:
            self.teile[name] = o
        return o

    def _koerper(self, viktor, nico):
        n = 20 if self.einfach else 40
        b = 1.08 if viktor else 1.0
        # Rumpf: Nullpunkt an der Hüfte
        self.teil("rumpf", loft("rumpf", [(-.055, .02, .02), (-.05, .09 * b, .07), (-.03, .135 * b, .098), (.02, .152 * b, .108, 2.3), (.12, .15 * b, .11, 2.3), (.24, .165 * b, .118, 2.3), (.34, .188 * b, .118, 2.4),
                                          (.41, .196 * b, .108, 2.3), (.452, .170 * b, .092), (.49, .095, .075), (.515, .062, .06), (.52, .02, .02)], n), self.ober)
        self.teil("becken", loft("becken", [(-.12, .02, .02), (-.115, .08, .07), (-.09, .125 * b, .095), (-.02, .142 * b, .102, 2.3), (.03, .14 * b, .10, 2.2), (.04, .02, .02)], n), self.hose)
        self.teil("hals", kapsel("hals", .12, .054, .058, n), self.haut)
        for s in "lr":
            a, u = self.l_arm
            self.teil("oberarm_" + s, kapsel("oa", a, .064, .052, n), self.ober)
            self.teil("unterarm_" + s, kapsel("ua", u - .03, .0535, .047, n), self.ober)
            o, u = self.l_bein
            self.teil("oberschenkel_" + s, kapsel("os", o, .086, .066, n), self.hose)
            self.teil("unterschenkel_" + s, loft("us", [(-u - .005, .03, .03), (-u, .066, .066), (-u + .03, .068, .068), (-u / 2, .066, .066), (0, .067, .067), (.03, .06, .06), (.055, .038, .038), (.067, .01, .01)], n), self.hose)
            schuh = loft("schuh", [(-.062, .05, .115, 2.6, 0, -.055), (-.055, .058, .125, 2.6, 0, -.055), (-.03, .06, .128, 2.5, 0, -.055), (0, .054, .11, 2.4, 0, -.045), (.022, .047, .078, 2.2, 0, -.02), (.04, .045, .055, 2, 0, 0), (.06, .044, .046, 2, 0, 0)], n)
            self.teil("fuss_" + s, schuh, self.schuh)
            if nico and not self.einfach:
                self.teil("sohle_" + s, loft("sohle", [(-.068, .054, .122, 2.6, 0, -.055), (-.064, .062, .131, 2.6, 0, -.055), (-.045, .062, .131, 2.6, 0, -.055), (-.042, .05, .12, 2.6, 0, -.055)], n), stoff("sohle", "#e9e4d8", .6), "fuss_" + s)
            if self.einfach:
                self.teil("hand_" + s, kugel("hand", .05, .032, .062, 16, 10), self.haut)
                continue
            # Hand: Finger zeigen im Modell nach -Z, Handfläche nach -Y
            v = 1 if s == "l" else -1
            self.teil("hand_" + s, loft("hand", [(-.092, .01, .008), (-.088, .034, .018, 2.6), (-.07, .043, .024, 2.6), (-.035, .043, .026, 2.5), (-.008, .034, .026), (.02, .028, .026), (.03, .01, .01)], 28), self.haut)
            for i, (x, lang) in enumerate(((-.030, .046), (-.0, .052), (.029, .045))):
                r = .0152
                self.teil(f"f{i}a_{s}", kapsel("fa", lang * .55, r, r * .97, 16, 5), self.haut)
                self.teil(f"f{i}b_{s}", kapsel("fb", lang * .5, r * .97, r * .86, 16, 5), self.haut)
                self.teile[f"f{i}a_{s}"]["x"], self.teile[f"f{i}a_{s}"]["l"] = -x * v, lang * .55
            self.teil(f"da_{s}", kapsel("da", .034, .0175, .0162, 16, 5), self.haut)
            self.teil(f"db_{s}", kapsel("db", .026, .0162, .0145, 16, 5), self.haut)

    def _kopf(self, viktor, nico):
        ringe, n = [], 32 if self.einfach else 56
        hoch, breit, tief = (.205, .158, .168) if viktor else (.195, .163, .168)
        for a in np.linspace(.02, math.pi - .02, 22 if self.einfach else 40):
            z = -math.cos(a)
            r = math.sin(a) ** mische(.82, .62 if viktor else .70, sanft(-z * 1.6))
            kinn = 1 - (.15 if viktor else .19) * sanft(-z) + .02 * z
            ringe.append((z * hoch, breit * r * kinn, tief * r * (1 - .10 * sanft(-z)), 2.15, 0, -.012 * sanft(-z)))
        m = loft("kopf", ringe, n)
        self.teil("kopf", m, self.haut)
        if self.einfach:
            au = stoff("auge_einfach", "#0c0d12", .15)
            for v in (1, -1):
                self.teil(f"punkt{v}", kugel("p", .017, .01, .026, 12, 8), au, "kopf", lage((v * .055, -.158, .02)))
            if isinstance(self.art, dict) and self.art.get("haar"):
                self.teil("haar", kugel("h", breit * 1.07, tief * 1.08, hoch * .86, 40, 26), stoff("haar" + self.art["haar"], self.art["haar"], .8), "kopf", lage((0, .035, .062)))
            return
        self.bvh = BVHTree.FromPolygons([v.co.copy() for v in m.vertices], [tuple(p.vertices) for p in m.polygons])
        self._augen(viktor)
        self._mund()
        # Nase und Ohren
        if viktor:
            self.teil("nase", vnetz("nase", [(kugel("n", .027, .036, .024), lage((0, -.176, -.012))), (kugel("n", .017, .024, .042), lage((0, -.160, .022), (R(-14), 0, 0))), (kugel("n", .016), lage((.019, -.166, -.016))), (kugel("n", .016), lage((-.019, -.166, -.016)))], self.haut, .0035, 8), None, "kopf", lage())
        else:
            self.teil("nase", kugel("n", .021, .024, .019), self.haut, "kopf", lage((0, -.172, -.010)))
        for v in (1, -1):
            self.teil(f"ohr{v}", vnetz("ohr", [(kugel("o", .016, .034, .046 if viktor else .040), lage())], self.haut, .004, 4), None, "kopf", lage((v * (breit - .002), .008, -.002), (0, R(v * 8), R(v * -22))))
        self._haare(viktor)

    def _augen(self, viktor):
        self.r = .037
        self.augen_ort = (.058, -.128, .034)
        iris = "#3f7fb5" if viktor else "#6a3d1c"
        m = bpy.data.materials.new("auge" + self.name)
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        b = n["Principled BSDF"]
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .25, 1, .03
        tc, norm, punkt, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeValToRGB")
        norm.operation, punkt.operation = "NORMALIZE", "DOT_PRODUCT"
        punkt.inputs[1].default_value = (0, -1, 0)
        l.new(tc.outputs["Object"], norm.inputs[0]), l.new(norm.outputs[0], punkt.inputs[0]), l.new(punkt.outputs["Value"], ramp.inputs[0]), l.new(ramp.outputs[0], b.inputs["Base Color"])
        from welt import farbe
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = .845, farbe("#f4f1ea")
        e[1].position, e[1].color = .853, farbe("#1a120c")
        for p, c in ((.868, iris), (.945, iris), (.952, "#050506"), (1.0, "#050506")):
            x = e.new(p)
            x.color = farbe(c)
        # Lid: halbe Schale, dreht sich um die Augenachse
        def schale(r, winkel=math.pi / 2):
            p, f, na, nb = [], [], 28, 12
            for rr in (r, r * .965):
                for j in range(nb + 1):
                    t = winkel * j / nb
                    for i in range(na):
                        a = 2 * math.pi * i / na
                        p.append((rr * math.cos(t) * math.cos(a), rr * math.cos(t) * math.sin(a), rr * math.sin(t)))
            k = (nb + 1) * na
            for j in range(nb):
                for i in range(na):
                    q = (j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i)
                    f += [q, tuple(k + x for x in reversed(q))]
            f += [(i, k + i, k + (i + 1) % na, (i + 1) % na) for i in range(na)]
            return netz("lid", p, f)
        lidfarbe = stoff("lid" + self.name, "#c98763" if viktor else "#dc9871", .5, haut=.2)
        braue = stoff("braue" + self.name, "#eceae4" if viktor else "#1d1410", .8, korn=.4, korngroesse=90)
        for s, v in (("l", 1), ("r", -1)):
            x, y, z = self.augen_ort
            self.teil("auge_" + s, kugel("auge", self.r, n=40, k=28), m)
            self.teil("lid_o_" + s, schale(self.r * 1.075), lidfarbe)
            self.teil("lid_u_" + s, schale(self.r * 1.06), lidfarbe)
            r = .0135 if viktor else .0095
            teile = [(kugel("b", r * 1.15, r * .8, r * (1 - .25 * abs(u) ** 2)), lage((u * .036, abs(u) ** 2 * .010, -.010 * u * u))) for u in np.linspace(-1, 1, 9)]
            self.teil("braue_" + s, vnetz("braue", teile, braue, .003, 5), None)

    def _mund(self):
        """Der Mund ist ein flaches Netz, das auf der Haut klebt. Formen: hoch, breit, lächeln, schief. Geschlossen bleibt eine feine Linie."""
        nu, nv = 61, 45
        us, vs = np.linspace(-1, 1, nu), np.linspace(-1, 1, nv)
        def punkte(offen=0.0, breit=0.0, kurve=0.0, schief=0.0):
            p = []
            for v in vs:
                for u in us:
                    x = u * (.044 + .016 * breit)
                    rund = math.sqrt(max(0, 1 - u * u))
                    z = min(v, .42) * .0030 * rund + kurve * (.016 * u * u - .006) + schief * .014 * max(0, -u) ** 1.5 - .001
                    z += offen * rund * (v * .012 if v > 0 else v * .034)
                    p.append((x, 0, z))
            return p
        f = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]
        m = netz("mund", punkte(), f)
        zahn = stoff("zahn", "#f3eee2", .3, lack=.4)
        tief = stoff("mundtief", "#3a0f12", .7)
        zunge = stoff("zunge", "#b8433f", .45)
        o = self.teil("mund", m, [tief, zahn, zunge], "kopf", lage((0, -.30, -.088 if self.art == "viktor" else -.080)))
        for k, p in enumerate(m.polygons):
            j, i = divmod(k, nu - 1)
            v, u = (vs[j] + vs[j + 1]) / 2, (us[i] + us[i + 1]) / 2
            p.material_index = 1 if v > .42 and abs(u) < .90 else 2 if v < -.35 and (u / .7) ** 2 + ((v + 1.05) / .62) ** 2 < 1 else 0
        o.shape_key_add(name="Basis")
        for name, k in (("offen", dict(offen=1)), ("breit", dict(breit=1)), ("kurve", dict(kurve=1)), ("schief", dict(schief=1))):
            s = o.shape_key_add(name=name)
            s.slider_min, s.slider_max = -2, 2
            s.data.foreach_set("co", np.array(punkte(**k), np.float32).ravel())
        # Lippe: feiner Wulst rundherum
        w = o.modifiers.new("haut", "SHRINKWRAP")
        w.target, w.wrap_method, w.use_project_y, w.use_negative_direction, w.use_positive_direction, w.offset = self.teile["kopf"], "PROJECT", True, False, True, .0022
        self.mundnetz = m

    def _haare(self, viktor):
        t = []
        def locke(von, ueber, nach, r1, r2, flach=1.0, n=26):
            """Eine Strähne: glatter Bogen über drei Punkte, läuft spitz zu."""
            a, c, b = V(von), V(ueber), V(nach)
            for u in np.linspace(0, 1, n):
                p = a * (1 - u) ** 2 + c * (2 * u * (1 - u)) + b * u * u
                r = mische(r1, r2, u ** 1.6)
                t.append((kugel("k", r, r, r * flach, 14, 9), lage(p)))
        if viktor:
            self.teil("haar", self._scheitel(), stoff("haarviktor", "#e2e2e0", .5, korn=.12, korngroesse=30), "kopf", lage())
            m = bpy.data.objects[f"{self.name}.haar"].modifiers.new("weich", "SMOOTH")
            m.factor, m.iterations = .5, 6
            return
        else:  # voller dunkler Schopf, fällt schräg in die Stirn
            t.append((kugel("k", .166, .156, .158, 40, 24), lage((0, .038, .062))))
            for x0, x1, z1, r in ((-.105, -.150, .070, .046), (-.055, -.098, .082, .052), (.005, -.040, .092, .056), (.062, .030, .096, .054), (.110, .098, .086, .048), (.135, .146, .060, .036)):
                h = math.sqrt(max(0, 1 - (x0 / .2) ** 2))
                locke((x0, .035, .185 * h + .025), (x0 * .95, -.150, .262 * h + .012), (x1, -.168 * math.sqrt(max(.1, 1 - (x1 / .185) ** 2)), z1), r, .012)
            for x, y, dx, r in ((-.085, .055, -.050, .052), (-.015, .020, -.010, .058), (.060, .045, .045, .055), (.0, .110, .015, .055), (-.070, .115, -.035, .048), (.080, .115, .050, .048)):
                locke((x, y, .165), (x + dx * .2, y - .01, .262), (x + dx + .02, y + .050, .272), r, .010)
            for v in (1, -1):
                locke((v * .150, -.025, .070), (v * .162, -.055, .03), (v * .150, -.062, -.022), .024, .007)
                locke((v * .140, .050, .050), (v * .172, .09, .0), (v * .128, .100, -.070), .040, .012)
            for x in (-.075, 0, .075):
                locke((x, .140, .04), (x * 1.1, .185, -.02), (x * .9, .128, -.100), .052, .016)
            mat, korn, glatt = stoff("haarnico", "#2a1a10", .5, korn=.14, korngroesse=30), .0055, 5
        self.teil("haar", vnetz("haar", t, mat, korn, glatt), None, "kopf", lage())

    def _scheitel(self):
        """Streng nach hinten gekämmtes Haar: eine geschlossene Fläche über der Kopfhaut mit Kammspuren."""
        mitte, nt, np_ = V((0, 0, .02)), 150, 300
        # Haaransatz: Winkel von vorn (0) nach hinten (180) gegen Höhe
        ansatz = ((0, .098), (18, .106), (34, .128), (48, .110), (60, .062), (69, .010), (74, -.028), (80, -.030), (85, .030), (93, .052), (104, .040), (114, -.020), (128, -.085), (150, -.115), (180, -.120))
        def hoehe(w):
            for (w0, h0), (w1, h1) in zip(ansatz, ansatz[1:]):
                if w <= w1:
                    return mische(h0, h1, sanft((w - w0) / (w1 - w0)))
            return ansatz[-1][1]
        p, f = [], []
        for i in range(nt + 1):
            th = mische(.0, R(148), i / nt)
            for j in range(np_):
                ph = 2 * math.pi * j / np_
                d = V((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)))
                haut = self.bvh.ray_cast(mitte, d)[0]
                haut = haut if haut else mitte + d * .16
                w = math.degrees(abs(math.atan2(haut.x, -haut.y))) if math.hypot(haut.x, haut.y) > 1e-5 else 180
                u = (haut.z - hoehe(w)) / .040
                k = klemme(u)
                rund = math.sqrt(max(0, 1 - (1 - k) ** 2))
                oben, vorn = sanft((haut.z - .06) / .11), sanft((-haut.y + .02) / .13)
                voll = .021 + .016 * oben + .017 * oben * vorn
                # Kammspuren laufen von der Stirn nach hinten, Scheitel leicht links
                q = math.atan2(haut.x + .035, max(.02, haut.z + .11)) * 13
                spur_ = abs(math.sin(q)) ** .7
                ruhig = klemme((.150 - haut.y) / .05)
                dick = mische(-.014, voll - .0075 * (1 - spur_) * ruhig * k, rund) if u > 0 else -.014
                p.append(haut + d * dick)
        for i in range(nt):
            for j in range(np_):
                q = (j + 1) % np_
                f.append((i * np_ + j, (i + 1) * np_ + j, (i + 1) * np_ + q, i * np_ + q))
        return netz("haar", p, f)

    def _aufkleber(self, name, umriss, mat, abstand=.003, dick=.006, eltern="rumpf"):
        """Legt eine flache Form vorn auf den Rumpf."""
        m = bpy.data.meshes.new(name)
        import bmesh
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, -.4, z)) for x, z in umriss])
        bmesh.ops.triangulate(bm, faces=[f])
        for _ in range(4):
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        rumpf = self.teile["rumpf"].data
        baum = BVHTree.FromPolygons([v.co.copy() for v in rumpf.vertices], [tuple(p.vertices) for p in rumpf.polygons])
        for v in bm.verts:
            t = baum.ray_cast(V((v.co.x, -.5, v.co.z)), V((0, 1, 0)))
            v.co.y = (t[0].y if t[0] else -.05) - abstand
        r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, -dick, 0), verts=[x for x in r["geom"] if isinstance(x, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m)
        bm.free()
        return self.teil(name, m, mat, eltern, lage())

    def _anzug(self):
        hemd, krawatte, revers = stoff("hemd", "#f1efe9", .7), stoff("krawatte", "#b3121d", .42, korn=.2, korngroesse=120), stoff("revers", "#1c2849", .5, korn=.1)
        self._aufkleber("hemd", [(-.060, .50), (.060, .50), (.052, .44), (0, .17), (-.052, .44)], hemd, .001, .003)
        self.teil("stehkragen", loft("sk", [(-.02, .080, .075), (.0, .073, .070), (.022, .066, .066), (.026, .060, .060)], 40), hemd, "rumpf", lage((0, .004, .497)))
        self.teil("kragenschluss", kiste("ks", .072, .020, .040, .005), hemd, "rumpf", lage((0, -.062, .493)))  # sonst schaut über der Krawatte der Anzug durch
        self._aufkleber("krawatte", [(-.013, .455), (.013, .455), (.027, .24), (0, .195), (-.027, .24)], krawatte, .004, .009)
        self._aufkleber("knoten", [(-.022, .492), (.022, .492), (.014, .452), (-.014, .452)], krawatte, .006, .015)
        for v in (1, -1):
            p = [(.058, .505), (.092, .478), (.112, .375), (.080, .355), (.012, .155), (.002, .165), (.046, .42)]
            self._aufkleber(f"revers{v}", [(v * x, z) for x, z in (p if v == 1 else reversed(p))], revers, .003, .009)
            # Kragen
            self.teil(f"kragen{v}", kiste("kr", .055, .012, .036, .005), hemd, "rumpf", lage((v * .034, -.066, .502), (R(-22), R(v * 24), R(v * 24))))
            self.teil(f"manschette{v}", kapsel("m", .012, .050, .050, 28), hemd, "unterarm_" + ("l" if v == 1 else "r"), lage((0, 0, -self.l_arm[1] + .032)))
        self._aufkleber("tuch", [(-.122, .335), (-.078, .335), (-.080, .362), (-.092, .350), (-.103, .368), (-.120, .352)], hemd, .004, .006)
        for z in (.10, .035):
            self.teil(f"knopf{z}", kugel("k", .011, .005, .011, 16, 8), stoff("knopf", "#0a0d18", .25, lack=.6), "rumpf", lage((0, self._vorn(0, z) - .002, z)))

    def _vorn(self, x, z):
        rumpf = self.teile["rumpf"].data
        t = BVHTree.FromPolygons([v.co.copy() for v in rumpf.vertices], [tuple(p.vertices) for p in rumpf.polygons]).ray_cast(V((x, -.5, z)), V((0, 1, 0)))
        return t[0].y if t[0] else -.1

    def _pulli(self):
        dunkel, band = stoff("pullidunkel", "#b93f10", .8, korn=.2), stoff("band", "#f4efe6", .7)
        kapuze = [(kugel("k", .030, n=14, k=8), lage((.112 * math.cos(a), .014 + .088 * math.sin(a), .492 + .022 * math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 34)[:-1]]
        kapuze += [(kugel("k", .085, .055, .085), lage((0, .115, .43)))]
        self.teil("kapuze", vnetz("kapuze", kapuze, self.ober, .007, 8), None, "rumpf", lage())
        for v in (1, -1):
            y = self._vorn(v * .035, .40)
            self.teil(f"schnur{v}", kapsel("s", .10, .0055, .0065, 12, 4), band, "rumpf", lage((v * .036, y - .009, .455), (R(7), 0, 0)))
        self._aufkleber("tasche", [(-.085, .06), (.085, .06), (.085, .13), (.055, .185), (-.055, .185), (-.085, .13)], dunkel, .001, .010)
        for s in "lr":
            self.teil("bund_" + s, kapsel("b", .016, .052, .050, 28), dunkel, "unterarm_" + s, lage((0, 0, -self.l_arm[1] + .045)))
        self.teil("saum", loft("saum", [(-.045, .135, .10, 2.3), (-.04, .150, .112, 2.3), (-.005, .157, .115, 2.3), (.0, .145, .105, 2.3)], 40), dunkel, "rumpf", lage())

    # ---------- Bewegen ----------
    def stelle(self, b, t, p, wo, blick=None):
        """Stellt die Figur ins Bild b. p = Pose, wo = (x, y, z, Blickwinkel in Grad), blick = Punkt in der Welt."""
        s0 = sum(map(ord, self.name)) % 97
        B, g = self.bahn, self.gross
        W = wo if isinstance(wo, Matrix) else Matrix.Translation(wo[:3]) @ Matrix.Rotation(R(wo[3]), 4, "Z") @ Matrix.Scale(g, 4)
        atem = math.sin(t * 1.9 + s0)
        ein = {}
        h = V((p["huefte"][0] + rausche(t * .4, s0) * .010, -p["huefte"][1], .715 + p["huefte"][2] + atem * .0015))
        rumpf = Matrix.Translation(h) @ lage((0, 0, 0), (p["beug"] + rausche(t * .35, s0 + 1) * .02, p["kipp"] + rausche(t * .3, s0 + 2) * .015, p["dreh"] + rausche(t * .3, s0 + 3) * .03))
        ein["rumpf"], ein["becken"] = rumpf, Matrix.Translation(h) @ lage((0, 0, 0), (p["beug"] * .3, 0, p["dreh"] * .4))
        # Beine
        for s, v in (("l", 1), ("r", -1)):
            f = p["fuss" + s]
            hu = ein["becken"] @ V((v * .078, 0, -.045))
            ziel = V((v * f[0], -f[1], .068 + f[2]))
            kn, fu, d0, d1, pol = glied(hu, ziel, *self.l_bein, (v * p["knie"], -1, .1))
            ein["oberschenkel_" + s], ein["unterschenkel_" + s] = richte(hu, d0), richte(kn, d1)
            ein["fuss_" + s] = lage(fu, (p.get("fusskipp", 0), 0, v * p["fussdreh"]))
        # Kopf
        nick, kd, kk = p["nick"], p["kopf_dreh"], p["kopf_kipp"]
        hals = rumpf @ V((0, .005, .47))
        ax = ay = 0
        if blick is not None:
            lok = W.inverted() @ V(blick) - (hals + V((0, 0, .22)))
            gier, steig = math.atan2(lok.x, -lok.y), math.atan2(lok.z, math.hypot(lok.x, lok.y))
            kd += klemme(gier * .78, -1.25, 1.25)
            nick -= klemme(steig * .7, -.6, .6)
            ax, ay = klemme(gier - kd, -.42, .42), klemme(steig + nick, -.30, .30)
        rot = lage((0, 0, 0), (nick + rausche(t * .6, s0 + 4) * .035, kk + rausche(t * .5, s0 + 5) * .03, kd + rausche(t * .5, s0 + 6) * .04))
        ein["hals"] = Matrix.Translation(hals + V((0, 0, .085))) @ rumpf.to_3x3().to_4x4().lerp(rot, .5)
        kopf = Matrix.Translation(hals + V((0, 0, .055))) @ rot @ Matrix.Translation((0, -.012, .195))
        ein["kopf"] = kopf
        # Arme und Hände
        for s, v in (("l", 1), ("r", -1)):
            sp = lambda x: V((v * x[0], -x[1], x[2]))
            sch = rumpf @ V((v * self.schulter_x, .004, .388 + p["schulter"] * .05 + atem * .002))
            hz = p["h" + s]
            ziel = V((v * hz[0], -hz[1], hz[2])) + V((rausche(t * .7, s0 + 7 + v), rausche(t * .6, s0 + 9 + v), rausche(t * .8, s0 + 11 + v))) * .008
            # Hände dürfen nie in den Körper greifen
            q = rumpf.inverted() @ ziel
            if -.05 < q.z < .48:
                e = math.hypot(q.x / .215, q.y / .155)
                if e < 1 and e > 1e-3:
                    q.x, q.y = q.x / e, q.y / e
                    ziel = rumpf @ q
            el, ha, d0, d1, pol = glied(sch, ziel, *self.l_arm, sp(p["e" + s]))
            ein["oberarm_" + s], ein["unterarm_" + s] = richte(sch, d0, pol), richte(el, d1, pol)
            fi, fl = sp(p["f" + s]).normalized(), sp(p["p" + s]).normalized()
            # Handgelenk höchstens 75 Grad abknicken
            w = d1.angle(fi, 0)
            if w > R(75):
                fi = d1.slerp(fi, R(75) / w) if w < 3.1 else d1
            hand = Matrix.Translation(ha) @ drehung((0, 0, -1), (0, -1, 0), fi, fl)
            ein["hand_" + s] = hand
            if self.einfach:
                continue
            griff, zeig = p["griff_" + s], p["zeig_" + s]
            for i in range(3):
                a = self.teile[f"f{i}a_{s}"]
                innen = (i == 0)
                k = griff * (1 - zeig) if innen else griff
                m0 = hand @ lage((a["x"], -.002, -.083), (-k * 1.45 - .08, 0, a["x"] * -2.2 * (1 - k)))
                ein[f"f{i}a_{s}"], ein[f"f{i}b_{s}"] = m0, m0 @ lage((0, 0, -a["l"]), (-k * 1.5 - .12, 0, 0))
            d = mische(.25, 1.0, griff)
            m0 = hand @ lage((v * -.036, -.010, -.030), (-.35 - .75 * d, v * (.95 - .75 * d), 0))
            ein["da_" + s], ein["db_" + s] = m0, m0 @ lage((0, 0, -.034), (-.25 - .5 * d, 0, 0))
        # Gesicht
        if not self.einfach:
            zu = 0
            for i in range(int(t / 2.7) - 1, int(t / 2.7) + 2):
                d = t - (i + .5 + rausche(i * 3.7, s0) * .45) * 2.7
                if -.07 < d < .13:
                    zu = max(zu, sanft(1 + d / .07 if d < 0 else 1 - d / .13))
            sprung = math.floor(t * 1.2 + s0 * .1)
            ax += p["blick_x"] + rausche(sprung * 5.3, s0) * .05
            ay += p["blick_z"] + rausche(sprung * 3.1, s0 + 3) * .03
            for s, v in (("l", 1), ("r", -1)):
                x, y, z = self.augen_ort
                ort = Matrix.Translation((v * x, y, z))
                ein["auge_" + s] = kopf @ ort @ lage((0, 0, 0), (-ay, 0, ax))
                kante = mische(mische(R(-26), R(46), klemme(p["lid_" + s], 0, 1.3)) + ay * .55, R(-26), zu)
                schraeg = R(v * 7)
                ein["lid_o_" + s] = kopf @ ort @ lage((0, 0, 0), (-kante, schraeg, 0))
                u = mische(mische(R(48), R(18), klemme(p["unten"])), R(24), zu)
                ein["lid_u_" + s] = kopf @ ort @ lage((0, 0, 0), (math.pi + u, schraeg, 0))
                bz = z + self.r * 1.28 + p["braue_" + s] * .020 - zu * .004
                t0 = self.bvh.ray_cast(V((v * x, -.4, bz)), V((0, 1, 0)))
                by = t0[0].y if t0[0] else -.14
                ein["braue_" + s] = kopf @ lage((v * (x + .002), by - .009, bz), (R(-12), -v * p["braue_d" + s] * 1.4 + v * R(4), v * R(20)))
            k = self.mundnetz.shape_keys.key_blocks
            for name, w in (("offen", klemme(p["mund"])), ("breit", klemme(p["breit"], -1.2, 1)), ("kurve", klemme(p["laecheln"], -1, 1.2) * (1 - .45 * klemme(p["mund"]))), ("schief", p["schief"] * (1 - .6 * klemme(p["mund"])))):
                B.wert(self.mundnetz.shape_keys, f'key_blocks["{name}"].value', b, w)
        for n, m in ein.items():
            B.setze(self.teile[n], b, W @ m)
        self.letzte = {n: W @ m for n, m in ein.items()}
        return self.letzte

    def zeige(self, b, ja):
        def alle(o):
            yield o
            for c in o.children:
                yield from alle(c)
        for o in list(self.teile.values()):
            for x in alle(o):
                self.bahn.zeige(x, b, ja)


class Roboter:
    """Boxroboter mit Röhrenbildschirm als Kopf. Etwa 2 m hoch gebaut, wird mit gross zum Riesen."""

    def __init__(self, name, hexwert, text, bahn, gross=5.0, glut="#46ffb0"):
        self.name, self.bahn, self.gross, self.teile = name, bahn, gross, {}
        lack = stoff("lack" + name, hexwert, .32, metall=.25, lack=.7, korn=.03, korngroesse=8)
        dunkel = stoff("rmetall", "#23262e", .38, metall=.85)
        creme = stoff("rgehaeuse", "#d9cfb4", .5, korn=.05, korngroesse=20)
        glas = stoff("rglas", "#050a0c", .08, lack=1)
        hell = stoff("rglut" + name, glut, .5, glut=9)
        self.hell = hell
        t = self.teil
        t("rumpf", loft("r", [(0, .16, .13, 5), (.02, .2, .16, 5), (.16, .24, .18, 5), (.42, .34, .22, 5), (.56, .35, .22, 5), (.60, .30, .19, 5)], 48), lack)
        t("brust", kiste("b", .34, .03, .13, .012), dunkel, "rumpf", lage((0, -.205, .43), (R(-3), 0, 0)))
        from welt import schrift
        s = schrift(name + "text", text, .115, stoff("rtext", "#fff6de", .5, glut=1.6), (0, -.224, .43), tief=.004)
        s.parent = self.teile["rumpf"]
        for i in range(4):
            t(f"niete{i}", kugel("n", .014, .008, .014, 12, 8), dunkel, "rumpf", lage(((-1, 1)[i % 2] * .15, -.223, .43 + (-1, 1)[i // 2] * .045)))
        t("becken", loft("p", [(-.14, .11, .10, 4), (-.12, .15, .125, 4), (0, .17, .13, 4), (.03, .15, .12, 4)], 40), dunkel)
        t("hals", kapsel("h", .12, .07, .07), dunkel)
        t("kopf", kiste("k", .44, .34, .36, .05, 5), creme)
        t("rahmen", kiste("k", .39, .04, .30, .03, 4), dunkel, "kopf", lage((0, -.165, 0)))
        t("schirm", loft("s", [(-.004, .165, .118, 4.5), (0, .165, .118, 4.5), (.012, .15, .105, 4), (.02, .08, .06, 3), (.022, .01, .01)], 40), glas, "kopf", lage((0, -.183, 0), (R(90), 0, 0)))
        for v in (1, -1):
            t("aug_" + ("l" if v == 1 else "r"), kiste("a", .062, .012, .062, .008), hell)
            t(f"kn{v}", kapsel("kn", .03, .03, .03, 20), dunkel, "kopf", lage((v * .235, 0, 0), (0, R(90), 0)))
        t("mund", kiste("m", .15, .012, .022, .006), hell)
        t("antenne", kapsel("an", .16, .008, .006, 12), dunkel, "kopf", lage((.10, .05, .33)))
        t("lampe", kugel("l", .022), stoff("rlampe" + name, hexwert, .4, glut=6), "kopf", lage((.10, .05, .345)))
        for s in "lr":
            t("schulter_" + s, kugel("s", .115), lack)
            t("oberarm_" + s, kapsel("oa", .27, .065, .06), dunkel)
            t("unterarm_" + s, loft("ua", [(-.27, .075, .075, 3), (-.25, .09, .09, 3), (-.05, .08, .08, 3), (.03, .07, .07, 3), (.05, .03, .03)], 32), lack)
            hs = verschmelze(name + "hs" + s, [(kugel("h", .135, .145, .15), lage((0, 0, -.10))), (kugel("h", .10, .10, .09), lage((0, 0, .0))), (kugel("h", .05, .06, .075), lage((-.10 if s == "l" else .10, -.07, -.07)))], stoff("handschuh" + name, hexwert, .28, lack=.8), .012, 5)
            self.teile["faust_" + s] = hs
            t("bund_" + s, kapsel("bu", .035, .112, .112, 40), stoff("rweiss", "#efe9da", .6), "faust_" + s, lage((0, 0, .085)))
            t("ellbogen_" + s, kugel("e", .088), lack)
            t("oberschenkel_" + s, kapsel("os", .30, .085, .075), dunkel)
            t("unterschenkel_" + s, loft("us", [(-.32, .10, .10, 3), (-.29, .11, .11, 3), (-.05, .09, .09, 3), (.04, .08, .08, 3), (.06, .03, .03)], 32), lack)
            t("fuss_" + s, loft("f", [(-.10, .11, .19, 4, 0, -.05), (-.09, .125, .205, 4, 0, -.05), (-.03, .12, .19, 4, 0, -.045), (.02, .09, .12, 3, 0, 0), (.04, .05, .05, 3, 0, 0)], 36), dunkel)

    teil = Mensch.teil

    def stelle(self, b, t, p, wo):
        """p: huefte, beug, dreh, kipp, nick, kopf_dreh, kopf_kipp, hl/hr (Fäuste), fussl/fussr, auge (0..1 offen), mund"""
        q = dict(huefte=(0, 0, 0), beug=.12, dreh=0, kipp=0, nick=0, kopf_dreh=0, kopf_kipp=0, hl=(.16, .42, 1.18), hr=(.14, .34, 1.12), fussl=(.20, .16, 0), fussr=(.22, -.14, 0), auge=1.0, auge_dreh=.18, mund=1.0)
        q.update(p)
        p = q
        W = Matrix.Translation(wo[:3]) @ Matrix.Rotation(R(wo[3]), 4, "Z") @ Matrix.Scale(self.gross, 4)
        h = V((p["huefte"][0], -p["huefte"][1], .72 + p["huefte"][2]))
        rumpf = Matrix.Translation(h) @ lage((0, 0, .04), (p["beug"], p["kipp"], p["dreh"]))
        ein = {"rumpf": rumpf, "becken": Matrix.Translation(h) @ lage((0, 0, 0), (p["beug"] * .3, 0, p["dreh"] * .4))}
        for s, v in (("l", 1), ("r", -1)):
            hu = ein["becken"] @ V((v * .11, 0, -.06))
            f = p["fuss" + s]
            kn, fu, d0, d1, _ = glied(hu, V((v * f[0], -f[1], .10 + f[2])), .30, .32, (v * .25, -1, .1))
            ein["oberschenkel_" + s], ein["unterschenkel_" + s], ein["fuss_" + s] = richte(hu, d0), richte(kn, d1), lage(fu, (0, 0, v * .2))
            sch = rumpf @ V((v * .37, 0, .50))
            ha = p["h" + s]
            el, e, d0, d1, pol = glied(sch, V((v * ha[0], -ha[1], ha[2])), .27, .29, (v * .9, .2, -.8))
            ein["schulter_" + s], ein["oberarm_" + s], ein["unterarm_" + s] = Matrix.Translation(sch), richte(sch, d0, pol), richte(el, d1, pol)
            ein["faust_" + s], ein["ellbogen_" + s] = richte(e, d1, pol), Matrix.Translation(el)
        hals = rumpf @ V((0, 0, .60))
        ein["hals"] = Matrix.Translation(hals + V((0, 0, .09)))
        kopf = Matrix.Translation(hals + V((0, 0, .05))) @ lage((0, 0, 0), (p["nick"], p["kopf_kipp"], p["kopf_dreh"])) @ Matrix.Translation((0, 0, .21))
        ein["kopf"] = kopf
        for s, v in (("l", 1), ("r", -1)):
            ein["aug_" + s] = kopf @ lage((v * .072, -.206, .028), (0, -v * p["auge_dreh"], 0), (1, 1, max(.06, p["auge"])))
        ein["mund"] = kopf @ lage((0, -.206, -.062), (0, 0, 0), (p["mund"], 1, 1))
        for n, m in ein.items():
            self.bahn.setze(self.teile[n], b, W @ m)
        self.letzte = {n: W @ m for n, m in ein.items()}
        return self.letzte
