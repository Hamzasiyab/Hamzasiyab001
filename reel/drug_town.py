#!/usr/bin/env python3
"""
"IN THIS TOWN 💀" — dark comedy / cautionary story (~1:30).

Everybody in town is "involved" except the narrator; he resists, ends up isolated,
finally gives in, and years later barely recognises himself. Following the brief, NO
substances or drug use are shown — only suspicious behaviour (red eyes, closed doors,
people turning away), empty rooms and time jumps.

Voices + light ambience/SFX only, no music (music is added in the edit).

Usage:  python3 drug_town.py [--still SECONDS ...] [--out file.mp4]
"""
import math, os, random, sys
import numpy as np
from PIL import Image

import straight_alliance as sa
import straight_alliance_3d as s3d
import watch_town as wt
from straight_alliance_3d import Cam, R3, ENV, avatar, ry, rx, rz, yaw_to, ground, strip, wall, wall_quad, house, tree, sky, X
from straight_alliance import clamp, ease, lerp, pop, bubble, gradient
from watch_town import city_ground, skyline, sign

# ───────────────────────────── voices & script ─────────────────────────────
sa.KVOICES.update({
    "narr": ([("am_michael", 0.55), ("am_onyx", 0.45)], 1.04),
    "friend": ([("am_puck", 1.0)], 1.1),
    "hero": ([("am_echo", 1.0)], 1.0),
})
sa.SCENES = [
    dict(min=8, lines=[
        ("narr", "In this town, everybody was consuming drugs, except me.", None, 0.3),
        ("narr", "My father, my mother, my little brother.", "My father, my mother, my little brother…", 0.25),
        ("narr", "Even my dog was acting suspicious.", "…even my dog was acting suspicious.", 0.2)]),
    dict(min=11, lines=[
        ("narr", "Every morning, I walked to school, and saw the same thing.", "Every morning, I walked to school and saw the same thing.", 0.35),
        ("narr", "My teacher,", None, 0.3),
        ("narr", "the principal,", "the principal…", 0.15),
        ("narr", "and even the school nurse, were all involved.", "and even the school nurse were all involved.", 0.15)]),
    dict(min=10, lines=[
        ("narr", "I tried the police. No help.", None, 0.3),
        ("narr", "I went to the mayor. No help.", None, 0.25),
        ("narr", "Even the priest was involved.", None, 0.25),
        ("narr", "I was completely alone.", None, 0.4)]),
    dict(min=11, lines=[
        ("narr", "Every single day, people invited me to join them.", None, 0.3),
        ("friend", "Come on, just join us!", None, 0.3),
        ("hero", "No. I'm good.", None, 0.3),
        ("narr", "I always said no. Months passed, and nothing changed.", None, 0.35)]),
    dict(min=11, lines=[
        ("narr", "I lost my friends.", None, 0.3),
        ("narr", "My family stopped talking to me.", None, 0.3),
        ("narr", "One night, I watched the entire town celebrating outside my window.", None, 0.3),
        ("narr", "Everybody was together. Except me.", "Everybody was together… except me.", 0.3)]),
    dict(min=10, lines=[
        ("narr", "I was tired of being different. Tired of being alone.", None, 0.4),
        ("narr", "And then, I made the worst decision of my life.", "And then… I made the worst decision of my life.", 0.5),
        ("narr", "I finally tried it.", None, 0.7)]),
    dict(min=11, lines=[
        ("narr", "At first, I thought nothing would happen.", None, 0.6),
        ("narr", "But soon, days turned into weeks. Weeks turned into months.", None, 0.3),
        ("narr", "I stopped going to school. I stopped seeing my family.", None, 0.3)]),
    dict(min=10, lines=[
        ("narr", "Years later, I looked in the mirror.", None, 0.4),
        ("narr", "I barely recognized the person looking back at me.", None, 0.5),
        ("narr", "I had become exactly what I once hated.", None, 0.5)]),
    dict(min=8, tail=4.2, lines=[
        ("narr", "And the worst part?", None, 0.4),
        ("narr", "The town had moved on. Everybody was happy.", None, 0.35),
        ("narr", "But I hadn't.", None, 0.6)]),
]
wt.HL = []  # plain white captions, like the storyboard
for k in ("friend", "hero"):
    sa.CAP_COLOR[k] = (255, 255, 255)


# ───────────────────────────── grading: gets darker as the story goes ─────────────────────────────
_base_grade = wt.grade


def grade(frame, sc, t, cam):
    if cam.get("no_grade"):
        return frame
    f = _base_grade(frame, sc, t, cam)
    dark = cam.get("dark", [0.0, 0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.1, 0.05][sc["idx"]])
    if cam.get("fade"):
        dark = max(dark, cam["fade"])
    if dark > 0:
        a = np.asarray(f).astype(np.float32)
        lum = a.mean(axis=2, keepdims=True)
        a = (lum + (a - lum) * (1 - dark * 0.8)) * (1 - dark)
        f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return f


sa.STYLE["post"] = grade

# ───────────────────────────── cast ─────────────────────────────
SK = (255, 214, 170)
HERO = dict(skin=SK, shirt=(28, 28, 34), pants=(24, 24, 30), hair=(20, 18, 22), style="messy", shoes=(30, 30, 34))
HERO_LOST = dict(HERO, red_eyes=True, eye_bags=True, shirt=(35, 33, 40))
HERO_OLD = dict(HERO_LOST, stubble=True, hair=(30, 28, 30))
DAD = dict(skin=(240, 190, 145), shirt=(30, 30, 36), pants=(30, 30, 36), hair=(25, 20, 18), style="messy", red_eyes=True)
MOM = dict(skin=SK, shirt=(235, 230, 225), pants=(40, 40, 50), hair=(25, 18, 15), style="long", red_eyes=True)
BRO = dict(skin=SK, shirt=(230, 230, 235), pants=(50, 50, 60), hair=(70, 45, 25), style="messy", red_eyes=True)
TEACH = dict(skin=(240, 190, 145), shirt=(40, 40, 46), pants=(35, 35, 40), hair=(30, 25, 22), style="messy", red_eyes=True)
PRINC = dict(skin=(250, 220, 190), shirt=(22, 22, 28), pants=(20, 20, 24), hair=(25, 22, 22), style="side", shades=True,
             tie=(25, 25, 30))
