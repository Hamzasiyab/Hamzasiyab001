#!/usr/bin/env python3
"""
"IN THIS TOWN ⌚💀" — Brolex / layl.drop (both fictional brands).

9-scene vertical reel (~1:30) in the night-city blocky 3D story style:
purple dusk city, cinematic cuts + dramatic zooms, two-line captions with yellow
keywords, comic speech bubbles. Voices + light SFX only — NO music (added later).

Usage:  python3 watch_town.py [--still SECONDS ...] [--out file.mp4]
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import straight_alliance as sa
import straight_alliance_3d as s3d
from straight_alliance_3d import (Cam, R3, ENV, avatar, ry, rx, rz, yaw_to, ground, strip, wall, wall_quad, house,
                                  tree, cloud3d, sky, X)
from straight_alliance import clamp, ease, lerp, pop, bubble, sparkle, star, gradient

s3d.STORY = True
GOLD = (235, 190, 70)
ORANGE = (240, 110, 30)
LANG = os.environ.get("REEL_LANG", "en")
ES = {
    "BROLEX": "BROLEX", "NO BROLEX.": "SIN BROLEX.", "NO RESPECT.": "SIN RESPETO.",
    "CITY BANK": "BANCO CENTRAL", "LOAN": "PRÉSTAMO", "SELL": "VENDER", "KIDNEY": "RIÑÓN", "10-YEAR": "10 AÑOS",
    "posts": "publicaciones", "followers": "seguidores", "following": "seguidos",
    "Affordable watches.": "Relojes accesibles.", "Your style. Your budget.": "Tu estilo. Tu presupuesto.",
    "Follow": "Seguir", "RENT: PAID": "ALQUILER: PAGADO", "FOOD": "COMIDA",
    "BRO, HOW DO YOU STILL HAVE MONEY?!": "BRO, ¿¡CÓMO TODAVÍA TIENES DINERO?!",
    "WHO SOLD YOU THIS WATCH?!": "¿¡QUIÉN TE VENDIÓ ESTE RELOJ?!",
    "WAIT… SHOW ME THEIR INSTAGRAM.": "ESPERA… MUÉSTRAME SU INSTAGRAM.",
    "STOP EVERYTHING!": "¡DETENGAN TODO!", "I GOT MINE FROM LAYL.DROP TOO!": "¡YO TAMBIÉN COMPRÉ EL MÍO EN LAYL.DROP!",
    "BREAKING NEWS": "ÚLTIMA HORA", "LOCAL MAN STILL HAS MONEY": "HOMBRE LOCAL TODAVÍA TIENE DINERO",
    "TICKER": "AUTORIDADES INVESTIGAN UN RELOJ SOSPECHOSAMENTE BONITO  •  ACCIONES DE BROLEX SIN CAMBIOS  •  ",
    "LIVE": "EN VIVO", "NO MORE": "¡NO MÁS", "BROLEX LAW!": "LEY BROLEX!",
    "Your style. Your budget. Your choice.": "Tu estilo. Tu presupuesto. Tu elección.",
    "IMAGINE GOING BROKE": "IMAGINA QUEDARTE EN LA RUINA", "JUST TO CHECK THE TIME 💀": "SOLO PARA VER LA HORA 💀",
}
EN = {"TICKER": "AUTHORITIES INVESTIGATE SUSPICIOUSLY NICE WATCH  •  BROLEX STOCK UNCHANGED  •  "}


def T(k):
    return ES.get(k, k) if LANG == "es" else EN.get(k, k)


def T_SZ(k, sz):
    return sz * min(1.0, 900 / max(1.0, sa.measure(T(k), sz)))

# ───────────────────────────── voices & script ─────────────────────────────
sa.KVOICES.update({
    "narr": ([("am_liam", 0.55), ("am_eric", 0.45)], 1.12),
    "friend": ([("am_puck", 1.0)], 1.12),
    "officer": ([("am_onyx", 1.0)], 1.0),
    "pres": ([("bm_george", 1.0)], 0.98),
})
sa.CAP_COLOR.update({"friend": (255, 255, 255), "officer": (255, 255, 255), "pres": (255, 255, 255)})

L = "Layl dot drop"
sa.SCENES = [
    dict(min=8, lines=[
        ("narr", "In this town, everyone wears a real Brolex, except me.", None, 0.3),
        ("narr", "Tomorrow, I'm getting executed for it.", None, 0.3),
        ("narr", "Let me explain.", None, 0.25)]),
    dict(min=9, lines=[
        ("narr", "Here, owning a real Brolex is mandatory.", None, 0.3),
        ("narr", "If you don't have one by eighteen, you're a disgrace to society.", "If you don't have one by 18, you're a disgrace to society.", 0.35)]),
    dict(min=10, lines=[
        ("narr", "On my eighteenth birthday, my parents gave me two options.", "On my 18th birthday, my parents gave me two options.", 0.3),
        ("narr", "Sell a kidney, or spend ten years paying off a watch.", "Sell a kidney… or spend 10 years paying off a watch.", 0.3),
        ("narr", f"Then I discovered {L} on Instagram.", "Then I discovered layl.drop on Instagram.", 0.3)]),
    dict(min=9, lines=[
        ("narr", "They offered affordable replica watches.", None, 0.3),
        ("narr", "I ordered one, and a few days later, it arrived.", None, 0.3),
        ("narr", "Finally, I had the style, without spending my entire savings.", "Finally, I had the style without spending my entire savings.", 0.3)]),
    dict(min=10, lines=[
        ("narr", "Everything was perfect.", None, 0.3),
        ("narr", "Until I bought a car, paid rent, and ordered food.", "Until I bought a car, paid rent and ordered food…", 0.25),
        ("narr", "All in one week.", "all in ONE WEEK.", 0.2),
        ("friend", "Bro, how do you still have money?!", None, 0.35)]),
    dict(min=10, lines=[
        ("narr", "Twenty minutes later, the government declared me a national threat.", "20 minutes later, the government declared me a national threat.", 0.3),
        ("narr", "Apparently, having a nice watch, and money, was suspicious.", "Apparently, having a nice watch AND money was suspicious.", 0.3)]),
    dict(min=10, lines=[
        ("officer", "Who sold you this watch?!", None, 0.3),
        ("narr", f"I confessed. It was a replica from {L}.", "I confessed. It was a replica from layl.drop.", 0.35),
        ("officer", "Wait. Show me their Instagram.", None, 0.35)]),
    dict(min=11, lines=[
        ("narr", "Thousands gathered the next morning.", None, 0.3),
        ("narr", "But just before it happened, the president arrived.", None, 0.3),
        ("pres", "Stop everything!", None, 0.35),
        ("narr", "Then I noticed his wrist.", "Then I noticed his wrist…", 0.6)]),
    dict(min=13, tail=4.2, lines=[
        ("pres", f"I got mine from {L} too!", None, 0.3),
        ("narr", "Half the government already knew about the page.", None, 0.35),
        ("narr", "Three weeks later, the law was abolished.", "3 weeks later, the law was abolished.", 0.3),
        ("narr", "Now people could finally afford watches, and groceries.", "Now people could finally afford watches AND groceries.", 0.3)]),
]

# ───────────────────────────── captions ─────────────────────────────
HL = [("real", "brolex"), ("brolex",), ("executed",), ("mandatory",), ("18",), ("disgrace",), ("18th",),
      ("kidney",), ("10", "years"), ("layl.drop",), ("affordable",), ("replica",), ("arrived",), ("entire", "savings"),
      ("perfect",), ("one", "week"), ("national", "threat"), ("and", "money"), ("suspicious",), ("president",),
      ("wrist",), ("half", "the", "government"), ("abolished",), ("and", "groceries"), ("20", "minutes"),
      ("3", "weeks")]

if LANG == "es":
    PIPER = os.path.join(sa.BUILD, "piper")
    sa.KVOICES.update({
        "narr": (f"{PIPER}/vits-piper-es_ES-sharvard-medium/es_ES-sharvard-medium.onnx", 0.9, 0.85, 1.3, 1.14),
        "friend": ([("em_santa", 0.7), ("am_puck", 0.3)], 1.15, "es"),
        "officer": (f"{PIPER}/vits-piper-es_ES-davefx-medium/es_ES-davefx-medium.onnx", 0.95, 0.7, 0.9, 0.92),
        "pres": ([("em_alex", 0.7), ("bm_george", 0.3)], 0.95, "es"),
    })
    LE = "Layl punto drop"
    sa.SCENES = [
        dict(min=8, lines=[
            ("narr", "En esta ciudad, todos usan un Brolex de verdad, menos yo.", "En esta ciudad, todos usan un Brolex de verdad… menos yo.", 0.3),
            ("narr", "Mañana me van a ejecutar por eso.", None, 0.3),
            ("narr", "Déjenme explicarles.", None, 0.25)]),
        dict(min=9, lines=[
            ("narr", "Aquí, tener un Brolex original es obligatorio.", None, 0.3),
            ("narr", "Si no tienes uno a los dieciocho, eres una vergüenza para la sociedad.", "Si no tienes uno a los 18, eres una vergüenza para la sociedad.", 0.35)]),
        dict(min=10, lines=[
            ("narr", "En mi cumpleaños dieciocho, mis padres me dieron dos opciones.", "En mi cumpleaños 18, mis padres me dieron dos opciones.", 0.3),
            ("narr", "Vender un riñón, o pasar diez años pagando un reloj.", "Vender un riñón… o pasar 10 años pagando un reloj.", 0.3),
            ("narr", f"Entonces descubrí {LE} en Instagram.", "Entonces descubrí layl.drop en Instagram.", 0.3)]),
        dict(min=9, lines=[
            ("narr", "Ofrecían réplicas de relojes a precios accesibles.", None, 0.3),
            ("narr", "Pedí uno, y unos días después, llegó.", None, 0.3),
            ("narr", "Por fin tenía el estilo, sin gastar todos mis ahorros.", None, 0.3)]),
        dict(min=10, lines=[
            ("narr", "Todo era perfecto.", None, 0.3),
            ("narr", "Hasta que compré un auto, pagué el alquiler, y pedí comida.", "Hasta que compré un auto, pagué el alquiler y pedí comida…", 0.25),
            ("narr", "Todo en la misma semana.", "todo en la MISMA SEMANA.", 0.2),
            ("friend", "Bro, ¿cómo todavía tienes dinero?", None, 0.35)]),
        dict(min=10, lines=[
            ("narr", "Veinte minutos después, el gobierno me declaró una amenaza nacional.", "20 minutos después, el gobierno me declaró una amenaza nacional.", 0.3),
            ("narr", "Al parecer, tener un buen reloj, y dinero, era sospechoso.", "Al parecer, tener un buen reloj Y dinero era sospechoso.", 0.3)]),
        dict(min=10, lines=[
            ("officer", "¿Quién te vendió este reloj?", None, 0.3),
            ("narr", f"Confesé. Era una réplica de {LE}.", "Confesé. Era una réplica de layl.drop.", 0.35),
            ("officer", "Espera. Muéstrame su Instagram.", None, 0.35)]),
        dict(min=11, lines=[
            ("narr", "Miles se reunieron a la mañana siguiente.", None, 0.3),
            ("narr", "Pero justo antes de que pasara, llegó el presidente.", None, 0.3),
            ("pres", "¡Detengan todo!", None, 0.35),
            ("narr", "Entonces vi su muñeca.", "Entonces vi su muñeca…", 0.6)]),
        dict(min=13, tail=4.4, lines=[
            ("pres", f"¡Yo también compré el mío en {LE}!", None, 0.3),
            ("narr", "La mitad del gobierno ya conocía la página.", None, 0.35),
            ("narr", "Tres semanas después, la ley fue abolida.", "3 semanas después, la ley fue abolida.", 0.3),
            ("narr", "Ahora la gente por fin podía pagar relojes, y comida.", "Ahora la gente por fin podía pagar relojes Y comida.", 0.3)]),
    ]
    HL = [("brolex",), ("ejecutar",), ("obligatorio",), ("18",), ("vergüenza",), ("riñón",), ("10", "años"),
          ("layl.drop",), ("réplicas",), ("réplica",), ("accesibles",), ("llegó",), ("ahorros",), ("perfecto",),
          ("misma", "semana"), ("amenaza", "nacional"), ("y", "dinero"), ("sospechoso",), ("presidente",),
          ("muñeca",), ("mitad", "del", "gobierno"), ("abolida",), ("y", "comida"), ("20", "minutos"),
          ("3", "semanas")]


def _norm(w):
    return w.lower().strip(".,!?…\"'¿¡")


def add_captions(caps, text, voice, t0, d):
    if voice != "narr":
        return
    words = text.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(" ".join(cur)) >= 30 or (w[-1] in ".?!…" and len(" ".join(cur)) > 12):
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    tot = sum(len(" ".join(c)) + 4 for c in chunks)
    t = t0
    for c in chunks:
        dd = d * (len(" ".join(c)) + 4) / tot
        caps.append((t, t + dd + 0.06, c, None))
        t += dd


sa.add_captions = add_captions
CAP_FONT = "/usr/share/fonts/truetype/open-sans/OpenSans-Bold.ttf"
_cf = {}


def cfont(sz):
    if sz not in _cf:
        _cf[sz] = ImageFont.truetype(CAP_FONT, sz)
    return _cf[sz]


def draw_caps(frame, d, T, caps, cam):
    if cam.get("no_caps"):
        return
    for c0, c1, words, _ in caps:
        if not (c0 <= T < c1):
            continue
        norm = [_norm(w) for w in words]
        hl = [False] * len(words)
        for ph in HL:
            for i in range(len(norm) - len(ph) + 1):
                if tuple(norm[i:i + len(ph)]) == ph:
                    for k in range(len(ph)):
                        hl[i + k] = True
        f = cfont(58)
        sp = f.getlength(" ")
        lines, cur, cw = [], [], 0
        for w, h in zip(words, hl):
            ww = f.getlength(w)
            if cur and cw + sp + ww > 900:
                lines.append(cur); cur, cw = [], 0
            cur.append((w, h, ww)); cw += (sp if cw else 0) + ww
        lines.append(cur)
        y0 = cam.get("cap_y", 1420) - (len(lines) - 1) * 36
        for li, ln in enumerate(lines):
            tw = sum(x[2] for x in ln) + sp * (len(ln) - 1)
            x = 540 - tw / 2
            y = y0 + li * 72
            for w, h, ww in ln:
                d.text((x + 3, y + 5), w, font=f, fill=(0, 0, 0, 150), anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0, 80))
                d.text((x, y), w, font=f, fill=(255, 214, 10) if h else (255, 255, 255), anchor="lm", stroke_width=2,
                       stroke_fill=(20, 20, 20, 170))
                x += ww + sp
        break


sa.STYLE.update(cap_fn=draw_caps, hook=False, flash=False, word_caps=False)


# ───────────────────────────── grading ─────────────────────────────
_vig = None


def grade(frame, sc, t, cam):
    global _vig
    if cam.get("no_grade"):
        return frame
    a = np.asarray(frame).astype(np.float32) / 255.0
    if _vig is None:
        yy, xx = np.mgrid[0:sa.H, 0:sa.W]
        r = np.sqrt(((xx - sa.W / 2) / (sa.W * 0.6)) ** 2 + ((yy - sa.H / 2) / (sa.H * 0.6)) ** 2)
        _vig = (1 - 0.6 * np.clip(r - 0.3, 0, 1) ** 1.5)[..., None].astype(np.float32)
    from PIL import ImageFilter
    br = np.clip(a - 0.62, 0, 1)
    bi = Image.fromarray((br * 255).astype(np.uint8)).resize((sa.W // 4, sa.H // 4)).filter(ImageFilter.GaussianBlur(9))
    a = np.clip(a + np.asarray(bi.resize((sa.W, sa.H))).astype(np.float32) / 255.0 * 0.9, 0, 1)
    lum = a.mean(axis=2, keepdims=True)
    a = lum + (a - lum) * 0.95
    a = np.clip((a - 0.5) * 1.15 + 0.47, 0, 1)
    a = a * np.array([1.0, 0.96, 1.06], np.float32)
    a = np.clip(a * _vig + 0.02, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))


sa.STYLE["post"] = grade


# ───────────────────────────── cast ─────────────────────────────
SKIN = (255, 214, 170)
HERO = dict(skin=SKIN, shirt=(25, 25, 30), pants=(22, 22, 26), hair=(20, 18, 20), style="messy", shoes=(30, 30, 34))
HERO_SUIT = dict(HERO, tie=(30, 30, 34), shades=True, watch="silver")
HERO_JAIL = dict(HERO, shirt=ORANGE, pants=ORANGE, shoes=(240, 240, 240))
SUIT = lambda i, **k: dict(dict(skin=[SKIN, (240, 188, 140), (198, 134, 90), (141, 85, 54)][i % 4], shirt=(22, 22, 28),
                                pants=(20, 20, 24), hair=[(20, 18, 20), (60, 40, 25), (25, 20, 15), (90, 60, 30)][i % 4],
                                style=["messy", "short", "side", "short"][i % 4], tie=(25, 25, 30), shades=i % 2 == 0,
                                watch="silver", shoes=(25, 25, 28)), **k)
FRIEND = dict(skin=SKIN, shirt=(240, 240, 240), pants=(60, 60, 70), hair=(90, 60, 35), style="messy")
MOM = dict(skin=SKIN, shirt=(120, 60, 90), pants=(40, 40, 50), hair=(70, 40, 25), style="long", watch="gold")
DAD = dict(skin=(240, 188, 140), shirt=(40, 50, 70), pants=(35, 35, 45), hair=(45, 35, 30), style="short", watch="silver",
           tie=(150, 30, 40))
SWAT = dict(skin=SKIN, shirt=(28, 30, 36), pants=(28, 30, 36), hair=(20, 20, 20), style="bald", helmet=True, vest=True,
            shoes=(20, 20, 22))
PRES = dict(skin=(250, 220, 190), shirt=(22, 22, 28), pants=(20, 20, 24), hair=(215, 215, 220), style="side",
            tie=(180, 30, 40), shades=True, watch="gold", shoes=(25, 25, 28))
BABY = dict(skin=SKIN, shirt=(240, 240, 245), pants=(240, 240, 245), hair=(60, 40, 25), style="bald", pacifier=True,
            watch="silver")


# ───────────────────────────── environment ─────────────────────────────
def night(p, R=None):
    sky(p, (18, 14, 48), (150, 85, 150))
    for i in range(40):
        r = random.Random(i)
        p.circ(r.random() * 1080, r.random() * 700, 2 + r.random() * 2, (255, 255, 255, 150))
    ENV["fog"] = ((90, 60, 120), 18, 95)
    ENV["amb"] = 0.48


def tower(R, x, z, w, d, h, col, seed):
    R.box((x, h / 2, z), (w, h, d), col)
    fz = z - d / 2 - 0.03
    rng = random.Random(seed)
    for k in range(int(h / 1.5)):
        y = 1.0 + k * 1.5
        if y > h - 0.8:
            break
        for c in range(int(w / 1.6)):
            if rng.random() < 0.35:
                continue
            x0 = x - w / 2 + 0.4 + c * 1.6
            lit = (255, 215, 140) if rng.random() < 0.75 else (120, 140, 200)
            R.quad([(x0, y, fz), (x0, y + 0.8, fz), (x0 + 1.0, y + 0.8, fz), (x0 + 1.0, y, fz)], lit,
                   n=np.array([0, 0, -1.0]), bias=-0.05, outline=False)


def skyline(R, z0=34):
    rng = random.Random(7)
    for i, x in enumerate(range(-48, 49, 8)):
        h = 18 + rng.random() * 34
        tower(R, x + rng.uniform(-1, 1), z0 + rng.uniform(0, 18), 6.5, 6.5, h,
              (rng.randint(40, 70), rng.randint(40, 65), rng.randint(70, 105)), i)


def city_ground(R):
    ground(R, (40, 38, 52))
    strip(R, -80, 80, -4, 6, (95, 92, 108))
    for k in range(-20, 20):
        strip(R, k * 2.5, k * 2.5 + 0.06, -4, 6, (75, 72, 88), 0.02)
    strip(R, -80, 80, -40, -4, (30, 30, 38))
    for k in range(-12, 12):
        strip(R, k * 6, k * 6 + 3, -12.2, -11.8, (220, 220, 200), 0.02)


def crown2d(p, x, y, s, col=GOLD):
    pts = [(-1, 0.55), (-1.05, -0.45), (-0.5, -0.05), (0, -0.75), (0.5, -0.05), (1.05, -0.45), (1, 0.55)]
    p.poly([(x + a * s, y + b * s) for a, b in pts], col)
    for a, b in ((-1.05, -0.45), (0, -0.75), (1.05, -0.45)):
        p.circ(x + a * s, y + b * s - s * 0.12, s * 0.14, col)
    p.rect(x - s, y + s * 0.62, x + s, y + s * 0.82, col)


def crown3d(R, pos, s, col=GOLD, bias=-0.3):
    pr = R.cam.proj(pos)
    if pr:
        d = float(np.linalg.norm(np.asarray(pos) - R.cam.e)) + bias
        R.fn(d, lambda pp: crown2d(pp, pr[0], pr[1], s * pr[2], col))


def store(R, t, x=0, z=20):
    R.box((x, 7, z), (18, 14, 6), (55, 45, 70))
    R.box((x, 3.0, z - 3.05), (14, 5.5, 0.1), (120, 150, 210), bias=-0.05)
    for k in range(-3, 4):
        R.box((x + k * 2.0, 3.0, z - 3.12), (0.15, 5.5, 0.06), (230, 200, 120), bias=-0.08, outline=False)
    R.box((x, 9.6, z - 3.1), (13, 2.8, 0.2), (25, 20, 30), bias=-0.06)
    R.text3d((x, 9.6, z - 3.25), T("BROLEX"), 1.7, GOLD, layer="items", bias=-0.5)
    crown3d(R, (x, 12.6, z - 3.2), 1.1)


def suits_checking(R, t, xs, z, seed=0, look_watch=True):
    out = []
    for i, x in enumerate(xs):
        arms = ((1.75 + math.sin(t * 2 + i) * 0.05, 0.55), (0, 0)) if look_watch else None
        A = avatar(R, (x, 0, z + (i % 2) * 1.2), math.sin(i * 1.7) * 0.25, arms=arms, expr="smile" if i % 3 else "flat",
                   **SUIT(i + seed))
        out.append(A)
    return out


def prison(R):
    ENV["fog"] = None; ENV["amb"] = 0.45
    ground(R, (70, 70, 78))
    wall(R, 3.0, (95, 95, 105))
    for k in range(1, 16):
        R.quad([(-20, k * 0.7, 2.95), (-20, k * 0.7 + 0.06, 2.95), (20, k * 0.7 + 0.06, 2.95), (20, k * 0.7, 2.95)],
               (80, 80, 90), n=np.array([0, 0, -1.0]), decal=True, outline=False)
    R.box((0, 0.75, 2.0), (5, 1.5, 1.6), (110, 110, 120))
    R.box((2.8, 6.5, 2.9), (1.4, 1.2, 0.1), (40, 40, 50), bias=-0.05)
    for k in range(-3, 4):
        R.box((2.8 + k * 0.2, 6.5, 2.82), (0.06, 1.2, 0.08), (130, 130, 140), bias=-0.1, outline=False)


def bars(R, z=-1.6):
    for k in range(-8, 9):
        R.box((k * 0.65, 4.5, z), (0.16, 9, 0.16), (60, 62, 70))
    R.box((0, 7.8, z), (12, 0.25, 0.25), (60, 62, 70))
    R.box((0, 1.2, z), (12, 0.25, 0.25), (60, 62, 70))


def sign(R, pos, w, h, txts, bg=(250, 250, 245), fg=(20, 20, 20), size=0.5, yaw=0.0):
    M = ry(yaw); T = np.asarray(pos, float)
    R.box((0, 0, 0), (w, h, 0.08), bg, M, T)
    n = len(txts)
    for i, tx in enumerate(txts):
        yy = (n - 1) / 2 * size * 1.3 - i * size * 1.3
        R.text3d(M @ np.array([0, yy, -0.1]) + T, tx, size, fg, layer="items", bias=-0.4)


def billboard(R, t):
    R.box((0, 4, 14), (0.6, 8, 0.6), (50, 50, 60))
    R.box((0, 11, 14), (14, 6.5, 0.5), (15, 15, 22))
    R.box((0, 11, 13.7), (13.2, 5.8, 0.1), (25, 25, 40), bias=-0.05)
    R.text3d((0, 12.2, 13.5), T("NO BROLEX."), 1.35, (245, 245, 250), layer="items", bias=-0.6)
    R.text3d((0, 10.1, 13.5), T("NO RESPECT."), 1.35, (245, 245, 250), layer="items", bias=-0.6)
    crown3d(R, (0, 15.6, 13.5), 1.0)
    for k in (-5, 0, 5):
        R.box((k, 7.6, 13.2), (0.5, 0.3, 0.6), (255, 240, 200))


def car(R, x, z, yaw=0.0, col=(14, 14, 18), police=False, t=0.0):
    M = ry(yaw); T = np.array([x, 0, z], float)
    R.box((0, 1.0, 0), (2.5, 1.1, 5.4), col, M, T)
    R.box((0, 2.0, 0.5), (2.2, 0.95, 2.7), col, M, T,
          faces={(0, 0, -1): (40, 55, 80), (1, 0, 0): (40, 55, 80), (-1, 0, 0): (40, 55, 80), (0, 0, 1): (40, 55, 80)})
    for sx in (-1, 1):
        for sz in (-1.75, 1.75):
            R.box((sx * 1.2, 0.5, sz), (0.45, 1.0, 1.0), (10, 10, 12), M, T)
    for sx in (-0.8, 0.8):
        R.box((sx, 1.25, -2.72), (0.6, 0.25, 0.05), (255, 255, 235), M, T, bias=-0.05, outline=False)
    R.box((0, 1.0, -2.72), (1.0, 0.55, 0.05), (190, 190, 200), M, T, bias=-0.05)
    if police:
        R.box((0, 1.0, 0), (2.52, 0.5, 5.42), (240, 240, 245), M, T, bias=-0.02)
        on = int(t * 6) % 2
        R.box((-0.4, 2.55, 0.5), (0.7, 0.2, 0.4), (255, 40, 40) if on else (120, 30, 30), M, T, outline=False)
        R.box((0.4, 2.55, 0.5), (0.7, 0.2, 0.4), (40, 80, 255) if not on else (30, 40, 120), M, T, outline=False)


def heli(R, x, y, z, t, yaw=0.0, beam=True):
    M = ry(yaw); T = np.array([x, y, z], float)
    R.box((0, 0, 0), (1.8, 1.6, 3.4), (30, 32, 38), M, T)
    R.box((0, 0.1, -1.6), (1.5, 1.0, 0.5), (60, 80, 110), M, T)
    R.box((0, 0.3, 3.4), (0.35, 0.35, 3.4), (30, 32, 38), M, T)
    R.box((0, 0.8, 5.0), (0.1, 1.2, 0.6), (30, 32, 38), M, T)
    for sx in (-0.8, 0.8):
        R.box((sx, -1.1, 0), (0.12, 0.12, 3.6), (50, 50, 55), M, T)
    for a in (0, math.pi / 2):
        R.box((0, 1.0, 0), (8.5, 0.06, 0.35), (20, 20, 24), M @ ry(t * 18 + a), T, outline=False)
    if beam:
        top = R.cam.proj(T + np.array([0, -0.8, -1.0]))
        g = [R.cam.proj((x + math.cos(a) * 2.5 + math.sin(t) * 1.5, 0.05, z - 3 + math.sin(a) * 2.0))
             for a in np.linspace(0, math.pi * 2, 10, endpoint=False)]
        if top and all(g):
            dd = float(np.linalg.norm(T - R.cam.e)) - 3
            R.fn(dd, lambda pp: pp.poly([(top[0], top[1])] + [(q[0], q[1]) for q in g[2:8]], (255, 255, 220, 45)))


def prism(R, M, T, r, z0, z1, n, col, cap_col=None, bias=0.0):
    pts = [(math.cos(2 * math.pi * k / n) * r, math.sin(2 * math.pi * k / n) * r) for k in range(n)]
    for k in range(n):
        (xa, ya), (xb, yb) = pts[k], pts[(k + 1) % n]
        nrm = M @ np.array([math.cos(2 * math.pi * (k + 0.5) / n), math.sin(2 * math.pi * (k + 0.5) / n), 0])
        R.quad([M @ np.array(q) + T for q in ((xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1))], col, n=nrm,
               bias=bias, outline=False)
    R.quad([M @ np.array((x_, y_, z0)) + T for x_, y_ in pts], cap_col or col, n=M @ np.array([0, 0, -1.0]),
           bias=bias - 0.01, outline=False)


def big_watch(R, c, t, s=1.0, tilt=0.0, gold=False):
    M = ry(math.sin(t * 0.8) * 0.35) @ rx(tilt) * s
    T = np.asarray(c, float)
    metal = (215, 215, 228) if not gold else (235, 190, 70)
    dark = tuple(int(v * 0.8) for v in metal)
    for k in range(1, 5):
        for sgn in (-1, 1):
            R.box((0, sgn * (1.55 + k * 0.62), 0.12), (1.55 - k * 0.04, 0.55, 0.42), metal if k % 2 else dark, M, T)
    R.box((1.78, 0, 0), (0.35, 0.45, 0.3), metal, M, T)
    prism(R, M, T, 1.7, -0.35, 0.35, 28, metal)
    prism(R, M, T, 1.55, -0.45, -0.35, 28, dark, cap_col=(15, 18, 26), bias=-0.05)
    for k in range(12):
        a = k * math.pi / 6
        R.box((math.sin(a) * 1.22, math.cos(a) * 1.22, -0.5), (0.1 if k % 3 else 0.16, 0.26 if k % 3 else 0.36, 0.04),
              (240, 240, 245), M @ rz(-a), T, bias=-0.2, outline=False)
    hh = -(t * 0.4) % (2 * math.pi); mm = -(t * 3.0) % (2 * math.pi)
    R.box((0, 0.42, -0.53), (0.1, 0.84, 0.03), (240, 240, 245), M @ rz(hh), T, bias=-0.3, outline=False)
    R.box((0, 0.62, -0.55), (0.07, 1.24, 0.03), (240, 240, 245), M @ rz(mm), T, bias=-0.35, outline=False)
    crown3d(R, M @ np.array([0, -0.6, -0.55]) + T, 0.16 * s, GOLD, bias=-0.4)


def parcel(R, x, z, open_=False, t=0.0):
    if not open_:
        R.box((x, 1.0, z), (3.2, 2.0, 2.6), (190, 150, 100))
        R.box((x, 2.02, z), (0.5, 0.04, 2.62), (160, 120, 80), outline=False)
        R.box((x, 1.0, z - 1.32), (1.9, 0.75, 0.04), (20, 20, 24), bias=-0.05)
        R.text3d((x, 1.0, z - 1.4), "layl.drop", 0.42, (245, 245, 245), layer="items", bias=-0.3)
        crown3d(R, (x, 1.55, z - 1.4), 0.22)
    else:
        R.box((x, 0.6, z), (3.4, 1.2, 2.8), (18, 18, 22))
        R.box((0, 0, 0), (3.4, 2.6, 0.25), (22, 22, 26), rx(-0.25), (x, 2.0, z + 1.6))
        R.box((x, 1.25, z), (3.0, 0.15, 2.4), (60, 60, 70), outline=False)
        big_watch(R, (x, 1.65, z), t * 0.3, 0.42, tilt=-1.1)


# ───────────────────────────── 2D overlays ─────────────────────────────
def phone_ui(p, cx, cy, s=1.0, scroll=0.0):
    w, h = 640 * s, 1240 * s
    p.rect(cx - w / 2 - 18 * s, cy - h / 2 - 18 * s, cx + w / 2 + 18 * s, cy + h / 2 + 18 * s, (15, 15, 18), r=70 * s)
    p.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, (250, 250, 252), r=55 * s)
    top = cy - h / 2
    p.rect(cx - 90 * s, top + 14 * s, cx + 90 * s, top + 44 * s, (15, 15, 18), r=15 * s)
    p.text(cx, top + 105 * s, "layl.drop", 40 * s, (20, 20, 20))
    ax, ay = cx - w / 2 + 120 * s, top + 240 * s
    p.circ(ax, ay, 86 * s, (200, 150, 60)); p.circ(ax, ay, 78 * s, (15, 15, 18))
    crown2d(p, ax, ay - 8 * s, 36 * s)
    p.text(ax, ay + 40 * s, "layl.drop", 14 * s, GOLD)
    for i, (n, lab) in enumerate((("1,234", T("posts")), ("250K", T("followers")), ("0", T("following")))):
        x = cx - 40 * s + i * 150 * s
        p.text(x, ay - 22 * s, n, 34 * s, (20, 20, 20))
        p.text(x, ay + 22 * s, lab, min(22 * s, 140 * s * 22 / max(1, sa.measure(lab, 22))), (90, 90, 90))
    p.text(cx - w / 2 + 200 * s, top + 380 * s, T("Affordable watches."), 28 * s, (20, 20, 20))
    p.text(cx - w / 2 + 230 * s, top + 420 * s, T("Your style. Your budget."), 26 * s, (60, 60, 60))
    p.rect(cx - w / 2 + 30 * s, top + 460 * s, cx + w / 2 - 30 * s, top + 520 * s, (40, 120, 240), r=14 * s)
    p.text(cx, top + 490 * s, T("Follow"), 28 * s, (255, 255, 255))
    gy0 = top + 545 * s - scroll * 300 * s
    cell = (w - 8 * s) / 3
    for k in range(15):
        gx = cx - w / 2 + (k % 3) * (cell + 4 * s)
        gy = gy0 + (k // 3) * (cell + 4 * s)
        if gy > cy + h / 2 - cell or gy < top + 530 * s:
            continue
        p.rect(gx, gy, gx + cell, gy + cell, [(40, 36, 60), (30, 30, 40), (60, 50, 40)][k % 3])
        mx, my = gx + cell / 2, gy + cell / 2
        p.rect(mx - cell * 0.12, gy + 6 * s, mx + cell * 0.12, gy + cell - 6 * s, (170, 170, 185))
        p.circ(mx, my, cell * 0.26, (210, 210, 225) if k % 4 else GOLD)
        p.circ(mx, my, cell * 0.2, (15, 18, 26) if k % 2 else (30, 60, 110))
        p.line([(mx, my), (mx, my - cell * 0.13)], (240, 240, 245), 3 * s)
        p.line([(mx, my), (mx + cell * 0.1, my)], (240, 240, 245), 3 * s)


def sirens(p, t, a=60):
    if int(t * 5) % 2:
        p.rect(0, 0, 1080, 1920, (255, 30, 30, a))
    else:
        p.rect(0, 0, 1080, 1920, (30, 60, 255, a))


def news(p, t):
    p.rect(40, 330, 1040, 1100, None, outline=(230, 230, 240), w=10)
    p.rect(40, 1100, 1040, 1250, (245, 245, 250))
    p.rect(40, 1020, 420, 1100, (210, 20, 30))
    p.text(230, 1060, T("BREAKING NEWS"), 34, (255, 255, 255))
    p.text(540, 1175, T("LOCAL MAN STILL HAS MONEY"), T_SZ("LOCAL MAN STILL HAS MONEY", 50), (20, 20, 30))
    p.rect(40, 1250, 1040, 1300, (20, 30, 70))
    tick = T("TICKER")
    p.text(540 - (t * 160) % 700 + 300, 1275, tick, 24, (255, 255, 255))
    p.circ(990, 380, 12, (255, 40, 40) if int(t * 2) % 2 else (120, 20, 20))
    p.text(930, 380, T("LIVE"), 26, (255, 255, 255))


def zoom_on(A_key, z, fallback=(540, 960)):
    return dict(z=z, cx=A_key[0] if A_key else fallback[0], cy=A_key[1] if A_key else fallback[1])


# ───────────────────────────── scenes ─────────────────────────────
def w1(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        night(p)
        v = t / S[1]
        cam = Cam((lerp(0.5, 2.2, v), lerp(5.6, 5.2, v), lerp(-11.5, -9.5, v)), (-0.6, 4.6, 6), fov=54)
        R = R3(cam)
        city_ground(R); skyline(R); store(R, t)
        As = suits_checking(R, t, [-6.5, -3.8, -1.2, 1.4, 4.0, 6.6], 2.0)
        F = avatar(R, (-1.6, 0, -1.8), 0.35, expr="flat", arms=((1.75, 0.55), (0, 0)), **HERO_SUIT)
        R.flush(p)
        if t > S[0] + 1.8:
            u = ease((t - S[0] - 1.8) / 0.6)
            wp = cam.proj(F["wrist_w"])
            return dict(z=1 + 1.2 * u, cx=wp[0] if wp else 540, cy=wp[1] if wp else 960)
        return {}
    ENV["fog"] = None
    sky(p, (30, 30, 36), (30, 30, 36))
    lt = t - S[1]
    cam = Cam((lerp(-0.6, 0.6, lt / 3), 5.0, -8.0), (0, 4.2, 0.5), fov=52)
    R = R3(cam)
    prison(R)
    A = avatar(R, (0, 0, -0.4), 0.0, expr="frown", brow="sad", arms=((1.25, -0.1), (1.25, 0.1)), **HERO_JAIL)
    bars(R)
    R.flush(p)
    p.rect(0, 0, 1080, 1920, (0, 0, 20, 40))
    if t > S[2] - 0.1:
        u = ease((t - S[2] + 0.1) / 0.5)
        wp = cam.proj(A["wrist_w"])
        return dict(z=1 + 1.4 * u, cx=wp[0] if wp else 540, cy=wp[1] if wp else 960)
    return {}


def w2(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    half = S[0] + (E[0] - S[0]) / 2
    if t < half:
        night(p)
        cam = Cam((0.3, 3.0, -2.9 + t * 0.08), (0, 2.7, 0.6), fov=52)
        R = R3(cam)
        city_ground(R); skyline(R)
        avatar(R, (-3.2, 0, 2.4), 0.3, expr="smile", **SUIT(1))
        avatar(R, (3.2, 0, 2.4), -0.3, expr="smile", **dict(MOM, watch="gold"))
        B = avatar(R, (0, 0, 0.6), 0.0, s=0.6, expr="smile", arms=((1.6, 0.4), (0, 0)), **BABY)
        R.flush(p)
        return {}
    if t < S[1] - 0.1:
        lt = t - half
        sky(p, (60, 55, 70), (40, 35, 50)); ENV["fog"] = None; ENV["amb"] = 0.5
        cam = Cam((1.2, 5.0, -7.5 + lt * 0.4), (0, 4.0, 2), fov=54)
        R = R3(cam)
        ground(R, (200, 195, 205)); wall(R, 6, (170, 160, 150))
        R.text3d((0, 9.0, 5.9), T("CITY BANK"), 0.85, (60, 50, 40))
        R.box((0, 1.4, 1.2), (7, 2.8, 1.4), (120, 90, 60))
        avatar(R, (0, 0, -0.4), 0.0, expr="o", brow="sad", arms=((math.pi * 0.92, -0.3), (math.pi * 0.92, 0.3)), **SUIT(3))
        sign(R, (0, 2.7, -1.15), 2.4, 2.0, [T("LOAN"), "$$$$"], size=0.5)
        R.flush(p)
        return {}
    lt = t - S[1]
    night(p)
    cam = Cam((lerp(-3, 2, lt / 5), 2.2, -12), (0, 9.5, 12), fov=56)
    R = R3(cam)
    city_ground(R); skyline(R, 40); billboard(R, t)
    suits_checking(R, t, [-4, 4], 3.5, seed=2)
    R.flush(p)
    return dict(z=1 + 0.03 * lt)


def w3(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[2] - 0.1:
        sky(p, (45, 35, 60), (30, 25, 45)); ENV["fog"] = None; ENV["amb"] = 0.5
        if t < S[1] - 0.1:
            cam = Cam((0.4, 5.6, -10.5 + t * 0.3), (0, 3.8, 2), fov=54)
        else:
            cam = Cam((1.4, 5.0, -3.6), (1.6, 4.4, 2), fov=50)
        R = R3(cam)
        ground(R, (110, 80, 60)); wall(R, 6, (85, 70, 100))
        R.box((-6, 5.0, 5.9), (0.6, 1.0, 0.2), (255, 220, 150))
        R.box((0, 1.6, 0.0), (5.0, 0.3, 2.4), (90, 60, 40))
        R.box((0, 0.8, 0.0), (0.4, 1.6, 0.4), (70, 45, 30))
        R.box((-0.8, 2.15, -0.2), (1.2, 0.8, 1.2), (250, 240, 245))
        R.text3d((-0.8, 2.2, -0.85), "18", 0.5, (230, 60, 90), layer="items", bias=-0.2)
        avatar(R, (-2.8, 0, 2.6), 0.25, expr="flat", **MOM)
        avatar(R, (1.6, 0, 2.6), -0.15, expr="smile", arms=((0.9, 0), (1.5, -0.3)), **DAD)
        avatar(R, (-0.8, 0, -2.2), math.pi * 0.95, **dict(HERO))
        sign(R, (0.9, 4.0, 0.95), 1.6, 1.0, [T("SELL"), T("KIDNEY")], size=0.32, yaw=-0.15)
        sign(R, (2.6, 4.2, 1.1), 1.6, 1.0, [T("10-YEAR"), T("LOAN")], size=0.3, yaw=-0.15)
        R.flush(p)
        return {}
    lt = t - S[2]
    sky(p, (20, 18, 35), (20, 18, 35)); ENV["fog"] = None; ENV["amb"] = 0.42
    cam = Cam((0.8, 5.0, -3.8), (0, 4.4, 0.5), fov=52)
    R = R3(cam)
    ground(R, (50, 45, 60)); wall(R, 3, (55, 50, 75))
    A = avatar(R, (0, 0, 0.5), 0.0, expr="o", arms=((0, 0), (1.9, -0.35)), hold="phone", **HERO)
    R.flush(p)
    p.rect(0, 0, 1080, 1920, (40, 60, 140, 35))
    if lt > 0.9:
        u = ease((lt - 0.9) / 0.5)
        phone_ui(p, 540, lerp(2400, 960, u), 1.0, 0)
    return {}


def w4(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        p.rect(0, 0, 1080, 1920, (20, 18, 30))
        phone_ui(p, 540, 960, 1.05 + t * 0.03, scroll=ease(t / 3) * 1.2)
        return dict(no_grade=False)
    if t < S[2] - 0.1:
        lt = t - S[1]
        night(p)
        open_ = lt > (E[1] - S[1]) * 0.55
        if not open_:
            cam = Cam((-1.0, 1.6, -6.0 + lt * 0.6), (0, 1.4, 1.0), fov=50)
        else:
            cam = Cam((0.3, 4.6, -3.4), (0, 1.2, 1.0), fov=50)
        R = R3(cam)
        ground(R, (60, 55, 60))
        R.box((0, 2.5, 4.6), (12, 5, 0.3), (95, 85, 110))
        R.box((0, 2.0, 4.4), (2.2, 4.0, 0.1), (60, 40, 35), bias=-0.05)
        R.box((2.4, 3.6, 4.3), (0.5, 0.5, 0.2), (255, 220, 140))
        parcel(R, 0, 1.0, open_=open_, t=t)
        R.flush(p)
        return {}
    lt = t - S[2]
    if lt < (E[2] - S[2]) * 0.55:
        sky(p, (14, 12, 22), (40, 30, 60)); ENV["fog"] = None; ENV["amb"] = 0.55
        cam = Cam((0, 0, -9), (0, 0, 0), fov=50)
        R = R3(cam)
        big_watch(R, (0, 0, 0), t, 1.0)
        R.flush(p)
        for k in range(4):
            a = t * 1.5 + k * 1.6
            sparkle(p, 540 + math.cos(a) * 300, 900 + math.sin(a) * 380, 18 + 8 * math.sin(t * 6 + k))
        return dict(z=1 + lt * 0.05)
    night(p)
    cam = Cam((0.8, 4.8, -6.5), (0, 3.8, 1.0), fov=52)
    R = R3(cam)
    city_ground(R); skyline(R)
    A = avatar(R, (0, 0, 0.8), 0.0, expr="grin", arms=((1.75, 0.55), (0, 0)), **HERO_SUIT)
    R.flush(p)
    wp = cam.proj(A["wrist_w"])
    for k in range(3):
        if wp:
            sparkle(p, wp[0] + 60 * math.cos(t * 3 + k * 2), wp[1] + 60 * math.sin(t * 3 + k * 2), 16)
    return {}


def w5(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    night(p)
    if t < S[1] - 0.1:
        cam = Cam((1.5, 3.0, -8.0 + t * 0.5), (0, 4.2, 1.0), fov=52)
        R = R3(cam)
        city_ground(R); skyline(R); store(R, t, z=24)
        avatar(R, (0, 0, 0.5 - t * 0.6), 0.0, walk=t * 6, expr="smile", **HERO_SUIT)
        R.flush(p)
        return {}
    if t < S[2] - 0.05:
        d = (E[1] - S[1]) / 3
        k = min(2, int((t - S[1]) / d))
        lt = t - S[1] - k * d
        if k == 0:
            cam = Cam((-5.5, 3.2, -8.5 + lt), (0, 2.0, 1.0), fov=52)
            R = R3(cam)
            city_ground(R); skyline(R)
            car(R, 0.5, 1.0, yaw=0.55)
            R.box((-2.6, 0.8, -2.2), (1.6, 1.6, 1.4), (40, 170, 90))
            R.text3d((-2.6, 0.8, -2.95), T("FOOD"), 0.4, (255, 255, 255), layer="items", bias=-0.2)
        elif k == 1:
            sky(p, (60, 45, 70), (40, 30, 50)); ENV["fog"] = None
            cam = Cam((0.5, 4.6, -7.0), (0, 3.8, 1.5), fov=52)
            R = R3(cam)
            ground(R, (110, 85, 70)); wall(R, 4.5, (120, 100, 130))
            avatar(R, (-1.6, 0, 1.0), -0.4, expr="smile", arms=((0, 0), (1.4, -0.2)), **HERO_SUIT)
            avatar(R, (1.8, 0, 1.2), 0.4, expr="grin", arms=((1.4, 0.2), (0, 0)), **SUIT(3, shades=False, tie=None))
            R.box((0.1, 3.0, -0.4), (0.9, 0.5, 0.25), (90, 170, 90))
            sign(R, (0, 7.2, 4.3), 3.6, 1.2, [T("RENT: PAID")], bg=(240, 230, 200), size=0.5)
        else:
            cam = Cam((1.4, 3.4, -6.0), (0, 2.8, 1.5), fov=52)
            R = R3(cam)
            city_ground(R); skyline(R)
            house(R, 0, 6.5, t, night=True, flag_on=False)
            avatar(R, (1.6, 0, 1.0), -0.3, expr="smile", arms=((1.2, 0.2), (0, 0)), **FRIEND)
            R.box((0.6, 3.0, 0.1), (1.6, 1.6, 1.4), (40, 170, 90))
            R.text3d((0.6, 3.0, -0.65), T("FOOD"), 0.45, (255, 255, 255), layer="items", bias=-0.2)
            avatar(R, (-1.6, 0, 1.6), 0.3, expr="grin", **HERO_SUIT)
        R.flush(p)
        return {}
    if t < S[3] - 0.05:
        lt = t - S[2]
        cam = Cam((-6, 3.0, -9.5), (0, 2.6, 1.0), fov=54)
        R = R3(cam)
        city_ground(R); skyline(R)
        car(R, 1.5, 1.5, yaw=0.55)
        avatar(R, (-2.0, 0, -0.5), 0.3, expr="grin", arms=((0, 0), (0.4, -0.2)), **HERO_SUIT)
        R.box((-0.9, 1.6, -0.8), (1.0, 1.0, 0.8), (40, 170, 90))
        R.flush(p)
        return dict(z=1 + 0.25 * ease(lt / 1.0), cx=540, cy=1000)
    lt = t - S[3]
    cam = Cam((0.0, 4.9, -6.4), (0, 4.4, 1.0), fov=52)
    R = R3(cam)
    city_ground(R); skyline(R)
    for i, x in enumerate((-4.6, -2.4, 2.6, 4.8)):
        avatar(R, (x, 0, 6.5 + (i % 2)), yaw_to(-x, -6) * 0.6, expr="o", arms=((0, 0), (2.4, -0.3)), hold="phone",
               **s3d.folk(i))
    avatar(R, (-1.45, 0, 1.0), 0.35, expr="flat", arms=((0, 0), (1.9, -0.35)), hold="phone", **HERO_SUIT)
    A = avatar(R, (1.45, 0, 1.0), -0.35, expr="o", brow="sad", arms=((math.pi * 0.8, 0.3), (math.pi * 0.8, -0.3)), **FRIEND)
    R.flush(p)
    bubble(p, 540, 430, T("BRO, HOW DO YOU STILL HAVE MONEY?!"), 52, tail=(0, 1), maxw=760, scale=pop(t, S[3] - 0.05))
    if t > E[3] - 0.4:
        sirens(p, t, 45)
    return {}


def w6(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    night(p)
    if t < S[1] - 0.1:
        half = S[0] + (E[0] - S[0]) * 0.5
        if t < half:
            cam = Cam((lerp(-4, 2, t / half), 4.0, -16), (0, 7.0, 6), fov=56)
        else:
            cam = Cam((1.5, 4.6, -7.0), (0, 4.0, 1.5), fov=52)
        R = R3(cam)
        city_ground(R); skyline(R, 44)
        house(R, 0, 9.0, t, night=True, flag_on=False)
        heli(R, -4 + math.sin(t) * 0.5, 13.5, 6.5, t, yaw=0.4)
        heli(R, 5.5 + math.cos(t) * 0.4, 15.5, 9.5, t + 1, yaw=-0.5)
        car(R, -6.5, 1.5, yaw=0.9, police=True, t=t)
        car(R, 6.5, 2.5, yaw=-0.9, police=True, t=t + 0.3)
        if t >= half:
            avatar(R, (0, 0, 1.5), 0.0, expr="frown", brow="sad", walk=t * 5, arms=((0.5, 0.4), (0.5, -0.4)), **HERO_JAIL)
            avatar(R, (-2.4, 0, 1.8), 0.0, walk=t * 5 + 1, arms=((0.9, 0.2), (1.2, -0.6)), **SWAT)
            avatar(R, (2.4, 0, 1.8), 0.0, walk=t * 5 + 2, arms=((1.2, 0.6), (0.9, -0.2)), **SWAT)
        R.flush(p)
        sirens(p, t, 30)
        return {}
    cam = Cam((0.6, 4.6, -9.0), (0, 4.0, 2.0), fov=54)
    R = R3(cam)
    city_ground(R); skyline(R)
    avatar(R, (0, 0, 1.5), 0.0, expr="frown", brow="sad", arms=((0.5, 0.4), (0.5, -0.4)), **HERO_JAIL)
    avatar(R, (-2.5, 0, 2.0), 0.15, **SWAT); avatar(R, (2.5, 0, 2.0), -0.15, **SWAT)
    car(R, 6.0, 5.0, yaw=-0.6, police=True, t=t)
    R.flush(p)
    sirens(p, t, 18)
    news(p, t)
    return {}


def interrogation(R):
    ENV["fog"] = None; ENV["amb"] = 0.38
    ground(R, (55, 55, 62)); wall(R, 4.0, (70, 72, 82))
    R.box((0, 1.6, 1.0), (4.6, 0.25, 2.6), (90, 90, 98))
    R.box((0, 0.8, 1.0), (0.4, 1.6, 0.4), (60, 60, 66))
    R.box((0, 9.0, 1.0), (0.1, 3.0, 0.1), (30, 30, 30))
    R.box((0, 7.4, 1.0), (1.4, 0.5, 1.4), (40, 40, 44))


def w7(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    sky(p, (12, 12, 16), (12, 12, 16))
    if t < S[1] - 0.1:
        cam = Cam((-0.6, 5.6, -4.4), (0.5, 4.6, 2.2), fov=50)
        R = R3(cam)
        interrogation(R)
        avatar(R, (0.6, 0, 2.6), 0.15, expr="talk", mouth_t=t, arms=((0.9, 0.3), (1.0, -0.3)), **SWAT)
        R.flush(p)
        p.circ(540, 380, 600, (255, 240, 200, 18))
        bubble(p, 540, 420, T("WHO SOLD YOU THIS WATCH?!"), 58, tail=(0, 1), maxw=760, scale=pop(t, S[0]))
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        cam = Cam((1.8, 5.4, -4.6 + lt * 0.15), (0, 4.2, 3.0), fov=50)
        R = R3(cam)
        interrogation(R)
        avatar(R, (-0.4, 0, -0.9), math.pi, shadow=False, **SWAT)
        R.box((0.6, 1.78, 0.9), (0.6, 0.05, 1.0), (20, 20, 24))
        R.quad([(0.35, 1.81, 0.5), (0.35, 1.81, 1.3), (0.85, 1.81, 1.3), (0.85, 1.81, 0.5)], (250, 250, 252),
               n=np.array([0, 1.0, 0]), bias=-0.1, outline=False)
        A = avatar(R, (0, 0, 3.0), 0.0, expr="frown", brow="sad", arms=((1.2, 0.2), (1.2, -0.2)), **HERO_JAIL)
        R.flush(p)
        return {}
    lt = t - S[2]
    if lt < 1.6:
        cam = Cam((-0.6, 5.6, -4.4), (0.5, 4.6, 2.2), fov=50)
        R = R3(cam)
        interrogation(R)
        avatar(R, (0.6, 0, 2.6), 0.15, expr="talk", mouth_t=t, arms=((0, 0), (1.9, -0.4)), hold="phone", **SWAT)
        R.flush(p)
        bubble(p, 540, 420, T("WAIT… SHOW ME THEIR INSTAGRAM."), 54, tail=(0, 1), maxw=760, scale=pop(t, S[2]))
        return {}
    cam = Cam((0.0, 7.0, -7.5), (0, 4.0, 2.5), fov=54)
    R = R3(cam)
    interrogation(R)
    for i, (x, z, yw) in enumerate(((-1.6, 2.4, -0.5), (0, 3.2, 0), (1.6, 2.4, 0.5), (-2.6, 1.0, -1.1), (2.6, 1.0, 1.1))):
        avatar(R, (x, 0, z), math.pi + yw if i > 2 else yw, expr="o", arms=((0, 0), (1.7, -0.2)) if i == 1 else None,
               hold="phone" if i == 1 else None, **SWAT)
    R.flush(p)
    phone_ui(p, 540, 1000, 0.42 + 0.02 * lt, scroll=lt * 0.4)
    return {}


def flag(R, x, z, t):
    R.box((x, 4.5, z), (0.18, 9, 0.18), (200, 200, 210))
    for k in range(7):
        y = 8.6 - k * 0.32
        c = (190, 30, 40) if k % 2 == 0 else (245, 245, 245)
        R.quad([(x, y, z), (x + 3.2, y + math.sin(t * 3 + k) * 0.05, z + math.sin(t * 4) * 0.2),
                (x + 3.2, y - 0.32 + math.sin(t * 3 + k) * 0.05, z + math.sin(t * 4) * 0.2), (x, y - 0.32, z)],
               c, n=np.array([0, 0, -1.0]), cull=False, outline=False)
    R.quad([(x, 8.6, z - 0.01), (x + 1.3, 8.6, z - 0.01), (x + 1.3, 7.3, z - 0.01), (x, 7.3, z - 0.01)], (30, 40, 110),
           n=np.array([0, 0, -1.0]), cull=False, outline=False, bias=-0.05)


def plaza(R, t, pres_x=None, pres_arms=None, pres_expr="flat", hero=True):
    city_ground(R); skyline(R, 40)
    R.box((0, 0.75, 6), (16, 1.5, 6), (60, 55, 70))
    flag(R, -7, 7.5, t); flag(R, 4.5, 7.5, t)
    R.box((1.5, 2.9, 5.0), (2.4, 2.8, 1.4), (35, 30, 30))
    R.box((1.5, 4.4, 5.0), (2.8, 0.2, 1.7), (50, 45, 45))
    if hero:
        avatar(R, (-3.2, 1.5, 6.4), 0.1, expr="frown", brow="sad", arms=((0.5, 0.4), (0.5, -0.4)), **HERO_JAIL)
        avatar(R, (-5.2, 1.5, 6.8), 0.1, **SWAT)
    P = None
    if pres_x is not None:
        P = avatar(R, (pres_x, 1.5, 6.3), 0.0 if abs(pres_x - 1.5) < 0.6 else yaw_to(-1, 0) * 0.8,
                   walk=t * 6 if abs(pres_x - 1.5) > 0.6 else None, expr=pres_expr, arms=pres_arms, mouth_t=t, **PRES)
    return P


def crowd_back(R, t, n=11, z=-2.0):
    for i in range(n):
        x = -10 + i * 2.0
        avatar(R, (x, abs(math.sin(t * 3 + i)) * 0.08, z - (i % 3) * 1.3), math.pi, **s3d.folk(i))


def w8(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    night(p)
    if t < S[1] - 0.1:
        v = t / S[1]
        cam = Cam((lerp(-5, 3, v), 9.5, -20), (0, 4.0, 5), fov=56)
        R = R3(cam)
        plaza(R, t)
        crowd_back(R, t, 13)
        crowd_back(R, t, 13, z=-6.0)
        R.flush(p)
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        px = lerp(9, 1.5, ease(lt / 2.2))
        cam = Cam((-3.2, 7.4, -4.0), (px * 0.7, 5.4, 6.3), fov=52)
        R = R3(cam)
        plaza(R, t, px, hero=False)
        avatar(R, (-1.4, 1.5, 2.4), math.pi + 0.35, **HERO_JAIL)
        R.flush(p)
        return {}
    if t < S[3] - 0.1:
        cam = Cam((-2.8, 7.4, -3.4), (1.5, 6.0, 6.3), fov=50)
        R = R3(cam)
        plaza(R, t, 1.5, ((math.pi * 0.9, 0.3), (0, 0)), "talk", hero=False)
        avatar(R, (-1.4, 1.5, 2.4), math.pi + 0.35, **HERO_JAIL)
        R.flush(p)
        bubble(p, 540, 420, T("STOP EVERYTHING!"), 72, tail=(0, 1), scale=pop(t, S[2]))
        return {}
    lt = t - S[3]
    if lt > 1.3:
        sky(p, (14, 12, 22), (40, 30, 60)); ENV["fog"] = None; ENV["amb"] = 0.55
        cam = Cam((0, 0, -9), (0, 0, 0), fov=50)
        R = R3(cam)
        big_watch(R, (0, 0, 0), t, 1.0, gold=True)
        R.flush(p)
        for k in range(4):
            a = t * 1.5 + k * 1.6
            sparkle(p, 540 + math.cos(a) * 300, 900 + math.sin(a) * 380, 18 + 8 * math.sin(t * 6 + k))
        return dict(z=1 + (lt - 1.3) * 0.12)
    cam = Cam((1.0, 9.5, 0.5), (1.2, 5.2, 6.3), fov=50)
    R = R3(cam)
    P = plaza(R, t, 1.5, ((1.8, 0.55), (0, 0)), "flat", hero=False)
    R.flush(p)
    wp = cam.proj(P["wrist_w"])
    u = ease(lt / max(0.5, sc["dur"] - S[3]))
    return dict(z=1 + 1.6 * u, cx=wp[0] if wp else 540, cy=wp[1] if wp else 960)


def w9(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    end_t = E[-1] + 0.5
    if t >= end_t:
        lt = t - end_t
        p.img.paste(gradient(("endc",), (8, 6, 14), (26, 16, 40)))
        s_ = pop(lt, 0.0, 0.4)
        crown2d(p, 540, 520, 90 * s_)
        p.text(540, 720, "layl.drop", 110 * s_, GOLD)
        p.text(540, 830, T("Your style. Your budget. Your choice."), 40 * pop(lt, 0.3), (230, 230, 235))
        q = pop(lt, 0.9, 0.4)
        p.text(540, 1080, T("IMAGINE GOING BROKE"), T_SZ("IMAGINE GOING BROKE", 64) * q, (255, 255, 255), stroke=5)
        p.text(540, 1170, T("JUST TO CHECK THE TIME 💀"), T_SZ("JUST TO CHECK THE TIME 💀", 58) * q, (255, 255, 255), stroke=5)
        p.text(540, 1330, "@layl.drop", 52 * pop(lt, 1.5, 0.4), GOLD)
        return dict(no_caps=True, no_grade=True)
    night(p)
    if t < S[1] - 0.1:
        cam = Cam((2.0, 6.4, -1.6), (1.5, 6.0, 6.3), fov=50)
        R = R3(cam)
        plaza(R, t, 1.5, ((math.pi * 0.85, 0.4), (0, 0)), "grin", hero=False)
        R.flush(p)
        bubble(p, 540, 400, T("I GOT MINE FROM LAYL.DROP TOO!"), 58, tail=(0, 1), maxw=760, scale=pop(t, S[0]))
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        cam = Cam((lerp(-2, 2, lt / 3), 5.4, -9.0), (0, 4.6, 6), fov=54)
        R = R3(cam)
        plaza(R, t, None, hero=False)
        for i, x in enumerate((-5.4, -3.2, -1.0, 1.2, 3.4, 5.6)):
            avatar(R, (x, 1.5, 6.6 - (i % 2) * 0.6), 0.0, expr="grin", arms=((math.pi * 0.85, 0.3), (0, 0)),
                   **SUIT(i + 1, watch="gold" if i % 2 else "silver"))
        R.flush(p)
        return {}
    lt = t - S[2]
    cam = Cam((0.6, 6.0, -11.0), (0, 4.4, 2), fov=56)
    R = R3(cam)
    city_ground(R); skyline(R)
    for i in range(9):
        x = -8 + i * 2.0
        z = 1.0 + (i % 3) * 1.2
        jump = abs(math.sin(t * 6 + i)) * 0.7
        avatar(R, (x, jump, z), math.sin(i) * 0.3, expr="grin", arms=((math.pi * 0.9, 0.3), (math.pi * 0.9, -0.3)),
               **s3d.folk(i, watch="silver" if i % 2 else "gold"))
        if i in (1, 4, 7):
            sign(R, (x, 7.6 + jump, z - 0.4), 3.0, 1.4, [T("NO MORE"), T("BROLEX LAW!")], size=0.34)
    if t > S[3]:
        for i, x in enumerate((-3.0, 3.0)):
            R.box((x + 1.1, 2.2, -1.2), (1.0, 1.4, 0.8), (200, 160, 110))
            R.box((x + 1.1, 3.0, -1.2), (0.6, 0.3, 0.5), (90, 170, 80))
    R.flush(p)
    for k in range(40):
        r = random.Random(k)
        cx = r.random() * 1080 + math.sin(t * 2 + k) * 30
        cy = (r.random() * 1920 + lt * 380 * (0.6 + r.random())) % 1920
        p.rect(cx, cy, cx + 14, cy + 22, [(255, 214, 10), (255, 255, 255), (230, 60, 90), (90, 160, 255)][k % 4])
    return {}


sa.SCENE_FUNCS[:] = [w1, w2, w3, w4, w5, w6, w7, w8, w9]


# ───────────────────────────── audio: voices + SFX, no music ─────────────────────────────
def sfx_siren(buf, t0, t1, gain=0.12):
    t = t0
    hi = True
    while t < t1:
        d = 0.5
        tt = np.arange(int(d * sa.SR)) / sa.SR
        f = 960 if hi else 720
        s_ = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sin(2 * np.pi * f * tt) * 0.5
        sa.add(buf, t, s_ * np.minimum(1, tt / 0.02), gain)
        hi = not hi; t += d


def sfx_heli(buf, t0, t1, gain=0.35):
    t = t0
    while t < t1:
        sa.add(buf, t, sa.kick(0.07) * 0.6 + sa.noise(0.07, 60, int(t * 100)) * 0.4, gain)
        t += 1 / 11


def sfx_crowd(buf, t0, t1, gain=0.2, cheer=False):
    n = sa.noise(t1 - t0, 0, 31)
    n = np.convolve(n, np.ones(40) / 40, "same")
    tt = np.arange(len(n)) / sa.SR
    env = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt) * np.sin(2 * np.pi * 1.3 * tt)
    if cheer:
        env = env * np.minimum(1, tt / 0.6) * 1.8
    sa.add(buf, t0, n * env * 4, gain)


def build_audio_nomusic(scenes, clips, total):
    n = int((total + 1) * sa.SR)
    voice = np.zeros(n, np.float32); sfx = np.zeros(n, np.float32)
    for t, a in clips:
        sa.add(voice, t, a)
    T = lambda i: scenes[i]["t0"]
    S = lambda i, k: scenes[i]["t0"] + scenes[i]["starts"][k]
    E = lambda i, k: scenes[i]["t0"] + scenes[i]["ends"][k]
    for i in range(1, len(scenes)):
        sa.sfx_whoosh(sfx, T(i), 0.18)
    sa.sfx_thud(sfx, S(0, 1) - 0.1, 0.5)                      # cell door
    sa.sfx_whoosh(sfx, S(0, 2), 0.3)                          # zoom on wrist
    sa.sfx_ding(sfx, S(1, 0) + (E(1, 0) - S(1, 0)) / 2, 0.25)  # ka-ching loan
    sa.sfx_ding(sfx, S(2, 2) + 1.0, 0.3)                      # notification
    sa.sfx_thud(sfx, S(3, 1) + 0.2, 0.45)                     # parcel lands
    sa.sfx_sparkle(sfx, S(3, 2), 0.25)                        # watch reveal
    sa.sfx_ding(sfx, S(4, 1), 0.15)
    sfx_siren(sfx, E(4, 3) - 0.4, T(6), 0.08)
    sfx_heli(sfx, T(5), T(6), 0.25)
    sa.sfx_thud(sfx, S(6, 0), 0.6)                            # table slam
    sfx_crowd(sfx, T(7), S(7, 2), 0.12)
    sa.sfx_scratch(sfx, S(7, 2) - 0.1, 0.4)                   # everything stops
    sa.sfx_whoosh(sfx, S(7, 3), 0.3)
    sfx_crowd(sfx, S(8, 2), E(8, 3) + 0.3, 0.16, cheer=True)
    sa.sfx_boom(sfx, E(8, 3) + 0.5, 0.8)
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    duck = 1.0 - 0.5 * np.clip(env * 12, 0, 1)
    mix = voice + sfx * 0.8 * duck
    end = int(total * sa.SR)
    mix = mix[:end]
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.89
    path = f"{sa.BUILD}/mix_watch.wav"
    import wave
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sa.SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return path


sa.build_audio = build_audio_nomusic

if __name__ == "__main__":
    if "--out" not in sys.argv:
        sys.argv += ["--out", os.path.join(sa.HERE, "in_this_town_watch.mp4")]
    sa.main()
