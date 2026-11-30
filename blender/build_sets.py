"""
Episode sets: town street + square, school hallway, town hall, family living room.

Run:  .venv-blender/bin/python blender/build_sets.py [town|school|hall|home ...]
Out:  public/models/sets/<name>.glb

Blender coords (Z up). Characters face -Y, cameras mostly sit on the -Y side.
In Three.js: blender (x, y, z) -> three (x, z, -y).
Named Empties: "Light_*" mark light positions, "DoorL"/"DoorR" (hall) are hinge pivots.
Big repeated props (fences, chairs, lockers) are joined into single meshes to keep draw calls low.
"""
import math
import os
import sys

import bpy  # must come first when Blender runs as a Python module
import bmesh

sys.path.insert(0, os.path.dirname(__file__))
from lib.kit import box, cylinder, empty, export_glb, finish, join, mat, reset, sphere, uv_world

R = math.radians


# ------------------------------------------------------------------ helpers
def solid(name, size, loc, material, bevel=0.02, world_uv=None, rot=(0, 0, 0), parent=None, uv_v=None):
    o = box(name, size, bevel=bevel, segments=2)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.view_layer.update()
    if world_uv:
        uv_world(o, world_uv, scale_v=uv_v)
    return finish(o, material, parent=parent)


def plane(name, size, loc, rot, material):
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    o.location = loc
    o.rotation_euler = rot
    return finish(o, material)


def bake(objs, name, material, world_uv=None, uv_v=None):
    """Apply transforms and join many parts into one mesh (one draw call)."""
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = join(objs, name)
    if world_uv:
        uv_world(o, world_uv, scale_v=uv_v)
    return finish(o, material)


def part(size, loc, rot=(0, 0, 0), bevel=0.02):
    o = box("p", size, bevel=bevel, segments=2)
    o.location = loc
    o.rotation_euler = rot
    return o


