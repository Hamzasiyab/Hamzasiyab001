"""
Re-time the booktube EDL onto base.mp4: every encoded part rounds to whole frames, which drifts over
100+ cuts. Maps all times (segments, graphics, subtitles, music, sfx) piecewise onto the real part
durations and writes work/booktube/edl_aligned.json.  Usage: python3 tools/booktube_retime.py
"""
import json
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W = f"{ROOT}/work/booktube"
E = json.load(open(f"{W}/edl.json"))
intro, end = f"{W}/parts/000_intro.mp4", f"{W}/parts/999_end.mp4"
parts = [f"{W}/parts/{s['n']:03d}_{s['start']:.2f}.mp4" for s in E["segments"]]


# Re-time everything to the real part durations (each encoded part rounds to whole frames, which
# drifts over 100+ cuts). Writes edl_aligned.json: same content, times mapped onto base.mp4.
def probe(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                 "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())


real = [probe(p) for p in [intro, *parts]]
old_edges = [0.0] + [s["end"] for s in E["segments"]]
old_edges[1] = E["intro"]
new_edges = [0.0]
for d in real:
    new_edges.append(new_edges[-1] + d)


def remap(t):
    for k in range(len(old_edges) - 1):
        a, b = old_edges[k], old_edges[k + 1]
        if t <= b or k == len(old_edges) - 2:
            if t > b:     # past the last speech segment (end card): constant offset
                return new_edges[k + 1] + (t - b)
            f = 0 if b == a else (t - a) / (b - a)
            return new_edges[k] + f * (new_edges[k + 1] - new_edges[k])
    return t


A = json.loads(json.dumps(E))
for s in A["segments"]:
    s["start"], s["end"] = round(remap(s["start"]), 3), round(remap(s["end"]), 3)
for coll in (A["events"], A["subs"]):
    for e in coll:
        e["start"], e["end"] = round(remap(e["start"]), 3), round(remap(e["end"]), 3)
A["sfx"] = [[round(remap(t), 3), k] for t, k in A["sfx"]]
A["music"] = [[round(remap(t), 3), k] for t, k in A["music"]]
A["duration"] = round(new_edges[-1] + probe(end), 3)
json.dump(A, open(f"{W}/edl_aligned.json", "w"), ensure_ascii=False, indent=1)
print("✓ edl_aligned.json", A["duration"])
