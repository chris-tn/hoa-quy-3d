#!/usr/bin/env python3
"""Generate the Vật liệu texture of floor tile 60415 (KIS KS60415-Y, 600×600, matt light-grey granito / terrazzo look).

Usage:  make_tile_60415.py <out.jpg>

One texture = one 600×600 tile (texture_scale_m 0,6), 512×512 px (≈1,17 mm/px), seamless (chips wrap around the
edges), no grout drawn (the viewer shows the 2 mm joints as geometry + lines). Colours sampled from the owner's photo
inbox/photo_2438.jpg (tile body ≈ #C8C8C4 under shop light, 2–98 % range #AEAFAA…#D9D9D6): light grey base with a
fine mottle, many small grey chips (1–5 mm), fewer darker grey chips and some white chips. Deterministic (fixed seed).
Target size ≤ 150 KB.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

N = 512
MM = 600.0 / N          # mm per px


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    out = sys.argv[1]
    rng = np.random.default_rng(60415)
    base = np.array([206.0, 206.0, 202.0])
    img = np.empty((N, N, 3)) + base
    # low-frequency mottle (seamless: sum of integer-period sines) + fine grain
    yy, xx = np.mgrid[0:N, 0:N] / N * 2 * np.pi
    mott = np.zeros((N, N))
    for _ in range(14):
        kx, ky = rng.integers(1, 7, 2)
        ph = rng.uniform(0, 2 * np.pi)
        mott += np.sin(kx * xx + ky * yy + ph) / (kx + ky)
    mott = mott / np.abs(mott).max() * 3.0
    img += mott[..., None]
    img += rng.normal(0, 2.2, (N, N))[..., None]
    # chips: (count, size range mm, colour, colour jitter)
    kinds = [
        (3600, (1.0, 2.6), (186, 187, 183), 7),      # small grey specks
        (1700, (2.0, 6.0), (172, 173, 170), 8),      # grey chips
        (240, (3.0, 6.5), (150, 151, 148), 8),       # darker chips
        (800, (1.5, 4.5), (228, 228, 225), 4),       # white chips
    ]
    for cnt, (s0, s1), col, jit in kinds:
        for _ in range(cnt):
            cx, cy = rng.uniform(0, N, 2)
            r = rng.uniform(s0, s1) / MM / 2
            ar = rng.uniform(0.55, 1.0)
            ang = rng.uniform(0, np.pi)
            c = np.array(col, float) + rng.normal(0, jit)
            R = int(np.ceil(r)) + 1
            xs = np.arange(int(cx) - R, int(cx) + R + 1)
            ys = np.arange(int(cy) - R, int(cy) + R + 1)
            X, Y = np.meshgrid(xs, ys)
            dx, dy = X - cx, Y - cy
            u = dx * np.cos(ang) + dy * np.sin(ang)
            v = (-dx * np.sin(ang) + dy * np.cos(ang)) / ar
            # irregular outline: radius wobble by angle
            th = np.arctan2(v, u)
            rr = r * (1 + 0.18 * np.sin(3 * th + rng.uniform(0, 6)) + 0.1 * np.sin(5 * th + rng.uniform(0, 6)))
            m = np.clip((rr - np.hypot(u, v)) + 0.5, 0, 1)
            img[Y % N, X % N] = img[Y % N, X % N] * (1 - m[..., None]) + c * m[..., None]
    # ×0,84: the viewer's Vật liệu lighting (env map + sun) lifts a #C8C8C4 texture to almost white (≈ 242 = the
    # white walls); darkened, the rendered tile reads light grey ≈ 205 like the sample in photo_2438 (review 25/11)
    img *= 0.84
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').filter(ImageFilter.GaussianBlur(0.35))
    q = 88
    while True:
        im.save(out, 'JPEG', quality=q, optimize=True, progressive=False)
        import os
        if os.path.getsize(out) <= 150 * 1024 or q <= 60:
            break
        q -= 4
    print('written', out, os.path.getsize(out), 'B, quality', q, 'mean', np.asarray(im).reshape(-1, 3).mean(0).round(1))


if __name__ == '__main__':
    main()
