"""
Assemble the base booktube video from work/booktube/edl.json in ONE ffmpeg pass:
the animated intro, every kept piece (trim/atrim on the 30 fps frame grid) with its framing,
and a 5 s end-card background, joined with the concat filter. Because every piece starts and ends
on a frame boundary and audio is trimmed to exactly the same times, audio, video, subtitles and
graphics stay locked together for the whole video. Out: work/booktube/base.mp4 + edl_aligned.json

Layouts
  full : Fahad full frame; zoom 1.0 / 1.13 alternates between pieces so the cuts read as camera changes
  side : Fahad scaled to SIDE_W x SIDE_H on the right; the overlay page paints the left panel
Usage: python3 tools/booktube_base.py
"""
import json
import os
import shutil
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W = f"{ROOT}/work/booktube"
E = json.load(open(f"{W}/edl.json"))
SIDE_W, SIDE_H, SIDE_X, SIDE_Y = 1152, 648, 712, 216   # keep in sync with src/booktube/overlay.js
INTRO_SRC = f"{ROOT}/renders/el-tunel-intro.mp4"
intro_frames = round(E["intro"] * 30)

clips = sorted({s["clip"] for s in E["segments"]})
inputs = ["-i", INTRO_SRC]
for c in clips:
    inputs += ["-i", f"{W}/clips/{c}.mp4"]
idx = {c: k + 1 for k, c in enumerate(clips)}
uses = {c: [s for s in E["segments"] if s["clip"] == c] for c in clips}

g = []
# intro: exact frame count, audio padded/trimmed to the same length
g.append(f"[0:v]fps=30,scale=1920:1080,trim=end_frame={intro_frames},setpts=PTS-STARTPTS,setsar=1[vi]")
g.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end={intro_frames / 30:.5f},asetpts=PTS-STARTPTS[ai]")
for c in clips:
    n = len(uses[c])
    if n > 1:
        g.append(f"[{idx[c]}:v]split={n}" + "".join(f"[v{c}_{k}]" for k in range(n)))
        g.append(f"[{idx[c]}:a]asplit={n}" + "".join(f"[a{c}_{k}]" for k in range(n)))
    else:
        g.append(f"[{idx[c]}:v]null[v{c}_0]")
        g.append(f"[{idx[c]}:a]anull[a{c}_0]")
for c in clips:
    for k, s in enumerate(uses[c]):
        f0, f1 = round(s["in"] * 30), round(s["out"] * 30)
        v = f"[v{c}_{k}]trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS"
        if s["side"]:
            v += (f",scale={SIDE_W}:{SIDE_H}[sv{s['n']}];color=c=#14121a:s=1920x1080:r=30,trim=end_frame={f1 - f0}[bg{s['n']}];"
                  f"[bg{s['n']}][sv{s['n']}]overlay={SIDE_X}:{SIDE_Y}")
        else:
            z = s["zoom"]
            cw, ch = int(1920 / z) // 2 * 2, int(1080 / z) // 2 * 2
            v += f",crop={cw}:{ch}:{(1920 - cw) // 2}:{int((1080 - ch) * 0.3)},scale=1920:1080:flags=lanczos"
        g.append(v + f",setsar=1[pv{s['n']}]")
        d = (f1 - f0) / 30
        au = (f"[a{c}_{k}]atrim=start={f0 / 30:.5f}:end={f1 / 30:.5f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.015,afade=t=out:st={max(0, d - 0.025):.4f}:d=0.025")
        if s.get("gain"):
            au += f",volume={s['gain']}dB"            # a question asked too quietly
        if s["echo"]:
            au += f",aecho=0.8:0.6:120|240:0.3|0.18,atrim=end={d:.5f}"   # echo adds a tail: keep the exact length
        g.append(au + f"[pa{s['n']}]")
order = [s["n"] for s in E["segments"]]
g.append("color=c=#0b0a09:s=1920x1080:r=30,trim=end_frame=150,setsar=1[ve]")
g.append("anullsrc=r=48000:cl=stereo,atrim=end=5[ae]")
streams = "[vi][ai]" + "".join(f"[pv{n}][pa{n}]" for n in order) + "[ve][ae]"
g.append(f"{streams}concat=n={len(order) + 2}:v=1:a=1[v][a]")
open(f"{W}/base_graph.txt", "w").write(";\n".join(g))
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *inputs, "-filter_complex_script", f"{W}/base_graph.txt",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", f"{W}/base.mp4"], check=True)
shutil.copy(f"{W}/edl.json", f"{W}/edl_aligned.json")   # timings are exact now
for kind in ("v", "a"):
    d = subprocess.run(["ffprobe", "-v", "error", "-select_streams", f"{kind}:0", "-show_entries", "stream=duration", "-of", "csv=p=0",
                        f"{W}/base.mp4"], capture_output=True, text=True).stdout.strip()
    print(f"✓ base.mp4 {'video' if kind == 'v' else 'audio'} {d}s")
print("EDL duration", E["duration"])
