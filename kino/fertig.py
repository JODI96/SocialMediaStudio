"""Macht aus den gerenderten Bildern das fertige Video: Untertitel, Quellen, Ton.   python kino/fertig.py <projekt> <bilderordner> <ziel.mp4>"""
import json
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
FARBE = {"viktor": "&H35C5FF&", "nico": "&H3D8CFF&", "sie": "&H35C5FF&"}  # ASS schreibt Blau-Grün-Rot


def zeit(s):
    s = max(0, s)
    return f"{int(s // 3600)}:{int(s // 60) % 60:02d}:{s % 60:05.2f}"


KLEBT = set("der die das den dem ein eine einen mit im in bei für so wie zum fast nicht und oder also die mal dann wenn ich du schon erst zwei neun keine um viel".split())


def happen(worte, laenge=19):
    """Teilt den Satz in kurze Häppchen, die man mit einem Blick liest. Satzzeichen trennen immer.
    Zahl und Einheit bleiben zusammen, und kein Häppchen endet auf einem kleinen Wort."""
    aus, satz = [], []
    for w in worte:
        satz.append(w)
        if w["wort"][-1] in ".,!?:":
            aus += teile(satz, laenge)
            satz = []
    return aus + (teile(satz, laenge) if satz else [])


def teile(satz, laenge):
    n, best = len(satz), {len(satz): (0, [])}
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            text = " ".join(x["wort"] for x in satz[i:j])
            if j > i + 1 and len(text) > laenge:
                break
            letztes = satz[j - 1]["wort"].lower()
            strafe = 10 + max(0, 9 - len(text)) * .8
            if j < n:
                strafe += 14 if any(c.isdigit() for c in letztes) else 7 if letztes in KLEBT else 0
            kosten = strafe + best[j][0]
            if i not in best or kosten < best[i][0]:
                best[i] = (kosten, [satz[i:j]] + best[j][1])
    return best[0][1]


def wann(e, w):
    n = lambda x: "".join(c for c in x.lower() if c.isalnum())
    return next(x for x in e["worte"] if n(x["wort"]) == n(w))["start"] if isinstance(w, str) else e["start"] + w


def untertitel(plan, ziel):
    kopf = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Text,Poppins ExtraBold,88,&H00FFFFFF,&H00FFFFFF,&H00100A06,&H90000000,0,0,0,0,100,100,-1,0,1,5,3,5,40,40,0,1