NURSE = dict(skin=SK, shirt=(245, 245, 245), pants=(240, 240, 240), hair=(40, 28, 20), style="long", hat="nurse",
             red_eyes=True)
COP = dict(skin=(220, 170, 125), shirt=(25, 30, 55), pants=(25, 30, 55), hair=(20, 20, 20), style="bald", hat="police",
           red_eyes=True, shoes=(20, 20, 22))
MAYOR = dict(skin=(240, 188, 140), shirt=(28, 28, 34), pants=(25, 25, 30), hair=(30, 25, 25), style="messy",
             sash="MAYOR", red_eyes=True)
PRIEST = dict(skin=(250, 220, 190), shirt=(18, 18, 22), pants=(18, 18, 22), hair=(15, 15, 18), style="short",
              priest=True, red_eyes=True)
FRIEND = dict(skin=SK, shirt=(30, 30, 36), pants=(28, 28, 34), hair=(60, 40, 25), style="messy", red_eyes=True)


def kid(i, **k):
    d = dict(s3d.folk(i)); d.update(red_eyes=True, style=["messy", "short", "long", "messy"][i % 4]); d.update(k)
    return d


def dog(R, x, z, yaw, t, red=True):
    M = ry(yaw); T = np.array([x, 0, z], float)
    fur, cream = (215, 150, 80), (250, 235, 210)
    R.box((0, 1.4, 0.3), (1.5, 1.2, 2.4), fur, M, T)
    for sx in (-0.45, 0.45):
        for sz in (-0.6, 1.2):
            R.box((sx, 0.45, sz), (0.4, 0.9, 0.4), fur, M, T)
    R.box((0, 2.6, -1.0), (1.5, 1.3, 1.3), fur, M, T)
    R.box((0, 2.3, -1.85), (0.8, 0.6, 0.6), cream, M, T)
    R.box((0, 2.5, -2.17), (0.3, 0.2, 0.06), (30, 25, 25), M, T, bias=-0.05)
    for sx in (-0.45, 0.45):
        R.box((sx, 3.45, -0.9), (0.4, 0.5, 0.3), fur, M, T)
    R.box((0, 2.1, 1.6), (0.3, 0.3, 0.8), cream, M @ rx(-0.8), T)
    for sx in (-0.38, 0.38):
        c = (220, 30, 40) if red else (30, 25, 25)
        R.box((sx, 2.85, -1.66), (0.26, 0.2, 0.04), (255, 235, 235) if red else (30, 25, 25), M, T, bias=-0.05, outline=False)
        R.box((sx, 2.85, -1.69), (0.14, 0.14, 0.04), c, M, T, bias=-0.08, outline=False)
        R.box((sx, 2.7, -1.66), (0.3, 0.06, 0.04), (120, 80, 60), M, T, bias=-0.06, outline=False)


# ───────────────────────────── sets ─────────────────────────────
def dusk(p, dark=0.0):
    top = tuple(int(v * (1 - dark)) for v in (40, 35, 75))
    bot = tuple(int(v * (1 - dark)) for v in (235, 140, 120))
    sky(p, top, bot)
    ENV["fog"] = ((120, 80, 110), 20, 110); ENV["amb"] = 0.5


def suburb(R, t, lit=True):
    ground(R, (80, 110, 70))
    strip(R, -80, 80, -3, 4, (100, 98, 105))
    strip(R, -80, 80, -14, -3, (55, 55, 62))
    cols = [((210, 200, 190), (90, 60, 60)), ((190, 205, 220), (60, 70, 100)), ((225, 215, 180), (110, 80, 50))]
    for i, hx in enumerate(range(-30, 31, 7)):
        c, r = cols[i % 3]
        house(R, hx, 9.5, t, w=5.6, h=4.6, col=c, roof=r, night=lit, flag_on=False)
    for i, hx in enumerate(range(-33, 34, 7)):
        tree(R, hx + 0.5, 15, 1.1)


def water_tower(R, x, z):
    for sx in (-1.5, 1.5):
        for sz in (-1.5, 1.5):
            R.box((x + sx, 6, z + sz), (0.3, 12, 0.3), (110, 110, 120))
    R.box((x, 14, z), (5, 4, 5), (160, 160, 170))
    R.box((x, 16.4, z), (3.5, 0.8, 3.5), (140, 140, 150))


def interior(R, wallc=(95, 85, 90), floorc=(90, 70, 55), back=6.0, amb=0.42):
    ENV["fog"] = None; ENV["amb"] = min(0.62, amb + 0.14)
    ground(R, floorc)
    for k in range(-10, 10):
        strip(R, -40, 40, k * 1.4, k * 1.4 + 0.05, tuple(int(v * 0.85) for v in floorc), 0.01)
    wall(R, back, wallc)


def window(R, x, y, z, w, h, inner=(40, 50, 90), lights=None, t=0.0):
    wall_quad(R, x - w / 2 - 0.2, x + w / 2 + 0.2, y - h / 2 - 0.2, y + h / 2 + 0.2, z - 0.02, (230, 230, 230))
    wall_quad(R, x - w / 2, x + w / 2, y - h / 2, y + h / 2, z - 0.04, inner, outline=False)
    if lights:
        for k in range(14):
            r = random.Random(k)
            on = (math.sin(t * (3 + k % 4) + k) > -0.2)
            if on:
                c = [(255, 60, 200), (80, 120, 255), (160, 70, 255), (255, 200, 80)][k % 4]
                px, py = x - w / 2 + r.random() * w, y - h / 2 + r.random() * h * 0.8
                R.quad([(px, py, z - 0.06), (px, py + 0.25, z - 0.06), (px + 0.25, py + 0.25, z - 0.06), (px + 0.25, py, z - 0.06)],
                       c, n=np.array([0, 0, -1.0]), decal=True, outline=False)
    wall_quad(R, x - 0.06, x + 0.06, y - h / 2, y + h / 2, z - 0.07, (230, 230, 230), outline=False)


