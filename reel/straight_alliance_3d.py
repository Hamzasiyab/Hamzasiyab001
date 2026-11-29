#!/usr/bin/env python3
"""
3D blocky-avatar version of "The Straight Alliance" reel.

Reuses the timeline, voices, music, captions and 2D overlay helpers from
straight_alliance.py, and replaces every scene with a small software 3D renderer
(flat-shaded boxes, painter's algorithm, perspective camera).

Usage:  python3 straight_alliance_3d.py [--still SECONDS ...] [--out file.mp4]
"""
import math, os, random, sys
import numpy as np
from PIL import Image

import straight_alliance as sa
from straight_alliance import (P, SS, W, H, clamp, ease, backout, pop, lerp, pill, bubble, heart, sparkle, star,
                               arrow_label, gradient, RAINBOW, rays)

# ───────────────────────────── 3D core ─────────────────────────────
LIGHT = np.array([0.45, 1.0, -0.6]); LIGHT = LIGHT / np.linalg.norm(LIGHT)
NEAR = 0.25
STORY = False  # set by straight_alliance_story.py
ZOOM = 0.74  # <1 = wider framing for the vertical format


def rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


I3 = np.eye(3)


def yaw_to(dx, dz):
    """Yaw that makes a character's front (-z at yaw 0) point along (dx, dz)."""
    return math.atan2(-dx, -dz)


class Cam:
    def __init__(self, eye, target, fov=52):
        e = np.array(eye, float); f = np.array(target, float) - e; f /= np.linalg.norm(f)
        r = np.cross([0.0, 1.0, 0.0], f); r /= np.linalg.norm(r)
        u = np.cross(f, r)
        self.e, self.r, self.u, self.f = e, r, u, f
        self.foc = (H / 2) / math.tan(math.radians(fov) / 2) * ZOOM

    def to_cam(self, pts):
        d = np.asarray(pts, float) - self.e
        return np.stack([d @ self.r, d @ self.u, d @ self.f], axis=-1)

    def scr(self, C):
        return W / 2 + C[:, 0] / C[:, 2] * self.foc, H / 2 - C[:, 1] / C[:, 2] * self.foc

    def proj(self, p):
        c = self.to_cam([p])[0]
        if c[2] < NEAR:
            return None
        return (W / 2 + c[0] / c[2] * self.foc, H / 2 - c[1] / c[2] * self.foc, self.foc / c[2])


def clip_near(C):
    out = []
    n = len(C)
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]
        ain, bin_ = a[2] >= NEAR, b[2] >= NEAR
        if ain:
            out.append(a)
        if ain != bin_:
            t = (NEAR - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return np.array(out) if out else np.zeros((0, 3))


ENV = dict(amb=0.5, fog=None)  # fog = (rgb, start_dist, end_dist)


def shade(col, n, amb=None):
    amb = ENV["amb"] if amb is None else amb
    k = amb + (1 - amb) * max(0.0, float(n @ LIGHT))
    out = tuple(min(255, int(c * k)) for c in col[:3])
    return out + (col[3],) if len(col) == 4 else out


# box faces: (normal, corner indices) ; corner index = (x>0)*4 + (y>0)*2 + (z>0)
CORNERS = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float) * 0.5
FACES = [((1, 0, 0), (4, 5, 7, 6)), ((-1, 0, 0), (0, 2, 3, 1)), ((0, 1, 0), (2, 6, 7, 3)),
         ((0, -1, 0), (0, 1, 5, 4)), ((0, 0, 1), (1, 3, 7, 5)), ((0, 0, -1), (0, 4, 6, 2))]


class R3:
    """Z-buffered flat-shaded polygon renderer (no painter's-algorithm flicker).

    Opaque polygons are rasterised per pixel with a depth test; translucent ones are blended
    afterwards back-to-front; 2D "fn" overlays (faces, signs, hearts…) are drawn into a layer and
    composited with a depth test (constant distance, or exact per-pixel when a plane is given)."""

    def __init__(self, cam, gray=False):
        self.cam = cam
        self.polys, self.trans, self.fns = [], [], []
        self.bg = self.decals = self.items = None  # legacy names (layer args are ignored)

    # -- primitives
    def _poly(self, pts, col, n, lst=None, depth_bias=0.0, outline=True, cull=True):
        pts = np.asarray(pts, float)
        c = pts.mean(0)
        if cull and n is not None and float(n @ (self.cam.e - c)) <= 0:
            return
        C = clip_near(self.cam.to_cam(pts))
        if len(C) < 3:
            return
        fill = shade(col, n) if n is not None else col
        depth = float(np.linalg.norm(c - self.cam.e))
        if ENV["fog"]:
            fc_, f0, f1 = ENV["fog"]
            u = clamp((depth - f0) / (f1 - f0)) * 0.85
            fill = tuple(int(a + (b - a) * u) for a, b in zip(fill[:3], fc_)) + tuple(fill[3:])
        if len(fill) == 4 and fill[3] < 255:
            self.trans.append((depth + depth_bias, C, fill, depth_bias))
            return
        ol = tuple(int(v * 0.8) for v in fill[:3]) if outline else None
        self.polys.append((C, fill[:3], ol, depth_bias))

    def quad(self, pts, col, n=None, bg=False, decal=False, ref=None, outline=True, cull=True, bias=0.0):
        pts = np.asarray(pts, float)
        if n is None:
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); n = n / (np.linalg.norm(n) + 1e-9)
            if ref is not None and float(n @ (pts.mean(0) - np.asarray(ref))) < 0:
                n = -n
        # decals sit on surfaces: pull them slightly towards the camera
        self._poly(pts, col, np.asarray(n, float), None, bias - (0.01 if decal else 0.0),
                   outline, cull)

    def box(self, center, size, col, M=I3, T=(0, 0, 0), faces=None, outline=True, bias=0.0):
        center = np.asarray(center, float); size = np.asarray(size, float)
        wc = (CORNERS * size + center) @ M.T + np.asarray(T, float)
        cols = faces or {}
        for (n, idx) in FACES:
            fc = cols.get(n, col)
            if fc is None:
                continue
            self._poly(wc[list(idx)], fc, M @ np.array(n, float), None, bias, outline)

    def fn(self, depth, f, layer="items", region=None, plane=None):
        self.fns.append((depth, f, region, plane))

    def text3d(self, p, txt, size_units, fill=(255, 255, 255), stroke=0, layer="decals", bias=-0.02):
        pr = self.cam.proj(p)
        if pr is None:
            return
        d = float(np.linalg.norm(np.asarray(p) - self.cam.e)) + min(bias, -0.05)
        self.fn(d, lambda pp: getattr(pp, 'world_text', pp.text)(pr[0], pr[1], txt, size_units * pr[2], fill,
                                                                 stroke=stroke * pr[2] / 40), layer)

    def shadow(self, x, z, r=1.4, alpha=70):
        pts = [(x + math.cos(a) * r, 0.02, z + math.sin(a) * r * 0.8) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        self.quad(pts, (0, 0, 0, alpha), n=np.array([0, 1.0, 0]), decal=True, outline=False)

    # -- rasterisation helpers
    def _setup(self, C, Wp, Hp, F):
        x = Wp / 2 + C[:, 0] / C[:, 2] * F
        y = Hp / 2 - C[:, 1] / C[:, 2] * F
        iz = 1.0 / C[:, 2]
        x0, x1 = max(int(math.floor(x.min())), 0), min(int(math.ceil(x.max())) + 1, Wp)
        y0, y1 = max(int(math.floor(y.min())), 0), min(int(math.ceil(y.max())) + 1, Hp)
        if x0 >= x1 or y0 >= y1:
            return None
        n = len(x)
        best, bi = 0.0, None
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                ar = abs((x[i] - x[0]) * (y[j] - y[0]) - (x[j] - x[0]) * (y[i] - y[0]))
                if ar > best:
                    best, bi = ar, (i, j)
        if bi is None or best < 1e-6:
            return None
        i, j = bi
        A = np.array([[x[0], y[0], 1.0], [x[i], y[i], 1.0], [x[j], y[j], 1.0]])
        pa, pb, pc = np.linalg.solve(A, np.array([iz[0], iz[i], iz[j]]))
        XS = np.arange(x0, x1, dtype=np.float32) + 0.5
        YS = np.arange(y0, y1, dtype=np.float32) + 0.5
        xc, yc = x.mean(), y.mean()
        m = None
        for k in range(n):
            xa, ya, xb, yb = x[k], y[k], x[(k + 1) % n], y[(k + 1) % n]
            L = math.hypot(xb - xa, yb - ya)
            if L < 1e-9:
                continue
            sg = 1.0 if ((xc - xa) * (yb - ya) - (yc - ya) * (xb - xa)) >= 0 else -1.0
            e = ((XS[None, :] - xa) * ((yb - ya) * sg / L) - (YS[:, None] - ya) * ((xb - xa) * sg / L))
            m = e if m is None else np.minimum(m, e)
        if m is None:
            return None
        izp = (pa * XS[None, :] + pb * YS[:, None] + pc).astype(np.float32)
        return x0, x1, y0, y1, m, izp

    # -- draw
    def flush(self, p):
        img = p.img
        Wp, Hp = img.size
        F = self.cam.foc * SS
        cb = np.array(img.convert("RGB"))
        zb = np.zeros((Hp, Wp), np.float32)  # 1/z ; 0 = empty
        for C, fill, ol, bias in self.polys:
            r = self._setup(C, Wp, Hp, F)
            if r is None:
                continue
            x0, x1, y0, y1, m, izp = r
            if bias:
                izp = izp / (1.0 + bias * izp)
            reg = zb[y0:y1, x0:x1]
            mk = (m >= -0.25) & (izp > reg)
            if not mk.any():
                continue
            creg = cb[y0:y1, x0:x1]
            creg[mk] = fill
            if ol is not None:
                creg[mk & (m < 2.2)] = ol
            reg[mk] = izp[mk]
        for depth, C, fill, bias in sorted(self.trans, key=lambda q: -q[0]):
            r = self._setup(C, Wp, Hp, F)
            if r is None:
                continue
            x0, x1, y0, y1, m, izp = r
            if bias:
                izp = izp / (1.0 + bias * izp)
            mk = (m >= 0) & (izp >= zb[y0:y1, x0:x1] * 0.999)
            if not mk.any():
                continue
            a = fill[3] / 255.0
            creg = cb[y0:y1, x0:x1]
            creg[mk] = (creg[mk] * (1 - a) + np.array(fill[:3]) * a).astype(np.uint8)
        e, rr, uu, ff = self.cam.e, self.cam.r, self.cam.u, self.cam.f
        for depth, f, region, plane in sorted(self.fns, key=lambda q: -q[0]):
            if region is not None:
                lx0, ly0, lx1, ly1 = region
                px0, py0 = max(0, int(lx0 * SS)), max(0, int(ly0 * SS))
                px1, py1 = min(Wp, int(lx1 * SS) + 1), min(Hp, int(ly1 * SS) + 1)
                if px1 <= px0 or py1 <= py0:
                    continue
            else:
                px0, py0, px1, py1 = 0, 0, Wp, Hp
            layer = Image.new("RGBA", (px1 - px0, py1 - py0), (0, 0, 0, 0))
            f(sa_P(layer, px0, py0))
            bb = layer.getbbox()
            if not bb:
                continue
            lay = np.asarray(layer.crop(bb)).astype(np.float32)
            gx0, gy0, gx1, gy1 = bb[0] + px0, bb[1] + py0, bb[2] + px0, bb[3] + py0
            XS = (np.arange(gx0, gx1, dtype=np.float32) + 0.5 - Wp / 2) / F
            YS = -(np.arange(gy0, gy1, dtype=np.float32) + 0.5 - Hp / 2) / F
            izr = zb[gy0:gy1, gx0:gx1]
            zbuf = np.where(izr > 0, 1.0 / np.maximum(izr, 1e-9), 1e9)
            if plane is not None:
                P0, nrm = np.asarray(plane[0], float), np.asarray(plane[1], float)
                nr, nu, nf = float(nrm @ rr), float(nrm @ uu), float(nrm @ ff)
                den = nr * XS[None, :] + nu * YS[:, None] + nf
                zpl = float(nrm @ (P0 - e)) / np.where(np.abs(den) < 1e-6, 1e-6, den)
                vis = zpl <= zbuf + 0.06
            else:
                dist = zbuf * np.sqrt(1 + XS[None, :] ** 2 + YS[:, None] ** 2)
                vis = depth <= dist
            al = (lay[..., 3:4] / 255.0) * vis[..., None]
            creg = cb[gy0:gy1, gx0:gx1].astype(np.float32)
            cb[gy0:gy1, gx0:gx1] = (creg * (1 - al) + lay[..., :3] * al).astype(np.uint8)
        img.paste(Image.fromarray(cb))


def sa_P(layer, ox, oy):
    from straight_alliance import P as _P
    return _P(layer, ox, oy)


# ───────────────────────────── characters ─────────────────────────────
INK = (25, 22, 30)
GOLD3 = (230, 190, 70)


_CYL = None


def head_cyl(R, M, T, col, r=0.64, h=1.22, n=20):
    """Roblox-style rounded head: a vertical cylinder with bevelled top/bottom."""
    angs = [2 * math.pi * k / n for k in range(n)]
    def ring(y, rr):
        return [np.array([math.sin(a) * rr, y, -math.cos(a) * rr]) for a in angs]
    hb = h / 2
    rings = [ring(-hb, r * 0.84), ring(-hb + 0.1, r), ring(hb - 0.1, r), ring(hb, r * 0.84)]
    for ri in range(3):
        A, B = rings[ri], rings[ri + 1]
        for k in range(n):
            q = [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]]
            mid = (angs[k] + angs[(k + 1) % n] + (2 * math.pi if k == n - 1 else 0)) / 2
            ny = -0.6 if ri == 0 else 0.6 if ri == 2 else 0.0
            nl = np.array([math.sin(mid), ny, -math.cos(mid)]); nl /= np.linalg.norm(nl)
            R.quad([M @ v + T for v in q], col, n=M @ nl / np.linalg.norm(M @ nl), outline=False)
    R.quad([M @ v + T for v in rings[3]], col, n=M @ np.array([0, 1.0, 0]) / np.linalg.norm(M @ np.array([0, 1.0, 0])),
           outline=False)


