#!/usr/bin/env python3
"""build_scene.py – scene.json for the online three.js viewer (owner 09/11: "dựng 1 site 3d để xem online").

Lô 113-114 B2-135 Hòa Quý, Đà Nẵng – cải tạo nhà 2 tầng → 3 tầng.

READ-ONLY inputs (never modified):
  ban_ve_2d/mat_bang/data/mat_bang_T1.json / _T2 / _T3   plan truth: wall footprints, doors (hinge/leaf), windows,
                                                          rooms, furniture, railings, stairs, site
  ban_ve_2d/data/kien_truc_2d.json                        model.walls z-profiles (base/top incl. sloped T3 tops) +
                                                          openings (s, z), slabs/beams/columns existing, roof,
                                                          stair, fence, glass roof, bay D, foundations, demolition
  khoi_luong/thep/v2510/khung_final.json                  144 steel members (khung 25/10 + fixes 05/11, 09/11 + 10/11 đan
                                                          thưa mái DAN-01…22 hộp 50×100×2 đặt nằm)
                                                          (old khoi_luong/thep/khung_thep.json is SUPERSEDED – not used)
  khoi_luong/bo_tri_tam/layout_results.json               roof ALC panels 'roof' (10/11: 232 pieces 1100×600×100 on the
                                                          lattice – the 158 long R-b panels 'roof_long' are GONE)
  khoi_luong/bo_tri_tam/geom_floors_roof.json             cross-check of roof functions (levels_1011) / F-T3 deck

10/11 đợt 2b (owner 09/11 23:11 + 10/11 00:04–00:07): R1 roof = one panel type 1100×600×100 on a lattice of box 50×100×2
laid flat @1 100 (roof surface +0,05, read from kien_truc_2d model.roof) · R2 window benches D/E top = window sill +8,050
(mat_bang_T3 furniture height 0,85) · R3 6 AC outdoor units on the roof rack GD-CN (mat_bang_T3 roof.ac_rack: legs, units;
wall-mounted units rejected) · R4 labels (T3-12 shared balcony, wall names, TH1/TH3 clash z) come from the rebuilt data.

OUTPUT: web3d/scene.json (+ check_T1.png, check_T2.png, check_T3.png, check_MAI.png top views)

Run:  ~/.pyenv/versions/3.10.15/bin/python3 build_scene.py
"""
import json
import math
import re
import os
import sys
import datetime
from collections import Counter, defaultdict

from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box as sbox, Point
from shapely.ops import unary_union

WORK = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work'
OUT_DIR = os.path.join(WORK, 'web3d')
P_MB = {f: os.path.join(WORK, f'ban_ve_2d/mat_bang/data/mat_bang_{f}.json') for f in ('T1', 'T2', 'T3')}
P_KT = os.path.join(WORK, 'ban_ve_2d/data/kien_truc_2d.json')
P_KF = os.path.join(WORK, 'khoi_luong/thep/v2510/khung_final.json')
P_LR = os.path.join(WORK, 'khoi_luong/bo_tri_tam/layout_results.json')
P_GF = os.path.join(WORK, 'khoi_luong/bo_tri_tam/geom_floors_roof.json')

FFL = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}
EPS = 1e-6


def load(p):
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


MB = {f: load(p) for f, p in P_MB.items()}
KT = load(P_KT)
KF = load(P_KF)
LR = load(P_LR)
GF = load(P_GF)
KTM = KT['model']

# external steel stair (đợt 2, 09/11 – C1): the SAME geometry module the 2D drawings use; it reads only
# layout_ADE/thang_sat/thang_sat_spec.json (owner-approved 09/11 21:09) – no stair dimension is typed here.
sys.path.insert(0, os.path.join(WORK, 'ban_ve_2d'))
import thang_sat_geom as TS  # noqa: E402  (read-only)


# ----------------------------------------------------------------------------------------------- helpers
def R(v):
    """round to mm, no -0.0"""
    r = round(float(v), 3)
    return 0.0 if r == 0 else r


def RL(seq):
    return [R(v) for v in seq]


def vnd(s):
    """decimal point → comma between digits only (keeps '..' ranges and ids)"""
    return re.sub(r'(?<=\d)\.(?=\d)', ',', s)


