#!/usr/bin/env python3
"""
Strict Binary glTF 2.0 Validator for Expedition 3D Batch 0 (6 GLBs + sample_expedition_0.png).
Checks EVERY requirement in docs/art3d/EXPEDITION_3D_SPEC.md & MOTHERSHIP_3D_SPEC.md
and prints exact triangle counts for each model.
"""

import json
import os
import struct
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))

ALLOWED_MATS = {
    # Mothership materials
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
    # Expedition materials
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


def main():
    TARGETS = [
        ("game/assets/expedition3d/terrain/ground_a.glb", 4000, "ground"),
        ("game/assets/expedition3d/terrain/tree_a.glb", 600, "tree"),
        ("game/assets/expedition3d/terrain/rock_a.glb", 600, "rock"),
        ("game/assets/expedition3d/terrain/mud_a.glb", 600, "mud"),
        ("game/assets/expedition3d/pickups/pick_alloy.glb", 300, "pickup"),
        ("game/assets/expedition3d/creatures/cre_pack.glb", 2000, "pack"),
    ]

    errors = []
    print("=== Expedition 3D Batch 0 Strict Acceptance Validation ===\n")

    for rel, max_tris, kind in TARGETS:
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
            if not is_glow and m.get("emissiveFactor") and any(v > 0.01 for v in m["emissiveFactor"]):
                errors.append(f"{rel}: non-glow mat '{mn}' must NOT emit!")

        # Forbidden red/glow on plants/rocks/ground/mud
        if kind in ("ground", "tree", "rock", "mud"):
            for mn in mat_names:
                if mn.startswith("glow_") or mn in ("red", "beast", "beast_dark"):
                    errors.append(f"{rel}: forbidden material '{mn}' on terrain/plant/rock!")

        total_tris = 0
        all_pts = []
        node_names = [nd.get("name", "") for nd in gltf.get("nodes", [])]
        mesh_pts_by_node = {}
        for nd in gltf.get("nodes", []):
            if "mesh" not in nd:
                continue
            mesh = gltf["meshes"][nd["mesh"]]
            npts = []
            for prim in mesh.get("primitives", []):
                if "indices" in prim:
                    total_tris += gltf["accessors"][prim["indices"]]["count"] // 3
                else:
                    total_tris += gltf["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
                pts = read_vec3(gltf, bin_data, prim["attributes"]["POSITION"])
                all_pts.extend(pts)
                npts.extend(pts)
            mesh_pts_by_node[nd.get("name", "")] = npts

        if total_tris > max_tris:
            errors.append(f"{rel}: tris={total_tris} > {max_tris}")

        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        zs = [p[2] for p in all_pts]
        w, h, d = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)

        print(f"[INFO] {rel}: tris={total_tris}/{max_tris}, mats={mat_names}, "
              f"size=({w:.2f}x{h:.2f}x{d:.2f}m), Y=[{min(ys):.3f},{max(ys):.3f}]")

        if kind == "ground":
            if abs(w - 6.0) > 0.01 or abs(d - 6.0) > 0.01 or abs(max(ys)) > 0.005:
                errors.append(f"{rel}: ground bounds invalid ({w:.2f}x{d:.2f}, maxY={max(ys):.3f})")
        elif kind == "tree":
            if "trunk" not in mesh_pts_by_node or "canopy" not in mesh_pts_by_node:
                errors.append(f"{rel}: tree must have separate 'trunk' and 'canopy' mesh objects (found {list(mesh_pts_by_node.keys())})")
            else:
                tpts = mesh_pts_by_node["trunk"]
                cpts = mesh_pts_by_node["canopy"]
                tw = max(p[0] for p in tpts) - min(p[0] for p in tpts)
                td = max(p[2] for p in tpts) - min(p[2] for p in tpts)
                cw = max(p[0] for p in cpts) - min(p[0] for p in cpts)
                cd = max(p[2] for p in cpts) - min(p[2] for p in cpts)
                print(f"       -> trunk base=({tw:.2f}x{td:.2f}m), canopy=({cw:.2f}x{cd:.2f}m), total H={max(ys):.2f}m")
                if not (1.28 <= tw <= 1.55 and 1.28 <= td <= 1.55):
                    errors.append(f"{rel}: trunk base {tw:.2f}x{td:.2f} not in 1.3-1.5m")
                if cw > 2.22 or cd > 2.22:
                    errors.append(f"{rel}: canopy {cw:.2f}x{cd:.2f} > 2.2m")
            if not (2.2 <= max(ys) <= 3.0):
                errors.append(f"{rel}: tree height {max(ys):.2f} not in 2.2-3.0m")
        elif kind == "rock":
            if not (1.28 <= w <= 1.55 and 1.28 <= d <= 1.55):
                errors.append(f"{rel}: rock footprint {w:.2f}x{d:.2f} not in 1.3-1.5m")
            if not (0.8 <= max(ys) <= 1.4):
                errors.append(f"{rel}: rock height {max(ys):.2f} not in 0.8-1.4m")
        elif kind == "mud":
            if w > 1.52 or d > 1.52 or max(ys) > 0.021 or min(ys) < -0.005:
                errors.append(f"{rel}: mud bounds invalid ({w:.2f}x{d:.2f}, maxY={max(ys):.3f})")
        elif kind == "pickup":
            if not (0.38 <= w <= 0.52 and 0.38 <= d <= 0.52 and 0.30 <= max(ys) <= 0.52):
                errors.append(f"{rel}: pickup size ({w:.2f}x{max(ys):.2f}x{d:.2f}) not in 0.4-0.5 sq, H 0.3-0.5")
            if "glow_cyan" not in mat_names:
                errors.append(f"{rel}: pick_alloy missing glow_cyan")
        elif kind == "pack":
            if not (0.68 <= w <= 0.92 and 1.08 <= d <= 1.42):
                errors.append(f"{rel}: cre_pack W={w:.2f} (0.7-0.9), L={d:.2f} (1.1-1.4)")
            anims = {a.get("name") for a in gltf.get("animations", [])}
            req = {"idle", "walk", "run", "attack", "down"}
            if not (req <= anims):
                errors.append(f"{rel}: missing animations {req - anims} (found {anims})")
            else:
                print(f"       -> Animations PASS: {sorted(anims)}")

    srel = "docs/art3d/samples/sample_expedition_0.png"
    if not os.path.exists(os.path.join(REPO_ROOT, *srel.split("/"))):
        errors.append(f"MISSING: {srel}")

    print()
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print("ALL 6 EXPEDITION BATCH 0 GLBs + SAMPLE RENDER PASSED EVERY CHECK!")
        sys.exit(0)


if __name__ == "__main__":
    main()
