#!/usr/bin/env python3
"""
Blender 5.3 Python script to generate Batch 0 3D Mothership Assets (.glb)
and render review images (sample_room.png, sample_heroine.png).

Usage:
  blender --background --python tools/art3d/build_batch0.py

Strictly adheres to docs/art3d/MOTHERSHIP_3D_SPEC.md:
  - Chunky beveled low-poly (1-segment bevel 0.04-0.10m), flat-shaded, zero textures
  - Exact material names & sRGB colors, roughness=0.85, metallic=0.0, glow_* emissive
  - glTF 2.0 (.glb), Y-up, meters, scale=1, no lights/cameras/hidden objects inside GLBs
  - Blender coords -> glTF coords (export_yup=True): (X, Z, -Y)
    => Screen up (-Z glTF) = +Y Blender; Front (+Z glTF) = -Y Blender; Up (+Y glTF) = +Z Blender
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SHIP3D_ROOT = os.path.join(REPO_ROOT, "game", "assets", "ship3d")
SHELL_DIR = os.path.join(SHIP3D_ROOT, "shell")
MOD_DIR = os.path.join(SHIP3D_ROOT, "modules")
CHAR_DIR = os.path.join(SHIP3D_ROOT, "characters")
SAMPLES_DIR = os.path.join(REPO_ROOT, "docs", "art3d", "samples")

for d in (SHELL_DIR, MOD_DIR, CHAR_DIR, SAMPLES_DIR):
    os.makedirs(d, exist_ok=True)


# =============================================================================
# 1. Exact Spec Material Palette (sRGB -> Linear for Blender Principled BSDF)
# =============================================================================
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
    # Emissive glow_* materials
    "glow_warm": ("ffd79a", True),
    "glow_orange": ("ff9a3c", True),
    "glow_cyan": ("6fe0ea", True),
    "glow_green": ("8fd0a0", True),
    "glow_red": ("e8554a", True),
    "glow_purple": ("9a62d6", True),
}


def srgb_channel_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(h: str):
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (srgb_channel_to_linear(r), srgb_channel_to_linear(g), srgb_channel_to_linear(b), 1.0)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_mat(name: str):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    hex_col, is_glow = MAT_SPECS[name]
    rgba = hex_to_linear_rgba(hex_col)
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


# =============================================================================
# 2. Chunky Low-Poly Geometry Primitives (Flat-Shaded, 1-Segment Bevel)
# =============================================================================
def set_flat_shading(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = False


def add_box(name, size, center, mat_name, bevel=0.04, rot_euler=(0.0, 0.0, 0.0), parent=None):
    """Create a chunky beveled box with exact outer dimensions `size=(sx, sy, sz)` centered at `center`."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        max_b = min(size[0], size[1], size[2]) * 0.35
        b = min(bevel, max_b)
        if b >= 0.005:
            bmesh.ops.bevel(
                bm,
                geom=list(bm.edges),
                offset=b,
                offset_type='OFFSET',
                segments=1,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(get_mat(mat_name))
    set_flat_shading(obj)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, 'XYZ')
    if parent is not None:
        obj.parent = parent
    return obj


def add_prism(name, radius, height, segments, center, mat_name, bevel=0.03, rot_euler=(0.0, 0.0, 0.0), parent=None):
    """Create a low-poly cylinder/prism centered at `center`."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=height,
    )
    if bevel > 0.0:
        b = min(bevel, radius * 0.3, height * 0.3)
        if b >= 0.005:
            cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=b,
                offset_type='OFFSET',
                segments=1,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(get_mat(mat_name))
    set_flat_shading(obj)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, 'XYZ')
    if parent is not None:
        obj.parent = parent
    return obj


def add_icosphere(name, radius, center, mat_name, subdiv=1, scale=(1.0, 1.0, 1.0), parent=None):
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
    set_flat_shading(obj)
    obj.location = Vector(center)
    if parent is not None:
        obj.parent = parent
    return obj


def join_objects(objs, final_name):
    """Join multiple mesh objects into a single clean mesh at world origin (0,0,0), scale=1."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = final_name
    # Apply transforms so origin is strictly (0,0,0) and scale is (1,1,1)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    set_flat_shading(obj)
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


