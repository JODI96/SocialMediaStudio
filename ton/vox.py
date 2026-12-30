"""Sprachmodell VoxCPM2 für Stimmen mit "modell": "vox". Lädt sparsam, damit es auf 8 GB läuft.

Wird von sprechen.py aufgerufen:  python ton/vox.py <auftrag.json>
"""
import json
import sys
from pathlib import Path

import torch

ORDNER = Path(__file__).resolve().parent / "modelle/VoxCPM2"


def lade(laenge=1200):
    from voxcpm import VoxCPM
    from voxcpm.model import voxcpm2 as v
    alt = {k: k.__init__ for k in (torch.nn.Linear, torch.nn.Embedding)}
    ruecksetzen = {k: k.reset_parameters for k in alt}

    def schlank(k):
        def init(self, *a, **kw):
            kw.setdefault("dtype", torch.bfloat16)
            alt[k](self, *a, **kw)
        return init
    lese = v.VoxCPMConfig.model_validate_json
    try:
        for k in alt:
            k.__init__, k.reset_parameters = schlank(k), lambda self: None  # die Gewichte kommen gleich aus der Datei

        def kurz(text, *a, **kw):
            c = lese(text, *a, **kw)
            c.max_length = laenge
            return c
        v.VoxCPMConfig.model_validate_json = staticmethod(kurz)
        return VoxCPM.from_pretrained(str(ORDNER), load_denoiser=False, optimize=False)
    finally:
        for k in alt:
            k.__init__, k.reset_parameters = alt[k], ruecksetzen[k]
        v.VoxCPMConfig.model_validate_json = lese


def main(auftrag):
    import numpy as np
    import soundfile as sf
    a = json.loads(Path(auftrag).read_text(encoding="utf-8"))
    m = lade()
    for i, z in enumerate(a["zeilen"], 1):
        print("@" + json.dumps({"schritt": "stimme", "nr": i, "von": len(a["zeilen"]), "text": z["text"], "wer": z["wer"]}, ensure_ascii=False), flush=True)
        for w in range(z["anzahl"]):
            torch.manual_seed(300 + z["seed"] * 10 + w)
            y = m.generate(text=z["sprich"], prompt_wav_path=z["vorlage"], prompt_text=z["vorlagentext"], reference_wav_path=z["vorlage"], cfg_value=2.0, inference_timesteps=10)
            sf.write(str(Path(a["ordner"]) / f"{z['k']}_{w}.wav"), np.asarray(y, np.float32), m.tts_model.sample_rate, subtype="FLOAT")


if __name__ == "__main__":
    main(sys.argv[1])
