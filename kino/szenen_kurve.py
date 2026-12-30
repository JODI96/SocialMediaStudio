"""Nachtstil, Film "Der Beweis, den kein Mensch gefunden hat": Birch und Swinnerton-Dyer.

Alle Kurven, Punkte, Brüche und Linien sind echt gerechnet, nichts ist gezeichnet.
"""
from math import isqrt, log
from szenen_schloss import *

KALT, WARM = "#ff6e68", "#ffb52e"
TAKT = 60 / 145  # ein Schlag von "Matryoshka II", das Lied beginnt bei 0 auf der Eins


def nacht(kraft=.30):
    """Nacht mit rötlichem Stich: Himmel, Boden und Menge warm, die weisse Figur bleibt neutral."""
    himmel("#34161f", "#0a0406", kraft)
    objekt("boden", kiste("b", 500, 500, .1, 0), stoff("nachtboden", "#1a0f14", .32, spiegel=.5), ort=(0, 0, -.05))
    stoff("menge", "#6e545e", .6)


def dulicht(kraft=1500):
    spot("dulicht", (0, -1.4, 9), (0, .1, .8), kraft, 17, "#fff4f0", .55, .15)
    flaeche("kante", (-6, 9, 7), (0, 0, 1), 500, 4, "#ff5f74"), flaeche("vorn", (3, -5, 4), (0, 2, 1), 90, 3, "#ff9aa0")


def takt(t, teile=1):
    """Nächster Schlag (teile=2: halber Schlag)."""
    return round(t * teile / TAKT) * TAKT / teile


class Puls:
    """Kamera, die im Takt mitgeht: auf jedem Schlag ein kleiner Ruck nach vorn und etwas mehr Licht, auf der Eins mehr."""

    def __init__(self, K, B):
        self.K, self.B = K, B

    def stelle(self, b, t, von, nach, mm=35, *a, **k):
        n = math.floor(t / TAKT + .02)
        x = math.exp(-max(0, t / TAKT - n) * 3.6) * (1 if n % 4 == 0 else .45)
        self.B.wert(bpy.context.scene, "view_settings.exposure", b, .26 * x)
        self.K.stelle(b, t, von, nach, mm * (1 + .026 * x), *a, **k)

    @property
    def von(self):
        return self.K.von


def ohne_wischer(B):
    """Versteckte Dinge warten winzig klein an dem Ort, wo sie auftauchen. Sonst zieht die Unschärfe einen Strich quer durchs Bild."""
    schreibe = B.schreibe

    def neu():
        for _, l in B.lage.values():
            weg = [m.translation.z < -50 and m.to_scale().x < .01 for _, m in l]
            for i, w in enumerate(weg):
                j = i + 1 if i + 1 < len(l) and not weg[i + 1] else i - 1 if i and not weg[i - 1] else None
                if w and j is not None:
                    p, q, _ = l[j][1].decompose()
                    l[i] = (l[i][0], Matrix.LocRotScale(p, q, V((WEG, WEG, WEG))))
        schreibe()
    B.schreibe = neu


def imtakt(f):
    def bau(c, B, K, nr):
        ohne_wischer(B)
        return f(c, B, Puls(K, B), nr)
    return bau
# Dreieck mit Fläche 157 (Don Zagier): Zähler und Nenner der drei Seiten
S157 = (("6803298487826435051217540", "411340519227716149383203"), ("411340519227716149383203", "21666555693714761309610"),
        ("224403517704336969924557513090674863160948472041", "8912332268928859588025535178967163570016480830"))


# ---------- Bausteine ----------
class Linie:
    """Leuchtende Linie, die sich selber zeichnet."""

    def __init__(self, name, B, punkte, dick, mat, eltern=None):
        self.B, self.o = B, rohr(name, punkte, dick, mat, eltern, False)
        self.o.data.bevel_factor_mapping_end = "SPLINE"

    def stelle(self, b, f):
        self.B.wert(self.o.data, "bevel_factor_end", b, klemme(f, .002, 1))
        self.B.zeige(self.o, b, f > .002)


def neon(name, f="#fff0ee", glut=7, gf=KALT):
    return stoff(name, f, .4, glut=glut, glutfarbe=gf)


def tafelstoff(name="tafelweiss", f="#ffffff", glut=3.2, gf="#ffe2de"):
    return stoff(name, f, .5, glut=glut, glutfarbe=gf)


def kurvenpunkte(n, bis, y=.5, anzahl=140):
    """y² = x³ - n²x: links das Oval, rechts der offene Ast."""
    f = lambda x: math.sqrt(max(0, x ** 3 - n * n * x)) * y
    links = [(x, f(x)) for x in (-n / 2 - n / 2 * math.cos(a) for a in np.linspace(0, math.pi, anzahl))]
    r = [n + (bis - n) * u * u for u in np.linspace(0, 1, anzahl)]
    return links + [(x, -z) for x, z in links[::-1]], [(x, f(x)) for x in r[::-1]] + [(x, -f(x)) for x in r[1:]]


def bitcoinkurve(bis=5.2, y=.5, anzahl=160):
    """y² = x³ + 7, die Kurve hinter jeder Bitcoin-Unterschrift."""
    x0 = -7 ** (1 / 3)
    r = [x0 + (bis - x0) * u * u for u in np.linspace(0, 1, anzahl)]
    f = lambda x: math.sqrt(max(0, x ** 3 + 7)) * y
    return [(x, f(x)) for x in r[::-1]] + [(x, -f(x)) for x in r[1:]]


def zaehlung(n, bis=3000):
    """Birch und Swinnerton-Dyer: Produkt von Np/p über die Primzahlen, für y² = x³ - n²x."""
    p_, aus = 1.0, []
    for p in range(3, bis):
        if any(p % d == 0 for d in range(2, isqrt(p) + 1)) or 2 * n % p == 0:
            continue
        x = np.arange(p, dtype=np.int64)
        s = np.bincount(x * x % p, minlength=p)
        p_ *= (1 + int(s[(x * x % p * x - n * n * x) % p].sum())) / p
        aus.append((log(log(p)), log(p_)))
    return aus


class Dreieck:
    """Neondreieck mit rechtem Winkel unten links, Mitte im Ursprung. texte: unten, links, schräg, innen."""

    def __init__(self, name, B, br, ho, mat, schriftstoff, texte, gross=1.9, dick=.24, innen=3.0):
        self.B, self.w = B, leer(name)
        e = [V((-br / 2, 0, -ho / 2)), V((br / 2, 0, -ho / 2)), V((-br / 2, 0, ho / 2))]
        self.l = [Linie(name + "l" + str(i), B, [e[a], e[c]], dick, mat, self.w) for i, (a, c) in enumerate(((0, 1), (0, 2), (1, 2)))]
        k = min(br, ho) * .12
        self.ecke = Linie(name + "e", B, [e[0] + V((k, 0, 0)), e[0] + V((k, 0, k)), e[0] + V((0, 0, k))], dick * .45, mat, self.w)
        n = V((ho, 0, br)).normalized() * gross
        wo = [V((0, 0, -ho / 2 - gross * .95)), V((-br / 2 - gross * (.55 + .28 * len(texte[1])), 0, 0)), n * .95 + V((gross * .22 * (len(texte[2]) - 1), 0, 0)), V((-br * .19, 0, -ho * .17))]
        self.t = [schrift(name + "t" + str(i), x, innen if i == 3 else gross, schriftstoff, tief=.04, eltern=self.w) if x else None for i, x in enumerate(texte)]
        self.wo = wo

    def stelle(self, b, mx, seiten=(1, 1, 1), texte=(1, 1, 1, 1), ecke=1.0):
        self.B.setze(self.w, b, mx)
        for l, f in zip(self.l, seiten):
            l.stelle(b, f)
        self.ecke.stelle(b, ecke)
        for o, p, f in zip(self.t, self.wo, texte):
            if o:
                self.B.setze(o, b, lage(p, (R(90), 0, 0), max(WEG, f)))


