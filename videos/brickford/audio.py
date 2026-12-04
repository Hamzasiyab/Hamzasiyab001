"""Synthesize the whole soundtrack (music + sound effects) with numpy. Writes mix.wav."""
import numpy as np, wave, os

SR = 44100
END = 39.5
rng = np.random.default_rng(3)
out = np.zeros(int(SR * (END + 0.5)))


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=0.1):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def add(sig, at, gain=1.0):
    i = int(at * SR)
    j = min(len(out), i + len(sig))
    out[i:j] += sig[: j - i] * gain


def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y


def sq(f, t, duty=0.5):
    return np.where((t * f) % 1 < duty, 1.0, -1.0)


def tri(f, t):
    return 2 * np.abs(2 * ((t * f) % 1) - 1) - 1


def note(n):
    return 440 * 2 ** ((n - 69) / 12)


# ------------------------------------------------------------- sfx
def pop(pitch=1.0):
    t = t_(0.12)
    f = (500 + 1400 * t / 0.12) * pitch
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.002, 0.08)


def whoosh(d=0.45, up=True):
    n = rng.standard_normal(int(SR * d))
    a = np.linspace(0.02, 0.25, len(n)) if up else np.linspace(0.25, 0.02, len(n))
    y = np.zeros_like(n); acc = 0.0
    for i in range(len(n)):
        acc += a[i] * (n[i] - acc); y[i] = acc
    return y * np.hanning(len(y)) * 2.5


def wahwah():
    seq = [(62, 0.28), (61, 0.28), (60, 0.28), (59, 0.75)]
    res = []
    for n, d in seq:
        t = t_(d)
        f = note(n - 12) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t) * (t > 0.2))
        ph = np.cumsum(f) / SR
        s = (2 * (ph % 1) - 1) * 0.6 + np.sin(2 * np.pi * ph) * 0.4
        res.append(lowpass(s, 0.15) * env(len(t), 0.02, 0.06))
    return np.concatenate(res)


def crickets(d=1.8):
    y = np.zeros(int(SR * d))
    for k in range(int(d / 0.55)):
        for c in range(3):
            st = int((k * 0.55 + c * 0.06) * SR)
            t = t_(0.035)
            s = np.sin(2 * np.pi * 4600 * t) * np.sin(np.pi * t / 0.035)
            y[st:st + len(s)] += s[: len(y) - st]
    return y * 0.5


def creak(d=1.6):
    t = t_(d)
    f = 70 + 25 * np.sin(2 * np.pi * 1.3 * t) + 10 * np.sin(2 * np.pi * 7 * t)
    ph = np.cumsum(f) / SR
    s = 2 * (ph % 1) - 1
    s = lowpass(s * (0.6 + 0.4 * (rng.random(len(t)) > 0.5)), 0.12)
    return s * env(len(t), 0.15, 0.4) * 1.6


def boom():
    t = t_(1.4)
    f = 90 * np.exp(-t * 2.5) + 30
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    n = lowpass(rng.standard_normal(len(t)), 0.08) * np.exp(-t * 4) * 3
    return np.tanh((s + n) * 2.2) * 0.9


def sparkle():
    y = np.zeros(int(SR * 1.0))
    for k, n in enumerate([84, 88, 91, 96, 100]):
        t = t_(0.5)
        s = np.sin(2 * np.pi * note(n) * t) * np.exp(-t * 7)
        st = int(k * 0.07 * SR)
        y[st:st + len(s)] += s
    return y * 0.45


def wind(d):
    n = rng.standard_normal(int(SR * d))
    y = lowpass(n, 0.03)
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t_(d))
    return y * lfo * env(len(y), 0.6, 0.8) * 4


def step():
    t = t_(0.05)
    return lowpass(rng.standard_normal(len(t)), 0.2) * np.exp(-t * 80) * 2


def gasp():
    n = lowpass(rng.standard_normal(int(SR * 0.35)), 0.35)
    return n * np.hanning(len(n)) * 0.8


