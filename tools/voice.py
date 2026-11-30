"""
Voice an episode script with Kokoro TTS (offline) and build its timeline.

Usage:  .venv-tts/bin/python -I tools/voice.py episodes/in-this-town
Out:    public/<episode>/audio/line_NNN.wav, public/<episode>/dialogue.wav, public/<episode>/timeline.json

- Every line is synthesised with the character's voice; text is lower-cased for the TTS
  (ALL-CAPS words otherwise get spelled out) but captions keep the original casing.
- Characters with "pitch_hz" are resampled (asetrate) to that median pitch — the natural way,
  like a slightly sped-up recording — and "wpm" sets their pace with a time-stretch afterwards.
  Both are calibrated once per character on a reference passage, so every line sounds the same.
- Lines are packed back-to-back with short gaps; "scratch": true leaves room for a record scratch.
- Word timings are estimated from letter counts; a mouth-open envelope (30 fps) drives lip-sync.
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ep_dir = os.path.join(ROOT, sys.argv[1])
ep = json.load(open(os.path.join(ep_dir, "script.json")))
name = os.path.basename(ep_dir.rstrip("/"))
out = os.path.join(ROOT, "public", "episodes", name)
os.makedirs(os.path.join(out, "audio"), exist_ok=True)

SR = 24000
FPS = 30
GAP, SCENE_GAP, SCRATCH = 0.2, 0.35, 0.6
k = Kokoro(os.path.join(ROOT, ".tts/kokoro-v1.0.onnx"), os.path.join(ROOT, ".tts/voices-v1.0.bin"))


sys.path.insert(0, os.path.dirname(__file__))
from voice_analyze import analyze

CALIBRATION = ("When my parents moved us here, I thought it was just a normal town. "
               "My mum told me to go outside and make some friends.")
_chains = {}


def synth(text, cfg):
    audio, sr = k.create(text, voice=cfg["voice"], speed=cfg.get("speed", 1.0), lang=cfg.get("lang", "en-us"))
    audio = np.asarray(audio, dtype=np.float32)
    nz = np.where(np.abs(audio) > 0.01)[0]                     # trim leading/trailing silence
    return (audio[max(0, nz[0] - 240): nz[-1] + 480] if len(nz) else audio), sr


def ffmpeg(audio, sr, chain):
    sf.write("/tmp/_v_in.wav", audio, sr)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/_v_in.wav", "-af", chain, "/tmp/_v_out.wav"], check=True)
    return sf.read("/tmp/_v_out.wav", dtype="float32")[0]


def chain_for(who, cfg):
    """Calibrate a character's processing once: resample to pitch_hz, time-stretch to wpm."""
    if who in _chains:
        return _chains[who]
    chain = f"aresample={SR}"
    if cfg.get("pitch_hz") or cfg.get("wpm"):
        a, sr = synth(CALIBRATION.lower(), cfg)
        sf.write("/tmp/_cal.wav", a, sr)
        factor = cfg["pitch_hz"] / analyze("/tmp/_cal.wav")[0] if cfg.get("pitch_hz") else 1.0
        chain = f"asetrate={int(sr * factor)},aresample={SR}"
        if cfg.get("wpm"):
            b = ffmpeg(a, sr, chain)
            wpm = len(CALIBRATION.split()) / (len(b) / SR / 60)
            chain += f",rubberband=tempo={cfg['wpm'] / wpm:.3f}:transients=smooth:window=long"
        print(f"[{who}] {chain}")
    _chains[who] = chain
    return chain


def tts(text, cfg, who):
    spoken = text.lower().replace("...", ",").replace("?!", "?").replace("…", ",")
    audio, sr = synth(spoken, cfg)
    audio = ffmpeg(audio, sr, chain_for(who, cfg))
    return audio / max(0.05, np.abs(audio).max()) * 0.85


def word_times(text, start, dur):
    words = text.split()
    weights = [len(re.sub(r"[^\w']", "", w)) + 1.5 + (2 if re.search(r"[,.!?]$", w) else 0) for w in words]
    total, t, res = sum(weights), start, []
    for w, wt in zip(words, weights):
        res.append([round(t, 3), w])
        t += dur * wt / total
    return res


def envelope(audio):
    hop = SR // FPS
    frames = [float(np.sqrt(np.mean(audio[i:i + hop] ** 2))) for i in range(0, len(audio), hop)]
    peak = max(frames) or 1
    return [round(min(1, f / peak * 1.6), 2) for f in frames]


t = 0.4
lines, track = [], np.zeros(int(SR * 200), dtype=np.float32)
for si, scene in enumerate(ep["scenes"]):
    scene_start = t
    for li, line in enumerate(scene["lines"]):
        cfg = ep["cast"][line["who"]]
        audio = tts(line["text"], cfg, line["who"])
        dur = len(audio) / SR
        idx = len(lines)
        sf.write(os.path.join(out, "audio", f"line_{idx:03d}.wav"), audio, SR)
        s0 = int(t * SR)
        track[s0:s0 + len(audio)] += audio
        lines.append({"i": idx, "scene": scene["id"], "who": line["who"], "vo": bool(line.get("vo")),
                      "text": line["text"], "start": round(t, 3), "end": round(t + dur, 3),
                      "scratch": bool(line.get("scratch")), "hold": line.get("hold", 0),
                      "words": word_times(line["text"], t, dur), "mouth": envelope(audio)})
        t += dur + (SCRATCH if line.get("scratch") else GAP) + line.get("hold", 0)  # hold = silent action beat
        print(f"{t:6.2f}s  {line['who']:9s} {line['text']}")
    scene["start"], scene["end"] = round(scene_start - (0.2 if si else 0.4), 3), round(t, 3)
    t += SCENE_GAP
# scenes butt up against each other
for a, b in zip(ep["scenes"], ep["scenes"][1:]):
    b["start"] = a["end"]
end_card = {"start": round(t, 3), "end": round(t + ep["endCard"]["duration"], 3), "text": ep["endCard"]["text"],
            "style": ep["endCard"].get("style", "")}
total = end_card["end"]
sf.write(os.path.join(out, "dialogue.wav"), track[: int(total * SR)], SR)
json.dump({"title": ep["title"], "duration": round(total, 3), "fps": FPS,
           "scenes": [{k2: s[k2] for k2 in ("id", "name", "start", "end")} for s in ep["scenes"]],
           "lines": lines, "endCard": end_card}, open(os.path.join(out, "timeline.json"), "w"), indent=1)
words = sum(len(l["text"].split()) for l in lines)
print(f"\nTotal {total:.1f}s, {words} words, {words / (total / 60):.0f} wpm")
