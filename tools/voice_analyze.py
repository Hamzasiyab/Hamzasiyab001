"""Measure median pitch (Hz) and syllable rate (syll/s) of a voice clip.  Usage: voice_analyze.py file.wav [...]"""
import sys
import numpy as np
import soundfile as sf


def analyze(path):
    a, sr = sf.read(path, dtype="float32")
    if a.ndim > 1:
        a = a.mean(1)
    hop, win = int(sr * 0.01), int(sr * 0.04)
    f0, env = [], []
    for i in range(0, len(a) - win, hop):
        x = a[i:i + win] - a[i:i + win].mean()
        e = float(np.sqrt((x ** 2).mean())); env.append(e)
        if e < 0.02:
            f0.append(0); continue
        c = np.correlate(x, x, "full")[win - 1:]; c /= c[0] + 1e-9
        lo, hi = int(sr / 600), int(sr / 70); k = lo + int(np.argmax(c[lo:hi]))
        f0.append(sr / k if c[k] > 0.45 else 0)
    f0, env = np.array(f0), np.array(env)
    v = f0[f0 > 0]
    sm = np.convolve(env, np.ones(5) / 5, "same")            # syllable nuclei = local energy peaks
    thr = 0.25 * sm.max()
    peaks = [i for i in range(4, len(sm) - 4) if sm[i] > thr and sm[i] == sm[i - 4:i + 5].max()]
    speech = (sm > 0.02).sum() / 100
    return np.median(v), np.percentile(v, 10), np.percentile(v, 90), len(peaks) / max(speech, 0.1)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        m, lo, hi, rate = analyze(p)
        print(f"{p.split('/')[-1]:28s} pitch {m:4.0f} Hz ({lo:.0f}-{hi:.0f})   {rate:4.1f} syll/s")