def bbox_pts(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def geoms(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for gg in g.geoms:
            out.extend(geoms(gg))
        return out
    if isinstance(g, Polygon):
        return [g]
    return []


def poly_out(pg):
    """shapely polygon -> {'o': outer, 'i': holes} (open rings, mm)"""
    o = [[R(x), R(y)] for x, y in list(pg.exterior.coords)[:-1]]
    hs = [[[R(x), R(y)] for x, y in list(h.coords)[:-1]] for h in pg.interiors]
    return o, hs


# 10/11 đợt 2b (R1): roof underside read from kien_truc_2d model.roof (ridge z_under 11,245 = 09/11 11,195 + 0,05 lattice) –
# no level typed here; cross-checked against geom_floors_roof roof.levels_1011 (panel_underside) below.
KRF = KTM['roof']
RIDGE_X = float(KRF['ridge']['x'])
Z_RIDGE_UNDER = float(KRF['ridge']['z_under'])
SL_REAR, SL_FRONT = KRF['slope_rear_pct'] / 100.0, KRF['slope_front_pct'] / 100.0
RISE = float(KRF.get('rise_m') or 0.0)                       # 0,05 – thickness of the flat 50×100 lattice
ROOF_REAR = (Z_RIDGE_UNDER - SL_REAR * RIDGE_X, SL_REAR)     # underside z = a + b*x  (x <= ridge)
ROOF_FRONT = (Z_RIDGE_UNDER + SL_FRONT * RIDGE_X, -SL_FRONT)  # underside z = a + b*x  (x >= ridge)
ROOF_T = 0.105                                    # ALC 100 + waterproofing 5 (KT top_fn)
PANEL_T = 0.100                                   # ALC panel only (panel layout view)


def roof_under(x):
    a, b = ROOF_REAR if x <= RIDGE_X else ROOF_FRONT
    return a + b * x


ROOF_LV_CHECK = []
for _lv in GF['roof'].get('levels_1011', []):
    _d = roof_under(_lv['x']) - _lv['panel_underside']
    ROOF_LV_CHECK.append(f"x {_lv['x']:.2f}: {roof_under(_lv['x']):.4f} vs GF {_lv['panel_underside']:.4f}")
    assert abs(_d) < 1.5e-3, ('roof underside ≠ geom_floors_roof levels_1011', _lv, roof_under(_lv['x']))
assert abs(Z_RIDGE_UNDER + ROOF_T - KRF['ridge']['z_top']) < 1e-3, 'ridge z_top ≠ z_under + 0,105'


# ----------------------------------------------------------------------------------------------- scene
class Scene:
    def __init__(self):
        self.nid = 0
        self.lists = defaultdict(list)
        self.notes = []
        self.flags = []

    def add(self, lst, obj):
        self.nid += 1
        o = {'id': self.nid}
        o.update(obj)
        self.lists[lst].append(o)
        return o


S = Scene()

# ----------------------------------------------------------------------------------------------- materials
MATERIALS = {
    # walls / structure
    'existing_brick': {'c': '#d9c7ad', 'name': 'Tường gạch hiện hữu – giữ'},
    'alc_new':        {'c': '#eef1f4', 'name': 'Tường / sàn ALC 100 xây mới (+ xây bịt)'},
    'rc':             {'c': '#a3a7ab', 'name': 'Bê tông cốt thép hiện hữu (cột, dầm, sàn)'},
    'rc_paint':       {'c': '#ccc5bb', 'name': 'Trụ BTCT trang trí sơn ngoài'},
    'glass':          {'c': '#9fd4ea', 'o': 0.32, 'name': 'Kính (cửa sổ, vách kính)'},
    'glass_frosted':  {'c': '#dfeef3', 'o': 0.6, 'name': 'Kính mờ (ô thoáng, WC)'},
    'pipe_box':       {'c': '#b8b2a6', 'name': 'Hộp gen kỹ thuật'},
    'alu_dark':       {'c': '#2e3135', 'name': 'Khung nhôm đen (cửa, vách kính)'},
    'steel':          {'c': '#3c4c5e', 'name': 'Thép hình / hộp sơn (khung 25/10)'},
    'steel_galv':     {'c': '#aab3bb', 'name': 'Xà gồ C mạ kẽm'},
    'steel_rod':      {'c': '#1f2328', 'name': 'Giằng thép tròn Ø16 / ty Ø12'},
    'steel_lattice':  {'c': '#4f7f3a', 'name': 'Đan thưa mái hộp 50×100×2 đặt nằm @1 100 (10/11 – đỡ tấm ALC mái)'},
    'steel_rack':     {'c': '#3c4c5e', 'name': 'Giá thép cục nóng GD-CN (hộp 50×50×3 – giả định, KS chốt)'},
    'railing':        {'c': '#26282b', 'o': 0.55, 'name': 'Lan can thép sơn đen (song đứng)'},
    'handrail':       {'c': '#1c1d1f', 'name': 'Lan can thép sơn đen (tay vịn, song đứng @120)'},
    'stair_old':      {'c': '#4b5357', 'name': 'Thang sắt hiện hữu (vẽ lại theo MB BTR 01/10/2025 + ảnh 09/11) – sơn đen'},
    'stair_new':      {'c': '#3e6a80', 'name': 'Thang sắt MỚI (thang trên, chiếu tới mới, đoạn trụ mới) – sơn đen'},
    'roof_alc':       {'c': '#c9ced3', 'name': 'Mái tấm ALC 1100×600×100 trên đan + chống thấm'},
    'roof_trim':      {'c': '#5a6470', 'name': 'Diềm / máng xối / ống thoát'},
    'floor_existing': {'c': '#cfc9bf', 'name': 'Nền / sàn hiện hữu'},
    'door_walnut':    {'c': '#6a4630', 'name': 'Cánh cửa gỗ óc chó'},
    'door_white':     {'c': '#f3f1ec', 'name': 'Cánh cửa laminate trắng'},
    'door_glass':     {'c': '#8fc6dd', 'o': 0.45, 'name': 'Cánh cửa kính khung nhôm'},
    'door_frame':     {'c': '#4a4038', 'name': 'Khuôn cửa'},
    'grille':         {'c': '#1e1f21', 'name': 'Song sắt / lam'},
    # furniture
    'furn_wood':      {'c': '#b98d5f', 'name': 'Nội thất gỗ'},
    'furn_soft':      {'c': '#8d9aa6', 'name': 'Sofa / nệm / vải'},
    'furn_white':     {'c': '#f6f6f4', 'name': 'Thiết bị vệ sinh / điện máy (trắng)'},
    'furn_dark':      {'c': '#2b2d30', 'name': 'TV / bếp từ / thiết bị tối màu'},
    'furn_stone':     {'c': '#d7d3cc', 'name': 'Mặt đá quầy bếp'},
    'furn_plant':     {'c': '#5f8f4e', 'name': 'Cây'},
    'furn_wet':       {'c': '#9fb7c4', 'name': 'Khu tắm (sàn dốc)'},
    # site
    'grass':          {'c': '#8fb874', 'name': 'Cỏ sân vườn −0,60'},
    'paving':         {'c': '#c2b8a8', 'name': 'Lối lát sân'},
    'ground':         {'c': '#d8cfb9', 'name': 'Đất trống xung quanh'},
    'road':           {'c': '#55595e', 'name': 'Đường'},
    'sidewalk':       {'c': '#bdb6aa', 'name': 'Vỉa hè'},
    'stone':          {'c': '#8b8a86', 'name': 'Ốp đá chẻ xám'},
    'granite':        {'c': '#6f7275', 'name': 'Ốp granite xám'},
    'breeze_block':   {'c': '#f2f0ea', 'name': 'Gạch hoa gió sơn trắng'},
    'gate_wood':      {'c': '#7a5232', 'name': 'Cổng gỗ nâu'},
    'planter':        {'c': '#a59f95', 'name': 'Bồn cây'},
    'tree':           {'c': '#4f7d3c', 'name': 'Cây xanh'},
    'water_tank':     {'c': '#d0d4d8', 'name': 'Bồn inox'},
    'pv':             {'c': '#1d2c4a', 'name': 'Pin mặt trời (theo v5 – chờ chốt)'},
    'ac_unit':        {'c': '#e9e9e6', 'name': 'Dàn nóng điều hoà trên giá mái GD-CN (chủ nhà chốt 09/11)'},
    'foundation':     {'c': '#8d8f91', 'name': 'Móng / giằng móng BTCT'},
    'demolish':       {'c': '#e0554a', 'o': 0.35, 'name': 'Phá dỡ / dời (bóng mờ)'},
}

FLAT_COLORS = {
    'Nhà chủ': '#f2dfb8', 'Ngoài nhà': '#cfe3c1', 'Căn A': '#c9e6d0', 'Căn B': '#cfdcf3', 'Văn phòng': '#f0d3d3',
    'Căn D': '#ded0f0', 'Căn E': '#cdeee6', 'Căn G': '#f5dcc0', 'Khu chung': '#e3e3e3',
}


# ----------------------------------------------------------------------------------------------- wall geometry
def clip_profile(profile, s0, s1):
    """profile [[s,z],...] (sorted by s, may contain vertical steps) -> points from s0..s1 with linear
    interpolation / extrapolation at the ends."""
    pts = [(float(p[0]), float(p[1])) for p in profile]
    if len(pts) == 1:
        return [(s0, pts[0][1]), (s1, pts[0][1])]

    def at(s):
        if s <= pts[0][0]:
            (a, za), (b, zb) = pts[0], pts[1]
        elif s >= pts[-1][0]:
            (a, za), (b, zb) = pts[-2], pts[-1]
        else:
            for (a, za), (b, zb) in zip(pts, pts[1:]):
                if a - EPS <= s <= b + EPS and b - a > EPS:
                    break
        if abs(b - a) < EPS:
            return zb
        return za + (zb - za) * (s - a) / (b - a)

    out = [(s0, at(s0))]
    for s, z in pts:
        if s0 + 1e-4 < s < s1 - 1e-4:
            out.append((s, z))
    out.append((s1, at(s1)))
    return out


def wall_poly_sz(s0, s1, base, top):
    b = clip_profile(base, s0, s1)
    t = clip_profile(top, s0, s1)
    ring = [(R(s), R(z)) for s, z in b] + [(R(s), R(z)) for s, z in reversed(t)]
    pg = Polygon(ring)
    if not pg.is_valid:
        pg = pg.buffer(0)
    return pg


def decompose_sz(pg):
    """(s,z) polygon(s) -> list of trapezoids (s0, s1, zb0, zb1, zt0, zt1) with vertical sides."""
    out = []
    polys = geoms(pg)
    if not polys:
        return out
    ss = set()
    for p in polys:
        for ring in [p.exterior] + list(p.interiors):
            for s, z in ring.coords:
                ss.add(round(s, 4))
    ss = sorted(ss)
    zmin = min(p.bounds[1] for p in polys) - 1
    zmax = max(p.bounds[3] for p in polys) + 1
    union = unary_union(polys)
    for a, b in zip(ss, ss[1:]):
        if b - a < 5e-4:
            continue
        strip = union.intersection(sbox(a, zmin, b, zmax))
        for g in geoms(strip):
            if g.area < 1e-6:
                continue
            ca = [z for s, z in g.exterior.coords if abs(s - a) < 2e-4]
            cb = [z for s, z in g.exterior.coords if abs(s - b) < 2e-4]
            if not ca or not cb:
                # fall back: bounds
                ca = cb = [g.bounds[1], g.bounds[3]]
            out.append([a, b, min(ca), min(cb), max(ca), max(cb)])
    # merge horizontally-adjacent identical boxes
    out.sort(key=lambda r: (round(r[2], 3), round(r[4], 3), r[0]))
    merged = []
    for r in out:
        if merged:
            m = merged[-1]
            if (abs(m[1] - r[0]) < 1e-4 and abs(m[2] - m[3]) < 1e-6 and abs(r[2] - r[3]) < 1e-6
                    and abs(m[4] - m[5]) < 1e-6 and abs(r[4] - r[5]) < 1e-6
                    and abs(m[2] - r[2]) < 1e-6 and abs(m[4] - r[4]) < 1e-6):
                m[1] = r[1]
                continue
        merged.append(list(r))
    # merge sloped pieces that continue linearly (same slope) – keeps piece count low
    merged.sort(key=lambda r: (r[0], r[2]))
    return merged


def rect_pieces_sz(region_rect, minus_rects):
    """rectangle minus rectangles in (s,z) -> list of (s0,s1,z0,z1)"""
    pg = sbox(*region_rect)
    for m in minus_rects:
        pg = pg.difference(sbox(*m))
    res = []
    for tr in decompose_sz(pg):
        res.append((tr[0], tr[1], min(tr[2], tr[3]), max(tr[4], tr[5])))
    return res


def hexa(axis, s0, s1, p0, p1, zb0, zb1, zt0, zt1):
    """axis 'x': s along x, p along y; axis 'y': s along y, p along x"""
    a = 0 if axis == 'x' else 1
    return [a, R(s0), R(s1), R(min(p0, p1)), R(max(p0, p1)), R(zb0), R(zb1), R(zt0), R(zt1)]


def boxr(x0, y0, z0, x1, y1, z1):
    return [R(min(x0, x1)), R(min(y0, y1)), R(min(z0, z1)), R(max(x0, x1)), R(max(y0, y1)), R(max(z0, z1))]


def sp_box(axis, s0, s1, p0, p1, z0, z1):
    """box given in wall coords -> world box"""
    if axis == 'x':
        return boxr(s0, p0, z0, s1, p1, z1)
    return boxr(p0, s0, z0, p1, s1, z1)


# ----------------------------------------------------------------------------------------------- opening kinds
def opening_class(kind):
    k = (kind or '').lower()
    if '(bịt)' in k:
        return 'infilled'
    if k.startswith('cắt hạ'):
        return 'parapet_cut'
    if 'lối thông' in k or k == 'opening':
        return 'passage'
    if 'song sắt' in k or 'lam' in k or 'grille' in k:
        return 'grille'
    if k.startswith('cửa đi') or k in ('door', 'swing', 'swing_single', 'swing_double_glass', 'sliding_double', 'pending'):
        return 'door'
    if 'vách kính' in k or 'kính cố định' in k or k == 'glass_wall':
        return 'glazing'
    if 'ô thoáng' in k or k == 'vent_high':
        return 'vent'
    if 'cửa sổ' in k or k == 'window':
        return 'window'
    return 'other'


# ----------------------------------------------------------------------------------------------- collect walls
KTW = {w['id']: w for w in KTM['walls']}


def wall_mat(fl, w_mb, w_kt):
    """material class"""
    if fl == 'T1' and w_mb is not None:
        cat = w_mb.get('cat')
        return {'brick_existing': 'existing_brick', 'alc100_new': 'alc_new', 'alc100_infill': 'alc_new',
                'glass': 'glass', 'glass_partition': 'glass', 'pipe_box': 'pipe_box', 'rc_column': 'rc'}.get(cat, 'existing_brick')
    if fl == 'T2' and w_mb is not None:
        h = w_mb.get('hatch')
        if w_mb.get('kind') in ('glass_partition', 'shower_glass') or h == 'KINH':
            return 'glass'
        return {'GACH': 'existing_brick', 'ALC': 'alc_new', 'BTCT': 'rc', 'XAM_NHAT': 'pipe_box'}.get(h, 'existing_brick')
    if fl == 'T3' and w_mb is not None:
        k = w_mb.get('kind')
        return {'alc100': 'alc_new', 'glass_wall': 'glass', 'glass_partition': 'glass', 'pipe_box': 'pipe_box',
                'parapet_existing': 'existing_brick'}.get(k, 'alc_new')
    # KT only
    m = (w_kt or {}).get('material', '').lower()
    st = (w_kt or {}).get('status')
    if 'kính' in m:
        return 'glass'
    if 'hộp gen' in m:
        return 'pipe_box'
    if st in ('new', 'infill') or 'alc' in m or 'aac' in m:
        return 'alc_new'
    return 'existing_brick'


wall_specs = []   # dicts: fl, ref, name, mat, status, axis, s0, s1, p0, p1, base, top, openings[], host, mb, kt

for fl in ('T1', 'T2', 'T3'):
    mb = MB[fl]
    for w in mb['walls']:
        k = KTW.get(w['id'])
        if fl == 'T1':
            x0, x1, y0, y1 = bbox_pts([p for poly in w['footprint'] for p in poly['outer']])
            axis = 'x' if w['run_axis'] == 'x' else 'y'
            host = w.get('host_wall')
        elif fl == 'T2':
            x0, x1, y0, y1 = bbox_pts(w['outline'])
            axis = w['axis']
            host = None
            if w['id'].endswith('-B'):
                host = w['id'][:-2]
        else:
            x0, x1, y0, y1 = w['rect']
            axis = w.get('axis') or ('x' if (x1 - x0) >= (y1 - y0) else 'y')
            host = None
        if axis == 'x':
            s0, s1, p0, p1 = x0, x1, y0, y1
        else:
            s0, s1, p0, p1 = y0, y1, x0, x1
        if k is not None:
            base, top = k['base'], k['top']
        else:
            if fl == 'T1':
                bt = w.get('base_top') or [0.0, 3.25]
                base, top = [[s0, bt[0]], [s1, bt[0]]], [[s0, bt[1]], [s1, bt[1]]]
            elif fl == 'T2':
                base, top = [[s0, w['z'][0]], [s1, w['z'][0]]], [[s0, w['z'][1]], [s1, w['z'][1]]]
            else:
                base, top = [[s0, w['z_base']], [s1, w['z_base']]], [[s0, w['z_top_min']], [s1, w['z_top_min']]]
        name = w.get('name_vi') or (k or {}).get('name_vi', '')
        st = w.get('status_vi') or w.get('status') or (k or {}).get('status_vi', '')
        wall_specs.append(dict(fl=fl, ref=w['id'], name=name, mat=wall_mat(fl, w, k), status=st,
                               material_txt=w.get('material') or (k or {}).get('material', ''),
                               axis=axis, s0=s0, s1=s1, p0=p0, p1=p1, base=base, top=top, host=host, mb=w, kt=k))

# KT walls that the plan JSONs keep in other lists (above cut / low walls / parapets below cut)
MB_IDS = {ws['ref'] for ws in wall_specs}
for wid, k in KTW.items():
    if wid in MB_IDS:
        continue
    if k['status'] == 'demolish':
        continue
    c, t = k['c'], k['t']
    s0, s1 = min(k['s']), max(k['s'])
    p0, p1 = c - t / 2, c + t / 2
    wall_specs.append(dict(fl=k['floor'], ref=wid, name=k['name_vi'], mat=wall_mat(k['floor'], None, k),
                           status=k.get('status_vi', ''), material_txt=k.get('material', ''), axis=k['axis'],
                           s0=s0, s1=s1, p0=p0, p1=p1, base=k['base'], top=k['top'], host=None, mb=None, kt=k))

# T2 pipe boxes (plan list) -> pipe_box walls
for pb in MB['T2'].get('pipe_boxes', []):
    x0, x1, y0, y1 = bbox_pts(pb['polygon'])
    axis = 'x' if (x1 - x0) >= (y1 - y0) else 'y'
    s0, s1, p0, p1 = (x0, x1, y0, y1) if axis == 'x' else (y0, y1, x0, x1)
    wall_specs.append(dict(fl='T2', ref=pb['id'], name='Hộp gen ' + pb['id'] + ' – ' + pb.get('status', ''),
                           mat='pipe_box', status=pb.get('status', ''), material_txt=pb.get('material', ''),
                           axis=axis, s0=s0, s1=s1, p0=p0, p1=p1, base=[[s0, 3.6], [s1, 3.6]],
                           top=[[s0, 7.1], [s1, 7.1]], host=None, mb=pb, kt=None))

# ---- openings per wall: KT openings ∪ plan windows/doors (matched by wall id)
OPEN = defaultdict(list)   # wall ref -> list of dict(id, kind, cls, s0, s1, z0, z1, src, rec)
for ws in wall_specs:
    k = ws['kt']
    if k:
        for o in k['openings']:
            OPEN[ws['ref']].append(dict(id=o['id'], kind=o['kind'], cls=opening_class(o['kind']),
                                        s0=min(o['s']), s1=max(o['s']), z0=o['z'][0], z1=o['z'][1],
                                        src='KT', rec=o))
    if ws['fl'] == 'T3' and ws['mb'] is not None and ws['kt'] is None:
        for o in ws['mb'].get('openings', []) or []:
            if isinstance(o, dict) and 's' in o and 'z' in o:
                OPEN[ws['ref']].append(dict(id=o['id'], kind=o.get('kind', ''), cls=opening_class(o.get('kind')),
                                            s0=min(o['s']), s1=max(o['s']), z0=o['z'][0], z1=o['z'][1], src='MB', rec=o))


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def add_mb_opening(wref, oid, kind, s0, s1, z0, z1, rec):
    lst = OPEN[wref]
    for o in lst:
        if o['id'] == oid:
            return o
        ov = overlap(s0, s1, o['s0'], o['s1'])
        if ov > 0.5 * min(s1 - s0, o['s1'] - o['s0']) and overlap(z0, z1, o['z0'], o['z1']) > 0.3 * (z1 - z0):
            o.setdefault('mb_ids', []).append(oid)
            if o['cls'] == 'door' and opening_class(kind) == 'door' and (abs(o['s0'] - s0) > 1e-3 or abs(o['s1'] - s1) > 1e-3):
                # plan (mat_bang) is the truth for the door position – the leaf is built from it
                S.notes.append(f"{wref}/{o['id']}: ô cửa theo mặt bằng {oid} s {s0:.3f}..{s1:.3f} (kien_truc_2d {o['s0']:.3f}..{o['s1']:.3f})")
                o['s0'], o['s1'] = s0, s1
            return o
    o = dict(id=oid, kind=kind, cls=opening_class(kind), s0=s0, s1=s1, z0=z0, z1=z1, src='MB', rec=rec)
    lst.append(o)
    return o


# plan windows
for w in MB['T1']['windows']:
    o = w['opening']
    s = [o['p0'][0], o['p1'][0]] if o['axis'] == 'x' else [o['p0'][1], o['p1'][1]]
    add_mb_opening(w['wall'], w['id'], w['kind'], min(s), max(s), w['sill_z'], w['head_z'], w)
for w in MB['T2']['windows']:
    add_mb_opening(w['wall_id'], w['id'], 'cửa sổ' if not w['id'].startswith('OT') else 'ô thoáng',
                   min(w['s']), max(w['s']), w['sill_abs'], w['head_abs'], w)
for w in MB['T3']['windows']:
    if w.get('kind') == 'window':
        add_mb_opening(w['wall'], w['id'], 'cửa sổ', min(w['s']), max(w['s']), w['sill_z'], w['head_z'], w)
# plan doors (voids only; leaves are built later)
for d in MB['T1']['doors']:
    o = d['opening']
    s = [o['p0'][0], o['p1'][0]] if o['axis'] == 'x' else [o['p0'][1], o['p1'][1]]
    add_mb_opening(d['wall'], d['id'], d['kind'], min(s), max(s), 0.0 + o.get('sill', 0.0), d['head_z'], d)
for d in MB['T2']['doors']:
    add_mb_opening(d['wall_id'], d['id'], 'door', min(d['opening_s']), max(d['opening_s']), 3.6, d['head_abs'], d)
for d in MB['T3']['doors']:
    add_mb_opening(d['wall'], d['id'], d['type'], min(d['s']), max(d['s']), 7.2, d['head_z'], d)

# infill walls -> void in host (so host + infill never overlap)
WS = {ws['ref']: ws for ws in wall_specs}
for ws in wall_specs:
    h = ws.get('host')
    if not h or h not in WS:
        continue
    zb = min(z for s, z in ws['base'])
    zt = max(z for s, z in ws['top'])
    covered = any(overlap(ws['s0'], ws['s1'], o['s0'], o['s1']) >= (ws['s1'] - ws['s0']) - 0.02
                  and o['z0'] <= zb + 0.02 and o['z1'] >= zt - 0.02 for o in OPEN[h])
    if not covered:
        OPEN[h].append(dict(id='VOID-' + ws['ref'], kind='ô bịt (xây bịt bằng ' + ws['ref'] + ')', cls='infilled',
                            s0=ws['s0'], s1=ws['s1'], z0=zb, z1=zt, src='infill', rec=None))
        S.notes.append(f"{h}: thêm ô trống cho tường bịt {ws['ref']} (tránh chồng khối)")

# ---- slab soffits for wall-top extension (walls drawn to beam bottom where a beam exists; else to slab soffit)
T2_SLAB = unary_union([sbox(s['x'][0], s['y'][0], s['x'][1], s['y'][1]) for s in KTM['slabs_existing']
                       if abs(s['z'][1] - 3.6) < 1e-6])
F_T3 = [nf for nf in KTM['new_floors'] if nf['id'] == 'F-T3'][0]      # 09/11 đợt 2: mép ban công T3 = DB2 x 15,90
X_BALC_T3 = F_T3['x'][1]
T3_SLAB = unary_union([sbox(0, -10, 8.1, 0), sbox(F_T3['x'][0], F_T3['y'][0], F_T3['x'][1], F_T3['y'][1])])
BEAM_FP = defaultdict(list)    # level top -> footprints
for b in KTM['beams_existing']:
    BEAM_FP[round(b['z'][1], 2)].append(sbox(b['x'][0], b['y'][0], b['x'][1], b['y'][1]))
for m in KF['members']:
    if m['role'] in ('main beam', 'secondary beam', 'edge beam') and abs(m['start'][2] - 7.2) < 1e-6:
        sec = KF['sections'][m['section']]
        (xa, ya, _), (xb, yb, _) = m['start'], m['end']
        hb = sec['b'] / 2000.0
        BEAM_FP[7.2].append(sbox(min(xa, xb) - (hb if xa == xb else 0), min(ya, yb) - (hb if ya == yb else 0),
                                 max(xa, xb) + (hb if xa == xb else 0), max(ya, yb) + (hb if ya == yb else 0)))
BEAM_U = {k: unary_union(v) for k, v in BEAM_FP.items()}

extended = []
for ws in wall_specs:
    if ws['mat'] == 'glass' or ws['fl'] not in ('T1', 'T2'):
        continue
    zt = [z for s, z in ws['top']]
    if len(set(round(z, 3) for z in zt)) != 1:
        continue
    zt = zt[0]
    if ws['fl'] == 'T1':
        lo, soffit, slab, lvl = 3.0, 3.5, T2_SLAB, 3.6
    else:
        lo, soffit, slab, lvl = 6.6, 7.1, T3_SLAB, 7.2
    if not (lo <= zt < soffit - 1e-3):
        continue
    fp = sbox(ws['s0'], ws['p0'], ws['s1'], ws['p1']) if ws['axis'] == 'x' else sbox(ws['p0'], ws['s0'], ws['p1'], ws['s1'])
    if fp.area <= 0 or fp.intersection(slab).area < 0.9 * fp.area:
        continue
    bu = BEAM_U.get(lvl)
    if bu is not None and fp.intersection(bu).area >= 0.5 * fp.area:
        continue
    ws['top'] = [[s, soffit] for s, z in ws['top']]
    ws['top_note'] = f'đỉnh tường {zt:.2f} → {soffit:.2f} (tới mặt dưới sàn – viewer)'
    extended.append(f"{ws['ref']} {zt:.2f}→{soffit:.2f}")
S.notes.append('Đỉnh tường kéo tới mặt dưới sàn (không có dầm phía trên): ' + ', '.join(extended))

# 10/11 đợt 2b (R1): T3 ALC wall tops stay on the 09/11 line (geom_walls wall_top_T3_fn); the roof panels now sit 0,05 higher
# on the lattice → a 50 mm slot between wall top and panel underside, filled on site (ALC cắt / vữa / PU – KT wall_gap_note).
# Viewer: profile points on the 09/11 underside line are drawn up to the new underside (no see-through slit), noted per wall.
gap_filled = []
if RISE > 0:
    for ws in wall_specs:
        if ws['fl'] != 'T3' or ws['mat'] == 'glass' or ws['kt'] is None:
            continue
        new_top, hit = [], 0
        for s, z in ws['top']:
            x = s if ws['axis'] == 'x' else (ws['p0'] + ws['p1']) / 2
            if abs(z - (roof_under(x) - RISE)) < 3e-3:
                new_top.append([s, z + RISE])
                hit += 1
            else:
                new_top.append([s, z])
        if hit:
            ws['top'] = new_top
            ws['top_note'] = (f'đỉnh tường ALC giữ như 09/11; khe {RISE * 1000:.0f} dưới tấm mái (giữa các thanh đan) chèn ALC cắt / vữa / PU '
                              f'– viewer vẽ liền tới mặt dưới tấm (+{RISE:.2f})').replace('.', ',')
            gap_filled.append(ws['ref'])
S.notes.append(f'10/11 R1 mặt mái +{RISE:.2f}: khe dưới tấm mái vẽ liền ở {len(gap_filled)} tường T3: ' + ', '.join(gap_filled))

# ---- build wall objects (pre-split pieces)
CLS_CODE = {'door': 'D', 'window': 'W', 'vent': 'V', 'glazing': 'G', 'infilled': 'I', 'passage': 'P',
            'parapet_cut': 'C', 'grille': 'L', 'other': 'O'}
for ws in wall_specs:
    s0, s1 = ws['s0'], ws['s1']
    pg = wall_poly_sz(s0, s1, ws['base'], ws['top'])
    zlo, zhi = pg.bounds[1], pg.bounds[3]
    ops = []
    for o in OPEN[ws['ref']]:
        a, b = max(o['s0'], s0), min(o['s1'], s1)
        if b - a < 1e-3:
            continue
        ops.append((a, b, max(o['z0'], zlo - 1), min(o['z1'], zhi + 1), o))
    solid = pg
    for a, b, z0, z1, o in ops:
        solid = solid.difference(sbox(a, z0, b, z1))
    pieces = []
    for tr in decompose_sz(solid):
        a, b, zb0, zb1, zt0, zt1 = tr
        if b - a < 1e-3 or max(zt0 - zb0, zt1 - zb1) < 1e-3:
            continue
        pieces.append(hexa(ws['axis'], a, b, ws['p0'], ws['p1'], zb0, zb1, zt0, zt1))
    t = ws['p1'] - ws['p0']
    # 09/11 đợt 2 (C3 – bỏ 2 cửa sảnh): append the C3 note to the card. 10/11 (R4f): the stale name_vi of T2-W04 / T3-W19 is
    # fixed upstream (build_arch WALL_NAME_FIX → "y −4,10..−0,15", "x 7,95–8,85") – the viewer-side rename is no longer needed.
    c3 = next((n for n in ((ws.get('mb') or {}).get('note') or '', (ws.get('kt') or {}).get('note') or '') if '09/11 đợt 2 (C3)' in n), '')
    if c3:
        c3 = c3[c3.index('09/11 đợt 2 (C3)'):].split(' (chủ nhà 09/11')[0].rstrip(' .;') + ' (chủ nhà 09/11 21:01–21:05)'
    info = f"{ws['ref']} – {ws['name']} | {ws['material_txt']} | {ws['status']} | dày {round(t*1000)} mm, dài {s1 - s0:.2f} m"
    if ws.get('top_note'):
        info += ' | ' + ws['top_note']
    if c3:
        info += ' | ' + c3
    if not pieces:
        S.notes.append(f"{ws['ref']}: vách kính toàn ô – hình học nằm ở windows (kính + khung), tường không có khối đặc")
    obj = dict(fl=ws['fl'], cat='wall', mat=ws['mat'], ref=ws['ref'], name=ws['name'], st=ws['status'], t=R(t),
               ax=ws['axis'], run=[R(s0), R(s1)], across=[R(ws['p0']), R(ws['p1'])], h=pieces,
               op=[[R(a), R(b), R(z0), R(z1), CLS_CODE[o['cls']], o['id']] for a, b, z0, z1, o in ops], info=info)
    ws['obj'] = S.add('walls', obj)
    ws['ops'] = ops

# ----------------------------------------------------------------------------------------------- windows / glazing
GLAZE_CLS = ('window', 'vent', 'glazing')


def frame_bars(axis, a, b, z0, z1, pc, depth, w=0.05, sill=True):
    bars = []
    p0, p1 = pc - depth / 2, pc + depth / 2
    bars.append(sp_box(axis, a, a + w, p0, p1, z0, z1))
    bars.append(sp_box(axis, b - w, b, p0, p1, z0, z1))
    bars.append(sp_box(axis, a, b, p0, p1, z1 - w, z1))
    if sill:
        bars.append(sp_box(axis, a, b, p0, p1, z0, z0 + w))
    return bars


win_count = 0
for ws in wall_specs:
    axis = ws['axis']
    pc = (ws['p0'] + ws['p1']) / 2
    t = ws['p1'] - ws['p0']
    door_rects = [(a, z0, b, z1) for a, b, z0, z1, o in ws['ops'] if o['cls'] == 'door']
    for a, b, z0, z1, o in ws['ops']:
        cls = o['cls']
        rec = o.get('rec') or {}
        if cls == 'grille':
            bars = []
            n = max(2, int(round((b - a) / 0.12)))
            for i in range(n + 1):
                sc = a + (b - a) * i / n
                bars.append(sp_box(axis, sc - 0.01, sc + 0.01, pc - 0.01, pc + 0.01, z0, z1))
            bars.append(sp_box(axis, a, b, pc - 0.02, pc + 0.02, z1 - 0.04, z1))
            bars.append(sp_box(axis, a, b, pc - 0.02, pc + 0.02, z0, z0 + 0.04))
            S.add('windows', dict(fl=ws['fl'], cat='window', mat='grille', ref=o['id'], wall=ws['ref'],
                                  name=f"{o['id']} – {o['kind']}", b=bars,
                                  info=f"{o['id']} – {o['kind']} ({b - a:.2f} × {z1 - z0:.2f} m) – tường {ws['ref']}"))
            continue
        if cls not in GLAZE_CLS:
            continue
        frosted = ('mờ' in json.dumps(rec, ensure_ascii=False)[:600]) or cls == 'vent'
        # panes: opening minus door openings (glass walls with doors)
        minus = [(max(da, a), dz0, min(db, b), dz1) for da, dz0, db, dz1 in door_rects
                 if overlap(da, db, a, b) > 1e-3 and overlap(dz0, dz1, z0, z1) > 1e-3]
        panes = []
        for pa, pb, pz0, pz1 in rect_pieces_sz((a, z0, b, z1), minus):
            gt = 0.012
            panes.append(sp_box(axis, pa, pb, pc - gt / 2, pc + gt / 2, pz0, pz1))
        fd = min(0.08, max(t, 0.04) + 0.01)
        bars = frame_bars(axis, a, b, z0, z1, pc, fd)
        fr = rec.get('frame') or {}
        mull = list(fr.get('mullions_s') or rec.get('mullions_s') or [])
        if not mull and 'mullions_y' in rec:
            mull = list(rec['mullions_y'])
        trans = list(fr.get('transoms_z') or [])
        for ms in mull:
            if a + 0.03 < ms < b - 0.03:
                # skip mullion parts inside a door opening
                for sa, sb, sz0, sz1 in rect_pieces_sz((ms - 0.025, z0, ms + 0.025, z1), minus):
                    bars.append(sp_box(axis, sa, sb, pc - fd / 2, pc + fd / 2, sz0, sz1))
        for tz in trans:
            if z0 + 0.03 < tz < z1 - 0.03:
                for sa, sb, sz0, sz1 in rect_pieces_sz((a, tz - 0.02, b, tz + 0.02), minus):
                    bars.append(sp_box(axis, sa, sb, pc - fd / 2, pc + fd / 2, sz0, sz1))
        label = o['id']
        mbrec = None
        for wl in (MB[ws['fl']]['windows'] if ws['fl'] in MB else []):
            if wl['id'] == o['id'] or wl['id'] in o.get('mb_ids', []):
                mbrec = wl
        desc = (mbrec or {}).get('label') or (mbrec or {}).get('tag') or ''
        typ = (mbrec or {}).get('type_vi') or o['kind']
        info = f"{label} – {typ} | {b - a:.2f} × {z1 - z0:.2f} m, bệ {z0 - FFL.get(ws['fl'], 0):.2f} | tường {ws['ref']}"
        if desc:
            info = desc + ' – ' + info
        g = S.add('windows', dict(fl=ws['fl'], cat='window', mat='glass_frosted' if frosted else 'glass', ref=o['id'],
                                  wall=ws['ref'], kind=cls, name=f"{label} – {typ}", b=panes, info=info))
        S.add('windows', dict(fl=ws['fl'], cat='window', mat='alu_dark', ref=o['id'], wall=ws['ref'], kind='frame',
                              part_of=g['id'], name=f"{label} – khung", b=bars, info=info))
        win_count += 1

# ----------------------------------------------------------------------------------------------- doors
def door_mat(txt):
    t = (txt or '').lower()
    if 'kính' in t and 'cường lực' in t:
        return 'door_glass'
    if 'kính' in t and ('nhôm' in t and 'gỗ' not in t):
        return 'door_glass'
    if 'óc chó' in t or 'gỗ cũ' in t or 'go_cua' in t or 'cánh gỗ' in t or ('gỗ' in t and 'công nghiệp' not in t):
        return 'door_walnut'
    return 'door_white'


def leaf_obj(fl, ref, name, info, mat, hinge, latch, wall_axis, wall_c, wall_t, z0, z1, open_vec=None, lt=0.04):
    """closed leaf as thin box, flush with the wall face where the hinge sits"""
    hx, hy = hinge
    lx, ly = latch
    if wall_axis == 'x':     # wall runs along x at y=c
        face = hy
        inward = 1.0 if wall_c > face else -1.0
        pa, pb = face, face + inward * lt
        b = boxr(min(hx, lx), pa, z0, max(hx, lx), pb, z1)
        closed = (lx - hx, 0.0)
    else:
        face = hx
        inward = 1.0 if wall_c > face else -1.0
        pa, pb = face, face + inward * lt
        b = boxr(pa, min(hy, ly), z0, pb, max(hy, ly), z1)
        closed = (0.0, ly - hy)
    sgn = None
    if open_vec is not None:
        cr = closed[0] * open_vec[1] - closed[1] * open_vec[0]
        sgn = 1 if cr > 0 else -1
    return dict(fl=fl, cat='door', mat=mat, ref=ref, name=name, b=[b], hinge=[R(hx), R(hy)], swing=sgn, info=info)


door_leaves = 0
door_frames = 0
# T1
for d in MB['T1']['doors']:
    o = d['opening']
    mat = door_mat(d['material'])
    if d['kind'] == 'swing_double_glass':
        mat = 'door_glass'
    info = f"{d['label']} – {d['name_vi']} | {d['kind_vi']} | {d['material']} | {d['status']}"
    z1 = d['head_z'] - 0.01
    for op_ in OPEN[d['wall']]:     # leaf stops under a fixed transom (e.g. D3: cửa 2,50 + ô kính cố định 2,50–3,25)
        if (op_['id'] == d['id'] or d['id'] in op_.get('mb_ids', [])) and op_['z1'] < d['head_z'] - 1e-3:
            z1 = op_['z1'] - 0.01
    if d['kind'] == 'sliding_double':
        s = sorted([o['p0'][1], o['p1'][1]]) if o['axis'] == 'y' else sorted([o['p0'][0], o['p1'][0]])
        mid = (s[0] + s[1]) / 2
        wc = o['wall_c']
        for i, (a, b, off) in enumerate([(s[0], mid + 0.03, -0.025), (mid - 0.03, s[1], 0.025)]):
            bx = sp_box(o['axis'], a, b, wc + off - 0.012, wc + off + 0.012, 0.01, z1)
            S.add('doors', dict(fl='T1', cat='door', mat='door_glass', ref=d['id'], name=f"{d['label']} (cánh lùa {i + 1})",
                                b=[bx], slide=[R(-(b - a) * 0.9 if i == 0 else (b - a) * 0.9)], info=info))
            door_leaves += 1
        continue
    for i, lf in enumerate(d['leaves']):
        if not lf.get('hinge'):
            continue
        ov = lf.get('open_dir')
        lo = leaf_obj('T1', d['id'], d['label'] + (f' (cánh {i + 1})' if len(d['leaves']) > 1 else ''), info, mat,
                      lf['hinge'], lf['closed_end'], o['axis'], o['wall_c'], o['wall_t'], 0.01, z1,
                      open_vec=ov, lt=0.025 if mat == 'door_glass' else 0.04)
        S.add('doors', lo)
        door_leaves += 1
# T2
for d in MB['T2']['doors']:
    mat = door_mat(d['leaf_vi'])
    info = f"{d['label']} – {d['type_vi']} | {d['leaf_vi']} | {d['status_vi']} | mở vào {d.get('swing_into', '')}"
    ov = (d['leaf_open_end'][0] - d['hinge'][0], d['leaf_open_end'][1] - d['hinge'][1])
    lo = leaf_obj('T2', d['id'], d['label'], info, mat, d['hinge'], d['leaf_closed_end'], d['wall_axis'], d['wall_c'],
                  d['wall_t'], 3.61, d['head_abs'] - 0.01, open_vec=ov, lt=0.025 if mat == 'door_glass' else 0.04)
    S.add('doors', lo)
    door_leaves += 1
# T3
for d in MB['T3']['doors']:
    info = f"{d['tag']} – {d['name_vi']} | {d['type_vi']} | {d['material']} | {d['status']}"
    if d['type'] == 'opening':
        continue
    mat = door_mat(d['material'])
    lo = leaf_obj('T3', d['id'], d['tag'], info, mat, d['hinge'], d['latch'], d['wall_axis'], d['wall_c'], d['wall_t'],
                  7.21, d['head_z'] - 0.01, open_vec=d['open_dir'], lt=0.04)
    S.add('doors', lo)
    door_leaves += 1

# door frames (khuôn) on solid walls (not on glass walls – their frame comes from the glazing)
for ws in wall_specs:
    if ws['mat'] == 'glass':
        continue
    axis = ws['axis']
    pc = (ws['p0'] + ws['p1']) / 2
    t = ws['p1'] - ws['p0']
    for a, b, z0, z1, o in ws['ops']:
        if o['cls'] not in ('door', 'passage'):
            continue
        bars = frame_bars(axis, a, b, z0, z1, pc, t + 0.01, w=0.04, sill=False)
        S.add('doors', dict(fl=ws['fl'], cat='door', mat='door_frame', ref=o['id'], kind='frame', wall=ws['ref'],
                            name=f"{o['id']} – khuôn", b=bars,
                            info=f"{o['id']} – ô {o['kind']} {b - a:.2f} × {z1 - z0:.2f} m | tường {ws['ref']}"))
        door_frames += 1

# ----------------------------------------------------------------------------------------------- slabs / floors
def add_slab(lst, fl, ref, name, mat, pg, z_bottom, t, info, plane=None, cat='slab', **extra):
    pl = plane if plane is not None else [R(z_bottom), 0.0, 0.0]
    for g in geoms(pg):
        o, hs = poly_out(g)
        obj = dict(fl=fl, cat=cat, mat=mat, ref=ref, name=name, p={'o': o, 'i': hs, 'pl': pl, 't': R(t)}, info=info)
        obj.update(extra)
        S.add(lst, obj)


# T1 ground floor (NEN-*), minus lowered rear yard
nen = unary_union([sbox(m['x'][0], m['y'][0], m['x'][1], m['y'][1]) for m in KTM['misc_boxes'] if m['id'].startswith('NEN')])
sansau = [m for m in KTM['misc_boxes'] if m['id'] == 'SAN-SAU'][0]
nen = nen.difference(sbox(sansau['x'][0], sansau['y'][0], sansau['x'][1], sansau['y'][1]))
add_slab('slabs', 'T1', 'NEN-T1', 'Nền tầng 1 ±0,000', 'floor_existing', nen, -0.15, 0.15,
         'Nền tầng 1 ±0,000 (hiện hữu – phủ SPC mới; phòng khách tôn nền tuỳ chọn)')
add_slab('slabs', 'T1', 'SAN-SAU', sansau['name_vi'], 'paving',
         sbox(sansau['x'][0], sansau['y'][0], sansau['x'][1], sansau['y'][1]), sansau['z'][0], sansau['z'][1] - sansau['z'][0],
         sansau['name_vi'])

# T2 RC slabs (+ hole) and stair-hole infill
for s in KTM['slabs_existing']:
    if s['cat'] != 'san_btct':
        continue
    pg = sbox(s['x'][0], s['y'][0], s['x'][1], s['y'][1])
    # S-T2-BC (lối đi T2): 09/11 đợt 2 – mép x 15,90 suốt chiều dài (MB BTR lối 900); the v5 notch 15,60 / 15,90 (old
    # stair model) is gone – kien_truc_2d gives the rectangle x 15,00–15,90, used as is.
    for h in s.get('holes', []):
        pg = pg.difference(sbox(h['x'][0], h['y'][0], h['x'][1], h['y'][1]))
    fl = 'T2' if s['z'][1] < 5 else 'T3'
    add_slab('slabs', fl, s['id'], s['name_vi'], 'rc', pg, s['z'][0], s['z'][1] - s['z'][0],
             f"{s['id']} – {s['name_vi']} | dày {s['thickness_mm']} | {s['status']} {('– ' + s['note']) if s.get('note') else ''}")
s_khoi = [s for s in KTM['slabs_existing'] if s['id'] == 'S-T2-KHOI'][0]
hole = s_khoi['holes'][0]
for nf in KTM['new_floors']:
    if nf['id'] == 'F-T2-ST':        # 12/11 sân thượng PK – vẽ riêng (dốc) ở khối mái/sân thượng PK bên dưới
        continue
    pg = sbox(nf['x'][0], nf['y'][0], nf['x'][1], nf['y'][1])
    fl = 'T2' if nf['z'][1] < 5 else 'T3'
    if nf['id'] == 'F-T2-LT':
        pg = pg.intersection(sbox(hole['x'][0], hole['y'][0], hole['x'][1], hole['y'][1]))
    for nt in nf.get('notches') or []:          # 16/11 hành lang 1,0 m: khấc mép tấm quanh trụ trang trí TRU-KTT-4
        pg = pg.difference(sbox(nt['x'][0], nt['y'][0], nt['x'][1], nt['y'][1]))
    add_slab('slabs', fl, nf['id'], nf['name_vi'], 'alc_new', pg, nf['z'][0], nf['z'][1] - nf['z'][0],
             f"{nf['id']} – {nf['name_vi']} | {nf['material']}"
             + (' | ' + '; '.join(f"khấc {nt['id']}: {nt['note']}" for nt in nf['notches']) if nf.get('notches') else ''))
# sê nô (old gutter strip, to be filled) – shown as RC block under the old roof slab
seno = [s for s in KTM['slabs_existing'] if s['id'] == 'SE-NO'][0]
S.add('beams', dict(fl='T3', cat='beam', mat='rc', ref='SE-NO', name=seno['name_vi'],
                    b=[boxr(seno['x'][0], seno['y'][0], seno['z'][0], seno['x'][1], seno['y'][1], 7.1)],
                    info=f"SE-NO – {seno['name_vi']} | {seno['note']}"))
# bay D console
bay = KTM['bay_D']
cz = bay['console']
S.add('slabs', dict(fl='T3', cat='slab', mat='rc', ref='CONSOLE-D', name='Console hộp kính D',
                    b=[boxr(cz['x'][0], cz['y'][0], cz['z'][0], cz['x'][1], cz['y'][1], cz['z'][1])],
                    info=f"{bay['id']} – {bay['name_vi']} | {cz['material']} | {bay['note']}"))

# ----------------------------------------------------------------------------------------------- RC beams / columns
for b in KTM['beams_existing']:
    top = b['z'][1]
    fp = sbox(b['x'][0], b['y'][0], b['x'][1], b['y'][1])
    slab = T2_SLAB if top < 5 else T3_SLAB
    soffit = 3.5 if top < 5 else 7.1
    fl = 'T2' if top < 5 else 'T3'
    under = fp.intersection(slab)
    rest = fp.difference(slab)
    boxes = []
    for g in geoms(under):
        x0, y0, x1, y1 = g.bounds
        boxes.append(boxr(x0, y0, b['z'][0], x1, y1, soffit))
    for g in geoms(rest):
        x0, y0, x1, y1 = g.bounds
        if (x1 - x0) * (y1 - y0) > 1e-4:
            boxes.append(boxr(x0, y0, b['z'][0], x1, y1, top))
    S.add('beams', dict(fl=fl, cat='beam', mat='rc', ref=b['id'], name=f"Dầm {b['type']} {b['size_mm']}", b=boxes,
                        info=f"{b['id']} – dầm BTCT {b['type']} {b['size_mm']} | {b['status']} | {b.get('note', '')} | nguồn {b['source']}"))

INFL = 0.003
for c in KTM['columns_existing']:
    if c['status'] == 'phá dỡ':
        continue
    z0, z1 = c['z']
    segs = []
    if z0 < 3.6 - 1e-6:
        segs.append(('T1', z0, min(z1, 3.6)))
    if z1 > 3.6 + 1e-6:
        segs.append(('T2', max(z0, 3.6), z1))
    for fl, a, b in segs:
        if b - a < 0.01:
            continue
        S.add('columns', dict(fl=fl, cat='column', mat='rc', ref=c['id'], name=f"Cột {c['type']} {c['size_mm']}",
                              b=[boxr(c['x'][0] - INFL, c['y'][0] - INFL, a, c['x'][1] + INFL, c['y'][1] + INFL, b)],
                              info=f"Cột {c['id']} – {c['type']} {c['size_mm']} | thép {c.get('rebar', '?')} | {c['status']} | z {z0:+.2f}→{z1:+.2f} | {c.get('note', '')}"))
for fn in KTM['decorative_frame']['fins']:
    S.add('columns', dict(fl='T2', cat='column', mat='rc_paint', ref=fn['id'], name=fn['name_vi'],
                          b=[boxr(fn['x'][0], fn['y'][0], fn['z'][0], fn['x'][1], fn['y'][1], fn['z'][1])],
                          info=f"{fn['id']} – {fn['name_vi']} | {fn['status']} | {fn['note']}"))

# ----------------------------------------------------------------------------------------------- steel frame
SEC = KF['sections']
steel_sections = {}
for k, s in SEC.items():
    steel_sections[k] = dict(product=s['product'], kind=s['kind'], b=s['b'], h=s['h'], t=s.get('t'),
                             tw=s.get('tw'), tf=s.get('tf'), lip=s.get('lip'), kg_m=s['kg_m'], desc=s.get('desc', ''))
ROLE_FL = {'T2': 'T2', 'T3': 'T3', 'MAI': 'MAI'}
steel_kg = 0.0
lat_n, lat_kg, lat_m = 0, 0.0, 0.0
# 10/11 (R4a): decisions still open for the owner / engineer (khung_final owner_decisions_1011.pending_owner_engineer) → steel card
PENDING = {}
for _p in (KF.get('owner_decisions_1011') or {}).get('pending_owner_engineer', []):
    for _t in re.findall(r'[A-Z]{1,3}-[A-Z0-9*]+', _p.split(':')[0]):
        PENDING[_t] = _p
for m in KF['members']:
    sec = SEC[m['section']]
    xs, ys, zs = m['start']
    xe, ye, ze = m['end']
    vertical = abs(xs - xe) < 1e-6 and abs(ys - ye) < 1e-6
    role = m['role']
    h = sec['h'] / 1000.0
    off = 0.0
    top_rule = ''
    fl = m['part']
    if vertical:
        off = 0.0
        if role == 'column' and m['part'] == 'T2':
            fl = 'T2'
        elif role == 'column':
            fl = 'T3'
        else:
            fl = 'MAI'
    elif m.get('pk_group'):                                         # 11/11 mái phòng khách T1 (MAI-PK-T1): line = đỉnh thép = mặt dưới tấm
        fl = 'T2'   # 11/11 21:51 chủ nhà "bỏ luôn cái mái alc khi xem tầng 1, vướng k xem đc" → thuộc nhóm T2 (ẩn khi xem T1)
        off = -(sec['b'] / 2000.0) if sec['kind'] == 'L' else -h / 2
        top_rule = ('đỉnh thép = mặt dưới tấm ALC sân thượng PK (mặt gạch − 0,15; dốc 1,67 % ra mặt tiền)' if m.get('pk_group') == 'SAN-THUONG-PK'
                    else 'đỉnh thép = mặt dưới tấm ALC mái phòng khách (dốc 2 % ra mặt tiền)')
    elif sec['kind'] == 'rod':
        off = 0.0
        fl = 'T3' if min(zs, ze) < 8.0 else 'MAI'     # GT1–GT8 = giằng tường đứng trong tầng 3
    else:
        z_line = min(zs, ze)
        if abs(zs - 7.2) < 1e-6 and abs(ze - 7.2) < 1e-6:          # T3 deck: steel top = ALC deck underside 7,10
            top = 7.1
            off = (top - 7.2) - h / 2
            fl = 'T3'
            top_rule = 'đỉnh thép = mặt dưới sàn ALC +7,10'
        elif abs(zs - 3.6) < 1e-6 and abs(ze - 3.6) < 1e-6:        # T2 stair-hole infill: top under ALC 3,50
            off = (3.5 - 3.6) - h / 2
            fl = 'T2'
            top_rule = 'đỉnh thép = mặt dưới tấm ALC bịt ô thang +3,50'
        else:                                                      # roof: line = top of steel
            off = -h / 2
            fl = 'MAI'
            top_rule = 'đỉnh thép = đường cao độ bản vẽ (đường đầu cột)'
        if sec['kind'] == 'L':
            off = (7.1 - 7.2) - (sec['b'] / 2000.0) if abs(zs - 7.2) < 1e-6 else -(sec['b'] / 2000.0)
            if abs(zs - 3.6) < 1e-6:
                off = (3.5 - 3.6) - sec['b'] / 2000.0
    st = [R(xs), R(ys), R(zs + off)]
    en = [R(xe), R(ye), R(ze + off)]
    kg = m.get('kg') or 0.0
    steel_kg += kg
    extra = ''
    if role == 'lattice':
        # 10/11 R1: DAN-xx line = TOP of the flat 50×100 bar (đường đầu cột + 0,05 = mặt dưới tấm) → same rule as the roof frame
        top_rule = 'đỉnh thanh = đường đầu cột 25/10 + 0,05 (mặt 100 lên trên, cao 50); tấm ALC 1100 gác 2 thanh, mạch trên thanh'
        lat_n += 1
        lat_kg += kg
        lat_m += m['length_m']
        on = ', '.join(m.get('supports_below') or [])
        extra = (f" | nằm trên {on}" if on else '') + (f" | cắt tại chân {'/'.join(m['cut_at_post'])}" if m.get('cut_at_post') else '')
    if m['tag'] in PENDING:
        extra += ' | CHỜ CHỐT (chủ nhà / KS): ' + PENDING[m['tag']]
    mat = 'steel_rod' if sec['kind'] == 'rod' else ('steel_galv' if sec['kind'] == 'C' else ('steel_lattice' if role == 'lattice' else 'steel'))
    S.add('steel', dict(fl=fl, cat='steel', mat=mat,
                        ref=m['tag'], tag=m['tag'], role=role, group=m['group'], part=m['part'], sec=m['section'],
                        section=m['section_product'], kind=sec['kind'], bh=[sec['b'], sec['h']], start=st, end=en,
                        zoff=R(off), kg=R(kg), L=R(m['length_m']), status=m.get('status', ''),
                        info=f"{m['tag']} – {m['section_product']} | {m['group']} | L {m['length_m']:.2f} m | {kg:.1f} kg | {m.get('status', '')}"
                             + (f" | {top_rule}" if top_rule else '') + extra))

# ----------------------------------------------------------------------------------------------- roof
roof_planes = KTM['roof']['planes']
LRR = LR['roof']                       # 10/11: 1 loại tấm 1100×600×100 trên đan (schema 'roof', thay 'roof_long')
KLAT = KRF.get('lattice') or {}
ROOF_BUILDUP = ' / '.join(f"{b['layer'].split(' (')[0].split(' + ')[0]} ({b['t_mm']} mm)" for b in KRF.get('buildup', []))
for pl in roof_planes:
    a, bx = ROOF_REAR if pl['id'] == 'R-REAR' else ROOF_FRONT
    pg = Polygon(pl['polygon_plan'])
    add_slab('roof', 'MAI', pl['id'], pl['name_vi'], 'roof_alc', pg, None, ROOF_T,
             vnd(f"{pl['id']} – {pl['name_vi']} | dốc {pl['slope_pct']} % ({pl['slope_dir']}) | {pl['plan_m2']} m² bằng / {pl['sloped_m2']} m² dốc"
             f" | tấm ALC 1100×600×100 (1 loại tấm cả nhà – chủ nhà 10/11 00:04–00:07), 1100 dọc y gác 2 thanh đan, 600 theo dốc"
             f" | đan hộp 50×100×2 đặt nằm @1 100 trên xà gồ C200 / DN – mặt mái +{RISE:.2f} so với 09/11 (mặt dưới tấm nóc {Z_RIDGE_UNDER:.3f})"
             f" | cấu tạo (trên → dưới): {ROOF_BUILDUP}"),
             plane=[round(a, 5), round(bx, 5), 0.0], cat='roof')
# side fascia (diềm) – rule: from z(x) − 0.15 to z_top(x) + 0.03
for fz in KTM['roof']['side_fascia']:
    y = fz['y']
    x0, x1 = fz['x']
    p0, p1 = (y, y + 0.02) if y > -5 else (y - 0.02, y)
    pieces = []
    cuts = sorted(set([x0, x1] + ([6.8] if x0 < 6.8 < x1 else [])))
    for a, b in zip(cuts, cuts[1:]):
        pieces.append(hexa('x', a, b, p0, p1, roof_under(a) - 0.15, roof_under(b) - 0.15,
                           roof_under(a) + ROOF_T + 0.03, roof_under(b) + ROOF_T + 0.03))
    S.add('roof', dict(fl='MAI', cat='roof', mat='roof_trim', ref=fz['id'], name='Diềm mái ' + fz['id'], h=pieces,
                       info=f"{fz['id']} – diềm mái thép sơn/tôn (giả định cao ~0,28) | {KTM['roof']['fascia_rule']}"))
for gt in KTM['roof']['gutters']:
    S.add('roof', dict(fl='MAI', cat='roof', mat='roof_trim', ref=gt['id'], name='Máng xối ' + gt['id'],
                       b=[boxr(gt['x'][0], gt['y'][0], gt['z'][0], gt['x'][1], gt['y'][1], gt['z'][1])],
                       st=gt.get('status', ''), proposal=('đề xuất' in gt.get('status', '')),
                       info=f"{gt['id']} – máng xối | {gt.get('status', '')} | {gt['source']}"))
# downpipes
for dp in MB['T3']['roof']['downpipes']:
    x, y = dp['xy']
    if 'z' in dp:
        z0, z1 = dp['z']
    else:
        z0 = -0.6 if x > 0 else -0.6
        gz = [g['z'][0] for g in KTM['roof']['gutters'] if g['x'][0] - 0.3 <= x <= g['x'][1] + 0.3 and g['y'][0] - 0.3 <= y <= g['y'][1] + 0.3]
        z1 = gz[0] if gz else roof_under(min(max(x, -0.2), 16.2))
    S.add('roof', dict(fl='MAI', cat='roof', mat='roof_trim', ref=dp['id'], name='Ống thoát ' + dp['id'],
                       c=[[R(x), R(y), R(z0), R(z1), R(dp['d_mm'] / 2000.0)]], st=dp['status'],
                       proposal=('đề xuất' in dp['status']),
                       info=f"{dp['id']} – ống thoát nước mái D{dp['d_mm']} | {dp['status']} | {dp.get('flag', dp.get('note', ''))}"))
# T1 living room roof – 11/11 (chủ nhà 18:31 "pk mới! trên lợp tấm alc, thêm thép từ bên kia qua"): ALC roof MAI-ALC-PK (kien_truc_2d
# model.roof_T1_PK) replaces the glass roof MAI-KINH-PK (kept in kien_truc_2d as superseded for the old 2D sheets – not drawn here).
# 12/11 (chủ nhà 11/11 23:52 photo_2199 "lát gạch sân thượng luôn, đưa lan can ra"): mái ALC PK → SÂN THƯỢNG lát gạch ở cốt T2 (kien_truc_2d
# model.terrace_T2_PK; roof_T1_PK = bí danh cùng dict): tấm ALC dốc theo thép DST (mặt dưới = đỉnh thép), lớp hoàn thiện 50 (gạch 600 + keo + vữa +
# màng chống thấm, mat 'paving'), máng + ống ở mép trước (fl T2). Phòng T2-15 (mat_bang_T2) vẽ mặt gạch ngoài trời (Vật liệu) theo mặt phẳng dốc.
TER = KTM.get('terrace_T2_PK')
PKR = None if TER else KTM.get('roof_T1_PK')
PK_PIECES = [q for q in LRR['pieces'] if q['zone'] == 'R-PK-T1']
if TER:
    tx0, tx1 = TER['x']
    ty0, ty1 = TER['y']
    t_fall = TER['fall_pct'] / 100.0
    t_zu0, t_za0, t_zf0 = TER['z_underside'][0], TER['z_alc_top'][0], TER['z_finish'][0]
    t_bu = ' / '.join(f"{b['layer'].split(' (')[0].split(',')[0]} {b['t_mm']}" for b in TER['buildup'])
    t_steel = ', '.join(f"{q['tag']} {q['section']} x {q['x']:.2f}".replace('.', ',') for q in TER['steel'])
    add_slab('slabs', 'T2', TER['id'], 'Sân thượng PK – tấm ALC 100 (trên dầm thép DST)', 'alc_new', sbox(tx0, ty0, tx1, ty1), None, PANEL_T,
             vnd(f"{TER['id']} – {TER['name_vi']} | {TER['status']} | tấm ALC 1100×600×100 (1 loại tấm cả nhà) dọc x NHỊP ĐƠN 1,10 gác 2 dầm, hàng 600 dọc y: "
                 f"{TER['panels']['n']} tấm ({TER['panels']['full']} nguyên; khoang {'/'.join(str(c) for c in TER['panels']['cells_mm'])}, "
                 f"hàng {'/'.join(str(r_) for r_ in TER['panels']['rows_mm'])}) | mặt dưới ALC = đỉnh thép {TER['z_underside'][0]:+.2f} → {TER['z_underside'][1]:+.2f} "
                 f"| dầm thép: {t_steel} ({TER['steel_kg']:.1f} kg) – xem lớp Khung thép | gối: " + '; '.join(TER['supports_rc'])
                 + f" | tải sàn: ALC {TER['loads']['alc']} + hoàn thiện {TER['loads']['finishes']} + hoạt tải {TER['loads']['live']} kPa, võng L/250"
                 + " | thay mái ALC PK 11/11 (MPK) và mái kính"),
             plane=[round(t_zu0 + t_fall * tx0, 5), round(-t_fall, 6), 0.0])
    add_slab('slabs', 'T2', TER['id'] + '-HT', 'Sân thượng PK – lớp hoàn thiện (gạch 600 ngoài trời + vữa + chống thấm)', 'paving', sbox(tx0, ty0, tx1, ty1),
             None, TER['finish_t'],
             vnd(f"{TER['id']}-HT – mặt gạch {TER['z_finish'][0]:+.2f} (mép hành lang x {tx0:.2f}) → {TER['z_finish'][1]:+.2f} (mép trước x {tx1:.2f}), dốc "
                 f"{TER['fall_pct']:.2f} % ra máng xối mặt tiền | cấu tạo (trên → dưới, mm): {t_bu} | chống thấm: {TER['waterproofing']} | "
                 f"{TER['corridor_step']} | thoát nước: {TER['drainage']['edge']}; {TER['drainage']['gutter']}; {TER['drainage']['downpipe']} | "
                 f"{TER['drainage']['scupper']} | {TER['fins']}"),
             plane=[round(t_za0 + t_fall * tx0, 5), round(-t_fall, 6), 0.0])
    gt_ = TER['gutter']
    S.add('roof', dict(fl='T2', cat='roof', mat='roof_trim', ref=TER['id'] + '-MANG', name='Máng xối sân thượng phòng khách',
                       b=[boxr(gt_['x'][0], gt_['y'][0], gt_['z'][0], gt_['x'][1], gt_['y'][1], gt_['z'][1])],
                       info=vnd(f"{TER['id']}-MANG – máng xối tôn/inox mép trước sân thượng x {gt_['x'][0]:.2f}–{gt_['x'][1]:.2f}, đáy {gt_['z'][0]:+.2f} / miệng "
                                f"{gt_['z'][1]:+.2f}, dốc về {gt_['fall_to']}, treo mặt ngoài dầm biên DST-04 | nước mặt sân tràn mép (nẹp nhỏ giọt) vào máng | mới 12/11")))
    dp_ = gt_['downpipe']
    S.add('roof', dict(fl='T2', cat='roof', mat='roof_trim', ref=TER['id'] + '-ONG', name='Ống thoát sân thượng phòng khách',
                       c=[[R(dp_['xy'][0]), R(dp_['xy'][1]), R(dp_['z'][0]), R(dp_['z'][1]), R(dp_['d_mm'] / 2000.0)]],
                       info=vnd(f"{TER['id']}-ONG – ống thoát nước sân thượng D{dp_['d_mm']} xuống sân vườn (x {dp_['xy'][0]:.2f}; y {dp_['xy'][1]:.2f}) | "
                                f"{TER['drainage']['scupper']}")))
elif PKR:
    px0, px1 = PKR['x']
    py0, py1 = PKR['y']
    pk_slope = PKR['slope_pct'] / 100.0
    pk_zu = lambda x: PKR['z_underside'][0] - pk_slope * (x - px0)       # noqa: E731  mặt dưới tấm (= đỉnh dầm MPK)
    add_slab('roof', 'T2', PKR['id'], PKR['name_vi'], 'roof_alc', sbox(px0, py0, px1, py1), None, ROOF_T,
             vnd(f"{PKR['id']} – {PKR['name_vi']} | {PKR['status']} | mặt trên {PKR['z_top'][0]:+.2f} (x {px0:.2f}) → {PKR['z_top'][1]:+.2f} "
                 f"(x {px1:.2f}), dốc {PKR['slope_pct']:.0f} % ra mặt tiền → máng + ống Ø{PKR['gutter']['downpipe']['d_mm']} | "
                 f"{PKR['panels']['n']} tấm ALC 1100×600×100 ({PKR['panels']['full']} nguyên; khoang {'/'.join(str(c) for c in PKR['panels']['cells_mm'])}, "
                 f"hàng {'/'.join(str(r_) for r_ in PKR['panels']['rows_mm'])}) | dầm thép: "
                 + ', '.join(f"{q['tag']} {q['section']} x {q['x']:.2f}" for q in PKR['steel'])
                 + f" ({sum(q['kg'] for q in PKR['steel']):.1f} kg) – xem lớp Khung thép | gối: " + '; '.join(PKR['supports_rc'])
                 + f" | {PKR['buildup']} | thay mái kính MAI-KINH-PK"),
             plane=[R(PKR['z_underside'][0] + pk_slope * px0), R(-pk_slope), 0.0], cat='roof')
    gt_ = PKR['gutter']
    S.add('roof', dict(fl='T2', cat='roof', mat='roof_trim', ref=PKR['id'] + '-MANG', name='Máng xối mái phòng khách',
                       b=[boxr(gt_['x'][0], gt_['y'][0], gt_['z'][0], gt_['x'][1], gt_['y'][1], gt_['z'][1])],
                       info=f"{PKR['id']}-MANG – máng xối tôn/inox mép mái phòng khách x {gt_['x'][0]:.2f}–{gt_['x'][1]:.2f}, dốc về {gt_['fall_to']}, "
                            f"treo trên dầm biên MPK-04 | mới 11/11"))
    dp_ = gt_['downpipe']
    S.add('roof', dict(fl='T2', cat='roof', mat='roof_trim', ref=PKR['id'] + '-ONG', name='Ống thoát mái phòng khách',
                       c=[[R(dp_['xy'][0]), R(dp_['xy'][1]), R(dp_['z'][0]), R(dp_['z'][1]), R(dp_['d_mm'] / 2000.0)]],
                       info=f"{PKR['id']}-ONG – ống thoát nước mái phòng khách D{dp_['d_mm']} xuống sân vườn (x {dp_['xy'][0]:.2f}; y {dp_['xy'][1]:.2f}) | mới 11/11"))
    pkp, pkinfo = [], []
    for pc_ in PK_PIECES:
        x0, x1, y0, y1 = pc_['x0'], pc_['x1'], pc_['y0'], pc_['y1']
        zb0, zb1 = pk_zu(x0), pk_zu(x1)
        pkp.append(hexa('x', x0 + 0.004, x1 - 0.004, y0 + 0.004, y1 - 0.004, zb0, zb1, zb0 + PANEL_T, zb1 + PANEL_T))
        kind = 'nguyên tấm 1100×600' if pc_['full'] else '; '.join(
            ([f"cắt ngang còn {pc_['l_mm']}"] if pc_['l_mm'] < 1100 else []) + ([f"xẻ dọc còn rộng {pc_['h_mm']}"] if pc_['rip'] else [])) or 'tấm cắt'
        pkinfo.append([pc_['id'], pc_['l_mm'], pc_['h_mm'], 'mái phòng khách T1 (tấm dọc x gác dầm MPK)', pc_['row'], pc_['cell'], kind])
    S.add('roof_panels', dict(fl='T2', cat='roof_panels', mat='roof_alc', ref='ALC-MAI-PK', name=f"Tấm ALC mái phòng khách ({len(pkp)} tấm)",
                              h=pkp, pi=pkinfo,
                              info=vnd(f"Mái phòng khách T1 R-PK-T1: {len(pkp)} mảnh tấm ALC 1100×600×100 (1 loại tấm cả nhà) – 1100 dọc x xuôi dốc gác 2 dầm "
                                       f"MPK (mỗi đầu tựa ≥ 47,5), hàng 600 dọc y | {PKR['panels']['full']} nguyên | chủ nhà 11/11 18:31")))
else:
    gr = KTM['glass_roof']
    gx0, gx1 = gr['x']
    gy0, gy1 = gr['y']
    gz_hi, gz_lo = gr['z'][1], gr['z'][0]
    slope = (gz_hi - gz_lo) / (gx1 - gx0)
    add_slab('roof', 'T1', gr['id'], gr['name_vi'], 'glass', sbox(gx0, gy0, gx1, gy1), None, 0.02,
             f"{gr['id']} – {gr['name_vi']} | {gr['status']} | z {gz_lo}–{gz_hi} (dốc ra vườn – giả định)",
             plane=[R(gz_hi - 0.02 + slope * gx0), R(-slope), 0.0], cat='roof')
    raf = []
    for ry in gr['rafters_y']:
        yy0, yy1 = max(gy0, ry - 0.025), min(gy1, ry + 0.025)
        raf.append(hexa('x', gx0, gx1, yy0, yy1, gz_hi - 0.12, gz_lo - 0.12, gz_hi - 0.02, gz_lo - 0.02))
    eb = gr['edge_beam']
    S.add('roof', dict(fl='T1', cat='roof', mat='alu_dark', ref=gr['id'] + '-XA', name='Xà nhôm mái kính', h=raf,
                       b=[boxr(eb['x'][0], gy0, eb['z'][0], eb['x'][1], gy1, eb['z'][1])],
                       info=f"{gr['id']} – xà nhôm ~1,02 m + dầm mép x {eb['x'][0]}–{eb['x'][1]}"))

# roof ALC panel layout (optional layer "Tấm ALC mái từng tấm" – shown instead of the solid roof planes).
# 10/11 R1: layout_results 'roof' – 232 pieces of the ONE panel type 1100×600×100: x0/x1 = plan (along the slope, 600 → 599 plan),
# y0/y1 = 1100 (or 650 at the two party edges) bearing on 2 lattice bars, joints on the bars, not staggered.
ZONE_VI = {'R-SAU': 'mái dốc sau', 'R-TRUOC-D': 'mái vươn che hộp kính D', 'R-TRUOC-G': 'mái trước khu G + hành lang + ban công'}
g = 0.004
rp, pinfo = [], []
pc_count = Counter()
for pc_ in LRR['pieces']:
    if pc_['zone'] == 'R-PK-T1':          # 11/11: mái phòng khách T1 – vẽ riêng ở trên (fl T1, hàm mái PK)
        continue
    x0, x1, y0, y1 = pc_['x0'], pc_['x1'], pc_['y0'], pc_['y1']
    zb0, zb1 = roof_under(x0 + 1e-6), roof_under(x1 - 1e-6)
    rp.append(hexa('x', x0 + g, x1 - g, y0 + g, y1 - g, zb0, zb1, zb0 + PANEL_T, zb1 + PANEL_T))
    cuts = []
    if pc_['l_mm'] < 1100:
        cuts.append(f"cắt ngang còn {pc_['l_mm']} (khoang mép ranh)")
    if pc_['rip']:
        cuts.append(f"xẻ dọc còn rộng {pc_['h_mm']} (hàng sát nóc)")
    if pc_['notch']:
        cuts.append('khoét quanh chân giá bồn ' + '/'.join(pc_['notch_at']))
    kind = 'nguyên tấm 1100×600' if pc_['full'] else '; '.join(cuts) or 'tấm cắt'
    pc_count['full' if pc_['full'] else 'cut'] += 1
    # compact per-panel record for the tap card: [id, l_mm, h_mm, zone text, row, cell, kind]
    pinfo.append([pc_['id'], pc_['l_mm'], pc_['h_mm'], ZONE_VI.get(pc_['zone'], pc_['zone']), pc_['row'], pc_['cell'], kind])
assert len(rp) + len(PK_PIECES) == LRR['tot']['panels'] == len(LRR['pieces']), 'roof panel count'
_bs = ', '.join(f"{k} ×{v}" for k, v in LRR['by_size'].items())
S.add('roof_panels', dict(fl='MAI', cat='roof_panels', mat='roof_alc', ref='ALC-MAI',
                          name=f"Tấm ALC mái 1100×600×100 ({len(rp)} tấm mái T3)", h=rp, pi=pinfo,
                          info=vnd(f"Mái 1 loại tấm ALC 1100×600×100 (chủ nhà 10/11 00:04 \"chỉ 1 loại tấm thôi\", \"1100x600x100 nhé\"): "
                                   f"{LRR['tot']['panels']} mảnh ({LRR['tot']['full']} nguyên + {LRR['tot']['cut']} cắt)"
                                   f" | cả nhà {int(LR['grand']['KF']['panels_all'])} tấm 1 loại (tường {int(LR['grand']['KF']['panels_wall'])} / sàn "
                                   f"{int(LR['grand']['KF']['panels_floor'])} / mái {int(LR['grand']['KF']['panels_roof'])})"
                                   f" | 1100 dọc y gác 2 thanh đan hộp 50×100×2 nằm @1 100 (mạch 5 đúng tim thanh → tựa 47,5 mỗi đầu – NCC xác nhận gối tối thiểu; không so le), 600 theo dốc"
                                   f" | mảnh: {_bs} | mạch y "
                                   + ' / '.join(f"{v:.2f}".replace('-', '−') for v in LRR['joints_y'])
                                   + f" | đặt {LRR['tot']['area_ordered']:.2f} m², lắp {LRR['tot']['placed']:.2f} m², hao {LRR['tot']['waste_pct']:.1f} %"
                                   f" | đan {KLAT.get('n_members', lat_n)} thanh, {KLAT.get('length_m', 0):.2f} m, {KLAT.get('kg', 0):.1f} kg – xem lớp Khung thép")))

S.lists['roof_panels'].sort(key=lambda o: o['fl'] != 'MAI')      # 11/11: tấm mái T3 trước (viewer đọc roof_panels[0] cho chú thích nút)
# roof equipment: tank, PV, AC rack (proposal)
tank = MB['T3']['roof']['tank']
S.add('equipment', dict(fl='MAI', cat='equipment', mat='water_tank', ref=tank['id'], name=tank['name_vi'],
                        c=[[R(tank['center'][0]), R(tank['center'][1]), R(tank['stand_top_z'] + 0.02),
                            R(tank['top_z']), R(tank['d'] / 2)]],
                        info=f"{tank['id']} – {tank['name_vi']} | Ø{tank['d']} cao {tank['height']} | {tank['status']} | {tank['over_rooms']}"))
pv = MB['T3']['roof']['pv']
pvh = []
for x0, x1, y0, y1 in pv['panels']:
    zb0, zb1 = roof_under(x0) + ROOF_T + 0.1, roof_under(x1) + ROOF_T + 0.1
    pvh.append(hexa('x', x0, x1, y0, y1, zb0, zb1, zb0 + 0.04, zb1 + 0.04))
S.add('equipment', dict(fl='MAI', cat='equipment', mat='pv', ref=pv['id'], name=pv['name_vi'], h=pvh, proposal=True,
                        info=f"{pv['id']} – {pv['name_vi']} | {pv['n']} tấm {pv['panel_size_m'][0]}×{pv['panel_size_m'][1]} | {pv['status']} | {pv['note']}"))
# 10/11 R3 (chủ nhà 09/11 23:11 "nóng lạnh sau nhà hoặc lên nóc" → TRÊN MÁI): rack GD-CN + 6 outdoor units from mat_bang_T3
# roof.ac_rack – same boxes as the 2D sheets (ve_ban_ve.ac_boxes): legs □50 on DAN-06 / DM-B2 (x 2,90 / 3,90 / 4,90, y −5,00),
# 3 cross arms along y, 2 runners along x (y −4,80 / −5,40) under the units, units 800×300×unit_h on the rack top (top_z).
# The wall-mounted units of the v8 model (roof.ac_rack.wall_mounted_rejected – outside the lot line) are NOT drawn.
ac = MB['T3']['roof']['ac_rack']
AC_TOP = ac['top_z']
AC_H = ac.get('unit_h', 0.55)
ax0, ax1, ay0, ay1 = ac['rect']
rack, collars = [], []
for lg in ac['legs']:
    x, y = lg['xy']
    rack.append(boxr(x - 0.025, y - 0.025, lg['z'][0], x + 0.025, y + 0.025, AC_TOP - 0.10))      # chân □50
    rack.append(boxr(x - 0.025, ay0, AC_TOP - 0.10, x + 0.025, ay1, AC_TOP - 0.05))                # tay ngang dọc y
    zr_ = roof_under(x) + ROOF_T
    collars.append(boxr(x - 0.06, y - 0.06, zr_ - 0.01, x + 0.06, y + 0.06, zr_ + 0.08))           # chụp chống thấm
for yy in (-4.80, -5.40):
    rack.append(boxr(ax0, yy - 0.025, AC_TOP - 0.05, ax1, yy + 0.025, AC_TOP))                     # thanh đỡ dọc x
pipes = ac.get('pipes') or {}
AC_DEC = ac.get('decision', '')
S.add('equipment', dict(fl='MAI', cat='equipment', mat='steel_rack', ref=ac['id'], name='Giá thép cục nóng GD-CN trên mái',
                        b=rack + collars, badge='CHỦ NHÀ CHỐT 09/11',
                        # card shows the first 6 parts → status, pipes, ladder, legs/flashing, steel first; full texts after
                        info=vnd(f"{ac['id']} – Giá thép cục nóng điều hoà trên mái – {len(ac['units'])} dàn "
                                 + ' / '.join(u['flat'] for u in ac['units'])
                                 + f" | {ac['status']}"
                                 f" | ống gas T3 – {pipes.get('T3', '')}; T2 – {pipes.get('T2', '')}"
                                 f" | {ac.get('access', '')}"
                                 f" | {len(ac['legs'])} chân □50 trên {ac['legs'][0].get('on', '')} (x "
                                 + ' / '.join(f"{lg['xy'][0]:.2f}" for lg in ac['legs'])
                                 + f"), mặt giá +{AC_TOP:.3f}; xuyên mái: {ac['penetration']}"
                                 f" | thép giá ≈ {ac.get('steel_est_kg', 0):.1f} kg ({ac.get('steel_est_m', 0):.2f} m) – {ac.get('steel_note', '')}"
                                 f" | tải: {ac.get('load_check', '')} | nước ngưng: {pipes.get('condensate', '')} | {ac['support']} | {AC_DEC}")))
FLAT_AC = {'A': 'căn A (T2)', 'B': 'căn B (T2)', 'VP': 'văn phòng (T2)', 'D': 'căn D (T3)', 'E': 'căn E (T3)', 'G': 'căn G (T3)'}
for u in ac['units']:
    x0, x1, y0, y1 = u['rect']
    uh = u.get('h', AC_H)
    ub = boxr(x0, y0, AC_TOP, x1, y1, AC_TOP + uh)
    # fan grille (mặt quạt) on the blowing face: square ≈ 0,42 at the left part of the 800 face
    sgn = 1 if '+y' in u.get('faces', '') else -1
    fy = y1 if sgn > 0 else y0
    fx0 = x0 + 0.08
    grille = boxr(fx0, fy, AC_TOP + uh / 2 - 0.21, fx0 + 0.42, fy + 0.006 * sgn, AC_TOP + uh / 2 + 0.21)
    via = pipes.get('T3' if u['flat'] in ('D', 'E', 'G') else 'T2', '')
    flat_txt = FLAT_AC.get(u['flat'], u['flat'])
    info = vnd(f"{u['label']} – Dàn nóng điều hoà {flat_txt} (gán căn: gợi ý) | 800 × 300 × {uh * 1000:.0f} (cao giả định) trên giá GD-CN, "
            f"đáy dàn +{AC_TOP:.3f} | {u.get('faces', '')} | ống gas: {via} | {ac['status']}")
    S.add('equipment', dict(fl='MAI', cat='equipment', mat='ac_unit', ref=u['label'], name=f"Dàn nóng {u['label']} – {flat_txt}",
                            b=[ub], badge='CHỦ NHÀ CHỐT 09/11', info=info))
    S.add('equipment', dict(fl='MAI', cat='equipment', mat='grille', ref=u['label'] + '-QUAT', name=f"Mặt quạt dàn nóng {u['label']}",
                            b=[grille], info=info))
AC_REJECTED = [w['id'] for w in ac.get('wall_mounted_rejected', [])]
S.notes.append(f"R3 cục nóng trên mái GD-CN (chủ nhà 09/11 23:11): {len(ac['units'])} dàn + {len(ac['legs'])} chân, mặt giá +{AC_TOP:.3f}; "
               f"dàn treo tường v8 KHÔNG vẽ ({', '.join(AC_REJECTED)} – {ac.get('wall_mounted_why', '')[:80]}…)")

# ----------------------------------------------------------------------------------------------- stairs (external steel stair)
# 09/11 đợt 2 (C1, chủ nhà duyệt 21:09): 2 identical U-stairs stacked – THANG-SAT-1 sân −0,600 → T2 +3,600 (hiện hữu, vẽ lại
# theo MB BTR 01/10/2025 + ảnh 09/11) and THANG-SAT-2 T2 +3,600 → T3 +7,200 (MỚI): flights V-phải (x 18,05–18,95, đi −y),
# góc rẻ quạt, V-giữa (y −9,80…−8,90, đi −x), góc rẻ quạt, V-trái (x 15,90–16,80, đi +y); landings TOI-T2 (hiện hữu),
# TOI-T2-MOI + TOI-T3 (MỚI); posts TH1–TH4 per segment; railings 0,90 over nosings + landing guards 1,10.
# Everything comes from TS (= ban_ve_2d/thang_sat_geom.py ← layout_ADE/thang_sat/thang_sat_spec.json), the module the
# 2D sheets use. Replaces the old model stair V1–V4 / CN1 / CN2 (ngoại thất v5 – sai).
TS_CHECK = TS.selfcheck()
STAIR_FL = {TS.LOWER: 'T1', TS.UPPER: 'T2'}            # lower stair belongs to T1, upper to T2 (like RC columns split at +3,60)
STAIR_MAT = {TS.LOWER: 'stair_old', TS.UPPER: 'stair_new'}
STAIR_VI = {TS.LOWER: 'Thang dưới (hiện hữu)', TS.UPPER: 'Thang trên MỚI'}
STAIR_RUN = {TS.LOWER: 'sân −0,600 → T2 +3,600', TS.UPPER: 'T2 +3,600 → T3 +7,200'}
FLIGHT_VI = {'V-phai': 'vế phải', 'goc-phai': 'góc rẻ quạt phải', 'V-giua': 'vế giữa', 'goc-trai': 'góc rẻ quạt trái',
             'V-trai': 'vế trái'}
SLAT_PITCH, SLAT_GAP, SLAT_INSET = 0.05, 0.014, 0.012   # bậc nan thép: thanh ≈36 + khe 14 (thể hiện – đo hiện trường)
RAIL_SEC = {'thang': (0.04, 0.02, 0.018), 'guard': (0.05, 0.024, 0.024)}   # tay vịn / thanh dưới / song (m) – spec 40×40, 14–24


def fmt_lv(z):
    return ('±0,000' if abs(z) < 5e-4 else f'{z:+.3f}'.replace('.', ',').replace('-', '−'))


def tread_slats(poly, riser, z_top, t):
    """bậc nan: strips parallel to the nosing (= riser line of the tread), clipped to the tread polygon (rẻ quạt too)"""
    P = poly.buffer(-SLAT_INSET, join_style=2)
    (ax, ay), (bx, by) = list(riser.coords)[0], list(riser.coords)[-1]
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    c = poly.centroid
    if (c.x - ax) * nx + (c.y - ay) * ny < 0:
        nx, ny = -nx, -ny
    dmax = max((x - ax) * nx + (y - ay) * ny for x, y in poly.exterior.coords)
    n = max(1, int(round(dmax / SLAT_PITCH)))
    w = dmax / n
    out = []
    for i in range(n):
        d0 = i * w + (SLAT_GAP / 2 if i else 0.0)
        d1 = (i + 1) * w - SLAT_GAP / 2
        strip = Polygon([(ax - ux * 5 + nx * d0, ay - uy * 5 + ny * d0), (ax + ux * 5 + nx * d0, ay + uy * 5 + ny * d0),
                         (ax + ux * 5 + nx * d1, ay + uy * 5 + ny * d1), (ax - ux * 5 + nx * d1, ay - uy * 5 + ny * d1)])
        for g in geoms(P.intersection(strip)):
            if g.area < 0.0012:
                continue
            o, hs = poly_out(g.simplify(0.0005))
            if len(o) >= 3:
                out.append({'o': o, 'i': hs, 'pl': [R(z_top - t), 0.0, 0.0], 't': R(t)})
    return out


def run_pieces(pl, w, mode):
    """polyline [(x, y, z)…] along x / y (vertical steps allowed) → hexa pieces + boxes of a w × w bar.
    mode 'top': bar below the line (handrail top = line); 'mid': bar centred on the line; 'plate': stringer handled elsewhere"""
    H, B = [], []
    dz0, dz1 = (w, 0.0) if mode == 'top' else (w / 2, w / 2)
    for a, b in zip(pl, pl[1:]):
        if math.dist(a[:2], b[:2]) < 1e-6:
            if abs(a[2] - b[2]) > 1e-6:
                B.append(boxr(a[0] - w / 2, a[1] - w / 2, min(a[2], b[2]) - dz0, a[0] + w / 2, a[1] + w / 2, max(a[2], b[2]) + dz1))
            continue
        if abs(a[1] - b[1]) < 1e-6:
            ax_, s0, s1, pc, za, zb = 'x', a[0], b[0], a[1], a[2], b[2]
        else:
            ax_, s0, s1, pc, za, zb = 'y', a[1], b[1], a[0], a[2], b[2]
        if s0 > s1:
            s0, s1, za, zb = s1, s0, zb, za
        H.append(hexa(ax_, s0, s1, pc - w / 2, pc + w / 2, za - dz0, zb - dz0, za + dz1, zb + dz1))
    return H, B


def rail_geom(rails, posts, balusters, sec):
    top_w, bot_w, bal_w = sec
    H, B = [], []
    for j, pl in enumerate(rails):
        h_, b_ = run_pieces(pl, top_w if j == 0 else bot_w, 'top' if j == 0 else 'mid')
        H += h_
        B += b_
    for lst, w in ((balusters, bal_w), (posts, top_w)):
        for ln in lst:
            a, b = ln[0], ln[-1]
            B.append(boxr(a[0] - w / 2, a[1] - w / 2, min(a[2], b[2]), a[0] + w / 2, a[1] + w / 2, max(a[2], b[2])))
    return H, B


def straight_rail(p0, p1, z0, h, pitch=0.12, bot=0.10):
    """balcony / corridor guard as the stair guards: top rail z0+h, bottom rail z0+bot, balusters @ ≤ pitch, end posts"""
    (xa, ya), (xb, yb) = p0, p1
    L = math.hypot(xb - xa, yb - ya)
    n = max(1, int(math.ceil(L / pitch - 1e-6)))
    bal = [[(xa + (xb - xa) * j / n, ya + (yb - ya) * j / n, z0 + bot), (xa + (xb - xa) * j / n, ya + (yb - ya) * j / n, z0 + h - 0.05)]
           for j in range(1, n)]
    rails = [[(xa, ya, z0 + h), (xb, yb, z0 + h)], [(xa, ya, z0 + bot), (xb, yb, z0 + bot)]]
    posts = [[(xa, ya, z0), (xa, ya, z0 + h)], [(xb, yb, z0), (xb, yb, z0 + h)]]
    return rails, posts, bal


E3 = TS.elements3d()
# 10/11 (sửa lỗi kiểm tra đợt 2): sân quanh chân thang – mat_bang_T1 stairs[0].yard_check (cửa ngõ bị bồn chân cổng chắn ~½,
# cây sát vế phải) đưa vào thẻ thang / cửa ngõ / bồn / cây (trước chỉ có trên bản vẽ)
YARD = {y['item']: y for y in MB['T1']['stairs'][0].get('yard_check', [])}
Y_GATE = YARD.get('bồn chân cổng ↔ cửa ngõ')
Y_TREE = YARD.get('cây hiện hữu sát vế phải')
Y_TH2 = YARD.get('TH2 ↔ cổ bậc 1')


def vnm(v, n=2):
    return f'{v:.{n}f}'.replace('.', ',')


FOOT_NOTE = '; '.join(t for t in (     # one card line (cards show ≤ 6 note parts)
    'chân thang: bậc 1 y −7,90 trên lối lát LOI-THANG' + (f", TH2 cách cổ bậc 1 {vnm(Y_TH2['value_m'])} m" if Y_TH2 else ''),
    (f"lối từ cửa ngõ chỉ thông {vnm(Y_GATE['value_m'])} m – bồn hoa chân cổng chắn ~½ cửa ngõ (đề xuất thu bồn, chờ chủ nhà)"
     if Y_GATE and not Y_GATE['ok'] else ''),
    ('cây sát vế phải (gốc cách mép thang ' + vnm(Y_TREE['value_m']) + ' m) – tỉa tán, tránh rễ khi đào móng TH2/TH4' if Y_TREE else '')) if t)
RISERS = {sid: {r['k']: r['line'] for r in TS.risers(sid)} for sid in (TS.LOWER, TS.UPPER)}
RUN_GROUP = {rr['id']: rr.get('group', rr['id']) for rr in TS.rail_runs()}
stair_counts = Counter()
# treads (bậc nan, incl. the triangular winders) – one object per flight
for sid in (TS.LOWER, TS.UPPER):
    st = TS.stair(sid)
    for f in st['flights']:
        k0, k1 = f['risers'][0], f['risers'][1] - 1          # treads of this flight (riser k = nosing of tread k)
        ts = [t for t in TS.treads(sid) if t['flight'] == f['id']]
        if not ts:
            continue
        ps = []
        for t in ts:
            ps += tread_slats(t['poly'], RISERS[sid][t['k']], t['z_top'], TS.DRAW['tread_t'])
        kk = [t['k'] for t in ts]
        zz = [t['z_top'] for t in ts]
        win = any(t['winder'] for t in ts)
        info = (f"{sid}-{f['id']} – {STAIR_VI[sid]}: {FLIGHT_VI[f['id']]} | {STAIR_RUN[sid]} | bậc {min(kk)}–{max(kk)}"
                + (' (2 bậc tam giác rẻ quạt)' if win else f" · rộng vế {st['width_m'] * 1000:.0f}")
                + f" | cổ bậc {st['rise_m'] * 1000:.0f} × lòng bậc {st['going_m'] * 1000:.0f} ({st['n_risers']} cổ bậc)"
                + f" | mặt bậc {fmt_lv(min(zz))} → {fmt_lv(max(zz))}"
                + (f" | {FOOT_NOTE}" if sid == TS.LOWER and f['id'] == 'V-phai' and FOOT_NOTE else '')
                + " | bậc nan thép sơn đen (thể hiện thanh ~36, khe 14)"
                + f" | {TS.STATUS[sid]} | nguồn {TS.SPEC_REL}")
        S.add('stairs', dict(fl=STAIR_FL[sid], cat='stair', mat=STAIR_MAT[sid], ref=f"{sid}-{f['id']}",
                             name=f"{STAIR_VI[sid]} – {FLIGHT_VI[f['id']]}", st=TS.STATUS[sid], ps=ps, info=info))
        stair_counts['tread_objects'] += 1
        stair_counts['treads'] += len(ts)
        stair_counts['slats'] += len(ps)
# stringers (dầm thang bản 200×10 – quy ước thể hiện) – one object per stair
for sid in (TS.LOWER, TS.UPPER):
    H, B = [], []
    for e in E3:
        if e['kind'] != 'band' or e['stair'] != sid:
            continue
        t = e['t']
        for a, b in zip(e['pts'], e['pts'][1:]):
            if math.dist(a[:2], b[:2]) < 1e-6:
                if abs(a[2] - b[2]) > 1e-6 or abs(a[3] - b[3]) > 1e-6:      # inner corner: vertical step of the plate
                    B.append(boxr(a[0] - t / 2, a[1] - t / 2, min(a[2], b[2]), a[0] + t / 2, a[1] + t / 2, max(a[3], b[3])))
                continue
            if abs(a[1] - b[1]) < 1e-6:
                ax_, s0, s1, pc, A, Bq = 'x', a[0], b[0], a[1], a, b
            else:
                ax_, s0, s1, pc, A, Bq = 'y', a[1], b[1], a[0], a, b
            if s0 > s1:
                s0, s1, A, Bq = s1, s0, Bq, A
            H.append(hexa(ax_, s0, s1, pc - t / 2, pc + t / 2, A[2], Bq[2], A[3], Bq[3]))
    S.add('stairs', dict(fl=STAIR_FL[sid], cat='stair', mat=STAIR_MAT[sid], ref=f'{sid}-DT', name=f'{STAIR_VI[sid]} – dầm thang',
                         st=TS.STATUS[sid], h=H, b=B,
                         info=(f"{sid}-DT – Dầm thang {STAIR_VI[sid].lower()} | bản thép 200×10 hai bên vế (ngoài + mép ô giếng) – quy ước "
                               f"thể hiện, tiết diện thật đo hiện trường | {STAIR_RUN[sid]} | {TS.STATUS[sid]}")))
    stair_counts['stringer_pieces'] += len(H)
# landings (chiếu tới) – TOI-T2 / TOI-T2-MOI at +3,600 belong to T2, TOI-T3 at +7,200 to T3
for L in TS.landings():
    z0, z1 = L['z'] - TS.DRAW['landing_t'], L['z']
    fl = 'T3' if L['z'] > 5 else 'T2'
    S.add('stairs', dict(fl=fl, cat='stair', mat='stair_new' if L['new'] else 'stair_old', ref=L['id'],
                         name=f"Chiếu tới {L['id']}", st=L['status'],
                         b=[boxr(L['x'][0], L['y'][0], z0, L['x'][1], L['y'][1], z1)],
                         info=(f"{L['id']} – {L['name_vi']} | mặt {fmt_lv(L['z'])} | {(L['x'][1] - L['x'][0]) * 1000:.0f} × "
                               f"{(L['y'][1] - L['y'][0]) * 1000:.0f} | {L['note'] or 'sàn thép nan / tôn gân trên khung (thể hiện dày 100)'} | {L['status']}")))
    stair_counts['landings'] += 1
# posts TH1–TH4 by segment (split at +3,60 for the floor groups); outside the 25/10 steel table
KT_POSTS = {p['tag']: p for p in KTM['stair']['posts']}
# 10/11 (R4c): TH1 / TH3 upper posts meet the T3 deck steel – z range per the top-of-steel convention (đỉnh thép sàn +7,050),
# read from khung_final not_in_schedule[].clash_deck_T3 (engineer to decide: plate vs moving the post – drawn as is)
CLASH = {}
for it in KF.get('not_in_schedule', []):
    if isinstance(it, dict) and it.get('clash_deck_T3'):
        CLASH[it.get('tag')] = '; '.join(
            f"{c['kind']} {c['member']} {c['product']} {fmt_lv(c['z'][0])}…{fmt_lv(c['z'][1])}" for c in it['clash_deck_T3'])
for p in TS.posts():
    kp = KT_POSTS.get(p['tag'])
    assert kp and abs(kp['center'][0] - p['center'][0]) < 1e-6 and abs(kp['center'][1] - p['center'][1]) < 1e-6, p['tag']
    x0, y0, x1, y1 = p['rect'].bounds
    for sg in p['segments']:
        za, zb = sg['z']
        for fl, a, b in (('T1', za, min(zb, 3.6)), ('T2', max(za, 3.6), zb)):
            if b - a < 0.01:
                continue
            S.add('stairs', dict(fl=fl, cat='stair', mat='stair_new' if sg['new'] else 'stair_old', ref=p['tag'],
                                 name=f"Trụ thang {p['tag']}", st=sg['status'], b=[boxr(x0, y0, a, x1, y1, b)],
                                 info=(f"{p['tag']} – Trụ thang sắt {p['size']} | đoạn {fmt_lv(sg['z'][0])} → {fmt_lv(sg['z'][1])}: {sg['status']}"
                                       f" | tâm x {p['center'][0]:.2f}; y {p['center'][1]:.2f}".replace('.', ',').replace('-', '−')
                                       + f" | {p['note']} | ngoài bảng thép 25/10 (ước thang riêng, không cộng vào khung)"
                                       + (f" | chạm thép sàn T3: {CLASH[p['tag']]} (đỉnh thép sàn +7,050) – KS chốt bản mã / dời trụ"
                                          if p['tag'] in CLASH and zb > 6.85 else ''))))
            stair_counts['post_pieces'] += 1
# railings: stair runs 0,90 over the nosings (one object per stair) + landing guards 1,10 (one object per guard group)
guards = defaultdict(list)
for e in E3:
    if e['kind'] != 'lines':
        continue
    if e['rail_kind'] == 'thang':
        guards[('thang', e['stair'])].append(e)
    else:
        guards[('guard', RUN_GROUP.get(e['ref'], e['ref']))].append(e)
for (kind, key), es in guards.items():
    H, B = [], []
    nb = 0
    for e in es:
        h_, b_ = rail_geom(e['rails'], e['posts'], e['balusters'], RAIL_SEC['thang' if kind == 'thang' else 'guard'])
        H += h_
        B += b_
        nb += len(e['balusters'])
    if kind == 'thang':
        sid = key
        S.add('railings', dict(fl=STAIR_FL[sid], cat='railing', mat='handrail', ref=f'LC-{sid}', name=f'Lan can {STAIR_VI[sid].lower()}',
                               st=TS.STATUS[sid], h=H, b=B,
                               info=(f"LC-{sid} – Lan can {STAIR_VI[sid].lower()} (ngoài + mép ô giếng) | thép sơn đen: tay vịn hộp 40×40 cao 0,90 "
                                     f"trên mũi bậc, song đứng @ ~120 ({nb} song) | {STAIR_RUN[sid]} | {TS.STATUS[sid]}")))
    else:
        e0 = es[0]
        rr = [r for r in TS.rail_runs() if r.get('group') == key]
        z = rr[0]['z_base'] if rr else 3.6
        prop = any(r.get('proposed') for r in rr)
        S.add('railings', dict(fl='T3' if z > 5 else 'T2', cat='railing', mat='handrail', ref=key,
                               name=(rr[0].get('name_vi') if rr else key), st=rr[0]['status'] if rr else '', h=H, b=B, proposal=prop,
                               info=(f"{key} – {rr[0].get('name_vi', key) if rr else key} | cao 1,10 trên mặt chiếu tới {fmt_lv(z)} | "
                                     f"thép sơn đen: tay vịn 50×50, song đứng @ ~120 ({nb} song) | {rr[0]['status'] if rr else ''}"
                                     + (' | ĐỀ XUẤT BỔ SUNG (spec chưa ghi) – mép chiếu tới mới nhìn xuống ô giếng, rơi 4,2 m; chủ nhà/KS chốt' if prop else ''))))
    stair_counts['rail_objects'] += 1
    stair_counts['balusters'] += nb
S.notes.append('Thang sắt ngoài nhà (09/11 đợt 2): ' + '; '.join(TS_CHECK) + ' | ' + json.dumps(dict(stair_counts), ensure_ascii=False))
# front porch steps (T1)
for stp in MB['T1']['steps']:
    if stp['id'] == 'BAC-HIEN':
        bx = []
        x0, x1, y0, y1 = bbox_pts(stp['landing']['rect'])
        bx.append(boxr(x0, y0, -0.6, x1, y1, stp['landing']['z']))
        for tr in stp['treads']:
            x0, x1, y0, y1 = bbox_pts(tr['rect'])
            bx.append(boxr(x0, y0, -0.6, x1, y1, tr['z']))
        S.add('stairs', dict(fl='T1', cat='stair', mat='paving', ref=stp['id'], name=stp['name_vi'], b=bx,
                             info=f"{stp['id']} – {stp['name_vi']} | {stp['n_risers']} bậc {stp['riser_m'] * 1000:.0f}×{stp['going_m'] * 1000:.0f} | {stp['status']}"))
    else:
        x0, x1, y0, y1 = bbox_pts(stp['outline'])
        S.add('stairs', dict(fl='T1', cat='stair', mat='paving', ref=stp['id'], name=stp['name_vi'],
                             b=[boxr(x0, y0, stp['bottom_z'] - 0.1, x1, y1, stp['top_z'] - 0.01)],
                             info=f"{stp['id']} – {stp['name_vi']} | {stp['status']}"))

# ----------------------------------------------------------------------------------------------- railings (balconies / corridors)
# 09/11 đợt 2: drawn like the stair guards (tay vịn 50×50, thanh dưới, song đứng @ ~120 – type_vi of the plans) instead of
# a translucent panel; T2 lối đi + T3 ban công rails now at x 15,86–15,90 with the gap y −7,90…−7,00 into TOI-T2 / TOI-T3.
def rail_from_line(fl, ref, name, info, p0, p1, z0, h, st=''):
    rails, posts, bal = straight_rail(p0, p1, z0, h)
    H, B = rail_geom(rails, posts, bal, RAIL_SEC['guard'])
    S.add('railings', dict(fl=fl, cat='railing', mat='handrail', ref=ref, name=name, st=st, h=H, b=B, info=info))
    return len(bal)


def rect_centerline(x0, x1, y0, y1):
    if (x1 - x0) >= (y1 - y0):
        yc = (y0 + y1) / 2
        return (x0, yc), (x1, yc)
    xc = (x0 + x1) / 2
    return (xc, y0), (xc, y1)


for r in MB['T2']['railings']:
    if r.get('line') and len(r['line']) == 2:
        p0, p1 = tuple(r['line'][0]), tuple(r['line'][1])
    else:
        p0, p1 = rect_centerline(*bbox_pts(r['rect']))
    stair_counts['balusters_T2'] += rail_from_line('T2', r['id'], r['name_vi'],
                                                   f"{r['id']} – {r['name_vi']} | {r['type_vi']} | {r['status']}"
                                                   + (f" | chân {r['z_base']:+.2f}, tay vịn {r['top_z']:+.2f}".replace('.', ',') if r.get('z_base') is not None else '')
                                                   + (f" | {r['source']}" if r['id'].startswith('LC-T2-ST') or r['id'] == 'LC-T2-5' else ''),
                                                   p0, p1, r.get('z_base', 3.6), r['height_m'], r['status'])
for r in MB['T3']['railings']:
    if 'rect' not in r:
        continue
    p0, p1 = rect_centerline(*r['rect'])
    stair_counts['balusters_T3'] += rail_from_line('T3', r['id'], r['name_vi'], f"{r['id']} – {r['name_vi']} | {r.get('type_vi', '')} | {r['status']}"
                                                   + (f" | chân {r['z_base']:+.2f} (đỉnh trụ trang trí), tay vịn {r['z_base'] + r['height']:+.2f}".replace('.', ',')
                                                      + (f" | {r['note']}" if r.get('note') else '') if r.get('z_base') is not None else ''),
                                                   p0, p1, r.get('z_base', 7.2), r['height'], r['status'])
# 16/11 HÀNH LANG 1,0 m – T2: bát BK-HL2 + thép góc mép L50 của lan can LC-T2-5 bắt cạnh dầm BTCT T2-DB1/-4.1 (lớp Lan can)
_HL = KTM.get('hanh_lang_1m')
if _HL:
    _T2 = _HL['T2']
    _yin = _T2['rail_y_after'][0]
    _bx = []
    for _x in _T2['posts_x']:                    # bản đế 120×200×10 trên mặt dầm (y −4,10..−4,09) + 2 tai 8 mm chìa 45 (y −4,09..−4,045), +3,30..+3,50
        _xa = min(_x - 0.06, 15.90 - 0.12) if _x > 15.84 else _x - 0.06
        _bx.append(boxr(_xa, -4.10, 3.30, _xa + 0.12, -4.09, 3.50))
        _bx.append(boxr(_x - 0.029, -4.09, 3.32, _x - 0.021, _yin, 3.48))
        _bx.append(boxr(_x + 0.021, -4.09, 3.32, _x + 0.029, _yin, 3.48))
        _bx.append(boxr(_x - 0.025, _yin, 3.30, _x + 0.025, _yin + 0.05, 4.65))     # trụ chính 50×50 từ bát lên đáy tay vịn (16/11 kiểm: trước dừng +3,70)
    _bx.append(boxr(11.20, -4.10, 3.595, 15.90, _yin, 3.60))                       # thép góc mép L50: cánh nằm (cốt +3,60)
    _bx.append(boxr(11.20, -4.10, 3.55, 15.90, -4.095, 3.60))                      # cánh đứng áp mép dầm
    S.add('railings', dict(fl='T2', cat='railing', mat='handrail', ref='LC-T2-5-BAT', name='Bát BK-HL2 + thép góc mép – lan can hành lang T2 bắt cạnh (16/11)',
                           st='mới (16/11 – hành lang 1,0 m)', b=_bx,
                           info=f"LC-T2-5-BAT – {len(_T2['posts_x'])} bát BK-HL2 + thép góc mép L50×50×5 x 11,20–15,90 | {_T2['bracket']} | {_T2['edge_plate']} | "
                                + f"thông thủy {_T2['clear_before_m']:.3f} → {_T2['clear_after_m']:.3f} m (mặt kính −5,03; nếu −4,98: {_T2['clear_after_v5_m']:.3f}) | ".replace('.', ',')
                                + f"{_HL['message'][:90]}…"))
S.notes.append(f"Lan can lối đi T2 / ban công T3 (song @120): T2 {stair_counts['balusters_T2']} song, T3 {stair_counts['balusters_T3']} song; "
               f"mép ban công T3 x {X_BALC_T3:.2f} (DB2), chừa ô y −7,90…−7,00 vào TOI-T2 / TOI-T3")

# ----------------------------------------------------------------------------------------------- rooms
def flat_name(fl, code_unit):
    if fl == 'T1':
        return 'Ngoài nhà' if code_unit == 'NT' else 'Nhà chủ'
    m = {'A': 'Căn A', 'B': 'Căn B', 'VP': 'Văn phòng', 'chung': 'Khu chung', 'CHUNG': 'Khu chung',
         'D': 'Căn D', 'E': 'Căn E', 'G': 'Căn G'}
    return m.get(code_unit, code_unit)


room_polys = defaultdict(list)    # fl -> [(code, shapely, z)]
for r in MB['T1']['rooms']:
    flat = flat_name('T1', r['unit'])
    z = r['z_floor']
    zt = z + 0.012 if r['unit'] == 'NT' else max(z, 0.0) + 0.012
    for pp in r['polygon']:
        pg = Polygon(pp['outer'], [h for h in pp.get('holes', [])])
        o, hs = poly_out(pg)
        S.add('rooms', dict(fl='T1', cat='room', ref=r['code'], name=r['name_full'], flat=flat, area=r['area_m2'],
                            z=R(zt), poly=o, holes=hs, lp=RL(r['label_xy']), col=FLAT_COLORS[flat],
                            info=f"{flat} – {r['name_full']} ({r['code']}): {r['area_m2']} m² | cốt {r['level_label']} | {r.get('finish', '')}"))
        room_polys['T1'].append((r['code'], pg, z))
# 16/11 kiểm độc lập hành lang 1,0 m: web không vẽ đường kích thước của MB → bề rộng thông thủy PCCC (TCVN 13967 3.16, mặt hoàn thiện →
# mặt trong lan can sát sàn) đưa lên TÊN phòng hành lang (nhãn mặt bằng = phần trước ngoặc; thẻ = đủ) + dòng PCCC trên thẻ
HL_CLEAR = {'T2-13': (MB['T2']['checks'].get('corridor_T2_clear_m'), None),
            'T3-14': (MB['T3']['checks'].get('corridor_clear_finish_m'), MB['T3']['checks'].get('corridor_clear_at_fin_m'))}


def hl_name(code, base):
    c, cf = HL_CLEAR.get(code, (None, None))
    if not c:
        return base
    b0 = base.split(' (')[0]
    extra = ('PCCC ≥ 1,00' + (f'; tại trụ TRU-KTT-4 {vnm(cf, 3)}' if cf else '') + ('' if c >= 1.0 - 1e-9 else f' – thiếu {vnm(1.0 - c, 3)}'))
    return f"{b0} – thông thủy {vnm(c, 3)} m ({extra}; lối đi có mái)"


def hl_info(code):
    c, cf = HL_CLEAR.get(code, (None, None))
    if not c:
        return ''
    # (viewer đổi mọi 'số.số' thành 'số,số' → không ghi số điều khoản ở đây; điều khoản: QCVN 06 3.3.6 / TCVN 13967 9.3.3.3.1 b, đo theo 3.16)
    return (f" | PCCC hành lang chung ≥ 1,00 m thông thủy (QCVN 06, TCVN 13967; đo từ mặt hoàn thiện "
            f"tường/kính → mặt trong lan can sát sàn): thực {vnm(c, 3)} m" + (f", tại trụ TRU-KTT-4 {vnm(cf, 3)} m" if cf else '')
            + ('' if c >= 1.0 - 1e-9 else ' (< 1,00 thiết kế, ≥ 0,95 nghiệm thu)') + " – chủ nhà 16/11 \"ok\" phương án b")


for r in MB['T2']['rooms']:
    flat = flat_name('T2', r['flat'])
    nm = r['name_vi'].split(' – ', 1)[1] if ' – ' in r['name_vi'] else r['name_vi']
    nm = hl_name(r['code'], nm)
    pg = Polygon(r['polygon'])
    o, hs = poly_out(pg)
    rz = r.get('ffl', 3.6) if r['code'] == 'T2-15' else 3.6     # 12/11 sân thượng PK: mặt gạch dốc (+3,58 → +3,53) – mặt phòng theo plane
    rpl = ({'pl': [round(rz + 0.012 + r['fall_pct'] / 100.0 * TER['x'][0], 5), round(-r['fall_pct'] / 100.0, 6), 0.0]}
           if (r['code'] == 'T2-15' and TER and r.get('fall_pct')) else {})
    S.add('rooms', dict(fl='T2', cat='room', ref=r['code'], name=nm, flat=flat, area=r['area_m2'], z=R(rz + 0.012), **rpl,
                        poly=o, holes=hs, lp=RL(r['label_pos']), col=FLAT_COLORS[flat],
                        info=f"{flat} – {nm} ({r['code']}): {r['area_m2']} m² | cốt {r.get('level_label', '+3,600')} | {r.get('finish', '')}"
                        + (f" | thông thủy {r['clear_dims']} | PCCC: lối thoát DUY NHẤT ra thang sắt, rộng {vnm(r['clear_width_m'], 3).rstrip('0')} m "
                           f"< 1,0 m (QCVN 06) – hỏi PC07 (cờ F-BC-PCCC)" if r.get('clear_width_m') else '') + hl_info(r['code'])))
    room_polys['T2'].append((r['code'], pg, 3.6))
for r in MB['T3']['rooms']:
    flat = flat_name('T3', r['unit'])
    pg = Polygon(r['poly'])
    o, hs = poly_out(pg)
    z = 8.1 if r['code'] == 'T3-01b' else 7.2
    S.add('rooms', dict(fl='T3', cat='room', ref=r['code'], name=hl_name(r['code'], r['name_vi']), flat=flat, area=r['area_m2'],
                        z=R(z + 0.012), poly=o, holes=hs, lp=RL(r['label_xy']) if r.get('label_xy') else None,
                        col=FLAT_COLORS[flat],
                        info=f"{flat} – {r['name_vi']} ({r['code']}): {r['area_m2']} m² | thông thủy {r.get('clear_dims_vi', '')} | {r.get('finish', '')}"
                        + (f" | PCCC: lối thoát DUY NHẤT ra thang sắt, rộng {vnm(r['clear_dims_m'][0])} m < 1,0 m (QCVN 06) – hỏi PC07 (cờ F-BC-PCCC)"
                           if any(f_['id'] == 'F-BC-PCCC' for f_ in MB['T3']['flags']) and r['code'] == 'T3-12' else '') + hl_info(r['code'])))
    room_polys['T3'].append((r['code'], pg, z))

flats = []
for f in MB['T1']['flats']:
    flats.append(dict(fl='T1', id=f['id'], name='Nhà chủ', title=f['name_vi'], area=f['area_net_m2'], rooms=f['rooms']))
for f in MB['T2']['flats']:
    flats.append(dict(fl='T2', id=f['id'], name=flat_name('T2', f['id']), title=f['name_vi'], area=f['area_m2'], rooms=f['rooms'],
                      lp=RL(f['label_pos_hint']) if f.get('label_pos_hint') else None))
for f in MB['T3']['flats']:
    flats.append(dict(fl='T3', id=f['id'], name=flat_name('T3', f['id']), title=f['name_vi'], area=f['area_m2'], rooms=f['rooms'],
                      layout=f.get('layout', ''), lp=RL(f['label_xy']) if f.get('label_xy') else None))
flats[0]['lp'] = [4.6, -6.0]

# ---- flat name labels (owner 09/11 21:03 "đánh số căn lên site luôn"): name + area as on the plan sheets, one anchor per
# flat = a point well inside the flat (rooms merged across the walls) and away from the room labels (grid search).
FLAT_SHORT = {'T1': lambda f: 'NHÀ CHỦ'}
MB_FLAT = {(fl, f['id']): f for fl in ('T1', 'T2', 'T3') for f in MB[fl]['flats']}
ROOM_LP = defaultdict(list)
for o in S.lists['rooms']:
    if o.get('lp'):
        ROOM_LP[o['fl']].append(Point(o['lp'][0], o['lp'][1]))
flat_labels = []
for f in flats:
    if f['name'] in ('Khu chung', 'Ngoài nhà'):
        continue
    src = MB_FLAT[(f['fl'], f['id'])]
    if f['fl'] == 'T1':
        t1 = 'NHÀ CHỦ'
    elif f['fl'] == 'T2':
        t1 = src.get('name_short_vi') or f['name'].upper()
    else:
        t1 = 'CĂN ' + f['id']
    pgs = [pg for c, pg, z in room_polys[f['fl']] if c in f['rooms']]
    U = unary_union([p.buffer(0.13, join_style=2) for p in pgs]).buffer(-0.13, join_style=2)
    main = max(geoms(U), key=lambda g: g.area)
    inner = main.buffer(-0.35)
    if inner.is_empty:
        inner = main
    lps = [q for q in ROOM_LP[f['fl']] if main.buffer(0.05).contains(q)]
    x0, y0, x1, y1 = inner.bounds
    c = main.centroid
    best, bs = None, -1e9
    nx_, ny_ = max(2, int((x1 - x0) / 0.1)), max(2, int((y1 - y0) / 0.1))
    for i in range(nx_ + 1):
        for j in range(ny_ + 1):
            q = Point(x0 + (x1 - x0) * i / nx_, y0 + (y1 - y0) * j / ny_)
            if not inner.contains(q):
                continue
            sc = min(main.boundary.distance(q), 0.55 * min([q.distance(r) for r in lps] or [9.0])) - 0.04 * q.distance(c)
            if sc > bs:
                bs, best = sc, q
    if f['fl'] == 'T1' and src.get('label_xy'):      # 11/11 bếp cũ: vị trí nhãn do build_T1 (T1_BEP_CU_1111['flat_label_xy']) chỉ định
        best = Point(*src['label_xy'])
    a1 = (f"{f['area']:.1f}").replace('.', ',') + ' m²'
    f['lbl'] = dict(t=t1, a=a1, xy=[R(best.x), R(best.y)], z=FFL[f['fl']])
    flat_labels.append(f"{f['fl']} {t1} · {a1} @ ({best.x:.2f}; {best.y:.2f})")
S.notes.append('Nhãn tên căn (chủ nhà 09/11 21:03): ' + ', '.join(flat_labels))

# ----------------------------------------------------------------------------------------------- furniture
H = {  # height table (relative to floor) used where the plan JSON gives no z
    'bed': (0, 0.45), 'nightstand': (0, 0.5), 'wardrobe': (0, 2.4), 'desk': (0, 0.75), 'stool': (0, 0.45),
    'sofa': (0, 0.8), 'coffee_table': (0, 0.42), 'dining_table': (0, 0.75), 'dining': (0, 0.75),
    'dining_chair': (0, 0.85), 'chair': (0, 0.85), 'kitchen_counter': (0, 0.9), 'counter': (0, 0.9),
    'upper_cabinet': (1.5, 2.2), 'sink': (0.9, 0.915), 'hob': (0.9, 0.915), 'fridge': (0, 1.85), 'toilet': (0, 0.75),
    'shower_area': (0, 0.02), 'shower': (0, 0.02), 'basin': (0.6, 0.85), 'vanity': (0.5, 0.85),
    'water_heater': (1.8, 2.3), 'shoe_cabinet': (0, 1.0), 'plant': (0, 0.9), 'tv': (1.0, 1.6), 'bay_seat': (0.84, 0.9),
    'step': (0, 0.45), 'window_bench': (0, 0.45), 'dresser': (0, 0.5), 'shelf': (1.5, 1.8), 'outdoor_set': (0, 0.75),
    'outdoor_table': (0, 0.72), 'washer': (0, 0.85), 'dryer': (0, 0.85), 'bar_stool': (0, 0.75),
    'bookshelf': (0, 2.1),                                # 12/11 PN3 T1: kệ sách mở (thay tủ áo) – hình học từ parts
}
FMAT = {
    'bed': 'furn_soft', 'sofa': 'furn_soft', 'rug': 'furn_soft', 'office_chair': 'furn_dark', 'bed_platform': 'furn_wood',
    'toilet': 'furn_white', 'basin': 'furn_white', 'vanity': 'furn_wood', 'washer': 'furn_white', 'dryer': 'furn_white',
    'fridge': 'furn_white', 'water_heater': 'furn_white', 'ac_indoor': 'furn_white', 'ac_cassette': 'furn_white',
    'bathtub': 'furn_white', 'utility_sink': 'furn_white', 'dishwasher': 'furn_white', 'sink': 'furn_dark',
    'hob': 'furn_dark', 'tv': 'furn_dark', 'hood': 'furn_dark', 'kitchen_counter': 'furn_stone', 'counter': 'furn_stone',
    'plant': 'furn_plant', 'planter_builtin': 'furn_wood', 'shower_area': 'furn_wet', 'shower': 'furn_wet',
    'shower_head': 'furn_dark', 'drying_rack': 'furn_dark', 'outdoor_set': 'furn_dark', 'outdoor_table': 'furn_dark',
    'bookshelf': 'furn_wood',        # 12/11 PN3 T1: kệ sách gỗ sồi (Vật liệu go_soi) – từng phần theo parts[].mat (sách minh hoạ furn_soft)
}
FTYPE_VI = {
    'bed': 'Giường', 'nightstand': 'Tab đầu giường', 'wardrobe': 'Tủ áo', 'desk': 'Bàn', 'sofa': 'Sofa',
    'kitchen_counter': 'Quầy bếp', 'counter': 'Quầy bếp', 'upper_cabinet': 'Tủ bếp trên', 'toilet': 'Bồn cầu',
    'bookshelf': 'Kệ sách',
}
skipped_furn = []


def furn_height(ftype, name, fl, extent):
    nm = (name or '').lower()
    if ftype == 'desk' and 'treo' in nm:
        return (0.71, 0.75)
    if ftype == 'tv':
        if min(extent) < 0.12:
            return (1.0, 1.6)
        return (0, 0.5)
    if ftype == 'wardrobe' and fl == 'T3':
        return (0, 2.7)
    return H.get(ftype)


def room_z(fl, code):
    for c, pg, z in room_polys[fl]:
        if c == code:
            return z
    return FFL[fl]


def add_furn(fl, ref, ftype, label, room, shape, z0, z1, extra_info='', mat=None):
    obj = dict(fl=fl, cat='furniture', mat=mat or FMAT.get(ftype, 'furn_wood'), ref=ref, type=ftype, name=label, room=room,
               info=f"{label} ({ftype}) | {room} | cao {z1 - FFL[fl]:.2f} m{(' | ' + extra_info) if extra_info else ''}")
    obj.update(shape)
    S.add('furniture', obj)


# T1 (z relative = absolute because FFL 0)
parts_objs = []                  # 12/11 PN3 kệ sách: đồ có 'parts' (mỗi vật liệu 1 đối tượng hộp 'h')
for f in MB['T1']['furniture']:
    ft = f['type']
    if ft in ('floor_access',):
        skipped_furn.append(f['id'])
        continue
    rz = room_z('T1', f['room'])
    if f.get('z'):
        z0, z1 = f['z']
    else:
        hh = H.get(ft, (0, 0.75))
        z0, z1 = rz + hh[0], rz + hh[1]
    if z1 - z0 < 0.005:
        z1 = z0 + 0.02
    label = f['note'].split(' – ')[0] if f.get('note') else f['id']
    if f.get('parts'):
        # 12/11 PN3 kệ sách (đồ nhiều phần): hộp từng phần → mỗi vật liệu 1 đối tượng 'h' (viewer tô theo mat – xem PROGRESS_web 12/11)
        by_mat = {}
        for q in f['parts']:
            by_mat.setdefault(q['mat'], []).append(q)
        for k, (pm, qs) in enumerate(by_mat.items()):
            hs = []
            for q in qs:
                qx0, qx1, qy0, qy1 = q['rect']
                qz0, qz1 = rz + q['z'][0], rz + q['z'][1]
                hs.append([0, R(qx0), R(qx1), R(qy0), R(qy1), R(qz0), R(qz0), R(qz1), R(qz1)])
            names = sorted({q['p'] for q in qs})
            za, zb = min(h[5] for h in hs), max(h[7] for h in hs)
            pref = 'sach' if names == ['sách'] else pm
            ref = f['id'] if k == 0 else f"{f['id']}-{pref}"
            nm = label if k == 0 else (f"{FTYPE_VI.get(ft, ft)} – sách minh hoạ" if names == ['sách'] else f"{label} – {', '.join(names)}")
            add_furn('T1', ref, ft, nm, f['room'], {'h': hs}, za, zb,
                     f.get('note', '') + f" | {len(hs)} hộp: {', '.join(names)}", mat=pm)
            parts_objs.append(f"{ref} ({pm}, {len(hs)} hộp)")
        continue
    if 'rect' in f:
        x0, x1, y0, y1 = bbox_pts(f['rect'])
        shape = {'b': [boxr(x0, y0, z0, x1, y1, z1)]}
    elif 'polygon' in f:
        o, hs = poly_out(Polygon(f['polygon']))
        shape = {'p': {'o': o, 'i': hs, 'pl': [R(z0), 0.0, 0.0], 't': R(z1 - z0)}}
    elif 'circle' in f:
        cx, cy = f['circle']['c']
        shape = {'c': [[R(cx), R(cy), R(z0), R(z1), R(f['circle']['r'])]]}
    else:
        skipped_furn.append(f['id'])
        continue
    add_furn('T1', f['id'], ft, label, f['room'], shape, z0, z1, f.get('note', ''))
if parts_objs:
    S.notes.append('12/11 12:40 PN3 T1 (chủ nhà "trong pn3 k có giường mà nên là sofa, tủ quần áo thành kệ sách"): sofa = loại sofa sẵn có; '
                   'kệ sách nhiều phần xuất mỗi vật liệu 1 đối tượng hộp \'h\' (viewer: Kết cấu tô theo mat, Vật liệu by_scene_mat '
                   'furn_wood → go_soi, furn_soft → vai_sofa_be): ' + ', '.join(parts_objs))
for f in MB['T1']['overhead']:
    if f['kind'] not in ('upper_cabinet', 'hood'):
        continue
    x0, x1, y0, y1 = bbox_pts(f['rect'])
    add_furn('T1', f['id'], f['kind'], f['note'].split(' – ')[0], 'T1-02',
             {'b': [boxr(x0, y0, f['z'][0], x1, y1, f['z'][1])]}, f['z'][0], f['z'][1], f['note'])
lw = (MB['T1']['low_walls'] or [{}])[0]          # 11/11 bếp cũ: vách lửng + mặt bar bỏ (low_walls rỗng)
if lw.get('bar_top'):
    bt = lw['bar_top']
    x0, x1, y0, y1 = bbox_pts(bt['rect'])
    add_furn('T1', 'MAT-BAR', 'counter', 'Mặt bar gỗ sồi trên vách lửng', 'T1-03',
             {'b': [boxr(x0, y0, bt['z'][0], x1, y1, bt['z'][1])]}, bt['z'][0], bt['z'][1], bt.get('material', ''))
# T2 (absolute z)
for f in MB['T2']['furniture']:
    ft = f['cat']
    z0, z1 = f['z']
    if z1 - z0 < 0.005:
        z1 = z0 + 0.02
    p = f['polygon']
    if len(p) == 4 and len(set(round(q[0], 3) for q in p)) == 2 and len(set(round(q[1], 3) for q in p)) == 2:
        x0, x1, y0, y1 = bbox_pts(p)
        if f.get('symbol') in ('circle', 'chair_round'):
            shape = {'c': [[R((x0 + x1) / 2), R((y0 + y1) / 2), R(z0), R(z1), R(min(x1 - x0, y1 - y0) / 2)]]}
        else:
            shape = {'b': [boxr(x0, y0, z0, x1, y1, z1)]}
    else:
        o, hs = poly_out(Polygon(p))
        shape = {'p': {'o': o, 'i': hs, 'pl': [R(z0), 0.0, 0.0], 't': R(z1 - z0)}}
    add_furn('T2', f['id'], ft, f['name_vi'], f['room'], shape, z0, z1)
# T3 (heights from table)
bench_raised = []
for f in MB['T3']['furniture']:
    ft = f['type']
    if ft == 'floor_drain':
        skipped_furn.append(f['id'])
        continue
    if f['shape'] == 'rect':
        x0, x1, y0, y1 = f['rect']
        ext = (x1 - x0, y1 - y0)
    else:
        cx, cy = f['center']
        d = f['d']
        ext = (d, d)
    hh = furn_height(ft, f['name_vi'], 'T3', ext)
    if f.get('height') and isinstance(f['height'], (int, float)) and ft not in ('desk',):
        hh = (0, float(f['height']))
    if hh is None:
        skipped_furn.append(f['id'])
        continue
    z0, z1 = 7.2 + hh[0], 7.2 + hh[1]
    if f['shape'] == 'rect':
        shape = {'b': [boxr(x0, y0, z0, x1, y1, z1)]}
    else:
        shape = {'c': [[R(cx), R(cy), R(z0), R(z1), R(d / 2)]]}
    extra = f.get('note', '') or ''
    if ft == 'window_bench' and f.get('under_window') and f.get('top_z') is not None:
        # 10/11 R2 (chủ nhà 09/11 23:11 "bục = cửa"): build_T3 overrides height 0,45 → 0,85 so the bench top = window sill +8,050;
        # 'sill' tells the viewer to draw the bench flush with the sill (no seat cushion above it)
        assert abs(z1 - f['top_z']) < 1e-6, (f['id'], z1, f['top_z'])
        shape['sill'] = f['under_window']
        rest = re.sub(r'\s*cao 0,45', '', extra.split('); ', 1)[1]) if '); ' in extra else ''
        extra = (f"MẶT BỤC {fmt_lv(z1)} = BỆ CỬA SỔ {f['under_window']} (chủ nhà 09/11 23:11 \"bục = cửa\"; trước cao "
                 f"{vnm(f.get('height_layout', 0.45))})" + (' | ' + rest if rest else ''))
        bench_raised.append(f"{f['id']} {fmt_lv(z1)}")
    add_furn('T3', f['id'], ft, f['name_vi'], f['room'], shape, z0, z1, extra)
S.notes.append('R2 bục gỗ cửa sổ = bệ cửa (chủ nhà 09/11 23:11): ' + ', '.join(bench_raised))

# ----------------------------------------------------------------------------------------------- site
site = MB['T1']['site']
lot = site['lot']['rect']
house_fp = unary_union([sbox(11.0, -10.0, 15.0, -4.8)])
garden = sbox(11.0, -10.0, 20.0, 0.0).difference(house_fp)
for pth in site['paths']:
    x0, x1, y0, y1 = bbox_pts(pth['rect'])
    garden = garden.difference(sbox(x0, y0, x1, y1))
add_slab('site', 'SITE', 'SAN-VUON', 'Sân vườn trước −0,600', 'grass', garden, -0.75, 0.15,
         'Sân vườn trước (cỏ) cốt −0,600 | lô 113-114 B2-135, 20 × 10 m = 200 m²')
for pth in site['paths']:
    x0, x1, y0, y1 = bbox_pts(pth['rect'])
    add_slab('site', 'SITE', pth['id'], pth['note'], 'paving', sbox(x0, y0, x1, y1), -0.75, pth['z'] + 0.75,
             f"{pth['id']} – {pth['note']} (cốt {pth['z']:+.2f})")
for bd in site['beds']:
    x0, x1, y0, y1 = bbox_pts(bd['rect'])
    z = bd.get('z', [-0.6, -0.35])
    S.add('site', dict(fl='SITE', cat='site', mat='planter', ref=bd['id'], name=bd['note'],
                       b=[boxr(x0, y0, z[0], x1, y1, z[1])], info=f"{bd['id']} – {bd['note']}"
                       + (f" | {Y_GATE['txt']}" if bd['id'] == 'BON-CHAN-CONG' and Y_GATE and not Y_GATE['ok'] else '')))
# surroundings: neighbours' empty lots (−0,64), sidewalk −0,62 (3,5 m), road −0,80 (7,5 m)
ground = sbox(-12.0, -24.0, 20.0, 14.0).difference(sbox(0.0, -10.0, 20.0, 0.0))
add_slab('site', 'SITE', 'DAT-TRONG', 'Đất trống xung quanh (ước −0,64)', 'ground', ground, -0.8, 0.16,
         'Lô bên đông / tây / phía sau: đất trống (v5 dat_trong, ước −0,64) – minh hoạ')
add_slab('site', 'SITE', 'VIA-HE', 'Vỉa hè 3,5 m (−0,62)', 'sidewalk', sbox(20.0, -24.0, 23.5, 14.0), -0.8, 0.18,
         'Vỉa hè 3,5 m (DWG) cốt −0,62 (ước)')
add_slab('site', 'SITE', 'DUONG', 'Đường quy hoạch 7,5 m (−0,80)', 'road', sbox(23.5, -24.0, 31.0, 14.0), -0.9, 0.1,
         'Đường quy hoạch 7,5 m (DWG) cốt −0,80 (ước)')
add_slab('site', 'SITE', 'VIA-HE-2', 'Vỉa hè đối diện', 'sidewalk', sbox(31.0, -24.0, 34.5, 14.0), -0.8, 0.18,
         'Vỉa hè phía đối diện (minh hoạ)')
# fence + gates (axis 5)
FMATS = {'đá chẻ': 'stone', 'granite': 'granite', 'hoa gió': 'breeze_block', 'gỗ': 'gate_wood'}
fence = KTM['fence']
for prt in fence['parts']:
    if prt['id'] == 'KHE-HO':
        continue
    mt = 'stone'
    for k, v in FMATS.items():
        if k in prt['material']:
            mt = v
            break
    x0, x1 = fence['x']
    if prt['id'] in ('CONG-CHINH', 'CUA-NGO'):
        x0, x1 = 19.99, 20.11
    S.add('site', dict(fl='SITE', cat='site', mat=mt, ref=prt['id'], name=prt['material'],
                       b=[boxr(x0, prt['y'][0], prt['z'][0], x1, prt['y'][1], prt['z'][1])],
                       info=f"{prt['id']} – {prt['material']} | {fence['name_vi']} | {fence['status']}"
                       + (f" | {Y_GATE['txt']}" if prt['id'] == 'CUA-NGO' and Y_GATE and not Y_GATE['ok'] else '')))
trees = [[R(t['c'][0]), R(t['c'][1]), R(t['r']), -0.6, R(min(4.5, 1.6 + 1.6 * t['r']))] for t in site['trees']]
for t, tt in zip(site['trees'], trees):                 # 10/11: cây sát thang → ghi chú thẻ (yard_check)
    if Y_TREE and Point(t['c']).distance(TS.OUTLINE) < t['r']:
        tt.append(Y_TREE['txt'])
grids = []
for g in MB['T1']['grids']['x']:
    grids.append(dict(name=g['name'], axis='x', v=R(g['x']), a=[R(g['x']), 1.5], b=[R(g['x']), -11.5]))
for g in MB['T1']['grids']['y']:
    grids.append(dict(name=g['name'], axis='y', v=R(g['y']), a=[-1.5, R(g['y'])], b=[21.5, R(g['y'])]))

# ----------------------------------------------------------------------------------------------- foundations (hidden layer)
for fd in KTM['foundations']:
    if 'z_pad_edge_top' not in fd:
        continue
    bx = [boxr(fd['x'][0], fd['y'][0], fd['z_bottom'], fd['x'][1], fd['y'][1], fd['z_pad_edge_top'])]
    S.add('foundations', dict(fl='MONG', cat='foundation', mat='foundation', ref=fd['id'], name=f"Móng {fd['type']} {fd['size_mm']}",
                              b=bx, info=f"{fd['id']} – móng {fd['type']} {fd['size_mm']} | đáy {fd['z_bottom']:+.2f} | {fd['status']} | {fd.get('note', '')}"))
for gm in KTM['misc_boxes']:
    if gm['cat'] != 'giang_mong':
        continue
    S.add('foundations', dict(fl='MONG', cat='foundation', mat='foundation', ref=gm['id'], name=gm['name_vi'],
                              b=[boxr(gm['x'][0], gm['y'][0], gm['z'][0], gm['x'][1], gm['y'][1], gm['z'][1])],
                              info=f"{gm['id']} – {gm['name_vi']} | {gm['status']}"))

# ----------------------------------------------------------------------------------------------- demolition (hidden ghost layer)
for wid, k in KTW.items():
    if k['status'] != 'demolish':
        continue
    c, t = k['c'], k['t']
    s0, s1 = min(k['s']), max(k['s'])
    z0 = min(z for s, z in k['base'])
    z1 = max(z for s, z in k['top'])
    b = sp_box(k['axis'], s0, s1, c - t / 2, c + t / 2, z0, z1)
    S.add('demolition', dict(fl=k['floor'], cat='demolition', mat='demolish', ref=wid, name=k['name_vi'], b=[b],
                             info=f"PHÁ DỠ {wid} – {k['name_vi']} | {k.get('material', '')}"))
for dm in KTM['demolition']:
    fl = 'T1' if dm['z'][1] <= 3.6 else ('T2' if dm['z'][1] <= 7.25 else 'T3')
    if dm['id'] == 'MAI-TON-VP':
        fl = 'T2'
    S.add('demolition', dict(fl=fl, cat='demolition', mat='demolish', ref=dm['id'], name=dm['name_vi'],
                             b=[boxr(dm['x'][0], dm['y'][0], dm['z'][0], dm['x'][1], dm['y'][1], dm['z'][1])],
                             info=f"PHÁ DỠ {dm['id']} – {dm['name_vi']} | {dm.get('note', '')}"))
for c in KTM['columns_existing']:
    if c['status'] == 'phá dỡ':
        S.add('demolition', dict(fl='T2', cat='demolition', mat='demolish', ref=c['id'], name='Trụ ' + c['id'] + ' – phá',
                                 b=[boxr(c['x'][0], c['y'][0], c['z'][0], c['x'][1], c['y'][1], c['z'][1])],
                                 info=f"PHÁ DỠ trụ {c['id']} – {c.get('note', '')}"))
for it in KTM['relocations']['items']:
    if it.get('plinth'):
        p = it['plinth']
        S.add('demolition', dict(fl='T3', cat='demolition', mat='demolish', ref=it['id'] + '-BE', name='Bệ bồn cũ – phá',
                                 b=[boxr(p['x'][0], p['y'][0], p['z'][0], p['x'][1], p['y'][1], p['z'][1])],
                                 info=f"DỜI/PHÁ {it['id']} – {it['name_vi']}"))
    else:
        to = ''
        if re.match(r'CN-\d', it['id']):       # 10/11 R3: old outdoor units on the RC roof +7,20 → rack GD-CN on the new roof
            to = f" → dời lên giá {ac['id']} trên mái mới (chủ nhà chốt 09/11 23:11; mặt giá +{AC_TOP:.3f})".replace('.', ',')
        S.add('demolition', dict(fl='T3', cat='demolition', mat='demolish', ref=it['id'], name=it['name_vi'] + ' – dời',
                                 b=[boxr(it['x'][0], it['y'][0], 7.2, it['x'][1], it['y'][1], 7.9)],
                                 info=f"DỜI {it['id']} – {it['name_vi']}{to}"))

# ----------------------------------------------------------------------------------------------- assemble + validate
ORDER = ['walls', 'windows', 'doors', 'slabs', 'beams', 'columns', 'steel', 'roof', 'roof_panels', 'stairs',
         'railings', 'rooms', 'furniture', 'equipment', 'site', 'foundations', 'demolition']

all_nums = []


def walk_nums(o):
    if isinstance(o, dict):
        for v in o.values():
            walk_nums(v)
    elif isinstance(o, list):
        for v in o:
            walk_nums(v)
    elif isinstance(o, float):
        all_nums.append(o)


errors = []
for k in ORDER:
    walk_nums(S.lists[k])
bad = [v for v in all_nums if not math.isfinite(v)]
if bad:
    errors.append(f'{len(bad)} NaN/inf values')
ids = [o['id'] for k in ORDER for o in S.lists[k]]
if len(ids) != len(set(ids)):
    errors.append('duplicate ids')

# bbox over all geometry
bb = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]
bb_bld = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]


