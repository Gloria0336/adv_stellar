#!/usr/bin/env python3
"""
Blender 5.3 Builder & Renderer for Expedition 3D Batch 0 (Primitive Jungle Planet).
Strictly adheres to docs/art3d/EXPEDITION_3D_SPEC.md (and MOTHERSHIP_3D_SPEC.md).

Usage:
  blender --background --python tools/art3d/build_expedition_batch0.py

Outputs (game/assets/expedition3d/):
  1. terrain/ground_a.glb    (6x6m, Y=0 top, seamless 4-edge irregular grass patches)
  2. terrain/tree_a.glb      (<=600 tris, 2 objects: trunk + canopy, 1.3-1.5m base, 2.2-3.0m tall, <=2.2m canopy)
  3. terrain/rock_a.glb      (<=600 tris, 1.3-1.5m base, 0.8-1.4m tall)
  4. terrain/mud_a.glb       (1.5x1.5m, irregular puddle, thickness <= 0.02m)
  5. pickups/pick_alloy.glb  (<=300 tris, 0.4-0.5m sq, 0.3-0.5m tall, hull scrap + glow_cyan)
  6. creatures/cre_pack.glb  (<=2000 tris, 0.7-0.9m W x 1.1-1.4m L, facing +Z glTF, 5 anims: idle/walk/run/attack/down)
  7. docs/art3d/samples/sample_expedition_0.png (1280x720, 55° pitch down, 34° vertical FOV, ~12m span)
"""

import math
import os
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import common3d as c3d
from common3d import (
    REPO_ROOT, CHAR_DIR, SAMPLES_DIR,
    clear_scene, set_flat, add_box, add_prism, add_icosphere,
    join_objects, export_glb, import_glb_at, setup_render, add_light,
)

# Register all Expedition-specific materials into common3d.MAT_SPECS
EXPEDITION_MATS = {
    "grass": ("4a5a3c", False),
    "grass_light": ("5b6b42", False),
    "grass_dark": ("3c4a34", False),
    "mud": ("5c4a30", False),
    "rock": ("77756d", False),
    "rock_light": ("8a877c", False),
    "bark": ("5e4430", False),
    "leaf_dark": ("3f7044", False),
    "beast": ("8e3a2c", False),
    "beast_dark": ("5a241e", False),
    "beast_eye": ("ffcf4d", False),      # Explicitly NOT emissive!
    "symbiont": ("6fae8e", False),
    "symbiont_dark": ("3d6b5a", False),
}
c3d.MAT_SPECS.update(EXPEDITION_MATS)

EXP_ROOT = os.path.join(REPO_ROOT, "game", "assets", "expedition3d")
TERRAIN_DIR = os.path.join(EXP_ROOT, "terrain")
PICKUPS_DIR = os.path.join(EXP_ROOT, "pickups")
CREATURES_DIR = os.path.join(EXP_ROOT, "creatures")
for d in (TERRAIN_DIR, PICKUPS_DIR, CREATURES_DIR, SAMPLES_DIR):
    os.makedirs(d, exist_ok=True)


def add_tapered_prism(name, r_bot, r_top, height, segments, center, mat_name, rot_euler=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=r_bot, radius2=r_top, depth=height,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(c3d.get_mat(mat_name))
    set_flat(obj)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rot_euler, 'XYZ')
    return obj


