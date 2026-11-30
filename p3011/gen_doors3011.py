#!/usr/bin/env python3
"""30/11/2026 door standard (owner, Telegram 13:42Z "công thức cửa đi 920 – cửa vệ sinh 710") → door entries of walls3011.json.

Reads the LIVE scene (web3d/site/scene.json, read only), strips meta.walls3011 with walls3011_scene_patch.strip() → the scene as the
build chain hands it to walls3011_scene_patch.py, then for every door in DOORS computes
  * the new opening (rule: the HINGE-side jamb stays, the free edge moves; a door whose free edge would come < 100 mm from a wall
    end / junction / column, or whose leaf would hit something, gets an explicit opening in DOORS with the reason),
  * the host-wall pieces (re-split, sloped tops interpolated), the wall openings, leaf box + hinge (leaf offsets to the opening kept),
    the 3 frame boxes, the texts,
  * WC5 thresholds in the resized WC openings + demolition boxes of the cut openings ("edit_objects"),
  * D-T2-07: old brick stub T2-W12b demolished, T2-W12c = one new ALC wall y −8,00…−6,80 with the 920 opening centred, frames
    D-T2-07a/b merged; D-T2-03: 920 centred in the old 940 opening Đn1 (infill T2-W07b-B dropped – 10 mm mortar each side).
The existing entries D-PN3 / D-T2-11 are kept as they are. The result is applied in memory with walls3011_scene_patch.patch()
(checks every *_old value) and checked: jamb distances to wall ends / junction faces / columns along the wall, leaf sweep 0…90°
(model leaf about its hinge, and the conservative arc radius = opening width) against walls, furniture, columns, equipment,
other leaves and their sweeps, M&E points.
Usage:  gen_doors3011.py              report only (stdout)
        gen_doors3011.py --write      also rewrites walls3011.json (doors / remove_walls / remove_doors / edit_objects / source)
        gen_doors3011.py --json F     report as JSON into F
"""
import copy
import json
import math
import os
import re
import sys

from shapely import affinity
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from walls3011_scene_patch import near, patch, strip  # noqa: E402

LIVE = os.path.join(WORK, 'web3d', 'site', 'scene.json')
CFG = os.path.join(HERE, 'walls3011.json')
STD = {'room': 0.92, 'wc': 0.71}
STAMP = '30/11 chủ nhà 13:42Z chuẩn "cửa đi 920 – cửa vệ sinh 710"'
MIN_STUB = 0.10

# leaf / frame / host wall ids (live scene 30/11) + class; "open" = explicit new opening [s0, s1] (with "why") when the rule
# (hinge-side jamb kept) does not work; "leaf_off" = leaf offsets to the opening edges when the old ones are not kept.
DOORS = [
    # ---- T1: only new hinged door besides D-PN3 = D-WC1 (new opening T1-D03 cut in T1-E14, MB1 "ĐỔI VỊ TRÍ CỬA WC")
    {'leaf': 163, 'frame': 196, 'wall': 15, 'cls': 'wc', 'who': 'cửa WC1 (ô mới T1-D03)',
     'open': [1.99, 2.70], 'why': 'ô 710 nằm giữa mặt T1-E11 (x 1,92 – phía sảnh) và T1-E15 (x 2,77 – trong WC1) = khe 850: giữ má bản lề '
                                  '(x 2,03) thì mép tự do cách T1-E15 chỉ 30 mm → đặt giữa khe, má 70 / 70 mm; bản lề dời 40 mm về phía tây'},
    # ---- T2 (as the ALC drawings bản 7 already sent to the owner)
    {'leaf': 172, 'frame': 203, 'wall': 35, 'cls': 'room', 'who': 'cửa vào căn A',
     'open': [6.915, 7.835], 'follow': [{'id': 2172, 'to': 'stub'}],
     'why': 'bản vẽ ALC bản 7 (đã gửi chủ nhà): tường T2-W11 1 200 (mô hình 1 150, x 6,80–7,95), cửa 920 ĐẶT GIỮA – má 140 / 140 trên '
            'bản vẽ = 115 / 115 trong mô hình; bản lề dời 35 mm; công tắc dx-dien-172 đặt giữa má 115 phía chốt'},
    {'leaf': 173, 'frame': 201, 'wall': 49, 'cls': 'room', 'who': 'cửa PN căn A', 'wall_open_old': [2.86, 3.80],
     'open': [2.87, 3.79], 'follow': [{'id': 2180}],
     'why': 'cửa 920 đặt giữa ô Đn1 cũ 940 (x 2,86–3,80): bỏ xây bù T2-W07b-B, chèn vữa 10 mm mỗi bên; '
            'bản lề dời 40 mm (má bản lề cũ là phần xây bù 50 mm)'},
    {'leaf': 174, 'frame': 202, 'wall': 33, 'cls': 'wc', 'who': 'cửa WC A'},      # bản 7: y −4,80…−4,09, má bản lề giữ
    {'leaf': 176, 'frame': 204, 'wall': 36, 'cls': 'room', 'who': 'cửa PN căn B', 'special': 'T2-07'},
    {'leaf': 177, 'frame': 208, 'wall': 53, 'cls': 'wc', 'who': 'cửa WC B', 'follow': [{'id': 2220}, {'id': 2221}]},
    # ---- T3
    {'leaf': 182, 'frame': 209, 'wall': 68, 'cls': 'room', 'who': 'cửa vào căn G',
     'open': [11.06, 11.98], 'leaf_off': [0.04, 0.04],
     'why': 'khe giữa cột C11 (mặt x 11,0625) và vách T3-W26 (mặt x 11,98) chỉ 917,5 mm: giữ bản lề x 11,92 thì mép tự do x 11,00 '
            'nằm trước cột, cánh đập cột ngay khi mở → ô 920 lấp kín khe (x 11,06–11,98): má bản lề sát T3-W26 (0 mm, cũ 60), '
            'má tự do sát cột C11 (lệch 2,5 mm vào cánh cột – thực tế khuôn 40 mm che); cánh vẽ trong khuôn (840) để quét không chạm cột'},
    {'leaf': 183, 'frame': 210, 'wall': 75, 'cls': 'room', 'who': 'cửa vào căn E',
     'open': [5.71, 6.63], 'leaf_off': [0.04, 0.04], 'follow': [{'id': 2297}],
     'why': 'khe giữa T3-W13 (mặt x 5,68 – phía sảnh) và T3-W15 (mặt x 6,66 – phía khách E) chỉ 980 mm: giữ bản lề x 6,62 thì mép tự do '
            'cách T3-W13 20 mm (tay nắm sát tường) → ô 920 đặt giữa khe (má 30 / 30 mm, bản lề dời 10 mm); cánh vẽ trong khuôn (840, '
            'bản lề ở mặt trong khuôn x 6,59) như cu_0: mở 90° cánh cách mặt T3-W15 70 mm – không chạm ổ cắm dx-dien-306 (+0,35) '
            'và hộp mạng dx-dien-169 (cánh cũ đè hộp mạng 20 mm)'},
    {'leaf': 184, 'frame': 211, 'wall': 76, 'cls': 'room', 'who': 'cửa vào căn D', 'follow': [{'id': 2265}, {'id': 2166}],
     'furn': [{'id': 706, 'ref': 'D-ke-tv', 'end': 'x1', 'gap': 0.05}]},
    {'leaf': 185, 'frame': 212, 'wall': 80, 'cls': 'room', 'who': 'cửa phòng server', 'follow': [{'id': 2134}], 'kdien': True},
    {'leaf': 186, 'frame': 213, 'wall': 85, 'cls': 'room', 'who': 'cửa PN căn D', 'follow': [{'id': 2284}],
     'furn': [{'id': 717, 'ref': 'D-tu-ao', 'end': 'y0', 'gap': 0.05}]},
    {'leaf': 188, 'frame': 214, 'wall': 87, 'cls': 'room', 'who': 'cửa PN căn E', 'follow': [{'id': 2315}],
     'furn': [{'id': 743, 'ref': 'E-tu-ao', 'end': 'y1', 'gap': 0.05, 'swing_end': True}]},
    {'leaf': 190, 'frame': 216, 'wall': 90, 'cls': 'room', 'who': 'cửa PN căn G', 'follow': [{'id': 2342}]},
    {'leaf': 187, 'frame': 217, 'wall': 92, 'cls': 'wc', 'who': 'cửa WC D', 'follow': [{'id': 2291}, {'id': 2292}]},
    {'leaf': 189, 'frame': 218, 'wall': 93, 'cls': 'wc', 'who': 'cửa WC E'},
    {'leaf': 191, 'frame': 219, 'wall': 95, 'cls': 'wc', 'who': 'cửa WC G', 'follow': [{'id': 2348}, {'id': 2349}]},
]
# "follow": M&E points / boxes on the latch side tied to the door (switch "phía chốt cửa", panel beside it) – moved along the wall by
# the free-edge shift so their gap to the opening stays as designed ("to": "stub" = centred in the jamb when the jamb is too short);
# only when the free edge moves TOWARDS them (a narrower WC opening leaves its switch where it is).
# "furn": furniture whose end must give way to the wider swing – end "x1" / "y0" / "y1" of its box moved so it keeps "gap" to the new
# opening edge (or, "swing_end", to the open leaf end = hinge + width).
# "kdien": server door T3-15 – the K-DIEN duct (dx-dien-26, placed 24/11 "cách bản lề 0,98 > 0,84" for the 840 leaf) is inside the
# 920 sweep → duct, riser dx-dien-27 and every cable vertex at the riser moved along x by the free-edge shift (+80 mm).
KDIEN = {'box': 2026, 'riser': 2027, 'pipes': [2028, 2029, 2030, 2031, 2032, 2033, 2837, 2838, 2839],
         'x': 7.76, 'ys': [-5.45, -4.9, -4.12]}
