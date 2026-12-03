"""
Final booktube render: base.mp4 + graphics layer + subtitles + soundtrack -> renders/booktube-el-tunel.mp4
Audio: voice cleaned (high-pass, light denoise, compression); music ducks under the voice
(sidechain), sound effects on top, loudness normalised to -15 LUFS.
Usage: python3 tools/booktube_final.py
"""
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W = f"{ROOT}/work/booktube"
OUT = f"{ROOT}/renders/booktube-el-tunel.mp4"
graph = (
    "[1:v]fps=30,format=rgba[ov];"
    f"[0:v][ov]overlay=0:0:eof_action=pass:format=auto,ass={W}/subs.ass,format=yuv420p[v];"
    "[0:a]highpass=f=80,afftdn=nf=-28,acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,asplit=2[voice][key];"
    "[2:a][key]sidechaincompress=threshold=0.015:ratio=10:attack=25:release=400[music];"
    "[3:a]volume=0.8[fx];"
    "[voice][music][fx]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=11[a]"
)
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error",
                "-i", f"{W}/base.mp4", "-f", "concat", "-safe", "0", "-i", f"{W}/overlay/overlay.txt",
                "-i", f"{W}/music.wav", "-i", f"{W}/sfx.wav",
                "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", OUT], check=True)
print("✓", OUT)
