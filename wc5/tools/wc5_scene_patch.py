#!/usr/bin/env python3
"""WC5 – put the 25/11 layout of the apartment WCs (FOTARI combo; owner 26/11: terrazzo 30×60 floor + walls up to 2,7 m, no
shower glass) into a 3D-viewer scene.json.

R4 26/11 (owner 11:55 / 11:56–11:58): the renovated WCs are the keys of layout "wcs" (A, D, E, G); a WC listed in layout
"kept_wcs" (B, T2-08: "wc b là nvs cũ, ko ốp, dùng lại", choice (a)) is NOT renovated – nothing of it is flagged wc5_old
(old fixtures 658–662, glass 57 T2-G08a / 58 T2-G08b, floor overlay, shaft HG-BE, slab under it all stay visible with the
layer on), nothing new is made in / for it (no fixtures, tiles, threshold, false wall, shaft HG-K1-T2, slab hole / recess,
door undercut); it only gets a note appended to its room info (old text kept in wc5_info_old) and a view "wc-b" (keep: true)
that shows the old WC. The B-specific construction code below runs only when B is in "wcs" again.

Usage:  wc5_scene_patch.py <scene_in.json> <scene_out.json> [--layout wc_layout.json]

Source of truth: 3d/work/wc5/wc_layout.json (R3 26/11 – same tile schema as R2, 300×600 pieces; optional per-WC
"wall_tile"). Nothing in the layout is changed or re-derived; only geometry for the viewer is generated from it.

26/11 owner decision ("ốp tường + nền nhà vệ sinh + bỏ kính"):
  * floor pieces: mat 'wc_tile_terrazzo' (Kết cấu colour) + "vl": 'gach_terrazzo_san_3060' (Vật liệu library id, viewer
    block WC5c); texts → terrazzo 30×60; wall tile (W['wall_tile'], if the layout has it) only as text in room info / tile notes
    (the wall finish itself comes from mat/materials.json mapping.rooms).
  * ALL shower glass of the renovated WCs flagged wc5_old (56 T2-G04, 96 KT-WC-D, 97 KT-WC-E, 98 KT-WC-G; B glass 57 / 58 only if B is renovated);
    no new glass, no glass-door hardware (the 25/11 shortened B/D, re-footed E and G glass door are gone).

What the patch does (everything new carries "wc5_new": true; the viewer shows it while the layer "wc5" is on):
  * vanity_2611.json (owner 26/11, optional, --vanity / --no-vanity): in the WCs listed there the stone counter + vessel basin
                 + round mirror are replaced by a wall-hung vanity with integrated basin (vanity_basin) + mirror cabinet
                 (mirror_cabinet) + the basin mixer on its deck; the 25/11 checks of those WCs are recomputed for the vanity.
  * furniture  – the 10 fixtures of every WC as NEW parametric types (toilet_1pc, bidet_spray, shower_column, floor_drain,
                 stone_counter, vessel_basin, basin_mixer, round_mirror, towel_rack2; the water heater keeps type
                 water_heater), ref "WC5-<X>-<key>", room = WC room ref, card = rich Vietnamese tap card. Wall-mounted
                 heights are relative to the WC floor ±0 (levels.design_zero) – on T3 that floor is ≈ 65 / 32 mm above the
                 room floor, so every fixture of D, E, G is lifted with it. Extra: stone top of the WC B false wall.
  * wc_tiles   – NEW list: one object per tile piece (tile.pieces: poly + per-vertex level z_mm, plane, kind, cut), the
                 bedding under the tiles (bed: WC floor polygon, waterproofing + screed) and the granite threshold in
                 each WC door opening (levels.threshold). Tile tops = design_zero + z_mm (the drain sits at its level).
  * walls / windows / slabs – visible construction changes of R2 (mep_changes kind "3D"): WC B false wall 70 (+20) × 1,00
                 behind the toilet (25/11 glass changes dropped 26/11 – all shower glass removed); WC G wall-base
                 build-up 75 at x 8,10–8,80; WC E 100×100 skirting box
                 for the basin waste; WC A shaft HG-K2-T2 extended to wall T2-W07a; WC A vent OT-A-WC narrowed to 450 (+ the
                 wall kept beside it); T2 slab S-T2-KHOI copied with holes under WC A / B + the recessed slab there
                 (BTCT ≤ +3,536 / +3,541 – otherwise the A/B tiles, which slope below +3,600, would be hidden in the slab).
  * replaced originals are kept and flagged "wc5_old": true (viewer: hidden while the layer is on, shown when it is
    off): old WC furniture (ids 627–631, 658–662, 709–712, 734–737, 768–771), glass 56 / 57 / 58 / 96 / 97 / 98, shaft box HG-AD,
    window OT-A-WC (glass + frame), slab S-T2-KHOI and the floor overlays of the 5 WC rooms (the tiles replace them).
  * door leaves of the 5 WC doors get "wc5_z0" (leaf bottom ≥ threshold top + 8 = cut leaf) – used only while the layer is on.
  * room info of the 5 WCs → terrazzo 30×60 floor (+ wall tile) + WC floor level / step; the old text is kept in "wc5_info_old".
  * layer {id:'wc5', …, default:true}; views wc-a … wc-g (+ wc-moi, wc-moi-t2) with camera, floor, cut, clip height.
  * meta.wc5 = {revision, generated, source, tile_notes, terrazzo_2611, …}.

Display convention: every room floor overlay in the scene is drawn 12 mm above its level (rooms[].z = floor + 0,012); the
WC tiles, thresholds and fixtures use the same +12 mm so steps read correctly against the room floors around them.

Idempotent: a scene that already carries a wc5 patch is first stripped (new objects removed, flags / texts restored) and
then patched again → running the patch on its own output changes nothing. Written via .tmp + os.replace, compact JSON
(ensure_ascii False, separators , :) like mep_merge.py.
"""
import copy
import json
import math
import os
import re
import sys

GENERATED = '2026-11-26 12:58'      # R4 (WC B giữ nguyên, ốp 2,7 m) + soát dropB (trục chung góc WC B, nhắc MEP)
DISP = 0.012          # display offset of room floors in the scene (rooms[].z = floor + 0,012)
TILE_T = 0.010
TAG = 'ĐỀ XUẤT 25/11, sửa theo chủ nhà 26/11 – chờ chủ nhà duyệt'
ALL_WCS = ['A', 'B', 'D', 'E', 'G']          # the 5 apartment WCs of the 25/11 brief; R4: renovated = layout "wcs" (A, D, E, G)
WCS = ['A', 'D', 'E', 'G']                   # set from the layout in patch()
OLD_FURN_WC = {'A': list(range(627, 632)), 'B': list(range(658, 663)), 'D': list(range(709, 713)), 'E': list(range(734, 738)), 'G': list(range(768, 772))}
# 26/11 owner: ALL shower glass of the renovated WCs removed (no replacement) – id → (WC, ref); office WC glass 59 T2-G11 is not one of them
OLD_GLASS = {56: ('A', 'T2-G04'), 57: ('B', 'T2-G08a'), 58: ('B', 'T2-G08b'), 96: ('D', 'KT-WC-D'), 97: ('E', 'KT-WC-E'), 98: ('G', 'KT-WC-G')}
KEEP_TXT = 'giữ nguyên – WC cũ dùng lại (chủ nhà 26/11)'
CURTAIN_TXT = 'Bỏ vách kính tắm (chủ nhà 26/11) – gợi ý: thanh treo rèm tắm inox để nước không văng sang bồn cầu / cửa'
TILE_NAME = 'Gạch terrazzo trắng 30×60 porcelain mờ (ảnh chủ nhà 26/11)'
TILE_SHORT = 'terrazzo 30×60'
TILE_VL = 'gach_terrazzo_san_3060'          # Vật liệu library id of the floor pieces (mat/materials.json; viewer block WC5c)
TILE_BOX = 'giả định 8 viên/hộp = 1,44 m²/hộp; giá chờ báo giá'
BADGE_2611 = 'ĐỀ XUẤT 26/11'        # tap-card badge of parts chosen by the owner 26/11 (terrazzo pieces, vanity set) – viewer block WC5c
STALE_MATS = ['wc_tile_60415']              # materials of older runs of this patch – removed by strip()
NEW_MATS = {
    'wc_tile_terrazzo': {'c': '#E9E7E2', 'name': 'Gạch terrazzo trắng 30×60 mờ (sàn + tường WC, chủ nhà 26/11)'},
    'wc_bed': {'c': '#B7B4AD', 'name': 'Lớp chống thấm + vữa tạo dốc sàn WC'},
    'wc_threshold': {'c': '#7E8184', 'name': 'Ngạch đá granite xám (vát 2 cạnh)'},
    'wc_inox': {'c': '#B9BEC2', 'name': 'Inox 304 xước'},
    'wc_stone': {'c': '#E6E4DF', 'name': 'Đá bàn lavabo trắng vân mây'},
}
LAYER = {'id': 'wc5', 'name': 'WC mới 25/11', 'title': 'WC mới FOTARI + gạch terrazzo 30×60 (26/11)', 'default': True}
R10_TXT = ('chưa có hệ số chống trơn của gạch (mặt mờ) – khu tắm cần ≥ R10: mang mẫu thử ướt tại cửa hàng (đổ nước, đi chân trần); '
           'trơn thì chọn mã nhám cùng màu cho khu tắm')

# per WC: view camera direction (from target, Blender coords), vertical cut that removes the camera-side wall
VIEW = {
    'A': {'dir': (1.0, -0.15, 1.7), 'cut': {'mode': 'cross', 'at': 2.74, 'flip': False}},
    'B': {'dir': (1.0, 0.2, 1.7), 'cut': {'mode': 'cross', 'at': 1.74, 'flip': False}},
    'D': {'dir': (1.0, 0.15, 1.7), 'cut': {'mode': 'cross', 'at': 2.31, 'flip': False}},
    'E': {'dir': (-0.15, 1.0, 1.7), 'cut': {'mode': 'long', 'at': -7.41, 'flip': False}},
    # G: the towel rack hangs on the door-side wall → look from the server room (wall T3-W17 cut away) instead
    'G': {'cut': {'mode': 'long', 'at': -8.31, 'flip': False}, 'pos': [7.9, -5.6, 11.6], 'target': [7.78, -9.1, 8.0],
          'cut_txt': 'bỏ tường phía phòng kỹ thuật – server'},
}
# cut planes sit ≥ 6 cm inside the door wall: the leaf handle stub (0,055 past the leaf) must be cut away too
FB = {('x', 1): 'x0', ('x', -1): 'x1', ('y', 1): 'y0', ('y', -1): 'y1'}   # layout face (axis, room side) → back side of the box
CLIP_ABOVE = 2.75     # WC views: hide everything higher than WC floor + 2,75 (walls, ceiling, floor above)