# D-T2-07 (owner 13:28Z "cửa Dt2-07b sẽ = cửa pn3" + 13:29Z "phá tường cũ như thế nào để xây dựng tiện lợi")
T207 = {'wall': 36, 'stub': 51, 'frame_b': 207, 'run': [-8.0, -6.8], 'open': [-7.86, -6.94], 'demo': 822}
# frames that disappear (gộp / thay) and walls dropped
REMOVE_DOORS = [
    {'id': 207, 'ref': 'D-T2-07a', 'why': 'khuôn D-T2-07a (ô 450 trong tường cũ T2-W12b) gộp vào khuôn D-T2-07 920 – tường T2-W12b phá bỏ (chủ nhà 30/11)'},
    {'id': 206, 'ref': 'Dn1-cu', 'why': 'khuôn cũ ô Đn1 940 thay bằng khuôn T2-03 920 đặt giữa ô, chèn vữa 10 mm mỗi bên (chủ nhà 30/11 chuẩn cửa đi 920)'},
]
REMOVE_WALLS = [
    {'id': 51, 'fl': 'T2', 'ref': 'T2-W12b', 'why': 'chủ nhà 30/11 13:28Z "cửa Dt2-07b sẽ = cửa pn3" + 13:29Z "phá tường cũ như thế nào để xây dựng tiện lợi" '
     '– phá bỏ mẩu tường gạch cũ y −7,25…−6,80 (cả lanh tô), xây lại liền 1 tường ALC T2-W12c y −8,00…−6,80 có cửa D-T2-07 920 ở giữa'},
    {'id': 32, 'fl': 'T2', 'ref': 'T2-W07b-B', 'why': 'chủ nhà 30/11 chuẩn cửa đi 920: cửa T2-03 920 đặt giữa ô Đn1 cũ 940 → không xây bù thu hẹp, '
     'chỉ chèn vữa 10 mm mỗi bên'},
]


def r4(v):
    v = round(v + 0.0, 4)
    return 0.0 if v == 0 else v


def mm(v):
    return int(round(v * 1000))


def fnum(v, d=2):
    return ('%.*f' % (d, v)).replace('.', ',')


def wsz(w):
    return '%d×2200' % mm(w)


# ------------------------------------------------------------------ geometry helpers
def wall_ax(w):
    return 0 if w['ax'] == 'x' else 1


def topfn(pieces):
    """top-line z(s) of a run of wall pieces (linear inside each piece)."""
    def f(s):
        best = None
        for q in pieces:
            if q[1] - 1e-9 <= s <= q[2] + 1e-9:
                t = (s - q[1]) / (q[2] - q[1]) if q[2] > q[1] else 0.0
                z = q[7] + (q[8] - q[7]) * t
                if best is None or z > best:
                    best = z
        if best is None:
            raise ValueError('no wall piece at s=%s' % s)
        return best
    return f


def resplit(h, s0, s1, n0, n1, zf, zh, ref):
    """wall pieces h with a door opening [s0, s1] (floor zf, head zh) → pieces with the opening [n0, n1]."""
    lo, hi = min(s0, n0), max(s1, n1)
    aff = [k for k, q in enumerate(h) if q[2] > lo + 1e-9 and q[1] < hi - 1e-9]
    for k in aff:
        q = h[k]
        full = abs(q[5] - zf) < 1e-6 and abs(q[6] - zf) < 1e-6
        head = abs(q[5] - zh) < 1e-6 and abs(q[6] - zh) < 1e-6 and q[1] >= s0 - 1e-9 and q[2] <= s1 + 1e-9
        if not (full or head):
            sys.exit('gen: %s piece %s is neither full height nor the door head – re-split by hand' % (ref, q))
    if aff != list(range(aff[0], aff[-1] + 1)):
        sys.exit('gen: %s pieces in the door region are not contiguous' % ref)
    P = [h[k] for k in aff]
    A, B = min(q[1] for q in P), max(q[2] for q in P)
    a, p0, p1 = P[0][0], P[0][3], P[0][4]
    zt = topfn(P)
    # old breakpoints where the top line changes slope (ridge) are kept
    bps = []
    srt = sorted(P, key=lambda q: q[1])
    for q, nq in zip(srt, srt[1:]):
        if abs(q[2] - nq[1]) < 1e-9:
            sl = lambda u: (u[8] - u[7]) / (u[2] - u[1])
            if abs(sl(q) - sl(nq)) > 2e-3:
                bps.append(q[2])
    def seg(u, v, zb):
        cuts = [u] + [b for b in bps if u + 1e-9 < b < v - 1e-9] + [v]
        return [[a, r4(x), r4(y), p0, p1, zb, zb, r4(zt(x)), r4(zt(y))] for x, y in zip(cuts, cuts[1:])]
    new = []
    if n0 - A > 1e-9:
        new += seg(A, n0, zf)
    new += seg(n0, n1, zh)
    if B - n1 > 1e-9:
        new += seg(n1, B, zf)
    # exact old values at the unchanged ends
    out = h[:aff[0]] + new + h[aff[-1] + 1:]
    return out


