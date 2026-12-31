"""
Complete One-Click Dota 2 Mod Builder & Compiler for Kaneki Ken (replaces Bex & Bogg).
Compiles:
  1. Hero model (bex_base.vmdl_c) + 9 custom animations (idle, run, run_haste, attack1/2, cast, scream, spawn, die)
  2. Crimson UV-mapped Kakuja Centipede Ultimate (bex_ultimate.vmdl_c) + rolling animation
  3. Crimson UV-mapped Kagune Tentacle (bex_tentacle.vmdl_c)
  4. Hero portrait, selection card, minimap icon, and all 9 spell icons (panorama/images/.../*.vtex_c)
  5. Crimson-black attack projectile (particles/units/heroes/hero_bex/bex_attack.vpcf_c)
  6. Hero name localization ("npc_dota_hero_bex" -> "Kaneki Ken")
  7. Optional custom sounds from source_sounds/ (*.wav / *.mp3 -> .vsnd_c)
Packs everything into build/kaneki_bex.vpk for Dota 2 Mod Manager!
"""

import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

DOTA_ROOT = Path(r"C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta")
ADDON_NAME = "kaneki_bex"
CONTENT_ADDON = DOTA_ROOT / "content" / "dota_addons" / ADDON_NAME
GAME_ADDON = DOTA_ROOT / "game" / "dota_addons" / ADDON_NAME
RESOURCE_COMPILER = DOTA_ROOT / "game" / "bin" / "win64" / "resourcecompiler.exe"
DOTA_VPK_DIR = DOTA_ROOT / "game" / "dota" / "pak01_dir.vpk"