class Auge:
    """Das Auge der KI: Mandel, Iris, Pupille."""

    def __init__(self, B, ort, g=1.0):
        self.B, self.g = B, g
        ei = leer("auge", ort)
        ei.scale = (g, g, g)
        ka, he = neon("augekalt", glut=5, gf="#ff7670"), stoff("augeheiss", "#ffffff", .4, glut=14, glutfarbe="#fff0ee")
        self.lid = leer("lid", eltern=ei)
        rohr("lidr", [(13 * math.cos(a), 0, 6.2 * math.copysign(abs(math.sin(a)) ** 1.35, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 73)], .22, ka, self.lid, False)
        self.iris = leer("iris", eltern=ei)
        for r, d in ((5.3, .22), (4.4, .10), (2.6, .10)):
            o = objekt("ring", reif("r", [(-d, r), (0, r + d), (d, r), (0, r - d)], 120), ka, self.iris)
            o.rotation_mode, o.rotation_euler = "XYZ", (R(90), 0, 0)
        objekt("strahlen", vereine("st", [(kiste("s", .07, .07, 1.45, .01, 1), Matrix.Rotation(i * 2 * math.pi / 44, 4, "Y") @ lage((0, 0, 3.5)), 0) for i in range(44)], [ka]), eltern=self.iris, glatt=False)
        objekt("pupille", kugel("p", 1.7, .5, 1.7, 48, 24), he, self.iris)

    def stelle(self, b, t, off, bx=0.0, bz=0.0):
        self.B.setze(self.lid, b, lage(gross=(1, 1, max(.02, off))) if off > .01 else lage(gross=WEG))
        g = 1 if off > .93 else max(WEG, off)
        self.B.setze(self.iris, b, lage((bx, .2, bz * off), (0, .25 * t, 0), (g, 1, g)))


class Koffer:
    """Geldkoffer, 9 breit. Offen schaut das Geld zur Kamera."""

    def __init__(self, B):
        self.B, self.w = B, leer("koffer")
        le, me = stoff("kofferleder", "#4a2e3a", .38, metall=.5, lack=.4), stoff("koffergold", "#e8a02c", .28, metall=.9)
        self.geld = stoff("geldschein", "#5fae63", .65, glut=.10, glutfarbe="#7dff8a")
        band = stoff("geldband", "#ffd36a", .5, glut=1.0, glutfarbe=WARM)
        t = [(kiste("b", 9, 6, .3, .12), lage((0, 0, -.95)), 0)]
        for x, y, bx, by in ((0, 2.85, 9, .3), (0, -2.85, 9, .3), (4.35, 0, .3, 6), (-4.35, 0, .3, 6)):
            t.append((kiste("r", bx, by, 1.7, .10), lage((x, y, -.25)), 0))
        t += [(kiste("m", .8, .16, .5, .05), lage((x, -3.02, .25)), 1) for x in (-2.8, 2.8)]
        objekt("kunten", vereine("ku", t, [le, me]), eltern=self.w, glatt=False)
        g = []
        for i in range(5):
            for j in range(3):
                p = lage((-3.32 + 1.66 * i, -1.78 + 1.78 * j, .18 + .05 * ((i * 3 + j) % 3)))
                g += [(kiste("g", 1.52, 1.66, .9, .05), p, 0), (kiste("s", 1.54, .42, .92, .03), p, 1)]
        objekt("kgeld", vereine("kg", g, [self.geld, band]), eltern=self.w, glatt=False)
        self.deckel = leer("deckel", (0, 3, .62), self.w)
        d = [(kiste("d", 9, 6, .3, .12), lage((0, -3, .45)), 0)]
        for x, y, bx, by in ((0, -.15, 9, .3), (0, -5.85, 9, .3), (4.35, -3, .3, 6), (-4.35, -3, .3, 6)):
            d.append((kiste("r", bx, by, .5, .08), lage((x, y, .22)), 0))
        objekt("kdeckel", vereine("kd", d, [le, me]), eltern=self.deckel, glatt=False)
        self.zahl = schrift("kzahl", "$1 000 000", 1.62, stoff("kofferzahl", "#ffe6a8", .4, glut=5, glutfarbe=WARM), (0, -3, .26), (math.pi, 0, 0), self.deckel, .03)
        griff = rohr("kgriff", [(-1.1, -3.0, -.2), (-1.1, -3.8, -.2), (1.1, -3.8, -.2), (1.1, -3.0, -.2)], .17, me, self.w, False)
        self.griff = griff

    def stelle(self, b, mx, offen):
        self.B.setze(self.w, b, mx)
        self.B.setze(self.deckel, b, lage((0, 3, .62), (-R(100) * offen, 0, 0)))


def blatt_(name, br, ho, zeilen, schwarz=0, kopf=None, samen=1):
    """Papierseite nach -Y mit gedruckten Zeilen. schwarz: Anteil geschwärzter Zeilen."""
    z = np.random.default_rng(samen)
    t = [(kiste("p", br, .05, ho, .03, 2), lage((0, 0, 0)), 0)]
    h = ho * .84 / zeilen
    for i in range(zeilen):
        y = ho * .40 - i * h
        if kopf and i < 2:
            continue
        lang = br * .82 * (1 if z.random() < .75 else z.uniform(.35, .8))
        zu = z.random() < schwarz
        t.append((kiste("z", lang, .02, h * (.72 if zu else .22), .004, 1), lage((-br * .41 + lang / 2, -.03, y)), 1))
    return vereine(name, t, [stoff("papier", "#fff6e2", .7, glut=.22, glutfarbe="#ffe2b0"), stoff("druck", "#0a0d16", .8)])


def papierturm(hoehe, br=3.6, tiefe=2.6, blaetter=150, samen=8):
    """Stapel aus Blättern, unten auf 0, oben sauber."""
    z, t = np.random.default_rng(samen), []
    d = hoehe / blaetter
    for i in range(blaetter):
        t.append((kiste("b", br, tiefe, d * .86, .006, 1), lage((z.normal() * .035, z.normal() * .035, d * (i + .5)), (0, 0, z.normal() * .018)), 0 if i % 9 else 1))
    return vereine("turm", t, [stoff("turmpapier", "#f6ecd6", .75, glut=.05, glutfarbe="#ffe2b0"), stoff("turmpapier2", "#cdbf9f", .8)])


def lampe_von(name):
    return bpy.data.objects[name].data


# ---------- 1. Eine Million ----------
@imtakt
def geld(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.20)
    leute(300, bis=34, samen=21)
    du = Du(B)
    dulicht(1500)
    O = V((0, 30, 17.5))
    ko = Koffer(B)
    au = Auge(B, V((0, 44, 38.5)), 1.05)
    warm = [punkt("kw", O + V((0, -6, 3)), 1, WARM, 1.2), spot("kv", (0, 4, 26), O, 1, 40, "#ffe2b0", .7, 1.5), flaeche("kb", O + V((0, -7, -2)), (0, 6, 0), 1, 9, WARM)]
    warm[0].data.specular_factor = 0
    flaeche("kl", (-18, 22, 26), O, 7000, 8, "#ff7a86"), flaeche("kr", (18, 24, 24), O, 7000, 8, "#ff8f9a")
    kalt = [spot("al", (0, 42, 38), (0, 26, 16), 1, 60, "#ffd2ce", .6, 2), flaeche("ab", (0, 36, 28), (0, 4, 0), 1, 14, KALT)]
    zu, ni = takt(S.W("sechzig", "niemand") + .10), takt(S.W("mensch", "Nicht"))

    def stelle(b, t):
        auf = feder(klemme((t + .30) / .55)) if t < zu - .4 else 1 - rein(klemme((t - zu + .16) / .16))
        q = max(0, t - zu)
        ruck = math.exp(-q * 6) * (t > zu)
        ko.stelle(b, lage(O + V((0, 0, .35 * math.sin(t * 1.1) - .9 * ruck)), (R(52) + .03 * math.sin(t * .9), .025 * math.sin(t * .8) + .05 * ruck * math.sin(q * 30), 0), 1.72), auf)
        a = stufe(t, ni, .28)
        hell = klemme(auf) * (1 - a)
        for l, k in zip(warm, (700, 15000, 24000)):
            B.wert(l.data, "energy", b, .01 + k * (hell * 1.0 + (.10 if l is warm[1] else 0) * (1 - a)))
        for l, k in zip(kalt, (120000, 30000)):
            B.wert(l.data, "energy", b, .01 + k * a)
        au.stelle(b, t, a * (1 - .9 * math.exp(-((t - ni - 1.05) / .06) ** 2)), bz=-1.2 * a)
        du.stelle(b, t, hoch=stufe(t, .15, .4), zeig=1 - a)
        f = sanft((t - ni + .35) / .9)
        x = t / S.T("mensch")
        # Erst nur Geld, dann reisst die Kamera zurück bis hinter DU
        r = sanft((t - 1.2 * TAKT) / (2.8 * TAKT))
        von = (O + V((0, -13.5, 1.5))).lerp(V((0, -4.9 + .9 * min(1, x), 1.12)), r) + V((0, 1.6 * min(t, 1.2 * TAKT) * (1 - r), 0))
        nach = (O + V((0, 0, 2.3))).lerp(V((0, 14, 7.1)), r)
        K.stelle(b, t, von.lerp(V((0, -5.3, 1.05)), f), nach.lerp(V((0, 14, 8.2)), f), 23, 8, O, hand=.6, beben=.10 * ruck + .05 * math.exp(-max(0, t - ni) * 4) * (t > ni))
    return stelle


# ---------- 2. Dreiecke ----------
@imtakt
def dreiecke(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.20)
    leute(230, bis=26, samen=15)
    du = Du(B, False)
    dulicht(1500)
    M = V((.4, 34, 21))
    weiss = tafelstoff()
    d6 = Dreieck("d6", B, 13, 17.33, neon("n6"), weiss, ("3", "4", "5", "6"), 2.6, .26, 4.2)
    rot = neon("n1", "#fff0ee", 6, KALT)
    d1 = Dreieck("d1", B, 12, 12, rot, stoff("t1", "#ffffff", .5, glut=3.2, glutfarbe="#ffe2de"), ("", "", "", "1"), 2.4, .26, 3.8)
    d1r = Dreieck("d1r", B, 12, 12, neon("n1r", "#ffb09a", 9, "#ff3a10"), stoff("t1r", "#ffb09a", .5, glut=6, glutfarbe="#ff3a10"), ("", "", "", "1"), 2.4, .26, 3.8)
    dg = Dreieck("dg", B, 16.54 * .85, 18.98 * .85, neon("ng", "#ffe0a0", 7, "#ffae20"), stoff("tg", "#ffe6b0", .5, glut=3.6, glutfarbe=WARM), ("", "", "", "157"), 2.4, .26, 3.9)
    # Die Seiten als Platten, die herunterkrachen
    platte, rand, ziff = stoff("platte", "#26131d", .35, metall=.6, lack=.3), stoff("plattenrand", "#ffd36a", .4, glut=2.2, glutfarbe=WARM), stoff("ziffern", "#fff2d0", .5, glut=3.4, glutfarbe="#ffcf70")
    bau, z0 = [], 4.3
    for i, (za, ne) in enumerate(S157):
        w = leer(f"pl{i}")
        zeile = lambda s: [s[k:k + 24] for k in range(0, len(s), 24)] if len(s) > 26 else [s]
        o, u = zeile(za), zeile(ne)
        n, zh = len(o) + len(u), 1.36
        ho = n * zh + .95
        objekt(f"pk{i}", kiste("p", 15.4, .7, ho, .12), platte, w, (0, 0, ho / 2), glatt=False)
        objekt(f"pr{i}", kiste("r", 13.6, .06, .09, .01, 1), rand, w, (0, -.38, .38 + len(u) * zh + .09))
        for k, s in enumerate(o[::-1]):
            schrift(f"zo{i}{k}", s, 1.2, ziff, (0, -.37, .56 + len(u) * zh + (k + .5) * zh), eltern=w, tief=.02)
        for k, s in enumerate(u[::-1]):
            schrift(f"zu{i}{k}", s, 1.2, ziff, (0, -.37, .30 + (k + .5) * zh), eltern=w, tief=.02)
        bau.append((w, z0))
        z0 += ho + .10
    pl = spot("pl", (0, -6, 16), (0, 14, 10), 1, 60, "#ffe2b0", .6, 1)
    pl.data.specular_factor = 0
    fl = flaeche("kl", (0, 30, 22), (0, 4, 0), 1, 16, KALT)
    flg = flaeche("kg", (0, 30, 22), (0, 4, 0), 1, 16, WARM)
    al = punkt("rl", M + V((0, -5, 0)), 1, "#ff3a18", 1, schatten=False)
    W = S.W
    s3 = [takt(W("dreieck", w), 2) for w in ("drei", "vier", "fünf")]
    an, sechs, lei = S.T("dreieck") + .05, takt(W("dreieck", "sechs"), 2), takt(W("dreieck", "Leicht"))
    te, um, tg = S.T("eins"), takt(W("eins", "Unmöglich")), S.T("gross")
    geht = takt(W("gross", "Geht"))
    fall = [takt(W("gross", "diesen")) + i * TAKT for i in range(3)]

    def stelle(b, t):
        e = S.bild(t)
        schweb = V((0, 0, .25 * math.sin(t * 1.2)))
        weg = lage((0, 0, -60), gross=WEG)
        # 3-4-5
        if e == "dreieck":
            zeichne = [sanft((t - an - i * .20) / .36) for i in range(3)]
            p = 1 + .05 * math.exp(-max(0, t - lei) * 7) * (t > lei)
            d6.stelle(b, lage(M + schweb, (0, 0, .10 * math.sin(t * .8)), p), zeichne, [feder(klemme((t - s + .05) / .22)) for s in s3] + [feder(klemme((t - sechs) / .25))], stufe(t, an + .8, .3))
        else:
            d6.stelle(b, weg, (0, 0, 0), (0, 0, 0, 0), 0)
        # Fläche 1 zerspringt
        q = max(0, t - um)
        if e == "eins" and q == 0:
            d1.stelle(b, lage(M + schweb), [sanft((t - te - .02 * i) / .3) for i in range(3)], (0, 0, 0, feder(klemme((t - te - .1) / .22))), stufe(t, te + .2, .2))
        else:
            d1.stelle(b, weg, (0, 0, 0), (0, 0, 0, 0), 0)
        an_ = e == "eins" and q > 0
        d1r.stelle(b, lage(M) if an_ else weg, (1, 1, 1) if an_ else (0, 0, 0), (0, 0, 0, 1 if an_ else 0), 0)
        for i, (vx, vz, r) in enumerate(((1.5, -5, 1.4), (-9, 2, -1.8), (8, 5, 1.6))):
            B.setze(d1r.l[i].o, b, lage((vx * q, -3 * q, vz * q - 9 * q * q), (r * q * .4, r * q, 0)) if an_ else lage(gross=WEG))
        if an_:
            B.setze(d1r.t[3], b, lage(d1r.wo[3] + V((.6 * q, -4 * q, 2 * q - 13 * q * q)), (R(90) + q * 1.4, q * .8, 0)))
        B.wert(al.data, "energy", b, .01 + 16000 * math.exp(-q * 2.5) * an_)
        # Fläche 157
        g = e == "gross"
        gz = stufe(t, geht, .25)
        dg.stelle(b, lage(M + V((0, 0, .5)) + schweb, (0, 0, 0), 1) if g else weg, [sanft((t - tg - .02) / .45)] * 3 if g else (0, 0, 0), (0, 0, 0, feder(klemme((t - tg - .1) / .25)) if g else 0), g)
        B.wert(bpy.data.materials["ng"].node_tree, GLUT, b, 1.2 + 7 * gz)
        ruck = 0
        for (w, z), f in zip(bau, fall):
            y = max(0, f - t)
            h = z + 24 * klemme(y / .30) ** 1.6
            ruck += math.exp(-max(0, t - f) * 7) * (t > f)
            B.setze(w, b, lage((0, 14, h)) if g and t > f - .32 else weg)
        B.wert(pl.data, "energy", b, .01 + 9000 * stufe(t, fall[0] - .1, .15) * g)
        B.wert(fl.data, "energy", b, .01 + 22000 * (0 if g or an_ else 1))
        B.wert(flg.data, "energy", b, .01 + 26000 * gz * g)
        du.stelle(b, t, hoch=1.0)
        x = (t - S.T(e)) / S.L(e)
        K.stelle(b, t, (0, -5.0 + .6 * x, 1.15), (0, 14, 7.4), 23, 9, (0, 14, 9) if g and t > fall[0] else M, hand=.6, beben=.10 * ruck + .06 * math.exp(-q * 6) * an_)
    return stelle


# ---------- 3. Die elliptische Kurve ----------
@imtakt
def kurve(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.18)
    leute(220, bis=26, samen=15)
    du = Du(B, False)
    dulicht(1500)
    M, g = V((-2.2, 40, 25)), 2.0
    weiss, wt = tafelstoff(), stoff("tw", "#ffe6b0", .5, glut=3.6, glutfarbe=WARM)
    blau, gold = neon("kblau"), neon("kgold", "#ffe0a0", 7, "#ffae20")
    k5 = [Linie(f"kurve{i}", B, [M + V((x * g, 0, y * g)) for x, y in z], .28, blau) for i, z in enumerate(kurvenpunkte(5, 7.4))]
    Mb = V((-3.4, 40, 25))
    kb = Linie("kurveb", B, [Mb + V((x * 2.6, 0, y * 2.6)) for x, y in bitcoinkurve()], .30, gold)
    P = M + V((6.25 * g, -.3, 9.375 * .5 * g))  # der Punkt zum Dreieck 3/2, 20/3, 41/6
    Pb = Mb + V((2.0 * 2.6, -1.2, math.sqrt(15) * .5 * 2.6))
    pk = objekt("punkt", kugel("p", .78, .78, .78, 32, 20), stoff("punktgold", "#fff0c0", .4, glut=16, glutfarbe=WARM))
    pl = punkt("pl", P + V((0, -2, 0)), 1, WARM, .6)
    f5, fb = schrift("formel", "y² = x³ − 25x", 3.1, weiss, tief=.08), schrift("formelb", "y² = x³ + 7", 3.1, wt, tief=.08)
    co = objekt("coin", muenze(), glatt=False)
    fr = Dreieck("df", B, 13, 8, neon("nf"), weiss, ("?", "?", "?", ""), 3.2, .26)
    d5 = Dreieck("d5", B, 20 / 3 * 1.9, 1.5 * 1.9, neon("n5", "#ffe0a0", 7, "#ffae20"), wt, ("20/3", "3/2", "41/6", ""), 1.9, .22)
    fl, flg = flaeche("kl", (0, 34, 24), (0, 4, 0), 1, 16, KALT), flaeche("kg", (0, 34, 24), (0, 4, 0), 1, 16, WARM)
    cl = spot("cl", (-6, 8, 22), Pb, 1, 34, "#ffe0b0", .6, 1)
    W = S.W
    ma, el, ku, dr, pu, bi = W("formt", "Mit") - .10, takt(W("formt", "elliptischen")), takt(W("formt", "Kurve")), W("punkt", "Dreieck") - .15, takt(W("punkt", "Punkt")), 1e6
    O, T5 = V((0, 38, 24)), V((-.5, 26, 17.6))
    weg = lage((0, 0, -60), gross=WEG)

    def stelle(b, t):
        e = S.bild(t)
        # Fragezeichen-Dreieck, zieht sich zusammen, daraus wächst die Kurve
        z = sanft((t - ma) / max(.2, el - ma + .1))
        fd = [sanft((t - S.T("formt") - .15 * i) / .5) for i in range(3)]
        ft = [feder(klemme((t - S.T("formt") - .5 - .22 * i) / .25)) for i in range(3)]
        fr.stelle(b, lage(O.lerp(M + V((-10, 0, 0)), z), (0, R(200) * z, 0), max(WEG, 1 - z)) if z < 1 else weg, fd if z < 1 else (0, 0, 0), ft + [0], fd[2] if z < 1 else 0)
        b_ = stufe(t, bi, .3)
        k5[0].stelle(b, sanft((t - el) / .75) * (1 - b_))
        k5[1].stelle(b, sanft((t - el - .30) / .75) * (1 - b_))
        kb.stelle(b, sanft((t - bi) / .7))
        B.setze(f5, b, lage((0, 38, 9.0), (R(90), 0, 0), max(WEG, feder(klemme((t - ku - .25) / .25)) * (1 - b_))))
        B.setze(fb, b, lage((0, 38, 9.0), (R(90), 0, 0), max(WEG, feder(klemme((t - bi - .3) / .25)))))
        # Das Dreieck mit Fläche 5 fliegt auf seinen Punkt
        q = rein(klemme((t - pu + .42) / .42), 2)
        d5.stelle(b, lage(T5.lerp(P, q), (0, R(-160) * q, 0), max(WEG, feder(klemme((t - dr) / .25)) * (1 - q) ** .7)) if dr < t < pu else weg, (1, 1, 1) if dr < t < pu else (0, 0, 0), (1, 1, 1, 0), dr < t < pu)
        da = klemme((t - pu + .02) / .18)
        B.setze(pk, b, lage(P, gross=max(WEG, feder(da) * (1 + .10 * math.sin(t * 6)) * (1 - b_))))
        B.wert(pl.data, "energy", b, .01 + (5000 * da + 26000 * math.exp(-max(0, t - pu) * 6) * (t > pu)) * (1 - b_))
        m = feder(klemme((t - bi - .22) / .3))
        B.setze(co, b, lage(Pb + V((0, 0, .2 * math.sin(t * 1.5))), (0, .06 * math.sin(t * 1.2), .5 * math.sin(t * 1.4)), max(WEG, 3.7 * m)))
        B.wert(cl.data, "energy", b, .01 + 34000 * m)
        ks = stufe(t, el, .5)
        B.wert(fl.data, "energy", b, .01 + (9000 + 15000 * ks) * (1 - b_))
        B.wert(flg.data, "energy", b, .01 + 26000 * b_)
        du.stelle(b, t, hoch=1.0)
        x = (t - S.T("formt")) / (S.L("formt") + S.L("punkt"))
        K.stelle(b, t, (.5 - 1.0 * x, -5.0 + .9 * x, 1.15), (0, 14, 7.4), 23, 8, T5 if dr < t < pu - .3 else P, hand=.6, beben=.03 * math.exp(-max(0, t - pu) * 6) * (t > pu))
    return stelle


# ---------- 4. Cambridge, sechziger Jahre ----------
@imtakt
def rechner(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.20)
    p, n = 29, 5
    grau, dunkel, stahl = stoff("schrank", "#7a626c", .45, metall=.5), stoff("schrankdunkel", "#22161e", .5), stoff("spule", "#c9d3e4", .25, metall=1)
    mats = [stoff(f"lampe{i}", "#ffd9a0", .4, glut=3, glutfarbe="#ffa030") for i in range(7)]
    z, spulen = np.random.default_rng(4), []
    kl = kugel("kl", .034, .02, .034, 10, 6)
    for i, x in enumerate((-4.4, -2.2, 0, 2.2, 4.4)):
        t = [(kiste("s", 2.06, 1.1, 3.0, .05), lage((x, 8, 1.5)), 0), (kiste("f", 1.8, .06, 1.15, .02), lage((x, 7.45, .85)), 1), (kiste("f", 1.8, .06, 1.2, .02), lage((x, 7.45, 2.2)), 1)]
        objekt(f"schrank{i}", vereine("s", t, [grau, dunkel]), glatt=False)
        if i % 2:
            for sx in (-.42, .42):
                o = objekt("spule", vereine("sp", [(reif("r", [(-.03, .36), (.03, .36), (.03, .27), (-.03, .27)], 48), lage(), 0)] + [(kiste("k", .60, .07, .04, .01, 1), lage((0, 0, 0), (0, 0, R(60) * k)), 0) for k in range(3)], [stahl]))
                spulen.append((o, V((x + sx, 7.38, 2.2))))
        else:
            for m in range(7):
                l = [(kl, lage((x - .72 + .24 * a, 7.41, 1.75 + .15 * h)), 0) for a in range(7) for h in range(7) if z.integers(7) == m]
                if l:
                    objekt("lichter", vereine("l", l, [mats[m]]))
        l = [(kl, lage((x - .72 + .24 * a, 7.41, .45 + .2 * h)), 0) for a in range(7) for h in range(5) if z.random() < .5]
        objekt("lichter", vereine("l", l, [mats[i]]))
    # Alle Felder modulo 29. Golden leuchten die, für die y² = x³ - 25x wirklich stimmt.
    d, A = .44, V((0, 13, 11.6))
    ort = lambda x, y: A + V(((x - (p - 1) / 2) * d, 0, (y - (p - 1) / 2) * d))
    kd = kugel("kd", .055, .055, .055, 8, 6)
    objekt("raster", vereine("raster", [(kd, lage(ort(x, y)), 0) for x in range(p) for y in range(p)], [stoff("rasterp", "#d88a98", .5, glut=.8, glutfarbe=KALT)]))
    kg, gold = kugel("kg", .185, .185, .185, 16, 10), stoff("rastergold", "#fff0c0", .4, glut=11, glutfarbe=WARM)
    sp = [objekt(f"spalte{x}", vereine("sp", [(kg, lage(ort(x, y)), 0) for y in range(p) if (y * y - x ** 3 + n * n * x) % p == 0] or [(kg, lage((0, 0, -50)), 0)], [gold])) for x in range(p)]
    schrift("mod", "y² = x³ − 25x  (mod 29)", .98, tafelstoff(), (0, 13, 18.75), tief=.03)
    schrift("modt", "Lösungen zählen:", .80, stoff("tw", "#ffe6b0", .5, glut=3.6, glutfarbe=WARM), (0, 13, 20.0), tief=.03)
    ma = stoff("forscher", "#dfe6f5", .5, glut=.05)
    fi = [Figur(f"f{i}", B, ma, g).baue() for i, g in enumerate((1.0, 1.04))]
    lab = [schrift("nb", "BIRCH", .30, stoff("dut", "#ffffff", .5, glut=2.4), tief=.006), schrift("ns", "SWINNERTON-DYER", .30, stoff("dut", "#ffffff", .5, glut=2.4), tief=.006)]
    spot("fl", (0, -1, 8), (0, 3, .9), 1500, 40, "#eaf2ff", .6, .3), flaeche("fk", (-6, 6, 6), (0, 3, 1), 500, 4, "#ff5f74"), flaeche("fw", (0, 4.5, 6), (0, 8, 1.5), 700, 5, "#ffd9a0")
    gl = flaeche("gl", (0, 11.5, 10), (0, 3, 0), 1, 8, WARM)
    za, bi, sw, mu = S.T("zaehlen") + .10, takt(S.W("zaehlen", "Birch"), 2), takt(S.W("zaehlen", "Swinnerton-Dyer"), 2), takt(S.W("zaehlen", "Muster"))

    def stelle(b, t):
        x = (t - S.T("zaehlen")) / S.L("zaehlen")
        for i, m in enumerate(mats):
            B.wert(m.node_tree, GLUT, b, 5.5 if math.sin(t * (9 + 2.3 * i) + i * 2) > -.1 else .25)
        for i, (o, q) in enumerate(spulen):
            B.setze(o, b, lage(q, (R(90), t * (2.6 if i % 2 else 2.2), 0)))
        f = (t - za) / (mu - za)
        for i, o in enumerate(sp):
            B.setze(o, b, lage() if f * p > i else lage((0, 0, -60), gross=WEG))
        B.wert(gl.data, "energy", b, .01 + 1500 * klemme(f))
        for i, (g, lx) in enumerate(zip(fi, (-.95, .95))):
            zeigt = i == 1
            h = stufe(t, za + .2, .4)
            pp = dict(nick=-.42 * h, huefte=(.008 * math.sin(t * 1.2 + i), 0, 0), kopf_dreh=(.35 if i else -.35) * math.exp(-((t - bi) / .5) ** 2))
            pp.update(dict(hr=(.30, .42, mische(.95, 1.62, h)), er=(1, -.2, -.6)) if zeigt else dict(hl=(.08, .22, 1.16), hr=(.02, .24, 1.10), el=(1, .4, -.5), er=(1, .4, -.5)))
            g.stelle(b, Matrix.Translation((lx, 3.0, 0)) @ RAUF @ Matrix.Scale(g.gross, 4), **pp)
        B.setze(lab[0], b, lage((-1.05, 3.0, 2.52), (R(90), 0, 0), max(WEG, feder(klemme((t - bi) / .2)))))
        B.setze(lab[1], b, lage((.80, 3.0, 2.52), (R(90), 0, 0), max(WEG, feder(klemme((t - sw) / .2)))))
        K.stelle(b, t, (.5 - .9 * x, -3.3 + .8 * x, 1.35), (0, 10, 5.6), 23, 9, (0, 3, 1.4) if t > bi - .2 else (0, 9, 5), hand=.6)
    return stelle


# ---------- 5. Das Muster ----------
@imtakt
def muster(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.18)
    leute(220, bis=26, samen=15)
    du = Du(B, False)
    dulicht(1500)
    li = {}
    for n, (f, gl, gf) in {1: ("#d8c4cc", 2.2, "#c89cac"), 5: ("#ffd36a", 6, "#ffae20"), 34: ("#fff0c0", 9, "#ffc040")}.items():
        d = zaehlung(n)[4:]
        x0, x1 = d[0][0], d[-1][0]
        pts = [V((-11.5 + 19 * (x - x0) / (x1 - x0), 36, 11.5 + 5.4 * y)) for x, y in d]
        m, ms = stoff(f"linie{n}", f, .4, glut=gl, glutfarbe=gf), stoff(f"schrift{n}", f, .5, glut=gl * .6, glutfarbe=gf)
        li[n] = (Linie(f"linie{n}", B, pts, .27, m), schrift(f"name{n}", str(n), 3.0, ms, tief=.06), V((10.6, 36, pts[-1].z - (1.0 if n > 1 else .2))), m, ms, gl)
    fr = schrift("frage", "?", 17, stoff("fragest", "#fff0ee", .4, glut=1.6, glutfarbe=KALT), tief=.25)
    fl, fk = flaeche("kl", (0, 26, 20), (0, 4, 0), 1, 16, "#ffb040"), flaeche("kk", (0, 26, 20), (0, 4, 0), 1, 16, KALT)
    W = S.W
    a1, a5, aus = S.T("flach") + .05, takt(W("flach", "Steigt")), takt(W("keiner", "keiner"))
    dl = lampe_von("dulicht")

    def stelle(b, t):
        weg = stufe(t, aus, .10) * (1 if t > aus + .3 or int(t * 24) % 2 else .5)
        for n, (l, s, o, m, ms, gl) in li.items():
            st = a1 if n == 1 else a5 + (.0 if n == 5 else .12)
            dau = 1.35 if n == 1 else 1.15
            l.stelle(b, sanft((t - st) / dau) if t > st else 0)
            B.setze(s, b, lage(o, (R(90), 0, 0), max(WEG, feder(klemme((t - st - dau + .25) / .25)))))
            blass = .55 if n == 1 and t > a5 else 1
            B.wert(m.node_tree, GLUT, b, gl * (1 - .985 * weg) * blass), B.wert(ms.node_tree, GLUT, b, gl * .6 * (1 - .985 * weg) * blass)
        B.wert(fl.data, "energy", b, .01 + 18000 * stufe(t, a5, .9) * (1 - weg))
        B.wert(fk.data, "energy", b, .01 + (6000 if t < aus else 0) * (1 - stufe(t, a5, .9)) + 9000 * stufe(t, aus + .25, .3))
        B.setze(fr, b, lage((0, 34, 20), (R(90), 0, .25 * math.sin(t * 1.3)), max(WEG, feder(klemme((t - aus - .22) / .28)))))
        B.wert(dl, "energy", b, 1500 * (1 - .75 * weg))
        du.stelle(b, t, hoch=1 - .9 * stufe(t, aus + .3, .3))
        x = (t - S.T("flach")) / (S.L("flach") + S.L("keiner"))
        K.stelle(b, t, (-.4 + .8 * x, -5.2 + .9 * x, 1.15), (0, 14, 7.4), 23, 8, (0, 36, 18), hand=.6)
    return stelle


# ---------- 6. 896 Seiten ----------
@imtakt
def turm(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.22)
    leute(200, von=5, bis=26, frei=3.6, samen=15)
    du = Du(B, False)
    dulicht(1300)
    H, ort = 13.0, V((0, 9.5, 0))
    tu = objekt("turm", papierturm(H), glatt=False)
    ti = [schrift("t896", "896", 2.7, stoff("t896", "#a8061a", .6, glut=.25, glutfarbe="#ff0a20"), tief=.06, eltern=tu, ort=(0, -1.55, 7.5)), schrift("tseiten", "SEITEN", .78, stoff("tseiten", "#26080e", .8), tief=.03, eltern=tu, ort=(0, -1.55, 5.75))]
    for o in ti:
        o.visible_shadow = False
    z = np.random.default_rng(6)
    bl = [(objekt("blatt", blatt_("bl", .62, .86, 9, samen=i % 5)), R(-90) + z.choice((-1, 1)) * z.uniform(R(48), R(180)), z.uniform(1.6, 6.0), z.uniform(3.5, 9.5), z.uniform(-1, 1, 3), z.uniform(.5, 12)) for i in range(70)]
    spot("tl", (-5, -4, 13), (0, 9.5, 6), 12000, 50, "#fff0d8", .6, .8), flaeche("ta", (-9, 14, 10), (0, 9, 6), 3800, 6, "#ff6f80"), flaeche("tb", (9, 13, 10), (0, 9, 6), 3800, 6, "#a878e8")
    da = takt(S.W("turm", "896") + .12)
    regen = [(objekt("regen", blatt_("rg", .62, .86, 9, samen=i % 5)), V((z.uniform(-5.5, 5.5), z.uniform(4, 11), z.uniform(7, 21))), z.uniform(5, 8), z.uniform(-1, 1, 3), z.uniform(0, 6)) for i in range(34)]

    def stelle(b, t):
        y, q = max(0, da - t), max(0, t - da)
        ruck = math.exp(-q * 4) * (t > da)
        zuck = ruck * sanft(klemme(q / .22))
        st = 1 - .05 * math.exp(-q * 9) * math.cos(q * 26) * (t > da)
        B.setze(tu, b, lage(ort + V((0, 0, 34 * (y / .5) ** 1.5 if y < .5 else 60)), (0, 0, .05), (1, 1, st)))
        for o, p0, v, r, ph in regen:  # erste Blätter segeln, bevor der Turm kommt
            u = t - S.T("turm")
            zz = p0.z - v * u
            B.setze(o, b, lage((p0.x + .5 * math.sin(3 * u + ph), p0.y, zz), (r[0] * 2 + 2.2 * u * r[1], .7 * math.sin(3 * u + ph), ph + r[2] * 2 * u)) if zz > .25 else lage((0, 0, -60), gross=WEG))
        for o, a, v, vz, r, h in bl:
            zz = h + vz * q - 2.6 * q * q
            p = ort + V((math.cos(a) * (1.4 + v * (1 - math.exp(-1.6 * q)) * 1.3), math.sin(a) * (1.2 + v * (1 - math.exp(-1.6 * q))) - 1.2 * q, zz))
            B.setze(o, b, lage(p, (r[0] * 6 * q, r[1] * 5 * q, a + r[2] * 4 * q)) if t > da and zz > .3 else lage((0, 0, -60), gross=WEG))
        du.stelle(b, t, hoch=stufe(t, da - .55, .25), huefte=(0, -.10 * zuck, -.10 * zuck), beug=-.25 * zuck)
        x = (t - S.T("turm")) / S.L("turm")
        K.stelle(b, t, (.3, -6.6 + .5 * x, 1.1), (0, 9, 6.0), 23, 9, (0, 8, 5), hand=.6, beben=.32 * ruck)
    return stelle


# ---------- 7. Nacht am MIT ----------
HAKEN = {(0, 4), (0, 3), (1, 3), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4), (4, 4), (4, 5), (5, 5), (5, 6)}


