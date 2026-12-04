"""Brickford: original blocky-town story, built and animated from scratch in Blender (bpy).
Usage: python build.py [out.blend]
"""
import bpy, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
FPS = 30
END_T = 39.5
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.render.fps = FPS
SC.frame_start = 1
SC.frame_end = int(round(END_T * FPS))

CUTS = set()


def F(t):
    return int(round(t * FPS)) + 1


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


_MATS = {}


def mat(color, rough=0.45):
    key = (color, rough)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new("m_" + color.strip("#"))
    m.diffuse_color = hexc(color)
    m.roughness = rough
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexc(color)
    _MATS[key] = m
    return m


def img_mat(path):
    key = ("img", path)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new("img_" + os.path.basename(path))
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes.active = tex
    m.roughness = 0.6
    _MATS[key] = m
    return m


def box(name, size, loc=(0, 0, 0), color="#888888", parent=None, origin="center", m=None):
    """Box mesh. origin='bottom' puts the object origin at the bottom face centre."""
    sx, sy, sz = (s / 2 for s in size)
    z0, z1 = (-sz, sz) if origin == "center" else (0, 2 * sz)
    if origin == "top":
        z0, z1 = -2 * sz, 0
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m or mat(color))
    ob.parent = parent
    ob.location = loc
    return ob


