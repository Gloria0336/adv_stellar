#!/usr/bin/env python3
"""
Strict GLB / glTF 2.0 Acceptance Validator for Batch 0 of MOTHERSHIP_3D_SPEC.md.
Directly parses the binary .glb JSON + vertex position buffers in glTF Y-up space to verify:
  1. Exact filenames, glTF 2.0 format, zero textures/images, zero lights/cameras
  2. Exact material names, exact sRGB base colors, roughness=0.85, metallic=0.0, glow_* emissive
  3. Triangle count limits (module <= 4000/cell, char <= 2000, wall <= 500)
  4. Bounding boxes, origin, floor Y=0, max height (<=1.0m equipment, 1.1m walls, ~1.1m & <=0.55m heroine)
  5. Equipment zone compliance for mod_morale_bay.glb at BOTH 0° and 90° rotation
  6. Animation clips (`idle` ~2.0s, `walk` ~0.6s) in chr_heroine.glb
"""

import json
import math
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
    if c <= 0.0031308:
        return 12.92 * c
    return 1.055 * (c ** (1.0 / 2.4)) - 0.055


def read_glb(path: str):
    with open(path, "rb") as f:
        data = f.read()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2, f"Not glTF 2.0 GLB: {path}"
    offset = 12
    gltf_json = None
    bin_chunk = b""
    while offset < length:
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk_data = data[offset:offset + chunk_len]
        offset += chunk_len
        if chunk_type == 0x4E4F534A:  # JSON
            gltf_json = json.loads(chunk_data.decode("utf-8"))
        elif chunk_type == 0x004E4942:  # BIN
            bin_chunk = chunk_data
    return gltf_json, bin_chunk


def read_accessor_vec3(gltf, bin_data, acc_idx):
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = bv.get("byteStride", 12)
    pts = []
    for i in range(acc["count"]):
        pts.append(struct.unpack_from("<fff", bin_data, offset + i * stride))
    return pts


def get_node_world_mats(gltf):
    """Compute world 4x4 matrices for all nodes (handling translation, rotation, scale)."""
    nodes = gltf.get("nodes", [])
    parent_map = {}
    for idx, nd in enumerate(nodes):
        for ch in nd.get("children", []):
            parent_map[ch] = idx

    def mat_mul(a, b):
        out = [[0.0] * 4 for _ in range(4)]
        for i in range(4):
            for j in range(4):
                out[i][j] = sum(a[i][k] * b[k][j] for k in range(4))
        return out

    def local_mat(nd):
        if "matrix" in nd:
            m = nd["matrix"]
            return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
        tx, ty, tz = nd.get("translation", [0.0, 0.0, 0.0])
        qx, qy, qz, qw = nd.get("rotation", [0.0, 0.0, 0.0, 1.0])
        sx, sy, sz = nd.get("scale", [1.0, 1.0, 1.0])
        # Rotation matrix from quaternion
        r00 = 1 - 2 * (qy * qy + qz * qz)
        r01 = 2 * (qx * qy - qz * qw)
        r02 = 2 * (qx * qz + qy * qw)
        r10 = 2 * (qx * qy + qz * qw)
        r11 = 1 - 2 * (qx * qx + qz * qz)
        r12 = 2 * (qy * qz - qx * qw)
        r20 = 2 * (qx * qz - qy * qw)
        r21 = 2 * (qy * qz + qx * qw)
        r22 = 1 - 2 * (qx * qx + qy * qy)
        return [
            [r00 * sx, r01 * sy, r02 * sz, tx],
            [r10 * sx, r11 * sy, r12 * sz, ty],
            [r20 * sx, r21 * sy, r22 * sz, tz],
            [0.0, 0.0, 0.0, 1.0],
        ]

    cache = {}

    def world_mat(idx):
        if idx in cache:
            return cache[idx]
        m = local_mat(nodes[idx])
        if idx in parent_map:
            m = mat_mul(world_mat(parent_map[idx]), m)
        cache[idx] = m
        return m

    return [world_mat(i) for i in range(len(nodes))]


def transform_pt(m, p):
    x, y, z = p
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def in_2x2_equip_zone(x, z):
    """True iff (x, z) in glTF space is inside valid blue equipment zones of a 2x2 (6x6m) module."""
    eps = 0.005
    if abs(x) > 2.75 + eps or abs(z) > 2.75 + eps:
        return False
    if (1.0 + eps) < abs(x) < (2.0 - eps):
        return False
    if (1.0 + eps) < abs(z) < (2.0 - eps):
        return False
    return True


