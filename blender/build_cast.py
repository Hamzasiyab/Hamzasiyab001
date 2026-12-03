"""
Build the episode cast (one GLB per character) from short specs.

Run:  .venv-blender/bin/python blender/build_cast.py [id ...]
Out:  public/models/cast/<id>.glb

Same rig as build_characters.py (Root/Torso/Head/ArmL/ArmR/LegL/LegR + "Face" material),
plus a hidden "Phone" prop in the right hand (Three.js shows it when someone records).
Alex reuses the exact boy model so his avatar is identical in every scene.
"""
import math
import os
import sys

import bpy  # must come first when Blender runs as a Python module

sys.path.insert(0, os.path.dirname(__file__))
from build_characters import (body, boy_hair, feather, girl_hair, hair_cap, head_mesh, scalp)
from lib.kit import box, cylinder, export_glb, finish, join, mat, reset, sphere, uv_world

CAST = {
    # id: (outfit prefix, hair style, hair texture, arm width)
    "alex": ("boy", "spiky", "hair_brown.png", 1.0),
    "mum": ("mum", "bun", "hair_dark.png", 0.92),
    "dad": ("dad", "crop", "hair_dark.png", 1.0),
    "mayor": ("mayor", "sidepart", "hair_grey.png", 1.0),
    "emily": ("emily", "long", "hair_blonde.png", 0.92),
    "student": ("student", "cap", "hair_brown.png", 1.0),
    "student1": ("student1", "ponytail", "hair_black.png", 0.92),
    "student2": ("student2", "curly", "hair_auburn.png", 1.0),
    "neighbour": ("neighbour", "crop", "hair_brown.png", 1.0),
    "castel": ("castel", "wavy", "hair_dark.png", 1.0),
    "maria": ("maria", "long", "hair_auburn.png", 0.92),
    "allende": ("allende", "sidepart", "hair_grey.png", 1.0),
    "hunter": ("hunter", "sidepart", "hair_dark.png", 1.0),
    "visitorA": ("visitorA", "fedora", "hair_dark.png", 1.0),
    "visitorB": ("visitorB", "ladyhat_blue", "hair_dark.png", 0.92),
    "visitorC": ("visitorC", "fedora", "hair_black.png", 1.0),
    "visitorD": ("visitorD", "ladyhat_black", "hair_auburn.png", 0.92),
    "visitorE": ("visitorE", "fedora", "hair_grey.png", 1.0),
    "extra1": ("extra1", "sidepart", "hair_blonde.png", 1.0),
    "extra2": ("extra2", "curly", "hair_black.png", 1.0),
    "extra3": ("extra3", "long", "hair_dark.png", 0.92),
    "extra4": ("extra4", "bun", "hair_black.png", 0.92),
    "extra5": ("extra5", "crop", "hair_grey.png", 1.0),
    "extra6": ("extra6", "spiky", "hair_black.png", 1.0),
}


def hair_mat(tex, rough=0.6):
    return mat("Hair_" + tex, tex=tex, rough=rough)


def done(parts, head, tex):
    h = join(parts, "HairMesh")
    uv_world(h, scale=1.2)
    finish(h, hair_mat(tex), smooth_angle=75, parent=head)


def crop(head, tex):
    """Short tidy cut: cap + low flat clumps."""
    parts = [hair_cap("cap", front_line=1.02, back_line=0.3)]
    for i, az in enumerate((-50, -25, 0, 25, 50)):
        p, d, n = scalp(az, 30, 0.15)
        parts.append(feather(f"c{i}", p, d, n, 0.45, 0.24))
    done(parts, head, tex)


def sidepart(head, tex):
    """Combed to one side with a parting."""
    parts = [hair_cap("cap", front_line=1.0, back_line=0.3)]
    for i, az in enumerate((-40, -15, 10, 35, 60)):
        p, d, n = scalp(az, 32, 0.25, sweep=(1, 0.5, -0.3))
        parts.append(feather(f"s{i}", p, d, n, 0.6, 0.27))
    for i, az in enumerate((-120, -90, 90, 120, 180)):
        p, d, n = scalp(az, 25, 0.05)
        parts.append(feather(f"b{i}", p, d, n, 0.45, 0.24))
    done(parts, head, tex)


def bun(head, tex):
    """Hair pulled back into a bun, with soft side-swept bangs."""
    parts = [hair_cap("cap", front_line=1.0, back_line=0.2, r=0.71)]
    for i, az in enumerate((-40, -15, 10, 35)):
        p, d, n = scalp(az, 30, 0.05, sweep=(0.6, 1, -0.2))
        parts.append(feather(f"f{i}", p, d, n, 0.65, 0.27))
    b = sphere("bun", 0.36, scale=(1, 0.9, 0.85)); b.location = (0, 0.62, 1.32)
    bpy.context.view_layer.objects.active = b
    bpy.ops.object.select_all(action="DESELECT"); b.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    parts.append(b)
    done(parts, head, tex)


def ponytail(head, tex):
    parts = [hair_cap("cap", front_line=1.0, back_line=0.25, r=0.71)]
    for i, az in enumerate((-35, -10, 15, 40)):
        p, d, n = scalp(az, 30, 0.05, sweep=(0.2, 1, -0.3))
        parts.append(feather(f"f{i}", p, d, n, 0.6, 0.26))
    for i, (x, ln) in enumerate(((0, 1.6), (-0.12, 1.4), (0.12, 1.45))):  # tail hanging from the back of the crown
        parts.append(feather(f"t{i}", (x, 0.7, 1.15), (x * 0.5, 0.35, -1), (0, 1, 0.2), ln, 0.24, flat=0.7))
    done(parts, head, tex)