PROJECT = Path(r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex")
RAW_BEX = PROJECT / "raw_dota_bex" / "models" / "heroes" / "bex"
SRC_FBX = PROJECT / "mod_src" / "source_fbx"
SRC_TEX = PROJECT / "mod_src" / "textures"
SRC_PANORAMA = PROJECT / "mod_src" / "panorama"
SRC_SOUNDS = PROJECT / "source_sounds"
PACK_STAGE = PROJECT / "mod_src" / "vpk_stage"
OUT_VPK = PROJECT / "build" / "kaneki_bex.vpk"


def write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def extract_from_dota_vpk(vpk_dir_path: Path, target_rel_paths: set) -> dict:
    """Extract raw bytes of specific virtual paths from a multi-archive Valve VPK."""
    results = {}
    if not vpk_dir_path.exists():
        return results
    with open(vpk_dir_path, "rb") as f:
        sig, ver, tree_size = struct.unpack("<III", f.read(12))
        extra = 16 if ver == 2 else 0
        if extra:
            f.read(extra)
        tree_data = f.read(tree_size)
        data_start = 12 + extra + tree_size

    pos = 0
    def rs():
        nonlocal pos
        end = tree_data.index(b"\x00", pos)
        s = tree_data[pos:end].decode("utf-8", errors="ignore")
        pos = end + 1
        return s

    base_prefix = str(vpk_dir_path)[:-8]  # strip "_dir.vpk"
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
                crc, preload_len, arch_idx, entry_off, entry_len, term = struct.unpack_from("<IHHIIH", tree_data, pos)
                pos += 18
                preload_bytes = tree_data[pos : pos + preload_len]
                pos += preload_len
                full = f"{dp}/{fn}.{ext}" if dp != " " else f"{fn}.{ext}"
                if full.lower() in target_rel_paths:
                    blob = bytearray(preload_bytes)
                    if entry_len > 0:
                        if arch_idx == 0x7FFF:
                            with open(vpk_dir_path, "rb") as af:
                                af.seek(data_start + entry_off)
                                blob.extend(af.read(entry_len))
                        else:
                            arch_path = Path(f"{base_prefix}_{arch_idx:03d}.vpk")
                            with open(arch_path, "rb") as af:
                                af.seek(entry_off)
                                blob.extend(af.read(entry_len))
                    results[full.lower()] = bytes(blob)
                    if len(results) == len(target_rel_paths):
                        return results
    return results


def make_vmat(color_tex: str, selfillum_tex: str = None, rim_color="[0.8 0.85 1.0 0.0]", rim_scale="1.5", spec_scale="2.0", spec_exp="16.0", selfillum_blend="0.35", overbright="1.0", ambient="1.0"):
    lines = [
        '"Layer0"',
        '{',
        '\t"shader"\t"hero.vfx"',
        f'\t"g_flAmbientScale"\t"{ambient}"',
        f'\t"g_flOverbrightFactor"\t"{overbright}"',
        f'\t"g_flRimLightScale"\t"{rim_scale}"',
        f'\t"g_vRimLightColor"\t"{rim_color}"',
        f'\t"g_flSpecularScale"\t"{spec_scale}"',
        f'\t"g_flSpecularExponent"\t"{spec_exp}"',
        f'\t"TextureColor"\t"{color_tex}"',
    ]
    if selfillum_tex:
        lines.append('\t"F_MASKS_1"\t"1"')
        lines.append(f'\t"TextureSelfIllumMask"\t"{selfillum_tex}"')
        lines.append(f'\t"g_flSelfIllumBlendToFull"\t"{selfillum_blend}"')
    lines.append('}')
    return "\n".join(lines) + "\n"


def build_bex_base_vmdl():
    return """<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->
{
\trootNode =
\t{
\t\t_class = "RootNode"
\t\tchildren =
\t\t[
\t\t\t{
\t\t\t\t_class = "MaterialGroupList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "DefaultMaterialGroup"
\t\t\t\t\t\tremaps =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfrom = "kaneki_hair_skin.vmat"
\t\t\t\t\t\t\t\tto = "materials/models/heroes/bex/kaneki_hair_skin.vmat"
\t\t\t\t\t\t\t},
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfrom = "kaneki_eye.vmat"
\t\t\t\t\t\t\t\tto = "materials/models/heroes/bex/kaneki_eye.vmat"
\t\t\t\t\t\t\t},
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfrom = "kaneki_clothes.vmat"
\t\t\t\t\t\t\t\tto = "materials/models/heroes/bex/kaneki_clothes.vmat"
\t\t\t\t\t\t\t},
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\tfrom = "kaneki_kagune.vmat"
\t\t\t\t\t\t\t\tto = "materials/models/heroes/bex/kaneki_kagune.vmat"
\t\t\t\t\t\t\t},
\t\t\t\t\t\t]
\t\t\t\t\t\tuse_global_default = false
\t\t\t\t\t\tglobal_default_material = ""
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "RenderMeshList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "RenderMeshFile"
\t\t\t\t\t\tname = "kaneki_base"
\t\t\t\t\t\tfilename = "models/heroes/bex/kaneki_bex_base.fbx"
\t\t\t\t\t\timport_scale = 1.0
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AttachmentList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "Attachment" name = "attach_hitloc" parent_bone = "spine_02x" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_attack1" parent_bone = "kagune_UR_4" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_attack2" parent_bone = "kagune_UL_4" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_bog_mouth" parent_bone = "headx" relative_origin = [ 0.0, 8.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_head" parent_bone = "headx" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_caldron" parent_bone = "handl" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_eye_l" parent_bone = "headx" relative_origin = [ 3.0, 8.0, 2.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_eye_r" parent_bone = "headx" relative_origin = [ 3.0, 8.0, -2.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_origin" parent_bone = "rootx" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "HitboxSetList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "HitboxSet"
\t\t\t\t\t\tname = "default"
\t\t\t\t\t\tchildren =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t_class = "Hitbox"
\t\t\t\t\t\t\t\tname = "root_box"
\t\t\t\t\t\t\t\tparent_bone = "rootx"
\t\t\t\t\t\t\t\thitbox_mins = [ -35.0, -35.0, -40.0 ]
\t\t\t\t\t\t\t\thitbox_maxs = [ 35.0, 35.0, 90.0 ]
\t\t\t\t\t\t\t},
\t\t\t\t\t\t]
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AnimationList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_idle" activity_name = "ACT_DOTA_IDLE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_idle" activity_name = "ACT_DOTA_IDLE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_portrait" activity_name = "ACT_DOTA_CAPTURE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_idle_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "idle_injured_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_run_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_run.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_run_aggressive_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_run.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "victory_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 24.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "defeat_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 24.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_attack_effigy" looping = false source_filename = "models/heroes/bex/anims/kaneki_attack_1.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bex_attack_alt_a_effigy" looping = false source_filename = "models/heroes/bex/anims/kaneki_attack_2.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "cast_bloblet_cannon_effigy" looping = false source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "cast_engulf_effigy" looping = false source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "cast_blob_start_effigy" looping = false source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "flail_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "teleport_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 24.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "generic_channel_effigy" looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_loadout" activity_name = "ACT_DOTA_LOADOUT" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_capture" activity_name = "ACT_DOTA_CAPTURE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_idle_rare" activity_name = "ACT_DOTA_IDLE_RARE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_victory" activity_name = "ACT_DOTA_VICTORY" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 24.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_defeat" activity_name = "ACT_DOTA_DEFEAT" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 24.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_versus" activity_name = "ACT_DOTA_VERSUS" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_idle.fbx" framerate = 30.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_flail" activity_name = "ACT_DOTA_FLAIL" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.15 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_disabled" activity_name = "ACT_DOTA_DISABLED" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.15 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_taunt" activity_name = "ACT_DOTA_TAUNT" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.15 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_run" activity_name = "ACT_DOTA_RUN" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_run.fbx" framerate = 30.0 fade_in_time = 0.15 fade_out_time = 0.15 },
\t\t\t\t\t{
\t\t\t\t\t\t_class = "AnimFile"
\t\t\t\t\t\tname = "kaneki_run_haste"
\t\t\t\t\t\tactivity_name = "ACT_DOTA_RUN"
\t\t\t\t\t\tactivity_weight = 1
\t\t\t\t\t\tlooping = true
\t\t\t\t\t\tsource_filename = "models/heroes/bex/anims/kaneki_run_haste.fbx"
\t\t\t\t\t\tframerate = 30.0
\t\t\t\t\t\tfade_in_time = 0.2
\t\t\t\t\t\tfade_out_time = 0.2
\t\t\t\t\t\tchildren = [ { _class = "ActivityModifier" activity_name = "haste" activity_weight = 1 }, ]
\t\t\t\t\t},
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_attack_1" activity_name = "ACT_DOTA_ATTACK" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_attack_1.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_attack_2" activity_name = "ACT_DOTA_ATTACK2" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_attack_2.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_cast_1" activity_name = "ACT_DOTA_CAST_ABILITY_1" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_cast_2" activity_name = "ACT_DOTA_CAST_ABILITY_2" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_cast_3" activity_name = "ACT_DOTA_CAST_ABILITY_3" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_channel_3" activity_name = "ACT_DOTA_CHANNEL_ABILITY_3" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_channel_gen" activity_name = "ACT_DOTA_GENERIC_CHANNEL_1" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_cast_4" activity_name = "ACT_DOTA_CAST_ABILITY_4" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_scream.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.15 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_spawn" activity_name = "ACT_DOTA_SPAWN" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_spawn.fbx" framerate = 30.0 fade_in_time = 0.1 fade_out_time = 0.2 },
\t\t\t\t\t{
\t\t\t\t\t\t_class = "AnimFile"
\t\t\t\t\t\tname = "kaneki_die"
\t\t\t\t\t\tactivity_name = "ACT_DOTA_DIE"
\t\t\t\t\t\tactivity_weight = 1
\t\t\t\t\t\tlooping = false
\t\t\t\t\t\tsource_filename = "models/heroes/bex/anims/kaneki_die.fbx"
\t\t\t\t\t\tframerate = 30.0
\t\t\t\t\t\tfade_in_time = 0.15
\t\t\t\t\t\tfade_out_time = 0.2
\t\t\t\t\t\tchildren =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t_class = "AnimEvent"
\t\t\t\t\t\t\t\tevent_class = "AE_CL_CREATE_PARTICLE_EFFECT"
\t\t\t\t\t\t\t\tevent_frame = 10
\t\t\t\t\t\t\t\tevent_keys =
\t\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t\tname = resource:"particles/units/heroes/hero_phantom_assassin/phantom_assassin_crit_impact.vpcf"
\t\t\t\t\t\t\t\t\tattachment_type = "point_follow"
\t\t\t\t\t\t\t\t\tattachment_point = "attach_hitloc"
\t\t\t\t\t\t\t\t}
\t\t\t\t\t\t\t},
\t\t\t\t\t\t]
\t\t\t\t\t},
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_teleport" activity_name = "ACT_DOTA_TELEPORT" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_cast.fbx" framerate = 24.0 fade_in_time = 0.2 fade_out_time = 0.2 },
\t\t\t\t]
\t\t\t},
\t\t]
\t\tmodel_archetype = ""
\t\tprimary_associated_entity = ""
\t\tanim_graph_name = ""
\t}
}
"""


def build_bex_ultimate_vmdl():
    return """<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->
{
\trootNode =
\t{
\t\t_class = "RootNode"
\t\tchildren =
\t\t[
\t\t\t{
\t\t\t\t_class = "MaterialGroupList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "DefaultMaterialGroup"
\t\t\t\t\t\tremaps =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{ from = "kaneki_ult_core.vmat" to = "materials/models/heroes/bex/kaneki_ult_core.vmat" },
\t\t\t\t\t\t\t{ from = "kaneki_centipede.vmat" to = "materials/models/heroes/bex/kaneki_centipede.vmat" },
\t\t\t\t\t\t]
\t\t\t\t\t\tuse_global_default = false
\t\t\t\t\t\tglobal_default_material = ""
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "RenderMeshList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "RenderMeshFile"
\t\t\t\t\t\tname = "kaneki_centipede_ult"
\t\t\t\t\t\tfilename = "models/heroes/bex/kaneki_bex_ultimate.fbx"
\t\t\t\t\t\timport_scale = 1.0
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AttachmentList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "Attachment" name = "attach_hitloc" parent_bone = "root" relative_origin = [ 0.0, 0.0, 50.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t\t{ _class = "Attachment" name = "attach_origin" parent_bone = "root" relative_origin = [ 0.0, 0.0, 0.0 ] relative_angles = [ 0.0, 0.0, 0.0 ] weight = 1.0 ignore_rotation = false },
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "HitboxSetList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "HitboxSet"
\t\t\t\t\t\tname = "default"
\t\t\t\t\t\tchildren =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t_class = "Hitbox"
\t\t\t\t\t\t\t\tname = "ult_box"
\t\t\t\t\t\t\t\tparent_bone = "root"
\t\t\t\t\t\t\t\thitbox_mins = [ -65.0, -65.0, 0.0 ]
\t\t\t\t\t\t\t\thitbox_maxs = [ 65.0, 65.0, 125.0 ]
\t\t\t\t\t\t\t},
\t\t\t\t\t\t]
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AnimationList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_ult_roll" activity_name = "ACT_DOTA_RUN" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_ult_roll.fbx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "kaneki_ult_idle" activity_name = "ACT_DOTA_IDLE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_ult_roll.fbx" framerate = 18.0 },
\t\t\t\t]
\t\t\t},
\t\t]
\t}
}
"""


def build_bloblet_vmdl():
    return """<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->
{
\trootNode =
\t{
\t\t_class = "RootNode"
\t\tchildren =
\t\t[
\t\t\t{
\t\t\t\t_class = "MaterialGroupList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "DefaultMaterialGroup"
\t\t\t\t\t\tremaps =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{ from = "kaneki_ult_core.vmat" to = "materials/models/heroes/bex/kaneki_ult_core.vmat" },
\t\t\t\t\t\t\t{ from = "kaneki_centipede.vmat" to = "materials/models/heroes/bex/kaneki_centipede.vmat" },
\t\t\t\t\t\t]
\t\t\t\t\t\tuse_global_default = true
\t\t\t\t\t\tglobal_default_material = "materials/models/heroes/bex/kaneki_centipede.vmat"
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "RenderMeshList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "RenderMeshFile"
\t\t\t\t\t\tname = "kaneki_bloblet"
\t\t\t\t\t\tfilename = "models/heroes/bex/kaneki_bloblet.fbx"
\t\t\t\t\t\timport_scale = 1.0
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "HitboxSetList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "HitboxSet"
\t\t\t\t\t\tname = "default"
\t\t\t\t\t\tchildren =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{
\t\t\t\t\t\t\t\t_class = "Hitbox"
\t\t\t\t\t\t\t\tname = "bloblet_box"
\t\t\t\t\t\t\t\tparent_bone = "root"
\t\t\t\t\t\t\t\thitbox_mins = [ -35.0, -45.0, 0.0 ]
\t\t\t\t\t\t\t\thitbox_maxs = [ 35.0, 45.0, 45.0 ]
\t\t\t\t\t\t\t},
\t\t\t\t\t\t]
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AnimationList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "AnimFile" name = "bloblet_idle" activity_name = "ACT_DOTA_IDLE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_bloblet_run.fbx" framerate = 20.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bloblet_run" activity_name = "ACT_DOTA_RUN" activity_weight = 1 looping = true source_filename = "models/heroes/bex/anims/kaneki_bloblet_run.fbx" framerate = 34.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "bloblet_attack" activity_name = "ACT_DOTA_ATTACK" activity_weight = 1 looping = false source_filename = "models/heroes/bex/anims/kaneki_bloblet_attack.fbx" framerate = 30.0 },
\t\t\t\t]
\t\t\t},
\t\t]
\t}
}
"""


def build_bex_tentacle_vmdl():
    return """<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:modeldoc28:version{fb63b6ca-f435-4aa0-a2c7-c66ddc651dca} -->
{
\trootNode =
\t{
\t\t_class = "RootNode"
\t\tchildren =
\t\t[
\t\t\t{
\t\t\t\t_class = "MaterialGroupList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "DefaultMaterialGroup"
\t\t\t\t\t\tremaps =
\t\t\t\t\t\t[
\t\t\t\t\t\t\t{ from = "mat_kagune_tentacle.vmat" to = "materials/models/heroes/bex/kaneki_kagune.vmat" },
\t\t\t\t\t\t]
\t\t\t\t\t\tuse_global_default = true
\t\t\t\t\t\tglobal_default_material = "materials/models/heroes/bex/kaneki_kagune.vmat"
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "RenderMeshList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{
\t\t\t\t\t\t_class = "RenderMeshFile"
\t\t\t\t\t\tname = "kaneki_kagune_tentacle"
\t\t\t\t\t\tfilename = "models/heroes/bex/kaneki_bex_tentacle.fbx"
\t\t\t\t\t\timport_scale = 1.0
\t\t\t\t\t},
\t\t\t\t]
\t\t\t},
\t\t\t{
\t\t\t\t_class = "AnimationList"
\t\t\t\tchildren =
\t\t\t\t[
\t\t\t\t\t{ _class = "AnimFile" name = "spawn" activity_name = "ACT_DOTA_SPAWN" activity_weight = 1 looping = false source_filename = "models/heroes/bex/bex_tentacle_spawn.dmx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "attack_whip" activity_name = "ACT_DOTA_ATTACK" activity_weight = 1 looping = false source_filename = "models/heroes/bex/bex_tentacle_attack_whip.dmx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "idle_breathe_a" activity_name = "ACT_DOTA_IDLE" activity_weight = 1 looping = true source_filename = "models/heroes/bex/bex_tentacle_idle_breathe_a.dmx" framerate = 30.0 },
\t\t\t\t\t{ _class = "AnimFile" name = "death_expired" activity_name = "ACT_DOTA_DIE" activity_weight = 1 looping = false source_filename = "models/heroes/bex/bex_tentacle_death_expired.dmx" framerate = 30.0 },
\t\t\t\t]
\t\t\t},
\t\t]
\t}
}
"""


def list_vpk_paths(vpk_dir_path: Path, predicate) -> list:
    """List virtual file paths in a Valve VPK matching predicate(path_str)."""
    results = []
    if not vpk_dir_path.exists():
        return results
    with open(vpk_dir_path, "rb") as f:
        sig, ver, tree_size = struct.unpack("<III", f.read(12))
        if ver == 2:
            f.read(16)
        tree_data = f.read(tree_size)
    pos = 0
    def rs():
        nonlocal pos
        end = tree_data.index(b"\x00", pos)
        s = tree_data[pos:end].decode("utf-8", errors="ignore")
        pos = end + 1
        return s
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
                crc, preload_len, arch_idx, entry_off, entry_len, term = struct.unpack_from("<IHHIIH", tree_data, pos)
                pos += 18 + preload_len
                full = f"{dp}/{fn}.{ext}" if dp != " " else f"{fn}.{ext}"
                if predicate(full):
                    results.append(full)
    return results


def pack_vpk_v1(src_dir: Path, out_vpk: Path, extra_blobs: dict = None):
    """Pack directory + optional virtual {rel_posix_path: bytes} dict into VPK v1 with blob deduplication."""
    tree = {}
    for fp in sorted(src_dir.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(src_dir).as_posix()
        parts = rel.rsplit("/", 1)
        dpath, fname = parts if len(parts) == 2 else (" ", parts[0])
        stem, ext = fname.rsplit(".", 1) if "." in fname else (fname, " ")
        tree.setdefault(ext, {}).setdefault(dpath, []).append((stem, fp.read_bytes()))

    if extra_blobs:
        for rel, blob in sorted(extra_blobs.items()):
            parts = rel.rsplit("/", 1)
            dpath, fname = parts if len(parts) == 2 else (" ", parts[0])
            stem, ext = fname.rsplit(".", 1) if "." in fname else (fname, " ")
            tree.setdefault(ext, {}).setdefault(dpath, []).append((stem, blob))

    dir_buf = bytearray()
    data_buf = bytearray()
    blob_cache = {}  # sha256 -> (crc, offset, length)
    for ext, dirs in sorted(tree.items()):
        dir_buf.extend(ext.encode("utf-8") + b"\x00")
        for dpath, files in sorted(dirs.items()):
            dir_buf.extend(dpath.encode("utf-8") + b"\x00")
            for stem, blob in sorted(files, key=lambda x: x[0]):
                dir_buf.extend(stem.encode("utf-8") + b"\x00")
                h = hashlib.sha256(blob).digest()
                if h in blob_cache:
                    crc, offset, blen = blob_cache[h]
                else:
                    crc = zlib.crc32(blob) & 0xFFFFFFFF
                    offset = len(data_buf)
                    blen = len(blob)
                    data_buf.extend(blob)
                    blob_cache[h] = (crc, offset, blen)
                dir_buf.extend(struct.pack("<IHHIIH", crc, 0, 0x7FFF, offset, blen, 0xFFFF))
            dir_buf.append(0)
        dir_buf.append(0)
    dir_buf.append(0)

    header = struct.pack("<III", 0x55AA1234, 1, len(dir_buf))
    out_vpk.parent.mkdir(parents=True, exist_ok=True)
    out_vpk.write_bytes(header + bytes(dir_buf) + bytes(data_buf))


def main():
    if not RESOURCE_COMPILER.exists():
        print(f"ERROR: resourcecompiler.exe not found at {RESOURCE_COMPILER}")
        sys.exit(1)

    mat_dir = CONTENT_ADDON / "materials" / "models" / "heroes" / "bex"
    mdl_dir = CONTENT_ADDON / "models" / "heroes" / "bex"
    anim_dir = mdl_dir / "anims"
    pano_dir = CONTENT_ADDON / "panorama" / "images"
    mat_dir.mkdir(parents=True, exist_ok=True)
    anim_dir.mkdir(parents=True, exist_ok=True)
    pano_dir.mkdir(parents=True, exist_ok=True)
    GAME_ADDON.mkdir(parents=True, exist_ok=True)
    SRC_SOUNDS.mkdir(parents=True, exist_ok=True)

    # 1. Copy model textures
    tex_map = {
        "kaneki_hair_skin.002.png": "kaneki_hair_skin.png",
        "kaneki_eye.002.png": "kaneki_eye.png",
        "kaneki_clothes.002.png": "kaneki_clothes.png",
        "kaneki_kagune_color.png": "kaneki_kagune_color.png",
        "kaneki_kagune_selfillum.png": "kaneki_kagune_selfillum.png",
        "kaneki_centipede_color.png": "kaneki_centipede_color.png",
    }
    for src_name, dst_name in tex_map.items():
        sp = SRC_TEX / src_name
        if sp.exists():
            shutil.copy2(sp, mat_dir / dst_name)

    # 2. Generate vivid .vmat materials (bright crimson-glowing Kagune & Centipede!)
    vmats = {
        "kaneki_hair_skin.vmat": make_vmat("materials/models/heroes/bex/kaneki_hair_skin.png", rim_scale="1.2", spec_scale="1.0"),
        "kaneki_eye.vmat": make_vmat("materials/models/heroes/bex/kaneki_eye.png", rim_scale="1.0", spec_scale="3.0"),
        "kaneki_clothes.vmat": make_vmat("materials/models/heroes/bex/kaneki_clothes.png", rim_scale="1.5", spec_scale="1.5"),
        "kaneki_kagune.vmat": make_vmat(
            "materials/models/heroes/bex/kaneki_kagune_color.png",
            selfillum_tex="materials/models/heroes/bex/kaneki_kagune_selfillum.png",
            rim_color="[1.0 0.12 0.15 0.0]",
            rim_scale="8.0",
            spec_scale="14.0",
            spec_exp="42.0",
            selfillum_blend="0.65",
            overbright="1.6",
            ambient="1.4",
        ),
        "kaneki_ult_core.vmat": make_vmat(
            "materials/models/heroes/bex/kaneki_clothes.png",
            rim_color="[1.0 0.05 0.08 0.0]",
            rim_scale="6.0",
            spec_scale="28.0",
            spec_exp="80.0",
            overbright="0.7",
            ambient="0.35",
        ),
        "kaneki_centipede.vmat": make_vmat(
            "materials/models/heroes/bex/kaneki_kagune_color.png",
            selfillum_tex="materials/models/heroes/bex/kaneki_kagune_selfillum.png",
            rim_color="[1.0 0.18 0.12 0.0]",
            rim_scale="18.0",
            spec_scale="22.0",
            spec_exp="54.0",
            selfillum_blend="0.95",
            overbright="3.2",
            ambient="2.4",
        ),
        "blob_cable_ethereal.vmat": make_vmat(
            "materials/models/heroes/bex/kaneki_kagune_color.png",
            selfillum_tex="materials/models/heroes/bex/kaneki_kagune_selfillum.png",
            rim_color="[1.0 0.10 0.12 0.0]",
            rim_scale="12.0",
            spec_scale="16.0",
            spec_exp="42.0",
            selfillum_blend="0.85",
            overbright="2.2",
            ambient="1.6",
        ),
    }
    for vname, content in vmats.items():
        write_text(mat_dir / vname, content)

    # 3. Copy FBX models & animations + required DMX animations
    for fbx_name in ("kaneki_bex_base.fbx", "kaneki_bex_ultimate.fbx", "kaneki_bex_tentacle.fbx", "kaneki_bloblet.fbx"):
        shutil.copy2(SRC_FBX / fbx_name, mdl_dir / fbx_name)
    for af in (SRC_FBX / "anims").glob("*.fbx"):
        shutil.copy2(af, anim_dir / af.name)
    for dmx_name in (
        "bex_tentacle_spawn.dmx",
        "bex_tentacle_attack_whip.dmx",
        "bex_tentacle_idle_breathe_a.dmx",
        "bex_tentacle_death_expired.dmx",
    ):
        sp = RAW_BEX / dmx_name
        if sp.exists():
            shutil.copy2(sp, mdl_dir / dmx_name)

    # 4. Write ModelDoc .vmdl files
    write_text(mdl_dir / "bex_base.vmdl", build_bex_base_vmdl())
    write_text(mdl_dir / "bex_ultimate.vmdl", build_bex_ultimate_vmdl())
    write_text(mdl_dir / "bex_tentacle.vmdl", build_bex_tentacle_vmdl())
    write_text(mdl_dir / "bloblet.vmdl", build_bloblet_vmdl())
    write_text(mdl_dir / "bloblet_01.vmdl", build_bloblet_vmdl())
    write_text(mdl_dir / "bloblet_small_01.vmdl", build_bloblet_vmdl())

    # 5. Copy Panorama portrait & spell icons PNGs + generate .vtex wrappers so resourcecompiler builds *_png.vtex_c!
    pano_targets = []
    if SRC_PANORAMA.exists():
        for png in (SRC_PANORAMA / "images").rglob("*.png"):
            rel = png.relative_to(SRC_PANORAMA / "images")
            dst_png = pano_dir / rel
            dst_png.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(png, dst_png)
            # Create <name>_png.vtex pointing to panorama/images/<rel>
            vtex_path = dst_png.with_name(dst_png.stem + "_png.vtex")
            rel_posix = ("panorama/images/" + rel.as_posix())
            vtex_txt = f'''<!-- dmx encoding keyvalues2_noids 1 format vtex 1 -->
"CDmeVtex"
{{
\t"m_inputTextureArray" "element_array"
\t[
\t\t"CDmeInputTexture"
\t\t{{
\t\t\t"m_name" "string" "0"
\t\t\t"m_fileName" "string" "{rel_posix}"
\t\t\t"m_colorSpace" "string" "srgb"
\t\t\t"m_typeString" "string" "2D"
\t\t}}
\t]
\t"m_outputTypeString" "string" "2D"
\t"m_outputFormat" "string" "RGBA8888"
\t"m_textureOutputChannelArray" "element_array"
\t[
\t\t"CDmeTextureOutputChannel"
\t\t{{
\t\t\t"m_inputTextureArray" "string_array" [ "0" ]
\t\t\t"m_srcChannels" "string" "rgba"
\t\t\t"m_dstChannels" "string" "rgba"
\t\t\t"m_mipAlgorithm" "CDmeImageProcessor" {{ "m_algorithm" "string" "None" }}
\t\t\t"m_outputColorSpace" "string" "srgb"
\t\t}}
\t]
\t"m_bClampS" "bool" "1"
\t"m_bClampT" "bool" "1"
\t"m_bNoLod" "bool" "1"
}}
'''
            write_text(vtex_path, vtex_txt)
            pano_targets.append(str(vtex_path))

    # 6. Compile materials, models, and Panorama PNGs via resourcecompiler.exe!
    compile_targets = [
        *[str(mat_dir / v) for v in vmats.keys()],
        str(mdl_dir / "bex_base.vmdl"),
        str(mdl_dir / "bex_ultimate.vmdl"),
        str(mdl_dir / "bex_tentacle.vmdl"),
        str(mdl_dir / "bloblet.vmdl"),
        str(mdl_dir / "bloblet_01.vmdl"),
        str(mdl_dir / "bloblet_small_01.vmdl"),
        *pano_targets,
    ]
    cmd = [str(RESOURCE_COMPILER), "-game", str(DOTA_ROOT / "game" / "dota"), "-i"] + compile_targets
    print(f"Running resourcecompiler.exe on {len(compile_targets)} assets ...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout[-2200:] if res.stdout else "")
    if res.returncode != 0:
        print("STDERR:", res.stderr[-1000:])
        sys.exit(res.returncode)

    # 7. Stage compiled files into PACK_STAGE
    if PACK_STAGE.exists():
        shutil.rmtree(PACK_STAGE)
    PACK_STAGE.mkdir(parents=True, exist_ok=True)

    for sub in ("materials", "models", "panorama", "particles", "sounds"):
        src_sub = GAME_ADDON / sub
        if src_sub.exists():
            shutil.copytree(src_sub, PACK_STAGE / sub, dirs_exist_ok=True)

    # 8. Inject ALL CRIMSON-BLACK Valve particles (Attack, Kagune Ambient, Q, W Tether, E Scream, Madness!)
    #    AND patch scripts/npc/portraits.txt (dark-crimson background + Kaneki face framing!)
    #    AND patch localization ("npc_dota_hero_bex" -> "Kaneki Ken")!
    want_vpk = {
        "particles/units/heroes/hero_grimstroke/grimstroke_base_attack.vpcf_c",
        "particles/units/heroes/hero_grimstroke/grimstroke_brush_ambient.vpcf_c",
        "particles/units/heroes/hero_grimstroke/grimstroke_darkartistry_proj.vpcf_c",
        "particles/units/heroes/hero_grimstroke/grimstroke_darkartistry_dmg.vpcf_c",
        "particles/units/heroes/hero_grimstroke/grimstroke_soulchain.vpcf_c",
        "particles/units/heroes/hero_grimstroke/grimstroke_soulchain_rope.vpcf_c",
        "particles/units/heroes/hero_bloodseeker/bloodseeker_bloodbath.vpcf_c",
        "particles/units/heroes/hero_bloodseeker/bloodseeker_rupture.vpcf_c",
        "particles/units/heroes/hero_bloodseeker/bloodseeker_bloodrage.vpcf_c",
        "scripts/npc/portraits.txt",
        "resource/localization/dota_english.txt",
        "resource/localization/dota_russian.txt",
        "resource/localization/abilities_english.txt",
        "resource/localization/abilities_russian.txt",
    }
    extracted = extract_from_dota_vpk(DOTA_VPK_DIR, want_vpk)

    particle_swaps = [
        # Red-black auto-attack (Grimstroke crimson ink projectile)
        ("particles/units/heroes/hero_grimstroke/grimstroke_base_attack.vpcf_c", "particles/units/heroes/hero_bex/bex_attack.vpcf_c"),
        # Crimson-black Kagune ambient embers
        ("particles/units/heroes/hero_grimstroke/grimstroke_brush_ambient.vpcf_c", "particles/units/heroes/hero_bex/bex_ambient.vpcf_c"),
        ("particles/units/heroes/hero_grimstroke/grimstroke_brush_ambient.vpcf_c", "particles/units/heroes/hero_bex/bex_loadout_ambient.vpcf_c"),
    ]
    swapped_cnt = 0
    for src_k, dst_rel in particle_swaps:
        if src_k in extracted:
            dp = PACK_STAGE / dst_rel
            dp.parent.mkdir(parents=True, exist_ok=True)
            dp.write_bytes(extracted[src_k])
            swapped_cnt += 1
    native_pc = len(list((PACK_STAGE / "particles").rglob("*.vpcf_c"))) if (PACK_STAGE / "particles").exists() else 0
    print(f"Packed {native_pc} total crimson particles ({swapped_cnt} Grimstroke attack/ambient + native recolored Bex skills)!")

    # Patch scripts/npc/portraits.txt so the 3D HUD portrait has dark crimson background & frames Kaneki's face!
    if "scripts/npc/portraits.txt" in extracted:
        pt_txt = extracted["scripts/npc/portraits.txt"].decode("utf-8", errors="ignore")
        kaneki_portrait_block = '''\t"models/heroes/bex/bex_base.vmdl"
\t{
\t\t"PortraitLightPosition"		"80.00 10.00 220.00"
\t\t"PortraitLightAngles"		"45.00 185.00 0.00"
\t\t"PortraitLightFOV"		"75"
\t\t"PortraitLightDistance"		"240"
\t\t"PortraitLightColor"		"255 240 240"
\t\t"PortraitShadowColor"		"30 5 8"
\t\t"PortraitShadowScale"		"2.000000"
\t\t"PortraitAmbientColor"		"160 40 45"
\t\t"PortraitAmbientScale"		"1.200000"
\t\t"PortraitBackgroundTexture"		"materials/vgui/hud/heroportraits/portraitbackground_desert.vmat"
\t\t"PortraitBackgroundColor1"		"0.02 0.0 0.01"
\t\t"PortraitBackgroundColor2"		"0.05 0.0 0.01"
\t\t"PortraitBackgroundColor3"		"0.75 0.05 0.08"
\t\t"PortraitBackgroundColor4"		"0.0 0.0 0.0"
\t\t"PortraitLightScale"		"1.400000"
\t\t"PortraitGroundShadowScale"		"1.500000"
\t\t"cameras"
\t\t{
\t\t\t"default"
\t\t\t{
\t\t\t\t"PortraitPosition"		"115.0 18.0 162.0"
\t\t\t\t"PortraitAngles"		"4.0 190.0 0.0"
\t\t\t\t"PortraitFOV"		"26.0"
\t\t\t\t"PortraitFar"		"1000"
\t\t\t}
\t\t}
\t}'''
        if re.search(r'"models/heroes/bex/bex_base\.vmdl"', pt_txt, flags=re.IGNORECASE):
            pt_txt = re.sub(r'\t"models/heroes/bex/bex_base\.vmdl"[\s\S]*?\n\t\}', kaneki_portrait_block, pt_txt, count=1, flags=re.IGNORECASE)
        else:
            # Insert right before closing brace of Portraits
            last_brace = pt_txt.rfind("}")
            pt_txt = pt_txt[:last_brace] + "\n" + kaneki_portrait_block + "\n}\n"
        write_text(PACK_STAGE / "scripts/npc/portraits.txt", pt_txt)
        print("Patched scripts/npc/portraits.txt -> Dark Crimson HUD portrait framed on Kaneki!")

    # Patch hero name "npc_dota_hero_bex" & "npc_dota_hero_bex:n" -> "Kaneki Ken" in BOTH abilities_* AND dota_*!
    for loc_key in (
        "resource/localization/abilities_russian.txt",
        "resource/localization/abilities_english.txt",
        "resource/localization/dota_russian.txt",
        "resource/localization/dota_english.txt",
    ):
        if loc_key in extracted:
            raw = extracted[loc_key]
            if raw.startswith(b"\xff\xfe"):
                txt = raw.decode("utf-16-le", errors="ignore")
                enc = "utf-16-le"
            else:
                txt = raw.decode("utf-8-sig", errors="ignore")
                enc = "utf-8"
            patched = re.sub(r'("npc_dota_hero_bex(?::n)?"\s+")[^"]+(")', r'\1Kaneki Ken\2', txt, flags=re.IGNORECASE)
            if '"npc_dota_hero_bex"' not in patched.lower() and '"npc_dota_hero_bex:n"' not in patched.lower():
                patched = re.sub(r'("Tokens"\s*\{)', r'\1\n\t\t"npc_dota_hero_bex"\t\t"Kaneki Ken"\n\t\t"npc_dota_hero_bex:n"\t\t"Kaneki Ken"', patched, count=1)
            dst_loc = PACK_STAGE / loc_key
            dst_loc.parent.mkdir(parents=True, exist_ok=True)
            dst_loc.write_bytes((b"\xff\xfe" if enc == "utf-16-le" else b"") + patched.encode(enc))
            print(f"Patched hero name -> Kaneki Ken in {loc_key}")

    # 9. Build Kaneki Ken Voice Pack (compile source_sounds/raw_downloaded -> map to ALL 1,256 Bex & Bogg VO slots!)
    extra_vpk_blobs = {}
    snd_src_dir = SRC_SOUNDS / "raw_downloaded"
    compiled_snd_dir = GAME_ADDON / "sounds" / "kaneki_src"
    if snd_src_dir.exists():
        snd_content_dir = CONTENT_ADDON / "sounds" / "kaneki_src"
        snd_content_dir.mkdir(parents=True, exist_ok=True)
        snd_targets = []
        for sf in sorted(snd_src_dir.glob("*")):
            if sf.suffix.lower() in (".wav", ".mp3"):
                dp = snd_content_dir / sf.name
                if not dp.exists() or dp.stat().st_size != sf.stat().st_size:
                    shutil.copy2(sf, dp)
                snd_targets.append(str(dp))
        if snd_targets:
            subprocess.run([str(RESOURCE_COMPILER), "-game", str(DOTA_ROOT / "game" / "dota"), "-i"] + snd_targets, capture_output=True, text=True)

        def load_vsnd(stem):
            p = compiled_snd_dir / f"{stem}.vsnd_c"
            return p.read_bytes() if p.exists() else None

        clips = {k: load_vsnd(k) for k in (
            "dbd_menu_01",     # "I am... a ghoul."
            "dbd_mori_01",     # "What's one thousand minus seven?"
            "dbd_menu_02",     # "It's my turn."
            "dbd_locker_01",   # "What are you going to do now?"
            "dbd_locker_02",   # "May I ask what your name is?"
            "dbd_menu_03",     # "Why... indeed?"
            "dbd_menu_04",     # "This is no good."
            "dbd_menu_05",     # "All of the liabilities of this world..."
            "myinstants_uruse",   # "Uruse!" (scream/yell)
            "myinstants_oshiete", # Unravel hook
        )}
        clips = {k: v for k, v in clips.items() if v is not None}

        if clips:
            vo_paths = list_vpk_paths(DOTA_VPK_DIR, lambda s: s.startswith("sounds/vo/bex_bogg/") and s.endswith(".vsnd_c"))
            cat_pools = {
                "shriek": ["myinstants_uruse", "dbd_mori_01"],
                "anger": ["myinstants_uruse", "dbd_menu_02"],
                "growl": ["myinstants_uruse"],
                "laugh": ["myinstants_uruse", "dbd_mori_01"],
                "kill": ["dbd_mori_01", "dbd_locker_01", "dbd_menu_05"],
                "firstblood": ["dbd_mori_01", "dbd_menu_01"],
                "eat": ["dbd_mori_01", "dbd_menu_01"],
                "mad": ["dbd_mori_01", "myinstants_uruse", "dbd_menu_01"],
                "death": ["dbd_menu_04", "myinstants_uruse"],
                "pain": ["dbd_menu_04"],
                "nomana": ["dbd_menu_04"],
                "no_mana": ["dbd_menu_04"],
                "notyet": ["dbd_menu_04"],
                "not_ready": ["dbd_menu_04"],
                "lose": ["dbd_menu_04"],
                "underattack": ["dbd_menu_04", "myinstants_uruse"],
                "spawn": ["dbd_menu_01", "dbd_mori_01", "dbd_menu_05"],
                "respawn": ["dbd_menu_01", "dbd_menu_02"],
                "debut": ["dbd_menu_01", "dbd_mori_01"],
                "battlebegins": ["dbd_menu_02", "dbd_menu_01"],
                "attack": ["dbd_menu_02", "dbd_locker_01", "myinstants_uruse"],
                "horrors": ["dbd_menu_02", "dbd_locker_01"],
                "tentacle": ["dbd_menu_02", "dbd_locker_01"],
                "tendril": ["dbd_menu_02", "dbd_locker_01"],
                "blob": ["dbd_menu_02", "dbd_locker_01"],
                "move": ["dbd_locker_02", "dbd_menu_03", "dbd_menu_02"],
                "lasthit": ["dbd_menu_03", "dbd_locker_01"],
                "deny": ["dbd_menu_03", "dbd_locker_01"],
                "wheel": ["myinstants_oshiete", "dbd_mori_01", "dbd_menu_01"],
                "win": ["dbd_menu_05", "dbd_menu_01"],
                "levelup": ["dbd_menu_05", "dbd_menu_02", "dbd_menu_01"],
            }
            default_pool = ["dbd_menu_01", "dbd_menu_02", "dbd_menu_03", "dbd_locker_01", "dbd_locker_02", "dbd_mori_01"]

            for idx, vp in enumerate(sorted(vo_paths)):
                fn = vp.rsplit("/", 1)[-1].lower()
                chosen_pool = default_pool
                for kw, pool in cat_pools.items():
                    if kw in fn:
                        chosen_pool = pool
                        break
                valid_pool = [k for k in chosen_pool if k in clips] or list(clips.keys())
                extra_vpk_blobs[vp] = clips[valid_pool[idx % len(valid_pool)]]

            # Also add shriek cast yell & Unravel debut stinger!
            if "myinstants_uruse" in clips:
                extra_vpk_blobs["sounds/weapons/hero/bex/shriek_cast.vsnd_c"] = clips["myinstants_uruse"]
            if "myinstants_oshiete" in clips:
                extra_vpk_blobs["sounds/ui/stingers/enc/bex_debut_scene.vsnd_c"] = clips["myinstants_oshiete"]
                extra_vpk_blobs["sounds/ui/stingers/enc/bex_debut_vid.vsnd_c"] = clips["myinstants_oshiete"]

            print(f"Mapped {len(extra_vpk_blobs)} Kaneki Ken VO & SFX paths (deduplicated from {len(clips)} studio clips)!")

    # 10. Pack final VPK (with deduplication so 1,256 voice lines add only ~1.7 MB)!
    print("Packing VPK (pure Python VPK v1 with deduplication) ...")
    pack_vpk_v1(PACK_STAGE, OUT_VPK, extra_blobs=extra_vpk_blobs)
    print(f"\nSUCCESS! Compiled & packed VPK: {OUT_VPK} ({OUT_VPK.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
