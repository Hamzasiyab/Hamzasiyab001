"""
Booktube «El túnel» — soundtrack + subtitles, from work/booktube/edl_aligned.json.

Music is synthesised (instrumental, no lyrics), one mood per section as the script asks:
  soft     gentle piano arpeggios (cover, presentation, "mundo", recommendation, closing)
  mystery  slow low strings (context, characters)
  suspense low drone + soft pulse ("de qué trata")
  city     distant traffic ambience (physical space)
  tick     clock ticking (time)
  piano    sparse single piano notes (emotional effect)
  waves    sea + gulls (Iquique)
  softlow  soft, quieter (relevance)   outro  soft, swelling then fading over the end card
  none     silence (narrator, quotes, reading difficulty…)
Out: work/booktube/music.wav, sfx.wav, subs.ass
Usage: python3 tools/booktube_audio.py   (run with the TTS venv: needs numpy + soundfile)
"""
import json
import os
import re

import numpy as np
import soundfile as sf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W = f"{ROOT}/work/booktube"
E = json.load(open(f"{W}/edl_aligned.json"))
SR = 48000
N = int(E["duration"] * SR) + SR
rng = np.random.default_rng(7)
t_all = lambda n: np.arange(n) / SR
note = lambda m: 440 * 2 ** ((m - 69) / 12)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via cumulative trick is unstable for long signals; process in blocks
    for i in range(0, len(x), 4096):
        blk = x[i:i + 4096]
        out = np.empty_like(blk)
        for j, v in enumerate(blk):
            acc = (1 - a) * v + a * acc
            out[j] = acc
        y[i:i + 4096] = out
    return y


def fast_lowpass(x, k=64):   # moving-average smoothing (cheap, good enough for noise beds)
    return np.convolve(x, np.ones(k) / k, mode="same")


def piano(freq, dur, vel=0.5):
    t = t_all(int(dur * SR))
    tone = sum((0.6 / h) * np.sin(2 * np.pi * freq * h * t + h) for h in (1, 2, 3, 4, 6))
    env = np.exp(-t * (2.2 + freq / 900)) * (1 - np.exp(-t * 400))
    return vel * tone * env


def soft(n, level=1.0):
    out = np.zeros(n)
    prog = [[57, 60, 64, 69], [53, 57, 60, 65], [48, 52, 55, 60], [55, 59, 62, 67]]   # Am F C G
    step = 0.42
    k = 0
    for i in range(0, n, int(step * SR)):
        ch = prog[(k // 8) % 4]
        m = ch[[0, 1, 2, 3, 2, 1, 2, 3][k % 8]] + (12 if k % 16 >= 8 and k % 8 in (3,) else 0)
        p = piano(note(m), 2.4, 0.16)
        if k % 8 == 0:
            p[: len(p)] += piano(note(ch[0] - 12), 2.4, 0.18)[: len(p)]
        end = min(n, i + len(p)); out[i:end] += p[: end - i]; k += 1
    return out * level


def strings(n, level=1.0):
    t = t_all(n)
    out = np.zeros(n)
    chords = [[50, 57, 62, 65], [46, 53, 58, 62], [43, 50, 55, 58], [45, 52, 57, 61]]   # Dm Bb Gm A
    seg = int(6.0 * SR)
    for i in range(0, n, seg):
        ch = chords[(i // seg) % 4]
        L = min(seg + SR, n - i); tt = t[:L]
        env = np.minimum(1, tt / 1.8) * np.minimum(1, (L / SR - tt) / 1.5)
        s = sum(np.sin(2 * np.pi * note(m) * (1 + d) * tt) * (0.5 if h else 1) for m in ch for d in (-0.003, 0.003) for h in (0, 1)
                if True)
        out[i:i + L] += 0.03 * s * env
    return out * level


def suspense(n, level=1.0):
    t = t_all(n)
    drone = 0.12 * np.sin(2 * np.pi * 55 * t) + 0.05 * np.sin(2 * np.pi * 82.4 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.1 * t))
    pulse = np.zeros(n)
    for i in range(0, n, int(1.0 * SR)):
        p = piano(note(33), 0.8, 0.5) * np.exp(-t_all(int(0.8 * SR)) * 6)
        end = min(n, i + len(p)); pulse[i:end] += p[: end - i]
    high = 0.02 * np.sin(2 * np.pi * 880 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.25 * t))
    return (drone + pulse + high) * level


def city(n, level=1.0):
    noise = fast_lowpass(rng.standard_normal(n), 220) * 0.9
    out = noise * (0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t_all(n)))
    for i in range(int(2 * SR), n, int(7 * SR)):   # a distant horn now and then
        L = min(int(0.5 * SR), n - i); tt = t_all(L)
        out[i:i + L] += 0.03 * (np.sin(2 * np.pi * 392 * tt) + np.sin(2 * np.pi * 494 * tt)) * np.exp(-tt * 3)
    return out * level


def tick(n, level=1.0):
    out = np.zeros(n)
    for k, i in enumerate(range(0, n, int(0.5 * SR))):
        L = min(int(0.03 * SR), n - i); tt = t_all(L)
        out[i:i + L] += 0.35 * np.sin(2 * np.pi * (2400 if k % 2 else 1800) * tt) * np.exp(-tt * 300)
    return out * level


def sparse_piano(n, level=1.0):
    out = np.zeros(n); notes = [69, 64, 72, 67, 65, 60]
    for k, i in enumerate(range(int(0.5 * SR), n, int(2.6 * SR))):
        p = piano(note(notes[k % len(notes)]), 3.0, 0.22)
        end = min(n, i + len(p)); out[i:end] += p[: end - i]
    return out * level


def waves(n, level=1.0):
    t = t_all(n)
    surf = fast_lowpass(rng.standard_normal(n), 30) * (0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t)) ** 2) * 1.2
    gulls = np.zeros(n)
    for i in range(int(1.5 * SR), n, int(5.5 * SR)):
        L = min(int(0.35 * SR), n - i); tt = t_all(L)
        gulls[i:i + L] += 0.05 * np.sin(2 * np.pi * (1700 - 900 * tt) * tt) * np.sin(np.pi * tt / 0.35)
    return (surf + gulls) * level