def upd(b, x, y, z):
    b[0] = min(b[0], x); b[1] = min(b[1], y); b[2] = min(b[2], z)
    b[3] = max(b[3], x); b[4] = max(b[4], y); b[5] = max(b[5], z)


def obj_points(o):
    for b in o.get('b', []):
        yield b[0], b[1], b[2]
        yield b[3], b[4], b[5]
    for h in o.get('h', []):
        a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
        for s, zb, zt in ((s0, zb0, zt0), (s1, zb1, zt1)):
            for p in (p0, p1):
                x, y = (s, p) if a == 0 else (p, s)
                yield x, y, zb
                yield x, y, zt
    for pp in ([o['p']] if 'p' in o else []) + o.get('ps', []):
        a, bx, by = pp['pl']
        for x, y in pp['o']:
            z = a + bx * x + by * y
            yield x, y, z
            yield x, y, z + pp['t']
    for c in o.get('c', []):
        x, y, z0, z1, r = c
        yield x - r, y - r, z0
        yield x + r, y + r, z1
    if 'start' in o:
        yield tuple(o['start'])
        yield tuple(o['end'])


for k in ORDER:
    for o in S.lists[k]:
        for x, y, z in obj_points(o):
            upd(bb, x, y, z)
            if k not in ('site', 'foundations', 'demolition'):
                upd(bb_bld, x, y, z)

