#!/usr/bin/env python3
"""Vật liệu textures of the owner's WC tile 26/11: "Gạch terrazzo trắng 30×60 porcelain mờ (ảnh chủ nhà 26/11)".

Usage:  make_tile_terrazzo.py <tex_dir>        → <tex_dir>/gach_terrazzo_san_3060.jpg + gach_terrazzo_tuong_3060.jpg
        (import: write_all(tex_dir) → {name: 'written' | 'unchanged'}; make_floor() / make_wall() → PIL images)

  gach_terrazzo_san_3060.jpg   floor, 1024² px = one 0,6 × 0,6 m patch (≈0,59 mm/px), seamless, NO grout
                               (texture_scale_m [0.6, 0.6]; the viewer draws the 2 mm joints as floor-piece geometry)
  gach_terrazzo_tuong_3060.jpg walls, 1024² px = 1,2 × 1,2 m (≈1,17 mm/px): 2 tiles wide × 4 tiles high of 600 wide ×
                               300 high (laid horizontally, stack bond) with 2 mm light-grey grout centred on the joints
                               (u = 0 / 0,6 m, v = 0 / 0,3 / 0,6 / 0,9 m → joints on whole multiples of 0,3 m in world z,
                               i.e. on +3,60 / +7,20), texture_scale_m [1.2, 1.2]; seamless.

Look sampled from the owner's photo inbox/photo_2473.jpg ("30x60 Matt Porcelain"): off-white matt body (photo
≈ #DCDCD7 under shop light → albedo #ECEAE5) with very subtle mottling, sparse irregular angular chips 4–20 mm
(black, mid grey, rust orange, a few light grey – counts/sizes measured on the photo, see CHIPS) and many fine black specks
0,5–1,5 mm (+ a few faint white ones). Wall mean ≈ #E9E7E2 (= the material colour); the floor texture is ×0,86
(see FLOOR_GAIN). Deterministic (fixed seeds, no time
input): the same PIL/numpy give byte-identical JPEGs. Chips are drawn 3× supersampled (anti-aliased edges) and wrapped
around the patch edges; mottle = FFT-filtered periodic noise → both textures tile without seams.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

FLOOR = 'gach_terrazzo_san_3060.jpg'
WALL = 'gach_terrazzo_tuong_3060.jpg'
NPX = 1024
SS = 3                                   # supersampling of the chip / speck layer
BASE = np.array([236.0, 234.0, 229.0])   # #ECEAE5 off-white body
GROUT = np.array([199.0, 198.0, 193.0])  # light-grey grout
JOINT_MM = 2.0
# ×0,86 on the FLOOR texture only (like make_tile_60415.py ×0,84): in the viewer's Vật liệu lighting an up-facing
# #E9E7E2 texture renders clipped white (80 % of the floor pixels = 255 in wc5/shots3d/terr2611/M_D_floor_vl.png,
# review 26/11) while the walls render ≈ #F1F0EA; darkened, the floor reads off-white like the walls of the same tile.
FLOOR_GAIN = 0.86
# (count per m², size range = longest dimension mm, beta(a, b) size skew, sRGB colour, shade jitter) – measured on
# photo_2473 (0,175 m² of tile): black ≈ 270 bits ≥ 3,5 mm/m² (median 6 mm, a few 15–18 mm), orange ≈ 57/m² (7–25 mm,
# median ≈ 17 mm), grey chips ≈ 70/m²; coverage black ≈ 1,4 %, orange ≈ 0,9 %, grey ≈ 1,2 %
CHIPS = [
    (180, (3.5, 18.0), (1.2, 2.6), (43, 43, 43), 6),       # black #2B2B2B
    (57, (6.0, 22.0), (1.6, 1.6), (192, 97, 43), 8),       # rust orange #C0612B
    (90, (5.0, 20.0), (1.3, 2.0), (169, 169, 166), 6),     # mid grey #A9A9A6
    (35, (4.0, 14.0), (1.3, 2.0), (208, 208, 204), 4),     # light grey
]
SPECKS = [
    (1100, (0.5, 1.5), (40, 40, 40), 8),       # fine black specks
    (300, (0.5, 1.0), (250, 249, 246), 2),     # faint white specks
]


def _smooth_noise(rng, n, sigma_px):
    """Periodic (seamless) gaussian-filtered noise, unit std."""
    f = np.fft.fft2(rng.normal(0, 1, (n, n)))
    k = np.fft.fftfreq(n)
    g = np.exp(-2 * np.pi ** 2 * sigma_px ** 2 * (k[:, None] ** 2 + k[None, :] ** 2))
    a = np.real(np.fft.ifft2(f * g))
    return a / (a.std() + 1e-12)


def _chip_poly(rng, d_px):
    """Irregular angular chip (4–7 corners), longest dimension ≈ d_px, centred at 0."""
    k = int(rng.integers(4, 8))
    ang = np.sort((np.arange(k) + rng.uniform(-0.35, 0.35, k)) * 2 * np.pi / k + rng.uniform(0, 2 * np.pi))
    rad = rng.uniform(0.62, 1.0, k)
    x, y = np.cos(ang) * rad, np.sin(ang) * rad * rng.uniform(0.55, 1.0)
    rot = rng.uniform(0, np.pi)
    x, y = x * np.cos(rot) - y * np.sin(rot), x * np.sin(rot) + y * np.cos(rot)
    span = max(x.max() - x.min(), y.max() - y.min())
    return np.stack([x, y], 1) * (d_px / span)


def terrazzo(size_m, seed, npx=NPX):
    """Seamless terrazzo field (float RGB, 0..255) covering size_m × size_m."""
    rng = np.random.default_rng(seed)
    mm_px = size_m * 1000.0 / npx
    img = np.tile(BASE, (npx, npx, 1))
    # very subtle mottling: broad clouds (≈4 cm) + finer cloud (≈5 mm), warm/cool hardly varies
    m = 1.6 * _smooth_noise(rng, npx, 40.0 / mm_px) + 0.9 * _smooth_noise(rng, npx, 5.0 / mm_px)
    img += m[..., None] * np.array([1.0, 1.0, 1.05])
    # chips + specks on a 3× layer, premultiplied (black background) + coverage mask
    S = npx * SS
    s_mm = mm_px / SS
    col = Image.new('RGB', (S, S), (0, 0, 0))
    cov = Image.new('L', (S, S), 0)
    dc, da = ImageDraw.Draw(col), ImageDraw.Draw(cov)
    area = size_m * size_m
    items = []
    for cnt, (d0, d1), (ba, bb), c, jit in CHIPS:
        for _ in range(int(round(cnt * area))):
            d = d0 + (d1 - d0) * rng.beta(ba, bb)
            items.append(('chip', d, c, jit))
    for cnt, (d0, d1), c, jit in SPECKS:
        for _ in range(int(round(cnt * area))):
            items.append(('speck', rng.uniform(d0, d1), c, jit))
    order = rng.permutation(len(items))
    for i in order:
        kind, d, c, jit = items[i]
        cx, cy = rng.uniform(0, S, 2)
        sh = rng.normal(0, jit)
        fill = tuple(int(np.clip(v + sh + rng.normal(0, jit * 0.25), 0, 255)) for v in c)
        if kind == 'chip':
            p = _chip_poly(rng, d / s_mm) + [cx, cy]
        else:
            r = max(d / s_mm / 2, 0.6)
            p = _chip_poly(rng, 2 * r) + [cx, cy] if r > 2.5 else None
        lo = (p.min(0) if p is not None else np.array([cx - r, cy - r]))
        hi = (p.max(0) if p is not None else np.array([cx + r, cy + r]))
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if hi[0] + ox < 0 or lo[0] + ox >= S or hi[1] + oy < 0 or lo[1] + oy >= S:
                    continue
                if p is not None:
                    q = [(float(a + ox), float(b + oy)) for a, b in p]
                    dc.polygon(q, fill=fill)
                    da.polygon(q, fill=255)
                else:
                    e = [cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r]
                    dc.ellipse(e, fill=fill)
                    da.ellipse(e, fill=255)
    prem = np.asarray(col.reduce(SS), np.float64)
    a = np.asarray(cov.reduce(SS), np.float64)[..., None] / 255.0
    img = img * (1 - a) + prem
    img += rng.normal(0, 1.1, (npx, npx))[..., None]      # fine grain (matt surface)
    return img


def _joint_cov(npx, period_px, hw_px):
    """Per-pixel coverage of grout bands of half-width hw_px centred on multiples of period_px (periodic in npx)."""
    i = np.arange(npx, dtype=np.float64)
    c = np.zeros(npx)
    for L in np.arange(0, npx - period_px / 2, period_px):         # joints at 0, period, … (< npx)
        for Lw in (L - npx, L, L + npx):
            c += np.clip(np.minimum(i + 1, Lw + hw_px) - np.maximum(i, Lw - hw_px), 0, None)
    return np.clip(c, 0, 1)


def make_floor():
    return terrazzo(0.6, 260611) * FLOOR_GAIN


def make_wall():
    size_m = 1.2
    img = terrazzo(size_m, 260612)
    px_mm = NPX / (size_m * 1000.0)
    tw, th = int(round(600 * px_mm)), int(round(300 * px_mm))      # 512 × 256 px per tile
    rng = np.random.default_rng(2606)
    shade = rng.normal(0, 0.9, (NPX // th, NPX // tw))             # tiny tile-to-tile shade difference
    img += np.kron(shade, np.ones((th, tw)))[..., None]
    hw = JOINT_MM / 2 * px_mm
    cu, cv = _joint_cov(NPX, tw, hw), _joint_cov(NPX, th, hw)
    g = 1 - (1 - cu[None, :]) * (1 - cv[:, None])
    grout = GROUT + rng.normal(0, 1.5, (NPX, NPX))[..., None]
    return img * (1 - g[..., None]) + grout * g[..., None]


def _save(arr, path, q=88):
    """Write atomically; returns 'written' or 'unchanged' (byte compare with the existing file)."""
    im = Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8), 'RGB')
    tmp = path + '.tmp.jpg'
    im.save(tmp, 'JPEG', quality=q, optimize=True, progressive=False)
    if os.path.exists(path) and open(path, 'rb').read() == open(tmp, 'rb').read():
        os.remove(tmp)
        return 'unchanged'
    os.replace(tmp, path)
    return 'written'


def write_all(tex_dir):
    os.makedirs(tex_dir, exist_ok=True)
    return {FLOOR: _save(make_floor(), os.path.join(tex_dir, FLOOR)),
            WALL: _save(make_wall(), os.path.join(tex_dir, WALL))}


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    for name, st in write_all(sys.argv[1]).items():
        p = os.path.join(sys.argv[1], name)
        a = np.asarray(Image.open(p).convert('RGB'), np.float64).reshape(-1, 3).mean(0)
        print(st, p, os.path.getsize(p), 'B', Image.open(p).size, 'mean #%02X%02X%02X' % tuple(int(round(v)) for v in a))


if __name__ == '__main__':
    main()