@imtakt
def mit(c, B, K, nr):
    """Haus mit 48 Fenstern: 48 Prüfungen gab es wirklich, und alle gingen durch."""
    S = Szene(c, B, K)
    nacht(.24)
    ort = lambda i, j: V((-5.5 + 2.2 * i, 14, 2.6 + 2.3 * j))
    wand = stoff("wand", "#3a2430", .7)
    t = [(kiste("w", 15, 1, 21.5, .1), lage((0, 15.2, 10.75)), 0)]
    for i in range(7):
        t.append((kiste("p", .62, 1.0, 21.5, .04), lage((-6.6 + 2.2 * i, 14.45, 10.75)), 0))
    for j in range(9):
        t.append((kiste("q", 15, 1.0, .72, .04), lage((0, 14.5, 1.45 + 2.3 * j)), 0))
    objekt("haus", vereine("haus", t, [wand]), glatt=False)
    schrift("mit", "MIT", 1.7, tafelstoff("mitst", "#ffe6e4", 1.4), (0, 14.2, 22.6), tief=.15)
    fe, HIER = {}, (2, 1)
    for i in range(6):
        for j in range(8):
            fe[i, j] = stoff(f"fe{i}{j}", "#c8a0ac" if (i, j) != HIER else "#ffd9a0", .4, glut=.03, glutfarbe="#2dffa8" if (i, j) != HIER else "#ffb050")
            objekt(f"fe{i}{j}", kiste("f", 1.6, .05, 1.6, .01, 1), fe[i, j], ort=ort(i, j) + V((0, .72, 0)), glatt=False)
    gr = objekt("hiergruen", kiste("f", 1.6, .05, 1.6, .01, 1), stoff("hiergr", "#c8a0ac", .4, glut=5, glutfarbe="#2dffa8"), glatt=False)
    hp = ort(*HIER)
    fo = Figur("fo", B, stoff("forscherd", "#141b2c", .7), .86).baue()
    lt = objekt("laptop", vereine("lt", [(kiste("a", .52, .03, .34, .01, 2), lage((0, 0, .17)), 0), (kiste("t", 1.5, .5, .05, .01, 1), lage((0, -.05, -.03)), 0), (kiste("s", .46, .01, .28, .005, 1), lage((0, .02, .17)), 1)], [stoff("ltd", "#0c0f16", .4), stoff("schirm", "#d6e8ff", .4, glut=5, glutfarbe="#8ec4ff")]), ort=hp + V((.02, -.05, -.62)), glatt=False)
    du = Du(B, False)
    dulicht(1200)
    flaeche("ha", (-14, 2, 16), (0, 14, 9), 3000, 9, "#ff6f80"), flaeche("hb", (14, 3, 12), (0, 14, 9), 2200, 9, "#a878e8")
    gl, wl = flaeche("gl", (0, 9, 10), (0, 0, 0), 1, 9, "#2dffa8"), punkt("wl", hp + V((0, .3, .5)), 60, "#ffb050", .2, schatten=False)
    W = S.W
    sti = takt(W("mit", "stimmt"))
    pr = sti - 4.5 * TAKT
    reihe = [k for k in sorted(fe, key=lambda k: (k[1], k[0])) if k != HIER]
    raus_ = W("mit", "lässt") - .1

    def stelle(b, t):
        for n, k in enumerate(reihe):
            s = pr + k[1] * TAKT / 2 + k[0] * .025  # Stockwerk für Stockwerk auf halbe Schläge
            an = stufe(t, s, .06)
            blitz = 5 * math.exp(-max(0, t - s) * 6) * (t > s)
            fertig = stufe(t, sti, .12)
            ziel = mische(1.7, 5.5 if k in HAKEN else .10, fertig)
            B.wert(fe[k].node_tree, GLUT, b, .03 + ziel * an + blitz)
        ha = stufe(t, sti, .10)
        B.wert(fe[HIER].node_tree, GLUT, b, 2.6)
        B.setze(gr, b, lage(hp + V((0, .66, 0))) if ha > .5 else lage((0, 0, -60), gross=WEG))
        B.wert(gl.data, "energy", b, .01 + 1400 * klemme((t - pr) / (sti - pr)) + 3500 * ha)
        tp = .012 * math.sin(t * 23) * (t < sti - .2)
        ju = stufe(t, sti + .05, .22)
        fo.stelle(b, Matrix.Translation(hp + V((-.05, .34, -1.20))) @ Matrix.Rotation(0, 4, "Z") @ Matrix.Scale(.86, 4), hl=(mische(.10, .34, ju), mische(.30, .05, ju), mische(.86, 1.86, ju) + tp), hr=(mische(.10, .34, ju), mische(.30, .05, ju), mische(.86, 1.86, ju) - tp), el=(1, .3, -.5), er=(1, .3, -.5), nick=mische(.40, -.2, ju), beug=mische(.12, 0, ju))
        du.stelle(b, t, hoch=1.0)
        f = sanft((t - raus_) / 1.25)
        von, nach = V((hp.x + .5, 8.2, hp.z + .2)).lerp(V((0, -7.6, 1.4)), f), V((hp.x + .1, 14, hp.z)).lerp(V((0, 14, 9.3)), f)
        K.stelle(b, t, von, nach, mische(28, 23, f), mische(4, 9, f), hp if f < .6 else (0, 13, 8), hand=.6, beben=.02 * math.exp(-max(0, t - sti) * 7) * (t > sti))
    return stelle


