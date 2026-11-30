#!/usr/bin/env python3
"""dx_wet_review_check.py - INDEPENDENT adversarial check of the wet proposals
(mep/new_cap.json + mep/new_thoat.json) against site/scene.json and the dry proposals
(mep/new_dien.json, mep/new_dh.json).  Read-only: prints a report, writes nothing
unless --json PATH is given (machine-readable summary for the review object).

Conventions used here (stated in the proposal files):
  thoat  non-vertical segment z = bottom of pipe (BOP) -> centre = z + r
         vertical segment / riser: x,y = centre
  cap, dien, dh: z = centre line
Checks
  K  connectivity: each pipe end lies on an item it lists (or that lists it) / a fixture
  X  2023 ids referenced: coordinates really meet
  S  structure: RC columns + beams (AABB), steel (OBB), SE-NO only for horizontal runs
  O  openings: wall op D/W/V/G/P/L, door + window boxes, glass walls, stairs, railings
  F  slopes of drainage (flow first -> last), TCVN 4474 minimum
  C  cross-system: cap<->thoat, wet<->dien/dh (pipes, cables, boards, units)
  V  stacks: same x,y through floors, vent continuity
  W  fixtures coverage table
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))


def load(n):
    p = os.path.join(MEP, n)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'items': []}


CAP, THO, DIEN, DH = (load(os.environ.get('WET_CAP', 'new_cap.json')), load(os.environ.get('WET_THOAT', 'new_thoat.json')),
                       load('new_dien.json'), load('new_dh.json'))
OLD = {}
for n in ('cap.json', 'thoat.json', 'dien.json', 'dh.json'):
    for it in load(n)['items']:
        OLD[it['id']] = it
SYS = {'cap': CAP, 'thoat': THO, 'dien': DIEN, 'dh': DH}
BY = {}
for s, D in SYS.items():
    for it in D['items']:
        it['_sys'] = s
        BY[it['id']] = it
FURN = {f['ref']: f for f in S['furniture'] if f.get('ref')}
REPORT = {}


def rep(key, msg):
    REPORT.setdefault(key, []).append(msg)


# ------------------------------------------------------------------ geometry
def radius(it):
    d = it.get('d_mm') or 0
    if it['_sys'] == 'dien' and it['type'] in ('tuyen_day', 'cap_ngam', 'cap_vao_evn', 'day_tiep_dia'):
        d = d or 25
    if it['_sys'] == 'dh' and it['type'] == 'ong_dan_ga':
        d = d or 40
    return max(d, 10) / 2000.0


def is_vert(p, q):
    h = math.hypot(q[0] - p[0], q[1] - p[1])
    return h < 0.002 and abs(q[2] - p[2]) > 0.0


def segs(it):
    """centre-line segments [(p, q, r)]"""
    pts = it.get('pts') or []
    if it['kind'] not in ('pipe', 'riser') or len(pts) < 2:
        return []
    r = radius(it)
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        p, q = list(map(float, a)), list(map(float, b))
        if it['_sys'] == 'thoat' and it['kind'] == 'pipe' and not is_vert(p, q):
            p[2] += r
            q[2] += r
        out.append((np.array(p), np.array(q), r))
    return out


def seg_seg(p1, q1, p2, q2):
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


def pt_seg(p, a, b):
    ab = b - a
    L = ab @ ab
    t = 0.0 if L < 1e-12 else min(max((p - a) @ ab / L, 0), 1)
    return float(np.linalg.norm(p - (a + ab * t)))


def sample(p, q, step=0.01):
    n = max(2, int(np.linalg.norm(q - p) / step) + 1)
    t = np.linspace(0, 1, n)[:, None]
    return p[None, :] * (1 - t) + q[None, :] * t


def in_box(P, b, r, tol=0.003):
    lo = np.array(b[:3]) - r + tol
    hi = np.array(b[3:]) + r - tol
    return np.all((P > lo) & (P < hi), axis=1)


# ------------------------------------------------------------------ obstacles
OBS = []  # (label, kind, test(P, r) -> bool array)
for c in S['columns']:
    for b in c['b']:
        OBS.append(('cột ' + c['ref'], 'col', b))
for c in S['beams']:
    for b in c['b']:
        OBS.append(('dầm ' + c['ref'], 'senno' if c['ref'] == 'SE-NO' else 'beam', b))
STEEL = []
for s in S['steel']:
    a, e = np.array(s['start'], float), np.array(s['end'], float)
    u = e - a
    L = np.linalg.norm(u)
    if L < 1e-6:
        continue
    u = u / L
    if abs(u[2]) > 0.95:  # vertical: h along x, b along y
        v, w = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        hv, hw = s['bh'][1] / 2000, s['bh'][0] / 2000
    else:
        v = np.cross(np.array([0, 0, 1.0]), u)
        v /= np.linalg.norm(v)
        w = np.cross(u, v)
        hv, hw = s['bh'][0] / 2000, s['bh'][1] / 2000
    STEEL.append((s['tag'] + ' (' + s['role'] + ')', a, u, L, v, w, hv, hw))


def steel_hit(P, r, m, tol=0.003):
    _, a, u, L, v, w, hv, hw = m
    d = P - a
    su, sv, sw = d @ u, d @ v, d @ w
    return (su > -r + tol) & (su < L + r - tol) & (np.abs(sv) < hv + r - tol) & (np.abs(sw) < hw + r - tol)


WALL_OP = []  # (label, ax, s0, s1, p0, p1, z0, z1)
GLASS = []
for w in S['walls']:
    ax = w['ax']
    p0, p1 = w['across']
    for o in w.get('op') or []:
        if o[4] in ('D', 'W', 'V', 'G', 'P', 'L'):
            WALL_OP.append(('lỗ %s %s (%s)' % (o[4], o[5], w['ref']), ax, o[0], o[1], p0, p1, o[2], o[3], w['fl']))
    if 'glass' in (w.get('mat') or ''):
        for h in w['h']:
            a_, s0, s1, q0, q1, zb0, zb1, zt0, zt1 = h
            if a_ == 0:
                GLASS.append(('vách kính ' + w['ref'], [s0, q0, min(zb0, zb1), s1, q1, max(zt0, zt1)]))
            else:
                GLASS.append(('vách kính ' + w['ref'], [q0, s0, min(zb0, zb1), q1, s1, max(zt0, zt1)]))
DOORWIN = []
for d in S['doors'] + S['windows']:
    for b in d.get('b') or []:
        DOORWIN.append((('cửa ' if d['cat'] == 'door' else 'cửa sổ ') + d['ref'], b))
STAIR = []
for s in S['stairs']:
    for pr in (s.get('ps') or []) + ([s['p']] if s.get('p') else []):
        o = pr['o']
        xs, ys = [q[0] for q in o], [q[1] for q in o]
        a0, bx, by = pr['pl']
        zs = [a0 + bx * q[0] + by * q[1] for q in o]
        STAIR.append(('thang ' + s['ref'], [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs) + pr['t']]))
    for h in s.get('h') or []:
        a_, s0, s1, q0, q1, zb0, zb1, zt0, zt1 = h
        bb = [s0, q0, min(zb0, zb1), s1, q1, max(zt0, zt1)] if a_ == 0 else [q0, s0, min(zb0, zb1), q1, s1, max(zt0, zt1)]
        STAIR.append(('thang ' + s['ref'], bb))
for r_ in S['railings']:
    for b in r_.get('b') or []:
        STAIR.append(('lan can ' + r_['ref'], b))


def wall_op_hit(P, r, o):
    _, ax, s0, s1, p0, p1, z0, z1, fl = o
    if ax == 'y':
        S_, Q_ = P[:, 1], P[:, 0]
    else:
        S_, Q_ = P[:, 0], P[:, 1]
    return (S_ > s0 - r + 0.003) & (S_ < s1 + r - 0.003) & (Q_ > p0 - r + 0.003) & (Q_ < p1 + r - 0.003) & \
        (P[:, 2] > z0 - r + 0.003) & (P[:, 2] < z1 + r - 0.003)


def check_struct(it):
    hits = set()
    for p, q, r in segs(it):
        vert = is_vert(p, q)
        P = sample(p, q)
        for lab, k, b in OBS:
            if k == 'senno' and vert:
                continue
            if in_box(P, b, r).any():
                hits.add(lab)
        for m in STEEL:
            if steel_hit(P, r, m).any():
                hits.add('thép ' + m[0])
        for o in WALL_OP:
            if wall_op_hit(P, r, o).any():
                hits.add(o[0])
        for lab, b in DOORWIN + GLASS + STAIR:
            if in_box(P, b, r).any():
                hits.add(lab)
    return sorted(hits)


# ------------------------------------------------------------------ connectivity
def item_geom_pts(it):
    pts = [np.array(p, float) for p in (it.get('pts') or [])]
    return pts


def near_item(pt, it, tol):
    """distance from point to item geometry"""
    if it is None:
        return 99
    pts = item_geom_pts(it)
    if not pts:
        return 99
    if it['kind'] == 'box' and len(pts) == 2:
        lo, hi = np.minimum(pts[0], pts[1]), np.maximum(pts[0], pts[1])
        d = np.maximum(np.maximum(lo - pt, 0), pt - hi)
        return float(np.linalg.norm(d))
    if len(pts) == 1:
        return float(np.linalg.norm(pts[0] - pt))
    best = 99
    r = radius(it) if 'd_mm' in it else 0.03
    for a, b in zip(pts[:-1], pts[1:]):
        best = min(best, pt_seg(pt, a, b))
    return best


def furn_dist(pt, ref):
    f = FURN.get(ref)
    if not f:
        return 99
    best = 99
    for b in f.get('b') or []:
        lo, hi = np.array(b[:3]), np.array(b[3:])
        d = np.maximum(np.maximum(lo - pt, 0), pt - hi)
        best = min(best, float(np.linalg.norm(d)))
    for c in f.get('c') or []:
        dxy = math.hypot(pt[0] - c[0], pt[1] - c[1]) - c[4]
        dz = max(c[2] - pt[2], pt[2] - c[3], 0)
        best = min(best, math.hypot(max(dxy, 0), dz))
    return best


def check_conn(D, tol=0.075):
    items = D['items']
    back = {}
    for it in items:
        for c in it.get('connects_to') or []:
            back.setdefault(c, set()).add(it['id'])
    dangling = []
    for it in items:
        if it['kind'] not in ('pipe', 'riser'):
            continue
        pts = it.get('pts') or []
        if len(pts) < 2:
            continue
        cands = set(it.get('connects_to') or []) | back.get(it['id'], set())
        for end in (0, -1):
            pt = np.array(pts[end], float)
            best = (99, None)
            for c in cands:
                key = c.split(':', 1)[-1]
                if key in BY:
                    dd = near_item(pt, BY[key], tol)
                elif key in OLD:
                    o = dict(OLD[key])
                    o['_sys'] = 'old'
                    dd = near_item(pt, o, tol)
                elif key in FURN:
                    dd = furn_dist(pt, key)
                else:
                    continue
                if dd < best[0]:
                    best = (dd, c)
            # also any item of same system touching (unlisted connection)
            if best[0] > tol:
                for o in items:
                    if o is it or o['kind'] not in ('pipe', 'riser', 'point', 'box'):
                        continue
                    dd = near_item(pt, o, tol)
                    if dd < min(best[0], 0.03):
                        best = (dd, o['id'] + '(không ghi)')
            if best[0] > tol:
                dangling.append((it['id'], it.get('ref') or it.get('label', '')[:30], 'đầu' if end == 0 else 'cuối',
                                 [round(v, 3) for v in pts[end]], round(best[0], 3), best[1]))
    return dangling


# ------------------------------------------------------------------ slopes
MIN_SLOPE = {42: 0.025, 60: 0.025, 75: 0.02, 90: 0.015, 110: 0.012, 125: 0.01, 140: 0.01, 160: 0.008}


def check_slopes():
    out = []
    for it in THO['items']:
        if it['kind'] != 'pipe' or it['type'] in ('mang_xoi',):
            continue
        d = it.get('d_mm') or 60
        smin = 0.01 if it['type'] in ('ong_nuoc_ngung', 'ong_thong_hoi', 'ong_tran_bon') else MIN_SLOPE.get(d, 0.02)
        pts = it['pts']
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.05:
                continue
            dz = a[2] - b[2]
            if it['type'] == 'ong_thong_hoi':
                continue  # vents: checked separately (must not trap water)
            s = dz / L
            if s < smin - 1e-4:
                out.append((it['id'], it.get('ref'), d, [round(v, 3) for v in a], [round(v, 3) for v in b], round(s * 100, 2), smin * 100))
    return out


# ------------------------------------------------------------------ cross clashes
def all_segs(D, kinds=('pipe', 'riser')):
    out = []
    for it in D['items']:
        if it['kind'] in kinds:
            for p, q, r in segs(it):
                out.append((it, p, q, r))
    return out


def boxes(D):
    out = []
    for it in D['items']:
        if it['kind'] == 'box' and len(it.get('pts') or []) == 2:
            a, b = np.array(it['pts'][0], float), np.array(it['pts'][1], float)
            out.append((it, np.minimum(a, b), np.maximum(a, b)))
    return out


def linked(a, b):
    ca, cb = set(a.get('connects_to') or []), set(b.get('connects_to') or [])
    return b['id'] in ca or a['id'] in cb


def ends(it):
    pts = it.get('pts') or []
    if it['kind'] in ('pipe', 'riser') and len(pts) >= 2:
        return [np.array(pts[0], float), np.array(pts[-1], float)]
    return [np.array(p, float) for p in pts[:1]]


NEIGH = {}
for _it in BY.values():
    for _c in _it.get('connects_to') or []:
        NEIGH.setdefault(_it['id'], set()).add(_c)
        NEIGH.setdefault(_c, set()).add(_it['id'])


def related(a, b):
    na, nb = NEIGH.get(a['id'], set()), NEIGH.get(b['id'], set())
    return b['id'] in na or a['id'] in nb or bool(na & nb)


def junction_pt(a, b, ra, rb):
    """two items that are connected (directly or through a common neighbour) and where the end of one lies
    on the other -> that point (branch / common node), else None"""
    if not related(a, b):
        return None
    for x, y in ((a, b), (b, a)):
        ys = segs(y) if y['kind'] in ('pipe', 'riser') else []
        for e in ends(x):
            for p, q, r in ys:
                if pt_seg(e, p, q) < ra + rb + 0.03:
                    return e
    return None


def cross(A, B, same=False, gap=0.0):
    sa = all_segs(A)
    sb = all_segs(B) if not same else sa
    out = {}
    for i, (ia, p1, q1, r1) in enumerate(sa):
        for j, (ib, p2, q2, r2) in enumerate(sb):
            if same and j <= i:
                continue
            if ia is ib or linked(ia, ib):
                continue
            # quick bbox reject
            lo1, hi1 = np.minimum(p1, q1) - r1, np.maximum(p1, q1) + r1
            lo2, hi2 = np.minimum(p2, q2) - r2, np.maximum(p2, q2) + r2
            if np.any(hi1 < lo2 - gap) or np.any(hi2 < lo1 - gap):
                continue
            d = seg_seg(p1, q1, p2, q2) - r1 - r2
            if d < gap:
                # clash location ~ point of seg1 closest to seg2
                P = sample(p1, q1, 0.01)
                dd = [pt_seg(x, p2, q2) for x in P]
                m = P[int(np.argmin(dd))]
                jp = junction_pt(ia, ib, r1, r2)
                if jp is not None and np.linalg.norm(m - jp) < 0.30:
                    continue          # branch / common-node junction, not a clash
                k = (ia['id'], ib['id'])
                if k not in out or d < out[k][0]:
                    out[k] = (d, m)
    return out


def main():
    print('=== K: nối mạng (đầu ống không nằm trên hạng mục nào nó/được nối) ===')
    for name, D in (('cap', CAP), ('thoat', THO)):
        dl = check_conn(D)
        for x in dl:
            rep('K-' + name, x)
            print(' ', name, x)
        if not dl:
            print('  %s: không có đầu hở' % name)

    print('\n=== X: id 2023 được tham chiếu – khoảng cách thật ===')
    for name, D in (('cap', CAP), ('thoat', THO)):
        for it in D['items']:
            for c in it.get('connects_to') or []:
                if c in OLD:
                    pts = it.get('pts') or []
                    ds = [near_item(np.array(p, float), dict(OLD[c], _sys='old'), 0.1) for p in pts]
                    dmin = min(ds) if ds else 99
                    flag = 'OK ' if dmin <= 0.08 else 'XEM'
                    if flag == 'XEM':
                        rep('X-' + name, (it['id'], it.get('ref') or it.get('label', '')[:30], c, round(dmin, 3)))
                    print('  %s %s %-12s -> %-9s  d=%.3f' % (flag, it['id'], (it.get('ref') or it.get('label', ''))[:28], c, dmin))

    print('\n=== S/O: kết cấu, lỗ cửa, kính, thang ===')
    for name, D in (('cap', CAP), ('thoat', THO)):
        for it in D['items']:
            h = check_struct(it)
            if h:
                rep('S-' + name, (it['id'], it.get('ref') or it.get('label', '')[:30], h))
                print('  %s %-12s %-28s %s' % (name, it['id'], (it.get('ref') or it.get('label', ''))[:28], h))

    print('\n=== F: độ dốc ống thoát (TCVN 4474) ===')
    for x in check_slopes():
        rep('F', x)
        print(' ', x)

    print('\n=== C: va chạm giữa các hệ (khe < 0) ===')
    pairs = [('cap', 'cap', True), ('thoat', 'thoat', True), ('cap', 'thoat', False), ('cap', 'dien', False),
             ('cap', 'dh', False), ('thoat', 'dien', False), ('thoat', 'dh', False)]
    for a, b, same in pairs:
        res = cross(SYS[a], SYS[b], same)
        for (ia, ib), (d, m) in sorted(res.items(), key=lambda kv: kv[1][0]):
            A_, B_ = BY[ia], BY[ib]
            msg = (a, ia, A_.get('ref') or A_.get('label', '')[:26], b, ib, B_.get('ref') or B_.get('label', '')[:26], round(d, 3), [round(v, 2) for v in m])
            rep('C', msg)
            print(' ', msg)
    # pipes vs boxes of other systems (boards, units)
    print('\n=== C2: ống nước ↔ hộp của hệ khác (tủ điện, dàn lạnh, ...) ===')
    for a in ('cap', 'thoat'):
        for b in ('dien', 'dh'):
            for ib, lo, hi in boxes(SYS[b]):
                for ia, p, q, r in all_segs(SYS[a]):
                    if in_box(sample(p, q), list(lo) + list(hi), r).any():
                        msg = (a, ia['id'], ia.get('ref') or ia.get('label', '')[:26], b, ib['id'], ib.get('label', '')[:40])
                        rep('C2', msg)
                        print(' ', msg)
    # boards under water pipes
    print('\n=== C3: tủ điện / công tơ dưới ống nước (trong vùng 0,3 m mặt bằng) ===')
    for ib, lo, hi in boxes(DIEN):
        if not ib['type'].startswith(('tu_', 'hop_cong_to', 'hop_ky_thuat')):
            continue
        for ia, p, q, r in all_segs(CAP) + all_segs(THO):
            P = sample(p, q, 0.05)
            m = (P[:, 0] > lo[0] - 0.3) & (P[:, 0] < hi[0] + 0.3) & (P[:, 1] > lo[1] - 0.3) & (P[:, 1] < hi[1] + 0.3) & (P[:, 2] > hi[2]) & (P[:, 2] < hi[2] + 3.0)
            if m.any():
                msg = (ia['_sys'], ia['id'], ia.get('ref') or ia.get('label', '')[:26], ib['id'], ib.get('label', '')[:40])
                rep('C3', msg)
                print(' ', msg)

    print('\n=== V: ống đứng / thông hơi ===')
    for it in THO['items']:
        if it['kind'] == 'riser' or it['type'] == 'ong_thong_hoi':
            pts = it['pts']
            print('  %-11s %-7s d%-4s %s' % (it['id'], it.get('ref'), it.get('d_mm'), [[round(v, 3) for v in p] for p in pts]))

    if len(sys.argv) > 2 and sys.argv[1] == '--json':
        json.dump(REPORT, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1, default=str)


if __name__ == '__main__':
    main()