def plan_poly_box(q):
    return sbox(min(q[0], q[3]), min(q[1], q[4]), max(q[0], q[3]), max(q[1], q[4]))


def hexa_plan(q):
    a, s0, s1, p0, p1 = q[:5]
    return sbox(s0, p0, s1, p1) if a == 0 else sbox(p0, s0, p1, s1)


def hexa_z(q):
    return min(q[5], q[6]), max(q[7], q[8])


def leaf_rect(o):
    q = o['b'][0]
    return plan_poly_box(q)


def leaf_z(o):
    q = o['b'][0]
    return (o.get('wc5_z0') or q[2]), q[5]


def sweep(o, rect=None, steps=90):
    """union of the leaf rectangle turned 0…90° about the hinge (convex hulls of consecutive steps)."""
    rect = rect or leaf_rect(o)
    hx, hy = o['hinge']
    sg = o.get('swing') or 1
    polys = [affinity.rotate(rect, sg * 90.0 * i / steps, origin=(hx, hy)) for i in range(steps + 1)]
    return unary_union([unary_union([p0, p1]).convex_hull for p0, p1 in zip(polys, polys[1:])])


def arc(o, radius, s_dir):
    """conservative sector: radius = opening width about the hinge, from the closed direction s_dir (unit vector hinge→free edge)."""
    hx, hy = o['hinge']
    sg = o.get('swing') or 1
    a0 = math.atan2(s_dir[1], s_dir[0])
    pts = [(hx, hy)] + [(hx + radius * math.cos(a0 + sg * math.pi / 2 * i / 60), hy + radius * math.sin(a0 + sg * math.pi / 2 * i / 60)) for i in range(61)]
    return Polygon(pts)


def zover(a0, a1, b0, b1):
    return b1 > a0 + 1e-3 and b0 < a1 - 1e-3


def fl_floor(fl):
    return {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}[fl]


def obstacles(S, fl, skip_walls, skip_doors):
    """plan polygons with z ranges of everything a leaf can hit on floor fl."""
    out = []
    for w in S['walls']:
        if w['fl'] != fl or w['id'] in skip_walls:
            continue
        for q in w.get('h') or []:
            z0, z1 = hexa_z(q)
            out.append(('wall', w['ref'], w['id'], hexa_plan(q), z0, z1))
    for lst, cat in (('furniture', 'furn'), ('equipment', 'equip'), ('railings', 'rail'), ('stairs', 'stair')):
        for o in S.get(lst, []):
            if o.get('fl') != fl:
                continue
            for q in o.get('b') or []:
                out.append((cat, o.get('ref'), o['id'], plan_poly_box(q), min(q[2], q[5]), max(q[2], q[5])))
            for c in o.get('c') or []:
                out.append((cat, o.get('ref'), o['id'], Point(c[0], c[1]).buffer(c[4], 16), c[2], c[3]))
            for q in o.get('h') or []:
                z0, z1 = hexa_z(q)
                out.append((cat, o.get('ref'), o['id'], hexa_plan(q), z0, z1))
            p = o.get('p')
            if p and p.get('o'):
                z0 = p['pl'][0]
                out.append((cat, o.get('ref'), o['id'], Polygon(p['o']), z0, z0 + p['t']))
    for o in S.get('columns', []):
        if o.get('fl') == fl:
            for q in o.get('b') or []:
                out.append(('column', o.get('ref'), o['id'], plan_poly_box(q), q[2], q[5]))
    zf = fl_floor(fl)
    for o in S.get('steel', []):
        st, en = o.get('start'), o.get('end')
        if not st or abs(st[0] - en[0]) > 1e-6 or abs(st[1] - en[1]) > 1e-6:
            continue
        z0, z1 = min(st[2], en[2]), max(st[2], en[2])
        if not zover(zf, zf + 2.2, z0, z1):
            continue
        b, hh = o['bh'][0] / 2000.0, o['bh'][1] / 2000.0
        out.append(('steel col', o.get('ref'), o['id'], sbox(st[0] - hh, st[1] - b, st[0] + hh, st[1] + b), z0, z1))
    for o in S.get('doors', []):
        if o.get('fl') != fl or o['id'] in skip_doors or o.get('kind') == 'frame':
            continue
        for q in o.get('b') or []:
            out.append(('leaf', o.get('ref'), o['id'], plan_poly_box(q), q[2], q[5]))
    for o in S.get('mep_dx', []):
        if o.get('fl') != fl or not o.get('b'):
            continue
        for q in o['b']:
            out.append(('M&E', o.get('ref'), o['id'], plan_poly_box(q), min(q[2], q[5]), max(q[2], q[5])))
    return out


def chain(S, w):
    """collinear walls of w (same axis, same thickness band, touching runs) → [c0, c1] + members."""
    ax, (p0, p1) = w['ax'], w['across']
    mem = {w['id']: w}
    lo, hi = w['run']
    grew = True
    while grew:
        grew = False
        for o in S['walls']:
            if o['fl'] != w['fl'] or o['ax'] != ax or o['id'] in mem or o.get('mat') == 'glass':
                continue
            if abs(o['across'][0] - p0) > 0.03 or abs(o['across'][1] - p1) > 0.03:
                continue
            if o['run'][0] <= hi + 0.03 and o['run'][1] >= lo - 0.03:
                mem[o['id']] = o; lo = min(lo, o['run'][0]); hi = max(hi, o['run'][1]); grew = True
    return lo, hi, mem


def stops(S, w, s0, s1):
    """faces along the wall line that limit a jamb: perpendicular walls touching the wall band, columns at the wall, chain ends."""
    a = wall_ax(w)
    p0, p1 = w['across']
    c0, c1, mem = chain(S, w)
    out = [(c0, 'end of wall line %s' % w['ref'], 0), (c1, 'end of wall line %s' % w['ref'], 0)]
    for o in S['walls']:
        if o['fl'] != w['fl'] or o['id'] in mem or o['ax'] == w['ax'] or o.get('mat') == 'glass':
            continue
        q0, q1 = o['across']            # along our s
        r0, r1 = o['run']               # across our p
        if r1 < p0 - 0.012 or r0 > p1 + 0.012:
            continue
        side = '+' if r1 > p1 + 0.012 else '-' if r0 < p0 - 0.012 else '±'
        out.append((q0, '%s face (%s side)' % (o['ref'], side), 1)); out.append((q1, '%s face (%s side)' % (o['ref'], side), 1))
    zf = fl_floor(w['fl'])
    for kind, ref, oid, poly, z0, z1 in obstacles(S, w['fl'], set(), set()):
        if kind not in ('column', 'steel col') or not zover(zf, zf + 2.2, z0, z1):
            continue
        x0, y0, x1, y1 = poly.bounds
        q0, q1, r0, r1 = (x0, x1, y0, y1) if a == 0 else (y0, y1, x0, x1)
        if r1 < p0 - 0.15 or r0 > p1 + 0.15:
            continue
        out.append((q0, 'column %s' % ref, 2)); out.append((q1, 'column %s' % ref, 2))
    for o in mem.values():
        for op in o.get('op') or []:
            if op[4] in ('D', 'W', 'G', 'P') and not (abs(op[0] - s0) < 1e-6 and abs(op[1] - s1) < 1e-6) and o['id'] == w['id']:
                out.append((op[0], 'opening %s' % op[5], 3)); out.append((op[1], 'opening %s' % op[5], 3))
            elif op[4] in ('D', 'W', 'G', 'P') and o['id'] != w['id']:
                out.append((op[0], 'opening %s (%s)' % (op[5], o['ref']), 3)); out.append((op[1], 'opening %s (%s)' % (op[5], o['ref']), 3))
    return out