# ---------- 8. Ausgeschlossen ----------
@imtakt
def tuer(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.16)
    leute(170, von=1.8, bis=10.5, samen=31, breite=3.4, oeffnung=.42)
    du = Du(B, False)
    dulicht(1300)
    wand, fl = stoff("mauer", "#2c1a25", .7), stoff("fluegel", "#6a4654", .38, metall=.75)
    BR, HO = 4.4, 17.0
    objekt("mauer", vereine("mauer", [(kiste("m", 40, 1.4, 44, .1), lage((s * (20 + BR), 15, 22)), 0) for s in (-1, 1)] + [(kiste("m", BR * 2 + .2, 1.4, 30, .1), lage((0, 15, HO + 15)), 0)], [wand]), glatt=False)
    tu = []
    for s in (-1, 1):
        w = leer(f"fl{s}", (s * BR, 14.6, 0))
        t = [(kiste("f", BR, .5, HO, .05), lage((-s * BR / 2, 0, HO / 2)), 0)]
        for h in (.13, .38, .63, .87):
            t.append((kiste("k", BR * .72, .14, HO * .19, .05), lage((-s * BR / 2, -.28, HO * h)), 0))
        t.append((reif("g", [(-.05, .42), (.05, .42), (.05, .32), (-.05, .32)], 48), lage((-s * (BR - .62), -.42, 6.2), (R(90), 0, 0)), 1))
        objekt("fluegel", vereine("fl", t, [fl, stoff("koffergold", "#e8a02c", .28, metall=.9)]), eltern=w, glatt=False)
        tu.append((w, s))
    au = Auge(B, V((0, 40, 17.5)), .62)
    hi = objekt("hinten", kiste("h", 60, .1, 60, .01, 1), stoff("hintenst", "#40121c", .6, glut=.9, glutfarbe="#a83440"), ort=(0, 52, 20), glatt=False)
    li = [spot("tl", (0, 34, 17), (0, 0, 0), 1, 62, "#ffd2ce", .5, 1.2), flaeche("tr", (0, 17, 9), (0, 0, 0), 1, 8, "#ff9aa0")]
    ob = flaeche("ob", (-9, 1, 15), (0, 15, 8), 2200, 8, "#d85f78")
    wir, ZU = S.W("tuer", "Wir"), takt(S.W("tuer", "ausgeschlossen") + .35)
    aus = ZU - .42

    def stelle(b, t):
        x = (t - S.T("tuer")) / S.L("tuer")
        q = max(0, t - ZU)
        # erst langsam, dann mit Wucht zu
        o = 1 - .52 * sanft((t - wir) / max(.5, aus - wir)) if t < aus else .48 * (1 - rein(klemme((t - aus) / .42)))
        for w, s in tu:
            B.setze(w, b, lage((s * BR, 14.6, 0), (0, 0, s * R(82) * o)))
        for l, k in zip(li, (90000, 5000)):
            B.wert(l.data, "energy", b, .01 + k * klemme(o * 2.2))
        au.stelle(b, t, 1 - .9 * math.exp(-((t - S.T("tuer") - 1.3) / .06) ** 2), 1.2 * math.sin(t * 1.1), -1.6)
        du.stelle(b, t, hoch=1 - .85 * stufe(t, ZU + .15, .35))
        ruck = math.exp(-q * 6) * (t > ZU)
        K.stelle(b, t, (0, -5.6 + 1.2 * x, 1.25), (0, 14, 7.5), 23, 9, (0, 14, 8), hand=.6, beben=.16 * ruck)
    return stelle