def X(M, T, local):
    return M @ np.asarray(local, float) + T


def avatar(R, pos, yaw=0.0, s=1.0, skin=(255, 214, 170), shirt=(80, 120, 220), pants=(50, 50, 70),
           hair=(60, 40, 30), style="short", expr="smile", look=0.0, walk=None, arms=None, sit=False, bob=0.0,
           tear=0.0, blush=False, heart_eyes=False, eye_glow=False, brow=None, hat=None, sash=None,
           mustache=None, beard=None, glasses=False, mouth_t=0.0, glow=None, flip=1, legs_pose=None, shadow=True,
           shades=False, watch=None, tie=None, helmet=False, pacifier=False, vest=False, hold=None, shoes=(235, 235, 240),
           red_eyes=False, priest=False, stubble=False, eye_bags=False):
    """Blocky avatar standing at pos (feet). Front faces -z at yaw 0. Returns anchor screen points."""
    px, py, pz = pos
    M0 = ry(yaw) * s
    T0 = np.array([px, py + bob, pz], float)
    if shadow:
        R.shadow(px, pz, 1.5 * s, 60)
    if glow:
        cp = R.cam.proj(X(M0, T0, (0, 2.8, 0)))
        if cp:
            d = float(np.linalg.norm(X(M0, T0, (0, 2.8, 0)) - R.cam.e)) + 2.5 * s
            def g(pp, cp=cp):
                for i in range(5, 0, -1):
                    pp.ell(cp[0], cp[1], (2.0 + i * 0.45) * cp[2] * s, (3.1 + i * 0.5) * cp[2] * s, glow + (36,))
            R.fn(d, g)
    # legs
    sw = math.sin(walk) * 0.65 if walk is not None else 0.0
    for side, ang in ((-1, sw), (1, -sw)):
        a = math.pi / 2 if sit else ang
        if legs_pose:
            a = legs_pose[0 if side < 0 else 1]
        Ml = M0 @ rx(a); Tl = X(M0, T0, (side * 0.5, 2.0, 0))
        R.box((0, -0.85, 0), (0.97, 1.7, 1.0), pants, Ml, Tl)
        R.box((0, -1.85, -0.04), (1.0, 0.3, 1.08), shoes, Ml, Tl)
    # torso
    R.box((0, 3.0, 0), (2.0, 2.0, 1.0), shirt, M0, T0)
    if sash:
        pts = [(-0.95, 3.95, -0.51), (-0.55, 3.98, -0.51), (0.98, 2.35, -0.51), (0.98, 2.0, -0.51), (0.75, 2.02, -0.51)]
        R.quad([X(M0, T0, q) for q in pts], (200, 30, 40), n=M0 @ np.array([0, 0, -1.0]) / s, bias=-0.03)
        R.box((0.35, 3.3, -0.52), (0.3, 0.3, 0.05), (255, 210, 60), M0, T0, bias=-0.05)
    if tie:
        R.quad([X(M0, T0, q) for q in [(-0.45, 4.0, -0.52), (0.45, 4.0, -0.52), (0, 3.55, -0.52)]], (245, 245, 245),
               n=M0 @ np.array([0, 0, -1.0]) / s, bias=-0.03, outline=False)
        R.quad([X(M0, T0, q) for q in [(-0.12, 3.85, -0.53), (0.12, 3.85, -0.53), (0.16, 2.5, -0.53), (0, 2.3, -0.53), (-0.16, 2.5, -0.53)]],
               tie, n=M0 @ np.array([0, 0, -1.0]) / s, bias=-0.05, outline=False)
    if priest:
        R.box((0, 3.92, -0.5), (0.5, 0.18, 0.05), (245, 245, 245), M0, T0, bias=-0.05, outline=False)
        R.box((0, 3.2, -0.53), (0.12, 0.8, 0.04), GOLD3, M0, T0, bias=-0.06, outline=False)
        R.box((0, 3.35, -0.53), (0.45, 0.12, 0.04), GOLD3, M0, T0, bias=-0.07, outline=False)
    if vest:
        R.box((0, 3.1, 0), (2.12, 1.7, 1.14), (45, 48, 55), M0, T0)
        R.box((0, 3.3, -0.58), (1.3, 0.32, 0.04), (230, 230, 235), M0, T0, bias=-0.05, outline=False)
    hands = {}
    # arms
    al, ar = arms or ((0.0, 0.0), (0.0, 0.0))
    for side, (pitch, roll) in ((-1, al), (1, ar)):
        if walk is not None and arms is None:
            pitch = -side * sw * 0.9
        Ma = M0 @ rz(roll) @ rx(pitch); Ta = X(M0, T0, (side * 1.5, 3.9, 0))
        R.box((0, -0.95, 0), (0.97, 2.0, 1.0), shirt, Ma, Ta, faces={(0, -1, 0): skin})
        R.box((0, -1.6, 0), (0.98, 0.7, 1.01), skin, Ma, Ta)
        st = tuple(min(255, int(v * 0.5 + 128)) for v in shirt)
        R.box((0, -1.02, 0), (1.0, 0.1, 1.03), st, Ma, Ta, outline=False)
        R.box((0, -1.2, 0), (1.0, 0.1, 1.03), st, Ma, Ta, outline=False)
        hands[side] = X(Ma, Ta, (0, -2.0, 0))
        if watch and side == -1:
            band = (215, 215, 225) if watch != "gold" else (235, 190, 70)
            R.box((0, -1.38, 0), (1.08, 0.32, 1.08), band, Ma, Ta)
            R.box((0, -1.38, -0.58), (0.62, 0.5, 0.1), band, Ma, Ta, bias=-0.02)
            R.box((0, -1.38, -0.64), (0.44, 0.36, 0.04), (20, 22, 30), Ma, Ta, bias=-0.04, outline=False)
        if hold == "phone" and side == 1:
            R.box((0, -2.15, -0.35), (0.55, 0.95, 0.14), (20, 20, 25), Ma @ rx(-1.2), Ta, bias=-0.1)
    # head
    Mh = M0 @ ry(look * 0.45); Th = X(M0, T0, (0, 4.66, 0))
    head_cyl(R, Mh, Th, skin)
    hc = hair
    if style != "bald":
        R.box((0, 0.6, 0.05), (1.34, 0.32, 1.36), hc, Mh, Th)
        R.box((0, 0.25, 0.6), (1.34, 0.8, 0.22), hc, Mh, Th)
        R.box((-0.64, 0.3, 0.2), (0.12, 0.6, 1.0), hc, Mh, Th)
        R.box((0.64, 0.3, 0.2), (0.12, 0.6, 1.0), hc, Mh, Th)
    if style == "messy":
        R.box((0, 0.62, 0.05), (1.5, 0.45, 1.5), hc, Mh, Th)
        for (hx_, hy_, hz_, sz_) in ((-0.55, 0.85, -0.4, 0.5), (0.1, 0.95, -0.5, 0.55), (0.6, 0.8, -0.3, 0.5),
                                     (-0.3, 0.95, 0.4, 0.55), (0.45, 0.9, 0.45, 0.5), (0.0, 1.05, 0.0, 0.5)):
            R.box((hx_, hy_, hz_), (sz_, sz_ * 0.8, sz_), hc, Mh @ ry(0.4 * hx_), Th)
        for k, fx in enumerate((-0.5, -0.17, 0.15, 0.48)):
            R.box((fx, 0.44 - (k % 2) * 0.05, -0.68), (0.34, 0.34, 0.16), hc, Mh @ rz(0.15 * (k - 1.5)), Th)
        for (hx_, hy_, hz_, sz_) in ((-0.72, 0.45, 0.0, 0.42), (0.72, 0.45, 0.05, 0.42), (-0.7, 0.2, 0.35, 0.36),
                                     (0.7, 0.2, 0.35, 0.36), (-0.35, 1.1, -0.25, 0.4), (0.35, 1.08, 0.2, 0.42),
                                     (0.0, 0.8, -0.72, 0.36), (-0.6, 0.85, 0.5, 0.4), (0.6, 0.8, -0.55, 0.38)):
            R.box((hx_, hy_, hz_), (sz_, sz_ * 0.85, sz_), hc, Mh @ ry(0.5 * hx_ + hz_) @ rz(0.3 * hz_), Th)
        R.box((0, 0.25, 0.62), (1.5, 1.0, 0.3), hc, Mh, Th)
    if style in ("short", "spiky", "curly", "ponytail", "bun"):
        R.box((0.1, 0.42, -0.62), (1.2, 0.3, 0.16), hc, Mh, Th)
        R.box((-0.45, 0.32, -0.62), (0.3, 0.3, 0.16), hc, Mh, Th)
    if style == "long":
        R.box((0, -0.2, 0.62), (1.36, 1.7, 0.26), hc, Mh, Th)
        R.box((-0.66, -0.1, 0.25), (0.14, 1.4, 0.9), hc, Mh, Th)
        R.box((0.66, -0.1, 0.25), (0.14, 1.4, 0.9), hc, Mh, Th)
    elif style == "ponytail":
        R.box((0, 0.05, 0.85), (0.38, 0.38, 0.4), (255, 90, 130), Mh, Th)
        R.box((0, -0.45, 0.95), (0.4, 1.0, 0.36), hc, Mh, Th)
    elif style == "bun":
        R.box((0, 0.95, 0.25), (0.6, 0.5, 0.6), hc, Mh, Th)
    elif style == "spiky":
        for k, x in enumerate((-0.4, 0.0, 0.4)):
            R.box((x, 0.85, 0.05 - k * 0.0), (0.38, 0.38, 0.38), hc, Mh @ rz(math.pi / 4) if False else Mh, Th)
            R.box((x, 1.02, 0.05), (0.2, 0.3, 0.2), hc, Mh, Th)
    elif style == "curly":
        R.box((0, 0.7, 0.05), (1.55, 0.5, 1.55), hc, Mh, Th)
    elif style == "side":
        R.box((-0.2, 0.48, -0.64), (0.95, 0.24, 0.14), hc, Mh, Th)
    if beard:
        R.box((0, -0.5, -0.1), (1.3, 0.35, 1.1), beard, Mh, Th)
    if helmet:
        R.box((0, 0.55, 0), (1.45, 0.6, 1.45), (35, 38, 45), Mh, Th)
        R.box((0, 0.4, -0.7), (1.3, 0.2, 0.1), (20, 22, 28), Mh, Th, bias=-0.03)
    if hat == "nurse":
        R.box((0, 0.75, -0.05), (1.3, 0.45, 1.0), (250, 250, 250), Mh, Th)
        R.box((0, 0.78, -0.56), (0.12, 0.3, 0.02), (220, 30, 40), Mh, Th, bias=-0.05, outline=False)
        R.box((0, 0.78, -0.56), (0.3, 0.12, 0.02), (220, 30, 40), Mh, Th, bias=-0.06, outline=False)
    elif hat == "police":
        R.box((0, 0.66, 0), (1.45, 0.4, 1.45), (25, 30, 55), Mh, Th)
        R.box((0, 0.5, -0.8), (1.3, 0.08, 0.45), (15, 15, 20), Mh, Th)
        R.box((0, 0.7, -0.74), (0.25, 0.25, 0.04), (230, 190, 60), Mh, Th, bias=-0.05, outline=False)
    if stubble:
        R.box((0, -0.5, -0.62), (0.95, 0.16, 0.06), (150, 120, 100), Mh, Th, bias=-0.02, outline=False)
    if hat == "top":
        R.box((0, 0.68, 0), (1.8, 0.1, 1.8), (25, 25, 30), Mh, Th)
        R.box((0, 0.85, 0), (1.12, 0.24, 1.12), (200, 30, 40), Mh, Th)
        R.box((0, 1.35, 0), (1.1, 0.8, 1.1), (25, 25, 30), Mh, Th)
    elif hat == "detective":
        R.box((0, 0.7, 0), (1.9, 0.1, 1.9), (140, 110, 70), Mh, Th)
        R.box((0, 0.95, 0), (1.3, 0.45, 1.3), (160, 125, 80), Mh, Th)
    # face decal on the head's front plane
    fn_ = Mh @ np.array([0, 0, -1.0]) / s
    fc = X(Mh, Th, (0, 0, -0.63))
    if float(fn_ @ (R.cam.e - fc)) > 0:
        F = lambda x, y: X(Mh, Th, (x, y, -0.632))
        depth = float(np.linalg.norm(fc - R.cam.e)) - 0.05
        cs = [R.cam.proj(F(qx, qy)) for qx in (-0.9, 0.9) for qy in (-0.9, 0.9)]
        region = None
        if all(cs):
            region = (min(q[0] for q in cs) - 4, min(q[1] for q in cs) - 4, max(q[0] for q in cs) + 4,
                      max(q[1] for q in cs) + 4)
        R.fn(depth, lambda pp: face(pp, R.cam, F, expr, brow, tear, blush, heart_eyes, eye_glow, glasses,
                                    mustache, mouth_t, s, shades, pacifier, helmet, red_eyes, eye_bags),
             region=region, plane=(fc, fn_ / np.linalg.norm(fn_)))
    top = R.cam.proj(X(M0, T0, (0, 5.6, 0)))
    head = R.cam.proj(Th)
    rh = R.cam.proj(X(M0 @ rz(ar[1]) @ rx(ar[0]), X(M0, T0, (1.5, 3.9, 0)), (0, -2.0, 0)))
    return dict(top=top, head=head, hand_r=rh, depth=float(np.linalg.norm(Th - R.cam.e)),
                hand_l_w=hands.get(-1), hand_r_w=hands.get(1), wrist_w=X(M0 @ rz(al[1]) @ rx(al[0]), X(M0, T0, (-1.5, 3.9, 0)), (0, -1.38, -0.6)))