# counts
counts = {}
for k in ORDER:
    c = Counter(o['fl'] for o in S.lists[k])
    counts[k] = dict(sorted(c.items()))
piece_counts = {
    'wall_pieces': dict(Counter(o['fl'] for o in S.lists['walls'] for _ in o['h'])),
    'door_leaves': door_leaves, 'door_frames': door_frames, 'glazed_openings': win_count,
    'furniture_items': len(S.lists['furniture']), 'steel_members': len(S.lists['steel']),
    'steel_kg_members': round(steel_kg, 1), 'roof_alc_panels': len(rp), 'rooms': len(S.lists['rooms']),
    'roof_lattice_bars': lat_n, 'roof_lattice_kg': round(lat_kg, 2), 'roof_lattice_m': round(lat_m, 2),
    'ac_units_roof': len(ac['units']), 'window_benches_at_sill': len(bench_raised),
}
if lat_n != KF['totals'].get('lattice_members', lat_n) or abs(lat_kg - KF['totals'].get('lattice_kg', lat_kg)) > 0.05:
    errors.append(f"lattice {lat_n} / {lat_kg:.2f} kg != khung_final totals")
if len(bench_raised) != 3:
    errors.append(f'window benches raised to the sill: {len(bench_raised)} (expected D-buc-go, E-buc-go, E-buc-go-hop-ong)')