def curly(head, tex):
    parts = [hair_cap("cap", front_line=1.0, back_line=0.3, r=0.72)]
    i = 0
    for el in (20, 45, 70, 88):
        for az in range(-180, 180, 36 if el < 80 else 120):
            if el < 30 and -60 < az < 60:
                continue                                   # keep the forehead clear
            p, d, n = scalp(az + (el % 2) * 18, el, 0, out=0.04)
            c = sphere(f"curl{i}", 0.2, segs=12, rings=8); c.location = p
            bpy.context.view_layer.objects.active = c
            bpy.ops.object.select_all(action="DESELECT"); c.select_set(True)
            bpy.ops.object.transform_apply(location=True)
            parts.append(c); i += 1
    done(parts, head, tex)


def cap(head, tex):
    """Baseball cap (worn slightly back) over short hair."""
    crop(head, tex)
    dome = sphere("CapDome", 0.74, scale=(1, 1.02, 0.6), segs=32, rings=16)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context="VERTS")
    bm.to_mesh(dome.data); bm.free()
    dome.location = (0, 0.04, 1.02)
    brim = box("CapBrim", (1.0, 0.75, 0.06), bevel=0.03); brim.location = (0, -0.75, 1.04)
    brim.rotation_euler = (math.radians(-8), 0, 0)
    for o in (dome, brim):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True)
    c = join([dome, brim], "CapMesh")
    uv_world(c, 1.5)
    finish(c, mat("CapRed", tex="cap_red.png", rough=0.7), parent=head)


def wavy(head, tex):
    """Thick, slightly messy wavy hair with a fringe falling over the forehead (Castel)."""
    parts = [hair_cap("cap", front_line=1.0, back_line=0.25, r=0.72)]
    for i, az in enumerate((-50, -28, -6, 16, 38, 58)):            # fringe falls forward and down
        p, d, n = scalp(az, 40, 0.18, sweep=(0.15 * (1 if az > 0 else -1), -1, -0.9), out=0.03)
        parts.append(feather(f"fr{i}", p, d, n, 0.62, 0.3, flat=0.5))
    for i, az in enumerate((-150, -115, -80, 80, 115, 150, 180, -35, 0, 35)):   # volume on the crown and sides
        el = 70 if abs(az) < 40 else 25
        p, d, n = scalp(az, el, 0.3, sweep=(0, 0.6, -0.8), out=0.04)
        parts.append(feather(f"v{i}", p, d, n, 0.7, 0.34, flat=0.55))
    done(parts, head, tex)


def hat_parts(kind):
    import bmesh
    if kind == "fedora":
        crown = cylinder("Crown", 0.62, 0.62, verts=24, r2=0.52); crown.location = (0, 0.02, 1.42)
        brim = cylinder("Brim", 1.0, 0.07, verts=28); brim.location = (0, 0.02, 1.12)
        band = cylinder("Band", 0.625, 0.14, verts=24); band.location = (0, 0.02, 1.2)
        return [(crown, "#2a2522"), (brim, "#2a2522"), (band, "#111111")]
    crown = sphere("Crown", 0.62, scale=(1, 1, 0.55)); crown.location = (0, 0.06, 1.3)
    brim = cylinder("Brim", 1.15, 0.06, verts=28); brim.location = (0, 0.06, 1.12); brim.rotation_euler = (math.radians(-10), 0, 0)
    return [(crown, None), (brim, None)]


def hat(head, tex, kind, color):
    crop(head, tex)
    for o, col in hat_parts(kind):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True)
        finish(o, mat(f"Hat_{col or color}", col or color, rough=0.75), parent=head)


def ladyhat(head, tex, color):
    """Hair in a bun under a small round 1940s hat."""
    bun(head, tex)
    for o, _ in hat_parts("lady"):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True)
        finish(o, mat(f"Hat_{color}", color, rough=0.7), parent=head)


STYLES = {"wavy": wavy,
          "fedora": lambda h, t: hat(h, t, "fedora", "#2a2522"),
          "ladyhat_blue": lambda h, t: ladyhat(h, t, "#2f4377"),
          "ladyhat_black": lambda h, t: ladyhat(h, t, "#1c1c20"),
          "spiky": boy_hair, "long": girl_hair, "crop": crop, "sidepart": sidepart,
          "bun": bun, "ponytail": ponytail, "curly": curly, "cap": cap}


def phone(arm_r):
    """Hidden phone prop held in the right hand (screen faces the character's front)."""
    ph = box("Phone", (0.45, 0.08, 0.85), bevel=0.04)
    finish(ph, mat("PhoneBody", "#16171b", rough=0.3, emit="#2a5bd7", emit_strength=0.6),
           parent=arm_r, loc=(0, -0.62, -1.55))
    ph.hide_render = False


def knife(arm_r):
    """Hidden knife in the right hand (used only as a silhouette in El túnel)."""
    blade = box("KnifeBlade", (0.08, 0.16, 0.9), bevel=0.02)
    finish(blade, mat("Steel", "#c9ccd2", rough=0.25, metal=1.0), parent=arm_r, loc=(0, -0.1, -2.35))
    blade.name = "Knife"


def build(cid):
    reset()
    prefix, style, tex, arm_w = CAST[cid]
    root, head = body(prefix.capitalize(), f"{prefix}_torso.png", f"{prefix}_arm.png", f"{prefix}_leg.png", arm_w=arm_w)
    head_mesh(head, f"{cid}_face_neutral.png")
    STYLES[style](head, tex)
    phone(bpy.data.objects["ArmR"])
    knife(bpy.data.objects["ArmR"])
    export_glb(f"public/models/cast/{cid}.glb")


if __name__ == "__main__":
    for cid in (sys.argv[1:] or list(CAST)):
        build(cid)