def plane(name, w, h, loc, m, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UV")
    uv = me.uv_layers[0].data
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv[i].uv = c
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    ob.parent = parent
    ob.location = loc
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


# ---------------------------------------------------------------- keyframes
LINEAR = set()


def K(ob, path, t, val, lin=False):
    setattr(ob, path, val)
    ob.keyframe_insert(path, frame=F(t))
    if lin:
        LINEAR.add((ob.name, path, F(t)))


def Kf(ob, path, frame, val):
    setattr(ob, path, val)
    ob.keyframe_insert(path, frame=frame)


def fcurves_of(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves) if cb else []
    except Exception:
        return list(act.fcurves)


def finalize_curves():
    cuts = sorted(CUTS)
    for ob in bpy.data.objects:
        is_cam = ob.type == "CAMERA" or ob.name.endswith("_tgt")
        for fc in fcurves_of(ob):
            kps = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for i, k in enumerate(kps):
                fr = int(round(k.co.x))
                if (ob.name, fc.data_path, fr) in LINEAR:
                    k.interpolation = "LINEAR"
                if not is_cam and i + 1 < len(kps):
                    nxt = int(round(kps[i + 1].co.x))
                    if any(fr < c <= nxt for c in cuts):
                        k.interpolation = "CONSTANT"  # hold across a cut
            fc.update()


# ---------------------------------------------------------------- world
def setup_render():
    SC.render.engine = "BLENDER_WORKBENCH"
    SC.render.resolution_x, SC.render.resolution_y = 1080, 1920
    SC.render.resolution_percentage = 100
    SC.display.render_aa = "8"
    sh = SC.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE"
    sh.show_shadows = True
    sh.shadow_intensity = 0.45
    sh.show_cavity = True
    sh.cavity_type = "WORLD"
    sh.cavity_ridge_factor = 0.6
    sh.cavity_valley_factor = 0.8
    sh.show_specular_highlight = True
    SC.display.light_direction = (0.45, -0.35, 0.82)
    SC.display.shadow_shift = 0.05
    SC.view_settings.view_transform = "Standard"
    SC.view_settings.exposure = 0.55
    w = bpy.data.worlds.new("sky")
    w.color = hexc("#7EC8F5")[:3]
    SC.world = w
    SC.render.image_settings.file_format = "PNG"
    SC.render.image_settings.color_mode = "RGB"


FH = 6.0  # floor height


def house(name, x, y, floors, wall, roof, face=-1, extra=0, width=9.0, depth=8.0, trim="#FFFFFF"):
    """A house with `floors` visible floors and `extra` hidden ones ready to pop in."""
    root = empty(name, (x, y, 0))
    root.rotation_euler.z = 0 if face < 0 else math.pi
    fl = []
    for i in range(floors + extra):
        f = box(f"{name}_f{i}", (width, depth, FH), (0, 0, i * FH), wall, root, "bottom")
        for wx in (-width / 4, width / 4):
            if i == 0 and wx > 0:
                box(f"{name}_door", (1.9, 0.3, 4.2), (wx, -depth / 2 - 0.05, 0), "#7A4B2A", f, "bottom")
                box(f"{name}_knob", (0.25, 0.3, 0.25), (wx - 0.6, -depth / 2 - 0.25, 2.1), "#F2C230", f)
                continue
            box(f"{name}_wfr{i}{wx}", (2.6, 0.2, 2.8), (wx, -depth / 2 - 0.02, 1.4), trim, f, "bottom")
            box(f"{name}_win{i}{wx}", (2.1, 0.25, 2.3), (wx, -depth / 2 - 0.08, 1.65), "#3E6E9E", f, "bottom")
        box(f"{name}_band{i}", (width + 0.3, depth + 0.3, 0.35), (0, 0, FH - 0.35), trim, f, "bottom")
        if i >= floors:
            f.scale = (0.001, 0.001, 0.001)
        fl.append(f)
    rf = empty(f"{name}_roofpivot", (0, 0, floors * FH), root)
    box(f"{name}_roof", (width + 1.0, depth + 1.0, 1.2), (0, 0, 0), roof, rf, "bottom")
    box(f"{name}_roof2", (width - 2.0, depth - 2.0, 1.2), (0, 0, 1.2), roof, rf, "bottom")
    box(f"{name}_chim", (1.2, 1.2, 2.0), (width / 3, depth / 5, 1.2), "#9C5A3C", rf, "bottom")
    return root, fl, rf


def pop_floor(h, i, t):
    root, fl, rf = h
    f = fl[i]
    K(f, "scale", t - 0.01, (0.001, 0.001, 0.001))
    K(f, "scale", t + 0.07, (1.12, 1.12, 1.18))
    K(f, "scale", t + 0.16, (1, 1, 1))
    K(rf, "location", t - 0.01, (0, 0, i * FH))
    K(rf, "location", t + 0.09, (0, 0, (i + 1) * FH + 0.4))
    K(rf, "location", t + 0.16, (0, 0, (i + 1) * FH))


def tree(x, y, s=1.0):
    t = box(f"trunk{x}_{y}", (0.9 * s, 0.9 * s, 3 * s), (x, y, 0), "#7A4B2A", origin="bottom")
    box(f"leaf{x}_{y}", (4 * s, 4 * s, 3.6 * s), (0, 0, 3 * s), "#3FA34D", t, "bottom")
    box(f"leaf2{x}_{y}", (2.6 * s, 2.6 * s, 1.6 * s), (0, 0, 6.6 * s), "#56BF5F", t, "bottom")


def build_town():
    box("ground", (900, 900, 1), (0, 0, -0.5), "#6CC24A")
    box("road", (900, 10, 0.06), (0, -1, 0.0), "#4A4E57", origin="bottom")
    for x in range(-200, 201, 8):
        box(f"dash{x}", (4, 0.5, 0.08), (x, -1, 0.0), "#F2D04B", origin="bottom")
    box("walkN", (900, 4, 0.25), (0, 6, 0), "#C9CDD3", origin="bottom")
    box("walkS", (900, 4, 0.25), (0, -8, 0), "#C9CDD3", origin="bottom")
    box("crossing_bg", (8, 10, 0.07), (8, -1, 0), "#4A4E57", origin="bottom")
    for i in range(5):
        box(f"zebra{i}", (7, 1.0, 0.09), (8, -5 + i * 2.0, 0), "#F4F4F4", origin="bottom")

    H = {}
    H["max"] = house("maxhouse", -18, 12.5, 1, "#7FB7E8", "#C2483C", extra=12)
    # rich neighbour tower: 40 floors
    tw = empty("tower", (0, 13, 0))
    for i in range(40):
        f = box(f"tw_f{i}", (11, 9, FH), (0, 0, i * FH), "#F3EBD8" if i % 2 else "#E9DDC2", tw, "bottom")
        for wx in (-3.3, 0, 3.3):
            if i == 0 and wx == 0:
                box("tw_door", (2.6, 0.3, 4.6), (0, -4.6, 0), "#D4A62A", f, "bottom")
                continue
            box(f"tw_w{i}{wx}", (2.2, 0.25, 3.2), (wx, -4.58, 1.3), "#4C86C6", f, "bottom")
        box(f"tw_band{i}", (11.4, 9.4, 0.4), (0, 0, FH - 0.4), "#D4A62A", f, "bottom")
    box("tw_top", (12, 10, 1.4), (0, 0, 40 * FH), "#D4A62A", tw, "bottom")
    H["tower"] = tw
    pot = empty("pot", (0, 8.6, 40 * FH + 1.4))
    box("pot_body", (3.2, 3.2, 2.8), (0, 0, 0), "#B8663A", pot, "bottom")
    box("pot_soil", (2.8, 2.8, 0.3), (0, 0, 2.8), "#5A3A22", pot, "bottom")
    box("pot_plant", (1.8, 1.8, 2.4), (0, 0, 3.0), "#3FA34D", pot, "bottom")
    H["pot"] = pot
    H["grandma"] = house("granhouse", 18, 12.5, 2, "#F2A7C3", "#7B4FA0", extra=1)
    H["gus"] = house("gushouse", 36, 12.5, 3, "#A6D98C", "#3F6E3A")
    house("h_w1", -36, 12.5, 2, "#F6D06B", "#C2483C")
    house("h_w2", -54, 12.5, 4, "#C9A0E8", "#4A3F80")
    house("h_e1", 54, 12.5, 2, "#F49B6B", "#7A4B2A")
    house("h_w3", -72, 12.5, 3, "#9FE0D8", "#2F6F6A")
    house("h_e2", 72, 12.5, 5, "#E8E8E8", "#3E6E9E")
    for i, x in enumerate(range(-72, 80, 18)):
        if x in (-18, 0):
            continue
        house(f"s{i}", x, -26, random.choice([1, 2, 2, 3, 4]),
              random.choice(["#F6D06B", "#7FB7E8", "#F2A7C3", "#A6D98C", "#F49B6B", "#E8E8E8"]),
              random.choice(["#C2483C", "#3F6E3A", "#4A3F80", "#7A4B2A"]), face=1)
    for x in (-27, -9, 9, 27, 45, -45, 63, -63):
        tree(x, 9.5, 0.8)
    for x in (-62, -40, 26, 46):
        tree(x, -13, 0.9)
    # far hills
    for i in range(12):
        a = i / 12 * math.tau
        box(f"hill{i}", (160, 160, 12 + 10 * (i % 3)), (380 * math.cos(a), 380 * math.sin(a), 0),
            "#5BAF4A" if i % 2 else "#4E9E43", origin="bottom").rotation_euler.z = a
    return H


# ---------------------------------------------------------------- characters
EXPRS = ["happy", "joy", "sad", "shock", "angry", "scared", "calm"]


class Char:
    def __init__(self, key, shirt, pants, hair, hair_style, skin, scale=1.0):
        self.key = key
        self.root = empty(key)
        self.root.scale = (scale,) * 3
        r = self.root
        self.hipL = empty(key + "_hipL", (-0.5, 0, 2.0), r)
        self.hipR = empty(key + "_hipR", (0.5, 0, 2.0), r)
        box(key + "_legL", (0.98, 1.0, 2.0), (0, 0, -1.0), pants, self.hipL)
        box(key + "_legR", (0.98, 1.0, 2.0), (0, 0, -1.0), pants, self.hipR)
        box(key + "_shoeL", (1.02, 1.1, 0.35), (0, -0.04, -2.0), "#2B2B33", self.hipL, "bottom")
        box(key + "_shoeR", (1.02, 1.1, 0.35), (0, -0.04, -2.0), "#2B2B33", self.hipR, "bottom")
        self.torso = empty(key + "_torso", (0, 0, 2.0), r)
        box(key + "_body", (2.0, 1.0, 2.0), (0, 0, 1.0), shirt, self.torso)
        self.shL = empty(key + "_shL", (-1.5, 0, 3.8), r)
        self.shR = empty(key + "_shR", (1.5, 0, 3.8), r)
        box(key + "_armL", (0.98, 1.0, 2.0), (0, 0, -0.8), skin, self.shL)
        box(key + "_armR", (0.98, 1.0, 2.0), (0, 0, -0.8), skin, self.shR)
        box(key + "_slvL", (1.04, 1.06, 0.9), (0, 0, -0.25), shirt, self.shL)
        box(key + "_slvR", (1.04, 1.06, 0.9), (0, 0, -0.25), shirt, self.shR)
        self.neck = empty(key + "_neck", (0, 0, 4.0), r)
        box(key + "_head", (1.25, 1.2, 1.2), (0, 0, 0.62), skin, self.neck)
        self.faces = {}
        for e in EXPRS:
            p = plane(f"{key}_face_{e}", 1.18, 1.14, (0, -0.605, 0.62),
                      img_mat(os.path.join(TEX, f"face_{key}_{e}.png")), self.neck)
            self.faces[e] = p
        hc = hair
        if hair_style == "spiky":
            box(key + "_hair", (1.35, 1.32, 0.35), (0, 0.03, 1.22), hc, self.neck, "bottom")
            box(key + "_hairb", (1.35, 0.3, 1.0), (0, 0.55, 0.55), hc, self.neck, "bottom")
            for i, dx in enumerate((-0.4, 0.05, 0.45)):
                s = box(f"{key}_spike{i}", (0.45, 0.6, 0.55), (dx, -0.05 + 0.1 * i, 1.5), hc, self.neck, "bottom")
                s.rotation_euler.y = 0.35 * (i - 1)
            box(key + "_fringe", (1.35, 0.25, 0.28), (0, -0.55, 1.08), hc, self.neck, "bottom")
        elif hair_style == "bun":
            box(key + "_hair", (1.35, 1.32, 0.3), (0, 0.03, 1.22), hc, self.neck, "bottom")
            box(key + "_hairb", (1.35, 0.3, 1.1), (0, 0.55, 0.4), hc, self.neck, "bottom")
            box(key + "_bun", (0.7, 0.7, 0.6), (0, 0.3, 1.5), hc, self.neck, "bottom")
        elif hair_style == "cap":
            box(key + "_cap", (1.38, 1.34, 0.45), (0, 0.03, 1.15), hc, self.neck, "bottom")
            box(key + "_brim", (1.3, 0.8, 0.15), (0, -0.85, 1.15), hc, self.neck, "bottom")
        elif hair_style == "short":
            box(key + "_hair", (1.33, 1.3, 0.3), (0, 0.03, 1.22), hc, self.neck, "bottom")
            box(key + "_hairb", (1.33, 0.3, 0.8), (0, 0.55, 0.7), hc, self.neck, "bottom")
        elif hair_style == "tophat":
            box(key + "_hat", (1.0, 1.0, 1.1), (0, 0, 1.22), "#1E1E24", self.neck, "bottom")
            box(key + "_hatbrim", (1.6, 1.6, 0.12), (0, 0, 1.22), "#1E1E24", self.neck, "bottom")
        self.expr_now = None

    joints = property(lambda s: [s.hipL, s.hipR, s.shL, s.shR, s.neck, s.torso])

    def expr(self, t, e):
        for k, p in self.faces.items():
            Kf(p, "hide_render", F(t), k != e)

    def place(self, t, loc, rz=0.0, e="happy", rx=0.0):
        """Shot setup: put the character somewhere, reset the pose."""
        K(self.root, "location", t, Vector(loc))
        K(self.root, "rotation_euler", t, (rx, 0, rz))
        for j in self.joints:
            K(j, "rotation_euler", t, (0, 0, 0))
        self.expr(t, e)

    def park(self, t):
        self.place(t, (600, 600, -50))

    # --- actions
    def walk(self, t0, t1, p0, p1, step=0.27, amp=0.6):
        K(self.root, "location", t0, Vector(p0), lin=True)
        K(self.root, "location", t1, Vector(p1), lin=True)
        n = max(1, int((t1 - t0) / step))
        for i in range(n + 1):
            t = t0 + i * (t1 - t0) / n
            s = (amp if i % 2 else -amp) if i not in (0, n) else 0
            K(self.hipL, "rotation_euler", t, (s, 0, 0))
            K(self.hipR, "rotation_euler", t, (-s, 0, 0))
            K(self.shL, "rotation_euler", t, (-s * 0.9, 0, 0))
            K(self.shR, "rotation_euler", t, (s * 0.9, 0, 0))
            K(self.root, "location", t, Vector(p0).lerp(Vector(p1), i / n) + Vector((0, 0, 0.18 if i % 2 else 0)))

    def hold_arms_out(self, t, t_in=0.2):
        K(self.shL, "rotation_euler", t, (0, 0, 0))
        K(self.shR, "rotation_euler", t, (0, 0, 0))
        K(self.shL, "rotation_euler", t + t_in, (-1.45, 0, 0))
        K(self.shR, "rotation_euler", t + t_in, (-1.45, 0, 0))

    def arm(self, t, side, rot):
        K(self.shL if side == "L" else self.shR, "rotation_euler", t, rot)

    def hop(self, t, base_z=0.0, h=0.8, dur=0.36):
        p = Vector(self.root.location)
        K(self.root, "location", t, Vector((p.x, p.y, base_z)))
        K(self.root, "location", t + dur / 2, Vector((p.x, p.y, base_z + h)))
        K(self.root, "location", t + dur, Vector((p.x, p.y, base_z)))

    def tremble(self, t0, t1, amp=0.12, step=0.05):
        i = 0
        t = t0
        while t < t1:
            s = amp if i % 2 else -amp
            K(self.hipL, "rotation_euler", t, (0, s, 0))
            K(self.hipR, "rotation_euler", t, (0, -s, 0))
            K(self.neck, "rotation_euler", t, (0, s * 0.5, 0))
            i += 1
            t += step


# ---------------------------------------------------------------- cameras
CAMS = []


def cam_shot(t0, t1, lens, path, target, shake=0.0, shake_from=None, shake_to=None):
    """path/target: list of (t, (x,y,z)). Binds a marker so the cut lands at t0."""
    name = f"cam{len(CAMS) + 1:02d}"
    cd = bpy.data.cameras.new(name)
    cd.lens = lens if not isinstance(lens, list) else lens[0][1]
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    cd.clip_end = 2000
    cam = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(cam)
    tg = empty(name + "_tgt")
    for t, p in path:
        K(cam, "location", t, Vector(p))
    for t, p in target:
        K(tg, "location", t, Vector(p))
    if isinstance(lens, list):
        for t, l in lens:
            cd.lens = l
            cd.keyframe_insert("lens", frame=F(t))
    c = cam.constraints.new("TRACK_TO")
    c.target = tg
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    if shake:
        a, b = shake_from or t0, shake_to or t1
        base_t = [p for p in target]
        t = a
        i = 0
        while t < b:
            # evaluate target linear between its keys for jitter offset
            p0 = Vector(target[0][1]).lerp(Vector(target[-1][1]), (t - target[0][0]) / max(1e-6, target[-1][0] - target[0][0]))
            fade = 1 - (t - a) / (b - a)
            off = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * shake * fade
            K(tg, "location", t, p0 + off)
            t += 1 / FPS * 2
            i += 1
        p0 = Vector(target[0][1]).lerp(Vector(target[-1][1]), min(1, (b - target[0][0]) / max(1e-6, target[-1][0] - target[0][0])))
        K(tg, "location", b, p0)
    m = SC.timeline_markers.new(name, frame=F(t0))
    m.camera = cam
    CUTS.add(F(t0))
    if not CAMS:
        SC.camera = cam
    CAMS.append(cam)
    return cam


# ---------------------------------------------------------------- props
def prop_box(name, size, color):
    return box(name, size, (600, 600, -50), color)


def dust(t, center, n=10):
    for i in range(n):
        a = i / n * math.tau
        d = box(f"dust{i}", (1.4, 1.4, 1.4), center, "#D9D2C5")
        K(d, "scale", t - 0.01, (0.01, 0.01, 0.01))
        K(d, "location", t - 0.01, Vector(center))
        K(d, "scale", t + 0.15, (1.6, 1.6, 1.6))
        K(d, "location", t + 0.6, Vector(center) + Vector((math.cos(a) * 6, math.sin(a) * 4, 1.5 + (i % 3))))
        K(d, "scale", t + 0.9, (0.01, 0.01, 0.01))
        K(d, "rotation_euler", t, (0, 0, 0))
        K(d, "rotation_euler", t + 0.9, (a, a * 0.5, a))


# ================================================================== STORY
def story():
    setup_render()
    H = build_town()
    MAX = Char("max", "#2F7FD8", "#2B3A67", "#5B3A22", "spiky", "#F6CDA0")
    GRAN = Char("grandma", "#9B6BC4", "#5E4A7A", "#D8D8DE", "bun", "#ECC8AA")
    TIM = Char("tim", "#F2C230", "#3E4A5C", "#1E1E24", "short", "#AA704C", scale=0.82)
    GUS = Char("gus", "#3E9E5A", "#6B4A2E", "#C2483C", "cap", "#E2B48C")
    PIP = Char("pip", "#F26B6B", "#3E6E9E", "#E8B43A", "bun", "#FAD7AF", scale=0.7)
    REX = Char("rex", "#1E1E24", "#1E1E24", "#1E1E24", "tophat", "#E8BE96")
    ALL = [MAX, GRAN, TIM, GUS, PIP, REX]
    ball = prop_box("ball", (0.9, 0.9, 0.9), "#E8413C")
    lunch = prop_box("lunch", (1.3, 0.8, 1.0), "#E8413C")
    box("lunch_h", (0.7, 0.15, 0.3), (0, 0, 0.6), "#1E1E24", lunch)
    pot = H["pot"]
    tower = H["tower"]
    TOWER_TOP = 40 * FH + 1.4

    def shot(t, **where):
        for c in ALL:
            if c.key in where:
                c.place(t, *where[c.key])
            else:
                c.park(t)
        for p in (ball, lunch):
            K(p, "location", t, Vector((600, 600, -50)))

    # S1 0-3: the 40-floor tower
    shot(0.0, rex=((3.5, 6.2, 0.25), -0.25, "calm"))
    cam_shot(0.0, 3.0, 17, [(0.0, (9, -6, 3)), (3.0, (11, -10, 70))],
             [(0.0, (0, 10, 30)), (3.0, (0, 12, 230))])
    REX.arm(0.0, "R", (0, 0, 0)); REX.arm(0.6, "R", (-2.6, 0, 0))

    # S2 3-5: mine has ONE
    shot(3.0, max=((-18, 5.8, 0.25), 0.0, "happy"))
    cam_shot(3.0, 5.0, 30, [(3.0, (-18, -12, 4.5)), (5.0, (-18, -6, 4.2))],
             [(3.0, (-18, 8, 5.5)), (5.0, (-18, 8, 4.4))])
    MAX.expr(3.9, "sad")
    MAX.arm(3.9, "L", (0, 0, 0)); MAX.arm(3.9, "R", (0, 0, 0))
    MAX.arm(4.15, "L", (0, 0.5, 0)); MAX.arm(4.15, "R", (0, -0.5, 0))
    K(MAX.neck, "rotation_euler", 3.9, (0, 0, 0)); K(MAX.neck, "rotation_euler", 4.2, (0, 0.18, 0))

    # S3 5-8: aerial of Brickford
    shot(5.0, grandma=((10, 2, 0.06), math.pi / 2, "happy"), tim=((-30, -8, 0.25), 0, "happy"),
         gus=((40, 5.8, 0.25), 0, "calm"))
    GRAN.walk(5.0, 7.9, (10, 2, 0.06), (20, 2, 0.06))
    def orbit(t, a):
        return (t, (95 * math.cos(a), 95 * math.sin(a), 55))
    cam_shot(5.0, 8.0, 24, [orbit(5.0, math.radians(-120)), orbit(6.5, math.radians(-95)), orbit(8.0, math.radians(-70))],
             [(5.0, (0, 5, 18)), (8.0, (0, 5, 18))])

    # S4 8-11.5: Grandma helps Tim -> her house grows a floor
    shot(8.0, grandma=((15.3, 5.8, 0.25), 1.0, "happy"), tim=((19.2, 5.8, 0.25), -1.0, "sad"))
    GRAN.arm(8.0, "R", (0, 0, 0)); GRAN.arm(8.5, "R", (-1.4, 0, 0)); GRAN.arm(9.6, "R", (-1.4, 0, 0)); GRAN.arm(9.9, "R", (0, 0, 0))
    TIM.arm(8.0, "L", (0, 0, 0)); TIM.arm(9.0, "L", (0, 0, 0)); TIM.arm(9.3, "L", (-1.4, 0, 0))
    K(ball, "location", 8.0, Vector((16.6, 5.6, 2.2)))
    K(ball, "location", 8.5, Vector((17.3, 5.0, 3.0)))
    K(ball, "location", 9.3, Vector((17.3, 5.0, 3.0)))
    K(ball, "location", 9.6, Vector((18.1, 5.0, 2.6)))
    TIM.expr(9.5, "joy"); TIM.hop(9.6, 0.25)
    pop_floor(H["grandma"], 2, 10.0)
    GRAN.expr(10.05, "joy")
    cam_shot(8.0, 11.5, 24, [(8.0, (17.5, -9, 4.5)), (9.8, (17.5, -10, 5)), (11.5, (17.5, -16, 9))],
             [(8.0, (17.3, 6, 3.6)), (9.8, (17.3, 6, 4.5)), (10.3, (17.5, 10, 12)), (11.5, (17.5, 10, 11))])

    # S5 11.5-13.5: so I tried
    shot(11.5, max=((-18, 5.8, 0.25), 0.0, "angry"))
    MAX.arm(11.5, "L", (0, 0, 0)); MAX.arm(11.5, "R", (0, 0, 0))
    MAX.arm(11.8, "L", (-0.7, 0, -0.3)); MAX.arm(11.8, "R", (-0.7, 0, 0.3))
    K(MAX.neck, "rotation_euler", 12.3, (0, 0, 0)); K(MAX.neck, "rotation_euler", 12.5, (0.15, 0, 0)); K(MAX.neck, "rotation_euler", 12.7, (0, 0, 0))
    cam_shot(11.5, 13.5, [(11.5, 26), (11.8, 42), (13.5, 46)], [(11.5, (-18.6, -3, 4.6)), (13.5, (-18.3, -1.5, 4.7))],
             [(11.5, (-18, 5.8, 4.7)), (13.5, (-18, 5.8, 4.8))])

    # S6 13.5-16.5: gave Mr. Gus my lunch
    shot(13.5, max=((30.5, 5.8, 0.25), 1.0, "calm"), gus=((34.2, 5.8, 0.25), -1.0, "sad"))
    MAX.arm(13.5, "R", (0, 0, 0)); MAX.arm(13.9, "R", (-1.45, 0, 0)); MAX.arm(15.3, "R", (-1.45, 0, 0)); MAX.arm(15.6, "R", (0, 0, 0))
    GUS.arm(13.5, "L", (0, 0, 0)); GUS.arm(14.6, "L", (0, 0, 0)); GUS.arm(14.9, "L", (-1.4, 0, 0))
    K(lunch, "location", 13.5, Vector((31.4, 6.3, 2.3)))
    K(lunch, "location", 13.9, Vector((32.0, 5.0, 3.3)))
    K(lunch, "location", 14.8, Vector((32.0, 5.0, 3.3)))
    K(lunch, "location", 15.1, Vector((32.9, 5.0, 3.2)))
    GUS.expr(15.0, "joy"); GUS.hop(15.2, 0.25, 0.5)
    MAX.expr(15.3, "happy")
    K(MAX.neck, "rotation_euler", 15.6, (0, 0, 0)); K(MAX.neck, "rotation_euler", 15.9, (0, 0, -0.9))  # glance back at house
    cam_shot(13.5, 16.5, 26, [(13.5, (31.5, -7, 4.2)), (16.5, (32.6, -5, 4.6))],
             [(13.5, (32.3, 6, 3.8)), (16.5, (32.3, 6, 4.0))])

    # S7 16.5-18.5: Nothing.
    shot(16.5, max=((-18, 2.8, 0.25), math.pi, "sad"))
    cam_shot(16.5, 18.5, 22, [(16.5, (-21, -12, 3.0)), (18.5, (-20, -9, 3.6))],
             [(16.5, (-18, 10, 5.5)), (18.5, (-18, 10, 5.5))])
    K(MAX.neck, "rotation_euler", 17.0, (0, 0, 0)); K(MAX.neck, "rotation_euler", 17.4, (-0.35, 0, 0))

    # S8 18.5-21.5: helped Grandma cross. Nothing!
    shot(18.5, max=((7.0, 4.6, 0.25), 0.0, "calm"), grandma=((9.0, 4.6, 0.25), 0.0, "happy"))
    MAX.walk(18.5, 20.6, (7.0, 4.6, 0.06), (7.0, -6.0, 0.06), step=0.3, amp=0.45)
    GRAN.walk(18.5, 20.6, (9.0, 4.6, 0.06), (9.0, -6.0, 0.06), step=0.3, amp=0.35)
    
    K(GRAN.root, "location", 20.6, Vector((9.0, -6.0, 0.25))); K(GRAN.root, "location", 21.4, Vector((10.5, -7.5, 0.25)))
    MAX.expr(20.65, "angry")
    MAX.arm(20.6, "L", (0, 0, 0)); MAX.arm(20.6, "R", (0, 0, 0))
    MAX.arm(20.85, "L", (0, 1.1, 0)); MAX.arm(20.85, "R", (0, -1.1, 0))
    cam_shot(18.5, 21.5, [(18.5, 22), (20.55, 22), (20.7, 30), (21.5, 33)],
             [(18.5, (13, -16, 5)), (20.6, (10, -16, 4.5)), (21.5, (8, -15, 4.5))],
             [(18.5, (8, 4, 3.0)), (20.6, (7.5, -5.5, 3.5)), (20.7, (7.0, -6.0, 4.6)), (21.5, (7.0, -6.0, 4.6))])

    # S9 21.5-23.5: CREAK - the tower wobbles, the pot slides
    shot(21.5)
    K(tower, "rotation_euler", 21.5, (0, 0, 0))
    for i, t in enumerate([21.8, 22.05, 22.3, 22.55, 22.8, 23.05, 23.3]):
        K(tower, "rotation_euler", t, (0.012 * (-1) ** i, 0.018 * (-1) ** (i + 1), 0))
    K(tower, "rotation_euler", 23.5, (0, 0, 0))
    K(tower, "rotation_euler", 28.0, (0, 0, 0))
    K(pot, "location", 21.5, Vector((0, 8.6, TOWER_TOP)))
    K(pot, "rotation_euler", 21.5, (0, 0, 0))
    K(pot, "location", 22.4, Vector((0, 7.6, TOWER_TOP)))
    K(pot, "rotation_euler", 22.4, (0.15, 0, 0))
    K(pot, "location", 23.0, Vector((0, 7.4, TOWER_TOP)))
    K(pot, "rotation_euler", 23.0, (0.35, 0, 0))
    K(pot, "rotation_euler", 23.5, (0.28, 0, 0))
    cam_shot(21.5, 23.5, 24, [(21.5, (16, -18, TOWER_TOP - 14)), (23.5, (13, -15, TOWER_TOP - 10))],
             [(21.5, (0, 9, TOWER_TOP + 1)), (23.5, (0, 8, TOWER_TOP + 2))], shake=0.5, shake_from=21.8, shake_to=23.4)

    # S10 23.5-25.5: Pip right underneath
    shot(23.5, pip=((0, 6.0, 0.25), 0.0, "joy"))
    for t in (23.6, 24.0, 24.4, 24.8):
        PIP.hop(t, 0.25, 0.45, 0.32)
    PIP.arm(23.5, "L", (0, 0, 0)); PIP.arm(23.5, "R", (0, 0, 0))
    PIP.arm(23.7, "L", (-2.7, 0, 0)); PIP.arm(23.7, "R", (-2.7, 0, 0))
    cam_shot(23.5, 25.5, [(23.5, 30), (25.5, 22)], [(23.5, (1.5, -4, 2.8)), (25.5, (2.5, -7, 1.2))],
             [(23.5, (0, 6, 2.6)), (24.6, (0, 6, 3.0)), (25.5, (0, 9, 30))])

    # S11 25.5-28: I just RAN
    shot(25.5, max=((-34, 5.4, 0.25), 1.2, "angry"))
    MAX.walk(25.5, 27.95, (-34, 5.4, 0.25), (-8, 5.4, 0.25), step=0.13, amp=1.0)
    cam_shot(25.5, 28.0, 26, [(25.5, (-29, -5, 3.8)), (28.0, (-6, -5, 3.8))],
             [(25.5, (-33, 5.4, 3.4)), (28.0, (-8.5, 5.4, 3.4))])

    # S12 28-30.5: dive + BOOM
    shot(28.0, max=((-8, 5.4, 0.25), math.pi / 2, "angry"), pip=((0, 6.0, 0.25), 0.0, "shock"))
    K(MAX.root, "location", 28.0, Vector((-8, 5.4, 0.25)))
    K(MAX.root, "location", 28.45, Vector((-2.5, 5.6, 0.6)))
    K(MAX.root, "rotation_euler", 28.45, (0, 0, math.pi / 2))
    K(MAX.root, "rotation_euler", 28.6, (1.45, 0, math.pi / 2))
    K(MAX.root, "location", 28.75, Vector((1.0, 5.8, 1.6)))
    K(MAX.root, "location", 29.15, Vector((7.5, 5.0, 0.75)))
    K(MAX.root, "location", 30.4, Vector((7.8, 5.0, 0.75)))
    MAX.hold_arms_out(28.4, 0.15)
    K(PIP.root, "location", 28.7, Vector((0, 6.0, 0.25)))
    K(PIP.root, "location", 28.75, Vector((1.2, 6.0, 1.6)))
    K(PIP.root, "location", 29.15, Vector((8.0, 4.0, 0.25)))
    K(PIP.root, "rotation_euler", 29.15, (0, 0, 0)); K(PIP.root, "rotation_euler", 29.4, (0, 0, 0.6))
    MAX.expr(29.6, "shock")
    K(pot, "location", 28.0, Vector((600, 600, -40)))
    K(pot, "location", 28.4, Vector((0, 6.0, 45)), lin=True)
    K(pot, "rotation_euler", 28.4, (0.3, 0, 0))
    K(pot, "location", 28.95, Vector((0, 6.0, 0.25)))
    K(pot, "rotation_euler", 28.95, (0.0, 0, 0.3))
    K(pot, "scale", 28.95, (1, 1, 1)); K(pot, "scale", 29.03, (1.25, 1.25, 0.7)); K(pot, "scale", 29.2, (1, 1, 1))
    dust(28.97, (0, 6, 1.0))
    cam_shot(28.0, 30.5, [(28.0, 20), (29.0, 20), (29.6, 26)], [(28.0, (1, -17, 5)), (30.5, (2, -14, 4.5))],
             [(28.0, (-2, 6, 4)), (29.0, (1, 6, 3)), (30.5, (4, 5.5, 2.5))], shake=1.0, shake_from=28.95, shake_to=29.7)

    # S13 30.5-33.5: POP POP POP - my house grows
    shot(30.5, max=((-16, 2.0, 0.25), math.pi, "shock"), pip=((-20.5, 2.6, 0.25), math.pi, "shock"))
    K(MAX.neck, "rotation_euler", 30.5, (-0.55, 0, 0)); K(PIP.neck, "rotation_euler", 30.5, (-0.6, 0, 0))
    for i in range(12):
        pop_floor(H["max"], 1 + i, 30.8 + i * 0.2)
    cam_shot(30.5, 33.5, [(30.5, 22), (33.5, 18)], [(30.5, (-12, -30, 4)), (33.5, (-10, -48, 10))],
             [(30.5, (-18, 10, 6)), (31.2, (-18, 10, 10)), (33.5, (-18, 10, 42))])

    # S14 33.5-36.5: only counts when you're not counting
    shot(33.5, max=((-16.5, 1.8, 0.25), 0.0, "shock"), pip=((-20, 2.2, 0.25), 0.35, "joy"))
    MAX.expr(34.4, "joy")
    MAX.arm(34.4, "L", (0, 0, 0)); MAX.arm(34.4, "R", (0, 0, 0))
    MAX.arm(34.7, "L", (-2.8, 0, 0)); MAX.arm(34.7, "R", (-2.8, 0, 0))
    MAX.hop(34.7, 0.25, 0.8); PIP.hop(34.9, 0.25, 0.6)
    def orb(t, a, r=11, z=1.6):
        return (t, (-17.5 + r * math.sin(a), 1.8 - r * math.cos(a), z))
    cam_shot(33.5, 36.5, 20, [orb(33.5, -0.5), orb(35.0, 0.0), orb(36.5, 0.45)],
             [(33.5, (-17.5, 2.5, 6)), (36.5, (-17.5, 4, 9))])

    # S15 36.5-39.5: now I'm scared of heights
    roof_top = 13 * FH + 2.4
    shot(36.5, max=((-18, 9.5, roof_top - 1.2), 0.0, "scared"))
    MAX.tremble(36.6, 39.5)
    MAX.arm(36.5, "L", (0, 0.6, 0)); MAX.arm(36.5, "R", (0, -0.6, 0))
    cam_shot(36.5, END_T, [(36.5, 16), (END_T, 20)], [(36.5, (-11, -9, roof_top + 5)), (END_T, (-13.5, -4, roof_top + 4))],
             [(36.5, (-18, 9.5, roof_top - 2.5)), (END_T, (-18, 9.5, roof_top - 0.5))])

    finalize_curves()


story()
out = sys.argv[-1] if sys.argv[-1].endswith(".blend") else os.path.join(HERE, "brickford.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out, "frames", SC.frame_end)
