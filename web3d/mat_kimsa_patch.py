#!/usr/bin/env python3
"""Owner 25/11/2026 23:00 (Telegram): "t1 đá bếp là đen kim sa".

Changes the T1 kitchen countertop (bếp L K-mat-bep-L + mặt nhô bán đảo K-mat-nho, both type kitchen_counter on T1)
in the "Vật liệu" mode from da_marble_be to a new material da_den_kim_sa (granite đen kim sa / Black Galaxy:
near-black with fine bronze-gold flecks), with a generated 512×512 texture.

Usage:  mat_kimsa_patch.py <materials.json> <tex_dir>
Idempotent (a second run changes nothing). Writes .tmp + os.replace. The texture is deterministic (seeded).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

MID = 'da_den_kim_sa'
TEX = 'da_den_kim_sa.jpg'


def make_texture(path):
    rng = np.random.default_rng(2511)
    n = 512
    # base: near-black with soft mottling (feldspar grains) – tileable via wrap-around blur
    base = rng.normal(0, 1, (n, n)).astype(np.float32)
    img = Image.fromarray(np.uint8(np.clip(128 + base * 40, 0, 255)))
    blur = np.asarray(img.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255.0
    grain = np.asarray(Image.fromarray(np.uint8(np.clip(128 + rng.normal(0, 1, (n, n)) * 50, 0, 255))), np.float32) / 255.0
    v = 0.055 + 0.05 * (blur - 0.5) + 0.02 * (grain - 0.5)
    rgb = np.stack([v * 1.02, v * 1.0, v * 0.98], -1)
    # bronze / gold flecks (bronzite) – small, sparse, some 2-3 px clusters
    m = 1400
    xs, ys = rng.integers(0, n, m), rng.integers(0, n, m)
    cols = np.array([[0.72, 0.55, 0.30], [0.85, 0.66, 0.36], [0.60, 0.45, 0.26], [0.92, 0.78, 0.50]], np.float32)
    for i in range(m):
        c = cols[rng.integers(0, len(cols))] * rng.uniform(0.6, 1.0)
        r = 1 if rng.random() < 0.8 else 2
        for dx in range(-r + 1, r):
            for dy in range(-r + 1, r):
                if rng.random() < 0.75:
                    rgb[(ys[i] + dy) % n, (xs[i] + dx) % n] = c
    # rare white/grey specks
    for _ in range(160):
        x, y = rng.integers(0, n, 2)
        rgb[y, x] = rng.uniform(0.45, 0.7)
    out = Image.fromarray(np.uint8(np.clip(rgb, 0, 1) * 255))
    out.save(path, quality=88, optimize=True)


def main():
    mj, tex_dir = sys.argv[1], sys.argv[2]
    tp = os.path.join(tex_dir, TEX)
    if not os.path.exists(tp):
        make_texture(tp + '.tmp.jpg')
        os.replace(tp + '.tmp.jpg', tp)
    L = json.load(open(mj, encoding='utf-8'))
    mats = L['materials']
    if not any(m['id'] == MID for m in mats):
        i = next(k for k, m in enumerate(mats) if m['id'] == 'da_marble_be') + 1
        mats.insert(i, {
            'id': MID, 'name_vi': 'Mặt đá granite đen kim sa (quầy bếp T1 – chủ nhà chốt 25/11)', 'cat': 'kitchen',
            'color': '#1c1a17', 'roughness': 0.14, 'metalness': 0.0, 'opacity': 1.0,
            'texture': 'tex/' + TEX, 'texture_scale_m': [0.6, 0.6], 'texture_color': '#ffffff',
            'source': [{'owner': 'Telegram 25/11/2026 16:00Z "t1 đá bếp là đen kim sa"', 'texture': 'tạo bằng mat_kimsa_patch.py (hạt ánh kim đồng trên nền đen)'}],
        })
    mp = L['mapping']
    kc = mp['furniture_override']['T1']['kitchen_counter']
    kc['top'] = MID
    kc['box_top'] = MID
    kit = mp.get('flats', {}).get('NHA-CHU', {}).get('kitchen')
    if kit is not None:
        kit['top'] = MID
    c = L.get('counts')
    if c:
        c['materials'] = len(mats)
        c['textures'] = len({m['texture'] for m in mats if m.get('texture')})
    s = json.dumps(L, ensure_ascii=False, indent=1) + '\n'
    if open(mj, encoding='utf-8').read() != s:
        with open(mj + '.tmp', 'w', encoding='utf-8') as f:
            f.write(s)
        os.replace(mj + '.tmp', mj)
        print('patched', mj)
    else:
        print('unchanged', mj)


if __name__ == '__main__':
    main()