# =============================================================================
# 1. terrain/ground_a.glb (6x6m, Y=0 top, seamless 4-edge irregular grass patches)
# =============================================================================
def build_ground_a():
    clear_scene()
    mesh = bpy.data.meshes.new("ground_a")
    obj = bpy.data.objects.new("ground_a", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(c3d.get_mat("grass"))        # 0
    obj.data.materials.append(c3d.get_mat("grass_light"))  # 1
    obj.data.materials.append(c3d.get_mat("grass_dark"))   # 2

    N = 12  # 12x12 irregular quads = 288 tris on top, 0.5m avg cell size
    size = 6.0
    half = size * 0.5
    rng = random.Random(2026)

    # Periodic jitter for boundary edges so opposite sides match 100% seamlessly!
    jx_row = [0.0] + [rng.uniform(-0.13, 0.13) for _ in range(N - 1)] + [0.0]
    jy_col = [0.0] + [rng.uniform(-0.13, 0.13) for _ in range(N - 1)] + [0.0]

    # Periodic Voronoi patch seeds on [0, 6) x [0, 6) for organic seamless patches
    # 0 = grass (main), 1 = grass_light, 2 = grass_dark
    patch_seeds = [
        (1.1, 1.3, 1), (4.6, 1.8, 1), (2.8, 4.7, 1),
        (1.4, 4.4, 2), (4.8, 4.3, 2), (3.2, 1.1, 2),
        (0.4, 2.9, 0), (2.5, 2.7, 0), (5.3, 3.0, 0),
        (3.0, 3.3, 0), (1.8, 0.5, 0), (4.2, 5.5, 0),
        (0.8, 5.2, 0), (5.4, 0.7, 0), (2.2, 2.1, 0), (3.8, 3.6, 0),
    ]

    def classify_patch(x, y):
        # Wrap into [0, 6)
        wx = (x + half) % size
        wy = (y + half) % size
        best_d = 1e9
        best_m = 0
        for sx, sy, m in patch_seeds:
            dx = abs(wx - sx)
            dx = min(dx, size - dx)
            dy = abs(wy - sy)
            dy = min(dy, size - dy)
            d = dx * dx + dy * dy
            if d < best_d:
                best_d = d
                best_m = m
        return best_m

    bm = bmesh.new()
    verts = [[None] * (N + 1) for _ in range(N + 1)]
    for iy in range(N + 1):
        for ix in range(N + 1):
            bx = -half + (ix / N) * size
            by = -half + (iy / N) * size
            if ix == 0 or ix == N:
                ox = 0.0
                oy = jy_col[iy]
            elif iy == 0 or iy == N:
                ox = jx_row[ix]
                oy = 0.0
            else:
                ox = rng.uniform(-0.14, 0.14)
                oy = rng.uniform(-0.14, 0.14)
            verts[iy][ix] = bm.verts.new((bx + ox, by + oy, 0.0))

    for iy in range(N):
        for ix in range(N):
            v00 = verts[iy][ix]
            v10 = verts[iy][ix + 1]
            v11 = verts[iy + 1][ix + 1]
            v01 = verts[iy + 1][ix]
            # Split into 2 triangles with alternating diagonal for crisp low-poly faceted look
            if (ix + iy) % 2 == 0:
                f1 = bm.faces.new((v00, v10, v11))
                f2 = bm.faces.new((v00, v11, v01))
            else:
                f1 = bm.faces.new((v00, v10, v01))
                f2 = bm.faces.new((v10, v11, v01))
            for f in (f1, f2):
                c = f.calc_center_median()
                f.material_index = classify_patch(c.x, c.y)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)
    export_glb(os.path.join(TERRAIN_DIR, "ground_a.glb"))