def stub(st, edge, side):
    """nearest stop face beyond a jamb edge: side −1 = towards smaller s, +1 = larger s → (distance, label)."""
    best = None
    for f, lab, _ in st:
        d = (edge - f) if side < 0 else (f - edge)
        if d >= -0.004 and (best is None or d < best[0]):
            best = (d, lab)
    return best


# ------------------------------------------------------------------ door entries
def by_id(S, lst, oid):
    hit = [o for o in S[lst] if o.get('id') == oid]
    assert len(hit) == 1, (lst, oid)
    return hit[0]


def frame_parts(fr, a):
    """frame boxes → (jamb at s0, jamb at s1, head) indices + opening [s0, s1]."""
    def al(q):
        return (q[0], q[3]) if a == 0 else (q[1], q[4])
    rng = [al(q) for q in fr['b']]
    s0, s1 = min(r[0] for r in rng), max(r[1] for r in rng)
    head = max(range(3), key=lambda i: rng[i][1] - rng[i][0])
    jam = [i for i in range(3) if i != head]
    j0 = min(jam, key=lambda i: rng[i][0]); j1 = max(jam, key=lambda i: rng[i][1])
    return j0, j1, head, s0, s1


def set_al(q, a, u, v):
    q = list(q)
    if a == 0:
        q[0], q[3] = r4(u), r4(v)
    else:
        q[1], q[4] = r4(u), r4(v)
    return q


def door_entry(P, D):
    lf, fr, w = by_id(P, 'doors', D['leaf']), by_id(P, 'doors', D['frame']), by_id(P, 'walls', D['wall'])
    a = wall_ax(w)
    W = STD[D['cls']]
    j0, j1, hd, f0, f1 = frame_parts(fr, a)
    jw0 = (fr['b'][j0][3] - fr['b'][j0][0]) if a == 0 else (fr['b'][j0][4] - fr['b'][j0][1])
    jw1 = (fr['b'][j1][3] - fr['b'][j1][0]) if a == 0 else (fr['b'][j1][4] - fr['b'][j1][1])
    o0, o1 = D.get('wall_open_old') or (f0, f1)
    ops = [op for op in w['op'] if abs(op[0] - o0) < 1e-6 and abs(op[1] - o1) < 1e-6 and op[4] == 'D']
    if len(ops) != 1:
        sys.exit('gen: %s – opening [%s, %s] not found in %s' % (lf['ref'], o0, o1, w['ref']))
    op = ops[0]
    zf, zh = op[2], op[3]
    lq = lf['b'][0]
    l0, l1 = (lq[0], lq[3]) if a == 0 else (lq[1], lq[4])
    hs = lf['hinge'][a]
    hinge_hi = abs(hs - f1) < abs(hs - f0)          # hinge at the s1 edge
    off0, off1 = D.get('leaf_off') or (l0 - f0, f1 - l1)
    if D.get('open'):
        n0, n1 = D['open']
        mode = 'explicit'
    elif hinge_hi:
        n1, n0 = f1, f1 - W; mode = 'hinge kept'
    else:
        n0, n1 = f0, f0 + W; mode = 'hinge kept'
    n0, n1 = r4(n0), r4(n1)
    assert abs((n1 - n0) - W) < 1e-6, (lf['ref'], n0, n1)
    nl0, nl1 = r4(n0 + off0), r4(n1 - off1)
    if hinge_hi:
        nh = r4(nl1 + (hs - l1))
    else:
        nh = r4(nl0 + (hs - l0))
    nb = set_al(lq, a, nl0, nl1)
    hinge = list(lf['hinge']); hinge[a] = nh
    fb = copy.deepcopy(fr['b'])
    fb[j0] = set_al(fb[j0], a, n0, n0 + jw0)
    fb[j1] = set_al(fb[j1], a, n1 - jw1, n1)
    fb[hd] = set_al(fb[hd], a, n0, n1)
    h = resplit(w['h'], o0, o1, n0, n1, zf, zh, w['ref'])
    nop = [list(q) for q in w['op']]
    k = nop.index(op)
    nop[k] = [n0, n1, zf, zh, 'D', op[5]]
    old_w, new_w = f1 - f0, W
    lname_old = lf['name']
    tok = re.search(r'\d{3,4}×2200', lname_old)
    if not tok:
        sys.exit('gen: %s – leaf name %r has no width×2200' % (lf['ref'], lname_old))
    lname = lname_old.replace(tok.group(0), wsz(new_w))
    if tok.group(0) != '%d×2200' % mm(old_w):
        print('note: %s leaf name says %s, opening is %d' % (lf['ref'], tok.group(0), mm(old_w)), file=sys.stderr)
    hk = 'giữ má bản lề' if abs(nh - hs) < 1e-6 else 'bản lề dời %d mm' % abs(mm(nh - hs))
    add = '%s: ô %d → %d (%s %s–%s), %s%s' % (STAMP, mm(old_w), mm(new_w), 'x' if a == 0 else 'y', fnum(n0, 3), fnum(n1, 3), hk,
                                              (' – ' + D['why']) if D.get('why') else '')
    ftxt_old = 'ô cửa đi %s × 2.20 m' % ('%.2f' % old_w)
    ftxt = 'ô cửa đi %s × 2.20 m (chủ nhà 30/11)' % ('%.2f' % new_w)
    if ftxt_old not in (fr.get('info') or ''):
        sys.exit('gen: %s frame info has no %r' % (fr['ref'], ftxt_old))
    E = {'label': '%s %d → %s' % (lf['ref'], mm(old_w), wsz(new_w)),
         'wall': {'id': w['id'], 'ref': w['ref'], 'h_old': w['h'], 'h': h, 'op_old': w['op'], 'op': nop},
         'leaf': {'id': lf['id'], 'ref': lf['ref'], 'b_old': lf['b'], 'b': [nb], 'hinge': hinge, 'name': lname,
                  'txt': [[lname_old, lname]] if lname_old in (lf.get('info') or '') else [], 'add': add},
         'frame': {'id': fr['id'], 'ref': fr['ref'], 'b_old': fr['b'], 'b': fb, 'txt': [[ftxt_old, ftxt]]}}
    info = {'ref': lf['ref'], 'fl': lf['fl'], 'who': D['who'], 'cls': D['cls'], 'wall': w['ref'], 'axis': 'x' if a == 0 else 'y',
            'old': [f0, f1], 'new': [n0, n1], 'hinge_old': lf['hinge'], 'hinge_new': hinge, 'hinge_edge': 's1' if hinge_hi else 's0',
            'mode': mode, 'why': D.get('why', ''), 'leaf_old': [l0, l1], 'leaf_new': [nl0, nl1], 'wall_obj': w,
            'free_edge_old': f0 if hinge_hi else f1, 'free_edge_new': n0 if hinge_hi else n1, 'op_old': [o0, o1], 'zf': zf}
    return E, info


