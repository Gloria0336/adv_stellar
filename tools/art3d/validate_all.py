#!/usr/bin/env python3
"""
Strict Binary glTF 2.0 Acceptance Validator for Batch 0 + Batch 1 (20 GLBs + 3 Sample PNGs).
Checks EVERY acceptance condition in docs/art3d/MOTHERSHIP_3D_SPEC.md!
"""

import json
import os
import struct
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))

ALLOWED_MATS = {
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


def lin_to_srgb(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def read_glb(path: str):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    offset = 12
    gltf_json, bin_chunk = None, b""
    while offset < length:
        clen, ctype = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk = data[offset:offset + clen]
        offset += clen
        if ctype == 0x4E4F534A:
            gltf_json = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_chunk = chunk
    return gltf_json, bin_chunk


def read_vec3(gltf, bin_data, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 12)
    return [struct.unpack_from("<fff", bin_data, off + i * stride) for i in range(acc["count"])]


def in_module_equip_zone(x, z, mw, mh):
    """True iff glTF (x, z) is inside valid blue equipment zones for an mw x mh cell module."""
    eps = 0.008
    hw, hd = mw * 1.5, mh * 1.5
    if abs(x) > hw - 0.25 + eps or abs(z) > hd - 0.25 + eps:
        return False
    # Convert to local cell coordinates [0..3)
    lx = (x + hw) % 3.0
    lz = (z + hd) % 3.0
    if (1.0 + eps) < lx < (2.0 - eps):
        return False
    if (1.0 + eps) < lz < (2.0 - eps):
        return False
    return True


def main():
    MANIFEST = [
        # Shell (14)
        ("game/assets/ship3d/shell/floor_core.glb", 4000, "floor", None),
        ("game/assets/ship3d/shell/floor_middle.glb", 4000, "floor", None),
        ("game/assets/ship3d/shell/floor_outer.glb", 4000, "floor", None),
        ("game/assets/ship3d/shell/wall_solid.glb", 500, "wall_solid", None),
        ("game/assets/ship3d/shell/wall_door.glb", 500, "wall_door", None),
        ("game/assets/ship3d/shell/wall_post.glb", 500, "wall_post", None),
        ("game/assets/ship3d/shell/elevator.glb", 4000, "elevator", None),
        ("game/assets/ship3d/shell/console_ai.glb", 4000, "console_ai", None),
        ("game/assets/ship3d/shell/sealed_a.glb", 4000, "sealed", None),
        ("game/assets/ship3d/shell/sealed_b.glb", 4000, "sealed", None),
        ("game/assets/ship3d/shell/sealed_c.glb", 4000, "sealed", None),
        ("game/assets/ship3d/shell/hull_edge.glb", 500, "hull_edge", None),
        ("game/assets/ship3d/shell/hull_out.glb", 500, "hull_out", None),
        ("game/assets/ship3d/shell/hull_in.glb", 500, "hull_in", None),
        # Modules (4)
        ("game/assets/ship3d/modules/mod_morale_bay.glb", 16000, "mod", (2, 2)),
        ("game/assets/ship3d/modules/mod_main_reactor.glb", 24000, "mod", (2, 3)),
        ("game/assets/ship3d/modules/mod_crew_quarters.glb", 4000, "mod", (1, 1)),
        ("game/assets/ship3d/modules/mod_cafeteria.glb", 8000, "mod", (1, 2)),
        # Characters (2)
        ("game/assets/ship3d/characters/chr_heroine.glb", 2000, "heroine", None),
        ("game/assets/ship3d/characters/chr_crew.glb", 2000, "crew", None),
    ]

    errors = []
    print(f"=== Strict 3D Acceptance Validation ({len(MANIFEST)} GLBs) ===\n")

    for rel, max_tris, kind, meta in MANIFEST:
        path = os.path.join(REPO_ROOT, *rel.split("/"))
        if not os.path.exists(path):
            errors.append(f"MISSING: {rel}")
            continue
        gltf, bin_data = read_glb(path)

        if gltf.get("textures") or gltf.get("images"):
            errors.append(f"{rel}: contains textures/images")
        if gltf.get("cameras") or gltf.get("extensions", {}).get("KHR_lights_punctual"):
            errors.append(f"{rel}: contains cameras/lights")

        mats = gltf.get("materials", [])
        mat_names = [m.get("name", "") for m in mats]
        for m in mats:
            mn = m.get("name", "")
            if mn not in ALLOWED_MATS:
                errors.append(f"{rel}: unknown material '{mn}'")
                continue
            ehex, is_glow = ALLOWED_MATS[mn]
            pbr = m.get("pbrMetallicRoughness", {})
            bc = pbr.get("baseColorFactor", [1, 1, 1, 1])
            srgb = tuple(round(lin_to_srgb(c) * 255) for c in bc[:3])
            er = (int(ehex[0:2], 16), int(ehex[2:4], 16), int(ehex[4:6], 16))
            if any(abs(a - b) > 2 for a, b in zip(srgb, er)):
                errors.append(f"{rel}: mat '{mn}' sRGB {srgb} != {er}")
            if abs(pbr.get("roughnessFactor", 1) - 0.85) > 0.02 or abs(pbr.get("metallicFactor", 1)) > 0.02:
                errors.append(f"{rel}: mat '{mn}' rough/metal mismatch")
            if is_glow and not m.get("emissiveFactor"):
                errors.append(f"{rel}: glow mat '{mn}' missing emissiveFactor")

        # Gather all vertices & triangle counts per material
        total_tris = 0
        all_pts = []
        pts_by_mat = {}
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                if "indices" in prim:
                    total_tris += gltf["accessors"][prim["indices"]]["count"] // 3
                else:
                    total_tris += gltf["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
                pts = read_vec3(gltf, bin_data, prim["attributes"]["POSITION"])
                all_pts.extend(pts)
                mn = mat_names[prim["material"]] if "material" in prim else ""
                pts_by_mat.setdefault(mn, []).extend(pts)

        if total_tris > max_tris:
            errors.append(f"{rel}: tris={total_tris} > {max_tris}")

        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        zs = [p[2] for p in all_pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        min_z, max_z = min(zs), max(zs)
        w, h, d = max_x - min_x, max_y - min_y, max_z - min_z

        print(f"[INFO] {rel}: tris={total_tris}/{max_tris}, mats={len(mats)}, "
              f"X=[{min_x:.2f},{max_x:.2f}] Y=[{min_y:.2f},{max_y:.2f}] Z=[{min_z:.2f},{max_z:.2f}]")

        if kind == "floor":
            if abs(w - 3.0) > 0.01 or abs(d - 3.0) > 0.01 or abs(max_y) > 0.005:
                errors.append(f"{rel}: floor bounds invalid")
        elif kind == "elevator":
            if abs(w - 3.0) > 0.01 or abs(d - 3.0) > 0.01 or max_y > 0.022:
                errors.append(f"{rel}: elevator bounds invalid (maxY={max_y:.3f} > 0.02)")
            if "glow_cyan" not in mat_names:
                errors.append(f"{rel}: elevator missing glow_cyan")
        elif kind == "console_ai":
            if w > 0.76 or d > 0.76 or max_y > 1.005:
                errors.append(f"{rel}: console_ai exceeds 0.75x0.75 or height 1.0")
            if "glow_cyan" not in mat_names:
                errors.append(f"{rel}: console_ai missing glow_cyan")
        elif kind == "sealed":
            if any(mn.startswith("glow_") for mn in mat_names):
                errors.append(f"{rel}: sealed room must NOT have glow_* materials")
            if max_y > 1.005:
                errors.append(f"{rel}: sealed debris height > 1.0")
            # Debris above floor (y > 0.01) must be >= 0.25m from grid lines (|x|,|z| <= 1.25)
            bad_deb = [p for p in all_pts if p[1] > 0.01 and (abs(p[0]) > 1.255 or abs(p[2]) > 1.255)]
            if bad_deb:
                errors.append(f"{rel}: {len(bad_deb)} debris verts within 0.25m of grid line")
        elif kind == "hull_edge":
            if abs(min_x + 1.5) > 0.01 or abs(max_x - 1.5) > 0.01 or abs(min_z + 0.65) > 0.01 or abs(max_z + 0.15) > 0.01 or abs(max_y - 1.0) > 0.01:
                errors.append(f"{rel}: hull_edge bounds mismatch spec X[-1.5,1.5] Z[-0.65,-0.15] Y[0,1.0]")
        elif kind == "hull_out":
            if abs(min_x + 0.65) > 0.01 or abs(max_x) > 0.01 or abs(min_z + 0.65) > 0.01 or abs(max_z) > 0.01 or abs(max_y - 1.0) > 0.01:
                errors.append(f"{rel}: hull_out bounds mismatch spec X[-0.65,0] Z[-0.65,0] Y[0,1.0]")
            # Verify wall-post cutout (-0.15..0, -0.15..0) has NO interior verts
            cutout = [p for p in all_pts if p[0] > -0.145 and p[2] > -0.145]
            if cutout:
                errors.append(f"{rel}: hull_out infringes wall_post cutout ({len(cutout)} verts)")
        elif kind == "hull_in":
            if abs(min_x + 0.67) > 0.01 or abs(max_x + 0.13) > 0.01 or abs(min_z + 0.67) > 0.01 or abs(max_z + 0.13) > 0.01 or abs(max_y - 1.05) > 0.01:
                errors.append(f"{rel}: hull_in bounds mismatch spec X[-0.67,-0.13] Z[-0.67,-0.13] Y[0,1.05]")
        elif kind in ("wall_solid", "wall_door"):
            if abs(w - 2.7) > 0.01 or abs(d - 0.3) > 0.01 or abs(max_y - 1.1) > 0.005:
                errors.append(f"{rel}: wall bounds invalid")
            if kind == "wall_door" and any(abs(p[0]) < 0.495 for p in all_pts):
                errors.append(f"{rel}: wall_door blocks 1.0m doorway")
        elif kind == "wall_post":
            if abs(w - 0.3) > 0.01 or abs(d - 0.3) > 0.01 or abs(max_y - 1.1) > 0.005:
                errors.append(f"{rel}: wall_post bounds invalid")
        elif kind == "mod":
            mw, mh = meta
            if max_y > 1.005 or min_y < -0.005:
                errors.append(f"{rel}: module height Y=[{min_y:.3f},{max_y:.3f}] > 1.0")
            if len(mats) > 10:
                errors.append(f"{rel}: uses {len(mats)} materials (>10)")
            oob = 0
            for x, y, z in all_pts:
                if y <= 0.021:
                    continue
                if not in_module_equip_zone(x, z, mw, mh):
                    oob += 1
                # Also verify 90-deg rotation keeps walkway clear on rotated grid (mh x mw)!
                if not in_module_equip_zone(-z, x, mh, mw):
                    oob += 1
            if oob:
                errors.append(f"{rel}: {oob} verts violate equipment zones (0° or 90°)")
        elif kind in ("heroine", "crew"):
            if max_y > 1.14 or max_y < 1.02 or abs(min_y) > 0.01:
                errors.append(f"{rel}: height {max_y:.3f} not ~1.1m")
            if not (0.49 <= w <= 0.56):
                errors.append(f"{rel}: shoulder width {w:.3f}m not in [0.50, 0.55]")
            # Head width <= 0.36m (check vertices with y >= 0.72)
            head_xs = [p[0] for p in all_pts if p[1] >= 0.72]
            head_w = max(head_xs) - min(head_xs)
            if head_w > 0.365:
                errors.append(f"{rel}: head width {head_w:.3f}m > 0.36m")
            # Exposed uniform shoulder width on each side >= 0.06m
            uni_mat = "navy" if kind == "heroine" else "suit"
            uni_xs = [p[0] for p in pts_by_mat.get(uni_mat, []) if p[1] >= 0.55]
            if not uni_xs or (max(uni_xs) - max(head_xs) < 0.055) or (min(head_xs) - min(uni_xs) < 0.055):
                errors.append(f"{rel}: {uni_mat} shoulders not exposed >= 0.06m on each side of head!")
            if kind == "crew":
                # Verify suit & suit_dark are NOT used on head (y >= 0.68) or boots (y <= 0.14)
                for sm in ("suit", "suit_dark"):
                    bad = [p for p in pts_by_mat.get(sm, []) if p[1] >= 0.68 or p[1] <= 0.13]
                    if bad:
                        errors.append(f"{rel}: '{sm}' used outside uniform ({len(bad)} verts)")
            anims = {a.get("name") for a in gltf.get("animations", [])}
            if not ({"idle", "walk"} <= anims):
                errors.append(f"{rel}: missing idle/walk animations (found {anims})")

    for srel in ("docs/art3d/samples/sample_room.png", "docs/art3d/samples/sample_heroine.png", "docs/art3d/samples/sample_batch1.png"):
        if not os.path.exists(os.path.join(REPO_ROOT, *srel.split("/"))):
            errors.append(f"MISSING sample render: {srel}")

    print()
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("ALL 20 GLBs + 3 SAMPLE RENDERS PASSED EVERY ACCEPTANCE CHECK!")
        sys.exit(0)


if __name__ == "__main__":
    main()
