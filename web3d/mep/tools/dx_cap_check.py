#!/usr/bin/env python3
"""dx_cap_check.py - geometric self-check of mep/new_cap.json against site/scene.json.

 1 pipes/risers vs RC columns, steel columns, RC beams (not SE-NO), steel members, equipment, tank
 2 pipes vs door / window / vent openings (wall 'op' + door/window boxes) and fridges / heaters (except at end connections)
 3 roof pipes above the roof surface
 4 nothing inside / above the server room T3-15
 5 ceiling runs over bedrooms (T2-03, T2-07 under T2 ceiling; T3-03, T3-07, T3-10 under T3 ceiling)
 6 new slab cores (risers crossing +3,5…3,6 / +7,1…7,2) vs RC beams (≥ 0,10 m)
 7 riser position per floor: room + designated box (K1 / S-AD / K3)
 8 every wet fixture of T2 / T3 in scene furniture is served
 9 connectivity: each pipe starts/ends on something it lists in connects_to
Writes the summary into new_cap.json -> calc.self_check and prints a report.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
P = os.path.join(MEP, 'new_cap.json')
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
D = json.load(open(P, encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
ITEMS = D['items']
BYID = {i['id']: i for i in ITEMS}


def pip(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            if x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                ins = not ins
    return ins


def roof_top(x):
    x = max(-0.2, min(6.8, x))
    return 10.9498 + 0.05886 * x


def radius(it):
    d = (it.get('d_mm') or 20) / 2000.0
    if it['type'] == 'ong_cap_nong':
        d += 0.009                    # cách nhiệt
    if it['fl'] == 'MAI' and it['type'] in ('ong_cap_chinh',):
        d += 0.012                    # bọc + máng che
    return d


def samples(pts, step=0.02):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        n = max(1, int(L / step))
        for k in range(n + 1):
            t = k / n
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]), i, t))
    return out


def in_box(p, b, r):
    return (b[0] - r < p[0] < b[3] + r) and (b[1] - r < p[1] < b[4] + r) and (b[2] - r < p[2] < b[5] + r)


# ------------------------------------------------------------- obstacles
OBST = []    # (name, kind, box)
for c in S['columns']:
    for b in c.get('b', []):
        OBST.append((f'cột BTCT {c["ref"]}', 'col', b))
for bm in S['beams']:
    if bm['ref'] == 'SE-NO':
        continue
    for b in bm.get('b', []):
        OBST.append((f'dầm {bm["ref"]}', 'beam', b))
for e in S['equipment']:
    for b in e.get('b', []):
        OBST.append((f'thiết bị {e["ref"]}', 'eq', b))
STEEL = []
for m in S['steel']:
    s, e = m['start'], m['end']
    bh = m.get('bh') or [100, 100]
    STEEL.append((m['tag'], m.get('role'), s, e, bh[0] / 1000.0, bh[1] / 1000.0))
TANK = S['equipment'][0]['c'][0] if S['equipment'][0]['ref'] == 'BON-1500L' else None

OPEN = []    # (name, box)
for w in S['walls']:
    hs = w.get('h') or []
    if not hs or not w.get('op'):
        continue
    a = hs[0][0]
    p0 = min(h[3] for h in hs)
    p1 = max(h[4] for h in hs)
    for o in w['op']:
        if o[4] not in ('D', 'W', 'V', 'G'):
            continue
        if a == 0:
            OPEN.append((f'{o[4]} {o[5]} ({w["ref"]})', [o[0], p0, o[2], o[1], p1, o[3]]))
        else:
            OPEN.append((f'{o[4]} {o[5]} ({w["ref"]})', [p0, o[0], o[2], p1, o[1], o[3]]))
for d in S['doors'] + S['windows']:
    for b in d.get('b', []):
        OPEN.append((f'{d.get("cat")} {d["ref"]}', b))
FURN = [(f['ref'], f['type'], b) for f in S['furniture'] if f.get('type') in ('fridge', 'water_heater', 'toilet')
        for b in f.get('b', [])]


def steel_hit(p, r):
    hits = []
    for tag, role, s, e, bw, hh in STEEL:
        ax = (e[0] - s[0], e[1] - s[1], e[2] - s[2])
        L2 = ax[0] ** 2 + ax[1] ** 2 + ax[2] ** 2
        if L2 < 1e-9:
            continue
        t = ((p[0] - s[0]) * ax[0] + (p[1] - s[1]) * ax[1] + (p[2] - s[2]) * ax[2]) / L2
        if t < -0.02 or t > 1.02:
            continue
        t = max(0.0, min(1.0, t))
        q = (s[0] + t * ax[0], s[1] + t * ax[1], s[2] + t * ax[2])
        dv = (p[0] - q[0], p[1] - q[1], p[2] - q[2])
        if role == 'column' or abs(ax[2]) > 0.9 * math.sqrt(L2):     # vertical: plan box
            # for vertical members h runs along x, b along y
            if abs(dv[0]) < hh / 2 + r and abs(dv[1]) < bw / 2 + r:
                hits.append(tag)
            continue
        if role == 'bracing' and bw < 0.03:                          # rod
            if math.sqrt(dv[0] ** 2 + dv[1] ** 2 + dv[2] ** 2) < bw / 2 + r:
                hits.append(tag)
            continue
        dz = dv[2]
        dh = math.hypot(dv[0], dv[1])
        if abs(dz) < hh / 2 + r and dh < bw / 2 + r:
            hits.append(tag)
    return hits


EXCL_END = 0.12   # tolerated contact near a pipe end (connection into a fixture / tank / heater)
rep, issues = [], []
R = rep.append


def issue(cat, txt):
    issues.append({'muc': cat, 'chi_tiet': txt})


# ------------------------------------------------------------- 1 + 2 clashes
R('[1–2] Va chạm ống ↔ cột, dầm, thép, thiết bị, cửa, cửa sổ, tủ lạnh, bình NL, bồn cầu:')
nclash = 0
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser'):
        continue
    r = radius(it)
    pts = it['pts']
    Ltot = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    found = {}
    acc = 0.0
    segL = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    for (x, y, z, i, t) in samples(pts):
        s_along = sum(segL[:i]) + t * segL[i]
        near_end = s_along < EXCL_END or Ltot - s_along < EXCL_END
        p = (x, y, z)
        for name, kind, b in OBST:
            if in_box(p, b, r):
                found.setdefault(name, (round(x, 2), round(y, 2), round(z, 2)))
        for tag in steel_hit(p, r):
            found.setdefault('thép ' + tag, (round(x, 2), round(y, 2), round(z, 2)))
        if TANK and it['type'] not in ('ong_cap_chinh', 'ong_bom_len_bon', 'ong_tran', 'ong_xa_can') or (TANK and not near_end):
            cx, cy, z0, z1, rr = TANK
            if z0 - r < z < z1 + r and math.hypot(x - cx, y - cy) < rr + r and not near_end:
                found.setdefault('bồn nước (thân)', (round(x, 2), round(y, 2), round(z, 2)))
        for name, b in OPEN:
            if in_box(p, b, r):
                found.setdefault(name, (round(x, 2), round(y, 2), round(z, 2)))
        if not near_end:
            for ref, typ, b in FURN:
                if in_box(p, b, r * 0.5):
                    found.setdefault(f'{typ} {ref}', (round(x, 2), round(y, 2), round(z, 2)))
    if found:
        nclash += 1
        txt = f'{it["id"]} {it["label"][:46]}: ' + '; '.join(f'{k} @{v}' for k, v in list(found.items())[:4])
        R('  XEM ' + txt)
        issue('va_cham', txt)
if not nclash:
    R('  không có va chạm (đã trừ 0,12 m ở 2 đầu nối thiết bị)')

# ------------------------------------------------------------- 3 roof
R('\n[3] Ống trên mái cao hơn mặt tấm:')
bad = []
for it in ITEMS:
    if it['fl'] != 'MAI' or it['kind'] not in ('pipe', 'riser'):
        continue
    r = radius(it)
    for (x, y, z, i, t) in samples(it['pts'], 0.05):
        if -0.2 <= x <= 6.8 and z - r < roof_top(x) - 0.005:
            bad.append((it['id'], round(x, 2), round(y, 2), round(z, 2), round(roof_top(x), 2)))
            break
R('  OK' if not bad else '  XEM ' + str(bad))
for b in bad:
    issue('mai', str(b))

# ------------------------------------------------------------- 4 server room
srv = [r for r in S['rooms'] if r['ref'] == 'T3-15'][0]['poly']
R('\n[4] Phòng server T3-15 (không có ống nước trong / trên phòng):')
bad = []
for it in ITEMS:
    for (x, y, z, i, t) in (samples(it['pts'], 0.03) if len(it['pts']) > 1 else [(*it['pts'][0], 0, 0)]):
        if z > 6.9 and pip((x, y), srv):
            bad.append(it['id'])
            break
srv_bbox = (min(p[0] for p in srv), min(p[1] for p in srv), max(p[0] for p in srv), max(p[1] for p in srv))
mind = 9.9
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['fl'] not in ('T3', 'MAI'):
        continue
    for (x, y, z, i, t) in samples(it['pts'], 0.03):
        dx = max(srv_bbox[0] - x, 0, x - srv_bbox[2])
        dy = max(srv_bbox[1] - y, 0, y - srv_bbox[3])
        mind = min(mind, math.hypot(dx, dy))
R('  ' + ('KHÔNG có hạng mục cấp nước trong/trên phòng server; ống T3/mái gần nhất cách mép phòng '
          f'{mind:.2f} m (mặt WC E/G của vách)' if not bad else 'VI PHẠM: ' + str(bad)))
for b in bad:
    issue('server', b)

# ------------------------------------------------------------- 5 bedrooms
R('\n[5] Ống trần đi trên phòng ngủ:')
BEDS = {'T2': ({'T2-03', 'T2-07'}, 6.0), 'T3': ({'T3-03', 'T3-07', 'T3-10'}, 9.5)}
k1box = C['shafts'][0]['boxes']['T3']['box']
bad = []
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['fl'] not in BEDS:
        continue
    beds, zmin = BEDS[it['fl']]
    for (x, y, z, i, t) in samples(it['pts'], 0.03):
        if z < zmin:
            continue
        if k1box[0] <= x <= k1box[2] and k1box[1] <= y <= k1box[3]:
            continue                                     # trong hộp K1 (góc PN E)
        hit = [r['ref'] for r in S['rooms'] if r['fl'] == it['fl'] and r['ref'] in beds and pip((x, y), r['poly'])]
        if hit:
            bad.append((it['id'], hit[0], round(x, 2), round(y, 2)))
            break
R('  không có (ống đứng qua góc PN E nằm trong hộp K1)' if not bad else '  XEM ' + str(bad))
for b in bad:
    issue('phong_ngu', str(b))

# ------------------------------------------------------------- 6 slab cores
R('\n[6] Lỗ sàn mới của ống cấp ↔ dầm BTCT (≥ 0,10 m):')
BANDS = {'sàn T2 (+3,50…3,60)': (3.50, 3.60, 3.20), 'sàn mái cũ / T3 (+7,10…7,20)': (7.10, 7.20, 6.80)}
core_rep = []
for it in ITEMS:
    if it['kind'] != 'riser':
        continue
    x, y = it['pts'][0][0], it['pts'][0][1]
    z0, z1 = sorted([it['pts'][0][2], it['pts'][1][2]])
    for bn, (s0, s1, blo) in BANDS.items():
        if z0 < s1 - 0.01 and z1 > s0 + 0.01:
            rr = (it['d_mm'] + 8) / 2000.0
            near = []
            for bm in S['beams']:
                if bm['ref'] == 'SE-NO':
                    continue
                for b in bm.get('b', []):
                    if b[5] > blo and b[2] < s1:
                        dx = max(b[0] - x, 0, x - b[3])
                        dy = max(b[1] - y, 0, y - b[4])
                        near.append((round(math.hypot(dx, dy) - rr, 3), bm['ref']))
            near.sort()
            ok = near[0][0] >= 0.095
            if ok and near[0][0] < 0.105:
                txt_sat = ' (sát 0,10 – KS duyệt)'
            else:
                txt_sat = ''
            txt = f'{it["id"]} ({x}; {y}) Ø{it["d_mm"]} {bn}: mép lỗ cách {near[0][1]} {near[0][0]:.3f} m' + txt_sat
            core_rep.append({'id': it['id'], 'xy': [x, y], 'band': bn, 'clear_m': near[0][0], 'beam': near[0][1], 'ok': ok})
            R(('  OK  ' if ok else '  XEM ') + txt)
            if not ok:
                issue('lo_san', txt)
# existing holes reused
R('  (CB-D27 và C1-D34 cũ dùng lại lỗ sàn 2023 – không khoan mới; vị trí thực dò tại hiện trường)')

# ------------------------------------------------------------- 7 risers per floor
R('\n[7] Ống đứng – vị trí theo từng tầng:')
BOXES = {}
for sh in C['shafts']:
    for fl, bx in sh['boxes'].items():
        if bx.get('box'):
            BOXES.setdefault(fl, []).append((sh['id'] + ('/S-AD' if sh['id'] == 'K2' and fl == 'T3' else ''), bx['box']))
FLZ = [('T1', 0.0, 3.5), ('T2', 3.6, 7.1), ('T3', 7.2, 10.85), ('MAI', 10.85, 14.0)]
riser_rep = []
for it in ITEMS:
    if it['kind'] != 'riser':
        continue
    x, y = it['pts'][0][0], it['pts'][0][1]
    z0, z1 = sorted([it['pts'][0][2], it['pts'][1][2]])
    for fl, a, b in FLZ:
        if z1 <= a or z0 >= b:
            continue
        rooms = [r['ref'] for r in S['rooms'] if r['fl'] == fl and pip((x, y), r['poly'])]
        inbox = [n for n, bx in BOXES.get(fl, []) if bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]]
        ceil_only = (fl == 'T3' and z0 >= 9.8) or (fl == 'T2' and z0 >= 6.45)
        riser_rep.append({'id': it['id'], 'fl': fl, 'xy': [x, y], 'rooms': rooms, 'box': inbox, 'ceiling_only': ceil_only})
        R(f'  {it["id"]:<11}{fl:<4}({x:.3f}; {y:.3f}) z {max(z0, a):.2f}…{min(z1, b):.2f}  phòng {rooms or "-"}  '
          f'hộp {inbox or ("(chỉ trong trần)" if ceil_only else "-")}')

# ------------------------------------------------------------- 8 fixtures served
R('\n[8] Thiết bị dùng nước T2/T3 trong mô hình được cấp:')
WET = {'toilet', 'basin', 'vanity', 'shower', 'shower_area', 'shower_head', 'water_heater', 'sink', 'washer',
       'dishwasher', 'utility_sink', 'bathtub'}
served = set()
for it in ITEMS:
    for c in it['connects_to']:
        if c.startswith('scene:'):
            served.add(c[6:])
miss = [f['ref'] for f in S['furniture'] if f['fl'] in ('T2', 'T3') and f.get('type') in WET and f['ref'] not in served]
tot = sum(1 for f in S['furniture'] if f['fl'] in ('T2', 'T3') and f.get('type') in WET)
R(f'  {tot - len(miss)}/{tot} được cấp' + (f'; THIẾU: {miss}' if miss else ''))
for m in miss:
    issue('thieu_thiet_bi', m)

# ------------------------------------------------------------- 9 connectivity
R('\n[9] Nối mạng (đầu ống nằm trên hạng mục nó ghi trong connects_to):')


def on_item(p, it, tol=0.03):
    pts = it['pts']
    if it['kind'] == 'box':
        b0, b1 = pts
        return all(min(b0[k], b1[k]) - tol <= p[k] <= max(b0[k], b1[k]) + tol for k in range(3))
    if len(pts) == 1:
        return math.dist(p, pts[0]) <= max(tol, 0.35)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        if L < 1e-9:
            continue
        t = sum((p[k] - a[k]) * (b[k] - a[k]) for k in range(3)) / L ** 2
        t = max(0, min(1, t))
        q = [a[k] + t * (b[k] - a[k]) for k in range(3)]
        if math.dist(p, q) <= tol:
            return True
    return False


dang = []
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser'):
        continue
    targets = [BYID[c] for c in it['connects_to'] if c in BYID]
    if not targets:
        continue
    for end in (it['pts'][0], it['pts'][-1]):
        ok = any(on_item(end, t) or any(on_item(e, it) for e in (t['pts'][0], t['pts'][-1])) for t in targets)
        if not ok:
            # end may be a branch start on another pipe that lists THIS one
            ok = any(on_item(end, o) for o in ITEMS if o is not it and o['kind'] in ('pipe', 'riser') and
                     (it['id'] in o['connects_to']))
        if not ok:
            ok = any(on_item(end, o, 0.02) for o in ITEMS if o is not it and o['kind'] in ('pipe', 'riser', 'point'))
        if not ok and it['type'] == 'ong_tran' and end is it['pts'][-1]:
            ok = True                                     # xả hở vào máng sau (khe khí) – chủ ý
        if not ok:
            dang.append((it['id'], [round(v, 3) for v in end]))
ext = [it['id'] for it in ITEMS if any(c.startswith('cap-') for c in it['connects_to'])]
R('  mọi đầu ống đều nối' if not dang else '  ĐẦU TỰ DO: ' + str(dang))
R(f'  hạng mục nối với hiện trạng 2023 (cap-*): {ext}')
for d in dang:
    issue('dau_tu_do', str(d))

# ------------------------------------------------------------- 10 pipe ↔ pipe (own) and ↔ concept drains
R('\n[10] Ống cấp ↔ ống cấp (không nối nhau) và ↔ ống thoát của khái niệm:')


def seg_dist(a, b, c, d):
    """min distance between 3D segments ab, cd (sampled, robust enough for 2 cm steps)."""
    best = 9.9
    na = max(1, int(math.dist(a, b) / 0.02))
    nc = max(1, int(math.dist(c, d) / 0.02))
    for i in range(na + 1):
        t = i / na
        p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))
        # closest on cd analytically
        v = (d[0] - c[0], d[1] - c[1], d[2] - c[2])
        L2 = v[0] ** 2 + v[1] ** 2 + v[2] ** 2
        u = 0 if L2 < 1e-12 else max(0, min(1, ((p[0] - c[0]) * v[0] + (p[1] - c[1]) * v[1] + (p[2] - c[2]) * v[2]) / L2))
        q = (c[0] + u * v[0], c[1] + u * v[1], c[2] + u * v[2])
        best = min(best, math.dist(p, q))
    return best


def bbox(pts, pad):
    return (min(p[0] for p in pts) - pad, min(p[1] for p in pts) - pad, min(p[2] for p in pts) - pad,
            max(p[0] for p in pts) + pad, max(p[1] for p in pts) + pad, max(p[2] for p in pts) + pad)


def bb_overlap(a, b):
    return all(a[k] <= b[k + 3] and b[k] <= a[k + 3] for k in range(3))


PIPES = [i for i in ITEMS if i['kind'] in ('pipe', 'riser')]
linked = set()
for i in PIPES:
    for c in i['connects_to']:
        linked.add((i['id'], c))
        linked.add((c, i['id']))
pp = []
for ai in range(len(PIPES)):
    A = PIPES[ai]
    ra = radius(A)
    ba = bbox(A['pts'], ra + 0.05)
    for bi in range(ai + 1, len(PIPES)):
        B = PIPES[bi]
        if (A['id'], B['id']) in linked:
            continue
        # share an end point -> branch / tee: skip
        ends_a = [A['pts'][0], A['pts'][-1]]
        ends_b = [B['pts'][0], B['pts'][-1]]
        rb = radius(B)
        if not bb_overlap(ba, bbox(B['pts'], rb + 0.05)):
            continue
        dmin = 9.9
        for i in range(len(A['pts']) - 1):
            for j in range(len(B['pts']) - 1):
                dmin = min(dmin, seg_dist(A['pts'][i], A['pts'][i + 1], B['pts'][j], B['pts'][j + 1]))
        if dmin < ra + rb - 0.002:
            # tolerate if the touch is at an end that lies on the other pipe (tee)
            tee = any(any(math.dist(e, q) < 0.03 for q in [B['pts'][k] for k in range(len(B['pts']))]) or
                      on_item(e, B) for e in ends_a) or any(on_item(e, A) for e in ends_b)
            if tee:
                continue
            pp.append((A['id'], B['id'], round(dmin, 3), round(ra + rb, 3)))
R('  ống cấp ↔ ống cấp: ' + ('không chạm' if not pp else 'XEM ' + str(pp)))
for x in pp:
    issue('ong_cham_ong', str(x))
dr = []
for col in C['drainage']['collectors']:
    rd = col['dia'] / 2000.0
    cpts = [[p[0], p[1], p[2] + rd] for p in col['pts']]          # z của khái niệm = đáy ống
    bc = bbox(cpts, rd + 0.05)
    for A in PIPES:
        ra = radius(A)
        if not bb_overlap(bbox(A['pts'], ra + 0.05), bc):
            continue
        dmin = 9.9
        for i in range(len(A['pts']) - 1):
            for j in range(len(cpts) - 1):
                dmin = min(dmin, seg_dist(A['pts'][i], A['pts'][i + 1], cpts[j], cpts[j + 1]))
        if dmin < ra + rd + 0.005:
            dr.append((A['id'], col['id'], round(dmin, 3), round(ra + rd, 3)))
R('  ống cấp ↔ ống thoát khái niệm (z khái niệm = đáy ống): ' + ('không chạm' if not dr else 'XEM ' + str(dr)))
for x in dr:
    issue('cham_ong_thoat', str(x))

# ------------------------------------------------------------- summary
from collections import Counter
cnt = Counter((i['type'], i['fl']) for i in ITEMS)
summary = {
    'ngay': '2026-11-24', 'cong_cu': 'mep/tools/dx_cap_check.py',
    'so_van_de': len(issues), 'van_de': issues,
    'lo_san': core_rep, 'ong_dung_theo_tang': riser_rep,
    'thiet_bi_duoc_cap': f'{tot - len(miss)}/{tot}',
    'server': 'không có ống/bồn/lỗ mái trong hoặc trên phòng server' if not any(i['muc'] == 'server' for i in issues) else 'vi phạm',
}
D['calc']['self_check'] = summary
json.dump(D, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(rep))
print('\nTỔNG: ', len(issues), 'vấn đề')
print('\nĐếm hạng mục theo loại × tầng:')
for (t, f), n in sorted(cnt.items(), key=lambda a: (a[0][1], a[0][0])):
    print(f'  {f:<4} {t:<16} {n}')
