"""
Build the blocky (R6-style) cast and export one GLB per character.

Run:  .venv-blender/bin/python blender/build_characters.py
Out:  public/models/boy.glb, public/models/girl.glb

Rig: Empties named Root / Torso / Head / ArmL / ArmR / LegL / LegR sit at the joints;
Three.js animates them by name. The head material is named "Face" so Three.js can
swap expression textures (public/textures/faces/*.png) at runtime.
"""
import math
import os
import sys

import bpy  # must come first when Blender runs as a Python module
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
from lib.kit import (box, cylinder, empty, export_glb, finish, join, mat, reset, sphere,
                     uv_box_atlas, uv_front_projection, uv_world)


def head_mesh(parent, face_tex, skin_rough=0.55):
    h = cylinder("HeadMesh", 0.62, 1.2, verts=40)
    # round only the top and bottom rims
    mod = h.modifiers.new("Bevel", "BEVEL"); mod.width = 0.26; mod.segments = 6
    mod.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = h
    bpy.ops.object.modifier_apply(modifier=mod.name)
    uv_front_projection(h)
    return finish(h, mat("Face", tex=face_tex, rough=skin_rough), parent=parent, loc=(0, 0, 0.62))


def body(prefix, torso_tex, arm_tex, leg_tex, arm_w=1.0):
    root = empty("Root")
    torso = empty("Torso", (0, 0, 3.0), root)
    t = box("TorsoMesh", (2, 1, 2), bevel=0.06); uv_box_atlas(t)
    finish(t, mat(f"{prefix}Torso", tex=torso_tex, rough=0.85), parent=torso)

    head = empty("Head", (0, 0, 1.0), torso)
    for side, x in (("L", 1.0 + arm_w / 2), ("R", -1.0 - arm_w / 2)):
        p = empty(f"Arm{side}", (x, 0, 0.8), torso)
        a = box(f"Arm{side}Mesh", (arm_w, 1, 2), bevel=0.06); uv_box_atlas(a)
        finish(a, mat(f"{prefix}Arm", tex=arm_tex, rough=0.8), parent=p, loc=(0, 0, -0.8))
    for side, x in (("L", 0.5), ("R", -0.5)):
        p = empty(f"Leg{side}", (x, 0, -1.0), torso)
        l = box(f"Leg{side}Mesh", (0.98, 1, 2), bevel=0.06); uv_box_atlas(l)
        finish(l, mat(f"{prefix}Leg", tex=leg_tex, rough=0.85), parent=p, loc=(0, 0, -1.0))
    return root, head


def hair_cap(name, front_line=0.95, back_line=0.3, r=0.69, cz=0.9, zscale=0.62):
    """Skull cap: a squashed sphere trimmed to a hairline (higher at the front)."""
    o = sphere(name, r, scale=(1, 1.02, zscale), segs=40, rings=20)
    bm = bmesh.new(); bm.from_mesh(o.data)
    kill = []
    for v in bm.verts:
        v.co.z += cz
        t = min(1, max(0, (v.co.y + 0.3) / 0.6))          # 0 at front, 1 at back
        if v.co.z < front_line + (back_line - front_line) * t:
            kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(o.data); bm.free()
    # give the shell thickness so it doesn't look paper-thin at the hairline
    mod = o.modifiers.new("Solid", "SOLIDIFY"); mod.thickness = 0.06
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def spike(name, base, direction, length=0.75, radius=0.26, verts=6, twist=0):
    o = cylinder(name, radius, length, verts=verts, r2=radius * 0.18)
    d = Vector(direction).normalized()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.location = Vector(base) + d * (length / 2)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True)
    return o


def feather(name, base, direction, normal, length, radius, flat=0.42, verts=12):
    """Flattened tapered clump lying on the scalp: local Z = growth direction, local Y = scalp normal."""
    o = cylinder(name, radius, length, verts=verts, r2=radius * 0.12)
    o.scale = (1.0, flat, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    z = Vector(direction).normalized()
    y = (Vector(normal) - z * Vector(normal).dot(z)).normalized()
    x = y.cross(z)
    from mathutils import Matrix
    m = Matrix((x, y, z)).transposed().to_4x4()
    o.matrix_world = Matrix.Translation(Vector(base) + z * (length * 0.42)) @ m
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True)
    return o


CAP_C = Vector((0, 0.03, 0.9))
CAP_R = Vector((0.7, 0.71, 0.44))