# =============================================================================
# 3. Shell Models: floor_core, wall_solid, wall_door, wall_post
# =============================================================================
def build_floor_core():
    """3.0x3.0m floor slab, top face strictly at Z=0.0 (Y=0 in glTF), non-overlapping inlaid seams."""
    clear_scene()
    mesh = bpy.data.meshes.new("floor_core")
    obj = bpy.data.objects.new("floor_core", mesh)
    bpy.context.collection.objects.link(obj)

    m_floor = get_mat("floor")
    m_line = get_mat("floor_line")
    m_zone = get_mat("zone_core")
    obj.data.materials.append(m_floor)  # 0
    obj.data.materials.append(m_line)   # 1
    obj.data.materials.append(m_zone)   # 2

    # Build clean non-overlapping 2D grid on top face Z=0.0, extruded down to Z=-0.10
    # Coordinates along X and Y from -1.5 to +1.5:
    # Tile seams at -1.5, -0.5, +0.5, +1.5 (width 0.04m -> ±0.02 around grid lines!)
    # Plus corner zone_core brackets near (±0.5, ±0.5)
    coords = sorted(set([
        -1.50, -1.48,
        -0.52, -0.48, -0.26,
        0.26, 0.48, 0.52,
        1.48, 1.50,
    ]))

    bm = bmesh.new()
    n = len(coords)
    top_verts = [[bm.verts.new((coords[ix], coords[iy], 0.0)) for ix in range(n)] for iy in range(n)]

    for iy in range(n - 1):
        y0, y1 = coords[iy], coords[iy + 1]
        ym = 0.5 * (y0 + y1)
        for ix in range(n - 1):
            x0, x1 = coords[ix], coords[ix + 1]
            xm = 0.5 * (x0 + x1)
            f = bm.faces.new((
                top_verts[iy][ix],
                top_verts[iy][ix + 1],
                top_verts[iy + 1][ix + 1],
                top_verts[iy + 1][ix],
            ))
            # Classify face material (zero overlapping faces!)
            is_outer_seam = (abs(xm) > 1.485 or abs(ym) > 1.485)
            is_mid_seam_x = (0.48 <= abs(xm) <= 0.52)
            is_mid_seam_y = (0.48 <= abs(ym) <= 0.52)

            # Short L-shaped zone_core brackets at the 4 walkway intersection corners (±0.5, ±0.5)
            is_zone_corner = (
                (is_mid_seam_x and 0.26 <= abs(ym) <= 0.52) or
                (is_mid_seam_y and 0.26 <= abs(xm) <= 0.52)
            )
            if is_zone_corner:
                f.material_index = 2  # zone_core
            elif is_outer_seam or is_mid_seam_x or is_mid_seam_y:
                f.material_index = 1  # floor_line
            else:
                f.material_index = 0  # floor

    # Add 4 clean side walls + bottom face (Z=-0.10) to make it a closed solid slab
    b0 = bm.verts.new((-1.5, -1.5, -0.10))
    b1 = bm.verts.new((1.5, -1.5, -0.10))
    b2 = bm.verts.new((1.5, 1.5, -0.10))
    b3 = bm.verts.new((-1.5, 1.5, -0.10))
    bf = bm.faces.new((b0, b3, b2, b1))
    bf.material_index = 0

    # Side skirts connecting boundary top_verts to bottom corners
    for ix in range(n - 1):
        # South (-Y)
        f = bm.faces.new((top_verts[0][ix + 1], top_verts[0][ix], b0 if ix == 0 else b1))
        # Better: build exact bottom perimeter vertices so sides are clean quads!
    bm.free()

    # Clean quad-extruded version:
    bm = bmesh.new()
    top_v = [[bm.verts.new((coords[ix], coords[iy], 0.0)) for ix in range(n)] for iy in range(n)]
    for iy in range(n - 1):
        ym = 0.5 * (coords[iy] + coords[iy + 1])
        for ix in range(n - 1):
            xm = 0.5 * (coords[ix] + coords[ix + 1])
            f = bm.faces.new((top_v[iy][ix], top_v[iy][ix + 1], top_v[iy + 1][ix + 1], top_v[iy + 1][ix]))
            is_outer = (abs(xm) > 1.485 or abs(ym) > 1.485)
            is_mx = (0.48 <= abs(xm) <= 0.52)
            is_my = (0.48 <= abs(ym) <= 0.52)
            is_zone = (is_mx and 0.26 <= abs(ym) <= 0.52) or (is_my and 0.26 <= abs(xm) <= 0.52)
            f.material_index = 2 if is_zone else (1 if (is_outer or is_mx or is_my) else 0)

    # Extrude boundary edges downward to Z=-0.10 cleanly
    boundary_edges = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.extrude_edge_only(bm, edges=boundary_edges)
    ext_verts = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in ext_verts:
        v.co.z = -0.10
    for g in res["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = 0
    # Cap bottom
    bot_edges = [e for e in bm.edges if e.is_boundary]
    cap = bmesh.ops.contextual_create(bm, geom=bot_edges)
    for g in cap.get("faces", []):
        g.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat_shading(obj)
    export_glb(os.path.join(SHELL_DIR, "floor_core.glb"))


def build_wall_segment_mesh(x0, x1, y_half=0.15, h_total=1.10, cap_h=0.08, base_h=0.08):
    """Build a crisp flush-mating wall wing from x0 to x1 with darkest top cap and dark baseboard."""
    objs = []
    w = x1 - x0
    xc = 0.5 * (x0 + x1)
    # 1) Baseboard (Z = 0.0 .. base_h) — exact flush width so walls mate seamlessly
    objs.append(add_box("base", (w, y_half * 2, base_h), (xc, 0.0, base_h * 0.5), "dark", bevel=0.0))
    # 2) Main wall body (Z = base_h .. h_total - cap_h)
    body_h = h_total - cap_h - base_h
    objs.append(add_box("body", (w, y_half * 2, body_h), (xc, 0.0, base_h + body_h * 0.5), "wall", bevel=0.0))
    # 3) Darkest top cap (Z = h_total - cap_h .. h_total) — flush ends, equal height across all 3 wall types!
    objs.append(add_box("cap", (w, y_half * 2, cap_h), (xc, 0.0, h_total - cap_h * 0.5), "darkest", bevel=0.0))
    return objs


def build_wall_solid():
    """2.7x0.3m solid wall along X, height 1.1m, flush with wall_post & wall_door."""
    clear_scene()
    objs = build_wall_segment_mesh(-1.35, 1.35)
    # Subtle industrial wainscot rib on front & back (stays strictly inside ±0.15? Wait: keep wall thickness <=0.30!)
    # Instead of protruding past 0.15, keep outer footprint strictly 2.7x0.3m (0.15 half-thickness)!
    join_objects(objs, "wall_solid")
    export_glb(os.path.join(SHELL_DIR, "wall_solid.glb"))


def build_wall_door():
    """2.7x0.3m doorway wall along X, center 1.0m clear (X in [-0.5, +0.5]), NO door leaf, height 1.1m."""
    clear_scene()
    objs = []
    # Left wing: -1.35 .. -0.55 wall + -0.55 .. -0.50 green doorframe jamb!
    objs.extend(build_wall_segment_mesh(-1.35, -0.55))
    objs.append(add_box("jamb_l_body", (0.05, 0.30, 1.02), (-0.525, 0.0, 0.51), "green", bevel=0.0))
    objs.append(add_box("jamb_l_cap", (0.05, 0.30, 0.08), (-0.525, 0.0, 1.06), "darkest", bevel=0.0))

    # Right wing: +0.50 .. +0.55 green doorframe jamb + +0.55 .. +1.35 wall!
    objs.append(add_box("jamb_r_body", (0.05, 0.30, 1.02), (0.525, 0.0, 0.51), "green", bevel=0.0))
    objs.append(add_box("jamb_r_cap", (0.05, 0.30, 0.08), (0.525, 0.0, 1.06), "darkest", bevel=0.0))
    objs.extend(build_wall_segment_mesh(0.55, 1.35))

    join_objects(objs, "wall_door")
    export_glb(os.path.join(SHELL_DIR, "wall_door.glb"))


def build_wall_post():
    """0.3x0.3m corner/junction post, height 1.1m, flush with wall_solid & wall_door."""
    clear_scene()
    objs = build_wall_segment_mesh(-0.15, 0.15)
    join_objects(objs, "wall_post")
    export_glb(os.path.join(SHELL_DIR, "wall_post.glb"))


# =============================================================================
# 4. Module: mod_morale_bay.glb (6x6m 2x2, max height <= 1.0m, <= 10 materials)
#    Valid equipment bands on X & Y: [-2.75, -2.00], [-1.00, +1.00], [+2.00, +2.75]
#    Materials (10): orange, orange_dark, cream, green, dark, darkest, wood, plant, glow_warm, glow_cyan
# =============================================================================
def add_potted_plant(objs, cx, cy):
    """Chunky low-poly potted plant (~0.56m wide, height 0.80m) centered at (cx, cy)."""
    # Beveled dark planter pot
    objs.append(add_box("pot_base", (0.46, 0.46, 0.34), (cx, cy, 0.17), "dark", bevel=0.05))
    objs.append(add_box("pot_rim", (0.52, 0.52, 0.08), (cx, cy, 0.35), "orange_dark", bevel=0.02))
    objs.append(add_box("pot_soil", (0.40, 0.40, 0.04), (cx, cy, 0.38), "wood", bevel=0.0))
    # Layered faceted low-poly foliage clusters (super readable bright green from top-down!)
    objs.append(add_icosphere("leaf_c", 0.20, (cx, cy, 0.58), "plant", subdiv=1, scale=(1.1, 1.1, 0.95)))
    for dx, dy, dz, r in [
        (-0.14, 0.10, 0.50, 0.14),
        (0.14, 0.10, 0.52, 0.14),
        (-0.12, -0.13, 0.49, 0.13),
        (0.13, -0.12, 0.51, 0.14),
        (0.0, 0.02, 0.70, 0.12),
    ]:
        objs.append(add_icosphere("leaf", r, (cx + dx, cy + dy, dz), "plant", subdiv=1, scale=(1.05, 1.05, 0.85)))


def add_sofa(objs, cx, cy, facing_south=True):
    """Chunky beveled low-poly lounge sofa (~1.52 x 0.62 x 0.68m) inspired by ref style."""
    s = 1.0 if facing_south else -1.0  # backrest at +s*0.21 in Y
    # Recessed dark plinth base
    objs.append(add_box("sofa_base", (1.44, 0.56, 0.12), (cx, cy, 0.06), "dark", bevel=0.03))
    # Thick beveled seat cushion (split into 2 cushions for rich top-down read!)
    for dx in (-0.33, 0.33):
        objs.append(add_box("sofa_seat", (0.64, 0.54, 0.22), (cx + dx, cy - s * 0.02, 0.22), "orange", bevel=0.05))
    # Thick angled/beveled backrest
    objs.append(add_box("sofa_back", (1.36, 0.20, 0.44), (cx, cy + s * 0.20, 0.46), "orange", bevel=0.06))
    # Chunky armrests on left & right
    for dx in (-0.68, 0.68):
        objs.append(add_box("sofa_arm", (0.18, 0.60, 0.38), (cx + dx, cy, 0.30), "orange_dark", bevel=0.05))


def add_bookshelf_unit(objs, cx, cy, face_dir=1):
    """Chunky low-poly bookshelf / lounge cabinet in side 0.75x2.0 zone (width 0.56m, depth 1.48m, h 0.88m)."""
    # Main cabinet shell
    objs.append(add_box("cab_base", (0.54, 1.44, 0.12), (cx, cy, 0.06), "dark", bevel=0.03))
    objs.append(add_box("cab_body", (0.56, 1.48, 0.68), (cx, cy, 0.46), "green", bevel=0.05))
    # Top recessed tray + warm top light bar (readable from 82 deg top-down!)
    objs.append(add_box("cab_top_trim", (0.44, 1.28, 0.06), (cx, cy, 0.81), "cream", bevel=0.02))
    # Chunky stylized books / lounge cassette stacks on top shelf
    book_specs = [
        (-0.42, 0.10, "orange"), (-0.28, 0.12, "orange_dark"), (-0.14, 0.09, "cream"),
        (0.18, 0.11, "orange"), (0.32, 0.10, "wood"), (0.44, 0.11, "cream"),
    ]
    for dy, bw, m in book_specs:
        objs.append(add_box("book", (0.28, bw, 0.12), (cx - face_dir * 0.04, cy + dy, 0.88), m, bevel=0.02))
    # Warm reading light bar centered on top
    objs.append(add_box("cab_lamp_frame", (0.14, 0.26, 0.06), (cx + face_dir * 0.10, cy, 0.84), "darkest", bevel=0.01))
    objs.append(add_box("cab_lamp_glow", (0.10, 0.20, 0.04), (cx + face_dir * 0.10, cy, 0.87), "glow_warm", bevel=0.01))


def add_corner_lamp(objs, cx, cy):
    """Chunky low-poly warm lounge floor lamp + side stand in 0.75x0.75 corner (h 0.86m)."""
    objs.append(add_box("lamp_stand", (0.46, 0.46, 0.36), (cx, cy, 0.18), "dark", bevel=0.05))
    objs.append(add_box("lamp_table", (0.50, 0.50, 0.08), (cx, cy, 0.39), "cream", bevel=0.03))
    objs.append(add_prism("lamp_pole", 0.06, 0.30, 8, (cx, cy, 0.56), "dark", bevel=0.01))
    objs.append(add_box("lamp_shade", (0.34, 0.34, 0.16), (cx, cy, 0.74), "orange_dark", bevel=0.04))
    # Bright top diffuser so warm glow is super clear from top-down!
    objs.append(add_box("lamp_top_glow", (0.26, 0.26, 0.06), (cx, cy, 0.83), "glow_warm", bevel=0.02))


def build_mod_morale_bay():
    """6.0x6.0m 2x2 Morale / Lounge Bay, origin (0,0,0), all equipment inside valid zones, height <= 1.0m."""
    clear_scene()
    objs = []

    # 1) CENTRAL 2.0x2.0 ZONE (X, Y in [-1.0, +1.0]): Rug + Twin Sofas + Low Coffee Table
    # Rug (thickness 0.018m <= 0.02m)
    objs.append(add_box("rug_outer", (1.92, 1.92, 0.016), (0.0, 0.0, 0.008), "wood", bevel=0.0))
    objs.append(add_box("rug_inner", (1.68, 1.68, 0.018), (0.0, 0.0, 0.009), "orange_dark", bevel=0.0))

    # North & South plush orange sofas
    add_sofa(objs, 0.0, 0.62, facing_south=True)
    add_sofa(objs, 0.0, -0.62, facing_south=False)

    # Central low coffee table (1.08 x 0.46 x 0.34m)
    objs.append(add_box("tbl_ped", (0.52, 0.28, 0.24), (0.0, 0.0, 0.12), "dark", bevel=0.04))
    objs.append(add_box("tbl_top", (1.08, 0.46, 0.10), (0.0, 0.0, 0.28), "cream", bevel=0.04))
    # Tabletop items: 2 chunky mugs + glowing tabletop game/holo tray
    objs.append(add_box("tray_frame", (0.42, 0.26, 0.04), (-0.16, 0.0, 0.34), "darkest", bevel=0.01))
    objs.append(add_box("tray_glow", (0.34, 0.18, 0.04), (-0.16, 0.0, 0.35), "glow_warm", bevel=0.01))
    objs.append(add_prism("mug1", 0.055, 0.10, 8, (0.24, 0.08, 0.38), "orange", bevel=0.01))
    objs.append(add_prism("mug2", 0.055, 0.10, 8, (0.36, -0.07, 0.38), "green", bevel=0.01))

    # 2) TOP-CENTER 2.0x0.75 ZONE (X in [-1.0, +1.0], Y in [+2.0, +2.75]): Wide Angled Lounge Screen!
    objs.append(add_box("tv_base", (1.76, 0.54, 0.36), (0.0, 2.38, 0.18), "dark", bevel=0.05))
    objs.append(add_box("tv_shelf", (1.82, 0.58, 0.08), (0.0, 2.38, 0.39), "cream", bevel=0.03))
    # Upward-tilted widescreen housing (tilted 38 deg back so top-down camera clearly sees the screen!)
    objs.append(add_box(
        "tv_bezel", (1.56, 0.16, 0.50), (0.0, 2.46, 0.68), "darkest",
        bevel=0.03, rot_euler=(math.radians(-38), 0.0, 0.0)
    ))
    objs.append(add_box(
        "tv_screen", (1.40, 0.06, 0.36), (0.0, 2.40, 0.70), "glow_cyan",
        bevel=0.01, rot_euler=(math.radians(-38), 0.0, 0.0)
    ))
    # Two small speaker/lamp pods flanking the screen
    for sx in (-0.82, 0.82):
        objs.append(add_box("spk", (0.16, 0.24, 0.20), (sx, 2.38, 0.52), "green", bevel=0.03))

    # 3) LEFT & RIGHT 0.75x2.0 SIDE ZONES: Bookshelf / Recreation Cabinets
    add_bookshelf_unit(objs, -2.38, 0.0, face_dir=1)
    add_bookshelf_unit(objs, 2.38, 0.0, face_dir=-1)

    # 4) BOTTOM-CENTER 2.0x0.75 ZONE (X in [-1.0, +1.0], Y in [-2.75, -2.0]): Long Lounge Planter Box!
    objs.append(add_box("planter_base", (1.76, 0.54, 0.38), (0.0, -2.38, 0.19), "cream", bevel=0.05))
    objs.append(add_box("planter_rim", (1.82, 0.58, 0.08), (0.0, -2.38, 0.40), "dark", bevel=0.02))
    objs.append(add_box("planter_soil", (1.64, 0.42, 0.04), (0.0, -2.38, 0.43), "wood", bevel=0.0))
    for px in (-0.60, -0.20, 0.20, 0.60):
        objs.append(add_icosphere("bush", 0.20, (px, -2.38, 0.58), "plant", subdiv=1, scale=(1.1, 0.95, 0.85)))
        objs.append(add_icosphere("bush_top", 0.14, (px + 0.05, -2.34, 0.70), "plant", subdiv=1, scale=(1.0, 1.0, 0.8)))

    # 5) 4 CORNERS (0.75x0.75): 2 Top Potted Plants + 2 Bottom Warm Lounge Lamps
    add_potted_plant(objs, -2.38, 2.38)
    add_potted_plant(objs, 2.38, 2.38)
    add_corner_lamp(objs, -2.38, -2.38)
    add_corner_lamp(objs, 2.38, -2.38)

    join_objects(objs, "mod_morale_bay")
    export_glb(os.path.join(MOD_DIR, "mod_morale_bay.glb"))


# =============================================================================
# 5. Character: chr_heroine.glb (height 1.10m, width <= 0.55m, facing -Y Blender / +Z glTF)
#    Includes looping `idle` (2.0s) and `walk` (0.6s) animations via clean Armature!
# =============================================================================
def build_chr_heroine():
    """Stylized 2.5-head-body heroine with dark brown bob, navy uniform, top-of-shoulder orange stripes."""
    clear_scene()
    bpy.context.scene.render.fps = 24

    # 1) Create clean 7-bone Armature
    arm_data = bpy.data.armatures.new("HeroineRig")
    arm_obj = bpy.data.objects.new("HeroineRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def make_bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = parent
        return b

    b_root = make_bone("Root", (0, 0, 0.0), (0, 0, 0.15))
    b_torso = make_bone("Torso", (0, 0, 0.34), (0, 0, 0.66), b_root)
    b_head = make_bone("Head", (0, 0, 0.66), (0, 0, 1.08), b_torso)
    b_arm_l = make_bone("Arm_L", (-0.19, 0, 0.60), (-0.19, 0, 0.36), b_torso)
    b_arm_r = make_bone("Arm_R", (0.19, 0, 0.60), (0.19, 0, 0.36), b_torso)
    b_leg_l = make_bone("Leg_L", (-0.085, 0, 0.34), (-0.085, 0, 0.0), b_root)
    b_leg_r = make_bone("Leg_R", (0.085, 0, 0.34), (0.085, 0, 0.0), b_root)

    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_bone_vg(mesh_obj, bone_name):
        """Assign 100% vertex weight to a single bone for crisp rigid low-poly glTF skinning."""
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    body_meshes = []

    # 2) Build Head + Dark Brown Chin-Length Bob Hair (Z = 0.66 .. 1.08, width ~0.37m)
    head_parts = []
    head_parts.append(add_box("face_core", (0.31, 0.29, 0.33), (0.0, -0.01, 0.84), "skin", bevel=0.07))
    head_parts.append(add_box("eye_l", (0.045, 0.03, 0.065), (-0.068, -0.150, 0.83), "darkest", bevel=0.008))
    head_parts.append(add_box("eye_r", (0.045, 0.03, 0.065), (0.068, -0.150, 0.83), "darkest", bevel=0.008))
    head_parts.append(add_box("hair_crown", (0.37, 0.35, 0.16), (0.0, 0.01, 1.00), "hair_brown", bevel=0.06))
    head_parts.append(add_box("hair_back", (0.37, 0.16, 0.34), (0.0, 0.11, 0.85), "hair_brown", bevel=0.05))
    head_parts.append(add_box("hair_side_l", (0.09, 0.26, 0.32), (-0.16, 0.02, 0.83), "hair_brown", bevel=0.03))
    head_parts.append(add_box("hair_side_r", (0.09, 0.26, 0.32), (0.16, 0.02, 0.83), "hair_brown", bevel=0.03))
    head_parts.append(add_box("hair_bang_l", (0.17, 0.08, 0.09), (-0.07, -0.135, 0.94), "hair_brown", bevel=0.025))
    head_parts.append(add_box("hair_bang_r", (0.15, 0.08, 0.08), (0.08, -0.135, 0.945), "hair_brown", bevel=0.025))
    head_parts.append(add_prism("neck", 0.055, 0.08, 8, (0.0, 0.0, 0.67), "skin", bevel=0.01))
    body_meshes.append(assign_bone_vg(join_objects(head_parts, "Heroine_Head"), "Head"))

    # 3) Build Torso (Navy Trainee Uniform + Prominent Orange Stripes Extending Over Top of Shoulders!)
    torso_parts = []
    torso_parts.append(add_box("chest", (0.32, 0.22, 0.30), (0.0, 0.0, 0.50), "navy", bevel=0.04))
    torso_parts.append(add_box("chest_stripe", (0.33, 0.23, 0.055), (0.0, 0.0, 0.55), "orange", bevel=0.015))
    torso_parts.append(add_box("sh_stripe_l", (0.10, 0.20, 0.045), (-0.12, 0.0, 0.645), "orange", bevel=0.015))
    torso_parts.append(add_box("sh_stripe_r", (0.10, 0.20, 0.045), (0.12, 0.0, 0.645), "orange", bevel=0.015))
    torso_parts.append(add_box("belt", (0.33, 0.23, 0.055), (0.0, 0.0, 0.365), "dark", bevel=0.015))
    torso_parts.append(add_box("buckle", (0.07, 0.04, 0.05), (0.0, -0.11, 0.365), "brass", bevel=0.01))
    body_meshes.append(assign_bone_vg(join_objects(torso_parts, "Heroine_Torso"), "Torso"))

    # 4) Build Left & Right Arms (total width ~0.51m <= 0.55m)
    for side, sx, bname in [("L", -0.205, "Arm_L"), ("R", 0.205, "Arm_R")]:
        aparts = []
        aparts.append(add_box(f"sh_{side}", (0.105, 0.13, 0.075), (sx, 0.0, 0.605), "orange", bevel=0.025))
        aparts.append(add_box(f"slv_{side}", (0.095, 0.11, 0.18), (sx, 0.0, 0.49), "navy", bevel=0.025))
        aparts.append(add_box(f"hnd_{side}", (0.085, 0.09, 0.085), (sx, -0.01, 0.37), "skin", bevel=0.025))
        body_meshes.append(assign_bone_vg(join_objects(aparts, f"Heroine_{bname}"), bname))

    # 5) Build Left & Right Legs + Boots (bottom strictly at Z=0.0!)
    for side, sx, bname in [("L", -0.085, "Leg_L"), ("R", 0.085, "Leg_R")]:
        lparts = []
        lparts.append(add_box(f"leg_{side}", (0.12, 0.14, 0.21), (sx, 0.0, 0.24), "navy", bevel=0.025))
        lparts.append(add_box(f"boot_{side}", (0.125, 0.18, 0.14), (sx, -0.02, 0.07), "dark", bevel=0.03))
        body_meshes.append(assign_bone_vg(join_objects(lparts, f"Heroine_{bname}"), bname))

    # Join all body parts into 1 clean skinned mesh parented to Armature (1 draw call in Godot!)
    hero_mesh = join_objects(body_meshes, "chr_heroine")
    hero_mesh.parent = arm_obj
    mod = hero_mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    # 6) Create Two Clean Looping Actions as NLA Tracks: `idle` (2.0s = 48f) & `walk` (0.6s = 15f)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_euler = (0.0, 0.0, 0.0)

    def key_all(frame):
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    # --- Action 1: `idle` (frames 1..49 = 48 frames = 2.0s @ 24fps, smooth loop) ---
    act_idle = bpy.data.actions.new(name="idle")
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act_idle

    for f, phase in [(1, 0.0), (13, 0.25), (25, 0.5), (37, 0.75), (49, 1.0)]:
        reset_pose()
        s = math.sin(phase * 2.0 * math.pi)
        # Gentle vertical breathing on torso (in bone-local Y axis since bone points +Z!)
        arm_obj.pose.bones["Torso"].location = (0.0, 0.018 * s, 0.0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(3.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (0.0, 0.0, math.radians(-3.5 * s))
        arm_obj.pose.bones["Arm_R"].rotation_euler = (0.0, 0.0, math.radians(3.5 * s))
        key_all(f)

    # Push `idle` to NLA track
    t_idle = arm_obj.animation_data.nla_tracks.new()
    t_idle.name = "idle"
    t_idle.strips.new("idle", 1, act_idle)

    # --- Action 2: `walk` (frames 1..15 = 14 frames = 0.583s ≈ 0.6s @ 24fps, smooth in-place loop) ---
    act_walk = bpy.data.actions.new(name="walk")
    arm_obj.animation_data.action = act_walk

    for f, phase in [(1, 0.0), (4, 0.25), (8, 0.5), (11, 0.75), (15, 1.0)]:
        reset_pose()
        s = math.sin(phase * 2.0 * math.pi)
        bob = abs(math.cos(phase * 2.0 * math.pi)) * 0.025
        # Legs swing forward/back (around local X)
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(28.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-28.0 * s), 0.0, 0.0)
        # Arms swing opposite to legs
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-24.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(24.0 * s), 0.0, 0.0)
        # Crisp double-bounce walk bob + subtle hip twist
        arm_obj.pose.bones["Torso"].location = (0.0, bob, 0.0)
        arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(4.0), math.radians(5.0 * s), 0.0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-3.0), math.radians(-3.0 * s), 0.0)
        key_all(f)

    t_walk = arm_obj.animation_data.nla_tracks.new()
    t_walk.name = "walk"
    t_walk.strips.new("walk", 1, act_walk)

    # Clear active action so glTF exports both NLA tracks cleanly
    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')

    export_glb(os.path.join(CHAR_DIR, "chr_heroine.glb"), has_anim=True)


