#!/usr/bin/env python3
"""dx_concept_check.py - geometric self-check of mep/new_concept.json against site/scene.json.

Checks (read-only):
 1. slab cores vs RC beams / steel under that slab (clearance >= 0.10 m from the hole edge)
 2. shaft boxes vs columns / steel columns / wet fixtures on each floor
 3. ceiling routes: rooms passed over (no T1 bedrooms under T2-floor routes, no T2 bedrooms under T3-floor routes)
 4. pipe top vs beam bottom where a ceiling route crosses a beam footprint
 5. roof penetrations vs roof steel (clearance >= 0.08 m)
 6. nothing wet inside / above the server room T3-15
 7. boards not in WC / kitchen
Prints a report; exit code 0 always (it is a report, not a gate).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
scene = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))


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


def rooms_at(fl, pt):
    return [r['ref'] + ' ' + r['name'][:28] for r in scene['rooms'] if r['fl'] == fl and pip(pt, r['poly'])]


def beams_xy(zlo, zhi):
    """RC beams whose box spans into [zlo, zhi] + steel members (horizontal) in that band."""
    out = []
    for b in scene['beams']:
        if b['ref'] == 'SE-NO':      # sê nô = máng rỗng; lỗ xuyên đáy máng là chủ ý
            continue
        for bb in b.get('b', []):
            if bb[5] > zlo and bb[2] < zhi:
                out.append((b['ref'], bb[0], bb[1], bb[3], bb[4], bb[2]))
    for m in scene['steel']:
        s, e = m['start'], m['end']
        if m.get('role') in ('column',) or 'column' in (m.get('role') or ''):
            continue
        zc = (s[2] + e[2]) / 2
        if not (zlo - 0.15 < zc < zhi + 0.15):
            continue
        h = (m.get('bh') or [100, 100])[1] / 1000.0
        w = (m.get('bh') or [100, 100])[0] / 1000.0
        if abs(s[0] - e[0]) < 1e-6:     # runs along y
            out.append((m['tag'], s[0] - w / 2, min(s[1], e[1]), s[0] + w / 2, max(s[1], e[1]), zc - h / 2))
        elif abs(s[1] - e[1]) < 1e-6:   # along x
            out.append((m['tag'], min(s[0], e[0]), s[1] - w / 2, max(s[0], e[0]), s[1] + w / 2, zc - h / 2))
    return out


def rect_dist(pt, r):
    x, y = pt
    dx = max(r[1] - x, 0, x - r[3])
    dy = max(r[2] - y, 0, y - r[4])
    return math.hypot(dx, dy)


rep = []
P = rep.append

# 1 ---- slab cores
cores = C['drainage']['slab_cores']
for key, (zlo, zhi) in (('T2_slab_into_T1_ceiling', (3.20, 3.60)), ('T3_slab_into_T2_ceiling', (6.80, 7.20))):
    bl = beams_xy(zlo, zhi)
    P(f'\n[1] lõi khoan {key}:')
    for c in cores[key]:
        rad = c['d'] / 2000.0
        hits = [(b[0], round(rect_dist(c['xy'], b) - rad, 3)) for b in bl if rect_dist(c['xy'], b) - rad < 0.10]
        below = rooms_at('T1' if key.startswith('T2') else 'T2', c['xy'])
        flag = 'OK ' if not hits else 'XEM'
        P(f'  {flag} {c["fix"]:<32} {c["xy"]} Ø{c["d"]}  phòng dưới: {below}  {hits if hits else ""}')

# 2 ---- shaft boxes
P('\n[2] hộp trục:')
cols = {}
for c in scene['columns']:
    for bb in c.get('b', []):
        cols.setdefault(c['fl'], []).append((c['ref'], bb[0], bb[1], bb[3], bb[4]))
for m in scene['steel']:
    if m.get('role') == 'column':
        s = m['start']
        w = (m.get('bh') or [100, 100])[0] / 2000.0
        cols.setdefault(m['fl'], []).append((m['tag'], s[0] - w, s[1] - w, s[0] + w, s[1] + w))
wet_types = {'toilet', 'basin', 'vanity', 'shower', 'shower_area', 'water_heater', 'sink', 'washer', 'kitchen_counter', 'counter', 'fridge'}


def box_overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.005 and min(a[3], b[3]) - max(a[1], b[1]) > 0.005


for s in C['shafts']:
    for fl, bx in s['boxes'].items():
        if not bx.get('box'):
            continue
        b = bx['box']
        hits = [c[0] for c in cols.get(fl, []) if box_overlap(b, c[1:])]
        fh = []
        for f in scene['furniture']:
            if f['fl'] != fl or f.get('type') not in wet_types:
                continue
            for fb in f.get('b', []):
                if box_overlap(b, (fb[0], fb[1], fb[3], fb[4])):
                    fh.append(f['ref'])
        rm = rooms_at(fl, ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2))
        P(f'  {s["id"]:<7}{fl} {b}  phòng {rm}  cột/thép chạm: {hits or "-"}  thiết bị chạm: {fh or "-"}')

# 3 + 4 ---- ceiling routes
BED_T1 = {'T1-04', 'T1-05', 'T1-06'}
BED_T2 = {'T2-03', 'T2-07'}
P('\n[3][4] tuyến ống trần:')
for c in C['drainage']['collectors']:
    lvl = c['level']
    if 'trần T1' in lvl:
        fl_below, beds, band = 'T1', BED_T1, (3.20, 3.55)
    elif 'T2' in lvl:
        fl_below, beds, band = 'T2', BED_T2, (6.80, 7.15)
    else:
        continue
    bl = beams_xy(*band)
    rooms, bedhit, beamhit = set(), set(), []
    pts = c['pts']
    od = c['dia'] / 1000.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(2, int(L / 0.03))
        for k in range(n + 1):
            t = k / n
            x, y, z = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])
            for r in scene['rooms']:
                if r['fl'] == fl_below and pip((x, y), r['poly']):
                    rooms.add(r['ref'])
                    if r['ref'] in beds:
                        bedhit.add(r['ref'])
            for bm in bl:
                if bm[1] - od / 2 <= x <= bm[3] + od / 2 and bm[2] - od / 2 <= y <= bm[4] + od / 2:
                    top = z + od
                    if top > bm[5] - 0.005:
                        beamhit.append((bm[0], round(top, 3), round(bm[5], 3)))
    bh = sorted(set(beamhit))
    P(f'  {c["id"]:<9} Ø{c["dia"]} {lvl:<22} qua phòng {sorted(rooms)}  '
      f'{"PHÒNG NGỦ: " + str(sorted(bedhit)) if bedhit else "không qua phòng ngủ"}  '
      f'{"VƯỚNG DẦM: " + str(bh[:4]) if bh else "luồn dưới dầm OK"}')

# 5 ---- roof penetrations
P('\n[5] lỗ xuyên mái:')
roof_steel = []
for m in scene['steel']:
    if m['fl'] != 'MAI':
        continue
    s, e = m['start'], m['end']
    w = max((m.get('bh') or [100, 100])[0], 50) / 1000.0
    if m.get('role') in ('bracing',):
        continue
    if abs(s[0] - e[0]) < 1e-6:
        roof_steel.append((m['tag'], s[0] - w / 2, min(s[1], e[1]), s[0] + w / 2, max(s[1], e[1])))
    elif abs(s[1] - e[1]) < 1e-6:
        roof_steel.append((m['tag'], min(s[0], e[0]), s[1] - w / 2, max(s[0], e[0]), s[1] + w / 2))
    else:
        roof_steel.append((m['tag'], s[0] - w / 2, s[1] - w / 2, s[0] + w / 2, s[1] + w / 2))
for p in C['roof_penetrations']:
    near = sorted((round(rect_dist(p['xy'], (r[0],) + tuple(r[1:])), 3), r[0]) for r in roof_steel)[:3]
    flag = 'OK ' if near[0][0] >= 0.08 else 'XEM'
    under = rooms_at('T3', p['xy'])
    P(f'  {flag} {p["id"]:<6} {p["xy"]}  trên {under}  thép gần nhất {near}')

# 6 ---- server room
P('\n[6] phòng server T3-15:')
srv = [r for r in scene['rooms'] if r['ref'] == 'T3-15'][0]['poly']
bad = []
for c in C['drainage']['collectors']:
    if 'T3' in c['level'] or 'T2' in c['level']:
        for p in c['pts']:
            if pip(p[:2], srv):
                bad.append(c['id'])
for k, r in C['water_supply']['risers'].items():
    if isinstance(r, dict) and 'pts' in r:
        for p in r['pts']:
            if pip(p[:2], srv) and p[2] > 7.0:
                bad.append('cap ' + k)
for p in C['roof_penetrations']:
    if pip(p['xy'], srv):
        bad.append('xuyên mái ' + p['id'])
tank = C['water_supply']['roof_tank']['pos']
if pip(tank, srv):
    bad.append('bồn nước')
P('  ' + ('KHÔNG có ống nước / bồn / lỗ mái trong hoặc trên phòng server' if not bad else 'VI PHẠM: ' + str(sorted(set(bad)))))

# 7 ---- boards
P('\n[7] tủ điện:')
for b in C['electrical']['boards']:
    fl = b['fl']
    if fl == 'SITE':
        P(f'  {b["id"]:<7} ngoài nhà {b["pos"]}')
        continue
    rm = rooms_at(fl, b['pos'][:2])
    bad = [r for r in rm if 'WC' in r or 'Bếp' in r or 'Giặt' in r]
    P(f'  {"XEM" if bad else "OK "} {b["id"]:<7} {fl} {b["pos"]} phòng {rm}')

print('\n'.join(rep))