if len(S.lists['steel']) != len(KF['members']):
    errors.append('steel member count mismatch')
if abs(steel_kg - KF['totals']['members_kg']) > 0.5:
    errors.append(f"steel kg {steel_kg:.1f} != {KF['totals']['members_kg']}")

# check: door leaves sit inside an opening of a wall on the same floor
leaf_issues = []
op_rects = defaultdict(list)
for ws in wall_specs:
    for a, b, z0, z1, o in ws['ops']:
        op_rects[ws['fl']].append(sp_box(ws['axis'], a, b, ws['p0'] - 0.06, ws['p1'] + 0.06, z0, z1))
op_union = {fl: unary_union([sbox(r[0] - 0.03, r[1] - 0.03, r[3] + 0.03, r[4] + 0.03) for r in rs]) for fl, rs in op_rects.items()}
for d in S.lists['doors']:
    if d.get('kind') == 'frame':
        continue
    b = d['b'][0]
    if not op_union[d['fl']].contains(sbox(b[0], b[1], b[3], b[4])):
        leaf_issues.append(d['ref'])
# check: furniture centroid inside its room polygon (floor) – report only
furn_out = []
for f in S.lists['furniture']:
    pts = list(obj_points(f))
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    inside = [c for c, pg, z in room_polys[f['fl']] if pg.buffer(0.05).contains(Point(cx, cy))]
    if not inside:
        furn_out.append(f['ref'])