def t207_entry(P):
    """D-T2-07: T2-W12c rebuilt y −8,00…−6,80 with the 920 opening centred; frames merged; leaf + hinge."""
    w = by_id(P, 'walls', T207['wall'])
    lf, fr, fa = by_id(P, 'doors', 176), by_id(P, 'doors', 204), by_id(P, 'doors', T207['frame_b'])
    stub_w = by_id(P, 'walls', T207['stub'])
    assert w['ref'] == 'T2-W12c' and fr['ref'] == 'D-T2-07b' and fa['ref'] == 'D-T2-07a' and stub_w['ref'] == 'T2-W12b'
    r0, r1 = T207['run']
    n0, n1 = T207['open']
    a, p0, p1 = 1, w['across'][0], w['across'][1]
    zf, zh, zt = 3.6, 5.8, w['h'][0][7]
    h = [[a, r0, n0, p0, p1, zf, zf, zt, zt], [a, n0, n1, p0, p1, zh, zh, zt, zt], [a, n1, r1, p0, p1, zf, zf, zt, zt]]
    op = [[n0, n1, zf, zh, 'D', 'D-T2-07']]
    lq = lf['b'][0]
    # old opening −7,65…−6,80 (07b + 07a), leaf inside the outer jambs (40 mm), hinge on the −y jamb (bedroom corner side)
    f0, f1 = fr['b'][0][1], fa['b'][1][4]
    off0, off1 = lq[1] - f0, f1 - lq[4]
    nb = [lq[0], r4(n0 + off0), lq[2], lq[3], r4(n1 - off1), lq[5]]
    hinge = [lf['hinge'][0], r4(n0 + off0)]
    fb = [[fr['b'][0][0], n0, fr['b'][0][2], fr['b'][0][3], r4(n0 + 0.04), fr['b'][0][5]],
          [fr['b'][1][0], r4(n1 - 0.04), fr['b'][1][2], fr['b'][1][3], n1, fr['b'][1][5]],
          [fr['b'][2][0], n0, fr['b'][2][2], fr['b'][2][3], n1, fr['b'][2][5]]]
    add = ('%s + 13:28Z "cửa Dt2-07b sẽ = cửa pn3" / 13:29Z "phá tường cũ như thế nào để xây dựng tiện lợi": phá bỏ mẩu tường cũ T2-W12b, '
           'xây 1 tường ALC T2-W12c y −8,00…−6,80 (1 200), ô 920 ở giữa y −7,86…−6,94 (má 140 / 140 tính từ góc T2-W14b y −8,00 và đầu tường '
           'cũ T2-W12a; phía PN B mặt T2-W14b ở y −7,90 → má trong phòng 40 mm); bản lề giữ phía góc PN B (−y), dời 210 mm' % STAMP)
    E = {'label': 'D-T2-07 850 → 920×2200 (T2-W12b phá, T2-W12c 1 200)',
         'wall': {'id': w['id'], 'ref': w['ref'], 'h_old': w['h'], 'h': h, 'op_old': w['op'], 'op': op, 'run_old': w['run'], 'run': [r0, r1],
                  'txt': [['y −7,25..−7,95 (nối dài)', 'y −6,80..−8,00 (thay mẩu tường cũ T2-W12b, 30/11)'], ['dài 0.70 m', 'dài 1.20 m']],
                  'name_txt': [['y −7,25..−7,95 (nối dài)', 'y −6,80..−8,00 (thay mẩu tường cũ T2-W12b, 30/11)']],
                  'add': '30/11 chủ nhà: phá mẩu tường gạch cũ T2-W12b, xây liền ALC 1 200 từ góc T2-W14b tới đầu tường cũ T2-W12a, '
                         'cửa D-T2-07 920×2200 ở giữa (y −7,86…−6,94)'},
         'leaf': {'id': lf['id'], 'ref': lf['ref'], 'b_old': lf['b'], 'b': [nb], 'hinge': hinge, 'name': 'T2-07 920×2200',
                  'txt': [['T2-07 850×2200', 'T2-07 920×2200'], ['mới (đục tường P.THỜ cũ + vách mới)', 'mới (tường ALC mới T2-W12c thay mẩu tường P.THỜ cũ)']],
                  'add': add},
         'frame': {'id': fr['id'], 'ref': fr['ref'], 'b_old': fr['b'], 'b': fb,
                   'txt': [['ô cửa đi 0.40 × 2.20 m', 'ô cửa đi 0.92 × 2.20 m (chủ nhà 30/11 – gộp khuôn D-T2-07a/b)']],
                   'set_old': {'name': 'D-T2-07b – khuôn'}, 'set': {'ref': 'D-T2-07', 'name': 'D-T2-07 – khuôn'}}}
    info = {'ref': 'D-T2-07', 'fl': 'T2', 'who': 'cửa PN căn B', 'cls': 'room', 'wall': 'T2-W12c', 'axis': 'y', 'old': [f0, f1], 'new': [n0, n1],
            'hinge_old': lf['hinge'], 'hinge_new': hinge, 'hinge_edge': 's0', 'mode': 'explicit (T2-W12b phá, ô ở giữa tường 1 200)',
            'why': 'đề xuất đã gửi chủ nhà 13:29Z', 'leaf_old': [lq[1], lq[4]], 'leaf_new': [nb[1], nb[4]],
            'free_edge_old': f1, 'free_edge_new': n1, 'op_old': [f0, f1], 'zf': zf}
    return E, info


def demo_and_threshold(P, info, E):
    """WC5 threshold in a resized WC opening + demolition box of a cut opening → edit_objects entries."""
    out = []
    w = by_id(P, 'walls', E['wall']['id'])
    a = wall_ax(w)
    p0, p1 = w['across']
    o0, o1 = info['op_old']
    n0, n1 = info['new']
    for lst in ('wc_tiles', 'demolition'):
        for o in P.get(lst, []):
            if o.get('fl') != info['fl'] or not o.get('b') or (lst == 'wc_tiles' and o.get('kind') != 'threshold'):
                continue
            q = o['b'][0]
            s, t = ((q[0], q[3]), (q[1], q[4])) if a == 0 else ((q[1], q[4]), (q[0], q[3]))
            if t[0] < p0 - 0.02 or t[1] > p1 + 0.02:
                continue
            if abs(s[0] - o0) > 0.031 or abs(s[1] - o1) > 0.031:
                continue
            if lst == 'wc_tiles':
                nb = set_al(q, a, n0, n1)
                out.append({'list': lst, 'id': o['id'], 'ref': o['ref'], 'b_old': o['b'], 'b': [nb],
                            'label': 'ngạch theo ô %d' % mm(n1 - n0)})
            else:
                nb = set_al(q, a, n0, n1)
                out.append({'list': lst, 'id': o['id'], 'ref': o['ref'], 'b_old': o['b'], 'b': [nb],
                            'add': '%s: ô cắt %s %s–%s (%d mm)' % (STAMP, 'x' if a == 0 else 'y', fnum(n0, 3), fnum(n1, 3), mm(n1 - n0)),
                            'label': 'ô cắt %d' % mm(n1 - n0)})
    return out


