# -*- coding: utf-8 -*-
"""
extract_site.py – trích dữ liệu hiện trạng mô hình + đề xuất MEP cho 5 WC căn hộ cho thuê
(A T2-04, B T2-08, D T3-04, E T3-08, G T3-11) → wc5/wc_site.json

Chỉ ĐỌC: web3d/site/scene.json, web3d/mep/new_thoat.json, new_cap.json, new_dien.json,
new_concept.json, new_dh.json. Không ghi gì ngoài wc5/.
Toạ độ m như scene (x 0 trục 1* → 20 trục 5; y 0 trục C → −10 trục A; z tuyệt đối).
"aff" = cao độ so với mặt sàn hoàn thiện WC (m).
"""
import json, math, os, sys, datetime

ROOT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work'
SCENE = f'{ROOT}/web3d/site/scene.json'
MEP = f'{ROOT}/web3d/mep'
OUT = f'{ROOT}/wc5/wc_site.json'

S = json.load(open(SCENE))
TH = json.load(open(f'{MEP}/new_thoat.json'))
CA = json.load(open(f'{MEP}/new_cap.json'))
DI = json.load(open(f'{MEP}/new_dien.json'))
CO = json.load(open(f'{MEP}/new_concept.json'))
DH = json.load(open(f'{MEP}/new_dh.json'))

WCS = [
    # key, room ref, flat, fl, ffl, ceiling z, slab-above underside
    dict(key='A', room='T2-04', flat='Căn A', fl='T2', ffl=3.6),
    dict(key='B', room='T2-08', flat='Căn B', fl='T2', ffl=3.6),
    dict(key='D', room='T3-04', flat='Căn D', fl='T3', ffl=7.2),
    dict(key='E', room='T3-08', flat='Căn E', fl='T3', ffl=7.2),
    dict(key='G', room='T3-11', flat='Căn G', fl='T3', ffl=7.2),
]

R3 = lambda v: round(v, 3)
def rp(p):
    return [R3(v) for v in p]

def lvl(z):
    s = f'{abs(z):.3f}'.replace('.', ',')
    return ('+' if z > 0 else ('−' if z < 0 else '±')) + s

# ----------------------------------------------------------------- geometry helpers
def area(poly):
    a = 0
    for i in range(len(poly)):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2

def pip(pt, poly):
    x, y = pt; c = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % n]
        if (y0 > y) != (y1 > y):
            xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
            if x < xi:
                c = not c
    return c

