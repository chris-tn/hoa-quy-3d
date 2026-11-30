#!/usr/bin/env python3
"""dx_dien_geom.py - shared read-only geometry helpers for the electrical proposal (dx_dien_*).
Reads site/scene.json + mep/new_concept.json; never writes."""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))

FLOOR = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2, 'MAI': 10.8, 'SITE': -0.6}


def roof_under(x):
    """mặt dưới tấm ALC mái (R-REAR x ≤ 6,8; R-FRONT x ≥ 6,8)"""
    return 10.84496 + 0.05883 * x if x <= 6.8 else 11.5767 - 0.04878 * x


def roof_top(x):
    return roof_under(x) + 0.105


def pip(pt, poly):
    x, y = pt[0], pt[1]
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


def room_at(fl, pt):
    for r in S['rooms']:
        if r['fl'] == fl and pip(pt, r['poly']):
            return r
    return None


def centroid(poly):
    a = cx = cy = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    a *= 0.5
    return (cx / (6 * a), cy / (6 * a))


def room(ref):
    return [r for r in S['rooms'] if r['ref'] == ref][0]


def furn(ref):
    for f in S['furniture']:
        if f['ref'] == ref:
            return f
    return None


def furn_center(ref):
    f = furn(ref)
    b = f['b'][0]
    return ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2)


# ------------------------------------------------------------------ obstacles (axis-aligned boxes)
def _steel_box(m):
    s, e = m['start'], m['end']
    b, h = [v / 1000.0 for v in (m.get('bh') or [100, 100])]
    if m.get('role') == 'column':
        return (s[0] - h / 2, s[1] - b / 2, min(s[2], e[2]), s[0] + h / 2, s[1] + b / 2, max(s[2], e[2]))
    if abs(s[0] - e[0]) < 1e-6 and abs(s[1] - e[1]) > 1e-6:      # along y
        return (s[0] - b / 2, min(s[1], e[1]), min(s[2], e[2]) - h / 2, s[0] + b / 2, max(s[1], e[1]), max(s[2], e[2]) + h / 2)
    if abs(s[1] - e[1]) < 1e-6 and abs(s[0] - e[0]) > 1e-6:      # along x
        return (min(s[0], e[0]), s[1] - b / 2, min(s[2], e[2]) - h / 2, max(s[0], e[0]), s[1] + b / 2, max(s[2], e[2]) + h / 2)
    return None                                                     # diagonal (bracing) – checked as a line


def obstacles():
    """list of (kind, ref, box6) – RC columns, RC beams (not sê nô), steel members (straight), equipment"""
    out = []
    for c in S['columns']:
        for b in c.get('b', []):
            out.append(('cột BTCT', c['ref'], tuple(b)))
    for c in S['beams']:
        if c['ref'] == 'SE-NO':
            continue
        for b in c.get('b', []):
            out.append(('dầm BTCT', c['ref'], tuple(b)))
    for m in S['steel']:
        if m.get('role') != 'column':      # dầm/ xà gồ/ đan (kể cả dốc) kiểm bằng steel_hit()
            continue
        bx = _steel_box(m)
        if bx:
            out.append(('thép', m['tag'], bx))
    for st in S['stairs']:
        if st['ref'].startswith('TH') and st.get('b'):
            for b in st['b']:
                out.append(('trụ thang', st['ref'], tuple(b)))
    return out


def openings():
    """doors / windows as boxes thickened across their wall (0.25 m) – a route must not pass through them"""
    out = []
    for d in S['doors'] + S['windows']:
        if d.get('kind') == 'frame' or not d.get('b'):
            continue
        b = d['b'][0]
        x0, y0, z0, x1, y1, z1 = b
        if (x1 - x0) < (y1 - y0):       # leaf in a wall along y
            x0, x1 = (x0 + x1) / 2 - 0.13, (x0 + x1) / 2 + 0.13
        else:
            y0, y1 = (y0 + y1) / 2 - 0.13, (y0 + y1) / 2 + 0.13
        kind = 'cửa đi' if d in S['doors'] else 'cửa sổ/kính'
        out.append((kind, d['ref'], (x0, y0, z0, x1, y1, z1), d['fl']))
    return out


def door_swings():
    """(ref, fl, hinge, leaf_len, quarter-circle as (cx, cy, r, a0, a1), z_top) for hinged doors"""
    out = []
    for d in S['doors']:
        if d.get('kind') == 'frame' or not d.get('hinge') or not d.get('swing'):
            continue
        b = d['b'][0]
        hx, hy = d['hinge']
        if (b[3] - b[0]) > (b[4] - b[1]):     # leaf along x
            far = b[0] if abs(b[0] - hx) > abs(b[3] - hx) else b[3]
            vx, vy = far - hx, 0.0
        else:
            far = b[1] if abs(b[1] - hy) > abs(b[4] - hy) else b[4]
            vx, vy = 0.0, far - hy
        L = math.hypot(vx, vy)
        a0 = math.atan2(vy, vx)
        a1 = a0 + d['swing'] * math.pi / 2
        out.append((d['ref'], d['fl'], (hx, hy), L, a0, a1, b[5]))
    return out