def drone(d):
    t = t_(d)
    s = np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 58.3 * t) + 0.3 * tri(110, t)
    pulse = 0.6 + 0.4 * (np.sin(2 * np.pi * 2.0 * t * (1 + t / d)) > 0)
    return s * pulse * env(len(t), 0.3, 0.3) * 0.35


# ------------------------------------------------------------- music
def music(d, bpm=140, bright=False):
    beat = 60 / bpm
    prog = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]
    y = np.zeros(int(SR * d))
    nb = int(d / beat)
    for b in range(nb):
        root, chord = prog[(b // 4) % 4]
        st = int(b * beat * SR)
        # bass (8ths)
        for h in range(2):
            t = t_(beat / 2 * 0.9)
            s = sq(note(root + (12 if h else 0) - 12), t, 0.5) * env(len(t), 0.003, 0.03) * 0.22
            i = st + int(h * beat / 2 * SR); y[i:i + len(s)] += s[: max(0, len(y) - i)]
        # arpeggio (16ths)
        for q in range(4):
            n = chord[(b * 4 + q) % 3] + (12 if bright else 0)
            t = t_(beat / 4 * 0.85)
            s = sq(note(n), t, 0.25) * env(len(t), 0.002, 0.03) * 0.09
            i = st + int(q * beat / 4 * SR); y[i:i + len(s)] += s[: max(0, len(y) - i)]
        # kick on 1 & 3, hat on offbeats, snare on 2 & 4
        t = t_(0.18)
        if b % 2 == 0:
            k = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 25) + 45) / SR) * np.exp(-t * 18) * 0.55
            y[st:st + len(k)] += k[: max(0, len(y) - st)]
        else:
            sn = lowpass(rng.standard_normal(len(t)), 0.5) * np.exp(-t * 22) * 0.22
            y[st:st + len(sn)] += sn[: max(0, len(y) - st)]
        th = t_(0.04)
        hh = rng.standard_normal(len(th)) * np.exp(-th * 90) * 0.07
        i = st + int(beat / 2 * SR); y[i:i + len(hh)] += hh[: max(0, len(y) - i)]
    return y


# music sections
m1 = music(21.5)
m1[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))
add(m1, 0.0, 0.55)
add(drone(7.4), 21.5, 0.9)
m2 = music(8.7, bpm=150, bright=True)
m2[-int(1.5 * SR):] *= np.linspace(1, 0.25, int(1.5 * SR))
add(m2, 30.8, 0.5)

# sfx timeline
add(whoosh(0.5), 0.0, 0.6)
add(sparkle(), 0.9, 0.35)
add(whoosh(0.35), 2.9, 0.5)
add(wahwah(), 4.0, 0.7)
add(whoosh(0.6, False), 5.0, 0.5)
add(pop(), 8.45, 0.25)          # ball handoff
add(pop(1.3), 9.3, 0.25)
add(pop(0.8), 10.0, 1.0)        # house grows
add(sparkle(), 10.1, 0.4)
add(whoosh(0.3), 11.5, 0.5)
add(pop(1.3), 14.85, 0.25)      # lunch
add(crickets(1.9), 16.6, 0.6)
for k in range(7):
    add(step(), 18.6 + k * 0.3, 0.4)
add(crickets(0.9), 20.7, 0.6)
add(creak(1.8), 21.7, 0.9)
add(gasp(), 24.6, 0.5)
for k in range(18):
    add(step(), 25.55 + k * 0.13, 0.55)
add(whoosh(0.5), 25.5, 0.6)
add(whoosh(0.55), 28.35, 0.8)   # falling pot
add(boom(), 28.95, 1.0)
for i in range(12):
    add(pop(0.7 + i * 0.07), 30.8 + i * 0.2, 0.9)
add(sparkle(), 33.3, 0.5)
add(whoosh(0.4), 36.4, 0.4)
add(wind(3.1), 36.4, 0.5)

out = out[: int(SR * END)]
out = np.tanh(out * 1.1) * 0.9
out /= max(1e-6, np.abs(out).max()) / 0.89
pcm = (out * 32767).astype(np.int16)
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mix.wav")
with wave.open(p, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", p, len(out) / SR, "s")
