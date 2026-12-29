#!/usr/bin/env python3
"""
Blender 5.3 Renderer for the 3 Expedition Batch 1 Review Images (1280x720, 55° pitch, 34° FOV):
  1. docs/art3d/samples/sample_expedition_1.png        (Surface corner: evac_pod, evac_beacon, descent, cliffs, 3 pickups, 3 creatures, heroine)
  2. docs/art3d/samples/sample_expedition_1_deep.png   (Deep corner: ground_deep, tree_root, awakening, rocks, mud, ambusher, heroine)
  3. docs/art3d/samples/sample_expedition_heroine.png  (Heroine's 5 new actions: run, melee w/ wpn_blade, shoot w/ wpn_blaster, hurt, down)
"""

import math
import os
import sys
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from common3d import (
    REPO_ROOT, CHAR_DIR, SAMPLES_DIR,
    clear_scene, import_glb_at, setup_render, add_light,
)

EXP_ROOT = os.path.join(REPO_ROOT, "game", "assets", "expedition3d")
T_DIR = os.path.join(EXP_ROOT, "terrain")
P_DIR = os.path.join(EXP_ROOT, "props")
K_DIR = os.path.join(EXP_ROOT, "pickups")
C_DIR = os.path.join(EXP_ROOT, "creatures")


