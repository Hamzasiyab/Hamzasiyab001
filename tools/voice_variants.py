"""
Fine-tune one narrator voice: render labelled variants with explicit settings.
Usage: voice_variants.py <out_dir> <voice> LABEL:pitch_hz:formant:speed [...]
  pitch_hz  final median pitch (0 = keep the voice's natural pitch)    formant  resample factor (tone + speed)
  formant   resample factor, or "auto" = reach the pitch by resampling alone (most natural: no pitch-shifter)
  speed     TTS speed, or wNNN to hit NNN words per minute after all processing
  optional 5th field "mic" = warm EQ + gentle compression + small room, so it sounds recorded
Voice can be a blend: "am_eric+am_fenrir@0.35" (35% fenrir)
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
LANG = "en-gb" if isinstance(voice, str) and voice.startswith("b") else "en-us"
if "+" in voice:          # blend two voice styles
    a_name, rest = voice.split("+")
    b_name, w = rest.split("@")
    voice = k.get_voice_style(a_name) * (1 - float(w)) + k.get_voice_style(b_name) * float(w)
MIC = ("highpass=f=80,equalizer=f=220:t=q:w=1:g=2,equalizer=f=3200:t=q:w=1.5:g=1.5,"
       "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,aecho=0.8:0.85:28|47:0.10|0.06")

WORDS = len(TEXT.split())
GAP = 0.28   # pause between sentences, seconds (matches the episode's line gap)
_create = k.create


def create(text, voice, speed, lang):
    """Synthesise each sentence separately and join with short pauses — natural pacing
    comes from pauses, not from slowing the voice (slow TTS sounds robotic)."""
    import re
    parts, sr = [], 24000
    for sent in [x for x in re.split(r"(?<=[.!?])\s+", text) if x]:
        a, sr = _create(sent, voice=voice, speed=speed, lang=lang)
        a = np.asarray(a, dtype=np.float32)
        nz = np.where(np.abs(a) > 0.01)[0]
        parts += [a[max(0, nz[0] - 200): nz[-1] + 400], np.zeros(int(GAP * sr), np.float32)]
    return np.concatenate(parts[:-1]), sr


k.create = create
MIN_SPEED = 0.88   # below this Kokoro starts to sound drawn-out


def speech_seconds(a, sr):
    nz = np.where(np.abs(a) > 0.01)[0]
    return (nz[-1] - nz[0]) / sr if len(nz) else len(a) / sr


for spec in specs:
    label, hz, formant, speed, *flags = spec.split(":")
    hz = float(hz)
    if formant == "auto":       # pure resample: factor = target / natural pitch
        a, sr = k.create(TEXT.lower(), voice=voice, speed=1.0, lang=LANG)
        sf.write("/tmp/_auto.wav", np.asarray(a, dtype=np.float32), sr)
        formant = hz / analyze("/tmp/_auto.wav")[0]
    formant = float(formant)
    target_wpm = None
    if speed.startswith("w"):   # keep TTS natural; a time-stretch after processing sets the pace
        target_wpm, speed = float(speed[1:]), 0.95
    speed = float(speed)
    if speed not in base_cache:
        a, sr = k.create(TEXT.lower(), voice=voice, speed=speed, lang=LANG)
        sf.write(f"/tmp/_b{speed}.wav", np.asarray(a, dtype=np.float32), sr)
        base_cache[speed] = (f"/tmp/_b{speed}.wav", analyze(f"/tmp/_b{speed}.wav")[0], sr)
    src, base_hz, sr = base_cache[speed]
    extra = hz / (base_hz * formant) if hz > 0 else 1.0
    chain = f"asetrate={int(sr * formant)},aresample=24000"
    if abs(extra - 1) > 0.03:
        chain += f",rubberband=pitch={extra:.3f}:formant=preserved"
    path = os.path.join(out, f"{label}.wav")
    if target_wpm:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", chain, "/tmp/_pace.wav"], check=True)
        pa, psr = sf.read("/tmp/_pace.wav", dtype="float32")
        tempo = target_wpm / (WORDS / (speech_seconds(pa, psr) / 60))
        if abs(tempo - 1) > 0.02:
            chain += f",rubberband=tempo={tempo:.3f}:transients=smooth:window=long"
    if "mic" in flags:
        chain += "," + MIC
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", chain + ",loudnorm=I=-16:TP=-1.5", path], check=True)
    m, lo, hi, rate = analyze(path)
    c, F = timbre(path)
    fa, fsr = sf.read(path, dtype="float32")
    wpm = WORDS / (speech_seconds(fa, fsr) / 60)
    print(f"{label:4s} {wpm:.0f} wpm  {hz:.0f}Hz formant x{formant} speed {speed}  =>  {m:.0f} Hz ({lo:.0f}-{hi:.0f}), {rate:.1f} syll/s, centroid {c:.0f}, F {F.astype(int)}")
