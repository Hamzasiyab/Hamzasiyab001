"""
Offline Spanish transcription of booktube clips: Silero VAD finds speech, Whisper-small (sherpa-onnx)
transcribes each speech segment. Out: work/booktube/transcripts.json
  { "01": {"duration": s, "segments": [{"start": s, "end": s, "text": "..."}]}, ... }
Usage: .venv-tts/bin/python -I tools/transcribe.py [clip ids…]   (no ids = all clips)
"""
import json
import os
import subprocess

import numpy as np
import sherpa_onnx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(ROOT, ".asr")
M = os.path.join(A, "sherpa-onnx-whisper-small")
SR = 16000

rec = sherpa_onnx.OfflineRecognizer.from_whisper(
    encoder=f"{M}/small-encoder.int8.onnx", decoder=f"{M}/small-decoder.int8.onnx",
    tokens=f"{M}/small-tokens.txt", language="es", task="transcribe", num_threads=4)
vcfg = sherpa_onnx.VadModelConfig()
vcfg.silero_vad.model = f"{A}/silero_vad.onnx"
vcfg.silero_vad.min_silence_duration = 0.25      # split on pauses ≥ 0.25 s (these are what we cut)
vcfg.silero_vad.min_speech_duration = 0.15
vcfg.silero_vad.max_speech_duration = 20
vcfg.silero_vad.threshold = 0.45
vcfg.sample_rate = SR


def load(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


import sys
OUT = f"{ROOT}/work/booktube/transcripts.json"
out = json.load(open(OUT)) if os.path.exists(OUT) else {}
clips = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(f"{ROOT}/work/booktube/clips") if f.endswith(".mp4"))
for cid in clips:
    audio = load(f"{ROOT}/work/booktube/clips/{cid}.mp4")
    vad = sherpa_onnx.VoiceActivityDetector(vcfg, buffer_size_in_seconds=120)
    win = vcfg.silero_vad.window_size
    segs = []
    for i in range(0, len(audio), win):
        vad.accept_waveform(audio[i:i + win])
        while not vad.empty():
            segs.append((vad.front.start / SR, vad.front.samples)); vad.pop()
    vad.flush()
    while not vad.empty():
        segs.append((vad.front.start / SR, vad.front.samples)); vad.pop()
    res = []
    for start, samples in segs:
        s = rec.create_stream(); s.accept_waveform(SR, np.asarray(samples, dtype=np.float32)); rec.decode_stream(s)
        res.append({"start": round(start, 2), "end": round(start + len(samples) / SR, 2), "text": s.result.text.strip()})
    out[cid] = {"duration": round(len(audio) / SR, 2), "segments": res}
    print(cid, " | ".join(r["text"] for r in res)[:240], flush=True)
json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
