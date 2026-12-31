import struct
import json
import pathlib

def inspect_glb(path):
    p = pathlib.Path(path)
    print(f"\n================ {p.name} ({p.stat().st_size} bytes) ================")
    with open(p, "rb") as f:
        magic, ver, length = struct.unpack("<4sII", f.read(12))
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        data = json.loads(f.read(chunk_len).decode("utf-8"))

    nodes = data.get("nodes", [])
    meshes = data.get("meshes", [])
    skins = data.get("skins", [])
    accessors = data.get("accessors", [])

    print(f"Meshes ({len(meshes)}):")
    for idx, m in enumerate(meshes):
        mins, maxs = None, None
        verts = 0
        for pr in m.get("primitives", []):
            pos_idx = pr.get("attributes", {}).get("POSITION")
            if pos_idx is not None:
                acc = accessors[pos_idx]
                verts += acc.get("count", 0)
                if "min" in acc and "max" in acc:
                    if mins is None:
                        mins = list(acc["min"])
                        maxs = list(acc["max"])
                    else:
                        mins = [min(a, b) for a, b in zip(mins, acc["min"])]
                        maxs = [max(a, b) for a, b in zip(maxs, acc["max"])]
        print(f"  [{idx}] {m.get('name')} | verts={verts} | min={mins} | max={maxs}")

    print(f"Skins ({len(skins)}):")
    for idx, s in enumerate(skins):
        joint_names = [nodes[j].get("name", f"node_{j}") for j in s.get("joints", [])]
        print(f"  Skin[{idx}] ({len(joint_names)} joints): {joint_names[:35]}")
        if len(joint_names) > 35:
            print(f"    ... +{len(joint_names)-35} more: {joint_names[35:70]}")

base_files = pathlib.Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\raw_dota_bex\files")
for f in sorted(base_files.glob("*.glb")):
    inspect_glb(f)

kaneki = pathlib.Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\source_models\LVCIU1N4JZ2RLJZ2XVS7XANQM.glb")
if kaneki.exists():
    inspect_glb(kaneki)