def prism(name, w, d, h, loc, material, world_uv=4):
    """Gable roof block: triangle (depth d, height h) extruded along X by w."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-w / 2, -d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, 0, h),
                                    (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (w / 2, 0, h)]]
    for f in [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4), (0, 1, 4, 3)]:
        bm.faces.new([vs[i] for i in f])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    bpy.context.view_layer.update()
    uv_world(o, world_uv)
    return finish(o, material, smooth_angle=10)


def sky_dome(radius=260, height=220):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=height, end_fill_type="NOTHING")
    o = bpy.context.active_object
    o.name = "SkyDome"
    o.location = (0, 0, height / 2 - 30)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
    return finish(o, mat("Sky", "#000000", tex="sky_day.png", rough=1, emit=True, emit_strength=1.0))


# ------------------------------------------------------------------ town
def house(x, y, facing, siding, door_color, flag=True, idx=0):
    """facing = -1: front faces -Y (north row), +1: faces +Y (south row)."""
    s = facing
    W, D, H = 16, 12, 9
    solid(f"House{idx}", (W, D, H), (x, y, H / 2), mat(f"Siding_{siding}", tex=f"siding_{siding}.png", rough=0.8),
          bevel=0.05, world_uv=6)
    prism(f"Roof{idx}", W + 1.4, D + 1.6, 5.2, (x, y, H), mat("Roof", tex="roof.png", rough=0.85))
    trim = mat("TrimWhite", "#f4f4ef", rough=0.45)
    glass = mat("Glass", "#2b3d55", rough=0.08, metal=0.3, emit="#7a93b8", emit_strength=0.25)
    fy = y + s * (D / 2)                      # front face plane
    solid(f"Door{idx}", (2.6, 0.25, 5.2), (x, fy + s * 0.1, 2.6 + 0.4), mat(f"Door_{door_color}", door_color, rough=0.45))
    parts = [part((3.2, 0.3, 0.35), (x, fy + s * 0.12, 5.6)), part((0.3, 0.3, 5.6), (x - 1.45, fy + s * 0.12, 2.8)),
             part((0.3, 0.3, 5.6), (x + 1.45, fy + s * 0.12, 2.8)),
             part((4.4, 2.4, 0.4), (x, fy + s * 1.2, 0.2)), part((3.6, 1.2, 0.4), (x, fy + s * 2.6, 0.2))]
    for wx in (x - 5, x + 5):
        solid(f"Win{idx}", (3.2, 0.12, 3.2), (wx, fy + s * 0.08, 4.4), glass, bevel=0)
        parts += [part((3.8, 0.35, 0.35), (wx, fy + s * 0.15, 6.1)), part((3.8, 0.45, 0.35), (wx, fy + s * 0.18, 2.7)),
                  part((0.35, 0.35, 3.6), (wx - 1.75, fy + s * 0.15, 4.4)), part((0.35, 0.35, 3.6), (wx + 1.75, fy + s * 0.15, 4.4)),
                  part((0.18, 0.3, 3.2), (wx, fy + s * 0.14, 4.4)), part((3.2, 0.3, 0.18), (wx, fy + s * 0.14, 4.4))]
    # picket fence along the front yard
    fyard = fy + s * 7.5
    for px in [x - 7.5 + i * 0.75 for i in range(21)]:
        if abs(px - x) < 1.6:
            continue
        parts.append(part((0.25, 0.15, 2.0), (px, fyard, 1.0), bevel=0.04))
    parts += [part((6.2, 0.18, 0.25), (x - 4.55, fyard - s * 0.1, 1.5)), part((6.2, 0.18, 0.25), (x + 4.55, fyard - s * 0.1, 1.5))]
    bake(parts, f"HouseTrim{idx}", trim, world_uv=4)
    if flag:   # rainbow flag on a pole by the porch
        px = x + 3.2
        solid(f"FlagPole{idx}", (0.15, 0.15, 7), (px, fy + s * 1.0, 3.5 + 1.5), trim, bevel=0.03,
              rot=(R(-25 * s), 0, 0))
        plane(f"Flag{idx}", (2.6, 1.7), (px + 1.3, fy + s * 2.6, 8.2), (R(90), 0, 0),
              mat("RainbowFlag", tex="rainbow_flag.png", rough=0.9))


def tree(x, y, scale=1.0, idx=0):
    trunk = cylinder(f"Trunk{idx}", 0.45 * scale, 5 * scale, verts=8)
    trunk.location = (x, y, 2.5 * scale)
    finish(trunk, mat("Bark", "#6b4a2f", rough=0.9), smooth_angle=60)
    leaves = []
    for dx, dy, dz, r in ((0, 0, 6.2, 2.8), (1.6, 0.6, 5.2, 2.0), (-1.5, -0.4, 5.4, 2.1), (0.3, -1.2, 7.4, 1.8)):
        s = sphere("leaf", r * scale, segs=10, rings=7)
        s.location = (x + dx * scale, y + dy * scale, dz * scale)
        leaves.append(s)
    lv = bake(leaves, f"Leaves{idx}", mat("Leaves", "#4f8f37", rough=0.85))
    lv.data.polygons.foreach_set("use_smooth", [False] * len(lv.data.polygons))


def lamp_post(x, y, idx):
    parts = [part((0.35, 0.35, 9), (x, y, 4.5)), part((1.6, 0.3, 0.3), (x + 0.7, y, 9))]
    bake(parts, f"LampPost{idx}", mat("Metal", "#2d3036", rough=0.4, metal=0.6))
    finish(box(f"LampHead{idx}", (0.9, 0.9, 0.5), bevel=0.1), mat("LampGlow", "#fff6dc", emit="#ffe9b8", emit_strength=1.5),
           loc=(x + 1.4, y, 8.7))


def build_town():
    reset()
    sky_dome()
    solid("Ground", (520, 520, 0.4), (0, 0, -0.2), mat("Grass", tex="grass.png", rough=0.95), bevel=0, world_uv=10)
    solid("Road", (520, 14, 0.1), (0, 15, 0.02), mat("Asphalt", tex="asphalt.png", rough=0.9), bevel=0, world_uv=10)
    dashes = [part((4, 0.35, 0.05), (x, 15, 0.09), bevel=0) for x in range(-150, 151, 9)]
    bake(dashes, "RoadLines", mat("Paint", "#f2f2e8", rough=0.6))
    walk = mat("Concrete", tex="concrete.png", rough=0.9)
    solid("WalkS", (520, 6, 0.3), (0, 5, 0.15), walk, bevel=0.03, world_uv=6)
    solid("WalkN", (520, 6, 0.3), (0, 25, 0.15), walk, bevel=0.03, world_uv=6)
    sidings = ["blue", "yellow", "white", "sage", "pink"]
    doors = ["#b3202a", "#2f4f7f", "#3a6b3a", "#6b3a6b", "#c9a227"]
    i = 0
    for x in (-84, -60, -36, -12, 12, 36, 60):          # north row (front faces the street / camera)
        house(x, 40, -1, sidings[i % 5], doors[i % 5], idx=i); i += 1
    for x in (-72, -48, -24, 0, 24, 48):               # south row (behind the camera in most shots)
        house(x, -10, 1, sidings[(i + 2) % 5], doors[(i + 1) % 5], idx=i); i += 1
    for k, x in enumerate(range(-96, 73, 24)):          # stop before the town square
        tree(x, 30.5 if k % 2 else 31.5, 1.0 + 0.15 * (k % 3), idx=k)
        if x + 12 < 75:
            lamp_post(x + 12, 22.8, k)
    # moving boxes outside Alex's new house (x = -12)
    cardboard = mat("Cardboard", "#b88a55", rough=0.9)
    for j, (bx, by, bz, sz) in enumerate(((-16, 31, 0.6, 1.2), (-14.6, 31.3, 0.55, 1.1), (-15.4, 31.1, 1.75, 1.0), (-8.5, 31.5, 0.5, 1.0))):
        solid(f"MovingBox{j}", (sz * 1.2, sz, sz), (bx, by, bz), cardboard, bevel=0.03)

    # town square (east end): plaza, stage with podium, rainbow banner arch, fountain
    solid("Plaza", (60, 60, 0.35), (110, 15, 0.17), mat("Plaza", tex="plaza.png", rough=0.85), bevel=0, world_uv=12)
    wood = mat("StageWood", tex="wood_panel.png", rough=0.6)
    solid("Stage", (20, 10, 1.6), (110, 36, 0.8), wood, bevel=0.06, world_uv=5)
    solid("Podium", (3, 2, 3.0), (110, 34, 1.6 + 1.5), mat("PodiumBlue", "#1f3a68", rough=0.5), bevel=0.08)
    plane("PodiumFlag", (2.2, 1.4), (110, 32.95, 3.4), (R(90), 0, 0), mat("RainbowFlag", tex="rainbow_flag.png", rough=0.9))
    finish(cylinder("Mic", 0.06, 1.0, verts=8), mat("Metal", "#2d3036", rough=0.4, metal=0.6), loc=(109.2, 33.6, 5.0), rot=(R(25), 0, 0))
    finish(sphere("MicHead", 0.16), mat("FrameBlack", "#1b1b1d", rough=0.5), loc=(109.2, 33.4, 5.45))
    arch = [part((0.6, 0.6, 12), (98, 40, 6)), part((0.6, 0.6, 12), (122, 40, 6))]
    bake(arch, "ArchPosts", mat("TrimWhite", "#f4f4ef", rough=0.45))
    plane("TownBanner", (24, 6), (110, 40.2, 11), (R(90), 0, 0), mat("TownBanner", tex="banner_town.png", rough=0.8))
    for k, fx in enumerate((92, 128)):
        solid(f"SquarePole{k}", (0.2, 0.2, 10), (fx, 30, 5), mat("TrimWhite", "#f4f4ef", rough=0.45), bevel=0.03)
        plane(f"SquareFlag{k}", (3, 2), (fx + 1.5, 30, 9), (R(90), 0, 0), mat("RainbowFlag", tex="rainbow_flag.png", rough=0.9))
    finish(cylinder("FountainBasin", 6, 1.4, verts=32, bevel=0.15), mat("Stone", "#bdb5a6", rough=0.8), loc=(110, 10, 0.9))
    finish(cylinder("FountainWater", 5.6, 0.2, verts=32), mat("Water", "#5ab0e0", rough=0.05, emit="#5ab0e0", emit_strength=0.25), loc=(110, 10, 1.5))
    finish(cylinder("FountainCol", 0.8, 4, verts=16, bevel=0.1), mat("Stone", "#bdb5a6", rough=0.8), loc=(110, 10, 2.5))
    for k, (bx, by) in enumerate(((95, 15), (125, 15), (100, 0), (120, 0))):
        solid(f"Bench{k}", (5, 1.6, 0.4), (bx, by, 1.5), wood, bevel=0.05, world_uv=5)
        solid(f"BenchLegs{k}", (4.4, 1.2, 1.3), (bx, by, 0.65), mat("Metal", "#2d3036", rough=0.4, metal=0.6), bevel=0.05)
    export_glb("public/models/sets/town.glb")


# ------------------------------------------------------------------ school hallway
def build_school():
    reset()
    floor = mat("SchoolFloor", tex="school_floor.png", rough=0.25)
    wall = mat("WallCream", tex="wall_cream.png", rough=0.9)
    solid("Floor", (18, 90, 0.4), (0, 20, -0.2), floor, bevel=0, world_uv=6)
    solid("Ceiling", (18, 90, 0.4), (0, 20, 11.2), mat("Ceiling", tex="paint_white.png", rough=0.95), bevel=0, world_uv=8)
    for x in (-8.75, 8.75):
        solid("Wall", (0.5, 90, 11), (x, 20, 5.5), wall, bevel=0, world_uv=8)
    solid("EndWall", (18, 0.5, 11), (0, 64.5, 5.5), wall, bevel=0, world_uv=8)
    solid("BackWall", (18, 0.5, 11), (0, -24.5, 5.5), wall, bevel=0, world_uv=8)
    lockers = []
    for x, sgn in ((-7.6, 1), (7.6, -1)):
        for y0, y1 in ((-22, 8), (12, 33), (37, 62)):
            lockers.append(part((1.8, y1 - y0, 7.5), (x, (y0 + y1) / 2, 3.75 + 0.3), bevel=0.02))
    bake(lockers, "Lockers", mat("Lockers", tex="lockers.png", rough=0.4, metal=0.3), world_uv=6.4, uv_v=8.0)
    base = [part((1.9, 92, 0.3), (x, 20, 0.15), bevel=0.01) for x in (-7.6, 7.6)]
    bake(base, "LockerBase", mat("Metal", "#2d3036", rough=0.4, metal=0.6))
    doorm = mat("ClassDoor", tex="wood_panel.png", rough=0.5)
    for x in (-8.45, 8.45):
        for y in (10, 35):
            solid("ClassDoor", (0.3, 3.6, 7.6), (x, y, 3.8), doorm, bevel=0.04, world_uv=4)
            solid("DoorWindow", (0.34, 1.4, 2.0), (x, y + 0.6, 5.6), mat("Glass", "#2b3d55", rough=0.08, metal=0.3, emit="#9fc4e8", emit_strength=0.5), bevel=0)
    panels = [part((3, 6, 0.1), (0, y, 10.95), bevel=0) for y in range(-18, 63, 12)]
    bake(panels, "CeilingLights", mat("PanelLight", "#ffffff", emit="#fff8ec", emit_strength=2.2))
    for y in range(-18, 63, 12):
        empty(f"Light_School{y}", (0, y, 10.0))
    plane("SchoolBanner", (12, 3), (8.4, 22, 9.2), (R(90), 0, R(90)), mat("SchoolBanner", tex="banner_school.png", rough=0.8))
    win = mat("WindowBright", "#ffffff", emit="#dff0ff", emit_strength=2.5)
    for x in (-4.5, 0, 4.5):
        plane("EndWindow", (3.6, 5), (x, 64.2, 6), (R(90), 0, 0), win)
    export_glb("public/models/sets/school.glb")


# ------------------------------------------------------------------ town hall
def build_hall():
    reset()
    wall = mat("WallHallGreen", tex="wall_hallgreen.png", rough=0.9)
    panel = mat("WoodPanel", tex="wood_panel.png", rough=0.5)
    solid("Floor", (48, 64, 0.4), (0, 0, -0.2), mat("WoodFloor", tex="wood_floor.png", rough=0.32), bevel=0, world_uv=14)
    solid("Ceiling", (48, 64, 0.4), (0, 0, 16.2), mat("Ceiling", tex="paint_white.png", rough=0.95), bevel=0, world_uv=8)
    for x in (-24.25, 24.25):
        solid("SideWall", (0.5, 64, 16), (x, 0, 8), wall, bevel=0, world_uv=8)
        solid("Wainscot", (0.3, 64, 3.2), (x - math.copysign(0.35, x), 0, 1.6), panel, bevel=0.02, world_uv=4)
        for y in (-18, -4, 10):
            plane("HallWindow", (6, 6), (x - math.copysign(0.27, x), y, 9), (R(90), 0, R(90)),
                  mat("WindowBright", "#ffffff", emit="#e6f2ff", emit_strength=2.2))
    solid("BackWall", (48, 0.5, 16), (0, 32.25, 8), wall, bevel=0, world_uv=8)
    # front wall with a double-door opening (x -3.6..3.6, h 8)
    solid("FrontWallL", (20.4, 0.5, 16), (-13.8, -32.25, 8), wall, bevel=0, world_uv=8)
    solid("FrontWallR", (20.4, 0.5, 16), (13.8, -32.25, 8), wall, bevel=0, world_uv=8)
    solid("FrontWallTop", (7.2, 0.5, 8), (0, -32.25, 12), wall, bevel=0, world_uv=8)
    trim = mat("TrimWhite", "#f4f4ef", rough=0.45)
    bake([part((0.5, 0.8, 8.4), (-3.85, -32, 4.2)), part((0.5, 0.8, 8.4), (3.85, -32, 4.2)), part((8.2, 0.8, 0.5), (0, -32, 8.2))],
         "DoorCasing", trim)
    dm = mat("HallDoor", tex="wood_panel.png", rough=0.45)
    for side, hx, sgn in (("L", -3.55, 1), ("R", 3.55, -1)):
        pv = empty(f"Door{side}", (hx, -32.25, 0.02))
        d = box(f"Door{side}Mesh", (3.5, 0.3, 7.9), bevel=0.04)
        uv_world(d, 4)
        finish(d, dm, parent=pv, loc=(sgn * 1.75, 0, 3.95))
        k = sphere(f"Door{side}Knob", 0.16); finish(k, mat("Brass", "#caa152", rough=0.28, metal=1.0), parent=pv, loc=(sgn * 3.1, -0.3, 3.8))
    plane("Outside", (12, 12), (0, -40, 6), (R(90), 0, 0), mat("OutsideBright", "#ffffff", emit="#fdf6e8", emit_strength=3.0))
    # stage
    solid("Stage", (36, 12, 2.2), (0, 26, 1.1), panel, bevel=0.06, world_uv=5)
    solid("StageLip", (36.2, 0.4, 0.5), (0, 20, 2.1), trim, bevel=0.04)
    bake([part((7, 1.5, 1.1), (0, 18.6, 0.55)), part((7, 0.8, 0.55), (0, 18.0, 0.28))], "StageSteps", panel, world_uv=4)
    plane("Curtain", (36, 13.5), (0, 31.9, 8.8), (R(90), 0, 0), mat("Curtain", tex="curtain.png", rough=0.95))
    plane("HallBanner", (20, 5), (0, 31.6, 12.5), (R(90), 0, 0), mat("HallBanner", tex="banner_hall.png", rough=0.8))
    solid("Podium", (3.2, 2.2, 3.0), (0, 24, 2.2 + 1.5), mat("PodiumBlue", "#1f3a68", rough=0.5), bevel=0.08)
    plane("PodiumFlag", (2.4, 1.5), (0, 22.88, 3.9), (R(90), 0, 0), mat("RainbowFlag", tex="rainbow_flag.png", rough=0.9))
    finish(cylinder("Mic", 0.06, 1.0, verts=8), mat("Metal", "#2d3036", rough=0.4, metal=0.6), loc=(-0.9, 23.3, 5.6), rot=(R(25), 0, 0))
    finish(sphere("MicHead", 0.17), mat("FrameBlack", "#1b1b1d", rough=0.5), loc=(-0.9, 23.1, 6.05))
    for k, fx in enumerate((-15, 15)):
        solid(f"StagePole{k}", (0.2, 0.2, 9), (fx, 28, 2.2 + 4.5), trim, bevel=0.03)
        plane(f"StageFlag{k}", (3, 2), (fx + 1.5, 28, 9.8), (R(90), 0, 0), mat("RainbowFlag", tex="rainbow_flag.png", rough=0.9))
    # audience chairs (centre aisle kept clear for Emily's entrance)
    seats, legs = [], []
    for y in range(-22, 12, 4):
        for x in [-17.5 + i * 3.0 for i in range(12)]:
            if abs(x) < 3:
                continue
            seats += [part((2.2, 2.0, 0.3), (x, y, 2.1)), part((2.2, 0.3, 2.4), (x, y - 1.0, 3.4))]  # backrest away from the stage
            legs += [part((0.18, 0.18, 2.0), (x + dx, y + dy, 1.0), bevel=0) for dx in (-0.9, 0.9) for dy in (-0.8, 0.8)]
    bake(seats, "ChairSeats", mat("ChairRed", "#7a2a2f", rough=0.7))
    bake(legs, "ChairLegs", mat("Metal", "#2d3036", rough=0.4, metal=0.6))
    for x in (-12, 0, 12):
        for y in (-16, 0, 16):
            finish(sphere("Pendant", 0.9, scale=(1, 1, 0.5)), mat("PendantGlow", "#fff6dc", emit="#ffe8bf", emit_strength=2.0), loc=(x, y, 14.5))
            empty(f"Light_Hall_{x}_{y}", (x, y, 13.5))
    export_glb("public/models/sets/hall.glb")


# ------------------------------------------------------------------ living room
def build_home():
    reset()
    wall = mat("WallSage", tex="siding_sage.png", rough=0.9)
    solid("Floor", (30, 26, 0.4), (0, -2, -0.2), mat("WoodFloor", tex="wood_floor.png", rough=0.32), bevel=0, world_uv=14)
    solid("Ceiling", (30, 26, 0.4), (0, -2, 11.2), mat("Ceiling", tex="paint_white.png", rough=0.95), bevel=0, world_uv=8)
    walls = mat("WallBlue", tex="wall_blue.png", rough=0.92)
    solid("BackWall", (30, 0.5, 11), (0, 11.25, 5.5), walls, bevel=0, world_uv=6)
    solid("FrontWall", (30, 0.5, 11), (0, -15.25, 5.5), walls, bevel=0, world_uv=6)
    solid("LeftWall", (0.5, 26, 11), (-15.25, -2, 5.5), walls, bevel=0, world_uv=6)
    solid("RightWall", (0.5, 26, 11), (15.25, -2, 5.5), walls, bevel=0, world_uv=6)
    trim = mat("Trim", tex="paint_white.png", rough=0.4)
    bake([part((30, 0.15, 0.6), (0, 10.95, 0.3)), part((0.15, 26, 0.6), (-14.95, -2, 0.3)), part((0.15, 26, 0.6), (14.95, -2, 0.3))],
         "Baseboards", trim)
    # TV on the right wall, sofa facing it
    solid("TVStand", (2.4, 7, 2.2), (13.6, -1, 1.1), mat("DarkWood", tex="wood_dark.png", rough=0.55), bevel=0.06, world_uv=4)
    solid("TV", (0.4, 8, 4.6), (14.4, -1, 5.4), mat("FrameBlack", "#1b1b1d", rough=0.5), bevel=0.05)
    plane("TVScreen", (7.4, 4.1), (14.17, -1, 5.4), (R(90), 0, R(90)), mat("TVScreen", tex="tv_screen.png", rough=0.3, emit=True, emit_strength=1.4))
    sofa = mat("Sofa", "#5b6f8f", rough=0.9)
    cushion = mat("Cushion", tex="cushion.png", rough=0.9)
    solid("SofaBase", (3.4, 10, 1.8), (2.5, -1, 0.9 + 0.3), sofa, bevel=0.2)
    solid("SofaBack", (1.2, 10, 3.6), (0.8, -1, 2.4), sofa, bevel=0.3)
    for y in (-5.6, 3.6):
        solid("SofaArm", (3.6, 0.9, 2.8), (2.5, y, 1.7), sofa, bevel=0.3)
    for y in (-3.4, 1.4):
        solid("SofaCushion", (2.8, 4.4, 0.6), (2.8, y, 2.35), cushion, bevel=0.2)
    solid("CoffeeTable", (3, 5, 0.3), (8, -1, 1.6), mat("ChairWood", tex="wood_chair.png", rough=0.45), bevel=0.05, world_uv=4)
    bake([part((0.25, 0.25, 1.5), (8 + dx, -1 + dy, 0.75), bevel=0) for dx in (-1.2, 1.2) for dy in (-2.2, 2.2)], "TableLegs",
         mat("ChairWood", tex="wood_chair.png", rough=0.45))
    plane("Rug", (9, 8), (7.5, -1, 0.03), (0, 0, 0), mat("Rug", tex="rug.png", rough=1.0))
    # front door on the back wall + window on the left wall
    solid("FrontDoor", (3.6, 0.3, 7.6), (-7, 11.0, 3.8), mat("Door_red", "#b3202a", rough=0.45), bevel=0.05)
    bake([part((0.4, 0.4, 8), (-9, 10.9, 4)), part((0.4, 0.4, 8), (-5, 10.9, 4)), part((4.4, 0.4, 0.4), (-7, 10.9, 7.9))], "DoorCasing", trim)
    plane("Window", (6, 5), (-15.0, 0, 6), (R(90), 0, R(90)), mat("WindowBright", "#ffffff", emit="#e6f2ff", emit_strength=2.2))
    bake([part((0.3, 6.6, 0.3), (-14.9, 0, 8.6)), part((0.3, 6.6, 0.3), (-14.9, 0, 3.4)), part((0.3, 0.3, 5.5), (-14.9, -3.2, 6)),
          part((0.3, 0.3, 5.5), (-14.9, 3.2, 6)), part((0.2, 0.2, 5.0), (-14.9, 0, 6))], "WindowFrame", trim)
    finish(sphere("CeilingLight", 0.95, scale=(1, 1, 0.35)), mat("CeilingGlass", "#ffffff", emit="#fff1dc", emit_strength=3.0), loc=(0, -2, 10.95))
    empty("Light_Ceiling", (0, -2, 9.8))
    plane("Poster", (2.5, 3.3), (-2, 10.84, 6.6), (R(90), 0, 0), mat("Poster", tex="poster.png", rough=0.6))
    export_glb("public/models/sets/home.glb")


# ------------------------------------------------------------------ art gallery (El túnel, Salón de Primavera)
def painting(name, tex, w, h, loc, rot, frame="#2b2118"):
    """Framed canvas; loc is the canvas centre, rot orients the plane (+Z normal before rotation)."""
    plane(name, (w, h), loc, rot, mat(f"Paint_{tex}", tex=f"{tex}.png", rough=0.55))
    return name


def build_gallery():
    reset()
    wall = mat("GalleryWall", tex="gallery_wall.png", rough=0.9)
    gold = mat("FrameGold", "#a27b3c", rough=0.35, metal=0.8)
    solid("Floor", (42, 32, 0.4), (0, 0, -0.2), mat("WoodFloor", tex="wood_floor.png", rough=0.3), bevel=0, world_uv=14)
    solid("Ceiling", (42, 32, 0.4), (0, 0, 13.2), mat("Ceiling", tex="paint_white.png", rough=0.95), bevel=0, world_uv=8)
    solid("BackWall", (42, 0.5, 13), (0, 15.25, 6.5), wall, bevel=0, world_uv=8)
    solid("FrontWall", (42, 0.5, 13), (0, -15.25, 6.5), wall, bevel=0, world_uv=8)
    for x in (-20.25, 20.25):
        solid("SideWall", (0.5, 32, 13), (x, 0, 6.5), wall, bevel=0, world_uv=8)
    bake([part((42, 0.2, 0.5), (0, 14.95, 0.25)), part((42, 0.2, 0.5), (0, -14.95, 0.25)),
          part((0.2, 32, 0.5), (-19.95, 0, 0.25)), part((0.2, 32, 0.5), (19.95, 0, 0.25))], "Skirting", mat("Trim", "#d9d4c8", rough=0.5))
    # Maternidad, the big canvas on the back wall
    solid("MaternidadFrame", (7.0, 0.3, 8.6), (0, 14.9, 6.6), gold, bevel=0.08)
    plane("Maternidad", (6.2, 7.75), (0, 14.72, 6.6), (R(90), 0, 0), mat("Paint_maternidad", tex="maternidad.png", rough=0.55))
    plane("Plaque", (1.2, 0.5), (4.4, 14.95, 3.6), (R(90), 0, 0), mat("PlaqueWhite", "#f4f1ea", rough=0.6))
    # other works
    works = [("painting_e", 6.0, 4.5, (-11, 14.9, 6.4), (R(90), 0, 0)), ("painting_g", 4.2, 5.6, (11, 14.9, 6.6), (R(90), 0, 0)),
             ("painting_f", 6.0, 4.5, (-19.9, 6, 6.4), (R(90), 0, R(90))), ("painting_e", 6.0, 4.5, (-19.9, -6, 6.4), (R(90), 0, R(90))),
             ("painting_f", 5.0, 3.75, (19.9, 6, 6.4), (R(90), 0, R(-90))), ("painting_g", 4.0, 5.3, (19.9, -6, 6.6), (R(90), 0, R(-90)))]  # face into the room
    plane("SalonText", (5.0, 3.75), (-19.94, 12.0, 7.4), (R(90), 0, R(90)), mat("SalonText", tex="salon_text.png", rough=0.9))
    for i, (tex, w, h, (x, y, z), rot) in enumerate(works):
        side = abs(x) > 19
        solid(f"Frame{i}", ((0.3 if side else w + 0.6), (w + 0.6 if side else 0.3), h + 0.6),
              (x + (0.05 if x > 0 else -0.05) * side, y if side else y + 0.05, z), gold, bevel=0.06)
        off = (-0.2 if x > 0 else 0.2) if side else 0
        plane(f"Work{i}", (w, h), (x + off, y if side else y - 0.18, z), rot, mat(f"Paint_{tex}", tex=f"{tex}.png", rough=0.55))
    # velvet rope in front of Maternidad
    brass = mat("Brass", "#caa152", rough=0.28, metal=1.0)
    for x in (-4, 0, 4):
        finish(cylinder("Post", 0.12, 3.0, verts=12), brass, loc=(x, 11.0, 1.5))
        finish(sphere("PostTop", 0.2), brass, loc=(x, 11.0, 3.05))
    for x in (-2, 2):
        o = cylinder("Rope", 0.08, 4.0, verts=8); o.rotation_euler = (0, R(90), 0)
        finish(o, mat("Velvet", "#7a1420", rough=0.8), loc=(x, 11.0, 2.7))
    # benches
    wood = mat("DarkWood", tex="wood_dark.png", rough=0.55)
    for x in (-7, 7):
        solid("Bench", (7, 2.2, 0.5), (x, 0, 2.0), wood, bevel=0.06, world_uv=4)
        bake([part((0.4, 1.8, 1.8), (x - 3, 0, 0.9)), part((0.4, 1.8, 1.8), (x + 3, 0, 0.9))], "BenchLegs", wood)
    # track spotlights
    black = mat("FrameBlack", "#1b1b1d", rough=0.5)
    for (x, y) in ((0, 12.5), (-11, 12.5), (11, 12.5), (-17.5, 6), (-17.5, -6), (17.5, 6), (17.5, -6)):
        finish(cylinder("Spot", 0.35, 0.8, verts=12), black, loc=(x, y, 12.5))
        empty(f"Light_Spot_{x}_{y}", (x, y, 12.0))
    export_glb("public/models/sets/gallery.glb")


# ------------------------------------------------------------------ the tunnel (Castel's solitude)
def build_tunnel():
    reset()
    stone = mat("TunnelStone", tex="tunnel_stone.png", rough=0.95)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=7, depth=140, end_fill_type="NOTHING")
    t = bpy.context.active_object
    t.name = "TunnelTube"
    t.rotation_euler = (R(90), 0, 0)
    t.location = (0, 60, 2.5)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode="OBJECT")
    uv_world(t, 6)
    finish(t, stone, smooth_angle=60)
    solid("TunnelFloor", (12, 140, 0.4), (0, 60, -0.2), mat("TunnelFloor", tex="asphalt.png", rough=0.9), bevel=0, world_uv=8)
    finish(cylinder("EndLight", 6.8, 0.2, verts=40), mat("EndGlow", "#ffffff", emit="#fff6e0", emit_strength=6.0),
           loc=(0, 129, 2.5), rot=(R(90), 0, 0))
    lamps = [part((0.5, 1.2, 0.5), (x, y, 6.6), bevel=0.05) for y in range(0, 121, 16) for x in (-5.2, 5.2)]
    bake(lamps, "WallLamps", mat("LampGlow", "#fff6dc", emit="#ffcf8a", emit_strength=2.0))
    for y in range(0, 121, 16):
        empty(f"Light_Tunnel_{y}", (0, y, 6))
    export_glb("public/models/sets/tunnel.glb")


# ------------------------------------------------------------------ silhouette room (the shadow scene)
def build_studio():
    """Dark room with one tall bright window: characters in front of it read as pure silhouettes."""
    reset()
    dark = mat("DarkWall", "#2a2420", rough=0.95)
    solid("Floor", (40, 30, 0.4), (0, 0, -0.2), mat("WoodFloor", tex="wood_floor.png", rough=0.4), bevel=0, world_uv=14)
    solid("BackWallL", (16, 0.5, 16), (-12, 10, 8), dark, bevel=0)
    solid("BackWallR", (16, 0.5, 16), (12, 10, 8), dark, bevel=0)
    solid("BackWallTop", (8, 0.5, 2), (0, 10, 15), dark, bevel=0)
    solid("BackWallLow", (8, 0.5, 1.2), (0, 10, 0.6), dark, bevel=0)
    plane("Window", (8, 13), (0, 10.6, 7.6), (R(90), 0, 0), mat("WindowBright", "#ffffff", emit="#fff0d8", emit_strength=4.0))
    bake([part((0.4, 0.6, 13), (0, 10.3, 7.6)), part((8, 0.6, 0.4), (0, 10.3, 9.5)), part((8, 0.6, 0.4), (0, 10.3, 5.0))], "Mullions", dark)
    export_glb("public/models/sets/studio.glb")


BUILDERS = {"studio": build_studio, "town": build_town, "school": build_school, "hall": build_hall, "home": build_home,
            "gallery": build_gallery, "tunnel": build_tunnel}
if __name__ == "__main__":
    for n in (sys.argv[1:] or list(BUILDERS)):
        BUILDERS[n]()