# check: walls with zero pieces (glass walls fully replaced by panes are expected)
empty_walls = [o['ref'] for o in S.lists['walls'] if not o['h']]

meta = {
    'title': 'Mô hình 3D – cải tạo nhà 2 tầng → 3 tầng, lô 113-114 B2-135 Hòa Quý, Đà Nẵng',
    'project': KT['meta']['project'],
    'owner': 'chris_tn',
    'generated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
    'generator': '3d/work/web3d/build_scene.py',
    'disclaimer': 'MÔ HÌNH MINH HOẠ SƠ BỘ – theo bộ bản vẽ 2D 10/11 (đợt 2: thang sắt thực tế, ban công T3 x 15,90, bỏ 2 cửa sảnh; đợt 2b: mái 1 loại tấm 1100×600×100 trên đan hộp 50×100 nằm, bục D/E = bệ cửa, 6 cục nóng trên giá mái) + khung thép 25/10 (sửa 05/11, 09/11, 10/11 – đan mái); KS kết cấu phải kiểm tra trước khi thi công',
    'units': 'm (rounded to mm)',
    'coords': {
        'system': 'Blender / drawing coordinates, right-handed, Z up',
        'x': '+x = mặt tiền (NAM, ra đường); x = 0 mặt sau (trục 1*); lot front x = 20 (trục 5)',
        'y': 'y = 0 ranh đông (trục C); y = −5 trục B; y = −10 ranh tây (trục A)',
        'z': 'z = cao độ tuyệt đối; ±0,000 = sàn T1; sân vườn −0,60; T2 +3,60; T3 +7,20; đỉnh thép mép mái +10,80 / nóc +11,20 (x 6,80); 10/11: đan +0,05 → mặt dưới tấm nóc +11,245, mặt mái nóc +11,350',
        'north': [-1, 0, 0],
        'north_note': 'BẮC = −x (mặt sau); mặt tiền hướng NAM (+x)',
        'to_threejs': 'three (X, Y, Z) = (x, z, −y)  [Y up, proper rotation, keeps handedness]',
        'grids_x': {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0},
        'grids_y': {'C': 0.0, 'B': -5.0, 'A': -10.0},
    },
    'schema': {
        'object': 'each list item: id (int, unique), fl (group: MONG|SITE|T1|T2|T3|MAI), cat, mat (key of materials), ref (source id), name, info (Vietnamese tap text) + one or more geometry fields',
        'b': 'boxes [[x0,y0,z0,x1,y1,z1], ...] (axis aligned)',
        'h': 'hexahedra [[a, s0, s1, p0, p1, zb0, zb1, zt0, zt1], ...]: a=0 → s along x, p along y; a=1 → s along y, p along x; bottom z goes linearly zb0→zb1 and top zt0→zt1 from s0 to s1 (sloped wall tops, stringers, fascia). If zb0==zb1 and zt0==zt1 it is a box.',
        'p': 'prism {o: outer [[x,y]..], i: holes [[[x,y]..]..], pl: [a, bx, by], t}: bottom surface z = a + bx·x + by·y, top = bottom + t (vertical). Flat slabs: bx = by = 0. Roof planes are sloped this way.',
        'c': 'vertical cylinders [[x, y, z0, z1, r], ...]',
        'ps': 'list of prisms (same form as p) – e.g. the slats of the steel stair treads incl. the triangular winders',
        'steel': 'start/end = centroid line of the member (drawing line + zoff applied in z); bh = [b, h] mm; h is the vertical (web) depth for beams/rafters (profile up = world z projected ⟂ member), for vertical members h runs along x and b along y; profile axis = member direction; sec → steel_sections; kind I|box|C|L|rod',
        'walls': 'pre-split solid pieces in h (openings already cut out). op = [[s0, s1, z0, z1, class, id]] the voids (class D door, W window, V vent, G glazing/vách kính, I infilled (xây bịt – infill wall object fills it), P passage, C parapet cut, L grille). ax/run/across = wall axis, run range (s), thickness range (p).',
        'doors': 'leaf in CLOSED position as thin box; hinge [x,y] (rotation axis, vertical) + swing ±1 = sign of the rotation (CCW positive about +z, Blender coords) that opens the leaf 90°; sliding leaves carry slide [ds] along the wall instead; kind=frame → khuôn cửa',
        'windows': 'glass panes (mat glass / glass_frosted) + a separate frame object (kind=frame, part_of=id of the pane object)',
        'rooms': 'poly/holes at z (floor + 12 mm) for floor tint (col) + label point lp; area m²; flat (Căn A/B/D/E/G, Văn phòng, Nhà chủ, Khu chung, Ngoài nhà)',
        'flats': 'per flat: fl, id, name, area (m², drawings), rooms; lbl = {t: name as on the sheets (CĂN A…, NHÀ CHỦ), a: area text (1 decimal), xy: anchor inside the flat away from the room labels, z: floor level} – no lbl for Khu chung',
        'stairs': 'external steel stair (09/11 đợt 2) from ban_ve_2d/thang_sat_geom.py ← layout_ADE/thang_sat/thang_sat_spec.json: per flight a tread object (ps = slats, winders clipped), stringers (h), landings TOI-T2 / TOI-T2-MOI (fl T2) / TOI-T3 (fl T3), posts TH1–TH4 per segment split at +3,60; mat stair_old (hiện hữu) | stair_new (MỚI)',
        'roof_panels': 'optional: ALC roof panel layout – 10/11: 232 pieces of the one panel type 1100×600×100 (h = hexa per piece, pi = per piece [id, l_mm, h_mm, zone, row, cell, cut text]) – show INSTEAD of the solid roof planes',
        'roof_levels': 'roof levels for the viewer labels (from kien_truc_2d model.roof): ridge / eaves z_top, ridge z_under, steel line, lattice rise',
        'badge': 'optional short status tag for the card (e.g. CHỦ NHÀ CHỐT 09/11 on the AC rack + units); sill (furniture) = window id when a window bench top = window sill (drawn without a seat cushion)',
        'proposal': 'true = đề xuất / theo v5 – chưa chốt (show with a hint)',
    },
    'conventions': [
        'Tường: footprint theo mặt bằng 07/11 (mat_bang_T*.json), cao độ chân/đỉnh + ô cửa theo kien_truc_2d.json (đỉnh tường T3 = mặt dưới tấm ALC mái, dốc).',
        'Ô cửa = hợp các ô trong kien_truc_2d + cửa/cửa sổ trong mặt bằng (một số ô HS2023 "3D chưa vẽ" như S4, S6-WC1/2 chỉ có trong mặt bằng).',
        'Tường bịt (xây bịt) là vật thể riêng (mat alc_new); tường chủ được khoét ô tương ứng để không chồng khối.',
        'Đỉnh tường T1/T2 vẽ tới đáy dầm (3,25 / 6,85) – nơi KHÔNG có dầm phía trên, viewer kéo tới mặt dưới sàn (3,50 / 7,10) để không hở khe; danh sách trong notes.',
        'Dầm BTCT dưới sàn: đỉnh dầm = mặt dưới sàn (3,50 / 7,10) để tránh trùng mặt; cột BTCT nở 3 mm mỗi phía (tránh nhấp nháy mặt trùng).',
        'Thép sàn T3 (DS/DP/DB/CS): đỉnh thép +7,10 (= đáy tấm ALC sàn 7,10–7,20); OT1–OT3: đỉnh +3,50; thép mái: đỉnh = đường đầu cột 25/10 (≈ đáy tấm + 5 mm); giằng tròn theo tim.',
        'Thang sắt ngoài nhà (09/11 đợt 2): hình học từ thang_sat_spec.json (2 thang chữ U chồng nhau, rẻ quạt 2 bậc tam giác); ' + TS.DRAW['note'] + '; bậc thể hiện bằng thanh nan ≈36 + khe 14 song song mũi bậc; nhóm fl: thang dưới T1, thang trên T2, chiếu tới +3,60 T2, +7,20 T3.',
        'Ban công T3 / lối đi T2: mép x %.2f (DB2 / sàn BTCT), lan can x 15,86–15,90 chừa ô y −7,90…−7,00 vào chiếu tới; sảnh T2/T3 mở thông ra hành lang (bỏ cửa D-T2-12 / GT-SANH, tường tới trần).' % X_BALC_T3,
        'Mái (10/11 đợt 2b): tấm ALC 1100×600×100 trên đan hộp 50×100×2 đặt nằm @1 100 (DAN-xx trong lớp thép, đỉnh thanh = đường đầu cột + 0,05) trên xà gồ C200 / DN; mặt dưới tấm z(x) = %s − %s·(%s − x) (sau) | %s − %s·(x − %s) (trước) = 09/11 + %s; dày 0,105 (ALC 100 + chống thấm). Đỉnh tường T3 giữ – khe %d chèn (viewer vẽ liền).' % (
            vnm(Z_RIDGE_UNDER, 3), vnm(SL_REAR, 5), vnm(RIDGE_X), vnm(Z_RIDGE_UNDER, 3), vnm(SL_FRONT, 5), vnm(RIDGE_X), vnm(RISE), round(RISE * 1000)),
        'Bục gỗ cửa sổ D / E (chủ nhà 09/11 23:11 "bục = cửa"): mặt bục +8,050 = bệ cửa sổ WD-PN / WE-PN (mat_bang_T3 cao 0,85; layout_ADE giữ 0,45).',
        'Cục nóng điều hoà (chủ nhà 09/11 23:11): 6 dàn trên giá GD-CN mái sau (x 2,4–5,4 × y −4,6…−5,6), chân trên DAN-06 / DM-B2, xuyên mái có chụp chống thấm; không vẽ dàn treo tường (ngoài ranh).',
        'Nội thất T3 không có cao độ trong mặt bằng → dùng bảng chiều cao furniture_heights.',
        'Nhóm fl: sàn/dầm của một cao độ thuộc tầng phía trên (dầm 3,25–3,50 thuộc T2; thép sàn +7,10 thuộc T3); cột BTCT tách đoạn tại +3,60.',
    ],
    'sources': {
        'MB': 'ban_ve_2d/mat_bang/data/mat_bang_T1.json (%s), mat_bang_T2.json (%s), mat_bang_T3.json (%s – cửa G/D, kệ TV, WD-WC, bỏ GT-SANH)' % (MB['T1']['meta'].get('date'), MB['T2']['meta'].get('date'), MB['T3']['meta'].get('date')),
        'KT': 'ban_ve_2d/data/kien_truc_2d.json (%s – model.stair = thang thực tế 09/11)' % KT['meta'].get('date'),
        'KF': 'khoi_luong/thep/v2510/khung_final.json (%s – %d cấu kiện, %s kg cấu kiện / %s kg tổng cách chủ nhà; TH1–TH4 + thang ngoài bảng)' % (
            KF.get('meta', {}).get('date'), KF['totals']['members'], f"{KF['totals']['members_kg']:,.1f}".replace(',', ' ').replace('.', ','),
            f"{KF['totals']['grand_kg']:,}".replace(',', ' ')),
        'STAIR': 'layout_ADE/thang_sat/thang_sat_spec.json qua ban_ve_2d/thang_sat_geom.py (chủ nhà duyệt 09/11 21:09)',
        'LR': 'khoi_luong/bo_tri_tam/layout_results.json (%s – roof %d tấm 1100×600×100; cả nhà %d tấm)' % (
            LR.get('meta', {}).get('date'), LRR['tot']['panels'], int(LR['grand']['KF']['panels_all'])),
        'GF': 'khoi_luong/bo_tri_tam/geom_floors_roof.json (%s) – kiểm tra hàm mái: %s' % (GF.get('meta', {}).get('date'), '; '.join(ROOF_LV_CHECK)),
        'not_used': 'khoi_luong/thep/khung_thep.json (khung cũ – ĐÃ THAY THẾ)',
    },
    'furniture_heights': {k: list(v) for k, v in H.items()},
    'counts': counts,
    'piece_counts': piece_counts,
    'bbox_all': [R(v) for v in bb],
    'bbox_building': [R(v) for v in bb_bld],
    'checks': {
        'errors': errors,
        'nan_values': len(bad),
        'door_leaves_outside_openings': leaf_issues,
        'furniture_outside_rooms': furn_out,
        'walls_without_solid_piece': empty_walls,
        'furniture_skipped': skipped_furn,
    },
    'notes': S.notes,
}

