"""
Generate seamless 512x512 organic crimson-black Rinkaku Kagune & Kakuja Centipede textures
for Dota 2 Source 2 (.vmat -> .vtex_c). Uses pure Python + zlib (zero external deps!).
"""

import math
import os
import struct
import zlib

OUT_DIR = r"C:\Users\dimaa\.gemini\antigravity\scratch\dota-kaneki-bex\mod_src\textures"
os.makedirs(OUT_DIR, exist_ok=True)


def write_png(path, width, height, rgb_bytes):
    def chunk(ctype, data):
        c = ctype + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb_bytes[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print("Generated:", path)


def fbm_periodic(u, v, seed=0.0):
    """Seamless periodic organic vein/scale noise in [0, 1]."""
    val = 0.0
    amp = 0.5
    freqs = [(2, 3), (4, 6), (8, 12), (16, 20)]
    for fx, fy in freqs:
        a = u * 2.0 * math.pi * fx + seed
        b = v * 2.0 * math.pi * fy - seed * 0.7
        n = 0.5 + 0.5 * math.sin(a + 1.3 * math.cos(b)) * math.cos(b - 1.1 * math.sin(a))
        val += amp * n
        amp *= 0.5
    return max(0.0, min(1.0, val))


def generate_all():
    W, H = 512, 512
    kag_col = bytearray(W * H * 3)
    kag_em = bytearray(W * H * 3)
    cent_col = bytearray(W * H * 3)

    for y in range(H):
        v = y / H
        for x in range(W):
            u = x / W
            n = fbm_periodic(u, v, seed=1.7)
            vein = abs(math.sin((u * 6.0 + n * 2.4) * math.pi))
            vein_glow = max(0.0, 1.0 - vein * 3.8) ** 2

            # Kagune color: deep obsidian-crimson base + glossy blood-red muscle + bright crimson veins
            t = max(0.0, min(1.0, (n - 0.30) / 0.55))
            r = int(min(255, 18 + 165 * t + 95 * vein_glow))
            g = int(min(255, 3 + 12 * t + 18 * vein_glow))
            b = int(min(255, 6 + 18 * t + 24 * vein_glow))
            idx = (y * W + x) * 3
            kag_col[idx] = r
            kag_col[idx + 1] = g
            kag_col[idx + 2] = b

            # Self-illum mask (glowing crimson veins)
            em = int(min(255, vein_glow * 240 + max(0.0, (n - 0.68) / 0.32) * 120))
            kag_em[idx] = em
            kag_em[idx + 1] = em
            kag_em[idx + 2] = em

            # Centipede chitin: darker obsidian armor with sharp glowing red cracks
            tc = max(0.0, min(1.0, (n - 0.38) / 0.50))
            cr = int(min(255, 12 + 115 * tc + 110 * vein_glow))
            cg = int(min(255, 2 + 8 * tc + 12 * vein_glow))
            cb = int(min(255, 5 + 12 * tc + 16 * vein_glow))
            cent_col[idx] = cr
            cent_col[idx + 1] = cg
            cent_col[idx + 2] = cb

    write_png(os.path.join(OUT_DIR, "kaneki_kagune_color.png"), W, H, kag_col)
    write_png(os.path.join(OUT_DIR, "kaneki_kagune_selfillum.png"), W, H, kag_em)
    write_png(os.path.join(OUT_DIR, "kaneki_centipede_color.png"), W, H, cent_col)


if __name__ == "__main__":
    generate_all()
