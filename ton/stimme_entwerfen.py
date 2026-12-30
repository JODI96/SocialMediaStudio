"""Entwirft Stimmproben zu bibliothek/stimmen/<name>/stimme.json und misst sie.

Aufruf:  python ton/stimme_entwerfen.py viktor nico
"""
import json
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

WURZEL = Path(__file__).resolve().parent.parent
m = Qwen3TTSModel.from_pretrained(str(WURZEL / "ton/modelle/VoiceDesign"), device_map="cuda:0", dtype=torch.bfloat16,
                                  attn_implementation="sdpa")
for name in sys.argv[1:]:
    ordner = WURZEL / "bibliothek/stimmen" / name
    s = json.loads((ordner / "stimme.json").read_text(encoding="utf-8"))
    for seed in s["seeds"]:
        torch.manual_seed(seed)
        wavs, sr = m.generate_voice_design(text=s["text"], language="German", instruct=s["beschreibung"])
        sf.write(str(ordner / f"probe_{seed}.wav"), wavs[0], sr)
        y = librosa.resample(np.asarray(wavs[0], np.float32), orig_sr=sr, target_sr=16000)
        f, _, _ = librosa.pyin(y, fmin=50, fmax=350, sr=16000)
        print(f"{name} {seed}: {len(y) / 16000:.1f}s  Tonhöhe {np.nanmedian(f):.0f} Hz  Melodie ±{np.nanstd(f):.0f}", flush=True)