MOODS = {"soft": lambda n: soft(n), "softlow": lambda n: soft(n, 0.55), "outro": lambda n: soft(n, 1.2), "mystery": strings,
         "suspense": suspense, "city": city, "tick": tick, "piano": sparse_piano, "waves": waves, "none": lambda n: np.zeros(n)}
LEVEL = {"soft": 0.5, "softlow": 0.35, "outro": 0.6, "mystery": 0.55, "suspense": 0.5, "city": 0.35, "tick": 0.35, "piano": 0.5,
         "waves": 0.45, "none": 0}

music = np.zeros(N)
cues = E["music"] + [[E["duration"], "none"]]
XF = int(1.0 * SR)
for (a, mood), (b, _) in zip(cues, cues[1:]):
    i0, i1 = int(a * SR), min(N, int(b * SR) + XF)
    seg = MOODS[mood](i1 - i0) * LEVEL[mood]
    ramp = np.ones(len(seg)); k = min(XF, len(seg) // 2)
    ramp[:k] = np.linspace(0, 1, k); ramp[-k:] = np.linspace(1, 0, k)
    if mood == "outro":   # swell then fade to silence by the end of the card
        L = len(seg); ramp *= np.minimum(1, np.linspace(0.6, 1.4, L)) * np.clip(np.linspace(3.0, 0, L), 0, 1)
    music[i0:i0 + len(seg)] += seg * ramp
music = np.tanh(music * 1.2) * 0.6
sf.write(f"{W}/music.wav", np.stack([music, music], 1).astype(np.float32), SR)


# ----------------------------------------------------------------------------- sound effects
def fx(kind):
    if kind == "whoosh":
        L = int(0.45 * SR); tt = t_all(L); n = fast_lowpass(rng.standard_normal(L), 6)
        return 0.6 * n * np.sin(np.pi * tt / 0.45) ** 2
    if kind == "thump":
        L = int(1.0 * SR); tt = t_all(L)
        return 0.9 * np.sin(2 * np.pi * (70 - 35 * tt) * tt) * np.exp(-tt * 4)
    if kind == "page":
        L = int(0.35 * SR); tt = t_all(L); n = rng.standard_normal(L)
        return 0.25 * (n - fast_lowpass(n, 12)) * np.sin(np.pi * tt / 0.35) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * tt))
    if kind == "ding":
        L = int(1.2 * SR); tt = t_all(L)
        return 0.35 * (np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 2637 * tt)) * np.exp(-tt * 3.5)
    if kind == "stamp":
        L = int(0.5 * SR); tt = t_all(L); n = fast_lowpass(rng.standard_normal(L), 20)
        return 0.9 * (n * 2 + np.sin(2 * np.pi * 90 * tt)) * np.exp(-tt * 14)
    if kind == "pop":
        L = int(0.18 * SR); tt = t_all(L)
        return 0.45 * np.sin(2 * np.pi * (500 + 900 * tt / 0.18) * tt) * np.exp(-tt * 25)
    if kind == "heartbeat":
        L = int(1.2 * SR); tt = t_all(L); out = np.zeros(L)
        for off in (0, 0.28):
            i = int(off * SR); k = L - i; tk = t_all(k)
            out[i:] += 0.8 * np.sin(2 * np.pi * 50 * tk) * np.exp(-tk * 12)
        return out
    if kind == "click":
        L = int(0.12 * SR); tt = t_all(L); n = rng.standard_normal(L)
        return 0.5 * (n - fast_lowpass(n, 8)) * np.exp(-tt * 60) + 0.3 * np.sin(2 * np.pi * 2000 * tt) * np.exp(-tt * 80)
    return np.zeros(1)


sfx = np.zeros(N)
for t, kind in E["sfx"]:
    s = fx(kind); i = int(t * SR); e = min(N, i + len(s)); sfx[i:e] += s[: e - i]
sf.write(f"{W}/sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), SR)

# ----------------------------------------------------------------------------- subtitles (ASS)
GOLD = r"{\c&H3CB2E3&}"
KEY = r"(Castel|María|Iribarne|Allende|Hunter|El túnel|túnel|celos|soledad|incomunicación|Sabato|Buenos Aires|Iquique|1946|1948|1987|Maternidad|narrador poco confiable)"


def ts(x):
    h, m = int(x // 3600), int(x % 3600 // 60)
    return f"{h}:{m:02d}:{x % 60:05.2f}"


def chunks(text, maxw=7):
    words, out, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or (len(cur) >= 4 and re.search(r"[,.:;!?»]$", w)):
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


lines = []
for s in E["subs"]:
    parts = chunks(s["text"])
    total = sum(len(p) for p in parts) or 1
    t = s["start"]
    for p in parts:
        d = (s["end"] - s["start"]) * len(p) / total
        txt = re.sub(KEY, lambda m: GOLD + m.group(0) + r"{\c&HFFFFFF&}", p, flags=re.I)
        lines.append(f"Dialogue: 0,{ts(t)},{ts(t + d)},Sub,,0,0,0,,{txt}")
        t += d
head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter ExtraBold,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,2,120,120,58,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(f"{W}/subs.ass", "w").write(head + "\n".join(lines) + "\n")
print(f"✓ music.wav  sfx.wav ({len(E['sfx'])} effects)  subs.ass ({len(lines)} lines)")
