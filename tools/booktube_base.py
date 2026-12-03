"""
Assemble the base booktube video from work/booktube/edl.json: the animated intro, then every kept
speech segment (silences removed) with its framing. Out: work/booktube/base.mp4 (1920x1080, 30 fps).

Layouts
  full  : Fahad full frame; `zoom` 1.0 / 1.13 alternates on each cut so jump cuts read as camera changes
  side  : Fahad scaled to SIDE_W x SIDE_H on the right; the overlay page paints the left panel
Usage: python3 tools/booktube_base.py
"""
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W = f"{ROOT}/work/booktube"
E = json.load(open(f"{W}/edl.json"))
SIDE_W, SIDE_H, SIDE_X, SIDE_Y = 1152, 648, 712, 216   # keep in sync with src/booktube/overlay.js
os.makedirs(f"{W}/parts", exist_ok=True)
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def run(args):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *args], check=True)


def part(s):
    out = f"{W}/parts/{s['n']:03d}_{s['start']:.2f}.mp4"
    src = f"{W}/clips/{s['clip']}.mp4"
    dur = s["end"] - s["start"]
    if s.get("freeze"):     # hold the last frame in silence (a beat after a quote)
        v_in = ["-sseof", "-0.1", "-i", src]
        trim = f"loop=loop=-1:size=1:start=0,trim=duration={dur:.3f},setpts=PTS-STARTPTS"
        a = f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.3f}"
        afilter = None
    else:
        v_in = ["-ss", f"{s['in']:.3f}", "-t", f"{dur:.3f}", "-i", src]
        trim = "setpts=PTS-STARTPTS"
        fade_out = max(0.0, dur - 0.03)
        afilter = f"[0:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={fade_out:.3f}:d=0.03" + \
                  (",aecho=0.8:0.6:120|240:0.35|0.2" if s.get("echo") else "") + "[a]"
    if s.get("side"):
        v = (f"[0:v]{trim},scale={SIDE_W}:{SIDE_H}[f];color=c=#14121a:s=1920x1080:r=30:d={dur:.3f}[bg];"
             f"[bg][f]overlay={SIDE_X}:{SIDE_Y}:shortest=1[v]")
    else:
        z = s["zoom"]
        cw, ch = int(1920 / z) // 2 * 2, int(1080 / z) // 2 * 2
        v = f"[0:v]{trim},crop={cw}:{ch}:{(1920 - cw) // 2}:{int((1080 - ch) * 0.3)},scale=1920:1080:flags=lanczos[v]"
    if s.get("freeze"):
        run([*v_in, "-f", "lavfi", "-i", a, "-filter_complex", v, "-map", "[v]", "-map", "1:a", "-t", f"{dur:.3f}", *ENC, out])
    else:
        run([*v_in, "-filter_complex", f"{v};{afilter}", "-map", "[v]", "-map", "[a]", *ENC, out])
    return out


# the animated intro, normalised to the same stream parameters
intro = f"{W}/parts/000_intro.mp4"
run(["-i", f"{ROOT}/renders/el-tunel-intro.mp4", "-vf", "fps=30,scale=1920:1080", *ENC, intro])
with ThreadPoolExecutor(3) as pool:
    parts = list(pool.map(part, E["segments"]))
# end card background: hold a dark frame; the overlay page draws the card
end = f"{W}/parts/999_end.mp4"
run(["-f", "lavfi", "-i", "color=c=#0b0a09:s=1920x1080:r=30:d=5", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
     "-t", "5", *ENC, end])
with open(f"{W}/parts.txt", "w") as f:
    for p in [intro, *parts, end]:
        f.write(f"file '{p}'\n")
run(["-f", "concat", "-safe", "0", "-i", f"{W}/parts.txt", "-c", "copy", f"{W}/base.mp4"])
print("✓ base.mp4", subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{W}/base.mp4"],
                                   capture_output=True, text=True).stdout.strip())


# re-time edl.json onto the real part durations
subprocess.run(['python3', f'{ROOT}/tools/booktube_retime.py'], check=True)