# =============================================================================
# 2. terrain/tree_a.glb (<=600 tris, TWO objects: `trunk` + `canopy`!)
#    Footprint 1.3-1.5m sq filled at base, height 2.2-3.0m, canopy width <= 2.2m
# =============================================================================
def build_tree_a():
    clear_scene()

    # --- Object 1: `trunk` (bark trunk + 4 heavy buttress roots + 4 dense base bushes filling 1.44x1.44m!) ---
    trunk_parts = []
    # Main tapered bark trunk (Z = 0.0 .. 1.48)
    trunk_parts.append(add_tapered_prism("t_main", 0.34, 0.22, 1.48, 7, (0.0, 0.0, 0.74), "bark"))

    # 4 heavy buttress roots radiating toward the 4 sides/corners (filling ground footprint to ~1.42m!)
    for i in range(4):
        ang = math.radians(i * 90 + 22)
        rx = math.cos(ang) * 0.42
        ry = math.sin(ang) * 0.42
        trunk_parts.append(add_box(
            f"root_{i}", (0.64, 0.24, 0.28), (rx, ry, 0.14), "bark",
            bevel=0.04, rot_euler=(0.0, math.radians(16), ang),
        ))

    # 4 chunky low base bushes tucked tightly between roots so ground level 1.44x1.44m is 100% solid obstacle!
    for i in range(4):
        ang = math.radians(i * 90 + 67)
        bx = math.cos(ang) * 0.48
        by = math.sin(ang) * 0.48
        trunk_parts.append(add_icosphere(
            f"base_bush_{i}", 0.26, (bx, by, 0.22), "leaf_dark", subdiv=1, scale=(1.1, 1.0, 0.85)
        ))

    trunk_obj = join_objects(trunk_parts, "trunk")
    for v in trunk_obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    trunk_obj.data.update()

    # --- Object 2: `canopy` (<= 2.2m wide, Z = 1.25 .. 2.70m, leaf_dark lower + plant upper!) ---
    canopy_parts = []
    # Lower canopy skirt (leaf_dark, radius ~1.02m -> diameter ~2.04m <= 2.2m)
    canopy_parts.append(add_tapered_prism("can_low", 1.02, 0.72, 0.62, 7, (0.0, 0.0, 1.56), "leaf_dark"))
    # Mid canopy dome (plant, brighter sunlit jungle green)
    canopy_parts.append(add_tapered_prism("can_mid", 0.86, 0.46, 0.58, 7, (0.0, 0.0, 2.02), "plant"))
    # Top crown cap (plant, height reaches ~2.66m, inside 2.2-3.0m!)
    canopy_parts.append(add_tapered_prism("can_top", 0.50, 0.14, 0.42, 6, (0.0, 0.0, 2.45), "plant"))
    # 3 organic low-poly foliage side puffs (kept inside radius 1.05m so total width <= 2.10m!)
    for i, (ang_deg, zc, r, m) in enumerate([
        (25, 1.82, 0.42, "plant"),
        (145, 1.76, 0.44, "leaf_dark"),
        (265, 1.86, 0.40, "plant"),
    ]):
        a = math.radians(ang_deg)
        canopy_parts.append(add_icosphere(
            f"puff_{i}", r, (math.cos(a) * 0.56, math.sin(a) * 0.56, zc), m, subdiv=1, scale=(1.05, 1.05, 0.82)
        ))

    canopy_obj = join_objects(canopy_parts, "canopy")

    # Ensure both `trunk` and `canopy` exist as separate top-level objects with origin (0,0,0)
    assert trunk_obj.name == "trunk" and canopy_obj.name == "canopy"
    export_glb(os.path.join(TERRAIN_DIR, "tree_a.glb"))


# =============================================================================
# 3. terrain/rock_a.glb (<=600 tris, 1.3-1.5m sq solid base, 0.8-1.4m tall)
# =============================================================================
def build_rock_a():
    clear_scene()
    parts = []
    # Main central angular monolith (height 1.18m, solidly rooted at Z=0)
    parts.append(add_box("r_main", (1.02, 0.94, 1.04), (-0.06, 0.04, 0.52), "rock", bevel=0.14, rot_euler=(0, 0, math.radians(12))))
    # Sunlit top faceted rock cap (rock_light, Z up to 1.22m!)
    parts.append(add_box("r_top", (0.76, 0.68, 0.34), (-0.08, 0.06, 1.05), "rock_light", bevel=0.10, rot_euler=(math.radians(4), math.radians(-5), math.radians(22))))
    # 3 interlocking shoulder boulders filling all 4 corners of the 1.44x1.44m base!
    parts.append(add_box("r_sh1", (0.74, 0.68, 0.72), (0.34, -0.32, 0.36), "rock", bevel=0.10, rot_euler=(0, 0, math.radians(-18))))
    parts.append(add_box("r_sh1_top", (0.52, 0.46, 0.16), (0.34, -0.32, 0.72), "rock_light", bevel=0.05, rot_euler=(0, 0, math.radians(-18))))
    parts.append(add_box("r_sh2", (0.72, 0.64, 0.58), (-0.34, -0.36, 0.29), "rock", bevel=0.09, rot_euler=(0, 0, math.radians(25))))
    parts.append(add_box("r_sh3", (0.68, 0.62, 0.64), (0.32, 0.34, 0.32), "rock", bevel=0.09, rot_euler=(0, 0, math.radians(8))))
    parts.append(add_box("r_sh4", (0.58, 0.56, 0.46), (-0.38, 0.38, 0.23), "rock", bevel=0.08, rot_euler=(0, 0, math.radians(-10))))

    obj = join_objects(parts, "rock_a")
    # Keep footprint strictly inside 1.3-1.5m and bottom flush at Z=0.0
    for v in obj.data.vertices:
        v.co.x *= 0.96
        v.co.y *= 0.96
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "rock_a.glb"))


