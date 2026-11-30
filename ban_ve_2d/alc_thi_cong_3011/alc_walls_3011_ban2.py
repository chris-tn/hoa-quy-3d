#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alc_walls_3011_ban2.py – BƯỚC SAU (post-step) cho alc_walls_3011.json – BẢN 2 (30/11/2026)

Chạy SAU alc_walls_3011.py (không sửa generator):   python3 alc_walls_3011.py && python3 alc_walls_3011_ban2.py
Chạy lại nhiều lần được: nếu json đã vá (meta.patch_ban2) → vá lại từ bản gốc alc_walls_3011.pre_ban2.json.

A. Quyết định chủ nhà 30/11/2026 12:35Z ("T1-N06 có xây bít nhé / T1-N04 ko xây / T2-W05c-B ko xây, đã có sẵn
   k cần ghi chú"):
   1. T1-N06 (bịt cửa WC1 cũ trong vách T1-E15, sàn → đáy lanh tô cũ +2,200): excluded → walls, status "xây bịt",
      status_label "XÂY BỊT – chủ nhà 30/11".
   2. T1-N04 (nâng tường ranh đông phòng khách): walls → excluded, "KHÔNG XÂY" (vẽ nét đứt đỏ, ghi chủ nhà 30/11).
   3. T2-W05c-B (bịt ô S2 P.THỜ): walls → excluded, "KHÔNG XÂY – tường cũ có sẵn", annotate = False
      (bản vẽ thể hiện như tường gạch cũ, KHÔNG ghi chú).
B. Xây kín ("tight"): đầu tường mới cách mặt tường/cột cũ (hoặc tường ALC khác) 3–60 mm trong mô hình → kéo tường
   tới MẶT cấu kiện gặp (đo dọc tuyến tường trên mô hình scene.json live, phủ ≥ 50 % bề dày, chồng cao độ);
   góc chữ L mà tường "chạy suốt góc" bị hụt → kéo tới mặt ngoài tường kia. Cập nhật toạ độ đầu/cuối, chiều dài,
   setting_out, d của ô cửa / cột / đoạn đỉnh – chân / mối nối, diện tích (gross/net theo chiều dài mặt–mặt).
   Giá trị mô hình cũ giữ ở w['tight']['model'].
C. Làm tròn: area_2dp (làm tròn nửa lên 0,01 từng mục, net = gross − cửa − cột trên số đã làm tròn); tổng tầng
   *_2dp = cộng các số đã làm tròn → số trên bản vẽ cộng khớp.
"""
import copy
import datetime
import hashlib
import json
import math
import os
import re
import shutil
from decimal import Decimal, ROUND_HALF_UP

from shapely.geometry import box

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.normpath(os.path.join(HERE, '..', '..'))
P_JSON = os.path.join(HERE, 'alc_walls_3011.json')
P_PRE = os.path.join(HERE, 'alc_walls_3011.pre_ban2.json')
P_SCENE = os.path.join(WORK, 'web3d', 'site', 'scene.json')
FLOORS = ('T1', 'T2')
TOL_CONTACT = 0.003        # ≤ 3 mm = đã chạm
GAP_MAX = 0.060            # khe 3–60 mm → xây kín
PROBE = 0.080

OWNER_3011C = {'t': '30/11 13:09Z + 13:29Z', 'q': 'T2-W05-D ko xây / t2-w05d đã có sẵn tường và cửa', 'effect': 'T2-W05d = tường cũ + cửa có sẵn, bỏ khỏi bản vẽ ALC'}
OWNER_3011B = {'t': '30/11 12:35Z', 'q': 'T1-N06 có xây bít nhé / T1-N04 ko xây / T2-W05c-B ko xây, đã có sẵn k cần ghi chú',
               'effect': 'T1-N06 XÂY BỊT (bịt cửa WC1 cũ tới đáy lanh tô cũ +2,200); T1-N04 KHÔNG XÂY (nét đứt đỏ); '
                         'T2-W05c-B là tường cũ có sẵn – bỏ hẳn khỏi bản vẽ ALC, không ghi chú'}


def r3(v):
    return round(float(v) + 0.0, 3)


def mm(v):
    """mm làm tròn nửa lên"""
    return int(math.floor(v * 1000.0 + 0.5 + 1e-7))


def rhu2(v):
    return float(Decimal(repr(round(v, 6))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def n_sp(n):
    s = f'{abs(int(n)):,}'.replace(',', ' ')
    return ('−' if n < 0 else '') + s


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


# ----------------------------------------------------------------------------- nạp
d = json.load(open(P_JSON, encoding='utf-8'))
if d['meta'].get('patch_ban2'):
    d = json.load(open(P_PRE, encoding='utf-8'))
else:
    shutil.copyfile(P_JSON, P_PRE)
scene = json.load(open(P_SCENE, encoding='utf-8'))
GRID = {g['name']: g['x'] for g in d['grid']['x']}
GRID.update({g['name']: g['y'] for g in d['grid']['y']})
GX = {g['name'] for g in d['grid']['x']}

walls = d['walls']
excl = d['excluded']
W = {w['id']: w for w in walls}
E = {e['id']: e for e in excl}
changes = []

# ----------------------------------------------------------------------------- A. quyết định chủ nhà
# A1 T1-N06 → walls
if 'T1-N06' in E:
    r = E.pop('T1-N06')
    excl.remove(r)
    for k in ('draw', 'excluded_net_m2', 'excluded_net_ref_m2', 'excluded_note'):
        r.pop(k, None)
    r['reason_2711'] = r.pop('reason', None)
else:
    r = W['T1-N06']
r['status'] = 'xây bịt'
r['status_label'] = 'XÂY BỊT – chủ nhà 30/11'
r['reason'] = ('chủ nhà 30/11 12:35Z "T1-N06 có xây bít nhé" – bịt cửa WC1 cũ trong vách T1-E15 (đổi quyết định '
               '27/11 "trừ luôn nvs tầng 1 ko cần lấp")')
r['name_scene'] = r.get('name_scene') or r['name']
r['name'] = 'Bịt cửa WC1 cũ trong vách T1-E15 (WC1 | bếp), sàn → đáy lanh tô cũ'
r.setdefault('junctions', [{'d': r3(r['length'] / 2), 'type': 'trùng tuyến với T1-E15 (chồng đoạn 0–%d)' % r['length_mm'],
                            'with': 'T1-E15', 'mat': 'existing_brick'}])
r['top'].setdefault('changes_vs_scene', [])
r['top']['rule'] = 'xây bịt ô cũ dưới lanh tô cũ – giữ đỉnh ô (%s)' % r['infill_lintel']['txt']
if r not in walls:
    walls.append(r)
changes.append('T1-N06: KHÔNG XÂY → XÂY BỊT (chủ nhà 30/11 12:35Z)')

# A2 T1-N04 → excluded
if 'T1-N04' in W:
    r = W.pop('T1-N04')
    walls.remove(r)
    excl.append(r)
else:
    r = E['T1-N04']
r['status'] = 'KHÔNG XÂY'
r['reason'] = 'chủ nhà 30/11 12:35Z "T1-N04 ko xây" – không nâng tường ranh đông phòng khách'
r['draw'] = 'nét đứt đỏ, ghi "KHÔNG XÂY (chủ nhà 30/11)"'
r['owner_date'] = '30/11'
r['excluded_net_m2'] = r['area']['net_m2']
r['excluded_note'] = 'm² theo bản 1 (30/11 19:01, đỉnh = đáy dầm T2-D2/C +3,25) – không tính'
changes.append('T1-N04: xây mới → KHÔNG XÂY (chủ nhà 30/11 12:35Z)')

# A3 T2-W05c-B → excluded, không ghi chú
if 'T2-W05c-B' in W:
    r = W.pop('T2-W05c-B')
    walls.remove(r)
    excl.append(r)
else:
    r = E['T2-W05c-B']
r['status'] = 'KHÔNG XÂY – tường cũ có sẵn'
r['reason'] = ('chủ nhà 30/11 12:35Z "T2-W05c-B ko xây, đã có sẵn k cần ghi chú" – ô S2 cũ của P.THỜ đã được bịt '
               'sẵn (scene 30/11 đổi alc_new → existing_brick)')
r['draw'] = 'vẽ như tường gạch cũ, KHÔNG ghi chú (chủ nhà 30/11)'
r['annotate'] = False
r['owner_date'] = '30/11'
r['excluded_net_m2'] = r['area']['net_m2']
changes.append('T2-W05c-B: xây bịt → tường cũ có sẵn, bỏ khỏi bản vẽ (chủ nhà 30/11 12:35Z)')

# A4 T2-W05d → excluded (chủ nhà 30/11 13:09Z "T2-W05-D ko xây") – nét đứt đỏ như T1-N04
if 'T2-W05d' in W:
    r = W.pop('T2-W05d')
    walls.remove(r)
    excl.append(r)
else:
    r = E['T2-W05d']
r['status'] = 'KHÔNG XÂY – tường cũ có sẵn'
r['reason'] = ('chủ nhà 30/11 13:09Z "T2-W05-D ko xây" + 13:29Z "t2-w05d đã có sẵn tường và cửa" – tường căn B | sảnh chung '
               'x 6,90–7,95 và cửa D-T2-05 đã có sẵn (scene 30/11 đổi alc_new → existing_brick)')
r['draw'] = 'vẽ như tường gạch cũ, KHÔNG ghi chú (chủ nhà 30/11)'
r['annotate'] = False
r['owner_date'] = '30/11'
r['excluded_net_m2'] = r['area']['net_m2']
changes.append('T2-W05d: xây mới → tường cũ có sẵn + cửa có sẵn, bỏ khỏi bản vẽ (chủ nhà 30/11 13:09Z / 13:29Z) – bản 5')

for e in excl:
    if e['id'] == 'T1-N07':
        e['owner_date'] = '27/11'
    elif e['id'] in ('T2-W04', 'T2-W06-B'):
        e['owner_date'] = '27/11'

floor_order = {'T1': 0, 'T2': 1, 'T3': 2}
walls.sort(key=lambda w: (floor_order[w['floor']], w['id']))
excl.sort(key=lambda w: (floor_order[w['floor']], w['id']))
W = {w['id']: w for w in walls}

# ----------------------------------------------------------------------------- B. xây kín tới mặt
NOT_BUILT = {e['id'] for e in excl if e['status'] == 'KHÔNG XÂY'}


def scene_pieces(fl, skip):
    out = []
    for w in scene['walls']:
        if w['fl'] != fl or w['ref'] == skip or w['ref'] in NOT_BUILT:
            continue
        for h in w['h']:
            a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
            r = box(min(s0, s1), min(p0, p1), max(s0, s1), max(p0, p1)) if a == 0 else \
                box(min(p0, p1), min(s0, s1), max(p0, p1), max(s0, s1))
            out.append(dict(ref=w['ref'], mat=w['mat'], g=r, z0=min(zb0, zb1), z1=max(zt0, zt1),
                            ax='x' if a == 0 else 'y', kind='wall'))
    for c in scene['columns']:
        if c['fl'] != fl:
            continue
        for b in c['b']:
            out.append(dict(ref=c['ref'], mat='rc', g=box(b[0], b[1], b[3], b[4]), z0=b[2], z1=b[5], ax=None,
                            kind='col'))
    return out


def union_len(iv):
    iv = sorted(iv)
    tot, cur = 0.0, None
    for a, b in iv:
        if cur is None or a > cur[1]:
            if cur:
                tot += cur[1] - cur[0]
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur:
        tot += cur[1] - cur[0]
    return tot


def end_probe(w, end, P):
    """khe dọc tuyến ở đầu (start) / cuối (end): trả (gap m, [ref]) hoặc None"""
    t = w['thickness']
    x, y = w[end]
    sg = -1 if end == 'start' else 1
    zb, zt = w['base']['z_min'], w['top']['z_max']
    e = 0.002
    if w['axis'] == 'x':
        strip = box(min(x, x + sg * PROBE), y - t / 2 + e, max(x, x + sg * PROBE), y + t / 2 - e)
    else:
        strip = box(x - t / 2 + e, min(y, y + sg * PROBE), x + t / 2 - e, max(y, y + sg * PROBE))
    hits = []
    for p in P:
        if p['z1'] <= zb + 0.05 or p['z0'] >= zt - 0.05:
            continue
        ii = p['g'].intersection(strip)
        if ii.is_empty or ii.area < 1e-8:
            continue
        b = ii.bounds
        if w['axis'] == 'x':
            gap = (b[0] - x) if sg > 0 else (x - b[2])
            iv = (b[1], b[3])
        else:
            gap = (b[1] - y) if sg > 0 else (y - b[3])
            iv = (b[0], b[2])
        hits.append((max(gap, 0.0), iv, p))
    hits.sort(key=lambda h: h[0])
    for i, (g, _, _) in enumerate(hits):
        cov = union_len([h[1] for h in hits if h[0] <= g + 1e-6]) / (t - 2 * e)
        if cov >= 0.5:
            refs = list(dict.fromkeys(h[2]['ref'] for h in hits if h[0] <= g + 1e-6 and h[0] >= g - 0.004))
            kinds = {h[2]['ref']: h[2]['kind'] for h in hits}
            return g, refs, kinds, 'axial'
    # góc chữ L: tường vuông góc chạm mặt bên tường này và chìa quá đầu tường
    s_end = (x if w['axis'] == 'x' else y)
    faces = ((y - t / 2, y + t / 2) if w['axis'] == 'x' else (x - t / 2, x + t / 2))
    for p in P:
        if p['kind'] != 'wall' or p['ax'] is None or p['ax'] == w['axis']:
            continue
        if p['z1'] <= zb + 0.05 or p['z0'] >= zt - 0.05:
            continue
        gx0, gy0, gx1, gy1 = p['g'].bounds
        if w['axis'] == 'x':
            a_lo, a_hi = gx0, gx1           # dọc tuyến tường này
            c_lo, c_hi = gy0, gy1           # ngang
        else:
            a_lo, a_hi = gy0, gy1
            c_lo, c_hi = gx0, gx1
        touch = any(abs(c_hi - f) <= TOL_CONTACT or abs(c_lo - f) <= TOL_CONTACT for f in faces)
        if not touch:
            continue
        if sg < 0 and a_lo < s_end - TOL_CONTACT and a_hi > s_end:
            return s_end - a_lo, [p['ref']], {p['ref']: 'wall'}, 'corner'
        if sg > 0 and a_hi > s_end + TOL_CONTACT and a_lo < s_end:
            return a_hi - s_end, [p['ref']], {p['ref']: 'wall'}, 'corner'
    return None


def along_txt(axis_name, coord):
    off = mm(coord - GRID[axis_name])
    if off == 0:
        return f'trục {axis_name}', 0
    return f'trục {axis_name} {"+" if off > 0 else "−"} {n_sp(abs(off))}', off


def shift_segs(segs, ext0, L_new, s_new0):
    if not segs:
        return
    for s in segs:
        s['d0'] = r3(s['d0'] + ext0)
        s['d1'] = r3(s['d1'] + ext0)
    segs[0]['d0'] = 0.0
    segs[-1]['d1'] = r3(L_new)
    for s in segs:
        if 's0' in s:
            s['s0'] = r3(s_new0 + s['d0'])
            s['s1'] = r3(s_new0 + s['d1'])


HO_RE = re.compile(r' – mô hình hở (\d+) mm: [^|]*$')
TIGHT = {}
for w in walls:
    if w['floor'] not in FLOORS:
        continue
    P = scene_pieces(w['floor'], w['id'])
    ext = {}
    for end in ('start', 'end'):
        r = end_probe(w, end, P)
        if r is None:
            continue
        g, refs, kinds, how = r
        if TOL_CONTACT < g <= GAP_MAX:
            ext[end] = (r3(g), refs, kinds, how)
    if not ext:
        continue
    TIGHT[w['id']] = ext

# PA2 D-T2-07 (chủ nhà 30/11 13:28–13:42Z, cửa = cửa PN3 920): phá mẩu gạch cũ T2-W12b (y −7,25…−6,80) → T2-W12c kéo tới
# đầu tường cũ T2-W12a (y −6,80) = 1 200
TIGHT.setdefault('T2-W12c', {})['end'] = (0.45, ['T2-W12a'], {'T2-W12a': 'wall'}, 'pa2')
for wid, ext in TIGHT.items():
    w = W[wid]
    model = {'start': list(w['start']), 'end': list(w['end']), 'length_mm': w['length_mm'],
             'area': copy.deepcopy(w['area']), 'setting_out': copy.deepcopy(w['setting_out'])}
    e0 = ext.get('start', (0.0,))[0]
    e1 = ext.get('end', (0.0,))[0]
    L0 = w['length']
    L1 = r3(L0 + e0 + e1)
    i = 0 if w['axis'] == 'x' else 1
    w['start'][i] = r3(w['start'][i] - e0)
    w['end'][i] = r3(w['end'][i] + e1)
    s_new0 = w['start'][i]
    w['length'] = L1
    w['length_mm'] = mm(L1)
    w['length_alc'] = r3(w.get('length_alc', L0) + e0 + e1)
    # ô cửa / cột
    for o in w['openings']:
        o['d0'] = r3(o['d0'] + e0)
        o['d1'] = r3(o['d1'] + e0)
        o['d0_mm'], o['d1_mm'] = mm(o['d0']), mm(o['d1'])
        o['jamb_left_mm'] = mm(o['d0'])
        o['jamb_right_mm'] = mm(L1) - mm(o['d1'])
    for c in w['columns_in_wall']:
        c['d0'] = r3(c['d0'] + e0)
        c['d1'] = r3(c['d1'] + e0)
    # diện tích thêm ở 2 đầu (chiều cao tại đầu)
    hb0 = w['top']['segments'][0]['z0'] - w['base']['segments'][0]['z0']
    hb1 = w['top']['segments'][-1]['z1'] - w['base']['segments'][-1]['z1']
    add = e0 * hb0 + e1 * hb1
    # đoạn đỉnh / chân
    shift_segs(w['base']['segments'], e0, L1, s_new0)
    for k in ('segments', 'scene_segments', 'structure_segments'):
        shift_segs(w['top'].get(k), e0, L1, s_new0)
    pts = w['top'].get('points') or []
    for p in pts:
        p[0] = r3(p[0] + e0)
    if pts:
        pts[0][0] = 0.0
        pts[-1][0] = r3(L1)
    # mối nối
    for j in w.get('junctions', []):
        if j.get('d') is None:
            continue
        if j['d'] <= 0.06:
            at = 'start'
            j['d'] = 0.0
        elif j['d'] >= L0 - 0.06:
            at = 'end'
            j['d'] = r3(L1)
        else:
            at = None
            j['d'] = r3(j['d'] + e0)
        m = HO_RE.search(j['type'])
        if m and at in ext:
            j['type'] = HO_RE.sub(' – xây kín tới mặt (mô hình hở %s mm, đã cộng vào chiều dài)' % m.group(1), j['type'])
    # setting_out
    so = w['setting_out']
    for end in ('start', 'end'):
        if end not in ext:
            continue
        g, refs, kinds, how = ext[end]
        c = w[end][i]
        an = so[end]['axis_along']
        txt, off = along_txt(an, c)
        so[end]['x'], so[end]['y'] = w[end]
        so[end]['along'] = txt
        so[end]['off_along_mm'] = off
        what = ('mặt cột ' if all(kinds.get(r_) == 'col' for r_ in refs) else 'mặt ') + '/'.join(refs)
        if how == 'corner':
            what = 'mặt ngoài ' + '/'.join(refs) + ' (góc)'
        so[end]['meets'] = what
    # diện tích
    ar = w['area']
    ar['gross_m2'] = r3(ar['gross_m2'] + add)
    ar['net_m2'] = r3(ar['gross_m2'] - ar['openings_m2'] - ar['columns_m2'])
    w['tight'] = {'ext_start_mm': mm(e0), 'ext_end_mm': mm(e1),
                  'meets_start': so['start'].get('meets') if 'start' in ext else None,
                  'meets_end': so['end'].get('meets') if 'end' in ext else None,
                  'how': {k: v[3] for k, v in ext.items()},
                  'rule': 'mô hình hở 3–60 mm tới mặt tường/cột cũ (hoặc tường ALC khác) → xây kín: chiều dài, '
                          'kích thước và m² tính tới MẶT cấu kiện gặp',
                  'model': model}
    st = 'xây bịt' if w['status'] == 'xây bịt' else 'xây mới'
    w['label_vi'] = '%s · %s · dài %s · cao %s–%s · %s m² net' % (
        w['id'], st, n_sp(w['length_mm']), n_sp(mm(w['height_alc']['min'])), n_sp(mm(w['height_alc']['max'])),
        f'{ar["net_m2"]:.2f}'.replace('.', ','))
    changes.append('%s: dài %s → %s (xây kín tới %s)' % (
        wid, n_sp(model['length_mm']), n_sp(w['length_mm']),
        '; '.join(f'{"đầu" if k == "start" else "cuối"} +{mm(v[0])} tới {w["setting_out"][k]["meets"]}'
                  for k, v in ext.items())))

# mối nối của tường khác trỏ tới khe đã kín (tường kia đã kéo tới mặt)
for w in walls:
    if w['floor'] not in FLOORS:
        continue
    for j in w.get('junctions', []):
        m = HO_RE.search(j['type'])
        if not m:
            continue
        if j['with'] in TIGHT:
            j['type'] = HO_RE.sub(' – kín (%s tính tới mặt tường này)' % j['with'], j['type'])
        else:
            j['type'] = HO_RE.sub(' – khe %s mm trong mô hình: chèn kín' % m.group(1), j['type'])

# ----------------------------------------------------------------------------- A5. cửa PN3 940×2200 (chủ nhà 30/11 13:15Z)
# "cửa pn3 là 940x2200" → 13:40Z "D-PN3. 920x2200": ô D-PN3 trong T1-N01 rộng 900 → 920, GIỮ TIM CỬA (mỗi bên 10 mm)
for w_ in walls:
    if w_['id'] != 'T1-N01':
        continue
    for o_ in w_['openings']:
        if o_['id'] != 'D-PN3':
            continue
        c_ = (o_['d0'] + o_['d1']) / 2
        cs_ = (o_['s0'] + o_['s1']) / 2
        o_['width_model_mm'] = o_.get('width_model_mm', o_['width_mm'])
        o_['d0'], o_['d1'] = r3(c_ - 0.46), r3(c_ + 0.46)
        o_['s0'], o_['s1'] = r3(cs_ - 0.46), r3(cs_ + 0.46)
        o_['d0_mm'], o_['d1_mm'] = mm(o_['d0']), mm(o_['d1'])
        o_['width'], o_['width_mm'] = 0.92, 920
        o_['jamb_left_mm'] = o_['d0_mm']
        o_['jamb_right_mm'] = w_['length_mm'] - o_['d1_mm']
        o_['area_in_alc_m2'] = r3(0.92 * o_['height'])
        o_['owner_3011'] = 'chủ nhà 30/11 13:40Z "D-PN3. 920x2200" (13:15Z 940) – mô hình 900, giữ tim cửa'
        for ob_ in o_.get('objects', []):
            if ob_.get('kind') == 'cửa đi':
                ob_['name'] = 'D-PN3  920×2200 (chủ nhà 30/11)'
    ar_ = w_['area']
    ar_['openings_m2'] = r3(sum(o_['area_in_alc_m2'] for o_ in w_['openings']))
    ar_['net_m2'] = r3(ar_['gross_m2'] - ar_['openings_m2'] - ar_['columns_m2'])
    changes.append('T1-N01: cửa D-PN3 900 → 920×2200, giữ tim (chủ nhà 30/11 13:40Z)')

# A6. cửa D-T2-11 710×2200 (chủ nhà 30/11 13:40Z "DT2-11 710x2200"): ô 650 → 710 trong T2-W16b, GIỮ má 200 phía bản lề
# (đầu −7,30 / T2-W16a, W17), nới về phía −y
for w_ in walls:
    if w_['id'] != 'T2-W16b':
        continue
    for o_ in w_['openings']:
        if o_['id'] != 'D-T2-11':
            continue
        o_['width_model_mm'] = o_.get('width_model_mm', o_['width_mm'])
        o_['s0'] = r3(o_['s1'] - 0.71)
        o_['d0'] = r3(o_['d1'] - 0.71)
        o_['d0_mm'] = mm(o_['d0'])
        o_['width'], o_['width_mm'] = 0.71, 710
        o_['jamb_left_mm'] = o_['d0_mm']
        o_['jamb_right_mm'] = w_['length_mm'] - o_['d1_mm']
        o_['area_in_alc_m2'] = r3(0.71 * o_['height'])
        o_['owner_3011'] = 'chủ nhà 30/11 13:40Z "DT2-11 710x2200" – mô hình 650, giữ má 200 phía bản lề'
        for ob_ in o_.get('objects', []):
            if ob_.get('kind') == 'cửa đi':
                ob_['name'] = 'D-T2-11  710×2200 (chủ nhà 30/11)'
    ar_ = w_['area']
    ar_['openings_m2'] = r3(sum(o_['area_in_alc_m2'] for o_ in w_['openings']))
    ar_['net_m2'] = r3(ar_['gross_m2'] - ar_['openings_m2'] - ar_['columns_m2'])
    changes.append('T2-W16b: cửa D-T2-11 650 → 710×2200, giữ má 200 phía bản lề (chủ nhà 30/11 13:40Z)')

# A7. công thức cửa (chủ nhà 30/11 13:42Z "cửa đi 920 - cửa vệ sinh 710") cho T2 trong tường ALC
def set_open(w_, oid, d0, width, new_id=None, name=None, note=None):
    for o_ in w_['openings']:
        if o_['id'] != oid:
            continue
        i_ = 0 if w_['axis'] == 'x' else 1
        o_['width_model_mm'] = o_.get('width_model_mm', o_['width_mm'])
        o_['d0'], o_['d1'] = r3(d0), r3(d0 + width)
        o_['s0'], o_['s1'] = r3(w_['start'][i_] + o_['d0']), r3(w_['start'][i_] + o_['d1'])
        o_['d0_mm'], o_['d1_mm'] = mm(o_['d0']), mm(o_['d1'])
        o_['width'], o_['width_mm'] = r3(width), mm(width)
        o_['jamb_left_mm'] = o_['d0_mm']
        o_['jamb_right_mm'] = w_['length_mm'] - o_['d1_mm']
        o_['area_in_alc_m2'] = r3(width * o_['height'])
        if new_id:
            o_['id'] = new_id
        if note:
            o_['owner_3011'] = note
        for ob_ in o_.get('objects', []):
            if ob_.get('kind') == 'cửa đi' and name:
                ob_['name'] = name
    ar_ = w_['area']
    ar_['openings_m2'] = r3(sum(o_['area_in_alc_m2'] for o_ in w_['openings']))
    ar_['net_m2'] = r3(ar_['gross_m2'] - ar_['openings_m2'] - ar_['columns_m2'])

RULE = 'chủ nhà 30/11 13:42Z công thức cửa đi 920 – cửa vệ sinh 710'
W = {w_['id']: w_ for w_ in walls}
set_open(W['T2-W11'], 'D-T2-01', 0.14, 0.92, name='D-T2-01  920×2200', note=RULE + ' – tường 1 200: cửa giữa, má 140')
set_open(W['T2-W08'], 'D-T2-04', 0.175, 0.71, name='D-T2-04  710×2200', note=RULE + ' – giữ má 175 phía bản lề')
set_open(W['T2-W12c'], 'D-T2-07b', 0.14, 0.92, new_id='D-T2-07', name='D-T2-07  920×2200',
         note='PA2: phá mẩu gạch cũ T2-W12b 450, T2-W12c liền 1 200, cửa 920 giữa (= cửa PN3)')
W['T2-W12c']['name'] = 'Vách PN B | khách B, y −8,00..−6,80 (PA2: phá mẩu gạch cũ T2-W12b, cửa D-T2-07 920 giữa)'
changes.append('T2: D-T2-01 920 (W11, giữa), D-T2-04 710 (W08), D-T2-07 920 giữa W12c 1 200 (PA2 phá T2-W12b) – chủ nhà 30/11 13:42Z')
# T2-W07b-B: cửa D-T2-03 920 lắp trong ô cũ 940 → không cần dải ALC (chèn vữa 10 mm mỗi bên)
r = W.pop('T2-W07b-B')
walls.remove(r)
excl.append(r)
r['status'] = 'KHÔNG XÂY'
r['reason'] = 'chủ nhà 30/11 13:42Z cửa đi 920: cửa D-T2-03 920×2200 lắp trong ô cũ 940 → chèn vữa 10 mm mỗi bên, không xây dải ALC'
r['draw'] = 'nét đứt đỏ, ghi "KHÔNG XÂY – cửa 920 trong ô cũ 940, chèn vữa 10"'
r['owner_date'] = '30/11'
r['excluded_net_m2'] = r['area']['net_m2']
changes.append('T2-W07b-B: KHÔNG XÂY – cửa D-T2-03 920 trong ô cũ 940 (chủ nhà 30/11 13:42Z)')

# ----------------------------------------------------------------------------- C. làm tròn + tổng
for w in walls:
    ar = w['area']
    g2, o2, c2 = rhu2(ar['gross_m2']), rhu2(ar['openings_m2']), rhu2(ar['columns_m2'])
    w['area_2dp'] = {'gross_m2': g2, 'openings_m2': o2, 'columns_m2': c2, 'net_m2': round(g2 - o2 - c2, 2),
                     'rule': 'làm tròn nửa lên 0,01 từng mục; net = gross − cửa − cột trên số đã làm tròn'}


def floor_sum(fl):
    rs = [r_ for r_ in walls if r_['floor'] == fl]
    s = {'walls': len(rs), 'ids': [r_['id'] for r_ in rs],
         'length_m': r3(sum(r_['length'] for r_ in rs)),
         'length_mm': sum(r_['length_mm'] for r_ in rs),
         'gross_m2': r3(sum(r_['area']['gross_m2'] for r_ in rs)),
         'openings_m2': r3(sum(r_['area']['openings_m2'] for r_ in rs)),
         'columns_m2': r3(sum(r_['area']['columns_m2'] for r_ in rs)),
         'net_m2': r3(sum(r_['area']['net_m2'] for r_ in rs)),
         'xay_moi': len([r_ for r_ in rs if r_['status'] == 'xây mới']),
         'xay_bit': len([r_ for r_ in rs if r_['status'] == 'xây bịt'])}
    for k in ('gross_m2', 'openings_m2', 'columns_m2', 'net_m2'):
        s[k.replace('_m2', '_m2_2dp')] = round(sum(r_['area_2dp'][k] for r_ in rs), 2)
    return s


old_sum = copy.deepcopy(d['summary'])
for fl in FLOORS:
    s = floor_sum(fl)
    d['summary'][fl] = s
t3 = d['summary']['T3']
d['summary']['ALL'] = {'walls': len(walls), 'net_m2': r3(sum(r_['area']['net_m2'] for r_ in walls)),
                       'gross_m2': r3(sum(r_['area']['gross_m2'] for r_ in walls)),
                       'openings_m2': r3(sum(r_['area']['openings_m2'] for r_ in walls)),
                       'length_m': r3(sum(r_['length'] for r_ in walls))}
d['summary']['T1T2'] = {k: round(d['summary']['T1'][k] + d['summary']['T2'][k], 3)
                        for k in ('walls', 'length_m', 'length_mm', 'gross_m2', 'openings_m2', 'columns_m2', 'net_m2',
                                  'gross_m2_2dp', 'openings_m2_2dp', 'columns_m2_2dp', 'net_m2_2dp',
                                  'xay_moi', 'xay_bit')}
d['summary']['T1T2']['walls'] = int(d['summary']['T1T2']['walls'])
for k in ('gross_m2_2dp', 'openings_m2_2dp', 'columns_m2_2dp', 'net_m2_2dp'):
    d['summary']['T1T2'][k] = round(d['summary']['T1T2'][k], 2)
d['summary']['ban1_30_11'] = {fl: {k: old_sum[fl][k] for k in ('walls', 'length_m', 'gross_m2', 'net_m2')}
                              for fl in ('T1', 'T2', 'ALL')}

# đối chiếu 27/11
cmp = d['compare_2711']['by_floor']
for fl in ('T1', 'T2', 'ALL'):
    cmp[fl]['now_net_m2'] = d['summary'][fl]['net_m2']
    cmp[fl]['delta_m2'] = r3(d['summary'][fl]['net_m2'] - cmp[fl]['ref_2711_net_m2'])
d['compare_2711']['note_ban2'] = ('by_floor cập nhật bản 2 (30/11 12:35Z); explain giữ theo bản 1 – thay đổi bản 2 xem '
                                  'meta.patch_ban2.changes')

# bảng đối chiếu 16/11
REC = {r_['id']: r_ for r_ in walls + excl}
for e in d['cross_check_1611']:
    r_ = REC.get(e['id'])
    if r_ is None or e['id'] not in ('T1-N06', 'T1-N04', 'T2-W05c-B', 'T2-W05d') and e['id'] not in TIGHT:
        continue
    e['now'] = r_['status']
    e['net_now_m2'] = r_['area']['net_m2'] if r_['status'] in ('xây mới', 'xây bịt') else 0.0
    if r_['status'] not in ('xây mới', 'xây bịt'):
        e['reason'] = r_.get('reason')
    elif e['id'] == 'T1-N06':
        e['reason'] = r_['reason']
    elif e['id'] in TIGHT:
        e['reason'] = ((e.get('reason') + '; ') if e.get('reason') else '') + 'bản 2: xây kín tới mặt cấu kiện gặp'
    old = e['net_1611_m2'] if e['net_1611_m2'] is not None else e.get('net_v11_m2')
    e['delta_net_m2'] = r3((e['net_now_m2'] or 0.0) - (old or 0.0))

# flags
d['flags'] = [f_ for f_ in d['flags'] if not f_.startswith('T1-N04')] + \
             ['T1-N04 KHÔNG XÂY (chủ nhà 30/11 12:35Z) – cờ chiều cao tường ranh / dầm T2-D2/C không còn áp dụng']

# meta
d['meta'].setdefault('owner_decisions', []).extend([OWNER_3011B, OWNER_3011C])
d['meta']['patch_ban2'] = {
    'script': '3d/work/ban_ve_2d/alc_thi_cong_3011/alc_walls_3011_ban2.py',
    'run': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
    'base': 'alc_walls_3011.pre_ban2.json (= alc_walls_3011.py %s, scene md5 %s)' % (
        d['meta'].get('generated'), d['meta']['sources']['scene']['md5']),
    'scene_for_tight': {'path': 'web3d/site/scene.json', 'md5': md5(P_SCENE),
                        'mtime': datetime.datetime.fromtimestamp(os.path.getmtime(P_SCENE)).strftime('%Y-%m-%d %H:%M')},
    'owner': OWNER_3011B,
    'changes': changes,
    'tight_rule': 'khe dọc tuyến 3–60 mm (phủ ≥ 50 % bề dày) hoặc góc L hụt ≤ 60 mm → kéo tới mặt; m² theo mặt–mặt',
    'rounding': 'area_2dp: làm tròn nửa lên 0,01 từng mục; tổng *_2dp = cộng số đã làm tròn',
}
d['meta']['title'] = d['meta']['title'].replace('30/11/2026', '30/11/2026 – bản 7')

# bản 3: tên tường theo chiều dài xây kín (W12c tới mặt T2-W14b)
for w_ in d['walls']:
    if w_['id'] == 'T2-W12c':
        w_['name'] = w_['name'].replace('y −7,25..−7,95', 'y −7,25..−8,00')
with open(P_JSON, 'w', encoding='utf-8') as f:
    json.dump(d, f, ensure_ascii=False, indent=1)

if __name__ == '__main__':
    print('→', P_JSON)
    for c in changes:
        print('  ', c)
    for fl in ('T1', 'T2', 'T1T2'):
        s = d['summary'][fl]
        print(fl, s['walls'], 'tường', 'dài', s['length_mm'], 'gross', s['gross_m2'], s['gross_m2_2dp'],
              'cửa', s['openings_m2_2dp'], 'cột', s['columns_m2_2dp'], 'net', s['net_m2'], s['net_m2_2dp'])
    print('ALL net', d['summary']['ALL']['net_m2'])
