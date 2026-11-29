#!/usr/bin/env python3
"""
"In This Town, Everyone Is Gay Except for Me 💀" — vertical reel renderer.

Renders a 1080x1920 @30fps cartoon reel with offline neural narration (Kokoro TTS),
synthesized music/SFX and TikTok-style captions.

Usage:  python3 straight_alliance.py [--still SECONDS ...] [--out reel.mp4]
Needs:  ffmpeg, kokoro-onnx (+ model files, auto-downloaded), Pillow, numpy, fonts-noto-color-emoji
"""
import os, sys, math, random, subprocess, wave, argparse
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
W, H, FPS, SS = 1080, 1920, 30, 2
SR = 44100

FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# ───────────────────────────── script ─────────────────────────────
# (voice, spoken text, caption text, pre-gap seconds)
SCENES = [
    dict(min=7, lines=[
        ("narr", "In this town, everyone is gay, except for me.", "In this town, everyone is gay… except for me.", 0.3),
        ("narr", "And being the only straight guy, is basically a crime.", "And being the only straight guy is basically a crime.", 0.3)]),
    dict(min=8, lines=[
        ("narr", "My mom has a girlfriend.", None, 0.25),
        ("narr", "My dad has a boyfriend.", None, 0.25),
        ("narr", "And even my uncle has a husband.", None, 0.25),
        ("narr", "Honestly, I've never seen a straight couple in my entire life.", "Honestly, I've never seen a straight couple in my entire life.", 0.3)]),
    dict(min=8, lines=[
        ("narr", "At school, everyone constantly makes fun of me for being straight.", None, 0.25),
        ("narr", "They call me weird, ask if I'm broken, and never let me join their conversations.", "They call me weird, ask if I'm broken, and never let me join their conversations.", 0.25),
        ("kid", "Bro is straight in twenty twenty six.", "\"Bro is straight in 2026\" 💀", 0.35)]),
    dict(min=9, lines=[
        ("narr", "But one Monday, everything changes.", None, 0.3),
        ("narr", "A girl named Emily moves into town.", None, 0.4),
        ("narr", "She's from another city.", "She's from another city…", 0.2),
        ("narr", "And apparently, she's straight too.", "and apparently, she's straight too.", 0.25)]),
    dict(min=9, lines=[
        ("narr", "I immediately walk up to her, and ask if she's actually straight.", None, 0.3),
        ("narr", "She says yes.", None, 0.3),
        ("narr", "I almost start crying.", None, 0.4),
        ("narr", "I've finally found another person like me.", None, 0.4)]),
    dict(min=9, lines=[
        ("narr", "But the town isn't happy.", None, 0.3),
        ("narr", "People start whispering,", None, 0.3),
        ("narr", "the school starts investigating,", None, 0.25),
        ("narr", "and the mayor calls an emergency meeting.", None, 0.25)]),
    dict(min=13, lines=[
        ("narr", "Then Emily walks into the town meeting, grabs the microphone, and announces.", "Then Emily walks into the town meeting, grabs the microphone, and announces…", 0.3),
        ("emily", "Actually, I'm moving here permanently.", "\"Actually, I'm moving here permanently.\"", 1.3),
        ("narr", "The entire town goes silent.", None, 1.6),
        ("narr", "For the first time in history, there are two straight people living in this town.", "For the first time in history, there are TWO straight people living in this town.", 0.3)]),
    dict(min=7, tail=3.8, lines=[
        ("narr", "And that's how I finally get a friend.", None, 0.3),
        ("narr", "Unfortunately, the mayor bans us from sitting together,", None, 0.3),
        ("narr", "because we're apparently becoming too powerful.", None, 0.2)]),
]

CAP_COLOR = {"narr": (255, 255, 255), "emily": (255, 214, 102), "kid": (120, 230, 255)}


# ───────────────────────────── audio: voice ─────────────────────────────
KOKORO_DIR = os.path.join(BUILD, "kokoro")
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
# voice -> ([(kokoro voice, weight), ...], speed)
KVOICES = {
    "narr": ([("am_onyx", 0.7), ("am_michael", 0.3)], 1.12),   # deep, natural male narrator
    "emily": ([("af_heart", 1.0)], 1.0),
    "kid": ([("am_puck", 1.0)], 1.08),
}
_kok = {}


def kokoro():
    """Neural TTS (Kokoro, offline). Downloads the model files on first use."""
    if "k" not in _kok:
        from kokoro_onnx import Kokoro
        os.makedirs(KOKORO_DIR, exist_ok=True)
        for fn in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not os.path.exists(os.path.join(KOKORO_DIR, fn)):
                subprocess.run(["curl", "-sSL", "-o", os.path.join(KOKORO_DIR, fn), KOKORO_URL + fn], check=True)
        _kok["k"] = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    return _kok["k"]


def tts(name, voice, text):
    import hashlib
    key = hashlib.md5(repr((KVOICES[voice], text)).encode()).hexdigest()[:12]
    cache = os.path.join(BUILD, f"tts_{key}.npy")
    if os.path.exists(cache):
        return np.load(cache)
    a = _tts(voice, text)
    np.save(cache, a)
    return a


_piper = {}


def _pitch(a, ratio):
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "i.wav"), os.path.join(td, "o.wav")
        with wave.open(i, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", i, "-af",
                        f"rubberband=pitch={ratio}:formant=preserved", o], check=True)
        with wave.open(o) as w:
            return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def _tts_piper(model, length_scale, text, noise=0.667, noise_w=0.8, pitch=1.0):
    from piper import PiperVoice, SynthesisConfig
    if model not in _piper:
        _piper[model] = PiperVoice.load(model)
    v = _piper[model]
    a = np.concatenate([c.audio_float_array for c in v.synthesize(text, syn_config=SynthesisConfig(length_scale=length_scale, noise_scale=noise, noise_w_scale=noise_w))])
    sr = v.config.sample_rate
    n = int(len(a) * SR / sr)
    a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    if pitch != 1.0:
        a = _pitch(a, pitch)
    idx = np.where(np.abs(a) > 0.02)[0]
    a = a[max(0, idx[0] - 300): idx[-1] + 1500]
    return a / (np.abs(a).max() + 1e-6) * 0.92


def _tts(voice, text):
    if isinstance(KVOICES[voice][0], str):
        return _tts_piper(KVOICES[voice][0], KVOICES[voice][1], text, *KVOICES[voice][2:])
    k = kokoro()
    mix, speed = KVOICES[voice][:2]
    lang = KVOICES[voice][2] if len(KVOICES[voice]) > 2 else "en-us"
    style = sum(k.get_voice_style(v) * w for v, w in mix)
    a, sr = k.create(text, voice=style, speed=speed, lang=lang)
    a = np.asarray(a, np.float32)
    # resample to SR
    n = int(len(a) * SR / sr)
    a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    if len(KVOICES[voice]) > 3 and KVOICES[voice][3] != 1.0:
        a = _pitch(a, KVOICES[voice][3])
    idx = np.where(np.abs(a) > 0.02)[0]
    a = a[max(0, idx[0] - 300): idx[-1] + 1500]
    return a / (np.abs(a).max() + 1e-6) * 0.92


def build_timeline():
    os.makedirs(BUILD, exist_ok=True)
    t_glob = 0.0
    clips, caps, scenes = [], [], []
    for si, sc in enumerate(SCENES):
        t = 0.0
        starts, ends = [], []
        for li, (voice, spoken, cap, gap) in enumerate(sc["lines"]):
            a = tts(f"s{si+1}_{li}", voice, spoken)
            t += gap
            starts.append(t)
            d = len(a) / SR
            clips.append((t_glob + t, a))
            add_captions(caps, cap or spoken, voice, t_glob + t, d)
            t += d
            ends.append(t)
        dur = max(sc["min"], t + sc.get("tail", 0.7))
        scenes.append(dict(idx=si, t0=t_glob, dur=dur, starts=starts, ends=ends))
        t_glob += dur
    return scenes, clips, caps, t_glob


STYLE = dict(word_caps=False, hook=True, flash=True, post=None,
             cap_font="/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf", cap_y=1250, cap_size=92)


def add_captions(caps, text, voice, t0, d):
    if STYLE["word_caps"]:
        words = [w_ for w_ in text.replace('"', "").split() if not all(is_emoji(c) or ord(c) == 0xFE0F for c in w_)]
        wt = [len(w_) + 2 + (4 if w_[-1] in ",;" else 6 if w_[-1] in ".?!…" else 0) for w_ in words]
        t = t0
        for w_, k in zip(words, wt):
            dd = d * k / sum(wt)
            caps.append((t, t + dd, w_, CAP_COLOR[voice]))
            t += dd
        return
    words = text.split()
    chunks, cur = [], []
    for w_ in words:
        cur.append(w_)
        if len(cur) >= 3 or len(" ".join(cur)) >= 15 or w_[-1] in ",.?!…\"":
            chunks.append(" ".join(cur)); cur = []
    if cur:
        chunks.append(" ".join(cur))
    tot = sum(len(c) + 3 for c in chunks)
    t = t0
    for c in chunks:
        dd = d * (len(c) + 3) / tot
        caps.append((t, t + dd + 0.05, c, CAP_COLOR[voice]))
        t += dd


# ───────────────────────────── audio: music & sfx ─────────────────────────────
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def hz(n, octv):
    return 440.0 * 2 ** ((NOTE[n] + 12 * (octv + 1) - 69) / 12)


CHORDS = {"C": ["C", "E", "G"], "G": ["G", "B", "D"], "Am": ["A", "C", "E"], "F": ["F", "A", "C"],
          "Em": ["E", "G", "B"], "Dm": ["D", "F", "A"], "Bb": ["A#", "D", "F"]}


def add(buf, t, sig, gain=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def pluck(f, dur=0.5, bright=1.0):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for h, amp in ((1, 1.0), (2, 0.5 * bright), (3, 0.28 * bright), (4, 0.12 * bright)):
        s += amp * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (5 + 3 * h))
    env = np.minimum(1, t / 0.004)
    return s * env


def pad(f, dur):
    t = np.arange(int(dur * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * d * t) for d in (1.0, 1.003, 0.997)) / 3
    s += 0.3 * np.sin(2 * np.pi * f * 2 * t)
    env = np.minimum(1, t / 0.5) * np.minimum(1, (dur - t) / 0.6)
    return s * env


def noise(dur, decay=30.0, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(dur * SR)) / SR
    return rng.uniform(-1, 1, len(t)) * np.exp(-t * decay)


