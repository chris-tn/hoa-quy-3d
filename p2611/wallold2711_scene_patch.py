#!/usr/bin/env python3
"""Owner 27/11/2026 02:54Z (photo_2566 = live viewer "3D · Tầng 2", Kết cấu, Căn A, 2 green circles):
"thêm agent bỏ 2 chỗ xanh này: tường đã sẵn có" → the 2 circled walls already exist: show them as existing kept walls
(grey "tường cũ giữ lại", mat existing_brick) instead of new walls (orange "tường xây mới", mat alc_new). Geometry untouched.
  T2-W04   front wall x = 8,1 of Căn A + sảnh (sills +3,60..+4,80 under CS-S3 / CS-A2 / CS-A1 between the columns TRU-KTT)
  T2-W06-B infill of the old sliding door Đ5 between PN A and khách A (x = 3,9), the orange wall behind the desk
Per wall: mat → existing_brick, st → "hiện hữu – giữ", info parts 2–3 (material, status) rewritten + one note; the old values
are kept in mat_before_2711 / st_before_2711 / info_before_2711. Meta: meta.wallold2711.
The viewer (wallLayer) then draws them grey in Kết cấu with "Tường mới / cũ" on, in the "Tường cũ" layer chip and in the plan
poché; the Vật liệu finishes do not depend on mat (both mats = sơn trong / mặt ngoài theo facade).

Usage:  wallold2711_scene_patch.py <scene_in.json> <scene_out.json>      (wc5_build.sh runs it after p2611_scene_patch.py)
Idempotent: a scene that carries this patch is first restored from the *_before_2711 fields, then patched again.
"""
import json
import os
import sys

OLD_ST = 'hiện hữu – giữ'          # same text as the other kept walls (T2-W01, T2-W06 …)
SRC = 'chủ nhà 27/11/2026 02:54Z, ảnh photo_2566 (3D · T2, khoanh xanh): "tường đã sẵn có"'
# (fl, ref, id, new material text, note) – id is checked so a rebuilt scene with other ids is refused, not silently patched
WALLS = [
    ('T2', 'T2-W04', 26, 'tường đã có sẵn (bệ dưới 3 cửa sổ, chủ nhà 27/11)',
     '27/11 chủ nhà khoanh ảnh 3D: “tường đã sẵn có” → tường cũ giữ lại (trước ghi: {mat} – {st})'),
    ('T2', 'T2-W06-B', 31, 'tường đã có sẵn (ô cửa lùa Đ5 cũ đã bịt, chủ nhà 27/11)',
     '27/11 chủ nhà khoanh ảnh 3D: “tường đã sẵn có” → tường cũ giữ lại (trước ghi: {mat} – {st})'),
    ('T2', 'T2-W05c-B', 29, 'tường đã có sẵn (ô cửa sổ S2 cũ của P.THỜ đã bịt, chủ nhà 30/11)',
     '30/11/2026 12:35Z chủ nhà: “T2-W05c-B ko xây, đã có sẵn” → tường cũ giữ lại (trước ghi: {mat} – {st})'),
    ('T2', 'T2-W05d', 30, 'tường đã có sẵn cùng cửa vào căn B (chủ nhà 30/11)',
     '30/11/2026 13:29Z chủ nhà: “t2-w05d đã có sẵn tường và cửa” → tường cũ + cửa D-T2-05 có sẵn (trước ghi: {mat} – {st})'),
]
FIELDS = ('mat', 'st', 'info')


def strip(S):
    (S.get('meta') or {}).pop('wallold2711', None)
    for o in S.get('walls', []):
        for k in FIELDS:
            if k + '_before_2711' in o:
                o[k] = o.pop(k + '_before_2711')


def patch(S):
    strip(S)
    log = []
    for fl, ref, wid, mtxt, note in WALLS:
        hit = [o for o in S['walls'] if o.get('fl') == fl and o.get('ref') == ref]
        if len(hit) != 1 or hit[0].get('id') != wid:
            sys.exit('wallold2711: %s/%s id %d not found exactly once (found %s) – scene version not supported'
                     % (fl, ref, wid, [o.get('id') for o in hit]))
        o = hit[0]
        if o.get('mat') != 'alc_new':
            sys.exit('wallold2711: %s mat is %r, expected alc_new – scene version not supported' % (ref, o.get('mat')))
        # info = "<ref> – <name> | <material> | <st> | dày …, dài … | <notes…>" (the name itself may contain " | ")
        info, st0 = o.get('info') or '', o.get('st') or ''
        sep = ' | ' + st0 + ' | '
        if not st0 or info.count(sep) != 1 or ' | ' not in info[:info.find(sep)]:
            sys.exit('wallold2711: %s info layout not supported: %r' % (ref, info[:160]))
        head, mat0 = info[:info.find(sep)].rsplit(' | ', 1)
        rest = info[info.find(sep) + len(sep):].split(' | ', 1)        # [dims, other notes…]
        for k in FIELDS:
            o[k + '_before_2711'] = o.get(k)
        parts = [head, mtxt, OLD_ST, rest[0], note.format(mat=mat0, st=st0)] + rest[1:]
        o['mat'], o['st'], o['info'] = 'existing_brick', OLD_ST, ' | '.join(parts)
        log.append({'id': o['id'], 'ref': ref, 'fl': fl, 'mat_before': o['mat_before_2711'], 'st_before': o['st_before_2711'],
                    'mat': o['mat'], 'st': o['st']})
    S.setdefault('meta', {})['wallold2711'] = {
        'source': SRC, 'generator': '3d/work/p2611/wallold2711_scene_patch.py',
        'note': 'Tường xây mới → tường cũ giữ lại (mat alc_new → existing_brick); hình học không đổi; giá trị cũ ở *_before_2711',
        'walls': log}
    return S


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    with open(sys.argv[1], encoding='utf-8') as f:
        S = json.load(f)
    S = patch(S)
    out = json.dumps(S, ensure_ascii=False, separators=(',', ':'))
    tmp = sys.argv[2] + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, sys.argv[2])
    print('written', sys.argv[2], len(out.encode('utf-8')), 'B')
    for w in S['meta']['wallold2711']['walls']:
        print('   %(fl)s %(ref)s (id %(id)d): %(mat_before)s / %(st_before)s → %(mat)s / %(st)s' % w)


if __name__ == '__main__':
    main()