def door(R, hinge_x, z, ang, col=(110, 75, 50), h=4.2, w=2.0, label=None):
    M = ry(ang)
    R.box((w / 2, h / 2, 0), (w, h, 0.18), col, M, (hinge_x, 0, z - 0.1))
    R.box((w * 0.85, h * 0.47, -0.12), (0.15, 0.15, 0.12), (220, 200, 120), M, (hinge_x, 0, z - 0.1))


def table(R, x, z, w=6.0, d=2.6, col=(95, 65, 45)):
    R.box((x, 1.6, z), (w, 0.25, d), col)
    for sx in (-w / 2 + 0.3, w / 2 - 0.3):
        for sz in (-d / 2 + 0.3, d / 2 - 0.3):
            R.box((x + sx, 0.8, z + sz), (0.25, 1.6, 0.25), tuple(int(v * 0.8) for v in col))


def chair(R, x, z):
    R.box((x, 1.0, z), (1.8, 0.2, 1.8), (80, 55, 40))
    R.box((x, 2.2, z + 0.85), (1.8, 2.4, 0.2), (80, 55, 40))


def bed(R, x, z):
    R.box((x, 0.6, z), (3.6, 1.2, 6.0), (60, 50, 70))
    R.box((x, 1.3, z), (3.5, 0.3, 5.9), (90, 90, 130))
    R.box((x, 1.6, z + 2.4), (2.4, 0.4, 0.9), (220, 220, 230))
    R.box((x, 2.0, z + 3.0), (3.6, 2.4, 0.3), (50, 40, 55))


# ───────────────────────────── 2D overlays ─────────────────────────────
def calendar(p, t, n_x, flips=0.0, label="MONTHS"):
    cx, cy = 540, 820
    p.rect(cx - 330, cy - 420, cx + 330, cy + 420, (245, 240, 230), r=12)
    p.rect(cx - 330, cy - 420, cx + 330, cy - 280, (40, 40, 50), r=12)
    p.text(cx, cy - 350, label, 64, (240, 240, 240))
    for k in range(2):
        p.circ(cx - 180 + k * 360, cy - 430, 18, (120, 120, 130))
    for i in range(28):
        gx = cx - 270 + (i % 7) * 90
        gy = cy - 220 + (i // 7) * 150
        p.rect(gx - 38, gy - 50, gx + 38, gy + 50, (215, 208, 192), outline=(150, 145, 135), w=3)
        p.text(gx - 20, gy - 32, str(i + 1), 18, (90, 85, 80))
        if i < n_x:
            p.line([(gx - 28, gy - 38), (gx + 28, gy + 38)], (220, 30, 40), 8)
            p.line([(gx + 28, gy - 38), (gx - 28, gy + 38)], (220, 30, 40), 8)
    if flips > 0 and (flips % 1) < 0.25:
        u = (flips % 1) / 0.25
        p.poly([(cx - 330, cy - 280), (cx + 330, cy - 280), (cx + 330, cy - 280 + 700 * (1 - u)),
                (cx - 330, cy - 280 + 700 * (1 - u) - 60)], (250, 248, 240, 230))


def clock(p, t, spin):
    cx, cy, R_ = 540, 860, 330
    p.circ(cx, cy, R_ + 24, (30, 30, 36)); p.circ(cx, cy, R_, (240, 238, 230))
    for k in range(12):
        a = k * math.pi / 6
        p.line([(cx + math.sin(a) * (R_ - 50), cy - math.cos(a) * (R_ - 50)), (cx + math.sin(a) * (R_ - 15), cy - math.cos(a) * (R_ - 15))],
               (30, 30, 36), 10)
    am = spin * 2 * math.pi; ah = am / 12
    p.line([(cx, cy), (cx + math.sin(ah) * 180, cy - math.cos(ah) * 180)], (30, 30, 36), 18)
    p.line([(cx, cy), (cx + math.sin(am) * 270, cy - math.cos(am) * 270)], (30, 30, 36), 10)
    p.circ(cx, cy, 20, (200, 30, 40))


def phone_msgs(p, t, n):
    cx, cy, w, h = 540, 900, 640, 1180
    p.rect(cx - w / 2 - 18, cy - h / 2 - 18, cx + w / 2 + 18, cy + h / 2 + 18, (15, 15, 18), r=70)
    p.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, (245, 245, 248), r=55)
    p.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 150, (230, 230, 235), r=55)
    p.circ(cx, cy - h / 2 + 70, 34, (150, 150, 170)); p.text(cx, cy - h / 2 + 125, "Family ❤", 30, (30, 30, 35))
    msgs = ["Mom: Where are you?", "Dad: Please call us.", "Mom: We miss you.", "Missed call (4)", "Bro: come home pls",
            "Mom: Are you okay?"]
    y = cy - h / 2 + 220
    for i, m in enumerate(msgs[:n]):
        tw = sa.measure(m, 30) + 50
        p.rect(cx - w / 2 + 30, y - 38, cx - w / 2 + 30 + tw, y + 38, (225, 225, 232) if "Missed" not in m else (255, 225, 225), r=30)
        p.text(cx - w / 2 + 30 + tw / 2, y, m, 30, (30, 30, 35) if "Missed" not in m else (200, 30, 40))
        y += 105
    if n:
        p.text(cx, cy + h / 2 - 60, "Seen ✗   Unread", 26, (150, 150, 160))


