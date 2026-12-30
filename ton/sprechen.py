"""Spricht alle Texte eines Projekts und misst jedes Wort.   python ton/sprechen.py <projekt>

Ergebnis: projekte/<projekt>/ton/<kennung>.wav und .json (Wortzeiten, Lautstärke pro Bild).
Unveränderte Sätze werden wiederverwendet.
"""
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

WURZEL = Path(__file__).resolve().parent.parent
SPRACHEN = {"de": "German", "en": "English", "fr": "French", "it": "Italian"}
VERSION = 3


def melde(**k):
    print("@" + json.dumps(k, ensure_ascii=False), flush=True)


def stimme(name):
    o = WURZEL / "bibliothek/stimmen" / name
    s = json.loads((o / "stimme.json").read_text(encoding="utf-8"))
    return {**s, "datei": o / s["gewaehlt"]}


def kennung(zeile, s, sprache):
    return hashlib.sha1(json.dumps([zeile["text"], zeile.get("sprich"), zeile["wer"], s["gewaehlt"], s["tempo"], s.get("tonhoehe", 1),
                                    zeile.get("seed", 0), sprache, VERSION]).encode()).hexdigest()[:12]


ZIFFERN = dict(zip("1 2 3 4 5 6 7 8 9 10 11 12".split(), "eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split()))


def normal(w):
    w = re.sub(r"[^a-z0-9äöüéè]", "", w.lower().replace("ß", "ss"))
    return ZIFFERN.get(w, w)  # die Spracherkennung schreibt "5", im Drehbuch steht "fünf"


def wortzeiten(hoerer, wav, text, sprache):
    seg, _ = hoerer.transcribe(wav, language=sprache, word_timestamps=True, condition_on_previous_text=False, beam_size=3)
    gehoert = [w for a in seg for w in a.words]
    soll = text.split()
    a, b = [normal(w) for w in soll], [normal(w.word) for w in gehoert]
    z = [None] * len(soll)
    for x, y, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n):
            z[x + k] = (gehoert[y + k].start, gehoert[y + k].end)
    guete = difflib.SequenceMatcher(None, "".join(a), "".join(b), autojunk=False).ratio()
    ende, i = (gehoert[-1].end if gehoert else len(wav) / 16000), 0
    while i < len(soll):
        if z[i] is None:
            j = i
            while j < len(soll) and z[j] is None:
                j += 1
            von, bis = z[i - 1][1] if i else (gehoert[0].start if gehoert else 0.0), z[j][0] if j < len(soll) else ende
            bis = max(bis, von + 0.08 * (j - i))
            g = np.cumsum([0] + [len(soll[k]) + 1 for k in range(i, j)])
            for k in range(i, j):
                z[k] = (von + (bis - von) * g[k - i] / g[-1], von + (bis - von) * g[k - i + 1] / g[-1])
            i = j
        i += 1
    return [{"wort": w, "start": round(float(p), 3), "ende": round(float(q), 3)} for w, (p, q) in zip(soll, z)], guete, " ".join(w.word.strip() for w in gehoert)


def ohne_pause(worte, y, sr):
    """Die Spracherkennung zählt eine Pause vor dem Wort zum Wort. Hier beginnt es erst, wenn man es hört."""
    f = int(.02 * sr)
    h = 20 * np.log10(np.array([np.sqrt((y[i:i + f] ** 2).mean()) for i in range(0, len(y) - f, f)]) + 1e-6)
    for w in worte:
        a, b, lauf, neu = int(round(w["start"] / .02)), int(round(w["ende"] / .02)), 0, 0
        still = h[a:b] < -45
        for k, x in enumerate(still):
            lauf = lauf + 1 if x else 0
            if lauf >= 6 and (~still[k + 1:]).sum() >= 3:
                neu = k + 1
        if neu:
            w["start"] = round((a + neu) * .02, 3)
    return worte


def beschneide(y, sr):
    laut = np.where(np.abs(y) > 0.012)[0]
    return y[max(0, laut[0] - int(.04 * sr)):laut[-1] + int(.12 * sr)] if len(laut) else y


def klang(m, y):
    """Fingerabdruck der Stimme: zeigt, ob eine Aufnahme wirklich nach derselben Person klingt."""
    import torch
    with torch.inference_mode():
        e = m.model.extract_speaker_embedding(audio=y, sr=24000).float()
    return e / e.norm()


def hoehe(librosa, y, sr):
    f, _, _ = librosa.pyin(librosa.resample(y, orig_sr=sr, target_sr=16000), fmin=50, fmax=350, sr=16000)
    return float(np.nanmedian(f)) if np.isfinite(f).any() else 0


def veredle(roh, ziel, s):
    """Tonhöhe, Tempo und Studioklang."""
    if s.get("modell") == "vox":  # Stimme bleibt, wie sie ist: nur Trittschall weg und auf gleiche Lautheit wie die anderen
        y, sr = sf.read(str(roh), dtype="float32")
        f = int(.03 * sr)
        h = np.array([np.sqrt((y[i:i + f] ** 2).mean()) for i in range(0, len(y) - f, f)])
        db = -16.5 - 20 * np.log10(np.sqrt((h[h > h.max() * .1] ** 2).mean()) + 1e-9)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(roh), "-af", f"highpass=f=45,volume={db:.2f}dB:precision=float,alimiter=limit=0.8:attack=4:release=80:level=false", "-ar", "48000", "-ac", "1", str(ziel)], check=True)
        return
    kette = [f"rubberband=pitch={s.get('tonhoehe', 1)}:tempo={s['tempo']}:formant=shifted",
             "highpass=f=65", "equalizer=f=140:t=q:w=0.9:g=2.5", "equalizer=f=320:t=q:w=1.2:g=-2", "equalizer=f=3600:t=q:w=1:g=2.5",
             "acompressor=threshold=-21dB:ratio=3.2:attack=6:release=110:makeup=2", "loudnorm=I=-17:TP=-2:LRA=7"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(roh), "-af", ",".join(kette), "-ar", "48000", "-ac", "1", str(ziel)], check=True)


