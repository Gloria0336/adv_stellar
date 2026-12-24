#!/usr/bin/env python3
"""Shared Blender 5.3 helpers, exact spec materials, and primitives for Mothership 3D assets."""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SHIP3D_ROOT = os.path.join(REPO_ROOT, "game", "assets", "ship3d")
SHELL_DIR = os.path.join(SHIP3D_ROOT, "shell")
MOD_DIR = os.path.join(SHIP3D_ROOT, "modules")
CHAR_DIR = os.path.join(SHIP3D_ROOT, "characters")
SAMPLES_DIR = os.path.join(REPO_ROOT, "docs", "art3d", "samples")

for d in (SHELL_DIR, MOD_DIR, CHAR_DIR, SAMPLES_DIR):
    os.makedirs(d, exist_ok=True)

MAT_SPECS = {
    "cream": ("d9c9a8", False),
    "cream_dark": ("b5a384", False),
    "white": ("ece6d8", False),
    "orange": ("d8802c", False),
    "orange_dark": ("a85a1c", False),
    "green": ("3f5a4c", False),
    "green_dark": ("2b3f36", False),
    "dark": ("35363c", False),
    "darkest": ("1d1b20", False),
    "teal": ("3f7d8c", False),
    "red": ("b5442a", False),
    "brass": ("b57a32", False),
    "wood": ("6b3a22", False),
    "plant": ("4f8a4a", False),
    "glass": ("8fb4b8", False),
    "wall": ("bfae90", False),
    "floor": ("8f8a86", False),
    "floor_line": ("767170", False),
    "hull": ("33455a", False),
    "zone_core": ("5a7488", False),
    "zone_middle": ("4f7a56", False),
    "zone_outer": ("a8743a", False),
    "skin": ("e6b48c", False),
    "hair_brown": ("4a2f1c", False),
    "navy": ("27365f", False),
    "suit": ("3c62b5", False),
    "suit_dark": ("1e2f66", False),
    "glow_warm": ("ffd79a", True),
    "glow_orange": ("ff9a3c", True),
    "glow_cyan": ("6fe0ea", True),
    "glow_green": ("8fd0a0", True),
    "glow_red": ("e8554a", True),
    "glow_purple": ("9a62d6", True),
}


def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_lin_rgba(h: str):
    return (
        srgb_to_lin(int(h[0:2], 16) / 255.0),
        srgb_to_lin(int(h[2:4], 16) / 255.0),
        srgb_to_lin(int(h[4:6], 16) / 255.0),
        1.0,
    )


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name: str):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    hex_col, is_glow = MAT_SPECS[name]
    rgba = hex_to_lin_rgba(hex_col)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Metallic"].default_value = 0.0
    if is_glow:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = 1.6
    return mat


def set_flat(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = False


def add_box(name, size, center, mat_name, bevel=0.04, rot_euler=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        b = min(bevel, min(size) * 0.35)
        if b >= 0.005:
            bmesh.ops.bevel(
                bm, geom=list(bm.edges), offset=b, offset_type='OFFSET',
                segments=1, profile=0.5, affect='EDGES', clamp_overlap=True,
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(get_mat(mat_name))
    set_flat(obj)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, 'XYZ')
    return obj


def add_prism(name, radius, height, segments, center, mat_name, bevel=0.03, rot_euler=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=height,
    )
    if bevel > 0.0:
        b = min(bevel, radius * 0.3, height * 0.3)
        if b >= 0.005:
            cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
            bmesh.ops.bevel(
                bm, geom=cap_edges, offset=b, offset_type='OFFSET',
                segments=1, profile=0.5, affect='EDGES', clamp_overlap=True,
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(get_mat(mat_name))
    set_flat(obj)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, 'XYZ')
    return obj


def add_icosphere(name, radius, center, mat_name, subdiv=1, scale=(1.0, 1.0, 1.0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(get_mat(mat_name))
    set_flat(obj)
    obj.location = Vector(center)
    return obj


def join_objects(objs, final_name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = final_name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    set_flat(obj)
    return obj


def export_glb(filepath, has_anim=False):
    bpy.ops.object.select_all(action='SELECT')
    kwargs = dict(
        filepath=filepath,
        export_format='GLB',
        export_yup=True,
        export_apply=False,
        export_materials='EXPORT',
        export_cameras=False,
        export_lights=False,
        export_animations=has_anim,
    )
    if has_anim:
        kwargs["export_animation_mode"] = 'NLA_TRACKS'
    bpy.ops.export_scene.gltf(**kwargs)
    print(f"Exported: {os.path.relpath(filepath, REPO_ROOT)}")


def import_glb_at(path, loc=(0, 0, 0), rot_z_deg=0.0, rot_euler_deg=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = list(set(bpy.data.objects) - before)
    roots = [o for o in added if o.parent is None]
    for r in roots:
        r.rotation_mode = 'XYZ'
        r.location = Vector(loc)
        if rot_euler_deg is not None:
            r.rotation_euler = Euler(tuple(math.radians(a) for a in rot_euler_deg), 'XYZ')
        else:
            r.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), 'XYZ')
    return roots


def setup_render(res_x, res_y, samples=40, bg_hex="0b101b", bg_str=0.55):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    world = bpy.data.worlds.new("ShipWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_to_lin_rgba(bg_hex)
    bg.inputs["Strength"].default_value = bg_str


def add_light(name, ltype, loc, energy, color_hex="ffffff", size=2.0, rot_euler=(0, 0, 0)):
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.energy = energy
    ld.color = hex_to_lin_rgba(color_hex)[:3]
    if ltype == 'AREA':
        ld.size = size
    elif ltype == 'SUN':
        ld.angle = math.radians(8.0)
    lo = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = Euler(rot_euler, 'XYZ')
    return lo
