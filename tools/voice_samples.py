"""
Audition narrator voices against a reference clip.
For each base voice: measure its natural pitch, pick the resample factor that lands on the
target pitch, then choose the TTS speed so the final pace matches the target syllable rate.

Usage: voice_samples.py <target_hz> <target_syll_per_s> <out_dir> voice [voice ...]
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

sys.path.insert(0, os.path.dirname(__file__))
from voice_analyze import analyze

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
target_hz, target_rate, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
voices = sys.argv[4:]
os.makedirs(out, exist_ok=True)
TEXT = ("When my parents moved us here, I thought it was just a normal town. "
        "My mum told me to go outside and make some friends. "
        "Wait, you're gay too?! I'm moving tomorrow!")
k = Kokoro(os.path.join(ROOT, ".tts/kokoro-v1.0.onnx"), os.path.join(ROOT, ".tts/voices-v1.0.bin"))


def make(voice, speed, factor, path):
    a, sr = k.create(TEXT.lower(), voice=voice, speed=speed, lang="en-us")
    sf.write("/tmp/_s.wav", np.asarray(a, dtype=np.float32), sr)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/_s.wav", "-af",
                    f"asetrate={int(sr * factor)},aresample=24000,loudnorm=I=-16:TP=-1.5", path], check=True)


for i, v in enumerate(voices):
    make(v, 1.0, 1.0, "/tmp/_base.wav")
    hz, _, _, rate = analyze("/tmp/_base.wav")
    factor = target_hz / hz
    speed = max(0.6, min(1.4, target_rate / (rate * factor)))
    label = chr(65 + i)
    path = os.path.join(out, f"sample_{label}_{v}.wav")
    make(v, speed, factor, path)
    fhz, lo, hi, frate = analyze(path)
    print(f"{label} {v:10s} base {hz:4.0f}Hz -> pitch x{factor:.2f}, speed {speed:.2f}  =>  {fhz:4.0f} Hz ({lo:.0f}-{hi:.0f}), {frate:.1f} syll/s")
