"""
Build a blocky, Roblox-style (R6-like) character in Blender and export it to GLB.

Run:  .venv-blender/bin/python blender/build_character.py [output.glb]

Each body part is a separate bevelled box mesh parented to an Empty "pivot"
placed at its joint (neck, shoulders, hips). Three.js then animates those
pivots by name, so no skinning/armature is needed — perfect for blocky rigs.
"""
import sys
import math
import bpy

OUT = sys.argv[1] if len(sys.argv) > 1 else "public/models/character.glb"

# ---------------------------------------------------------------- reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def srgb(hex_str):
    """Hex colour -> linear RGB (Blender stores linear values)."""
    h = hex_str.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


SKIN = material("Skin", srgb("#F5CD30"))     # classic yellow
SHIRT = material("Shirt", srgb("#1E88E5"))
PANTS = material("Pants", srgb("#2E7D32"))
FACE = material("Face", srgb("#111111"), 0.3)


def pivot(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.2
    e.location = loc
    scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    return e


def block(name, size, offset, mat, parent, bevel=0.06):
    """Box of `size` (x,y,z) whose centre sits at `offset` relative to parent."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    o.data.materials.append(mat)
    o.parent = parent
    o.location = offset
    return o


# Blender is Z-up; glTF exporter converts to Y-up for Three.js.
# Character faces -Y in Blender (=> +Z in Three.js, towards the camera).
root = pivot("Root", (0, 0, 0))
torso_p = pivot("Torso", (0, 0, 3.0), root)          # torso centre
block("TorsoMesh", (2, 1, 2), (0, 0, 0), SHIRT, torso_p)

head_p = pivot("Head", (0, 0, 1.0), torso_p)          # neck
head = block("HeadMesh", (1.2, 1.2, 1.2), (0, 0, 0.6), SKIN, head_p, bevel=0.18)

# simple face: two eyes + smile made of small blocks
for i, x in enumerate((-0.22, 0.22)):
    block(f"Eye{i}", (0.12, 0.05, 0.22), (x, -0.61, 0.72), FACE, head_p, bevel=0.02)
block("Smile", (0.44, 0.05, 0.08), (0, -0.61, 0.38), FACE, head_p, bevel=0.02)

for side, x in (("L", 1.5), ("R", -1.5)):
    arm_p = pivot(f"Arm{side}", (x, 0, 0.8), torso_p)  # shoulder
    block(f"Arm{side}Mesh", (1, 1, 2), (0, 0, -0.8), SKIN, arm_p)

for side, x in (("L", 0.5), ("R", -0.5)):
    leg_p = pivot(f"Leg{side}", (x, 0, -1.0), torso_p)  # hip
    block(f"Leg{side}Mesh", (1, 1, 2), (0, 0, -1.0), PANTS, leg_p)

# ---------------------------------------------------------------- export
import os
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format="GLB",
    export_yup=True,
    export_apply=True,
)
print("Exported", OUT)
