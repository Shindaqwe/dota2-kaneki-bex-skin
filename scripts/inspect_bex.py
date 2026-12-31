import re
import pathlib

base = pathlib.Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\raw_dota_bex\models\heroes\bex")
targets = [
    "bex_base.vmdl",
    "bex_base_ult.vmdl",
    "bex_ultimate.vmdl",
    "blob_ball.vmdl",
    "bex_tentacle.vmdl",
    "bex_tendril_ground.vmdl",
    "blob_monster_tentacle.vmdl",
    "bloblet.vmdl",
    "bex_root_model.vmdl",
]

for name in targets:
    p = base / name
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    meshes = [m for m in re.findall(r'filename\s*=\s*"([^"]+\.dmx)"', txt) if "@" not in m]
    anims = re.findall(r'_class\s*=\s*"AnimFile"[\s\S]{0,160}?name\s*=\s*"([^"]+)"', txt)
    bones = sorted(set(re.findall(r'parent_bone\s*=\s*"([^"]+)"', txt)))
    print(f"=== {name} ===")
    print(f"  RenderMeshes ({len(meshes)}): {meshes[:6]}")
    print(f"  Anims ({len(anims)}): {anims[:15]}")
    print(f"  Attach bones: {bones}")