def kick(dur=0.3):
    t = np.arange(int(dur * SR)) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def lowpass(x, a=0.15):
    y = np.zeros_like(x); acc = 0.0
    # vectorised one-pole via lfilter-like trick is overkill; small sizes only
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def music_upbeat(buf, t0, t1, bpm=112, prog=("C", "G", "Am", "F"), gain=1.0):
    beat = 60 / bpm
    hat = noise(0.05, 90, 3) * 0.25
    k = kick()
    t, b = t0, 0
    while t < t1:
        ch = CHORDS[prog[(b // 4) % len(prog)]]
        if b % 2 == 0:
            add(buf, t, pluck(hz(ch[0], 2), 0.6, 0.6), 0.55 * gain)
            add(buf, t, k, 0.5 * gain)
        for n_i, n in enumerate(ch):  # off-beat strum
            add(buf, t + beat / 2 + n_i * 0.012, pluck(hz(n, 4), 0.35), 0.16 * gain)
        add(buf, t, hat, 0.5 * gain); add(buf, t + beat / 2, hat, 0.35 * gain)
        if b % 4 == 3:  # little melody tick
            add(buf, t + beat * 0.75, pluck(hz(ch[2], 5), 0.25), 0.12 * gain)
        t += beat; b += 1


def music_emotional(buf, t0, t1, gain=1.0):
    prog = ("F", "G", "Em", "Am")
    bar = 3.0
    t, i = t0, 0
    while t < t1:
        ch = CHORDS[prog[i % 4]]
        d = min(bar + 0.6, t1 - t + 0.6)
        for n in ch:
            add(buf, t, pad(hz(n, 3), d), 0.12 * gain)
        add(buf, t, pad(hz(ch[0], 2), d), 0.12 * gain)
        for k_ in range(8):  # piano arpeggio
            n = ch[k_ % 3]
            add(buf, t + k_ * bar / 8, pluck(hz(n, 4 + (k_ // 3) % 2), 1.0, 0.4), 0.16 * gain)
        t += bar; i += 1


def music_suspense(buf, t0, t1, gain=1.0):
    d = t1 - t0
    add(buf, t0, pad(hz("D", 2), d), 0.22 * gain)
    add(buf, t0, pad(hz("F", 2), d), 0.10 * gain)
    t, i = t0, 0
    while t < t1:
        add(buf, t, noise(0.03, 160, 7) * 0.5, gain * (0.5 if i % 2 else 0.3))  # clock tick
        if i % 4 == 0:
            add(buf, t, pluck(hz("D", 2), 0.7, 0.2), 0.5 * gain)
        if i % 8 == 6:
            add(buf, t, pluck(hz("D#", 2), 0.7, 0.2), 0.5 * gain)
        t += 0.4; i += 1


def sfx_whoosh(buf, t, gain=0.25):
    n = noise(0.45, 0.0, 11)
    tt = np.arange(len(n)) / SR
    env = np.sin(np.pi * tt / 0.45) ** 2
    add(buf, t - 0.2, np.convolve(n, np.ones(6) / 6, "same") * env, gain)


def sfx_boom(buf, t, gain=0.9):
    tt = np.arange(int(2.2 * SR)) / SR
    f = 38 + 60 * np.exp(-tt * 8)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.6)
    s += noise(2.2, 12, 5) * 0.3
    add(buf, t, s, gain)


def sfx_thud(buf, t, gain=0.7):
    add(buf, t, kick(0.4), gain); add(buf, t, noise(0.15, 40, 9), gain * 0.4)


def sfx_scratch(buf, t, gain=0.5):
    tt = np.arange(int(0.4 * SR)) / SR
    f = 900 * np.exp(-tt * 6) + 80
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + noise(0.4, 3, 2) * 0.5
    add(buf, t, s * np.exp(-tt * 3), gain)


def sfx_crickets(buf, t0, t1, gain=0.12):
    t = t0
    rng = random.Random(4)
    while t < t1:
        for k_ in range(3):
            tt = np.arange(int(0.035 * SR)) / SR
            add(buf, t + k_ * 0.06, np.sin(2 * np.pi * 4600 * tt) * np.sin(np.pi * tt / 0.035), gain)
        t += 0.55 + rng.random() * 0.25


def sfx_drumroll(buf, t0, t1, gain=0.35):
    t = t0
    while t < t1:
        u = (t - t0) / max(0.01, t1 - t0)
        add(buf, t, noise(0.06, 60, int(t * 1000)), gain * (0.3 + 0.7 * u))
        t += 0.07 - 0.045 * u
    add(buf, t1, noise(0.6, 6, 1) * 0.6, gain * 1.4)  # cymbal-ish crash


def sfx_ding(buf, t, gain=0.35):
    for f in (hz("E", 6), hz("B", 6)):
        add(buf, t, pluck(f, 1.2, 0.2), gain)


def sfx_sparkle(buf, t, gain=0.2):
    for i, n in enumerate(("C", "E", "G", "C")):
        add(buf, t + i * 0.06, pluck(hz(n, 6 + (i == 3)), 0.5, 0.2), gain)


def sfx_zap(buf, t, dur=1.2, gain=0.18):
    n = noise(dur, 0, 21)
    tt = np.arange(len(n)) / SR
    mask = (np.sin(2 * np.pi * 13 * tt) > 0.6).astype(np.float32)
    add(buf, t, n * mask * np.exp(-tt * 1.2), gain)


def build_audio(scenes, clips, total):
    n = int((total + 1) * SR)
    voice = np.zeros(n, np.float32)
    mus = np.zeros(n, np.float32)
    sfx = np.zeros(n, np.float32)
    for t, a in clips:
        add(voice, t, a)
    sc = scenes
    T = lambda i: sc[i]["t0"]
    S = lambda i, k: sc[i]["t0"] + sc[i]["starts"][k]
    E = lambda i, k: sc[i]["t0"] + sc[i]["ends"][k]
    # music bed
    music_upbeat(mus, 0, T(4))
    music_emotional(mus, T(4), T(5) + 0.4)
    music_suspense(mus, T(5), E(6, 0) - 1.4)
    sfx_drumroll(sfx, E(6, 0) - 1.4, S(6, 1) - 0.15)
    sfx_scratch(sfx, E(6, 1) + 0.15)
    sfx_crickets(sfx, E(6, 1) + 0.5, S(6, 3))
    music_upbeat(mus, S(6, 3), S(7, 1) + 0.2, bpm=124, prog=("F", "G", "C", "Am"), gain=1.1)
    music_suspense(mus, S(7, 1) + 0.2, S(7, 2), gain=1.2)
    sfx_zap(sfx, S(7, 2), E(7, 2) - S(7, 2) + 0.5)
    title_t = sc[7]["t0"] + sc[7]["ends"][-1] + 0.45
    music_suspense(mus, S(7, 2), title_t, gain=1.4)
    sfx_boom(sfx, title_t)
    music_upbeat(mus, title_t + 0.9, total, bpm=124, prog=("F", "G", "C", "Am"), gain=0.8)
    # transitions & accents
    for i in range(1, len(sc)):
        sfx_whoosh(sfx, T(i))
    sfx_sparkle(sfx, S(3, 3) + 0.3)
    sfx_sparkle(sfx, S(4, 3) + 0.4, 0.25)
    sfx_ding(sfx, S(6, 3) + 1.6)
    sfx_thud(sfx, S(7, 1) + 0.7)
    sfx_thud(sfx, S(5, 3) + 0.3, 0.4)
    # fade music fully out during "goes silent" bit
    a, b = int((E(6, 1) + 0.1) * SR), int(S(6, 3) * SR)
    mus[a:b] = 0
    # duck music under voice
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    duck = 1.0 - 0.55 * np.clip(env * 12, 0, 1)
    mix = voice * 1.0 + mus * 0.42 * duck + sfx * 0.9
    fade = int(1.2 * SR)
    end = int(total * SR)
    mix[end - fade:end] *= np.linspace(1, 0, fade)
    mix = mix[:end]
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.89
    path = f"{BUILD}/mix.wav"
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return path


# ───────────────────────────── drawing primitives ─────────────────────────────
_fc, _ec, _gc = {}, {}, {}


def font(sz):
    sz = max(6, int(sz))
    if sz not in _fc:
        _fc[sz] = ImageFont.truetype(FONT_B, sz)
    return _fc[sz]


def is_emoji(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF


def runs(text):
    out = []
    for ch in text:
        if ord(ch) in (0xFE0F, 0x200D):
            continue
        e = is_emoji(ch)
        if out and not e and not out[-1][0]:
            out[-1][1] += ch
        else:
            out.append([e, ch])
    return out


def emoji_img(ch, sz):
    sz = max(2, sz)
    key = (ch, sz)
    if key not in _ec:
        f = ImageFont.truetype(EMOJI, 109)
        im = Image.new("RGBA", (180, 180))
        ImageDraw.Draw(im).text((90, 90), ch, font=f, embedded_color=True, anchor="mm")
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop(bb)
        _ec[key] = im.resize((sz, max(1, int(sz * im.height / im.width))), Image.LANCZOS)
    return _ec[key]


def measure(text, size):
    f = font(size)
    return sum(size * 1.15 if e else f.getlength(s) for e, s in runs(text))


def rich_text(img, d, x, y, text, size, fill, stroke=0, sfill=(0, 0, 0)):
    if size < 3:
        return
    f = font(size)
    cx = x - measure(text, size) / 2
    for e, s in runs(text):
        if e:
            em = emoji_img(s, int(size * 1.02))
            img.paste(em, (int(cx + size * 0.06), int(y - em.height / 2)), em)
            cx += size * 1.15
        else:
            d.text((cx, y), s, font=f, fill=fill, anchor="lm", stroke_width=int(stroke), stroke_fill=sfill)
            cx += f.getlength(s)


class P:
    """Painter in 1080x1920 logical coords, drawing onto an SS-scaled canvas (optionally a sub-region:
    ox, oy = pixel offset of the canvas inside the full frame)."""

    def __init__(self, img, ox=0, oy=0):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")
        self.ox, self.oy = ox, oy

    def _x(self, v):
        return v * SS - self.ox

    def _y(self, v):
        return v * SS - self.oy

    def rect(self, x0, y0, x1, y1, fill, r=0, outline=None, w=0):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
        r = max(0, min(r, (x1 - x0) / 2 - 0.5, (y1 - y0) / 2 - 0.5))
        self.d.rounded_rectangle([self._x(x0), self._y(y0), self._x(x1), self._y(y1)], radius=r * SS, fill=fill,
                                 outline=outline, width=int(w * SS))

    def ell(self, cx, cy, rx, ry, fill, outline=None, w=0):
        self.d.ellipse([self._x(cx - rx), self._y(cy - ry), self._x(cx + rx), self._y(cy + ry)], fill=fill,
                       outline=outline, width=int(w * SS))

    def circ(self, cx, cy, r, fill, **k):
        self.ell(cx, cy, r, r, fill, **k)

    def poly(self, pts, fill, outline=None):
        self.d.polygon([(self._x(x), self._y(y)) for x, y in pts], fill=fill, outline=outline)

    def line(self, pts, fill, w, caps=True):
        self.d.line([(self._x(x), self._y(y)) for x, y in pts], fill=fill, width=max(1, int(w * SS)), joint="curve")
        if caps:
            for x, y in (pts[0], pts[-1]):
                self.circ(x, y, w / 2, fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, w):
        self.d.arc([self._x(cx - rx), self._y(cy - ry), self._x(cx + rx), self._y(cy + ry)], a0, a1, fill=fill,
                   width=max(1, int(w * SS)))

    def chord(self, cx, cy, rx, ry, a0, a1, fill):
        self.d.chord([self._x(cx - rx), self._y(cy - ry), self._x(cx + rx), self._y(cy + ry)], a0, a1, fill=fill)

    def text(self, x, y, txt, size, fill=(255, 255, 255), stroke=0, sfill=(0, 0, 0)):
        if size < 3:
            return
        rich_text(self.img, self.d, self._x(x), self._y(y), txt, size * SS, fill, stroke * SS, sfill)

    def paste_rot(self, x, y, txt, size, fill, bg, angle, scale=1.0, outline=None):
        """Text in a box, rotated, centred at x,y (for stamps / signs)."""
        sz = size * scale * SS
        tw = measure(txt, sz)
        pad = sz * 0.35
        im = Image.new("RGBA", (int(tw + pad * 2 + 20), int(sz * 1.5 + pad + 20)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        bw = int(sz * 0.09)
        dd.rounded_rectangle([10, 10, im.width - 10, im.height - 10], radius=sz * 0.2, fill=bg,
                             outline=outline, width=bw if outline else 0)
        rich_text(im, dd, im.width / 2, im.height / 2, txt, sz, fill)
        im = im.rotate(angle, expand=True, resample=Image.BICUBIC)
        self.img.paste(im, (int(self._x(x) - im.width / 2), int(self._y(y) - im.height / 2)), im)


def gradient(key, top, bot):
    if key not in _gc:
        g = np.linspace(0, 1, H * SS)[:, None]
        arr = (np.array(top)[None, None, :] * (1 - g[..., None]) + np.array(bot)[None, None, :] * g[..., None])
        arr = np.repeat(arr, W * SS, axis=1).astype(np.uint8)
        _gc[key] = Image.fromarray(arr, "RGB")
    return _gc[key].copy()


# ───────────────────────────── helpers ─────────────────────────────
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def backout(u):
    u = clamp(u); c = 1.9; u -= 1
    return 1 + (c + 1) * u ** 3 + c * u ** 2


def pop(t, t0, d=0.3):
    return 0.0 if t < t0 else backout((t - t0) / d)


def lerp(a, b, u):
    return a + (b - a) * u


def heart(p, cx, cy, sz, col):
    r = sz * 0.52
    p.circ(cx - r * 0.95, cy - r * 0.35, r, col)
    p.circ(cx + r * 0.95, cy - r * 0.35, r, col)
    p.poly([(cx - sz * 1.0, cy - r * 0.05), (cx + sz * 1.0, cy - r * 0.05), (cx, cy + sz * 1.05)], col)


def star(p, cx, cy, r, col, rot=0.0):
    pts = []
    for i in range(10):
        a = rot + i * math.pi / 5 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    p.poly(pts, col)


def sparkle(p, cx, cy, r, col=(255, 255, 255)):
    p.poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
            (cx, cy + r), (cx - r * 0.22, cy + r * 0.22), (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], col)


def bubble(p, x, y, txt, size=46, tail=(0, 1), maxw=820, fill=(255, 255, 255), fg=(20, 20, 30), scale=1.0):
    """Speech bubble centred at x,y; tail points toward (x+tail[0]*.., y+...)."""
    if scale <= 0.01:
        return
    size *= scale
    lines = wrap(txt, size, maxw * scale)
    lh = size * 1.25
    w = max(measure(l, size) for l in lines) + size * 1.4
    h = lh * len(lines) + size * 0.9
    tx, ty = tail
    p.poly([(x + tx * 0.2 * w - 22 * scale, y + h / 2 - 4), (x + tx * 0.2 * w + 22 * scale, y + h / 2 - 4),
            (x + tx * 0.2 * w + tx * 60 * scale, y + h / 2 + 60 * scale)], fill)
    p.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, fill, r=size * 0.8, outline=(30, 30, 40), w=4 * scale)
    p.poly([(x + tx * 0.2 * w - 18 * scale, y + h / 2 - 7), (x + tx * 0.2 * w + 18 * scale, y + h / 2 - 7),
            (x + tx * 0.2 * w + tx * 52 * scale, y + h / 2 + 50 * scale)], fill)
    for i, l in enumerate(lines):
        p.text(x, y - h / 2 + size * 0.45 + lh * (i + 0.5), l, size, fg)


def wrap(txt, size, maxw):
    words, lines, cur = txt.split(), [], ""
    for w_ in words:
        c = (cur + " " + w_).strip()
        if measure(c, size) > maxw and cur:
            lines.append(cur); cur = w_
        else:
            cur = c
    lines.append(cur)
    return lines


def pill(p, x, y, txt, size, bg, fg=(255, 255, 255), scale=1.0, outline=None):
    if scale <= 0.01:
        return
    size *= scale
    w = measure(txt, size) + size * 1.2
    h = size * 1.6
    p.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, bg, r=h / 2, outline=outline, w=4 * scale if outline else 0)
    p.text(x, y, txt, size, fg)


def arrow_label(p, x, y, txt, t, col=(255, 230, 0)):
    b = math.sin(t * 6) * 10
    pill(p, x, y - 70 + b, txt, 40, col, (20, 20, 20), outline=(20, 20, 20))
    p.poly([(x - 22, y - 30 + b), (x + 22, y - 30 + b), (x, y + 2 + b)], (20, 20, 20))
    p.poly([(x - 15, y - 34 + b), (x + 15, y - 34 + b), (x, y - 8 + b)], col)


RAINBOW = [(228, 3, 3), (255, 140, 0), (255, 237, 0), (0, 128, 38), (0, 77, 255), (117, 7, 135)]


def rainbow_flag(p, x, ytop, w, h, t, ph=0.0):
    p.line([(x, ytop - 6), (x, ytop + h * 2.4)], (90, 90, 100), 6)
    sh = h / 6
    for i, c in enumerate(RAINBOW):
        top, bot = [], []
        for k in range(9):
            u = k / 8
            wv = math.sin(u * 5 + t * 5 + ph) * 6 * u
            top.append((x + u * w, ytop + i * sh + wv))
            bot.append((x + u * w, ytop + (i + 1) * sh + wv + 0.8))
        p.poly(top + bot[::-1], c)


def cloud(p, x, y, s=1.0, col=(255, 255, 255)):
    for dx, dy, r in ((-60, 10, 45), (-15, -15, 60), (45, 0, 50), (85, 18, 35), (0, 25, 50)):
        p.circ(x + dx * s, y + dy * s, r * s, col)


def rain_cloud(p, x, y, t, s=1.0):
    cloud(p, x, y, s * 0.8, (120, 125, 140))
    for i in range(6):
        dx = (-55 + i * 22) * s
        dy = ((t * 400 + i * 37) % 120) * s
        p.line([(x + dx, y + 35 * s + dy), (x + dx - 4, y + 55 * s + dy)], (90, 150, 255), 5 * s)


def tree(p, x, gy, s=1.0):
    p.rect(x - 14 * s, gy - 160 * s, x + 14 * s, gy, (120, 80, 50))
    for dx, dy, r in ((0, -230, 80), (-55, -180, 60), (55, -180, 60), (0, -170, 70)):
        p.circ(x + dx * s, gy + dy * s, r * s, (70, 170, 90))


def house(p, x, gy, w, h, col, roof, t, flag=True, eyes=False, night=False, look=0.0, ph=0.0):
    p.rect(x - w / 2, gy - h, x + w / 2, gy, col)
    p.poly([(x - w / 2 - 20, gy - h), (x + w / 2 + 20, gy - h), (x, gy - h - w * 0.45)], roof)
    p.rect(x - 28, gy - 120, x + 28, gy, (120, 70, 40), r=6)
    p.circ(x + 15, gy - 60, 5, (240, 200, 60))
    for wx in (x - w * 0.28, x + w * 0.28):
        wy = gy - h * 0.62
        if eyes:
            p.rect(wx - 38, wy - 38, wx + 38, wy + 38, (30, 30, 50), r=4)
            for ex in (-14, 14):
                p.ell(wx + ex, wy + 4, 11, 13, (255, 255, 255))
                p.circ(wx + ex + look * 6, wy + 6, 6, (0, 0, 0))
            p.rect(wx - 42, wy - 42, wx - 22, wy + 42, (170, 60, 80), r=3)
            p.rect(wx + 22, wy - 42, wx + 42, wy + 42, (170, 60, 80), r=3)
        else:
            p.rect(wx - 38, wy - 38, wx + 38, wy + 38, (255, 240, 170) if not night else (255, 210, 110), r=4,
                   outline=(255, 255, 255), w=5)
            p.line([(wx, wy - 36), (wx, wy + 36)], (255, 255, 255), 4, caps=False)
    if flag:
        rainbow_flag(p, x + w / 2 - 10, gy - h - w * 0.45 + 10, 70, 46, t, ph)


# ───────────────────────────── characters ─────────────────────────────
SKIN = [(255, 214, 170), (240, 188, 140), (198, 134, 90), (141, 85, 54), (255, 226, 200)]
INK = (25, 22, 30)


def person(p, x, y, s=1.0, skin=SKIN[0], shirt=(80, 120, 220), pants=(50, 50, 70), hair=(60, 40, 30),
           style="short", expr="smile", look=0.0, walk=None, arms=None, tear=0.0, blush=False,
           heart_eyes=False, brow=None, hat=None, sash=None, glow=None, mustache=None, beard=None,
           glasses=False, mouth_t=0.0, eye_glow=False, legs=True, flip=1):
    if glow:
        for i in range(5, 0, -1):
            p.ell(x, y - 130 * s, (95 + i * 22) * s, (150 + i * 24) * s, glow + (34,))
    # legs
    if legs:
        sw = math.sin(walk) * 13 if walk is not None else 0
        for side, d in ((-1, sw), (1, -sw)):
            p.line([(x + side * 15 * s, y - 50 * s), (x + side * 15 * s + d * s, y - 8 * s)], pants, 17 * s)
            p.ell(x + side * 15 * s + d * s + side * 4 * s, y - 5 * s, 15 * s, 8 * s, (35, 35, 40))
    # body
    p.rect(x - 37 * s, y - 154 * s, x + 37 * s, y - 40 * s, shirt, r=30 * s)
    if sash:
        p.poly([(x - 32 * s, y - 145 * s), (x - 12 * s, y - 152 * s), (x + 34 * s, y - 60 * s), (x + 18 * s, y - 48 * s)],
               (200, 30, 40))
        p.paste_rot(x + 2 * s, y - 100 * s, sash, 13 * s, (255, 230, 120), (0, 0, 0, 0), -62)
    # arms
    lh, rh = arms or ((-50, -72), (50, -72))
    for side, (hx, hy) in ((-1, lh), (1, rh)):
        sh = (x + side * 30 * s, y - 135 * s)
        hd = (x + hx * s, y + hy * s)
        p.line([sh, hd], shirt, 16 * s)
        p.circ(hd[0], hd[1], 11 * s, skin)
    # head
    hx, hy, R = x, y - 198 * s, 47 * s
    if style == "long":
        p.rect(hx - R - 7 * s, hy - R * 0.4, hx + R + 7 * s, hy + R * 1.35, hair, r=20 * s)
    if style == "ponytail":
        p.ell(hx + R * 1.0 * flip, hy + R * 0.25, 15 * s, 40 * s, hair)
        p.circ(hx + R * 0.82 * flip, hy - R * 0.25, 9 * s, (255, 90, 120))
    if style == "bun":
        p.circ(hx, hy - R - 12 * s, 24 * s, hair)
    p.circ(hx, hy, R, skin)
    if style in ("short", "long", "ponytail", "bun", "spiky", "curly", "side"):
        p.chord(hx, hy - 2 * s, R + 4 * s, R + 6 * s, 195, 345, hair)
    if style == "spiky":
        for k in range(5):
            bx = hx - R * 0.8 + k * R * 0.4
            p.poly([(bx - 14 * s, hy - R * 0.7), (bx + 14 * s, hy - R * 0.7), (bx + 4 * s, hy - R - 26 * s)], hair)
    if style == "curly":
        for k in range(7):
            a = math.pi + k * math.pi / 6
            p.circ(hx + math.cos(a) * R, hy + math.sin(a) * R * 0.95, 17 * s, hair)
    if style == "side":
        p.poly([(hx - R, hy - R * 0.3), (hx + R * 0.2, hy - R * 1.05), (hx + R, hy - R * 0.4), (hx + R * 0.95, hy - R * 0.05)],
               hair)
    if beard:
        p.chord(hx, hy + 6 * s, R + 2 * s, R + 4 * s, 10, 170, beard)
    # face
    ex, ey = hx + look * 9 * s, hy + 4 * s
    if heart_eyes:
        for dx in (-17, 17):
            heart(p, ex + dx * s, ey, 10 * s, (240, 40, 80))
    elif eye_glow:
        for dx in (-17, 17):
            p.circ(ex + dx * s, ey, 14 * s, (255, 255, 180, 120))
            p.circ(ex + dx * s, ey, 8 * s, (255, 255, 255))
    elif expr == "closed":
        for dx in (-17, 17):
            p.arc(ex + dx * s, ey + 4 * s, 9 * s, 7 * s, 200, 340, INK, 4 * s)
    else:
        big = expr in ("o", "shock")
        for dx in (-17, 17):
            if big:
                p.circ(ex + dx * s, ey, 11 * s, (255, 255, 255), outline=INK, w=2 * s)
                p.circ(ex + dx * s + look * 2 * s, ey, 5.5 * s, INK)
            else:
                p.circ(ex + dx * s, ey, 6.5 * s, INK)
                p.circ(ex + dx * s + 2 * s, ey - 2.5 * s, 2 * s, (255, 255, 255))
    if brow == "angry":
        p.line([(ex - 28 * s, ey - 22 * s), (ex - 8 * s, ey - 14 * s)], INK, 4 * s)
        p.line([(ex + 28 * s, ey - 22 * s), (ex + 8 * s, ey - 14 * s)], INK, 4 * s)
    elif brow == "sus":
        p.line([(ex - 28 * s, ey - 16 * s), (ex - 8 * s, ey - 16 * s)], INK, 4 * s)
        p.line([(ex + 8 * s, ey - 26 * s), (ex + 28 * s, ey - 20 * s)], INK, 4 * s)
    elif brow == "sad":
        p.line([(ex - 28 * s, ey - 15 * s), (ex - 8 * s, ey - 22 * s)], INK, 4 * s)
        p.line([(ex + 28 * s, ey - 15 * s), (ex + 8 * s, ey - 22 * s)], INK, 4 * s)
    if glasses:
        for dx in (-17, 17):
            p.circ(ex + dx * s, ey, 13 * s, None, outline=INK, w=3 * s)
        p.line([(ex - 4 * s, ey), (ex + 4 * s, ey)], INK, 3 * s)
    if blush:
        for dx in (-30, 30):
            p.ell(ex + dx * s, ey + 16 * s, 10 * s, 6 * s, (255, 120, 140, 150))
    mx, my = hx + look * 7 * s, hy + 27 * s
    if mustache:
        p.ell(mx - 11 * s, my - 8 * s, 13 * s, 6 * s, mustache)
        p.ell(mx + 11 * s, my - 8 * s, 13 * s, 6 * s, mustache)
    if expr == "smile":
        p.arc(mx, my - 6 * s, 15 * s, 11 * s, 20, 160, INK, 4 * s)
    elif expr in ("flat", "closed"):
        p.line([(mx - 11 * s, my), (mx + 11 * s, my)], INK, 4 * s)
    elif expr == "frown":
        p.arc(mx, my + 8 * s, 13 * s, 9 * s, 200, 340, INK, 4 * s)
    elif expr in ("o", "shock"):
        p.ell(mx, my + 2 * s, 8 * s, 11 * s, (90, 20, 30))
    elif expr == "laugh":
        p.chord(mx, my - 6 * s, 19 * s, 17 * s, 0, 180, (110, 20, 35))
        p.chord(mx, my - 6 * s, 15 * s, 3 * s, 0, 180, (255, 255, 255))
    elif expr == "grin":
        p.chord(mx, my - 6 * s, 18 * s, 15 * s, 0, 180, (255, 255, 255))
        p.arc(mx, my - 6 * s, 18 * s, 15 * s, 0, 180, INK, 3 * s)
    elif expr == "talk":
        o = 3 + 9 * abs(math.sin(mouth_t * 14))
        p.ell(mx, my, 10 * s, o * s, (110, 20, 35))
    elif expr == "wobble":
        pts = [(mx - 14 * s + k * 4 * s, my + 2 * s + math.sin(k * 1.6 + mouth_t * 20) * 3 * s) for k in range(8)]
        p.line(pts, INK, 4 * s)
    if tear > 0:
        for dx in (-17, 17):
            L = 60 * tear
            p.rect(ex + dx * s - 5 * s, ey + 8 * s, ex + dx * s + 5 * s, ey + 8 * s + L * s, (110, 180, 255, 230), r=5 * s)
            dy = (mouth_t * 220 + dx * 3) % 70
            p.circ(ex + dx * s, ey + (12 + L + dy) * s, 6 * s, (110, 180, 255, 220))
    if hat == "top":
        p.rect(hx - R - 12 * s, hy - R + 4 * s, hx + R + 12 * s, hy - R + 18 * s, (25, 25, 30), r=6 * s)
        p.rect(hx - R * 0.7, hy - R - 70 * s, hx + R * 0.7, hy - R + 8 * s, (25, 25, 30), r=4 * s)
        p.rect(hx - R * 0.7, hy - R - 12 * s, hx + R * 0.7, hy - R + 2 * s, (200, 30, 40))
    if hat == "detective":
        p.ell(hx, hy - R + 6 * s, R + 18 * s, 14 * s, (140, 110, 70))
        p.chord(hx, hy - R + 8 * s, R * 0.85, R * 0.9, 180, 360, (160, 125, 80))
    return (hx, hy, R)


def couple(p, x, y, s, a, b, t, walk=None, hearts=True, gap=80, ph=0.0):
    ax, bx = x - gap * s / 2, x + gap * s / 2
    mid = (0, -78)
    person(p, ax, y, s, arms=((-50, -72), (gap / 2, -78)), walk=walk, **a)
    person(p, bx, y, s, arms=((-gap / 2, -78), (50, -72)), walk=None if walk is None else walk + math.pi, **b)
    if hearts:
        u = ((t * 0.7 + ph) % 1.0)
        a_ = int(255 * (1 - u))
        heart(p, x + math.sin(u * 8) * 10 * s, y - 300 * s - u * 120 * s, 18 * s * (0.6 + u * 0.6), (255, 70, 120, a_))


MAIN = dict(skin=SKIN[0], shirt=(70, 110, 200), pants=(40, 40, 55), hair=(45, 32, 25), style="short")
EMILY = dict(skin=SKIN[4], shirt=(255, 130, 80), pants=(60, 70, 130), hair=(165, 95, 40), style="ponytail")
MAYOR = dict(skin=SKIN[1], shirt=(55, 55, 70), pants=(40, 40, 50), hair=(120, 120, 120), style="bald",
             hat="top", sash="MAYOR", mustache=(110, 110, 110))

TOWNSFOLK = [
    dict(skin=SKIN[1], shirt=(230, 80, 120), hair=(30, 20, 20), style="long", pants=(60, 50, 80)),
    dict(skin=SKIN[3], shirt=(255, 200, 60), hair=(20, 15, 15), style="curly", pants=(50, 60, 90)),
    dict(skin=SKIN[0], shirt=(120, 200, 120), hair=(220, 180, 90), style="side", pants=(70, 60, 50)),
    dict(skin=SKIN[2], shirt=(150, 90, 220), hair=(40, 25, 20), style="spiky", pants=(40, 40, 60)),
    dict(skin=SKIN[4], shirt=(60, 190, 210), hair=(200, 60, 60), style="bun", pants=(80, 50, 80)),
    dict(skin=SKIN[1], shirt=(240, 140, 60), hair=(50, 30, 20), style="short", pants=(40, 60, 70), beard=(50, 30, 20)),
    dict(skin=SKIN[3], shirt=(255, 110, 170), hair=(250, 120, 200), style="long", pants=(50, 40, 70)),
    dict(skin=SKIN[2], shirt=(90, 140, 255), hair=(30, 20, 15), style="short", pants=(60, 60, 60), glasses=True),
]


def folk(i, **kw):
    d = dict(TOWNSFOLK[i % len(TOWNSFOLK)]); d.update(kw); return d


# ───────────────────────────── scenes ─────────────────────────────
def street_bg(p, t, sky=((120, 200, 255), (255, 220, 240)), eyes=False, night=False, look=0.0, flags=True):
    img = gradient(("sky",) + sky, sky[0], sky[1])
    p.img.paste(img)
    if not night:
        p.circ(880, 300, 90, (255, 230, 120, 200)); p.circ(880, 300, 70, (255, 240, 150))
    else:
        p.circ(860, 280, 70, (255, 250, 220))
        for i in range(25):
            r = random.Random(i)
            p.circ(r.random() * 1080, r.random() * 800, 3, (255, 255, 255, 200))
    cloud(p, 200 + (t * 15) % 1300 - 200, 380, 1.0)
    cloud(p, 700 + (t * 9) % 1300 - 400, 560, 0.7)
    p.rect(0, 1240, 1080, 1920, (110, 190, 110))
    p.rect(0, 1330, 1080, 1720, (205, 205, 215))
    p.rect(0, 1720, 1080, 1920, (80, 80, 95))
    for k in range(6):
        p.rect(k * 220 - 40 + 30, 1815, k * 220 + 70 + 30, 1830, (255, 255, 255))
    cols = [((255, 190, 200), (200, 60, 90)), ((190, 220, 255), (60, 90, 200)), ((255, 235, 170), (210, 120, 40)),
            ((200, 255, 210), (40, 150, 90)), ((230, 200, 255), (130, 60, 190))]
    for i, hxp in enumerate((80, 330, 590, 850, 1100)):
        c, r = cols[i % len(cols)]
        if night:
            c = tuple(int(v * 0.55) for v in c); r = tuple(int(v * 0.55) for v in r)
        house(p, hxp, 1250, 220, 300 + (i % 2) * 40, c, r, t, flag=flags, eyes=eyes, night=night, look=look, ph=i)
    if flags and not eyes:
        pts = [(k * 54, 840 + math.sin(k * 0.6) * 0 + 40 * math.sin(k / 20 * math.pi)) for k in range(21)]
        p.line(pts, (80, 80, 80), 3, caps=False)
        for k in range(20):
            x0, y0 = pts[k]; x1, y1 = pts[k + 1]
            p.poly([(x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2 + 40)], RAINBOW[k % 6])


def scene1(p, t, sc):
    S, E, dur = sc["starts"], sc["ends"], sc["dur"]
    street_bg(p, t)
    # couples walking in two lanes behind the hero
    lanes = [(1400, 0.72, 70), (1520, 0.86, -95)]
    k = 0
    for li, (ly, s, sp) in enumerate(lanes):
        for j in range(3):
            x = (j * 470 + li * 230 + t * sp) % 1500 - 210
            a, b = folk(k), folk(k + 3 + li)
            couple(p, x, ly, s, a, b, t, walk=t * 7 + j, ph=j * 0.37 + li * 0.2)
            k += 2
    # hero walking alone (front)
    hx = lerp(380, 540, ease(t / 3))
    person(p, hx, 1700, 1.18, walk=t * 7 if t < 3 else (t * 7 if t < dur - 1 else 0), expr="flat",
           look=0.0 if t < S[1] else -0.4, **MAIN)
    if 1.6 < t < S[1] + 0.2:
        arrow_label(p, hx, 1700 - 300 * 1.18, "ME", t)
    if t > S[1] + 0.2:
        rain_cloud(p, hx, 1700 - 410 * 1.18, t, 1.0)
        pill(p, hx + 200, 1700 - 480, "STRAIGHT 🚨", 36, (230, 40, 50), scale=pop(t, S[1] + 0.9))
    z = 1 + 0.55 * ease((t - 1.2) / 3.5)
    return dict(z=z, cx=lerp(540, hx, ease((t - 1.2) / 3.5)), cy=lerp(960, 1380, ease((t - 1.2) / 3.5)))


def living_room(p, wall=(255, 225, 200)):
    p.img.paste(gradient(("room",) + wall, wall, tuple(int(v * 0.9) for v in wall)))
    p.rect(0, 1420, 1080, 1920, (170, 115, 75))
    for k in range(9):
        p.line([(0, 1420 + k * 62), (1080, 1420 + k * 62)], (150, 100, 65), 3, caps=False)
    p.rect(120, 1560, 960, 1760, (210, 80, 90, 160), r=60)  # rug


def couch(p, x, seat_y, w=700, col=(90, 120, 200)):
    dark = tuple(int(v * 0.8) for v in col)
    p.rect(x - w / 2, seat_y - 200, x + w / 2, seat_y + 20, dark, r=50)


def couch_front(p, x, seat_y, w=700, col=(90, 120, 200)):
    dark = tuple(int(v * 0.8) for v in col)
    p.rect(x - w / 2 + 30, seat_y - 10, x + w / 2 - 30, seat_y + 110, col, r=30)
    p.rect(x - w / 2 - 20, seat_y - 120, x - w / 2 + 60, seat_y + 120, dark, r=30)
    p.rect(x + w / 2 - 60, seat_y - 120, x + w / 2 + 20, seat_y + 120, dark, r=30)
    for lx in (x - w / 2 + 10, x + w / 2 - 10):
        p.rect(lx - 12, seat_y + 115, lx + 12, seat_y + 160, (90, 60, 40))


def seated_pair(p, t, a, b, seat_y=1380, s=1.4, mode="cuddle", look=0.0, cheer=False):
    ax, bx = 430, 650
    ya = seat_y + 40 * s
    bob = abs(math.sin(t * 9)) * 14 if cheer else 0
    if cheer:
        arms_a = ((-50, -300), (40, -300)); arms_b = ((-40, -300), (50, -300))
    else:
        arms_a = ((-50, -72), (110, -95)); arms_b = ((-110, -95), (50, -72))
    person(p, ax, ya - bob, s, arms=arms_a, look=look, legs=False, **a)
    person(p, bx, ya - bob, s, arms=arms_b, look=look, legs=False, **b)


def tv(p, x, y, w, h, t):
    p.rect(x - w / 2 - 16, y - h / 2 - 16, x + w / 2 + 16, y + h / 2 + 16, (30, 30, 35), r=14)
    p.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, (60, 160, 70))
    for k in range(1, 6):
        p.line([(x - w / 2 + k * w / 6, y - h / 2), (x - w / 2 + k * w / 6, y + h / 2)], (230, 255, 230), 3, caps=False)
    p.circ(x, y, h * 0.2, None, outline=(230, 255, 230), w=3)
    for i in range(6):
        px = x + math.sin(t * 2 + i) * w * 0.4
        py = y + math.cos(t * 1.6 + i * 2) * h * 0.35
        p.circ(px, py, 9, (230, 50, 50) if i % 2 else (50, 80, 230))
    bx = x + math.sin(t * 3.1) * w * 0.42
    p.ell(bx, y + math.sin(t * 5) * h * 0.3, 9, 6, (130, 80, 40))
    p.rect(x - 8, y + h / 2 + 16, x + 8, y + h / 2 + 60, (30, 30, 35))
    p.rect(x - 70, y + h / 2 + 55, x + 70, y + h / 2 + 68, (30, 30, 35), r=5)


MOM = dict(skin=SKIN[0], shirt=(240, 110, 150), hair=(120, 70, 40), style="long", pants=(60, 60, 90))
MOM_GF = dict(skin=SKIN[2], shirt=(140, 90, 230), hair=(30, 20, 20), style="short", pants=(40, 40, 60), glasses=True)
DAD = dict(skin=SKIN[0], shirt=(60, 150, 110), hair=(70, 50, 30), style="short", pants=(50, 50, 70), beard=(70, 50, 30))
DAD_BF = dict(skin=SKIN[3], shirt=(250, 180, 50), hair=(20, 15, 10), style="spiky", pants=(50, 50, 70))
UNCLE = dict(skin=SKIN[1], shirt=(90, 200, 230), hair=(90, 60, 40), style="side", pants=(50, 50, 70), mustache=(90, 60, 40))
UNCLE_H = dict(skin=SKIN[4], shirt=(230, 90, 70), hair=(230, 200, 120), style="curly", pants=(50, 50, 70))


def scene2(p, t, sc):
    S = sc["starts"]
    if t < S[3] - 0.15:
        living_room(p)
        if t < S[1] - 0.1:
            lt = t
            p.rect(400, 520, 680, 760, (255, 255, 255), r=10, outline=(120, 80, 50), w=10)
            heart(p, 540, 630, 55, (240, 80, 130))
            couch(p, 540, 1380)
            seated_pair(p, t, dict(MOM, expr="smile", blush=True), dict(MOM_GF, expr="smile", blush=True))
            couch_front(p, 540, 1380)
            for k in range(3):
                u = (t * 0.6 + k / 3) % 1
                heart(p, 540 + math.sin(u * 7 + k) * 60, 1000 - u * 260, 22 + 14 * u, (255, 70, 120, int(255 * (1 - u))))
            pill(p, 540, 380, "MOM 💕 HER GIRLFRIEND", 50, (240, 80, 130), scale=pop(t, 0.15))
            z = 1 + 0.05 * lt
        elif t < S[2] - 0.1:
            lt = t - S[1]
            tv(p, 540, 640, 520, 300, t)
            couch(p, 540, 1380, col=(120, 160, 90))
            cheer = (lt % 1.6) > 0.9
            seated_pair(p, t, dict(DAD, expr="laugh" if cheer else "smile"),
                        dict(DAD_BF, expr="laugh" if cheer else "smile"), look=-0.2, cheer=cheer)
            couch_front(p, 540, 1380, col=(120, 160, 90))
            if cheer:
                p.text(540, 930, "GOOOAL! 🏈", 64, (255, 255, 255), stroke=6)
            pill(p, 540, 300, "DAD 💙 HIS BOYFRIEND", 50, (50, 110, 230), scale=pop(t, S[1]))
            z = 1 + 0.05 * lt
        else:
            lt = t - S[2]
            p.rect(330, 470, 750, 800, (255, 250, 240), r=10, outline=(200, 160, 60), w=12)
            p.text(540, 535, "JUST MARRIED", 34, (200, 140, 40))
            person(p, 480, 790, 0.55, legs=False, **dict(UNCLE, expr="grin"))
            person(p, 600, 790, 0.55, legs=False, **dict(UNCLE_H, expr="grin"))
            couch(p, 540, 1380, col=(200, 110, 70))
            seated_pair(p, t, dict(UNCLE, expr="grin"), dict(UNCLE_H, expr="grin"))
            couch_front(p, 540, 1380, col=(200, 110, 70))
            # rings sparkle between the held hands
            rp = 540, 1380 + 56 - 95 * 1.4
            p.circ(rp[0], rp[1] - 40, 16, None, outline=(255, 210, 40), w=6)
            for k in range(4):
                a = t * 3 + k * math.pi / 2
                sparkle(p, rp[0] + math.cos(a) * 60, rp[1] - 40 + math.sin(a) * 60, 16 + 6 * math.sin(t * 8 + k), (255, 240, 150))
            pill(p, 540, 300, "UNCLE 💍 HIS HUSBAND", 50, (220, 150, 30), scale=pop(t, S[2]))
            z = 1 + 0.05 * lt
        return dict(z=z, cx=540, cy=1000)
    # dinner table
    lt = t - S[3]
    p.img.paste(gradient(("din",), (255, 236, 205), (240, 200, 160)))
    p.rect(0, 1500, 1080, 1920, (160, 110, 70))
    p.circ(540, 300, 60, (255, 240, 170)); p.line([(540, 0), (540, 240)], (60, 60, 60), 4)
    people = [(MOM, 0.0), (MOM_GF, 0.0), (DAD, 0.0), (None, 0), (DAD_BF, 0.0), (UNCLE, 0.0), (UNCLE_H, 0.0)]
    xs = [95, 240, 385, 540, 695, 840, 985]
    for i, (pp, _) in enumerate(people):
        if pp is None:
            fork_up = (lt % 1.4) < 0.5
            arms = ((-50, -72), (40, -195)) if fork_up else ((-50, -72), (55, -40))
            person(p, 540, 1400, 0.95, expr="flat", legs=False, arms=arms, **MAIN)
            fx, fy = (540 + 40 * 0.95, 1400 - 195 * 0.95) if fork_up else (540 + 55 * 0.95, 1400 - 40 * 0.95)
            p.line([(fx, fy), (fx, fy - 40)], (180, 180, 190), 5)
            if fork_up:
                p.line([(fx - 8, fy - 40), (fx + 6, fy - 25), (fx - 4, fy - 10)], (240, 190, 70), 4, caps=False)
        else:
            person(p, xs[i], 1380, 0.8, expr="smile" if (i + int(lt * 2)) % 3 else "laugh", legs=False,
                   look=0.3 if i < 3 else -0.3, **pp)
    for a, b in ((0, 1), (2, 4), (5, 6)):
        u = (lt * 0.7 + a * 0.3) % 1
        mx = (xs[a] + xs[b]) / 2 if b != 4 else (xs[2] + xs[4]) / 2 - 0
        if b == 4:
            continue
        heart(p, mx, 1080 - u * 150, 18 + 10 * u, (255, 70, 120, int(255 * (1 - u))))
    p.rect(-20, 1330, 1100, 1520, (255, 255, 255))
    p.rect(-20, 1500, 1100, 1530, (220, 220, 230))
    for k in range(10):
        p.rect(k * 120, 1330, k * 120 + 60, 1500, (255, 220, 220))
    for x in xs:
        p.ell(x, 1380, 70, 22, (250, 250, 250), outline=(200, 200, 210), w=3)
        if x == 540:
            for k in range(6):
                p.arc(x + (k - 3) * 10, 1372, 24, 10, 180 + k * 20, 360, (240, 190, 70), 4)
            p.circ(x, 1368, 14, (210, 50, 40))
        else:
            p.ell(x, 1376, 40, 12, (240, 160, 60))
    arrow_label(p, 540, 1400 - 290, "ME 😐", lt)
    pill(p, 540, 500, "totally normal dinner", 44, (40, 40, 50), scale=pop(t, S[3] + 0.4))
    z = 1 + 0.25 * ease(lt / 4)
    return dict(z=z, cx=540, cy=lerp(1000, 1200, ease(lt / 4)))


def classroom_bg(p):
    p.img.paste(gradient(("class",), (190, 225, 205), (160, 205, 185)))
    p.rect(0, 1450, 1080, 1920, (200, 160, 110))
    p.rect(110, 260, 970, 700, (40, 70, 55), r=10, outline=(150, 100, 60), w=18)
    p.text(540, 360, "CLASS OF 2026", 66, (240, 240, 230))
    p.line([(200, 470), (440, 470)], (240, 240, 230), 4)
    p.text(720, 520, "1 + 1 = 2", 50, (240, 240, 230))
    p.text(330, 590, "♥ ♥ ♥", 44, (255, 160, 190))
    p.circ(950, 820, 50, (255, 255, 255), outline=(60, 60, 60), w=6)
    p.line([(950, 820), (950, 790)], (60, 60, 60), 4); p.line([(950, 820), (972, 830)], (60, 60, 60), 4)


def desk(p, x, y, w=260):
    p.rect(x - w / 2, y - 20, x + w / 2, y + 10, (180, 120, 70), r=6)
    p.rect(x - w / 2 + 15, y + 10, x - w / 2 + 35, y + 190, (120, 90, 60))
    p.rect(x + w / 2 - 35, y + 10, x + w / 2 - 15, y + 190, (120, 90, 60))


def scene3(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    classroom_bg(p)
    # bullies
    group = [(150, 1640, 0), (300, 1610, 2), (440, 1660, 4), (230, 1760, 6), (390, 1790, 3)]
    talker = 4
    for i, (gx, gy, fi) in enumerate(group):
        bob = abs(math.sin(t * 9 + i)) * 14
        expr = "laugh"
        arms = ((-55, -90), (90, -170)) if i in (1, 4) else ((-60, -260 + bob), (60, -260 + bob)) if i == 0 else None
        mt = 0
        if t > S[2] and i == talker and t < E[2]:
            expr, mt, bob = "talk", t, 0
        person(p, gx, gy - bob, 1.0, expr=expr, look=0.6, arms=arms, mouth_t=mt, **folk(fi))
    for k in range(5):
        u = (t * 1.2 + k * 0.21) % 1
        r = random.Random(k)
        hx, hy = 120 + r.random() * 380, 1240 - u * 160 - r.random() * 140
        p.text(hx, hy, "HA" * (1 + k % 2), 40 + 20 * (1 - u), (255, 255, 255, int(255 * (1 - u))), stroke=5)
    # lonely hero at a desk
    person(p, 850, 1720, 1.0, expr="frown", brow="sad", look=-0.3, arms=((-60, -100), (60, -100)), **MAIN)
    desk(p, 850, 1610)
    rain_cloud(p, 850, 1260, t, 1.0)
    arrow_label(p, 850, 1300 - 120, "ME", t) if t < S[1] else None
    # insults
    if t > S[1]:
        d1 = E[1] - S[1]
        pill(p, 760, 1040, "WEIRD 🤨", 46, (240, 70, 70), scale=pop(t, S[1] + 0.3))
        pill(p, 330, 870, "R U BROKEN?? 🔧", 46, (250, 140, 30), scale=pop(t, S[1] + d1 * 0.33))
        if t > S[1] + d1 * 0.6:
            p.paste_rot(540, 1150, "NO STRAIGHTS IN THE GROUP CHAT 🚫", 30, (255, 255, 255), (30, 30, 40), 6,
                        scale=pop(t, S[1] + d1 * 0.6))
    if S[2] - 0.1 < t < E[2] + 0.8:
        gx, gy, _ = group[talker]
        bubble(p, 420, 850, "Bro is straight in 2026 💀", 52, tail=(-0.3, 1), scale=pop(t, S[2] - 0.1))
    shake = 6 * math.sin(t * 60) if S[2] < t < S[2] + 0.4 else 0
    z = 1.15 + (0.15 * ease((t - S[2]) / 0.6) if t > S[2] else 0)
    return dict(z=z, cx=540 + shake, cy=1300)


def suitcase(p, x, y, s=1.0):
    p.line([(x + 30 * s, y - 120 * s), (x + 30 * s, y - 200 * s)], (60, 60, 70), 6 * s)
    p.rect(x - 50 * s, y - 130 * s, x + 50 * s, y - 10 * s, (230, 60, 80), r=14 * s)
    p.rect(x - 50 * s, y - 80 * s, x + 50 * s, y - 70 * s, (180, 40, 60))
    p.circ(x - 30 * s, y - 4 * s, 8 * s, (40, 40, 40)); p.circ(x + 30 * s, y - 4 * s, 8 * s, (40, 40, 40))
    p.rect(x - 20 * s, y - 120 * s, x + 20 * s, y - 95 * s, (255, 245, 200), r=3)


def scene4(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    street_bg(p, t)
    frozen = t > S[1] + 1.3
    # townsfolk lining the street
    spots = [(110, 1450, 0.8, 0), (260, 1470, 0.8, 1), (820, 1440, 0.8, 2), (960, 1460, 0.8, 3),
             (560, 1380, 0.68, 4), (680, 1390, 0.68, 5)]
    ex = lerp(-120, 430, ease((t - S[1]) / 2.6)) if t > S[1] else -200
    for i, (fx, fy, s, fi) in enumerate(spots):
        look = clamp((ex - fx) / 200, -1, 1) if frozen else 0.3 * math.sin(t + i)
        person(p, fx, fy, s, expr="o" if frozen else "smile", look=look, **folk(fi))
        if frozen:
            p.text(fx, fy - 300 * s - 10 * pop(t, S[1] + 1.3 + i * 0.05), "!", 70, (240, 40, 40), stroke=5)
    # Emily arrives
    if t > S[1]:
        walking = t < S[1] + 2.6
        person(p, ex, 1660, 1.15, walk=t * 8 if walking else None, expr="smile", look=0.5,
               arms=((-50, -72), (75, -150)), flip=-1, **EMILY)
        suitcase(p, ex + 105, 1660, 1.0)
        if t > S[1] + 1.0:
            pill(p, ex, 1660 - 330, "EMILY", 42, (255, 130, 80), scale=pop(t, S[1] + 1.0))
        if t > S[2]:
            p.paste_rot(ex + 105, 1590, "FROM: ANOTHER CITY", 18, (40, 40, 40), (255, 245, 200), 8,
                        scale=pop(t, S[2]))
    # hero notices
    person(p, 860, 1740, 1.15, expr="o" if t > S[3] else "flat", look=-0.8 if t > S[1] + 1 else 0,
           heart_eyes=False, **MAIN)
    if t > S[3] + 0.3:
        for k in range(6):
            a = t * 2 + k * math.pi / 3
            sparkle(p, ex + math.cos(a) * 170, 1500 + math.sin(a) * 200, 22 + 8 * math.sin(t * 9 + k), (255, 240, 120))
        pill(p, 600, 1250, "WAIT… SHE'S STRAIGHT?! 😳", 40, (30, 30, 40), scale=pop(t, S[3] + 0.3))
    # MONDAY title card
    if t < S[1] + 0.2:
        u = pop(t, 0.2, 0.35)
        p.rect(0, 0, 1080, 1920, (0, 0, 0, 120))
        cx, cy, s = 540, 900, u
        if s > 0.02:
            p.rect(cx - 220 * s, cy - 240 * s, cx + 220 * s, cy + 240 * s, (255, 255, 255), r=30 * s)
            p.rect(cx - 220 * s, cy - 240 * s, cx + 220 * s, cy - 110 * s, (230, 50, 60), r=30 * s)
            p.text(cx, cy - 175 * s, "MONDAY", 70 * s, (255, 255, 255))
            p.text(cx, cy + 50 * s, "!!!", 170 * s, (40, 40, 50))
    if t < S[1] + 0.2:
        return dict(z=1.0, cx=540, cy=960)
    z = 1.12 + (0.12 * ease((t - S[3]) / 0.8) if t > S[3] else 0)
    return dict(z=z, cx=lerp(540, 620, ease((t - S[3]) / 0.8)) if t > S[3] else 540, cy=1400)


def rays(p, cx, cy, t, col, n=14):
    for k in range(n):
        a0 = t * 0.25 + k * 2 * math.pi / n
        a1 = a0 + math.pi / n * 0.8
        p.poly([(cx, cy), (cx + math.cos(a0) * 2400, cy + math.sin(a0) * 2400),
                (cx + math.cos(a1) * 2400, cy + math.sin(a1) * 2400)], col)


def scene5(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    p.img.paste(gradient(("emo",), (255, 170, 210), (170, 140, 255)))
    rays(p, 540, 1300, t, (255, 255, 255, 40))
    p.rect(0, 1700, 1080, 1920, (240, 150, 200, 160))
    hs = S[3] + 0.3  # handshake moment
    hero_x = lerp(120, 300, ease(t / 1.6))
    if t > hs:
        hero_x = lerp(300, 380, ease((t - hs) / 0.5))
    emily_x = 790 if t < hs else lerp(790, 700, ease((t - hs) / 0.5))
    shaking = t > hs + 0.3
    hand_y = -95 + (math.sin(t * 9) * 12 if shaking else 0)
    # hero
    cry = t > S[2] + 0.2
    harms = ((-50, -72), ((emily_x - hero_x) / 1.75 / 2 + 5, hand_y)) if t > hs else None
    person(p, hero_x, 1860, 1.75, walk=t * 8 if t < 1.6 else None,
           expr="wobble" if cry and t < hs else ("grin" if t > hs else ("talk" if t < E[0] else "o")),
           brow="sad" if cry and t < hs else None, tear=clamp((t - S[2]) / 0.8) if cry else 0,
           mouth_t=t, look=0.6, arms=harms, blush=cry, **MAIN)
    earms = ((-(emily_x - hero_x) / 1.75 / 2 - 5, hand_y), (50, -72)) if t > hs else None
    person(p, emily_x, 1860, 1.75, expr="talk" if S[1] < t < E[1] else "smile", mouth_t=t, look=-0.6,
           arms=earms, flip=1, **EMILY)
    if S[0] + 0.6 < t < S[1] + 0.2:
        bubble(p, 380, 1000, "Are you… actually straight?", 46, tail=(-0.3, 1), maxw=560, scale=pop(t, S[0] + 0.6))
    if S[1] < t < S[2] + 0.6:
        bubble(p, 780, 1060, "Yes. 🙂", 64, tail=(0, 1), scale=pop(t, S[1]))
    if cry and t < hs:
        p.text(hero_x + 120, 1860 - 330 * 1.75, "😭", 80)
    if t > hs:
        hx = (hero_x + emily_x) / 2
        hy = 1860 + hand_y * 1.75
        u = (t - hs)
        for k in range(10):
            a = k * math.pi / 5 + u
            rr = 60 + (u * 300) % 260
            sparkle(p, hx + math.cos(a) * rr, hy + math.sin(a) * rr, 26 * (1 - ((u * 300) % 260) / 300), (255, 255, 255))
        star(p, hx, hy, 34 + 6 * math.sin(t * 10), (255, 240, 120, 220), t)
        p.text(540, 650, "FINALLY…", 96 * pop(t, hs + 0.2), (255, 255, 255), stroke=8, sfill=(150, 60, 140))
        p.text(540, 790, "ANOTHER ONE 😭", 70 * pop(t, hs + 0.6), (255, 255, 255), stroke=7, sfill=(150, 60, 140))
    z = 1 + (0.2 * ease((t - hs) / 2.5) if t > hs else 0)
    return dict(z=z, cx=540, cy=lerp(960, 1250, ease((t - hs) / 2.5)) if t > hs else 960, cap_y=1290)


def corkboard(p, x, y, t):
    p.rect(x - 330, y - 230, x + 330, y + 230, (190, 140, 90), r=10, outline=(120, 80, 50), w=16)
    p.text(x, y - 175, "CASE FILE: STRAIGHT?!", 40, (120, 20, 20))
    for px, who in ((x - 180, MAIN), (x + 180, EMILY)):
        p.rect(px - 90, y - 120, px + 90, y + 110, (255, 255, 255), r=4)
        p.rect(px - 75, y - 105, px + 75, y + 60, (200, 220, 240))
        person(p, px, y + 160, 0.6, legs=False, expr="smile", **who)
        p.rect(px - 90, y + 60, px + 90, y + 110, (255, 255, 255))
        p.circ(px, y - 120, 10, (230, 30, 30))
    p.line([(x - 180, y - 120), (x, y - 60 + math.sin(t * 3) * 4), (x + 180, y - 120)], (230, 30, 30), 5)
    p.text(x, y + 160, "???", 50, (230, 30, 30))


def town_hall(p, t, alarm=False, gray=False):
    p.img.paste(gradient(("hall",), (120, 60, 70), (60, 30, 40)))
    for k in range(5):
        p.rect(80 + k * 230, 300, 140 + k * 230, 1200, (150, 80, 90))
    p.rect(0, 1150, 1080, 1920, (90, 50, 45))
    p.rect(60, 1150, 1020, 1240, (130, 70, 55))
    if alarm and int(t * 4) % 2 == 0:
        p.rect(0, 0, 1080, 1920, (255, 0, 0, 55))


def podium(p, x, y, label="TOWN HALL"):
    p.poly([(x - 150, y), (x + 150, y), (x + 120, y + 330), (x - 120, y + 330)], (120, 75, 45))
    p.rect(x - 170, y - 20, x + 170, y + 20, (150, 95, 55), r=8)
    p.text(x, y + 130, label, 30, (255, 220, 150))
    p.line([(x + 40, y - 20), (x + 60, y - 120)], (40, 40, 40), 6)
    p.ell(x + 62, y - 135, 16, 22, (60, 60, 70))


def crowd(p, t, y=1800, n=7, gray=False, hero=None, still=False):
    for i in range(n):
        x = 80 + i * (920 / (n - 1))
        bob = 0 if still else math.sin(t * 6 + i) * 6
        f = TOWNSFOLK[i % len(TOWNSFOLK)]
        hc = f["hair"]
        p.circ(x, y - 100 + bob, 70, hc)
        p.rect(x - 85, y - 40 + bob, x + 85, y + 200, f["shirt"], r=50)


def scene6(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        street_bg(p, t, sky=((50, 50, 110), (190, 110, 140)), eyes=True, night=True, look=math.sin(t * 2.5),
                  flags=True)
        person(p, 420, 1700, 1.1, expr="o", look=-0.5, **MAIN)
        person(p, 640, 1700, 1.1, expr="o", look=0.5, flip=-1, **EMILY)
        p.text(540, 1050, "👀", 140 * pop(t, 0.3))
        return dict(z=1 + 0.04 * t, cx=540, cy=1100)
    if t < S[2] - 0.1:
        lt = t - S[1]
        classroom_bg(p)
        pairs = [(170, 1650, 0, 1), (880, 1650, 2, 3), (230, 1850, 4, 5), (850, 1860, 6, 7)]
        for k, (x, y, a, b) in enumerate(pairs):
            person(p, x - 55, y, 0.85, expr="sus" if False else "flat", brow="sus", look=0.8,
                   arms=((-50, -72), (40, -205)), **folk(a))
            person(p, x + 55, y, 0.85, expr="o", look=-0.8, **folk(b))
            pill(p, x, y - 330, "psst…", 34, (255, 255, 255), (40, 40, 40), scale=pop(lt, 0.1 + k * 0.15))
        person(p, 470, 1500, 0.95, expr="flat", look=0.4, **MAIN)
        person(p, 610, 1500, 0.95, expr="flat", look=-0.4, flip=-1, **EMILY)
        return dict(z=1.05, cx=540, cy=1150)
    if t < S[3] - 0.1:
        lt = t - S[2]
        p.img.paste(gradient(("office",), (225, 215, 190), (190, 175, 150)))
        p.rect(0, 1450, 1080, 1920, (120, 90, 70))
        corkboard(p, 540, 720, t)
        mx = 540 + math.sin(lt * 2) * 60
        person(p, 540, 1720, 1.25, expr="flat", brow="sus", hat="detective", look=0.3, mustache=(80, 60, 40),
               arms=((-50, -72), (110, -240)), **folk(7, glasses=False))
        gx, gy = 540 + 120 * 1.25, 1720 - 260 * 1.25
        p.line([(gx - 10, gy + 40), (gx - 40, gy + 110)], (100, 70, 40), 12)
        p.circ(gx, gy, 52, (200, 230, 255, 120), outline=(60, 60, 70), w=10)
        p.paste_rot(540, 1260, "INVESTIGATION IN PROGRESS", 34, (20, 20, 20), (255, 220, 0), -4,
                    scale=pop(lt, 0.2))
        return dict(z=1 + 0.05 * lt, cx=540, cy=1000)
    lt = t - S[3]
    town_hall(p, t, alarm=True)
    banner_s = pop(lt, 0.1)
    p.paste_rot(540, 420, "🚨 EMERGENCY MEETING 🚨", 52, (255, 255, 255), (200, 20, 30), 0, scale=banner_s)
    person(p, 540, 1150, 1.3, expr="talk", mouth_t=t, brow="angry", look=0.0,
           arms=((-70, -260 + math.sin(t * 8) * 20), (50, -72)), **MAYOR)
    podium(p, 540, 1000)
    crowd(p, t)
    return dict(z=1 + 0.04 * lt, cx=540 + math.sin(t * 40) * 3, cy=960)


def scene7(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    freeze_t = E[1] + 0.15
    frozen = freeze_t < t < S[3]
    tt = freeze_t if frozen else t
    if t < S[3]:
        town_hall(p, tt)
        ex = lerp(1200, 560, ease((t - 0.5) / 2.6))
        mayor_x = lerp(540, 210, ease((t - 1.0) / 1.5))
        person(p, mayor_x, 1150, 1.2, expr="shock" if t > freeze_t else "flat", brow=None if t > freeze_t else "sus",
               look=0.6, **MAYOR)
        speaking = S[1] < t < E[1]
        grab = t > E[0] - 1.4
        arms = ((-50, -72), (85, -150)) if grab else None
        person(p, ex, 1150, 1.25, walk=tt * 8 if t < 3.1 else None, expr="talk" if speaking else "smile",
               mouth_t=t, look=-0.3 if t < 3.1 else 0.1, arms=arms, flip=1, **EMILY)
        podium(p, 560, 1000, "TOWN MEETING")
        crowd(p, tt, still=frozen)
        if grab:
            p.ell(560 + 85 * 1.25 + 2, 1150 - 150 * 1.25 - 20, 16, 22, (60, 60, 70))
        if S[1] - 0.1 < t < freeze_t + 0.2:
            bubble(p, 560, 560, "Actually, I'm moving here permanently.", 50, tail=(0, 1), maxw=760,
                   scale=pop(t, S[1] - 0.1))
        if frozen:
            for i in range(7):
                x = 80 + i * (920 / 6)
                p.text(x, 1620, "…", 70, (255, 255, 255), stroke=4)
            p.text(540, 420, "*silence*", 64, (255, 255, 255), stroke=6)
            p.text(880, 1320, "🦗", 80)
        z = 1.18 if t < S[1] else 1.18 + 0.12 * ease((t - S[1]) / 1.5)
        cy = 1150 if t < S[1] else lerp(1150, 950, ease((t - S[1]) / 1.5))
        return dict(z=z, cx=540, cy=cy, gray=frozen)
    lt = t - S[3]
    town_hall(p, t)
    # confetti
    for k in range(40):
        r = random.Random(k)
        cx = r.random() * 1080 + math.sin(t * 2 + k) * 30
        cy = (r.random() * 1920 + lt * 420 * (0.6 + r.random())) % 1920
        p.rect(cx, cy, cx + 16, cy + 26, RAINBOW[k % 6])
    p.rect(190, 300, 890, 760, (25, 25, 35), r=30, outline=(255, 210, 60), w=10)
    p.text(540, 390, "STRAIGHT POPULATION", 46, (255, 210, 60))
    num = "1" if lt < 1.6 else "2"
    s_ = 1.0 if lt < 1.6 else pop(lt, 1.6, 0.35)
    p.text(540, 590, num, 250 * max(0.3, s_), (255, 255, 255))
    if lt > 1.6:
        p.text(540, 860, "HISTORIC 📈", 60 * pop(lt, 1.9), (255, 255, 255), stroke=6)
    j1 = abs(math.sin(t * 7)) * 50 if lt > 1.6 else 0
    j2 = abs(math.sin(t * 7 + 1.2)) * 50 if lt > 1.6 else 0
    person(p, 400, 1650 - j1, 1.3, expr="grin", arms=((-60, -280), (60, -280)), **MAIN)
    person(p, 680, 1650 - j2, 1.3, expr="grin", arms=((-60, -280), (60, -280)), flip=-1, **EMILY)
    return dict(z=1.0, cx=540, cy=960)


def park_bg(p, t):
    p.img.paste(gradient(("park",), (140, 210, 255), (220, 245, 255)))
    cloud(p, 250 + (t * 12) % 1300 - 300, 300, 1.1)
    p.rect(0, 1150, 1080, 1920, (110, 195, 100))
    tree(p, 120, 1250, 1.3); tree(p, 960, 1230, 1.2)
    p.rect(0, 1600, 1080, 1700, (220, 200, 160))


def bench(p, x, y, w=760):
    p.rect(x - w / 2, y - 220, x + w / 2, y - 120, (170, 110, 60), r=12)
    for lx in (x - w / 2 + 40, x + w / 2 - 40):
        p.rect(lx - 12, y - 120, lx + 12, y + 120, (60, 60, 70))


def bench_front(p, x, y, w=760):
    p.rect(x - w / 2 - 20, y - 10, x + w / 2 + 20, y + 40, (190, 125, 70), r=10)


def scene8(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    title_t = E[-1] + 0.45
    if t >= title_t:
        lt = t - title_t
        p.img.paste(gradient(("title",), (10, 8, 18), (30, 10, 40)))
        rays(p, 540, 900, t, (255, 255, 255, 14), 18)
        s_ = pop(lt, 0.0, 0.45)
        sh = (math.sin(t * 50) * 8 * max(0, 1 - lt * 2))
        for k, (txt, y, sz) in enumerate((("THE", 720, 90), ("STRAIGHT", 860, 150), ("ALLIANCE", 1020, 150))):
            p.text(540 + sh, y, txt, sz * s_, (255, 255, 255), stroke=10, sfill=(160, 40, 220))
        p.text(540, 1250, "💀", 220 * pop(lt, 0.35, 0.4))
        return dict(z=1.0, cx=540, cy=960)
    park_bg(p, t)
    banned = t > S[1] + 0.9
    split = ease((t - S[1] - 1.1) / 0.6) if banned else 0
    by = 1560
    bench(p, 540, by)
    power = t > S[2]
    glow = (255, 230, 80) if power else None
    hx = lerp(440, 220, split); ex = lerp(640, 860, split)
    laugh = t < S[1]
    person(p, hx, by + 40, 1.25, legs=False, expr="laugh" if laugh else ("shock" if not power else "flat"),
           look=0.6 if laugh else 0, glow=glow, eye_glow=power, brow="angry" if power else None,
           **MAIN)
    person(p, ex, by + 40, 1.25, legs=False, expr="laugh" if laugh else ("shock" if not power else "flat"),
           look=-0.6 if laugh else 0, glow=glow, eye_glow=power, brow="angry" if power else None, flip=-1,
           **EMILY)
    bench_front(p, 540, by)
    if laugh:
        for k in range(5):
            a = t * 2 + k * 1.25
            sparkle(p, 540 + math.cos(a) * 260, 1250 + math.sin(a) * 140, 18, (255, 255, 255))
        pill(p, 540, 820, "FRIENDS 🤝", 60, (60, 170, 110), scale=pop(t, 0.3))
    # mayor storms in
    if t > S[1] - 0.2:
        mx = lerp(1250, 900, ease((t - S[1] + 0.2) / 0.8))
        if power:
            mx = lerp(900, 1000, ease((t - S[2]) / 0.5))
        person(p, mx, 1830, 1.15, expr="shock" if power else "talk", mouth_t=t, brow=None if power else "angry",
               walk=t * 8 if t < S[1] + 0.6 else None, look=-0.6,
               arms=((-90, -200), (50, -72)) if not power else ((-60, -280), (60, -280)), **MAYOR)
    if banned:
        sx = 540
        p.rect(sx - 10, 1280, sx + 10, 1640, (90, 70, 50))
        p.paste_rot(sx, 1230, "NO SITTING TOGETHER 🚫", 34, (255, 255, 255), (200, 30, 40), 0, scale=pop(t, S[1] + 1.0))
        if t < S[2] + 0.2:
            ang = 12
            sc_ = 1 + 1.6 * (1 - ease((t - S[1] - 0.7) / 0.2))
            p.paste_rot(540, 700, "BANNED", 110, (220, 30, 40), (255, 255, 255, 0), ang, scale=sc_,
                        outline=(220, 30, 40))
    if power:
        lt = t - S[2]
        for k in range(6):
            r = random.Random(int(t * 12) + k)
            x0 = r.random() * 1080; y0 = 900 + r.random() * 300
            pts = [(x0, y0)]
            for j in range(4):
                pts.append((pts[-1][0] + r.uniform(-60, 60), pts[-1][1] + 70))
            p.line(pts, (255, 255, 150), 8)
        p.text(540, 640, "TOO POWERFUL ⚡", 84 * pop(lt, 0.3), (255, 240, 90), stroke=8, sfill=(80, 30, 120))
        sh = math.sin(t * 55) * 10
        return dict(z=1.06, cx=540 + sh, cy=1100, cap_y=1060)
    return dict(z=1.0 + 0.04 * t, cx=540, cy=1050, cap_y=1060)


SCENE_FUNCS = [scene1, scene2, scene3, scene4, scene5, scene6, scene7, scene8]


# ───────────────────────────── frame composition ─────────────────────────────
def render_frame(T, scenes, caps):
    sc = scenes[-1]
    for s_ in scenes:
        if s_["t0"] <= T < s_["t0"] + s_["dur"]:
            sc = s_; break
    t = T - sc["t0"]
    img = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
    p = P(img)
    cam = SCENE_FUNCS[sc["idx"]](p, t, sc) or {}
    z = max(1.0, cam.get("z", 1.0))
    cw, ch = W * SS / z, H * SS / z
    cx = clamp(cam.get("cx", 540) * SS, cw / 2, W * SS - cw / 2)
    cy = clamp(cam.get("cy", 960) * SS, ch / 2, H * SS - ch / 2)
    frame = img.resize((W, H), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    if cam.get("gray"):
        frame = ImageEnhance.Color(frame).enhance(0.12)
        frame = ImageEnhance.Brightness(frame).enhance(0.8)
    if STYLE["post"]:
        frame = STYLE["post"](frame, sc, t, cam)
    d = ImageDraw.Draw(frame, "RGBA")
    # hook title for the first scene
    if sc["idx"] == 0 and STYLE["hook"]:
        txt = "EVERYONE IS GAY EXCEPT ME 💀"
        s_ = backout(T / 0.4)
        sz = 52 * s_
        if sz > 4:
            w_ = measure(txt, sz) + 60
            d.rounded_rectangle([540 - w_ / 2, 230 - sz, 540 + w_ / 2, 230 + sz], radius=sz, fill=(255, 255, 255))
            rich_text(frame, d, 540, 230, txt, sz, (20, 20, 20))
    # flash on scene cuts
    if STYLE["flash"] and sc["idx"] > 0 and t < 0.16:
        d.rectangle([0, 0, W, H], fill=(255, 255, 255, int(200 * (1 - t / 0.16))))
    # captions
    if STYLE.get("cap_fn"):
        STYLE["cap_fn"](frame, d, T, caps, cam)
        return frame
    for c0, c1, txt, col in caps:
        if c0 <= T < c1 and STYLE["word_caps"] and not cam.get("no_caps"):
            f_ = ImageFont.truetype(STYLE["cap_font"], int(STYLE["cap_size"] * (1.08 - 0.08 * clamp((T - c0) / 0.08))))
            y_ = cam.get("cap_y", STYLE["cap_y"])
            d.text((540, y_ + 6), txt, font=f_, fill=(0, 0, 0, 140), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 70))
            d.text((540, y_), txt, font=f_, fill=(255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(30, 30, 30, 160))
            break
        if c0 <= T < c1:
            txt = txt.upper()
            sz = 76
            while measure(txt, sz) > 960 and sz > 40:
                sz -= 4
            u = clamp((T - c0) / 0.09)
            sz2 = sz * (1.18 - 0.18 * u)
            rich_text(frame, d, 540, cam.get("cap_y", 1390), txt, sz2, col, stroke=9, sfill=(0, 0, 0))
            break
    return frame


# ───────────────────────────── main ─────────────────────────────
_G = {}


def _init(scenes, caps):
    _G["scenes"], _G["caps"] = scenes, caps


def _render_chunk(args):
    ci, f0, f1 = args
    path = f"{BUILD}/chunk_{ci:02d}.mp4"
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                             "-crf", "19", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        proc.stdin.write(render_frame(f / FPS, _G["scenes"], _G["caps"]).tobytes())
    proc.stdin.close(); proc.wait()
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--out", default=os.path.join(HERE, "the_straight_alliance_reel.mp4"))
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    scenes, clips, caps, total = build_timeline()
    for s_ in scenes:
        print(f"scene {s_['idx']+1}: t0={s_['t0']:.2f} dur={s_['dur']:.2f} starts={[round(x,2) for x in s_['starts']]}")
    print(f"total {total:.2f}s")
    if a.still is not None:
        for T in a.still:
            render_frame(T, scenes, caps).save(f"{BUILD}/still_{T:06.2f}.png")
        return
    mix = build_audio(scenes, clips, total)
    nf = int(total * FPS)
    n = a.workers * 3
    bounds = [(i, nf * i // n, nf * (i + 1) // n) for i in range(n)]
    with Pool(a.workers, initializer=_init, initargs=(scenes, caps)) as pool:
        paths = pool.map(_render_chunk, bounds)
    lst = f"{BUILD}/chunks.txt"
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.basename(pth)}'\n" for pth in paths)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", mix,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out],
                   check=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
