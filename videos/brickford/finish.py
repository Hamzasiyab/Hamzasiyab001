"""Burn pop-in captions onto rendered frames and mux with mix.wav -> out/brickford.mp4"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(HERE, "frames")
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FPS, W, H = 30, 1080, 1920
Y = "#FFD83A"
CAPS = [
    (0.1, 1.4, "MY NEIGHBOR'S HOUSE"), (1.4, 3.0, "IS 40 FLOORS TALL"),
    (3.0, 4.0, "MINE HAS..."), (4.0, 5.0, "ONE.", Y),
    (5.0, 6.6, "IN BRICKFORD,"), (6.6, 8.0, "EVERY KIND THING YOU DO"),
    (8.0, 10.0, "ADDS A FLOOR TO YOUR HOUSE"), (10.0, 11.5, "POP!", Y),
    (11.5, 13.5, "SO I TRIED BEING KIND."),
    (13.5, 15.0, "I GAVE MR. GUS"), (15.0, 16.5, "MY LUNCH."),
    (16.5, 18.5, "NOTHING.", Y),
    (18.5, 19.6, "I HELPED GRANDMA"), (19.6, 20.6, "CROSS THE STREET"), (20.6, 21.5, "NOTHING!", Y),
    (21.5, 22.5, "THEN I HEARD"), (22.5, 23.5, "A CREAK...", Y),
    (23.5, 24.5, "LITTLE PIP WAS"), (24.5, 25.5, "RIGHT UNDER IT!"),
    (25.5, 26.7, "I DIDN'T THINK."), (26.7, 28.0, "I JUST RAN."),
    (28.95, 30.5, "BOOM!", Y),
    (30.8, 31.6, "POP!", Y), (31.6, 32.4, "POP! POP!", Y), (32.4, 33.5, "POP! POP! POP!", Y),
    (33.5, 35.0, "TURNS OUT IT ONLY COUNTS"), (35.0, 36.5, "WHEN YOU'RE NOT COUNTING."),
    (36.6, 37.8, "NOW I'M SCARED"), (37.8, 39.5, "OF HEIGHTS.", Y),
]


def wrap(text, font, maxw, d):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


_cache = {}


def caption_layer(cap, age):
    """RGBA overlay. age = seconds since the caption appeared (for the pop-in)."""
    text, color = cap[2], (cap[3] if len(cap) > 3 else "#FFFFFF")
    big = len(text) <= 14
    size = 128 if big else 96
    k = min(1.0, age / 0.12)
    scale = 1.0 + 0.25 * (1 - k) ** 2
    key = (text, round(scale, 2))
    if key in _cache:
        return _cache[key]
    font = ImageFont.truetype(FONT, int(size * scale))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    lines = wrap(text, font, W - 140, d)
    lh = int(size * scale * 1.08)
    y0 = int(H * 0.64) - lh * len(lines) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=font)
        d.text(((W - tw) / 2 + 6, y0 + i * lh + 8), ln, font=font, fill=(0, 0, 0, 140),
               stroke_width=14, stroke_fill=(0, 0, 0, 140))
        d.text(((W - tw) / 2, y0 + i * lh), ln, font=font, fill=color, stroke_width=12, stroke_fill="black")
    _cache[key] = lay
    return lay


def main():
    n = len([f for f in os.listdir(FR) if f.endswith(".png")])
    dst = os.path.join(OUT, "brickford.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", os.path.join(HERE, "mix.wav"),
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", dst],
                          stdin=subprocess.PIPE)
    for f in range(1, n + 1):
        t = (f - 1) / FPS
        im = Image.open(os.path.join(FR, f"{f:04d}.png")).convert("RGBA")
        for c in CAPS:
            if c[0] <= t < c[1]:
                im = Image.alpha_composite(im, caption_layer(c, t - c[0]))
                break
        ff.stdin.write(im.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    print("wrote", dst, n, "frames")


if __name__ == "__main__":
    main()