def set_exp_cam(target=(0.0, 0.0, 0.0), vspan=12.0, pitch_deg=55.0):
    cam_data = bpy.data.cameras.new("ExpCam")
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.lens_unit = 'FOV'
    cam_data.angle = math.radians(34.0)
    cam_obj = bpy.data.objects.new("ExpCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    dist = vspan / (2.0 * math.tan(math.radians(17.0)))
    pr = math.radians(pitch_deg)
    cam_obj.location = Vector((target[0], target[1] - dist * math.cos(pr), target[2] + dist * math.sin(pr)))
    cam_obj.rotation_euler = Euler((math.radians(90.0 - pitch_deg), 0.0, 0.0), 'XYZ')
    bpy.context.scene.camera = cam_obj
    return cam_obj


def render_surface():
    clear_scene()
    setup_render(1280, 720, samples=44, bg_hex="2a3626", bg_str=0.65)

    # 3x3 tiled ground_a + ground_b alternating (verifies seamless joining!)
    for ix, gx in enumerate((-6.0, 0.0, 6.0)):
        for iy, gy in enumerate((-6.0, 0.0, 6.0)):
            g = "ground_a.glb" if (ix + iy) % 2 == 0 else "ground_b.glb"
            import_glb_at(os.path.join(T_DIR, g), (gx, gy, 0.0))

    # Boundary cliffs along top (+Y=5.25), left (-X=-7.5), and bottom low cliff (-Y=-5.25)!
    import_glb_at(os.path.join(T_DIR, "cliff_corner.glb"), (-7.5, 5.25, 0.0), 0.0)
    for cx in (-5.25, -2.25, 0.75, 3.75, 6.75):
        import_glb_at(os.path.join(T_DIR, "cliff.glb"), (cx, 5.25, 0.0), 0.0)
    for cy in (3.0, 0.0, -3.0):
        import_glb_at(os.path.join(T_DIR, "cliff.glb"), (-7.5, cy, 0.0), 90.0)
    for cx in (-5.25, -2.25, 0.75, 3.75):
        import_glb_at(os.path.join(T_DIR, "cliff_low.glb"), (cx, -5.25, 0.0), 0.0)

    # Mother Evac Pod (top-left clearing) + Evac Beacon (top-right) + Descent Pit (bottom-right)!
    import_glb_at(os.path.join(P_DIR, "evac_pod.glb"), (-4.2, 2.2, 0.0), 0.0)
    import_glb_at(os.path.join(P_DIR, "evac_beacon.glb"), (5.2, 3.0, 0.0), 0.0)
    import_glb_at(os.path.join(P_DIR, "descent.glb"), (4.2, -2.2, 0.0), 0.0)

    # Trees (tree_a + tree_b), Rocks (rock_a/b/c), Shrubs (shrub_a/b), Mud bog (mud_a + mud_b connected!)
    for tx, ty, rot, fn in [
        (-0.8, 3.4, 20, "tree_a.glb"), (0.7, 3.4, 140, "tree_b.glb"),
        (2.2, 3.4, 260, "tree_a.glb"), (6.8, 0.6, 55, "tree_b.glb"),
    ]:
        import_glb_at(os.path.join(T_DIR, fn), (tx, ty, 0.0), rot)

    for rx, ry, rot, fn in [
        (-5.4, -1.5, 10, "rock_a.glb"), (-3.9, -1.5, 110, "rock_b.glb"), (-5.4, -3.0, 210, "rock_c.glb"),
    ]:
        import_glb_at(os.path.join(T_DIR, fn), (rx, ry, 0.0), rot)

    for sx, sy, rot, fn in [
        (-2.2, 1.4, 30, "shrub_a.glb"), (3.5, 2.2, 110, "shrub_b.glb"),
        (-2.6, -2.8, 220, "shrub_b.glb"), (1.8, -3.6, 70, "shrub_a.glb"),
    ]:
        import_glb_at(os.path.join(T_DIR, fn), (sx, sy, 0.0), rot)

    # Connected mud bog (1.5m spacing -> 1.7m mud tiles overlap smoothly into one bog!)
    import_glb_at(os.path.join(T_DIR, "mud_a.glb"), (-0.75, 0.75, 0.0), 0.0)
    import_glb_at(os.path.join(T_DIR, "mud_b.glb"), (0.75, 0.75, 0.0), 90.0)
    import_glb_at(os.path.join(T_DIR, "mud_a.glb"), (0.75, -0.75, 0.0), 180.0)

    # All 3 Pickups (alloy cyan, bio green, food warm)
    import_glb_at(os.path.join(K_DIR, "pick_alloy.glb"), (-2.2, -0.4, 0.0), 30.0)
    import_glb_at(os.path.join(K_DIR, "pick_bio.glb"), (0.0, -2.2, 0.0), 80.0)
    import_glb_at(os.path.join(K_DIR, "pick_food.glb"), (2.4, 1.4, 0.0), 160.0)

    # All 3 Creatures (pack hunter, armored ambusher, upright symbiont) + Heroine!
    import_glb_at(os.path.join(C_DIR, "cre_pack.glb"), (2.6, -0.4, 0.0), -75.0)
    import_glb_at(os.path.join(C_DIR, "cre_ambusher.glb"), (1.4, -3.0, 0.0), -40.0)
    import_glb_at(os.path.join(C_DIR, "cre_symbiont.glb"), (-1.4, 2.1, 0.0), 25.0)
    import_glb_at(os.path.join(CHAR_DIR, "chr_heroine.glb"), (-1.0, -1.2, 0.0), 15.0)

    add_light("JungleSun", 'SUN', (6, -6, 14), 2.9, "fff2d6", rot_euler=(math.radians(32), math.radians(-22), math.radians(18)))
    add_light("SkyFill", 'AREA', (0.0, 0.0, 8.0), 260.0, "c8e0ff", size=12.0)
    set_exp_cam(target=(0.0, 0.2, 0.0), vspan=12.2, pitch_deg=55.0)
    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_expedition_1.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_expedition_1.png")


def render_deep():
    clear_scene()
    setup_render(1280, 720, samples=44, bg_hex="1b241a", bg_str=0.55)

    for gx in (-6.0, 0.0, 6.0):
        for gy in (-6.0, 0.0, 6.0):
            import_glb_at(os.path.join(T_DIR, "ground_deep.glb"), (gx, gy, 0.0))

    # Awakening alien stone pedestal at center-top!
    import_glb_at(os.path.join(P_DIR, "awakening.glb"), (0.0, 1.5, 0.0), 0.0)
    import_glb_at(os.path.join(P_DIR, "evac_beacon.glb"), (-4.2, 2.2, 0.0), 0.0)

    # Rows of deep-layer giant blocking tree_root + rock_c + mud_b
    for rx, ry, rot in [
        (-3.75, -0.75, 0), (-2.25, -0.75, 95), (-3.75, -2.25, 190),
        (2.25, 2.25, 45), (3.75, 2.25, 140), (3.75, 0.75, 250),
    ]:
        import_glb_at(os.path.join(T_DIR, "tree_root.glb"), (rx, ry, 0.0), rot)

    import_glb_at(os.path.join(T_DIR, "rock_c.glb"), (2.8, -2.0, 0.0), 30)
    import_glb_at(os.path.join(T_DIR, "mud_b.glb"), (-0.75, -1.8, 0.0), 40)
    import_glb_at(os.path.join(T_DIR, "mud_a.glb"), (0.75, -1.8, 0.0), 130)
    import_glb_at(os.path.join(K_DIR, "pick_bio.glb"), (-1.8, 1.2, 0.0), 15)
    import_glb_at(os.path.join(K_DIR, "pick_alloy.glb"), (1.8, -0.6, 0.0), 120)
    import_glb_at(os.path.join(C_DIR, "cre_ambusher.glb"), (2.4, -0.2, 0.0), -65)
    import_glb_at(os.path.join(CHAR_DIR, "chr_heroine.glb"), (-0.6, -0.4, 0.0), 160)

    add_light("DeepSun", 'SUN', (5, -5, 12), 2.2, "d8e6ff", rot_euler=(math.radians(32), math.radians(-22), math.radians(18)))
    add_light("PurpleGlow", 'POINT', (0.0, 1.5, 1.8), 110.0, "9a62d6")
    add_light("Fill", 'AREA', (0.0, 0.0, 7.0), 180.0, "a8c4a8", size=10.0)
    set_exp_cam(target=(0.0, 0.2, 0.0), vspan=11.0, pitch_deg=55.0)
    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_expedition_1_deep.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_expedition_1_deep.png")


def render_heroine_actions():
    """Render Heroine's 5 new actions side-by-side (1280x720, 55°/34°): run, melee (blade), shoot (blaster), hurt, down."""
    clear_scene()
    setup_render(1280, 720, samples=44, bg_hex="2a3626", bg_str=0.65)

    p_gnd = os.path.join(T_DIR, "ground_a.glb")
    p_hero = os.path.join(CHAR_DIR, "chr_heroine.glb")
    p_blade = os.path.join(P_DIR, "wpn_blade.glb")
    p_blaster = os.path.join(P_DIR, "wpn_blaster.glb")

    for gx in (-6.0, 0.0, 6.0):
        import_glb_at(p_gnd, (gx, 0.0, 0.0))

    # 5 instances side-by-side at X = -2.4, -1.2, 0.0, +1.2, +2.4, posed at their key action frames!
    # (anim_name, frame, x_pos, rot_z_deg, weapon_path)
    poses = [
        ("run", 3, -2.4, -35.0, None),
        ("melee", 7, -1.2, -20.0, p_blade),
        ("shoot", 4, 0.0, -35.0, p_blaster),
        ("hurt", 4, 1.2, 15.0, None),
        ("down", 15, 2.4, 20.0, None),
    ]

    for anim_name, frame_num, xpos, rot_z, wpn_path in poses:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p_hero)
        added = list(set(bpy.data.objects) - before)
        arm = next((o for o in added if o.type == 'ARMATURE'), None)
        roots = [o for o in added if o.parent is None]
        for r in roots:
            r.rotation_mode = 'XYZ'
            r.location = Vector((xpos, 0.0, 0.0))
            r.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z)), 'XYZ')

        # Apply exact pose from the named action at `frame_num`!
        if arm and arm.animation_data:
            # Find matching action (imported glTF may name it anim_name or anim_name.001)
            target_act = None
            for tr in arm.animation_data.nla_tracks:
                if tr.name.startswith(anim_name) and tr.strips:
                    target_act = tr.strips[0].action
                    break
            if target_act:
                arm.animation_data.use_nla = False
                arm.animation_data.action = target_act
                bpy.context.scene.frame_set(frame_num)
                bpy.context.view_layer.update()

                # Bake pose into mesh copy so each of the 5 instances freezes at its own frame!
                mesh_obj = next((o for o in added if o.type == 'MESH' and o.parent == arm), None)
                if mesh_obj:
                    deps = bpy.context.evaluated_depsgraph_get()
                    eval_obj = mesh_obj.evaluated_get(deps)
                    baked_mesh = bpy.data.meshes.new_from_object(eval_obj)
                    baked_obj = bpy.data.objects.new(f"Hero_{anim_name}", baked_mesh)
                    bpy.context.collection.objects.link(baked_obj)
                    baked_obj.matrix_world = mesh_obj.matrix_world.copy()

                # Attach weapon at evaluated `hand_r` world matrix (exact glTF identity -> Godot BoneAttachment3D)!
                if wpn_path and "hand_r" in arm.pose.bones:
                    pb = arm.pose.bones["hand_r"]
                    hand_world = arm.matrix_world @ pb.matrix
                    w_roots = import_glb_at(wpn_path, (0, 0, 0), 0.0)
                    for wr in w_roots:
                        # Convert imported glTF mesh Blender axes (X, Z, -Y) to bone axes (X, Y, Z) via Rx(-90°)
                        wr.matrix_world = hand_world @ Euler((math.radians(-90.0), 0.0, 0.0), 'XYZ').to_matrix().to_4x4()

                # Remove animated original so it doesn't shift when scene frame changes for next instance!
                for o in added:
                    bpy.data.objects.remove(o, do_unlink=True)

    add_light("Sun", 'SUN', (4, -6, 10), 3.0, "fff4e4", rot_euler=(math.radians(32), math.radians(-20), math.radians(18)))
    add_light("Fill", 'AREA', (0.0, 0.0, 5.0), 160.0, "d8ecff", size=8.0)
    set_exp_cam(target=(0.0, 0.0, 0.45), vspan=3.8, pitch_deg=55.0)
    bpy.context.scene.render.filepath = os.path.join(SAMPLES_DIR, "sample_expedition_heroine.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered: docs/art3d/samples/sample_expedition_heroine.png")


def main():
    render_surface()
    render_deep()
    render_heroine_actions()
    print("\nAll 3 Expedition Batch 1 review renders complete!")


if __name__ == "__main__":
    main()
