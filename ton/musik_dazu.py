"""Macht aus dem fertigen Film eine zweite Fassung mit Musik. Das Lied beginnt bei Sekunde 0 und wird unter der Stimme leiser.
Aufruf: python ton/musik_dazu.py <projekt> <lieddatei> [ziel.mp4]"""
import json, re, subprocess, sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


def laut(datei, zusatz=()):
    a = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(datei), *zusatz, "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", a)[-1])


def main(projekt, lied, ziel=None):
    o = WURZEL / "projekte" / projekt
    film = o / "export" / f"{projekt}.mp4"
    ziel = Path(ziel) if ziel else o / "export" / f"{projekt}_mit_musik.mp4"
    dauer = json.loads((o / "zeitplan.json").read_text(encoding="utf-8"))["dauer"]
    plus = -17 - laut(lied, ("-t", str(dauer)))
    filt = (f"[1:a]atrim=0:{dauer},aresample=48000,aformat=channel_layouts=stereo,volume={plus:.2f}dB,afade=t=out:st={dauer - .35}:d=0.35,apad=whole_dur={dauer}[m];"
            "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit[s][k];"
            "[m][k]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=220:makeup=1[l];"
            "[s][l]amix=inputs=2:normalize=0,alimiter=limit=0.84:level=0[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(film), "-i", str(lied), "-filter_complex", filt, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(ziel)], check=True)
    print(ziel, "Lautheit", laut(ziel))


if __name__ == "__main__":
    main(*sys.argv[1:4])