# =============================================================================
# 4. terrain/mud_a.glb (1.5x1.5m irregular puddle, thickness <= 0.02m!)
# =============================================================================
def build_mud_a():
    clear_scene()
    mesh = bpy.data.meshes.new("mud_a")
    obj = bpy.data.objects.new("mud_a", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(c3d.get_mat("mud"))   # 0
    obj.data.materials.append(c3d.get_mat("bark"))  # 1 subtle inner wet-mud contour

    bm = bmesh.new()
    # Irregular organic 14-point mud puddle polygon strictly within [-0.74, +0.74]
    radii = [0.73, 0.64, 0.71, 0.58, 0.74, 0.67, 0.62, 0.73, 0.65, 0.57, 0.72, 0.69, 0.60, 0.70]
    n = len(radii)
    # Outer ring at Z=0.004, mid ring at Z=0.015 (radius * 0.62), center at Z=0.018 (<= 0.02m!)
    outer_v = []
    inner_v = []
    for i, r in enumerate(radii):
        a = (i / n) * 2.0 * math.pi
        outer_v.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0.004)))
        inner_v.append(bm.verts.new((math.cos(a) * r * 0.56, math.sin(a) * r * 0.56, 0.015)))
    center_v = bm.verts.new((0.04, -0.03, 0.018))

    for i in range(n):
        j = (i + 1) % n
        # Outer mud rim quad
        f_out = bm.faces.new((outer_v[i], outer_v[j], inner_v[j], inner_v[i]))
        f_out.material_index = 0
        # Inner wet mud triangle (mostly mud, a few dark wet-mud bark facets for subtle depth)
        f_in = bm.faces.new((inner_v[i], inner_v[j], center_v))
        f_in.material_index = 1 if (i % 4 == 0) else 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)
    export_glb(os.path.join(TERRAIN_DIR, "mud_a.glb"))


# =============================================================================
# 5. pickups/pick_alloy.glb (<=300 tris, 0.4-0.5m sq, 0.3-0.5m tall, hull scrap + glow_cyan)
# =============================================================================
def build_pick_alloy():
    clear_scene()
    parts = []
    # Main angled ship hull armor scrap base (0.46 x 0.44m footprint)
    parts.append(add_box("al_base", (0.44, 0.40, 0.14), (0.0, 0.0, 0.08), "hull", bevel=0.025, rot_euler=(0, 0, math.radians(14))))
    # Tilted secondary hull plating slab rising to ~0.38m (visible from both top & front at 55°!)
    parts.append(add_box("al_plate", (0.38, 0.30, 0.12), (-0.03, 0.04, 0.24), "cream", bevel=0.02, rot_euler=(math.radians(22), math.radians(-14), math.radians(10))))
    # Dark mechanical structural rib + brass conduit bar
    parts.append(add_box("al_rib", (0.14, 0.38, 0.18), (0.11, -0.02, 0.18), "dark", bevel=0.02, rot_euler=(0, 0, math.radians(-12))))
    parts.append(add_prism("al_pipe", 0.04, 0.36, 6, (-0.12, -0.05, 0.18), "brass", bevel=0.008, rot_euler=(math.radians(65), math.radians(20), math.radians(30))))
    # Crisp glowing cyan alloy energy core bar on top/front (instantly eye-catching!)
    parts.append(add_box("al_glow_top", (0.24, 0.12, 0.10), (-0.01, -0.02, 0.34), "glow_cyan", bevel=0.015, rot_euler=(math.radians(22), math.radians(-14), math.radians(10))))
    parts.append(add_box("al_glow_side", (0.12, 0.06, 0.08), (0.10, -0.18, 0.16), "glow_cyan", bevel=0.01))

    obj = join_objects(parts, "pick_alloy")
    # Keep footprint strictly inside 0.4-0.5m and bottom flush at Z=0.0
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.x *= 0.94
        v.co.y *= 0.94
        v.co.z -= min_z
    obj.data.update()
    export_glb(os.path.join(PICKUPS_DIR, "pick_alloy.glb"))