def mirror_frame(p, crack=False):
    p.rect(0, 0, 1080, 1920, (20, 20, 26, 0))
    for (a, b, c, d) in ((0, 0, 1080, 110), (0, 1810, 1080, 1920), (0, 0, 90, 1920), (990, 0, 1080, 1920)):
        p.rect(a, b, c, d, (120, 95, 60))
    p.rect(90, 110, 990, 1810, None, outline=(200, 170, 110), w=10)
    p.rect(90, 110, 990, 1810, (200, 220, 255, 22))
    p.line([(160, 300), (420, 140)], (255, 255, 255, 60), 22)
    if crack:
        pts = [(700, 300), (640, 520), (720, 700), (650, 900)]
        p.line(pts, (240, 240, 250, 140), 4)


# ───────────────────────────── scenes ─────────────────────────────
def d1(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        dusk(p)
        v = t / S[1]
        cam = Cam((lerp(-10, -4, v), lerp(30, 24, v), -30), (0, 2, 20), fov=58)
        R = R3(cam)
        ground(R, (75, 100, 65))
        for gx in range(-40, 41, 8):
            strip(R, gx, gx + 1.4, -20, 90, (60, 60, 68), 0.02)
        for gz in range(-10, 90, 14):
            strip(R, -60, 60, gz, gz + 1.4, (60, 60, 68), 0.02)
        rng = random.Random(3)
        for i, gx in enumerate(range(-36, 37, 8)):
            for j, gz in enumerate(range(-4, 86, 14)):
                c = [(210, 200, 190), (190, 205, 220), (225, 215, 180)][(i + j) % 3]
                R.box((gx + 4.5, 1.8, gz + 6), (4.5, 3.6, 4.5), c)
                R.quad([(gx + 2.1, 3.6, gz + 3.6), (gx + 6.9, 3.6, gz + 3.6), (gx + 4.5, 5.2, gz + 6)], (90, 60, 60), ref=(gx + 4.5, 2, gz + 6))
                if rng.random() < 0.6:
                    R.box((gx + 4.5, 1.8, gz + 3.7), (1.0, 0.9, 0.05), (255, 210, 120), bias=-0.05, outline=False)
        water_tower(R, 10, 30)
        R.flush(p)
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        sky(p, (35, 30, 40), (35, 30, 40))
        cam = Cam((lerp(-1.5, 1.5, lt / 2.5), 5.0, -7.5), (0, 3.6, 2.5), fov=54)
        R = R3(cam)
        interior(R, (110, 100, 105), (85, 65, 50))
        wall_quad(R, -4.5, -1.5, 3.8, 6.2, 5.95, (60, 60, 70))
        wall_quad(R, 2.0, 4.6, 4.2, 6.0, 5.95, (200, 200, 205))
        table(R, 0, 0.0, 7.5, 2.8)
        for i, (who, x) in enumerate(((DAD, -2.6), (MOM, 0.0), (BRO, 2.4))):
            chair(R, x, 2.0)
            twitch = math.sin(t * (8 + i * 3)) * 0.08 * (i % 2)
            avatar(R, (x, -0.3, 1.9), twitch, sit=True, expr=["flat", "frown", "grin"][i], shadow=False,
                   s=0.75 if who is BRO else 1.0, arms=((0.9, 0), (0.9, 0)), **who)
        R.flush(p)
        return {}
    lt = t - S[2]
    sky(p, (30, 26, 34), (30, 26, 34))
    if lt < 1.5:
        cam = Cam((0.6, 3.2, -4.6), (0, 2.6, 0.5), fov=50)
        R = R3(cam)
        interior(R, (105, 95, 95), (80, 60, 45), back=4)
        dog(R, 0, 0.6, -0.15, t)
        R.flush(p)
        return {}
    cam = Cam((0.4, 4.8, -4.2), (0, 4.6, 0.5), fov=50)
    R = R3(cam)
    interior(R, (105, 95, 95), (80, 60, 45), back=4)
    avatar(R, (0, 0, 0.6), 0.0, expr="o", brow="sus", look=math.sin(t * 3) * 0.6, **HERO)
    R.flush(p)
    return dict(z=1 + 0.35 * ease((lt - 1.5) / 1.2), cx=540, cy=880)


def school_ext(R, t):
    ground(R, (90, 90, 95))
    R.box((0, 5, 12), (24, 10, 6), (175, 160, 150))
    for k in range(-5, 6):
        for row in (3.2, 7.0):
            R.box((k * 2.1, row, 8.95), (1.3, 1.6, 0.08), (120, 140, 170), bias=-0.05)
    R.box((0, 2.3, 8.95), (3.4, 4.6, 0.1), (70, 55, 45), bias=-0.06)
    R.box((0, 9.0, 8.85), (6.5, 1.6, 0.2), (240, 235, 225), bias=-0.07)
    R.text3d((0, 9.0, 8.7), "SCHOOL", 1.1, (40, 40, 50), layer="items", bias=-0.5)


def d2(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        dusk(p, 0.0)
        cam = Cam((1.5, 4.2, lerp(-8, -5, t / S[1])), (0, 4.6, 8), fov=56)
        R = R3(cam)
        school_ext(R, t)
        for i in range(8):
            x = -7 + i * 2.0
            avatar(R, (x, 0, 5.5 + (i % 2) * 1.2), math.pi if i % 3 else math.pi * 0.85, walk=t * 4 + i, **kid(i))
        avatar(R, (0.0, 0, 0.5 + t * 0.4), math.pi, walk=t * 5, **HERO)
        R.flush(p)
        return {}
    if t < S[2] - 0.05:
        sky(p, (60, 60, 70), (60, 60, 70))
        cam = Cam((0.8, 5.2, -6.2), (0, 4.2, 2.5), fov=54)
        R = R3(cam)
        interior(R, (120, 130, 120), (110, 85, 60))
        wall_quad(R, -5, 3, 4.2, 8.0, 5.95, (40, 60, 50))
        R.text3d((-1, 6.8, 5.9), "HISTORY", 0.7, (235, 235, 225))
        R.box((0, 1.6, 1.2), (4.5, 0.25, 2.0), (110, 75, 50))
        avatar(R, (0.2, 0, 2.4), math.sin(t * 9) * 0.15, expr="grin", arms=((0.9, 0.0), (0.9, 0.0)),
               look=math.sin(t * 6), **TEACH)
        R.flush(p)
        return {}
    if t < S[3] - 0.05:
        sky(p, (50, 45, 50), (50, 45, 50))
        cam = Cam((0.6, 5.0, -5.0), (0, 4.3, 2.0), fov=52)
        R = R3(cam)
        interior(R, (100, 90, 85), (75, 55, 40))
        wall_quad(R, -3.5, -1.0, 4.0, 6.4, 5.95, (200, 190, 160))
        R.box((0, 1.6, 1.0), (5.0, 0.25, 2.2), (60, 40, 30))
        R.box((0.9, 2.3, 0.3), (0.1, 1.2, 0.1), (40, 40, 40))
        R.box((0.9, 2.95, 0.2), (0.25, 0.35, 0.25), (60, 60, 70))
        avatar(R, (0, -0.2, 2.2), 0.0, sit=True, expr="talk", mouth_t=t, shadow=False, arms=((0.9, 0), (1.3, -0.3)), **PRINC)
        R.flush(p)
        return {}
    lt = t - S[3]
    sky(p, (70, 70, 80), (70, 70, 80))
    cam = Cam((1.6, 5.0, -6.5), (0.6, 4.2, 4.0), fov=54)
    R = R3(cam)
    interior(R, (150, 160, 170), (120, 120, 125), back=6)
    R.box((1.0, 7.0, 5.9), (3.6, 1.0, 0.1), (240, 240, 250), bias=-0.05)
    R.text3d((1.0, 7.0, 5.8), "SCHOOL NURSE", 0.38, (40, 70, 150), layer="items", bias=-0.3)
    R.box((1.0, 2.3, 5.95), (2.4, 4.6, 0.05), (20, 20, 25), bias=-0.03)
    ang = lerp(-1.5, 0.0, ease((lt - 0.7) / 0.6))
    if lt < 1.0:
        avatar(R, (1.0, 0, 4.9), yaw_to(-1, -1) * 0.5, expr="o", **NURSE)
    door(R, -0.1, 5.85, ang, col=(235, 235, 240))
    avatar(R, (-2.4, 0, 1.2), yaw_to(1.0, 3.5), expr="flat", **HERO)
    R.flush(p)
    return {}


def church(R, t):
    ENV["fog"] = None; ENV["amb"] = 0.4
    ground(R, (70, 60, 55)); wall(R, 9, (110, 100, 95))
    for x in (-5.5, 5.5):
        wall_quad(R, x - 1.3, x + 1.3, 3.5, 9.0, 8.95, (40, 40, 60))
        for k in range(10):
            r = random.Random(k + int(x))
            c = [(220, 60, 60), (60, 120, 220), (240, 200, 60), (60, 180, 100)][k % 4]
            px = x - 1.2 + r.random() * 2.2; py = 3.6 + r.random() * 5.2
            R.quad([(px, py, 8.9), (px, py + 0.5, 8.9), (px + 0.4, py + 0.5, 8.9), (px + 0.4, py, 8.9)], c,
                   n=np.array([0, 0, -1.0]), decal=True, outline=False)
    for z in (1.0, 3.5):
        for x in (-4, 4):
            R.box((x, 1.0, z), (5.0, 0.3, 1.2), (90, 60, 40))
            R.box((x, 1.8, z + 0.55), (5.0, 1.4, 0.2), (90, 60, 40))


def d3(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        dusk(p, 0.2)
        cam = Cam((0.3, 4.9, -5.5), (0.2, 4.4, 2.5), fov=54)
        R = R3(cam)
        suburb(R, t)
        wt.car(R, -4.5, 6.0, yaw=1.2, police=True, t=t)
        for i, x in enumerate((-1.9, 0.2, 2.3)):
            turn = ease((t - S[0] - 0.9 - i * 0.15) / 0.5)
            avatar(R, (x, 0, 2.4 + (i % 2) * 0.5), lerp(0.0, math.pi * 0.9, turn), expr="flat",
                   **dict(wt.SWAT, red_eyes=True))
        R.flush(p)
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        sky(p, (60, 30, 35), (40, 20, 25))
        cam = Cam((0.6, 5.0, -6.5), (0, 4.4, 2.5), fov=54)
        R = R3(cam)
        interior(R, (120, 40, 45), (90, 60, 45))
        wt.flag(R, -4.5, 5.2, t); wt.flag(R, 2.0, 5.2, t)
        R.box((0, 1.6, 1.0), (5.0, 0.25, 2.2), (90, 55, 35))
        turn = ease((lt - 0.8) / 0.5)
        avatar(R, (0, -0.2, 2.2), lerp(0, math.pi, turn), sit=True, expr="flat", shadow=False, **MAYOR)
        R.flush(p)
        return {}
    if t < S[3] - 0.1:
        lt = t - S[2]
        sky(p, (30, 28, 35), (30, 28, 35))
        cam = Cam((-1.0, 4.8, -6.0), (0.4, 4.4, 4.5), fov=54)
        R = R3(cam)
        church(R, t)
        R.box((0.4, 4.5, 6.4), (0.3, 2.4, 0.2), (230, 190, 70))
        R.box((0.4, 5.1, 6.4), (1.2, 0.3, 0.2), (230, 190, 70))
        avatar(R, (0.4, 0, 4.2), 0.0, expr="flat", arms=((0, 0), (0.6, -0.2)), **PRIEST)
        ang = lerp(-1.5, 0.0, ease((lt - 0.5) / 0.7))
        door(R, -2.2, 2.2, ang, col=(90, 55, 35), h=6.0, w=2.6)
        door(R, 2.9, 2.2, math.pi - ang, col=(90, 55, 35), h=6.0, w=2.6)
        R.flush(p)
        return {}
    lt = t - S[3]
    dusk(p, 0.45)
    cam = Cam((0, 3.0, -12 - lt * 0.4), (0, 3.6, 4), fov=54)
    R = R3(cam)
    suburb(R, t)
    avatar(R, (0, 0, 0.5), 0.0, expr="frown", brow="sad", **HERO)
    R.flush(p)
    return dict(dark=0.1)


def d4(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[3] - 0.1:
        dusk(p, 0.25)
        if t < S[1] - 0.1:
            cam = Cam((0, 4.6, -7.5), (0, 4.0, 3), fov=54)
        elif t < S[2] - 0.05:
            cam = Cam((-1.6, 4.9, -3.4), (1.0, 4.6, 2.5), fov=50)
        else:
            cam = Cam((1.8, 4.9, -2.8), (-1.6, 4.6, 0.8), fov=50)
        R = R3(cam)
        suburb(R, t)
        for i, x in enumerate((-0.2, 1.8, 3.6)):
            arms = ((0, 0), (1.5 + math.sin(t * 4 + i) * 0.3, -0.4)) if i == 0 else None
            avatar(R, (x, 0, 2.6 + i * 0.4), yaw_to(-1.6 - x, 0.8 - 2.6) * 0.8, expr="grin", arms=arms,
                   **(FRIEND if i == 0 else kid(i + 3)))
        avatar(R, (-1.6, 0, 0.8), 0.7, expr="flat", **HERO)
        R.flush(p)
        if S[1] - 0.1 < t < S[2] - 0.1:
            bubble(p, 600, 360, "COME ON, JUST JOIN US!", 60, tail=(0, 1), scale=pop(t, S[1] - 0.1))
        if S[2] - 0.05 < t < S[3] - 0.1:
            bubble(p, 540, 360, "No. I'm good.", 66, tail=(0, 1), scale=pop(t, S[2] - 0.05))
        return {}
    lt = t - S[3]
    if lt < 1.6:
        dusk(p, 0.3)
        cam = Cam((-3.5, 4.4, -4.0), (0, 3.8, 6), fov=54)
        R = R3(cam)
        suburb(R, t)
        for i in range(3):
            avatar(R, (1.0 + i * 1.8 + lt * 1.5, 0, 5.0 + i * 0.3), yaw_to(1, 0.4), walk=t * 6 + i, **(FRIEND if i == 0 else kid(i + 3)))
        avatar(R, (-2.4, 0, 1.0), 0.9, expr="frown", brow="sad", **HERO)
        R.flush(p)
        return {}
    p.rect(0, 0, 1080, 1920, (25, 22, 26))
    k = (lt - 1.6) * 2.2
    calendar(p, t, min(28, int(k * 6)), flips=k)
    return dict(no_grade=False)


def d5(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        dusk(p, 0.35)
        cam = Cam((-3.0, 4.6, -6.0), (1.5, 3.8, 6), fov=54)
        R = R3(cam)
        suburb(R, t)
        for i in range(3):
            avatar(R, (2.0 + i * 1.8 + t * 1.8, 0, 6.0 + i * 0.3), yaw_to(1, 0.3), walk=t * 6 + i, **(FRIEND if i == 0 else kid(i + 3)))
        avatar(R, (-2.4, 0, 1.0), 0.8, expr="frown", brow="sad", **HERO)
        R.flush(p)
        return {}
    if t < S[2] - 0.1:
        sky(p, (35, 30, 40), (35, 30, 40))
        cam = Cam((0.0, 6.0, -7.5), (0, 3.4, 1.5), fov=54)
        R = R3(cam)
        interior(R, (110, 100, 105), (85, 65, 50))
        table(R, 0, 0.6, 7.5, 2.8)
        for i, (who, x) in enumerate(((DAD, -2.4), (MOM, 0.0), (BRO, 2.4))):
            chair(R, x, 2.6)
            avatar(R, (x, -0.3, 2.5), 0.0, sit=True, expr="grin", shadow=False, s=0.75 if who is BRO else 1.0,
                   arms=((0.9, 0), (0.9, 0)), **who)
        chair(R, 0, -1.4)
        R.box((0, 1.0, -1.4), (1.8, 0.2, 1.8), (80, 55, 40))
        R.box((0, 1.85, -0.5), (1.2, 0.08, 1.0), (230, 230, 235))
        R.flush(p)
        return {}
    if S[2] + (E[2] - S[2]) * 0.45 < t < S[3] - 0.1:
        lt = t - S[2]
        sky(p, (10, 8, 22), (40, 20, 60))
        ENV["fog"] = ((40, 20, 60), 20, 80); ENV["amb"] = 0.35
        cam = Cam((lerp(-3, 3, lt / 4), 6.5, -16), (0, 4.0, 8), fov=56)
        R = R3(cam)
        ground(R, (30, 28, 38))
        R.box((0, 3.5, 14), (16, 7, 4), (35, 30, 45))
        for k in range(-3, 4):
            on = math.sin(t * 6 + k * 1.7) > 0
            c = [(255, 60, 200), (80, 120, 255), (170, 70, 255)][k % 3]
            R.box((k * 2.2, 3.8, 11.9), (0.4, 6.5, 0.2), c if on else tuple(v // 3 for v in c), outline=False)
        R.box((0, 7.4, 11.9), (15, 0.5, 0.2), (255, 80, 210), outline=False)
        for i in range(30):
            rr = random.Random(i)
            x = -10 + rr.random() * 20; z = 1 + rr.random() * 9
            avatar(R, (x, abs(math.sin(t * 7 + i)) * 0.35, z), math.pi, shadow=False,
                   **dict(s3d.folk(i), shirt=(25, 25, 32), pants=(22, 22, 28)))
        R.flush(p)
        for k in range(6):
            a = t * 0.8 + k
            p.poly([(540 + k * 60 - 180, 760), (540 + math.sin(a) * 700, 1900), (540 + math.sin(a) * 700 + 160, 1900)],
                   [(255, 60, 200, 40), (80, 120, 255, 40), (170, 70, 255, 40)][k % 3])
        return dict(dark=0.05)
    if t < S[3] - 0.1:
        lt = t - S[2]
        sky(p, (15, 12, 25), (15, 12, 25))
        cam = Cam((-4.2, 4.8, -5.0 + lt * 0.3), (1.0, 4.6, 4), fov=54)
        R = R3(cam)
        interior(R, (55, 50, 70), (60, 50, 45), back=4.5, amb=0.35)
        window(R, 1.6, 4.8, 4.5, 4.0, 3.2, inner=(30, 20, 60), lights=True, t=t)
        avatar(R, (-1.6, 0, 2.2), math.pi - 0.6, **HERO)
        R.flush(p)
        return dict(dark=0.08)
    lt = t - S[3]
    sky(p, (12, 10, 20), (12, 10, 20))
    cam = Cam((2.6, 6.5, -6.5), (0, 2.4, 1.5), fov=54)
    R = R3(cam)
    interior(R, (50, 45, 65), (55, 45, 40), back=4.5, amb=0.32)
    window(R, 3.0, 4.8, 4.5, 3.0, 2.6, inner=(30, 20, 60), lights=True, t=t)
    bed(R, -1.5, 1.2)
    avatar(R, (1.4, -0.2, -0.2), 0.3, sit=True, expr="frown", brow="sad", shadow=False, arms=((1.2, 0.2), (1.2, -0.2)), **HERO)
    R.flush(p)
    return dict(dark=0.1)


def d6(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[2] - 0.2:
        sky(p, (14, 12, 20), (14, 12, 20))
        u = ease(t / (S[2] - 0.2))
        cam = Cam((0.3, 4.75, lerp(-5.5, -2.6, u)), (0, 4.65, 0.5), fov=50)
        R = R3(cam)
        interior(R, (50, 45, 60), (55, 45, 40), back=4, amb=0.3)
        avatar(R, (0, 0, 0.5), 0.0, expr="frown", brow="sad", **HERO)
        R.flush(p)
        fade = clamp((t - (S[2] - 1.0)) / 0.8)
        return dict(dark=0.1, fade=fade)
    lt = t - S[2] + 0.2
    if lt < 0.9:
        p.rect(0, 0, 1080, 1920, (0, 0, 0))
        return dict(no_grade=True)
    p.rect(0, 0, 1080, 1920, (10, 10, 14))
    clock(p, t, (lt - 0.9) * 3.0)
    return dict(dark=0.15)


def d7(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        sky(p, (12, 10, 18), (12, 10, 18))
        cam = Cam((0.8, 4.6, -4.8), (0, 4.0, 1.0), fov=52)
        R = R3(cam)
        interior(R, (45, 40, 55), (50, 42, 38), back=4, amb=0.3)
        bed(R, 3.0, 2.0)
        avatar(R, (0, -0.2, 0.6), 0.1, sit=True, expr="flat", shadow=False, arms=((1.0, 0.1), (1.0, -0.1)), **HERO_LOST)
        R.flush(p)
        return dict(dark=0.1)
    if t < S[2] - 0.1:
        lt = t - S[1]
        p.rect(0, 0, 1080, 1920, (20, 18, 22))
        k = lt * 2.0
        calendar(p, t, min(28, int(k * 7)), flips=k, label="WEEKS" if lt < (E[1] - S[1]) / 2 else "MONTHS")
        return dict(dark=0.08)
    lt = t - S[2]
    half = (E[2] - S[2]) / 2
    if lt < half:
        sky(p, (50, 55, 60), (50, 55, 60))
        cam = Cam((0.6, 5.4, -6.5), (0, 3.0, 2.5), fov=54)
        R = R3(cam)
        interior(R, (120, 130, 120), (110, 85, 60))
        for i, x in enumerate((-3.6, 0, 3.6)):
            for z in (0.5, 3.5):
                R.box((x, 2.0, z), (2.8, 0.2, 1.8), (150, 110, 70))
                R.box((x, 1.0, z), (0.2, 2.0, 0.2), (100, 80, 60))
                if not (x == 0 and z == 0.5):
                    avatar(R, (x, -0.2, z + 1.4), 0.0, sit=True, shadow=False, s=0.85, arms=((1.2, 0), (1.2, 0)), **kid(i * 2 + int(z)))
        R.flush(p)
        return dict(dark=0.15)
    p.rect(0, 0, 1080, 1920, (12, 12, 16))
    phone_msgs(p, t, min(6, int((lt - half) * 4) + 1))
    return dict(dark=0.1)


def bathroom(R):
    ENV["fog"] = None; ENV["amb"] = 0.3
    ground(R, (70, 75, 80))
    for k in range(-12, 12):
        strip(R, k * 1.2, k * 1.2 + 0.04, -20, 20, (55, 60, 65), 0.01)
    wall(R, 4, (85, 95, 100))
    R.box((0, 1.6, 3.2), (3.4, 0.4, 1.6), (220, 220, 225))
    R.box((0, 0.8, 3.2), (3.0, 1.6, 1.4), (60, 55, 50))


def d8(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        sky(p, (10, 10, 14), (10, 10, 14))
        cam = Cam((1.6, 5.4, -5.5 + t * 0.4), (0, 4.6, 4), fov=52)
        R = R3(cam)
        bathroom(R)
        wall_quad(R, -1.8, 1.8, 4.2, 7.8, 3.95, (130, 100, 60))
        wall_quad(R, -1.6, 1.6, 4.4, 7.6, 3.9, (60, 75, 90), outline=False)
        R.box((0, 8.6, 3.8), (2.4, 0.3, 0.3), (255, 240, 200), outline=False)
        avatar(R, (0, 0, 0.6), math.pi, **HERO_OLD)
        R.flush(p)
        return dict(dark=0.08)
    lt = t - S[1]
    sky(p, (60, 75, 90), (40, 50, 60))
    u = ease(lt / (sc["dur"] - S[1]))
    cam = Cam((0.2, 4.7, lerp(-5.0, -2.4, u)), (0, 4.65, 0.5), fov=50)
    R = R3(cam)
    ENV["fog"] = None; ENV["amb"] = 0.35
    ground(R, (70, 75, 80)); wall(R, 6, (85, 95, 100))
    R.box((0, 8.0, 5.5), (2.4, 0.3, 0.3), (255, 240, 200), outline=False)
    avatar(R, (0, 0, 0.5), 0.0, expr="frown", brow="sad", **HERO_OLD)
    R.flush(p)
    mirror_frame(p, crack=t > S[2])
    return dict(dark=0.15)


def d9(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    end_t = E[-1] + 0.6
    if t >= end_t:
        lt = t - end_t
        p.rect(0, 0, 1080, 1920, (0, 0, 0))
        a = int(255 * clamp(lt / 0.8))
        p.text(540, 900, "BE CAREFUL", 96, (255, 255, 255, a))
        p.text(540, 1020, "WHO YOU FOLLOW.", 96, (255, 255, 255, a))
        return dict(no_caps=True, no_grade=True)
    if t < S[1] - 0.1 + (E[1] - S[1]) * 0.6:
        dusk(p, 0.0)
        cam = Cam((lerp(-3, 3, t / 4), 6.5, -12), (0, 3.0, 5), fov=56)
        R = R3(cam)
        suburb(R, t, lit=False)
        for i in range(8):
            x = -8 + i * 2.2
            avatar(R, (x, abs(math.sin(t * 4 + i)) * 0.3, 3.0 + (i % 2) * 1.5), math.sin(i) * 0.4,
                   expr="grin", walk=t * 3 + i if i % 3 == 0 else None, **dict(s3d.folk(i)))
        R.flush(p)
        return {}
    lt = t - S[1]
    dusk(p, 0.15)
    cam = Cam((0, 4.0, -7.0 - lt * 0.5), (0, 6.0, 10), fov=56)
    R = R3(cam)
    city_ground(R); skyline(R, 30)
    avatar(R, (0, 0, 0), math.pi, **HERO_OLD)
    R.flush(p)
    fade = clamp((t - E[-1] + 0.4) / 1.0)
    return dict(fade=fade * 0.9)


sa.SCENE_FUNCS[:] = [d1, d2, d3, d4, d5, d6, d7, d8, d9]


# ───────────────────────────── audio: voices + ambience/SFX, no music ─────────────────────────────
def sfx_tick(buf, t0, t1, rate=1.0, gain=0.12):
    t = t0
    while t < t1:
        sa.add(buf, t, sa.noise(0.025, 200, int(t * 1000)), gain)
        t += 1.0 / rate


def sfx_heartbeat(buf, t0, t1, gain=0.5):
    t = t0
    while t < t1:
        sa.add(buf, t, sa.kick(0.25), gain); sa.add(buf, t + 0.22, sa.kick(0.25), gain * 0.7)
        t += 0.9


def sfx_wind(buf, t0, t1, gain=0.05):
    n = sa.noise(t1 - t0, 0, 77)
    n = np.convolve(n, np.ones(200) / 200, "same")
    tt = np.arange(len(n)) / sa.SR
    sa.add(buf, t0, n * (0.6 + 0.4 * np.sin(tt * 0.7)) * 6, gain)


def sfx_door(buf, t, gain=0.5):
    sa.add(buf, t, sa.kick(0.35), gain); sa.add(buf, t, sa.noise(0.12, 30, 5), gain * 0.4)


def sfx_party(buf, t0, t1, gain=0.12):
    t = t0
    while t < t1:
        k = sa.kick(0.3)
        sa.add(buf, t, np.convolve(k, np.ones(30) / 30, "same"), gain)
        t += 0.47


def build_audio(scenes, clips, total):
    n = int((total + 1) * sa.SR)
    voice = np.zeros(n, np.float32); sfx = np.zeros(n, np.float32)
    for t, a in clips:
        sa.add(voice, t, a)
    T = lambda i: scenes[i]["t0"]
    S = lambda i, k: scenes[i]["t0"] + scenes[i]["starts"][k]
    E = lambda i, k: scenes[i]["t0"] + scenes[i]["ends"][k]
    sfx_wind(sfx, 0, total, 0.04)
    for i in range(1, len(scenes)):
        sa.sfx_whoosh(sfx, T(i), 0.12)
    sfx_door(sfx, S(1, 3) + 0.9)
    sfx_door(sfx, S(2, 2) + 1.0, 0.6)
    sfx_tick(sfx, S(3, 3), T(4), 6, 0.08)
    sfx_party(sfx, S(4, 2), T(5))
    sfx_heartbeat(sfx, T(5), S(5, 2) + 0.4, 0.45)
    sfx_tick(sfx, S(5, 2) + 0.7, T(6), 10, 0.1)
    sfx_tick(sfx, S(6, 1), S(6, 2), 8, 0.08)
    sa.sfx_ding(sfx, S(6, 2) + 1.2, 0.12)
    sfx_heartbeat(sfx, S(7, 1), T(8), 0.35)
    sa.sfx_boom(sfx, E(8, 2) + 0.6, 0.5)
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    duck = 1.0 - 0.5 * np.clip(env * 12, 0, 1)
    mix = voice + sfx * 0.8 * duck
    end = int(total * sa.SR)
    mix = mix[:end]
    mix = mix / (np.abs(mix).max() + 1e-6) * 0.89
    path = f"{sa.BUILD}/mix_drug.wav"
    import wave
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sa.SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    return path


sa.build_audio = build_audio

if __name__ == "__main__":
    if "--out" not in sys.argv:
        sys.argv += ["--out", os.path.join(sa.HERE, "in_this_town_drugs.mp4")]
    sa.main()
