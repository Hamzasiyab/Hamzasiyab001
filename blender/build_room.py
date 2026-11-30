"""
Build the bedroom + hallway set and export it to GLB.

Run:  .venv-blender/bin/python blender/build_room.py
Out:  public/models/room.glb

Layout (Blender coords, metres ~ studs): room x -10..10, y -12..9, z 0..11.
The back wall (y = 9) has a door opening into a dark hallway (y 9.5..17.5).
Named Empties tell Three.js where to put things:
  DoorPivot            hinge of the bedroom door (animate rotation)
  Light_*              light positions (Lamp, Ceiling, Hall, Window)
"""
import math
import os
import sys

import bpy  # must come first when Blender runs as a Python module

sys.path.insert(0, os.path.dirname(__file__))
from lib.kit import box, cylinder, empty, export_glb, finish, join, mat, reset, sphere, uv_world

reset()
R = math.radians

# ------------------------------------------------------------------ materials
WALL = mat("WallBlue", tex="wall_blue.png", rough=0.92)
HALL = mat("WallHall", tex="wall_hall.png", rough=0.92)
CEIL = mat("Ceiling", tex="paint_white.png", rough=0.95)
TRIM = mat("Trim", tex="paint_white.png", rough=0.4)
FLOOR = mat("WoodFloor", tex="wood_floor.png", rough=0.32)
DARKWOOD = mat("DarkWood", tex="wood_dark.png", rough=0.55)
CHAIRWOOD = mat("ChairWood", tex="wood_chair.png", rough=0.45)
CUSHION = mat("Cushion", tex="cushion.png", rough=0.9)
DUVET = mat("Duvet", tex="duvet.png", rough=0.95)
PILLOW = mat("Pillow", tex="pillow.png", rough=0.9)
BRASS = mat("Brass", "#caa152", rough=0.28, metal=1.0)
BLACK = mat("FrameBlack", "#1b1b1d", rough=0.5)
CERAMIC = mat("Ceramic", "#e9e4da", rough=0.25)
SHADE = mat("LampShade", "#f6e7c8", rough=0.8, emit="#ffcf8a", emit_strength=1.4)
BULB = mat("CeilingGlass", "#ffffff", rough=0.3, emit="#fff1dc", emit_strength=3.0)
SCONCE = mat("Sconce", "#ffffff", rough=0.3, emit="#ffb86b", emit_strength=2.0)


def solid(name, size, loc, material, bevel=0.02, world_uv=None, rot=(0, 0, 0), parent=None):
    o = box(name, size, bevel=bevel, segments=2)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.view_layer.update()
    if world_uv:
        uv_world(o, world_uv)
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


# ------------------------------------------------------------------ shell
solid("Floor", (21, 31, 0.4), (0, 2.75, -0.2), FLOOR, bevel=0, world_uv=14)
solid("Ceiling", (21, 31, 0.4), (0, 2.75, 11.2), CEIL, bevel=0, world_uv=8)

DOOR_X0, DOOR_X1, DOOR_H = -6.4, -2.8, 7.6
WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -5.25, -0.75, 3.0, 7.5


def wall(name, x0, x1, y0, y1, z0=0, z1=11, m=WALL):
    solid(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=0, world_uv=6)


# back wall with the door opening
wall("BackWallL", -10.5, DOOR_X0, 9, 9.5)
wall("BackWallR", DOOR_X1, 10.5, 9, 9.5)
wall("BackWallTop", DOOR_X0, DOOR_X1, 9, 9.5, DOOR_H, 11)
wall("LeftWall", -10.5, -10, -12.5, 9.5)
wall("FrontWall", -10.5, 10.5, -12.5, -12)
# right wall with a window
wall("RightWallA", 10, 10.5, -12.5, WIN_Y0)
wall("RightWallB", 10, 10.5, WIN_Y1, 9.5)
wall("RightWallLow", 10, 10.5, WIN_Y0, WIN_Y1, 0, WIN_Z0)
wall("RightWallHigh", 10, 10.5, WIN_Y0, WIN_Y1, WIN_Z1, 11)
# hallway
wall("HallWallL", -9.5, -9, 9.5, 18, m=HALL)
wall("HallWallR", -0.5, 0, 9.5, 18, m=HALL)
wall("HallEnd", -9.5, 0, 17.5, 18, m=HALL)
wall("HallBackL", -9.5, DOOR_X0, 9.5, 9.6, m=HALL)     # hallway face of the back wall
wall("HallBackR", DOOR_X1, 0, 9.5, 9.6, m=HALL)
wall("HallBackTop", DOOR_X0, DOOR_X1, 9.5, 9.6, DOOR_H, 11, m=HALL)

