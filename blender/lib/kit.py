"""
Shared Blender modelling kit for blocky characters and sets.

Coordinates: Blender is Z-up and characters face -Y. The glTF exporter converts to
Three.js (Y-up): blender (x, y, z) -> three (x, z, -y), so -Y here is +Z (toward camera) there.
"""
import math
import os
import bpy  # must come first when Blender runs as a Python module
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX = os.path.join(ROOT, "assets", "textures")


# ------------------------------------------------------------------ scene / export
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    return bpy.context.scene


def export_glb(path):
    path = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True,
                              export_apply=True, export_image_format="AUTO")
    print("Exported", path, f"{os.path.getsize(path) / 1e6:.1f} MB")


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    bpy.context.scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    e.rotation_euler = rot
    return e


# ------------------------------------------------------------------ materials
def srgb(hex_str):
    h = hex_str.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


_mats = {}


def mat(name, color="#ffffff", tex=None, rough=0.7, metal=0.0, emit=None, emit_strength=1.0):
    """Principled material; `tex` = texture file name in assets/textures (used as base colour)."""
    key = (name,)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*srgb(color), 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex:
        img = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        nt.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
        if emit:
            nt.links.new(node.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    elif emit:
        bsdf.inputs["Emission Color"].default_value = (*srgb(emit), 1)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    _mats[key] = m
    return m


# ------------------------------------------------------------------ mesh helpers
def _activate(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def finish(o, material=None, smooth_angle=35, parent=None, loc=None, rot=None):
    if material:
        o.data.materials.clear()
        o.data.materials.append(material)
    _activate(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    if parent:
        o.parent = parent
    if loc is not None:
        o.location = loc
    if rot is not None:
        o.rotation_euler = rot
    return o


def apply_bevel(o, width, segments=3, limit="ANGLE"):
    mod = o.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = limit
    mod.harden_normals = False
    _activate(o)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def box(name, size, bevel=0.05, segments=3):
    """Box of `size` centred on its origin, with rounded edges (applied)."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        apply_bevel(o, bevel, segments)
    return o


def cylinder(name, radius, depth, verts=32, bevel=0.0, segments=4, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=r2, depth=depth)
    o = bpy.context.active_object
    o.name = name
    if bevel:
        apply_bevel(o, bevel, segments)
    return o


def sphere(name, radius, scale=(1, 1, 1), segs=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return o


def join(objs, name):
    _activate(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


# ------------------------------------------------------------------ UV mapping
def _bbox(me):
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


TILES = {"front": (0, 0), "back": (1, 0), "px": (2, 0), "nx": (3, 0), "top": (0, 1), "bottom": (1, 1)}


def uv_box_atlas(o, pad=0.006):
    """Map each face of a box-like mesh into a 4x2 tile atlas (see textures/painters.js)."""
    me = o.data
    x0, x1, y0, y1, z0, z1 = _bbox(me)
    w, d, h = x1 - x0, y1 - y0, z1 - z0
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        if ax == 0:
            side = "px" if n.x > 0 else "nx"
        elif ax == 1:
            side = "back" if n.y > 0 else "front"
        else:
            side = "top" if n.z > 0 else "bottom"
        col, row = TILES[side]
        for l in f.loops:
            x, y, z = l.vert.co
            if side == "front":   u, v = (x - x0) / w, (z - z0) / h
            elif side == "back":  u, v = (x1 - x) / w, (z - z0) / h
            elif side == "px":    u, v = (y - y0) / d, (z - z0) / h
            elif side == "nx":    u, v = (y1 - y) / d, (z - z0) / h
            elif side == "top":   u, v = (x - x0) / w, (y - y0) / d
            else:                 u, v = (x - x0) / w, (y1 - y) / d
            u = pad + u * (1 - 2 * pad); v = pad + v * (1 - 2 * pad)
            l[uv].uv = ((col + u) / 4, (1 - row + v) / 2)
    bm.to_mesh(me); bm.free()


def uv_front_projection(o, back_uv=(0.02, 0.98)):
    """Planar projection from the front (-Y) over the mesh bounds — used for head/face decals.
    Faces pointing backwards or straight up/down get a single skin-coloured texel."""
    me = o.data
    x0, x1, _, _, z0, z1 = _bbox(me)
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        hidden = n.y > 0.05 or abs(n.z) > 0.8
        for l in f.loops:
            if hidden:
                l[uv].uv = back_uv
            else:
                x, _, z = l.vert.co
                l[uv].uv = ((x - x0) / (x1 - x0), (z - z0) / (z1 - z0))
    bm.to_mesh(me); bm.free()


def uv_world(o, scale=4.0, rot90=False, scale_v=None):
    """Box-projected UVs in world units (1 texture repeat = `scale` units) for tiling materials.
    `scale_v` sets a different vertical repeat for walls (e.g. one locker texture per locker height)."""
    me = o.data
    mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = (mw.to_3x3() @ f.normal)
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = mw @ l.vert.co
            if ax == 0:   u, v = p.y, p.z
            elif ax == 1: u, v = p.x, p.z
            else:         u, v = p.x, p.y
            if rot90:
                u, v = v, u
            l[uv].uv = (u / scale, v / (scale_v if (scale_v and ax != 2) else scale))
    bm.to_mesh(me); bm.free()
