"""Find exact paths for Bex Q/W/E/R/Madness particles, portraits.txt, and Grimstroke/Bloodseeker/SF crimson particles."""
import struct
from pathlib import Path

vpk_path = Path(r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk")
with open(vpk_path, "rb") as f:
    sig, ver, tsz = struct.unpack("<III", f.read(12))
    if ver == 2:
        f.read(16)
    td = f.read(tsz)

pos = 0
def rs():
    global pos
    e = td.index(b"\x00", pos)
    s = td[pos:e].decode("utf-8", "ignore")
    pos = e + 1
    return s

bex_p, grim_p, blood_p, sf_p, portraits = [], [], [], [], []
while True:
    ext = rs()
    if not ext:
        break
    while True:
        dp = rs()
        if not dp:
            break
        while True:
            fn = rs()
            if not fn:
                break
            crc, pre, arch, off, ln, trm = struct.unpack_from("<IHHIIH", td, pos)
            pos += 18 + pre
            full = f"{dp}/{fn}.{ext}"
            low = full.lower()
            if low.startswith("particles/units/heroes/hero_bex/") and low.count("_") <= 4:
                bex_p.append(full)
            elif low.startswith("particles/units/heroes/hero_grimstroke/") and any(k in low for k in ("soulchain", "darkartistry", "ink_swell", "phantom", "ambient")):
                if low.count("_") <= 4:
                    grim_p.append(full)
            elif low.startswith("particles/units/heroes/hero_bloodseeker/") and low.count("_") <= 3:
                blood_p.append(full)
            elif low.startswith("particles/units/heroes/hero_nevermore/") and low.count("_") <= 3:
                sf_p.append(full)
            elif "portrait" in low and low.endswith(".txt"):
                portraits.append(full)

print("=== BEX MAIN PARTICLES ===")
for x in sorted(bex_p)[:55]:
    print(" ", x)
print("\n=== GRIMSTROKE CRIMSON PARTICLES ===")
for x in sorted(grim_p)[:25]:
    print(" ", x)
print("\n=== BLOODSEEKER PARTICLES ===")
for x in sorted(blood_p)[:15]:
    print(" ", x)
print("\n=== PORTRAITS.TXT ===")
for x in sorted(portraits)[:10]:
    print(" ", x)