def follow_edits(P, D, inf, E):
    """latch-side M&E points / boxes, furniture ends and the K-DIEN group that must follow a resized opening → edit_objects."""
    out = []
    if not (D.get('follow') or D.get('furn') or D.get('kdien')):
        return out
    w = by_id(P, 'walls', E['wall']['id'])
    a = wall_ax(w)
    ref = E['leaf']['ref']
    fo, fn = inf['free_edge_old'], inf['free_edge_new']
    dlt = r4(fn - fo)
    side = -1 if inf['hinge_edge'] == 's1' else 1          # the latch-side objects lie beyond the free edge on this side
    axn = 'x' if a == 0 else 'y'
    for F in D.get('follow') or []:
        o = by_id(P, 'mep_dx', F['id'])
        q0 = o['b'][0]
        s0, s1 = (q0[0], q0[3]) if a == 0 else (q0[1], q0[4])
        if F.get('to') == 'stub':
            st = stops(P, w, *inf['old'])
            d, lab = stub(st, fn, side)
            face = fn + side * d
            c = (face + fn) / 2.0
            sh = r4(c - (s0 + s1) / 2.0)
            why = 'đặt giữa má %d mm phía chốt (mép ô %s %s → mặt %s)' % (mm(d), axn, fnum(fn, 3), lab.split(' face')[0])
        else:
            if dlt * side <= 0:
                sys.exit('gen: %s follow %s – the free edge does not move towards it' % (ref, o['ref']))
            sh = dlt
            gap = (s0 - fo) if side > 0 else (fo - s1)
            why = 'dời %+d mm theo mép tự do ô cửa (%s %s → %s), giữ khe %d mm tới mép ô' % (mm(sh), axn, fnum(fo, 3), fnum(fn, 3), mm(gap))
        nb = [set_al(q, a, (q[0] if a == 0 else q[1]) + sh, (q[3] if a == 0 else q[4]) + sh) for q in o['b']]
        out.append({'list': 'mep_dx', 'id': o['id'], 'ref': o['ref'], 'b_old': o['b'], 'b': nb,
                    'add': '%s: cửa %s %s – %s' % (STAMP, ref, wsz(inf['new'][1] - inf['new'][0]), why),
                    'label': 'theo %s %+d mm' % (ref, mm(sh))})
    for F in D.get('furn') or []:
        o = by_id(P, 'furniture', F['id'])
        assert o['ref'] == F['ref'], (o['ref'], F)
        q = list(o['b'][0])
        k = {'x0': 0, 'y0': 1, 'x1': 3, 'y1': 4}[F['end']]
        if F.get('swing_end'):
            lq = E['leaf']['b'][0]
            lf = by_id(P, 'doors', E['leaf']['id'])
            opn = affinity.rotate(plan_poly_box(lq), (lf.get('swing') or 1) * 90.0, origin=tuple(E['leaf']['hinge']))
            bx = opn.bounds                                   # minx, miny, maxx, maxy
            v = {'x1': bx[0] - F['gap'], 'y1': bx[1] - F['gap'], 'x0': bx[2] + F['gap'], 'y0': bx[3] + F['gap']}[F['end']]
            what = 'đầu tủ cách cánh %d mở 90° %d mm' % (mm(inf['new'][1] - inf['new'][0]), mm(F['gap']))
        else:
            n0, n1 = inf['new']
            v = (n0 - F['gap']) if F['end'] in ('x1', 'y1') else (n1 + F['gap'])
            what = 'đầu cách mép ô cửa %d mm' % mm(F['gap'])
        old_v = q[k]
        q[k] = r4(v)
        L_old = (o['b'][0][3] - o['b'][0][0]) if F['end'][0] == 'x' else (o['b'][0][4] - o['b'][0][1])
        L_new = (q[3] - q[0]) if F['end'][0] == 'x' else (q[4] - q[1])
        e = {'list': 'furniture', 'id': o['id'], 'ref': o['ref'], 'b_old': o['b'], 'b': [q],
             'add': '%s: cửa %s %d → %s – %s %s → %s (dài %s → %s, %s)' % (
                 STAMP, ref, mm(inf['old'][1] - inf['old'][0]), wsz(inf['new'][1] - inf['new'][0]), F['end'][0], fnum(old_v, 3),
                 fnum(v, 3), fnum(L_old), fnum(L_new), what),
             'label': 'rút %d mm cho cửa %s' % (mm(L_old - L_new), ref)}
        if o['id'] == 706:        # TV shelf D: text + TV centred on the shelf (viewer: width min(1,23; 0,85 × W))
            tw = min(1.23, 0.85 * L_new)
            c = (q[0] + q[3]) / 2.0
            e['txt'] = [['kệ TV thấp 1,35×0,32 (rút từ 1,50 – chủ nhà 09/11, cửa D mở vào) + TV treo căn giữa kệ (≈ x 5,66–6,89)',
                         'kệ TV thấp %s×0,32 (rút từ 1,50 – chủ nhà 09/11, cửa D mở vào; 30/11 rút thêm %d vì cửa cu_3 920) + TV treo căn '
                         'giữa kệ (≈ x %s–%s)' % (fnum(L_new), mm(L_old - L_new), fnum(c - tw / 2), fnum(c + tw / 2))]]
        elif o['id'] == 717:
            e['txt'] = [['tủ áo lùa 2,30 × 0,55', 'tủ áo lùa %s × 0,55' % fnum(L_new)],
                        ['y -0.15 → -2.45', 'y -0.15 → %s' % ('%.2f' % q[1])]]
        elif o['id'] == 743:
            e['txt'] = [['tủ áo cửa lùa 1,65 × 0,60', 'tủ áo cửa lùa %s × 0,60' % fnum(L_new)],
                        ['y -9.85 → -8.2 (đầu tủ cách cánh cửa mở 90° 5 cm)',
                         'y -9.85 → %s (đầu tủ cách cánh cửa 920 mở 90° 5 cm)' % ('%.2f' % q[4])]]
        out.append(e)
    if D.get('kdien'):
        K = KDIEN
        assert a == 0, 'K-DIEN shift is along x'
        def mv(x, y):
            return (r4(x + dlt), y) if abs(x - K['x']) < 1e-6 and any(abs(y - yy) < 1e-6 for yy in K['ys']) else (x, y)
        note = ('%s: cửa T3-15 840 → 920 – hộp K-DIEN cũ (cách bản lề 0,98 tính cho cánh 840, góc gần nhất 0,88) nằm trong vùng quét '
                'cánh 920 → hộp + ống đứng + các điểm cáp tại ống dời x %s → %s (%+d mm, góc gần nhất cách bản lề 0,955 > 0,92; vẫn trong '
                'dải sê nô cũ x 6,80–8,10)' % (STAMP, fnum(K['x']), fnum(K['x'] + dlt), mm(dlt)))
        o = by_id(P, 'mep_dx', K['box'])
        nb = [set_al(q, 0, q[0] + dlt, q[3] + dlt) for q in o['b']]
        out.append({'list': 'mep_dx', 'id': o['id'], 'ref': o['ref'], 'b_old': o['b'], 'b': nb, 'add': note,
                    'label': 'K-DIEN theo cửa T3-15 %+d mm' % mm(dlt)})
        o = by_id(P, 'mep_dx', K['riser'])
        nc = [[*mv(c[0], c[1]), *c[2:]] for c in o['c']]
        assert nc != o['c']
        out.append({'list': 'mep_dx', 'id': o['id'], 'ref': o['ref'], 'set_old': {'c': o['c']}, 'set': {'c': nc}, 'add': note,
                    'label': 'ống đứng K-DIEN %+d mm' % mm(dlt)})
        for pid in K['pipes']:
            o = by_id(P, 'mep_dx', pid)
            ns = [[*mv(s[0], s[1]), s[2], *mv(s[3], s[4]), *s[5:]] for s in o['seg']]
            assert ns != o['seg'], pid
            out.append({'list': 'mep_dx', 'id': o['id'], 'ref': o['ref'], 'set_old': {'seg': o['seg']}, 'set': {'seg': ns}, 'add': note,
                        'label': 'cáp tới K-DIEN %+d mm' % mm(dlt)})
    return out