def dist_seg(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + t * dx, ay + t * dy
    return math.hypot(px - qx, py - qy)

def dist_poly(p, poly):
    return min(dist_seg(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))

def inside_tol(pt, poly, tol=0.03):
    return pip(pt, poly) or dist_poly(pt, poly) <= tol

def bbox(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return [min(xs), min(ys), max(xs), max(ys)]

def rect_in_poly_area(r, poly, n=24):
    """approx. area of rect r=[x0,y0,x1,y1] inside polygon (sampling)"""
    x0, y0, x1, y1 = r
    if x1 <= x0 or y1 <= y0:
        return 0.0
    c = 0
    for i in range(n):
        for j in range(n):
            if pip((x0 + (i + .5) * (x1 - x0) / n, y0 + (j + .5) * (y1 - y0) / n), poly):
                c += 1
    return (x1 - x0) * (y1 - y0) * c / (n * n)


def ov(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))

def wall_rect(w):
    if w['ax'] == 'x':
        return [w['run'][0], w['across'][0], w['run'][1], w['across'][1]]
    return [w['across'][0], w['run'][0], w['across'][1], w['run'][1]]

def wall_zrange(w):
    zs = []
    for h in w.get('h', []):
        zs += [h[5], h[6], h[7], h[8]]
    return [min(zs), max(zs)] if zs else [None, None]

MATKIND = {'alc_new': 'ALC/AAC mới', 'existing_brick': 'gạch/BTCT hiện hữu',
           'glass': 'kính cường lực', 'pipe_box': 'hộp gen'}

# ----------------------------------------------------------------- MEP helpers
def items_all():
    for sysname, src in (('thoat', TH), ('cap', CA), ('dien', DI), ('dh', DH)):
        for it in src['items']:
            yield sysname, it

def pts_of(it):
    p = it.get('pts')
    if not p or not isinstance(p[0], list):
        return []
    return p

def mini(it, sysname, ffl=None, extra=None):
    d = dict(id=it['id'], sys=sysname, kind=it['kind'], type=it['type'])
    if it.get('ref'):
        d['ref'] = it['ref']
    d['label'] = it['label']
    if it.get('d_mm'):
        d['d_mm'] = it['d_mm']
    d['pts'] = [rp(p) for p in pts_of(it)]
    if ffl is not None and it['kind'] == 'point':
        d['aff'] = R3(pts_of(it)[0][2] - ffl)
    if it.get('note'):
        d['note'] = it['note'][:400]
    if extra:
        d.update(extra)
    return d

# ----------------------------------------------------------------- per-WC extraction
rooms = {r['ref']: r for r in S['rooms']}
furn = S['furniture']
TOL = 0.035

def side_of(face_axis, face_val, rb):
    """compass/grid label of a room edge"""
    x0, y0, x1, y1 = rb
    if face_axis == 'x':      # wall face is x = const
        return ('phía sau (về trục 1*, Bắc)' if abs(face_val - x0) < abs(face_val - x1)
                else 'phía trước (về mặt tiền, Nam)')
    return ('phía trục C (Đông)' if abs(face_val - y1) < abs(face_val - y0)
            else 'phía trục A (Tây)')

def extract(cfg):
    key, ref, fl, ffl = cfg['key'], cfg['room'], cfg['fl'], cfg['ffl']
    r = rooms[ref]
    poly = [list(map(float, p)) for p in r['poly']]
    rb = bbox(poly)
    x0, y0, x1, y1 = rb
    out = dict(key=key, flat=cfg['flat'], room=ref, room_name=r['name'], fl=fl,
               scene_room_id=r['id'], info=r['info'])
    out['poly'] = [rp(p) for p in poly]
    out['bbox'] = rp(rb)
    out['area_m2_scene'] = r['area']
    out['area_m2_poly'] = round(area(poly), 3)

    # ---------------- walls around + inside (glass screens, pipe boxes)
    walls = []
    ledges = []
    for w in S['walls']:
        if w['fl'] != fl:
            continue
        a0, b0, a1, b1 = wall_rect(w)
        if not (a0 < x1 + 0.3 and a1 > x0 - 0.3 and b0 < y1 + 0.3 and b1 > y0 - 0.3):
            continue
        zr = wall_zrange(w)
        ent = dict(ref=w['ref'], scene_id=w['id'], name=w['name'], mat=w['mat'],
                   kind=MATKIND.get(w['mat'], w['mat']), t_mm=round(w['t'] * 1000),
                   axis=w['ax'], run=rp(w['run']), across=rp(w['across']),
                   z=[R3(zr[0]), R3(zr[1])] if zr[0] is not None else None,
                   status=w.get('st'), info=w['info'])
        # relation to room
        if w['ax'] == 'y':       # thickness along x, faces x = across
            facevals = w['across']; fa = 'x'
            runov = ov(w['run'][0], w['run'][1], y0, y1)
        else:
            facevals = w['across']; fa = 'y'
            runov = ov(w['run'][0], w['run'][1], x0, x1)
        # inside-room objects (glass screens / pipe boxes)
        cx = (a0 + a1) / 2; cy = (b0 + b1) / 2
        inside_room = pip((cx, cy), poly) and w['mat'] in ('glass', 'pipe_box')
        face = None
        for fv in facevals:
            # does this face coincide with a room edge?
            for i in range(len(poly)):
                p, q = poly[i], poly[(i + 1) % len(poly)]
                if fa == 'x' and abs(p[0] - q[0]) < 1e-6 and abs(p[0] - fv) < TOL:
                    if ov(min(p[1], q[1]), max(p[1], q[1]), w['run'][0], w['run'][1]) > 0.02:
                        face = fv
                if fa == 'y' and abs(p[1] - q[1]) < 1e-6 and abs(p[1] - fv) < TOL:
                    if ov(min(p[0], q[0]), max(p[0], q[0]), w['run'][0], w['run'][1]) > 0.02:
                        face = fv
        # parapet ledges (existing parapet that lies INSIDE the room footprint at floor level)
        if w['ref'].startswith('T3-P'):
            ix0, iy0 = max(a0, x0), max(b0, y0)
            ix1, iy1 = min(a1, x1), min(b1, y1)
            if ix1 - ix0 > 0.005 and iy1 - iy0 > 0.005:
                ztop = max(h[7] for h in w['h'])
                ledges.append(dict(ref=w['ref'], name=w['name'], mat=w['mat'],
                                   rect_in_room=rp([ix0, iy0, ix1, iy1]),
                                   depth_mm=round(min(ix1 - ix0, iy1 - iy0) * 1000),
                                   z=[R3(ffl), R3(ztop)], top_aff=R3(ztop - ffl),
                                   info=w['info'],
                                   note=('Tường chắn mái cũ dày 200 nằm dưới tường ALC mới (ALC đặt lệch ra ngoài); '
                                         f'trong phòng còn gờ {round(min(ix1-ix0, iy1-iy0)*1000)} mm cao tới '
                                         f'{lvl(ztop)} (+{ztop-ffl:.2f} m so với sàn). Mặt tường thực ở chân = mặt chắn mái, '
                                         'không phải mép đa giác phòng.')))
        if face is None and not inside_room:
            continue
        ent['room_face'] = None if face is None else dict(axis=fa, value=R3(face),
                                                          side=side_of(fa, face, rb))
        ent['in_room'] = bool(inside_room)
        ent['run_overlap_m'] = R3(runov)
        ops = []
        for o in w.get('op', []):
            s0, s1, z0, z1, cls, oid = o
            ops.append(dict(id=oid, cls=cls, s=[R3(s0), R3(s1)], z=[R3(z0), R3(z1)],
                            width_mm=round((s1 - s0) * 1000), sill_aff=R3(z0 - ffl),
                            head_aff=R3(z1 - ffl),
                            in_room_span=R3(ov(s0, s1, (y0 if fa == 'x' else x0), (y1 if fa == 'x' else x1)))))
        ent['openings'] = ops
        walls.append(ent)
    out['walls'] = walls
    out['parapet_ledges'] = ledges

    # ---------------- doors
    doors = []
    for d in S['doors']:
        if d['fl'] != fl or d.get('kind') == 'frame' or 'hinge' not in d:
            continue
        b = d['b'][0]
        bx0, by0, bz0, bx1, by1, bz1 = b
        if not (bx0 < x1 + 0.15 and bx1 > x0 - 0.15 and by0 < y1 + 0.15 and by1 > y0 - 0.15):
            continue
        hx, hy = d['hinge']
        # leaf direction: from hinge to far end of the box along the long axis
        if (bx1 - bx0) > (by1 - by0):
            far = bx1 if abs(hx - bx0) < abs(hx - bx1) else bx0
            u = (1.0 if far > hx else -1.0, 0.0); L = abs(far - hx)
        else:
            far = by1 if abs(hy - by0) < abs(hy - by1) else by0
            u = (0.0, 1.0 if far > hy else -1.0); L = abs(far - hy)
        sgn = d['swing']
        th = sgn * math.pi / 2
        v = (u[0] * math.cos(th) - u[1] * math.sin(th), u[0] * math.sin(th) + u[1] * math.cos(th))
        # must this door belong to the room? test mid point of leaf (open) inside room
        probe = (hx + 0.5 * L * u[0] + 0.25 * v[0], hy + 0.5 * L * u[1] + 0.25 * v[1])
        probe_out = (hx + 0.5 * L * u[0] - 0.25 * v[0], hy + 0.5 * L * u[1] - 0.25 * v[1])
        into = pip(probe, poly)
        outof = pip(probe_out, poly)
        if not (into or outof):
            continue
        a_u = math.atan2(u[1], u[0])
        arc = [[R3(hx), R3(hy)], [R3(hx + L * u[0]), R3(hy + L * u[1])]]
        N = 18
        for k in range(1, N + 1):
            a = a_u + th * k / N
            arc.append([R3(hx + L * math.cos(a)), R3(hy + L * math.sin(a))])
        arc.append([R3(hx), R3(hy)])
        # matching opening in wall
        nom = None
        try:
            nom = int(d['name'].split()[-1].split('×')[0])
        except Exception:
            pass
        op = None
        for w in walls:
            for o in w['openings']:
                if o['cls'] == 'D' and (o['id'] == d['ref'] or d['ref'] in o['id'] or o['id'] in d['name']):
                    op = dict(wall=w['ref'], wall_kind=w['kind'], wall_t_mm=w['t_mm'], **o)
        doors.append(dict(ref=d['ref'], scene_id=d['id'], name=d['name'], nominal_mm=nom,
                          leaf_len_mm=round(L * 1000), leaf_box=rp(b), hinge=rp(d['hinge']),
                          swing=sgn, closed_dir=list(u), open_dir=[R3(v[0]), R3(v[1])],
                          opens=('VÀO trong WC' if into else 'RA ngoài WC'),
                          swing_arc_poly=arc, sweep_bbox=rp([min(p[0] for p in arc), min(p[1] for p in arc),
                                                             max(p[0] for p in arc), max(p[1] for p in arc)]),
                          head_aff=R3(bz1 - ffl), wall_opening=op, info=d['info']))
    out['doors'] = doors

    # ---------------- windows (panes only)
    wins = []
    for w in S['windows']:
        if w['fl'] != fl or w.get('kind') == 'frame':
            continue
        b = w['b'][0]
        if not (b[0] < x1 + 0.2 and b[3] > x0 - 0.2 and b[1] < y1 + 0.05 and b[4] > y0 - 0.05):
            continue
        # must be in a wall that bounds this room
        if not any(ww['ref'] == w.get('wall') for ww in walls):
            continue
        wins.append(dict(ref=w['ref'], scene_id=w['id'], name=w['name'], kind=w.get('kind'),
                         wall=w.get('wall'), box=rp(b), width_mm=round(max(b[3] - b[0], b[4] - b[1]) * 1000),
                         sill_aff=R3(b[2] - ffl), head_aff=R3(b[5] - ffl), info=w['info']))
    out['windows'] = wins

    # ---------------- columns (RC + steel) near room
    cols = []
    zlo, zhi = ffl - 3.7, ffl + 3.7
    for c in S['columns']:
        b = c['b'][0]
        if b[0] < x1 + 0.12 and b[3] > x0 - 0.12 and b[1] < y1 + 0.12 and b[4] > y0 - 0.12 and b[5] > ffl - 3.7 and b[2] < ffl + 3.4:
            rel = 'dưới sàn (tầng dưới)' if b[5] <= ffl + 0.01 else 'cùng tầng'
            a_in = rect_in_poly_area([b[0], b[1], b[3], b[4]], poly)
            cols.append(dict(ref=c['ref'], name=c['name'], box=rp(b), level=rel,
                             protrudes_into_room=bool(a_in > 2e-4 and rel == 'cùng tầng'),
                             area_in_room_cm2=round(a_in * 1e4, 1), info=c['info'][:200]))
    for s in S['steel']:
        if s.get('role') != 'column':
            continue
        st, en = s['start'], s['end']
        bw = s['bh'][0] / 2000; bh = s['bh'][1] / 2000
        b = [st[0] - bh, st[1] - bw, min(st[2], en[2]), st[0] + bh, st[1] + bw, max(st[2], en[2])]
        if b[0] < x1 + 0.12 and b[3] > x0 - 0.12 and b[1] < y1 + 0.12 and b[4] > y0 - 0.12 and b[5] > ffl + 0.5 and b[2] < ffl + 3.4:
            a_in = rect_in_poly_area([b[0], b[1], b[3], b[4]], poly)
            cols.append(dict(ref=s['ref'], name=f"cột thép {s['section']}", box=rp(b), level='cùng tầng (T3 thép)',
                             protrudes_into_room=bool(a_in > 2e-4), area_in_room_cm2=round(a_in * 1e4, 1),
                             info=s['info'][:200]))
    out['columns'] = cols

    # ---------------- beams above (ceiling) and below floor (no-core zones)
    above, below = [], []
    for bm in S['beams']:
        b = bm['b'][0]
        if not (b[0] < x1 and b[3] > x0 and b[1] < y1 and b[4] > y0):
            continue
        e = dict(ref=bm['ref'], name=bm['name'], box=rp(b), bottom=R3(b[2]),
                 footprint_in_room=rp([max(b[0], x0), max(b[1], y0), min(b[3], x1), min(b[4], y1)]))
        if b[5] <= ffl + 0.001 and b[5] > ffl - 0.5:
            e['no_core_zone'] = rp([b[0] - 0.10, b[1] - 0.10, b[3] + 0.10, b[4] + 0.10])
            e['note'] = 'dầm BTCT dưới sàn WC – không khoan lõi trong vùng ±0,10 m quanh dầm'
            if bm['ref'] == 'SE-NO':
                e['note'] = ('SÊ NÔ cũ (máng BTCT) dưới sàn: đáy máng ≈ +6,95 (giả định), lấp tới +7,20; '
                             'ống thiết bị G xuyên đáy sê nô (đề xuất MEP)')
                e.pop('no_core_zone')
            below.append(e)
        elif b[2] >= ffl + 2.0:
            e['bottom_aff'] = R3(b[2] - ffl)
            above.append(e)
    for s in S['steel']:
        role = s.get('role', '')
        if role in ('column',):
            continue
        st, en = s['start'], s['end']
        lo = [min(st[i], en[i]) for i in range(3)]; hi = [max(st[i], en[i]) for i in range(3)]
        half = s['bh'][0] / 2000 if s.get('bh') else 0.05
        dep = s['bh'][1] / 1000 if s.get('bh') else 0.1
        horiz_x = abs(en[0] - st[0]) >= abs(en[1] - st[1])
        if horiz_x:
            fp = [lo[0], lo[1] - half, hi[0], hi[1] + half]
        else:
            fp = [lo[0] - half, lo[1], hi[0] + half, hi[1]]
        if not (fp[0] < x1 and fp[2] > x0 and fp[1] < y1 and fp[3] > y0):
            continue
        if abs(en[2] - st[2]) > 1.0 and role not in ('rafter',):
            continue   # bracing in walls etc.
        zc_min = lo[2]
        bottom = zc_min - dep / 2 if s.get('kind') in ('I', 'box', 'C') else zc_min
        e = dict(ref=s['ref'], name=f"{s.get('group','thép')} – {s['section']}", role=role,
                 start=rp(st), end=rp(en), footprint_in_room=rp([max(fp[0], x0), max(fp[1], y0), min(fp[2], x1), min(fp[3], y1)]),
                 bottom_min=R3(bottom))
        if ffl - 0.5 < hi[2] <= ffl + 0.01:
            if role == 'bracing':
                e['note'] = 'giằng sàn (thép góc, chéo) dưới tấm ALC sàn'
            else:
                e['note'] = 'thép sàn T3 mới (dưới tấm ALC sàn) – không khoan/đặt lỗ thoát trên thanh thép (±0,10)'
                e['no_core_zone'] = rp([fp[0] - 0.10, fp[1] - 0.10, fp[2] + 0.10, fp[3] + 0.10])
            e['width_m'] = R3(2 * half)
            below.append(e)
        elif ffl + 2.5 <= lo[2] <= ffl + 3.7 + (1.0 if fl == 'T3' else 0.0):
            e['bottom_aff'] = R3(bottom - ffl)
            above.append(e)
    if fl == 'T2':
        for s in S['steel']:
            if s['ref'] in ('OT1', 'OT2', 'OT3'):
                st, en = s['start'], s['end']
                if min(st[0], en[0]) < x1 and max(st[0], en[0]) > x0 and y0 - 0.1 < st[1] < y1 + 0.1:
                    below.append(dict(ref=s['ref'], name=s['section'], start=rp(st), end=rp(en)))
    out['beams_above'] = above
    out['beams_below_floor'] = below

    # ---------------- slab under the WC
    sl = []
    for s in S['slabs']:
        if s['fl'] != fl or 'p' not in s:
            continue
        o = s['p']['o']
        sb = bbox(o)
        if ov(sb[0], sb[2], x0, x1) > 0.01 and ov(sb[1], sb[3], y0, y1) > 0.01:
            sl.append(dict(ref=s['ref'], name=s['name'], top=R3(s['p']['pl'][0] + s['p']['t']),
                           t_mm=round(s['p']['t'] * 1000), part_in_room=rp([max(sb[0], x0), max(sb[1], y0), min(sb[2], x1), min(sb[3], y1)]),
                           info=s['info'][:300]))
    out['slabs_under'] = sl

    # ---------------- current fixtures (scene furniture in this room)
    fx = []
    for f in furn:
        if f.get('room') != ref or 'b' not in f:
            continue
        b = f['b'][0]
        e = dict(ref=f['ref'], scene_id=f['id'], type=f['type'], name=f['name'], box=rp(b),
                 center=[R3((b[0] + b[3]) / 2), R3((b[1] + b[4]) / 2)],
                 size_mm=[round((b[3] - b[0]) * 1000), round((b[4] - b[1]) * 1000), round((b[5] - b[2]) * 1000)],
                 z_aff=[R3(b[2] - ffl), R3(b[5] - ffl)], info=f['info'])
        if f['type'] == 'toilet':
            # back wall = short side touching the room boundary
            dx, dy = b[3] - b[0], b[4] - b[1]
            if dx > dy:   # long along x
                cand = [('x', b[0], +1), ('x', b[3], -1)]
            else:
                cand = [('y', b[1], +1), ('y', b[4], -1)]
            best = None
            for ax, v, facing in cand:
                pt = (v, (b[1] + b[4]) / 2) if ax == 'x' else ((b[0] + b[3]) / 2, v)
                dd = dist_poly(pt, poly)
                if best is None or dd < best[0]:
                    best = (dd, ax, v, facing)
            _, ax, v, facing = best
            # snap to polygon edge
            if ax == 'x':
                face = min([p[0] for p in poly], key=lambda q: abs(q - v))
            else:
                face = min([p[1] for p in poly], key=lambda q: abs(q - v))
            e['back_wall_face'] = dict(axis=ax, value=R3(face))
            e['facing'] = ('+' if facing > 0 else '−') + ax
            e['axis_center'] = R3((b[1] + b[4]) / 2) if ax == 'x' else R3((b[0] + b[3]) / 2)
        fx.append(e)
    # glass screens (walls with mat glass inside room) as fixtures too
    for w in walls:
        if w['mat'] == 'glass':
            fx.append(dict(ref=w['ref'], type='glass_screen', name=w['name'], line=[w['across'], w['run']] if w['axis'] == 'y' else [w['run'], w['across']],
                           axis=w['axis'], length_mm=round((w['run'][1] - w['run'][0]) * 1000), z=w['z'], info=w['info']))
    out['fixtures_now'] = fx

    # ---------------- shafts / pipe boxes (scene pipe_box walls + concept boxes + new_thoat hop_gen)
    shafts = []
    for w in walls:
        if w['mat'] == 'pipe_box':
            shafts.append(dict(src='scene', ref=w['ref'], rect=rp(wall_rect(next(x for x in S['walls'] if x['ref'] == w['ref']))),
                               z=w['z'], info=w['info']))
    for sh in CO['shafts']:
        for flk, bx in sh['boxes'].items():
            if flk != fl or not bx.get('box'):
                continue
            bb = bx['box']
            if ov(bb[0], bb[2], x0, x1) > 0.01 and ov(bb[1], bb[3], y0, y1) > 0.01:
                shafts.append(dict(src='new_concept', ref=f"{sh['id']}-{flk}", shaft=sh['id'], rect=rp(bb), z=bx['z'],
                                   room=bx['room'], note=bx['note'], carries=sh['carries'], size=sh['size']))
    for it in TH['items']:
        if it['type'] != 'hop_gen':
            continue
        p0, p1 = it['pts']
        if p0[2] >= ffl - 0.05 and p0[2] < ffl + 1 and ov(p0[0], p1[0], x0, x1) > 0.01 and ov(p0[1], p1[1], y0, y1) > 0.01:
            shafts.append(dict(src='new_thoat', id=it['id'], ref=it.get('ref'), rect=rp([p0[0], p0[1], p1[0], p1[1]]),
                               z=[R3(p0[2]), R3(p1[2])], label=it['label'], note=it.get('note', '')[:400]))
    out['shafts'] = shafts

    # ---------------- MEP proposal points inside the room
    mep = dict(drain=[], cores=[], supply_points=[], supply_outlets=[], heater=[], valves=[], electrical=[],
               condensate=[], ceiling=[], ceiling_void_services=[], plugs_old=[])
    for sysname, it in items_all():
        P = pts_of(it)
        if not P:
            continue
        t = it['type']; k = it['kind']
        if k == 'point':
            p = P[0]
            inr = inside_tol(p[:2], poly, 0.03)
            lab = it['label']
            wc_tag = (f'WC {key}' in lab) or (f'WC {key} ' in lab)
            if sysname == 'thoat':
                if t in ('phieu_thu_san', 'xi_phong', 'lo_thong_tac') and inr and ffl - 0.01 <= p[2] <= ffl + 1.2:
                    mep['drain'].append(mini(it, sysname, ffl))
                elif t == 'lo_khoan_san' and inr and abs(p[2] - (ffl - 0.05)) < 0.06:
                    mep['cores'].append(mini(it, sysname, None))
                elif t == 'bit_ong' and inr and abs(p[2] - ffl) < 0.15:
                    mep['plugs_old'].append(mini(it, sysname, None))
                elif t in ('diem_nhan_nuoc_ngung',) and inr and ffl <= p[2] <= ffl + 1.5:
                    mep['condensate'].append(mini(it, sysname, ffl))
            elif sysname == 'cap':
                if t in ('bon_cau', 'sen_tam', 'lavabo') and inr and ffl <= p[2] <= ffl + 2:
                    mep['supply_points'].append(mini(it, sysname, ffl))
                elif t == 'may_nuoc_nong' and inr and ffl <= p[2] <= ffl + 3:
                    mep['heater'].append(mini(it, sysname, ffl))
                elif t in ('van_khoa_tong', 'lo_xuyen_san', 'van_cho') and inr and ffl - 0.1 <= p[2] <= ffl + 3.6:
                    mep['valves'].append(mini(it, sysname, ffl))
            elif sysname == 'dien':
                near = dist_poly(p[:2], poly) <= 0.17 and 'WC' in lab
                if (pip(p[:2], poly) or near or wc_tag) and ffl - 0.1 <= p[2] <= ffl + 3.0:
                    if t in ('den_tran', 'quat_hut', 'o_cam', 'cong_tac', 'cong_tac_2_cuc', 'dau_noi_binh_nl', 'den_tuong'):
                        e = mini(it, sysname, ffl)
                        e['inside_room'] = bool(pip(p[:2], poly))
                        mep['electrical'].append(e)
            elif sysname == 'dh':
                if inr and ffl <= p[2] <= ffl + 3 and 'xi_phong' in t:
                    mep['condensate'].append(mini(it, sysname, ffl))
        elif k in ('pipe', 'riser'):
            # supply branches that end inside the room (wall outlets)
            if sysname == 'cap' and t in ('ong_cap_nhanh', 'ong_cap_nong'):
                end = P[-1]; start = P[0]
                lab = it['label']
                if inside_tol(end[:2], poly, 0.12) and ffl <= end[2] <= ffl + 2.5:
                    ex = dict(hot=(t == 'ong_cap_nong'), outlet=rp(end), outlet_aff=R3(end[2] - ffl))
                    if 'bếp' in lab and not any(w in lab for w in ('lavabo', 'sen', 'bồn cầu', 'vào bình')):
                        ex['pass_through'] = 'ống đứng trong góc WC đi tiếp sang bếp (không phải đầu chờ thiết bị WC)'
                    mep['supply_outlets'].append(mini(it, sysname, None, ex))
                if t == 'ong_cap_nong' and inside_tol(start[:2], poly, 0.12) and ffl + 1.2 <= start[2] <= ffl + 2.5:
                    mep['heater'].append(mini(it, sysname, None, dict(role='ống ra nóng từ bình', outlet=rp(start),
                                                                       outlet_aff=R3(start[2] - ffl))))
            if sysname == 'dh' and t == 'ong_nuoc_ngung':
                end = P[-1]
                if inside_tol(end[:2], poly, 0.12) and ffl <= end[2] <= ffl + 1.5:
                    mep['condensate'].append(mini(it, sysname, None))
            # ceiling-void services (between ceiling and slab above) passing over this WC
            zc = ffl + (2.9 if fl == 'T2' else 2.6)
            zs = ffl + (3.5 if fl == 'T2' else 3.65)
            hit = False
            for i in range(len(P)):
                for tt in ([0.0] if i == 0 else [j / 12 for j in range(13)]):
                    a = P[i - 1] if i > 0 else P[i]; c = P[i]
                    q = [a[j] + (c[j] - a[j]) * tt for j in range(3)]
                    if pip(q[:2], poly) and zc - 0.05 <= q[2] <= zs:
                        hit = True; break
                if hit:
                    break
            if hit:
                zz = [p[2] for p in P]
                mep['ceiling_void_services'].append(dict(id=it['id'], sys=sysname, type=t, ref=it.get('ref'),
                                                         d_mm=it.get('d_mm'), label=it['label'],
                                                         z=[R3(min(zz)), R3(max(zz))]))
        elif k == 'box':
            p0, p1 = P[0], P[1]
            if t in ('tran_tha', 'nap_tham_tran') and ov(p0[0], p1[0], x0, x1) > 0.05 and ov(p0[1], p1[1], y0, y1) > 0.05 \
                    and ffl + 2 < p0[2] < ffl + 3.4:
                mep['ceiling'].append(mini(it, sysname, None, dict(rect=rp([p0[0], p0[1], p1[0], p1[1]]), z=R3(p1[2]))))
    # pair toilet drain → rough-in
    tol = next((f for f in fx if f['type'] == 'toilet'), None)
    xi_core = next((c for c in mep['cores'] if 'bồn cầu' in c['label']), None)
    rough = None
    if tol and xi_core:
        bw = tol['back_wall_face']
        cx, cy = xi_core['pts'][0][0], xi_core['pts'][0][1]
        rin = abs((cx if bw['axis'] == 'x' else cy) - bw['value'])
        off = (cy - tol['axis_center']) if bw['axis'] == 'x' else (cx - tol['axis_center'])
        rough = dict(toilet=tol['ref'], core=xi_core['id'], core_ref=xi_core.get('ref'), drain_center=[cx, cy],
                     back_wall_face=bw, rough_in_mm=round(rin * 1000),
                     offset_from_scene_toilet_axis_mm=round(off * 1000),
                     facing=tol['facing'])
    mep['toilet_rough_in'] = rough
    out['mep'] = mep
    return out


# ----------------------------------------------------------------- analysis (facts + constraints)
def principal_faces(poly):
    vx, hy = {}, {}
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        if abs(p[0] - q[0]) < 1e-9:
            k = round(p[0], 3); vx[k] = vx.get(k, 0) + abs(p[1] - q[1])
        elif abs(p[1] - q[1]) < 1e-9:
            k = round(p[1], 3); hy[k] = hy.get(k, 0) + abs(p[0] - q[0])
    xs = [k for k, v in vx.items() if v >= 0.3]; ys = [k for k, v in hy.items() if v >= 0.3]
    return min(xs), max(xs), min(ys), max(ys)


def poly_sample_overlap(rect, polyg, n=20):
    x0, y0, x1, y1 = rect
    if x1 <= x0 or y1 <= y0:
        return 0.0
    c = 0
    for i in range(n):
        for j in range(n):
            if pip((x0 + (i + .5) * (x1 - x0) / n, y0 + (j + .5) * (y1 - y0) / n), polyg):
                c += 1
    return (x1 - x0) * (y1 - y0) * c / (n * n)


def wall_at(pt, fl, tol=0.03):
    """wall (scene) containing / touching point pt=(x,y[,z]); z-aware via the solid pieces h"""
    best = None
    for w in S['walls']:
        if w['fl'] != fl or w['mat'] == 'glass':
            continue
        if len(pt) > 2 and w.get('h'):
            for h in w['h']:
                a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
                sx, sy = (pt[0], pt[1]) if a == 0 else (pt[1], pt[0])
                if not (s0 - 1e-6 <= sx <= s1 + 1e-6):
                    continue
                t = 0 if s1 == s0 else (sx - s0) / (s1 - s0)
                zb = zb0 + (zb1 - zb0) * t; zt = zt0 + (zt1 - zt0) * t
                if not (zb - 1e-6 <= pt[2] <= zt + 1e-6):
                    continue
                d = max(p0 - sy, 0, sy - p1)
                if d <= tol and (best is None or d < best[0]):
                    best = (d, w)
            continue
        r = wall_rect(w)
        dx = max(r[0] - pt[0], 0, pt[0] - r[2]); dy = max(r[1] - pt[1], 0, pt[1] - r[3])
        d = math.hypot(dx, dy)
        if d <= tol and (best is None or d < best[0]):
            best = (d, w)
    return None if best is None else best[1]


def analyze(o, cfg):
    poly = o['poly']; ffl = cfg['ffl']; fl = cfg['fl']
    fx0, fx1, fy0, fy1 = principal_faces(poly)
    facts = dict(clear=dict(x_range=[fx0, fx1], y_range=[fy0, fy1],
                            x_mm=round((fx1 - fx0) * 1000), y_mm=round((fy1 - fy0) * 1000)))
    # ledge-adjusted clear dims at floor
    led = []
    for L in o['parapet_ledges']:
        r = L['rect_in_room']
        if abs(r[0] - fx0) < 0.01 and (r[3] - r[1]) > (r[2] - r[0]):
            led.append(dict(side='x0', face_at_floor=r[2], valid_for=[r[1], r[3]], top_aff=L['top_aff']))
        elif abs(r[1] - fy0) < 0.01 and (r[2] - r[0]) > (r[3] - r[1]):
            led.append(dict(side='y0', face_at_floor=r[3], valid_for=[r[0], r[2]], top_aff=L['top_aff']))
    if led:
        cf = dict(facts['clear'])
        for L in led:
            if L['side'] == 'x0':
                cf['x_mm_below_ledge'] = round((fx1 - L['face_at_floor']) * 1000)
            else:
                cf['y_mm_below_ledge'] = round((fy1 - L['face_at_floor']) * 1000)
            cf['ledge_top_aff'] = L['top_aff']
            cf['ledge_span'] = L['valid_for']
        facts['clear'] = cf
    # toilet
    tol = next((f for f in o['fixtures_now'] if f['type'] == 'toilet'), None)
    ri = o['mep']['toilet_rough_in']
    shafts = [s for s in o['shafts'] if s['src'] == 'new_thoat']
    glass = [f for f in o['fixtures_now'] if f['type'] == 'glass_screen']
    basins = [f for f in o['fixtures_now'] if f['type'] in ('basin', 'vanity')]
    if tol and ri:
        ax = ri['back_wall_face']['axis']; back = ri['back_wall_face']['value']
        s = 1 if ri['facing'].startswith('+') else -1
        c = ri['drain_center'][1] if ax == 'x' else ri['drain_center'][0]   # lateral coordinate of axis
        depth = (tol['box'][3] - tol['box'][0]) if ax == 'x' else (tol['box'][4] - tol['box'][1])
        band = sorted([back, back + s * 0.75])
        lat = 'y' if ax == 'x' else 'x'
        obst = []   # (lateral coord, what)
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            if lat == 'y' and abs(p[1] - q[1]) < 1e-9 and ov(min(p[0], q[0]), max(p[0], q[0]), *band) > 0.02:
                obst.append((p[1], 'tường/mép phòng'))
            if lat == 'x' and abs(p[0] - q[0]) < 1e-9 and ov(min(p[1], q[1]), max(p[1], q[1]), *band) > 0.02:
                obst.append((p[0], 'tường/mép phòng'))
        for sh in shafts:
            r = sh['rect']
            alng = (r[0], r[2]) if ax == 'x' else (r[1], r[3])
            if ov(alng[0], alng[1], *band) > 0.02:
                lo, hi = ((r[1], r[3]) if lat == 'y' else (r[0], r[2]))
                obst.append((lo, f"hộp gen {sh.get('ref')} ({sh.get('id')})")); obst.append((hi, f"hộp gen {sh.get('ref')} ({sh.get('id')})"))
        for g in glass:
            (gx0, gx1), (gy0, gy1) = g['line']
            alng = (gx0, gx1) if ax == 'x' else (gy0, gy1)
            if ov(alng[0], alng[1], *band) > 0.02:
                lv = (gy0 + gy1) / 2 if lat == 'y' else (gx0 + gx1) / 2
                if (g['axis'] == 'x' and lat == 'y') or (g['axis'] == 'y' and lat == 'x'):
                    obst.append((lv, f"kính {g['ref']}"))
        for b in basins:
            bb = b['box']
            alng = (bb[0], bb[3]) if ax == 'x' else (bb[1], bb[4])
            if ov(alng[0], alng[1], *band) > 0.02:
                lo, hi = ((bb[1], bb[4]) if lat == 'y' else (bb[0], bb[3]))
                obst.append((lo, f"lavabo {b['ref']}")); obst.append((hi, f"lavabo {b['ref']}"))
        neg = [(c - v, w) for v, w in obst if v < c - 0.01]
        pos = [(v - c, w) for v, w in obst if v > c + 0.01]
        nmin = min(neg) if neg else None; pmin = min(pos) if pos else None
        # front clearance: nearest edge perpendicular to facing beyond toilet front within c ± 0.2
        front = back + s * depth
        fr = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            if ax == 'x' and abs(p[0] - q[0]) < 1e-9 and ov(min(p[1], q[1]), max(p[1], q[1]), c - 0.2, c + 0.2) > 0.05:
                d = (p[0] - front) * s
                if d > 0.05: fr.append((d, 'tường đối diện'))
            if ax == 'y' and abs(p[1] - q[1]) < 1e-9 and ov(min(p[0], q[0]), max(p[0], q[0]), c - 0.2, c + 0.2) > 0.05:
                d = (p[1] - front) * s
                if d > 0.05: fr.append((d, 'tường đối diện'))
        for g in glass:
            (gx0, gx1), (gy0, gy1) = g['line']
            if ax == 'x' and g['axis'] == 'y' and ov(gy0, gy1, c - 0.2, c + 0.2) > 0.02:
                d = ((gx0 + gx1) / 2 - front) * s
                if d > 0: fr.append((d, f"kính {g['ref']}"))
            if ax == 'y' and g['axis'] == 'x' and ov(gx0, gx1, c - 0.2, c + 0.2) > 0.02:
                d = ((gy0 + gy1) / 2 - front) * s
                if d > 0: fr.append((d, f"kính {g['ref']}"))
        wet = [f for f in o['fixtures_now'] if f['type'] in ('shower', 'shower_area')]
        wet_front = None
        for wz in wet:
            bb = wz['box']
            if ax == 'x' and ov(bb[1], bb[4], c - 0.2, c + 0.2) > 0.05:
                d = ((bb[0] if s > 0 else bb[3]) - front) * s
                wet_front = round(d * 1000)
            if ax == 'y' and ov(bb[0], bb[3], c - 0.2, c + 0.2) > 0.05:
                d = ((bb[1] if s > 0 else bb[4]) - front) * s
                wet_front = round(d * 1000)
        # ledge effect on rough-in
        rin_ledge = None
        for L in led:
            if (L['side'] == 'x0' and ax == 'x' and abs(back - fx0) < 0.01) or (L['side'] == 'y0' and ax == 'y' and abs(back - fy0) < 0.01):
                if L['valid_for'][0] - 0.01 <= c <= L['valid_for'][1] + 0.01:
                    rin_ledge = round(abs((ri['drain_center'][0] if ax == 'x' else ri['drain_center'][1]) - L['face_at_floor']) * 1000)
        facts['toilet'] = dict(scene_ref=tol['ref'], axis_lateral=lat, axis_value=R3(c), back_face=back,
                               facing=ri['facing'], rough_in_mm=ri['rough_in_mm'], rough_in_from_parapet_mm=rin_ledge,
                               drain=ri['drain_center'], drain_id=ri['core'], drain_ref=ri['core_ref'],
                               scene_depth_mm=round(depth * 1000), scene_width_mm=tol['size_mm'][1 if ax == 'x' else 0],
                               side_neg_mm=None if nmin is None else dict(d=round(nmin[0] * 1000), what=nmin[1]),
                               side_pos_mm=None if pmin is None else dict(d=round(pmin[0] * 1000), what=pmin[1]),
                               front_clear_mm=None if not fr else dict(d=round(min(fr)[0] * 1000), what=min(fr)[1]),
                               front_to_wet_zone_mm=wet_front)
    # shower mixer
    outs = o['mep']['supply_outlets']
    sen = [x for x in outs if 'sen' in x['label'] and 0.8 <= x['outlet_aff'] <= 1.5]
    if sen:
        cold = next((x for x in sen if not x['hot']), None); hot = next((x for x in sen if x['hot']), None)
        e = dict(cold=cold and dict(id=cold['id'], xyz=cold['outlet'], aff=cold['outlet_aff']),
                 hot=hot and dict(id=hot['id'], xyz=hot['outlet'], aff=hot['outlet_aff']))
        if cold and hot:
            e['spacing_mm'] = round(math.hypot(cold['outlet'][0] - hot['outlet'][0], cold['outlet'][1] - hot['outlet'][1]) * 1000)
            w = wall_at(cold['outlet'], fl)
            e['wall'] = w and dict(ref=w['ref'], kind=MATKIND.get(w['mat'], w['mat']), t_mm=round(w['t'] * 1000))
            e['fit_sen_cay'] = ('ĐẠT (150 ± 15)' if 135 <= e['spacing_mm'] <= 165 else
                                f"KHÔNG ĐẠT – tâm 2 đầu chờ {e['spacing_mm']} mm, củ sen cây cần 150 mm (chân sen lệch tâm chỉnh 135–165)")
        facts['shower_mixer'] = e
    # basin supplies + trap
    lav = [x for x in outs if 'lavabo' in x['label'] and 0.3 <= x['outlet_aff'] <= 0.8]
    if lav:
        e = dict(outlets=[dict(id=x['id'], hot=x['hot'], xyz=x['outlet'], aff=x['outlet_aff'],
                               wall=(lambda w: w and w['ref'])(wall_at(x['outlet'], fl))) for x in lav])
        xp = next((d for d in o['mep']['drain'] if d['type'] == 'xi_phong'), None)
        core = next((c for c in o['mep']['cores'] if 'lavabo' in c['label']), None)
        if xp:
            e['trap'] = dict(id=xp['id'], ref=xp.get('ref'), xyz=xp['pts'][0], aff=xp.get('aff'),
                             wall=(lambda w: w and w['ref'])(wall_at(xp['pts'][0], fl)))
        if core:
            e['floor_core'] = dict(id=core['id'], ref=core.get('ref'), xy=core['pts'][0][:2], d_mm=core.get('d_mm'))
        facts['basin_services'] = e
    # floor drains
    facts['floor_drains'] = [dict(id=d['id'], ref=d.get('ref'), xy=d['pts'][0][:2], d_mm=d.get('d_mm'),
                                  core=next((c['id'] + ' ' + str(c.get('ref')) + f" Ø{c.get('d_mm')}" for c in o['mep']['cores']
                                             if abs(c['pts'][0][0] - d['pts'][0][0]) < 0.01 and abs(c['pts'][0][1] - d['pts'][0][1]) < 0.01), None))
                             for d in o['mep']['drain'] if d['type'] == 'phieu_thu_san']
    # door sweep vs fixtures
    for dr in o['doors']:
        arc = dr['swing_arc_poly']
        hits = []
        for f in o['fixtures_now']:
            if f['type'] in ('shower_area', 'shower', 'glass_screen', 'water_heater', 'shower_head'):
                continue
            bb = f['box']
            if f['z_aff'][0] > 2.0:
                continue
            a = poly_sample_overlap([bb[0], bb[1], bb[3], bb[4]], arc)
            if a > 1e-4:
                hits.append(dict(fixture=f['ref'], overlap_m2=round(a, 3)))
        for sh in shafts:
            r = sh['rect']
            a = poly_sample_overlap(r, arc)
            if a > 1e-4:
                hits.append(dict(fixture=sh.get('ref'), overlap_m2=round(a, 3)))
        dr['sweep_hits_current'] = hits
    # supply outlets: which wall (chase) they sit in
    def wall_info(pt):
        w = wall_at(pt, fl)
        if w is None:
            return None
        r = wall_rect(w)
        inside = r[0] - 1e-6 <= pt[0] <= r[2] + 1e-6 and r[1] - 1e-6 <= pt[1] <= r[3] + 1e-6
        return dict(ref=w['ref'], kind=MATKIND.get(w['mat'], w['mat']), t_mm=round(w['t'] * 1000),
                    where='trong tường (đục rãnh)' if inside else 'sát mặt tường (trong lớp trát/ốp hoặc đi nổi)')
    for x in outs:
        x['in_wall'] = wall_info(x['outlet'])
    for x in o['mep']['heater']:
        if 'outlet' in x:
            x['in_wall'] = wall_info(x['outlet'])
    # no-core zones within room
    nz = []
    for b in o['beams_below_floor']:
        if b.get('no_core_zone'):
            z = b['no_core_zone']
            r = [max(z[0], o['bbox'][0]), max(z[1], o['bbox'][1]), min(z[2], o['bbox'][2]), min(z[3], o['bbox'][3])]
            if r[2] > r[0] and r[3] > r[1]:
                nz.append(dict(ref=b['ref'], rect=rp(r)))
    facts['no_core_zones_in_room'] = nz
    o['facts'] = facts
    o['constraints'] = CONSTRAINTS[cfg['key']](o, facts)


def _t(f):
    return f.get('toilet', {})


def n(v, nd=2):
    if v is None:
        return '?'
    t = f'{abs(v):.{nd}f}'.replace('.', ',')
    return ('−' if v < 0 else '') + t


def xy(p, nd=2):
    return f'({n(p[0], nd)}; {n(p[1], nd)})'


def _cA(o, f):
    t = _t(f); sm = f.get('shower_mixer', {})
    return [
        f"Phòng hẹp {f['clear']['x_mm']} × {f['clear']['y_mm']} mm (x 0,15–2,75 × y −4,975…−3,89); hốc cột 1/B lõm 25 mm ở x 1,70–1,90; hộp gen K2 (HG-AD) trong phòng.",
        f"Cửa D-T2-04 750 (cánh 670) ở vách T2-W08 x 2,75, bản lề (2,85; −4,76), mở RA ngoài vào lối bếp A (+x) – trong WC không có cung cánh.",
        f"Bồn cầu: lưng tường sau T2-W01 (x 0,15, gạch cũ 150), quay +x, tim y {n(t.get('axis_value'))}; lõi xả {t.get('drain_ref')} Ø110 tại {xy(t.get('drain'))} → khoảng cách tâm xả – tường (rough-in) {t.get('rough_in_mm')} mm.",
        f"Bồn cầu A sát hộp gen K2 (HG-AD cũ y −4,25 / HG-K2-T2 dx-thoat-132 đề xuất y −4,24, nới tới x 0,60): tâm bồn cầu → mặt hộp 170–180 mm (phía +y), → tường T2-W05a {(t.get('side_neg_mm') or {}).get('d')} mm. Bồn cầu 1 khối rộng ≈ 380–400 → chạm/chồng hộp 0–20 mm; tim không dời được nếu giữ lõi LK2-01 (chỉ chỉnh bằng cút lệch tâm ≤ ~20–30 mm).",
        f"Khu tắm giữa bồn cầu và lavabo (x 0,86–1,65, toàn bề ngang 1 085), vách kính T2-G04 cố định ở x 1,65 dài 500 từ tường y −3,89; phễu PT-A Ø60 tại (1,25; −4,45).",
        f"Vòi trộn sen trên tường gạch cũ T2-W07a (y −3,89): lạnh dx-cap-57 x 1,20 / nóng dx-cap-61 x 1,30, cao +{n(sm.get('cold',{}).get('aff'))} → {sm.get('fit_sen_cay')}.",
        "Lavabo trên tường T2-W07a x 1,85–2,30; xi phông XP-A-LAV (2,07; −3,95) +0,45 nhận cả nước ngưng điều hòa A (dx-dh-66/67, xi phông 2 ngả) – lavabo đặt bàn FOTARI phải giữ xi phông có cổ phụ; ống Ø42 đi rãnh tường T2-W07a tới lõi LK2-03 (1,55; −4,06) trong lớp cán khu tắm (TN-Q11).",
        "Ô thoáng OT-A-WC 600×600 (bệ +1,95) trên tường sau ngay trên bồn cầu, có quạt hút dx-dien-194 → tường sau không treo gương / máng khăn cao quá +1,90 ở y −4,70…−4,10.",
        "Bình nóng lạnh A treo tường T2-W05a (x 0,39–0,85, +1,80–2,42): đầu chờ lạnh dx-cap-56 / nóng dx-cap-60 ở +1,76, đầu nối điện dx-dien-196 +2,45.",
        "Trần thả +6,50 (2 900 thông thủy) có nắp thăm 450 × 450 NT-T2-WCA trên bồn cầu; trong trần là ống rơi/ống ngang của căn D (XI-D, T3D-RUA, TH2) và ống cấp A – không hạ/nâng trần khác.",
        "Không khoan lõi sàn mới trong dải dầm T1 bên dưới: D3/1 (x 1,60–2,00), D5/1* (x < 0,30), D6A (y > −4,10 khi x > 1,70) – nếu dời thiết bị phải giữ lỗ ngoài các dải này.",
    ]


def _cB(o, f):
    t = _t(f); sm = f.get('shower_mixer', {})
    return [
        f"Phòng {f['clear']['x_mm']} × {f['clear']['y_mm']} mm (x 0,15–1,80 × y −9,85…−8,00); góc 1*/A có hộp gen K1 – đề xuất nới HG-BE 300×200 thành HG-K1-T2 450 × 300 (dx-thoat-130, x 0,15–0,60 × y −9,85…−9,55) chứa ống thông hơi TH1 Ø90 + ống cấp.",
        "Cửa D-T2-08 700 (cánh 620) đục mới trong tường gạch cũ T2-W15 (x 1,80), bản lề (1,80; −8,09), mở VÀO WC (−x), quét x 1,18–1,80 × y −8,71…−8,09.",
        f"Bồn cầu: lưng tường trục A T2-W03 (y −9,85, gạch cũ 150), quay +y, tim x {n(t.get('axis_value'))}; lõi {t.get('drain_ref')} Ø110 tại {xy(t.get('drain'))} → rough-in {t.get('rough_in_mm')} mm. Hai bên: kính T2-G08b {(t.get('side_neg_mm') or {}).get('d')} mm; tường x 1,80 400 mm (góc cột 1/A lồi tới x 1,70 chỉ ở y −9,85…−9,80 → 300 mm sát tường lưng, ngang két nước) – đủ cho bồn 1 khối ≤ 400.",
        "Góc tắm x 0,15–1,00 × y −9,85…−9,00 có kính chữ L (T2-G08a y −9,00, T2-G08b x 1,00), lối vào góc; trong góc có hộp K1 450 × 300 (sau đề xuất) → sàn tắm còn ≈ 0,85 × 0,85 − 0,45 × 0,30; phễu PT-B Ø60 tại (0,60; −9,42).",
        f"Vòi trộn sen dời sang tường trục A (dx-cap-82, Q-C3): lạnh x 0,75 / nóng x 0,85, +{n(sm.get('cold',{}).get('aff'))} → {sm.get('fit_sen_cay')}. Bát sen 3D cũ (x 0,28–0,68) nằm trong hộp K1 mới.",
        "Lavabo trên tường sau T2-W01 (x 0,15) y −8,74…−8,06; xi phông XP-B-LAV (0,45; −8,40) nhận nước ngưng điều hòa B (dx-dh-70/71) – cần xi phông 2 ngả; lõi LK2-09 Ø60 ngay dưới.",
        "Ô thoáng OT-B-WC 600×600 bệ +1,95 trên tường sau ngay trên lavabo (y −8,65…−8,05) có quạt hút → gương tròn phải nằm dưới +1,90.",
        "Bình nóng lạnh B dời +0,10 m về y −9,53…−9,07 (cap-81) trên góc tắm, đầu chờ +1,76 trên tường sau; đầu nối điện +2,45 (0,17; −8,95).",
        "Trần thả +6,50 (2 900) – ống cấp B chạy +6,55/+6,60 trong trần. Bịt 4 ống WC3 cũ (BIT-24/25/26/28) trước khi cán sàn.",
        "Không khoan lõi mới trong dải dầm T1: D3/1 (x > 1,60), D1/A (y < −9,70), D5/1* (x < 0,30).",
    ]


def _cD(o, f):
    t = _t(f); sm = f.get('shower_mixer', {}); c = f['clear']
    return [
        f"Phòng {c['x_mm']} × {c['y_mm']} mm (x 0,125–2,37 × y −4,95…−3,55); dưới +{n(c.get('ledge_top_aff'))} m có tường chắn mái cũ T3-P01 (dày 200) → gờ 75 mm suốt tường sau, bề ngang thực ở chân {c.get('x_mm_below_ledge')} mm (x 0,20–2,37).",
        "Cửa cu_1 700 (cửa gỗ cũ tận dụng – nên thay nhựa/nhôm) ở vách T3-W28 x 2,37, bản lề (2,37; −3,65), mở VÀO WC (−x), quét x 1,67–2,37 × y −4,35…−3,65.",
        f"Bồn cầu: lưng tường chung D|E T3-W10 (y −4,95, ALC 100), quay +y, tim x {n(t.get('axis_value'))}; lõi {t.get('drain_ref')} Ø110 tại {xy(t.get('drain'))} → rough-in {t.get('rough_in_mm')} mm.",
        f"Bên trái bồn cầu là hộp S-AD (HG-K2-T3 dx-thoat-133, x 0,125–0,38 × y −4,95…−4,70, lòng thật x 0,20–0,38 vì T3-P01): tâm bồn cầu → mặt hộp {(t.get('side_neg_mm') or {}).get('d')} mm → bồn 1 khối ≈ 380–400 chạm hộp; bên phải còn {(t.get('side_pos_mm') or {}).get('d')} mm tới tủ lavabo – muốn dời tim bồn cầu sang +x phải khoan lại lõi (đề xuất MEP từng nêu dời +0,07).",
        f"Khu tắm ướt chung ngay TRƯỚC bồn cầu (x 0,17–0,95 × y −4,24…−3,57, vách kính cố định KT-WC-D x 0,95 dài 480 từ tường y −3,55); mặt bồn cầu cách vùng tắm {t.get('front_to_wet_zone_mm')} mm; phễu PT-D Ø60 tại (0,55; −4,05).",
        f"Vòi trộn sen trên vách ALC T3-W27 (y −3,55): lạnh dx-cap-104 x 0,50 / nóng dx-cap-109 x 0,66, +{n(sm.get('cold',{}).get('aff'))} → {sm.get('fit_sen_cay')}.",
        "Lavabo (tủ 750 × 480) trên tường T3-W10 x 1,50–2,25; xi phông XP-D-LAV (1,88; −4,75) +0,45 nhận nước ngưng D (dx-dh-78 rơi ở góc x 2,32 y −4,45) – xi phông 2 ngả; lõi LK3-03 Ø60 tại (1,55; −4,70) (né dầm D3/1).",
        "Bình nóng lạnh D treo trên bồn cầu (x 0,40–0,86, +1,80–2,30), đầu chờ +1,76 trong tường T3-W10; đầu nối điện +2,20 (0,97; −4,93). Ô thoáng WD-WC 600×600 bệ +1,95 trên tường sau (y −4,70…−4,10) có quạt hút.",
        "Công tắc (+1,25 đèn/quạt, +1,45 bình NL) và ổ cắm IP44 +1,25 TRONG WC trên vách T3-W28 (x 2,35) ở y −4,42 / −4,80 – ngay sau mép chốt cửa (cánh tới y −4,35), không bị cánh che; vùng tường x 2,37 từ y −4,95 tới −4,35 là chỗ duy nhất của vách cửa còn trống.",
        "Trần thả +9,80 (2 600). Không khoan lõi trong dải dầm mái cũ bên dưới: D3/1 (x 1,60–2,00), D7 (y > −3,90 khi x > 1,70), D5/1* (x < 0,30). Ống cấp D từ trần xuống chạy trong tường ALC 100 (T3-W10, T3-W27) – rãnh ALC nông, cân nhắc đi nổi/ốp hộp.",
    ]


def _cE(o, f):
    t = _t(f); sm = f.get('shower_mixer', {}); c = f['clear']
    return [
        f"Phòng {c['x_mm']} × {c['y_mm']} mm (x 5,26–6,66 × y −9,875…−7,35); dưới +{n(c.get('ledge_top_aff'))} m tường chắn mái cũ T3-P03 tạo gờ 75 mm suốt tường trục A → chiều dài thực ở chân {c.get('y_mm_below_ledge')} mm.",
        "Cửa T3-08 800 (mới, nhôm/nhựa) ở vách T3-W29 y −7,35, bản lề (5,31; −7,35), mở VÀO WC (−y), quét x 5,31–6,11 × y −8,15…−7,35.",
        f"Bồn cầu: lưng vách ALC T3-W14 (x 6,66, sau là WC G), quay −x, tim y {n(t.get('axis_value'))}; lõi {t.get('drain_ref')} Ø110 tại {xy(t.get('drain'))} → rough-in {t.get('rough_in_mm')} mm (không phải 300/400 chuẩn – chọn bồn cầu theo tâm xả hoặc cút lệch tâm). Hai bên: kính KT-WC-E {(t.get('side_neg_mm') or {}).get('d')} mm, tường/lavabo phía +y {(t.get('side_pos_mm') or {}).get('d')} mm.",
        "Khu tắm cuối phòng x 5,26–6,66 × y −9,875…−9,00 (1 400 × 850), kính cố định KT-WC-E y −9,00 x 5,96–6,64, lối vào 700 ở x 5,26–5,96; phễu PT-E Ø60 tại (5,60; −9,50).",
        f"Vòi trộn sen trên vách T3-W14: lạnh dx-cap-120 y −9,30 / nóng dx-cap-126 y −9,42, +{n(sm.get('cold',{}).get('aff'))} → {sm.get('fit_sen_cay')}.",
        "Lavabo góc x 6,21–6,66 × y −8,00…−7,50 trên vách T3-W15 – vách này giáp PHÒNG SERVER (sau lưng có tủ TĐ-C dx-dien-25 cách ống cấp 0,27 m, Q-C5 chưa chốt); xi phông XP-E-LAV (6,43; −7,75) nhận nước ngưng E (dx-dh-82/83); ống Ø42 đi hộp ốp chân tường 80 × 80 dọc x 6,62 tới lõi LK3-09 (6,40; −8,40) (TN-Q11).",
        "Bình nóng lạnh E trên khu tắm (x 5,30–5,85 × y −9,85…−9,60, +1,80–2,30), đầu chờ +1,76 trên tường trục A (y −9,895 – đục vào ALC ngoài + chắn mái, soát cấp đề nghị đi nổi ốp hộp sát tường: y −9,78 dưới +8,20).",
        "Không có cửa sổ: quạt hút âm trần dx-dien-324 (5,95; −8,85) ống Ø100 lên chụp mái P-QH1 (nhận cả ống WC G); đèn (5,95; −8,30). Công tắc ngoài cửa (6,25; −7,23); ổ cắm IP44 trong WC (6,40; −7,37) +1,25 cạnh gương.",
        "Trần thả +9,80 (2 600); trong trần có ống cấp VP, E, G, ống thông hơi TH3 và ống gió – không hạ trần thấp hơn.",
        "Không khoan lõi trong dải dầm D7 (y −8,35…−7,95), DM1/A (y < −9,70), D3/2 (x > 6,60).",
    ]


def _cG(o, f):
    t = _t(f); sm = f.get('shower_mixer', {}); c = f['clear']
    return [
        f"Phòng {c['x_mm']} × {c['y_mm']} mm (x 6,76–8,80 × y −9,875…−8,30); tường chắn mái cũ T3-P03 còn ở x 6,76–8,10 (gờ 75 mm tới +{n(c.get('ledge_top_aff'))} m so với sàn) – x 8,10–8,80 đã phá (KTT-A) nên mặt tường trục A ở chân bị so le (−9,80 / −9,875); chiều sâu thực ở chân {c.get('y_mm_below_ledge')} mm.",
        "Sàn WC G nằm trên 2 kết cấu: x 6,80–8,10 sê nô BTCT cũ (đáy ≈ +6,95, lấp tới +7,20 – mọi lõi xả G xuyên đáy sê nô) và x 8,10–8,80 tấm ALC 100 trên thép DP1/DP2/DP3/DS-A1 → KHÔNG đặt phễu/bồn cầu/lỗ xả ở dải x > 7,80 (dầm D5/8,1 x 7,90–8,10 + DP1). Vùng khoan được: x 7,00–7,80 × y −9,70…−8,30.",
        "Cửa cu_5 700 (cửa gỗ cũ tận dụng) ở vách T3-W31 x 8,80, bản lề (8,80; −8,40), mở VÀO WC (−x), quét x 8,10–8,80 × y −9,10…−8,40.",
        f"Bồn cầu: lưng tường trục A, quay +y, tim x {n(t.get('axis_value'))}; lõi {t.get('drain_ref')} Ø110 tại {xy(t.get('drain'))} → rough-in {t.get('rough_in_mm')} mm tính tới mặt ALC (−9,875) nhưng chỉ {t.get('rough_in_from_parapet_mm')} mm tới mặt tường chắn mái thực ở chân (−9,80); bồn cầu 3D hiện ăn 30 mm vào tường chắn mái.",
        f"Hộp K3 T3 (dx-thoat-136, x 7,44–7,68 × y −9,875…−9,58, tới trần +9,80) kẹp giữa bồn cầu và lavabo: tâm bồn cầu → hộp {(t.get('side_pos_mm') or {}).get('d')} mm; lavabo 3D x 7,70 cách hộp 20 mm; bên trái tường T3-W14 {(t.get('side_neg_mm') or {}).get('d')} mm.",
        f"Khu tắm x 6,76–7,50 × y −8,92…−8,30 (744 × 620 – nhỏ) sau vách kính KT-WC-G x 7,50; lối vào từ phía bồn cầu; mặt bồn cầu cách vùng tắm {t.get('front_to_wet_zone_mm')} mm; phễu PT-G Ø60 tại (7,15; −8,70) (lõi xuyên đáy sê nô).",
        f"Vòi trộn sen trên vách ALC T3-W14 (x 6,76; mặt sau là bồn cầu E): lạnh dx-cap-137 y −8,56 / nóng dx-cap-144 y −8,68, +{n(sm.get('cold',{}).get('aff'))} → {sm.get('fit_sen_cay')}. Vách T3-W17 (y −8,30) giáp phòng server: không đi ống nước trong vách này.",
        "Lavabo trên tường trục A x 7,70–8,40 (vắt qua chỗ so le x 8,10); xi phông XP-G-LAV (8,00; −9,62) +0,45; ống Ø42 xuống lớp lấp sê nô tới lõi LK3-16 (7,65; −9,55); đầu chờ nóng/lạnh trên tường trục A (y −9,895, soát cấp đề nghị đi nổi ốp hộp).",
        "Bình nóng lạnh G trên bồn cầu (x 6,97–7,43, +1,80–2,30), đầu chờ +1,76; đầu nối điện (6,86; −9,86) +2,42. Không cửa sổ: quạt hút âm trần (8,20; −8,60) ống Ø100 qua T3-W14 sang WC E lên mái; đèn (8,00; −8,80).",
        "Công tắc (+1,25/+1,45) và ổ cắm IP44 (+1,25) TRONG WC trên vách T3-W31 x 8,78 ở y −9,20 / −9,55 – ngoài cung cánh cửa (cánh tới y −9,10).",
        "Trần thả +9,80 (2 600); hộp K3 chỉ tới trần, trong trần có ống cấp VP Ø32, G, thông hơi TH3, ống gió.",
    ]


CONSTRAINTS = dict(A=_cA, B=_cB, D=_cD, E=_cE, G=_cG)


def main():
    res = dict(
        meta=dict(
            title='Hiện trạng + đề xuất MEP cho 5 WC căn hộ cho thuê (A, B, D, E, G) – dữ liệu cho bố trí FOTARI + gạch 60415',
            generated=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
            generator='3d/work/wc5/tools/extract_site.py',
            sources=dict(scene=SCENE + f" (generated {S['meta']['generated']})",
                         new_thoat=f'{MEP}/new_thoat.json ({TH["date"]})', new_cap=f'{MEP}/new_cap.json ({CA["date"]})',
                         new_dien=f'{MEP}/new_dien.json ({DI["date"]})', new_concept=f'{MEP}/new_concept.json',
                         new_dh=f'{MEP}/new_dh.json'),
            coords=S['meta']['coords']['x'] + ' | ' + S['meta']['coords']['y'] + ' | z tuyệt đối (T2 +3,600, T3 +7,200)',
            conventions=['toạ độ m; *_mm = mm; aff = cao độ so với sàn hoàn thiện WC (m)',
                         'mép đa giác phòng = mặt tường hoàn thiện theo mô hình (chưa trừ lớp ốp gạch)',
                         'cửa: swing_arc_poly = cánh mở 90° (hinge → đầu cánh đóng → cung → đầu cánh mở)',
                         'mep.* lấy nguyên id đề xuất 24/11 (dx-thoat-*, dx-cap-*, dx-dien-*, dx-dh-*) – CHỈ ĐỌC, không sửa',
                         'beams_below_floor.no_core_zone = mép dầm ± 0,10 m (quy tắc khoan lõi của đề xuất MEP)'],
            levels=dict(T2_ffl=3.6, T3_ffl=7.2, T2_wc_ceiling=6.5, T3_wc_ceiling=CO['key_heights']['T3_WC_ceiling'],
                        T2_beam_bottom=CO['key_heights']['T2_beam_bottom'], T3_slab_underside=7.1,
                        T3_heater=CO['key_heights']['T3_heater'], T3_shower_head=CO['key_heights']['T3_shower_head'],
                        T2_shower_head=CO['key_heights']['T2_shower_head'], seno_old_bottom_assumed=CO['key_heights']['seno_old_bottom_assumed']),
            floor_buildup=dict(
                T2_WC='S2 (HS2023): gạch 300 + vữa dốc 20 + chống thấm 3 lớp + BTCT 100 (sàn cũ); cốt hoàn thiện +3,600 (quy ước HS2023: mặt kết cấu vẽ trùng cốt hoàn thiện, lớp hoàn thiện 30–50 vẽ 1 nét)',
                T3_WC='Mái cũ → sàn T3: bóc vữa tạo dốc 20 + chống thấm cũ; chống thấm + cán tạo dốc 1 % dày 20–40 + gạch; KHÔNG nâng sàn (tải móng); cốt +7,200; sê nô x 6,80–8,10 lấp tới +7,20',
                T3_new_ALC='Sàn mới x ≥ 8,10 (một phần WC G): tấm ALC 100 trên thép DP/DS, đỉnh thép +7,050, hoàn thiện 50',
                slope=CO['key_heights']['T3_WC_floor_note'],
                current_tile='gạch 300×300 chống trơn (room info) – chủ nhà đổi sang 60415 (giả định 600×600, chờ xác nhận)'),
            check_images=[f'{ROOT}/wc5/check/site_{k}.png' for k in ('A', 'B', 'D', 'E', 'G')],
            cross_cutting=[
                'Tâm xả bồn cầu (rough-in) theo đề xuất MEP: A 300, B 400, D 305, E 350, G 425 tới mặt ALC (350 tới mặt tường chắn mái thực) – phải đối chiếu tâm xả bồn cầu 1 khối FOTARI (chưa có thông số) trước khi chốt; lệch → cút lệch tâm hoặc khoan lại lõi (báo KS kết cấu).',
                'Vòi trộn sen: tâm 2 đầu chờ nóng/lạnh A 100, B 100, E 120, G 120 mm (chỉ D 160 đạt) – sen cây FOTARI (củ sen gắn tường) cần 150 mm → sửa vị trí đầu chờ khi làm rãnh (không đổi tuyến ống).',
                'Lavabo A, B, D, E nhận nước ngưng điều hòa vào xi phông (dx-dh-66/67, 70/71, 78/79, 82/83): xi phông FOTARI phải là loại có cổ phụ (2 ngả) hoặc thêm tê nhận trước xi phông. G: nước ngưng về chậu bếp G (dx-dh-86/87), lavabo G không nhận.',
                'Cao độ xi phông lavabo đề xuất +0,45; đầu chờ lavabo +0,55; bồn cầu +0,20; sen +1,10; bình NL +1,76 (bình +1,80–2,30/2,42) – bàn đá treo + lavabo đặt bàn (mặt bàn ≈ +0,80–0,85) hợp với các cao độ này.',
                'Gạch 60415 (giả định 600×600) cho sàn dốc 1 % về phễu điểm: phải cắt chéo phong bì quanh phễu hoặc đổi sang phễu thu dài (không đổi vị trí lõi) – chiều rộng WC A chỉ 1 085 (1 viên + 485).',
                'Phễu thu FOTARI vuông (ảnh) – kiểm cổ ra Ø60 khớp lõi Ø90 hiện đề xuất (PT-* Ø60 lõi chống mùi).',
                'Gương/máng khăn: tránh ô thoáng bệ +1,95 (A, B, D – tường sau), bình NL (+1,80) và hộp gen; vách giáp phòng server (E: T3-W15, G: T3-W17) – không đi ống, chỉ treo vật nhẹ.',
                'Không sửa new_*.json – mọi thay đổi MEP do bố trí mới phải liệt kê thành danh sách đề nghị.'],
            owner_request='25/11 11:40Z “bố trí 5 nhà vệ sinh mới” (photo_2437 combo FOTARI 5.690.000đ/bộ) + 11:50Z “bố trí gạch nền nhà vệ sinh nhé” (photo_2438 gạch 60415)',
        ),
        wcs={},
    )
    for cfg in WCS:
        o = extract(cfg)
        analyze(o, cfg)
        res['wcs'][cfg['key']] = o
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print('wrote', OUT, os.path.getsize(OUT))


if __name__ == '__main__':
    main()