# ------------------------------------------------------------------ trim
BB_H, BB_D = 0.6, 0.12


def baseboard_x(name, x0, x1, y, inward):
    solid(name, (x1 - x0, BB_D, BB_H), ((x0 + x1) / 2, y + inward * BB_D / 2, BB_H / 2), TRIM, bevel=0.03)


def baseboard_y(name, y0, y1, x, inward):
    solid(name, (BB_D, y1 - y0, BB_H), (x + inward * BB_D / 2, (y0 + y1) / 2, BB_H / 2), TRIM, bevel=0.03)


baseboard_x("BB_BackL", -10, DOOR_X0 - 0.36, 9, -1)
baseboard_x("BB_BackR", DOOR_X1 + 0.36, 10, 9, -1)
baseboard_x("BB_Front", -10, 10, -12, 1)
baseboard_y("BB_Left", -12, 9, -10, 1)
baseboard_y("BB_Right", -12, 9, 10, -1)
baseboard_y("BB_HallL", 9.6, 17.5, -9, 1)
baseboard_y("BB_HallR", 9.6, 17.5, -0.5, -1)
baseboard_x("BB_HallEnd", -9, -0.5, 17.5, -1)
# crown moulding
for n, (sx, sy, x, y) in {"CrownBack": (20, 0.35, 0, 8.82), "CrownFront": (20, 0.35, 0, -11.82),
                          "CrownLeft": (0.35, 21, -9.82, -1.5), "CrownRight": (0.35, 21, 9.82, -1.5)}.items():
    solid(n, (sx, sy, 0.35), (x, y, 10.82), TRIM, bevel=0.06)

# door casing (both sides)
for side, y in (("In", 8.88), ("Out", 9.62)):
    solid(f"Casing{side}L", (0.36, 0.24, DOOR_H + 0.36), (DOOR_X0 - 0.18, y, (DOOR_H + 0.36) / 2), TRIM, bevel=0.05)
    solid(f"Casing{side}R", (0.36, 0.24, DOOR_H + 0.36), (DOOR_X1 + 0.18, y, (DOOR_H + 0.36) / 2), TRIM, bevel=0.05)
    solid(f"Casing{side}Top", (DOOR_X1 - DOOR_X0 + 0.72, 0.26, 0.4), ((DOOR_X0 + DOOR_X1) / 2, y, DOOR_H + 0.2), TRIM, bevel=0.05)
solid("DoorJambL", (0.06, 0.6, DOOR_H), (DOOR_X0 + 0.03, 9.25, DOOR_H / 2), TRIM, bevel=0)
solid("DoorJambR", (0.06, 0.6, DOOR_H), (DOOR_X1 - 0.03, 9.25, DOOR_H / 2), TRIM, bevel=0)
solid("DoorJambTop", (DOOR_X1 - DOOR_X0, 0.6, 0.06), ((DOOR_X0 + DOOR_X1) / 2, 9.25, DOOR_H - 0.03), TRIM, bevel=0)


