"""Nachtstil, Film "Ein Schloss für alles": Bank, Chats und Krypto hängen an derselben Sorte Schloss.

Bausteine kommen aus szenen_tresor.py (Figur, Menge, Riese, Tresorraum).
"""
import szenen_tresor as ST
from szenen_smoothie import telefon
from szenen_tresor import *

# Echte Primzahlen: ihr Produkt ist RSA-100, 1991 geknackt. Heutige Schlösser sind sechsmal so lang.
P1, P2 = "37975227936943673922808872755445627854565536638199", "40094690950920881030683735292761468389214899724061"
RAUF = Matrix.Rotation(math.pi, 4, "Z")
GLUT = 'nodes["Principled BSDF"].inputs[28].default_value'


# ---------- Bausteine ----------
class Du:
    """Der Zuschauer mit Handy. dreh=pi: Rücken zur Kamera."""

    def __init__(self, B, label=True):
        self.B, self.f, self.tel = B, Figur("DU", B, du_stoff()).baue(), objekt("dutel", handy("dutel", 7))
        self.lab = du_label(gross=.40) if label else None

    def stelle(self, b, t, W=RAUF, hoch=0.0, tippt=1.0, zeig=1.0, **p):
        tp = .012 * math.sin(t * 23) * (1 - hoch) * tippt
        q = {**TIPPEN, "hr": (.055, .27, 1.13 + tp), "hl": (.055, .28, 1.10 - tp), "nick": mische(.48, -.36, hoch), "huefte": (.010 * math.sin(t * 1.3), 0, 0), **p}
        self.f.stelle(b, W, **q)
        self.B.setze(self.tel, b, W @ IN_HAND)
        if self.lab:
            o = W.to_translation()
            self.B.setze(self.lab, b, lage((o.x, o.y, 2.03 + .01 * math.sin(t * 2.5)), (R(90), 0, 0), max(WEG, zeig)))


def dulicht(kraft=1500):
    spot("dulicht", (0, -1.4, 9), (0, .1, .8), kraft, 17, "#eaf2ff", .55, .15)
    flaeche("kante", (-6, 9, 7), (0, 0, 1), 500, 4, "#5f8dff"), flaeche("vorn", (3, -5, 4), (0, 2, 1), 90, 3, "#7fa4ff")


