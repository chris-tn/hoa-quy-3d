#!/usr/bin/env python3
"""dx_rv_dry_check.py - ADVERSARIAL reviewer check for the dry proposals (mep/new_dien.json, mep/new_dh.json).

Read-only: site/scene.json, mep/new_{dien,dh,cap,thoat,concept}.json, 2023 mep/{dien,cap,thoat,dh}.json.
Prints a findings report (and returns it as a dict when imported: run_checks()).

Checks
 1. geometry of every dien/dh pipe/riser: RC columns/beams, steel (incl. bracing), stair flights/posts,
    door/window openings, tall furniture, equipment; slab and roof crossings must sit on a declared hole.
 2. points/boxes: room of its floor (or on a wall face of it), z inside floor..ceiling, door swing, tall furniture.
 3. cross-system clashes: dien/dh vs new_cap / new_thoat pipes (3-D segment distance), dien vs dh.
 4. boards / rack under water or drain pipes; any water/drain pipe inside the server room (owner 08/09).
 5. connectivity: connects_to ids exist; pipe end points meet the item they claim (≤ 0.15 m); 2023 ids.
 6. coverage: furniture of T2/T3 → serving dien / dh items.
 7. consistency dien ↔ dh: AC indoor positions, isolators, roof holes, AC circuits.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dx_dien_geom import (S, MEP, roof_under, roof_top, pip, obstacles, openings, door_swings,   # noqa: E402
                          in_swing, steel_members, steel_hit, mount_surfaces, inside_box)

J = lambda n: json.load(open(os.path.join(MEP, n), encoding='utf-8'))   # noqa: E731

FLZ = {'SITE': (-1.5, 3.0), 'T1': (-0.6, 3.6), 'T2': (3.6, 7.2), 'T3': (7.2, 11.4), 'MAI': (10.7, 13.5)}
TALL = ('wardrobe', 'fridge', 'upper_cabinet', 'shelf', 'shoe_cabinet')


# ------------------------------------------------------------------ geometry helpers
def seg_seg(p1, q1, p2, q2):
    """minimum distance between 3-D segments p1q1 and p2q2"""
    d1 = [q1[i] - p1[i] for i in range(3)]
    d2 = [q2[i] - p2[i] for i in range(3)]
    r = [p1[i] - p2[i] for i in range(3)]
    a = sum(v * v for v in d1)
    e = sum(v * v for v in d2)
    f = sum(d2[i] * r[i] for i in range(3))
    if a < 1e-12 and e < 1e-12:
        return math.dist(p1, p2), p1
    if a < 1e-12:
        s, t = 0.0, max(0.0, min(1.0, f / e))
    else:
        c = sum(d1[i] * r[i] for i in range(3))
        if e < 1e-12:
            t, s = 0.0, max(0.0, min(1.0, -c / a))
        else:
            b = sum(d1[i] * d2[i] for i in range(3))
            den = a * e - b * b
            s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, max(0.0, min(1.0, -c / a))
            elif t > 1:
                t, s = 1.0, max(0.0, min(1.0, (b - c) / a))
    c1 = [p1[i] + d1[i] * s for i in range(3)]
    c2 = [p2[i] + d2[i] * t for i in range(3)]
    return math.dist(c1, c2), c1


def pt_seg(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    L2 = sum(v * v for v in ab)
    if L2 < 1e-12:
        return math.dist(p, a)
    t = max(0.0, min(1.0, sum((p[i] - a[i]) * ab[i] for i in range(3)) / L2))
    return math.dist(p, [a[i] + t * ab[i] for i in range(3)])


def samples(pts, step=0.02):
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        n = max(1, int(L / step))
        for k in range(n + 1):
            t = k / n
            yield i, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))


def poly_edge_dist(pt, poly):
    best = 9e9
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        best = min(best, pt_seg((pt[0], pt[1], 0), (a[0], a[1], 0), (b[0], b[1], 0)))
    return best


def rooms_of(fl):
    return [r for r in S['rooms'] if r['fl'] == fl]


def room_hit(fl, p, tol=0.0):
    for r in rooms_of(fl):
        if pip(p, r['poly']):
            return r, 0.0
    best = (None, 9e9)
    for r in rooms_of(fl):
        d = poly_edge_dist(p, r['poly'])
        if d < best[1]:
            best = (r, d)
    return best if best[1] <= tol else (None, best[1])


def ceiling(fl, x, y):
    if fl == 'T2':
        return 7.10
    if fl == 'T3':
        return roof_under(x)
    if fl == 'T1':
        return 3.50
    return 99.0


# ------------------------------------------------------------------ static obstacle sets
OBS = obstacles()                       # (kind, ref, box)
OPN = openings()                        # (kind, ref, box, fl)
SWG = door_swings()
STM = steel_members()
BRACES = [m for m in S['steel'] if m.get('role') == 'bracing']
STAIR_PS = []
for st in S['stairs']:
    for pr in st.get('ps', []) or []:
        a = pr['pl'][0]
        STAIR_PS.append((st['ref'], pr['o'], a, a + pr['t']))
    for b in st.get('b', []) or []:
        if not st['ref'].startswith('TH'):
            OBS.append(('thang', st['ref'], tuple(b)))
FURN_TALL = []
for f in S['furniture']:
    if f.get('type') in TALL and f.get('b'):
        FURN_TALL.append((f['ref'], f['type'], tuple(f['b'][0])))
EQUIP = []
SKIP_EQ = ('GD-CN',)          # coarse rack box: conduits/pipes are clipped to it
for e in S['equipment']:
    if e['ref'] in SKIP_EQ:
        continue
    for b in e.get('b', []) or []:
        EQUIP.append((e['ref'], tuple(b)))
TANK = [(e['ref'], c) for e in S['equipment'] for c in (e.get('c') or [])]


def roof_hit(p, r):
    x, y, z = p
    if not (-0.2 <= x <= 16.3 and -10.05 <= y <= 0.05):
        return False
    return roof_under(x) - r < z < roof_top(x) + r


def slab_hit(p, r):
    """returns slab name when p is inside a structural slab (T2 +3,50…3,60; T3 +7,10…7,20)"""
    x, y, z = p
    for sl in S['slabs']:
        pr = sl.get('p')
        if not pr:
            continue
        a, t = pr['pl'][0], pr['t']
        if a - r < z < a + t + r and pip((x, y), pr['o']) and not any(pip((x, y), h) for h in pr['i']):
            return sl['ref']
    return None


# ------------------------------------------------------------------ load proposals
D = J('new_dien.json')
H = J('new_dh.json')
CP = J('new_cap.json')
TH = J('new_thoat.json')
OLD = {}
for n in ('dien', 'cap', 'thoat', 'dh'):
    for it in J(n + '.json')['items']:
        OLD[it['id']] = it
ALL = {}
for src in (D, H, CP, TH):
    for it in src['items']:
        ALL[it['id']] = it

# declared penetrations (xy, z, kind, id)
HOLES = []
for it in D['items'] + H['items'] + CP['items'] + TH['items']:
    t = it['type']
    if t in ('lo_xuyen_san', 'lo_xuyen_mai', 'lo_khoan_san') or (it['kind'] == 'riser' and it in D['items']) \
            or (it['kind'] == 'riser' and it['type'] == 'ong_dan_ga'):
        p = it['pts'][0]
        HOLES.append(((p[0], p[1]), it['id'], (it.get('d_mm') or 50) / 1000.0))
for rp in J('new_concept.json')['roof_penetrations']:
    HOLES.append(((rp['xy'][0], rp['xy'][1]), 'concept:' + rp['id'], 0.11))


def near_hole(p, tol=0.12):
    best = None
    for (xy, hid, d) in HOLES:
        dd = math.hypot(p[0] - xy[0], p[1] - xy[1])
        if dd <= tol + d / 2 and (best is None or dd < best[1]):
            best = (hid, dd)
    return best


def radius(it):
    d = it.get('d_mm') or 20
    if it['type'] == 'ong_dan_ga':
        d = 2 * (d + 26) + 10          # pair with 13 mm insulation each, side by side
    elif it['type'] == 'ong_nuoc_ngung':
        d = d + 18                     # 9 mm foam
    elif it['type'] == 'mang_cap':
        d = 100
    return d / 2000.0


# ------------------------------------------------------------------ checks
def check_routes(items, tag):
    out = []
    for it in items:
        if it['kind'] not in ('pipe', 'riser') or len(it['pts']) < 2:
            continue
        r = radius(it)
        hits = {}
        for si, p in samples(it['pts']):
            for kind, ref, b in OBS:
                if inside_box(p, b, r - 0.005):
                    hits.setdefault(kind + ' ' + ref, p)
            for kind, ref, b, fl in OPN:
                if inside_box(p, b, r - 0.01):
                    hits.setdefault(kind + ' ' + ref, p)
            for tg in steel_hit(p, r - 0.005, STM):
                hits.setdefault('thép ' + tg, p)
            for m in BRACES:
                if pt_seg(p, m['start'], m['end']) < r + 0.012:
                    hits.setdefault('giằng ' + m['tag'], p)
            for ref, o, z0, z1 in STAIR_PS:
                if z0 - r < p[2] < z1 + 0.05 + r and pip(p, o):
                    hits.setdefault('bậc thang ' + ref, p)
            for ref, ty, b in FURN_TALL:
                if inside_box(p, b, r - 0.01):
                    hits.setdefault('nội thất ' + ref, p)
            for ref, b in EQUIP:
                if inside_box(p, b, r - 0.005):
                    hits.setdefault('thiết bị ' + ref, p)
            for ref, (cx, cy, z0, z1, rr) in TANK:
                if z0 - r < p[2] < z1 + r and math.hypot(p[0] - cx, p[1] - cy) < rr + r:
                    hits.setdefault('bồn ' + ref, p)
            if roof_hit(p, r):
                h = near_hole(p, 0.15)
                if not h:
                    hits.setdefault('MÁI (không có lỗ khai báo)', p)
            sl = slab_hit(p, r)
            if sl:
                h = near_hole(p, 0.10)
                if not h:
                    hits.setdefault('SÀN %s (không có lỗ khai báo)' % sl, p)
        ends = (it['pts'][0], it['pts'][-1])
        for k, p in list(hits.items()):
            if k.startswith('thiết bị') and min(math.dist(p, e) for e in ends) < 0.08:
                del hits[k]          # đầu ống nối vào dàn/thiết bị
        for k, p in hits.items():
            out.append('%s %-12s %-14s chạm %-38s tại (%.2f; %.2f; %.2f)' % (tag, it['id'], it['type'], k, *p))
    return out


def check_points(items, tag):
    out = []
    for it in items:
        if it['kind'] not in ('point', 'box'):
            continue
        fl = it['fl']
        pts = it['pts']
        if it['kind'] == 'box':
            (x0, y0, z0), (x1, y1, z1) = pts
            c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        else:
            c = tuple(pts[0])
        if fl in ('T2', 'T3'):
            rm, d = room_hit(fl, c, 0.20)
            if rm is None:
                out.append('%s %-12s %-18s ngoài mọi phòng %s (cách %.2f) tại (%.2f; %.2f)' % (tag, it['id'], it['type'], fl, d, c[0], c[1]))
            zf, zc = (3.6, ceiling(fl, c[0], c[1])) if fl == 'T2' else (7.2, ceiling(fl, c[0], c[1]))
            if not (zf - 0.01 <= c[2] <= zc + 0.02) and it['type'] not in ('lo_xuyen_san', 'o_cam_san'):
                out.append('%s %-12s %-18s cao độ %.2f ngoài vùng %s %.2f…%.2f' % (tag, it['id'], it['type'], c[2], fl, zf, zc))
        for sw in SWG:
            ref, sfl, hinge, L, a0, a1, zt = sw
            if sfl == fl and c[2] < S_FLOOR(fl) + 2.2 and in_swing(c, sw, 0.0):
                out.append('%s %-12s %-18s trong vùng quét cửa %s' % (tag, it['id'], it['type'], ref))
        for ref, ty, b in FURN_TALL:
            if inside_box(c, b, -0.01):
                out.append('%s %-12s %-18s nằm TRONG %s (%s)' % (tag, it['id'], it['type'], ref, ty))
        for kind, ref, b in OBS:
            if inside_box(c, b, -0.01):
                out.append('%s %-12s %-18s nằm trong %s %s' % (tag, it['id'], it['type'], kind, ref))
        for kind, ref, b, ofl in OPN:
            if inside_box(c, b, -0.03) and it['type'] not in ('quat_hut',):
                out.append('%s %-12s %-18s nằm trong ô %s %s' % (tag, it['id'], it['type'], kind, ref))
    return out


def S_FLOOR(fl):
    return {'T1': 0.0, 'T2': 3.6, 'T3': 7.2, 'MAI': 10.8, 'SITE': -0.6}.get(fl, 0.0)


WET_TYPES = ('ong_cap_chinh', 'ong_cap_nhanh', 'ong_cap_nong', 'ong_bom_len_bon', 'ong_gop', 'ong_tran', 'ong_xa_can',
             'ong_thoat_xi', 'ong_thoat_rua', 'ong_thong_hoi', 'ong_thoat_mua', 'ong_nuoc_ngung', 'ong_tran_bon', 'mang_xoi')


def wet_pipes():
    for src, name in ((CP, 'cap'), (TH, 'thoat')):
        for it in src['items']:
            if it['kind'] in ('pipe', 'riser') and len(it['pts']) >= 2:
                yield name, it


def check_clash(dry_items, tag):
    out = []
    wets = list(wet_pipes())
    for it in dry_items:
        if it['kind'] not in ('pipe', 'riser') or len(it['pts']) < 2:
            continue
        r1 = radius(it)
        for name, w in wets:
            r2 = (w.get('d_mm') or 25) / 2000.0
            best = (9, None)
            for i in range(len(it['pts']) - 1):
                for j in range(len(w['pts']) - 1):
                    d, c = seg_seg(it['pts'][i], it['pts'][i + 1], w['pts'][j], w['pts'][j + 1])
                    if d < best[0]:
                        best = (d, c)
            if best[0] < r1 + r2 + 0.005:
                c = best[1]
                if it['type'] in ('ong_nuoc_ngung',) and math.dist(c, it['pts'][-1]) < 0.10:
                    continue      # đầu ống nước ngưng nối vào xi phông / ống mưa (chủ ý)
                if w['type'] == 'ong_nuoc_ngung':
                    out.append('TRÙNG HỆ: %s %-12s × thoat %s (ống nước ngưng new_thoat – trùng chức năng new_dh)' % (tag, it['id'], w['id']))
                    continue
                out.append('%s %-12s × %-6s %-14s %-24s khe %.3f m tại (%.2f; %.2f; %.2f)' % (
                    tag, it['id'], name, w['id'], w['type'], best[0] - r1 - r2, *c))
    return out


def check_dry_dry():
    out = []
    a = [i for i in D['items'] if i['kind'] in ('pipe', 'riser') and len(i['pts']) >= 2]
    b = [i for i in H['items'] if i['kind'] in ('pipe', 'riser') and len(i['pts']) >= 2 and i['type'] != 'tuyen_day']
    for x in a:
        for y in b:
            r1, r2 = radius(x), radius(y)
            best = (9, None)
            for i in range(len(x['pts']) - 1):
                for j in range(len(y['pts']) - 1):
                    d, c = seg_seg(x['pts'][i], x['pts'][i + 1], y['pts'][j], y['pts'][j + 1])
                    if d < best[0]:
                        best = (d, c)
            if best[0] < r1 + r2 + 0.005:
                out.append('dien×dh %-12s × %-10s %-12s khe %.3f tại (%.2f; %.2f; %.2f)' % (
                    x['id'], y['id'], y['type'], best[0] - r1 - r2, *best[1]))
    return out


def check_boards():
    out = []
    srv = [r for r in S['rooms'] if r['ref'] == 'T3-15'][0]
    for it in D['items']:
        if it['kind'] != 'box' or it['type'] not in ('tu_dien_can', 'tu_dien_chung', 'hop_cong_to', 'tu_dien_tong', 'tu_rack'):
            continue
        (x0, y0, z0), (x1, y1, z1) = it['pts']
        for name, w in wet_pipes():
            for _, p in samples(w['pts'], 0.05):
                if x0 - 0.3 <= p[0] <= x1 + 0.3 and y0 - 0.3 <= p[1] <= y1 + 0.3 and z0 <= p[2] <= z1 + 3.0 \
                        and abs(p[2] - S_FLOOR(it['fl'])) > 0.05:
                    out.append('TỦ %-12s %-14s dưới/cạnh ống %s %s (%s) tại (%.2f; %.2f; %.2f)' % (
                        it['id'], it['type'], name, w['id'], w['type'], *p))
                    break
    for name, w in wet_pipes():
        for _, p in samples(w['pts'], 0.05):
            if 7.2 <= p[2] <= 11.4 and pip(p, srv['poly']):
                out.append('PHÒNG SERVER: ống %s %s (%s) đi trong phòng tại (%.2f; %.2f; %.2f)' % (name, w['id'], w['type'], *p))
                break
    for it in H['items']:
        if it['kind'] in ('pipe', 'riser') and it['type'] == 'ong_nuoc_ngung':
            for _, p in samples(it['pts'], 0.05):
                if 7.2 <= p[2] <= 11.4 and pip(p, srv['poly']):
                    out.append('PHÒNG SERVER: ống nước ngưng %s đi trong phòng tại (%.2f; %.2f; %.2f)' % (it['id'], *p))
                    break
    return out


def check_links():
    out = []
    for src, tag in ((D, 'dien'), (H, 'dh')):
        ids = {i['id']: i for i in src['items']}
        for it in src['items']:
            for c in it.get('connects_to') or []:
                if not isinstance(c, str) or ':' in c or c.startswith('P') or c.startswith('concept'):
                    continue
                tgt = ids.get(c) or ALL.get(c) or OLD.get(c)
                if tgt is None:
                    out.append('%s %s → %s KHÔNG TỒN TẠI' % (tag, it['id'], c))
                    continue
                if it['kind'] in ('pipe', 'riser'):
                    ends = [it['pts'][0], it['pts'][-1]]
                    tp = tgt['pts']
                    if tgt['kind'] == 'box':
                        (x0, y0, z0), (x1, y1, z1) = tp
                        dd = min(math.dist(e, (min(max(e[0], x0), x1), min(max(e[1], y0), y1), min(max(e[2], z0), z1))) for e in ends)
                    elif tgt['kind'] == 'point':
                        dd = min(math.dist(e, tp[0]) for e in ends)
                        if dd > 0.15:     # may also meet any vertex
                            dd = min(dd, min(math.dist(v, tp[0]) for v in it['pts']))
                    else:
                        dd = 9e9
                        for e in ends + [tp[0], tp[-1]]:
                            for k in range(len(tp) - 1):
                                dd = min(dd, pt_seg(e, tp[k], tp[k + 1]))
                            for k in range(len(it['pts']) - 1):
                                dd = min(dd, pt_seg(e, it['pts'][k], it['pts'][k + 1]))
                    if dd > 0.15:
                        out.append('%s %-12s → %-12s đầu ống cách %.2f m (không chạm)' % (tag, it['id'], c, dd))
    return out


def check_extra():
    out = []
    # points / boxes of dien inside boxes of dh, cap, thoat (hộp gen, hộp ống gas, giá, cụm đồng hồ)
    boxes = []
    for src, name in ((H, 'dh'), (CP, 'cap'), (TH, 'thoat')):
        for it in src['items']:
            if it['kind'] == 'box' and it['type'] not in ('tran_tha', 'thao_do', 'nap_tham_tran'):
                (x0, y0, z0), (x1, y1, z1) = it['pts']
                boxes.append((name, it['id'], it['type'], (min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))))
    for it in D['items']:
        if it['kind'] != 'point':
            continue
        p = it['pts'][0]
        for name, bid, bt, b in boxes:
            # equipment enclosures on the roof legitimately contain their own power point
            # (hop_che_bom = bơm tăng áp toàn nhà 24/11, formerly inside the meter cage hop_dong_ho)
            if bt in ('gia_do_cuc_nong', 'hop_dong_ho', 'bon_nuoc', 'hop_che_bom') and it['fl'] == 'MAI':
                continue
            if inside_box(p, b, -0.005):
                out.append('dien %-12s %-16s nằm TRONG %s %s (%s)' % (it['id'], it['type'], name, bid, bt))
    # smoke detector ≥ 1,0 m from AC indoor units (TCVN 7568-14 / thực hành: tránh luồng gió thổi)
    acs = [i for i in H['items'] if i['type'] == 'dieu_hoa_dan_lanh']
    for it in D['items']:
        if it['type'] not in ('dau_bao_khoi', 'dau_bao_nhiet'):
            continue
        p = it['pts'][0]
        for a in acs:
            (x0, y0, z0), (x1, y1, z1) = a['pts']
            dx = max(x0 - p[0], 0, p[0] - x1)
            dy = max(y0 - p[1], 0, p[1] - y1)
            d = math.hypot(dx, dy)
            if d < 1.0 and a['fl'] == it['fl']:
                out.append('dien %-12s %-14s cách dàn lạnh %s chỉ %.2f m (< 1,0 m)' % (it['id'], it['type'], a['id'], d))
    # condensate: falls ≥ 1 % in the flow direction (pts listed from the unit to the outlet)
    for it in H['items']:
        if it['type'] != 'ong_nuoc_ngung' or it['kind'] != 'pipe':
            continue
        P = it['pts']
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            dz = a[2] - b[2]
            if L > 0.05 and dz < 0.01 * L - 1e-4:
                out.append('dh %-12s đoạn %d dốc %.2f %% (< 1 %%) L %.2f' % (it['id'], i, 100 * dz / L, L))
            if L <= 0.05 and dz < -1e-4:
                out.append('dh %-12s đoạn %d đi NGƯỢC lên %.3f m' % (it['id'], i, -dz))
    # dh internal clashes (gas × condensate × cable) and dien internal (conduits)
    for src, tag in ((H, 'dh×dh'), (D, 'dien×dien')):
        L = [i for i in src['items'] if i['kind'] in ('pipe', 'riser') and len(i['pts']) >= 2]
        for a_i in range(len(L)):
            for b_i in range(a_i + 1, len(L)):
                x, y = L[a_i], L[b_i]
                if y['id'] in (x.get('connects_to') or []) or x['id'] in (y.get('connects_to') or []):
                    continue
                if x.get('dup_of') or y.get('dup_of'):
                    continue          # bản chép tuyến cáp new_dien trong new_dh
                if x['type'] == y['type'] == 'tuyen_day':
                    continue
                ex = [x['pts'][0], x['pts'][-1]]
                ey = [y['pts'][0], y['pts'][-1]]
                if any(pt_seg(e, y['pts'][k], y['pts'][k + 1]) < 0.06 for e in ex for k in range(len(y['pts']) - 1)) or \
                        any(pt_seg(e, x['pts'][k], x['pts'][k + 1]) < 0.06 for e in ey for k in range(len(x['pts']) - 1)):
                    continue          # nối nhánh (tê) – không phải va chạm
                if tag == 'dien×dien' and x['type'] == y['type'] == 'tuyen_day':
                    continue          # cáp điện đi chung tuyến/ống là bình thường
                r1, r2 = radius(x), radius(y)
                best = (9, None)
                for i in range(len(x['pts']) - 1):
                    for j in range(len(y['pts']) - 1):
                        d, c = seg_seg(x['pts'][i], x['pts'][i + 1], y['pts'][j], y['pts'][j + 1])
                        if d < best[0]:
                            best = (d, c)
                if best[0] < r1 + r2 + 0.005:
                    out.append('%s %-12s × %-12s (%s/%s) khe %.3f tại (%.2f; %.2f; %.2f)' % (
                        tag, x['id'], y['id'], x['type'], y['type'], best[0] - r1 - r2, *best[1]))
    return out


def run_checks():
    rep = {}
    rep['khac'] = check_extra()
    rep['dien_tuyen'] = check_routes(D['items'], 'dien')
    rep['dh_tuyen'] = check_routes(H['items'], 'dh')
    rep['dien_diem'] = check_points(D['items'], 'dien')
    rep['dh_diem'] = check_points(H['items'], 'dh')
    rep['va_cham_uot'] = check_clash(D['items'], 'dien') + check_clash(H['items'], 'dh')
    rep['dien_dh'] = check_dry_dry()
    rep['tu_dien_phong_server'] = check_boards()
    rep['lien_ket'] = check_links()
    return rep


if __name__ == '__main__':
    rep = run_checks()
    for k, v in rep.items():
        print('=' * 20, k, len(v))
        for line in v:
            print('  ' + line)