# ------------------------------------------------------------------ doors
def panel_door(name, pivot, width=3.5, height=7.5, thick=0.16):
    """Four-panel door hanging from `pivot` (an Empty at the hinge). Extends along +X."""
    parts = [box(f"{name}Slab", (width, thick, height), bevel=0.03, segments=2)]
    parts[0].location = (width / 2, 0, height / 2)
    pw, gap = (width - 0.9) / 2, 0.3
    rows = [(0.45, 2.5), (3.35, 3.7)]           # (bottom z, panel height)
    for side in (-1, 1):
        for col in range(2):
            for z0, ph in rows:
                p = box(f"{name}Panel", (pw, 0.06, ph), bevel=0.05, segments=3)
                p.location = (0.3 + col * (pw + gap) + pw / 2, side * (thick / 2 + 0.01), z0 + ph / 2)
                parts.append(p)
    bpy.context.view_layer.update()
    for p in parts:
        bpy.ops.object.select_all(action="DESELECT")
        p.select_set(True); bpy.context.view_layer.objects.active = p
        bpy.ops.object.transform_apply(location=True)
    slab = join(parts, f"{name}Mesh")
    uv_world(slab, 6)
    finish(slab, TRIM, parent=pivot)
    for side in (-1, 1):  # knob + rose
        k = sphere(f"{name}Knob", 0.15, segs=24, rings=12)
        finish(k, BRASS, parent=pivot, loc=(width - 0.35, side * 0.3, 3.6))
        r = cylinder(f"{name}Rose", 0.13, 0.06, verts=24)
        finish(r, BRASS, parent=pivot, loc=(width - 0.35, side * 0.11, 3.6), rot=(R(90), 0, 0))


door_pivot = empty("DoorPivot", (DOOR_X0 + 0.05, 9.25, 0.02))
panel_door("Door", door_pivot)
hall_door = empty("HallDoorPivot", (-8.98, 15.6, 0.02), rot=(0, 0, R(-90)))
panel_door("HallDoor", hall_door)
for y in (11.6, 15.9):   # its casing
    solid("HallCasing", (0.24, 0.36, 7.86), (-8.86, y, 3.93), TRIM, bevel=0.05)
solid("HallCasingTop", (0.26, 4.6, 0.4), (-8.86, 13.75, 7.7), TRIM, bevel=0.05)

# ------------------------------------------------------------------ window
WX = 10.0
for n, (sy, sz, y, z) in {
    "WinFrameL": (0.3, WIN_Z1 - WIN_Z0 + 0.6, WIN_Y0 - 0.15, (WIN_Z0 + WIN_Z1) / 2),
    "WinFrameR": (0.3, WIN_Z1 - WIN_Z0 + 0.6, WIN_Y1 + 0.15, (WIN_Z0 + WIN_Z1) / 2),
    "WinFrameTop": (WIN_Y1 - WIN_Y0 + 0.6, 0.3, (WIN_Y0 + WIN_Y1) / 2, WIN_Z1 + 0.15),
    "WinMullionV": (0.14, WIN_Z1 - WIN_Z0, (WIN_Y0 + WIN_Y1) / 2, (WIN_Z0 + WIN_Z1) / 2),
    "WinMullionH": (WIN_Y1 - WIN_Y0, 0.14, (WIN_Y0 + WIN_Y1) / 2, (WIN_Z0 + WIN_Z1) / 2),
}.items():
    solid(n, (0.5, sy, sz), (WX + 0.25, y, z), TRIM, bevel=0.03)
solid("WinSill", (0.8, WIN_Y1 - WIN_Y0 + 1.0, 0.22), (WX - 0.05, (WIN_Y0 + WIN_Y1) / 2, WIN_Z0 - 0.08), TRIM, bevel=0.04)
plane("NightSky", (14, 14), (16, (WIN_Y0 + WIN_Y1) / 2, 5), (R(90), 0, R(-90)),
      mat("Sky", tex="night_sky.png", rough=1, emit=True, emit_strength=1.0))

# ------------------------------------------------------------------ furniture
# bed (head against the back wall, right side of the room)
solid("BedFrame", (5.8, 8.6, 1.2), (6.9, 4.6, 0.85), DARKWOOD, bevel=0.08, world_uv=4)
for x in (4.25, 9.55):
    for y in (0.5, 8.7):
        solid("BedLeg", (0.4, 0.4, 0.3), (x, y, 0.15), DARKWOOD, bevel=0.04)
solid("Headboard", (6.0, 0.4, 4.4), (6.9, 8.75, 2.2), DARKWOOD, bevel=0.12, world_uv=4)
solid("Mattress", (5.5, 8.2, 0.8), (6.9, 4.6, 1.85), PILLOW, bevel=0.2, world_uv=3)
solid("Duvet", (5.75, 6.0, 0.45), (6.9, 3.3, 2.35), DUVET, bevel=0.2, world_uv=6)
solid("Pillow", (3.9, 1.5, 0.65), (6.9, 7.7, 2.55), PILLOW, bevel=0.3, world_uv=3, rot=(R(-8), 0, 0))

