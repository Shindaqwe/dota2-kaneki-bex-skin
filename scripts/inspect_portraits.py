import sys, re
sys.path.insert(0, r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\scripts")
import build_dota_mod as b

res = b.extract_from_dota_vpk(b.DOTA_VPK_DIR, {"scripts/npc/portraits.txt", "resource/localization/dota_russian.txt"})
pt = res["scripts/npc/portraits.txt"].decode("utf-8", "ignore")
m = re.search(r'"models/heroes/bex/bex_base\.vmdl"[\s\S]{0,1800}?\n\t\}', pt)
print("=== BEX PORTRAIT ===")
print(m.group(0) if m else "NOT FOUND")
sf = re.search(r'"models/heroes/shadow_fiend/shadow_fiend\.vmdl"[\s\S]{0,1200}?\n\t\}', pt)
print("\n=== SF PORTRAIT BG ===")
if sf:
    for line in sf.group(0).splitlines():
        if "Background" in line or "Light" in line or "Camera" in line:
            print(line)
loc = res["resource/localization/dota_russian.txt"].decode("utf-8", "ignore")
print("\n=== LOC MATCHES ===")
for line in loc.splitlines():
    low = line.lower()
    if "npc_dota_hero_bex" in low:
        print("LOC:", line.strip()[:140])
