"""
Fine-tune one narrator voice: render labelled variants with explicit settings.
Usage: voice_variants.py <out_dir> <voice> LABEL:pitch_hz:formant:speed [...]
  pitch_hz  final median pitch     formant  resample factor (tone + speed)
  speed     TTS speed, or wNNN to hit NNN words per minute after all processing
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

sys.path.insert(0, os.path.dirname(__file__))
from voice_analyze import analyze
from voice_timbre import timbre

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
out, voice, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)
TEXT = ("When my parents moved us here, I thought it was just a normal town. "
        "My mum told me to go outside and make some friends. "
        "Wait, you're gay too?! I'm moving tomorrow!")
k = Kokoro(os.path.join(ROOT, ".tts/kokoro-v1.0.onnx"), os.path.join(ROOT, ".tts/voices-v1.0.bin"))
base_cache = {}

WORDS = len(TEXT.split())


def speech_seconds(a, sr):
    nz = np.where(np.abs(a) > 0.01)[0]
    return (nz[-1] - nz[0]) / sr if len(nz) else len(a) / sr


for spec in specs:
    label, hz, formant, speed = spec.split(":")
    hz, formant = float(hz), float(formant)
    if speed.startswith("w"):   # solve TTS speed for a target words-per-minute
        a, sr = k.create(TEXT.lower(), voice=voice, speed=1.0, lang="en-us")
        wpm1 = WORDS / (speech_seconds(np.asarray(a), sr) / formant / 60)
        speed = round(max(0.5, min(1.5, float(speed[1:]) / wpm1)), 3)
    speed = float(speed)
    if speed not in base_cache:
        a, sr = k.create(TEXT.lower(), voice=voice, speed=speed, lang="en-us")
        sf.write(f"/tmp/_b{speed}.wav", np.asarray(a, dtype=np.float32), sr)
        base_cache[speed] = (f"/tmp/_b{speed}.wav", analyze(f"/tmp/_b{speed}.wav")[0], sr)
    src, base_hz, sr = base_cache[speed]
    extra = hz / (base_hz * formant)
    chain = f"asetrate={int(sr * formant)},aresample=24000"
    if abs(extra - 1) > 0.01:
        chain += f",rubberband=pitch={extra:.3f}:formant=preserved"
    path = os.path.join(out, f"{label}.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", chain + ",loudnorm=I=-16:TP=-1.5", path], check=True)
    m, lo, hi, rate = analyze(path)
    c, F = timbre(path)
    fa, fsr = sf.read(path, dtype="float32")
    wpm = WORDS / (speech_seconds(fa, fsr) / 60)
    print(f"{label:4s} {wpm:.0f} wpm  {hz:.0f}Hz formant x{formant} speed {speed}  =>  {m:.0f} Hz ({lo:.0f}-{hi:.0f}), {rate:.1f} syll/s, centroid {c:.0f}, F {F.astype(int)}")
