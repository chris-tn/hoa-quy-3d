#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
alc_walls_3011.py – DỮ LIỆU CHUẨN TƯỜNG ALC THI CÔNG (30/11/2026)

Lô 113-114 B2-135 Hòa Quý – tường mới tấm ALC 1100×600×100 (1 lõi thép, nằm ngang, 1 lớp 100,
1 loại tấm cả nhà). Bản này phục vụ bản vẽ "vị trí + kích thước khu vực lắp" (chủ nhà 30/11 11:40Z:
"ko cần chi tiết tấm đâu! chỉ cần vị trí kích thước khu vực lắp") – KHÔNG xếp tấm, KHÔNG đếm tấm.

Nguồn (chỉ ĐỌC):
  web3d/site/scene.json                                   – mô hình 3D live (sự thật hiện hành)
  khoi_luong/bo_tri_tam/geom_walls.json, layout_results.json        – bản 16/11 (đối chiếu)
  khoi_luong/bo_tri_tam/v11_truoc_bep_cu/geom_walls.json, layout_results.json
                                                          – "bản trước" PN3-14 (T1-N01/N02) = T1 của scene live
  ban_ve_2d/data/kien_truc_2d.json                        – lưới trục (đối chiếu)
Ghi: alc_walls_3011.json (cùng thư mục).

Quy tắc đỉnh tường (chủ nhà 30/11 11:32Z "alc tới trần luôn nhé"):
  mọi tường ALC lên tới KẾT CẤU phía trên –
  T1 → mặt dưới sàn T2 (+3,50) hoặc đáy dầm (+3,25) nơi tường chạy dưới dầm;
  T2 → mặt dưới sàn mái cũ S-MAI-CU (+7,10) hoặc đáy dầm / sê nô (+6,85);
  T3 → mặt dưới tấm ALC mái (dốc) + khe đỉnh δ ≥ 20 theo KDT-T3-01/02 (khung thật I150 + lưới 40×80 @550).
  Tường đi XUYÊN trần thả WC (T2 +6,50, T3 +9,80). Chỉ tường bịt ô cũ dưới lanh tô cũ + phần dưới cửa sổ /
  trên cửa đi là không tới kết cấu.
  "Kết cấu phía trên" tại mỗi điểm dọc tường = cấu kiện thấp nhất (sàn, dầm, sê nô, mái, thép sàn) có hình
  chiếu phủ ≥ 50 % bề dày tường. Dầm lấn < 50 % → ghi "khấc tấm đỉnh", không hạ đỉnh.
  T3: thép mái trong scene là khung 25/10 (ĐÃ THAY bằng khung thật I150, chưa đo) → chỉ báo xung đột +
  diện tích phương án "dưới thép 25/10", không dùng làm đỉnh chính.

Diện tích: 1 mặt, m²; gross = ∫(đỉnh − chân) ds; ô cửa = phần ô nằm trong [chân, đỉnh]; net = gross − ô cửa.
Lỗ ống kỹ thuật (Ø150/Ø100…) KHÔNG vẽ, KHÔNG trừ (chủ nhà 30/11 11:38Z).

Chạy:  python3 alc_walls_3011.py
Bản 2 (chủ nhà 30/11 12:35Z – T1-N06 xây bịt, T1-N04 không xây, T2-W05c-B có sẵn; xây kín tới mặt; làm tròn):
       chạy TIẾP  python3 alc_walls_3011_ban2.py  (post-step, vá alc_walls_3011.json; xem docstring file đó)
