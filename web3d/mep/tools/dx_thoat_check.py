#!/usr/bin/env python3
"""dx_thoat_check.py - geometric self-check of mep/new_thoat.json against site/scene.json (+ concept routes of other systems).

Checks
  A  pipe/riser vs RC columns, RC beams (sê nô: only its bottom slab, horizontal runs), steel members, door/window/vent/glazing
     openings, glass walls, stairs, railings, roof equipment           -> must be empty (or explained)
  B  pipe vs wet fixtures / AC units / water heaters not served by it -> warnings
  C  pipe vs pipe of this proposal (not connected)                    -> must be empty
  D  pipe vs concept routes of other systems (CB / gas / cable)       -> warnings
  E  vertical runs through slabs: a core item exists + clearance to beams/steel (≥ 0,10 m)
  F  vertical runs through the roof: clearance to roof steel (≥ 0,08 m)
  G  horizontal ceiling runs: rooms below, bedrooms T1/T2, server room T3-15
  H  slopes (flow first→last) ≥ TCVN 4474 minimum
  I  every wet fixture / AC unit of T2 + T3 is connected
  J  stacks: rooms crossed on every floor
Writes the summary into new_thoat.json -> calc.self_check and prints the full report.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
PJ = os.path.join(MEP, 'new_thoat.json')
D = json.load(open(PJ, encoding='utf-8'))
IT = D['items']
BYID = {i['id']: i for i in IT}

TOL = 0.002


# ------------------------------------------------------------------ geometry helpers
def seg_box(p, q, b, r):
    """segment p→q (3D) intersects AABB b=(x0,y0,z0,x1,y1,z1) inflated by r ?"""
    lo = [b[0] - r, b[1] - r, b[2] - r]
    hi = [b[3] + r, b[4] + r, b[5] + r]
    t0, t1 = 0.0, 1.0
    for k in range(3):
        d = q[k] - p[k]
        if abs(d) < 1e-12:
            if p[k] < lo[k] + TOL or p[k] > hi[k] - TOL:
                return False
        else:
            a = (lo[k] + TOL - p[k]) / d
            c = (hi[k] - TOL - p[k]) / d
            a, c = min(a, c), max(a, c)
            t0, t1 = max(t0, a), min(t1, c)
            if t0 > t1:
                return False
    return True


def seg_seg(p1, q1, p2, q2):
    """min distance between two 3D segments."""
    import numpy as np
    p1, q1, p2, q2 = map(np.array, (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    if a < 1e-12 and e < 1e-12:
        return float(np.linalg.norm(r))
    if a < 1e-12:
        s, t = 0.0, min(max(f / e, 0), 1)
    else:
        c = d1 @ r
        if e < 1e-12:
            t, s = 0.0, min(max(-c / a, 0), 1)
        else:
            b = d1 @ d2
            den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0), 1) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, min(max(-c / a, 0), 1)
            elif t > 1:
                t, s = 1.0, min(max((b - c) / a, 0), 1)
    return float(np.linalg.norm((p1 + d1 * s) - (p2 + d2 * t)))


def pip(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi:
                ins = not ins
    return ins


def rad(it):
    return (it['d_mm'] or 40) / 2000.0


def segs(it):
    if it['kind'] in ('pipe', 'riser'):
        return list(zip(it['pts'], it['pts'][1:]))
    return []


def is_vertical(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1]) < 0.01 and abs(q[2] - p[2]) > 0.01


# ------------------------------------------------------------------ obstacles
OBS = []   # (cat, ref, box)  boxes
CAPS = []  # (cat, ref, p, q, R)
for c in S['columns']:
    for b in c.get('b', []):
        OBS.append(('cột BTCT', c['fl'] + ' ' + c['ref'], b))
SENO = None
for bm in S['beams']:
    for b in bm.get('b', []):
        if bm['ref'] == 'SE-NO':
            SENO = (b[0], b[1], 6.85, b[3], b[4], 6.95)
            OBS.append(('đáy sê nô', 'SE-NO', SENO))
        else:
            OBS.append(('dầm BTCT', bm['ref'], b))
for m in S['steel']:
    s, e = m['start'], m['end']
    bh = m.get('bh') or [100, 100]
    w, h = bh[0] / 1000.0, bh[1] / 1000.0
    tag = f"thép {m['tag']} ({m.get('role')})"
    if abs(s[0] - e[0]) < 1e-6 and abs(s[1] - e[1]) < 1e-6:
        hw = max(w, h) / 2
        OBS.append(('thép', tag, (s[0] - hw, s[1] - hw, min(s[2], e[2]), s[0] + hw, s[1] + hw, max(s[2], e[2]))))
    elif abs(s[1] - e[1]) < 1e-6:
        OBS.append(('thép', tag, (min(s[0], e[0]), s[1] - w / 2, min(s[2], e[2]) - h / 2, max(s[0], e[0]), s[1] + w / 2, max(s[2], e[2]) + h / 2)))
    elif abs(s[0] - e[0]) < 1e-6:
        OBS.append(('thép', tag, (s[0] - w / 2, min(s[1], e[1]), min(s[2], e[2]) - h / 2, s[0] + w / 2, max(s[1], e[1]), max(s[2], e[2]) + h / 2)))
    else:
        CAPS.append(('thép', tag, s, e, max(w, h) / 2))
for w in S['walls']:
    ax = w.get('ax')
    for o in w.get('op', []):
        if o[4] not in ('D', 'W', 'V', 'G', 'P', 'L'):
            continue
        name = {'D': 'cửa đi', 'W': 'cửa sổ', 'V': 'ô thoáng', 'G': 'vách kính', 'P': 'lối qua', 'L': 'lam'}[o[4]]
        a0, a1 = w['across']
        if ax == 'x':
            OBS.append((name, f"{w['ref']}/{o[5]}", (o[0], a0, o[2], o[1], a1, o[3])))
        else:
            OBS.append((name, f"{w['ref']}/{o[5]}", (a0, o[0], o[2], a1, o[1], o[3])))
    if w.get('mat', '').startswith('glass'):
        for hh in w.get('h', []):
            a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = hh
            if a == 0:
                OBS.append(('vách kính', w['ref'], (s0, p0, min(zb0, zb1), s1, p1, max(zt0, zt1))))
            else:
                OBS.append(('vách kính', w['ref'], (p0, s0, min(zb0, zb1), p1, s1, max(zt0, zt1))))
for st in S['stairs']:
    for b in st.get('b', []):
        OBS.append(('thang', st['ref'], b))
    for pr in st.get('ps', []):
        xs = [p[0] for p in pr['o']]
        ys = [p[1] for p in pr['o']]
        a, bx, by = pr['pl']
        zs = [a + bx * x + by * y for x in xs for y in ys]
        OBS.append(('thang', st['ref'], (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs) + pr['t'])))
for r in S['railings']:
    for b in r.get('b', []):
        OBS.append(('lan can', r['ref'], b))
for e in S['equipment']:
    for b in e.get('b', []):
        OBS.append(('thiết bị mái', e['ref'], b))
    for c in e.get('c', []):
        OBS.append(('thiết bị mái', e['ref'], (c[0] - c[4], c[1] - c[4], c[2], c[0] + c[4], c[1] + c[4], c[3])))

FIXT = {}
WETT = {'toilet', 'basin', 'vanity', 'shower', 'shower_area', 'sink', 'washer', 'ac_indoor', 'ac_cassette', 'water_heater', 'fridge', 'counter', 'kitchen_counter'}
for f in S['furniture']:
    if f['fl'] in ('T1', 'T2', 'T3') and f.get('type') in WETT and f.get('b'):
        FIXT[f['ref']] = (f['type'], f['fl'], f['b'][0])
for u in C['aircon']['indoor']:
    if not u.get('existing_in_scene'):
        x, y, z = u['pos']
        FIXT[u['id']] = ('ac_indoor', 'T3', (x - 0.1, y - 0.4, z - 0.15, x + 0.1, y + 0.4, z + 0.15))

# other systems' concept routes (capsules)
OTHER = []
ws = C['water_supply']['risers']
if 'CB' in ws:
    OTHER.append(('cấp CB Ø32 (khái niệm)', ws['CB']['pts'], 0.016))
for r in C['aircon']['routes']:
    OTHER.append((f"gas {r['id']} (khái niệm)", r['pts'], 0.03))
for r in C['electrical']['risers_routes']:
    OTHER.append((f"cáp {r['id']} (khái niệm)", r['pts'], 0.035))
for sh in C['shafts']:
    if sh['id'] == 'R-NGOAI':
        OTHER.append(('trục cáp R-NGOAI', [[sh['x'], sh['y'], sh['z_from']], [sh['x'], sh['y'], sh['z_to']]], 0.06))

rep = []
P = rep.append
summary = {}


def connected(a, b):
    return b['id'] in a['connects_to'] or a['id'] in b['connects_to']


# ------------------------------------------------------------------ A + B
P('[A] va chạm kết cấu / cửa / kính / thang / lan can / thiết bị mái')
hitsA = []
for it in IT:
    r = rad(it)
    for p, q in segs(it):
        vert = is_vertical(p, q)
        for cat, ref, b in OBS:
            if cat == 'đáy sê nô' and vert:
                continue          # rơi xuyên đáy sê nô = lõi khoan có chủ ý
            if cat == 'thiết bị mái' and ref in it['connects_to']:
                continue
            if seg_box(p, q, b, r):
                hitsA.append((it['ref'], cat, ref, [round(v, 2) for v in p], [round(v, 2) for v in q]))
        for cat, ref, s, e, R in CAPS:
            if seg_seg(p, q, s, e) < r + R - TOL:
                hitsA.append((it['ref'], cat, ref, [round(v, 2) for v in p], [round(v, 2) for v in q]))
hitsA = sorted(set((h[0], h[1], h[2]) for h in hitsA))
for h in hitsA:
    P(f'  XEM {h[0]:<12} ↔ {h[1]} {h[2]}')
if not hitsA:
    P('  không có va chạm')
summary['A_va_cham_ket_cau_cua'] = [f'{h[0]} ↔ {h[1]} {h[2]}' for h in hitsA]

P('\n[B] ống đi qua thiết bị không phải của nó (cảnh báo)')
hitsB = []
for it in IT:
    if it['kind'] not in ('pipe', 'riser'):
        continue
    r = rad(it)
    for ref, (typ, fl, b) in FIXT.items():
        if ref in it['connects_to'] or typ in ('counter', 'kitchen_counter'):
            continue
        for p, q in segs(it):
            if seg_box(p, q, b, r):
                hitsB.append((it['ref'], typ, ref))
                break
hitsB = sorted(set(hitsB))
for h in hitsB:
    P(f'  {h[0]:<12} ↔ {h[1]} {h[2]}')
summary['B_qua_thiet_bi'] = [f'{h[0]} ↔ {h[2]}' for h in hitsB]

# ------------------------------------------------------------------ C
P('\n[C] ống ↔ ống trong đề xuất (không nối với nhau)')
hitsC = []
pipes = [i for i in IT if i['kind'] in ('pipe', 'riser')]
for a_i in range(len(pipes)):
    A = pipes[a_i]
    for B in pipes[a_i + 1:]:
        if connected(A, B):
            continue
        # common neighbour junction (both connect to same third pipe at same point) -> skip only near shared endpoints
        lim = rad(A) + rad(B) - TOL
        bad = None
        for p, q in segs(A):
            for s, e in segs(B):
                d = seg_seg(p, q, s, e)
                if d < lim:
                    ends = [x for x in (p, q) for y in (s, e) if math.dist(x, y) < 0.03]
                    common = set(A['connects_to']) & set(B['connects_to'])
                    near_j = [x for x in (p, q) for y in (s, e) if math.hypot(x[0] - y[0], x[1] - y[1]) < 0.12]
                    if ends or (common and near_j):
                        continue
                    bad = (round(d, 3), round(lim, 3))
                    break
            if bad:
                break
        if bad:
            hitsC.append((A['ref'], B['ref'], bad))
for h in hitsC:
    P(f'  XEM {h[0]} ↔ {h[1]}  khoảng cách trục {h[2][0]} < {h[2][1]}')
if not hitsC:
    P('  không có ống chồng nhau')
summary['C_ong_chong_ong'] = [f'{h[0]} ↔ {h[1]} ({h[2][0]} < {h[2][1]})' for h in hitsC]

# ------------------------------------------------------------------ D
P('\n[D] ống ↔ tuyến hệ khác trong khái niệm (cảnh báo)')
hitsD = []
for it in pipes:
    r = rad(it)
    for name, pts, R in OTHER:
        for p, q in segs(it):
            hit = False
            for s, e in zip(pts, pts[1:]):
                if seg_seg(p, q, s, e) < r + R - TOL:
                    hit = True
                    break
            if hit:
                hitsD.append((it['ref'], name))
                break
hitsD = sorted(set(hitsD))
for h in hitsD:
    P(f'  {h[0]:<12} ↔ {h[1]}')
summary['D_cham_he_khac'] = [f'{h[0]} ↔ {h[1]}' for h in hitsD]

# ------------------------------------------------------------------ E
P('\n[E] xuyên sàn: lõi khoan + khoảng cách mép lỗ tới dầm/thép (≥ 0,10)')
SLABS = []
for sl in S['slabs']:
    if sl.get('p'):
        p = sl['p']
        SLABS.append((sl['ref'], p['o'], p['pl'][0], p['pl'][0] + p['t']))
CORES = [i for i in IT if i['type'] == 'lo_khoan_san']


def beams_near(z0, z1):
    out = []
    for cat, ref, b in OBS:
        if cat in ('dầm BTCT', 'thép') and b[5] > z0 and b[2] < z1:
            out.append((ref, b))
    return out


def rect_dist(pt, b):
    x, y = pt
    dx = max(b[0] - x, 0, x - b[3])
    dy = max(b[1] - y, 0, y - b[4])
    return math.hypot(dx, dy)


hitsE, coreE = [], []
seen = set()
for it in pipes:
    for p, q in segs(it):
        if not is_vertical(p, q):
            continue
        zlo, zhi = min(p[2], q[2]), max(p[2], q[2])
        for ref, poly, z0, z1 in SLABS:
            if zlo < z0 + 0.01 and zhi > z1 - 0.01 and pip(p[:2], poly):
                key = (it['ref'], ref)
                if key in seen:
                    continue
                seen.add(key)
                core = [c for c in CORES if math.hypot(c['pts'][0][0] - p[0], c['pts'][0][1] - p[1]) < 0.06 and abs(c['pts'][0][2] - (z0 + z1) / 2) < 0.2]
                if not core and ref not in ('NEN-T1',):
                    hitsE.append(f'{it["ref"]} qua {ref} tại ({p[0]:.2f}; {p[1]:.2f}) – THIẾU lõi khoan')
                rc = (core[0]['d_mm'] if core else (it['d_mm'] or 60) + 20) / 2000.0
                near = sorted((round(rect_dist(p[:2], b) - rc, 3), r_) for r_, b in beams_near(z0 - 0.45, z1))
                if near and near[0][0] < 0.10 and ref != 'NEN-T1':
                    coreE.append(f'{it["ref"]} qua {ref} ({p[0]:.2f}; {p[1]:.2f}) Ø lõi {rc * 2000:.0f}: mép lỗ cách {near[0][1]} {near[0][0]:.3f} m')
for h in hitsE + coreE:
    P('  XEM ' + h)
if not hitsE and not coreE:
    P('  mọi đoạn xuyên sàn có lõi khoan, cách dầm ≥ 0,10')
summary['E_xuyen_san'] = hitsE + coreE

# ------------------------------------------------------------------ F
P('\n[F] xuyên mái: khoảng cách tới thép mái (≥ 0,08)')
roof_steel = [(ref, b) for cat, ref, b in OBS if cat == 'thép' and b[2] > 10.3 and 'equipment' not in ref and 'bracing' not in ref]
hitsF = []
for it in pipes:
    for p, q in segs(it):
        if is_vertical(p, q) and min(p[2], q[2]) < 10.9 and max(p[2], q[2]) > 11.2:
            near = sorted((round(rect_dist(p[:2], b) - rad(it), 3), r_) for r_, b in roof_steel)[:2]
            P(f'  {"OK " if near[0][0] >= 0.08 else "XEM"} {it["ref"]:<10} ({p[0]:.2f}; {p[1]:.2f}) thép gần nhất {near}')
            if near[0][0] < 0.08:
                hitsF.append(f'{it["ref"]} {near[0]}')
summary['F_xuyen_mai'] = hitsF

# ------------------------------------------------------------------ G
P('\n[G] tuyến ngang trong trần: phòng bên dưới / phòng ngủ / phòng server')
BED = {'T1-04', 'T1-05', 'T1-06', 'T2-03', 'T2-07'}
srv = next(r for r in S['rooms'] if r['ref'] == 'T3-15')['poly']
hitsG = []
for it in pipes:
    rooms = set()
    bad = set()
    for p, q in segs(it):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.05:
            continue
        n = max(2, int(L / 0.03))
        for k in range(n + 1):
            t = k / n
            x, y, z = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]), p[2] + t * (q[2] - p[2])
            fl = 'T1' if 2.7 < z < 3.5 else ('T2' if 6.3 < z < 7.1 else None)
            if fl:
                for r in S['rooms']:
                    if r['fl'] == fl and pip((x, y), r['poly']):
                        rooms.add(r['ref'])
                        if r['ref'] in BED:
                            bad.add(r['ref'])
            if z > 7.1 and pip((x, y), srv) and it['type'] != 'ong_thong_hoi':
                if not (it['ref'] == 'NN-SV' and math.dist([x, y], it['pts'][0][:2]) < 0.25):
                    bad.add('T3-15 server')
    if rooms or bad:
        P(f'  {"XEM" if bad else "OK "} {it["ref"]:<12} trần trên {sorted(rooms)} {("PHÒNG CẤM: " + str(sorted(bad))) if bad else ""}')
    if bad:
        hitsG.append(f'{it["ref"]} {sorted(bad)}')
summary['G_phong_ngu_server'] = hitsG

# ------------------------------------------------------------------ H
P('\n[H] độ dốc (dòng chảy đầu → cuối)')
MIN = {110: 0.012, 90: 0.015, 60: 0.025, 42: 0.025, 34: 0.01, 27: 0.01, 21: 0.01, None: 0.003}
DRAIN = {'ong_thoat_xi', 'ong_thoat_rua', 'ong_thoat_mua', 'ong_nuoc_ngung', 'mang_xoi', 'ong_tran_bon'}
hitsH = []
for it in IT:
    if it['type'] not in DRAIN or it['kind'] != 'pipe' or 'bơm' in (it['label'] or ''):
        continue
    smin = MIN.get(it['d_mm'], 0.01)
    worst = None
    for p, q in segs(it):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        dz = p[2] - q[2]
        if L < 0.08:
            if dz < -0.005:
                worst = (round(dz, 3), 'ống đứng ngược')
            continue
        s = dz / L
        if abs(dz) < 0.5 * L and s < smin - 0.0011 / L:
            if worst is None or s < worst[0]:
                worst = (round(s, 4), f'({p[0]:.2f};{p[1]:.2f})→({q[0]:.2f};{q[1]:.2f})')
    if worst:
        hitsH.append(f'{it["ref"]} i={worst[0]} < {smin} {worst[1]}')
        P(f'  XEM {it["ref"]:<12} Ø{it["d_mm"]} i = {worst[0]} < {smin} tại {worst[1]}')
if not hitsH:
    P('  mọi đoạn ngang đạt độ dốc tối thiểu')
summary['H_do_doc'] = hitsH

# ------------------------------------------------------------------ I
P('\n[I] thiết bị vệ sinh / máy lạnh T2 + T3 được nối')
need = [ref for ref, (typ, fl, b) in FIXT.items() if fl in ('T2', 'T3') and typ in
        {'toilet', 'basin', 'vanity', 'shower', 'shower_area', 'sink', 'washer', 'ac_indoor', 'ac_cassette'}]
allconn = set(c for i in IT for c in i['connects_to'])
miss = [r for r in need if r not in allconn]
P(f'  {len(need) - len(miss)}/{len(need)} thiết bị có ống; thiếu: {miss or "-"}')
summary['I_thiet_bi'] = {'can_noi': len(need), 'da_noi': len(need) - len(miss), 'thieu': miss}

# ------------------------------------------------------------------ J
P('\n[J] ống đứng / ống rơi: phòng đi qua theo tầng')
FLZ = {'T1': (0.0, 3.5), 'T2': (3.6, 7.1), 'T3': (7.2, 10.8)}
stacks = {}
for it in pipes:
    for p, q in segs(it):
        if not is_vertical(p, q) or abs(q[2] - p[2]) < 1.0:
            continue
        lst = []
        for fl, (z0, z1) in FLZ.items():
            if min(p[2], q[2]) < z1 - 0.05 and max(p[2], q[2]) > z0 + 0.05:
                rm = [r['ref'] + ' ' + r['name'].split('(')[0].strip()[:18] for r in S['rooms'] if r['fl'] == fl and pip(p[:2], r['poly'])]
                lst.append(f'{fl}: {rm or ["ngoài nhà / trong tường"]}')
        P(f'  {it["ref"]:<11} ({p[0]:.3f}; {p[1]:.3f}) z {min(p[2], q[2]):+.2f}…{max(p[2], q[2]):+.2f}  ' + ' | '.join(lst))
        stacks[it['ref']] = {'xy': [round(p[0], 3), round(p[1], 3)], 'z': [round(min(p[2], q[2]), 2), round(max(p[2], q[2]), 2)], 'tang': lst}
summary['J_ong_dung'] = stacks

print('\n'.join(rep))
D['calc']['self_check'] = {'script': 'mep/tools/dx_thoat_check.py', 'ket_qua': summary}
with open(PJ, 'w', encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False, indent=1)
print('\nself_check written to', PJ)
