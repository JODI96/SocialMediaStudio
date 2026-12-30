"""Mischt Stimmen, Effekte und auf Wunsch eigene Musik zum fertigen Ton.   python ton/mischen.py <projekt>"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter1d
from scipy.signal import fftconvolve

from klaenge import KLAENGE, SR

WURZEL = Path(__file__).resolve().parent.parent
HALL = {"arena": (.45, .05), "geld": (.45, .045), "strom": (.5, .045), "jobs": (.3, .04), "werk": (.4, .04),
        "kueche": (.28, .035), "kuehl": (.6, .055), "labor": (.45, .045)}


def hall(x, lang, anteil):
    n = int(lang * SR)
    r = np.random.default_rng(4)
    imp = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 6.9 / lang)[:, None]
    imp[:int(.012 * SR)] = 0
    imp /= np.sqrt((imp ** 2).sum(0))
    nass = np.stack([fftconvolve(x, imp[:, k])[:len(x)] for k in (0, 1)], 1)
    return np.stack([x, x], 1) + nass * anteil * 2


def lade(pfad):
    y, sr = sf.read(str(pfad), dtype="float32", always_2d=True)
    assert sr == SR, f"{pfad} hat {sr} Hz"
    return y


def rein(ziel, x, t, laut=1.0):
    a = max(0, int(t * SR))
    x = x if x.ndim == 2 else np.stack([x, x], 1)
    x = x[:max(0, len(ziel) - a)]
    ziel[a:a + len(x)] += x * laut


def main(projekt):
    ordner = WURZEL / "projekte" / projekt
    p, plan = (json.loads((ordner / n).read_text(encoding="utf-8")) for n in ("projekt.json", "zeitplan.json"))
    n = int(plan["dauer"] * SR)
    stimme, effekte = np.zeros((n, 2)), np.zeros((n, 2))
    es = plan["einstellungen"]
    for e in es:
        raum = p["szenen"][e["szene"]]["raum"]
        if e.get("tonDatei"):
            y = lade(WURZEL / "projekte" / projekt / "ton" / e["tonDatei"])[:, 0]
            rein(stimme, hall(np.pad(y, (0, SR // 2)), *HALL.get(raum, (.4, .08))), e["tonStart"])
        for k in e["klang"]:
            rein(effekte, KLAENGE[k["art"]](e["dauer"]), k["start"], k.get("laut", .8))
        for x in e["einblendungen"]:
            rein(effekte, KLAENGE["pop"](), x["start"] - .02, .7)
            rein(effekte, KLAENGE["schlag"](), x["start"] - .01, .5)
    # Musik: leise, weicht der Sprache aus, bei Pointen kurz Stille
    mischung = stimme * 1.0 + effekte
    eigene = next((ordner / f"musik.{x}" for x in ("mp3", "wav", "m4a", "ogg") if (ordner / f"musik.{x}").exists()), None)
    if eigene:  # nur wenn du selber ein Stück in den Projektordner legst
        tmp = ordner / "ton/musik_48k.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(eigene), "-ar", str(SR), "-ac", "2", str(tmp)], check=True)
        m = lade(tmp)
        tmp.unlink()
        while len(m) < n + SR:
            x = SR * 2
            m = np.concatenate([m[:-x], m[-x:] * np.linspace(1, 0, x)[:, None] + m[:x] * np.linspace(0, 1, x)[:, None], m[x:]])
        m = m[:n].copy()
        m *= 10 ** (-19 / 20) / (np.sqrt((m ** 2).mean()) + 1e-9)
        h = uniform_filter1d(np.abs(stimme).mean(1), int(.25 * SR))
        duck = 1 - .52 * np.clip(h / (np.percentile(h, 85) + 1e-9), 0, 1)
        for e in es:
            if e.get("licht") == "aus" or e.get("musik") == "stopp":
                a, b = int((e["start"] + .28) * SR), int(e["ende"] * SR)
                duck[a:b] = 0
        duck = uniform_filter1d(duck, int(.05 * SR))
        ende = np.minimum(1, (n - np.arange(n)) / (.5 * SR))
        mischung += m * (duck * ende)[:, None] * p.get("musik_laut", 1.0)
    roh = ordner / "ton" / "roh.wav"
    sf.write(str(roh), np.clip(mischung * .7, -1, 1).astype(np.float32), SR, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(roh), "-af", "loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    w = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(roh), "-af", f"loudnorm=I=-14:TP=-1.2:LRA=9:linear=true:measured_I={w['input_i']}:measured_TP={w['input_tp']}"
                    f":measured_LRA={w['input_lra']}:measured_thresh={w['input_thresh']}:offset={w['target_offset']}", "-ar", "48000", str(ordner / "ton/mischung.wav")], check=True)
    roh.unlink()
    print("@" + json.dumps({"schritt": "mischung_fertig", "dauer": plan["dauer"]}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