def netz_von(o):
    """Netz eines Objekts samt Schriften und Rohren, fertig zum Vereinen."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)


class Grossschloss:
    """Vorhängeschloss, Körper 1 breit, Mitte im Ursprung, Vorderseite nach -Y."""

    def __init__(self, name, B, ort, gross, koerper=None, buegel=None):
        self.B, self.ort, self.gross = B, V(ort), gross
        g = koerper or stoff("grossgold", "#e8a02c", .30, metall=.85, lack=.4)
        st, dunkel = buegel or stoff("grossstahl", "#c9d3e4", .22, metall=1), stoff("schlossloch", "#0c0a08", .8)
        self.w = leer(name, ort)
        objekt(name + "k", kiste("k", 1, .40, .82, .10, 8), g, self.w)
        objekt(name + "v", kiste("v", .82, .05, .64, .05, 6), g, self.w, (0, -.195, 0))
        r = objekt(name + "r", reif("r", [(-.02, .15), (.01, .16), (.03, .15), (.03, .115), (-.02, .11)], 72), st, self.w, (0, -.215, .04))
        r.rotation_mode, r.rotation_euler = "XYZ", (R(90), 0, 0)
        objekt(name + "l", kugel("l", .062, .012, .062, 32, 12), dunkel, self.w, (0, -.226, .055))
        objekt(name + "m", kiste("m", .046, .02, .15, .008), dunkel, self.w, (0, -.226, -.035))
        for x in (-1, 1):
            for z in (-1, 1):
                objekt(name + "n", kugel("n", .024, .014, .024, 20, 10), st, self.w, (x * .36, -.222, z * .27))
        self.bu = leer(name + "bu", eltern=self.w)
        rohr(name + "b", [(.29 * math.cos(a) * (1 if s else 1), 0, .60 + .29 * math.sin(a)) if s else (x, 0, z) for s, a, x, z in [(0, 0, .29, .34), (0, 0, .29, .47)] + [(1, a, 0, 0) for a in np.linspace(0, math.pi, 13)] + [(0, 0, -.29, .47), (0, 0, -.29, .34)]], .072, st, self.bu, False)
        self.spalt = []

    def risse(self, wege, breite=.030):
        m = stoff("riss", "#ff5a26", .5, glut=11, glutfarbe="#ff3a10")
        for weg, start in wege:
            n = len(weg) - 1
            for i in range(n):
                a, e = V((weg[i][0], weg[i][1])), V((weg[i + 1][0], weg[i + 1][1]))
                d = e - a
                q = V((-d.y, d.x)).normalized() * breite
                w0, w1 = 1 - .85 * i / n, 1 - .85 * (i + 1) / n
                p = [(-q.x * w0, 0, -q.y * w0), (d.x - q.x * w1, 0, d.y - q.y * w1), (d.x + q.x * w1, 0, d.y + q.y * w1), (q.x * w0, 0, q.y * w0)]
                o = objekt("spalt", netz("s", p, [(0, 1, 2, 3)]), m, self.w)
                self.spalt.append((o, V((a.x, -.2235, a.y)), start + i * .10))
        return self

    def stelle(self, b, dreh=(0, 0, 0), ort=None, gross=None, offen=0.0, riss=0.0):
        self.B.setze(self.w, b, lage(ort or self.ort, dreh, self.gross if gross is None else max(WEG, gross)))
        self.B.setze(self.bu, b, lage((0, 0, .16 * offen)))
        for o, p, s in self.spalt:
            self.B.setze(o, b, lage(p, gross=max(WEG, klemme((riss - s) / .10))))


RISS = [([(.44, .30), (.30, .22), (.33, .12), (.20, .08), (.17, -.04), (.05, -.12), (.02, -.22), (-.12, -.25), (-.20, -.34)], 0), ([(.20, .08), (.10, .17), (.06, .27), (-.02, .30)], .4), ([(.05, -.12), (-.12, -.08), (-.20, .02), (-.33, .05), (-.40, .14)], .55), ([(.17, -.04), (.28, -.12), (.34, -.25)], .5)]


def kette(name, glieder, r=.30, eltern=None):
    """Kette von 0 nach unten, ein Netz."""
    ring = reif("g", [(.06 * math.sin(a) + 0, r + .06 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 24)
    t = [(ring, lage((0, 0, -r * 2.4 * i - r), (R(90), 0, R(90) * (i % 2)), (.72, 1.25, 1)), 0) for i in range(glieder)]
    return objekt(name, vereine(name, t, [stoff("kette", "#8e9cba", .28, metall=1)]), eltern=eltern)


def bank(name, fenster):
    """Bankgebäude 3 breit, 2.5 hoch, unten auf 0, Vorderseite nach -Y. Ein Netz mit eigener Fensterglut."""
    stein, tuer = stoff("bankstein", "#a9b8d8", .55), stoff("banktuer", "#26324e", .5, metall=.5)
    I = lambda x, y, z: lage((x, y, z))
    t = [(kiste("s", 3.0, 1.10, .10, .02), I(0, 0, .05), 0), (kiste("s", 2.84, 1.0, .10, .02), I(0, 0, .15), 0), (kiste("w", 2.5, .60, 1.36, .02), I(0, .16, .88), 0),
         (kiste("a", 2.80, .96, .30, .02), I(0, 0, 1.70), 0), (kiste("g", 2.94, 1.04, .08, .02), I(0, 0, 1.88), 0)]
    dach = netz("d", [(-1.45, -.50, 1.92), (1.45, -.50, 1.92), (0, -.50, 2.5), (-1.45, .50, 1.92), (1.45, .50, 1.92), (0, .50, 2.5)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)])
    t.append((dach, I(0, 0, 0), 0))
    t.append((kugel("m", .16, .03, .16, 32, 12), I(0, -.51, 2.13), 1))
    for x in (-1.12, -.56, .56, 1.12):
        t += [(loft("c", [(.20, .15, .15), (.26, .15, .15), (.28, .115, .115), (1.45, .098, .098), (1.47, .14, .14), (1.56, .15, .15)], 28), I(x, -.34, 0), 0)]
    for x in (-.84, .84):
        t.append((kiste("f", .30, .04, .70, .01), I(x, -.15, .92), 1))
    t.append((kiste("f", .62, .05, 1.0, .01), I(0, -.15, .70), 2))
    s = schrift(name + "t", "BANK", .27, None, (0, -.492, 1.70), tief=.01)
    t.append((netz_von(s), s.matrix_world.copy() if False else lage((0, -.492, 1.70), (R(90), 0, 0)), 1))
    bpy.data.objects.remove(s)
    m = vereine(name, t, [stein, fenster, tuer])
    for f in m.polygons:
        f.use_smooth = f.material_index == 0 and len(f.vertices) == 4 and abs(f.normal.z) < .5 and False
    return m


def fensterglut(name, glut=3.0, hexwert="#ffbe5a"):
    return stoff(name, "#ffe2a8", .5, glut=glut, glutfarbe=hexwert)


def muenze(name="muenze", halb=0):
    """Bitcoin-Münze, Radius 1, Vorderseite nach -Y. halb -1/1: nur eine Hälfte."""
    gold, tief_ = stoff("coin", "#f7a21b", .26, metall=.85, lack=.4), stoff("coint", "#fff0c4", .4, metall=.3, glut=.5, glutfarbe="#ffb52e")
    auf = lage((0, 0, 0), (R(90), 0, 0))
    t = [(loft("d", [(-.09, .02, .02), (-.09, .97, .97), (-.05, 1, 1), (.05, 1, 1), (.09, .97, .97), (.09, .02, .02)], 80), auf, 0), (reif("r", [(.06, .99), (.13, .96), (.13, .86), (.07, .84)], 80), auf, 0)]
    s = schrift("cb", "B", 1.15, None, tief=.05)
    t.append((netz_von(s), lage((0, -.10, 0), (R(90), 0, 0)), 1))
    bpy.data.objects.remove(s)
    for x in (-.13, .07):
        for z in (-.50, .50):
            t.append((kiste("x", .085, .08, .22, .01), lage((x, -.10, z)), 1))
    m = vereine(name, t, [gold, tief_])
    if halb:
        bm = bmesh.new()
        bm.from_mesh(m)
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(halb, 0, halb * .35), clear_inner=True)
        bmesh.ops.holes_fill(bm, edges=[x for x in g["geom_cut"] if isinstance(x, bmesh.types.BMEdge)], sides=0)
        bm.to_mesh(m)
        bm.free()
    return m


def hut_auf(d, mat):
    for n, r in (("krempe", [(.075, .15, .15), (.076, .25, .26), (.084, .255, .265), (.092, .15, .15)]), ("krone", [(.08, .158, .158), (.20, .146, .150), (.245, .12, .13), (.25, .02, .02)])):
        objekt(d.name + n, loft(n, r, 48), mat, d.teile["kopf"])


def dieb(name, B, gross=1.0, fein=1.0):
    d = Figur(name, B, stoff("dieb", "#33405f", .55), gross, fein).baue()
    hut_auf(d, stoff("hut", "#1c2436", .6))
    return d


def sterne(anzahl=900, r=90, samen=2):
    z = np.random.default_rng(samen)
    k, t = kugel("s", 1, 1, 1, 6, 4), []
    for _ in range(anzahl):
        v = V(z.normal(size=3)).normalized() * r
        t.append((k, lage(v, gross=.05 + .16 * z.random() ** 3)))
    k.materials.append(stoff("stern", "#ffffff", .5, glut=7, glutfarbe="#cfe0ff"))
    return bpy.context.scene.collection.objects.link(o) or o if (o := bpy.data.objects.new("sterne", vereine_gleich("sterne", t))) else None


# ---------- 1. Alles hängt an einem Schloss ----------
def himmel_(c, B, K, nr):
    S = Szene(c, B, K)
    nacht()
    leute(330, bis=38, samen=6)
    L = V((0, 32, 23))
    gs = Grossschloss("gs", B, L, 13).risse(RISS)
    rohr("balken", [(-60, 32, 34.3), (60, 32, 34.3)], .9, stoff("balken", "#3a4763", .4, metall=.8))
    du = Du(B)
    fe, hs = fensterglut("fbank", .2), None
    dinge = []
    for x, n, zl in ((-6.3, "bank", 6), (0, "handy", 4), (6.3, "coin", 6)):
        w = leer("h" + n, (x * .9, 32 - (x > 0) * 2, 17.9))
        kette("kette" + n, zl, .34, w)
        u = -zl * .34 * 2.4 - .3
        if n == "bank":
            objekt("bank", bank("bank", fe), None, w, (0, 0, u - 2.5 * 2.15), glatt=False).scale = (2.15,) * 3
        elif n == "handy":
            q = telefon("tel", "chat")
            q.parent, q.location, q.scale = w, (0, 0, u - 2.75), (2.65,) * 3
        else:
            objekt("coin", muenze(), None, w, (0, 0, u - 2.85), glatt=False).scale = (2.85,) * 3
        dinge.append((w, x))
    dulicht()
    spot("gold", (-4, 8, 30), L, 60000, 40, "#ffbe6a", .7, 2)
    flaeche("gl", (-20, 20, 28), L, 9000, 9, "#7fa8ff"), flaeche("gr", (20, 24, 34), L, 9000, 9, "#8fb0ff")
    lam = [spot("l" + str(i), (x * .4, 10, 5), (x, 32, 11), 1, 26, f, .5, 1) for i, (x, f) in enumerate(((-6.3, "#ffd9a0"), (0, "#9fe8ff"), (6.3, "#ffc25a")))]
    an = [S.W("haengt", "Bankkonto") - .08, S.W("haengt", "Chats") - .10, S.W("haengt", "Bitcoin") - .10]
    nsa_ = S.W("riss", "NSA") - .05
    al = flaeche("alarm", (0, 8, 30), L, 1, 8, "#ff2015")
    kn, ts, tr = S.W("riss", "sofort"), S.T("sorte"), S.T("riss")

    def stelle(b, t):
        du.stelle(b, t, hoch=stufe(t, ts - .2, .4))
        ruck = math.exp(-max(0, t - kn) * 3.2) * (t > kn)
        for i, ((w, x), l) in enumerate(zip(dinge, lam)):
            hell = stufe(t, an[i], .14)
            B.wert(l.data, "energy", b, 2600 + 15000 * hell + 12000 * math.exp(-max(0, t - an[i]) * 5) * (t > an[i]))
            s = .028 * math.sin(t * 1.25 + i * 1.7) + .10 * ruck * math.sin((t - kn) * 11 + i)
            # Bank und Münze schwingen von aussen herein, das Handy fällt aus dem Schloss
            q = max(0, t - an[i])
            pendel = math.exp(-3.4 * q) * math.cos(7.2 * q)
            s = s * klemme(q) + (0 if x == 0 else math.copysign(2.0, -x) * pendel)
            fall = 0 if x else 10.5 * math.exp(-7 * q) * abs(math.cos(9 * q))
            B.setze(w, b, lage((x * .9, 32 - (x > 0) * 2, 17.9 + fall - .5 * ruck * abs(math.sin((t - kn) * 9))), (0, s - x * .012, 0), 1 if t >= an[i] else WEG))
        B.wert(al.data, "energy", b, .01 + 26000 * stufe(t, nsa_, .1) * (.5 + .5 * math.sin((t - nsa_) * 10.5 - 1.2)))
        schlag = sum(math.exp(-max(0, t - a - .22) * 7) * (t > a + .22) for a in an)
        B.wert(fe.node_tree, GLUT, b, .5 + 4.5 * stufe(t, an[0], .14))
        gs.stelle(b, (0, R(.5) * math.sin(t) + R(1.0) * schlag * math.sin(t * 24) + R(2.2) * ruck * math.sin((t - kn) * 13), 0), riss=max(0, t - kn) * 3.0)
        f = sanft((t - ts + .10) / (tr - ts + .5))
        n = klemme((t - tr) / S.L("riss"))
        von = bogen((0, -5.3 + .25 * (t / max(ts, .1)), 1.22), (0, 2, 13), (0, 9.5, 19.5), f) + V((0, 3.0 * sanft(n), 1.2 * sanft(n)))
        K.stelle(b, t, von, V((0, 12, 6.2)).lerp(V((0, 32, 23.6)), f), mische(24, 26, f), 7, (0, 0, 1.3) if f < .05 else L, rolle=.05 * math.sin(f * math.pi), hand=.6, beben=.16 * ruck + .030 * schlag)
    return stelle


# ---------- 2. Das Schloss ist eine Rechenaufgabe ----------
def zahlen(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.22)
    st = objekt("sterne", None) if False else sterne()
    L = V((0, 20, 8.6))
    gs = Grossschloss("gs", B, L, 7.2)
    du = Du(B, False)
    ziffer = [stoff("z1", "#bfe4ff", .4, glut=3.2, glutfarbe="#4db4ff"), stoff("z2", "#ffe0a8", .4, glut=3.2, glutfarbe="#ffa62b")]
    tafeln = []
    for i, (zahl, m, v) in enumerate(((P1, ziffer[0], -1), (P2, ziffer[1], 1))):
        w = leer(f"zahl{i}")
        for r in range(10):
            for s in range(5):
                schrift("z", zahl[r * 5 + s], 1.18, m, ((s - 2) * .92, 0, (4.5 - r) * 1.16), eltern=w, tief=.05)
        tafeln.append((w, v))
    mal = schrift("mal", "×", 3.4, stoff("mal", "#ffffff", .4, glut=4), L, tief=.1)
    # Der arme Rechner
    tisch = leer("tisch", (0, .62, 0))
    holz, alu = stoff("tisch", "#2c3750", .5), stoff("alu", "#8d99b3", .35, metall=.8)
    objekt("platte", kiste("p", 1.3, .62, .05, .015), holz, tisch, (0, 0, .74))
    for x in (-.58, .58):
        for y in (-.24, .24):
            objekt("bein", kapsel("b", .70, .022, .018, 14, 4), holz, tisch, (x, y, .72))
    objekt("tast", kiste("t", .44, .30, .022, .01), alu, tisch, (0, -.03, .778))
    sch = leer("schirmw", (0, .125, .79), tisch)
    sch.rotation_quaternion = Matrix.Rotation(R(-14), 3, "X").to_quaternion()
    objekt("rahmen", kiste("r", .60, .016, .40, .012), alu, sch, (0, 0, .21))
    objekt("glas", kiste("g", .565, .006, .365, .008), stoff("lglas", "#081426", .3, glut=.35, glutfarbe="#1d4a86"), sch, (0, -.010, .21))
    schrift("pro", "0 %", .150, stoff("lweiss", "#ffffff", .5, glut=2.2), (0, -.017, .245), eltern=sch, tief=.002)
    objekt("balk", kiste("b", .44, .004, .030, .010), stoff("lgrau", "#2a4166", .5, glut=.5, glutfarbe="#3a66a8"), sch, (0, -.015, .115))
    objekt("balk2", kiste("b", .018, .006, .030, .006), stoff("lgruen", "#3dff9a", .5, glut=3), sch, (-.208, -.018, .115))
    ho = objekt("hocker", loft("h", [(0, .24, .24), (.02, .25, .25), (.05, .10, .10), (.40, .08, .08), (.42, .21, .21), (.47, .21, .21), (.48, .18, .18)], 32), stoff("hocker", "#232c42", .4, metall=.6), ort=(0, 0, 0))
    dl = spot("dulicht", (-1.6, -2.2, 6), (0, .1, .9), 700, 26, "#eaf2ff", .6, .2)
    flaeche("kante", (3, 3, 4), (0, 0, 1), 260, 2.5, "#5f8dff"), flaeche("kante2", (-3.5, 2.6, 3), (0, 0, 1), 160, 2, "#7fa4ff")
    punkt("lapl", (0, .30, 1.05), 5, "#6fb0ff", .15, schatten=False)
    gl = [spot("gold", (-5, 4, 18), L, 1, 40, "#ffbe6a", .7, 1), flaeche("gl", (-13, 12, 12), L, 1, 6, "#7fa8ff"), flaeche("gr", (13, 13, 14), L, 1, 6, "#8fb0ff")]
    auf_ = S.W("aufgabe", "Rechenaufgabe") + .15
    stoss, zu, tr, uni = S.W("aufgabe", "malnehmen") + .12, S.W("aufgabe", "leicht") - .04, S.T("rechner"), S.W("rechner", "länger")
    ende = tr + S.L("rechner")

    def stelle(b, t):
        x = t - S.T("aufgabe")
        for i, (w, v) in enumerate(tafeln):
            f = feder(klemme((t - auf_ - .06 * i) / .45), 1.2)
            zus = rein((t - stoss) / .30, 2)
            B.setze(w, b, lage((v * 3.05 * f * (1 - zus), 20, 8.8), (0, 0, R(-8) * v * (1 - zus)), max(WEG, klemme(f, 0, 1.1) * (1 - .75 * zus) * (t < stoss + .31))))
        B.setze(mal, b, lage(L, (R(90), 0, 0), max(WEG, feder(klemme((t - S.W("aufgabe", "riesige")) / .3)) * (1 - stufe(t, stoss + .1, .15)))))
        da = t > stoss + .30
        p = feder(klemme((t - stoss - .30) / .28))
        weg = 1 - rein((t - auf_ + .06) / .20, 2)
        vorher = t < stoss
        gs.stelle(b, (0, 0, R(24) * (1 - sanft((t - stoss - .3) / .5)) if da else R(-10) + .1 * x), gross=7.2 * (p if da else weg if vorher else 0), offen=1 - stufe(t, zu, .08) if da else 0)
        blitz = 5 * math.exp(-max(0, t - stoss - .28) * 7) * (t > stoss + .28) + 3 * math.exp(-max(0, t - auf_) * 8) * (t > auf_)
        for l, k in zip(gl, (22000, 3200, 3200)):
            B.wert(l.data, "energy", b, .01 + k * (max(da, vorher * weg) * .9 + blitz))
        # Zeitraffer: der Himmel rast, der Balken bleibt
        r = max(0, t - uni + .5)
        B.setze(st, b, Matrix.Translation((0, 40, 0)) @ Matrix.Rotation(R(52), 4, "X") @ Matrix.Rotation(.02 * t + .55 * r * r, 4, "Z"))
        muede = stufe(t, uni, 1.3)
        du.stelle(b, t, Matrix.Translation((0, -.12, 0)) @ RAUF, tippt=1, huefte=(0, 0, -.33), beug=.12 + .25 * muede, nick=.18 + .75 * muede, kopf_kipp=.28 * muede, fussl=(.15, .36, 0), fussr=(.15, .34, 0), knie=.25, hl=(.13, .40, .84 - .015 * abs(math.sin(t * 17)) * (1 - muede)), hr=(.13, .40, .84 - .015 * abs(math.cos(t * 15)) * (1 - muede)), el=(1, .2, -.4), er=(1, .2, -.4))
        B.setze(du.tel, b, lage((.45, .52, .775), (R(90), 0, .3)))
        if t < tr:
            K.stelle(b, t, (0, mische(-4.8, -2.8, sanft(x / 4)), 3.6), (0, 20, 7.9), 30, 8, L, hand=.5, beben=.10 * blitz / 5)
        else:
            f = sanft((t - tr) / (ende - tr))
            von = V((.95, -1.05, 1.72)).lerp(V((1.7, -4.3, 1.55)), sanft((t - uni + .6) / (ende - uni)))
            K.stelle(b, t, von, V((.05, .74, 1.10)).lerp(V((0, 8, 4.4)), sanft((t - uni + .6) / (ende - uni))), mische(30, 23, f), 6, (0, .7, 1.0), hand=.5)
    return stelle


# ---------- 3. Der Quantencomputer ----------
def quanten(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.24)
    leute(260, bis=30, samen=9)
    q, lampe = maschine((0, 17, 1.0), B)
    q.scale = (4.6,) * 3
    for o in list(bpy.data.objects):
        if o.name.startswith("qhalm"):
            bpy.data.objects.remove(o)
    gm = bpy.data.materials["qgold"].node_tree
    du = Du(B, False)
    dulicht()
    ml = [flaeche("ma", (-12, 4, 6), (0, 17, 11), 1, 8, "#ffd9a0"), spot("mb", (7, 0, 20), (0, 17, 10), 1, 50, "#ffcf8a", .6, 2), flaeche("mc", (8, 28, 14), (0, 17, 11), 1, 8, "#7f9dff"), spot("unten", (0, 17, 4), (0, 13, 0), 1, 110, "#ffb45a", .8, 1)]
    mk = (5200, 38000, 5200, 9000)
    hell = stoff("tafel", "#ffffff", .5, glut=3.2, glutfarbe="#fff2d8")
    woche = schrift("woche", "1 WOCHE", 1.75, hell, tief=.08)
    neun = schrift("neun", "9 MINUTEN", 1.45, stoff("tafel2", "#ffd36a", .5, glut=4, glutfarbe="#ffb020"), tief=.08)
    ganz, h1, h2 = objekt("coin", muenze(), glatt=False), objekt("coin1", muenze("m1", 1), glatt=False), objekt("coin2", muenze("m2", -1), glatt=False)
    cl = spot("cl", (-3, 0, 9), (0, 9.5, 6), 1, 40, "#ffe0b0", .6, .6)
    an, w1, bit, n9 = S.W("woche", "Quantencomputer"), S.W("woche", "Woche") - .30, S.W("minuten", "Bitcoin-Wallet") - .1, S.W("minuten", "neun")

    def stelle(b, t):
        x = t - S.T("woche")
        z = stufe(t, an, .2) * (1 if t > an + .30 or int(t * 24) % 3 else .25)
        for l, k in zip(ml, mk):
            B.wert(l.data, "energy", b, .01 + k * z)
        B.wert(gm, GLUT, b, .10 * z)
        lampen(B, lampe, b, .02 + z * (4.2 + 1.2 * math.sin(t * 16)))
        du.stelle(b, t, hoch=stufe(t, an + .05, .3))
        B.setze(woche, b, lage((0, 9, 4.0), (R(90), 0, 0), max(WEG, feder(klemme((t - w1) / .25)) * (1 - stufe(t, bit - .1, .12)))))
        B.setze(neun, b, lage((0, 9, 4.0), (R(90), 0, 0), max(WEG, feder(klemme((t - n9) / .22)))))
        fall = klemme((t - bit) / .35)
        bruch = max(0, t - n9 - .02)
        ort = V((0, 9.4, 7.6 + 9 * (1 - fall) ** 2))
        B.setze(ganz, b, lage(ort, (0, 0, .35 * math.sin(t * 2) + 3 * (1 - fall) ** 2), 1.75 if fall > 0 and bruch == 0 else WEG))
        for o, v in ((h1, 1), (h2, -1)):
            B.setze(o, b, lage(ort + V((v * (.25 + 1.6 * bruch), -.2 * bruch, .9 * bruch - 4.6 * bruch ** 2)), (.8 * bruch, v * 1.6 * bruch, .35 * math.sin(t * 2)), 1.75 if bruch > 0 and ort.z - 4.6 * bruch ** 2 > -4 else WEG))
        B.wert(cl.data, "energy", b, .01 + 5200 * (fall > 0))
        f = sanft((t - an + .2) / 1.4)
        von = V((0, -4.6, 1.15)).lerp(V((0, -5.6, 1.5)), f) + V((.9 * math.sin((t - an) * .28), 0, 0))
        st = math.exp(-max(0, t - an) * 4) * (t > an) + .8 * math.exp(-max(0, t - n9) * 6) * (t > n9)
        K.stelle(b, t, von, V((0, 12, 5.4)).lerp(V((0, 12, 6.9)), f), 23, 8, (0, 9, 5) if t > w1 else (0, 0, 1.3), beben=.06 * st, hand=.6)
    return stelle


# ---------- 4. Die Folgen ----------
def falschebank(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.26)
    G = 2.6
    d = dieb("d", B, G, 1.4)
    fe = fensterglut("fbank", 4.0)
    ba = objekt("bank", bank("bank", fe), glatt=False)
    ba.scale = (.98,) * 3
    du = Du(B)
    dulicht(1200)
    spot("bl", (-3, -4, 7), (0, 4, 2.4), 3000, 50, "#ffe2b8", .6, .5)
    flaeche("br", (-5, 7, 4), (0, 4, 2), 900, 3, "#6f9bff"), flaeche("br2", (5, 7, 5), (0, 4, 2.5), 900, 3, "#7f8dff"), flaeche("un", (2.2, 1.2, .9), (0, 4.6, .6), 260, 1.5, "#9fb8ff"), flaeche("ko", (3.2, 1.0, 5.6), (0, 4.6, 4.3), 420, 1.5, "#9fb8ff")
    hoch, x0 = S.W("bank", "Bank") - .05, S.T("bank")

    def stelle(b, t):
        x = t - x0
        u = feder(klemme((t - hoch) / .42), 1.0)
        g = .03 * math.sin((t - hoch) * 13) * (t > hoch) * math.exp(-max(0, t - hoch) * 2)
        z = 1.22 * u
        hz = mische(-.72, -.02, u)
        d.stelle(b, lage((0, 4.80, 0), gross=G * mische(.58, 1, klemme(u, 0, 1.1))), huefte=(0, 0, hz + g), beug=mische(.10, .04, u), nick=mische(.55, .30, u), fussl=(.13, .10 * (1 - u), 0), fussr=(.13, .10 * (1 - u), 0), knie=.5, hl=(.585, .30, mische(.40, .86, u)), hr=(.585, .30, mische(.40, .86, u)), el=(1, -.3, -.4), er=(1, -.3, -.4))
        B.setze(ba, b, lage((0, 3.75, z), (0, R(1.6) * math.sin(t * 7) * u * math.exp(-max(0, t - hoch - .4) * 1.5), 0), .98))
        du.stelle(b, t, Matrix.Translation((-1.05, .4, 0)) @ RAUF, hoch=stufe(t, hoch + .10, .25))
        K.stelle(b, t, (.25 - .1 * x, -4.4 + .22 * x, 1.12), (.05, 4, 2.35), 25, 6, (0, 3.6, 1.8), hand=.6)
    return stelle


def coinsweg(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.22, spiegel=.35)
    ri = dieb("d", B, 5.5, 1.5)
    m, z = muenze("klein"), np.random.default_rng(5)
    du = Du(B)
    dulicht(1500)
    hut = leer("huto")
    hm = stoff("hut", "#1c2436", .6)
    objekt("hutk", reif("k", [(0, .02), (0, .74), (.10, .82), (1.0, .88), (1.0, .82), (.12, .74), (.06, .02)], 72), hm, hut)
    objekt("hutr", reif("r", [(1.0, .86), (.96, 1.45), (1.02, 1.48), (1.06, .84)], 72), hm, hut)
    for n in ("krempe", "krone"):
        o = next(o for o in bpy.data.objects if o.name.startswith("d" + n))
        o.scale = (WEG,) * 3
    los = S.W("coins", "gehören") - .15
    liste = []
    for i in range(210):
        r, a = 1.15 * math.sqrt(z.random()), z.uniform(0, 6.28)
        h = .62 * max(0, 1 - r / 1.15) * z.random() ** .5
        liste.append((objekt("c", m, glatt=False), V((-.0 + r * math.cos(a), -.55 + r * math.sin(a) * .55, .035 + h)), z.uniform(-.35, .35, 2), z.uniform(0, 6.28), z.uniform(0, .75), z.uniform(-1, 1, 3)))
    spot("cl", (2.5, -3.5, 5), (0, -.4, .3), 900, 40, "#ffd48a", .6, .3)
    flaeche("ra", (-11, 13, 12), (0, 8, 6), 13000, 7, "#6f9bff"), flaeche("rb", (11, 13, 11), (0, 8, 6), 11000, 7, "#7f8dff")
    hl = punkt("hl", (0, 5.0, 7), 1, "#ffb43c", .5, schatten=False)
    x0 = S.T("coins")

    def stelle(b, t):
        x = t - x0
        te = ri.stelle(b, (0, 8.4, 0, 0), beug=.16, nick=.62, hl=(.15, .42, .98 + .01 * math.sin(t * 2)), hr=(.15, .42, .98 + .01 * math.sin(t * 2)), el=(1, -.1, -.5), er=(1, -.1, -.5), fussl=(.14, .05, 0), fussr=(.14, .0, 0))
        mi = (te["handl"].to_translation() + te["handr"].to_translation()) / 2 + V((0, -.35, -.55))
        B.setze(hut, b, Matrix.Translation(mi) @ Matrix.Rotation(R(16), 4, "X"))
        B.wert(hl.data, "energy", b, .01 + 260 * stufe(t, los + .5, .4))
        B.setze(hl, b, Matrix.Translation(mi + V((0, 0, 1.3))))
        for o, p, k, a, ph, d in liste:
            q = klemme((t - los - ph) / .62)
            qq = q * q * (1.6 - .6 * q)
            ziel = mi + V((d[0] * .5, d[1] * .4, .55))
            ort = bogen(p, (p.x * 2.2 + d[2], 2.4, 9.2), ziel, qq)
            B.setze(o, b, lage(ort, (R(90) + k[0] + qq * d[0] * 9, k[1] + qq * d[1] * 9, a), max(WEG, (.135 + .06 * qq) * (q < 1))))
        du.stelle(b, t, Matrix.Translation((0, .35, 0)), hoch=0, nick=mische(.55, -.10, stufe(t, los + .15, .5)))
        K.stelle(b, t, (.5, -5.4 - .5 * x, 1.15), V((0, 3, 2.6)).lerp(V((0, 5, 4.4)), sanft((t - los + .3) / .9)), 23, 6, (0, 0, 1), hand=.6)
    return stelle


def updatefremd(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.22)
    w = telefon("tel", "update")
    d, du = dieb("d", B), Du(B)
    rot = leer("rotw", eltern=w)
    objekt("rots", kiste("s", .94, .02, 1.92, .085, 6), stoff("rotschirm", "#5a0a0e", .4, glut=1.6, glutfarbe="#ff1a1a"), rot, (0, -.085, 0))
    schw = stoff("maske", "#0a0506", .6)
    objekt("rk", kugel("k", .20, .02, .22, 48, 16), schw, rot, (0, -.10, .22))
    objekt("rh", kiste("h", .62, .03, .05, .02, 4), schw, rot, (0, -.105, .37))
    objekt("rk2", kiste("h", .34, .03, .20, .05, 5), schw, rot, (0, -.105, .47))
    objekt("rsch", kiste("h", .56, .03, .30, .13, 6), schw, rot, (0, -.10, -.10))
    schrift("rt", "INSTALLIERT", .115, stoff("rtext", "#ffffff", .5, glut=2), (0, -.10, -.52), eltern=rot, tief=.003)
    dulicht(1300)
    sl = [flaeche("sl", (0, 1.5, 1.8), (0, -2, 1), 60, 1.6, "#dce8ff"), flaeche("sr", (0, 1.5, 1.8), (0, -2, 1), 1, 1.6, "#ff2a20")]
    flaeche("ka", (-3.5, 4, 3.5), (0, 1.5, 1.5), 260, 2, "#5f8dff"), flaeche("kb", (3.8, 3.2, 3), (.9, 1, 1.3), 260, 1.6, "#8fb0ff"), flaeche("kc", (2.6, -2, 2.6), (.9, 1, 1.2), 60, 1.5, "#a9c0ff")
    dr, fr = S.W("update", "installiert") + .05, S.W("update", "Fremden") + .05

    def stelle(b, t):
        x = t - S.T("update")
        B.setze(w, b, lage((0, 1.9, 2.02), gross=1.95))
        r = stufe(t, fr, .10)
        B.setze(rot, b, lage((0, 0, 0), gross=max(WEG, float(t >= fr))))
        B.wert(sl[0].data, "energy", b, .01 + 60 * (1 - r)), B.wert(sl[1].data, "energy", b, .01 + 190 * r)
        g = stufe(t, dr - .55, .45)
        tip = stufe(t, dr - .10, .10) * (1 - stufe(t, dr + .08, .15))
        zur = stufe(t, fr + .15, .25)
        # Dieb kommt von rechts und drückt den Knopf (Handyknopf auf 1.43 m)
        px = mische(1.9, .82, sanft((x + .1) / (dr - S.T("update") - .35)))
        lauf = math.sin(t * 13) * (1 - stufe(t, dr - .5, .15))
        d.stelle(b, (px, 1.35, 0, 180 + mische(-62, -18, g) + 150 * zur * 0), beug=.04, nick=.05, kopf_dreh=-.9 * zur, fussl=(.09, .17 * lauf, .05 * max(0, lauf)), fussr=(.09, -.17 * lauf, .05 * max(0, -lauf)),
                 hl=(mische(.20, .33, g), mische(.05, .36 + .07 * tip, g), mische(.84, 1.41, g)), hr=(.20, .05, .86), el=(1, .3, -.3))
        du.stelle(b, t, Matrix.Translation((-1.0, .1, 0)) @ RAUF, hoch=stufe(t, fr, .2) * .75)
        K.stelle(b, t, (-.15 + .1 * x, -4.3 + .25 * x, 1.45), (.05, 1.6, 1.95), 25, 6, (0, 1.6, 1.6), hand=.6, beben=.03 * math.exp(-max(0, t - fr) * 6) * (t > fr))
    return stelle


# ---------- 5. Die Diebe kopieren und warten ----------
def berg(c, B, K, nr):
    z = np.random.default_rng(12)
    hol = {}

    def plan(S):
        n, k, a = S.T("nochnicht"), S.T("kopie"), S.T("kopiert")
        fall = [(objekt("kopie", umschlag("freibrief", 1.0)), z.uniform(0, 6.28), 3.6 * math.sqrt(z.random()), k - .5 + z.uniform(0, 2.3), z.uniform(-1, 1, 3)) for _ in range(150)]
        ver = S.W("kopie", "Verschlüsselt")

        def kamera(b, t, K):
            for o, w, r, s, d in fall:
                q = (t - s) / .75
                boden = 1.75 * max(0, 1 - r / 4.3) ** 1.15 + .12
                if q <= 0:
                    B.setze(o, b, lage((0, 0, -9), gross=WEG))
                else:
                    e = 1 - klemme(q)
                    B.setze(o, b, lage((r * math.cos(w), r * math.sin(w), boden + 8.5 * e), (R(-72) + d[0] * .4 + e * 5 * d[1], d[1] * .3 + e * 3 * d[2], w + math.pi / 2), 1.2))
            e = S.bild(t)
            x = t - S.T(e)
            if e == "nochnicht":
                f = sanft(x / S.L(e))
                K.stelle(b, t, V((0, -11.2, 2.0)).lerp(V((0, -8.9, 1.45)), f), V((0, 4.5, 4.9)).lerp(V((0, 4.5, 3.9)), f), 25, 9, (0, -5, 1.2), hand=.6)
            elif e == "kopie":
                f = sanft((t - S.W("kopie", "Und") + .25) / 1.2)
                von = bogen(V((.45, -3.7, 3.1)).lerp(V((.15, -2.95, 2.5)), sanft(x / 2.6)), (0, -7.5, 1.8), (0, -11.0, 1.9), f)
                st = .05 * math.exp(-max(0, t - ver) * 9) * (t > ver)
                K.stelle(b, t, von, V((0, -.35, 2.1)).lerp(V((0, 3, 3.5)), f), mische(36, 25, f), mische(3.6, 9, f), V((0, -.45, 2.05)).lerp(V((0, -4, 1.5)), f), beben=st, hand=.6)
            else:
                f = sanft(x / S.L(e))
                K.stelle(b, t, V((-.55, -3.0, 2.55)).lerp(V((.1, -2.45, 2.35)), f), (0, -.35, 2.06), 38, 3.0, (0, -.45, 2.05), hand=.6)
        nie = 1e9
        return dict(aus=n - 1, masch=nie, auf=nie, zu=ver, t0=k + .25, uhr=S.W("kopie", "warten") - .15, kamera=kamera, hell=2.6, rest=.10)
    return ST.tresor(c, B, K, nr, plan)


# ---------- 6. Das Auge ----------
def auge(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.18)
    leute(220, bis=26, samen=15)
    L, A = V((0, 26, 9.9)), V((0, 44, 34.5))
    gs = Grossschloss("gs", B, L, 7).risse(RISS)
    du = Du(B, False)
    dulicht(1300)
    ei = leer("auge", A)
    ka, he = stoff("augekalt", "#cfe6ff", .4, glut=5, glutfarbe="#6fb8ff"), stoff("augeheiss", "#ffffff", .4, glut=14, glutfarbe="#e4f3ff")
    # Mandelform als Rohr, Iris als Ringe mit feinen Strahlen
    rand = [(13 * math.cos(a), 0, 6.2 * math.copysign(abs(math.sin(a)) ** 1.35, math.sin(a))) for a in np.linspace(0, 2 * math.pi, 73)]
    lid = leer("lid", eltern=ei)
    rohr("lidr", rand, .22, ka, lid, False)
    iris = leer("iris", eltern=ei)
    for r, d in ((5.3, .22), (4.4, .10), (2.6, .10)):
        o = objekt("ring", reif("r", [(-d, r), (0, r + d), (d, r), (0, r - d)], 120), ka, iris)
        o.rotation_mode, o.rotation_euler = "XYZ", (R(90), 0, 0)
    t_ = [(kiste("s", .07, .07, 1.45, .01, 1), Matrix.Rotation(i * 2 * math.pi / 44, 4, "Y") @ lage((0, 0, 3.5)), 0) for i in range(44)]
    objekt("strahlen", vereine("st", t_, [ka]), eltern=iris, glatt=False)
    objekt("pupille", kugel("p", 1.7, .5, 1.7, 48, 24), he, iris)
    kg = strahl("kegel", A, L + V((0, 0, .5)), 1.2, 6.5, "#9fd0ff", .10)
    al = [spot("al", A + V((0, -2, 0)), L, 1, 46, "#bfe0ff", .6, 2), spot("av", (0, 8, 24), L, 1, 44, "#a9d2ff", .7, 1.5), flaeche("al2", (-14, 18, 14), L, 1, 6, "#6f9bff")]
    rl = punkt("rl", L + V((0, -6, 0)), 1, "#ff5a26", 1, schatten=False)
    auf, sw, ni = S.T("auge") + .25, S.W("auge", "schwächt"), S.W("niemand", "niemand")

    def stelle(b, t):
        off = stufe(t, auf, .55) * (1 - .93 * stufe(t, ni - .05, .16))
        zw = 1 - .9 * math.exp(-((t - auf - 1.6) / .06) ** 2)  # einmal blinzeln
        h = max(.02, off * zw)
        B.setze(lid, b, lage(gross=(1, 1, h)))
        bx, bz = 1.3 * math.sin(t * 1.4) * (t < sw - .4), -1.0 * stufe(t, auf + .8, .3)
        B.setze(iris, b, lage((bx, .2, bz * h), (0, .25 * t, 0), (1, 1, 1) if h > .93 else (max(WEG, h), 1, max(WEG, h))))
        B.setze(kg, b, kg.matrix_basis.copy() if False else Matrix.Translation(A) @ (L - A).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((max(WEG, off), max(WEG, off), 1, 1)))
        for l, k in zip(al, (90000, 9000, 2600)):
            B.wert(l.data, "energy", b, .01 + k * off * zw + (900 if l is al[2] else 0))
        ri = max(0, t - sw)
        B.wert(rl.data, "energy", b, .01 + 900 * stufe(t, sw, .4))
        gs.stelle(b, (0, R(1.5) * math.exp(-ri * 4) * math.sin(ri * 30) * (ri > 0), 0), riss=.35 + ri * 2.6)
        zk = stufe(t, ni + .15, .25)
        du.stelle(b, t, hoch=stufe(t, auf + .1, .4) * (1 - .8 * zk))
        x = (t - S.T("auge")) / (S.L("auge") + S.L("niemand"))
        K.stelle(b, t, (.0, -5.4 + 1.3 * x, 1.1 + .15 * x), (0, 14, 7.6), 23, 8, (0, 0, 1.4) if t < auf + .2 else L, hand=.6, beben=.07 * math.exp(-ri * 5) * (ri > 0) + .008 * off)
    return stelle


# ---------- 7. Schlösser tauschen ----------
def neustoffe():
    return stoff("neukoerper", "#17c987", .28, metall=.55, lack=.6, glut=.55, glutfarbe="#0fd68a"), stoff("neubuegel", "#e6fff4", .2, metall=1)


def tausch(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.24)
    tel = telefon("tel", "chat")
    alt = Grossschloss("alt", B, (0, 0, 0), 1.5).risse(RISS)
    neu = Grossschloss("neu", B, (0, 0, 0), 1.5, *neustoffe())
    mini = []
    for i, st in enumerate(((stoff("grossgold", "#e8a02c"), stoff("grossstahl", "#c9d3e4")), neustoffe())):
        g = Grossschloss(f"mini{i}", B, (0, 0, 0), 1, *st)
        t = []
        bpy.context.view_layer.update()
        for o in [o for o in bpy.data.objects if o.name.startswith(f"mini{i}") and o.type in ("MESH", "CURVE") and o.data]:
            m = netz_von(o)
            t.append((m, o.matrix_world.copy(), 0 if o.name[5:6] in "kv" else (2 if o.name[5:6] in "lm" else 1)))
        n = vereine(f"mininetz{i}", t, [st[0], st[1], stoff("schlossloch", "#0c0a08")])
        for o in [o for o in bpy.data.objects if o.name.startswith(f"mini{i}")]:
            bpy.data.objects.remove(o)
        mini.append(n)
    z, feld = np.random.default_rng(3), []
    while len(feld) < 74:
        p = V((z.uniform(-9, 9), z.uniform(6.5, 17), z.uniform(.8, 15)))
        if (abs(p.x) > 1.0 + p.y * .13 or p.z > 6.8) and all((p - q[0]).length > 1.7 for q in feld):
            feld.append((p, objekt("a", mini[0], glatt=False), objekt("n", mini[1], glatt=False), z.uniform(0, 6.28), z.uniform(.75, 1.25)))
    du = Du(B, False)
    dulicht(1300)
    spot("tl", (-3, -3, 8), (0, 5, 3), 2600, 45, "#ffe6c4", .6, .5)
    flaeche("fl", (-9, 2, 9), (0, 12, 7), 2600, 6, "#ffd2a0"), flaeche("fr", (9, 3, 6), (0, 12, 7), 1700, 6, "#8fb0ff"), flaeche("hi", (0, 22, 12), (0, 10, 6), 3000, 8, "#5f8dff")
    gl = punkt("gl", (0, 3.4, 2.8), 1, "#2dffa8", .4, schatten=False)
    los, wa, an = S.W("tausch", "überall") - .1, S.W("tausch", "WhatsApp"), S.W("tausch", "angefangen")

    def stelle(b, t):
        x = t - S.T("tausch")
        for p, a, n, ph, g in feld:
            s = los + .05 + (p.z / 15 * .55 + abs(p.x) / 9 * .35)
            f = sanft((t - s) / .40)
            dr = R(180) * f + .25 * math.sin(t * .9 + ph)
            o = p + V((0, 0, .18 * math.sin(t * 1.1 + ph)))
            B.setze(a, b, lage(o, (0, 0, dr), g if f < .5 else WEG))
            B.setze(n, b, lage(o, (0, 0, dr + math.pi), g if f >= .5 else WEG))
        B.setze(tel, b, lage((0, 5, 2.75 + .04 * math.sin(t * 1.2)), gross=2.2))
        ab, da = max(0, t - an + .32), klemme((t - an + .16) / .20)
        o = V((0, 4.45, 2.55 + .04 * math.sin(t * 1.2)))
        alt.stelle(b, (ab * 2.5, ab * 1.8, 0), o + V((1.1 * ab, -1.6 * ab, 1.2 * ab - 7 * ab * ab)), 1.5 if ab < 1.1 else 0, offen=stufe(t, an - .42, .08), riss=2)
        neu.stelle(b, (0, 0, 0), o + V((0, -1.6 * (1 - da), 0)), 1.5 * feder(da) if da > 0 else 0, offen=1 - stufe(t, an + .05, .07))
        B.wert(gl.data, "energy", b, .01 + 90 * da + 500 * math.exp(-max(0, t - an - .05) * 6) * (t > an + .05))
        du.stelle(b, t, Matrix.Translation((-.0, .2, 0)) @ RAUF)
        f = sanft((t - wa + .55) / 1.1)
        K.stelle(b, t, V((0, -8.2, 3.2)).lerp(V((0, -3.4, 1.45)), f), V((0, 8, 5.6)).lerp(V((0, 5, 2.75)), f), mische(23, 27, f), 7, (0, 5, 3), hand=.6, beben=.03 * math.exp(-max(0, t - an - .05) * 7) * (t > an + .05))
    return stelle


def banken(c, B, K, nr):
    S = Szene(c, B, K)
    nacht(.24)
    haus, plan = [], [(-2.0, 6, .02), (2.0, 6, .02), (-2.0, 9, 3.6), (2.0, 9, 3.6), (-2.0, 12, 7.6), (2.0, 12, 7.6)]
    gut = 3
    for y, h in ((9, 3.6), (12, 7.6)):
        objekt("stufe", kiste("s", 7.6, 2.4, h, .06), stoff("sockel", "#1b2438", .5), ort=(0, y, h / 2))
    for i, p in enumerate(plan):
        f = fensterglut(f"f{i}", 3)
        objekt(f"bank{i}", bank(f"bank{i}", f), ort=p, glatt=False)
        s = Grossschloss(f"s{i}", B, V(p) + V((0, -.78, .82)), .92, *(neustoffe() if i == gut else ())) if i == gut else Grossschloss(f"s{i}", B, V(p) + V((0, -.78, .82)), .92).risse(RISS, .05)
        l = spot(f"l{i}", V(p) + V((0, -4.5, 3.6)), V(p) + V((0, 0, 1.1)), 1, 44, "#ffe2b8", .6, .3)
        haus.append((f, s, l))
    du = Du(B, False)
    dulicht(1100)
    flaeche("ra", (-10, 14, 11), (0, 8, 4), 3400, 6, "#6f9bff"), flaeche("rb", (10, 14, 11), (0, 8, 4), 3400, 6, "#7f8dff")
    gl = punkt("gl", V(plan[gut]) + V((0, -2, 1.2)), 1, "#2dffa8", .4, schatten=False)
    ban, sechs = S.W("banken", "Banken"), S.W("banken", "sechste") - .05

    def stelle(b, t):
        x = t - S.T("banken")
        for i, (f, s, l) in enumerate(haus):
            aus = 0 if i == gut else stufe(t, ban + .10 + .09 * ((i * 2) % 5), .10)
            h = 1 - .97 * aus
            j = stufe(t, sechs, .15) if i == gut else 0
            B.wert(f.node_tree, GLUT, b, 3.2 * h + 2 * j)
            B.wert(l.data, "energy", b, .01 + 420 * (.10 + .90 * h) + 700 * j)
            if i == gut:
                s.stelle(b, gross=.92 * feder(klemme((t - sechs) / .24)) if t > sechs else 0, offen=1 - stufe(t, sechs + .22, .07))
            else:
                s.stelle(b, riss=2)
        B.wert(gl.data, "energy", b, .01 + 110 * stufe(t, sechs, .15))
        du.stelle(b, t, Matrix.Translation((0, -.6, 0)) @ RAUF, hoch=stufe(t, sechs, .3))
        K.stelle(b, t, (.3 - .10 * x, -6.4 + .30 * x, 1.7), (0, 8, 4.7), 31, 8, (0, 8, 4), hand=.6)
    return stelle


def riese2(c, B, K, nr):
    return ST.riese(c, B, K, nr, ("öffnet", "jemand"))


BLOECKE = [("himmel", himmel_, ["haengt", "sorte", "riss"]), ("zahlen", zahlen, ["aufgabe", "rechner"]), ("quanten", quanten, ["woche", "minuten"]), ("falschebank", falschebank, ["bank"]), ("coinsweg", coinsweg, ["coins"]), ("updatefremd", updatefremd, ["update"]), ("berg", berg, ["nochnicht", "kopie"]), ("altberg", berg, ["kopiert"]), ("ki", auge, ["auge", "niemand"]), ("wechsel", tausch, ["tausch"]), ("haeuser", banken, ["banken"]), ("riese", riese2, ["fremder", "ok"])]