# =============================================================================
# 6. creatures/cre_pack.glb (<=2000 tris, W 0.7-0.9m, L 1.1-1.4m, facing +Z glTF / -Y Blender)
#    Quadrupedal sleek pack hunter, unmistakable head direction, 5 animations:
#    `idle`, `walk`, `run`, `attack`, `down`
# =============================================================================
def build_cre_pack():
    clear_scene()
    bpy.context.scene.render.fps = 24

    # 1) Create clean 9-bone quadruped Armature (facing -Y Blender = +Z glTF!)
    arm_data = bpy.data.armatures.new("PackBeastRig")
    arm_obj = bpy.data.objects.new("PackBeastRig", arm_data)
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

    b_root = make_bone("Root", (0, 0, 0.0), (0, 0, 0.20))
    b_body = make_bone("Body", (0, 0.0, 0.42), (0, -0.35, 0.44), b_root)
    b_head = make_bone("Head", (0, -0.32, 0.48), (0, -0.68, 0.48), b_body)
    b_jaw = make_bone("Jaw", (0, -0.44, 0.39), (0, -0.66, 0.36), b_head)
    b_tail = make_bone("Tail", (0, 0.32, 0.44), (0, 0.66, 0.48), b_body)
    b_fl = make_bone("Leg_FL", (-0.28, -0.24, 0.38), (-0.28, -0.24, 0.0), b_body)
    b_fr = make_bone("Leg_FR", (0.28, -0.24, 0.38), (0.28, -0.24, 0.0), b_body)
    b_bl = make_bone("Leg_BL", (-0.26, 0.24, 0.36), (-0.26, 0.24, 0.0), b_body)
    b_br = make_bone("Leg_BR", (0.26, 0.24, 0.36), (0.26, 0.24, 0.0), b_body)
    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_vg(mesh_obj, bone_name):
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    body_meshes = []

    # 2) BODY: Low-slung muscular torso + jagged beast_dark dorsal spine ridge!
    bp = []
    # Broad muscular front chest/shoulders
    bp.append(add_box("b_chest", (0.54, 0.44, 0.32), (0.0, -0.14, 0.42), "beast", bevel=0.06))
    # Sleek tapered hindquarters
    bp.append(add_box("b_hind", (0.44, 0.42, 0.28), (0.0, 0.18, 0.40), "beast", bevel=0.05))
    # Jagged dorsal spine plates (distinct silhouette even without color!)
    for sy, sz, sw, sl in [(-0.22, 0.60, 0.14, 0.14), (-0.04, 0.62, 0.13, 0.15), (0.14, 0.58, 0.11, 0.14), (0.30, 0.54, 0.09, 0.12)]:
        bp.append(add_box("spine", (sw, sl, 0.12), (0.0, sy, sz), "beast_dark", bevel=0.025, rot_euler=(math.radians(-18), 0, 0)))
    body_meshes.append(assign_vg(join_objects(bp, "Pack_Body"), "Body"))

    # 3) HEAD: Pointed predator skull, tapered snout (-Y), swept-back ears, bright non-emissive yellow eyes!
    hp = []
    hp.append(add_box("skull", (0.36, 0.30, 0.24), (0.0, -0.44, 0.50), "beast", bevel=0.05))
    # Tapered predator snout jutting forward (-Y -> +Z glTF)
    hp.append(add_box("snout", (0.22, 0.24, 0.14), (0.0, -0.60, 0.47), "beast", bevel=0.03))
    hp.append(add_box("nose", (0.14, 0.08, 0.08), (0.0, -0.70, 0.48), "beast_dark", bevel=0.02))
    # Swept-back pointed predator ears (super readable direction cue from 55°!)
    for sx in (-0.16, 0.16):
        hp.append(add_box("ear", (0.08, 0.18, 0.14), (sx, -0.34, 0.64), "beast_dark", bevel=0.02, rot_euler=(math.radians(-30), 0, math.radians(15 if sx > 0 else -15))))
    # Bright non-emissive yellow beast_eye eyes angled forward & slightly upward for 55° visibility!
    for sx in (-0.13, 0.13):
        hp.append(add_box("eye", (0.08, 0.07, 0.06), (sx, -0.56, 0.55), "beast_eye", bevel=0.01))
    # Upper fangs
    for sx in (-0.07, 0.07):
        hp.append(add_box("fang", (0.035, 0.035, 0.07), (sx, -0.66, 0.40), "white", bevel=0.005))
    body_meshes.append(assign_vg(join_objects(hp, "Pack_Head"), "Head"))

    # 4) JAW (articulated for bite attack!)
    jp = [add_box("jaw_box", (0.18, 0.22, 0.08), (0.0, -0.58, 0.37), "beast_dark", bevel=0.02)]
    body_meshes.append(assign_vg(join_objects(jp, "Pack_Jaw"), "Jaw"))

    # 5) TAIL (sleek tapered predator tail extending back to +Y = +0.58 -> total length ~1.34m in [1.1, 1.4]!)
    tp = [
        add_box("tail1", (0.14, 0.20, 0.12), (0.0, 0.42, 0.45), "beast", bevel=0.03, rot_euler=(math.radians(14), 0, 0)),
        add_box("tail2", (0.10, 0.16, 0.09), (0.0, 0.52, 0.49), "beast_dark", bevel=0.02, rot_euler=(math.radians(22), 0, 0)),
    ]
    body_meshes.append(assign_vg(join_objects(tp, "Pack_Tail"), "Tail"))

    # 6) FOUR ARTICULATED LEGS (total width ~0.76m in [0.7, 0.9], paws flush at Z=0.0!)
    leg_defs = [
        ("Leg_FL", -0.30, -0.24),
        ("Leg_FR", 0.30, -0.24),
        ("Leg_BL", -0.28, 0.24),
        ("Leg_BR", 0.28, 0.24),
    ]
    for bname, lx, ly in leg_defs:
        lp = []
        lp.append(add_box(f"{bname}_up", (0.15, 0.18, 0.24), (lx, ly, 0.27), "beast", bevel=0.03))
        lp.append(add_box(f"{bname}_lo", (0.13, 0.16, 0.16), (lx, ly - 0.02, 0.11), "beast_dark", bevel=0.025))
        lp.append(add_box(f"{bname}_paw", (0.15, 0.20, 0.08), (lx, ly - 0.05, 0.04), "beast_dark", bevel=0.02))
        body_meshes.append(assign_vg(join_objects(lp, f"Pack_{bname}"), bname))

    beast_mesh = join_objects(body_meshes, "cre_pack")
    beast_mesh.parent = arm_obj
    mod = beast_mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    # 7) 5 Animations: idle, walk, run, attack, down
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

    def push_nla(name, act):
        tr = arm_obj.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)

    arm_obj.animation_data_create()

    # 1. `idle` (38f = 1.58s loop)
    a_idle = bpy.data.actions.new("idle")
    arm_obj.animation_data.action = a_idle
    for f, ph in [(1, 0.0), (10, 0.25), (20, 0.5), (30, 0.75), (39, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2.0 * math.pi)
        arm_obj.pose.bones["Body"].location = (0.0, 0.0, 0.022 * s)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(4 * s), 0.0, math.radians(6 * s))
        arm_obj.pose.bones["Tail"].rotation_euler = (0.0, 0.0, math.radians(14 * s))
        key_all(f)
    push_nla("idle", a_idle)

    # 2. `walk` (18f = 0.75s loop, diagonal quadruped gait)
    a_walk = bpy.data.actions.new("walk")
    arm_obj.animation_data.action = a_walk
    for f, ph in [(1, 0.0), (5, 0.25), (10, 0.5), (14, 0.75), (19, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2.0 * math.pi)
        bob = abs(math.cos(ph * 2.0 * math.pi)) * 0.025
        arm_obj.pose.bones["Body"].location = (0.0, 0.0, bob)
        arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(26 * s), 0, 0)
        arm_obj.pose.bones["Leg_BR"].rotation_euler = (math.radians(26 * s), 0, 0)
        arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(-26 * s), 0, 0)
        arm_obj.pose.bones["Leg_BL"].rotation_euler = (math.radians(-26 * s), 0, 0)
        arm_obj.pose.bones["Tail"].rotation_euler = (0, 0, math.radians(12 * s))
        key_all(f)
    push_nla("walk", a_walk)

    # 3. `run` (10f = 0.42s loop, bounding gallop)
    a_run = bpy.data.actions.new("run")
    arm_obj.animation_data.action = a_run
    for f, ph in [(1, 0.0), (4, 0.25), (6, 0.5), (9, 0.75), (11, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2.0 * math.pi)
        c = math.cos(ph * 2.0 * math.pi)
        arm_obj.pose.bones["Body"].location = (0.0, 0.0, 0.045 * abs(s))
        arm_obj.pose.bones["Body"].rotation_euler = (math.radians(10 * c), 0, 0)
        arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(38 * s), 0, 0)
        arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(34 * s), 0, 0)
        arm_obj.pose.bones["Leg_BL"].rotation_euler = (math.radians(-38 * s), 0, 0)
        arm_obj.pose.bones["Leg_BR"].rotation_euler = (math.radians(-34 * s), 0, 0)
        arm_obj.pose.bones["Tail"].rotation_euler = (math.radians(-12 * c), 0, 0)
        key_all(f)
    push_nla("run", a_run)

    # 4. `attack` (12f = 0.50s one-shot lunge bite)
    a_atk = bpy.data.actions.new("attack")
    arm_obj.animation_data.action = a_atk
    # Frame 1: neutral
    reset_pose()
    key_all(1)
    # Frame 4: crouch & coil back
    reset_pose()
    arm_obj.pose.bones["Body"].location = (0.0, 0.10, -0.07)
    arm_obj.pose.bones["Body"].rotation_euler = (math.radians(-10), 0, 0)
    arm_obj.pose.bones["Jaw"].rotation_euler = (math.radians(28), 0, 0)
    key_all(4)
    # Frame 8: lunge forward & snap bite!
    reset_pose()
    arm_obj.pose.bones["Body"].location = (0.0, -0.18, 0.04)
    arm_obj.pose.bones["Body"].rotation_euler = (math.radians(12), 0, 0)
    arm_obj.pose.bones["Head"].rotation_euler = (math.radians(14), 0, 0)
    arm_obj.pose.bones["Jaw"].rotation_euler = (math.radians(-8), 0, 0)
    arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(-30), 0, 0)
    arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(-30), 0, 0)
    key_all(8)
    # Frame 13: recover
    reset_pose()
    key_all(13)
    push_nla("attack", a_atk)

    # 5. `down` (14f = 0.58s one-shot collapse & stay down!)
    a_down = bpy.data.actions.new("down")
    arm_obj.animation_data.action = a_down
    reset_pose()
    key_all(1)
    # Frame 7: stumbling sideways
    reset_pose()
    arm_obj.pose.bones["Body"].location = (0.0, 0.0, -0.10)
    arm_obj.pose.bones["Body"].rotation_euler = (0, math.radians(45), 0)
    key_all(7)
    # Frame 15: collapsed on side on ground
    reset_pose()
    arm_obj.pose.bones["Body"].location = (0.0, 0.0, -0.18)
    arm_obj.pose.bones["Body"].rotation_euler = (0, math.radians(86), 0)
    arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-12), 0, math.radians(15))
    arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(25), 0, math.radians(15))
    arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(-15), 0, math.radians(25))
    arm_obj.pose.bones["Leg_BL"].rotation_euler = (math.radians(20), 0, math.radians(10))
    arm_obj.pose.bones["Leg_BR"].rotation_euler = (math.radians(-20), 0, math.radians(20))
    key_all(15)
    push_nla("down", a_down)

    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')
    export_glb(os.path.join(CREATURES_DIR, "cre_pack.glb"), has_anim=True)