# ------------------------------------------------------------------ checks
def check(Q, infos):
    rep = []
    leaves = {o['id']: o for o in Q['doors'] if o.get('kind') != 'frame' and o.get('hinge')}
    sweeps = {i: sweep(o) for i, o in leaves.items()}
    for inf in infos:
        lf = [o for o in Q['doors'] if o.get('ref') == inf['ref'] and o.get('kind') != 'frame'][0]
        w = [o for o in Q['walls'] if o['ref'] == inf['wall']][0]
        a = wall_ax(w)
        n0, n1 = inf['new']
        st = stops(Q, w, n0, n1)
        hi = inf['hinge_edge'] == 's1'
        free = stub(st, n0, -1) if hi else stub(st, n1, +1)
        hng = stub(st, n1, +1) if hi else stub(st, n0, -1)
        sw = sweep(lf)
        # conservative arc: radius = opening width about the hinge, from the hinge towards the free edge
        hx, hy = lf['hinge']
        dvec = [0.0, 0.0]; dvec[a] = -1.0 if hi else 1.0
        ar = arc(lf, n1 - n0, dvec)
        z0, z1 = leaf_z(lf)
        _, _, mem = chain(Q, w)
        obs = obstacles(Q, inf['fl'], set(mem), {lf['id']} | {o['id'] for o in Q['doors'] if o.get('kind') == 'frame'})
        hits, near_ = [], []
        for kind, ref, oid, poly, oz0, oz1 in obs:
            if not zover(z0, z1, oz0, oz1):
                continue
            d = sw.distance(poly)
            da = ar.distance(poly)
            if d < 1e-4:
                ia = sw.intersection(poly).area
                if ia > 1e-6:
                    hits.append({'kind': kind, 'ref': ref, 'id': oid, 'area_cm2': round(ia * 1e4, 1)})
                    continue
            if d < 0.05 or (da < 0.005 and kind in ('furn', 'wall', 'column', 'steel col', 'leaf', 'equip')):
                near_.append({'kind': kind, 'ref': ref, 'id': oid, 'gap_mm': mm(d), 'arc_gap_mm': mm(da)})
        # other doors' sweeps
        sw_hits = []
        for i, s2 in sweeps.items():
            o2 = leaves[i]
            if i == lf['id'] or o2['fl'] != inf['fl']:
                continue
            ia = sw.intersection(s2).area
            if ia > 1e-6:
                sw_hits.append({'ref': o2['ref'], 'id': i, 'area_cm2': round(ia * 1e4, 1)})
            elif sw.distance(s2) < 0.05:
                sw_hits.append({'ref': o2['ref'], 'id': i, 'gap_mm': mm(sw.distance(s2))})
        # M&E points / boxes in the new opening
        p0, p1 = w['across']
        me = []
        for o in Q.get('mep_dx', []):
            if o.get('fl') != inf['fl'] or not o.get('b'):
                continue
            for q in o['b']:
                s, t = ((q[0], q[3]), (q[1], q[4])) if a == 0 else ((q[1], q[4]), (q[0], q[3]))
                if t[1] < p0 - 0.06 or t[0] > p1 + 0.06 or not zover(inf['zf'], inf['zf'] + 2.2, min(q[2], q[5]), max(q[2], q[5])):
                    continue
                if s[1] > n0 - 0.03 and s[0] < n1 + 0.03:
                    me.append({'ref': o.get('ref'), 'id': o['id'], 'name': (o.get('name') or '')[:70], 's': [r4(s[0]), r4(s[1])]})
        r = {k: v for k, v in inf.items() if k != 'wall_obj'}
        r.update({'free_stub_mm': mm(free[0]) if free else None, 'free_stop': free[1] if free else None,
                  'hinge_stub_mm': mm(hng[0]) if hng else None, 'hinge_stop': hng[1] if hng else None,
                  'leaf_len_mm': mm(inf['leaf_new'][1] - inf['leaf_new'][0]), 'hits': hits, 'near': sorted(near_, key=lambda x: x['gap_mm']),
                  'sweep_overlaps': sw_hits, 'me_in_opening': me})
        rep.append(r)
    return rep


def stubs_before(P, infos):
    out = {}
    for inf in infos:
        w = [o for o in P['walls'] if o['ref'] == inf['wall']] or [None]
        w = w[0]
        if w is None:
            continue
        f0, f1 = inf['old']
        st = stops(P, w, f0, f1)
        hi = inf['hinge_edge'] == 's1'
        fr = stub(st, f0, -1) if hi else stub(st, f1, +1)
        hg = stub(st, f1, +1) if hi else stub(st, f0, -1)
        out[inf['ref']] = (mm(fr[0]) if fr else None, fr[1] if fr else None, mm(hg[0]) if hg else None, hg[1] if hg else None)
    return out