# ---------- 9. Und dein Bitcoin? ----------
@imtakt
def bitcoin(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.20)
    leute(220, bis=26, samen=15)
    du = Du(B, False)
    dulicht(1500)
    Mb = V((-3.4, 40, 25))
    pts = [Mb + V((x * 2.6, 0, y * 2.6)) for x, y in bitcoinkurve()]
    kb = Linie("kurveb", B, pts, .30, neon("kgold", "#ffe0a0", 7, "#ffae20"))
    mitte = len(pts) // 2
    rot = neon("krot", "#ffb09a", 10, "#ff3010")
    vor = [p + V((0, -.12, 0)) for p in pts]
    kr = [Linie("kr0", B, vor[mitte:], .36, rot), Linie("kr1", B, vor[mitte::-1], .36, rot)]
    z = np.random.default_rng(9)
    ris = []
    for i in range(9):  # feine Risse, die aus der Kurve herauswachsen
        q = pts[int(len(pts) * (.10 + .8 * i / 8))]
        w, l = [q + V((0, -.2, 0))], z.uniform(0, 6.28)
        for _ in range(4):
            l += z.uniform(-.7, .7)
            w.append(w[-1] + V((math.cos(l), 0, math.sin(l))) * z.uniform(.6, 1.2))
        ris.append((Linie(f"ris{i}", B, w, .10, rot), abs(i - 4) * .09))
    C = V((3.2, 30, 20.5))
    stoff("coin", "#c9700c", .5, metall=.6, glut=.25, glutfarbe="#ff8a10"), stoff("coint", "#fff6dc", .4, glut=5, glutfarbe="#ffd890")  # matt, damit das B lesbar bleibt
    co = objekt("coin", muenze(), glatt=False)
    bl = [(objekt(f"wurf{i}", blatt_("w", 2.6, 3.5, 11, samen=i)), takt(S.W("haelt", "knackt")) - .42 + i * TAKT / 2, z.uniform(-1, 1, 3)) for i in range(5)]
    fb = schrift("formelb", "y² = x³ + 7", 3.1, stoff("tw", "#ffe6b0", .5, glut=3.6, glutfarbe=WARM), tief=.08)
    # Das Papier, das niemand sehen darf
    ak = leer("akte")
    objekt("aktebl", blatt_("ak", 9.4, 12.6, 13, schwarz=1.0, kopf=True, samen=12), eltern=ak, glatt=False)
    schrift("aktet", "KI-FUND", 1.35, stoff("druck", "#0a0d16", .8), (0, -.05, 4.75), eltern=ak, tief=.01)
    sp = [spot("cl", (-6, 6, 24), C, 16000, 34, "#ffe0b0", .6, 1), flaeche("cw", (12, 22, 30), C, 2500, 8, "#ff8f9a")]
    akl = spot("akl", (0, -5, 13), (0, 13, 9), 1, 50, "#fff0d8", .6, .6)
    flg, flr = flaeche("kg", (0, 25, 25), (0, 4, 0), 1, 16, WARM), flaeche("krl", (0, 25, 25), (0, 4, 0), 1, 16, "#ff2a12")
    W = S.W
    ns, ge, ve = takt(W("nsa", "NSA")), takt(W("nsa", "gefunden")), takt(W("nsa", "Veröffentlicht"))
    bi, ku = takt(W("haelt", "Bitcoin")), takt(W("haelt", "Kurve"))

    def stelle(b, t):
        wob = 0
        for o, s, r in bl:
            q, n = (t - s) / .42, t - s - .42
            ziel = C + V((r[0] * 1.6, -1.0, r[1] * 1.6))
            if 0 < q <= 1:
                B.setze(o, b, lage(bogen((r[0] * 3, -3, 1), (r[0] * 5, 12, 16 + 3 * r[2]), ziel, q), (R(-60) * (1 - q), 0, r[2] * (1 - q))))
            elif 0 < n < 1.6:
                B.setze(o, b, lage(ziel + V((r[0] * 7 * n, -5 * n, 2.5 * n - 12 * n * n)), (n * 5 * r[1], n * 4 * r[2], n * 3)))
            else:
                B.setze(o, b, lage((0, 0, -60), gross=WEG))
            wob += math.exp(-max(0, n) * 5) * math.sin(n * 26) * (n > 0)
        rr = max(0, t - ge)
        wob2 = math.exp(-rr * 3) * math.sin(rr * 30) * (t > ge)
        B.setze(co, b, lage(C + V((0, 0, .25 * math.sin(t * 1.4))), (0, .05 * wob + .10 * wob2, .30 * math.sin(t * 1.1) + .05 * wob), max(WEG, 4.4 * feder(klemme((t - bi + .06) / .28)))))
        frei = t < ve + .06  # danach verdeckt das Blatt die Kurve, kein Rest soll hervorschauen
        B.wert(sp[0].data, "energy", b, 16000 * (1 - .9 * stufe(t, ve - .34, .1)))
        kb.stelle(b, sanft((t - S.T("haelt") + .05) / .7) * frei)
        B.setze(fb, b, lage((0, 38, 9.0), (R(90), 0, 0), max(WEG, feder(klemme((t - ku) / .25)) * (t < ve))))
        for l in kr:
            l.stelle(b, sanft(rr / .55) if t > ge and frei else 0)
        for l, v in ris:
            l.stelle(b, sanft((rr - v) / .35) if rr > v and frei else 0)
        al = stufe(t, ns, .1) * (1 - stufe(t, ge, .2)) * (.5 + .5 * math.cos((t - ns) * 2 * math.pi / TAKT / 2)) * math.exp(-max(0, t - ns - 1.6) * 1.2)
        ro = stufe(t, ge, .15)
        B.wert(flg.data, "energy", b, .01 + 24000 * (1 - ro) * (1 - .8 * al))
        B.wert(flr.data, "energy", b, .01 + 34000 * max(al, ro * .9))
        f = klemme((t - ve + .30) / .30)
        q = max(0, t - ve)
        B.setze(ak, b, lage((0, 13, 9.4 + 22 * (1 - f) ** 1.7 + .35 * math.exp(-q * 7) * abs(math.sin(q * 16))), (.02, .02 * math.sin(t * 1.2), .03)) if t > ve - .30 else lage((0, 0, -60), gross=WEG))
        B.wert(akl.data, "energy", b, .01 + 7000 * stufe(t, ve - .25, .2))
        du.stelle(b, t, hoch=1.0)
        x = (t - S.T("haelt")) / (S.L("haelt") + S.L("nsa"))
        K.stelle(b, t, (.4 - .8 * x, -5.0 + 1.0 * x, 1.15), (0, 14, 7.4), 23, 9, (0, 13, 9) if t > ve - .1 else C, hand=.6, beben=.02 * abs(wob) + .09 * math.exp(-rr * 5) * (t > ge) + .10 * math.exp(-q * 7) * (t > ve))
    return stelle