# 10/11 (sửa lỗi kiểm tra đợt 2): ký hiệu thang trên MẶT BẰNG web như tờ MB-01/02/03 – mặt bằng web là mô hình 3D cắt tại sàn + 1,20,
# nên phần trên mặt cắt bị mất. Lấy từ mat_bang_T*.json stairs[0] (thang_sat_geom.plan_record): 'seen' = bậc/chiếu tới thấy (nét mảnh,
# để thang đọc được cả nền tối / Vật liệu), 'above' = bậc + chiếu tới còn đi lên trên mặt cắt (nét đứt), 'brk' = đường gãy tại cổ bậc
# đầu tiên vượt mặt cắt, 'walks' = đường đi (chấm đầu, mũi tên cuối, LÊN/XUỐNG), 'tags' = cốt chiếu tới / chữ.
def break_symbol(p0, p1, ext=0.12, kink=0.12):
    (ax, ay), (bx, by) = p0, p1
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    nx, ny = -uy, ux
    mx, my = (ax + bx) / 2, (ay + by) / 2
    pts = [(ax - ux * ext, ay - uy * ext), (mx - ux * 0.08, my - uy * 0.08), (mx - ux * 0.02 + nx * kink, my - uy * 0.02 + ny * kink),
           (mx + ux * 0.02 - nx * kink, my + uy * 0.02 - ny * kink), (mx + ux * 0.08, my + uy * 0.08), (bx + ux * ext, by + uy * ext)]
    return [[R(x), R(y)] for x, y in pts]