"""
import json
import os
import sys
import math
import hashlib
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.normpath(os.path.join(HERE, '..', '..'))          # 3d/work
P_SCENE = os.path.join(WORK, 'web3d', 'site', 'scene.json')
P_GEOM = os.path.join(WORK, 'khoi_luong', 'bo_tri_tam', 'geom_walls.json')
P_LAYOUT = os.path.join(WORK, 'khoi_luong', 'bo_tri_tam', 'layout_results.json')
P_GEOM_V11 = os.path.join(WORK, 'khoi_luong', 'bo_tri_tam', 'v11_truoc_bep_cu', 'geom_walls.json')
P_LAYOUT_V11 = os.path.join(WORK, 'khoi_luong', 'bo_tri_tam', 'v11_truoc_bep_cu', 'layout_results.json')
P_KT = os.path.join(WORK, 'ban_ve_2d', 'data', 'kien_truc_2d.json')
OUT = os.path.join(HERE, 'alc_walls_3011.json')

FLOOR_Z = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}
FLOOR_NAME = {'T1': 'Tầng 1 (±0,000)', 'T2': 'Tầng 2 (+3,600)', 'T3': 'Tầng 3 (+7,200)'}
TOL = 0.005
HALF = 0.5           # tỉ lệ phủ bề dày tối thiểu để cấu kiện "đè" lên tường
FACE_OFF = 0.08      # dò phòng cách mặt tường 80 mm

# ----------------------------------------------------------------------------- quyết định chủ nhà
OWNER = [
    {'t': '04/11', 'q': 'tường 1 lớp 100', 'effect': 'tấm ALC 100, 1 lớp, nằm ngang (1100 dọc tường, hàng 600)'},
    {'t': '10/11', 'q': '1 loại tấm 1100×600×100 cả nhà', 'effect': 'mọi tường (kể cả xây bù 75) cắt từ 1 loại tấm'},
    {'t': '26/11 12:12Z–12:24Z', 'q': 'T3 dùng I150 cho dầm và trụ… sà gồ 40x80 đan ô 55cm',
     'effect': 'khung T3 thật khác khung 25/10 trong scene – đỉnh tường T3 đo lại tại chỗ; khe đỉnh theo KDT-T3-01/02'},
    {'t': '27/11 02:54Z', 'q': 'tường đã sẵn có (ảnh 3D khoanh T2-W04, T2-W06-B)',
     'effect': 'T2-W04, T2-W06-B là tường gạch cũ – không xây ALC (scene đã sửa)'},
    {'t': '27/11 13:06Z', 'q': 'trừ luôn nvs tầng 1 ko cần lấp + ô cửa sau k cần lấp',
     'effect': 'T1-N06 (bịt cửa WC1 cũ) và T1-N07 (bịt cửa sổ S6 PN3) KHÔNG XÂY – vẽ nét đứt, không tính (scene còn 2 tường này)'},
    {'t': '30/11 11:32Z', 'q': 'alc tới trần luôn nhé',
     'effect': 'mọi tường ALC lên tới kết cấu phía trên (sàn / dầm / mặt dưới mái), xuyên trần thả WC'},
    {'t': '30/11 11:38Z', 'q': 'mấy lỗ ống hút kia sẽ cắt sau! đừng quan tâm đến',
     'effect': 'không vẽ / ghi / trừ lỗ ống Ø150/Ø100 – 1 ghi chú chung "lỗ ống kỹ thuật khoan/cắt tại chỗ sau khi lắp tấm"'},
    {'t': '30/11 11:40Z', 'q': 'ko cần chi tiết tấm đâu! chỉ cần vị trí kích thước khu vực lắp',
     'effect': 'không bố trí tấm, không đếm tấm trên bản vẽ – chỉ vị trí, chiều dài, cao tới kết cấu, ô cửa, cao độ, m² net'},
]
NOT_BUILT = {
    'T1-N06': 'chủ nhà 27/11 13:06Z "trừ luôn nvs tầng 1 ko cần lấp" – không bịt cửa WC1 cũ trên T1-E15',
    'T1-N07': 'chủ nhà 27/11 13:06Z "ô cửa sau k cần lấp" – không bịt cửa sổ S6 PN3 trên T1-E10 '
              '(hiểu "ô cửa sau" = S6 – báo 27/11, chủ nhà chưa trả lời)',
}
GENERAL_NOTES = [
    'Lỗ ống kỹ thuật khoan/cắt tại chỗ sau khi lắp tấm (chủ nhà 30/11 11:38Z) – không thể hiện trên bản vẽ.',
    'Không bố trí tấm / không đếm tấm (chủ nhà 30/11 11:40Z) – chỉ vị trí, kích thước khu vực lắp, ô cửa, cao độ, m² net 1 mặt.',
    'Tường ALC lên tới kết cấu phía trên (chủ nhà 30/11 11:32Z), đi xuyên trần thả WC (T2 +6,50 / T3 +9,80).',
    'T3: đỉnh tường = mặt dưới tấm ALC mái (đường tham chiếu theo mô hình) trừ khe δ ≥ 20 chèn bông khoáng + keo '
    'co giãn ±25 % (KDT-T3-01/02); khung thật I150 + lưới hộp 40×80 @550 CHƯA ĐO → đo cao độ đáy thép tại từng tuyến '
    'tường trước khi cắt hàng tấm trên cùng; lợp mái trước, xây hàng trên cùng sau.',
    'Cao độ tuyệt đối theo ±0,000 = sàn T1; T2 +3,600; T3 +7,200. Kích thước bản vẽ mm, ghi chú số thập phân dấu phẩy.',
]

# ----------------------------------------------------------------------------- tiện ích


def r3(v):
    return None if v is None else round(float(v) + 0.0, 3)


def r4(v):
    return None if v is None else round(float(v) + 0.0, 4)


def mm(v):
    return int(round(v * 1000.0))


def vn(v, nd=2):
    """số kiểu VN: phân nhóm nghìn bằng dấu cách, thập phân dấu phẩy"""
    if v is None:
        return '—'
    s = ('{:,.%df}' % nd).format(v)
    return s.replace(',', ' ').replace('.', ',')


def vmm(v):
    return vn(mm(v), 0)


def lev(z):
    """cao độ kiểu ±0,000 / +3,600"""
    if abs(z) < 5e-4:
        return '±0,000'
    return ('+' if z > 0 else '−') + vn(abs(z), 3).replace(' ', '')


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def pip(x, y, poly):
    """điểm trong đa giác (ray casting)"""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y):
            xc = xi + (y - yi) * (xj - xi) / (yj - yi)
            if x < xc:
                inside = not inside
        j = i
    return inside


def in_poly_holes(x, y, outer, holes):
    if not pip(x, y, outer):
        return False
    for h in holes or []:
        if pip(x, y, h):
            return False
    return True


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def lin(z0, z1, s0, s1, s):
    if abs(s1 - s0) < 1e-12:
        return z0
    return z0 + (z1 - z0) * (s - s0) / (s1 - s0)


# ----------------------------------------------------------------------------- đọc dữ liệu
scene = json.load(open(P_SCENE, encoding='utf-8'))
geom16 = json.load(open(P_GEOM, encoding='utf-8'))
lay16 = json.load(open(P_LAYOUT, encoding='utf-8'))
geomv11 = json.load(open(P_GEOM_V11, encoding='utf-8')) if os.path.exists(P_GEOM_V11) else None
layv11 = json.load(open(P_LAYOUT_V11, encoding='utf-8')) if os.path.exists(P_LAYOUT_V11) else None
kt = json.load(open(P_KT, encoding='utf-8')) if os.path.exists(P_KT) else None

G16 = {w['id']: w for w in geom16['walls']}
GV11 = {w['id']: w for w in geomv11['walls']} if geomv11 else {}
META = scene['meta']
GX = META['coords']['grids_x']        # {'1*':0,'1':1.8,...}
GY = META['coords']['grids_y']        # {'C':0,'B':-5,'A':-10}


def live(o):
    """đối tượng hiện hành: bỏ bản wc5_old (lớp WC5 bật mặc định)"""
    return not o.get('wc5_old')


WALLS = [w for w in scene['walls'] if live(w)]
ROOMS = scene['rooms']                 # phòng WC chỉ có bản wc5_old → giữ hết để dò mặt tường
DOORS = scene['doors']
WINDOWS = [o for o in scene['windows'] if live(o)]

# ----------------------------------------------------------------------------- lưới trục
GRID = {
    'x': [{'name': k, 'x': v} for k, v in sorted(GX.items(), key=lambda kv: kv[1])],
    'y': [{'name': k, 'y': v} for k, v in sorted(GY.items(), key=lambda kv: -kv[1])],
}
for arr, key in ((GRID['x'], 'x'), (GRID['y'], 'y')):
    for i, g in enumerate(arr):
        g['to_next_mm'] = mm(abs(arr[i + 1][key] - g[key])) if i + 1 < len(arr) else None
grid_check = []
if kt:
    ktx = {g['name']: g['x'] for g in kt['grids']['x']}
    kty = {g['name']: g['y'] for g in kt['grids']['y']}
    for k, v in GX.items():
        if abs(ktx.get(k, 1e9) - v) > 1e-6:
            grid_check.append('trục %s: scene %.3f ≠ kien_truc_2d %s' % (k, v, ktx.get(k)))
    for k, v in GY.items():
        if abs(kty.get(k, 1e9) - v) > 1e-6:
            grid_check.append('trục %s: scene %.3f ≠ kien_truc_2d %s' % (k, v, kty.get(k)))


def nearest_axis(v, which):
    gs = GX if which == 'x' else GY
    name, gv = min(gs.items(), key=lambda kv: abs(kv[1] - v))
    return name, gv, v - gv


def axis_txt(v, which):
    name, gv, d = nearest_axis(v, which)
    if abs(d) < 5e-4:
        return 'trục %s' % name
    return 'trục %s %s %s' % (name, '+' if d > 0 else '−', vmm(abs(d)))


# ----------------------------------------------------------------------------- kết cấu phía trên
def build_struct():
    E = []
    for o in scene['slabs']:
        if not live(o):
            continue
        if 'p' in o:
            p = o['p']
            E.append(dict(kind='poly', ref=o['ref'], cat='sàn', name=o['name'], outer=p['o'],
                          holes=p.get('i', []), pl=p['pl'], grp=o['fl'], mat=o.get('mat')))
        for b in o.get('b', []):
            E.append(dict(kind='box', ref=o['ref'], cat='sàn/console', name=o['name'], box=b, grp=o['fl']))
    for o in scene['beams']:
        for b in o.get('b', []):
            cat = 'sê nô BTCT' if o['ref'] == 'SE-NO' else 'dầm BTCT'
            E.append(dict(kind='box', ref=o['ref'], cat=cat, name=o['name'], box=b, grp=o['fl']))
    for o in scene['roof']:
        if 'p' in o and o.get('cat') == 'roof':
            p = o['p']
            cat = 'mái kính' if o.get('mat') == 'glass' else 'tấm ALC mái'
            E.append(dict(kind='poly', ref=o['ref'], cat=cat, name=o['name'], outer=p['o'],
                          holes=p.get('i', []), pl=p['pl'], grp=o['fl'], mat=o.get('mat')))
        if o['ref'] == 'MAI-KINH-PK-XA':
            for b in o.get('b', []):
                E.append(dict(kind='box', ref=o['ref'], cat='dầm mép mái kính', name=o['name'], box=b, grp=o['fl']))
    for o in scene['steel']:
        role = o.get('role', '')
        if role in ('column', 'bracing', 'equipment stand'):
            continue
        st, en = o['start'], o['end']
        dx, dy = en[0] - st[0], en[1] - st[1]
        if abs(dx) > 1e-6 and abs(dy) > 1e-6:
            continue                                  # thanh chéo mặt bằng – bỏ
        ax = 'x' if abs(dx) > abs(dy) else 'y'
        b = o['bh'][0] / 1000.0
        h = o['bh'][1] / 1000.0
        if ax == 'x':
            c0, c1, z0, z1, pc = st[0], en[0], st[2], en[2], st[1]
        else:
            c0, c1, z0, z1, pc = st[1], en[1], st[2], en[2], st[0]
        if c1 < c0:
            c0, c1, z0, z1 = c1, c0, z1, z0
        grp = 'MAI' if o['fl'] == 'MAI' else o['fl']
        E.append(dict(kind='bar', ref=o['ref'], cat='thép ' + o.get('section', o.get('sec', '')),
                      name=o.get('role', ''), ax=ax, c0=c0, c1=c1, zc0=z0, zc1=z1, pc=pc, b=b, h=h,
                      grp=grp, steel=True))
    return E


STRUCT = build_struct()


class Wall:
    def __init__(self, o):
        self.o = o
        self.ref = o['ref']
        self.fl = o['fl']
        self.ax = o['ax']
        self.s0, self.s1 = o['run']
        self.p0, self.p1 = o['across']
        self.t = self.p1 - self.p0
        self.pc = 0.5 * (self.p0 + self.p1)
        self.L = self.s1 - self.s0
        self.zf = FLOOR_Z[self.fl]
        self.ops = o.get('op', [])
        self.pieces = o.get('h', [])

    def pt(self, s, p=None):
        p = self.pc if p is None else p
        return (s, p) if self.ax == 'x' else (p, s)

    def rect(self):
        if self.ax == 'x':
            return (self.s0, self.s1, self.p0, self.p1)
        return (self.p0, self.p1, self.s0, self.s1)

    def zrange(self):
        if not self.pieces:
            return (self.zf, self.zf + 3.0)
        zb = min(min(p[5], p[6]) for p in self.pieces)
        zt = max(max(p[7], p[8]) for p in self.pieces)
        return (zb, zt)


def elem_breaks(e, w):
    out = []
    if e['kind'] == 'box':
        x0, y0, z0, x1, y1, z1 = e['box']
        out += [x0, x1] if w.ax == 'x' else [y0, y1]
    elif e['kind'] == 'poly':
        for ring in [e['outer']] + list(e['holes']):
            n = len(ring)
            for i in range(n):
                P, Q = ring[i], ring[(i + 1) % n]
                if w.ax == 'x':
                    ps, pp, qs, qp = P[0], P[1], Q[0], Q[1]
                else:
                    ps, pp, qs, qp = P[1], P[0], Q[1], Q[0]
                if (pp - w.pc) * (qp - w.pc) <= 0 and abs(qp - pp) > 1e-12:
                    out.append(ps + (w.pc - pp) * (qs - ps) / (qp - pp))
                elif abs(pp - w.pc) < 1e-9:
                    out.append(ps)
    elif e['kind'] == 'bar':
        if e['ax'] == w.ax:
            out += [e['c0'], e['c1']]
        else:
            out += [e['pc'] - e['b'] / 2, e['pc'] + e['b'] / 2]
    return out


def elem_present(e, w, s):
    """cấu kiện có đè (≥ 50 % bề dày) lên dải tường tại s? trả (True/False, overlap)"""
    if e['kind'] == 'box':
        x0, y0, z0, x1, y1, z1 = e['box']
        lo, hi, a0, a1 = (x0, x1, y0, y1) if w.ax == 'x' else (y0, y1, x0, x1)
        if not (lo - 1e-9 <= s <= hi + 1e-9):
            return False, 0.0
        ov = overlap(a0, a1, w.p0, w.p1)
        return ov >= HALF * w.t - 1e-9, ov
    if e['kind'] == 'poly':
        x, y = w.pt(s)
        ok = in_poly_holes(x, y, e['outer'], e['holes'])
        return ok, (w.t if ok else 0.0)
    if e['kind'] == 'bar':
        if e['ax'] == w.ax:
            if not (e['c0'] - 1e-9 <= s <= e['c1'] + 1e-9):
                return False, 0.0
            ov = overlap(e['pc'] - e['b'] / 2, e['pc'] + e['b'] / 2, w.p0, w.p1)
            return ov >= HALF * w.t - 1e-9, ov
        if not (e['pc'] - e['b'] / 2 - 1e-9 <= s <= e['pc'] + e['b'] / 2 + 1e-9):
            return False, 0.0
        ov = overlap(e['c0'], e['c1'], w.p0, w.p1)
        return ov >= HALF * w.t - 1e-9, ov
    return False, 0.0


def elem_under(e, w, s):
    if e['kind'] == 'box':
        return e['box'][2]
    if e['kind'] == 'poly':
        x, y = w.pt(s)
        a, bx, by = e['pl']
        return a + bx * x + by * y
    if e['kind'] == 'bar':
        if e['ax'] == w.ax:
            return lin(e['zc0'], e['zc1'], e['c0'], e['c1'], s) - e['h'] / 2
        return lin(e['zc0'], e['zc1'], e['c0'], e['c1'], w.pc) - e['h'] / 2
    return None


def src_txt(e):
    if e is None:
        return None
    if e['kind'] == 'poly' and e['cat'] == 'sàn':
        return 'mặt dưới sàn %s' % e['ref']
    if e['kind'] == 'poly' and e['cat'] == 'tấm ALC mái':
        return 'mặt dưới tấm ALC mái %s' % e['ref']
    if e['kind'] == 'poly':
        return 'mặt dưới %s %s' % (e['cat'], e['ref'])
    if e['kind'] == 'box':
        return 'đáy %s %s' % (e['cat'], e['ref'])
    return 'đáy %s %s (khung 25/10)' % (e['cat'], e['ref'])


PRIO = {'dầm BTCT': 0, 'sàn': 1, 'sàn/console': 2, 'sê nô BTCT': 3}


def envelope(w, elems, zmin):
    """mặt dưới kết cấu thấp nhất phía trên tường – danh sách đoạn (s0, s1, z0, z1, e)"""
    bps = {w.s0, w.s1}
    for e in elems:
        for b in elem_breaks(e, w):
            if w.s0 + 1e-7 < b < w.s1 - 1e-7:
                bps.add(round(b, 7))
    bps = sorted(bps)
    segs = []
    partial = {}
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-7:
            continue
        m = 0.5 * (a + b)
        funcs = []
        for e in elems:
            ok, ov = elem_present(e, w, m)
            if not ok:
                if ov > 0.004 and e['kind'] in ('box', 'bar'):
                    za = elem_under(e, w, m)
                    if za is not None and za > zmin:
                        partial.setdefault(e['ref'], (ov, za, a, b))
                        pa = partial[e['ref']]
                        partial[e['ref']] = (pa[0], pa[1], min(pa[2], a), max(pa[3], b))
                continue
            za, zb = elem_under(e, w, a + 1e-9), elem_under(e, w, b - 1e-9)
            if min(za, zb) > zmin:
                funcs.append((za, zb, e))
        if not funcs:
            segs.append([a, b, None, None, None])
            continue
        cuts = {0.0, 1.0}
        for i in range(len(funcs)):
            for j in range(i + 1, len(funcs)):
                d0 = funcs[i][0] - funcs[j][0]
                d1 = funcs[i][1] - funcs[j][1]
                if d0 * d1 < 0:
                    cuts.add(d0 / (d0 - d1))
        cuts = sorted(cuts)
        for u0, u1 in zip(cuts, cuts[1:]):
            um = 0.5 * (u0 + u1)
            best = min(funcs, key=lambda f: (round(f[0] + (f[1] - f[0]) * um, 5), PRIO.get(f[2]['cat'], 5)))
            sa, sb = a + (b - a) * u0, a + (b - a) * u1
            za = best[0] + (best[1] - best[0]) * u0
            zb = best[0] + (best[1] - best[0]) * u1
            segs.append([sa, sb, za, zb, best[2]])
    # gộp đoạn liền, cùng nguồn, thẳng hàng
    out = []
    for sg in segs:
        if out:
            pr = out[-1]
            if (pr[4] is sg[4] and pr[3] is not None and sg[2] is not None and abs(pr[3] - sg[2]) < 1e-6):
                slope_p = (pr[3] - pr[2]) / (pr[1] - pr[0])
                slope_s = (sg[3] - sg[2]) / (sg[1] - sg[0])
                if abs(slope_p - slope_s) < 1e-6:
                    pr[1], pr[3] = sg[1], sg[3]
                    continue
            if pr[4] is None and sg[4] is None:
                pr[1] = sg[1]
                continue
        out.append(list(sg))
    return out, partial


def prof_at(segs, s, side='mid'):
    """giá trị z của profile tại s (side 'L' = giới hạn trái, 'R' = phải)"""
    for sg in segs:
        a, b, z0, z1 = sg[0], sg[1], sg[2], sg[3]
        if z0 is None:
            continue
        if side == 'L' and a < s <= b + 1e-9:
            return lin(z0, z1, a, b, s)
        if side == 'R' and a - 1e-9 <= s < b:
            return lin(z0, z1, a, b, s)
        if side == 'mid' and a - 1e-9 <= s <= b + 1e-9:
            return lin(z0, z1, a, b, s)
    return None


def integ(segs):
    return sum((sg[1] - sg[0]) * 0.5 * (sg[2] + sg[3]) for sg in segs if sg[2] is not None)


def diff_segs(top, base):
    """∫(top − base) với 2 profile từng đoạn tuyến tính"""
    bps = sorted({sg[0] for sg in top} | {sg[1] for sg in top} | {sg[0] for sg in base} | {sg[1] for sg in base})
    tot = 0.0
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-9:
            continue
        ta, tb = prof_at(top, a, 'R'), prof_at(top, b, 'L')
        ba, bb = prof_at(base, a, 'R'), prof_at(base, b, 'L')
        if None in (ta, tb, ba, bb):
            continue
        tot += (b - a) * 0.5 * ((ta - ba) + (tb - bb))
    return tot


def prof_min_max(segs, a, b, mode):
    vals = []
    for sg in segs:
        if sg[2] is None:
            continue
        lo, hi = max(a, sg[0]), min(b, sg[1])
        if hi - lo < -1e-9:
            continue
        vals += [lin(sg[2], sg[3], sg[0], sg[1], lo), lin(sg[2], sg[3], sg[0], sg[1], hi)]
    if not vals:
        return None
    return min(vals) if mode == 'min' else max(vals)


# ----------------------------------------------------------------------------- mảnh tường scene
def classify_pieces(w):
    out = []
    for pc in w.pieces:
        a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = pc
        kind = 'full'
        for op in w.ops:
            os0, os1, oz0, oz1 = op[:4]
            if os0 - TOL <= s0 and s1 <= os1 + TOL:
                if abs(zb0 - oz1) < 0.011 and abs(zb1 - oz1) < 0.011:
                    kind = 'above'
                elif abs(zt0 - oz0) < 0.011 and abs(zt1 - oz0) < 0.011:
                    kind = 'below'
        out.append((kind, s0, s1, zb0, zb1, zt0, zt1))
    return out


def merge_segs(segs):
    segs = sorted(segs, key=lambda x: x[0])
    out = []
    for sg in segs:
        sg = list(sg)
        if out and abs(out[-1][1] - sg[0]) < 1e-6 and abs(out[-1][3] - sg[2]) < 1e-6 \
                and out[-1][4] == sg[4]:
            pr = out[-1]
            sp = (pr[3] - pr[2]) / max(pr[1] - pr[0], 1e-12)
            ss = (sg[3] - sg[2]) / max(sg[1] - sg[0], 1e-12)
            if abs(sp - ss) < 1e-6:
                pr[1], pr[3] = sg[1], sg[3]
                continue
        out.append(sg)
    return out


def scene_profiles(w):
    pcs = classify_pieces(w)
    base = [[p[1], p[2], p[3], p[4], 'scene'] for p in pcs if p[0] in ('full', 'below')]
    top = [[p[1], p[2], p[5], p[6], 'scene'] for p in pcs if p[0] in ('full', 'above')]
    base = merge_segs(base)
    top = merge_segs(top)
    # lấp khe chân (ô cửa chạm chân) bằng giá trị bên trái / phải
    filled = []
    cur = w.s0
    for i, sg in enumerate(base):
        if sg[0] > cur + 1e-6:
            zfill = filled[-1][3] if filled else sg[2]
            filled.append([cur, sg[0], zfill, zfill, 'ô cửa'])
        filled.append(sg)
        cur = sg[1]
    if cur < w.s1 - 1e-6:
        zfill = filled[-1][3] if filled else w.zf
        filled.append([cur, w.s1, zfill, zfill, 'ô cửa'])
    if not filled:
        filled = [[w.s0, w.s1, w.zf, w.zf, 'sàn']]
    base = merge_segs([[a, b, z0, z1, 'x'] for a, b, z0, z1, _ in filled])
    # lấp khe đỉnh (ô cửa chạm đỉnh – vd. tường bịt có cửa mới) bằng đầu ô
    tfill = []
    cur = w.s0
    for sg in top + [[w.s1, w.s1, None, None, 'end']]:
        if sg[0] > cur + 1e-6:
            zh = None
            for op in w.ops:
                if op[0] - TOL <= cur and sg[0] <= op[1] + TOL:
                    zh = op[3]
            if zh is None:
                zh = tfill[-1][3] if tfill else (sg[2] if sg[2] is not None else w.zf + 3.0)
            tfill.append([cur, sg[0], zh, zh, 'đầu ô'])
        if sg[2] is not None:
            tfill.append(sg)
            cur = sg[1]
    top = merge_segs([[a, b, z0, z1, 'x'] for a, b, z0, z1, _ in tfill])
    piece_area = sum((p[2] - p[1]) * (0.5 * (p[5] + p[6]) - 0.5 * (p[3] + p[4])) for p in pcs)
    return base, top, piece_area, pcs


# ----------------------------------------------------------------------------- phòng hai bên
def find_room(fl, x, y):
    for r in ROOMS:
        if r['fl'] != fl:
            continue
        if in_poly_holes(x, y, r['poly'], r.get('holes')):
            return r
    return None


def side_names(w):
    if w.ax == 'x':
        return {'+': '+y (phía ĐÔNG – về trục C)', '-': '−y (phía TÂY – về trục A)'}
    return {'+': '+x (phía NAM – về mặt tiền)', '-': '−x (phía BẮC – về mặt sau trục 1*)'}


def outside_label(w, x, y):
    if y > 0.0 or y < -10.0 or x < 0.0:
        return 'ngoài ranh đất (nhà bên / mặt hậu)'
    if w.fl == 'T3' and x > 15.9:
        return 'ngoài nhà (trên sân trước)'
    return 'không thuộc phòng nào (trong tường / hộp kỹ thuật / ngoài nhà)'


def faces(w):
    n = max(4, int(math.ceil(w.L / 0.05)))
    res = {}
    for sgn in ('+', '-'):
        p = (w.p1 + FACE_OFF) if sgn == '+' else (w.p0 - FACE_OFF)
        runs = []
        for i in range(n):
            s = w.s0 + (i + 0.5) * w.L / n
            x, y = w.pt(s, p)
            r = find_room(w.fl, x, y)
            if r is None:
                x2, y2 = w.pt(s, (w.p1 + 0.2) if sgn == '+' else (w.p0 - 0.2))
                r = find_room(w.fl, x2, y2)
            key = r['ref'] if r else None
            if key is None:
                for o2 in WALLS:
                    if o2['fl'] != w.fl or o2['id'] == w.o['id']:
                        continue
                    qx0, qx1, qy0, qy1 = rect_of(o2)
                    if qx0 - 1e-6 <= x <= qx1 + 1e-6 and qy0 - 1e-6 <= y <= qy1 + 1e-6:
                        key = 'áp %s (%s)' % (o2['ref'], {'existing_brick': 'tường cũ', 'alc_new': 'ALC',
                                                           'pipe_box': 'hộp gen', 'glass': 'kính'}.get(o2['mat'], o2['mat']))
                        break
            if key is None:
                key = outside_label(w, x, y)
            lab = ('%s %s (%s)' % (r['ref'], r['name'], r.get('flat', ''))) if r else key
            s_a, s_b = w.s0 + i * w.L / n, w.s0 + (i + 1) * w.L / n
            if runs and runs[-1]['key'] == key:
                runs[-1]['d1'] = s_b - w.s0
            else:
                runs.append({'key': key, 'room': r['ref'] if r else None, 'label': lab,
                             'flat': r.get('flat') if r else None, 'd0': s_a - w.s0, 'd1': s_b - w.s0})
        # bỏ đoạn rất ngắn (< 0,10) nằm giữa 2 đoạn – nhiễu tại góc
        clean = [rr for rr in runs if rr['room'] or (rr['d1'] - rr['d0']) > 0.125 or len(runs) == 1
                 or rr['d0'] < 1e-6 or rr['d1'] > w.L - 1e-6]
        res[sgn] = [{'room': rr['room'], 'label': rr['label'], 'flat': rr['flat'],
                     'd0': r3(rr['d0']), 'd1': r3(rr['d1'])} for rr in clean]
    return res


# ----------------------------------------------------------------------------- chỗ giao tường
COLS = [c for c in scene['columns']]


def rect_of(o):
    if o.get('ax') == 'x':
        return (o['run'][0], o['run'][1], o['across'][0], o['across'][1])
    return (o['across'][0], o['across'][1], o['run'][0], o['run'][1])


def gap_between(a, b):
    """khoảng hở giữa 2 hình chữ nhật mặt bằng (0 nếu chạm / chồng)"""
    dx = max(0.0, max(a[0], b[0]) - min(a[1], b[1]))
    dy = max(0.0, max(a[2], b[2]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def junctions(w, wz=None, base=None, top=None):
    out = []
    X0, X1, Y0, Y1 = w.rect()
    tol = 0.05
    wz = wz or w.zrange()
    for o in WALLS:
        if o['id'] == w.o['id'] or o['fl'] != w.fl:
            continue
        qx0, qx1, qy0, qy1 = rect_of(o)
        ix = overlap(X0 - tol, X1 + tol, qx0, qx1)
        iy = overlap(Y0 - tol, Y1 + tol, qy0, qy1)
        if ix <= 0 or iy <= 0:
            continue
        gap = gap_between((X0, X1, Y0, Y1), (qx0, qx1, qy0, qy1))
        q = Wall(o)
        qz = q.zrange()
        # cao độ tường này tại chỗ giao (theo profile chân / đỉnh)
        if base and top:
            sa = max(w.s0, (max(X0, qx0) if w.ax == 'x' else max(Y0, qy0)) - tol)
            sb = min(w.s1, (min(X1, qx1) if w.ax == 'x' else min(Y1, qy1)) + tol)
            if sb < sa:
                sa = sb = min(max(sa, w.s0), w.s1)
            zb_ = prof_min_max(base, sa, sb, 'min')
            zt_ = prof_min_max(top, sa, sb, 'max')
            if zb_ is not None and zt_ is not None:
                wz = (zb_, zt_)
        zov = overlap(wz[0], wz[1], qz[0], qz[1])
        if zov < 0.05:
            rel = 'dưới' if qz[1] <= wz[0] + 0.06 else 'trên'
            out.append({'with': o['ref'], 'mat': o['mat'], 'type': 'tường %s – chồng theo phương đứng (%s %s → %s)'
                        % (rel, o['ref'], lev(qz[0]), lev(qz[1])), 'd': None, 'd_mm': None})
            continue
        # vị trí dọc tường w
        if w.ax == 'x':
            i0, i1 = max(X0, qx0), min(X1, qx1)
        else:
            i0, i1 = max(Y0, qy0), min(Y1, qy1)
        i0 = max(i0, w.s0)
        i1 = min(i1, w.s1)
        if i1 < i0:
            i0 = i1 = (w.s0 if abs(qx0 - X1) > abs(qx1 - X0) else w.s1) if False else (i0 + i1) / 2
        dmid = 0.5 * (i0 + i1)
        at_start = i0 <= w.s0 + 0.05
        at_end = i1 >= w.s1 - 0.05
        if q.ax != w.ax:
            # q vuông góc: run của q chạy theo phương across của w
            t2 = 0.015 + (gap if gap <= tol else 0.0)
            ext_neg = w.p0 - q.s0
            ext_pos = q.s1 - w.p1
            w_butts = (at_end and abs(w.s1 - q.p0) < t2) or (at_start and abs(w.s0 - q.p1) < t2)
            q_butts = abs(q.s0 - w.p1) < t2 or abs(q.s1 - w.p0) < t2
            side = ('+' if abs(q.s0 - w.p1) < t2 else '-') if q_butts else None
            end_txt = 'ĐẦU' if at_start else 'CUỐI'
            if w_butts:
                if ext_neg > 0.05 and ext_pos > 0.05:
                    typ = 'chữ T – %s tường này tựa vào giữa %s' % (end_txt, o['ref'])
                else:
                    typ = 'góc L – %s tường này tựa vào mặt %s' % (end_txt, o['ref'])
                d = 0.0 if at_start else w.L
            elif q_butts and (at_start or at_end):
                typ = 'góc L – %s tựa vào mặt tường này ở %s (tường này chạy suốt góc)' % (o['ref'], end_txt)
                d = 0.0 if at_start else w.L
            elif q_butts:
                typ = 'chữ T – %s tựa vào cạnh tường này' % o['ref']
                d = dmid - w.s0
            else:
                typ = 'chồng khối với %s (đoạn %s–%s, %s → %s)' % (o['ref'], vmm(i0 - w.s0), vmm(i1 - w.s0),
                                                                  lev(max(wz[0], qz[0])), lev(min(wz[1], qz[1])))
                d = dmid - w.s0
            if gap > 1e-4:
                typ += ' – mô hình hở %s mm: xây kín, chèn khe' % vmm(gap)
            out.append({'with': o['ref'], 'mat': o['mat'], 'type': typ, 'side': side,
                        'd': r3(d), 'd_mm': mm(d), 'gap_mm': mm(gap)})
        else:
            aov = overlap(w.p0, w.p1, q.p0, q.p1)
            if aov > 0.3 * min(w.t, q.t):
                if at_start and not at_end:
                    typ, d = 'nối tiếp thẳng hàng với %s (ĐẦU tường)' % o['ref'], 0.0
                elif at_end and not at_start:
                    typ, d = 'nối tiếp thẳng hàng với %s (CUỐI tường)' % o['ref'], w.L
                else:
                    typ, d = 'trùng tuyến với %s (chồng đoạn %s–%s)' % (o['ref'], vmm(i0 - w.s0), vmm(i1 - w.s0)), dmid - w.s0
            else:
                sd = '+' if q.pc > w.pc else '-'
                typ = 'áp mặt song song %s (phía %s, đoạn %s–%s)' % (o['ref'], sd, vmm(i0 - w.s0), vmm(i1 - w.s0))
                d = dmid - w.s0
            if gap > 1e-4:
                typ += ' – mô hình hở %s mm: xây kín, chèn khe' % vmm(gap)
            out.append({'with': o['ref'], 'mat': o['mat'], 'type': typ, 'd': r3(d), 'd_mm': mm(d), 'gap_mm': mm(gap)})
    # cột BTCT tầng này
    for c in COLS:
        if c['fl'] != w.fl:
            continue
        for b in c['b']:
            ix = overlap(X0 - tol, X1 + tol, b[0], b[3])
            iy = overlap(Y0 - tol, Y1 + tol, b[1], b[4])
            if ix <= 0 or iy <= 0:
                continue
            if overlap(wz[0], wz[1], b[2], b[5]) < 0.05:
                continue
            lo, hi = (b[0], b[3]) if w.ax == 'x' else (b[1], b[4])
            cgap = gap_between((X0, X1, Y0, Y1), (b[0], b[3], b[1], b[4]))
            if hi <= w.s0 + 0.02:
                typ, d = 'đầu tường áp cột BTCT %s' % c['ref'], 0.0
            elif lo >= w.s1 - 0.02:
                typ, d = 'cuối tường áp cột BTCT %s' % c['ref'], w.L
            else:
                typ, d = 'cột BTCT %s nằm trong / sát tuyến tường' % c['ref'], 0.5 * (max(lo, w.s0) + min(hi, w.s1)) - w.s0
            if cgap > 1e-4:
                typ += ' – mô hình hở %s mm: xây kín tới mặt cột' % vmm(cgap)
            out.append({'with': c['ref'], 'mat': 'cột BTCT', 'type': typ, 'd': r3(d), 'd_mm': mm(d), 'gap_mm': mm(cgap)})
    # cột thép T3 (khung 25/10 – chỉ tham khảo)
    if w.fl == 'T3':
        for o in scene['steel']:
            if o.get('role') != 'column' or o['fl'] != 'T3':
                continue
            x, y = o['start'][0], o['start'][1]
            hb = o['bh'][0] / 2000.0
            if overlap(X0 - tol, X1 + tol, x - hb, x + hb) > 0 and overlap(Y0 - tol, Y1 + tol, y - hb, y + hb) > 0:
                s = x if w.ax == 'x' else y
                out.append({'with': o['ref'], 'mat': 'cột thép %s (khung 25/10 – khung thật I150 chưa đo)'
                            % o.get('section', ''), 'type': 'cột thép trong tuyến tường', 'd': r3(s - w.s0),
                            'd_mm': mm(s - w.s0)})
    out.sort(key=lambda j: (j['d'] is None, j['d'] if j['d'] is not None else 0))
    return out


# ----------------------------------------------------------------------------- ô cửa
def opening_objects(w, op):
    """cửa / cửa sổ scene nằm trong ô"""
    s0, s1, z0, z1 = op[:4]
    hits = []
    for coll, kindname in ((DOORS, 'cửa đi'), (WINDOWS, 'cửa sổ')):
        for o in coll:
            if o['fl'] != w.fl:
                continue
            if o.get('wall') and o['wall'] != w.ref:
                continue
            for b in o.get('b', [])[:1]:
                cx, cy = 0.5 * (b[0] + b[3]), 0.5 * (b[1] + b[4])
                if w.ax == 'x':
                    s, p = cx, cy
                else:
                    s, p = cy, cx
                if s0 - 0.03 <= s <= s1 + 0.03 and w.p0 - 0.06 <= p <= w.p1 + 0.06:
                    hits.append({'obj_id': o['id'], 'ref': o.get('ref'), 'kind': o.get('kind') or kindname,
                                 'name': o.get('name')})
    return hits


def host_lintel(w):
    """tường bịt: tìm tường cũ chứa ô và phần tường cũ phía trên đỉnh ô (lanh tô cũ)"""
    zb, zt = w.zrange()
    for o in WALLS:
        if o['fl'] != w.fl or o['id'] == w.o['id'] or o['mat'] != 'existing_brick':
            continue
        q = Wall(o)
        if q.ax != w.ax or overlap(q.p0, q.p1, w.p0, w.p1) < 0.5 * w.t:
            continue
        if overlap(q.s0, q.s1, w.s0, w.s1) < 0.5 * w.L:
            continue
        above = [p for p in q.pieces if p[1] <= w.s0 + 0.02 and p[2] >= w.s1 - 0.02 and abs(p[5] - zt) < 0.02]
        if not above:
            above = [p for p in q.pieces if overlap(p[1], p[2], w.s0, w.s1) > 0.5 * w.L and abs(p[5] - zt) < 0.02]
        if above:
            p = above[0]
            return {'host': q.ref, 'host_piece_z': [r3(p[5]), r3(max(p[7], p[8]))],
                    'txt': 'tường cũ %s còn phía trên ô (%s → %s) = lanh tô / tường cũ giữ'
                           % (q.ref, lev(p[5]), lev(max(p[7], p[8])))}
    return None


# ----------------------------------------------------------------------------- xử lý từng tường
def status_of(o):
    ref, st, mat = o['ref'], o.get('st', ''), o['mat']
    if ref in NOT_BUILT:
        return 'KHÔNG XÂY'
    if 'bịt' in st or ref.endswith('-B'):
        return 'xây bịt'
    return 'xây mới'


def base_on(w, z, s):
    """mô tả chỗ đặt chân tường"""
    if abs(z - w.zf) < 0.002:
        on = {'T1': 'mặt sàn T1 ±0,000', 'T2': 'mặt sàn T2 +3,600', 'T3': 'mặt sàn T3 +7,200'}[w.fl]
        if w.fl == 'T3':
            x, y = w.pt(s)
            for sl in scene['slabs']:
                if sl['fl'] == 'T3' and 'p' in sl and in_poly_holes(x, y, sl['p']['o'], sl['p'].get('i')):
                    on += ' – %s' % ('sàn mái BTCT cũ S-MAI-CU' if sl['ref'] == 'S-MAI-CU' else
                                     'sàn ALC mới F-T3 trên thép' if sl['ref'] == 'F-T3' else sl['ref'])
                    break
        return on
    x, y = w.pt(s)
    for o in WALLS:
        if o['fl'] != w.fl or o['id'] == w.o['id']:
            continue
        q = Wall(o)
        qx0, qx1, qy0, qy1 = q.rect()
        if not (qx0 - 1e-6 <= x <= qx1 + 1e-6 and qy0 - 1e-6 <= y <= qy1 + 1e-6):
            continue
        ss = x if q.ax == 'x' else y
        for p in q.pieces:
            if p[1] - 1e-6 <= ss <= p[2] + 1e-6 and abs(max(p[7], p[8]) - z) < 0.012:
                if o['ref'].startswith('T3-P'):
                    return 'đỉnh tường chắn mái cũ %s %s (giữ lại)' % (o['ref'], lev(z))
                opi = [op for op in q.ops if op[0] - TOL <= ss <= op[1] + TOL and abs(op[2] - z) < 0.012]
                if opi:
                    return 'bệ ô cũ %s %s = đỉnh phần tường cũ %s dưới ô' % (opi[0][5], lev(z), o['ref'])
                if w.ref == 'T1-N04':
                    return 'đỉnh tường ranh cũ %s %s – GIẢ ĐỊNH, ĐO TẠI CHỖ' % (o['ref'], lev(z))
                return 'đỉnh tường cũ %s %s' % (o['ref'], lev(z))
    for sl in scene['slabs']:
        for bx in sl.get('b', []):
            if bx[0] - 0.06 <= x <= bx[3] + 0.06 and bx[1] - 0.06 <= y <= bx[4] + 0.06 and abs(bx[5] - z) < 0.05:
                return 'trên %s (mô hình mặt %s) – chân tường %s' % (sl['name'], lev(bx[5]), lev(z))
    return None


def base_on_txt(w, z, s):
    t = base_on(w, z, s)
    if w.ref == 'T1-N04' and (not t or 'ĐO TẠI CHỖ' not in t):
        t = 'đỉnh tường ranh cũ T1-E03 %s – GIẢ ĐỊNH, ĐO TẠI CHỖ' % lev(z)
    return t or 'cao độ %s' % lev(z)


def seg_out(segs, w, with_src=True):
    out = []
    for sg in segs:
        a, b, z0, z1 = sg[:4]
        d = {'d0': r3(a - w.s0), 'd1': r3(b - w.s0), 's0': r3(a), 's1': r3(b), 'z0': r3(z0), 'z1': r3(z1),
             'h0': r3(None if z0 is None else z0 - w.zf), 'h1': r3(None if z1 is None else z1 - w.zf)}
        if with_src:
            e = sg[4]
            d['src'] = e if isinstance(e, str) else src_txt(e)
        out.append(d)
    return out


def points_of(segs, w):
    pts = []
    for sg in segs:
        a, b, z0, z1 = sg[:4]
        if z0 is None:
            continue
        for s, z in ((a, z0), (b, z1)):
            p = [r3(s - w.s0), r3(z), r3(z - w.zf)]
            if pts and abs(pts[-1][0] - p[0]) < 1e-6 and abs(pts[-1][1] - p[1]) < 1e-6:
                continue
            pts.append(p)
    return pts


def tag_segs(segs, tag):
    return [[a, b, z0, z1, tag] for a, b, z0, z1, *_ in segs]


ALC_RECS = []
EXCL_RECS = []
PIPE_RECS = []
TOP_CHANGES = []
SCENE_CONFLICTS = []
FLAGS = []


def process(o, mode):
    w = Wall(o)
    base_sc, top_sc, piece_area, pcs = scene_profiles(w)
    zb_min = min(sg[2] for sg in base_sc)
    floor_elems = [e for e in STRUCT if not (w.fl == 'T3' and e.get('steel') and e['grp'] == 'MAI')]
    struct, partial = envelope(w, floor_elems, zb_min + 0.3)
    alt = None
    if w.fl == 'T3':
        mai_bars = [e for e in STRUCT if e.get('steel') and e['grp'] == 'MAI' and e['ax'] == w.ax]
        alt, _ = envelope(w, floor_elems + mai_bars, zb_min + 0.3)
    st = status_of(o)
    st_geom = 'xây bịt' if ('bịt' in o.get('st', '') or o['ref'].endswith('-B')) else 'xây mới'
    # đỉnh dùng cho bản vẽ
    is_infill = (st_geom == 'xây bịt')
    lint = host_lintel(w) if is_infill else None
    special = None
    if is_infill and lint:
        top_final = tag_segs(top_sc, 'đỉnh ô cũ = đáy lanh tô cũ (%s)' % lint['host'])
        top_rule = 'xây bịt ô cũ dưới lanh tô cũ – giữ đỉnh ô (%s)' % lint['txt']
    else:
        top_final = [list(sg) for sg in struct]
        top_rule = {'T1': 'tới kết cấu: mặt dưới sàn T2 / đáy dầm (chủ nhà 30/11)',
                    'T2': 'tới kết cấu: mặt dưới sàn mái cũ / đáy dầm / sê nô (chủ nhà 30/11)',
                    'T3': 'tới kết cấu: mặt dưới tấm ALC mái (dốc) – trừ khe đỉnh δ ≥ 20 theo KDT-T3-01/02; '
                          'khung thật I150 + lưới 40×80 @550 đo tại chỗ'}[w.fl]
    if any(sg[2] is None for sg in top_final):
        FLAGS.append('%s: có đoạn không tìm thấy kết cấu phía trên – giữ đỉnh scene' % w.ref)
        fixed = []
        for sg in top_final:
            if sg[2] is None:
                for t in top_sc:
                    lo, hi = max(t[0], sg[0]), min(t[1], sg[1])
                    if hi > lo:
                        fixed.append([lo, hi, lin(t[2], t[3], t[0], t[1], lo), lin(t[2], t[3], t[0], t[1], hi), 'scene'])
            else:
                fixed.append(sg)
        top_final = fixed
    # so đỉnh scene với kết cấu
    changes = []
    bps = sorted({sg[0] for sg in top_sc} | {sg[1] for sg in top_sc} | {sg[0] for sg in struct} | {sg[1] for sg in struct})
    cur = None
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-6:
            continue
        m = 0.5 * (a + b)
        zs = prof_at(top_sc, m)
        zk = prof_at(struct, m)
        if zs is None or zk is None:
            continue
        dz = zk - zs
        kind = 'nâng' if dz > 0.01 else ('hạ' if dz < -0.01 else None)
        if kind and not (is_infill and lint):
            e = None
            for sg in struct:
                if sg[0] - 1e-9 <= m <= sg[1] + 1e-9:
                    e = sg[4]
            if cur and cur['kind'] == kind and abs(cur['d1'] - (a - w.s0)) < 1e-6 and cur['src'] == src_txt(e):
                cur['d1'] = b - w.s0
                cur['dz_max'] = max(cur['dz_max'], abs(dz))
                cur['dz_min'] = min(cur['dz_min'], abs(dz))
            else:
                cur = {'wall': w.ref, 'floor': w.fl, 'kind': kind, 'd0': a - w.s0, 'd1': b - w.s0,
                       'z_scene': r3(zs), 'z_new': r3(zk), 'dz_max': abs(dz), 'dz_min': abs(dz), 'src': src_txt(e)}
                changes.append(cur)
        else:
            cur = None
    for c in changes:
        c['d0'], c['d1'] = r3(c['d0']), r3(c['d1'])
        c['dz_max'], c['dz_min'] = r3(c['dz_max']), r3(c['dz_min'])
    # ô cửa
    openings = []
    prev_edge = w.s0
    ops_sorted = sorted(w.ops, key=lambda op: op[0])
    for i, op in enumerate(ops_sorted):
        s0, s1, z0, z1, cls, oid = op[:6]
        nxt = ops_sorted[i + 1][0] if i + 1 < len(ops_sorted) else w.s1
        jamb_l = s0 - prev_edge
        jamb_r = nxt - s1
        prev_edge = s1
        btm = prof_min_max(base_sc, s0, s1, 'max')
        topz = prof_min_max(top_final, s0, s1, 'min')
        clip_h = max(0.0, min(z1, topz) - max(z0, btm))
        kind = {'D': 'cửa đi', 'W': 'cửa sổ', 'V': 'ô thoáng', 'G': 'vách kính', 'P': 'ô thông'}.get(cls, cls)
        if oid in ('WD-WC',):
            kind = 'ô thoáng'
        objs = opening_objects(w, op)
        above = topz - z1
        if above <= 0.02:
            lintel = 'ô cửa lên sát kết cấu – không có tấm phía trên'
        else:
            lintel = ('lanh tô: thép góc L75×75×6 / hộp (theo hãng ALC, KS chốt) gối mỗi bên ≥ 200; tấm phía trên '
                      'cao %s→%s mm, cắt theo mép ô' % (vmm(prof_min_max(top_final, s0, s1, 'min') - z1),
                                                         vmm(prof_min_max(top_final, s0, s1, 'max') - z1)))
            if min(jamb_l, jamb_r) < 0.2 - 1e-6:
                lintel += '; má %s mm < 200 → khuôn thép hộp ôm ô / lanh tô gối vào cấu kiện bên cạnh' % vmm(min(jamb_l, jamb_r))
            if w.fl == 'T3' and w.ref in ('T3-W03', 'T3-W04'):
                lintel += '; tường ngoài / hành lang: lanh tô bắt vào khung thép thật (KS chốt)'
        sill_note = None
        if z0 < btm - 0.005:
            sill_note = 'bệ ô %s thấp hơn chân tấm %s – phần dưới là tường cũ (cắt hạ)' % (lev(z0), lev(btm))
        openings.append({
            'id': oid, 'class': cls, 'kind': kind,
            'objects': objs,
            's0': r3(s0), 's1': r3(s1), 'd0': r3(s0 - w.s0), 'd1': r3(s1 - w.s0),
            'd0_mm': mm(s0 - w.s0), 'd1_mm': mm(s1 - w.s0),
            'width': r3(s1 - s0), 'width_mm': mm(s1 - s0),
            'sill_z': r3(z0), 'head_z': r3(z1), 'sill_h': r3(z0 - w.zf), 'head_h': r3(z1 - w.zf),
            'height': r3(z1 - z0),
            'jamb_left_mm': mm(jamb_l), 'jamb_right_mm': mm(jamb_r),
            'area_in_alc_m2': r3((s1 - s0) * clip_h),
            'lintel': lintel, 'sill_note': sill_note,
        })
    # cột BTCT trong thân tường (tường thực tế dừng ở mặt cột) – trừ diện tích
    obstr = []
    for c in COLS:
        if c['fl'] != w.fl:
            continue
        for b in c['b']:
            lo, hi, a0, a1 = (b[0], b[3], b[1], b[4]) if w.ax == 'x' else (b[1], b[4], b[0], b[3])
            ca, cb = max(lo, w.s0), min(hi, w.s1)
            if cb - ca < 0.01 or overlap(a0, a1, w.p0, w.p1) < HALF * w.t:
                continue
            mid = 0.5 * (ca + cb)
            zt_, zb_ = prof_at(top_final, mid), prof_at(base_sc, mid)
            hz = max(0.0, min(zt_, b[5]) - max(zb_, b[2]))
            if hz < 0.01:
                continue
            obstr.append({'column': c['ref'], 'd0': r3(ca - w.s0), 'd1': r3(cb - w.s0), 'width_mm': mm(cb - ca),
                          'z': [r3(max(zb_, b[2])), r3(min(zt_, b[5]))], 'area_m2': r3((cb - ca) * hz),
                          'note': 'cột BTCT %s chiếm %s mm đầu/cuối tường (mô hình vẽ tường xuyên cột) – ALC dừng ở mặt cột, '
                                  'trừ diện tích' % (c['ref'], vmm(cb - ca))})
    # tường cũ (gạch / tường chắn mái) chiếm một phần thể tích tường ALC (đầu tường chạm tường chắn mái…)
    for o2 in WALLS:
        if o2['fl'] != w.fl or o2['id'] == w.o['id'] or o2['mat'] != 'existing_brick':
            continue
        for pc in o2.get('h', []):
            a2, ps0, ps1, pp0, pp1, pzb0, pzb1, pzt0, pzt1 = pc
            if a2 == 0:
                rx0, rx1, ry0, ry1 = ps0, ps1, pp0, pp1
            else:
                rx0, rx1, ry0, ry1 = pp0, pp1, ps0, ps1
            lo, hi, c0, c1 = (rx0, rx1, ry0, ry1) if w.ax == 'x' else (ry0, ry1, rx0, rx1)
            ca, cb = max(lo, w.s0), min(hi, w.s1)
            if cb - ca < 0.01 or overlap(c0, c1, w.p0, w.p1) < HALF * w.t:
                continue
            mid = 0.5 * (ca + cb)
            zt_, zb_ = prof_at(top_final, mid), prof_at(base_sc, mid)
            hz = max(0.0, min(zt_, max(pzt0, pzt1)) - max(zb_, min(pzb0, pzb1)))
            if hz < 0.05:
                continue
            obstr.append({'column': o2['ref'], 'd0': r3(ca - w.s0), 'd1': r3(cb - w.s0), 'width_mm': mm(cb - ca),
                          'z': [r3(max(zb_, min(pzb0, pzb1))), r3(min(zt_, max(pzt0, pzt1)))],
                          'area_m2': r3((cb - ca) * hz),
                          'note': 'tường cũ %s chiếm %s mm × %s mm cao ở đầu tường (mô hình vẽ chồng) – ALC dừng ở mặt '
                                  'tường cũ, trừ diện tích' % (o2['ref'], vmm(cb - ca), vmm(hz))})
    for o2 in WALLS:
        if o2['fl'] != w.fl or o2['id'] == w.o['id'] or o2['mat'] != 'alc_new' or o2['ref'] in NOT_BUILT:
            continue
        q = Wall(o2)
        if q.ax == w.ax:
            continue
        for end_s in (w.s0, w.s1):
            inside = q.p0 + 0.003 < end_s < q.p1 - 0.003
            if not inside or overlap(q.s0, q.s1, w.p0, w.p1) < HALF * w.t:
                continue
            ca, cb = (w.s0, q.p1) if end_s == w.s0 else (q.p0, w.s1)
            if cb - ca < 0.005:
                continue
            mid = 0.5 * (ca + cb)
            zt_, zb_ = prof_at(top_final, mid), prof_at(base_sc, mid)
            hz = max(0.0, zt_ - zb_)
            obstr.append({'column': q.ref, 'd0': r3(ca - w.s0), 'd1': r3(cb - w.s0), 'width_mm': mm(cb - ca),
                          'z': [r3(zb_), r3(zt_)], 'area_m2': r3((cb - ca) * hz),
                          'note': 'đầu tường chồng %s mm vào tường ALC %s (mô hình) – tính 1 lần ở %s, trừ ở tường này'
                                  % (vmm(cb - ca), q.ref, q.ref)})
    col_area = sum(x['area_m2'] for x in obstr)
    # diện tích
    gross = diff_segs(top_final, base_sc)
    op_area = sum(x['area_in_alc_m2'] for x in openings)
    net = gross - op_area - col_area
    gross_sc = diff_segs(tag_segs(top_sc, 's'), base_sc)
    alt_area = None
    if alt is not None:
        alt_gross = diff_segs(alt, base_sc)
        alt_area = r3(alt_gross - op_area - col_area)
    steel_along = []
    if w.fl == 'T3':
        for sg in (alt or []):
            e = sg[4]
            if e is not None and e.get('steel'):
                steel_along.append({'ref': e['ref'], 'section': e['cat'], 'd0': r3(sg[0] - w.s0), 'd1': r3(sg[1] - w.s0),
                                    'z_under0': r3(sg[2]), 'z_under1': r3(sg[3]),
                                    'below_roof_mm': [mm(prof_at(struct, sg[0], 'R') - sg[2]),
                                                      mm(prof_at(struct, sg[1], 'L') - sg[3])]})
        if steel_along:
            SCENE_CONFLICTS.append({'wall': w.ref, 'what': 'tường scene vẽ xuyên thép mái khung 25/10',
                                    'members': sorted({x['ref'] for x in steel_along}),
                                    'area_if_under_steel_m2': alt_area, 'area_to_roof_m2': r3(net)})
    partial_txt = []
    for ref, (ov, za, a, b) in partial.items():
        ztop = prof_at(top_final, 0.5 * (a + b))
        if ztop is None or za >= ztop - 0.005:
            continue
        partial_txt.append('%s lấn %s mm (< 50 %% bề dày) đoạn %s–%s, đáy %s → khấc mép tấm đỉnh, không hạ đỉnh'
                           % (ref, vmm(ov), vmm(a - w.s0), vmm(b - w.s0), lev(za)))
    # đầu tường – trục
    x0, y0 = w.pt(w.s0)
    x1, y1 = w.pt(w.s1)
    if w.ax == 'x':
        so = {'start': {'x': r3(x0), 'y': r3(y0), 'along': axis_txt(x0, 'x'), 'axis_along': nearest_axis(x0, 'x')[0],
                        'off_along_mm': mm(nearest_axis(x0, 'x')[2])},
              'end': {'x': r3(x1), 'y': r3(y1), 'along': axis_txt(x1, 'x'), 'axis_along': nearest_axis(x1, 'x')[0],
                      'off_along_mm': mm(nearest_axis(x1, 'x')[2])},
              'centre_line': 'tim tường y = %s; mặt +y = %s; mặt −y = %s' % (axis_txt(w.pc, 'y'), axis_txt(w.p1, 'y'),
                                                                            axis_txt(w.p0, 'y')),
              'axis_across': nearest_axis(w.pc, 'y')[0], 'off_centre_mm': mm(nearest_axis(w.pc, 'y')[2]),
              'off_face_pos_mm': mm(w.p1 - nearest_axis(w.pc, 'y')[1]),
              'off_face_neg_mm': mm(w.p0 - nearest_axis(w.pc, 'y')[1])}
    else:
        so = {'start': {'x': r3(x0), 'y': r3(y0), 'along': axis_txt(y0, 'y'), 'axis_along': nearest_axis(y0, 'y')[0],
                        'off_along_mm': mm(nearest_axis(y0, 'y')[2])},
              'end': {'x': r3(x1), 'y': r3(y1), 'along': axis_txt(y1, 'y'), 'axis_along': nearest_axis(y1, 'y')[0],
                      'off_along_mm': mm(nearest_axis(y1, 'y')[2])},
              'centre_line': 'tim tường x = %s; mặt +x = %s; mặt −x = %s' % (axis_txt(w.pc, 'x'), axis_txt(w.p1, 'x'),
                                                                            axis_txt(w.p0, 'x')),
              'axis_across': nearest_axis(w.pc, 'x')[0], 'off_centre_mm': mm(nearest_axis(w.pc, 'x')[2]),
              'off_face_pos_mm': mm(w.p1 - nearest_axis(w.pc, 'x')[1]),
              'off_face_neg_mm': mm(w.p0 - nearest_axis(w.pc, 'x')[1])}
    hmin = prof_min_max(top_final, w.s0, w.s1, 'min')
    hmax = prof_min_max(top_final, w.s0, w.s1, 'max')
    bmin = prof_min_max(base_sc, w.s0, w.s1, 'min')
    bmax = prof_min_max(base_sc, w.s0, w.s1, 'max')
    rec = {
        'id': w.ref, 'scene_id': o['id'], 'floor': w.fl, 'name': o['name'], 'status': st,
        'scene_status': o.get('st'), 'scene_mat': o['mat'],
        'axis': w.ax,
        'axis_txt': ('dọc phương x – song song trục chữ C/B/A' if w.ax == 'x' else 'dọc phương y – song song trục số 1*…5'),
        'thickness': r3(w.t), 'thickness_mm': mm(w.t),
        'start': [r3(x0), r3(y0)], 'end': [r3(x1), r3(y1)], 'centre_offset_across': r3(w.pc),
        'face_range_across': [r3(w.p0), r3(w.p1)],
        'length': r3(w.L), 'length_mm': mm(w.L),
        'setting_out': so,
        'faces': None,
        'sides': side_names(w),
        'floor_z': w.zf,
        'base': {'segments': seg_out([[a, b, z0, z1, base_on_txt(w, z0, 0.5 * (a + b))] for a, b, z0, z1, _ in base_sc], w),
                 'z_min': r3(bmin), 'z_max': r3(bmax)},
        'top': {
            'rule': top_rule,
            'type': 'constant' if (hmax - hmin) < 0.002 else ('sloping' if w.fl == 'T3' else 'piecewise'),
            'segments': seg_out(top_final, w),
            'points': points_of(top_final, w),
            'z_min': r3(hmin), 'z_max': r3(hmax),
            'scene_segments': seg_out(tag_segs(top_sc, 'scene'), w, with_src=False),
            'structure_segments': seg_out(struct, w),
            'changes_vs_scene': changes,
            'partial_overlaps': partial_txt,
        },
        'height_alc': {'min': r3(hmin - bmax), 'max': r3(hmax - bmin)},
        'openings': openings,
        'junctions': None,
        'columns_in_wall': obstr,
        'length_alc': r3(w.L - sum((x['d1'] - x['d0']) for x in obstr)),
        'area': {'gross_m2': r3(gross), 'openings_m2': r3(op_area), 'columns_m2': r3(col_area), 'net_m2': r3(net),
                 'scene_pieces_net_m2': r3(piece_area), 'scene_gross_m2': r3(gross_sc),
                 'delta_net_vs_scene_m2': r3(net - piece_area)},
        'infill_lintel': lint,
        'notes': [],
    }
    if w.fl == 'T3':
        rec['top']['gap_detail'] = ('khe đỉnh δ ≥ 20 (bông khoáng nén ≥ 50 % + keo chống cháy co giãn ±25 %), '
                                    'ke L75×50×6 dài 100 bắt vào thép (không vít vào tấm), răng ôm thanh lưới 40×80 @550 '
                                    '– KDT-T3-01/02 (chi_tiet_khe_dinh_tuong_2611)')
        rec['top']['steel_along_scene_25_10'] = steel_along
        rec['area']['net_if_under_scene_steel_25_10_m2'] = alt_area
    rec['label_vi'] = '%s · %s · dài %s · cao %s–%s · %s m² net' % (
        w.ref, st, vmm(w.L), vmm(hmin - bmax), vmm(hmax - bmin), vn(net, 2))
    return w, rec, changes


# ----------------------------------------------------------------------------- chạy cho mọi tường
alc_objs, excl_objs, pipe_objs = [], [], []
for o in WALLS:
    if o['mat'] == 'alc_new':
        (excl_objs if o['ref'] in NOT_BUILT else alc_objs).append(o)
    elif o.get('mat_before_2711') == 'alc_new':
        excl_objs.append(o)
    elif o['mat'] == 'pipe_box':
        pipe_objs.append(o)

floor_order = {'T1': 0, 'T2': 1, 'T3': 2}


def sort_key(o):
    return (floor_order[o['fl']], o['ref'])


for o in sorted(alc_objs, key=sort_key):
    w, rec, ch = process(o, 'alc')
    rec['faces'] = faces(w)
    rec['junctions'] = junctions(w, (rec['base']['z_min'], rec['top']['z_max']),
                                 [[sg['s0'], sg['s1'], sg['z0'], sg['z1']] for sg in rec['base']['segments']],
                                 [[sg['s0'], sg['s1'], sg['z0'], sg['z1']] for sg in rec['top']['segments']])
    if o['ref'] == 'WC5-G-XAY-BU':
        sc_top = rec['top']['scene_segments'][0]['z0']
        rec['kind'] = 'xây bù 75 ốp mặt trong T3-W02 (đề xuất WC5 25/11 – chờ chủ nhà duyệt)'
        rec['notes'].append('Scene: cao 1,00 (+7,20 → +8,20) để mặt trong bằng gờ T3-P03 (x < 8,10) cho bàn đá WC G tựa phẳng. '
                            'Theo lệnh 30/11 "alc tới trần" bản vẽ NÂNG tới mặt dưới tấm mái → tường x 8,10–8,80 dày '
                            '100 + 75 = 175 suốt chiều cao; mặt trong WC G lồi 75 so với đoạn x 6,76–8,10 phía trên +8,20. '
                            'CHỦ NHÀ CHỌN: (a) nâng tới mái (bản này) hay (b) giữ cao 1,00 làm gờ đỡ bàn đá.')
        rec['notes'].append('Dày 75 → xẻ dọc từ tấm 100 (1 loại tấm).')
        rec['area']['net_if_kept_1m_m2'] = rec['area']['scene_pieces_net_m2']
        FLAGS.append('WC5-G-XAY-BU nâng +8,20 → mặt dưới mái (+%s…+%s): xây bù 75 không phải tường ngăn – chủ nhà xác nhận '
                     '(nâng: %s m² / giữ 1,00: %s m²)' % (vn(rec['top']['z_min'], 3), vn(rec['top']['z_max'], 3),
                                                        vn(rec['area']['net_m2']), vn(rec['area']['scene_pieces_net_m2'])))
    if o['ref'] == 'T1-N04':
        rec['notes'].append('Chân +2,40 = đỉnh tường ranh cũ GIẢ ĐỊNH – ĐO TẠI CHỖ.')
        rec['notes'].append('Scene vẽ tới +3,60 nhưng ngay trên tường có dầm BTCT cũ T2-D2/C (x 8,10–11,00, y −0,20…0, '
                            'đáy +3,25, HS2023 tr.42) → tường chỉ tới +3,25 (cao 0,85). Nếu thực tế KHÔNG có dầm: '
                            'tường lên tới mặt dưới mái kính (≈ +3,56 → +3,39). ĐO TẠI CHỖ.')
        FLAGS.append('T1-N04: scene đỉnh +3,60 chồng dầm T2-D2/C (đáy +3,25) → bản vẽ lấy +3,25 (0,85 m, %s m²); '
                     'chiều cao tường cũ +2,40 giả định – đo tại chỗ' % vn(rec['area']['net_m2']))
    if o['ref'] == 'T3-W05':
        rec['notes'].append('Dài 165 < mẩu tối thiểu 200 – cân nhắc trụ thép hộp 100×100 + ốp (KS / chủ nhà, 16/11).')
    if o['ref'] == 'T2-W07b-B':
        rec['notes'].append('2 má 90 + 50 mm hai bên cửa T2-03 (thu hẹp 940 → 800) – mẩu ALC rất hẹp, có thể thay bằng '
                            'khuôn cửa rộng hơn / vữa; dưới lanh tô cũ cửa Đn1 (+5,80).')
    if w.fl == 'T3' and o['ref'] in ('T3-W01', 'T3-W02', 'T3-W03', 'T3-W07'):
        rec['notes'].append('Tường ranh: dầm biên khung thật nằm trên ranh, lồi ra ngoài mặt tường → CT4 (tấm đỉnh khấc '
                            '25×(150+δ), bản dao @550, keo mặt trong, diềm tôn ôm dầm) – KDT-T3-01; cần trụ gió (CT5, KS chốt).')
    if w.fl == 'T3' and o['ref'] in ('T3-W06', 'T3-W07'):
        rec['notes'].append('Chân trên console BTCT hộp kính D (mô hình mặt console +8,07; chân tường +8,10).')
    TOP_CHANGES.extend(ch)
    ALC_RECS.append(rec)

for o in sorted(excl_objs, key=sort_key):
    w, rec, ch = process(o, 'excl')
    rec['faces'] = faces(w)
    if o['ref'] in NOT_BUILT:
        rec['status'] = 'KHÔNG XÂY'
        rec['reason'] = NOT_BUILT[o['ref']]
        rec['draw'] = 'nét đứt, ghi "KHÔNG XÂY (chủ nhà 27/11)"'
    else:
        rec['status'] = 'KHÔNG XÂY – tường gạch cũ giữ lại'
        rec['reason'] = 'chủ nhà 27/11 02:54Z khoanh ảnh 3D "tường đã sẵn có" – scene đổi alc_new → existing_brick'
        rec['draw'] = 'thể hiện như tường cũ (không phải khu vực lắp ALC)'
    rec['excluded_net_m2'] = rec['area']['scene_pieces_net_m2']
    g_ = G16.get(o['ref']) or (GV11.get(o['ref']) if o['ref'].startswith('T1') else None)
    rec['excluded_net_ref_m2'] = r3(g_['areas']['net_m2']) if g_ else None
    rec['excluded_note'] = ('m² theo mô hình 3D (khối tường scene); số đã trừ trong báo 27/11 = excluded_net_ref_m2 '
                            '(bản 16/11 / v11)')
    for k in ('junctions',):
        rec.pop(k, None)
    rec['top'].pop('changes_vs_scene', None)
    EXCL_RECS.append(rec)

for o in sorted(pipe_objs, key=sort_key):
    w = Wall(o)
    zb, zt = w.zrange()
    PIPE_RECS.append({'id': o['ref'], 'floor': o['fl'], 'name': o['name'], 'status': o.get('st'),
                      'axis': w.ax, 'rect_xy': [r3(v) for v in w.rect()], 'thickness': r3(w.t), 'length': r3(w.L),
                      'z': [r3(zb), r3(zt)], 'material_scene': o['info'].split('|')[1].strip() if '|' in o['info'] else '',
                      'note': 'hộp gen / hộp kỹ thuật – KHÔNG phải tường tấm ALC (khung + tấm xi măng / gạch theo từng mục); '
                              'liệt kê riêng, không cộng vào m² ALC'})

# ----------------------------------------------------------------------------- đối chiếu bản 16/11
L16 = lay16['walls']
LV11 = layv11['walls'] if layv11 else {}


def g_top_abs(g, d):
    zf = g['z_floor']
    t = g['top']
    if t['type'] == 'constant':
        return zf + t['h']
    pts = t['points']
    if d <= pts[0][0]:
        return zf + pts[0][1]
    for (a, ha), (b, hb) in zip(pts, pts[1:]):
        if a - 1e-9 <= d <= b + 1e-9:
            return zf + lin(ha, hb, a, b, d)
    return zf + pts[-1][1]


def g_base_abs(g, d):
    b = g['base']
    if b['type'] == 'constant':
        return b['z_abs']
    for sg in b['segments']:
        if sg['s0'] - 1e-9 <= d <= sg['s1'] + 1e-9:
            return sg['z_abs']
    return b['segments'][-1]['z_abs']


def g_run(g):
    ax = g['axis']
    if ax == 'x':
        return g['start'][0], g['end'][0], g['start'][1]
    if ax == 'y':
        return g['start'][1], g['end'][1], g['start'][0]
    return None, None, None


R_T3_TOP = 'chủ nhà 30/11 11:32Z "alc tới trần": đỉnh T3 = mặt dưới tấm mái (16/11: mặt dưới lớp đan 25/10 = tấm mái − 0,05)'
R_T3_START = 'mô hình 3D (build_scene): tường kéo tới mặt trong T3-W03 (x 0,125); bản 16/11 lấy x 0,15 (tường sau 150 cũ)'


def compare(rec, g, label):
    diffs = []
    if g is None:
        return diffs
    gs0, gs1, gpc = g_run(g)
    if gs0 is None:
        diffs.append({'field': 'hình dạng', 'old': g['axis'], 'new': rec['axis'],
                      'reason': '16/11 tính theo đường gấp khúc (hộp gen chữ L)'})
        return diffs
    ns0 = rec['start'][0] if rec['axis'] == 'x' else rec['start'][1]
    ns1 = rec['end'][0] if rec['axis'] == 'x' else rec['end'][1]
    npc = rec['centre_offset_across']
    if g['axis'] != rec['axis']:
        diffs.append({'field': 'phương', 'old': g['axis'], 'new': rec['axis'], 'reason': 'mô hình'})
        return diffs
    if abs(gs0 - ns0) > 0.004:
        rs = R_T3_START if (rec['floor'] == 'T3' and abs(gs0 - 0.15) < 1e-6 and abs(ns0 - 0.125) < 1e-6) \
            else 'mô hình 3D khác bản %s' % label
        diffs.append({'field': 'đầu tường', 'old': r3(gs0), 'new': r3(ns0), 'delta_mm': mm(ns0 - gs0), 'reason': rs})
    if abs(gs1 - ns1) > 0.004:
        diffs.append({'field': 'cuối tường', 'old': r3(gs1), 'new': r3(ns1), 'delta_mm': mm(ns1 - gs1),
                      'reason': 'mô hình 3D khác bản %s' % label})
    if abs(gpc - npc) > 0.004:
        diffs.append({'field': 'tim tường (phương ngang)', 'old': r3(gpc), 'new': r3(npc), 'delta_mm': mm(npc - gpc),
                      'reason': 'mô hình 3D: tường ranh T3 đặt mặt ngoài cách ranh 25 (tấm 100); bản %s tim theo tường 150'
                                % label if rec['floor'] == 'T3' else 'mô hình 3D khác bản %s' % label})
    if abs(g['L'] - rec['length']) > 0.004:
        diffs.append({'field': 'chiều dài', 'old': r3(g['L']), 'new': rec['length'], 'delta_mm': mm(rec['length'] - g['L']),
                      'reason': diffs[0]['reason'] if diffs else 'mô hình'})
    # chân / đỉnh tại đầu, giữa, cuối (theo toạ độ tuyệt đối dọc trục)
    for tag, sabs in (('đầu', max(ns0, gs0) + 0.01), ('giữa', 0.5 * (ns0 + ns1)), ('cuối', min(ns1, gs1) - 0.01)):
        dg = sabs - gs0
        dn = sabs - ns0
        zt_g = g_top_abs(g, dg)
        zt_n = prof_at([[sg['s0'], sg['s1'], sg['z0'], sg['z1']] for sg in rec['top']['segments']], sabs)
        zb_g = g_base_abs(g, dg)
        zb_n = prof_at([[sg['s0'], sg['s1'], sg['z0'], sg['z1']] for sg in rec['base']['segments']], sabs)
        if zt_n is not None and abs(zt_g - zt_n) > 0.006:
            src = None
            for sg in rec['top']['segments']:
                if sg['s0'] - 1e-9 <= sabs <= sg['s1'] + 1e-9:
                    src = sg['src']
            if rec['floor'] == 'T3' and abs((zt_n - zt_g) - 0.05) < 0.006:
                rs = R_T3_TOP
            elif rec['status'] == 'xây bịt':
                rs = 'đỉnh ô cũ theo scene'
            else:
                rs = 'đỉnh tới kết cấu (chủ nhà 30/11): %s' % src
            diffs.append({'field': 'đỉnh (%s, %s)' % (tag, ('x' if rec['axis'] == 'x' else 'y') + ' ' + vn(sabs, 3)),
                          'old': r3(zt_g), 'new': r3(zt_n), 'delta_mm': mm(zt_n - zt_g), 'reason': rs})
        if zb_n is not None and abs(zb_g - zb_n) > 0.006:
            diffs.append({'field': 'chân (%s)' % tag, 'old': r3(zb_g), 'new': r3(zb_n), 'delta_mm': mm(zb_n - zb_g),
                          'reason': 'mô hình 3D khác bản %s' % label})
    # ô cửa
    gops = {op['id']: op for op in g.get('openings', [])}
    nops = {op['id']: op for op in rec['openings']}
    for oid in sorted(set(gops) | set(nops)):
        a, b = gops.get(oid), nops.get(oid)
        if a and not b:
            diffs.append({'field': 'ô cửa %s' % oid, 'old': 'có', 'new': 'không', 'reason': 'mô hình 3D không còn ô này'})
            continue
        if b and not a:
            diffs.append({'field': 'ô cửa %s' % oid, 'old': 'không', 'new': 'có', 'reason': 'mô hình 3D có thêm ô này'})
            continue
        a_s0 = gs0 + a['offset']
        z_sill = g['z_floor'] + a['sill']
        z_head = g['z_floor'] + a['head']
        if abs(a_s0 - b['s0']) > 0.004 or abs(a['width'] - b['width']) > 0.004 or abs(z_sill - b['sill_z']) > 0.004 \
                or abs(z_head - b['head_z']) > 0.004:
            diffs.append({'field': 'ô cửa %s' % oid,
                          'old': 'mép %s rộng %s bệ %s đầu %s' % (vn(a_s0, 3), vmm(a['width']), lev(z_sill), lev(z_head)),
                          'new': 'mép %s rộng %s bệ %s đầu %s' % (vn(b['s0'], 3), vmm(b['width']), lev(b['sill_z']),
                                                                   lev(b['head_z'])),
                          'reason': 'mô hình 3D khác bản %s' % label})
    return diffs


XCHECK = []
scene_alc_ids = {r['id'] for r in ALC_RECS}
excl_ids = {r['id'] for r in EXCL_RECS}
pipe_ids = {r['id'] for r in PIPE_RECS}
all_ids = sorted(set(G16) | scene_alc_ids | excl_ids | (set(GV11) if GV11 else set()),
                 key=lambda i: (floor_order.get(i[:2], 3), i))
REC_BY_ID = {r['id']: r for r in ALC_RECS + EXCL_RECS}
for wid in all_ids:
    g = G16.get(wid)
    gv = GV11.get(wid) if wid.startswith('T1') else None
    rec = REC_BY_ID.get(wid)
    if g is None and gv is None and rec is None:
        continue
    if wid.startswith('T1') and (g is None) and (gv is None) and rec is None:
        continue
    ent = {'id': wid, 'floor': wid[:2] if wid[:2] in FLOOR_Z else (rec['floor'] if rec else None),
           'in_1611': g is not None, 'in_v11_ban_truoc': (gv is not None) if wid.startswith('T1') else None,
           'now': (rec['status'] if rec else ('hộp gen (không phải ALC)' if wid in pipe_ids else 'không có trong scene')),
           'net_1611_m2': r3(g['areas']['net_m2']) if g else None,
           'panels_1611': (L16.get(wid, {}).get('ordered') if g else None),
           'net_v11_m2': r3(gv['areas']['net_m2']) if gv else None,
           'panels_v11': (LV11.get(wid, {}).get('ordered') if gv else None),
           'net_now_m2': (rec['area']['net_m2'] if rec and rec['status'] in ('xây mới', 'xây bịt') else 0.0),
           'diffs': [], 'reason': None}
    ref_g = g if g is not None else gv
    ref_label = '16/11' if g is not None else 'v11 (bản trước)'
    if rec is None:
        if wid in pipe_ids:
            ent['reason'] = ('mô hình 3D hiện coi là hộp gen (mat pipe_box) – không phải tường tấm ALC; 16/11 đã cộng %s m² '
                             'vào tổng ALC' % vn(g['areas']['net_m2'] if g else gv['areas']['net_m2'], 3))
        elif wid in ('T1-N10', 'T1-N11', 'T1-N12'):
            ent['reason'] = ('bản 16/11 = phương án "bếp cũ" 11/11 (PN3 2,5×4 vùng bếp); trang 3D gốc từ 16/11 là "bản '
                             'trước" PN3-14 (T1-N01/N02) – báo 27/11 đã lấy bản trước → không xây')
        elif wid == 'T1-N05':
            ent['reason'] = 'chỉ có trong bản trước v11 (vách lửng đỡ mặt bar 0,20 × 1,05) – mô hình 3D live không có'
        else:
            ent['reason'] = 'không có trong mô hình 3D live'
        ent['net_now_m2'] = 0.0
    else:
        if rec['status'] not in ('xây mới', 'xây bịt'):
            ent['reason'] = rec.get('reason')
        if g is not None:
            ent['diffs'] = compare(rec, g, '16/11')
        if gv is not None and wid.startswith('T1'):
            ent['diffs_v11'] = compare(rec, gv, 'v11')
        if g is None and gv is None:
            ent['reason'] = 'mới trong mô hình 3D (WC5 25/11 – đề xuất)' if wid.startswith('WC5') else 'mới trong mô hình 3D'
        if wid in ('T1-N01', 'T1-N02') and g is None:
            ent['reason'] = ('không có trong 16/11 (bản bếp cũ) – có trong "bản trước" v11 = mô hình 3D live; đối chiếu với v11')
    old = ent['net_1611_m2'] if ent['net_1611_m2'] is not None else ent['net_v11_m2']
    ent['delta_net_m2'] = r3((ent['net_now_m2'] or 0.0) - (old or 0.0))
    XCHECK.append(ent)

# ----------------------------------------------------------------------------- tổng hợp
def floor_sum(recs, fl):
    rs = [r for r in recs if r['floor'] == fl]
    return {'walls': len(rs), 'ids': [r['id'] for r in rs],
            'length_m': r3(sum(r['length'] for r in rs)),
            'gross_m2': r3(sum(r['area']['gross_m2'] for r in rs)),
            'openings_m2': r3(sum(r['area']['openings_m2'] for r in rs)),
            'net_m2': r3(sum(r['area']['net_m2'] for r in rs)),
            'xay_moi': len([r for r in rs if r['status'] == 'xây mới']),
            'xay_bit': len([r for r in rs if r['status'] == 'xây bịt'])}


SUMMARY = {fl: floor_sum(ALC_RECS, fl) for fl in ('T1', 'T2', 'T3')}
SUMMARY['ALL'] = {'walls': len(ALC_RECS), 'net_m2': r3(sum(r['area']['net_m2'] for r in ALC_RECS)),
                  'gross_m2': r3(sum(r['area']['gross_m2'] for r in ALC_RECS)),
                  'openings_m2': r3(sum(r['area']['openings_m2'] for r in ALC_RECS)),
                  'length_m': r3(sum(r['length'] for r in ALC_RECS))}
T3_alt = sum((r['area'].get('net_if_under_scene_steel_25_10_m2') or r['area']['net_m2']) for r in ALC_RECS if r['floor'] == 'T3')
SUMMARY['T3']['net_if_under_scene_steel_25_10_m2'] = r3(T3_alt)
REF_2711 = {'T1': {'net_m2': 22.535, 'panels': 37}, 'T2': {'net_m2': 57.369, 'panels': 93},
            'T3': {'net_m2': 289.784, 'panels': 468}, 'ALL': {'net_m2': 369.688, 'panels': 598},
            'src': 'khoi_luong/tuong_moi_T1T2_2711.md (T1 = v11 bản trước N01/N02/N04; T2 = 16/11 trừ W04, W06-B; T3 = 16/11 gồm W20)'}
cmp_2711 = {}
for fl in ('T1', 'T2', 'T3', 'ALL'):
    cmp_2711[fl] = {'ref_2711_net_m2': REF_2711[fl]['net_m2'], 'now_net_m2': SUMMARY[fl]['net_m2'],
                    'delta_m2': r3(SUMMARY[fl]['net_m2'] - REF_2711[fl]['net_m2'])}

# giải thích chênh theo từng tầng (từ bảng đối chiếu)
explain = {}
for fl in ('T1', 'T2', 'T3'):
    items = []
    for e in XCHECK:
        if e['floor'] != fl:
            continue
        if fl == 'T1':
            old = e['net_v11_m2'] if e['net_v11_m2'] is not None else None
            in27 = e['id'] in ('T1-N01', 'T1-N02', 'T1-N04')
            old = old if in27 else 0.0
        elif fl == 'T2':
            old = e['net_1611_m2'] if e['id'] not in ('T2-W04', 'T2-W06-B') else 0.0
        else:
            old = e['net_1611_m2'] or 0.0
        new = e['net_now_m2'] or 0.0
        d = (new or 0.0) - (old or 0.0)
        if abs(d) > 0.0005:
            rs = e['reason']
            if not rs and e['diffs']:
                rs = '; '.join(sorted({x['reason'] for x in e['diffs']}))
            if not rs and e.get('diffs_v11'):
                rs = '; '.join(sorted({x['reason'] for x in e['diffs_v11']}))
            items.append({'id': e['id'], 'old_m2': r3(old), 'new_m2': r3(new), 'delta_m2': r3(d), 'reason': rs})
    explain[fl] = items

OUTD = {
    'meta': {
        'title': 'Tường ALC thi công – dữ liệu chuẩn 30/11/2026 (vị trí + kích thước khu vực lắp)',
        'project': META.get('project'),
        'generated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'generator': '3d/work/ban_ve_2d/alc_thi_cong_3011/alc_walls_3011.py',
        'sources': {
            'scene': {'path': 'web3d/site/scene.json', 'md5': md5(P_SCENE), 'scene_generated': META.get('generated'),
                      'mtime': datetime.datetime.fromtimestamp(os.path.getmtime(P_SCENE)).strftime('%Y-%m-%d %H:%M')},
            'geom_1611': {'path': 'khoi_luong/bo_tri_tam/geom_walls.json', 'md5': md5(P_GEOM)},
            'layout_1611': {'path': 'khoi_luong/bo_tri_tam/layout_results.json', 'date': lay16['meta'].get('date')},
            'geom_v11_ban_truoc': {'path': 'khoi_luong/bo_tri_tam/v11_truoc_bep_cu/geom_walls.json',
                                   'md5': md5(P_GEOM_V11) if geomv11 else None},
            'kien_truc_2d': {'path': 'ban_ve_2d/data/kien_truc_2d.json', 'grid_check': grid_check or 'khớp scene'},
        },
        'panel': 'ALC 1100×600×100, 1 lõi thép, xếp NẰM NGANG (1100 dọc tường, hàng 600), 1 lớp 100 – 1 loại tấm cả nhà',
        'units': 'm (3 số lẻ) trong dữ liệu; *_mm = mm; cao độ tuyệt đối z (±0,000 = sàn T1); h = z − cao độ sàn tầng',
        'coords': {'x': '+x về mặt tiền (NAM); x 0 = trục 1* (mặt sau, BẮC)',
                   'y': 'y 0 = trục C (ranh ĐÔNG); y −5 = trục B; y −10 = trục A (ranh TÂY)',
                   'wall_s': 'mỗi tường chạy theo chiều TĂNG toạ độ (dọc x: x tăng; dọc y: y tăng, tức từ A về C); '
                             'd = khoảng cách từ ĐẦU tường (start) dọc tường',
                   'sides': 'tường dọc x: mặt "+" = +y (phía đông), "−" = −y (phía tây); tường dọc y: "+" = +x (phía nam / '
                            'mặt tiền), "−" = −x (phía bắc / mặt sau)'},
        'floors': {fl: {'z': z, 'name': FLOOR_NAME[fl]} for fl, z in FLOOR_Z.items()},
        'owner_decisions': OWNER,
        'general_notes': GENERAL_NOTES,
        'rules': {
            'top': 'đỉnh = mặt dưới kết cấu thấp nhất phía trên có hình chiếu phủ ≥ 50 % bề dày tường (sàn, dầm, sê nô, '
                   'mái, thép sàn); T3 = mặt dưới tấm ALC mái (thép mái 25/10 trong scene chỉ báo xung đột); tường bịt ô cũ '
                   'giữ đỉnh = đáy lanh tô cũ',
            'area': 'm² 1 mặt: gross = ∫(đỉnh − chân), ô cửa = phần ô trong [chân, đỉnh], net = gross − ô cửa; lỗ ống không trừ',
            'faces': 'phòng hai bên dò cách mặt tường 80 mm theo rooms của scene',
        },
    },
    'grid': {'x': GRID['x'], 'y': GRID['y'], 'note': 'lưới 20 000 × 10 000 (HS2023); lô trước x ≈ 19,9 – trục 5 = 20,0 theo '
                                                     'HS2023 / kien_truc_2d', 'check': grid_check or 'khớp kien_truc_2d.json'},
    'summary': SUMMARY,
    'compare_2711': {'ref': REF_2711, 'by_floor': cmp_2711, 'explain': explain},
    'walls': ALC_RECS,
    'excluded': EXCL_RECS,
    'pipe_boxes': PIPE_RECS,
    'top_changes': TOP_CHANGES,
    'scene_conflicts_T3_steel_25_10': SCENE_CONFLICTS,
    'cross_check_1611': XCHECK,
    'flags': FLAGS,
}

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(OUTD, f, ensure_ascii=False, indent=1)

# ----------------------------------------------------------------------------- in tóm tắt
if __name__ == '__main__':
    print('→', OUT)
    for fl in ('T1', 'T2', 'T3'):
        s = SUMMARY[fl]
        print('%s: %d tường (mới %d, bịt %d) dài %.3f gross %.3f ô %.3f net %.3f' %
              (fl, s['walls'], s['xay_moi'], s['xay_bit'], s['length_m'], s['gross_m2'], s['openings_m2'], s['net_m2']))
    print('ALL net %.3f' % SUMMARY['ALL']['net_m2'])
    for r in ALC_RECS:
        print('  %-14s %s L %6.3f  chân %s→ đỉnh %s..%s  cao %s..%s  net %7.3f (scene %7.3f)  ô %d' % (
            r['id'], r['status'][:7], r['length'], r['base']['z_min'], r['top']['z_min'], r['top']['z_max'],
            r['height_alc']['min'], r['height_alc']['max'], r['area']['net_m2'], r['area']['scene_pieces_net_m2'],
            len(r['openings'])))
    print('Loại trừ:', [(r['id'], r['status'], r['area']['net_m2']) for r in EXCL_RECS])
    print('Hộp gen:', [r['id'] for r in PIPE_RECS])
    print('Đổi đỉnh:')
    for c in TOP_CHANGES:
        print('  ', c)
    print('Xung đột thép 25/10:', [(c['wall'], c['members'], c['area_if_under_steel_m2'], c['area_to_roof_m2']) for c in SCENE_CONFLICTS])
    print('Flags:')
    for f_ in FLAGS:
        print('  ', f_)
