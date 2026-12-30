"""Klangbibliothek: alles künstlich erzeugt, also ohne Rechteprobleme. Neuer Klang = neue Funktion in KLAENGE. Nur kurze, klare Klänge: kein Dauerrauschen als Raumklang."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _t(d):
    return np.arange(int(d * SR)) / SR


def _band(x, lo, hi, n=2):
    return sosfilt(butter(n, [lo, hi], "band", fs=SR, output="sos"), x)


def _tief(x, f, n=2):
    return sosfilt(butter(n, f, "low", fs=SR, output="sos"), x)


def _rausch(d, s=0):
    return np.random.default_rng(s).standard_normal(int(d * SR))


def _norm(x, p=1.0):
    return x / (np.abs(x).max() + 1e-9) * p


def gong(d=None):
    t = _t(2.4)
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((784, 1, 2.2), (1177, .6, 2.8), (2093, .5, 4), (3140, .35, 6), (4480, .2, 9)))
    ein = np.zeros(int(SR * .32))
    y = np.zeros(len(x) + 2 * len(ein))
    for i in range(3):
        y[i * len(ein):i * len(ein) + len(x)] += x * (.75 + .12 * i)
    return _norm(y, .5)


def tick(d=None):
    t = _t(.05)
    k = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 130)
    y = np.zeros(int(1.6 * SR))
    for i in range(3):
        a = int(i * .62 * SR)
        y[a:a + len(k)] += k
    return y * .28


def pop(d=None):
    t = _t(.16)
    return np.sin(2 * np.pi * (420 * t + 1900 * t ** 2)) * np.exp(-t * 26) * .45


def schlag(d=None):
    t = _t(.34)
    return _norm(np.sin(2 * np.pi * (52 * t + 26 * np.exp(-t * 26) / -1)) * np.exp(-t * 13) + .28 * _tief(_rausch(.34, 3), 1500) * np.exp(-t * 60), .75)


def strom_aus(d=None):
    t = _t(1.5)
    f = 118 * np.exp(-t * 1.6)
    brumm = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 2.4) * .3
    y = np.zeros(int(1.9 * SR))
    y[int(.28 * SR):int(.28 * SR) + len(t)] += _tief(brumm, 900)
    for z in (.28, .38, .46, .62):
        k = _band(_rausch(.05, int(z * 100)), 1200, 7000) * np.exp(-_t(.05) * 90)
        y[int(z * SR):int(z * SR) + len(k)] += k * .4
    b = schlag() * .8
    y[int(.62 * SR):int(.62 * SR) + len(b)] += b
    return y


def pointe(d=None):
    y = np.zeros(int(1.6 * SR))
    return y


def _env(n, an, ab):
    t = np.arange(n) / SR
    return np.minimum(1, t / an) * np.exp(-np.maximum(0, t - an) / ab)


def wumms(d=None, s=1, tief=48, lang=.55):
    """Riesiger Faustschlag: tiefer Druck, trockener Anschlag."""
    t = _t(lang)
    druck = np.sin(2 * np.pi * np.cumsum(tief + 95 * np.exp(-t * 28)) / SR) * np.exp(-t * 8)
    knack = _band(_rausch(lang, s), 300, 2600) * np.exp(-t * 55)
    blech = sum(np.sin(2 * np.pi * f * t + f) * np.exp(-t * k) for f, k in ((311, 16), (523, 21), (867, 30))) * .10
    return _norm(druck + .9 * knack + blech, .8)


def kampf(d=2.4):
    """Schläge im Takt der Roboter."""
    y = np.zeros(int((d + .6) * SR))
    k = 0
    for i in range(12):
        z = .92 * .46 + i * .46 - .22
        if 0 <= z < d - .12:
            x = wumms(s=i, tief=44 + 6 * (i % 2)) * (.95 if k == 0 else .5)
            a = int(z * SR)
            y[a:a + len(x)] += x[:len(y) - a]
            k += 1
    return y * .62


def zisch(d=None, lang=.34, hoch=2600):
    """Kurzer Luftzug beim Schnitt."""
    t = _t(lang)
    x = _rausch(lang, 7)
    y = np.zeros_like(x)
    for f, m in ((500, .2), (1000, .45), (hoch, .85)):
        y += _band(x, f * .7, f * 1.4) * np.exp(-((t / lang - m * .8) / .20) ** 2)
    return _norm(y, .30)


def zusammenstoss(d=None):
    a, b = wumms(s=3, tief=40, lang=.8), gong()[:int(.8 * SR)] * np.exp(-_t(.8) * 5)
    return _norm(a + .22 * b[:len(a)], .85)


def ding(d=None):
    t = _t(.9)
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((1318, 1, 6), (2637, .4, 9), (3951, .18, 13))) * .22


def stapel(d=None, lang=1.9):
    """Geldpakete klatschen aufeinander, immer schneller und höher."""
    y = np.zeros(int((lang + .4) * SR))
    for i in range(34):
        z = lang * (i / 34) ** .85
        t = _t(.09)
        x = (np.sin(2 * np.pi * (110 + i * 5) * t) * np.exp(-t * 60) + .5 * _band(_rausch(.09, i), 700, 3800) * np.exp(-t * 85)) * (.30 + .012 * i)
        a = int(z * SR)
        y[a:a + len(x)] += x
    e = wumms(s=9, tief=52) * .6
    a = int(lang * SR)
    y[a:a + len(e)] += e[:len(y) - a]
    return _norm(y, .55)


def einstecken(d=None):
    """Riesiger Stecker rastet ein, dann fällt der Strom in der Stadt aus."""
    y = np.zeros(int(2.6 * SR))
    e = wumms(s=5, tief=38, lang=.9)
    y[:len(e)] += e
    t = _t(1.9)
    ton = np.sin(2 * np.pi * np.cumsum(58 + 34 * np.minimum(1, t / 1.2)) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(116 + 68 * np.minimum(1, t / 1.2)) / SR)
    y[int(.06 * SR):int(.06 * SR) + len(t)] += ton * _env(len(t), .25, .55) * .28
    for i in range(16):
        t = _t(.05)
        x = np.sin(2 * np.pi * (1500 - i * 60) * t) * np.exp(-t * 150)
        a = int((.10 + i * .085) * SR)
        y[a:a + len(x)] += x * .16 * (1 - i / 20)
    return _norm(y, .7)


def klappe(d=None, s=2):
    """Falltür: Riegel, dann zwei Holzschläge."""
    y = np.zeros(int(.5 * SR))
    for z, f, l, q in ((0, 1700, .25, .03), (.10, 150, .8, .14), (.17, 120, .5, .16)):
        t = _t(q)
        x = (np.sin(2 * np.pi * f * t) + .5 * _band(_rausch(q, s + int(f)), 400, 3000)) * np.exp(-t * (5 / q)) * l
        a = int(z * SR)
        y[a:a + len(x)] += x
    return _norm(y, .55)


def klappen(d=None):
    y = np.zeros(int(1.6 * SR))
    for i in range(12):
        x = klappe(s=i) * (.9 - .03 * i)
        a = int(i * .075 * SR)
        y[a:a + len(x)] += x
    return _norm(y, .55)


def pfiff(d=None, lang=1.0):
    """Fallender Pfiff wie im Trickfilm."""
    t = _t(lang)
    f = 1650 * np.exp(-t * 1.25) + 14 * np.sin(2 * np.pi * 6.5 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .05) * np.minimum(1, (lang - t) / .10) * (.20 - .10 * t / lang)


def plumps(d=None):
    t = _t(.4)
    return _norm(np.sin(2 * np.pi * np.cumsum(60 + 80 * np.exp(-t * 30)) / SR) * np.exp(-t * 14) + .5 * _tief(_rausch(.4, 4), 900) * np.exp(-t * 32), .7)


def flug(d=None, lang=1.35):
    """Kamera rast am Kabel entlang: ansteigender, summender Luftzug."""
    t = _t(lang)
    u = t / lang
    luft = _band(_rausch(lang, 11), 260, 1900) * np.sin(np.pi * np.clip(u, 0, 1)) ** 2
    summ = np.sin(2 * np.pi * np.cumsum(70 + 160 * u ** 2) / SR) * np.sin(np.pi * u) ** 1.5
    return _norm(luft * .5 + summ * .7, .34)


def stecker_raus(d=None):
    """Klack, und alles fährt herunter."""
    y = np.zeros(int(1.5 * SR))
    for z, f, l in ((0, 2100, .7), (.018, 900, .9), (.045, 240, .8)):
        t = _t(.06)
        x = (np.sin(2 * np.pi * f * t) + .5 * _band(_rausch(.06, int(f)), 900, 6000)) * np.exp(-t * 95) * l
        a = int(z * SR)
        y[a:a + len(x)] += x
    t = _t(1.1)
    y[int(.05 * SR):int(.05 * SR) + len(t)] += np.sin(2 * np.pi * np.cumsum(170 * np.exp(-t * 2.3)) / SR) * np.exp(-t * 3.2) * .55
    return _norm(y, .75)


def schluck(d=None):
    """Kleiner Schluck Kaffee."""
    y = np.zeros(int(.5 * SR))
    for z, f in ((0, 330), (.13, 270)):
        t = _t(.09)
        x = np.sin(2 * np.pi * np.cumsum(f + 420 * t / .09) / SR) * np.sin(np.pi * t / .09) ** 2
        a = int(z * SR)
        y[a:a + len(x)] += x * .22
    return y


def _lege(y, x, z, laut=1.0):
    a = int(z * SR)
    x = x[:max(0, len(y) - a)]
    y[a:a + len(x)] += x * laut


def schritte(d=2.5, takt=.12):
    """Schnelles Tippeln auf Küchenfliesen."""
    y = np.zeros(int((d + .2) * SR))
    for i in range(int(d / takt)):
        t = _t(.07)
        _lege(y, (np.sin(2 * np.pi * (210 + 40 * (i % 2)) * t) + .5 * _band(_rausch(.07, i), 900, 4500)) * np.exp(-t * 85), i * takt, .20 + .06 * (i % 2))
    return y


def marsch(d=2.5):
    """Viele Füsse im Gleichschritt."""
    y = np.zeros(int((d + .3) * SR))
    for i in range(int(d / .3226) + 1):
        t = _t(.16)
        for k in range(5):
            _lege(y, (np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 40)) / SR) + .35 * _band(_rausch(.16, i * 9 + k), 500, 2600)) * np.exp(-t * 32), i * .3226 + k * .006, .16)
    return y


def platsch(d=None):
    """Zutaten werden zu Brei: tiefer Schlag und nasses Blubbern."""
    y = np.zeros(int(1.2 * SR))
    _lege(y, _norm(_band(_rausch(.35, 21), 250, 2200) * np.exp(-_t(.35) * 13)), 0, .55)
    for i in range(9):
        t = _t(.09)
        _lege(y, np.sin(2 * np.pi * np.cumsum(260 + 60 * (i * 7 % 5) + 700 * t / .09) / SR) * np.sin(np.pi * t / .09) ** 2, .04 + i * .055, .32 * (1 - i / 12))
    _lege(y, _norm(mixen(1.0)), .0, .32)
    return _norm(y, .6)


def mixen(d=2.0, lang=1.15):
    """Mixermotor läuft kurz und dreht dann aus."""
    lang = min(lang, max(.6, d))
    t = _t(lang)
    f = 172 * np.minimum(1, t / .08) * np.where(t > lang - .35, np.maximum(.35, 1 - (t - lang + .35) * 1.7), 1)
    p = 2 * np.pi * np.cumsum(f) / SR
    x = np.tanh(1.6 * (np.sin(p) + .5 * np.sin(2 * p + .4) + .3 * np.sin(5 * p))) * (1 + .18 * np.sin(2 * np.pi * 23 * t))
    return _norm(_tief(x, 1500) * np.minimum(1, t / .03) * np.minimum(1, (lang - t) / .3), .34)


def frost(d=None):
    """Knisterndes Gefrieren: viele helle Glastropfen, schnell hintereinander."""
    y, z = np.zeros(int(1.3 * SR)), np.random.default_rng(5)
    for i in range(34):
        t = _t(.16)
        f = z.uniform(2400, 6400)
        _lege(y, np.sin(2 * np.pi * f * t) * np.exp(-t * z.uniform(35, 80)), .9 * (i / 34) ** 1.3, z.uniform(.05, .16))
    return _norm(y, .32)


def schlurf(d=None, lang=.85):
    """Durch den Strohhalm schlürfen."""
    y, z = np.zeros(int((lang + .15) * SR)), np.random.default_rng(8)
    for i in range(26):
        t = _t(.06)
        _lege(y, np.sin(2 * np.pi * np.cumsum(z.uniform(230, 420) + 500 * t / .06) / SR) * np.sin(np.pi * t / .06) ** 2, lang * i / 26, z.uniform(.12, .30))
    return _norm(y, .34)


def kaputt(d=None):
    """Maschine gibt auf: zwei falsche Töne nach unten."""
    y = np.zeros(int(1.0 * SR))
    for z, f, l in ((0, 311, .20), (.22, 196, .55)):
        t = _t(l)
        p = 2 * np.pi * np.cumsum(f * (1 - .10 * t / l)) / SR
        _lege(y, _tief(np.tanh(2.2 * (np.sin(p) + .4 * np.sin(3 * p))), 1700) * np.minimum(1, t / .008) * np.minimum(1, (l - t) / .08), z, .5)
    return _norm(y, .42)


def tipp(d=None):
    t = _t(.07)
    return (np.sin(2 * np.pi * 1250 * t) * np.exp(-t * 90) + .4 * np.sin(2 * np.pi * 320 * t) * np.exp(-t * 60)) * .5


def rattern(d=None, lang=1.0):
    y = np.zeros(int((lang + .1) * SR))
    for i in range(24):
        t = _t(.045)
        _lege(y, (np.sin(2 * np.pi * (420 + 90 * (i % 3)) * t) + .5 * _band(_rausch(.045, i), 900, 5000)) * np.exp(-t * 110), lang * (i / 24) ** .8, .16 + .012 * i)
    return _norm(y, .36)


def tusch(d=None):
    """Kleiner feierlicher Akkord, wenn der Zettel kommt."""
    t = _t(1.5)
    y = np.zeros(int(1.9 * SR))
    for z, fs, l in ((0, (523, 659, 784), .45), (.16, (698, 880, 1047), 1.0)):
        x = sum(np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .15 * np.sin(6 * np.pi * f * t) for f in fs)
        _lege(y, x * np.minimum(1, t / .012) * np.exp(-t * (2.8 if l > .5 else 9)), z, .3)
    return _norm(y, .40)


def schnapp(d=None):
    """Schweres Schloss rastet ein: kurzer Metallschlag mit tiefem Körper."""
    t = _t(.5)
    y = .8 * np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-t * 45)) / SR) * np.exp(-t * 16)
    for f, a in ((1870, .30), (2930, .20), (4210, .12)):
        y += a * np.sin(2 * np.pi * f * t) * np.exp(-t * 28)
    y[:len(_t(.02))] += _band(_rausch(.02, 3), 1500, 7000) * .5
    return _norm(y, .75)


def sirene(d=None, lang=1.7):
    """Luftschutzsirene, heult einmal auf und ab."""
    t = _t(lang)
    p = 2 * np.pi * np.cumsum(210 + 330 * np.sin(np.pi * np.minimum(1, t / lang)) ** .8) / SR
    x = np.sin(p) + .5 * np.sin(2 * p) + .25 * np.sin(3 * p)
    return _norm(_tief(x, 2400) * np.minimum(1, t / .10) * np.minimum(1, (lang - t) / .5), .30)


def tief(d=None, lang=2.2):
    """Etwas Riesiges kommt: tiefer Ton, der langsam absinkt."""
    t = _t(lang)
    p = 2 * np.pi * np.cumsum(78 - 34 * t / lang) / SR
    return _norm((np.sin(p) + .45 * np.sin(2 * p) + .2 * np.sin(3 * p)) * np.minimum(1, t / .25) * np.minimum(1, (lang - t) / .9), .55)


KLAENGE = {f.__name__: f for f in (gong, tick, pop, schlag, strom_aus, pointe, wumms, kampf, zisch, zusammenstoss, ding, stapel, einstecken, klappe, klappen, pfiff, plumps, flug, stecker_raus, schluck, schritte, marsch, platsch, mixen, frost, schlurf, kaputt, tipp, rattern, tusch, schnapp, sirene, tief)}