def scalp(azimuth, elevation, lift=0.0, sweep=(0, 1, -0.35), out=0.0):
    """Point + growth direction on the hair cap. azimuth 0 = front (-Y), 90 = character's left (+X)."""
    a, e = math.radians(azimuth), math.radians(elevation)
    dirv = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    p = CAP_C + Vector((dirv.x * CAP_R.x, dirv.y * CAP_R.y, dirv.z * CAP_R.z)) * (1 + out)
    n = Vector((dirv.x / CAP_R.x, dirv.y / CAP_R.y, dirv.z / CAP_R.z)).normalized()
    b = Vector(sweep)
    t = (b - n * b.dot(n)).normalized()
    return p, (t + n * lift).normalized(), n


def boy_hair(head, tex="hair_brown.png"):
    """Swept-back hair with a lifted fringe, built from overlapping flattened clumps."""
    parts = [hair_cap("cap", front_line=1.0, back_line=0.32)]
    spec = []
    # fringe: lifts up off the forehead, then sweeps back
    for az in (-56, -36, -16, 4, 24, 44, 62):
        spec.append((az, 22, 0.6, 0.6, 0.27))
    # mid + crown rows: lie back along the head with a little lift
    for az in (-50, -25, 0, 25, 50):
        spec.append((az + 8, 50, 0.45, 0.7, 0.3))
    for az in (-30, 0, 30):
        spec.append((az - 6, 75, 0.35, 0.68, 0.3))
    # sides + back: tucked down and back
    for az in (-150, -120, -95, 95, 120, 150, 180):
        spec.append((az, 18, 0.1, 0.55, 0.26))
    for i, (az, el, lift, ln, rad) in enumerate(spec):
        p, d, n = scalp(az, el, lift)
        parts.append(feather(f"f{i}", p, d, n, ln, rad))
    h = join(parts, "HairMesh")
    uv_world(h, scale=1.2)
    finish(h, mat("Hair_" + tex, tex=tex, rough=0.62), smooth_angle=75, parent=head)


def girl_hair(head, tex="hair_auburn.png"):
    """Long straight hair: side-swept bangs, crown clumps, short side strands, long back hair."""
    parts = [hair_cap("cap", front_line=1.0, back_line=0.12, r=0.71)]
    spec = []  # (azimuth, elevation, lift, length, radius, sweep, flat)
    for az in (-44, -26, -8, 10, 28):                        # bangs sweep toward her left
        spec.append((az, 26, 0.12, 0.8, 0.27, (1, 0.15, -0.55), 0.38))
    for az in (-50, -20, 10, 40):                            # crown
        spec.append((az, 62, -0.06, 0.8, 0.32, (0, 1, -0.9), 0.4))
    for az in (-150, -110, 110, 150, 180):
        spec.append((az, 55, 0.05, 0.8, 0.32, (0, 1, -1.5), 0.4))
    for az in (-96, 96):                                     # side strands framing the face
        spec.append((az, 15, 0.0, 1.25, 0.28, (0, 0.15, -1), 0.45))
    for az in (-125, -100, 100, 125):
        spec.append((az, 8, 0.0, 1.6, 0.3, (0, 0.3, -1), 0.45))
    for az in (-165, -140, 140, 165, 180):                   # long back hair
        spec.append((az, 18, 0.05, 2.5, 0.38, (0, 0.18, -1), 0.45))
    for i, (az, el, lift, ln, rad, sw, fl) in enumerate(spec):
        p, d, n = scalp(az, el, lift, sweep=sw)
        parts.append(feather(f"g{i}", p, d, n, ln, rad, flat=fl))
    h = join(parts, "HairMesh")
    uv_world(h, scale=1.2)
    finish(h, mat("Hair_" + tex, tex=tex, rough=0.58), smooth_angle=75, parent=head)


def build(kind):
    reset()
    if kind == "boy":
        root, head = body("Boy", "boy_torso.png", "boy_arm.png", "boy_leg.png")
        head_mesh(head, "boy_face_annoyed.png")
        boy_hair(head)
    else:
        root, head = body("Girl", "girl_torso.png", "girl_arm.png", "girl_leg.png", arm_w=0.92)
        head_mesh(head, "girl_face_stare.png")
        girl_hair(head)
    export_glb(f"public/models/{kind}.glb")


if __name__ == "__main__":
    for k in (sys.argv[1:] or ["boy", "girl"]):
        build(k)