# =============================================================================
# 6. Render Review Samples: sample_room.png (1280x720) & sample_heroine.png
# =============================================================================
def setup_render_engine(res_x, res_y, samples=48):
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

    # Dark space world backdrop (#060910) with soft ambient fill
    world = bpy.data.worlds.new("ShipWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_to_linear_rgba("0b101b")
    bg.inputs["Strength"].default_value = 0.55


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


def add_light(name, ltype, loc, energy, color_hex="ffffff", size=2.0, rot_euler=(0, 0, 0)):
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.energy = energy
    ld.color = hex_to_linear_rgba(color_hex)[:3]
    if ltype == 'AREA':
        ld.size = size
    elif ltype == 'SUN':
        ld.angle = math.radians(8.0)
    lo = bpy.data.objects.new(name=name, object_data=ld)
    bpy.context.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = Euler(rot_euler, 'XYZ')
    return lo


def render_sample_room():
    """Assemble actual exported Batch 0 GLBs into a 2x2 Morale Bay + Heroine and render at exact spec camera."""
    clear_scene()
    setup_render_engine(1280, 720, samples=48)

    p_floor = os.path.join(SHELL_DIR, "floor_core.glb")
    p_wsolid = os.path.join(SHELL_DIR, "wall_solid.glb")
    p_wdoor = os.path.join(SHELL_DIR, "wall_door.glb")
    p_wpost = os.path.join(SHELL_DIR, "wall_post.glb")
    p_morale = os.path.join(MOD_DIR, "mod_morale_bay.glb")
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")

    # 1) 4 floor_core tiles (2x2 = 6x6m centered at 0,0)
    for fx in (-1.5, 1.5):
        for fy in (-1.5, 1.5):
            import_glb_at(p_floor, (fx, fy, 0.0))

    # 2) Perimeter walls (2x2 room: X in [-3, +3], Y in [-3, +3])
    # North (+Y=3.0): solid left, door right
    import_glb_at(p_wsolid, (-1.5, 3.0, 0.0), 0.0)
    import_glb_at(p_wdoor, (1.5, 3.0, 0.0), 0.0)
    # South (-Y=-3.0): door left, solid right
    import_glb_at(p_wdoor, (-1.5, -3.0, 0.0), 0.0)
    import_glb_at(p_wsolid, (1.5, -3.0, 0.0), 0.0)
    # West (-X=-3.0): solid top, door bottom
    import_glb_at(p_wsolid, (-3.0, 1.5, 0.0), 90.0)
    import_glb_at(p_wdoor, (-3.0, -1.5, 0.0), 90.0)
    # East (+X=+3.0): door top, solid bottom
    import_glb_at(p_wdoor, (3.0, 1.5, 0.0), 90.0)
    import_glb_at(p_wsolid, (3.0, -1.5, 0.0), 90.0)

    # 3) 8 perimeter wall_posts at grid intersections
    for px, py in [
        (-3.0, 3.0), (0.0, 3.0), (3.0, 3.0),
        (-3.0, 0.0), (3.0, 0.0),
        (-3.0, -3.0), (0.0, -3.0), (3.0, -3.0),
    ]:
        import_glb_at(p_wpost, (px, py, 0.0))

    # 4) Morale Bay module at (0, 0, 0)
    import_glb_at(p_morale, (0.0, 0.0, 0.0))

    # 5) Heroine standing cleanly in the walkable corridor (X=1.5, Y=1.4)
    import_glb_at(p_hero, (1.5, 1.35, 0.0), 0.0)

    # 6) Warm cozy sci-fi room lighting (soft directional key + warm interior fill + cyan screen bounce)
    add_light("KeySun", 'SUN', (4, -4, 10), 2.4, "fff0d8", rot_euler=(math.radians(24), math.radians(-18), math.radians(15)))
    add_light("WarmRoomFill", 'AREA', (0.0, 0.0, 4.5), 140.0, "ffe0b0", size=4.5)
    add_light("LampBounceL", 'POINT', (-2.2, -2.2, 1.2), 35.0, "ffd79a")
    add_light("LampBounceR", 'POINT', (2.2, -2.2, 1.2), 35.0, "ffd79a")
    add_light("ScreenBounce", 'POINT', (0.0, 1.9, 1.1), 22.0, "6fe0ea")

    # 7) EXACT Spec Camera: Perspective, vertical FOV = 34 deg, pitch 82 deg down, ~10.5m vertical span
    cam_data = bpy.data.cameras.new("SpecCam")
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(34.0)
    cam_obj = bpy.data.objects.new("SpecCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)

    dist = 10.5 / (2.0 * math.tan(math.radians(17.0)))  # 17.172 m
    pitch_rad = math.radians(82.0)
    cam_obj.location = Vector((0.0, -dist * math.cos(pitch_rad), dist * math.sin(pitch_rad)))
    cam_obj.rotation_euler = Euler((math.radians(90.0 - 82.0), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_obj

    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_room.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_room.png")


def render_sample_heroine():
    """Render Top (82°), Front, and Side views of chr_heroine.glb side-by-side into sample_heroine.png."""
    clear_scene()
    setup_render_engine(1200, 460, samples=48)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = hex_to_linear_rgba("2c303a")
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85

    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")

    # Place 3 instances side by side facing a single clean studio camera:
    # Left (-1.05): Tilted forward 82° around X to show exact Top-Down (俯視) view!
    # Center (0.0): Front view (正面)
    # Right (+1.05): Side view (側面, rotated 90° around Z)
    import_glb_at(p_hero, (-1.05, 0.45, 0.55), rot_euler_deg=(82.0, 0.0, 0.0))
    import_glb_at(p_hero, (0.0, 0.0, 0.0), rot_euler_deg=(0.0, 0.0, 0.0))
    import_glb_at(p_hero, (1.05, 0.0, 0.0), rot_euler_deg=(0.0, 0.0, 90.0))

    # Studio 3-point lighting
    add_light("Key", 'AREA', (-1.8, -3.2, 2.8), 180.0, "fff4e4", size=2.5, rot_euler=(math.radians(52), 0, math.radians(-28)))
    add_light("Fill", 'AREA', (2.2, -2.4, 1.8), 75.0, "d8e6ff", size=2.5, rot_euler=(math.radians(60), 0, math.radians(38)))
    add_light("Rim", 'AREA', (0.0, 2.6, 2.5), 90.0, "ffe6c4", size=3.0, rot_euler=(math.radians(-50), 0, 0))

    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 3.2
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, -4.0, 0.56))
    cam_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_obj

    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_heroine.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_heroine.png")


def main():
    build_floor_core()
    build_wall_solid()
    build_wall_door()
    build_wall_post()
    build_mod_morale_bay()
    build_chr_heroine()
    render_sample_room()
    render_sample_heroine()
    print("\nBatch 0 3D build & render complete!")


if __name__ == "__main__":
    main()
