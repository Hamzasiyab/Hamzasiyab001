"""Spectral centroid + median formants F1-F3 (LPC) — compares the 'tone' of voices. Usage: voice_timbre.py f.wav [...]"""
import sys
import numpy as np
import soundfile as sf


def lpc_formants(x, sr, order=12):
    x = np.append(x[0], x[1:] - 0.97 * x[:-1]) * np.hamming(len(x))
    r = np.correlate(x, x, "full")[len(x) - 1:len(x) + order]
    a = np.zeros(order + 1); a[0] = 1; e = r[0]
    for i in range(1, order + 1):
        k = -(r[i] + np.dot(a[1:i], r[i - 1:0:-1])) / e
        a[1:i + 1] = a[1:i + 1] + k * a[i - 1::-1][:i]; e *= 1 - k * k
    roots = [z for z in np.roots(a) if np.imag(z) > 0]
    return [f for f in sorted(np.angle(roots) * sr / (2 * np.pi)) if 200 < f < 4000][:3]


def timbre(p):
    a, sr = sf.read(p, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
    a = a[np.arange(0, len(a), sr / 16000).astype(int)]; sr = 16000
    win = int(0.03 * sr); F, C = [], []
    for i in range(0, len(a) - win, win):
        x = a[i:i + win]
        if np.sqrt((x ** 2).mean()) < 0.05:
            continue
        sp = np.abs(np.fft.rfft(x * np.hanning(win))); fr = np.fft.rfftfreq(win, 1 / sr)
        C.append((sp * fr).sum() / sp.sum()); f = lpc_formants(x, sr)
        if len(f) == 3:
            F.append(f)
    return np.median(C), np.median(np.array(F), 0)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        c, F = timbre(p)
        print(f"{p.split('/')[-1]:26s} centroid {c:5.0f} Hz   F1-F3 {F.astype(int)}")
