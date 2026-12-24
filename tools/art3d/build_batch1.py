#!/usr/bin/env python3
"""
Blender 5.3 Batch 1 + Batch 0 Refinements Builder & Renderer for 《星際漂流》.

Usage:
  blender --background --python tools/art3d/build_batch1.py

Builds:
  - Refined Batch 0: chr_heroine.glb (top-down readable head/shoulders/bangs), mod_morale_bay.glb (dense bookshelves)
  - Batch 1 Shell (10): floor_middle, floor_outer, elevator, console_ai,
                        sealed_a, sealed_b, sealed_c, hull_edge, hull_out, hull_in
  - Batch 1 Modules (3): mod_main_reactor, mod_crew_quarters, mod_cafeteria
  - Batch 1 Character (1): chr_crew (strict suit/suit_dark uniform isolation)
  - Renders: sample_heroine.png (82° 4-dir + front), sample_room.png, sample_batch1.png (1280x720)
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from common3d import (
    REPO_ROOT, SHELL_DIR, MOD_DIR, CHAR_DIR, SAMPLES_DIR,
    clear_scene, get_mat, set_flat, add_box, add_prism, add_icosphere,
    join_objects, export_glb, import_glb_at, setup_render, add_light,
)


# =============================================================================
# 1. Floors (floor_middle, floor_outer)
# =============================================================================
def build_zone_floor(fname, zone_mat):
    clear_scene()
    mesh = bpy.data.meshes.new(fname)
    obj = bpy.data.objects.new(fname, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(get_mat("floor"))
    obj.data.materials.append(get_mat("floor_line"))
    obj.data.materials.append(get_mat(zone_mat))

    coords = sorted(set([-1.50, -1.48, -0.52, -0.48, -0.26, 0.26, 0.48, 0.52, 1.48, 1.50]))
    bm = bmesh.new()
    n = len(coords)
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

    boundary_edges = [e for e in bm.edges if e.is_boundary]
    res = bmesh.ops.extrude_edge_only(bm, edges=boundary_edges)
    for g in res["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            g.co.z = -0.10
        elif isinstance(g, bmesh.types.BMFace):
            g.material_index = 0
    cap = bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if e.is_boundary])
    for g in cap.get("faces", []):
        g.material_index = 0

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    set_flat(obj)
    export_glb(os.path.join(SHELL_DIR, f"{fname}.glb"))


# =============================================================================
# 2. Elevator (3x3 floor-only platform, top at Y=0, raised <= 0.02m, seamless L/R)
# =============================================================================
def build_elevator():
    clear_scene()
    objs = []
    # Main 3x3 floor base slab (Z = -0.10 .. 0.0)
    objs.append(add_box("elev_base", (3.0, 3.0, 0.10), (0.0, 0.0, -0.05), "floor", bevel=0.0))
    # Continuous left-to-right recessed lift platform deck (full X width 3.0m, Y in [-1.02, +1.02], Z up to 0.012)
    objs.append(add_box("elev_deck", (3.0, 2.04, 0.012), (0.0, 0.0, 0.006), "floor_line", bevel=0.0))
    # Continuous glow_cyan safety edge strips along North & South platform edges (X full 3.0m -> seamless L/R!)
    objs.append(add_box("elev_glow_n", (3.0, 0.08, 0.016), (0.0, 0.96, 0.008), "glow_cyan", bevel=0.0))
    objs.append(add_box("elev_glow_s", (3.0, 0.08, 0.016), (0.0, -0.96, 0.008), "glow_cyan", bevel=0.0))
    # Low brass guide rail bars outside doorways (left/right of N/S doorway opening X in [-0.5, +0.5])
    for sx in (-1.0, 1.0):
        objs.append(add_box("rail_n", (1.0, 0.06, 0.018), (sx, 1.04, 0.009), "brass", bevel=0.0))
        objs.append(add_box("rail_s", (1.0, 0.06, 0.018), (sx, -1.04, 0.009), "brass", bevel=0.0))
    # Subtle center anti-slip tread bars (Z <= 0.016, repeats cleanly across X)
    for tx in (-1.0, 0.0, 1.0):
        objs.append(add_box("tread", (0.55, 0.14, 0.016), (tx, 0.35, 0.008), "dark", bevel=0.0))
        objs.append(add_box("tread", (0.55, 0.14, 0.016), (tx, -0.35, 0.008), "dark", bevel=0.0))
    # Center glowing cyan lift badge
    objs.append(add_box("elev_center_glow", (0.40, 0.10, 0.016), (0.0, 0.0, 0.008), "glow_cyan", bevel=0.0))

    join_objects(objs, "elevator")
    export_glb(os.path.join(SHELL_DIR, "elevator.glb"))


# =============================================================================
# 3. AI Console (0.75x0.75m, upward-tilted glow_cyan screen, height <= 1.0m)
# =============================================================================
def build_console_ai():
    clear_scene()
    objs = []
    # Pedestal & main body (0.66 x 0.58 x 0.90m, strictly inside 0.75x0.75)
    objs.append(add_box("ai_base", (0.64, 0.56, 0.14), (0.0, 0.02, 0.07), "dark", bevel=0.04))
    objs.append(add_box("ai_body", (0.62, 0.50, 0.44), (0.0, 0.04, 0.34), "cream", bevel=0.04))
    # Angled keyboard / control deck facing -Y (front) & upward
    objs.append(add_box(
        "ai_desk", (0.64, 0.34, 0.10), (0.0, -0.10, 0.54), "dark",
        bevel=0.025, rot_euler=(math.radians(22), 0.0, 0.0),
    ))
    objs.append(add_box(
        "ai_keys", (0.48, 0.16, 0.04), (0.0, -0.12, 0.59), "cream_dark",
        bevel=0.01, rot_euler=(math.radians(22), 0.0, 0.0),
    ))
    objs.append(add_box(
        "ai_btn", (0.10, 0.06, 0.04), (0.18, -0.15, 0.58), "orange",
        bevel=0.01, rot_euler=(math.radians(22), 0.0, 0.0),
    ))
    # Upward-tilted AI monitor hood (super readable from 82° top-down!)
    objs.append(add_box(
        "ai_hood", (0.66, 0.24, 0.36), (0.0, 0.12, 0.76), "darkest",
        bevel=0.04, rot_euler=(math.radians(-42), 0.0, 0.0),
    ))
    objs.append(add_box(
        "ai_screen", (0.52, 0.06, 0.24), (0.0, 0.05, 0.79), "glow_cyan",
        bevel=0.01, rot_euler=(math.radians(-42), 0.0, 0.0),
    ))
    # Brass data conduits on sides
    for sx in (-0.31, 0.31):
        objs.append(add_prism("ai_pipe", 0.035, 0.46, 8, (sx, 0.12, 0.36), "brass", bevel=0.01))

    join_objects(objs, "console_ai")
    export_glb(os.path.join(SHELL_DIR, "console_ai.glb"))


# =============================================================================
# 4. Sealed Derelict Rooms (sealed_a, sealed_b, sealed_c)
#    3x3 floor + derelict debris, NO walls, NO glow_*, debris >= 0.25m from grid lines!
# =============================================================================
def build_sealed_rooms():
    def make_dark_floor():
        objs = [
            add_box("s_floor", (3.0, 3.0, 0.10), (0.0, 0.0, -0.05), "floor_line", bevel=0.0),
            add_box("s_inner", (2.46, 2.46, 0.01), (0.0, 0.0, 0.005), "dark", bevel=0.0),
        ]
        return objs

    # --- sealed_a: Crossed steel girders + toppled salvage crates ---
    clear_scene()
    objs = make_dark_floor()
    objs.append(add_box("beam1", (2.10, 0.24, 0.18), (0.0, 0.0, 0.10), "darkest", bevel=0.03, rot_euler=(0, 0, math.radians(42))))
    objs.append(add_box("beam2", (2.10, 0.24, 0.18), (0.0, 0.0, 0.26), "dark", bevel=0.03, rot_euler=(0, 0, math.radians(-42))))
    objs.append(add_box("crate1", (0.64, 0.56, 0.52), (-0.68, 0.62, 0.26), "cream_dark", bevel=0.05, rot_euler=(0, 0, math.radians(14))))
    objs.append(add_box("crate2", (0.54, 0.48, 0.40), (0.66, -0.58, 0.20), "orange_dark", bevel=0.04, rot_euler=(0, 0, math.radians(-22))))
    objs.append(add_prism("pipe_a", 0.07, 0.90, 8, (0.55, 0.65, 0.08), "brass", bevel=0.01, rot_euler=(0, math.radians(90), math.radians(25))))
    join_objects(objs, "sealed_a")
    export_glb(os.path.join(SHELL_DIR, "sealed_a.glb"))

    # --- sealed_b: Broken floor grate bay + fallen green locker + angled girder ---
    clear_scene()
    objs = make_dark_floor()
    objs.append(add_box("pit_frame", (1.60, 1.30, 0.06), (0.0, -0.10, 0.03), "darkest", bevel=0.02))
    for gy in (-0.50, -0.22, 0.06, 0.34):
        objs.append(add_box("grate_bar", (1.44, 0.09, 0.08), (0.0, gy, 0.04), "dark", bevel=0.01))
    objs.append(add_box("fallen_lock", (0.56, 1.15, 0.38), (-0.65, 0.35, 0.20), "green_dark", bevel=0.05, rot_euler=(0, 0, math.radians(18))))
    objs.append(add_box("tilt_beam", (1.50, 0.20, 0.16), (0.25, -0.15, 0.22), "cream_dark", bevel=0.03, rot_euler=(math.radians(8), math.radians(-10), math.radians(-28))))
    join_objects(objs, "sealed_b")
    export_glb(os.path.join(SHELL_DIR, "sealed_b.glb"))

    # --- sealed_c: Ruptured brass coolant pipes + salvage barrels + hull debris ---
    clear_scene()
    objs = make_dark_floor()
    for py, ang in [(0.55, 8), (-0.45, -12)]:
        objs.append(add_prism("bpipe", 0.09, 1.85, 8, (0.0, py, 0.10), "brass", bevel=0.015, rot_euler=(0, math.radians(90), math.radians(ang))))
    objs.append(add_prism("drum1", 0.22, 0.56, 10, (-0.70, -0.60, 0.28), "red", bevel=0.03))
    objs.append(add_prism("drum2", 0.22, 0.52, 10, (-0.28, -0.78, 0.22), "orange_dark", bevel=0.03, rot_euler=(math.radians(90), 0, math.radians(32))))
    objs.append(add_box("plate1", (0.85, 0.65, 0.10), (0.58, 0.15, 0.06), "hull", bevel=0.02, rot_euler=(0, 0, math.radians(20))))
    objs.append(add_box("plate2", (0.65, 0.50, 0.10), (0.42, 0.05, 0.15), "dark", bevel=0.02, rot_euler=(math.radians(6), 0, math.radians(-15))))
    join_objects(objs, "sealed_c")
    export_glb(os.path.join(SHELL_DIR, "sealed_c.glb"))


# =============================================================================
# 5. Ship Hull Pieces (EXACT glTF coordinates!)
#    glTF Z -> Blender -Y!
#    - hull_edge: X [-1.5, 1.5], Z_gltf [-0.65, -0.15] => Y_bl [+0.15, +0.65], H=1.0
#    - hull_out:  L-shape X [-0.65, 0], Z_gltf [-0.65, 0] minus [-0.15,0]x[-0.15,0], H=1.0
#    - hull_in:   X [-0.67, -0.13], Z_gltf [-0.67, -0.13] => Y_bl [+0.13, +0.67], H=1.05
# =============================================================================
def build_hull_pieces():
    # --- hull_edge.glb (hull blue-gray top with recessed darkest seams & brass vent) ---
    clear_scene()
    objs = []
    objs.append(add_box("hull_main", (3.0, 0.50, 1.00), (0.0, 0.40, 0.50), "hull", bevel=0.0))
    # Subtle darkest outer lip + armor seam grooves (strictly inside bounds)
    objs.append(add_box("hull_lip", (3.0, 0.05, 1.00), (0.0, 0.625, 0.50), "darkest", bevel=0.0))
    for rx in (-0.98, 0.98):
        objs.append(add_box("rib", (0.06, 0.44, 1.00), (rx, 0.40, 0.50), "darkest", bevel=0.0))
    objs.append(add_box("vent", (0.56, 0.22, 0.04), (0.0, 0.40, 0.98), "brass", bevel=0.0))
    join_objects(objs, "hull_edge")
    export_glb(os.path.join(SHELL_DIR, "hull_edge.glb"))

    # --- hull_out.glb (L-shape around wall_post cutout X[-0.15,0] Y_bl[0,0.15]) ---
    clear_scene()
    objs = []
    objs.append(add_box("out_top", (0.65, 0.50, 1.00), (-0.325, 0.40, 0.50), "hull", bevel=0.0))
    objs.append(add_box("out_leg", (0.50, 0.15, 1.00), (-0.40, 0.075, 0.50), "hull", bevel=0.0))
    # Outer darkest rim edges
    objs.append(add_box("out_rim_n", (0.65, 0.05, 1.00), (-0.325, 0.625, 0.50), "darkest", bevel=0.0))
    objs.append(add_box("out_rim_w", (0.05, 0.65, 1.00), (-0.625, 0.325, 0.50), "darkest", bevel=0.0))
    objs.append(add_box("out_bolt", (0.24, 0.24, 0.04), (-0.38, 0.38, 0.98), "brass", bevel=0.0))
    join_objects(objs, "hull_out")
    export_glb(os.path.join(SHELL_DIR, "hull_out.glb"))

    # --- hull_in.glb (X [-0.67, -0.13], Y_bl [+0.13, +0.67], H=1.05) ---
    clear_scene()
    objs = []
    objs.append(add_box("in_body", (0.54, 0.54, 1.05), (-0.40, 0.40, 0.525), "hull", bevel=0.0))
    objs.append(add_box("in_rim_n", (0.54, 0.04, 1.05), (-0.40, 0.65, 0.525), "darkest", bevel=0.0))
    objs.append(add_box("in_rim_w", (0.04, 0.54, 1.05), (-0.65, 0.40, 0.525), "darkest", bevel=0.0))
    objs.append(add_box("in_clamp", (0.24, 0.24, 0.05), (-0.40, 0.40, 1.025), "brass", bevel=0.0))
    join_objects(objs, "hull_in")
    export_glb(os.path.join(SHELL_DIR, "hull_in.glb"))


# =============================================================================
# 6. Refined mod_morale_bay.glb (Dense Neat Upright Bookshelves!)
# =============================================================================
def add_potted_plant(objs, cx, cy, scale=1.0, rim_mat="orange_dark"):
    objs.append(add_box("pot_base", (0.46 * scale, 0.46 * scale, 0.34 * scale), (cx, cy, 0.17 * scale), "dark", bevel=0.04 * scale))
    objs.append(add_box("pot_rim", (0.52 * scale, 0.52 * scale, 0.08 * scale), (cx, cy, 0.35 * scale), rim_mat, bevel=0.02 * scale))
    objs.append(add_box("pot_soil", (0.40 * scale, 0.40 * scale, 0.04 * scale), (cx, cy, 0.38 * scale), "wood", bevel=0.0))
    objs.append(add_icosphere("leaf_c", 0.20 * scale, (cx, cy, 0.58 * scale), "plant", subdiv=1, scale=(1.1, 1.1, 0.95)))
    for dx, dy, dz, r in [
        (-0.14, 0.10, 0.50, 0.14), (0.14, 0.10, 0.52, 0.14),
        (-0.12, -0.13, 0.49, 0.13), (0.13, -0.12, 0.51, 0.14), (0.0, 0.02, 0.70, 0.12),
    ]:
        objs.append(add_icosphere("leaf", r * scale, (cx + dx * scale, cy + dy * scale, dz * scale), "plant", subdiv=1, scale=(1.05, 1.05, 0.85)))


def add_dense_bookshelf(objs, cx, cy, face_dir=1):
    """True wooden/green bookcase packed with 14 dense, neat upright book spines readable from 82° top-down!"""
    # Outer green/wood bookcase shell (0.54 x 1.56 x 0.90m)
    objs.append(add_box("bs_base", (0.52, 1.54, 0.10), (cx, cy, 0.05), "dark", bevel=0.02))
    objs.append(add_box("bs_back", (0.14, 1.54, 0.86), (cx - face_dir * 0.19, cy, 0.45), "wood", bevel=0.02))
    # End side panels + 2 interior dividers separating 3 book bays!
    for dy in (-0.74, -0.25, 0.25, 0.74):
        objs.append(add_box("bs_div", (0.52, 0.06, 0.86), (cx, cy + dy, 0.45), "wood", bevel=0.015))
    # Lower shelf body
    objs.append(add_box("bs_lower", (0.48, 1.48, 0.62), (cx + face_dir * 0.02, cy, 0.36), "green", bevel=0.02))
    # Dense, neat upright rows of colorful books packed tightly along top open shelf (visible from 82°!)
    bay_centers = [-0.495, 0.0, 0.495]
    book_palette = ["orange", "cream", "orange_dark", "green", "cream", "orange"]
    for b_idx, by in enumerate(bay_centers):
        # 5 tightly packed upright books per bay (width 0.072m each, spacing 0.082m -> dense neat library row!)
        for i in range(5):
            yy = by - 0.164 + i * 0.082
            bh = 0.20 + (i % 3) * 0.025  # Subtle natural book height variation
            bw = 0.34 + ((i + b_idx) % 2) * 0.03
            mat = book_palette[(b_idx * 2 + i) % len(book_palette)]
            objs.append(add_box("bk", (bw, 0.068, bh), (cx + face_dir * 0.06, cy + yy, 0.70 + bh * 0.5), mat, bevel=0.01))


def build_mod_morale_bay():
    clear_scene()
    objs = []
    # Central 2x2 rug + twin orange sofas + low coffee table
    objs.append(add_box("rug_outer", (1.92, 1.92, 0.016), (0.0, 0.0, 0.008), "wood", bevel=0.0))
    objs.append(add_box("rug_inner", (1.68, 1.68, 0.018), (0.0, 0.0, 0.009), "orange_dark", bevel=0.0))

    for cy, s in [(0.62, 1.0), (-0.62, -1.0)]:
        objs.append(add_box("sofa_base", (1.44, 0.56, 0.12), (0.0, cy, 0.06), "dark", bevel=0.03))
        for dx in (-0.33, 0.33):
            objs.append(add_box("sofa_seat", (0.64, 0.54, 0.22), (dx, cy - s * 0.02, 0.22), "orange", bevel=0.05))
        objs.append(add_box("sofa_back", (1.36, 0.20, 0.44), (0.0, cy + s * 0.20, 0.46), "orange", bevel=0.06))
        for dx in (-0.68, 0.68):
            objs.append(add_box("sofa_arm", (0.18, 0.60, 0.38), (dx, cy, 0.30), "orange_dark", bevel=0.05))

    objs.append(add_box("tbl_ped", (0.52, 0.28, 0.24), (0.0, 0.0, 0.12), "dark", bevel=0.04))
    objs.append(add_box("tbl_top", (1.08, 0.46, 0.10), (0.0, 0.0, 0.28), "cream", bevel=0.04))
    objs.append(add_box("tray_frame", (0.42, 0.26, 0.04), (-0.16, 0.0, 0.34), "darkest", bevel=0.01))
    objs.append(add_box("tray_glow", (0.34, 0.18, 0.04), (-0.16, 0.0, 0.35), "glow_warm", bevel=0.01))
    objs.append(add_prism("mug1", 0.055, 0.10, 8, (0.24, 0.08, 0.38), "orange", bevel=0.01))
    objs.append(add_prism("mug2", 0.055, 0.10, 8, (0.36, -0.07, 0.38), "green", bevel=0.01))

    # Top-center angled lounge media screen
    objs.append(add_box("tv_base", (1.76, 0.54, 0.36), (0.0, 2.38, 0.18), "dark", bevel=0.05))
    objs.append(add_box("tv_shelf", (1.82, 0.58, 0.08), (0.0, 2.38, 0.39), "cream", bevel=0.03))
    objs.append(add_box("tv_bezel", (1.56, 0.16, 0.50), (0.0, 2.46, 0.68), "darkest", bevel=0.03, rot_euler=(math.radians(-38), 0, 0)))
    objs.append(add_box("tv_screen", (1.40, 0.06, 0.36), (0.0, 2.40, 0.70), "glow_cyan", bevel=0.01, rot_euler=(math.radians(-38), 0, 0)))
    for sx in (-0.82, 0.82):
        objs.append(add_box("spk", (0.16, 0.24, 0.20), (sx, 2.38, 0.52), "green", bevel=0.03))

    # Left & Right dense neat bookshelves!
    add_dense_bookshelf(objs, -2.38, 0.0, face_dir=1)
    add_dense_bookshelf(objs, 2.38, 0.0, face_dir=-1)

    # Bottom-center planter box
    objs.append(add_box("planter_base", (1.76, 0.54, 0.38), (0.0, -2.38, 0.19), "cream", bevel=0.05))
    objs.append(add_box("planter_rim", (1.82, 0.58, 0.08), (0.0, -2.38, 0.40), "dark", bevel=0.02))
    objs.append(add_box("planter_soil", (1.64, 0.42, 0.04), (0.0, -2.38, 0.43), "wood", bevel=0.0))
    for px in (-0.60, -0.20, 0.20, 0.60):
        objs.append(add_icosphere("bush", 0.20, (px, -2.38, 0.58), "plant", subdiv=1, scale=(1.1, 0.95, 0.85)))
        objs.append(add_icosphere("bush_top", 0.14, (px + 0.05, -2.34, 0.70), "plant", subdiv=1, scale=(1.0, 1.0, 0.8)))

    # 4 Corners: 2 potted plants + 2 warm floor lamps
    add_potted_plant(objs, -2.38, 2.38)
    add_potted_plant(objs, 2.38, 2.38)
    for cx in (-2.38, 2.38):
        objs.append(add_box("l_stand", (0.46, 0.46, 0.36), (cx, -2.38, 0.18), "dark", bevel=0.05))
        objs.append(add_box("l_tbl", (0.50, 0.50, 0.08), (cx, -2.38, 0.39), "cream", bevel=0.03))
        objs.append(add_prism("l_pole", 0.06, 0.30, 8, (cx, -2.38, 0.56), "dark", bevel=0.01))
        objs.append(add_box("l_shade", (0.34, 0.34, 0.16), (cx, -2.38, 0.74), "orange_dark", bevel=0.04))
        objs.append(add_box("l_glow", (0.26, 0.26, 0.06), (cx, -2.38, 0.83), "glow_warm", bevel=0.02))

    join_objects(objs, "mod_morale_bay")
    export_glb(os.path.join(MOD_DIR, "mod_morale_bay.glb"))


# =============================================================================
# 7. Batch 1 Modules: mod_main_reactor (2x3), mod_crew_quarters (1x1), mod_cafeteria (1x2)
# =============================================================================
def build_mod_main_reactor():
    """2x3 (6x9m) Main Reactor: 2 massive orange glowing reactor cores + heavy brass pipes & green power racks."""
    clear_scene()
    objs = []

    # Two massive reactor cores in the two central 2.0x2.0 bays: (0, +1.5) and (0, -1.5)
    for cy in (-1.5, 1.5):
        # Heavy dark pedestal & beveled cream casing (1.84 x 1.84m)
        objs.append(add_box("rc_ped", (1.82, 1.82, 0.24), (0.0, cy, 0.12), "dark", bevel=0.06))
        objs.append(add_box("rc_body", (1.50, 1.50, 0.52), (0.0, cy, 0.48), "cream", bevel=0.08))
        # Octagonal glowing orange reactor core rising from center (readable from 82° top-down!)
        objs.append(add_prism("rc_ring", 0.64, 0.24, 8, (0.0, cy, 0.78), "darkest", bevel=0.03))
        objs.append(add_prism("rc_glow", 0.50, 0.20, 8, (0.0, cy, 0.85), "glow_orange", bevel=0.02))
        # Crossed brass containment clamps over the glowing core
        objs.append(add_box("rc_bar1", (1.28, 0.14, 0.10), (0.0, cy, 0.91), "brass", bevel=0.02))
        objs.append(add_box("rc_bar2", (0.14, 1.28, 0.10), (0.0, cy, 0.91), "brass", bevel=0.02))
        # 4 corner brass cooling nodes
        for dx in (-0.72, 0.72):
            for dy in (-0.72, 0.72):
                objs.append(add_prism("rc_node", 0.16, 0.66, 8, (dx, cy + dy, 0.35), "brass", bevel=0.02))

    # Side 0.75x2.0 bays at X = ±2.375, Y = ±1.5: Green Capacitor Cabinets + Thick Brass Pipes
    for sx in (-2.375, 2.375):
        for cy in (-1.5, 1.5):
            objs.append(add_box("cap_base", (0.58, 1.72, 0.14), (sx, cy, 0.07), "dark", bevel=0.03))
            objs.append(add_box("cap_body", (0.54, 1.66, 0.68), (sx, cy, 0.46), "green", bevel=0.05))
            # Top recessed dark cooling vents + glowing orange energy gauge
            objs.append(add_box("cap_vent1", (0.34, 0.46, 0.06), (sx, cy + 0.46, 0.81), "darkest", bevel=0.01))
            objs.append(add_box("cap_vent2", (0.34, 0.46, 0.06), (sx, cy - 0.46, 0.81), "darkest", bevel=0.01))
            objs.append(add_box("cap_glow", (0.24, 0.30, 0.06), (sx, cy, 0.82), "glow_orange", bevel=0.01))
            # Twin heavy brass conduits along side
            objs.append(add_prism("pipe_s", 0.07, 1.54, 8, (sx, cy, 0.89), "brass", bevel=0.01, rot_euler=(math.radians(90), 0, 0)))

    # North & South 2.0x0.75 bays (X in [-1, 1], Y = ±3.875): Heavy Brass Coolant Manifolds
    for cy in (-3.875, 3.875):
        objs.append(add_box("man_base", (1.76, 0.56, 0.52), (0.0, cy, 0.26), "dark", bevel=0.05))
        for py in (-0.14, 0.14):
            objs.append(add_prism("man_pipe", 0.09, 1.66, 8, (0.0, cy + py, 0.62), "brass", bevel=0.015, rot_euler=(0, math.radians(90), 0)))
        objs.append(add_box("man_core", (0.52, 0.44, 0.26), (0.0, cy, 0.66), "cream", bevel=0.04))
        objs.append(add_box("man_glow", (0.34, 0.22, 0.06), (0.0, cy, 0.80), "glow_orange", bevel=0.01))

    # 4 Corner 0.75x0.75 bays (X = ±2.375, Y = ±3.875): Fuel/Coolant Cylinder Tanks
    for sx in (-2.375, 2.375):
        for cy in (-3.875, 3.875):
            objs.append(add_box("tk_base", (0.56, 0.56, 0.16), (sx, cy, 0.08), "dark", bevel=0.03))
            objs.append(add_prism("tk_cyl", 0.24, 0.72, 10, (sx, cy, 0.50), "green_dark", bevel=0.03))
            objs.append(add_prism("tk_cap", 0.14, 0.10, 8, (sx, cy, 0.88), "brass", bevel=0.015))

    join_objects(objs, "mod_main_reactor")
    export_glb(os.path.join(MOD_DIR, "mod_main_reactor.glb"))


def build_mod_crew_quarters():
    """1x1 (3x3m) Crew Quarters: 4 corners (0.75x0.75m at ±0.875, ±0.875)."""
    clear_scene()
    objs = []

    # TL (-0.875, +0.875): Chunky Crew Bed (cream frame, teal mattress, white pillow, orange folded blanket)
    cx, cy = -0.875, 0.875
    objs.append(add_box("bed_frame", (0.64, 0.68, 0.24), (cx, cy, 0.12), "cream", bevel=0.04))
    objs.append(add_box("bed_head", (0.64, 0.14, 0.54), (cx, cy + 0.27, 0.27), "cream", bevel=0.04))
    objs.append(add_box("bed_matt", (0.54, 0.56, 0.14), (cx, cy - 0.04, 0.28), "teal", bevel=0.03))
    objs.append(add_box("bed_pillow", (0.42, 0.18, 0.12), (cx, cy + 0.14, 0.37), "white", bevel=0.04))
    objs.append(add_box("bed_blanket", (0.56, 0.32, 0.10), (cx, cy - 0.14, 0.36), "orange", bevel=0.03))

    # TR (+0.875, +0.875): Tall Industrial Crew Locker + Warm Top Lamp Strip
    cx, cy = 0.875, 0.875
    objs.append(add_box("lk_base", (0.58, 0.54, 0.12), (cx, cy, 0.06), "dark", bevel=0.03))
    objs.append(add_box("lk_body", (0.58, 0.52, 0.76), (cx, cy, 0.48), "green", bevel=0.05))
    objs.append(add_box("lk_vent", (0.38, 0.24, 0.05), (cx, cy + 0.06, 0.87), "darkest", bevel=0.01))
    objs.append(add_box("lk_lamp", (0.36, 0.10, 0.05), (cx, cy - 0.14, 0.87), "glow_warm", bevel=0.01))

    # BL (-0.875, -0.875): Compact Desk + Warm Bedside Lamp + Stool
    cx, cy = -0.875, -0.875
    objs.append(add_box("dk_leg", (0.42, 0.32, 0.42), (cx, cy - 0.10, 0.21), "dark", bevel=0.03))
    objs.append(add_box("dk_top", (0.64, 0.40, 0.08), (cx, cy - 0.10, 0.45), "orange", bevel=0.03))
    # Warm bedside lamp on desk corner
    objs.append(add_prism("dk_lamp_b", 0.07, 0.16, 8, (cx - 0.18, cy - 0.12, 0.56), "dark", bevel=0.01))
    objs.append(add_box("dk_lamp_g", (0.16, 0.16, 0.12), (cx - 0.18, cy - 0.12, 0.68), "glow_warm", bevel=0.03))
    # White mug
    objs.append(add_prism("dk_mug", 0.045, 0.09, 8, (cx + 0.14, cy - 0.10, 0.53), "white", bevel=0.01))
    # Compact stool tucked cleanly inside zone (+Y side of desk)
    objs.append(add_box("stool", (0.24, 0.22, 0.28), (cx + 0.04, cy + 0.21, 0.14), "dark", bevel=0.04))
    objs.append(add_box("stool_c", (0.22, 0.20, 0.06), (cx + 0.04, cy + 0.21, 0.30), "cream", bevel=0.02))

    # BR (+0.875, -0.875): Storage Footlocker + Small Potted Plant
    cx, cy = 0.875, -0.875
    objs.append(add_box("trunk", (0.44, 0.54, 0.38), (cx - 0.12, cy - 0.04, 0.19), "dark", bevel=0.04))
    objs.append(add_box("trunk_lid", (0.46, 0.56, 0.08), (cx - 0.12, cy - 0.04, 0.40), "cream", bevel=0.02))
    objs.append(add_box("trunk_clasp", (0.10, 0.14, 0.08), (cx - 0.12, cy - 0.04, 0.42), "orange", bevel=0.01))
    add_potted_plant(objs, cx + 0.20, cy + 0.16, scale=0.52, rim_mat="orange")

    join_objects(objs, "mod_crew_quarters")
    export_glb(os.path.join(MOD_DIR, "mod_crew_quarters.glb"))


def build_mod_cafeteria():
    """1x2 (3x6m) Cafeteria: Food dispensers (top), dining tables & stools (mid side bays), cooler & plant (bottom)."""
    clear_scene()
    objs = []

    # Top TL & TR (±0.875, +2.375): Industrial Food Replicators / Galley Counters
    for sx in (-0.875, 0.875):
        objs.append(add_box("gal_base", (0.64, 0.62, 0.54), (sx, 2.375, 0.27), "cream", bevel=0.05))
        objs.append(add_box("gal_top", (0.66, 0.64, 0.08), (sx, 2.375, 0.56), "dark", bevel=0.02))
        # Upward-angled warm food dispenser display
        objs.append(add_box("gal_hood", (0.58, 0.24, 0.30), (sx, 2.50, 0.74), "green", bevel=0.03, rot_euler=(math.radians(-30), 0, 0)))
        objs.append(add_box("gal_glow", (0.44, 0.06, 0.18), (sx, 2.42, 0.76), "glow_warm", bevel=0.01, rot_euler=(math.radians(-30), 0, 0)))
        # White meal tray ready on counter
        objs.append(add_box("gal_tray", (0.28, 0.18, 0.04), (sx, 2.20, 0.62), "white", bevel=0.01))

    # Mid-Left & Mid-Right 0.75x2.0 bays (±0.875, 0.0): Warm Orange Dining Tables + Stools + Plates!
    for sx in (-0.875, 0.875):
        # Long dining table (0.54 x 1.28m)
        objs.append(add_box("dt_ped", (0.30, 0.90, 0.44), (sx, 0.0, 0.22), "dark", bevel=0.03))
        objs.append(add_box("dt_top", (0.56, 1.26, 0.09), (sx, 0.0, 0.48), "orange", bevel=0.04))
        # 3 white meal trays + mugs along tabletop (instantly reads as dining table from 82°!)
        for ty in (-0.42, 0.0, 0.42):
            objs.append(add_box("plate", (0.28, 0.22, 0.035), (sx - 0.04, ty, 0.54), "white", bevel=0.01))
            objs.append(add_prism("cup", 0.04, 0.08, 8, (sx + 0.16, ty + 0.05, 0.56), "teal", bevel=0.01))
        # Stools tucked cleanly at both ends of table (Y = ±0.80, inside [-1.0, +1.0])
        for sy in (-0.80, 0.80):
            objs.append(add_box("st_b", (0.28, 0.26, 0.28), (sx, sy, 0.14), "dark", bevel=0.04))
            objs.append(add_box("st_t", (0.26, 0.24, 0.07), (sx, sy, 0.30), "orange", bevel=0.02))

    # Bottom BL (-0.875, -2.375): Beverage Cooler + Warm Light; BR (+0.875, -2.375): Tray Return + Potted Plant
    objs.append(add_box("cool_body", (0.60, 0.56, 0.78), (-0.875, -2.375, 0.39), "cream", bevel=0.05))
    objs.append(add_box("cool_top", (0.44, 0.36, 0.06), (-0.875, -2.375, 0.80), "teal", bevel=0.02))
    objs.append(add_box("cool_glow", (0.34, 0.12, 0.05), (-0.875, -2.22, 0.81), "glow_warm", bevel=0.01))

    objs.append(add_box("bin_body", (0.38, 0.46, 0.56), (0.72, -2.42, 0.28), "green", bevel=0.04))
    objs.append(add_box("bin_slot", (0.26, 0.22, 0.05), (0.72, -2.42, 0.57), "darkest", bevel=0.01))
    add_potted_plant(objs, 1.04, -2.24, scale=0.58, rim_mat="orange")

    join_objects(objs, "mod_cafeteria")
    export_glb(os.path.join(MOD_DIR, "mod_cafeteria.glb"))


# =============================================================================
# 8. Characters: Refined chr_heroine.glb & New chr_crew.glb
#    - Head width <= 0.36m (0.33m), Shoulder width 0.52-0.53m!
#    - Deep blue (navy) / crew blue (suit) shoulders exposed >= 0.08m EACH side of head!
#    - Protruding bangs + crown hair part/layers + 13° backward head tilt -> clear facing from 82°!
#    - Looping `idle` (2.0s) & `walk` (0.6s) animations!
# =============================================================================
def build_character(is_heroine: bool):
    clear_scene()
    bpy.context.scene.render.fps = 24
    prefix = "Heroine" if is_heroine else "Crew"
    out_file = os.path.join(CHAR_DIR, "chr_heroine.glb" if is_heroine else "chr_crew.glb")

    # Materials
    m_uni = "navy" if is_heroine else "suit"
    m_uni_dark = "navy" if is_heroine else "suit_dark"
    m_hair = "hair_brown" if is_heroine else "dark"

    # 1) Clean 7-bone Armature
    arm_data = bpy.data.armatures.new(f"{prefix}Rig")
    arm_obj = bpy.data.objects.new(f"{prefix}Rig", arm_data)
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
    b_arm_l = make_bone("Arm_L", (-0.21, 0, 0.60), (-0.21, 0, 0.36), b_torso)
    b_arm_r = make_bone("Arm_R", (0.21, 0, 0.60), (0.21, 0, 0.36), b_torso)
    b_leg_l = make_bone("Leg_L", (-0.085, 0, 0.34), (-0.085, 0, 0.0), b_root)
    b_leg_r = make_bone("Leg_R", (0.085, 0, 0.34), (0.085, 0, 0.0), b_root)
    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_vg(mesh_obj, bone_name):
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    body_meshes = []

    # 2) HEAD (width <= 0.34m! Tilted back 13° around X so forehead/bangs/eyes show from 82° top-down!)
    head_parts = []
    # Core face (0.28 x 0.27 x 0.31m)
    head_parts.append(add_box("face_core", (0.28, 0.27, 0.31), (0.0, -0.01, 0.84), "skin", bevel=0.06))
    # Crisp eyes on front face (-Y)
    head_parts.append(add_box("eye_l", (0.042, 0.03, 0.062), (-0.062, -0.142, 0.83), "darkest", bevel=0.008))
    head_parts.append(add_box("eye_r", (0.042, 0.03, 0.062), (0.062, -0.142, 0.83), "darkest", bevel=0.008))
    head_parts.append(add_prism("neck", 0.05, 0.08, 8, (0.0, 0.0, 0.67), "skin", bevel=0.01))

    if is_heroine:
        # Sleek dark brown chin-length bob (max width 0.34m <= 0.36m!) with subtle layered side part (no bunny cleft!)
        head_parts.append(add_box("hair_crown", (0.33, 0.30, 0.11), (0.0, 0.015, 0.995), m_hair, bevel=0.04))
        # Subtle layered top sweep on left-of-part so crown reads asymmetric & directional from top-down
        head_parts.append(add_box("hair_sweep", (0.19, 0.27, 0.05), (-0.055, -0.01, 1.045), m_hair, bevel=0.02))
        # Back bob
        head_parts.append(add_box("hair_back", (0.33, 0.13, 0.30), (0.0, 0.105, 0.845), m_hair, bevel=0.04))
        # Chin-length side locks
        head_parts.append(add_box("hair_sl", (0.07, 0.22, 0.28), (-0.135, 0.02, 0.83), m_hair, bevel=0.025))
        head_parts.append(add_box("hair_sr", (0.07, 0.22, 0.28), (0.135, 0.02, 0.83), m_hair, bevel=0.025))
        # Protruding layered front bangs jutting forward (-Y) so top-down view clearly reads front vs back!
        head_parts.append(add_box("bang_l", (0.17, 0.095, 0.075), (-0.06, -0.140, 0.945), m_hair, bevel=0.02))
        head_parts.append(add_box("bang_r", (0.12, 0.085, 0.068), (0.075, -0.135, 0.948), m_hair, bevel=0.02))
    else:
        # Generic crew: neat short cropped hair (max width 0.33m <= 0.36m!) with protruding front tuft & top ridge
        head_parts.append(add_box("crew_cr", (0.32, 0.30, 0.12), (0.0, 0.015, 0.995), m_hair, bevel=0.04))
        head_parts.append(add_box("crew_ridge", (0.15, 0.24, 0.045), (-0.04, -0.02, 1.048), m_hair, bevel=0.02))
        head_parts.append(add_box("crew_back", (0.31, 0.12, 0.22), (0.0, 0.10, 0.88), m_hair, bevel=0.04))
        head_parts.append(add_box("crew_fringe", (0.24, 0.095, 0.07), (0.0, -0.140, 0.948), m_hair, bevel=0.02))

    head_mesh = join_objects(head_parts, f"{prefix}_Head")
    # Tilt head BACKWARD (-15° around +X!) pivoting at neck (0, 0, 0.68) so forehead, bangs & face tilt UP toward 82° camera!
    for v in head_mesh.data.vertices:
        p = v.co - Vector((0.0, 0.0, 0.68))
        p.rotate(Euler((math.radians(-15.0), 0.0, 0.0), 'XYZ'))
        v.co = p + Vector((0.0, 0.0, 0.68))
    head_mesh.data.update()
    body_meshes.append(assign_vg(head_mesh, "Head"))

    # 3) TORSO (Broad shoulders so uniform shows >= 0.06m on each side of 0.34m head!)
    torso_parts = []
    torso_parts.append(add_box("chest", (0.34, 0.23, 0.30), (0.0, 0.0, 0.50), m_uni, bevel=0.04))
    if is_heroine:
        # Compact orange chest band + compact orange shoulder straps (NOT covering whole shoulder — navy stays visible!)
        torso_parts.append(add_box("chest_str", (0.35, 0.24, 0.048), (0.0, 0.0, 0.545), "orange", bevel=0.012))
        torso_parts.append(add_box("sh_ep_l", (0.055, 0.14, 0.032), (-0.155, 0.0, 0.648), "orange", bevel=0.01))
        torso_parts.append(add_box("sh_ep_r", (0.055, 0.14, 0.032), (0.155, 0.0, 0.648), "orange", bevel=0.01))
        torso_parts.append(add_box("belt", (0.35, 0.24, 0.055), (0.0, 0.0, 0.365), "dark", bevel=0.015))
        torso_parts.append(add_box("buckle", (0.065, 0.04, 0.048), (0.0, -0.115, 0.365), "brass", bevel=0.01))
    else:
        # Crew uses ONLY suit + suit_dark for uniform, dark/cream_dark for belt!
        torso_parts.append(add_box("yoke", (0.35, 0.24, 0.06), (0.0, 0.0, 0.58), m_uni_dark, bevel=0.015))
        torso_parts.append(add_box("belt", (0.35, 0.24, 0.055), (0.0, 0.0, 0.365), "dark", bevel=0.015))
        torso_parts.append(add_box("buckle", (0.065, 0.04, 0.048), (0.0, -0.115, 0.365), "cream_dark", bevel=0.01))
    body_meshes.append(assign_vg(join_objects(torso_parts, f"{prefix}_Torso"), "Torso"))

    # 4) ARMS (Outer shoulder edge at ±0.265 -> total shoulder width = 0.53m, >= 0.095m uniform exposed per side!)
    for side, sx, bname in [("L", -0.215, "Arm_L"), ("R", 0.215, "Arm_R")]:
        aparts = []
        # Prominent navy / suit shoulder cap (clearly visible from 82° top-down!)
        aparts.append(add_box(f"sh_{side}", (0.105, 0.16, 0.095), (sx, 0.0, 0.605), m_uni, bevel=0.025))
        # Sleeve
        aparts.append(add_box(f"slv_{side}", (0.095, 0.12, 0.17), (sx, 0.0, 0.485), m_uni_dark if not is_heroine else m_uni, bevel=0.025))
        # Chunky skin hand
        aparts.append(add_box(f"hnd_{side}", (0.082, 0.088, 0.082), (sx, -0.01, 0.365), "skin", bevel=0.022))
        body_meshes.append(assign_vg(join_objects(aparts, f"{prefix}_{bname}"), bname))

    # 5) LEGS & BOOTS (bottom strictly at Z=0.0)
    for side, sx, bname in [("L", -0.085, "Leg_L"), ("R", 0.085, "Leg_R")]:
        lparts = []
        lparts.append(add_box(f"leg_{side}", (0.12, 0.14, 0.21), (sx, 0.0, 0.24), m_uni_dark, bevel=0.025))
        lparts.append(add_box(f"boot_{side}", (0.125, 0.18, 0.14), (sx, -0.02, 0.07), "dark", bevel=0.03))
        body_meshes.append(assign_vg(join_objects(lparts, f"{prefix}_{bname}"), bname))

    char_mesh = join_objects(body_meshes, "chr_heroine" if is_heroine else "chr_crew")
    char_mesh.parent = arm_obj
    mod = char_mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    # 6) Animations: `idle` (2.0s = 48f) & `walk` (0.6s = 14f)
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

    act_idle = bpy.data.actions.new(name="idle")
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act_idle
    for f, phase in [(1, 0.0), (13, 0.25), (25, 0.5), (37, 0.75), (49, 1.0)]:
        reset_pose()
        s = math.sin(phase * 2.0 * math.pi)
        arm_obj.pose.bones["Torso"].location = (0.0, 0.018 * s, 0.0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(3.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (0.0, 0.0, math.radians(-3.5 * s))
        arm_obj.pose.bones["Arm_R"].rotation_euler = (0.0, 0.0, math.radians(3.5 * s))
        key_all(f)
    t_idle = arm_obj.animation_data.nla_tracks.new()
    t_idle.name = "idle"
    t_idle.strips.new("idle", 1, act_idle)

    act_walk = bpy.data.actions.new(name="walk")
    arm_obj.animation_data.action = act_walk
    for f, phase in [(1, 0.0), (4, 0.25), (8, 0.5), (11, 0.75), (15, 1.0)]:
        reset_pose()
        s = math.sin(phase * 2.0 * math.pi)
        bob = abs(math.cos(phase * 2.0 * math.pi)) * 0.025
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(28.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-28.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-24.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(24.0 * s), 0.0, 0.0)
        arm_obj.pose.bones["Torso"].location = (0.0, bob, 0.0)
        arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(4.0), math.radians(5.0 * s), 0.0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-3.0), math.radians(-3.0 * s), 0.0)
        key_all(f)
    t_walk = arm_obj.animation_data.nla_tracks.new()
    t_walk.name = "walk"
    t_walk.strips.new("walk", 1, act_walk)

    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')
    export_glb(out_file, has_anim=True)


# =============================================================================
# 9. Review Renders: sample_heroine.png (82° 4-dir + Front), sample_room.png, sample_batch1.png
# =============================================================================
def set_spec_camera(target=(0.0, 0.0, 0.0), vspan=10.5, pitch_deg=82.0):
    cam_data = bpy.data.cameras.new("SpecCam")
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(34.0)
    cam_obj = bpy.data.objects.new("SpecCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    dist = vspan / (2.0 * math.tan(math.radians(17.0)))
    pr = math.radians(pitch_deg)
    cam_obj.location = Vector((target[0], target[1] - dist * math.cos(pr), target[2] + dist * math.sin(pr)))
    cam_obj.rotation_euler = Euler((math.radians(90.0 - pitch_deg), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_obj
    return cam_obj


def render_sample_heroine():
    """Render 4 directions (Up, Down, Left, Right) at exact 34°/82° game camera + Front view stitched cleanly."""
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")
    p_crew = os.path.join(CHAR_DIR, "chr_crew.glb")
    p_floor = os.path.join(SHELL_DIR, "floor_core.glb")

    tmp_top = os.path.join(SAMPLES_DIR, "_tmp_hero_top.png")
    tmp_front = os.path.join(SAMPLES_DIR, "_tmp_hero_front.png")

    # Pass 1: 82° Game Camera showing Heroine (top row: Down, Up, Left, Right) & Crew (bottom row: Down, Up, Left, Right)
    clear_scene()
    setup_render(900, 540, samples=40, bg_hex="242832", bg_str=0.65)
    for fx in (-1.5, 1.5):
        import_glb_at(p_floor, (fx, 0.0, 0.0))

    # Row 1 (Y=+0.55): Heroine facing Down(0°), Up(180°), Left(-90°), Right(+90°)
    for x, ang in [(-1.35, 0.0), (-0.45, 180.0), (0.45, -90.0), (1.35, 90.0)]:
        import_glb_at(p_hero, (x, 0.52, 0.0), ang)
    # Row 2 (Y=-0.55): Crew facing Down(0°), Up(180°), Left(-90°), Right(+90°)
    for x, ang in [(-1.35, 0.0), (-0.45, 180.0), (0.45, -90.0), (1.35, 90.0)]:
        import_glb_at(p_crew, (x, -0.52, 0.0), ang)

    add_light("Key", 'SUN', (2, -3, 8), 2.8, "fff4e4", rot_euler=(math.radians(22), math.radians(-16), math.radians(15)))
    add_light("Fill", 'AREA', (0, 0, 4.0), 120.0, "e8f0ff", size=4.0)
    set_spec_camera(target=(0.0, 0.0, 0.55), vspan=2.7, pitch_deg=82.0)
    bpy.context.scene.render.filepath = tmp_top
    bpy.ops.render.render(write_still=True)

    # Pass 2: Clean Front View of Heroine + Crew side-by-side
    clear_scene()
    setup_render(380, 540, samples=40, bg_hex="2c303a", bg_str=0.80)
    import_glb_at(p_hero, (0.0, 0.0, 0.0), 0.0)
    add_light("Key", 'AREA', (-1.5, -3.0, 2.5), 160.0, "fff4e4", size=2.2, rot_euler=(math.radians(52), 0, math.radians(-26)))
    add_light("Fill", 'AREA', (1.8, -2.0, 1.5), 70.0, "d8e6ff", size=2.2, rot_euler=(math.radians(60), 0, math.radians(36)))
    cam_d = bpy.data.cameras.new("FrontCam")
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = 1.45
    cam_o = bpy.data.objects.new("FrontCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = Vector((0.0, -3.5, 0.55))
    cam_o.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_o
    bpy.context.scene.render.filepath = tmp_front
    bpy.ops.render.render(write_still=True)

    # Stitch Pass 1 (900x540) + Pass 2 (380x540) -> sample_heroine.png (1280x540) using Blender's built-in image API!
    im1 = bpy.data.images.load(tmp_top)
    im2 = bpy.data.images.load(tmp_front)
    w1, h1 = im1.size
    w2, h2 = im2.size
    out = bpy.data.images.new("sample_heroine", width=w1 + w2, height=h1, alpha=True)
    p1 = list(im1.pixels)
    p2 = list(im2.pixels)
    pout = [0.0] * ((w1 + w2) * h1 * 4)
    for y in range(h1):
        r1 = y * w1 * 4
        r2 = y * w2 * 4
        ro = y * (w1 + w2) * 4
        pout[ro:ro + w1 * 4] = p1[r1:r1 + w1 * 4]
        pout[ro + w1 * 4:ro + (w1 + w2) * 4] = p2[r2:r2 + w2 * 4]
    out.pixels = pout
    out.filepath_raw = os.path.join(SAMPLES_DIR, "sample_heroine.png")
    out.file_format = 'PNG'
    out.save()
    for tmp in (tmp_top, tmp_front):
        if os.path.exists(tmp):
            os.remove(tmp)
    print("Rendered: docs/art3d/samples/sample_heroine.png")


def render_sample_room():
    """Re-render sample_room.png (1280x720) with refined mod_morale_bay & chr_heroine."""
    clear_scene()
    setup_render(1280, 720, samples=40)

    p_floor = os.path.join(SHELL_DIR, "floor_core.glb")
    p_wsolid = os.path.join(SHELL_DIR, "wall_solid.glb")
    p_wdoor = os.path.join(SHELL_DIR, "wall_door.glb")
    p_wpost = os.path.join(SHELL_DIR, "wall_post.glb")
    p_morale = os.path.join(MOD_DIR, "mod_morale_bay.glb")
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")

    for fx in (-1.5, 1.5):
        for fy in (-1.5, 1.5):
            import_glb_at(p_floor, (fx, fy, 0.0))

    import_glb_at(p_wsolid, (-1.5, 3.0, 0.0), 0.0)
    import_glb_at(p_wdoor, (1.5, 3.0, 0.0), 0.0)
    import_glb_at(p_wdoor, (-1.5, -3.0, 0.0), 0.0)
    import_glb_at(p_wsolid, (1.5, -3.0, 0.0), 0.0)
    import_glb_at(p_wsolid, (-3.0, 1.5, 0.0), 90.0)
    import_glb_at(p_wdoor, (-3.0, -1.5, 0.0), 90.0)
    import_glb_at(p_wdoor, (3.0, 1.5, 0.0), 90.0)
    import_glb_at(p_wsolid, (3.0, -1.5, 0.0), 90.0)

    for px, py in [(-3, 3), (0, 3), (3, 3), (-3, 0), (3, 0), (-3, -3), (0, -3), (3, -3)]:
        import_glb_at(p_wpost, (px, py, 0.0))

    import_glb_at(p_morale, (0.0, 0.0, 0.0))
    import_glb_at(p_hero, (1.5, 1.35, 0.0), 0.0)

    add_light("KeySun", 'SUN', (4, -4, 10), 2.4, "fff0d8", rot_euler=(math.radians(24), math.radians(-18), math.radians(15)))
    add_light("WarmRoomFill", 'AREA', (0.0, 0.0, 4.5), 140.0, "ffe0b0", size=4.5)
    add_light("LampBounceL", 'POINT', (-2.2, -2.2, 1.2), 35.0, "ffd79a")
    add_light("LampBounceR", 'POINT', (2.2, -2.2, 1.2), 35.0, "ffd79a")
    add_light("ScreenBounce", 'POINT', (0.0, 1.9, 1.1), 22.0, "6fe0ea")

    set_spec_camera(target=(0.0, 0.0, 0.0), vspan=10.5, pitch_deg=82.0)
    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_room.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_room.png")


def render_sample_batch1():
    """
    Render sample_batch1.png (1280x720, exact 34°/82° game camera):
    5x3 grid (15x9m) showcasing:
      - Main Reactor (2x3) at cols 0..1, rows 0..2
      - Cafeteria (1x2) at col 2, rows 0..1
      - Crew Quarters (1x1) at col 2, row 2
      - Elevator (1x1) at col 3, row 0 + Elevator (1x1) at col 4, row 0 (horizontally connected!)
      - Core/Middle Corridor + AI Console + Heroine at col 3, row 1
      - Outer-zone corridor + Crew at col 3, row 2
      - Sealed A (1x1) at col 4, row 1 & Sealed B at col 4, row 2
      - Outer Hull edges + NW & NE outer corners along the top & left perimeter!
    """
    clear_scene()
    setup_render(1280, 720, samples=40)

    p_fc = os.path.join(SHELL_DIR, "floor_core.glb")
    p_fm = os.path.join(SHELL_DIR, "floor_middle.glb")
    p_fo = os.path.join(SHELL_DIR, "floor_outer.glb")
    p_el = os.path.join(SHELL_DIR, "elevator.glb")
    p_ai = os.path.join(SHELL_DIR, "console_ai.glb")
    p_sa = os.path.join(SHELL_DIR, "sealed_a.glb")
    p_sb = os.path.join(SHELL_DIR, "sealed_b.glb")
    p_ws = os.path.join(SHELL_DIR, "wall_solid.glb")
    p_wd = os.path.join(SHELL_DIR, "wall_door.glb")
    p_wp = os.path.join(SHELL_DIR, "wall_post.glb")
    p_he = os.path.join(SHELL_DIR, "hull_edge.glb")
    p_ho = os.path.join(SHELL_DIR, "hull_out.glb")

    p_react = os.path.join(MOD_DIR, "mod_main_reactor.glb")
    p_qtr = os.path.join(MOD_DIR, "mod_crew_quarters.glb")
    p_caf = os.path.join(MOD_DIR, "mod_cafeteria.glb")
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")
    p_crew = os.path.join(CHAR_DIR, "chr_crew.glb")

    # Grid coords: cols 0..4 => cell centers X = -6, -3, 0, +3, +6 (total width 15m: X in [-7.5, +7.5])
    #              rows 0..2 (top->bottom) => cell centers Y = +3, 0, -3 (total height 9m: Y in [-4.5, +4.5])
    def cell_xy(c, r):
        return (-6.0 + c * 3.0, 3.0 - r * 3.0)

    # 1) Floors & Special Floor Tiles
    for c in range(5):
        for r in range(3):
            x, y = cell_xy(c, r)
            if (c, r) in ((3, 0), (4, 0)):
                import_glb_at(p_el, (x, y, 0.0))
            elif (c, r) == (4, 1):
                import_glb_at(p_sa, (x, y, 0.0))
            elif (c, r) == (4, 2):
                import_glb_at(p_sb, (x, y, 0.0))
            else:
                fl = p_fc if c <= 2 else (p_fm if r == 1 else p_fo)
                import_glb_at(fl, (x, y, 0.0))

    # 2) Outer Perimeter Walls + Room Divider Walls
    # Horizontal walls (Y = +4.5 top, +1.5, -1.5, -4.5 bottom)
    for c in range(5):
        xc = -6.0 + c * 3.0
        import_glb_at(p_ws, (xc, 4.5, 0.0), 0.0)
        import_glb_at(p_ws, (xc, -4.5, 0.0), 0.0)
    # Internal horizontal dividers:
    import_glb_at(p_wd, (0.0, -1.5, 0.0), 0.0)   # Between Cafeteria & Crew Quarters
    import_glb_at(p_wd, (3.0, 1.5, 0.0), 0.0)    # Between Elevator & AI corridor
    import_glb_at(p_wd, (3.0, -1.5, 0.0), 0.0)   # Between AI corridor & Outer corridor
    import_glb_at(p_ws, (6.0, 1.5, 0.0), 0.0)    # Between Elevator & Sealed A
    import_glb_at(p_ws, (6.0, -1.5, 0.0), 0.0)   # Between Sealed A & Sealed B

    # Vertical walls (X = -7.5 left, -1.5, +1.5, +4.5, +7.5 right)
    for r in range(3):
        yc = 3.0 - r * 3.0
        import_glb_at(p_ws, (-7.5, yc, 0.0), 90.0)
        import_glb_at(p_ws, (7.5, yc, 0.0), 90.0)
    # Between Main Reactor (0..1) and Col 2 (X = -1.5):
    import_glb_at(p_wd, (-1.5, 3.0, 0.0), 90.0)
    import_glb_at(p_wd, (-1.5, 0.0, 0.0), 90.0)
    import_glb_at(p_wd, (-1.5, -3.0, 0.0), 90.0)
    # Between Col 2 and Col 3 (X = +1.5):
    import_glb_at(p_wd, (1.5, 3.0, 0.0), 90.0)
    import_glb_at(p_wd, (1.5, 0.0, 0.0), 90.0)
    import_glb_at(p_wd, (1.5, -3.0, 0.0), 90.0)
    # Between Col 3 and Col 4 (X = +4.5): NO wall at row 0 (2 connected elevators!), solid at rows 1 & 2 (sealed!)
    import_glb_at(p_ws, (4.5, 0.0, 0.0), 90.0)
    import_glb_at(p_ws, (4.5, -3.0, 0.0), 90.0)

    # Wall posts at all wall grid intersections
    post_pts = set()
    for x in (-7.5, -1.5, 1.5, 4.5, 7.5):
        for y in (-4.5, -1.5, 1.5, 4.5):
            post_pts.add((x, y))
    for x in (-4.5,):
        post_pts.add((x, 4.5))
        post_pts.add((x, -4.5))
    for px, py in post_pts:
        import_glb_at(p_wp, (px, py, 0.0))

    # 3) Hull perimeter (North edge, West edge, NW outer corner, SW outer corner, NE outer corner!)
    for c in range(5):
        xc = -6.0 + c * 3.0
        import_glb_at(p_he, (xc, 4.5, 0.0), 0.0)       # North hull edge
        import_glb_at(p_he, (xc, -4.5, 0.0), 180.0)    # South hull edge
    for r in range(3):
        yc = 3.0 - r * 3.0
        import_glb_at(p_he, (-7.5, yc, 0.0), 90.0)     # West hull edge
        import_glb_at(p_he, (7.5, yc, 0.0), -90.0)     # East hull edge
    # Outer corners (NW = 0°, SW = 90°, SE = 180°, NE = -90°)
    import_glb_at(p_ho, (-7.5, 4.5, 0.0), 0.0)
    import_glb_at(p_ho, (-7.5, -4.5, 0.0), 90.0)
    import_glb_at(p_ho, (7.5, -4.5, 0.0), 180.0)
    import_glb_at(p_ho, (7.5, 4.5, 0.0), -90.0)

    # 4) Modules & Console & Characters!
    import_glb_at(p_react, (-4.5, 0.0, 0.0))        # Main Reactor (2x3)
    import_glb_at(p_caf, (0.0, 1.5, 0.0))           # Cafeteria (1x2)
    import_glb_at(p_qtr, (0.0, -3.0, 0.0))          # Crew Quarters (1x1)
    import_glb_at(p_ai, (2.15, 0.85, 0.0))          # AI Console in (3,1) TL corner
    import_glb_at(p_hero, (3.0, 0.0, 0.0), 0.0)     # Heroine in corridor (3,1)
    import_glb_at(p_crew, (3.0, 3.0, 0.0), -90.0)   # Crew on elevator (3,0)
    import_glb_at(p_crew, (0.0, 0.0, 0.0), 0.0)     # Crew in cafeteria walkway

    # 5) Lighting
    add_light("KeySun", 'SUN', (6, -6, 14), 2.5, "fff0d8", rot_euler=(math.radians(22), math.radians(-16), math.radians(14)))
    add_light("DeckFill", 'AREA', (0.0, 0.0, 6.0), 320.0, "ffe6c4", size=9.0)
    add_light("ReactorGlow1", 'POINT', (-4.5, 1.5, 1.4), 90.0, "ff9a3c")
    add_light("ReactorGlow2", 'POINT', (-4.5, -1.5, 1.4), 90.0, "ff9a3c")
    add_light("ElevGlow", 'POINT', (4.5, 3.0, 1.2), 55.0, "6fe0ea")

    # Exact 34° vertical FOV, 82° pitch down, covering full 5x3 deck + hull (~11.8m vertical span)
    set_spec_camera(target=(0.0, 0.0, 0.0), vspan=11.8, pitch_deg=82.0)
    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_batch1.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_batch1.png")


def main():
    # Batch 1 Shell
    build_zone_floor("floor_middle", "zone_middle")
    build_zone_floor("floor_outer", "zone_outer")
    build_elevator()
    build_console_ai()
    build_sealed_rooms()
    build_hull_pieces()
    # Modules (refined morale_bay + 3 new Batch 1 modules)
    build_mod_morale_bay()
    build_mod_main_reactor()
    build_mod_crew_quarters()
    build_mod_cafeteria()
    # Characters (refined heroine + new generic crew)
    build_character(is_heroine=True)
    build_character(is_heroine=False)
    # Review renders
    render_sample_heroine()
    render_sample_room()
    render_sample_batch1()
    print("\nBatch 1 3D build & renders complete!")


if __name__ == "__main__":
    main()