# nightstand + lamp
solid("Nightstand", (1.9, 1.7, 2.2), (2.7, 8.0, 1.1), DARKWOOD, bevel=0.06, world_uv=4)
solid("Drawer", (1.6, 0.06, 0.7), (2.7, 7.13, 1.5), DARKWOOD, bevel=0.03, world_uv=4)
finish(sphere("DrawerKnob", 0.08), BRASS, loc=(2.7, 7.08, 1.5))
finish(cylinder("LampBase", 0.3, 0.9, verts=24, bevel=0.08), CERAMIC, loc=(2.7, 8.0, 2.65))
finish(cylinder("LampShade", 0.8, 0.95, verts=32, r2=0.5), SHADE, loc=(2.7, 8.0, 3.55))
empty("Light_Lamp", (2.7, 7.7, 3.4))

# wooden chair with green cushions (front-left of the room)
chair = empty("Chair", (-7.2, 2.2, 0), rot=(0, 0, R(-32)))
for x in (-1.1, 1.1):
    for y in (-1.1, 1.1):
        solid("ChairLeg", (0.3, 0.3, 2.2), (x, y, 1.1), CHAIRWOOD, bevel=0.04, parent=chair)
    solid("ChairPost", (0.3, 0.3, 3.6), (x, 1.1, 4.0), CHAIRWOOD, bevel=0.04, parent=chair)
    solid("ChairArm", (0.35, 2.8, 0.25), (x * 1.08, 0, 3.4), CHAIRWOOD, bevel=0.05, parent=chair)
    solid("ChairArmPost", (0.25, 0.25, 1.1), (x * 1.08, -1.2, 2.85), CHAIRWOOD, bevel=0.04, parent=chair)
solid("ChairSeat", (2.6, 2.6, 0.3), (0, 0, 2.3), CHAIRWOOD, bevel=0.04, parent=chair)
solid("ChairCushion", (2.3, 2.3, 0.35), (0, -0.05, 2.6), CUSHION, bevel=0.12, parent=chair)
solid("ChairBack", (2.0, 0.3, 3.1), (0, 1.0, 4.15), CUSHION, bevel=0.12, parent=chair, rot=(R(-8), 0, 0))
solid("ChairTop", (2.6, 0.35, 0.3), (0, 1.1, 5.85), CHAIRWOOD, bevel=0.05, parent=chair)

# rug
plane("Rug", (9, 7), (0, 1.0, 0.03), (0, 0, 0), mat("Rug", tex="rug.png", rough=1.0))

# framed painting above the bed-side wall
solid("PosterFrame", (2.9, 0.14, 3.7), (1.0, 8.92, 6.6), BLACK, bevel=0.03)
plane("Poster", (2.5, 3.3), (1.0, 8.84, 6.6), (R(90), 0, 0), mat("Poster", tex="poster.png", rough=0.6))
solid("LightSwitch", (0.4, 0.06, 0.65), (-1.9, 8.96, 4.3), TRIM, bevel=0.02)

# ceiling light
finish(sphere("CeilingLight", 0.95, scale=(1, 1, 0.35)), BULB, loc=(0, -1, 10.95))
empty("Light_Ceiling", (0, -1, 9.8))

# hallway details: wall sconce + framed picture
finish(box("SconceBack", (0.7, 0.12, 1.0), bevel=0.04), BRASS, loc=(-4.75, 17.44, 6.6))
finish(cylinder("SconceGlass", 0.32, 0.7, verts=24, r2=0.22), SCONCE, loc=(-4.75, 17.15, 6.75))
empty("Light_Hall", (-4.75, 16.3, 6.8))
solid("HallFrame", (0.12, 2.4, 1.8), (-0.62, 13.8, 6.0), BLACK, bevel=0.03)
plane("HallPicture", (2.0, 1.4), (-0.7, 13.8, 6.0), (R(90), 0, R(90)), mat("Poster", tex="poster.png"))

empty("Light_Window", (8.5, -3.0, 6.0))
export_glb("public/models/room.glb")
