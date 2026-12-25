#!/usr/bin/env python3
"""
Strict Binary glTF 2.0 Validator for ALL Expedition Batch 0 + Batch 1 GLBs + Updated chr_heroine.glb.
Prints exact triangle counts and checks every single acceptance condition in EXPEDITION_3D_SPEC.md!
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
    MANIFEST = [
        # Terrain (16)
        ("game/assets/expedition3d/terrain/ground_a.glb", 4000, "ground"),
        ("game/assets/expedition3d/terrain/ground_b.glb", 4000, "ground"),
        ("game/assets/expedition3d/terrain/ground_deep.glb", 4000, "ground"),
        ("game/assets/expedition3d/terrain/tree_a.glb", 600, "tree"),
        ("game/assets/expedition3d/terrain/tree_b.glb", 600, "tree"),
        ("game/assets/expedition3d/terrain/tree_root.glb", 600, "tree_root"),
        ("game/assets/expedition3d/terrain/rock_a.glb", 600, "rock"),
        ("game/assets/expedition3d/terrain/rock_b.glb", 600, "rock"),
        ("game/assets/expedition3d/terrain/rock_c.glb", 600, "rock"),
        ("game/assets/expedition3d/terrain/shrub_a.glb", 300, "shrub"),
        ("game/assets/expedition3d/terrain/shrub_b.glb", 300, "shrub"),
        ("game/assets/expedition3d/terrain/mud_a.glb", 600, "mud"),
        ("game/assets/expedition3d/terrain/mud_b.glb", 600, "mud"),
        ("game/assets/expedition3d/terrain/cliff.glb", 800, "cliff"),
        ("game/assets/expedition3d/terrain/cliff_low.glb", 800, "cliff_low"),
        ("game/assets/expedition3d/terrain/cliff_corner.glb", 800, "cliff_corner"),
        # Props & Weapons (6)
        ("game/assets/expedition3d/props/evac_pod.glb", 3000, "prop"),
        ("game/assets/expedition3d/props/evac_beacon.glb", 3000, "evac_beacon"),
        ("game/assets/expedition3d/props/descent.glb", 3000, "descent"),
        ("game/assets/expedition3d/props/awakening.glb", 3000, "awakening"),
        ("game/assets/expedition3d/props/wpn_blade.glb", 300, "weapon"),
        ("game/assets/expedition3d/props/wpn_blaster.glb", 300, "weapon"),
        # Pickups (3)
        ("game/assets/expedition3d/pickups/pick_alloy.glb", 300, "pick_alloy"),
        ("game/assets/expedition3d/pickups/pick_bio.glb", 300, "pick_bio"),
        ("game/assets/expedition3d/pickups/pick_food.glb", 300, "pick_food"),
        # Creatures (3)
        ("game/assets/expedition3d/creatures/cre_pack.glb", 2000, "beast"),
        ("game/assets/expedition3d/creatures/cre_ambusher.glb", 2000, "beast"),
        ("game/assets/expedition3d/creatures/cre_symbiont.glb", 2000, "symbiont"),
        # Heroine (1)
        ("game/assets/ship3d/characters/chr_heroine.glb", 2000, "heroine"),
    ]

    errors = []
    print(f"=== Expedition All-Batch Strict Validation ({len(MANIFEST)} GLBs) ===\n")

    for rel, max_tris, kind in MANIFEST:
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

        if kind in ("ground", "tree", "tree_root", "rock", "shrub", "mud", "cliff", "cliff_low", "cliff_corner"):
            for mn in mat_names:
                if mn.startswith("glow_") or mn in ("red", "beast", "beast_dark"):
                    errors.append(f"{rel}: forbidden red/glow '{mn}' on terrain/plant/rock!")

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

        print(f"[INFO] {rel:<52} tris={total_tris:>4}/{max_tris:<4}  size=({w:.2f}x{h:.2f}x{d:.2f}m)")

        if kind == "ground":
            if abs(w - 6.0) > 0.01 or abs(d - 6.0) > 0.01 or abs(max(ys)) > 0.005:
                errors.append(f"{rel}: ground bounds invalid")
            if rel.endswith("ground_deep.glb") and "mud" in mat_names:
                errors.append(f"{rel}: ground_deep must NOT contain 'mud' material!")
        elif kind == "tree":
            if "trunk" not in mesh_pts_by_node or "canopy" not in mesh_pts_by_node:
                errors.append(f"{rel}: missing trunk/canopy split")
            if not (2.2 <= max(ys) <= 3.0):
                errors.append(f"{rel}: tree height {max(ys):.2f} not in 2.2-3.0")
            if "canopy" in mesh_pts_by_node:
                cpts = mesh_pts_by_node["canopy"]
                if (max(p[0] for p in cpts) - min(p[0] for p in cpts)) > 2.22:
                    errors.append(f"{rel}: canopy width > 2.2m")
        elif kind == "tree_root":
            if max(ys) > 1.42 or not (1.28 <= w <= 1.55 and 1.28 <= d <= 1.55):
                errors.append(f"{rel}: tree_root bounds invalid ({w:.2f}x{max(ys):.2f}x{d:.2f})")
        elif kind == "rock":
            if not (1.28 <= w <= 1.55 and 1.28 <= d <= 1.55 and 0.8 <= max(ys) <= 1.4):
                errors.append(f"{rel}: rock bounds invalid ({w:.2f}x{max(ys):.2f}x{d:.2f})")
        elif kind == "shrub":
            if max(ys) > 0.42 or w > 0.82 or d > 0.82:
                errors.append(f"{rel}: shrub exceeds 0.8W / 0.4H ({w:.2f}x{max(ys):.2f}x{d:.2f})")
        elif kind == "mud":
            if not (1.60 <= w <= 1.78 and 1.60 <= d <= 1.78) or max(ys) > 0.021:
                errors.append(f"{rel}: mud bounds invalid ({w:.2f}x{d:.2f}, maxY={max(ys):.3f})")
        elif kind == "cliff":
            if abs(w - 3.0) > 0.02 or abs(d - 1.5) > 0.02 or abs(max(ys) - 2.0) > 0.02:
                errors.append(f"{rel}: cliff bounds invalid")
        elif kind == "cliff_low":
            if abs(w - 3.0) > 0.02 or abs(d - 1.5) > 0.02 or abs(max(ys) - 0.6) > 0.02:
                errors.append(f"{rel}: cliff_low bounds invalid")
        elif kind == "cliff_corner":
            if abs(w - 1.5) > 0.02 or abs(d - 1.5) > 0.02 or abs(max(ys) - 2.0) > 0.02:
                errors.append(f"{rel}: cliff_corner bounds invalid")
        elif kind == "evac_beacon":
            if abs(max(ys) - 1.6) > 0.05:
                errors.append(f"{rel}: evac_beacon height {max(ys):.2f} != 1.6")
            # Top-most vertices must be glow_green (no dark cap covering top glow!)
            top_glow = False
            for nd in gltf.get("nodes", []):
                if "mesh" not in nd:
                    continue
                for prim in gltf["meshes"][nd["mesh"]].get("primitives", []):
                    mn = mats[prim["material"]].get("name", "") if "material" in prim else ""
                    pts = read_vec3(gltf, bin_data, prim["attributes"]["POSITION"])
                    if mn == "glow_green" and max(p[1] for p in pts) >= max(ys) - 0.02:
                        top_glow = True
            if not top_glow:
                errors.append(f"{rel}: top-most vertices are NOT glow_green!")
        elif kind == "awakening":
            if abs(max(ys) - 1.4) > 0.05:
                errors.append(f"{rel}: awakening height {max(ys):.2f} != 1.4")
        elif kind in ("pick_alloy", "pick_bio", "pick_food"):
            if not (0.38 <= w <= 0.52 and 0.38 <= d <= 0.52 and 0.30 <= max(ys) <= 0.52):
                errors.append(f"{rel}: pickup size invalid ({w:.2f}x{max(ys):.2f}x{d:.2f})")
            if kind == "pick_alloy" and "cream" in mat_names:
                errors.append(f"{rel}: pick_alloy should NOT use cream (glow_cyan must be only bright color)")
        elif kind == "beast":
            if not (0.68 <= w <= 0.92 and 1.08 <= d <= 1.42):
                errors.append(f"{rel}: beast W={w:.2f} L={d:.2f} out of range")
            anims = {a.get("name") for a in gltf.get("animations", [])}
            req = {"idle", "walk", "run", "attack", "down"}
            if not (req <= anims):
                errors.append(f"{rel}: missing animations {req - anims}")
        elif kind == "symbiont":
            anims = {a.get("name") for a in gltf.get("animations", [])}
            req = {"idle", "walk", "run"}
            if not (req <= anims):
                errors.append(f"{rel}: missing animations {req - anims}")
        elif kind == "heroine":
            anims = {a.get("name") for a in gltf.get("animations", [])}
            req = {"idle", "walk", "run", "melee", "shoot", "hurt", "down"}
            if not (req <= anims):
                errors.append(f"{rel}: missing heroine animations {req - anims}")
            if "hand_r" not in node_names:
                errors.append(f"{rel}: missing 'hand_r' attachment bone/node!")

    for srel in (
        "docs/art3d/samples/sample_expedition_1.png",
        "docs/art3d/samples/sample_expedition_1_deep.png",
        "docs/art3d/samples/sample_expedition_heroine.png",
    ):
        if not os.path.exists(os.path.join(REPO_ROOT, *srel.split("/"))):
            errors.append(f"MISSING render: {srel}")

    print()
    if errors:
        print(f"FAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    else:
        print(f"ALL {len(MANIFEST)} GLBs + 3 REVIEW RENDERS PASSED EVERY ACCEPTANCE CHECK!")
        sys.exit(0)


if __name__ == "__main__":
    main()