# ---------------------------------------------------------------- formatting
def fnum(v, d=2):
    s = ('%.' + str(d) + 'f') % abs(v)
    if '.' in s:
        a, b = s.split('.')
    else:
        a, b = s, ''
    if len(a) > 3:
        a = a[:-3] + ' ' + a[-3:]
    s = a + (',' + b if b else '')
    return ('−' if v < 0 and float(s.replace(',', '.').replace(' ', '')) != 0 else '') + s


def flv(z):            # absolute level "+3,600"
    return ('+' if z >= 0 else '−') + fnum(abs(z), 3)


def frel(m):           # relative to WC floor, metres "+0,41"
    return ('+' if m >= 0 else '−') + fnum(abs(m), 2)


def fmm(mm, d=0):
    return ('+' if mm > 0 else '') + fnum(mm, d) if mm != 0 else '0'


def r4(v):
    return round(v + 0.0, 4)


def mount_txt(mount):
    out = []
    for k, v in (mount or {}).items():
        if isinstance(v, (int, float)):
            out.append(k + ' ' + frel(v))
        else:
            out.append(k + ' ' + str(v))
    return ' · '.join(out)


def owner_txt(s):
    """card text for the owner: drop internal MEP ids (dx-…), ASCII hyphen before a number → minus sign, space before '(x−)'"""
    if not isinstance(s, str):
        return s
    s = re.sub(r'\s*\(dx-[a-z]+-\d+\)', '', s)
    s = re.sub(r'quạt dx-dien-\d+', 'quạt hút', s)
    s = re.sub(r'^dx-cap-\d+', 'vị trí theo đề xuất cấp nước', s)
    s = re.sub(r'\(dx-[a-z]+-\d+\s*', '(', s)
    s = re.sub(r'dx-[a-z]+-\d+', 'đề xuất MEP', s)
    s = re.sub(r'(?<![\w\d])-(?=\d)', '−', s)
    s = re.sub(r'(\w)\(([xy][−+])\)', r'\1 (\2)', s)
    return s


# ---------------------------------------------------------------- 26/11 terrazzo texts (R3 keys optional → skipped when absent)
def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def wall_tile_txt(W, short=False):
    """one line on the wall tile of a WC from W['wall_tile'] (R3) – '' when the layout has none"""
    wt = W.get('wall_tile')
    if not isinstance(wt, dict):
        return ''
    h, top, ceil = wt.get('height_m'), wt.get('top_abs'), wt.get('ceiling_abs')
    s = 'ốp tường cùng gạch, nằm ngang %s, xếp thẳng hàng, ron 2 mm' % (wt.get('orient') or 'ngang 600×300').replace('ngang ', '')
    if num(top) and num(ceil) and top < ceil - 1e-3:      # R4: 2,7 m from ±0 stops below the ceiling (T2)
        s += ', cao ' + (fnum(h, 2) + ' m trên ±0 ' if num(h) else '') + '(tới ' + flv(top) + '; phía trên sơn chống ẩm tới trần thả ' + flv(ceil) + ')'
    elif num(top) or num(h):
        s += ', cao tới trần thả' + (' ' + flv(top) if num(top) else '') + (' (' + fnum(h, 2) + ' m trên ±0' + (' – trần thấp hơn 2,7 m' if num(h) and h < 2.7 - 1e-3 else '') + ')' if num(h) else '')
    if short:
        return s
    q = []
    if num(wt.get('area_m2')):
        op = sum(f.get('openings_m2') or 0 for f in wt.get('faces') or [] if isinstance(f, dict) and num(f.get('openings_m2')))
        q.append(fnum(wt['area_m2'], 2) + ' m²' + (' (đã trừ cửa, ô thoáng ' + fnum(op, 2) + ' m²)' if op > 0.005 else ''))
    if num(wt.get('tiles_net')):
        q.append('cần ' + fnum(wt['tiles_net'], 0) + ' viên')
    if num(wt.get('tiles_buy')):
        q.append('mua ' + fnum(wt['tiles_buy'], 0) + ' viên (+10 %)')
    if num(wt.get('boxes_if_alone')):
        q.append('≈ ' + fnum(wt['boxes_if_alone'], 0) + ' hộp nếu mua riêng WC này')
    return s + (': ' + ', '.join(q) if q else '')


def buy_txt(L):
    """purchase line for the 5 WCs from L['totals'] (floor + wall when the layout gives them) – '' when nothing usable"""
    t = L.get('totals') or {}
    out = []
    for key, lbl in (('floor', 'sàn'), ('wall', 'tường')):
        d = t.get(key) if isinstance(t.get(key), dict) else ({k[len(key) + 1:]: v for k, v in t.items() if k.startswith(key + '_')} if key == 'wall' else t)
        net, buy, box = d.get('tiles_net'), d.get('tiles_buy'), d.get('boxes')
        if not num(net) and not num(buy):
            continue
        s = lbl + ' ' + (fnum(net, 0) + ' viên' if num(net) else '') + (' → mua ' + fnum(buy, 0) + ' viên' if num(buy) else '')
        out.append(s + (' ≈ ' + fnum(box, 0) + ' hộp' if num(box) else ''))
    if isinstance(t.get('all'), dict) and num(t['all'].get('boxes')):
        out.append('tổng ≈ ' + fnum(t['all']['boxes'], 0) + ' hộp')
    elif num(t.get('boxes_total')):
        out.append('tổng ≈ ' + fnum(t['boxes_total'], 0) + ' hộp')
    elif num(t.get('boxes')):   # R3 layout: top-level totals of floor + wall bought together
        s = 'tổng ' + (fnum(t['tiles_net'], 0) + ' viên → mua ' if num(t.get('tiles_net')) else '') + \
            (fnum(t['tiles_buy'], 0) + ' viên → ' if num(t.get('tiles_buy')) else '') + 'đặt ' + fnum(t['boxes'], 0) + ' hộp'
        if num(t.get('tile_per_box')):
            s += ' (' + fnum(t['boxes'] * t['tile_per_box'], 0) + ' viên' + (' ≈ ' + fnum(t['m2_boxes'], 2) + ' m²' if num(t.get('m2_boxes')) else '') + ')'
        out.append(s)
    return ('Mua chung %d WC: ' % len(L.get('wcs') or WCS) + '; '.join(out) + ' (' + TILE_BOX + ')') if out else ''


# ---------------------------------------------------------------- strip a previous run
def strip(S):
    for k, v in list(S.items()):
        if not isinstance(v, list):
            continue
        keep = []
        for o in v:
            if isinstance(o, dict) and o.get('wc5_new'):
                continue
            if isinstance(o, dict):
                if 'wc5_info_old' in o:
                    o['info'] = o.pop('wc5_info_old')
                o.pop('wc5_old', None)
                o.pop('wc5_z0', None)
            keep.append(o)
        S[k] = keep
    S.pop('wc_tiles', None)
    S['layers'] = [l for l in S.get('layers', []) if l.get('id') != 'wc5']
    S['views'] = [v for v in S.get('views', []) if not str(v.get('id', '')).startswith('wc-')]
    for m in list(NEW_MATS) + STALE_MATS:
        S.get('materials', {}).pop(m, None)
    m = S.get('meta', {}).pop('wc5', None)
    if m and 'generated_before' in m:
        S['meta']['generated'] = m['generated_before']
    return S


