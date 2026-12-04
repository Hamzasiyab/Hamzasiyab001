"""Draw original cartoon face textures (one PNG per character skin + expression)."""
import os, sys
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
os.makedirs(OUT, exist_ok=True)
N = 512
INK = (25, 22, 30)


def eyes(d, kind, style):
    L, R = (175, 215), (337, 215)
    if kind == "wide":           # shock / scared
        for cx, cy in (L, R):
            d.ellipse([cx - 44, cy - 52, cx + 44, cy + 52], fill=(255, 255, 255), outline=INK, width=10)
            d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=INK)
    elif kind == "happy":        # ^ ^ arcs
        for cx, cy in (L, R):
            d.arc([cx - 40, cy - 30, cx + 40, cy + 40], 200, 340, fill=INK, width=18)
    else:                        # normal tall ovals with shine
        for cx, cy in (L, R):
            d.rounded_rectangle([cx - 24, cy - 40, cx + 24, cy + 40], 22, fill=INK)
            d.ellipse([cx - 12, cy - 30, cx + 2, cy - 14], fill=(255, 255, 255))
    if style.get("glasses"):
        for cx, cy in (L, R):
            d.ellipse([cx - 62, cy - 58, cx + 62, cy + 58], outline=(60, 60, 70), width=10)
        d.line([L[0] + 62, 215, R[0] - 62, 215], fill=(60, 60, 70), width=10)


def brows(d, kind):
    if kind == "angry":
        d.line([130, 140, 220, 168], fill=INK, width=18)
        d.line([382, 140, 292, 168], fill=INK, width=18)
    elif kind == "sad":
        d.line([130, 168, 220, 140], fill=INK, width=16)
        d.line([382, 168, 292, 140], fill=INK, width=16)
    elif kind == "up":
        d.arc([125, 95, 225, 165], 200, 340, fill=INK, width=14)
        d.arc([287, 95, 387, 165], 200, 340, fill=INK, width=14)


def mouth(d, kind):
    if kind == "smile":
        d.chord([166, 280, 346, 420], 0, 180, fill=(120, 30, 40), outline=INK, width=10)
        d.rectangle([196, 284, 316, 306], fill=(255, 255, 255))
    elif kind == "grin":
        d.arc([176, 270, 336, 390], 20, 160, fill=INK, width=16)
    elif kind == "frown":
        d.arc([186, 330, 326, 430], 200, 340, fill=INK, width=16)
    elif kind == "o":
        d.ellipse([216, 310, 296, 410], fill=(120, 30, 40), outline=INK, width=10)
    elif kind == "flat":
        d.line([206, 350, 306, 350], fill=INK, width=16)
    elif kind == "wavy":
        pts = [(186 + i * 14, 350 + (12 if i % 2 else -12)) for i in range(11)]
        d.line(pts, fill=INK, width=12, joint="curve")
        brows  # noqa


def mustache(d):
    d.chord([150, 285, 262, 345], 180, 360, fill=(70, 45, 30))
    d.chord([250, 285, 362, 345], 180, 360, fill=(70, 45, 30))


EXPR = {
    #          eyes      brows    mouth
    "happy":  ("normal", None,    "smile"),
    "joy":    ("happy",  None,    "smile"),
    "sad":    ("normal", "sad",   "frown"),
    "shock":  ("wide",   "up",    "o"),
    "angry":  ("normal", "angry", "flat"),
    "scared": ("wide",   "sad",   "wavy"),
    "calm":   ("normal", None,    "grin"),
}


def make(key, skin, style=None):
    style = style or {}
    for name, (e, b, m) in EXPR.items():
        im = Image.new("RGB", (N, N), skin)
        d = ImageDraw.Draw(im)
        eyes(d, e, style)
        brows(d, b)
        if style.get("mustache"):
            mustache(d)
        mouth(d, m)
        if style.get("cheeks") and name in ("happy", "joy", "calm"):
            d.ellipse([95, 285, 155, 325], fill=(240, 150, 150))
            d.ellipse([357, 285, 417, 325], fill=(240, 150, 150))
        im.save(os.path.join(OUT, f"face_{key}_{name}.png"))


if __name__ == "__main__":
    make("max", (246, 205, 160), {"cheeks": True})
    make("grandma", (236, 200, 170), {"glasses": True, "cheeks": True})
    make("tim", (170, 112, 76), {"cheeks": True})
    make("gus", (226, 180, 140), {"mustache": True})
    make("pip", (250, 215, 175), {"cheeks": True})
    make("rex", (232, 190, 150), {})
    print("faces ok")
