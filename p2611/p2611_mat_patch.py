#!/usr/bin/env python3
"""Owner 26/11/2026 01:50Z (Telegram): "gạch ốp hành lan t2,t3" + photo inbox/photo_2479.jpg (Terrazzo AD65077 600×600 matt, Ánh Dương).

materials.json part of the 26/11 decisions: new material gach_terrazzo_ad65077 (texture 1,2 × 1,2 m = 2 × 2 tiles 600 with 2 mm
grout, generated, seeded) and the floor of the common corridors T2-13, T2-14, T3-14 (p2611/hoods.json → corridor.rooms) set to it.
T3-12 (balcony + way from the stair, rain-exposed) keeps the outdoor anti-slip tile.

Usage:  p2611_mat_patch.py <materials.json> <tex_dir> [--cfg hoods.json]
Idempotent (second run changes nothing); writes .tmp + os.replace; old room floor kept in mapping.rooms[ref].floor_before_2611.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MID = 'gach_terrazzo_ad65077'
TEX = 'gach_terrazzo_ad65077.jpg'


def make_texture(path, n=1024, metres=1.2, tile=0.6, seed=2611):
    rng = np.random.default_rng(seed)
    px = n / metres
    base = rng.normal(0, 1, (n, n)).astype(np.float32)
    mott = np.asarray(Image.fromarray(np.uint8(np.clip(128 + base * 50, 0, 255))).filter(ImageFilter.GaussianBlur(18)), np.float32) / 255.0
    v = 0.885 + 0.03 * (mott - 0.5)
    img = Image.fromarray(np.uint8(np.clip(np.stack([v * 1.0, v * 1.0, v * 0.985], -1), 0, 1) * 255))
    d = ImageDraw.Draw(img)
    cols = [((46, 46, 46), 0.40), ((160, 160, 157), 0.30), ((160, 80, 42), 0.18), ((205, 205, 202), 0.12)]
    w = np.array([c[1] for c in cols])
    for _ in range(int(320 * metres * metres)):                     # chips 5–22 mm, angular
        c = cols[rng.choice(len(cols), p=w / w.sum())][0]
        r = rng.uniform(2.5, 11) / 1000 * px
        cx, cy = rng.uniform(0, n), rng.uniform(0, n)
        k = rng.integers(4, 8)
        ang = np.sort(rng.uniform(0, 2 * np.pi, k))
        rad = r * rng.uniform(0.55, 1.0, k)
        pts = [(cx + rr * np.cos(a), cy + rr * np.sin(a) * rng.uniform(0.6, 1.0)) for a, rr in zip(ang, rad)]
        for ox in (-n, 0, n):                                        # wrap → seamless
            for oy in (-n, 0, n):
                d.polygon([(x + ox, y + oy) for x, y in pts], fill=c)
    a = np.asarray(img).copy()
    for _ in range(int(9000 * metres * metres)):                     # fine specks 0,5–1,5 mm
        x, y = rng.integers(0, n, 2)
        s = 1 if rng.random() < 0.8 else 2
        col = (40, 40, 40) if rng.random() < 0.65 else (250, 250, 248)
        a[y:y + s, x:x + s] = col
    g = (205, 205, 200)                                              # grout 2 mm
    gw = max(2, int(round(0.002 * px)))
    step = int(round(tile * px))
    for k in range(0, n, step):
        a[:, k:k + gw] = g
        a[k:k + gw, :] = g
    Image.fromarray(a).save(path, quality=88, optimize=True)


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hoods.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    mj, tex_dir = argv[0], argv[1]
    CF = json.load(open(cfg, encoding='utf-8'))
    C = CF['corridor']
    OW = CF.get('office_wc')
    tp = os.path.join(tex_dir, TEX)
    if not os.path.exists(tp):
        make_texture(tp + '.tmp.jpg')
        os.replace(tp + '.tmp.jpg', tp)
    L = json.load(open(mj, encoding='utf-8'))
    mats = L['materials']
    if not any(m['id'] == MID for m in mats):
        i = next((k for k, m in enumerate(mats) if m['id'] == 'gach_ngoai_600'), len(mats) - 1) + 1
        mats.insert(i, {
            'id': MID, 'name_vi': 'Gạch terrazzo AD65077 600×600 porcelain mờ, nền trắng xám hạt đen/xám/nâu đỏ (Ánh Dương) – hành lang T2, T3 (chủ nhà chọn 26/11)',
            'cat': 'floor', 'color': '#E1E1DE', 'roughness': 0.62, 'metalness': 0.0, 'opacity': 1.0,
            'texture': 'tex/' + TEX, 'texture_scale_m': [1.2, 1.2], 'texture_color': '#ffffff',
            'source': [{'owner': C['source'], 'texture': 'tạo bằng p2611_mat_patch.py (2 × 2 viên 600, ron 2 mm)',
                        'note': 'mờ – chưa có hệ số chống trơn; đoạn hành lang bị mưa tạt nên thử nước tại cửa hàng'}],
        })
    rooms = L['mapping']['rooms']
    for ref in C['rooms']:
        r = rooms[ref]
        if r.get('floor') != MID:
            r['floor_before_2611'] = r.get('floor')
            r['floor'] = MID
            r['floor_note'] = 'chủ nhà 26/11: gạch terrazzo AD65077 600×600 mờ cho hành lang T2, T3'
    if OW:                                      # office WC T2-11 like the apartment WCs A, D, E, G (terrazzo 30×60 floor + walls, no glass)
        ids = {m['id'] for m in mats}
        if OW['floor'] in ids and OW['walls'] in ids:
            r = rooms[OW['room']]
            if r.get('walls') != OW['walls'] or r.get('floor') != OW['floor'] or 'fixtures_glass' in r or r.get('wall_tile_height_m') != OW['wall_tile_height_m'] \
                    or r.get('note_2611') != OW['source']:     # dropB 26/11: a changed source text (no more "5 WC") is applied too
                r.setdefault('before_2611', {k: r.get(k) for k in ('floor', 'walls', 'wall_tile_height_m', 'fixtures_glass')})
                r['floor'], r['walls'], r['wall_tile_height_m'] = OW['floor'], OW['walls'], OW['wall_tile_height_m']
                r.pop('fixtures_glass', None)
                r['note_2611'] = OW['source']
    c = L.get('counts')
    if c:                                       # same rule as web3d/mat_kimsa_patch.py + wc5/tools/mat_terrazzo_patch.py
        c['materials'] = len(mats)
        texs = sorted({m['texture'] for m in mats if m.get('texture')})
        c['textures'] = len(texs)
        paths = [os.path.join(tex_dir, os.path.basename(t)) for t in texs]
        if 'texture_bytes' in c and all(os.path.exists(p) for p in paths):
            c['texture_bytes'] = sum(os.path.getsize(p) for p in paths)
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