# ---------- 10. Seite 1 ----------
@imtakt
def seite(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.22)
    H = 13.0
    objekt("turm", papierturm(H), ort=(0, 4.2, 0), glatt=False)
    ko = Koffer(B)
    kl = [punkt("kw", (0, 2.6, H + 2.6), 1, WARM, .4), spot("kv", (-2, -6, H + 6), (0, 4.2, H + 1), 1, 40, "#ffe2b0", .6, .6)]
    for o in kl:
        o.data.specular_factor = 0
    du = Figur("DU", B, du_stoff()).baue()
    lab = du_label(gross=.24)
    bl = leer("seite1")
    objekt("s1", blatt_("s1", .50, .68, 11, kopf=True, samen=3), eltern=bl, glatt=False)
    schrift("s1t", "Seite 1", .088, stoff("druck", "#0a0d16", .8), (0, -.030, .262), eltern=bl, tief=.001)
    schrift("s1u", "von 896", .058, stoff("druck", "#0a0d16", .8), (0, -.030, .196), eltern=bl, tief=.001)
    spot("tl", (-5, -8, 13), (0, 4, 5), 7000, 60, "#fff0d8", .6, .8), flaeche("ta", (-8, 8, 9), (0, 4, 6), 3000, 6, "#ff6f80"), flaeche("tb", (8, 8, 9), (0, 4, 6), 3000, 6, "#a878e8")
    dl = spot("dulicht", (.8, -3.4, 5.5), (0, 1.6, .7), 900, 26, "#fff4e4", .6, .2)
    flaeche("kante", (-3, 1.2, 2.6), (0, 1.6, .7), 60, 1.5, "#ff5f74")
    ende = c.e[c.nummer("seite")]["worte"][-1]["ende"]
    da = takt(ende + .75)
    me, ts = S.W("seite", "Menschen") - .25, S.T("seite")
    P = V((0, 2.05, 0))

    def stelle(b, t):
        ko.stelle(b, lage((0, 4.2, H + .52), (0, 0, .10), .42), 1.0)
        for l, k in zip(kl, (260, 9000)):
            B.wert(l.data, "energy", b, k)
        kk = stufe(t, ende + 1.25, .30) - stufe(t, ende + 1.75, .3)  # schaut kurz zum Koffer hoch, dann weiter lesen
        a = .008 * math.sin(t * 1.6)
        W = Matrix.Translation(P)
        du.stelle(b, W, huefte=(0, 0, -.70 + a), beug=.10, nick=mische(.50, -.75, kk), fussl=(.13, .62, 0), fussr=(.13, .56, 0), knie=.35, hl=(.17, .43, .60 + a), hr=(.17, .43, .60 + a), el=(1, .1, -.5), er=(1, .1, -.5))
        # Das Blatt schaut zuerst zu DU, am Schluss dreht die Kamera über die Schulter
        Z = Matrix.Translation(P + V((0, -.47, .72 + a))) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(R(-38), 4, "X")
        B.setze(bl, b, Z)
        f1, f2 = sanft((t - ts - .35) / max(.8, me - ts + .5)), sanft((t - da + .75) / .75)
        B.setze(lab, b, lage(P + V((0, 0, 1.28)), (R(90), 0, 0), max(WEG, 1 - stufe(t, ende - .2, .2))))
        von = V((.6, -7.0, H + 2.4)).lerp(V((.9, -4.6, 1.3)), f1)
        nach = V((0, 4.2, H + .9)).lerp(V((0, 3.2, 2.5)), f1)
        s = P + V((0, -.47, .72))
        von, nach = von.lerp(P + V((.40, .46, 1.62)), f2) if f2 > 0 else von, nach.lerp(s, f2)
        # Beim Schwenk hinter die Schulter aussen herum, nicht durch die Figur
        von = von + V((1.9 * math.sin(math.pi * f2), 0, .5 * math.sin(math.pi * f2)))
        K.stelle(b, t, von, nach, mische(24, 30, f2), mische(7, 5, f2), V((0, 4.2, H + 1)) if f1 < .4 else P.lerp(s, f2) + V((0, 0, .8 * (1 - f2))), hand=.6)
    return stelle


BLOECKE = [("geld", geld, ["geld", "sechzig", "mensch"]), ("dreiecke", dreiecke, ["dreieck", "eins", "gross"]), ("kurve", kurve, ["formt", "punkt"]), ("rechner", rechner, ["zaehlen"]), ("muster", muster, ["flach", "keiner"]),
           ("turm", turm, ["turm"]), ("mit", mit, ["mit"]), ("tuer", tuer, ["tuer"]), ("bitcoin", bitcoin, ["haelt", "nsa"]), ("seite", seite, ["seite"])]