def main(projekt):
    ordner = WURZEL / "projekte" / projekt
    p = json.loads((ordner / "projekt.json").read_text(encoding="utf-8"))
    sprache = p.get("sprache", "de")
    (ordner / "ton").mkdir(exist_ok=True)
    zeilen, stimmen, verzeichnis = [], {}, {}
    for si, sz in enumerate(p["szenen"]):
        for ei, e in enumerate(sz["einstellungen"]):
            if e.get("text"):
                s = stimmen.setdefault(e["wer"], stimme(e["wer"]))
                k = kennung(e, s, sprache)
                verzeichnis[f"{si}.{ei}"] = k
                if not (ordner / "ton" / f"{k}.json").exists() and k not in [z["k"] for z in zeilen]:
                    zeilen.append({"k": k, "text": e["text"], "sprich": e.get("sprich", e["text"]), "stimme": e["wer"], "seed": e.get("seed", 0), "wer": e["wer"]})
    (ordner / "ton" / "verzeichnis.json").write_text(json.dumps(verzeichnis), encoding="utf-8")
    melde(schritt="stimme", offen=len(zeilen))
    if not zeilen:
        return
    vox = [z for z in zeilen if stimmen[z["stimme"]].get("modell") == "vox"]
    probe = ordner / "ton/_vox"
    if vox:  # läuft als eigener Prozess und gibt den Grafikspeicher danach wieder frei
        probe.mkdir(exist_ok=True)
        for z in vox:
            s = stimmen[z["stimme"]]
            z.update(anzahl=6 if len(z["text"]) < 14 else 3, vorlage=str(s["datei"]), vorlagentext=s["text"])
        (probe / "auftrag.json").write_text(json.dumps({"ordner": str(probe), "zeilen": vox}, ensure_ascii=False), encoding="utf-8")
        with subprocess.Popen([str(WURZEL / "ton/umgebung_vox/.venv/Scripts/python.exe"), str(WURZEL / "ton/vox.py"), str(probe / "auftrag.json")], stdout=subprocess.PIPE, stderr=open(probe / "protokoll.txt", "wb")) as v:
            for x in v.stdout:
                print(x.decode("utf-8", "replace").rstrip(), flush=True)
        if v.returncode:
            raise RuntimeError("Vox-Stimme fehlgeschlagen: " + (probe / "protokoll.txt").read_text(encoding="utf-8", errors="replace")[-600:])
    import librosa
    import torch
    dlls = str(Path(torch.__file__).parent / "lib")  # Spracherkennung nutzt die CUDA-Bibliotheken von torch
    os.add_dll_directory(dlls)
    os.environ["PATH"] = dlls + os.pathsep + os.environ["PATH"]
    from faster_whisper import WhisperModel
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained(str(WURZEL / "ton/modelle/Base"), device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
    hoerer = WhisperModel("mobiuslabsgmbh/faster-whisper-large-v3-turbo", device="cuda", compute_type="int8_float16")
    vorlage = {n: m.create_voice_clone_prompt(ref_audio=str(s["datei"]), ref_text=s["text"]) for n, s in stimmen.items() if s.get("modell") != "vox"}
    marke = {}
    if p.get("auswahl"):
        for n, s in stimmen.items():
            y, sr = librosa.load(str(s["datei"]), sr=24000)
            marke[n] = (klang(m, y), hoehe(librosa, y, sr))
    for i, z in enumerate(zeilen, 1):
        melde(schritt="stimme", nr=i, von=len(zeilen), text=z["text"], wer=z["wer"])
        bester = None
        if z in vox:  # die erste fehlerfreie Aufnahme gewinnt, ausser eine andere trifft Text oder Stimme klar besser
            for w in range(z["anzahl"]):
                y, sr = librosa.load(str(probe / f"{z['k']}_{w}.wav"), sr=None)
                y = beschneide(y, sr)
                _, g, gehoert = wortzeiten(hoerer, librosa.resample(y, orig_sr=sr, target_sr=16000), z["text"], sprache)
                gleich = klang(m, librosa.resample(y, orig_sr=sr, target_sr=24000)).dot(klang(m, librosa.load(z["vorlage"], sr=24000)[0])).item()
                note = min(g, .97) * 2 + gleich - .02 * w - (0 if 5 < len(z["text"]) / (len(y) / sr) < 21 or len(z["text"]) < 8 else .5)
                melde(schritt="auswahl", text=z["text"], wurf=w, guete=round(g, 2), stimme_gleich=round(gleich, 3), dauer=round(len(y) / sr, 2), gehoert=gehoert)
                if bester is None or note > bester[3]:
                    bester = (g, y, sr, note)
            bester = bester[:3]
        elif p.get("auswahl"):  # mehrere Aufnahmen auf einmal, die beste gewinnt: Text, gleiche Stimme, gleiche Tonlage
            torch.manual_seed(700 + z["seed"])
            n = p["auswahl"]
            ws, sr = m.generate_voice_clone(text=[z["sprich"]] * n, language=[SPRACHEN[sprache]] * n, max_new_tokens=400, voice_clone_prompt=vorlage[z["stimme"]] * n)
            for w in ws:
                y = beschneide(np.asarray(w, np.float32), sr)
                _, g, _ = wortzeiten(hoerer, librosa.resample(y, orig_sr=sr, target_sr=16000), z["text"], sprache)
                gleich = klang(m, y).dot(marke[z["stimme"]][0]).item()
                f = hoehe(librosa, y, sr)
                ton = abs(np.log2(f / marke[z["stimme"]][1])) if f else 1
                tempo = len(z["text"]) / (len(y) / sr)
                note = min(g, .97) * 2 + gleich - ton * .6 - (0 if 8 < tempo < 21 else .5)
                if bester is None or note > bester[3]:
                    bester = (g, y, sr, note, gleich, ton)
            melde(schritt="auswahl", text=z["text"], guete=round(bester[0], 2), stimme_gleich=round(bester[4], 3), tonlage_oktaven=round(bester[5], 2))
            bester = bester[:3]
        for versuch in range(0 if bester else 4):
            torch.manual_seed(700 + z["seed"] * 10 + versuch)
            w, sr = m.generate_voice_clone(text=z["sprich"], language=SPRACHEN[sprache], max_new_tokens=600, voice_clone_prompt=vorlage[z["stimme"]])
            y = np.asarray(w[0], np.float32)
            laut = np.where(np.abs(y) > 0.012)[0]
            y = y[max(0, laut[0] - int(.04 * sr)):laut[-1] + int(.12 * sr)] if len(laut) else y
            _, g, _ = wortzeiten(hoerer, librosa.resample(y, orig_sr=sr, target_sr=16000), z["text"], sprache)
            tempo = len(z["text"]) / (len(y) / sr)
            g -= 0 if 6 < tempo < 24 else .5
            if bester is None or g > bester[0]:
                bester = (g, y, sr)
            if g > .9:
                break
        g, y, sr = bester
        roh, ziel = ordner / "ton" / f"{z['k']}_roh.wav", ordner / "ton" / f"{z['k']}.wav"
        sf.write(str(roh), y, sr)
        veredle(roh, ziel, stimmen[z["stimme"]])
        roh.unlink()
        fertig, fsr = librosa.load(str(ziel), sr=16000)
        worte, g, gehoert = wortzeiten(hoerer, fertig, z["text"], sprache)
        worte = ohne_pause(worte, fertig, 16000)
        fps, n = 24, int(np.ceil(len(fertig) / 16000 * 24))
        rms = np.array([np.sqrt(np.mean(fertig[int(k * 16000 / fps):int((k + 1.5) * 16000 / fps)] ** 2) + 1e-9) for k in range(n)])
        pegel = np.clip(rms / np.percentile(rms, 92), 0, 1)
        ziel.with_suffix(".json").write_text(json.dumps({"text": z["text"], "wer": z["wer"], "dauer": round(len(fertig) / 16000, 3), "guete": round(g, 3),
                                             "gehoert": gehoert, "worte": worte, "pegel": [round(float(x), 2) for x in pegel]}, ensure_ascii=False), encoding="utf-8")
        melde(schritt="stimme_fertig", nr=i, von=len(zeilen), text=z["text"], guete=round(g, 2), gehoert=gehoert, dauer=round(len(fertig) / 16000, 2))


if __name__ == "__main__":
    main(sys.argv[1])