def face(pp, cam, F, expr, brow, tear, blush, heart_eyes, eye_glow, glasses, mustache, mouth_t, s,
         shades=False, pacifier=False, helmet=False, red_eyes=False, eye_bags=False):
    for q in ((-0.6, -0.6), (0.6, -0.6), (0, 0.6), (0, 0)):
        if cam.proj(F(*q)) is None:
            return
    def P2(x, y):
        r = cam.proj(F(x, y))
        return (r[0], r[1]) if r else (0, 0)

    def blob(cx, cy, rx_, ry_, col, n=12):
        pts = [P2(cx + math.cos(a) * rx_, cy + math.sin(a) * ry_) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        pp.poly(pts, col)

    def pl(pts, col, w):
        q = [P2(x, y) for x, y in pts]
        sc = cam.proj(F(0, 0))[2]
        pp.line(q, col, w * sc)

    ey = 0.08
    if blush:
        blob(-0.38, -0.12, 0.12, 0.06, (255, 120, 140, 160)); blob(0.38, -0.12, 0.12, 0.06, (255, 120, 140, 160))
    if helmet:
        heart_eyes = eye_glow = False
        expr_eyes = False
    if shades:
        pp.poly([P2(-0.52, ey + 0.17), P2(0.52, ey + 0.17), P2(0.48, ey - 0.12), P2(0.1, ey - 0.12), P2(0.0, ey - 0.02),
                 P2(-0.1, ey - 0.12), P2(-0.48, ey - 0.12)], (15, 15, 20))
        pp.poly([P2(-0.42, ey + 0.12), P2(-0.3, ey + 0.12), P2(-0.4, ey - 0.02)], (90, 90, 110))
    elif helmet and red_eyes:
        for dx in (-0.25, 0.25):
            blob(dx, ey, 0.09, 0.06, (255, 40, 40))
    elif helmet:
        pass
    elif red_eyes:
        for dx in (-0.25, 0.25):
            if eye_bags:
                blob(dx, ey - 0.13, 0.15, 0.06, (90, 70, 90, 150))
            blob(dx, ey, 0.13, 0.1, (255, 230, 230))
            blob(dx, ey, 0.085, 0.085, (220, 20, 30))
            blob(dx, ey, 0.035, 0.035, (20, 10, 10))
    elif heart_eyes:
        for dx in (-0.25, 0.25):
            blob(dx - 0.05, ey + 0.03, 0.07, 0.06, (240, 40, 80)); blob(dx + 0.05, ey + 0.03, 0.07, 0.06, (240, 40, 80))
            pp.poly([P2(dx - 0.12, ey + 0.02), P2(dx + 0.12, ey + 0.02), P2(dx, ey - 0.13)], (240, 40, 80))
    elif eye_glow:
        for dx in (-0.25, 0.25):
            blob(dx, ey, 0.16, 0.16, (255, 255, 170, 140)); blob(dx, ey, 0.09, 0.09, (255, 255, 255))
    elif expr == "closed":
        for dx in (-0.25, 0.25):
            pl([(dx - 0.1, ey), (dx, ey + 0.06), (dx + 0.1, ey)], INK, 0.05)
    elif expr in ("o", "shock"):
        for dx in (-0.25, 0.25):
            blob(dx, ey, 0.13, 0.15, (255, 255, 255)); blob(dx, ey, 0.065, 0.075, INK)
    else:
        for dx in (-0.25, 0.25):
            blob(dx, ey, 0.075, 0.11, INK); blob(dx + 0.03, ey + 0.04, 0.025, 0.03, (255, 255, 255))
    if brow == "angry":
        pl([(-0.42, 0.33), (-0.12, 0.22)], INK, 0.06); pl([(0.42, 0.33), (0.12, 0.22)], INK, 0.06)
    elif brow == "sad":
        pl([(-0.42, 0.22), (-0.12, 0.32)], INK, 0.06); pl([(0.42, 0.22), (0.12, 0.32)], INK, 0.06)
    elif brow == "sus":
        pl([(-0.42, 0.26), (-0.12, 0.26)], INK, 0.06); pl([(0.12, 0.34), (0.42, 0.40)], INK, 0.06)
    if glasses:
        for dx in (-0.25, 0.25):
            q = [P2(dx + math.cos(a) * 0.17, ey + math.sin(a) * 0.17) for a in np.linspace(0, 2 * math.pi, 14)]
            pp.line(q, INK, 0.035 * cam.proj(F(0, 0))[2], caps=False)
        pl([(-0.08, ey), (0.08, ey)], INK, 0.035)
    my = -0.26
    if mustache:
        blob(-0.13, my + 0.1, 0.15, 0.06, mustache); blob(0.13, my + 0.1, 0.15, 0.06, mustache)
    arc = lambda r_, ry_, a0, a1, y0: [(math.cos(a) * r_, y0 + math.sin(a) * ry_) for a in np.linspace(a0, a1, 9)]
    if expr == "smile":
        pl(arc(0.2, 0.12, math.pi * 1.1, math.pi * 1.9, my + 0.06), INK, 0.055)
    elif expr in ("flat", "closed"):
        pl([(-0.15, my), (0.15, my)], INK, 0.055)
    elif expr == "frown":
        pl(arc(0.17, 0.1, math.pi * 0.1, math.pi * 0.9, my - 0.08), INK, 0.055)
    elif expr in ("o", "shock"):
        blob(0, my - 0.02, 0.1, 0.13, (90, 20, 30))
    elif expr == "laugh":
        pp.poly([P2(*q) for q in [(-0.24, my + 0.06)] + arc(0.24, 0.24, math.pi, 2 * math.pi, my + 0.06)], (110, 20, 35))
        pp.poly([P2(*q) for q in [(-0.2, my + 0.06), (0.2, my + 0.06), (0.17, my - 0.01), (-0.17, my - 0.01)]], (255, 255, 255))
    elif expr == "grin":
        pp.poly([P2(*q) for q in [(-0.25, my + 0.05)] + arc(0.25, 0.18, math.pi, 2 * math.pi, my + 0.05)], (255, 255, 255))
        pl([(-0.25, my + 0.05)] + arc(0.25, 0.18, math.pi, 2 * math.pi, my + 0.05) + [(-0.25, my + 0.05)], INK, 0.035)
    elif expr == "talk":
        o = 0.04 + 0.1 * abs(math.sin(mouth_t * 14))
        blob(0, my, 0.12, o, (110, 20, 35))
    elif expr == "wobble":
        pl([(-0.18 + k * 0.05, my + math.sin(k * 1.6 + mouth_t * 20) * 0.03) for k in range(8)], INK, 0.05)
    if pacifier:
        blob(0, my, 0.22, 0.16, (110, 170, 240)); blob(0, my, 0.08, 0.08, (240, 240, 255))
    if eye_bags and not red_eyes:
        for dx in (-0.25, 0.25):
            blob(dx, ey - 0.15, 0.13, 0.05, (110, 90, 110, 140))
    if tear > 0:
        for dx in (-0.25, 0.25):
            L = 0.55 * tear
            pp.poly([P2(dx - 0.05, ey - 0.08), P2(dx + 0.05, ey - 0.08), P2(dx + 0.05, ey - 0.1 - L), P2(dx - 0.05, ey - 0.1 - L)],
                    (110, 180, 255, 230))
            dy = (mouth_t * 1.6 + dx) % 0.4
            blob(dx, ey - 0.12 - L - dy, 0.05, 0.06, (110, 180, 255, 220))


def couple(R, x, z, yaw, a, b, walk=None, t=0.0, hearts=True, ph=0.0, gap=3.1, s=1.0):
    rv = np.array([math.cos(yaw), -math.sin(yaw)])
    pa = (x - rv[0] * gap / 2 * s, 0, z - rv[1] * gap / 2 * s)
    pb = (x + rv[0] * gap / 2 * s, 0, z + rv[1] * gap / 2 * s)
    avatar(R, pa, yaw, s, walk=walk, arms=((-math.sin(walk) * 0.5 if walk is not None else 0, 0), (0, 0.18)), **a)
    avatar(R, pb, yaw, s, walk=None if walk is None else walk + math.pi,
           arms=((0, -0.18), (math.sin(walk) * 0.5 if walk is not None else 0, 0)), **b)
    if hearts:
        u = (t * 0.7 + ph) % 1.0
        hp = R.cam.proj((x, 6.6 * s + u * 2.0, z))
        if hp:
            d = float(np.linalg.norm(np.array([x, 6.6, z]) - R.cam.e)) - 1
            R.fn(d, lambda pp, hp=hp, u=u: heart(pp, hp[0], hp[1], 0.42 * hp[2] * (0.6 + u * 0.6),
                                                 (255, 70, 120, int(255 * (1 - u)))))


MAIN = dict(skin=(255, 214, 170), shirt=(70, 110, 200), pants=(40, 40, 55), hair=(45, 32, 25), style="short")
EMILY = dict(skin=(255, 226, 200), shirt=(255, 130, 80), pants=(60, 70, 130), hair=(165, 95, 40), style="ponytail")
MAYOR = dict(skin=(240, 188, 140), shirt=(55, 55, 70), pants=(40, 40, 50), hair=(120, 120, 120), style="bald",
             hat="top", sash="MAYOR", mustache=(110, 110, 110))
FOLK = [dict(f, **({"pants": f.get("pants", (50, 50, 70))})) for f in sa.TOWNSFOLK]
MOM, MOM_GF, DAD, DAD_BF, UNCLE, UNCLE_H = sa.MOM, sa.MOM_GF, sa.DAD, sa.DAD_BF, sa.UNCLE, sa.UNCLE_H


def folk(i, **kw):
    d = dict(FOLK[i % len(FOLK)]); d.update(kw); return d


# ───────────────────────────── environment ─────────────────────────────
def sky(p, top=(38, 52, 105), bot=(245, 150, 105)):
    p.img.paste(gradient(("sky3",) + top + bot, top, bot))


def ground(R, col, y=0.0, x0=-80, x1=80, z0=-60, z1=120):
    R.quad([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], col, n=np.array([0, 1.0, 0]), bg=True, outline=False)


def strip(R, x0, x1, z0, z1, col, y=0.01, bg=True):
    R.quad([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], col, n=np.array([0, 1.0, 0]), bg=bg, decal=not bg,
           outline=False)


def wall(R, z, col, x0=-40, x1=40, h=30):
    R.quad([(x0, 0, z), (x0, h, z), (x1, h, z), (x1, 0, z)], col, n=np.array([0, 0, -1.0]), bg=True, outline=False)


def wall_quad(R, x0, x1, y0, y1, z, col, outline=True):
    R.quad([(x0, y0, z), (x0, y1, z), (x1, y1, z), (x1, y0, z)], col, n=np.array([0, 0, -1.0]), decal=True,
           outline=outline)


def tiles(R, x0, x1, z0, z1, step, col, y=0.015):
    c2 = tuple(int(v * 0.93) for v in col)
    for i, x in enumerate(np.arange(x0, x1, step)):
        for j, z in enumerate(np.arange(z0, z1, step)):
            if (i + j) % 2:
                strip(R, x, x + step, z, z + step, c2, y, bg=True)


def flag(R, x, y, z, t, ph=0.0, w=2.0, h=1.3):
    R.box((x, y - 1.6, z), (0.15, 3.6, 0.15), (90, 90, 100))
    sh = h / 6
    for i, c in enumerate(RAINBOW):
        for k in range(4):
            u0, u1 = k / 4, (k + 1) / 4
            w0 = math.sin(u0 * 4 + t * 5 + ph) * 0.25 * u0
            w1 = math.sin(u1 * 4 + t * 5 + ph) * 0.25 * u1
            ya, yb = y - i * sh, y - (i + 1) * sh
            R.quad([(x + u0 * w, ya, z + w0), (x + u1 * w, ya, z + w1), (x + u1 * w, yb, z + w1), (x + u0 * w, yb, z + w0)],
                   c, n=np.array([0, 0, -1.0]), cull=False, outline=False)


def house(R, x, z, t, w=5.4, h=5.0, d=5.0, col=(255, 190, 200), roof=(200, 60, 90), eyes=False, night=False,
          look=0.0, ph=0.0, flag_on=True):
    R.box((x, h / 2, z), (w, h, d), col)
    rh = 2.4
    z0, z1 = z - d / 2 - 0.3, z + d / 2 + 0.3
    x0, x1 = x - w / 2 - 0.3, x + w / 2 + 0.3
    ref = (x, h - 1, z)
    R.quad([(x0, h, z0), (x1, h, z0), (x1, h + rh, z), (x0, h + rh, z)], roof, ref=ref)
    R.quad([(x0, h, z1), (x0, h + rh, z), (x1, h + rh, z), (x1, h, z1)], roof, ref=ref)
    R.quad([(x - w / 2, h, z0 + 0.3), (x - w / 2, h + rh - 0.1, z), (x - w / 2, h, z1 - 0.3)], col, ref=ref)
    R.quad([(x + w / 2, h, z0 + 0.3), (x + w / 2, h + rh - 0.1, z), (x + w / 2, h, z1 - 0.3)], col, ref=ref)
    fz = z - d / 2 - 0.02
    sd = tuple(int(v * 0.82) for v in col)
    for k in range(1, int(h / 0.45)):
        R.quad([(x - w / 2, k * 0.45, fz - 0.01), (x - w / 2, k * 0.45 + 0.05, fz - 0.01),
                (x + w / 2, k * 0.45 + 0.05, fz - 0.01), (x + w / 2, k * 0.45, fz - 0.01)], sd,
               n=np.array([0, 0, -1.0]), bias=-0.02, outline=False)
    R.box((x, 0.25, fz), (w + 0.1, 0.5, 0.12), (150, 70, 60), bias=-0.03)
    R.box((x, 1.25, fz), (1.4, 2.6, 0.06), (245, 245, 245), bias=-0.04)
    R.box((x, 1.2, fz), (1.1, 2.4, 0.08), (60, 40, 35), bias=-0.05)
    for wx in (x - w * 0.3, x + w * 0.3):
        wy = h * 0.62
        if eyes:
            R.box((wx, wy, fz), (1.3, 1.3, 0.08), (30, 30, 50), bias=-0.05)
            for ex in (-0.28, 0.28):
                R.box((wx + ex, wy, fz - 0.06), (0.36, 0.42, 0.04), (255, 255, 255), bias=-0.1, outline=False)
                R.box((wx + ex + look * 0.09, wy - 0.03, fz - 0.1), (0.18, 0.2, 0.04), (0, 0, 0), bias=-0.15, outline=False)
            R.box((wx - 0.6, wy, fz - 0.05), (0.25, 1.5, 0.05), (170, 60, 80), bias=-0.12)
            R.box((wx + 0.6, wy, fz - 0.05), (0.25, 1.5, 0.05), (170, 60, 80), bias=-0.12)
        else:
            R.box((wx, wy, fz), (1.55, 1.55, 0.06), (245, 245, 245), bias=-0.04)
            R.box((wx, wy, fz), (1.3, 1.3, 0.08), (255, 215, 130) if not night else (255, 200, 100), bias=-0.05)
            R.box((wx, wy, fz - 0.05), (0.1, 1.3, 0.04), (255, 255, 255), bias=-0.1, outline=False)
    if flag_on:
        flag(R, x + w / 2 - 0.3, h + 1.9, fz - 0.4, t, ph)


def tree(R, x, z, s=1.0):
    R.box((x, 1.5 * s, z), (0.8 * s, 3 * s, 0.8 * s), (120, 80, 50))
    R.box((x, 4.0 * s, z), (3.2 * s, 2.4 * s, 3.2 * s), (70, 170, 90))
    R.box((x, 5.5 * s, z), (2.0 * s, 1.2 * s, 2.0 * s), (80, 185, 100))


def cloud3d(R, x, y, z, col=(255, 255, 255), s=1.0):
    for dx, dy, sz in ((-1.2, 0, 1.6), (0, 0.4, 2.0), (1.3, 0.1, 1.5), (0.2, -0.2, 2.4)):
        R.box((x + dx * s, y + dy * s, z), (sz * s, sz * 0.8 * s, sz * 0.8 * s), col, outline=False)


def rain3d(R, x, y, z, t):
    cloud3d(R, x, y, z, (125, 130, 145), 0.7)
    for i in range(6):
        dx = -1.0 + i * 0.4
        dy = (t * 6 + i * 0.37) % 2.0
        R.box((x + dx, y - 0.9 - dy, z), (0.08, 0.35, 0.08), (90, 150, 255), outline=False)


def street(R, t, eyes=False, night=False, look=0.0, flags=True):
    ground(R, (110, 190, 110))
    strip(R, -80, 80, -3, 9, (205, 205, 215))
    strip(R, -80, 80, -40, -3, (80, 80, 95))
    for k in range(-12, 12):
        strip(R, k * 6, k * 6 + 3, -8.6, -8.2, (255, 255, 255), 0.02)
    for k in range(-14, 14):
        strip(R, k * 2.0, k * 2.0 + 0.06, -3, 9, (185, 185, 195), 0.02)
    cols = [((255, 190, 200), (200, 60, 90)), ((190, 220, 255), (60, 90, 200)), ((255, 235, 170), (210, 120, 40)),
            ((200, 255, 210), (40, 150, 90)), ((230, 200, 255), (130, 60, 190))]
    for i, hx in enumerate(range(-24, 25, 6)):
        c, r = cols[i % len(cols)]
        if night:
            c = tuple(int(v * 0.6) for v in c); r = tuple(int(v * 0.6) for v in r)
        house(R, hx, 13.5, t, col=c, roof=r, eyes=eyes, night=night, look=look, ph=i, h=5.0 + (i % 2) * 0.8,
              flag_on=flags)
    if not night:
        cloud3d(R, -6 + (t * 0.6) % 30 - 10, 16, 30)
        cloud3d(R, 8 + (t * 0.4) % 30 - 10, 19, 40, s=1.3)


def overlay_at(R, p3, f, bias=-3.0):
    """Schedule a 2D overlay at a 3D anchor; drawn (late) in depth order."""
    pr = R.cam.proj(p3)
    if pr is None:
        return
    R.fn(float(np.linalg.norm(np.asarray(p3) - R.cam.e)) + bias, lambda pp: f(pp, pr))


def ui(p, f):
    f(p)


# ───────────────────────────── scenes ─────────────────────────────
def s1(p, t, sc):
    S, dur = sc["starts"], sc["dur"]
    sky(p)
    u = ease((t - 1.0) / 4.0)
    hz = lerp(3.0, 0.0, ease(t / 5.5))
    ENV["fog"] = ((150, 110, 120), 16, 70)
    if t < S[1]:
        v = t / S[1]
        cam = Cam((lerp(-7, 1, v), lerp(15, 9, v), lerp(-24, -18, v)), (lerp(-2, 0, v), 2.5, lerp(8, 3, v)))
    elif t < S[1] + 1.6:
        cam = Cam((1.4, 2.0, hz - 7.5), (0, 4.4, hz), fov=50)
    else:
        v = ease((t - S[1] - 1.6) / 2.0)
        cam = Cam((0.6, 4.9, hz - lerp(4.6, 3.6, v)), (0, 4.75, hz), fov=50)
    R = R3(cam)
    street(R, t)
    k = 0
    for li, (lz, sp) in enumerate(((7.0, 1.4), (4.2, -1.7))):
        for j in range(3):
            x = (j * 11 + li * 5 + t * sp) % 33 - 16.5
            yaw = 0.7 if sp > 0 else -0.7
            couple(R, x, lz, -yaw, folk(k), folk(k + 3 + li), walk=t * 6 + j, t=t, ph=j * 0.37 + li * 0.2)
            k += 2
    A = avatar(R, (0, 0, hz), 0.0, walk=t * 6 if t < 5.5 else None, expr="flat",
               look=0.0 if t < S[1] else -0.6, **MAIN)
    if t > S[1] + 0.2:
        rain3d(R, 0, 7.4, hz, t)
    R.flush(p)
    if 1.6 < t < S[1] + 0.2 and A["top"]:
        arrow_label(p, A["top"][0], A["top"][1] - 10, "ME", t)
    if t > S[1] + 0.9 and A["top"]:
        pill(p, A["top"][0] + 230, A["top"][1] + 120, "STRAIGHT 🚨", 38, (230, 40, 50), scale=pop(t, S[1] + 0.9))
    return {}


def room(R, wallc=(255, 225, 200), floorc=(180, 125, 85), back=7.0):
    ground(R, floorc)
    for k in range(-10, 10):
        strip(R, -40, 40, k * 1.6, k * 1.6 + 0.05, tuple(int(v * 0.9) for v in floorc), 0.01)
    wall(R, back, wallc)
    R.quad([(-40, 0, back - 0.05), (-40, 0.5, back - 0.05), (40, 0.5, back - 0.05), (40, 0, back - 0.05)],
           tuple(int(v * 0.8) for v in wallc), n=np.array([0, 0, -1.0]), bg=True, outline=False)


def couch(R, x, z, w=7.0, col=(90, 120, 200), yaw=0.0):
    M = ry(yaw); T = np.array([x, 0, z], float)
    dark = tuple(int(v * 0.85) for v in col)
    R.box((0, 0.75, 0), (w, 1.5, 2.4), col, M, T)
    R.box((0, 2.2, 1.0), (w, 2.4, 0.7), dark, M, T)
    R.box((-w / 2 - 0.3, 1.4, 0), (0.7, 1.6, 2.6), dark, M, T)
    R.box((w / 2 + 0.3, 1.4, 0), (0.7, 1.6, 2.6), dark, M, T)


def seated(R, x, z, yaw, a, b, s=1.0, cheer=False, t=0.0, look=0.0, gap=2.6):
    bob = abs(math.sin(t * 9)) * 0.35 if cheer else 0
    rv = np.array([math.cos(yaw), -math.sin(yaw)])
    arms_a = ((math.pi, 0.25), (math.pi, -0.25)) if cheer else ((0.0, 0.0), (0.25, 0.35))
    arms_b = ((math.pi, 0.25), (math.pi, -0.25)) if cheer else ((0.25, -0.35), (0.0, 0.0))
    A = avatar(R, (x - rv[0] * gap / 2, bob, z - rv[1] * gap / 2), yaw, s, sit=True, arms=arms_a, look=look,
               shadow=False, **a)
    B = avatar(R, (x + rv[0] * gap / 2, bob, z + rv[1] * gap / 2), yaw, s, sit=True, arms=arms_b, look=look,
               shadow=False, **b)
    return A, B


def tv3d(R, x, z, yaw, t):
    M = ry(yaw); T = np.array([x, 0, z], float)
    R.box((0, 1.0, 0), (3.0, 2.0, 1.4), (120, 80, 50), M, T)
    R.box((0, 3.6, 0), (4.6, 2.8, 0.3), (30, 30, 35), M, T)
    n = M @ np.array([0, 0, -1.0])
    fz = -0.17
    corners = [(-2.1, 2.4), (-2.1, 4.8), (2.1, 4.8), (2.1, 2.4)]
    R.quad([M @ np.array([cx, cy, fz]) + T for cx, cy in corners], (60, 170, 70), n=n, bias=-0.05, outline=False)
    for i in range(6):
        px = math.sin(t * 2 + i) * 1.7; py = 3.6 + math.cos(t * 1.6 + i * 2) * 0.9
        R.box(M @ np.array([px, py, fz - 0.02]) + T, (0.18, 0.18, 0.02), (230, 50, 50) if i % 2 else (50, 80, 230),
              bias=-0.1, outline=False)


def s2(p, t, sc):
    S = sc["starts"]
    if t < S[3] - 0.15:
        if t < S[1] - 0.1:
            lt = t; beat = 0
        elif t < S[2] - 0.1:
            lt = t - S[1]; beat = 1
        else:
            lt = t - S[2]; beat = 2
        sky(p, (255, 225, 200), (240, 200, 170))
        cam = Cam((lerp(-1.5, 1.5, lt / 2.5), 5.0, -9.5 + lt * 0.4), (0, 2.8, 2.5), fov=56)
        R = R3(cam)
        room(R)
        if beat == 0:
            wall_quad(R, -1.8, 1.8, 4.2, 6.8, 6.95, (255, 255, 255))
            R.text3d((0, 5.5, 6.9), "💕", 1.4)
            couch(R, 0, 3.4)
            seated(R, 0, 3.0, 0, dict(MOM, expr="smile", blush=True), dict(MOM_GF, expr="smile", blush=True))
            for k in range(3):
                u = (t * 0.6 + k / 3) % 1
                overlay_at(R, (math.sin(u * 7 + k) * 0.8, 6.0 + u * 2.5, 2.8),
                           lambda pp, pr, u=u: heart(pp, pr[0], pr[1], pr[2] * 0.4 * (0.6 + u), (255, 70, 120, int(255 * (1 - u)))))
            R.flush(p)
            pill(p, 540, 330, "MOM 💕 HER GIRLFRIEND", 50, (240, 80, 130), scale=pop(t, 0.15))
        elif beat == 1:
            couch(R, 1.6, 3.6, w=6.0, col=(120, 160, 90), yaw=0.45)
            tv3d(R, -4.2, 2.0, -0.9, t)
            cheer = (lt % 1.6) > 0.9
            seated(R, 1.6, 3.2, 0.45, dict(DAD, expr="laugh" if cheer else "smile"),
                   dict(DAD_BF, expr="laugh" if cheer else "smile"), cheer=cheer, t=t, look=0.5)
            R.flush(p)
            if cheer:
                p.text(540, 760, "GOOOAL! 🏈", 70, (255, 255, 255), stroke=7)
            pill(p, 540, 330, "DAD 💙 HIS BOYFRIEND", 50, (50, 110, 230), scale=pop(t, S[1]))
        else:
            wall_quad(R, -2.2, 2.2, 4.0, 6.9, 6.95, (255, 250, 240))
            R.text3d((0, 6.3, 6.9), "JUST MARRIED", 0.42, (200, 140, 40))
            R.text3d((0, 5.1, 6.9), "💍", 1.3)
            couch(R, 0, 3.4, col=(200, 110, 70))
            A, B = seated(R, 0, 3.0, 0, dict(UNCLE, expr="grin"), dict(UNCLE_H, expr="grin"))
            R.flush(p)
            rp = cam.proj((0, 2.4, 1.6))
            if rp:
                for k in range(4):
                    a = t * 3 + k * math.pi / 2
                    sparkle(p, rp[0] + math.cos(a) * 70, rp[1] + math.sin(a) * 70, 18 + 6 * math.sin(t * 8 + k), (255, 240, 150))
            pill(p, 540, 330, "UNCLE 💍 HIS HUSBAND", 50, (220, 150, 30), scale=pop(t, S[2]))
        return {}
    lt = t - S[3]
    sky(p, (255, 236, 205), (240, 200, 160))
    u = ease(lt / 4)
    cam = Cam((0, lerp(8.5, 6.2, u), lerp(-15, -9.5, u)), (0, lerp(3.2, 3.6, u), 2.0), fov=56)
    if lt > 1.9:
        cam = Cam((0.9, 4.7, lerp(-2.4, -1.6, ease((lt - 1.9) / 3))), (0, 4.3, 2.3), fov=52)
    R = R3(cam)
    room(R, (255, 230, 200), (160, 110, 70), back=9)
    R.box((0, 9.5, 2), (1.2, 0.6, 1.2), (255, 240, 170), outline=False)
    R.box((0, 1.55, 0), (16, 0.3, 3.4), (255, 255, 255))
    for lx in (-7.5, 7.5):
        for lz in (-1.4, 1.4):
            R.box((lx, 0.7, lz), (0.3, 1.4, 0.3), (120, 80, 50))
    people = [MOM, MOM_GF, DAD, None, DAD_BF, UNCLE, UNCLE_H]
    xs = [-7.2, -4.8, -2.4, 0, 2.4, 4.8, 7.2]
    for i, pp_ in enumerate(people):
        R.box((xs[i], 2.2, 3.0), (1.8, 2.6, 0.3), (150, 100, 60))
        R.box((xs[i], 1.0, 2.2), (1.8, 0.2, 1.8), (150, 100, 60))
        if pp_ is None:
            fork_up = (lt % 1.4) < 0.5
            avatar(R, (0, -0.3, 2.3), 0, sit=True, expr="flat", shadow=False,
                   arms=((0.2, 0), (2.0 if fork_up else 0.7, 0.45 if fork_up else 0)), **MAIN)
        else:
            avatar(R, (xs[i], -0.3, 2.3), 0, sit=True, shadow=False, look=0.5 if i < 3 else -0.5,
                   expr="smile" if (i + int(lt * 2)) % 3 else "laugh", **pp_)
        R.box((xs[i], 1.75, -0.3), (1.6, 0.08, 1.0), (245, 245, 250))
        R.box((xs[i], 1.84, -0.3), (1.0, 0.12, 0.6), (240, 160, 60) if xs[i] else (240, 190, 70))
    R.box((0, 1.95, -0.3), (0.4, 0.15, 0.4), (210, 50, 40))
    R.flush(p)
    hp = cam.proj((0, 5.3, 2.3))
    if hp:
        arrow_label(p, hp[0], hp[1] - 10, "ME 😐", lt)
    pill(p, 540, 330, "totally normal dinner", 46, (40, 40, 50), scale=pop(t, S[3] + 0.4))
    return {}


def classroom(R, t):
    room(R, (190, 225, 205), (200, 160, 110), back=8)
    wall_quad(R, -8.5, 3.5, 4.5, 9.0, 7.95, (150, 100, 60))
    wall_quad(R, -8.1, 3.1, 4.9, 8.6, 7.9, (40, 70, 55))
    R.text3d((-2.5, 7.8, 7.85), "CLASS OF 2026", 0.95, (240, 240, 230), layer="decals", bias=-0.2)
    R.text3d((0.3, 6.0, 7.85), "1 + 1 = 2", 0.7, (240, 240, 230), layer="decals", bias=-0.2)
    R.text3d((-5.3, 6.0, 7.85), "♥ ♥ ♥", 0.6, (255, 160, 190), layer="decals", bias=-0.2)


def desk3d(R, x, z):
    R.box((x, 2.0, z), (3.2, 0.25, 2.0), (180, 120, 70))
    for dx in (-1.4, 1.4):
        R.box((x + dx, 1.0, z), (0.2, 2.0, 1.8), (120, 90, 60))


def s3(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    sky(p, (190, 225, 205), (160, 205, 185))
    zoom = ease((t - S[2]) / 0.6) if t > S[2] else 0
    shake = 0.12 * math.sin(t * 60) if S[2] < t < S[2] + 0.4 else 0
    cam = Cam((lerp(0.5, -1.2, zoom) + shake, lerp(5.6, 5.2, zoom), lerp(-14.5, -10.5, zoom)),
              (lerp(0, -1.5, zoom), 4.6, 3), fov=56)
    d1 = E[1] - S[1]
    if S[1] <= t < S[1] + d1 / 2:
        cam = Cam((-1.0, 2.4, -6.5), (-3.0, 4.6, 3.0), fov=54)
    elif S[1] + d1 / 2 <= t < S[2]:
        cam = Cam((2.4, 4.8, -3.6), (3.6, 4.0, 1.6), fov=52)
    elif t >= S[2]:
        cam = Cam((-1.0, 4.9, -3.8 + 0.3 * (t - S[2])), (-2.2, 4.6, 1.2), fov=52)
    R = R3(cam)
    classroom(R, t)
    group = [(-5.0, 4.0, 0), (-2.9, 4.6, 2), (-1.2, 3.2, 4), (-4.2, 1.8, 6), (-2.2, 1.2, 3)]
    talker = 4
    tops = []
    for i, (gx, gz, fi) in enumerate(group):
        bob = abs(math.sin(t * 9 + i)) * 0.4
        expr, mt = "laugh", 0
        arms = ((math.pi, 0.3), (math.pi, -0.3)) if i == 0 else ((0, 0), (1.5, -0.3)) if i in (1, 4) else None
        if S[2] < t < E[2] and i == talker:
            expr, mt, bob = "talk", t, 0
        yaw = yaw_to(3.5 - gx, 0.5 - gz) * 0.6
        A = avatar(R, (gx, bob, gz), yaw, expr=expr, arms=arms, mouth_t=mt, **folk(fi))
        tops.append(A)
    avatar(R, (3.6, -0.3, 1.6), -0.25, sit=True, expr="frown", brow="sad", arms=((0.9, 0), (0.9, 0)), **MAIN)
    desk3d(R, 3.6, 0.2)
    rain3d(R, 3.6, 7.0, 0.6, t)
    R.flush(p)
    for k in range(5):
        u = (t * 1.2 + k * 0.21) % 1
        r = random.Random(k)
        hx, hy = 120 + r.random() * 420, 1250 - u * 160 - r.random() * 140
        p.text(hx, hy, "HA" * (1 + k % 2), 44 + 20 * (1 - u), (255, 255, 255, int(255 * (1 - u))), stroke=5)
    hp = cam.proj((3.6, 5.8, 1.6))
    if t < S[1] and hp:
        arrow_label(p, hp[0] + 120, hp[1] - 40, "ME", t)
    if t > S[1]:
        d1 = E[1] - S[1]
        pill(p, 760, 640, "WEIRD 🤨", 48, (240, 70, 70), scale=pop(t, S[1] + 0.3))
        pill(p, 330, 520, "R U BROKEN?? 🔧", 48, (250, 140, 30), scale=pop(t, S[1] + d1 * 0.33))
        if t > S[1] + d1 * 0.6:
            p.paste_rot(540, 1130, "NO STRAIGHTS IN THE GROUP CHAT 🚫", 32, (255, 255, 255), (30, 30, 40), 5,
                        scale=pop(t, S[1] + d1 * 0.6))
    if S[2] - 0.1 < t < E[2] + 0.8:
        bubble(p, 480, 330, "Bro is straight in 2026 💀", 54, tail=(-0.3, 1), scale=pop(t, S[2] - 0.1))
    return {}


def suitcase3d(R, x, z):
    R.box((x, 1.2, z), (1.4, 1.9, 0.8), (230, 60, 80))
    R.box((x, 1.2, z), (1.42, 0.2, 0.82), (180, 40, 60))
    R.box((x - 0.3, 2.6, z), (0.1, 0.9, 0.1), (60, 60, 70)); R.box((x + 0.3, 2.6, z), (0.1, 0.9, 0.1), (60, 60, 70))
    R.box((x, 3.05, z), (0.7, 0.12, 0.12), (60, 60, 70))
    for dx in (-0.5, 0.5):
        R.box((x + dx, 0.15, z), (0.3, 0.3, 0.3), (40, 40, 40))


def s4(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    sky(p)
    ex = lerp(-14, -1.2, ease((t - S[1]) / 2.6)) if t > S[1] else -20
    frozen = t > S[1] + 1.3
    u = ease((t - S[3]) / 0.8) if t > S[3] else 0
    ENV["fog"] = ((150, 110, 120), 16, 70)
    if t < S[1]:
        v = t / S[1]
        cam = Cam((lerp(-5, 3, v), 10, -21), (0, 3, 8), fov=54)
    elif t < S[2]:
        cam = Cam((ex + 4.5, 2.8, -8.5), (ex + 0.8, 3.8, 0), fov=52)
    elif t < S[3]:
        cam = Cam((0, 7.5, -19), (-0.5, 3.6, 3), fov=54)
    else:
        cam = Cam((2.0, 4.9, -6.6), (4.6, 4.7, -2.2), fov=50)
    R = R3(cam)
    street(R, t)
    spots = [(-7, 7.0, 0), (-4.2, 7.5, 1), (4.0, 7.2, 2), (6.8, 6.8, 3), (-1.0, 9.0, 4), (1.8, 9.2, 5)]
    marks = []
    for i, (fx, fz, fi) in enumerate(spots):
        yaw = yaw_to(ex - fx, 0 - fz) if frozen else math.sin(t + i) * 0.3
        A = avatar(R, (fx, 0, fz), yaw, expr="o" if frozen else "smile", **folk(fi))
        marks.append(A)
    walking = S[1] < t < S[1] + 2.6
    if t > S[1]:
        EA = avatar(R, (ex, 0, 0), yaw_to(1, 0) * 0.55 if walking else 0.2, walk=t * 7 if walking else None,
                    expr="smile", arms=((0, 0), (0.6, 0.2)), **EMILY)
        suitcase3d(R, ex + 2.2, 0.6)
    HA = avatar(R, (4.6, 0, -2.2), yaw_to(ex - 4.6, 2.2) if t > S[1] + 1 else 0.0,
                expr="o" if t > S[3] else "flat", **MAIN)
    R.flush(p)
    if frozen:
        for i, A in enumerate(marks):
            if A["top"]:
                p.text(A["top"][0], A["top"][1] - 30 * pop(t, S[1] + 1.3 + i * 0.05), "!", 80, (240, 40, 40), stroke=5)
    if t > S[1] and EA["top"]:
        if t > S[1] + 1.0:
            pill(p, EA["top"][0], EA["top"][1] - 40, "EMILY", 44, (255, 130, 80), scale=pop(t, S[1] + 1.0))
        if t > S[2]:
            sp = cam.proj((ex + 2.2, 1.6, 0.1))
            if sp:
                p.paste_rot(sp[0], sp[1], "FROM: ANOTHER CITY", 20, (40, 40, 40), (255, 245, 200), 8, scale=pop(t, S[2]))
    if t > S[3] + 0.3 and EA["head"]:
        for k in range(6):
            a = t * 2 + k * math.pi / 3
            sparkle(p, EA["head"][0] + math.cos(a) * 170, EA["head"][1] + 120 + math.sin(a) * 220, 22 + 8 * math.sin(t * 9 + k),
                    (255, 240, 120))
        pill(p, 540, 560, "WAIT… SHE'S STRAIGHT?! 😳", 44, (30, 30, 40), scale=pop(t, S[3] + 0.3))
    if False:
        u2 = pop(t, 0.2, 0.35)
        p.rect(0, 0, 1080, 1920, (0, 0, 0, 120))
        cx, cy, s = 540, 900, u2
        if s > 0.02:
            p.rect(cx - 220 * s, cy - 240 * s, cx + 220 * s, cy + 240 * s, (255, 255, 255), r=30 * s)
            p.rect(cx - 220 * s, cy - 240 * s, cx + 220 * s, cy - 110 * s, (230, 50, 60), r=30 * s)
            p.text(cx, cy - 175 * s, "MONDAY", 70 * s, (255, 255, 255))
            p.text(cx, cy + 50 * s, "!!!", 170 * s, (40, 40, 50))
    return {}


def s5(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if STORY:
        sky(p)
        ENV["fog"] = ((150, 110, 120), 14, 60)
    else:
        p.img.paste(gradient(("emo",), (255, 170, 210), (170, 140, 255)))
        rays(p, 540, 1000, t, (255, 255, 255, 40))
    hs = S[3] + 0.3
    ang = 0.0 if t < hs else (t - hs) * 0.18
    dist = 15.5 if t < hs else lerp(15.5, 11.5, ease((t - hs) / 2.5))
    cam = Cam((math.sin(ang) * dist, 5.2, -math.cos(ang) * dist), (0, 3.4, 0), fov=50)
    if S[1] <= t < S[2]:
        cam = Cam((-0.4, 5.0, -4.2), (2.1, 4.6, 0), fov=50)
    elif S[2] <= t < hs:
        cam = Cam((0.4, 5.0, -4.2), (-2.1, 4.6, 0), fov=50)
    R = R3(cam)
    if STORY:
        street(R, t)
    else:
        R.box((0, -0.25, 0), (14, 0.5, 8), (240, 150, 210), outline=False)
        for k in range(-3, 4):
            R.box((k * 2.0, 0.01, -4.0), (1.9, 0.02, 0.02), (255, 200, 235), outline=False)
    hero_x = lerp(-6.0, -2.1, ease(t / 1.6))
    if t > hs:
        hero_x = lerp(-2.1, -1.75, ease((t - hs) / 0.5))
    emily_x = 2.1 if t < hs else lerp(2.1, 1.75, ease((t - hs) / 0.5))
    cry = t > S[2] + 0.2
    shaking = t > hs + 0.3
    hand = (1.35 + (math.sin(t * 9) * 0.15 if shaking else 0), -0.55)
    harms = ((0, 0), hand) if t > hs else None
    earms = ((hand[0], 0.55), (0, 0)) if t > hs else None
    HA = avatar(R, (hero_x, 0, 0), -0.75 if t > 1.6 else yaw_to(1, 0) * 0.8, walk=t * 7 if t < 1.6 else None,
                expr="wobble" if cry and t < hs else ("grin" if t > hs else ("talk" if t < E[0] else "o")),
                brow="sad" if cry and t < hs else None, tear=clamp((t - S[2]) / 0.8) if cry else 0,
                mouth_t=t, arms=harms, blush=cry, **MAIN)
    EA = avatar(R, (emily_x, 0, 0), 0.75, expr="talk" if S[1] < t < E[1] else "smile", mouth_t=t, arms=earms, **EMILY)
    R.flush(p)
    if S[0] + 0.6 < t < S[1] - 0.05 and HA["top"]:
        bubble(p, 380, HA["top"][1] - 150, "Are you… actually straight?", 48, tail=(-0.3, 1), maxw=560,
               scale=pop(t, S[0] + 0.6))
    if S[1] < t < S[2] + 0.6 and EA["top"]:
        bubble(p, 760, EA["top"][1] - 120, "Yes. 🙂", 66, tail=(0, 1), scale=pop(t, S[1]))
    if cry and t < hs and HA["top"]:
        p.text(HA["top"][0] + 140, HA["top"][1] - 40, "😭", 90)
    if t > hs:
        hp = cam.proj((0, 3.5, -0.5))
        if hp:
            u = t - hs
            for k in range(10):
                a = k * math.pi / 5 + u
                rr = 60 + (u * 300) % 260
                sparkle(p, hp[0] + math.cos(a) * rr, hp[1] + math.sin(a) * rr, 26 * (1 - ((u * 300) % 260) / 300), (255, 255, 255))
            star(p, hp[0], hp[1], 34 + 6 * math.sin(t * 10), (255, 240, 120, 220), t)
        p.text(540, 560, "FINALLY…", 100 * pop(t, hs + 0.2), (255, 255, 255), stroke=8, sfill=(150, 60, 140))
        p.text(540, 700, "ANOTHER ONE 😭", 72 * pop(t, hs + 0.6), (255, 255, 255), stroke=7, sfill=(150, 60, 140))
    return {}


def town_hall(R, t):
    room(R, (130, 65, 75), (95, 55, 50), back=9)
    for k in range(-3, 4):
        R.box((k * 4.0, 6, 8.4), (1.0, 12, 1.0), (160, 85, 95))
    R.box((0, 0.5, 4.5), (18, 1.0, 6), (130, 75, 60))


def podium3d(R, x, z, label):
    R.box((x, 2.0, z), (3.0, 3.0, 1.6), (120, 75, 45))
    R.box((x, 3.6, z), (3.4, 0.25, 1.9), (150, 95, 55))
    R.text3d((x, 2.2, z - 0.85), label, 0.42, (255, 220, 150), layer="items", bias=-0.6)
    R.box((x + 0.6, 4.2, z - 0.4), (0.08, 1.2, 0.08), (40, 40, 40))
    R.box((x + 0.6, 4.95, z - 0.5), (0.3, 0.4, 0.3), (60, 60, 70))


def crowd3d(R, t, still=False, n=7):
    for i in range(n):
        x = -7.5 + i * 2.5
        z = -4.5 - (i % 2) * 1.4
        bob = 0 if still else abs(math.sin(t * 5 + i)) * 0.25
        avatar(R, (x, bob, z), math.pi, arms=((0, 0), (0, 0)), **folk(i))


def s6(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    if t < S[1] - 0.1:
        sky(p, (40, 40, 100), (180, 100, 140))
        cam = Cam((0, 5.5, -14 + t * 0.6), (0, 4.5, 6), fov=54)
        if t < S[1] * 0.5:
            cam = Cam((-0.5 + t * 0.4, 3.6, 4.5), (0.2, 3.3, 11), fov=50)
        R = R3(cam)
        street(R, t, eyes=True, night=True, look=math.sin(t * 2.5))
        avatar(R, (-1.5, 0, 1.0), 0.4, expr="o", **MAIN)
        avatar(R, (1.5, 0, 1.0), -0.4, expr="o", **EMILY)
        R.flush(p)
        for i in range(25):
            r = random.Random(i)
            p.circ(r.random() * 1080, r.random() * 500, 3, (255, 255, 255, 200))
        p.text(540, 520, "👀", 150 * pop(t, 0.3))
        return {}
    if t < S[2] - 0.1:
        lt = t - S[1]
        sky(p, (190, 225, 205), (160, 205, 185))
        cam = Cam((0, 7.5, -15 + lt), (0, 3.2, 2), fov=56)
        R = R3(cam)
        classroom(R, t)
        pairs = [(-4.6, 4.0, 0, 1), (4.6, 4.0, 2, 3), (-4.4, -1.0, 4, 5), (4.4, -1.0, 6, 7)]
        tops = []
        for k, (x, z, a, b) in enumerate(pairs):
            A = avatar(R, (x - 1.3, 0, z), -0.6, expr="flat", brow="sus", arms=((0, 0), (2.7, -0.4)), **folk(a))
            avatar(R, (x + 1.3, 0, z), 0.6, expr="o", **folk(b))
            tops.append(A["top"])
        avatar(R, (-1.2, 0, 1.6), 0.3, expr="flat", **MAIN)
        avatar(R, (1.2, 0, 1.6), -0.3, expr="flat", **EMILY)
        R.flush(p)
        for k, tp in enumerate(tops):
            if tp:
                pill(p, tp[0] + 60, tp[1] - 20, "psst…", 36, (255, 255, 255), (40, 40, 40), scale=pop(lt, 0.1 + k * 0.15))
        return {}
    if t < S[3] - 0.1:
        lt = t - S[2]
        sky(p, (225, 215, 190), (190, 175, 150))
        cam = Cam((lerp(-2, 1, lt / 2), 5.6, -10), (0, 4.2, 4), fov=56)
        R = R3(cam)
        room(R, (225, 215, 190), (120, 90, 70), back=7)
        wall_quad(R, -4.5, 4.5, 3.8, 8.6, 6.95, (190, 140, 90))
        R.text3d((0, 8.0, 6.9), "CASE FILE: STRAIGHT?!", 0.5, (120, 20, 20))
        for px_ in (-2.3, 2.3):
            wall_quad(R, px_ - 1.3, px_ + 1.3, 4.4, 7.4, 6.9, (255, 255, 255))
            R.text3d((px_, 6.1, 6.85), "🙂" if px_ < 0 else "😊", 1.3)
            R.text3d((px_, 4.8, 6.85), "SUSPECT" + (" #1" if px_ < 0 else " #2"), 0.3, (40, 40, 40))
        R.text3d((0, 5.6, 6.85), "???", 0.8, (230, 30, 30))
        A = avatar(R, (0.2, 0, 1.2), 0.15, expr="flat", brow="sus", hat="detective", mustache=(80, 60, 40),
                   arms=((0, 0), (2.3, -0.2)), **folk(7, glasses=False))
        R.flush(p)
        p1, p2 = cam.proj((-2.3, 7.2, 6.85)), cam.proj((2.3, 7.2, 6.85))
        if p1 and p2:
            p.line([(p1[0], p1[1]), (540, (p1[1] + p2[1]) / 2 + 30 + math.sin(t * 3) * 4), (p2[0], p2[1])], (230, 30, 30), 5)
        if A["hand_r"]:
            hx, hy = A["hand_r"][0], A["hand_r"][1]
            p.line([(hx, hy), (hx + 40, hy - 70)], (100, 70, 40), 14)
            p.circ(hx + 60, hy - 110, 58, (200, 230, 255, 120), outline=(60, 60, 70), w=10)
        p.paste_rot(540, 1180, "INVESTIGATION IN PROGRESS", 36, (20, 20, 20), (255, 220, 0), -4, scale=pop(lt, 0.2))
        return {}
    lt = t - S[3]
    sky(p, (120, 60, 70), (60, 30, 40))
    cam = Cam((math.sin(t * 40) * 0.05, 11.0, -15 + lt * 0.5), (0, 4.4, 4), fov=54)
    R = R3(cam)
    town_hall(R, t)
    avatar(R, (0, 1.0, 5.6), 0, expr="talk", mouth_t=t, brow="angry",
           arms=((math.pi * 0.85 + math.sin(t * 8) * 0.25, 0.2), (0, 0)), **MAYOR)
    podium3d(R, 0, 3.6, "TOWN HALL")
    crowd3d(R, t)
    R.flush(p)
    if int(t * 4) % 2 == 0:
        p.rect(0, 0, 1080, 1920, (255, 0, 0, 55))
    p.paste_rot(540, 380, "🚨 EMERGENCY MEETING 🚨", 54, (255, 255, 255), (200, 20, 30), 0, scale=pop(lt, 0.1))
    return {}


def s7(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    freeze_t = E[1] + 0.15
    frozen = freeze_t < t < S[3]
    tt = freeze_t if frozen else t
    if t < S[3]:
        sky(p, (120, 60, 70), (60, 30, 40))
        u = ease((t - S[1]) / 1.5) if t > S[1] else 0
        cam = Cam((0, 11.0, -16), (0, 4.2, 4), fov=54)
        ex_ = lerp(11, 0.4, ease((t - 0.5) / 2.6))
        if frozen or t >= freeze_t:
            pass
        elif t < 3.1:
            cam = Cam((ex_ - 2.0, 4.4, -1.5), (ex_, 5.4, 5.6), fov=52)
        elif t < S[1]:
            cam = Cam((0.4, 5.6, -1.8), (0.4, 5.4, 5.6), fov=52)
        else:
            cam = Cam((-1.0, 6.3, 0.6), (0.4, 5.9, 5.6), fov=50)
        R = R3(cam)
        town_hall(R, tt)
        ex = lerp(11, 0.4, ease((t - 0.5) / 2.6))
        mx = lerp(0, -4.5, ease((t - 1.0) / 1.5))
        avatar(R, (mx, 1.0, 5.4), 0.35, expr="shock" if t > freeze_t else "flat",
               brow=None if t > freeze_t else "sus", **MAYOR)
        walking = t < 3.1
        speaking = S[1] < t < E[1]
        grab = t > E[0] - 1.4
        EA = avatar(R, (ex, 1.0, 5.6), yaw_to(-1, 0) * 0.9 if walking else 0.0, walk=tt * 7 if walking else None,
                    expr="talk" if speaking else "smile", mouth_t=t, arms=((0, 0), (2.2, 0.35)) if grab else None,
                    **EMILY)
        podium3d(R, 0.4, 3.6, "TOWN MEETING")
        crowd3d(R, tt, still=frozen)
        R.flush(p)
        if S[1] - 0.1 < t < freeze_t + 0.2:
            bubble(p, 540, 420, "Actually, I'm moving here permanently.", 52, tail=(0, 1), maxw=780, scale=pop(t, S[1] - 0.1))
        if frozen:
            for i in range(7):
                hp = cam.proj((-7.5 + i * 2.5, 6.4, -4.5 - (i % 2) * 1.4))
                if hp:
                    p.text(hp[0], hp[1], "…", 70, (255, 255, 255), stroke=4)
            p.text(540, 360, "*silence*", 66, (255, 255, 255), stroke=6)
            p.text(880, 1250, "🦗", 90)
        return dict(gray=frozen)
    lt = t - S[3]
    sky(p, (120, 60, 70), (60, 30, 40))
    cam = Cam((0, 6.0, -12), (0, 5.2, 4), fov=56)
    R = R3(cam)
    town_hall(R, t)
    R.box((0, 9.2, 7.8), (10.6, 5.0, 0.3), (255, 210, 60))
    R.box((0, 9.2, 7.55), (10.0, 4.4, 0.3), (25, 25, 35))
    num = "1" if lt < 1.6 else "2"
    s_ = 1.0 if lt < 1.6 else pop(lt, 1.6, 0.35)
    R.text3d((0, 10.5, 7.2), "STRAIGHT POPULATION", 0.6, (255, 210, 60), layer="items", bias=-1)
    R.text3d((0, 8.6, 7.2), num, 3.0 * max(0.3, s_), (255, 255, 255), layer="items", bias=-1)
    j1 = abs(math.sin(t * 7)) * 1.2 if lt > 1.6 else 0
    j2 = abs(math.sin(t * 7 + 1.2)) * 1.2 if lt > 1.6 else 0
    up = ((math.pi, 0.3), (math.pi, -0.3))
    avatar(R, (-1.8, j1, 0), 0.25, expr="grin", arms=up, **MAIN)
    avatar(R, (1.8, j2, 0), -0.25, expr="grin", arms=up, **EMILY)
    R.flush(p)
    for k in range(40):
        r = random.Random(k)
        cx = r.random() * 1080 + math.sin(t * 2 + k) * 30
        cy = (r.random() * 1920 + lt * 420 * (0.6 + r.random())) % 1920
        p.rect(cx, cy, cx + 16, cy + 26, RAINBOW[k % 6])
    if lt > 1.6:
        p.text(540, 1060, "HISTORIC 📈", 64 * pop(lt, 1.9), (255, 255, 255), stroke=6)
    return {}


def bench3d(R, x, z, w=8):
    R.box((x, 1.4, z), (w, 0.25, 2.0), (190, 125, 70))
    R.box((x, 2.6, z + 1.0), (w, 1.2, 0.25), (170, 110, 60))
    for dx in (-w / 2 + 0.5, w / 2 - 0.5):
        R.box((x + dx, 0.7, z), (0.3, 1.4, 1.8), (60, 60, 70))


def s8(p, t, sc):
    S, E = sc["starts"], sc["ends"]
    title_t = E[-1] + 0.45
    if t >= title_t:
        lt = t - title_t
        p.img.paste(gradient(("title",), (10, 8, 18), (30, 10, 40)))
        rays(p, 540, 900, t, (255, 255, 255, 14), 18)
        s_ = pop(lt, 0.0, 0.45)
        sh = math.sin(t * 50) * 8 * max(0, 1 - lt * 2)
        for txt, y, sz in (("THE", 720, 90), ("STRAIGHT", 860, 150), ("ALLIANCE", 1020, 150)):
            p.text(540 + sh, y, txt, sz * s_, (255, 255, 255), stroke=10, sfill=(160, 40, 220))
        p.text(540, 1250, "💀", 220 * pop(lt, 0.35, 0.4))
        return {}
    sky(p)
    ENV["fog"] = ((150, 110, 120), 14, 60)
    power = t > S[2]
    sh = 0.15 * math.sin(t * 55) if power else 0
    cam = Cam((sh, 5.4, -12 + min(t, 5) * 0.3), (0, 3.4, 2), fov=56)
    if S[1] - 0.2 <= t < S[1] + 0.9:
        mx_ = lerp(12, 5.0, ease((t - S[1] + 0.2) / 0.8))
        cam = Cam((mx_ - 3.6, 5.0, 0.0), (mx_, 4.8, 5.0), fov=52)
    elif power:
        cam = Cam((sh, 1.8, -6.5), (0, 4.2, 2.1), fov=56)
    R = R3(cam)
    ground(R, (110, 195, 100))
    strip(R, -40, 40, -3.5, -1.5, (220, 200, 160))
    tree(R, -7, 6, 1.2); tree(R, 7.5, 5, 1.1); tree(R, -3, 12, 1.0); tree(R, 4, 14, 1.3)
    cloud3d(R, -4 + (t * 0.5) % 20, 15, 30)
    banned = t > S[1] + 0.9
    split = ease((t - S[1] - 1.1) / 0.6) if banned else 0
    bench3d(R, 0, 2.2)
    laugh = t < S[1]
    hx, ex = lerp(-1.4, -3.2, split), lerp(1.4, 3.2, split)
    glow = (255, 230, 80) if power else None
    expr = "laugh" if laugh else ("shock" if not power else "flat")
    avatar(R, (hx, -0.05, 2.1), 0.2 if laugh else 0, sit=True, expr=expr, glow=glow, eye_glow=power,
           brow="angry" if power else None, shadow=False, **MAIN)
    avatar(R, (ex, -0.05, 2.1), -0.2 if laugh else 0, sit=True, expr=expr, glow=glow, eye_glow=power,
           brow="angry" if power else None, shadow=False, **EMILY)
    if t > S[1] - 0.2:
        mx = lerp(12, 5.0, ease((t - S[1] + 0.2) / 0.8))
        if power:
            mx = lerp(5.0, 6.0, ease((t - S[2]) / 0.5))
        walking = t < S[1] + 0.6
        avatar(R, (mx, 0, 5.0), yaw_to(-1, 0) * 0.7 if walking else -0.4, walk=t * 7 if walking else None,
               expr="shock" if power else "talk", mouth_t=t, brow=None if power else "angry",
               arms=((math.pi * 0.7, 0.2), (0, 0)) if not power else ((math.pi, 0.3), (math.pi, -0.3)), **MAYOR)
    if banned:
        R.box((0, 2.5, 1.6), (0.25, 5.0, 0.25), (90, 70, 50))
        R.box((0, 5.2, 1.5), (4.6, 1.3, 0.15), (200, 30, 40))
        R.text3d((0, 5.2, 1.4), "NO SITTING TOGETHER 🚫", 0.36, (255, 255, 255), layer="items", bias=-0.3)
    R.flush(p)
    if laugh:
        for k in range(5):
            a = t * 2 + k * 1.25
            sparkle(p, 540 + math.cos(a) * 280, 980 + math.sin(a) * 140, 18, (255, 255, 255))
        pill(p, 540, 700, "FRIENDS 🤝", 62, (60, 170, 110), scale=pop(t, 0.3))
    if banned and t < S[2] + 0.2:
        sc_ = 1 + 1.6 * (1 - ease((t - S[1] - 0.7) / 0.2))
        p.paste_rot(540, 560, "BANNED", 110, (220, 30, 40), (255, 255, 255, 0), 12, scale=sc_, outline=(220, 30, 40))
    if power:
        lt = t - S[2]
        for k in range(6):
            r = random.Random(int(t * 12) + k)
            x0 = r.random() * 1080; y0 = 700 + r.random() * 400
            pts = [(x0, y0)]
            for j in range(4):
                pts.append((pts[-1][0] + r.uniform(-60, 60), pts[-1][1] + 70))
            p.line(pts, (255, 255, 150), 8)
        p.text(540, 520, "TOO POWERFUL ⚡", 86 * pop(lt, 0.3), (255, 240, 90), stroke=8, sfill=(80, 30, 120))
    return dict(cap_y=1600)


sa.SCENE_FUNCS[:] = [s1, s2, s3, s4, s5, s6, s7, s8]

if __name__ == "__main__":
    if "--out" not in sys.argv:
        sys.argv += ["--out", os.path.join(sa.HERE, "the_straight_alliance_reel_3d.mp4")]
    sa.main()
