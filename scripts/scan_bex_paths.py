"""Read VPK directory tree from Dota 2 pak01_dir.vpk to list exact paths for Bex & Bogg."""
import struct
from pathlib import Path

vpk_path = Path(r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk")
with open(vpk_path, "rb") as f:
    sig, ver, tree_size = struct.unpack("<III", f.read(12))
    if ver == 2:
        f.read(16)  # v2 extra header
    tree_data = f.read(tree_size)

pos = 0
def read_str():
    global pos
    end = tree_data.index(b"\x00", pos)
    s = tree_data[pos:end].decode("utf-8", errors="ignore")
    pos = end + 1
    return s

matches = {"particles": [], "panorama": [], "sounds_sfx": [], "localization": []}
while True:
    ext = read_str()
    if not ext:
        break
    while True:
        dpath = read_str()
        if not dpath:
            break
        while True:
            fname = read_str()
            if not fname:
                break
            crc, preload, arch, off, length, term = struct.unpack_from("<IHHIIH", tree_data, pos)
            pos += 18 + preload
            full = f"{dpath}/{fname}.{ext}"
            low = full.lower()
            if "bex" in low:
                if low.startswith("particles/units/heroes/hero_bex"):
                    matches["particles"].append(full)
                elif low.startswith("panorama/images/"):
                    matches["panorama"].append(full)
                elif low.startswith("sounds/weapons/hero/bex") or low.startswith("sounds/heroes/bex"):
                    matches["sounds_sfx"].append(full)

for k, lst in matches.items():
    print(f"\n=== {k} ({len(lst)}) ===")
    for x in sorted(lst)[:40]:
        print(" ", x)