def lv_vi(t):
    return t.replace('.', ',')


stair_plan = {}
for fl_ in ('T1', 'T2', 'T3'):
    st_ = MB[fl_]['stairs'][0]
    d_ = dict(cut=R(st_['cut_z']), seen=[], above=[], brk=[], walks=[], tags=[])
    for pr in st_['prims']:
        if pr['kind'] == 'line':
            d_['above' if pr.get('style') == 'above' else 'seen'].append([[R(x), R(y)] for x, y in pr['pts']])
        elif pr['kind'] == 'break':
            d_['brk'].append(break_symbol(pr['p0'], pr['p1']))
    for w in st_.get('walks', []):
        pts = [[R(x), R(y)] for x, y in w['pts']]
        (ax, ay), (bx, by) = pts[0], pts[1]
        d_['walks'].append(dict(pts=pts, t=w['label'], dot=bool(w.get('start_dot')), arrow=w.get('arrow') == 'end',
                                lp=[R((ax + bx) / 2), R((ay + by) / 2)], stair=w['stair'], note=w.get('note', '')))
    for lv in st_.get('levels', []):
        d_['tags'].append(dict(t=lv_vi(lv['text']), xy=[R(lv['at'][0]), R(lv['at'][1])], k='lv', note=lv.get('where', '')))
    for tx in st_.get('texts', []):
        d_['tags'].append(dict(t=lv_vi(tx['text']), xy=[R(tx['at'][0]), R(tx['at'][1])], k='tx'))
    stair_plan[fl_] = d_
S.notes.append('Mặt bằng web – ký hiệu thang (10/11): ' + '; '.join(
    f"{k}: {len(v['seen'])} nét thấy, {len(v['above'])} nét đứt trên mặt cắt, {len(v['brk'])} đường gãy, "
    f"{len(v['walks'])} đường đi ({', '.join(w['t'] for w in v['walks'])}), {len(v['tags'])} cốt/chữ" for k, v in stair_plan.items()))

# 10/11 đợt 2b: roof levels for the viewer's level marks / titles (from kien_truc_2d model.roof – nothing typed here) and the steel
# summary line (khung_final totals: 4 cách tính chỉ có tổng cách chủ nhà trong khung_final; số chi tiết ở bảng thép)
EAVE = {e['id']: e for e in KRF.get('eaves', [])}
meta['roof_levels'] = {
    'ridge_top': R(KRF['ridge']['z_top']), 'ridge_under': R(KRF['ridge']['z_under']),
    'eave_front_top': R(EAVE['MEP-TRUOC']['z_top']), 'eave_rear_top': R(EAVE['MEP-SAU']['z_top']),
    'eave_D_top': R(EAVE['MEP-D']['z_top']), 'steel_eave': 10.8, 'steel_ridge': 11.2, 'rise': R(RISE),
    'panels': LRR['tot']['panels'], 'panels_house': int(LR['grand']['KF']['panels_all']),
    'panel': '1100×600×100', 'lattice_bars': lat_n, 'lattice_m': R(lat_m), 'lattice_kg': R(lat_kg),
    'ac_top': R(AC_TOP), 'ac_units': len(ac['units']),
}
meta['steel_summary'] = {
    'members': len(S.lists['steel']), 'members_kg': R(steel_kg), 'lattice_n': lat_n, 'lattice_kg': R(lat_kg),
    'grand_kg': KF['totals']['grand_kg'], 'grand_kg_0911': KF['totals'].get('grand_kg_0911'),
    'by_part': KF['totals'].get('by_part'), 'rack_est_kg': ac.get('steel_est_kg'),
    'note': 'cách chủ nhà = thép cấu kiện + gói + 8 %; chưa gồm bản mã, bu lông, BD-SAN, giá cục nóng GD-CN (ước riêng)',
}

scene = {
    'meta': meta,
    'stair_plan': stair_plan,
    'levels': [
        {'id': 'MONG', 'z': -1.95, 'label': '−1,950', 'name': 'Đáy móng'},
        {'id': 'SAN', 'z': -0.6, 'label': '−0,600', 'name': 'Sân vườn'},
        {'id': 'T1', 'z': 0.0, 'label': '±0,000', 'name': 'Tầng 1 – Nhà chủ'},
        {'id': 'T2', 'z': 3.6, 'label': '+3,600', 'name': 'Tầng 2 – Căn A, Căn B, Văn phòng'},
        {'id': 'T3', 'z': 7.2, 'label': '+7,200', 'name': 'Tầng 3 – Căn D, E, G'},
        {'id': 'MEP-MAI', 'z': 10.8, 'label': '+10,800', 'name': 'Mép mái (đỉnh thép trục 1* / 4)'},
        {'id': 'NOC', 'z': 11.2, 'label': '+11,200', 'name': 'Nóc (đỉnh thép trục 2)'},
        {'id': 'NOC-MAI', 'z': R(KRF['ridge']['z_top']), 'label': fmt_lv(KRF['ridge']['z_top']), 'name': 'Nóc – mặt mái chống thấm (10/11: +0,05 đan)'},
    ],
    'level_marks': [{'id': l['id'], 'z': R(l['z']), 'label': l['label'], 'kind': l.get('kind', '')} for l in KT['levels']],
    'groups': [
        {'id': 'MONG', 'name': 'Móng', 'z': [-2.05, -0.2], 'default': False},
        {'id': 'SITE', 'name': 'Sân vườn + xung quanh', 'z': [-0.9, 2.4], 'default': True},
        {'id': 'T1', 'name': 'Tầng 1', 'z': [-0.6, 3.6], 'default': True},
        {'id': 'T2', 'name': 'Tầng 2', 'z': [3.25, 7.2], 'default': True},
        {'id': 'T3', 'name': 'Tầng 3', 'z': [6.85, 11.3], 'default': True},
        {'id': 'MAI', 'name': 'Mái + khung mái', 'z': [10.4, 13.2], 'default': True},
    ],
    'layers': [
        {'id': 'walls', 'name': 'Tường', 'default': True}, {'id': 'windows', 'name': 'Cửa sổ / kính', 'default': True},
        {'id': 'doors', 'name': 'Cửa đi', 'default': True}, {'id': 'slabs', 'name': 'Sàn', 'default': True},
        {'id': 'beams', 'name': 'Dầm BTCT', 'default': True}, {'id': 'columns', 'name': 'Cột BTCT', 'default': True},
        {'id': 'steel', 'name': 'Khung thép', 'default': True}, {'id': 'roof', 'name': 'Mái', 'default': True},
        {'id': 'roof_panels', 'name': 'Tấm ALC mái (bố trí)', 'default': False},
        {'id': 'stairs', 'name': 'Cầu thang', 'default': True}, {'id': 'railings', 'name': 'Lan can', 'default': True},
        {'id': 'rooms', 'name': 'Phòng (màu sàn + tên)', 'default': True},
        {'id': 'furniture', 'name': 'Nội thất', 'default': True}, {'id': 'equipment', 'name': 'Thiết bị mái', 'default': True},
        {'id': 'site', 'name': 'Sân / rào / đường', 'default': True}, {'id': 'foundations', 'name': 'Móng', 'default': False},
        {'id': 'demolition', 'name': 'Phá dỡ / dời (bóng đỏ)', 'default': False},
    ],
    'views': [   # camera presets, Blender coords (pos = eye, target = look-at)
        {'id': 'mat-tien', 'name': 'Mặt tiền (từ đường)', 'pos': [34.0, -15.0, 6.5], 'target': [9.0, -5.0, 4.5]},
        {'id': 'goc-dong-nam', 'name': 'Góc đông-nam', 'pos': [28.0, 12.0, 14.0], 'target': [8.0, -5.0, 5.0]},
        {'id': 'mat-sau', 'name': 'Mặt sau (bắc)', 'pos': [-18.0, 6.0, 9.0], 'target': [7.0, -5.0, 5.0]},
        {'id': 'tren-xuong', 'name': 'Nhìn từ trên', 'pos': [9.0, -5.0, 38.0], 'target': [9.0, -5.0, 0.0]},
        {'id': 'tang-1', 'name': 'Tầng 1 (ẩn T2+)', 'pos': [16.0, 9.0, 13.0], 'target': [7.5, -5.0, 0.5], 'show_up_to': 'T1'},
        {'id': 'tang-2', 'name': 'Tầng 2 (ẩn T3+)', 'pos': [16.0, 9.0, 16.5], 'target': [7.5, -5.0, 4.1], 'show_up_to': 'T2'},
        {'id': 'tang-3', 'name': 'Tầng 3 (ẩn mái)', 'pos': [16.0, 9.0, 20.0], 'target': [7.5, -5.0, 7.7], 'show_up_to': 'T3'},
        {'id': 'khung', 'name': 'Khung thép', 'pos': [24.0, 10.0, 16.0], 'target': [8.0, -5.0, 8.5], 'layers_only': ['steel', 'columns', 'beams', 'slabs']},
    ],
    'materials': MATERIALS,
    'flat_colors': FLAT_COLORS,
    'steel_sections': steel_sections,
    'flats': flats,
    'site_info': {
        'lot': [[R(p[0]), R(p[1])] for p in lot], 'lot_area_m2': site['lot']['area_m2'],
        'garden_z': -0.6, 'trees': trees, 'grids': grids,
        'gates': site['gates'],
        'side_fences': {'lines': site['side_fences']['lines'], 'note': site['side_fences']['note']},
        'north_arrow': {'dir': [-1, 0], 'at': [-3.0, 3.0], 'label': 'B'},
        'street_side': '+x (trục 5, x = 20): vỉa hè 3,5 m + đường 7,5 m',
    },
}
for k in ORDER:
    scene[k] = S.lists[k]

out = os.environ.get('SCENE_OUT') or os.path.join(OUT_DIR, 'scene.json')     # SCENE_OUT = scratch run (tests)
with open(out, 'w', encoding='utf-8') as fh:
    json.dump(scene, fh, ensure_ascii=False, separators=(',', ':'))
size = os.path.getsize(out)

print('scene.json', out, f'{size / 1024:.1f} KB')
print('counts', json.dumps(counts, ensure_ascii=False))
print('pieces', json.dumps(piece_counts, ensure_ascii=False))
print('bbox_all', meta['bbox_all'], 'bbox_building', meta['bbox_building'])
print('errors', errors)
print('door leaves outside openings', leaf_issues)
print('furniture outside rooms', furn_out)
print('walls without solid pieces', empty_walls)
print('furniture skipped', skipped_furn)
for n in S.notes:
    print('NOTE', n)
if errors:
    sys.exit(1)
