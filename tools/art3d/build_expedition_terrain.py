#!/usr/bin/env python3
"""
Blender 5.3 Builder for Expedition Batch 0 Fixes + Batch 1 Terrain & Pick_Alloy.
Builds:
  - Fixed Batch 0: ground_a.glb, mud_a.glb, pick_alloy.glb
  - Batch 1 Terrain (12): ground_b, ground_deep, tree_b, tree_root, rock_b, rock_c,
                          shrub_a, shrub_b, mud_b, cliff, cliff_low, cliff_corner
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
    REPO_ROOT, clear_scene, set_flat, add_box, add_prism, add_icosphere,
    join_objects, export_glb,
)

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
    "beast_eye": ("ffcf4d", False),
    "symbiont": ("6fae8e", False),
    "symbiont_dark": ("3d6b5a", False),
}
c3d.MAT_SPECS.update(EXPEDITION_MATS)

EXP_ROOT = os.path.join(REPO_ROOT, "game", "assets", "expedition3d")
TERRAIN_DIR = os.path.join(EXP_ROOT, "terrain")
PICKUPS_DIR = os.path.join(EXP_ROOT, "pickups")
for d in (TERRAIN_DIR, PICKUPS_DIR):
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
# 1. Grounds: ground_a (FIXED), ground_b, ground_deep (6x6m, Y=0, seamless!)
#    Rounded scattered polygon patches (diameter 0.6-1.5m), total <= 35% of area!
#    Identical uniform boundary edges -> all 3 ground tiles join seamlessly!
# =============================================================================
def build_ground_tile(fname, base_mat, mat_a, mat_b, patches, seed):
    clear_scene()
    mesh = bpy.data.meshes.new(fname)
    obj = bpy.data.objects.new(fname, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(c3d.get_mat(base_mat))  # 0
    obj.data.materials.append(c3d.get_mat(mat_a))     # 1
    obj.data.materials.append(c3d.get_mat(mat_b))     # 2

    N = 16  # 16x16 grid = 512 tris, 0.375m cells, smooth rounded polygon blobs
    size = 6.0
    half = 3.0
    rng = random.Random(seed)

    bm = bmesh.new()
    verts = [[None] * (N + 1) for _ in range(N + 1)]
    for iy in range(N + 1):
        for ix in range(N + 1):
            bx = -half + (ix / N) * size
            by = -half + (iy / N) * size
            # Keep outer boundary vertices UNJITTERED so ground_a, ground_b, ground_deep mate 100% seamlessly!
            if ix in (0, N) or iy in (0, N):
                ox, oy = 0.0, 0.0
            else:
                ox = rng.uniform(-0.075, 0.075)
                oy = rng.uniform(-0.075, 0.075)
            verts[iy][ix] = bm.verts.new((bx + ox, by + oy, 0.0))

    def classify_pt(x, y):
        # Keep outer 0.35m border pure base_mat so edges never show repeating camo seams!
        if abs(x) > 2.62 or abs(y) > 2.62:
            return 0
        for px, py, rx, ry, m_idx in patches:
            d = ((x - px) / rx) ** 2 + ((y - py) / ry) ** 2
            if d <= 1.0:
                return m_idx
        return 0

    for iy in range(N):
        for ix in range(N):
            v00, v10 = verts[iy][ix], verts[iy][ix + 1]
            v11, v01 = verts[iy + 1][ix + 1], verts[iy + 1][ix]
            # Assign quad as 2 triangles with consistent rounded blob feel
            if (ix + iy) % 2 == 0:
                f1 = bm.faces.new((v00, v10, v11))
                f2 = bm.faces.new((v00, v11, v01))
            else:
                f1 = bm.faces.new((v00, v10, v01))
                f2 = bm.faces.new((v10, v11, v01))
            for f in (f1, f2):
                c = f.calc_center_median()
                f.material_index = classify_pt(c.x, c.y)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)
    export_glb(os.path.join(TERRAIN_DIR, f"{fname}.glb"))


def build_all_grounds():
    # Each patch: (cx, cy, rx, ry, mat_idx) -> diameter = 2*r in [0.6, 1.5]m, total area <= 28% (< 35% spec!)
    patches_a = [
        (-1.65, 1.55, 0.62, 0.54, 1),
        (1.40, 1.70, 0.46, 0.42, 2),
        (-0.20, 0.30, 0.56, 0.48, 1),
        (1.85, -0.40, 0.66, 0.52, 2),
        (-1.75, -1.35, 0.48, 0.44, 2),
        (0.55, -1.70, 0.58, 0.46, 1),
    ]
    build_ground_tile("ground_a", "grass", "grass_light", "grass_dark", patches_a, 101)

    patches_b = [
        (-1.50, 0.80, 0.52, 0.46, 2),
        (0.45, 1.65, 0.64, 0.52, 1),
        (1.70, 0.55, 0.44, 0.40, 2),
        (-0.55, -0.95, 0.60, 0.50, 1),
        (1.45, -1.55, 0.50, 0.45, 1),
        (-1.85, -1.75, 0.42, 0.38, 2),
    ]
    build_ground_tile("ground_b", "grass", "grass_light", "grass_dark", patches_b, 202)

    # Deep jungle ground: ONLY grass_dark (main) + grass (subtle rounded patches), NO mud!
    patches_deep = [
        (-1.55, 1.40, 0.58, 0.48, 1),
        (1.25, 1.55, 0.50, 0.44, 1),
        (0.15, -0.15, 0.62, 0.52, 1),
        (-1.45, -1.25, 0.46, 0.42, 1),
        (1.65, -1.45, 0.54, 0.46, 1),
    ]
    build_ground_tile("ground_deep", "grass_dark", "grass", "grass_dark", patches_deep, 303)


# =============================================================================
# 2. Mud: mud_a (FIXED) & mud_b (1.7x1.7m rounded square, covers 1.5x1.5, <=0.02m)
#    Cracks ONLY inside central 0.8m (r <= 0.40m)!
# =============================================================================
def build_mud_tile(fname, seed):
    clear_scene()
    mesh = bpy.data.meshes.new(fname)
    obj = bpy.data.objects.new(fname, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(c3d.get_mat("mud"))   # 0
    obj.data.materials.append(c3d.get_mat("bark"))  # 1 central mud cracks only

    rng = random.Random(seed)
    bm = bmesh.new()

    # Rounded-square 16-point outer contour covering 1.5x1.5 cleanly, max width ~1.70m (±0.85)
    # Using superellipse |x/a|^4 + |y/a|^4 = 1 with a=0.85 -> at 45° corner x=y=0.715 (almost covers ±0.75!)
    # Use a=0.85, p=5.0 -> at 45° x=y=0.740 (covers 1.5x1.5m & overlaps neighbors smoothly!)
    n = 16
    a = 0.85
    p_exp = 5.0
    outer_v = []
    mid_v = []
    inner_v = []
    for i in range(n):
        ang = (i / n) * 2.0 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        denom = (abs(ca) ** p_exp + abs(sa) ** p_exp) ** (1.0 / p_exp)
        r = (a / denom) + rng.uniform(-0.02, 0.015)
        r = min(r, 0.855 / max(abs(ca), abs(sa), 0.7))
        outer_v.append(bm.verts.new((ca * r, sa * r, 0.004)))
        mid_v.append(bm.verts.new((ca * r * 0.58, sa * r * 0.58, 0.014)))
        # Inner ring strictly inside central 0.8m (radius <= 0.36m!)
        ri = 0.34 + rng.uniform(-0.04, 0.03)
        inner_v.append(bm.verts.new((ca * ri, sa * ri, 0.017)))
    center_v = bm.verts.new((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.019))

    for i in range(n):
        j = (i + 1) % n
        f1 = bm.faces.new((outer_v[i], outer_v[j], mid_v[j], mid_v[i]))
        f1.material_index = 0
        f2 = bm.faces.new((mid_v[i], mid_v[j], inner_v[j], inner_v[i]))
        f2.material_index = 0
        f3 = bm.faces.new((inner_v[i], inner_v[j], center_v))
        # Subtle cracks ONLY in central 0.8m (inner_v -> center_v)
        f3.material_index = 1 if (i in (1, 6, 11) if seed == 1 else i in (3, 8, 13)) else 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)
    export_glb(os.path.join(TERRAIN_DIR, f"{fname}.glb"))


# =============================================================================
# 3. Fixed pick_alloy.glb (<=300 tris, 0.4-0.5m sq, 0.3-0.5m tall)
#    Plate changed from cream -> hull/dark; glow_cyan is the ONLY bright color & larger on top!
# =============================================================================
def build_pick_alloy_fixed():
    clear_scene()
    parts = []
    parts.append(add_box("al_base", (0.44, 0.42, 0.14), (0.0, 0.0, 0.07), "dark", bevel=0.025, rot_euler=(0, 0, math.radians(12))))
    parts.append(add_box("al_plate", (0.38, 0.34, 0.12), (-0.02, 0.02, 0.22), "hull", bevel=0.02, rot_euler=(math.radians(20), math.radians(-12), math.radians(8))))
    parts.append(add_box("al_rib", (0.12, 0.38, 0.16), (0.12, -0.02, 0.16), "darkest", bevel=0.02, rot_euler=(0, 0, math.radians(-10))))
    parts.append(add_prism("al_pipe", 0.038, 0.34, 6, (-0.13, -0.05, 0.17), "brass", bevel=0.008, rot_euler=(math.radians(65), math.radians(18), math.radians(28))))
    # Enlarged prominent glow_cyan core on top & front (the ONLY bright color!)
    parts.append(add_box("al_glow_top", (0.28, 0.18, 0.12), (-0.01, -0.01, 0.34), "glow_cyan", bevel=0.02, rot_euler=(math.radians(20), math.radians(-12), math.radians(8))))
    parts.append(add_box("al_glow_front", (0.16, 0.07, 0.09), (0.06, -0.18, 0.16), "glow_cyan", bevel=0.01))

    obj = join_objects(parts, "pick_alloy")
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.x *= 0.94
        v.co.y *= 0.94
        v.co.z -= min_z
    obj.data.update()
    export_glb(os.path.join(PICKUPS_DIR, "pick_alloy.glb"))


# =============================================================================
# 4. Batch 1 Trees & Roots: tree_b (trunk + canopy), tree_root (<= 1.4m tall)
# =============================================================================
def build_tree_b():
    """Broad flat-topped tropical umbrella jungle tree (2 objects: trunk + canopy, <=600 tris)."""
    clear_scene()
    # Trunk + forked branches + solid 1.44x1.44m base
    tp = []
    tp.append(add_tapered_prism("tb_stem", 0.32, 0.24, 1.38, 6, (0.0, 0.0, 0.69), "bark"))
    # Two forked upper limbs
    tp.append(add_tapered_prism("tb_br1", 0.15, 0.10, 0.72, 5, (-0.28, 0.14, 1.50), "bark", rot_euler=(math.radians(-14), math.radians(-26), 0)))
    tp.append(add_tapered_prism("tb_br2", 0.15, 0.10, 0.72, 5, (0.28, -0.14, 1.50), "bark", rot_euler=(math.radians(14), math.radians(26), 0)))
    for i in range(4):
        ang = math.radians(i * 90 + 45)
        tp.append(add_box("tb_root", (0.64, 0.22, 0.26), (math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.13), "bark", bevel=0.03, rot_euler=(0, math.radians(15), ang)))
        ang2 = math.radians(i * 90)
        tp.append(add_icosphere("tb_bush", 0.27, (math.cos(ang2) * 0.48, math.sin(ang2) * 0.48, 0.20), "leaf_dark", subdiv=1, scale=(1.1, 1.0, 0.8)))
    trunk_obj = join_objects(tp, "trunk")
    for v in trunk_obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    trunk_obj.data.update()

    # Canopy: wide flat-topped tropical umbrella crown (width <= 2.15m, height ~2.52m)
    cp = []
    cp.append(add_tapered_prism("cb_low", 1.04, 0.92, 0.38, 7, (0.0, 0.0, 1.92), "leaf_dark"))
    cp.append(add_tapered_prism("cb_mid", 0.98, 0.68, 0.36, 7, (0.0, 0.0, 2.26), "plant"))
    cp.append(add_icosphere("cb_p1", 0.46, (-0.48, 0.22, 2.10), "plant", subdiv=1, scale=(1.1, 1.0, 0.68)))
    cp.append(add_icosphere("cb_p2", 0.46, (0.48, -0.22, 2.08), "leaf_dark", subdiv=1, scale=(1.1, 1.0, 0.68)))
    cp.append(add_icosphere("cb_top", 0.42, (0.02, 0.04, 2.40), "plant", subdiv=1, scale=(1.2, 1.1, 0.55)))
    canopy_obj = join_objects(cp, "canopy")
    assert trunk_obj.name == "trunk" and canopy_obj.name == "canopy"
    export_glb(os.path.join(TERRAIN_DIR, "tree_b.glb"))


def add_curving_root(bm, pts, radii, mat_idx=0, segs=6):
    """Build a continuous tapered, arching root tube along 3D spline points `pts` with `radii` (no flat cut ends!)."""
    rings = []
    n = len(pts)
    for i in range(n):
        p = Vector(pts[i])
        r = radii[i]
        if i == 0:
            t = (Vector(pts[1]) - p).normalized()
        elif i == n - 1:
            t = (p - Vector(pts[n - 2])).normalized()
        else:
            t = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0.0, 0.0, 1.0))
        if abs(t.dot(up)) > 0.92:
            up = Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        ring = []
        for s in range(segs):
            a = (s / segs) * 2.0 * math.pi
            co = p + (u * math.cos(a) + v * math.sin(a)) * r
            if co.z < 0.0:
                co.z = 0.0
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
    # Cap both underground endpoints cleanly
    f0 = bm.faces.new(list(reversed(rings[0])))
    f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1])
    f1.material_index = mat_idx


def build_tree_root():
    """Deep-layer giant blocking gnarled tree roots: solid central stump/mound (bark, H 0.5-0.8m) filling 1.3-1.5m base + outward arching tapered roots buried into ground (<=1.5x1.5m, H <= 1.4m, <=600 tris)."""
    clear_scene()
    mesh = bpy.data.meshes.new("tree_root")
    obj = bpy.data.objects.new("tree_root", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(c3d.get_mat("bark"))       # 0
    obj.data.materials.append(c3d.get_mat("leaf_dark"))  # 1

    bm = bmesh.new()

    # 1. Solid central gnarled mound + low broken stump (bark, H ~0.72m) filling ground-level center completely!
    #    8-sided irregular base mound (radius ~0.64m at Z=0 -> 0.44m at Z=0.34m -> 0.30m at Z=0.66m -> closed peaked/uneven crown at Z=0.72m)
    mound_rings = []
    ring_specs = [
        (0.00, 0.64, [1.04, 0.94, 1.06, 0.92, 1.05, 0.95, 1.02, 0.93]),
        (0.28, 0.48, [1.02, 0.95, 1.05, 0.90, 1.04, 0.94, 1.00, 0.95]),
        (0.56, 0.34, [1.06, 0.90, 1.04, 0.92, 1.02, 0.95, 0.98, 0.92]),
        (0.70, 0.20, [1.05, 0.88, 1.08, 0.85, 1.02, 0.92, 1.00, 0.86]),
    ]
    z_jitter = [0.05, -0.04, 0.06, -0.05, 0.04, -0.03, 0.05, -0.04]
    for ri, (rz, base_r, mults) in enumerate(ring_specs):
        ring = []
        for s in range(8):
            a = (s / 8.0) * 2.0 * math.pi + 0.18
            rr = base_r * mults[s]
            zz = rz if ri == 0 else max(0.05, rz + z_jitter[s] * (0.4 if ri == 1 else 1.0))
            ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, zz)))
        mound_rings.append(ring)

    for ri in range(len(mound_rings) - 1):
        r0, r1 = mound_rings[ri], mound_rings[ri + 1]
        for s in range(8):
            sn = (s + 1) % 8
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = 0
    # Close uneven organic top crown (no flat sawn cut!) & flat bottom at Z=0
    top_center = bm.verts.new((0.02, -0.02, 0.74))
    for s in range(8):
        sn = (s + 1) % 8
        f = bm.faces.new((mound_rings[-1][s], mound_rings[-1][sn], top_center))
        f.material_index = 0
    fb = bm.faces.new(list(reversed(mound_rings[0])))
    fb.material_index = 0

    # 2. Five thick gnarly roots growing OUTWARD from the central stump, arching up & tapering to sharp buried tips!
    #    Every tip tapers to r=0.025 and enters Z=0 well inside ±0.74m (<= 1.5x1.5m).
    root_defs = [
        # Tall main arching root (+X, +Y) reaching H ~1.18m
        ([
            (-0.04, 0.02, 0.42),
            (0.16, 0.16, 0.96),
            (0.42, 0.36, 0.88),
            (0.60, 0.52, 0.42),
            (0.71, 0.62, 0.00),
        ], [0.21, 0.18, 0.14, 0.08, 0.025], 6),
        # Tall counter-arch root (-X, -Y) reaching H ~1.06m
        ([
            (0.02, -0.04, 0.38),
            (-0.18, -0.20, 0.88),
            (-0.44, -0.38, 0.74),
            (-0.60, -0.52, 0.34),
            (-0.71, -0.60, 0.00),
        ], [0.20, 0.17, 0.13, 0.08, 0.025], 6),
        # Mid-high curving root (-X, +Y) reaching H ~0.92m
        ([
            (-0.06, 0.06, 0.36),
            (-0.26, 0.24, 0.76),
            (-0.50, 0.42, 0.56),
            (-0.68, 0.58, 0.00),
        ], [0.18, 0.15, 0.10, 0.025], 5),
        # Mid-high curving root (+X, -Y) reaching H ~0.86m
        ([
            (0.06, -0.06, 0.34),
            (0.28, -0.22, 0.72),
            (0.50, -0.40, 0.48),
            (0.69, -0.56, 0.00),
        ], [0.18, 0.14, 0.09, 0.025], 5),
        # Low sprawling buttress root (-Y/+X flank)
        ([
            (0.00, 0.12, 0.28),
            (-0.04, 0.42, 0.50),
            (-0.08, 0.62, 0.24),
            (-0.10, 0.72, 0.00),
        ], [0.16, 0.12, 0.07, 0.025], 5),
        # Low sprawling buttress root (-Y flank)
        ([
            (0.04, -0.14, 0.26),
            (0.08, -0.42, 0.46),
            (0.10, -0.62, 0.20),
            (0.12, -0.72, 0.00),
        ], [0.16, 0.12, 0.07, 0.025], 5),
    ]
    for pts, radii, segs in root_defs:
        add_curving_root(bm, pts, radii, mat_idx=0, segs=segs)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)

    # 3. Organic moss cushions tucked into the stump crown & root crooks
    m1 = add_icosphere("rm1", 0.20, (-0.18, 0.22, 0.52), "leaf_dark", subdiv=1, scale=(1.15, 1.0, 0.65))
    m2 = add_icosphere("rm2", 0.18, (0.22, -0.18, 0.48), "leaf_dark", subdiv=1, scale=(1.1, 0.95, 0.65))
    m3 = add_icosphere("rm3", 0.16, (0.04, 0.04, 0.68), "leaf_dark", subdiv=1, scale=(1.2, 1.1, 0.60))
    final_obj = join_objects([obj, m1, m2, m3], "tree_root")
    for v in final_obj.data.vertices:
        v.co.x = max(-0.74, min(0.74, v.co.x))
        v.co.y = max(-0.74, min(0.74, v.co.y))
        if v.co.z < 0.0:
            v.co.z = 0.0
    final_obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "tree_root.glb"))


# =============================================================================
# 5. Batch 1 Rocks & Shrubs: rock_b, rock_c, shrub_a, shrub_b
# =============================================================================
def build_rock_b():
    """Stepped layered slate rock formation (1.3-1.5m sq, H 0.8-1.4m, <=600 tris)."""
    clear_scene()
    parts = [
        add_box("rb1", (1.36, 1.28, 0.48), (0.0, 0.0, 0.24), "rock", bevel=0.10, rot_euler=(0, 0, math.radians(6))),
        add_box("rb2", (1.06, 0.96, 0.46), (-0.08, 0.08, 0.66), "rock", bevel=0.10, rot_euler=(0, 0, math.radians(-10))),
        add_box("rb3", (0.76, 0.68, 0.32), (-0.12, 0.12, 1.00), "rock_light", bevel=0.08, rot_euler=(math.radians(4), math.radians(-4), math.radians(-14))),
        add_box("rb4", (0.56, 0.54, 0.30), (0.36, -0.34, 0.56), "rock_light", bevel=0.07, rot_euler=(0, 0, math.radians(20))),
    ]
    obj = join_objects(parts, "rock_b")
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "rock_b.glb"))


def build_rock_c():
    """Twin angular boulder spires (1.3-1.5m sq, H 0.8-1.4m, <=600 tris)."""
    clear_scene()
    parts = [
        add_box("rc_base", (1.34, 1.30, 0.42), (0.0, 0.0, 0.21), "rock", bevel=0.10, rot_euler=(0, 0, math.radians(-8))),
        add_tapered_prism("rc_sp1", 0.56, 0.24, 1.12, 6, (-0.22, 0.16, 0.72), "rock", rot_euler=(math.radians(6), math.radians(-8), 0)),
        add_tapered_prism("rc_sp1t", 0.28, 0.14, 0.22, 6, (-0.26, 0.18, 1.24), "rock_light"),
        add_tapered_prism("rc_sp2", 0.48, 0.22, 0.86, 6, (0.28, -0.20, 0.54), "rock", rot_euler=(math.radians(-6), math.radians(10), 0)),
        add_tapered_prism("rc_sp2t", 0.24, 0.12, 0.18, 6, (0.32, -0.22, 0.94), "rock_light"),
    ]
    obj = join_objects(parts, "rock_c")
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "rock_c.glb"))


def build_shrubs():
    """Decorative non-blocking shrubs: H <= 0.4m, W <= 0.8m, <=300 tris, NO red/glow."""
    # shrub_a: Rounded lush bush tuft
    clear_scene()
    parts = [
        add_icosphere("sa1", 0.26, (0.0, 0.0, 0.18), "leaf_dark", subdiv=1, scale=(1.15, 1.15, 0.75)),
        add_icosphere("sa2", 0.20, (-0.18, 0.10, 0.16), "plant", subdiv=1, scale=(1.0, 1.0, 0.75)),
        add_icosphere("sa3", 0.19, (0.17, -0.10, 0.15), "plant", subdiv=1, scale=(1.0, 1.0, 0.72)),
        add_icosphere("sa4", 0.16, (0.04, 0.14, 0.24), "plant", subdiv=1, scale=(1.0, 1.0, 0.70)),
    ]
    obj = join_objects(parts, "shrub_a")
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "shrub_a.glb"))

    # shrub_b: Low spreading fern frond rosette (<= 300 tris)
    clear_scene()
    parts = [add_prism("sb_core", 0.10, 0.14, 6, (0.0, 0.0, 0.07), "bark", bevel=0.0)]
    for i in range(6):
        ang = math.radians(i * 60 + 15)
        m = "plant" if i % 2 == 0 else "leaf_dark"
        parts.append(add_box(f"frond_{i}", (0.36, 0.14, 0.06), (math.cos(ang) * 0.20, math.sin(ang) * 0.20, 0.14), m, bevel=0.0, rot_euler=(0, math.radians(-18), ang)))
    obj = join_objects(parts, "shrub_b")
    for v in obj.data.vertices:
        if v.co.z < 0.0:
            v.co.z = 0.0
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "shrub_b.glb"))


# =============================================================================
# 6. Boundary Cliffs: cliff (3x1.5x2.0), cliff_low (3x1.5x0.6), cliff_corner (1.5x1.5x2.0)
#    All <= 800 tris, flush joining ends!
# =============================================================================
def build_cliffs():
    """
    Natural rugged rock cliffs (NOT flat concrete walls!):
      - Front & back faces staggered 0.2-0.5m with varied angular boulders
      - Uneven jagged rock ridge top (no uniform square tiles!)
      - Fixed matching end profiles at X = ±1.5 (and joining edges of cliff_corner) for seamless connection!
      - Strictly <= 800 tris each.
    """
    # --- cliff.glb (3.0 W x 1.5 D x 2.0 H) ---
    clear_scene()
    parts = [
        # Core spine recessed 0.02m inside ends so zero coplanar faces at X = ±1.50!
        add_box("cl_spine", (2.96, 0.94, 1.54), (0.0, 0.16, 0.77), "rock", bevel=0.0),
        # Fixed matching left & right end shoulder rocks so adjacent cliffs join seamlessly
        add_box("cl_end_l", (0.50, 1.12, 1.72), (-1.25, 0.08, 0.86), "rock", bevel=0.0),
        add_box("cl_end_r", (0.50, 1.12, 1.72), (1.25, 0.08, 0.86), "rock", bevel=0.0),
        # Staggered rugged front & top boulder outcrops (offset 0.20-0.48m forward/back, uneven heights up to 2.00m!)
        add_box("cl_r1", (0.86, 1.18, 1.92), (-0.82, -0.14, 0.96), "rock", bevel=0.14, rot_euler=(0, 0, math.radians(7))),
        add_box("cl_r1t", (0.64, 0.88, 0.24), (-0.84, -0.10, 1.88), "rock_light", bevel=0.07, rot_euler=(math.radians(4), math.radians(-5), math.radians(10))),
        add_box("cl_r2", (0.94, 1.12, 1.74), (0.04, 0.22, 0.87), "rock", bevel=0.14, rot_euler=(0, 0, math.radians(-9))),
        add_box("cl_r2t", (0.72, 0.78, 0.22), (0.06, 0.16, 1.69), "rock_light", bevel=0.06, rot_euler=(math.radians(-4), math.radians(5), math.radians(-6))),
        add_box("cl_r3", (0.88, 1.24, 1.86), (0.78, -0.12, 0.93), "rock", bevel=0.14, rot_euler=(0, 0, math.radians(11))),
        add_box("cl_r3t", (0.66, 0.92, 0.24), (0.76, -0.08, 1.84), "rock_light", bevel=0.07, rot_euler=(math.radians(5), math.radians(4), math.radians(8))),
        # Low front talus rock spur protruding to Y = -0.75 (0.45m stagger!)
        add_box("cl_spur", (0.72, 0.62, 1.08), (-0.18, -0.44, 0.54), "rock", bevel=0.12, rot_euler=(0, 0, math.radians(-14))),
        add_box("cl_spur_t", (0.50, 0.44, 0.18), (-0.18, -0.42, 1.06), "rock_light", bevel=0.05, rot_euler=(0, 0, math.radians(-14))),
    ]
    obj = join_objects(parts, "cliff")
    for v in obj.data.vertices:
        v.co.x = max(-1.50, min(1.50, v.co.x))
        v.co.y = max(-0.75, min(0.75, v.co.y))
        v.co.z = max(0.0, min(2.00, v.co.z))
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "cliff.glb"))

    # --- cliff_low.glb (3.0 W x 1.5 D x 0.6 H, rugged low natural boulder ridge!) ---
    clear_scene()
    parts = [
        add_box("cll_spine", (3.00, 0.88, 0.34), (0.0, 0.04, 0.17), "rock", bevel=0.0),
        add_tapered_prism("cll_b1", 0.72, 0.44, 0.56, 6, (-1.04, -0.14, 0.28), "rock", rot_euler=(0, 0, math.radians(12))),
        add_tapered_prism("cll_b1t", 0.46, 0.26, 0.14, 6, (-1.02, -0.12, 0.53), "rock_light", rot_euler=(0, 0, math.radians(18))),
        add_tapered_prism("cll_b2", 0.76, 0.48, 0.48, 6, (-0.18, 0.18, 0.24), "rock", rot_euler=(0, 0, math.radians(-15))),
        add_tapered_prism("cll_b2t", 0.48, 0.28, 0.12, 6, (-0.16, 0.16, 0.46), "rock_light", rot_euler=(0, 0, math.radians(-10))),
        add_tapered_prism("cll_b3", 0.78, 0.46, 0.58, 6, (0.68, -0.18, 0.29), "rock", rot_euler=(0, 0, math.radians(22))),
        add_tapered_prism("cll_b3t", 0.46, 0.24, 0.14, 6, (0.70, -0.16, 0.53), "rock_light", rot_euler=(0, 0, math.radians(28))),
        add_tapered_prism("cll_b4", 0.58, 0.36, 0.44, 5, (1.18, 0.16, 0.22), "rock", rot_euler=(0, 0, math.radians(-8))),
    ]
    obj = join_objects(parts, "cliff_low")
    for v in obj.data.vertices:
        v.co.x = max(-1.50, min(1.50, v.co.x))
        v.co.y = max(-0.75, min(0.75, v.co.y))
        v.co.z = max(0.0, min(0.60, v.co.z))
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "cliff_low.glb"))

    # --- cliff_corner.glb (1.5 W x 1.5 D x 2.0 H, rugged rocky corner peak!) ---
    clear_scene()
    parts = [
        # Solid core matching cliff.glb end profile (1.12m wide, 1.72m tall) on both joining edges, zero coplanar overlap
        add_box("clc_core_x", (1.50, 1.12, 1.72), (0.0, 0.08, 0.86), "rock", bevel=0.0),
        add_box("clc_core_y", (1.10, 1.50, 1.70), (-0.08, 0.0, 0.85), "rock", bevel=0.0),
        # Rugged staggered corner boulder peak (uneven top reaching 2.00m)
        add_box("clc_peak", (1.18, 1.16, 1.94), (-0.06, 0.06, 0.97), "rock", bevel=0.16, rot_euler=(0, 0, math.radians(15))),
        add_box("clc_cap", (0.86, 0.84, 0.22), (-0.04, 0.04, 1.89), "rock_light", bevel=0.07, rot_euler=(math.radians(4), math.radians(-4), math.radians(18))),
        add_box("clc_spur", (0.74, 0.72, 1.24), (0.34, -0.34, 0.62), "rock", bevel=0.12, rot_euler=(0, 0, math.radians(-12))),
        add_box("clc_spurt", (0.50, 0.48, 0.18), (0.34, -0.34, 1.22), "rock_light", bevel=0.05, rot_euler=(0, 0, math.radians(-12))),
    ]
    obj = join_objects(parts, "cliff_corner")
    for v in obj.data.vertices:
        v.co.x = max(-0.75, min(0.75, v.co.x))
        v.co.y = max(-0.75, min(0.75, v.co.y))
        v.co.z = max(0.0, min(2.00, v.co.z))
    obj.data.update()
    export_glb(os.path.join(TERRAIN_DIR, "cliff_corner.glb"))


def main():
    build_all_grounds()
    build_mud_tile("mud_a", 1)
    build_mud_tile("mud_b", 2)
    build_pick_alloy_fixed()
    build_tree_b()
    build_tree_root()
    build_rock_b()
    build_rock_c()
    build_shrubs()
    build_cliffs()
    print("Expedition Batch 0 fixes + Batch 1 terrain complete (15 GLBs).")


if __name__ == "__main__":
    main()