def main():
    write = '--write' in sys.argv
    jout = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    live = json.load(open(LIVE, encoding='utf-8'))
    P = copy.deepcopy(live)
    strip(P)
    C = json.load(open(CFG, encoding='utf-8'))
    keep = [d for d in C['doors'] if d['leaf']['ref'] in ('D-PN3', 'D-T2-11')]
    entries, infos, edits = [], [], []
    for D in DOORS:
        if D.get('special') == 'T2-07':
            E, inf = t207_entry(P)
        else:
            E, inf = door_entry(P, D)
        if D['leaf'] == 173:      # D-T2-03: the frame moves from the dropped infill T2-W07b-B into the old wall T2-W07b
            E['frame']['set_old'] = {'wall': 'T2-W07b-B'}
            E['frame']['set'] = {'wall': 'T2-W07b'}
            E['frame']['txt'].append(['tường T2-W07b-B', 'tường T2-W07b (giữa ô Đn1 cũ 940, chèn vữa 10 mm mỗi bên)'])
            E['wall']['add'] = ('30/11 chủ nhà chuẩn cửa đi 920: cửa T2-03 920 đặt giữa ô Đn1 cũ 940 (x 2,87–3,79), bỏ xây bù T2-W07b-B, '
                                'chèn vữa 10 mm mỗi bên')
            E['leaf']['txt'].append(['mới (lắp vào ô Đn1 cũ thu hẹp 940→800)', 'mới (lắp giữa ô Đn1 cũ 940, chèn vữa 10 mm mỗi bên)'])
        if D['leaf'] == 182:      # cu_0: old text about the 920 gap
            E['leaf']['txt'].append(['cửa mới 800 hoặc cắt hẹp cửa cũ (cửa gỗ óc chó 900 tận dụng không lọt khe 920 giữa cột C11 và vách T3-W26)',
                                     'cửa mới 920 lấp kín khe giữa cột C11 và vách T3-W26 (chủ nhà 30/11)'])
        entries.append(E); infos.append(inf)
        edits += demo_and_threshold(P, inf, E)
        edits += follow_edits(P, D, inf, E)
    # D-T2-07: demolition of the whole old stub (incl. its lintel)
    dm = by_id(P, 'demolition', T207['demo'])
    assert dm['ref'] == 'T2-W12b-D'
    q = dm['b'][0]
    edits.append({'list': 'demolition', 'id': dm['id'], 'ref': dm['ref'], 'b_old': dm['b'], 'b': [[q[0], q[1], q[2], q[3], q[4], 7.1]],
                  'name': 'Phá bỏ mẩu tường P.THỜ cũ T2-W12b y −7,25…−6,80 (cả lanh tô) – xây lại ALC T2-W12c, cửa PN B D-T2-07 920',
                  'txt': [['Đục mở cửa PN B trong tường P.THỜ cũ', 'Phá bỏ mẩu tường P.THỜ cũ T2-W12b y −7,25…−6,80 (cả lanh tô) – xây lại ALC T2-W12c, cửa PN B D-T2-07 920']],
                  'add': '30/11 chủ nhà 13:29Z "phá tường cũ như thế nào để xây dựng tiện lợi" → phá hết mẩu 450 (tới đáy sàn +7,10) thay vì đục',
                  'label': 'phá cả mẩu tường (tới +7,10)'})
    C2 = copy.deepcopy(C)
    C2['source'] = C['source'].split(' · 13:42Z')[0] + (' · 13:42Z "tầng sửa luôn các phòng tầng 3 với. công thức cửa đi 920 - cửa vệ sinh 710" '
                                                       '(chuẩn: cửa phòng / cửa vào căn 920×2200, cửa WC 710×2200 – ô cửa) · 13:28Z "cửa Dt2-07b sẽ = cửa pn3" '
                                                       '+ 13:29Z "phá tường cũ như thế nào để xây dựng tiện lợi" (T2-W12b phá, T2-W12c 1 200, cửa 920 ở giữa)')
    C2['door_standard'] = {'room': 920, 'wc': 710, 'h': 2200, 'source': '30/11 13:42Z', 'generator': '3d/work/p3011/gen_doors3011.py',
                           'kept': 'D-T2-05 (cửa vào B – tường + cửa có sẵn), D-VP-* (cửa kính văn phòng), T1: D-PN1, D-PN2, D-WC2 (ô cũ), D3, D2, D-CHÍNH; '
                                   'T3-06 = ô bếp E không cánh'}
    C2['doors'] = keep + entries
    C2['remove_walls'] = [r for r in C['remove_walls'] if r['ref'] not in ('T2-W12b', 'T2-W07b-B')] + REMOVE_WALLS
    C2['remove_doors'] = REMOVE_DOORS
    # 30/11 independent check: switches outside the office WC (D-T2-11 already in the config, so the latch-side pass missed them)
    _sw_add = '30/11 chủ nhà "DT2-11 710x2200": ô cửa WC VP nới tới y −8,21 → công tắc dời −60 mm (giữ khe 30 mm tới mép cửa)'
    for _id, _ref, _bo, _bn, _lab in (
            (2256, 'dx-dien-256', [[8.14, -8.26, 4.81, 8.16, -8.18, 4.89]], [[8.14, -8.32, 4.81, 8.16, -8.24, 4.89]], 'công tắc WC VP dời'),
            (2257, 'dx-dien-257', [[8.14, -8.26, 4.99, 8.16, -8.18, 5.11]], [[8.14, -8.32, 4.99, 8.16, -8.24, 5.11]], 'công tắc bình NL WC VP dời')):
        if not any(e.get('id') == _id for e in edits):
            edits.append({'list': 'mep_dx', 'id': _id, 'ref': _ref, 'b_old': _bo, 'b': _bn, 'add': _sw_add, 'label': _lab})
    C2['edit_objects'] = edits
    Q = copy.deepcopy(P)
    m = patch(Q, C2)                      # validates every *_old value
    Q['meta']['walls3011'] = m
    before = stubs_before(P, infos)
    rep = check(Q, infos)
    for r in rep:
        b = before.get(r['ref'])
        r['stubs_before'] = b
    if jout:
        json.dump(rep, open(jout, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for r in rep:
        print('%-8s %s %-22s %s %s→%s  %d→%d mm  [%s %s–%s] → [%s–%s]  hinge %s → %s (%s)' % (
            r['ref'], r['fl'], r['who'], r['wall'], mm(r['old'][1] - r['old'][0]), mm(r['new'][1] - r['new'][0]), mm(r['old'][1] - r['old'][0]),
            mm(r['new'][1] - r['new'][0]), r['axis'], fnum(r['old'][0], 3), fnum(r['old'][1], 3), fnum(r['new'][0], 3), fnum(r['new'][1], 3),
            r['hinge_old'], r['hinge_new'], r['mode']))
        print('         stubs before: free %s (%s) hinge %s (%s)' % r['stubs_before'] if r['stubs_before'] else '')
        print('         stubs after : free %s mm (%s) · hinge %s mm (%s) · leaf %d mm' % (r['free_stub_mm'], r['free_stop'], r['hinge_stub_mm'], r['hinge_stop'], r['leaf_len_mm']))
        if r['hits']:
            print('         HITS:', r['hits'])
        if r['near']:
            print('         near (<50 mm, model leaf / arc r=opening):', [(n['kind'], n['ref'], n['id'], n['gap_mm'], n['arc_gap_mm']) for n in r['near']])
        if r['sweep_overlaps']:
            print('         sweep vs other leaves:', r['sweep_overlaps'])
        if r['me_in_opening']:
            print('         M&E in/at opening:', r['me_in_opening'])
    print('edit_objects:', [(e['list'], e['ref'], e['label']) for e in edits])
    print('log:', '; '.join(m['log']))
    if write:
        with open(CFG + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(C2, f, ensure_ascii=False, indent=1)
            f.write('\n')
        os.replace(CFG + '.tmp', CFG)
        print('wrote', CFG)


if __name__ == '__main__':
    main()