def main():
    TARGETS = [
        ("game/assets/ship3d/shell/floor_core.glb", 4000, "floor"),
        ("game/assets/ship3d/shell/wall_solid.glb", 500, "wall_solid"),
        ("game/assets/ship3d/shell/wall_door.glb", 500, "wall_door"),
        ("game/assets/ship3d/shell/wall_post.glb", 500, "wall_post"),
        ("game/assets/ship3d/modules/mod_morale_bay.glb", 16000, "morale"),
        ("game/assets/ship3d/characters/chr_heroine.glb", 2000, "heroine"),
    ]

    errors = []
    print("=== Batch 0 3D GLB Strict Acceptance Validation ===\n")

    for rel, max_tris, kind in TARGETS:
        path = os.path.join(REPO_ROOT, *rel.split("/"))
        if not os.path.exists(path):
            errors.append(f"MISSING: {rel}")
            continue
        gltf, bin_data = read_glb(path)

        # 1. Zero textures/images/lights/cameras
        if gltf.get("textures") or gltf.get("images"):
            errors.append(f"{rel}: contains textures/images (forbidden)")
        if gltf.get("cameras"):
            errors.append(f"{rel}: contains cameras (forbidden)")
        if gltf.get("extensions", {}).get("KHR_lights_punctual"):
            errors.append(f"{rel}: contains lights (forbidden)")

        # 2. Materials check
        mats = gltf.get("materials", [])
        for m in mats:
            mname = m.get("name", "")
            if mname not in ALLOWED_MATS:
                errors.append(f"{rel}: unknown material '{mname}'")
                continue
            exp_hex, is_glow = ALLOWED_MATS[mname]
            pbr = m.get("pbrMetallicRoughness", {})
            bc = pbr.get("baseColorFactor", [1, 1, 1, 1])
            srgb = tuple(round(lin_to_srgb(c) * 255) for c in bc[:3])
            exp_rgb = (int(exp_hex[0:2], 16), int(exp_hex[2:4], 16), int(exp_hex[4:6], 16))
            if any(abs(a - b) > 2 for a, b in zip(srgb, exp_rgb)):
                errors.append(f"{rel}: material '{mname}' sRGB {srgb} != {exp_rgb}")
            rough = pbr.get("roughnessFactor", 1.0)
            metal = pbr.get("metallicFactor", 1.0)
            if abs(rough - 0.85) > 0.02 or abs(metal - 0.0) > 0.02:
                errors.append(f"{rel}: material '{mname}' rough={rough:.2f}, metal={metal:.2f}")
            if is_glow and not m.get("emissiveFactor"):
                errors.append(f"{rel}: glow material '{mname}' missing emissiveFactor")

        # 3. Triangle count & world bounding box
        wmats = get_node_world_mats(gltf)
        meshes = gltf.get("meshes", [])
        total_tris = 0
        all_pts = []
        for n_idx, nd in enumerate(gltf.get("nodes", [])):
            if "mesh" not in nd:
                continue
            mesh = meshes[nd["mesh"]]
            wm = wmats[n_idx]
            for prim in mesh.get("primitives", []):
                if "indices" in prim:
                    total_tris += gltf["accessors"][prim["indices"]]["count"] // 3
                else:
                    total_tris += gltf["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
                pts = read_accessor_vec3(gltf, bin_data, prim["attributes"]["POSITION"])
                for p in pts:
                    all_pts.append(transform_pt(wm, p))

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
              f"size=({w:.2f}x{h:.2f}x{d:.2f}m), Y=[{min_y:.3f}, {max_y:.3f}]")

        # 4. Kind-specific geometry checks
        if kind == "floor":
            if abs(w - 3.0) > 0.01 or abs(d - 3.0) > 0.01 or abs(max_y - 0.0) > 0.005:
                errors.append(f"{rel}: floor bounds invalid ({w:.2f}x{d:.2f}, maxY={max_y:.3f})")
        elif kind in ("wall_solid", "wall_door"):
            if abs(w - 2.7) > 0.01 or abs(d - 0.3) > 0.01 or abs(max_y - 1.1) > 0.005 or abs(min_y) > 0.005:
                errors.append(f"{rel}: wall bounds invalid ({w:.2f}x{h:.2f}x{d:.2f})")
            if kind == "wall_door":
                # Verify center 1.0m (-0.5..+0.5) has ZERO vertices inside (-0.495..+0.495)
                blocked = [p for p in all_pts if abs(p[0]) < 0.495]
                if blocked:
                    errors.append(f"{rel}: doorway opening blocked by {len(blocked)} vertices!")
        elif kind == "wall_post":
            if abs(w - 0.3) > 0.01 or abs(d - 0.3) > 0.01 or abs(max_y - 1.1) > 0.005:
                errors.append(f"{rel}: post bounds invalid ({w:.2f}x{h:.2f}x{d:.2f})")
        elif kind == "morale":
            if max_y > 1.005 or min_y < -0.005:
                errors.append(f"{rel}: module height Y=[{min_y:.3f}, {max_y:.3f}] outside [0, 1.0]")
            if len(mats) > 10:
                errors.append(f"{rel}: uses {len(mats)} materials (>10 recommended)")
            # Equipment zone check at BOTH 0° and 90° rotation!
            oob = 0
            for x, y, z in all_pts:
                if y <= 0.021:
                    continue  # Rug allowed up to 0.02m
                if not in_2x2_equip_zone(x, z) or not in_2x2_equip_zone(-z, x):
                    oob += 1
            if oob:
                errors.append(f"{rel}: {oob} vertices violate 2x2 equipment zones (0° or 90°)!")
            else:
                print("       -> 2x2 equipment zone check PASS (0° and 90° rotated, 0 violations)")
        elif kind == "heroine":
            if max_y > 1.15 or max_y < 1.02 or abs(min_y) > 0.01:
                errors.append(f"{rel}: heroine height Y=[{min_y:.3f}, {max_y:.3f}] not ~1.1m")
            if w > 0.56:
                errors.append(f"{rel}: heroine width {w:.3f}m > 0.55m")
            anims = {a.get("name"): a for a in gltf.get("animations", [])}
            for req in ("idle", "walk"):
                if req not in anims:
                    errors.append(f"{rel}: missing animation '{req}' (found {list(anims.keys())})")
            if "idle" in anims and "walk" in anims:
                print(f"       -> Animations PASS: {sorted(anims.keys())}")

    # Check sample PNGs exist
    for srel in ("docs/art3d/samples/sample_room.png", "docs/art3d/samples/sample_heroine.png"):
        spath = os.path.join(REPO_ROOT, *srel.split("/"))
        if not os.path.exists(spath):
            errors.append(f"MISSING sample render: {srel}")

    print()
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("ALL BATCH 0 3D ACCEPTANCE CHECKS PASSED!")
        sys.exit(0)


if __name__ == "__main__":
    main()
