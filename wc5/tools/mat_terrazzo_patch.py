#!/usr/bin/env python3
"""Owner 26/11/2026 09:40 (Telegram, photo inbox/photo_2473.jpg "30x60 Matt Porcelain"):
"ốp tường + nền nhà vệ sinh + bỏ kính".

R4 26/11: owner 11:55 "wc ốp cao 2m7 thôi nhé" → wall_tile_height_m = min(trần thả − cốt sàn tầng, 2,70);
11:56–11:58 "wc b là nvs cũ, ko ốp, dùng lại" + choice (a) → WC B (T2-08) is NOT renovated: its pre-26/11 mapping stays
(KEEP – an earlier run that changed it is restored: floor gach_wc_san_300, walls gach_wc_tuong_300x600, 2,6 m, kinh_tam_8).

"Vật liệu" mode of the 4 renovated apartment WCs A (T2-04), D (T3-04), E (T3-08), G (T3-11):
  * new material gach_terrazzo_san_3060   (cat floor) – floor, texture = one 0,6 × 0,6 m terrazzo patch, no grout
  * new material gach_terrazzo_tuong_3060 (cat wall)  – walls, texture = 1,2 × 1,2 m = 2 × 4 tiles 600 × 300 laid
    horizontally (stack bond) with 2 mm light-grey grout
  * mapping.rooms[...]: floor / walls → the 2 materials, wall_tile_height_m = min(trần thả − cốt sàn tầng, 2,70)
    (T2 +6,50 − 3,60 = 2,90 → 2,70 m; T3 +9,80 − 7,20 = 2,60 m → tile up to the ceiling + wall_tile_txt "ốp tới trần thả …"
    for the room card, read by viewer block WC5e), fixtures_glass removed
    (all shower glass removed), note_2611 added
  * textures written into <tex_dir> by make_tile_terrazzo.py (deterministic; rewritten only if the bytes differ)
  * counts.materials / textures / texture_bytes (sum of the referenced textures present in <tex_dir>)
Old materials (gach_wc_san_300, gach_wc_tuong_300x600, kinh_tam_8) stay: T1 WCs and the T2 office WC T2-11 still use them.

Usage:  mat_terrazzo_patch.py <materials.json> <tex_dir>
Idempotent (a second run changes nothing, prints "unchanged"). Writes .tmp + os.replace.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_tile_terrazzo as MT  # noqa: E402

FLOOR_ID, WALL_ID = 'gach_terrazzo_san_3060', 'gach_terrazzo_tuong_3060'
ROOMS = {'T2-04': 'A', 'T3-04': 'D', 'T3-08': 'E', 'T3-11': 'G'}     # R4: renovated WCs (B kept – KEEP)
FFL = {'T2': 3.6, 'T3': 7.2}          # cốt sàn tầng (wc5/wc_site.json meta.levels)
CEIL = {'T2': 6.5, 'T3': 9.8}         # trần thả WC
WALL_TILE_H = 2.70                    # chủ nhà 26/11 11:55 "wc ốp cao 2m7 thôi nhé"
# WC B dùng lại nguyên trạng (chủ nhà 26/11 11:56–11:58 "wc b là nvs cũ, ko ốp, dùng lại", chọn (a)): mapping trước 26/11
KEEP = {'T2-08': {'floor': 'gach_wc_san_300', 'walls': 'gach_wc_tuong_300x600', 'wall_tile_height_m': 2.6, 'fixtures_glass': 'kinh_tam_8'}}
OWNER = 'Telegram 26/11/2026 09:40 "ốp tường + nền nhà vệ sinh + bỏ kính" (ảnh gạch 30×60 Matt Porcelain, inbox/photo_2473.jpg)'
PRODUCT = {
    'size_mm': [600, 300], 'finish': 'porcelain mờ (matt)', 'pattern': 'terrazzo trắng: hạt đen, xám, cam gỉ + chấm đen nhỏ',
    'pcs_per_box': 8, 'm2_per_box': 1.44, 'box_note': 'giả định 8 viên/hộp = 1,44 m²/hộp – chờ cửa hàng xác nhận',
    'price_vnd_per_m2': None, 'price_note': 'chờ báo giá',
    'slip_rating': None, 'slip_note': 'chưa rõ cấp chống trơn (mặt mờ) – chủ nhà nên thử nước tại cửa hàng cho khu tắm',
}


def mat_entry(mid):
    floor = mid == FLOOR_ID
    return {
        'id': mid,
        # tường: không ghi chiều cao / công dụng trước "(": tên ngắn (phần trước "(") hiện trên thẻ cả ở dòng Tường (dòng đó đã ghi cao ốp)
        # và ở dòng Sàn của WC văn phòng T2-11 (p2611 lát sàn bằng mã tường để thấy ron 300×600)
        'name_vi': 'Gạch terrazzo trắng 30×60 porcelain mờ' + (' – lát nền WC (ảnh chủ nhà 26/11)' if floor else ' (ốp tường WC; ảnh chủ nhà 26/11)'),
        'cat': 'floor' if floor else 'wall',
        'color': '#E9E7E2', 'roughness': 0.6, 'metalness': 0.0, 'opacity': 1.0,
        'texture': 'tex/' + (MT.FLOOR if floor else MT.WALL),
        'texture_scale_m': [0.6, 0.6] if floor else [1.2, 1.2],
        'texture_color': '#ffffff',
        'source': [{'owner': OWNER,
                    'texture': 'tạo bằng wc5/tools/make_tile_terrazzo.py (mô phỏng theo ảnh, có seed cố định)'}],
        'product': PRODUCT,
        'lay': ('lát viên 300×600, ron 2 mm; phễu thu điểm CH 9 + dốc 4 mặt phong bì (wc5/wc_layout.json R3)' if floor else
                'ốp ngang 600 rộng × 300 cao, ron thẳng (xếp chồng), ron 2 mm xám nhạt; cao 2,7 m từ sàn WC (trần thả thấp hơn → tới trần)'),
        'note': (('Texture 1 ô 0,6 × 0,6 m không vẽ ron (ron 2 mm = cạnh viên lát trong scene.wc_tiles, khoá vl); ảnh texture '
                  'tối hơn ×0,86 để sàn (nhận nắng + đèn trực tiếp) trong chế độ Vật liệu không bị cháy trắng, lên màu như tường.') if floor else
                 'u = ngang tường, v = đứng; 2 × 4 viên/ô 1,2 × 1,2 m, mạch ngang ở cao độ chẵn 0,30 m (+3,60 / +7,20).'),
    }


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    mj, tex_dir = sys.argv[1], sys.argv[2]
    for name, st in MT.write_all(tex_dir).items():
        print('texture', st, os.path.join(tex_dir, name))
    raw = open(mj, encoding='utf-8').read()
    L = json.loads(raw)
    mats = L['materials']
    for mid, after in ((FLOOR_ID, 'gach_wc_san_300'), (WALL_ID, 'gach_wc_tuong_300x600')):
        new = mat_entry(mid)
        k = next((i for i, m in enumerate(mats) if m['id'] == mid), None)
        if k is not None:
            mats[k] = new
        else:
            i = next((i for i, m in enumerate(mats) if m['id'] == after), len(mats) - 1) + 1
            mats.insert(i, new)
    rooms = L['mapping']['rooms']
    for ref, flat in ROOMS.items():
        R = rooms[ref]
        st = R.get('storey') or ref[:2]
        R['floor'] = FLOOR_ID
        R['walls'] = WALL_ID
        R['wall_tile_height_m'] = round(min(CEIL[st] - FFL[st], WALL_TILE_H), 3)   # chủ nhà 26/11: ốp cao 2,7 m (T3: trần thấp hơn)
        if CEIL[st] - FFL[st] <= WALL_TILE_H + 1e-9:   # thẻ phòng (viewer khối WC5e): "ốp tới trần thả" thay cho "ốp cao …, phía trên sơn"
            R['wall_tile_txt'] = 'ốp tới trần thả %s, không có phần sơn' % ('+%.2f' % CEIL[st]).replace('.', ',')
        else:
            R.pop('wall_tile_txt', None)
        R.pop('fixtures_glass', None)
        R['note_2611'] = ('Chủ nhà 26/11: gạch terrazzo trắng 30×60 mờ lát nền + ốp tường cao 2,7 m từ sàn WC (tối đa tới trần thả %s, %s m từ cốt '
                          'sàn %s); bỏ toàn bộ kính tắm (WC %s).' % (
                              ('+%.2f' % CEIL[st]).replace('.', ','), ('%.2f' % (CEIL[st] - FFL[st])).replace('.', ','),
                              ('+%.2f' % FFL[st]).replace('.', ','), flat))
    for ref, orig in KEEP.items():              # R4: WC B untouched (restore what an earlier run changed; key order as before)
        R = rooms[ref]
        R.pop('note_2611', None)
        R.pop('wall_tile_txt', None)
        R.update(orig)
    c = L.get('counts')
    if c:
        c['materials'] = len(mats)
        texs = sorted({m['texture'] for m in mats if m.get('texture')})
        c['textures'] = len(texs)
        paths = [os.path.join(tex_dir, os.path.basename(t)) for t in texs]
        if all(os.path.exists(p) for p in paths):
            c['texture_bytes'] = sum(os.path.getsize(p) for p in paths)
    s = json.dumps(L, ensure_ascii=False, indent=1) + '\n'
    if raw != s:
        with open(mj + '.tmp', 'w', encoding='utf-8') as f:
            f.write(s)
        os.replace(mj + '.tmp', mj)
        print('patched', mj)
    else:
        print('unchanged', mj)


if __name__ == '__main__':
    main()