def in_swing(pt, sw, pad=0.0):
    ref, fl, (hx, hy), L, a0, a1, zt = sw
    dx, dy = pt[0] - hx, pt[1] - hy
    r = math.hypot(dx, dy)
    if r > L + pad or r < 1e-6:
        return False
    a = math.atan2(dy, dx)
    lo, hi = min(a0, a1), max(a0, a1)
    for k in (-2, -1, 0, 1, 2):
        aa = a + k * 2 * math.pi
        if lo - 0.02 <= aa <= hi + 0.02:
            return True
    return False


def box_dist_xy(pt, b):
    x, y = pt[0], pt[1]
    dx = max(b[0] - x, 0, x - b[3])
    dy = max(b[1] - y, 0, y - b[4])
    return math.hypot(dx, dy)


def inside_box(p, b, tol=0.0):
    return (b[0] - tol <= p[0] <= b[3] + tol and b[1] - tol <= p[1] <= b[4] + tol and b[2] - tol <= p[2] <= b[5] + tol)


def seg_samples(a, b, step=0.03):
    L = math.dist(a, b)
    n = max(1, int(L / step))
    for k in range(n + 1):
        t = k / n
        yield (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))


# ------------------------------------------------------------------ sloped-aware steel test + mounting surfaces
def steel_members():
    """straight (axis-aligned in plan) steel members incl. sloped ones: (tag, axis, s, e, b, h)"""
    out = []
    for m in S['steel']:
        if m.get('role') in ('bracing', 'column'):
            continue
        s, e = m['start'], m['end']
        b, h = [v / 1000.0 for v in (m.get('bh') or [100, 100])]
        if abs(s[0] - e[0]) < 1e-6 and abs(s[1] - e[1]) > 1e-6:
            out.append((m['tag'], 'y', s, e, b, h))
        elif abs(s[1] - e[1]) < 1e-6 and abs(s[0] - e[0]) > 1e-6:
            out.append((m['tag'], 'x', s, e, b, h))
    return out


def steel_hit(p, r, members):
    hits = []
    for tag, ax, s, e, b, h in members:
        i, j = (0, 1) if ax == 'x' else (1, 0)
        lo, hi = min(s[i], e[i]), max(s[i], e[i])
        if not (lo - r <= p[i] <= hi + r):
            continue
        if abs(p[j] - s[j]) > b / 2 + r:
            continue
        t = (p[i] - s[i]) / (e[i] - s[i])
        t = max(0.0, min(1.0, t))
        zc = s[2] + t * (e[2] - s[2])
        if abs(p[2] - zc) <= h / 2 + r:
            hits.append(tag)
    return hits


def mount_surfaces(fl):
    """plan rectangles (x0,y0,x1,y1,z0,z1) a wall-mounted device can sit on: walls, columns, steel columns, stair posts, site masonry"""
    out = []
    for w in S['walls']:
        if w['fl'] != fl:
            continue
        for h in w.get('h', []):
            a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
            if a == 0:
                out.append((min(s0, s1), min(p0, p1), max(s0, s1), max(p0, p1), min(zb0, zb1), max(zt0, zt1), w['ref']))
            else:
                out.append((min(p0, p1), min(s0, s1), max(p0, p1), max(s0, s1), min(zb0, zb1), max(zt0, zt1), w['ref']))
    for c in S['columns']:
        for b in c.get('b', []):
            out.append((b[0], b[1], b[3], b[4], b[2], b[5], c['ref']))
    for m in S['steel']:
        if m.get('role') == 'column':
            s, e = m['start'], m['end']
            hw = (m.get('bh') or [100, 100])[0] / 2000.0
            out.append((s[0] - hw, s[1] - hw, s[0] + hw, s[1] + hw, min(s[2], e[2]), max(s[2], e[2]), m['tag']))
    for st in S['stairs']:
        if st['ref'].startswith('TH') and st.get('b'):
            for b in st['b']:
                out.append((b[0], b[1], b[3], b[4], b[2], b[5], st['ref']))
    for s_ in S['site']:
        for b in s_.get('b', []) or []:
            out.append((b[0], b[1], b[3], b[4], b[2], b[5], s_['ref']))
    for e in S['equipment']:
        for b in e.get('b', []) or []:
            out.append((b[0], b[1], b[3], b[4], b[2], b[5], e['ref']))
    return out
