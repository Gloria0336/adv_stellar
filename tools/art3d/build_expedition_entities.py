#!/usr/bin/env python3
"""
Blender 5.3 Builder for Expedition Batch 1 Props, Pickups, Weapons, Creatures,
AND updated chr_heroine.glb (+5 animations: run, melee, shoot, hurt, down + hand_r socket!).

Builds:
  - props/evac_pod.glb, evac_beacon.glb, descent.glb, awakening.glb
  - props/wpn_blade.glb, wpn_blaster.glb
  - pickups/pick_bio.glb, pick_food.glb
  - creatures/cre_ambusher.glb (5 anims), cre_symbiont.glb (3 anims)
  - game/assets/ship3d/characters/chr_heroine.glb (exact mesh + idle/walk + 5 new anims + hand_r!)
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

import common3d as c3d
from common3d import (
    REPO_ROOT, CHAR_DIR, clear_scene, set_flat, add_box, add_prism, add_icosphere,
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
PROPS_DIR = os.path.join(EXP_ROOT, "props")
PICKUPS_DIR = os.path.join(EXP_ROOT, "pickups")
CREATURES_DIR = os.path.join(EXP_ROOT, "creatures")
for d in (PROPS_DIR, PICKUPS_DIR, CREATURES_DIR):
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
# 1. Props: evac_pod, evac_beacon, descent, awakening (all <= 3000 tris)
# =============================================================================
def build_evac_pod():
    """Mother Evac Point: 3.0m diameter pad (glow_green rim) + compact evac shuttle at rear (+Y Blender / -Z glTF)."""
    clear_scene()
    parts = []
    # Landing pad: diameter 3.0m (radius 1.5m), low beveled octagonal deck
    parts.append(add_prism("pad_base", 1.50, 0.14, 12, (0.0, 0.0, 0.07), "dark", bevel=0.03))
    parts.append(add_prism("pad_glow", 1.42, 0.04, 12, (0.0, 0.0, 0.14), "glow_green", bevel=0.0))
    parts.append(add_prism("pad_deck", 1.28, 0.06, 12, (0.0, 0.0, 0.15), "darkest", bevel=0.01))
    # Subtle brass landing markings on deck
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        parts.append(add_box("mark", (0.28, 0.10, 0.02), (math.cos(a) * 0.85, math.sin(a) * 0.85, 0.18), "brass", bevel=0.0, rot_euler=(0, 0, a)))

    # Compact Evac Shuttlecraft parked at rear (+Y = +1.35, facing -Y front!)
    sy = 1.40
    parts.append(add_box("sh_hull", (1.42, 1.55, 0.72), (0.0, sy, 0.62), "cream", bevel=0.10))
    parts.append(add_box("sh_top", (1.02, 1.20, 0.28), (0.0, sy + 0.06, 1.06), "hull", bevel=0.07))
    # Front cockpit canopy facing -Y
    parts.append(add_box("sh_cockpit", (0.94, 0.42, 0.36), (0.0, sy - 0.62, 0.78), "glass", bevel=0.05, rot_euler=(math.radians(-24), 0, 0)))
    # Orange nose trim & side engine pods
    parts.append(add_box("sh_nose", (1.16, 0.26, 0.22), (0.0, sy - 0.76, 0.44), "orange", bevel=0.04))
    for sx in (-0.88, 0.88):
        parts.append(add_box("sh_eng", (0.42, 1.02, 0.42), (sx, sy + 0.14, 0.56), "hull", bevel=0.06))
        parts.append(add_prism("sh_thr", 0.14, 0.12, 8, (sx, sy + 0.68, 0.56), "glow_green", bevel=0.01, rot_euler=(math.radians(90), 0, 0)))
        # Landing skids
        parts.append(add_box("sh_skid", (0.14, 1.10, 0.12), (sx * 0.78, sy, 0.06), "dark", bevel=0.02))
        parts.append(add_box("sh_strut", (0.10, 0.14, 0.24), (sx * 0.78, sy - 0.32, 0.20), "brass", bevel=0.01))
        parts.append(add_box("sh_strut2", (0.10, 0.14, 0.24), (sx * 0.78, sy + 0.32, 0.20), "brass", bevel=0.01))

    join_objects(parts, "evac_pod")
    export_glb(os.path.join(PROPS_DIR, "evac_pod.glb"))


def build_evac_beacon():
    """Evac Beacon: height 1.6m pillar with EXPOSED glow_green crystal on very top + glow_green ring at base!"""
    clear_scene()
    parts = [
        # Base with bright glow_green perimeter ring visible from 55° top-down!
        add_prism("bc_base", 0.50, 0.12, 8, (0.0, 0.0, 0.06), "dark", bevel=0.02),
        add_prism("bc_base_glow", 0.46, 0.05, 8, (0.0, 0.0, 0.135), "glow_green", bevel=0.0),
        add_prism("bc_ring", 0.36, 0.12, 8, (0.0, 0.0, 0.20), "brass", bevel=0.02),
        add_tapered_prism("bc_col", 0.28, 0.22, 0.88, 8, (0.0, 0.0, 0.70), "cream"),
        add_prism("bc_collar", 0.30, 0.10, 8, (0.0, 0.0, 1.16), "hull", bevel=0.02),
        # Exposed bright glow_green emitter dome & spire at VERY TOP (NO dark cap covering it! Z up to 1.60m)
        add_prism("bc_glow_body", 0.25, 0.28, 8, (0.0, 0.0, 1.35), "glow_green", bevel=0.03),
        add_tapered_prism("bc_glow_top", 0.22, 0.09, 0.12, 8, (0.0, 0.0, 1.54), "glow_green"),
    ]
    for i in range(4):
        a = math.radians(i * 90 + 45)
        parts.append(add_box(f"bc_fin_{i}", (0.12, 0.06, 0.68), (math.cos(a) * 0.26, math.sin(a) * 0.26, 0.68), "orange", bevel=0.015, rot_euler=(0, 0, a)))
    join_objects(parts, "evac_beacon")
    export_glb(os.path.join(PROPS_DIR, "evac_beacon.glb"))


def build_descent():
    """Descent entrance to deeper layer: diameter 2.8m pit framed by roots/rocks & glow_purple rim."""
    clear_scene()
    parts = [
        # Outer rocky rim (diameter 2.80m -> radius 1.40m)
        add_prism("ds_outer", 1.40, 0.14, 12, (0.0, 0.0, 0.07), "rock", bevel=0.03),
        # Glowing purple fissure rim
        add_prism("ds_glow", 1.18, 0.06, 12, (0.0, 0.0, 0.13), "glow_purple", bevel=0.0),
        # Deep dark chasm interior
        add_prism("ds_pit", 1.02, 0.08, 12, (0.0, 0.0, 0.135), "darkest", bevel=0.0),
    ]
    # Gnarled roots & rock teeth gripping the chasm rim (all inside radius 1.40m!)
    for i in range(6):
        a = math.radians(i * 60 + 18)
        m = "bark" if i % 2 == 0 else "rock_light"
        parts.append(add_box(f"ds_rim_{i}", (0.42, 0.28, 0.32), (math.cos(a) * 1.16, math.sin(a) * 1.16, 0.20), m, bevel=0.05, rot_euler=(0, math.radians(15), a)))
    # 3 small purple energy crystals along edge
    for a_deg in (45, 165, 285):
        a = math.radians(a_deg)
        parts.append(add_tapered_prism("ds_cry", 0.10, 0.02, 0.34, 5, (math.cos(a) * 1.10, math.sin(a) * 1.10, 0.28), "glow_purple", rot_euler=(math.radians(12), 0, a)))

    join_objects(parts, "descent")
    export_glb(os.path.join(PROPS_DIR, "descent.glb"))


def build_awakening():
    """Alien stone pedestal with glow_purple crystal & geometric rings, height 1.4m."""
    clear_scene()
    parts = [
        add_prism("aw_step1", 0.90, 0.14, 6, (0.0, 0.0, 0.07), "dark", bevel=0.03),
        add_prism("aw_step2", 0.68, 0.16, 6, (0.0, 0.0, 0.21), "rock", bevel=0.03),
        add_tapered_prism("aw_ped", 0.44, 0.34, 0.62, 6, (0.0, 0.0, 0.58), "rock_light"),
        # Purple glowing inlay band around pedestal
        add_prism("aw_band", 0.40, 0.08, 6, (0.0, 0.0, 0.72), "glow_purple", bevel=0.01),
        # Floating/mounted alien crystal spire at top (reaches Z = 1.40m!)
        add_tapered_prism("aw_cry_lo", 0.04, 0.22, 0.22, 6, (0.0, 0.0, 1.04), "glow_purple"),
        add_tapered_prism("aw_cry_hi", 0.22, 0.03, 0.25, 6, (0.0, 0.0, 1.275), "glow_purple"),
    ]
    # 3 angled alien stone prongs framing the crystal
    for i in range(3):
        a = math.radians(i * 120 + 30)
        parts.append(add_box(f"aw_pr_{i}", (0.14, 0.14, 0.56), (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.94), "dark", bevel=0.025, rot_euler=(0, math.radians(-16), a)))
    join_objects(parts, "awakening")
    export_glb(os.path.join(PROPS_DIR, "awakening.glb"))


# =============================================================================
# 2. Weapons: wpn_blade.glb & wpn_blaster.glb (grip center at origin, front -> -Y Blender / +Z glTF)
# =============================================================================
def build_weapons():
    # --- wpn_blade.glb ---
    clear_scene()
    parts = [
        # Grip centered at (0,0,0)
        add_prism("bl_grip", 0.035, 0.20, 6, (0.0, 0.0, 0.0), "dark", bevel=0.008, rot_euler=(math.radians(90), 0, 0)),
        # Brass crossguard just ahead of grip (-Y)
        add_box("bl_guard", (0.14, 0.06, 0.09), (0.0, -0.11, 0.0), "brass", bevel=0.012),
        # Glowing cyan energy blade extending forward toward -Y (+Z glTF)
        add_box("bl_edge", (0.045, 0.52, 0.09), (0.0, -0.39, 0.0), "glow_cyan", bevel=0.014),
        add_tapered_prism("bl_tip", 0.045, 0.008, 0.12, 4, (0.0, -0.70, 0.0), "glow_cyan", rot_euler=(math.radians(-90), 0, 0)),
    ]
    join_objects(parts, "wpn_blade")
    export_glb(os.path.join(PROPS_DIR, "wpn_blade.glb"))

    # --- wpn_blaster.glb ---
    clear_scene()
    parts = [
        # Pistol grip centered at (0, 0, 0)
        add_box("gn_grip", (0.06, 0.09, 0.16), (0.0, 0.0, -0.02), "dark", bevel=0.012, rot_euler=(math.radians(-15), 0, 0)),
        # Receiver body & barrel pointing forward (-Y -> +Z glTF)
        add_box("gn_body", (0.085, 0.34, 0.11), (0.0, -0.12, 0.08), "hull", bevel=0.015),
        add_box("gn_shroud", (0.095, 0.24, 0.075), (0.0, -0.18, 0.10), "cream", bevel=0.012),
        add_box("gn_trim", (0.098, 0.09, 0.05), (0.0, -0.06, 0.12), "orange", bevel=0.008),
        # Glowing cyan muzzle barrel
        add_prism("gn_muz", 0.035, 0.10, 6, (0.0, -0.33, 0.085), "glow_cyan", bevel=0.006, rot_euler=(math.radians(90), 0, 0)),
    ]
    join_objects(parts, "wpn_blaster")
    export_glb(os.path.join(PROPS_DIR, "wpn_blaster.glb"))


# =============================================================================
# 3. Batch 1 Pickups: pick_bio (glow_green pod) & pick_food (glow_warm fruit cluster)
#    0.4-0.5m sq, 0.3-0.5m tall, <=300 tris, distinct silhouettes from pick_alloy!
# =============================================================================
def build_pickups():
    # --- pick_bio.glb: Organic bioluminescent spore sac / pod ---
    clear_scene()
    parts = [
        add_prism("bio_base", 0.21, 0.10, 7, (0.0, 0.0, 0.05), "leaf_dark", bevel=0.02),
        # Bulbous glowing green bio-specimen core
        add_icosphere("bio_sac", 0.18, (0.0, 0.0, 0.24), "glow_green", subdiv=1, scale=(1.0, 1.0, 1.12)),
        # 3 dark organic calyx petals hugging the sac
        add_box("bio_p1", (0.10, 0.06, 0.20), (0.16, 0.0, 0.16), "dark", bevel=0.015, rot_euler=(0, math.radians(-18), 0)),
        add_box("bio_p2", (0.10, 0.06, 0.20), (-0.11, 0.13, 0.16), "dark", bevel=0.015, rot_euler=(0, math.radians(-18), math.radians(120))),
        add_box("bio_p3", (0.10, 0.06, 0.20), (-0.11, -0.13, 0.16), "dark", bevel=0.015, rot_euler=(0, math.radians(-18), math.radians(240))),
    ]
    obj = join_objects(parts, "pick_bio")
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= min_z
    obj.data.update()
    export_glb(os.path.join(PICKUPS_DIR, "pick_bio.glb"))

    # --- pick_food.glb: Plump clustered jungle fruit / ration bulbs (glow_warm) ---
    clear_scene()
    parts = [
        add_prism("fd_leaf", 0.22, 0.06, 6, (0.0, 0.0, 0.03), "plant", bevel=0.01),
        # Trio of plump rounded warm-glowing jungle fruit bulbs!
        add_icosphere("fd_b1", 0.13, (-0.09, -0.06, 0.16), "glow_warm", subdiv=1, scale=(1.0, 1.0, 0.92)),
        add_icosphere("fd_b2", 0.13, (0.10, -0.05, 0.17), "orange", subdiv=1, scale=(1.0, 1.0, 0.95)),
        add_icosphere("fd_b3", 0.14, (0.0, 0.09, 0.22), "glow_warm", subdiv=1, scale=(1.0, 1.0, 1.02)),
        # Small bark stem on top
        add_prism("fd_stem", 0.035, 0.08, 5, (0.0, 0.09, 0.36), "bark", bevel=0.008),
    ]
    obj = join_objects(parts, "pick_food")
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= min_z
    obj.data.update()
    export_glb(os.path.join(PICKUPS_DIR, "pick_food.glb"))


# =============================================================================
# 4. Creatures: cre_ambusher (squat armored shell beast) & cre_symbiont (upright friendly plant-folk)
# =============================================================================
def build_cre_ambusher():
    """Squat, wide armored ambusher beast with broad leaf/rock carapace shell. 5 anims: idle/walk/run/attack/down."""
    clear_scene()
    bpy.context.scene.render.fps = 24

    arm_data = bpy.data.armatures.new("AmbusherRig")
    arm_obj = bpy.data.objects.new("AmbusherRig", arm_data)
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

    b_root = make_bone("Root", (0, 0, 0.0), (0, 0, 0.18))
    b_body = make_bone("Body", (0, 0.0, 0.30), (0, -0.30, 0.30), b_root)
    b_head = make_bone("Head", (0, -0.36, 0.28), (0, -0.60, 0.26), b_body)
    b_fl = make_bone("Leg_FL", (-0.34, -0.24, 0.24), (-0.34, -0.24, 0.0), b_body)
    b_fr = make_bone("Leg_FR", (0.34, -0.24, 0.24), (0.34, -0.24, 0.0), b_body)
    b_bl = make_bone("Leg_BL", (-0.34, 0.24, 0.24), (-0.34, 0.24, 0.0), b_body)
    b_br = make_bone("Leg_BR", (0.34, 0.24, 0.24), (0.34, 0.24, 0.0), b_body)
    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_vg(mesh_obj, bone_name):
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    body_meshes = []

    # Wide squat body + irregular mossy-rock boulder carapace (6-7 varied rock chunks + moss, NOT a boxy car!)
    bp = [
        add_box("amb_under", (0.68, 0.80, 0.22), (0.0, 0.04, 0.24), "beast", bevel=0.05),
        # 6 irregular angled rock chunks forming an organic mossy boulder mound on its back!
        add_box("amb_rk1", (0.48, 0.50, 0.34), (-0.06, 0.04, 0.48), "rock", bevel=0.09, rot_euler=(math.radians(8), math.radians(-10), math.radians(16))),
        add_box("amb_rk2", (0.40, 0.42, 0.28), (0.18, -0.10, 0.42), "rock_light", bevel=0.08, rot_euler=(math.radians(-6), math.radians(12), math.radians(-22))),
        add_box("amb_rk3", (0.42, 0.40, 0.26), (-0.18, 0.16, 0.40), "rock", bevel=0.08, rot_euler=(math.radians(10), math.radians(-8), math.radians(28))),
        add_box("amb_rk4", (0.38, 0.38, 0.24), (0.14, 0.26, 0.38), "rock", bevel=0.07, rot_euler=(math.radians(-10), math.radians(8), math.radians(14))),
        add_box("amb_rk5", (0.34, 0.34, 0.22), (-0.20, -0.16, 0.37), "rock_light", bevel=0.07, rot_euler=(math.radians(6), math.radians(-12), math.radians(-18))),
        add_box("amb_rk6", (0.30, 0.30, 0.18), (0.04, 0.10, 0.62), "rock_light", bevel=0.06, rot_euler=(math.radians(-8), math.radians(6), math.radians(35))),
        # Organic moss tufts clinging between the shell rocks
        add_icosphere("amb_ms1", 0.15, (-0.16, -0.02, 0.54), "leaf_dark", subdiv=1, scale=(1.1, 0.9, 0.65)),
        add_icosphere("amb_ms2", 0.14, (0.18, 0.12, 0.50), "plant", subdiv=1, scale=(1.0, 1.1, 0.60)),
        add_icosphere("amb_ms3", 0.12, (-0.02, 0.32, 0.44), "leaf_dark", subdiv=1, scale=(1.1, 0.9, 0.65)),
    ]
    body_meshes.append(assign_vg(join_objects(bp, "Amb_Body"), "Body"))

    # Blunt armored horned head + wide crushing mandibles (-Y front)
    hp = [
        add_box("amb_head", (0.42, 0.28, 0.22), (0.0, -0.44, 0.28), "beast", bevel=0.05),
        add_box("amb_brow", (0.44, 0.18, 0.08), (0.0, -0.42, 0.40), "beast_dark", bevel=0.02),
        # Wide yellow eyes + heavy mandibles
        add_box("amb_el", (0.08, 0.06, 0.055), (-0.15, -0.56, 0.32), "beast_eye", bevel=0.01),
        add_box("amb_er", (0.08, 0.06, 0.055), (0.15, -0.56, 0.32), "beast_eye", bevel=0.01),
        add_box("amb_ml", (0.09, 0.18, 0.08), (-0.14, -0.60, 0.21), "beast_dark", bevel=0.02, rot_euler=(0, 0, math.radians(-18))),
        add_box("amb_mr", (0.09, 0.18, 0.08), (0.14, -0.60, 0.21), "beast_dark", bevel=0.02, rot_euler=(0, 0, math.radians(18))),
    ]
    body_meshes.append(assign_vg(join_objects(hp, "Amb_Head"), "Head"))

    # 4 stubby thick armored legs
    for bname, lx, ly in [("Leg_FL", -0.35, -0.24), ("Leg_FR", 0.35, -0.24), ("Leg_BL", -0.35, 0.28), ("Leg_BR", 0.35, 0.28)]:
        lp = [
            add_box(f"{bname}_u", (0.16, 0.18, 0.22), (lx, ly, 0.15), "beast_dark", bevel=0.03),
            add_box(f"{bname}_p", (0.18, 0.20, 0.08), (lx, ly - 0.02, 0.04), "beast_dark", bevel=0.02),
        ]
        body_meshes.append(assign_vg(join_objects(lp, f"Amb_{bname}"), bname))

    mesh_obj = join_objects(body_meshes, "cre_ambusher")
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj

    # 5 Animations: idle, walk, run, attack, down
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)

    def key_all(f):
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_euler", frame=f)

    def push(name, act):
        t = arm_obj.animation_data.nla_tracks.new()
        t.name = name
        t.strips.new(name, 1, act)

    arm_obj.animation_data_create()

    # idle (hunkered low breathing)
    a = bpy.data.actions.new("idle")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (11, 0.25), (21, 0.5), (31, 0.75), (41, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].location = (0, 0, 0.015 * s)
        arm_obj.pose.bones["Head"].rotation_euler = (0, 0, math.radians(5 * s))
        key_all(f)
    push("idle", a)

    # walk (heavy lumbering crawl)
    a = bpy.data.actions.new("walk")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (6, 0.25), (11, 0.5), (16, 0.75), (21, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].rotation_euler = (0, math.radians(4 * s), 0)
        arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(22 * s), 0, 0)
        arm_obj.pose.bones["Leg_BR"].rotation_euler = (math.radians(22 * s), 0, 0)
        arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(-22 * s), 0, 0)
        arm_obj.pose.bones["Leg_BL"].rotation_euler = (math.radians(-22 * s), 0, 0)
        key_all(f)
    push("walk", a)

    # run (charging scuttle)
    a = bpy.data.actions.new("run")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (4, 0.25), (7, 0.5), (10, 0.75), (13, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].location = (0, 0, 0.03 * abs(s))
        arm_obj.pose.bones["Leg_FL"].rotation_euler = (math.radians(30 * s), 0, 0)
        arm_obj.pose.bones["Leg_BR"].rotation_euler = (math.radians(30 * s), 0, 0)
        arm_obj.pose.bones["Leg_FR"].rotation_euler = (math.radians(-30 * s), 0, 0)
        arm_obj.pose.bones["Leg_BL"].rotation_euler = (math.radians(-30 * s), 0, 0)
        key_all(f)
    push("run", a)

    # attack (shell pop-up ambush slam!)
    a = bpy.data.actions.new("attack")
    arm_obj.animation_data.action = a
    reset_pose(); key_all(1)
    reset_pose(); arm_obj.pose.bones["Body"].location = (0, 0.08, -0.06); key_all(5)
    reset_pose(); arm_obj.pose.bones["Body"].location = (0, -0.22, 0.06); arm_obj.pose.bones["Head"].location = (0, -0.08, 0); key_all(9)
    reset_pose(); key_all(14)
    push("attack", a)

    # down (flipped/collapsed)
    a = bpy.data.actions.new("down")
    arm_obj.animation_data.action = a
    reset_pose(); key_all(1)
    reset_pose(); arm_obj.pose.bones["Body"].location = (0, 0, 0.08); arm_obj.pose.bones["Body"].rotation_euler = (0, math.radians(85), 0); key_all(7)
    reset_pose(); arm_obj.pose.bones["Body"].location = (0, 0, 0.14); arm_obj.pose.bones["Body"].rotation_euler = (0, math.radians(170), 0); key_all(15)
    push("down", a)

    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')
    export_glb(os.path.join(CREATURES_DIR, "cre_ambusher.glb"), has_anim=True)


def build_cre_symbiont():
    """Upright, gentle bipedal plant-symbiotic creature (completely different silhouette from beasts!). 3 anims: idle/walk/run."""
    clear_scene()
    bpy.context.scene.render.fps = 24

    arm_data = bpy.data.armatures.new("SymbiontRig")
    arm_obj = bpy.data.objects.new("SymbiontRig", arm_data)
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
    b_body = make_bone("Body", (0, 0, 0.34), (0, 0, 0.74), b_root)
    b_head = make_bone("Head", (0, 0, 0.74), (0, 0, 1.16), b_body)
    b_al = make_bone("Arm_L", (-0.24, 0, 0.66), (-0.24, 0, 0.38), b_body)
    b_ar = make_bone("Arm_R", (0.24, 0, 0.66), (0.24, 0, 0.38), b_body)
    b_ll = make_bone("Leg_L", (-0.11, 0, 0.34), (-0.11, 0, 0.0), b_root)
    b_lr = make_bone("Leg_R", (0.11, 0, 0.34), (0.11, 0, 0.0), b_root)
    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_vg(mesh_obj, bone_name):
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    body_meshes = []

    # Upright pear-shaped gentle body + leafy shoulder cape!
    bp = [
        add_tapered_prism("sy_torso", 0.24, 0.18, 0.44, 8, (0.0, 0.0, 0.54), "symbiont"),
        add_prism("sy_collar", 0.25, 0.08, 8, (0.0, 0.0, 0.72), "leaf_dark", bevel=0.02),
        # Small friendly leaf mantle on shoulders
        add_box("sy_lf1", (0.16, 0.20, 0.06), (-0.22, 0.02, 0.72), "plant", bevel=0.02, rot_euler=(0, math.radians(18), 0)),
        add_box("sy_lf2", (0.16, 0.20, 0.06), (0.22, 0.02, 0.72), "plant", bevel=0.02, rot_euler=(0, math.radians(-18), 0)),
    ]
    body_meshes.append(assign_vg(join_objects(bp, "Sym_Body"), "Body"))

    # Rounded friendly head + tall leafy sprout crown on top (unmistakable upright plant-folk silhouette!)
    hp = [
        add_icosphere("sy_head", 0.20, (0.0, 0.0, 0.90), "symbiont", subdiv=1, scale=(1.05, 0.98, 1.0)),
        # Gentle dark eyes facing -Y
        add_box("sy_el", (0.045, 0.03, 0.055), (-0.075, -0.18, 0.91), "darkest", bevel=0.01),
        add_box("sy_er", (0.045, 0.03, 0.055), (0.075, -0.18, 0.91), "darkest", bevel=0.01),
        # Symbiotic leafy crown + sprouting bud on top of head (height ~1.28m)
        add_prism("sy_stem", 0.04, 0.16, 6, (0.0, 0.0, 1.12), "bark", bevel=0.008),
        add_box("sy_leaf_l", (0.22, 0.12, 0.05), (-0.12, 0.0, 1.18), "plant", bevel=0.018, rot_euler=(0, math.radians(-22), math.radians(15))),
        add_box("sy_leaf_r", (0.22, 0.12, 0.05), (0.12, 0.0, 1.18), "plant", bevel=0.018, rot_euler=(0, math.radians(22), math.radians(-15))),
        add_icosphere("sy_bud", 0.08, (0.0, 0.0, 1.24), "cream", subdiv=1),
    ]
    body_meshes.append(assign_vg(join_objects(hp, "Sym_Head"), "Head"))

    # Gentle arms & stubby bipedal legs
    for bname, sx in [("Arm_L", -0.25), ("Arm_R", 0.25)]:
        ap = [add_tapered_prism(f"sy_{bname}", 0.055, 0.07, 0.28, 6, (sx, -0.02, 0.52), "symbiont_dark")]
        body_meshes.append(assign_vg(join_objects(ap, f"Sym_{bname}"), bname))
    for bname, sx in [("Leg_L", -0.11), ("Leg_R", 0.11)]:
        lp = [
            add_tapered_prism(f"sy_{bname}", 0.075, 0.085, 0.30, 6, (sx, 0.0, 0.19), "symbiont_dark"),
            add_box(f"sy_ft_{bname}", (0.11, 0.15, 0.07), (sx, -0.02, 0.035), "symbiont_dark", bevel=0.02),
        ]
        body_meshes.append(assign_vg(join_objects(lp, f"Sym_{bname}"), bname))

    mesh_obj = join_objects(body_meshes, "cre_symbiont")
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj

    # 3 Animations: idle, walk, run
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)

    def key_all(f):
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_euler", frame=f)

    def push(name, act):
        t = arm_obj.animation_data.nla_tracks.new()
        t.name = name
        t.strips.new(name, 1, act)

    arm_obj.animation_data_create()

    a = bpy.data.actions.new("idle")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (13, 0.25), (25, 0.5), (37, 0.75), (49, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].location = (0, 0.02 * s, 0)
        arm_obj.pose.bones["Head"].rotation_euler = (0, 0, math.radians(6 * s))
        arm_obj.pose.bones["Arm_L"].rotation_euler = (0, 0, math.radians(-5 * s))
        arm_obj.pose.bones["Arm_R"].rotation_euler = (0, 0, math.radians(5 * s))
        key_all(f)
    push("idle", a)

    a = bpy.data.actions.new("walk")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (5, 0.25), (9, 0.5), (13, 0.75), (17, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].location = (0, 0.025 * abs(s), 0)
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(24 * s), 0, 0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-24 * s), 0, 0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-18 * s), 0, 0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(18 * s), 0, 0)
        key_all(f)
    push("walk", a)

    a = bpy.data.actions.new("run")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (4, 0.25), (7, 0.5), (10, 0.75), (13, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Body"].location = (0, 0.04 * abs(s), 0)
        arm_obj.pose.bones["Body"].rotation_euler = (math.radians(10), 0, 0)
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(36 * s), 0, 0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-36 * s), 0, 0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-30 * s), 0, 0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(30 * s), 0, 0)
        key_all(f)
    push("run", a)

    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')
    export_glb(os.path.join(CREATURES_DIR, "cre_symbiont.glb"), has_anim=True)


# =============================================================================
# 5. Update chr_heroine.glb: EXACT same appearance + idle/walk,
#    ADD `hand_r` attachment bone + 5 new animations: run, melee, shoot, hurt, down!
# =============================================================================
def update_chr_heroine():
    clear_scene()
    bpy.context.scene.render.fps = 24
    out_file = os.path.join(CHAR_DIR, "chr_heroine.glb")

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
    b_arm_l = make_bone("Arm_L", (-0.21, 0, 0.60), (-0.21, 0, 0.36), b_torso)
    b_arm_r = make_bone("Arm_R", (0.21, 0, 0.60), (0.21, 0, 0.36), b_torso)
    # Right-hand weapon attachment socket `hand_r` (child of Arm_R):
    # Rotate 180° around its own Y axis vs previous (roll=pi) so when Arm_R raises forward in `shoot`,
    # hand_r +Z points strictly FORWARD (+Z glTF / -Y Blender) and +Y points strictly UP (+Y glTF / +Z Blender)!
    b_hand_r = make_bone("hand_r", (0.215, -0.02, 0.36), (0.215, -0.14, 0.36), b_arm_r)
    b_hand_r.roll = math.pi
    b_leg_l = make_bone("Leg_L", (-0.085, 0, 0.34), (-0.085, 0, 0.0), b_root)
    b_leg_r = make_bone("Leg_R", (0.085, 0, 0.34), (0.085, 0, 0.0), b_root)
    bpy.ops.object.mode_set(mode='OBJECT')

    def assign_vg(mesh_obj, bone_name):
        vg = mesh_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in mesh_obj.data.vertices], 1.0, 'REPLACE')
        return mesh_obj

    # EXACT same Heroine geometry as Batch 1!
    body_meshes = []
    head_parts = [
        add_box("face_core", (0.28, 0.27, 0.31), (0.0, -0.01, 0.84), "skin", bevel=0.06),
        add_box("eye_l", (0.042, 0.03, 0.062), (-0.062, -0.142, 0.83), "darkest", bevel=0.008),
        add_box("eye_r", (0.042, 0.03, 0.062), (0.062, -0.142, 0.83), "darkest", bevel=0.008),
        add_prism("neck", 0.05, 0.08, 8, (0.0, 0.0, 0.67), "skin", bevel=0.01),
        add_box("hair_crown", (0.33, 0.30, 0.11), (0.0, 0.015, 0.995), "hair_brown", bevel=0.04),
        add_box("hair_sweep", (0.19, 0.27, 0.05), (-0.055, -0.01, 1.045), "hair_brown", bevel=0.02),
        add_box("hair_back", (0.33, 0.13, 0.30), (0.0, 0.105, 0.845), "hair_brown", bevel=0.04),
        add_box("hair_sl", (0.07, 0.22, 0.28), (-0.135, 0.02, 0.83), "hair_brown", bevel=0.025),
        add_box("hair_sr", (0.07, 0.22, 0.28), (0.135, 0.02, 0.83), "hair_brown", bevel=0.025),
        add_box("bang_l", (0.17, 0.095, 0.075), (-0.06, -0.140, 0.945), "hair_brown", bevel=0.02),
        add_box("bang_r", (0.12, 0.085, 0.068), (0.075, -0.135, 0.948), "hair_brown", bevel=0.02),
    ]
    head_mesh = join_objects(head_parts, "Heroine_Head")
    for v in head_mesh.data.vertices:
        p = v.co - Vector((0.0, 0.0, 0.68))
        p.rotate(Euler((math.radians(-15.0), 0.0, 0.0), 'XYZ'))
        v.co = p + Vector((0.0, 0.0, 0.68))
    head_mesh.data.update()
    body_meshes.append(assign_vg(head_mesh, "Head"))

    torso_parts = [
        add_box("chest", (0.34, 0.23, 0.30), (0.0, 0.0, 0.50), "navy", bevel=0.04),
        add_box("chest_str", (0.35, 0.24, 0.048), (0.0, 0.0, 0.545), "orange", bevel=0.012),
        add_box("sh_ep_l", (0.055, 0.14, 0.032), (-0.155, 0.0, 0.648), "orange", bevel=0.01),
        add_box("sh_ep_r", (0.055, 0.14, 0.032), (0.155, 0.0, 0.648), "orange", bevel=0.01),
        add_box("belt", (0.35, 0.24, 0.055), (0.0, 0.0, 0.365), "dark", bevel=0.015),
        add_box("buckle", (0.065, 0.04, 0.048), (0.0, -0.115, 0.365), "brass", bevel=0.01),
    ]
    body_meshes.append(assign_vg(join_objects(torso_parts, "Heroine_Torso"), "Torso"))

    for side, sx, bname in [("L", -0.215, "Arm_L"), ("R", 0.215, "Arm_R")]:
        aparts = [
            add_box(f"sh_{side}", (0.105, 0.16, 0.095), (sx, 0.0, 0.605), "navy", bevel=0.025),
            add_box(f"slv_{side}", (0.095, 0.12, 0.17), (sx, 0.0, 0.485), "navy", bevel=0.025),
            add_box(f"hnd_{side}", (0.082, 0.088, 0.082), (sx, -0.01, 0.365), "skin", bevel=0.022),
        ]
        body_meshes.append(assign_vg(join_objects(aparts, f"Heroine_{bname}"), bname))

    for side, sx, bname in [("L", -0.085, "Leg_L"), ("R", 0.085, "Leg_R")]:
        lparts = [
            add_box(f"leg_{side}", (0.12, 0.14, 0.21), (sx, 0.0, 0.24), "navy", bevel=0.025),
            add_box(f"boot_{side}", (0.125, 0.18, 0.14), (sx, -0.02, 0.07), "dark", bevel=0.03),
        ]
        body_meshes.append(assign_vg(join_objects(lparts, f"Heroine_{bname}"), bname))

    char_mesh = join_objects(body_meshes, "chr_heroine")
    char_mesh.parent = arm_obj
    mod = char_mesh.modifiers.new(name="Armature", type='ARMATURE')
    mod.object = arm_obj

    # 7 Animations: idle, walk (preserved) + run, melee, shoot, hurt, down (new!)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'

    def reset_pose():
        for pb in arm_obj.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)

    def key_all(f):
        for pb in arm_obj.pose.bones:
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_euler", frame=f)

    def push(name, act):
        t = arm_obj.animation_data.nla_tracks.new()
        t.name = name
        t.strips.new(name, 1, act)

    arm_obj.animation_data_create()

    # 1. `idle` (loop, 2.0s = 48f)
    a = bpy.data.actions.new("idle")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (13, 0.25), (25, 0.5), (37, 0.75), (49, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        arm_obj.pose.bones["Torso"].location = (0, 0.018 * s, 0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(3 * s), 0, 0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (0, 0, math.radians(-3.5 * s))
        arm_obj.pose.bones["Arm_R"].rotation_euler = (0, 0, math.radians(3.5 * s))
        key_all(f)
    push("idle", a)

    # 2. `walk` (loop, 0.6s = 14f)
    a = bpy.data.actions.new("walk")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (4, 0.25), (8, 0.5), (11, 0.75), (15, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        bob = abs(math.cos(ph * 2 * math.pi)) * 0.025
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(28 * s), 0, 0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-28 * s), 0, 0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-24 * s), 0, 0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(24 * s), 0, 0)
        arm_obj.pose.bones["Torso"].location = (0, bob, 0)
        arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(4), math.radians(5 * s), 0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-3), math.radians(-3 * s), 0)
        key_all(f)
    push("walk", a)

    # 3. `run` (loop, 0.42s = 10f, energetic forward lean & wide stride!)
    a = bpy.data.actions.new("run")
    arm_obj.animation_data.action = a
    for f, ph in [(1, 0), (3, 0.25), (6, 0.5), (8, 0.75), (11, 1.0)]:
        reset_pose()
        s = math.sin(ph * 2 * math.pi)
        bob = abs(math.cos(ph * 2 * math.pi)) * 0.04
        arm_obj.pose.bones["Torso"].location = (0, bob, 0)
        arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(14), math.radians(8 * s), 0)
        arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-10), math.radians(-5 * s), 0)
        arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(42 * s), 0, 0)
        arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-42 * s), 0, 0)
        arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-44 * s), 0, 0)
        arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(44 * s), 0, 0)
        key_all(f)
    push("run", a)

    # 4. `melee` (one-shot, 0.42s = 10f, right-arm blade slash!)
    a = bpy.data.actions.new("melee")
    arm_obj.animation_data.action = a
    reset_pose(); key_all(1)
    # Wind-up right
    reset_pose()
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(6), math.radians(-26), 0)
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-115), 0, math.radians(28))
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(22), 0, math.radians(-15))
    key_all(4)
    # Slash forward across front!
    reset_pose()
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(12), math.radians(32), 0)
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-78), math.radians(-35), math.radians(-32))
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-25), 0, math.radians(-18))
    arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(18), 0, 0)
    arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(-18), 0, 0)
    key_all(7)
    reset_pose(); key_all(11)
    push("melee", a)

    # 5. `shoot` (one-shot, 0.38s = 9f, right-arm blaster aim + crisp recoil!)
    # Keeps hand_r glTF +Z strictly forward (within 10° of +Z) and +Y up (within 10° of +Y) across the whole shot.
    a = bpy.data.actions.new("shoot")
    arm_obj.animation_data.action = a
    reset_pose()
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(2), math.radians(-4), 0)
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-90), math.radians(-4), 0)
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-28), 0, math.radians(12))
    key_all(1)
    # Recoil kickback!
    reset_pose()
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(-3), math.radians(-6), 0)
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-96), math.radians(-6), 0)
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-20), 0, math.radians(15))
    key_all(4)
    # Return to aim
    reset_pose()
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(2), math.radians(-4), 0)
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-90), math.radians(-4), 0)
    key_all(10)
    push("shoot", a)

    # 6. `hurt` (one-shot, 0.38s = 9f, recoil flinch!)
    a = bpy.data.actions.new("hurt")
    arm_obj.animation_data.action = a
    reset_pose(); key_all(1)
    reset_pose()
    arm_obj.pose.bones["Torso"].location = (0, -0.04, 0.06)
    arm_obj.pose.bones["Torso"].rotation_euler = (math.radians(-22), math.radians(12), 0)
    arm_obj.pose.bones["Head"].rotation_euler = (math.radians(-16), 0, 0)
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-45), 0, math.radians(-28))
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-45), 0, math.radians(28))
    key_all(4)
    reset_pose(); key_all(10)
    push("hurt", a)

    # 7. `down` (one-shot, 0.58s = 14f, collapses and STAYS in downed pose!)
    a = bpy.data.actions.new("down")
    arm_obj.animation_data.action = a
    reset_pose(); key_all(1)
    reset_pose()
    arm_obj.pose.bones["Root"].location = (0, -0.05, 0.0)
    arm_obj.pose.bones["Root"].rotation_euler = (math.radians(-42), 0, 0)
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-30), 0, math.radians(-25))
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-30), 0, math.radians(25))
    key_all(7)
    # Final downed pose lying flat on back on ground
    reset_pose()
    arm_obj.pose.bones["Root"].location = (0, 0.14, 0.0)
    arm_obj.pose.bones["Root"].rotation_euler = (math.radians(-88), 0, 0)
    arm_obj.pose.bones["Head"].rotation_euler = (math.radians(12), 0, math.radians(18))
    arm_obj.pose.bones["Arm_L"].rotation_euler = (math.radians(-18), 0, math.radians(-38))
    arm_obj.pose.bones["Arm_R"].rotation_euler = (math.radians(-12), 0, math.radians(42))
    arm_obj.pose.bones["Leg_L"].rotation_euler = (math.radians(10), 0, math.radians(-12))
    arm_obj.pose.bones["Leg_R"].rotation_euler = (math.radians(6), 0, math.radians(14))
    key_all(15)
    push("down", a)

    arm_obj.animation_data.action = None
    reset_pose()
    bpy.ops.object.mode_set(mode='OBJECT')
    export_glb(out_file, has_anim=True)


def main():
    build_evac_pod()
    build_evac_beacon()
    build_descent()
    build_awakening()
    build_weapons()
    build_pickups()
    build_cre_ambusher()
    build_cre_symbiont()
    update_chr_heroine()
    print("Expedition Batch 1 props, weapons, pickups, creatures, and chr_heroine update complete (11 GLBs).")


if __name__ == "__main__":
    main()
