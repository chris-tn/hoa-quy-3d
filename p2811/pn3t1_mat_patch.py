#!/usr/bin/env python3
"""Owner 28/11/2026 05:31Z (Telegram): "ốp pn3 tầng 1 nhé! mặt hướng bếp thì ốp màu bếp! mặt trước sơn trắng / mặt trong màu xanh đậm /
hãy tìm vật liệu tấm ốp tường than tre".

materials.json part (config p2811/pn3t1.json):
  * 2 materials "tấm ốp than tre màu trơn" (cat wall): than_tre_xanh_dam (navy, inside PN3) and than_tre_sage (= colour of the T1 lower
    kitchen cabinet doors tu_bep_duoi_xanh #8f9888, hall face of T1-N02 that looks at the kitchen); each with a generated texture
    (1 tile = 1,22 × 1,22 m, plain colour, faint mottling, a 5 mm panel joint every 1,22 m – no horizontal joint: sheets run floor to ceiling)
  * mapping.rooms[T1-06].walls → than_tre_xanh_dam, skirting → none (panels to the floor, trim in the panel colour); old values kept in
    mapping.rooms[T1-06].before_2811
  * mapping.rooms[T1-10].feature_walls += the sage face (room card "Tường điểm nhấn"); the 3D face itself comes from the PN3T1 index block
The front face (T1-N01, hall side) stays son_trong (white paint) – nothing to change.

Owner 29/11/2026 06:24Z (+ photo_2614 of the real T1 kitchen): "mặt ngoài bếp đang màu xám này mà sao thành xanh – 1/ đổi màu xanh ngoài
vào trong, 2/ sửa màu xám cho bếp" → config now: inside PN3 = than_tre_sage, hall face to the kitchen = than_tre_xam (#4a4e52, grey of the
kitchen glass backsplash measured on the photo); than_tre_xanh_dam stays in the library (unused). Config "kitchen_t1": the T1 kitchen as in
the photo – material kinh_op_bep_xam (grey back-painted glass), mapping.rooms[T1-02].backsplash → it, furniture_override.T1.kitchen_counter
doors / box_sides → tu_bep_trang (were the sage tu_bep_duoi_xanh), flats.NHA-CHU.kitchen likewise; old values in rooms[T1-02].before_2911.

Usage:  pn3t1_mat_patch.py <materials.json> <tex_dir> [--cfg pn3t1.json]
Idempotent (a second run changes nothing; textures are deterministic); writes .tmp + os.replace.
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

TAG = 'p2811'


def texture_bytes(hex_col, n=1024, metres=1.22, seed=2811):
    rng = np.random.default_rng(seed)
    c = np.array([int(hex_col[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    # seamless low-frequency mottling: blur a 3 × 3 tiling, keep the centre
    base = rng.normal(0, 1, (n, n)).astype(np.float32)
    t = np.tile(np.uint8(np.clip(128 + base * 60, 0, 255)), (3, 3))
    mott = np.asarray(Image.fromarray(t).filter(ImageFilter.GaussianBlur(28)), np.float32)[n:2 * n, n:2 * n] / 255.0 - 0.5
    fine = rng.normal(0, 1, (n, n)).astype(np.float32)
    k = 1.0 + 0.035 * mott + 0.008 * fine
    img = np.clip(c[None, None, :] * k[:, :, None], 0, 255)
    px = n / metres
    gw = max(3, int(round(0.005 * px)))                              # 5 mm joint (V-groove of the sheet edge)
    img[:, 0:gw] *= 0.58
    img[:, gw:gw + 1] = np.clip(img[:, gw:gw + 1] * 1.10, 0, 255)  # light catch on the sheet edge
    buf = io.BytesIO()
    Image.fromarray(np.uint8(img)).save(buf, 'JPEG', quality=88, optimize=True)
    return buf.getvalue()


def write_if_changed(path, data):
    if os.path.exists(path) and open(path, 'rb').read() == data:
        return False
    with open(path + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(path + '.tmp', path)
    return True


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pn3t1.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    mj, tex_dir = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    L = json.load(open(mj, encoding='utf-8'))
    mats = L['materials']
    tex_changed = []
    for M in C['materials']:
        tname = M['id'] + '.jpg'
        if write_if_changed(os.path.join(tex_dir, tname), texture_bytes(M['color'], metres=C['panel_width_m'])):
            tex_changed.append(tname)
        entry = {
            'id': M['id'], 'name_vi': M['name_vi'], 'cat': 'wall', 'color': M['color'], 'roughness': M['roughness'],
            'metalness': 0.0, 'opacity': 1.0, 'texture': 'tex/' + tname,
            'texture_scale_m': [C['panel_width_m'], C['panel_width_m']], 'texture_color': '#ffffff',
            'source': [{'owner': C['source'],
                        'texture': 'tạo bằng p2811/pn3t1_mat_patch.py (màu trơn, khe nối tấm 5 mm mỗi 1,22 m, tấm đứng kịch trần)',
                        'note': 'màu hiển thị là ước – chốt theo mẫu tấm thật của nhà cung cấp'}],
            'tag': TAG,
        }
        k = next((i for i, m in enumerate(mats) if m['id'] == M['id']), None)
        if k is None:
            i = next((j for j, m in enumerate(mats) if m['id'] == 'son_trong'), len(mats) - 1) + 1
            mats.insert(i, entry)
        else:
            mats[k] = entry
    rooms = L['mapping']['rooms']
    r = rooms[C['room']]
    want = {'walls': C['walls'], 'skirting': C['skirting']}
    if 'before_2811' not in r:
        r['before_2811'] = {k: r.get(k) for k in want}
    for k, v in want.items():
        if v is None:
            r.pop(k, None)
        else:
            r[k] = v
    r['note_2811'] = C['source'] + ' · ' + C['front_note']
    h = rooms[C['hall_room']]
    fw = [f for f in h.get('feature_walls', []) if f.get('tag') != TAG]
    fw.append({'material': C['feature_hall']['material'], 'where': C['feature_hall']['where'], 'tag': TAG})
    h['feature_walls'] = fw
    # 29/11: T1 kitchen as in the owner's photo (white doors, grey glass backsplash) – config "kitchen_t1"
    K = C.get('kitchen_t1')
    if K:
        for M in K['materials']:                # plain materials, no generated texture
            entry = {
                'id': M['id'], 'name_vi': M['name_vi'], 'cat': M.get('cat', 'wall'), 'color': M['color'], 'roughness': M['roughness'],
                'metalness': 0.0, 'opacity': 1.0, 'texture': None, 'texture_scale_m': None,
                'source': [{'owner': K['source'], 'note': K['note']}], 'tag': TAG,
            }
            k = next((i for i, m in enumerate(mats) if m['id'] == M['id']), None)
            if k is None:
                i = next((j for j, m in enumerate(mats) if m['id'] == K['backsplash_before_id']), len(mats) - 1) + 1 \
                    if K.get('backsplash_before_id') else len(mats)
                mats.insert(i, entry)
            else:
                mats[k] = entry
        ov, fl_map = L['mapping']['furniture_override'], L['mapping']['flats']
        kr = rooms[K['room']]
        if 'before_2911' not in kr:
            kr['before_2911'] = {
                'backsplash': kr.get('backsplash'),
                'furniture_override': {f: {t: {p: ov[f][t].get(p) for p in parts} for t, parts in types.items()}
                                       for f, types in K['furniture_override'].items()},
                'flats': {f: {s: {p: fl_map[f][s].get(p) for p in parts} for s, parts in subs.items()} for f, subs in K['flats'].items()},
            }
        kr['backsplash'] = K['backsplash']
        kr['note_2911'] = K['source'] + ' · ' + K['note']
        for f, types in K['furniture_override'].items():
            for t, parts in types.items():
                ov[f][t].update(parts)
        for f, subs in K['flats'].items():
            for s, parts in subs.items():
                fl_map[f][s].update(parts)
    c = L.get('counts')
    if c:                                       # same rule as p2611_mat_patch.py / mat_terrazzo_patch.py
        c['materials'] = len(mats)
        texs = sorted({m['texture'] for m in mats if m.get('texture')})
        c['textures'] = len(texs)
        paths = [os.path.join(tex_dir, os.path.basename(t)) for t in texs]
        if 'texture_bytes' in c and all(os.path.exists(p) for p in paths):
            c['texture_bytes'] = sum(os.path.getsize(p) for p in paths)
    s = json.dumps(L, ensure_ascii=False, indent=1) + '\n'
    if tex_changed:
        print('textures written', ' '.join(tex_changed))
    if open(mj, encoding='utf-8').read() != s:
        with open(mj + '.tmp', 'w', encoding='utf-8') as f:
            f.write(s)
        os.replace(mj + '.tmp', mj)
        print('patched', mj)
    else:
        print('unchanged', mj)


if __name__ == '__main__':
    main()
