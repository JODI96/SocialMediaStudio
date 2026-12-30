"""Prüft den Ton des fertigen Films: Rauschen, Pausen, Lautheit und ob jeder Satz verstanden wird.
Aufruf: ton/umgebung/.venv/Scripts/python.exe ton/pruefen.py <projekt> [vergleichsprojekt]
Rauigkeit: tiefer ist sauberer. Klarheit: höher ist sauberer. Richtwert Stimme "sie": Rauigkeit um 0.03, Klarheit um 12 dB."""
import json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

WURZEL = Path(__file__).resolve().parent.parent
norm = lambda x: "".join(c for c in x.lower() if c.isalnum())


def ton(film, rate):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(film), "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def rauigkeit(y, sr):
    import librosa
    D = np.abs(librosa.stft(y, n_fft=2048)) ** 2
    fr, e = librosa.fft_frequencies(sr=sr, n_fft=2048), 10 * np.log10(D.sum(0) + 1e-12)
    m = D[(fr > 300) & (fr < 4000)]
    return float(np.median((np.exp(np.log(m + 1e-14).mean(0)) / (m.mean(0) + 1e-14))[e > np.percentile(e, 95) - 20]))


def klarheit(y):  # 16 kHz: Verhältnis von Stimmklang zu Rauschen in dB
    n, h, werte, w = 800, 160, [], np.hanning(800)
    r = [np.sqrt((y[i:i + n] ** 2).mean()) for i in range(0, len(y) - n, h)]
    b = np.fft.irfft(abs(np.fft.rfft(w, 4096)) ** 2)[:n]
    for i in range(0, len(y) - n, h):
        if r[i // h] < np.percentile(r, 95) * .2:
            continue
        a = np.fft.irfft(abs(np.fft.rfft(y[i:i + n] * w, 4096)) ** 2)[:n]
        m = min((a / a[0] / (b / b[0] + 1e-9))[40:200].max(), .9999)
        if m > .5:
            werte.append(10 * np.log10(m / (1 - m)))
    return float(np.median(werte)) if werte else 0.0


def messen(projekt):
    o = WURZEL / "projekte" / projekt
    film, plan = o / "export" / f"{projekt}.mp4", json.loads((o / "zeitplan.json").read_text(encoding="utf-8"))
    y, y16, zeilen = ton(film, 48000), ton(film, 16000), []
    still = np.ones(len(y), bool)
    for e in plan["einstellungen"]:
        for k in e.get("klang") or []:
            still[int(max(0, k["start"] - .05) * 48000):int((k["start"] + 2.5) * 48000)] = False
        if e.get("worte"):
            a, b = e["tonStart"], e["worte"][-1]["ende"] + .05
            still[int(max(0, a - .05) * 48000):int((b + .3) * 48000)] = False
            zeilen.append((e, rauigkeit(y[int(a * 48000):int(b * 48000)], 48000), klarheit(y16[int(a * 16000):int(b * 16000)])))
    a = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(film), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    laut, spitze = re.findall(r"I:\s+(-?[\d.]+) LUFS", a)[-1], re.findall(r"Peak:\s+(-?[\d.]+) dBFS", a)[-1]
    pause = f"{20 * np.log10(np.sqrt((y[still] ** 2).mean()) + 1e-9):.0f} dB ({still.sum() / 48000:.1f} s)" if still.sum() > 4800 else "keine ohne Klang"
    print(f"{projekt}: Rauigkeit {np.mean([z[1] for z in zeilen]):.4f}  Klarheit {np.mean([z[2] for z in zeilen]):.2f} dB  Lautheit {laut} LUFS  Spitze {spitze} dBFS  Pausen {pause}", flush=True)
    return y16, zeilen


def hoeren(y, zeilen):
    import torch
    d = str(Path(torch.__file__).parent / "lib")
    os.add_dll_directory(d)
    os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
    from faster_whisper import WhisperModel
    m = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="int8_float16")
    for e, r, k in zeilen:
        a, b = int(max(0, e["worte"][0]["start"] - .15) * 16000), int((e["worte"][-1]["ende"] + .25) * 16000)
        g = " ".join(s.text.strip() for s in m.transcribe(y[a:b], language="de")[0])
        print(f'{"gleich " if norm(g) == norm(e["text"]) else "ANDERS "}{e.get("bild") or e["nr"]}: Rauigkeit {r:.3f}, Klarheit {k:.1f} | {e["text"]}' + ("" if norm(g) == norm(e["text"]) else f" | gehört: {g}"), flush=True)


if __name__ == "__main__":
    y, zeilen = messen(sys.argv[1])
    for v in sys.argv[2:]:
        messen(v)
    hoeren(y, zeilen)
