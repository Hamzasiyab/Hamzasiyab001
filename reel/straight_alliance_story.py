#!/usr/bin/env python3
"""
"Story reel" style of The Straight Alliance, modelled on blocky-avatar story reels:
fast energetic narrator, one-word captions, moody dusk lighting, colour grade +
vignette, a camera cut per sentence, and no stickers/emoji overlays.

Builds on straight_alliance.py (timeline/audio/captions) and straight_alliance_3d.py
(3D renderer + scenes).

Usage:  python3 straight_alliance_story.py [--still SECONDS ...] [--out file.mp4]
"""
import os, sys
import numpy as np
from PIL import Image

import straight_alliance as sa
import straight_alliance_3d as s3d

s3d.STORY = True

# ── voice: quicker, brighter storyteller narrator ──
sa.KVOICES["narr"] = ([("am_liam", 0.55), ("am_eric", 0.45)], 1.24)
sa.KVOICES["kid"] = ([("am_puck", 1.0)], 1.15)
sa.KVOICES["emily"] = ([("af_heart", 1.0)], 1.08)

# tighter gaps between lines, like a storytelling reel
for sc_ in sa.SCENES:
    sc_["min"] = min(sc_["min"], 5)
    sc_["lines"] = [(v, sp, cap, min(g, 0.25) if g < 1 else g * 0.7) for v, sp, cap, g in sc_["lines"]]
    if "tail" in sc_:
        sc_["tail"] = 3.4

# ── captions / overlays ──
sa.STYLE.update(word_caps=True, hook=False, flash=False)

# ── soft story music bed instead of the bouncy ukulele ──
def music_story(buf, t0, t1, bpm=None, prog=None, gain=1.0):
    chords = ("Am", "F", "C", "G")
    bar = 2.6
    t, i = t0, 0
    while t < t1:
        ch = sa.CHORDS[chords[i % 4]]
        d = min(bar + 0.8, t1 - t + 0.6)
        for n in ch:
            sa.add(buf, t, sa.pad(sa.hz(n, 3), d), 0.09 * gain)
        sa.add(buf, t, sa.pad(sa.hz(ch[0], 2), d), 0.12 * gain)
        for k in range(4):
            sa.add(buf, t + k * bar / 4, sa.pluck(sa.hz(ch[(k * 2) % 3], 5), 1.2, 0.3), 0.07 * gain)
        sa.add(buf, t, sa.kick(0.3), 0.18 * gain)
        sa.add(buf, t + bar / 2, sa.kick(0.3), 0.12 * gain)
        t += bar; i += 1


sa.music_upbeat = music_story

# ── colour grade + vignette ──
_vig = None


def grade(frame, sc, t, cam):
    global _vig
    a = np.asarray(frame).astype(np.float32) / 255.0
    if _vig is None:
        yy, xx = np.mgrid[0:sa.H, 0:sa.W]
        r = np.sqrt(((xx - sa.W / 2) / (sa.W * 0.62)) ** 2 + ((yy - sa.H / 2) / (sa.H * 0.62)) ** 2)
        _vig = (1 - 0.55 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    if sc["idx"] == 7 and t >= sc["ends"][-1] + 0.45:
        return frame  # title card stays clean
    lum = a.mean(axis=2, keepdims=True)
    a = lum + (a - lum) * 0.88                        # slight desaturation
    a = np.clip((a - 0.5) * 1.12 + 0.48, 0, 1)        # contrast, a touch darker
    a = a * np.array([1.0, 0.98, 1.03], np.float32)   # cool shadows
    a = a * _vig
    a = np.clip(a + 0.025 * (1 - a), 0, 1)            # lifted blacks
    return Image.fromarray((a * 255).astype(np.uint8))


sa.STYLE["post"] = grade


# ── painter proxy: keeps in-world text, drops 2D stickers ──
class Clean:
    def __init__(self, p):
        self._p = p
        self.world_text = p.text

    def __getattr__(self, k):
        return getattr(self._p, k)

    def text(self, *a, **k):
        pass

    def paste_rot(self, *a, **k):
        pass


def _noop(*a, **k):
    return None


for name in ("pill", "bubble", "arrow_label", "sparkle", "star", "heart"):
    setattr(s3d, name, _noop)

_orig = list(sa.SCENE_FUNCS)


def wrap(fn, idx):
    def run(p, t, sc):
        s3d.ENV["fog"] = None
        if idx == 5:
            s3d.ENV["fog"] = ((30, 30, 70), 12, 55)
        if idx == 7 and t >= sc["ends"][-1] + 0.45:
            r = fn(p, t, sc)  # title card: keep its text
            r = dict(r or {}); r["no_caps"] = True
            return r
        return fn(Clean(p), t, sc)
    return run


sa.SCENE_FUNCS[:] = [wrap(f, i) for i, f in enumerate(_orig)]

if __name__ == "__main__":
    if "--out" not in sys.argv:
        sys.argv += ["--out", os.path.join(sa.HERE, "the_straight_alliance_story.mp4")]
    sa.main()