# =============================================================================
# 7. Review Render: docs/art3d/samples/sample_expedition_0.png (1280x720)
#    Camera: Perspective, vertical FOV = 34°, 55° pitch down, ~12m vertical span!
# =============================================================================
def render_sample_expedition_0():
    clear_scene()
    setup_render(1280, 720, samples=48, bg_hex="2a3626", bg_str=0.65)

    p_gnd = os.path.join(TERRAIN_DIR, "ground_a.glb")
    p_tree = os.path.join(TERRAIN_DIR, "tree_a.glb")
    p_rock = os.path.join(TERRAIN_DIR, "rock_a.glb")
    p_mud = os.path.join(TERRAIN_DIR, "mud_a.glb")
    p_alloy = os.path.join(PICKUPS_DIR, "pick_alloy.glb")
    p_pack = os.path.join(CREATURES_DIR, "cre_pack.glb")
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")

    # 1) 3x3 tiled ground_a (18x18m — verifies seamless tiling!)
    for gx in (-6.0, 0.0, 6.0):
        for gy in (-6.0, 0.0, 6.0):
            import_glb_at(p_gnd, (gx, gy, 0.0))

    # 2) Row of 3 trees at 1.5m grid spacing (top-left, rotated randomly -> proves zero sneak-through gap!)
    for tx, ty, rot in [(-5.25, 3.0, 15), (-3.75, 3.0, 110), (-2.25, 3.0, 235), (-5.25, 1.5, 310), (5.25, 2.25, 70), (5.25, -2.25, 195)]:
        import_glb_at(p_tree, (tx, ty, 0.0), rot)

    # 3) Row of 3 rocks at 1.5m grid spacing (middle-left, rotated -> proves zero sneak-through gap!)
    for rx, ry, rot in [(-3.75, -0.75, 0), (-2.25, -0.75, 90), (-3.75, -2.25, 180), (3.75, 3.0, 270)]:
        import_glb_at(p_rock, (rx, ry, 0.0), rot)

    # 4) Mud puddle cluster (1.5m grid spacing)
    for mx, my, rot in [(0.75, 1.5, 0), (2.25, 1.5, 90), (1.5, 0.2, 180), (-1.5, -3.0, 270)]:
        import_glb_at(p_mud, (mx, my, 0.0), rot)

    # 5) Alloy collectibles (glow_cyan standing out against dark jungle ground!)
    import_glb_at(p_alloy, (-1.0, 1.2, 0.0), 25)
    import_glb_at(p_alloy, (1.2, -1.6, 0.0), 140)
    import_glb_at(p_alloy, (3.4, 1.8, 0.0), 290)

    # 6) Pack beasts (2 angles: facing left toward heroine & facing front-right!)
    import_glb_at(p_pack, (3.5, -0.6, 0.0), -75)
    import_glb_at(p_pack, (2.8, -2.2, 0.0), -110)

    # 7) Existing Heroine standing in center clearing!
    import_glb_at(p_hero, (0.0, -0.2, 0.0), 20)

    # 8) Natural warm jungle sunlight + soft sky fill
    add_light("JungleSun", 'SUN', (6, -6, 14), 3.0, "fff2d6", rot_euler=(math.radians(32), math.radians(-22), math.radians(18)))
    add_light("SkyFill", 'AREA', (0.0, 0.0, 8.0), 260.0, "c8e0ff", size=12.0)

    # 9) EXACT Spec Camera: Perspective, vertical FOV = 34°, 55° pitch down, ~12m vertical span!
    cam_data = bpy.data.cameras.new("ExpCam")
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(34.0)
    cam_obj = bpy.data.objects.new("ExpCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)

    dist = 12.0 / (2.0 * math.tan(math.radians(17.0)))  # 19.625 m
    pr = math.radians(55.0)
    cam_obj.location = Vector((0.0, -dist * math.cos(pr), dist * math.sin(pr)))
    cam_obj.rotation_euler = Euler((math.radians(90.0 - 55.0), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_obj

    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_expedition_0.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_expedition_0.png")


def main():
    build_ground_a()
    build_tree_a()
    build_rock_a()
    build_mud_a()
    build_pick_alloy()
    build_cre_pack()
    render_sample_expedition_0()
    print("\nExpedition Batch 0 build & render complete!")


if __name__ == "__main__":
    main()