# ---------------------------------------------------------------- geometry helpers
def bbox_pts(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def dedupe(poly):
    out = []
    for p in poly:
        q = [r4(p[0]), r4(p[1])]
        if out and abs(out[-1][0] - q[0]) < 1e-6 and abs(out[-1][1] - q[1]) < 1e-6:
            continue
        out.append(q)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def poly_area(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return a / 2


def faces_of(W):
    """axis-aligned obstacle faces of a WC: list of (axis 'x'|'y', coord, lo, hi, side) – side = +1 if the free room is on the + side"""
    F = []
    rects = []
    C = W['context']
    for w in C.get('walls', []):
        rects.append(w['rect'])
    for c in C.get('columns', []):
        rects.append(c['box'][:2] + c['box'][3:5] if len(c['box']) == 6 else c['box'])
    for k in ('shaft', 'falsewall', 'parapet'):
        if isinstance(C.get(k), dict) and C[k].get('rect'):
            rects.append(C[k]['rect'])
    if isinstance(C.get('parapet'), dict) and C['parapet'].get('infill'):
        rects.append(C['parapet']['infill'])
    for r in rects:
        x0, y0, x1, y1 = r[0], r[1], r[2], r[3]
        F += [('x', x0, y0, y1, -1), ('x', x1, y0, y1, +1), ('y', y0, x0, x1, -1), ('y', y1, x0, x1, +1)]
    for poly in W['floor_poly'] + [W['room_poly']]:
        P = poly
        A = poly_area(P)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            if abs(a[0] - b[0]) < 1e-6:           # edge along y at x = a0; interior on the left of a→b for CCW
                dy = b[1] - a[1]
                inside = (-1 if dy > 0 else 1) * (1 if A > 0 else -1)   # CCW: going +y, interior is −x
                F.append(('x', a[0], min(a[1], b[1]), max(a[1], b[1]), inside))
            elif abs(a[1] - b[1]) < 1e-6:
                dx = b[0] - a[0]
                inside = (1 if dx > 0 else -1) * (1 if A > 0 else -1)   # CCW: going +x, interior is +y
                F.append(('y', a[1], min(a[0], b[0]), max(a[0], b[0]), inside))
    return F


def back_side(W, box):
    """side of an axis-aligned box that sits against a wall: 'x0' | 'x1' | 'y0' | 'y1'"""
    x0, y0, x1, y1 = box[0], box[1], box[3], box[4]
    best, bs = 1e9, None
    for ax, c, lo, hi, side in faces_of(W):
        if ax == 'x':
            ov = min(hi, y1) - max(lo, y0)
            if ov < min(0.05, (y1 - y0) * 0.5):
                continue
            for s, coord, need in (('x0', x0, +1), ('x1', x1, -1)):
                d = (coord - c) * need
                if d > -0.04 and d < best and side == need:
                    best, bs = d, s
        else:
            ov = min(hi, x1) - max(lo, x0)
            if ov < min(0.05, (x1 - x0) * 0.5):
                continue
            for s, coord, need in (('y0', y0, +1), ('y1', y1, -1)):
                d = (coord - c) * need
                if d > -0.04 and d < best and side == need:
                    best, bs = d, s
    return bs or ('x0' if (x1 - x0) < (y1 - y0) else 'y0')


def wall_normal(W, p):
    """unit normal (into the room) of the wall face nearest to point p (x, y)"""
    best, n = 1e9, (1.0, 0.0)
    for ax, c, lo, hi, side in faces_of(W):
        if ax == 'x':
            if not (lo - 0.02 <= p[1] <= hi + 0.02):
                continue
            d = abs(p[0] - c)
            if d < best and (p[0] - c) * side > -0.03:
                best, n = d, (float(side), 0.0)
        else:
            if not (lo - 0.02 <= p[0] <= hi + 0.02):
                continue
            d = abs(p[1] - c)
            if d < best and (p[1] - c) * side > -0.03:
                best, n = d, (0.0, float(side))
    return n


SIDE_OF = {(1, 0): 'x0', (-1, 0): 'x1', (0, 1): 'y0', (0, -1): 'y1'}     # facing → back side


# ---------------------------------------------------------------- 26/11 vanity sets (vanity_2611.json)
def van_geom(W, V, D):
    """plan geometry of a wall-hung vanity (+ mirror cabinet) of vanity_2611.json in WC W: boxes, points, clearances"""
    ax, c, side = W['context']['faces'][V['face']]
    side = int(side)
    s0, s1 = V['s']
    sm = (s0 + s1) / 2

    def at(s, v):                      # along-wall coordinate s, distance v from the wall face → (x, y)
        return (s, c + side * v) if ax == 'y' else (c + side * v, s)

    def rect(d):
        lo, hi = sorted([c, c + side * d])
        return [s0, lo, s1, hi] if ax == 'y' else [lo, s0, hi, s1]

    d = V['d']
    G = {'ax': ax, 'c': c, 'side': side, 'sm': sm, 'back': FB[(ax, side)], 'rect': rect(d),
         'mrect': rect(V['mirror']['d']), 'faucet': at(sm, V['faucet_v']), 'bowl': at(sm, d * 0.57)}
    fx = {f['key']: f for f in W['fixtures']}
    chk = []
    tc = fx['bon_cau']['center']
    t_along, t_off = (tc[0], tc[1] - c) if ax == 'y' else (tc[1], tc[0] - c)
    if abs(t_off) < 1.0 and not (s0 <= t_along <= s1):
        v = round(min(abs(t_along - s0), abs(t_along - s1)) * 1000)
        chk.append({'item': 'Tim bồn cầu → cạnh tủ lavabo', 'value_mm': v, 'limit_mm': 381, 'rec_mm': 400, 'ok': v >= 381})
    G['toilet_mm'] = chk[0]['value_mm'] if chk else None
    front = c + side * d
    opp = [f for f in W['context']['faces'].values() if f[0] == ax and int(f[2]) == -side and (f[1] - front) * side > 0]
    if opp:
        v = round(min(abs(f[1] - front) for f in opp) * 1000)
        chk.append({'item': 'Trống trước tủ lavabo', 'value_mm': v, 'limit_mm': 533, 'rec_mm': 600, 'ok': v >= 533})
    dr = W['context'].get('door') or {}
    if dr.get('hinge') and 'VÀO' in (dr.get('opens') or ''):
        r = G['rect']
        hx, hy = dr['hinge']
        dx = max(r[0] - hx, 0, hx - r[2])
        dy = max(r[1] - hy, 0, hy - r[3])
        v = round((math.hypot(dx, dy) - dr['leaf'] / 1000.0) * 1000)
        chk.append({'item': 'Cánh cửa mở vào → góc tủ lavabo', 'value_mm': v, 'limit_mm': 50, 'ok': v >= 50})
    bn = fx.get('binh_nl')
    if bn and bn.get('face') == V['face']:
        b = bn['box']
        lo, hi = (b[0], b[3]) if ax == 'y' else (b[1], b[4])
        v = round(max(lo - s1, s0 - hi, 0) * 1000)
        chk.append({'item': 'Tủ gương ↔ bình nóng lạnh (cùng tường)', 'value_mm': v, 'limit_mm': 100, 'ok': v >= 100})
    G['checks'] = chk
    return G


def van_checks(checks, G):
    """the 25/11 checks of a WC that now has a vanity: drop the stone-counter / basin / mirror ones, fix the toilet side"""
    out = []
    for c in checks:
        it, at_ = c['item'], ((c.get('at') or '') + ' ' + (c.get('min_at') or '')).lower()
        if 'lavabo' in it.lower() or 'bàn đá' in it.lower() or 'Gương' in it or 'gương' in at_:
            continue                                   # replaced by the vanity checks of van_geom()
        if 'bàn đá' in at_:
            if 'bồn cầu' not in it or G.get('toilet_mm') is None:
                continue                               # door sweep / bracket screws measured to the old counter
            v = G['toilet_mm']
            c = dict(c, value_mm=v, at='tủ lavabo', ok=v >= c.get('limit_mm', 381))
            if c.get('min_at') == 'bàn đá':
                c.update({'min_mm': v, 'min_at': 'tủ lavabo'})
        out.append(c)
    return out + G['checks']


def van_fixtures(W, V, G, fx, mk_furn, base_card, disp, zrel, wc_txt, notes_wc):
    """26/11 vanity set in WC W: tủ lavabo treo chậu liền (vanity_basin) + vòi (basin_mixer) + tủ gương (mirror_cabinet)"""
    r, mr, ax = G['rect'], G['mrect'], G['ax']
    w_mm, d_mm, h_mm = round(V['w'] * 1000), round(V['d'] * 1000), round(V['h'] * 1000)
    z_top, z_bot = disp(V['top_rel']), disp(V['top_rel'] - V['h'])
    wst = V['waste']
    wxy = wst['xy']
    wz = disp(zrel(*wxy)) if wst['trap'] == 'floor' else disp(0.10)
    s0, s1 = V['s']
    rng = ('x %s–%s' if ax == 'y' else 'y %s…%s') % (fnum(s0), fnum(s1))
    tam = ('x ' if ax == 'y' else 'y ') + fnum(G['sm'], 3)

    def ck(pred):
        return ['%s: %s %s mm (tối thiểu %s%s)' % ('Thông tin' if c.get('info') else 'Đạt' if c['ok'] else 'LƯU Ý', c['item'], fnum(c['value_mm'], 0), fnum(c['limit_mm'], 0),
                                                  ', nên ' + fnum(c['rec_mm'], 0) if c.get('rec_mm') else '') for c in G['checks'] if pred(c['item'])]

    src = 'bộ tủ theo ảnh chủ nhà gửi 26/11'
    f = {'name': 'Tủ lavabo treo %s chậu sứ liền' % V['size'], 'model': 'Tủ lavabo treo chậu sứ liền %s (%s)' % (V['size'], src),
         'mount': {'mặt chậu': V['top_rel'], 'đáy tủ': round(V['top_rel'] - V['h'], 3)},
         'status': 'thay bàn đá BĐ-019T + lavabo H871 của combo (chủ nhà đổi 26/11)'}
    mk_furn(W, 'tu-lavabo', 'vanity_basin', 'Tủ lavabo treo %s chậu sứ liền' % V['size'], [r[0], r[1], z_bot, r[2], r[3], z_top], 'furn_white',
            base_card(f, [['Kích thước', '%d × %d mm (rộng × sâu); cao thân ≈ %d – ước theo ảnh, chờ shop' % (w_mm, d_mm, h_mm), 1],
                          ['Vị trí', rng + ' · tâm chậu ' + tam, 1], ['Tường', V['wall_txt'], 1], ['Xi phông', wst['txt'], 1],
                          ['Cấp nước', '2 đầu chờ nóng / lạnh + van góc +0,55 nằm trong tủ (khoét lưng tủ)', 1]],
                      ck(lambda s: 'tủ lavabo' in s) + ['Màu theo ảnh: thân + 2 cánh xám kem mờ, tay nắm âm (rãnh đen trên đầu cánh), mặt chậu sứ trắng bo tròn góc phải – chờ shop xác nhận màu, kích thước']),
            {'back': G['back'], 'hand': V.get('hand', 'R'), 'trap': wst['trap'], 'waste_xy': [r4(wxy[0]), r4(wxy[1])], 'waste_z': r4(wz)})

    p, bc = G['faucet'], G['bowl']
    dv = (bc[0] - p[0], bc[1] - p[1])
    dl = math.hypot(*dv) or 1
    f = {'name': 'Vòi lavabo nóng lạnh', 'model': 'vòi lavabo nóng lạnh của combo FOTARI (hoặc vòi kèm bộ tủ nếu shop tặng)', 'mount': {'chân vòi': V['top_rel']},
         'status': 'lắp lỗ vòi trên mặt chậu tủ'}
    mk_furn(W, 'voi', 'basin_mixer', 'Vòi lavabo nóng lạnh', [p[0] - 0.03, p[1] - 0.03, z_top, p[0] + 0.03, p[1] + 0.03, z_top + V['faucet_h']], 'wc_inox',
            base_card(f, [['Đầu chờ nóng / lạnh', 'van góc +0,55 trong tủ, dây cấp mềm lên lỗ vòi', 1]], []),
            {'spout': [r4(dv[0] / dl), r4(dv[1] / dl)], 'reach': r4(min(0.16, max(0.08, dl - 0.02)))})

    M = V['mirror']
    zb, zt = disp(M['bottom_rel']), disp(M['bottom_rel'] + M['h'])
    f = {'name': 'Tủ gương %s (cửa gương + kệ hở)' % V['size'], 'model': 'Tủ gương treo kèm bộ tủ lavabo %s (%s)' % (V['size'], src),
         'mount': {'đáy tủ gương': M['bottom_rel'], 'đỉnh': round(M['bottom_rel'] + M['h'], 3)}, 'status': 'thay gương tròn GS-12 của combo'}
    mk_furn(W, 'tu-guong', 'mirror_cabinet', 'Tủ gương %s (cửa gương + kệ hở)' % V['size'], [mr[0], mr[1], zb, mr[2], mr[3], zt], 'furn_white',
            base_card(f, [['Kích thước', 'rộng %d × cao ≈ %d × sâu ≈ %d mm – ước theo ảnh, chờ shop' % (w_mm, round(M['h'] * 1000), round(M['d'] * 1000)), 1],
                          ['Cấu tạo', 'cửa gương bên trái, kệ hở 2 tầng bên phải (như ảnh), khung xám kem', 1], ['Vị trí', rng + ', thẳng trên tủ lavabo', 1]],
                      ck(lambda s: 'Tủ gương' in s)),
            {'back': G['back'], 'hand': V.get('hand', 'R')})


# ---------------------------------------------------------------- main patch
def patch(S, L, layout_rel, VAN=None):
    global WCS
    strip(S)
    WCS = [k for k in ALL_WCS if k in L['wcs']]                    # renovated WCs (R4: A, D, E, G)
    KEPT = {k: v for k, v in (L.get('kept_wcs') or {}).items() if k not in WCS}   # WC kept as is (R4: B)
    GLASS_TXT = 'Bỏ vách kính tắm %d WC %s (chủ nhà 26/11)' % (len(WCS), ', '.join(WCS)) + (
        '; WC %s giữ kính cũ' % ', '.join(KEPT) if KEPT else '')
    ids = [o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)]
    nid = [max(ids) + 1]

    def new_id():
        i = nid[0]
        nid[0] += 1
        return i

    S.setdefault('materials', {}).update(copy.deepcopy(NEW_MATS))
    furn = S['furniture']
    rooms = {r['ref']: r for r in S['rooms']}
    walls = {o['id']: o for o in S['walls']}
    wall_by_ref = {o['ref']: o for o in S['walls']}
    doors = S['doors']
    tiles = []
    views = []
    tile_notes = {}
    added = {'furniture': 0, 'walls': 0, 'windows': 0, 'slabs': 0, 'wc_tiles': 0}
    applied = []
    LW = L['wcs']
    van_done = []

    # ---- old furniture / glass flagged (renovated WCs only – a kept WC keeps its old fixtures + glass)
    fb = {o['id']: o for o in furn}
    for X in WCS:
        for i in OLD_FURN_WC[X]:
            fb[i]['wc5_old'] = True
    glass_gone = []
    for i, (X, ref) in OLD_GLASS.items():       # 26/11: every shower glass of the renovated WCs removed, none replaced
        if X not in WCS:
            continue
        g = walls.get(i)
        if not g or g.get('ref') != ref:
            raise SystemExit('glass %s (%s, WC %s) not found in scene.walls – scene version not supported' % (i, ref, X))
        g['wc5_old'] = True
        glass_gone.append('WC %s %s' % (X, ref))

    def mk_furn(W, key, typ, name, b, mat, card, extra=None):
        o = {'id': new_id(), 'fl': W['fl'], 'cat': 'furniture', 'mat': mat, 'ref': 'WC5-%s-%s' % (W['key'], key), 'type': typ,
             'name': name, 'room': W['room'], 'info': ' | '.join([name, W['room'], card.get('summary', '')] + card['notes'][:3]),
             'b': [[r4(v) for v in b]], 'wc5_new': True, 'card': card}
        if extra:
            o.update(extra)
        furn.append(o)
        added['furniture'] += 1
        return o

    def mk_wall(W, ref, name, mat, h, st, card, extra=None, fl=None):
        a = h[0]
        o = {'id': new_id(), 'fl': fl or W['fl'], 'cat': 'wall', 'mat': mat, 'ref': ref, 'name': name, 'st': st,
             't': r4(h[4] - h[3]), 'ax': 'x' if a == 0 else 'y', 'run': [r4(h[1]), r4(h[2])], 'across': [r4(h[3]), r4(h[4])],
             'h': [[a] + [r4(v) for v in h[1:]]], 'op': [], 'info': ' | '.join([ref + ' – ' + name, st] + card['notes'][:2]),
             'wc5_new': True, 'card': card}
        if extra:
            o.update(extra)
        S['walls'].append(o)
        added['walls'] += 1
        return o

    for X in WCS:
        W = LW[X]
        W = dict(W)
        W['key'] = X
        fl, ffl, zero = W['fl'], W['ffl'], W['levels']['design_zero']
        lev = W['levels']
        room = rooms[W['room']]
        flat = W['flat']
        wc_txt = 'WC %s (%s) · %s' % (X, W['room'], flat)
        dz = zero - ffl
        drain = W['drains'][0]
        dxy = drain['xy']
        slope = lev['slope_pct'] / 100.0

        def zrel(x, y):           # tile top relative to ±0 (m) – 4 planes folded on the 45° diagonals through the drain
            return lev['drain_rel_mm'] / 1000.0 + slope * max(abs(x - dxy[0]), abs(y - dxy[1]))

        def disp(rel):            # display z of a level relative to ±0
            return zero + rel + DISP

        def absz(zbox):           # box z of the layout (relative to ffl) → display z
            return zero + (zbox - ffl) + DISP

        V = None
        if VAN and X in VAN.get('wcs', {}):
            V = dict(VAN.get('defaults', {}), **VAN['wcs'][X])
            V['mirror'] = dict(VAN.get('defaults', {}).get('mirror', {}), **VAN['wcs'][X].get('mirror', {}))
            VG = van_geom(W, V, None)
            W['checks'] = van_checks(W.get('checks', []), VG)
        checks = W.get('checks', [])

        def chk(pred):
            out = []
            for c in checks:
                if not pred(c['item']):
                    continue
                v = c.get('value_mm')
                val = (fnum(v, 0) + ' mm' if isinstance(v, (int, float)) else '') + (' (' + c['at'] + ')' if c.get('at') and not isinstance(v, (int, float)) else '')
                lim = ' – tối thiểu ' + fnum(c['limit_mm'], 0) if c.get('limit_mm') else ''
                note = re.sub(r'^thông tin\s*[–-]\s*', '', c.get('note') or '') if c.get('info') else c.get('note') or ''   # info rows: not pass/fail
                out.append(('Thông tin' if c.get('info') else 'Đạt' if c.get('ok') else 'LƯU Ý') + ': ' + c['item'] + ' ' + val.strip() + lim + (' – ' + note if note else ''))
            return out

        notes_wc = W.get('notes', [])
        lvl_txt = '±0 sàn WC tại cửa = ' + flv(zero) + (' (cao hơn sàn phòng ≈ ' + fnum(dz * 1000, 0) + ' mm)' if dz > 0.001 else ' (bằng sàn phòng nếu mặt BTCT ≤ ' + flv(lev['slab_max_flush']) + ')')

        fx = {f['key']: f for f in W['fixtures']}

        def base_card(f, rows, notes, title=None):
            r = [['Mẫu', f.get('model', ''), 1]]
            r += rows
            if f.get('mount'):
                r.append(['Lắp đặt', mount_txt(f['mount']) + ' (so với sàn WC)', 1])
            r.append(['WC', wc_txt, 1])
            if f.get('status'):
                r.append(['So với bố trí cũ', f['status'], 1])
            return {'kind': 'Thiết bị WC mới', 'title': title or f['name'], 'rows': r, 'notes': notes + [TAG],
                    'summary': f.get('model', '')}

        # 1 toilet
        f = fx['bon_cau']
        bx = f['box']
        z0 = disp(zrel(*f['center']))
        back = SIDE_OF[tuple(int(round(v)) for v in f['facing'])]
        ri = W.get('rough_in', {})
        notes = []
        if ri:
            notes.append('Tâm xả thiết kế %s mm tới mặt ốp 20 (bồn FOTARI cần 300); lõi xả %s → (%s; %s), dời %s / %s mm' % (
                fnum(ri.get('design_mm', 310), 0), ri.get('core_ref', ''), fnum(ri['core_new'][0], 3), fnum(ri['core_new'][1], 3),
                fmm(ri['shift_mm'][0]), fmm(ri['shift_mm'][1])))
        notes += chk(lambda s: 'bồn cầu' in s.lower())
        notes.append('Nền dốc dưới bồn ' + str(f['mount'].get('nền dốc dưới bồn (kê phẳng)', '')) + ' → kê phẳng chân bồn')
        mk_furn(W, 'bon-cau', 'toilet_1pc', 'Bồn cầu 1 khối FOTARI 1330', [bx[0], bx[1], z0, bx[3], bx[4], z0 + 0.74], 'furn_white',
                base_card(f, [['Kích thước', '650 × 360 × 740 mm (sâu × rộng × cao)', 1], ['Tâm bồn', 'x ' + fnum(f['center'][0], 3) + ' · y ' + fnum(f['center'][1], 3), 1]], notes),
                {'back': back, 'seat_h': 0.41})

        # 2 T-valve + bidet spray
        f = fx['van_t']
        p, h = f['point'], f['holder']
        nv = wall_normal(W, p)
        nh = wall_normal(W, h)
        zv, zh = absz(p[2]), absz(h[2])
        pts = [p[:2], h[:2], [p[0] + nv[0] * 0.08, p[1] + nv[1] * 0.08], [h[0] + nh[0] * 0.08, h[1] + nh[1] * 0.08]]
        bb = bbox_pts(pts)
        mk_furn(W, 'van-t', 'bidet_spray', 'Van T + vòi xịt', [bb[0], bb[1], disp(0.08), bb[2], bb[3], zh + 0.08], 'wc_inox',
                base_card(f, [['Van T', 'x ' + fnum(p[0], 3) + ' · y ' + fnum(p[1], 3) + ' · ' + frel(p[2] - ffl), 1],
                              ['Móc vòi xịt', 'x ' + fnum(h[0], 3) + ' · y ' + fnum(h[1], 3) + ' · ' + frel(h[2] - ffl), 1]],
                          [n for n in notes_wc if 'Van T' in n or 'van T' in n][:2]),
                {'valve': [r4(p[0]), r4(p[1]), r4(zv)], 'holder': [r4(h[0]), r4(h[1]), r4(zh)], 'nv': list(nv), 'nh': list(nh)})

        # 3 shower column
        f = fx['sen_cay']
        bx = f['box']
        n = wall_normal(W, [(bx[0] + bx[3]) / 2, (bx[1] + bx[4]) / 2] if True else None)
        # the mixer box touches the wall: use the outlet points to get the wall
        o_h, o_c = f['outlets']['hot'], f['outlets']['cold']
        n = wall_normal(W, [(o_h[0] + o_c[0]) / 2, (o_h[1] + o_c[1]) / 2])
        mz = absz((bx[2] + bx[5]) / 2)
        hd, tp = f['head'], f['column_top']
        allp = [bx[:2], bx[3:5], hd[:2], tp[:2]]
        bb = bbox_pts(allp)
        old = f.get('old') or {}
        notes = ['2 đầu chờ cách 150, nóng bên TRÁI khi nhìn vào tường (cũ: cách %s, nóng bên %s)' % (old.get('cc_mm', '?'), 'trái' if old.get('hot_left') else 'phải')] if old else []
        notes.append('Ống đi xuống lệch ra 150 rồi mới bẻ vào dưới +1,30 – vít giá đỡ cần sen không trúng ống')
        notes += chk(lambda s: 'khu tắm' in s.lower() or 'bát sen' in s.lower())
        notes.append(CURTAIN_TXT)
        mk_furn(W, 'sen-cay', 'shower_column', 'Sen cây inox 304', [bb[0], bb[1], absz(bx[2]) - 0.02, bb[2], bb[3], absz(tp[2]) + 0.03], 'wc_inox',
                base_card(f, [['Bát sen', 'tròn Ø220 – đáy ' + frel(hd[2] - ffl) + ', đỉnh cần ' + frel(tp[2] - ffl), 1],
                              ['Củ sen', frel((bx[2] + bx[5]) / 2 - ffl) + ', nhô 155 mm', 1], ['Tường', f.get('wall', ''), 1]], notes),
                {'n': list(n), 'sc': {'mixer': [r4((o_h[0] + o_c[0]) / 2 + n[0] * 0.075), r4((o_h[1] + o_c[1]) / 2 + n[1] * 0.075), r4(mz)],
                                      'hot': [r4(o_h[0]), r4(o_h[1]), r4(absz(o_h[2]))], 'cold': [r4(o_c[0]), r4(o_c[1]), r4(absz(o_c[2]))],
                                      'head': [r4(hd[0]), r4(hd[1]), r4(absz(hd[2]))], 'top': [r4(tp[0]), r4(tp[1]), r4(absz(tp[2]))]}})

        # 4 floor drain
        f = fx['pheu']
        c = f['center']
        lz = zero + lev['drain_rel_mm'] / 1000.0 + DISP
        mk_furn(W, 'pheu', 'floor_drain', 'Phễu thu sàn vuông 120 FOTARI CH 9', [c[0] - 0.06, c[1] - 0.06, lz - 0.006, c[0] + 0.06, c[1] + 0.06, lz], 'wc_inox',
                base_card(f, [['Mặt phễu', fmm(lev['drain_rel_mm'], 1) + ' mm so với sàn tại cửa (' + flv(zero + lev['drain_rel_mm'] / 1000) + ')', 1],
                              ['Tâm phễu', 'x ' + fnum(c[0], 3) + ' · y ' + fnum(c[1], 3) + (' (dời ' + fmm(drain['shift_mm'][0]) + ' / ' + fmm(drain['shift_mm'][1]) + ' mm so với MEP)' if any(drain.get('shift_mm', [0, 0])) else ''), 1],
                              ['Dốc', fnum(lev['slope_pct'], 2) + ' % đều 4 phía (phong bì) về phễu', 1]],
                          [drain.get('ref', ''), W['tile']['mode_text']]))

        # 5 stone counter
        def face_back(f):
            a = W['context']['faces'][f['face']]
            return FB[(a[0], int(a[2]))]

        if V:     # 26/11: vanity set (tủ lavabo chậu liền + tủ gương) instead of 5 stone counter, 6 basin, 8 mirror
            van_fixtures(W, V, VG, fx, mk_furn, base_card, disp, zrel, wc_txt, notes_wc)
            van_done.append(X)
        if not V:
            f = fx['ban_da']
            bx = f['box']
            back = face_back(f)
            trap = 'floor' if 'ra sàn' in (W['waste'].get('trap') or '') else 'box' if W['waste'].get('boxes') else 'wall'
            bo = f.get('basin_outlets') or {}
            valves = [[r4(bo[k][0]), r4(bo[k][1]), r4(absz(bo[k][2]))] for k in ('hot', 'cold') if k in bo]
            lav = fx['lavabo']
            mk_furn(W, 'ban-da', 'stone_counter', 'Bàn đá treo 700 + xi phông', [bx[0], bx[1], absz(bx[2]), bx[3], bx[4], absz(bx[5])], 'wc_stone',
                    base_card(f, [['Kích thước', '700 × 440 × 150 mm, treo tường trên 2 ke thép ẩn, hở gầm', 1],
                                  ['Xi phông', W['waste'].get('trap', ''), 1], ['Tường', f.get('wall', ''), 1]],
                              [n for n in notes_wc if 'Bàn đá' in n or 'bàn đá' in n][:2] + chk(lambda s: 'bàn đá' in s.lower())),
                    dict({'back': back, 'trap': trap, 'basin_c': [r4(lav['center'][0]), r4(lav['center'][1])], 'valves': valves},
                         **({'box_z': r4(disp(0.10)), 'box_v': 0.04} if trap == 'box' else {})))

            # 6 vessel basin
            f = lav
            bx = f['box']
            mk_furn(W, 'lavabo', 'vessel_basin', 'Lavabo sứ đặt bàn H871', [bx[0], bx[1], absz(bx[2]), bx[3], bx[4], absz(bx[5])], 'furn_white',
                    base_card(f, [['Kích thước', '490 × 370 × 140 mm', 1], ['Tâm chậu', 'x ' + fnum(f['center'][0], 3) + ' · y ' + fnum(f['center'][1], 3), 1]],
                              chk(lambda s: 'lavabo' in s.lower())),
                    {'back': back})

            # 7 basin mixer (deck-mounted on the basin rim, tall)
            f = fx['voi']
            p = f['point']
            lc = lav['center']
            dv = (lc[0] - p[0], lc[1] - p[1])
            dl = math.hypot(*dv) or 1
            zb = absz(p[2])
            mk_furn(W, 'voi', 'basin_mixer', 'Vòi lavabo nóng lạnh inox 304', [p[0] - 0.03, p[1] - 0.03, zb, p[0] + 0.03, p[1] + 0.03, zb + 0.19], 'wc_inox',
                    base_card(f, [['Đầu chờ nóng / lạnh', 'cách tâm chậu ±100, nóng bên trái, van góc +0,55', 1]], []),
                    {'spout': [r4(dv[0] / dl), r4(dv[1] / dl)], 'reach': r4(min(0.16, max(0.08, dl - 0.02)))})

            # 8 round mirror on a leather strap
            f = fx['guong']
            bx = f['box']
            back = face_back(f)
            mk_furn(W, 'guong', 'round_mirror', 'Gương tròn Ø600 treo dây da', [bx[0], bx[1], absz(bx[2]), bx[3], bx[4], absz(bx[5])], 'furn_white',
                    base_card(f, [['Kích thước', 'Ø600, viền kim loại đen, dây da nâu', 1]], [n for n in notes_wc if 'Gương' in n or 'gương' in n][:1]),
                    {'back': back, 'hook_z': r4(absz(ffl + f['mount']['móc treo']))})

        # 9 towel rack
        f = fx['mang_khan']
        bx = f['box']
        back = face_back(f)
        mk_furn(W, 'mang-khan', 'towel_rack2', 'Máng treo khăn 2 tầng inox MK22', [bx[0], bx[1], absz(bx[2]), bx[3], bx[4], absz(bx[5])], 'wc_inox',
                base_card(f, [['Kích thước', '600 × 200 mm, 2 tầng', 1]], []), {'back': back})

        # 10 water heater (existing type)
        f = fx['binh_nl']
        bx = f['box']
        back = face_back(f)
        mk_furn(W, 'binh-nl', 'water_heater', 'Bình nóng lạnh 20–30 L', [bx[0], bx[1], absz(bx[2]), bx[3], bx[4], absz(bx[5])], 'furn_white',
                base_card(f, [['Kích thước', fnum((bx[3] - bx[0]) * 1000, 0) + ' × ' + fnum((bx[4] - bx[1]) * 1000, 0) + ' × ' + fnum((bx[5] - bx[2]) * 1000, 0) + ' mm (theo MEP)', 1]],
                          [n for n in notes_wc if 'bình' in n.lower()][:2]), {'back': back})

        # ---- floor: tile pieces + bed + threshold
        T = W['tile']
        cells = {c['id']: c for c in T['cells']}
        ncell = len(T['cells'])
        need = T['counts'].get('tiles_net')
        zmin = min(min(pc['z_mm']) for pc in T['pieces']) / 1000.0
        bed_top = disp(zmin) - TILE_T - 0.001
        if fl == 'T2':
            slab_top = lev['slab_max_flush']
            bed_bot = slab_top
        else:
            slab_top = ffl
            bed_bot = ffl
        per_cell = {}
        for pc in T['pieces']:
            per_cell.setdefault(pc['cell'], []).append(pc)
        for pc in T['pieces']:
            poly = pc['poly']
            zs = pc['z_mm']
            pts, seen = [], []
            for (x, y), z in zip(poly, zs):
                q = [r4(x), r4(y), r4(disp(z / 1000.0))]
                if pts and abs(pts[-1][0] - q[0]) < 1e-6 and abs(pts[-1][1] - q[1]) < 1e-6:
                    continue
                pts.append(q)
            if len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and abs(pts[0][1] - pts[-1][1]) < 1e-6:
                pts.pop()
            cell = cells.get(pc['cell'], {})
            sib = per_cell.get(pc['cell'], [])
            if pc['kind'] == 'full':
                cut = 'viên nguyên'
            elif pc['diag_cut']:
                cut = 'cắt chéo' if len(sib) < 4 else 'cắt 4 tam giác quanh phễu'
            else:
                cut = 'cắt thẳng'
            if cell.get('drain_notch'):
                cut += ' + ' + cell['drain_notch']
            elif cell.get('shape') == 'khấc':
                cut += ' + khấc góc'
            sz = '%s×%s' % (pc['size_mm'][0], pc['size_mm'][1])
            idx = int(''.join(ch for ch in pc['cell'] if ch.isdigit()) or 0)
            zr = [min(zs), max(zs)]
            rows = [['Viên', pc['cell'] + (' – mảnh ' + pc['id'].split('-')[-1] + '/' + str(len(sib)) if len(sib) > 1 else '') + ' · số ' + str(idx) + '/' + str(ncell) + ' trên bản vẽ lát', 1],
                    ['Kích thước', sz + ' mm' + (' (' + cut + ')' if pc['kind'] != 'full' else ''), 1],
                    ['Loại', cut, 1],
                    ['Lấy từ', (('viên ' + cell['from_tile']) if cell.get('from_tile', '').startswith('M') else cell.get('from_tile', '')) or '–', 1],
                    ['Mặt gạch', (fmm(zr[0], 1) + ' → ' + fmm(zr[1], 1) if zr[0] != zr[1] else fmm(zr[0], 1)) + ' mm so với sàn tại cửa (±0 = ' + flv(zero) + ')', 1],
                    ['Dốc', fnum(lev['slope_pct'], 2) + ' % về phễu (mặt ' + pc['plane'] + ')', 1],
                    ['WC', wc_txt, 1]]
            card = {'kind': 'Gạch nền WC mới', 'title': 'Gạch ' + TILE_SHORT + ' – ' + pc['id'] + ' (' + sz + ', ' + cut.split(' + ')[0] + ')',
                    'rows': rows,
                    'notes': []}     # shared notes → meta.wc5.tile_notes[X] (viewer appends them)
            tiles.append({'id': new_id(), 'fl': fl, 'cat': 'wctile', 'kind': 'tile', 'wc': X, 'room': W['room'],
                          'ref': 'WC5-%s-%s' % (X, pc['id']), 'name': card['title'], 'mat': 'wc_tile_terrazzo', 'vl': TILE_VL,
                          'p3': pts, 'zb': r4(bed_top), 'cut': 'full' if pc['kind'] == 'full' else 'diag' if pc['diag_cut'] else 'straight',
                          'info': card['title'], 'wc5_new': True, 'card': card, 'wc5_badge': BADGE_2611})
        cnt = T.get('counts') or {}
        need_txt = 'Sàn WC %s: %s viên' % (X, fnum(need, 0) if num(need) else '?') + (', nếu mua riêng %s viên (+10 %%)' % fnum(cnt['tiles_buy'], 0) if num(cnt.get('tiles_buy')) else '')
        tile_notes[X] = [TILE_NAME + ' – nền trắng ngà mờ, hạt đen / xám / cam gỉ; sàn lát 300×600, ron 2 mm xám nhạt',
                         R10_TXT[0].upper() + R10_TXT[1:],
                         need_txt, wall_tile_txt(W).replace('ốp tường', 'Ốp tường', 1), buy_txt(L) or TILE_BOX,
                         T.get('start_text', ''), TAG]
        # bed (waterproofing + screed) under the tiles – one prism per floor polygon
        for poly in W['floor_poly']:
            pol = dedupe(poly)
            card = {'kind': 'Sàn WC mới', 'title': 'Lớp chống thấm + vữa tạo dốc – sàn WC %s' % X,
                    'rows': [['Cao độ', lvl_txt, 1], ['Phễu', fmm(lev['drain_rel_mm'], 1) + ' mm · dốc ' + fnum(lev['slope_pct'], 2) + ' %', 1],
                             ['Lớp tại phễu', lev.get('check_build_up', ''), 1], ['WC', wc_txt, 1]],
                    'notes': [lev.get('design_note', '')] + ['Mặt BTCT ' + zc['name'] + ' → ±0 = ' + flv(zc['zero']) + (', bậc ' + fnum(zc['step_mm'], 0) + ' mm' if zc.get('step_mm') else '') for zc in lev.get('zero_cases', [])][:4] + [TAG]}
            tiles.append({'id': new_id(), 'fl': fl, 'cat': 'wctile', 'kind': 'bed', 'wc': X, 'room': W['room'], 'ref': 'WC5-%s-nen' % X,
                          'name': card['title'], 'mat': 'wc_bed', 'p': {'o': pol, 'i': [], 'pl': [r4(bed_bot), 0, 0], 't': r4(bed_top - bed_bot)},
                          'info': card['title'], 'wc5_new': True, 'card': card})
        # threshold in the door opening
        dref = W['context']['door']['ref']
        th = lev['threshold']
        wd = next(w for w in S['walls'] if any(op[5] == dref for op in w.get('op', []) if len(op) > 5))
        op = next(op for op in wd['op'] if len(op) > 5 and op[5] == dref)
        q = wd['h'][0]
        a, p0, p1 = q[0], min(q[3], q[4]), max(q[3], q[4])
        s0, s1 = op[0], op[1]
        tz = th['top_abs'] + DISP
        box = [s0, p0, ffl, s1, p1, tz] if a == 0 else [p0, s0, ffl, p1, s1, tz]
        room_out = 'sàn phòng ngoài ' + flv(ffl) + ' → bậc ' + fnum((th['top_abs'] - ffl) * 1000, 0) + ' mm'
        card = {'kind': 'Sàn WC mới', 'title': 'Ngạch đá cửa WC %s' % X,
                'rows': [['Loại', th['type'], 1], ['Mặt ngạch', '±0 + ' + fnum(th['top_rel_mm'], 0) + ' mm = ' + flv(th['top_abs']), 1],
                         ['Ngoài cửa', room_out, 1], ['Cửa', dref + ' – ' + W['context']['door'].get('opens', ''), 1], ['WC', wc_txt, 1]],
                'notes': [th.get('note', ''), 'Cánh cửa cắt chân: đáy cánh ≥ mặt ngạch + 8 mm', TAG]}
        tiles.append({'id': new_id(), 'fl': fl, 'cat': 'wctile', 'kind': 'threshold', 'wc': X, 'room': W['room'], 'ref': 'WC5-%s-nguong' % X,
                      'name': card['title'], 'mat': 'wc_threshold', 'b': [[r4(v) for v in box]], 'info': card['title'], 'wc5_new': True, 'card': card})
        # door leaf undercut (used while the layer is on)
        for d in doors:
            if d.get('ref') == dref and d.get('kind') != 'frame' and d.get('b'):
                d['wc5_z0'] = r4(tz + 0.008)
        # room info
        r = room
        r['wc5_info_old'] = r['info']
        step = (' – cao hơn sàn phòng ≈ ' + fnum(dz * 1000, 0) + ' mm, ngạch đá vát ở cửa') if dz > 0.001 else ' (bằng sàn phòng nếu mặt BTCT ≤ ' + flv(lev['slab_max_flush']) + ', cao hơn thì nâng theo bảng, ngạch vát)'
        wtt = wall_tile_txt(W)
        r['info'] = '%s – %s (%s): %s m² | gạch nền + ốp tường: %s; sàn lát 300×600 ron 2 mm, %s, phễu vuông CH 9 120, dốc phong bì %s %% về phễu%s | sàn WC ±0 = %s%s; phễu %s mm | %s | bộ thiết bị FOTARI – %s' % (
            flat, room['name'], W['room'], fnum(room['area'], 2), TILE_NAME, R10_TXT, fnum(lev['slope_pct'], 2), (' | ' + wtt) if wtt else '',
            flv(zero), step, fmm(lev['drain_rel_mm'], 1), CURTAIN_TXT, TAG)
        r['wc5_old'] = True        # floor overlay of the room → replaced by the tiles while the layer is on

        # ---- view
        xs = [p[0] for pl in W['floor_poly'] for p in pl]
        ys = [p[1] for pl in W['floor_poly'] for p in pl]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        v = VIEW[X]
        if 'pos' in v:
            tgt, pos = v['target'], v['pos']
        else:
            d = v['dir']
            dl = math.sqrt(sum(c * c for c in d))
            tgt = [r4(cx), r4(cy), r4(zero + 0.85)]
            pos = [r4(tgt[0] + d[0] / dl * 4.5), r4(tgt[1] + d[1] / dl * 4.5), r4(tgt[2] + d[2] / dl * 4.5)]
        note = ('sàn WC cao hơn sàn phòng ≈ %s mm, ngạch đá ở cửa +%s mm' % (fnum(dz * 1000, 0), fnum((th['top_abs'] - ffl) * 1000, 0)) if dz > 0.001
                else 'sàn WC bằng sàn phòng, ngạch đá ở cửa +%s mm' % fnum((th['top_abs'] - ffl) * 1000, 0))
        vw = {'id': 'wc-' + X.lower(), 'name': 'WC ' + X + ' (' + flat + ')', 'pos': pos,
              'target': tgt, 'show_up_to': fl, 'layers_on': ['wc5'], 'cut': v['cut'], 'clip_z': r4(zero + CLIP_ABOVE),
              'bb': [r4(min(xs) - 0.05), r4(min(ys) - 0.05), r4(zero), r4(max(xs) + 0.05), r4(max(ys) + 0.05), r4(zero + 2.3)],
              'wc': X, 'room': W['room'], 'note': note}
        if v.get('cut_txt'):
            vw['cut_txt'] = v['cut_txt']
        views.append(vw)

    # ---------------------------------------------------------------- R4: WC kept as is (layout kept_wcs – B): old WC, view + room note only
    for X, K_ in KEPT.items():
        room = rooms.get(K_.get('room'))
        if not room:
            raise SystemExit('kept WC %s: room %s not found in scene.rooms' % (X, K_.get('room')))
        ffl = r4(room['z'] - DISP)
        room['wc5_info_old'] = room['info']
        room['info'] = room['info'] + ' | WC %s %s: không lát / ốp mới, không thiết bị mới, không đổi ống riêng của WC %s | giữ %s' % (
            X, KEEP_TXT, X, '; '.join(K_.get('keeps', []))) + (' | chờ MEP: ' + K_['pending_short'] if K_.get('pending_short') else '')
        xs = [p[0] for p in room['poly']]
        ys = [p[1] for p in room['poly']]
        v = VIEW.get(X) or {'dir': (1.0, 0.2, 1.7), 'cut': {'mode': 'none'}}
        if 'pos' in v:
            tgt, pos = v['target'], v['pos']
        else:
            d = v['dir']
            dl = math.sqrt(sum(c * c for c in d))
            tgt = [r4((min(xs) + max(xs)) / 2), r4((min(ys) + max(ys)) / 2), r4(ffl + 0.85)]
            pos = [r4(tgt[0] + d[0] / dl * 4.5), r4(tgt[1] + d[1] / dl * 4.5), r4(tgt[2] + d[2] / dl * 4.5)]
        views.append({'id': 'wc-' + X.lower(), 'name': 'WC %s (%s)' % (X, K_.get('flat', room.get('flat', ''))), 'pos': pos, 'target': tgt,
                      'show_up_to': room['fl'], 'layers_on': ['wc5'], 'cut': v['cut'], 'clip_z': r4(ffl + CLIP_ABOVE),
                      'bb': [r4(min(xs) - 0.05), r4(min(ys) - 0.05), r4(ffl), r4(max(xs) + 0.05), r4(max(ys) + 0.05), r4(ffl + 2.3)],
                      'wc': X, 'room': room['ref'], 'keep': True, 'note': 'WC %s %s' % (X, KEEP_TXT),
                      # đề xuất MEP 24/11 vẫn vẽ WC này làm lại → dòng nhắc riêng khi bật lớp điện nước đề xuất (viewer block WC5d)
                      'mep_cap': 'Điện nước đề xuất 24/11 chưa sửa theo "WC %s giữ nguyên" – bỏ qua phần làm lại WC %s%s' % (
                          X, X, '; trục đứng chung ở góc WC %s chờ MEP' % X if K_.get('pending_short') else ''),
                      'mep_note': 'WC %s %s: các ống đề xuất 24/11 trong WC %s (lõi xả, bịt ống cũ, đầu chờ, bình nóng lạnh dời, nước ngưng dàn lạnh '
                                  'căn %s vào xi phông lavabo) chưa sửa – bỏ qua, MEP rà lại (nước ngưng căn %s cần đường khác).%s' % (
                                      X, KEEP_TXT, X, X, X, (' Riêng ' + K_['pending_short'] + '.') if K_.get('pending_short') else '')})
        applied.append('%s – %s: thiết bị cũ, vách kính, nền + phễu, hộp gen, sàn giữ như mô hình (không cờ wc5_old); chỉ thêm ghi chú phòng + góc nhìn wc-%s' % (
            X, KEEP_TXT, X.lower()))
    views.sort(key=lambda q: q['id'])

    # ---------------------------------------------------------------- construction changes (mep_changes kind 3D)
    WX = {k: dict(LW[k], key=k) for k in WCS}
    A, B, D, E, G = (WX.get(k) for k in ALL_WCS)

    if B:     # B false wall behind the toilet + stone top (R3 – only when B is renovated)
        fw = B['context']['falsewall']
        r = fw['rect']
        zB = B['levels']['design_zero']
        ctop = zB + fw['z'][1] + DISP
        mk_wall(B, 'WC5-B-HOP-OP', 'Hộp ốp sau bồn cầu WC B (dày 70 + ốp 20, cao 1,00, mặt đá)', 'pipe_box',
                [0, r[0], r[2], r[1], r[3], B['ffl'], B['ffl'], ctop - 0.02, ctop - 0.02], 'xây mới (đề xuất 25/11)',
                {'kind': 'Kết cấu WC mới', 'title': 'Hộp ốp sau bồn cầu WC B', 'rows': [['Kích thước', 'x 1,03–1,80 × dày 70 (+ ốp 20) × cao 1,00 – mặt đá làm kệ', 1], ['WC', 'WC B (T2-08) · Căn B', 1]],
                 'notes': [fw['note'], 'Lõi xả LK2-07 = khoan mở rộng đúng lỗ phễu WC3 cũ (BIT-28) → bồn cầu FOTARI cần mặt tường cách tâm xả 310', 'Chủ nhà chọn: (a) hộp ốp như hình, hay (b) khoan lỗ xả mới lệch 80 mm, bỏ hộp ốp (câu hỏi 5)', TAG]})
        applied.append('B – hộp ốp sau bồn cầu x 1,03–1,80 dày 70 cao 1,00 (+ mặt đá)')
        mk_furn(B, 'mat-da-hop-op', 'stone_slab', 'Mặt đá kệ trên hộp ốp WC B', [r[0], r[1], ctop - 0.02, r[2], r[3] + 0.02, ctop], 'wc_stone',
                {'kind': 'Thiết bị WC mới', 'title': 'Mặt đá kệ trên hộp ốp WC B', 'rows': [['Kích thước', '770 × 90 × 20 mm, mặt ' + frel(fw['z'][1]), 1], ['WC', 'WC B (T2-08) · Căn B', 1]],
                 'notes': ['Đá cùng loại bàn lavabo, dùng làm kệ để đồ', TAG], 'summary': ''}, {'back': 'y0'})
    # B / D / E / G glass: the 25/11 changes (G08a shortened, KT-WC-D 200, KT-WC-E re-footed, KT-WC-G 600 door + hardware)
    # are dropped – owner 26/11 removes all shower glass of the 5 WCs (flagged wc5_old above, nothing new)
    applied.append(GLASS_TXT)
    # G wall-base build-up 75 on grid A
    inf = G['context']['parapet']['infill']
    mk_wall(G, 'WC5-G-XAY-BU', 'Xây bù chân tường trục A WC G (75 mm, cao 1,00)', 'alc_new',
            [0, inf[0], inf[2], inf[1], inf[3], G['ffl'], G['ffl'], r4(G['ffl'] + G['context']['parapet']['top']), r4(G['ffl'] + G['context']['parapet']['top'])], 'xây mới (đề xuất 25/11)',
            {'kind': 'Kết cấu WC mới', 'title': 'Xây bù chân tường trục A – WC G', 'rows': [['Vị trí', 'x 8,10–8,80 · mặt ALC −9,875 → −9,80 (dày 75)', 1], ['Cao', '+1,00 so với sàn phòng – bằng đỉnh gờ T3-P03 (+8,200)', 1], ['WC', 'WC G (T3-11) · Căn G', 1]],
             'notes': ['Gờ chắn mái cũ đoạn này đã phá → xây bù để bàn đá G tựa phẳng và sàn WC thành hình chữ nhật', TAG]})
    applied.append('G – xây bù chân tường trục A x 8,10–8,80 dày 75 cao 1,00')
    # E skirting box 100×100 for the basin waste
    bxE = E['waste']['boxes'][0]
    zE = E['levels']['design_zero'] + DISP
    mk_wall(E, 'WC5-E-HOP-ONG', 'Hộp ốp chân tường 100×100 ống lavabo WC E', 'pipe_box',
            [1, bxE[1], bxE[3], bxE[0], bxE[2], E['ffl'], E['ffl'], r4(zE + 0.1), r4(zE + 0.1)], 'xây mới (đề xuất 25/11)',
            {'kind': 'Kết cấu WC mới', 'title': 'Hộp ốp chân tường 100×100 – ống lavabo WC E', 'rows': [['Vị trí', 'x 6,56–6,66 · y −8,42…−7,75, cao 100', 1], ['Ống', 'Ø42 từ xi phông → lõi LK3-09 dời (6,60; −8,385)', 1], ['WC', 'WC E (T3-08) · Căn E', 1]],
             'notes': [E['waste']['label'], 'Hộp sát góc sau chân bồn cầu: chân bồn 1330 thót phía sau – hỏi người bán; cách khác hộp ốp 80 sau bồn cầu', TAG]})
    applied.append('E – hộp ốp chân tường 100×100 x 6,56–6,66 y −8,42…−7,75')
    # A shaft HG-K2-T2 extended to the wall
    sh = A['context']['shaft']['rect']
    old_sh = wall_by_ref.get('HG-AD')
    if old_sh:
        old_sh['wc5_old'] = True
    mk_wall(A, 'HG-K2-T2', 'Hộp gen HG-K2-T2 WC A – kéo sát tường T2-W07a (đề xuất 25/11)', 'pipe_box',
            [0, sh[0], sh[2], sh[1], sh[3], 3.6, 3.6, 7.1, 7.1], 'mới – đề xuất 25/11',
            {'kind': 'Kết cấu WC mới', 'title': 'Hộp gen HG-K2-T2 – kéo sát tường (WC A)', 'rows': [['Vị trí', 'x 0,15–0,60 · y −4,24…−3,89 (cũ tới −3,99)', 1], ['WC', 'WC A (T2-04) · Căn A', 1]],
             'notes': ['Bỏ khe 100 mm sau hộp – không lát, không lau được; mặt bằng gạch A dựa trên phương án này', 'Ống trong hộp theo đề xuất MEP (dx-thoat-132) – lớp điện nước đề xuất chưa cập nhật', TAG]})
    applied.append('A – hộp gen HG-K2-T2 kéo sát tường (thay HG-AD)')
    # B, D, G shafts of the MEP proposal: the approved tile plans are cut around them → without them the floor shows holes
    # (R4: B kept as is → its old shaft HG-BE stays, no HG-K1-T2)
    old_be = wall_by_ref.get('HG-BE')
    if old_be and B:
        old_be['wc5_old'] = True
    for W, z0, z1, wtxt in ((B, 3.6, 7.1, 'WC B (T2-08) · Căn B'), (D, 7.2, 10.85, 'WC D (T3-04) · Căn D'), (G, 7.2, 9.8, 'WC G (T3-11) · Căn G')):
        if not W:
            continue
        shc = W['context']['shaft']
        r = shc['rect']
        ref = shc['ref'].split(' (')[0]
        mk_wall(W, ref, 'Hộp gen %s WC %s (theo đề xuất điện nước)' % (ref, W['key']), 'pipe_box',
                [0, r[0], r[2], r[1], r[3], z0, z0, z1, z1], 'mới – theo đề xuất MEP',
                {'kind': 'Kết cấu WC mới', 'title': 'Hộp gen %s – WC %s' % (ref, W['key']),
                 'rows': [['Vị trí', 'x %s–%s · y %s…%s (%s × %s mm)' % (fnum(r[0], 3), fnum(r[2], 3), fnum(r[1], 3), fnum(r[3], 3), fnum((r[2] - r[0]) * 1000, 0), fnum((r[3] - r[1]) * 1000, 0)), 1], ['WC', wtxt, 1]],
                 'notes': ['Mặt bằng lát gạch WC %s cắt quanh hộp này (%s)' % (W['key'], shc.get('note', '')),
                           'Theo đề xuất MEP – lớp điện nước đề xuất chưa cập nhật theo bố trí WC 25/11', TAG]})
        applied.append('%s – hộp gen %s x %s–%s y %s…%s (mặt bằng gạch cắt quanh hộp)' % (W['key'], ref, fnum(r[0], 3), fnum(r[2], 3), fnum(r[1], 3), fnum(r[3], 3)))
    # A vent OT-A-WC narrowed to 450 (y −4,70…−4,25) + wall kept beside it
    win = {o['id']: o for o in S['windows']}
    wg = next(o for o in S['windows'] if o.get('ref') == 'OT-A-WC' and o.get('kind') != 'frame')
    wf = next(o for o in S['windows'] if o.get('ref') == 'OT-A-WC' and o.get('kind') == 'frame')
    wg['wc5_old'] = True
    wf['wc5_old'] = True
    ng = copy.deepcopy(wg)
    ng.pop('wc5_old', None)
    ng.update({'id': new_id(), 'wc5_new': True, 'name': 'OT-A-WC – ô thoáng nhôm kính lật thu về 450×600 – ĐỤC MỚI (đề xuất 25/11)'})
    ng['b'] = [[q[0], -4.7, q[2], q[3], -4.25, q[5]] for q in ng['b']]
    ng['card'] = {'kind': 'Cửa sổ WC mới', 'title': 'Ô thoáng OT-A-WC thu về 450', 'rows': [['Vị trí', 'y −4,70…−4,25 (cũ −4,70…−4,10), bệ +1,95', 1], ['WC', 'WC A (T2-04) · Căn A', 1]],
                  'notes': ['Hộp HG-K2-T2 cao tới trần che y −4,24…−4,10 → thu ô thoáng về 450; quạt dx-dien-194 (y −4,40) vẫn lọt', TAG]}
    nf = copy.deepcopy(wf)
    nf.pop('wc5_old', None)
    nf.update({'id': new_id(), 'wc5_new': True, 'part_of': ng['id'], 'name': 'OT-A-WC – khung (thu về 450)'})
    nb = []
    for q in nf['b']:
        q = list(q)
        if abs(q[1] - (-4.15)) < 1e-6 and abs(q[4] - (-4.1)) < 1e-6:      # jamb at the +y end
            q[1], q[4] = -4.30, -4.25
        else:
            q[4] = min(q[4], -4.25) if q[4] > -4.25 else q[4]
        nb.append(q)
    nf['b'] = nb
    nf['card'] = ng['card']
    S['windows'] += [ng, nf]
    added['windows'] += 2
    mk_wall(A, 'T2-W01', 'Tường giữ lại cạnh ô thoáng OT-A-WC (thu về 450)', 'existing_brick',
            [1, -4.25, -4.10, 0.0, 0.15, 5.55, 5.55, 6.15, 6.15], 'hiện hữu – không đục',
            {'kind': 'Kết cấu WC mới', 'title': 'Tường T2-W01 giữ lại cạnh ô thoáng OT-A-WC', 'rows': [['Vị trí', 'y −4,25…−4,10, cao +1,95…+2,55', 1]], 'notes': ['Ô thoáng thu về 450 → không đục đoạn này', TAG]})
    applied.append('A – ô thoáng OT-A-WC y −4,70…−4,10 → −4,70…−4,25 (rộng 450)')
    # T2 slab: holes under the renovated T2 WCs (R4: A only – B kept) + recessed slab (BTCT ≤ +3,536)
    T2W = [W for W in (A, B) if W]
    sl = next(o for o in S['slabs'] if o.get('ref') == 'S-T2-KHOI')
    sl['wc5_old'] = True
    ns = copy.deepcopy(sl)
    ns.pop('wc5_old', None)
    ns.update({'id': new_id(), 'wc5_new': True})
    ns['p']['i'] = ns['p'].get('i', []) + [dedupe(p) for W in T2W for p in W['floor_poly']]
    S['slabs'].append(ns)
    added['slabs'] += 1
    for W in T2W:
        lev = W['levels']
        for p in W['floor_poly']:
            S['slabs'].append({'id': new_id(), 'fl': 'T2', 'cat': 'slab', 'mat': 'rc', 'ref': 'WC5-%s-BTCT' % W['key'],
                               'name': 'Mặt BTCT dưới sàn WC %s ≤ %s' % (W['key'], flv(lev['slab_max_flush'])),
                               'p': {'o': dedupe(p), 'i': [], 'pl': [3.5, 0, 0], 't': r4(lev['slab_max_flush'] - 3.5)},
                               'info': 'Mặt BTCT dưới sàn WC %s ≤ %s | để sàn WC bằng sàn phòng (±0 = +3,600) cần lớp chống thấm + vữa + keo + gạch ≥ 64 mm tại cửa | đo mặt BTCT khi bóc nền rồi chốt' % (W['key'], flv(lev['slab_max_flush'])),
                               'wc5_new': True,
                               'card': {'kind': 'Sàn WC mới', 'title': 'Mặt BTCT dưới sàn WC %s' % W['key'],
                                        'rows': [['Cần', '≤ ' + flv(lev['slab_max_flush']) + ' (lớp cũ ≥ 64 mm)', 1], ['WC', 'WC %s (%s) · %s' % (W['key'], W['room'], W['flat']), 1]],
                                        'notes': [lev.get('design_note', ''), 'Đo mặt BTCT khi bóc nền rồi chốt cao độ sàn WC', TAG]}})
            added['slabs'] += 1
    applied.append('T2 – sàn S-T2-KHOI: lỗ dưới WC %s + mặt BTCT hạ ≤ %s (để thấy gạch dốc thấp hơn +3,600)' % (
        ', '.join(W['key'] for W in T2W), ' / '.join(flv(W['levels']['slab_max_flush']) for W in T2W)))

    # ---- overview views
    views.append({'id': 'wc-moi', 'name': 'WC mới tầng 3 (D, E, G)', 'pos': [4.8, -4.1, 14.6], 'target': [4.5, -6.7, 7.6], 'show_up_to': 'T3',
                  'layers_on': ['wc5'], 'cut': {'mode': 'none'}, 'clip_z': r4(7.2 + 0.065 + CLIP_ABOVE), 'bb': [0.1, -9.9, 7.2, 8.9, -3.5, 9.6]})
    t2new, t2kept = [k for k in WCS if LW[k]['fl'] == 'T2'], [k for k, v in KEPT.items() if v.get('fl') == 'T2']
    t2name = ('WC tầng 2 (%s mới; %s giữ nguyên)' % (', '.join(t2new), ', '.join(t2kept))) if t2kept else 'WC mới tầng 2 (%s)' % ', '.join(t2new)
    views.append({'id': 'wc-moi-t2', 'name': t2name, 'pos': [4.05, -6.6, 11.0], 'target': [1.45, -6.9, 4.0], 'show_up_to': 'T2',
                  'layers_on': ['wc5'], 'cut': {'mode': 'none'}, 'clip_z': r4(3.6 + CLIP_ABOVE), 'bb': [0.1, -9.9, 3.6, 2.9, -3.8, 6.0]})
    S['wc_tiles'] = tiles
    added['wc_tiles'] = len(tiles)
    van_wcs = set((VAN or {}).get('wcs', {}))
    for o in furn:                      # 26/11 vanity set (vanity_2611.json, WC D / E only) – same badge as the terrazzo pieces
        if o.get('wc5_new') and o.get('type') in ('vanity_basin', 'basin_mixer', 'mirror_cabinet') and (o.get('ref') or '-').split('-')[1] in van_wcs:
            o['wc5_badge'] = BADGE_2611
    S['layers'].append(dict(LAYER))
    S['views'] += views

    skipped = []
    for c in L.get('mep_changes', []):
        if c.get('kind') == '3D' and 'Cánh cửa' in c.get('item', ''):
            applied.append('%s – cánh cửa WC cắt chân: đáy cánh ≥ mặt ngạch + 8 (wc5_z0 trên %d cánh cửa)' % (c['wc'], len(WCS)))
        elif c.get('kind') == '3D' and 'room info' in c.get('item', ''):
            applied.append(c['wc'] + ' – ghi chú sàn WC trong room info → gạch ' + TILE_SHORT + ' (sàn + tường cao 2,7 m)')
        elif c.get('kind') == 'cao độ':
            applied.append('cao độ %s – sàn WC ±0 theo levels.design_zero (T3 nâng, T2 bằng sàn) + ngạch' % c['wc'])
        elif c.get('kind') == 'MEP':
            skipped.append('%s – %s (MEP, chưa duyệt – không dời ống mep_dx)' % (c['wc'], c['item']))
    for lst in ('furniture', 'walls', 'windows', 'slabs', 'wc_tiles'):     # owner-facing text: no internal ids, proper minus
        for o in S.get(lst, []):
            if o.get('wc5_new') and o.get('card'):
                c = o['card']
                c['rows'] = [[r[0], owner_txt(r[1])] + r[2:] for r in c.get('rows', [])]
                c['notes'] = [owner_txt(n) for n in c.get('notes', []) if n]
    tile_notes = {k: [owner_txt(n) for n in v if n] for k, v in tile_notes.items()}
    gen_before = S.setdefault('meta', {}).get('generated')
    S['meta']['generated'] = GENERATED
    S.setdefault('meta', {})['wc5'] = {
        'revision': L.get('meta', {}).get('revision', ''), 'generated': GENERATED, 'source': layout_rel,
        'layout_generated': L.get('meta', {}).get('generated', ''), 'generator': '3d/work/wc5/tools/wc5_scene_patch.py',
        'status': TAG, 'display_offset_m': DISP, 'generated_before': gen_before, 'tile_notes': tile_notes,
        'note': 'WC %s: thiết bị FOTARI + gạch %s (sàn + tường cao 2,7 m, chủ nhà 26/11) + bỏ vách kính tắm theo wc_layout.json %s; '
                'đối tượng cũ giữ lại (wc5_old), lớp "wc5" bật = bố trí mới%s' % (
                    ', '.join(WCS), TILE_SHORT, (L.get('meta', {}).get('revision', '') or '').split(' ')[0],
                    ''.join('; WC %s %s – không đổi gì, hiện bố trí cũ cả khi bật lớp' % (k, KEEP_TXT) for k in KEPT)),
        'wcs': list(WCS), 'kept': {k: KEEP_TXT for k in KEPT},
        'added': added, 'applied_3d': applied, 'mep_not_applied': len(skipped),
        'mep_note': 'Điện nước đề xuất (mep_dx) chưa cập nhật theo bố trí WC 25/11 – %d mục mep_changes chờ duyệt' % len(
            [c for c in L.get('mep_changes', []) if c.get('kind') != 'giữ nguyên']),
        'terrazzo_2611': {'tile': TILE_NAME, 'floor_mat': 'wc_tile_terrazzo', 'floor_vl': TILE_VL, 'wall_vl': 'gach_terrazzo_tuong_3060',
                          'box': TILE_BOX, 'price_vnd': None, 'slip': R10_TXT,
                          'wall_tile': {k: {q: LW[k]['wall_tile'].get(q) for q in ('top_abs', 'height_m', 'area_m2', 'tiles_net', 'tiles_buy')}
                                        for k in WCS if isinstance(LW[k].get('wall_tile'), dict)},
                          'glass_removed': glass_gone, 'glass_note': CURTAIN_TXT}}
    if van_done:
        S['meta']['wc5']['vanity'] = {'source': '3d/work/wc5/vanity_2611.json', 'wcs': {k: VAN['wcs'][k]['size'] for k in van_done},
                                      'note': VAN.get('meta', {}).get('choice', '')}
        applied.append('26/11 – tủ lavabo treo chậu liền + tủ gương: ' + ', '.join('WC %s %s' % (k, VAN['wcs'][k]['size']) for k in van_done))
    return S


def main():
    argv = sys.argv[1:]
    here = os.path.dirname(os.path.abspath(__file__))
    lay = os.path.join(here, '..', 'wc_layout.json')
    if '--layout' in argv:
        i = argv.index('--layout')
        lay = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    van = os.path.join(os.path.dirname(os.path.abspath(lay)), 'vanity_2611.json')     # 26/11 vanity sets (default: next to the layout)
    if '--vanity' in argv:
        i = argv.index('--vanity')
        van = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if '--no-vanity' in argv:
        van = None
    args = [a for a in argv if not a.startswith('--')]
    if len(args) != 2:
        print(__doc__)
        sys.exit(2)
    with open(args[0], encoding='utf-8') as f:
        S = json.load(f)
    with open(lay, encoding='utf-8') as f:
        L = json.load(f)
    VAN = None
    if van and os.path.exists(van):
        with open(van, encoding='utf-8') as f:
            VAN = json.load(f)
    S = patch(S, L, '3d/work/wc5/wc_layout.json', VAN)
    out = json.dumps(S, ensure_ascii=False, separators=(',', ':'))
    tmp = args[1] + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, args[1])
    m = S['meta']['wc5']
    print('written', args[1], len(out.encode('utf-8')), 'B |', json.dumps(m['added'], ensure_ascii=False))
    for a in m['applied_3d']:
        print('  3D:', a)


if __name__ == '__main__':
    main()