Style: Zahl,Poppins ExtraBold,150,&H002AC8FF,&H00FFFFFF,&H00100A06,&H90000000,0,0,0,0,100,100,-3,0,1,7,5,5,40,40,0,1
Style: Quelle,Poppins SemiBold,32,&H18FFFFFF,&H00FFFFFF,&H60100A06,&H80000000,0,0,0,0,100,100,0,0,1,2,0,8,60,60,0,1
Style: Beleg,Poppins SemiBold,34,&H00FFFFFF,&H00FFFFFF,&H50341A0C,&H50341A0C,0,0,0,0,100,100,0,0,3,10,0,8,60,60,0,1
Style: Begriff,Poppins ExtraBold,54,&H00FFFFFF,&H00FFFFFF,&H00341A0C,&H00341A0C,0,0,0,0,100,100,0,0,3,16,0,8,60,60,0,1
Style: Gross,Poppins ExtraBold,104,&H00FFFFFF,&H00FFFFFF,&H00100A06,&H90000000,0,0,0,0,100,100,-1,0,1,6,5,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    z = []
    for e in plan["einstellungen"]:
        if e.get("quelle"):
            z.append(f"Dialogue: 0,{zeit(e['start'] + .15)},{zeit(e['ende'])},Beleg,,0,0,0,,{{\\an8\\pos(540,1500)\\fad(150,80)}}Quelle: {e['quelle']}")
        for g in e.get("zahl", []):
            a, b = wann(e, g["von"]), wann(e, g["bis"])
            n = max(1, round((b - a) * plan["fps"]))
            for i in range(n + 1):  # zählt hoch, jedes Bild ein Schritt
                w = round(g["wert"] * (1 - (1 - i / n) ** 2.2))
                t0, t1 = a + i / plan["fps"], a + (i + 1) / plan["fps"] if i < n else e["ende"]
                gross = "" if i < n else "\\fscx116\\fscy116\\t(0,140,\\fscx100\\fscy100)"
                z.append(f"Dialogue: 2,{zeit(t0)},{zeit(t1)},Zahl,,0,0,0,,{{\\pos(540,330){gross}}}{g.get('vor', '')}{w}{g['nach']}")
            if g.get("dazu"):
                z.append(f"Dialogue: 2,{zeit(b)},{zeit(e['ende'])},Quelle,,0,0,0,,{{\\an5\\pos(540,435)\\fs46\\fad(120,0)}}{g['dazu']}")
        for g in e.get("begriff", []):  # Fachwort oben im Bild, für alle, die es genau wissen wollen
            stil, wo, von = ("Gross", "\\pos(540,330)", 86) if g.get("gross") else ("Begriff", "\\pos(540,290)", 80)
            z.append(f"Dialogue: 2,{zeit(wann(e, g['bei']))},{zeit(wann(e, g['bis']) if 'bis' in g else e['ende'])},{stil},,0,0,0,,{{{wo}\\fad(120,80)\\fscx{von}\\fscy{von}\\t(0,160,\\fscx100\\fscy100)}}{g['text']}")
        betont = {b.lower() for b in e.get("betont", [])}
        worte = e["worte"]
        if e.get("untertitel_bis"):  # ab diesem Wort steht der Satz schon im Bild
            n = wann(e, e["untertitel_bis"])
            worte = [w for w in worte if w["start"] < n - .001]
        stuecke = happen(worte)
        for i, h in enumerate(stuecke):
            ende = min(stuecke[i + 1][0]["start"] - .04 if i + 1 < len(stuecke) else h[-1]["ende"] + .28, h[-1]["ende"] + .6, e["ende"])
            for k, w in enumerate(h):
                a, b = (h[0]["start"] - .04 if k == 0 else w["start"]), (h[k + 1]["start"] if k + 1 < len(h) else ende)
                t = []
                for j, x in enumerate(h):
                    wichtig = x["wort"].strip(".,!?").lower() in betont
                    if j == k:
                        t.append(f"{{\\1c{FARBE[e['wer']]}\\fscx{112 if wichtig else 104}\\fscy{112 if wichtig else 104}}}{x['wort']}{{\\1c&HFFFFFF&\\fscx100\\fscy100}}")
                    else:
                        t.append(f"{{\\1c{FARBE[e['wer']]}}}{x['wort']}{{\\1c&HFFFFFF&}}" if wichtig and j < k else x["wort"])
                z.append(f"Dialogue: 1,{zeit(a)},{zeit(b)},Text,,0,0,0,,{{\\pos(540,{e.get('untertitel_y', 1395)})}}" + " ".join(t))
    ziel.write_text(kopf.replace("341A0C", plan.get("kasten", "341A0C")) + "\n".join(z) + "\n", encoding="utf-8")


def main(projekt, bilder, ziel):
    o = WURZEL / "projekte" / projekt
    plan = json.loads((o / "zeitplan.json").read_text(encoding="utf-8"))
    plan["kasten"] = json.loads((o / "projekt.json").read_text(encoding="utf-8")).get("kasten", "341A0C")  # Farbe der Textkästen, BGR
    ass = o / "aufnahme/untertitel.ass"
    ass.parent.mkdir(exist_ok=True)
    untertitel(plan, ass)
    rel = lambda p: Path(p).resolve().relative_to(WURZEL).as_posix()
    filt = f"scale=1080:1920:flags=lanczos:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,ass={rel(ass)}:fontsdir=bibliothek/schriften"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(plan["fps"]), "-start_number", "0", "-i", str(Path(bilder) / "%05d.jpg"), "-i", str(o / "ton/mischung.wav"), "-vf", filt,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(ziel)], cwd=WURZEL, check=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
