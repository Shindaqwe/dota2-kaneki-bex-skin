"""
Native Source 2 Particle Recolorer for Kaneki Ken (Bex & Bogg).
Decompiles ALL Bex skill .vpcf_c files via Valve's resourceinfo.exe,
remaps every green/lime/cyan/purple color to vivid Tokyo Ghoul Crimson Red
(preserving 100% of Control Points, AoE cones, tethers, and Madness numbers!),
and recompiles them natively via resourcecompiler.exe.
"""

import concurrent.futures
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_dota_mod import DOTA_ROOT, DOTA_VPK_DIR, CONTENT_ADDON, GAME_ADDON, RESOURCE_COMPILER, extract_from_dota_vpk, list_vpk_paths

RESOURCE_INFO = DOTA_ROOT / "game" / "bin" / "win64" / "resourceinfo.exe"
TMP_EXTRACT = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\tmp_vpcf_c")
KV3_HEADER = '<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:vpcf66:version{dd571be4-586e-4f41-8b2d-5bbc969e1c53} -->\n'

# Recolor ALL Bex skill particle families natively!
TARGET_PREFIXES = (
    "bex_eldritch_grasp",
    "bex_tendril",
    "tendril_spawn",
    "bex_sanity_counter",
    "bex_madness_",
    "madness_debuff",
    "bex_shriek",
    "bex_cosmic_horrors",
    "bex_howling_mass",
    "bex_rollingmass",
    "bex_engorge",
    "bex_ultimate_cast",
)

INT_VEC_RE = re.compile(r'\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)(?:\s*,\s*(-?\d+))?\s*\]')
FLT_VEC_RE = re.compile(r'\[\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)(?:\s*,\s*(-?\d+\.\d+))?\s*\]')


def to_crimson_int(r, g, b, is_counter_num=False):
    if r == 0 and g == 0 and b == 0:
        return r, g, b
    # Keep pure white on non-counter particles unless it's the counter number (make counter numbers bright crimson!)
    if r == g == b:
        if is_counter_num and r >= 140:
            return min(255, int(r * 1.05)), int(r * 0.12), int(r * 0.16)
        return r, g, b
    # Remap any green/yellow-green/lime/cyan/blue/purple tint to vivid Tokyo Ghoul Crimson Red!
    if g > r * 0.85 or b > r * 0.85:
        lum = max(r, g, b)
        lo = min(r, g, b)
        nr = min(255, max(120, int(lum * 1.18))) if lum > 45 else int(lum * 1.2)
        ng = int(lo * 0.22)
        nb = int(lo * 0.28)
        return nr, ng, nb
    return r, g, b


def to_crimson_flt(r, g, b, is_counter_num=False):
    if r == 0.0 and g == 0.0 and b == 0.0:
        return r, g, b
    if abs(r - g) < 1e-4 and abs(g - b) < 1e-4:
        if is_counter_num and r >= 0.55:
            return min(1.0, r * 1.05), r * 0.12, r * 0.16
        return r, g, b
    if g > r * 0.85 or b > r * 0.85:
        lum = max(r, g, b)
        lo = min(r, g, b)
        nr = min(1.0, lum * 1.18)
        ng = lo * 0.22
        nb = lo * 0.28
        return round(nr, 4), round(ng, 4), round(nb, 4)
    return r, g, b


def recolor_kv3(kv3_text: str, filename: str) -> str:
    is_counter_num = ("sanity_counter" in filename or "madness_health_bar" in filename)
    out_lines = []
    for line in kv3_text.splitlines():
        ll = line.lower()
        if "color" in ll or "tint" in ll:
            def repl_int(m):
                r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
                a = m.group(4)
                if 0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255:
                    nr, ng, nb = to_crimson_int(r, g, b, is_counter_num)
                    return f"[ {nr}, {ng}, {nb}, {a} ]" if a is not None else f"[ {nr}, {ng}, {nb} ]"
                return m.group(0)

            def repl_flt(m):
                r, g, b = float(m.group(1)), float(m.group(2)), float(m.group(3))
                a = m.group(4)
                if 0.0 <= r <= 2.0 and 0.0 <= g <= 2.0 and 0.0 <= b <= 2.0:
                    nr, ng, nb = to_crimson_flt(r, g, b, is_counter_num)
                    return f"[ {nr}, {ng}, {nb}, {a} ]" if a is not None else f"[ {nr}, {ng}, {nb} ]"
                return m.group(0)

            line = INT_VEC_RE.sub(repl_int, line)
            line = FLT_VEC_RE.sub(repl_flt, line)
        out_lines.append(line)
    return "\n".join(out_lines) + "\n"


def main():
    all_bex = list_vpk_paths(
        DOTA_VPK_DIR,
        lambda s: s.startswith("particles/units/heroes/hero_bex/") and s.endswith(".vpcf_c"),
    )
    targets = [p for p in sorted(all_bex) if Path(p).name.startswith(TARGET_PREFIXES)]
    print(f"Found {len(targets)} Bex skill particles to recolor natively!")

    extracted = extract_from_dota_vpk(DOTA_VPK_DIR, set(targets))
    if TMP_EXTRACT.exists():
        shutil.rmtree(TMP_EXTRACT)
    TMP_EXTRACT.mkdir(parents=True, exist_ok=True)

    out_dir = CONTENT_ADDON / "particles" / "units" / "heroes" / "hero_bex"
    out_dir.mkdir(parents=True, exist_ok=True)

    def decompile_one(rel_path):
        raw = extracted.get(rel_path)
        if not raw:
            return None
        fname = Path(rel_path).name  # xxx.vpcf_c
        tmp_f = TMP_EXTRACT / fname
        tmp_f.write_bytes(raw)
        r = subprocess.run(
            [str(RESOURCE_INFO), "-game", str(DOTA_ROOT / "game" / "dota"), "-i", str(tmp_f), "-b", "DATA", "-baremode"],
            capture_output=True,
            text=True,
        )
        if not r.stdout or "_class" not in r.stdout:
            return None
        recolored = recolor_kv3(r.stdout, fname)
        out_vpcf = out_dir / fname[:-2]  # strip _c -> .vpcf
        out_vpcf.write_text(KV3_HEADER + recolored, encoding="utf-8")
        return str(out_vpcf)

    compiled_inputs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(decompile_one, targets):
            if res:
                compiled_inputs.append(res)

    print(f"Decompiled & recolored {len(compiled_inputs)}/{len(targets)} .vpcf files -> compiling with resourcecompiler.exe ...")
    # Compile in chunks of 60 to stay well under Windows command-line length limit
    ok_total = 0
    for i in range(0, len(compiled_inputs), 60):
        chunk = compiled_inputs[i : i + 60]
        cmd = [str(RESOURCE_COMPILER), "-game", str(DOTA_ROOT / "game" / "dota"), "-i"] + chunk
        r = subprocess.run(cmd, capture_output=True, text=True)
        tail = r.stdout[-300:] if r.stdout else ""
        print(f"  Chunk {i//60 + 1}: rc={r.returncode} | {tail.strip().splitlines()[-2] if tail.strip() else ''}")
        if r.returncode == 0:
            ok_total += len(chunk)

    print(f"\nDONE! Recolored & compiled {ok_total} native Bex particles in {GAME_ADDON / 'particles/units/heroes/hero_bex'}")


if __name__ == "__main__":
    main()
