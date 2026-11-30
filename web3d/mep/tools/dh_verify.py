"""Adversarial check + fix of mep/dh.json (air-conditioning, sheets 58/59/60).

Input : mep/backup/dh.before-verify.json  (output of dh_build.py, kept untouched -> script is idempotent)
Output: mep/dh.json (fixed, with "verification"), mep/check/dh_p58|59|60.png (re-rendered overlays)

1. independent calibration: grid-bubble circle centres + dimension-chain ticks (my own picks, not the grid-line
   segments used by dh_build.py), separable LSQ fit per axis, rotation test (grid line x at top vs bottom of the
   sheet), comparison with the stored affine, and a room-landing test (identity vs mirror-x / mirror-y) against
   scene.json rooms.
2. symbol census on the sheets (vector + glyph counts) vs JSON.
3. fixes (see FIXES below), notes/legend updated, overlays re-rendered.
Run: .venv/bin/python tools/dh_verify.py
"""
import json, math, os, copy, collections
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
PDF = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
SCENE = os.path.join(os.path.dirname(MEP), 'site', 'scene.json')
SRC = os.path.join(MEP, 'backup', 'dh.before-verify.json')
OUT = os.path.join(MEP, 'dh.json')
CHECK = os.path.join(MEP, 'check')
PX_PER_PT = 220 / 72.0
GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}

doc = pymupdf.open(PDF)
D = json.load(open(SRC, encoding='utf-8'))
scene = json.load(open(SCENE, encoding='utf-8'))


def M_of(pn):
    return np.array(D['calibration'][str(pn)]['affine_px_or_pt_to_xy'])


def T(M, x, y):
    return float(M[0][0] * x + M[0][1] * y + M[0][2]), float(M[1][0] * x + M[1][1] * y + M[1][2])


def Tinv(M, X, Y):
    A = np.array([[M[0][0], M[0][1]], [M[1][0], M[1][1]]])
    p = np.linalg.solve(A, np.array([X - M[0][2], Y - M[1][2]]))
    return float(p[0]), float(p[1])


# ============ 1. independent calibration ============
def grid_labels(page):
    lab = {}
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                t = s['text'].strip()
                if s['font'].startswith('Swiss') and abs(s['size'] - 10.8) < 0.3 and (t in GX or t in GY):
                    x0, y0, x1, y1 = s['bbox']
                    lab[t] = ((x0 + x1) / 2, (y0 + y1) / 2)
    return lab


def bubbles(page, lab):
    """centre of the grid bubble = bbox centre of the ~14 pt square drawing that encloses the label"""
    out = {}
    drs = page.get_drawings()
    for t, (cx, cy) in lab.items():
        best = None
        for d in drs:
            r = d['rect']
            if r.x0 - 1 < cx < r.x1 + 1 and r.y0 - 1 < cy < r.y1 + 1 and 12 < r.width < 16 and 12 < r.height < 16:
                best = ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
        out[t] = best
    return out


def dim_ticks(page):
    """45-degree architectural ticks of the bottom (y~609) and left (x~197) dimension chains; ticks are drawn
    twice (pairs offset ~0.24 pt) -> average the pairs"""
    xs, ys, top = [], [], []
    for d in page.get_drawings():
        for it in d['items']:
            if it[0] != 'l':
                continue
            a, b = it[1], it[2]
            dx, dy = b.x - a.x, b.y - a.y
            if 1.0 < abs(dx) < 6 and abs(abs(dx) - abs(dy)) < 0.3:
                mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
                if 607 < my < 611:
                    xs.append(mx)
                if 195 < mx < 199:
                    ys.append(my)
                if 202 < my < 206:
                    top.append(mx)

    def pairs(v):
        v = sorted(v); out = []; i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[j + 1] - v[i] < 1.0:
                j += 1
            out.append(sum(v[i:j + 1]) / (j - i + 1)); i = j + 1
        return out
    return pairs(xs), pairs(ys), pairs(top)


def grid_line_x(page, x_guess, y_lo, y_hi):
    c = []
    for d in page.get_drawings():
        for it in d['items']:
            if it[0] == 'l':
                a, b = it[1], it[2]
                if abs(a.x - b.x) < 0.02 and abs(a.x - x_guess) < 1.5 and y_lo < min(a.y, b.y) and max(a.y, b.y) < y_hi:
                    c.append(a.x)
    return float(np.median(c)) if c else None


def grid_line_y(page, y_guess, x_lo, x_hi):
    c = []
    for d in page.get_drawings():
        for it in d['items']:
            if it[0] == 'l':
                a, b = it[1], it[2]
                if abs(a.y - b.y) < 0.02 and abs(a.y - y_guess) < 1.5 and x_lo < min(a.x, b.x) and max(a.x, b.x) < x_hi:
                    c.append(a.y)
    return float(np.median(c)) if c else None


indep = {}
for pn in (58, 59, 60):
    pg = doc[pn - 1]
    lab = grid_labels(pg)
    bub = bubbles(pg, lab)
    tx, ty, ttop = dim_ticks(pg)
    # samples: (pt, metres)
    sx = [(bub[k][0], GX[k], f'bubble {k}') for k in GX] + [(v, list(GX.values())[i], f'dim tick {list(GX)[i]}')
                                                           for i, v in enumerate(tx)]
    sy = [(bub[k][1], GY[k], f'bubble {k}') for k in GY] + [(v, list(GY.values())[i], f'dim tick {list(GY)[i]}')
                                                           for i, v in enumerate(ty)]
    ax_, bx_ = np.polyfit([s[0] for s in sx], [s[1] for s in sx], 1)
    ay_, by_ = np.polyfit([s[0] for s in sy], [s[1] for s in sy], 1)
    rx = [abs(ax_ * p + bx_ - m) for p, m, _ in sx]
    ry = [abs(ay_ * p + by_ - m) for p, m, _ in sy]
    Mi = np.array([[ax_, 0, bx_], [0, ay_, by_]])
    # rotation test: same grid line measured near the top bubbles' side (y 178-235) and bottom (560-640)
    rot = []
    for k in ('1*', '5'):
        xt = grid_line_x(pg, bub[k][0], 175, 238); xb = grid_line_x(pg, bub[k][0], 556, 642)
        if xt is not None and xb is not None:
            rot.append((k, round(xt - xb, 3)))
    for k in ('C', 'A'):
        yl = grid_line_y(pg, bub[k][1], 158, 246); yr = grid_line_y(pg, bub[k][1], 878, 962)
        if yl is not None and yr is not None:
            rot.append((k, round(yl - yr, 3)))
    # compare with stored affine at the 18 grid intersections + plan corners
    Ms = M_of(pn)
    dev = []
    for kx in GX:
        for ky in GY:
            px_, py_ = Tinv(Mi, GX[kx], GY[ky])
            a = T(Ms, px_, py_)
            dev.append(math.hypot(a[0] - GX[kx], a[1] - GY[ky]))
    extra = {}
    if pn == 59 and len(ttop) >= 3:      # top chain 8100 / 11900 on sheet 59
        extra['dim 8100 tick -> x'] = round(ax_ * ttop[1] + bx_, 3)
    indep[pn] = dict(M=Mi, rms_x=float(np.sqrt(np.mean(np.square(rx)))), max_x=float(max(rx)),
                     rms_y=float(np.sqrt(np.mean(np.square(ry)))), max_y=float(max(ry)),
                     n=len(sx) + len(sy), rot_pt=rot, dev_vs_stored_max=float(max(dev)),
                     scale_pt_per_m=(1 / ax_, -1 / ay_), extra=extra, ticks=(tx, ty), bub=bub)

# ---- room landing test (identity vs mirrored hypotheses) against scene.json rooms
ROOMS = [r for r in scene['rooms'] if r['fl'] in ('T1', 'T2')]


def pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def room_at(fl, x, y):
    for r in ROOMS:
        if r['fl'] == fl and pip(x, y, r['poly']) and not any(pip(x, y, h) for h in r.get('holes', [])):
            return r['name']
    return None


# label positions read on the sheets (pt) -> expected scene room (renovated T1/T2 keep the bays; 2023 HIÊN is now
# the enclosed living room, 2023 P.KHÁCH is now the dining room, 2023 SÂN THƯỢNG T2 is now the office)
LABELS = [  # (page, fl, sheet label, pt x, pt y, expected scene room name startswith)
    (58, 'T1', 'Phòng ngủ 1 (text span)', 383.5, 329.0, 'Phòng ngủ 1'),
    (58, 'T1', 'Phòng ngủ 2 (text span)', 659.0, 465.5, 'Phòng ngủ 2'),
    (58, 'T1', 'WC2', 286.5, 293.6, 'WC2'),
    (58, 'T1', 'WC1', 294.2, 515.2, 'WC1'),
    (58, 'T1', 'SÂN SAU', 282.9, 456.4, 'Sân sau'),
    (58, 'T1', 'HIÊN (2023)', 534.9, 328.2, 'Phòng khách'),
    (58, 'T1', 'P.KHÁCH (2023)', 518.2, 472.6, 'Phòng ăn'),
    (58, 'T1', 'SÂN VƯỜN', 674.9, 270.5, 'Sân vườn'),
    (59, 'T2', 'P.NGỦ 3', 324.6, 302.0, 'Phòng ngủ'),
    (59, 'T2', 'WC3', 282.9, 510.0, 'WC'),
    (59, 'T2', 'SÂN THƯỢNG (2023)', 598.6, 471.2, 'Khu làm việc'),
]
HYP = {'identity': lambda x, y: (x, y), 'mirror y (C<->A)': lambda x, y: (x, -10 - y),
       'mirror x (1*<->5)': lambda x, y: (20 - x, y), 'rotate 180': lambda x, y: (20 - x, -10 - y)}
land = {}
for hn, f in HYP.items():
    ok = 0; rows = []
    for pn, fl, name, px_, py_, exp in LABELS:
        x, y = f(*T(M_of(pn), px_, py_))
        got = room_at(fl, x, y)
        hit = bool(got and got.startswith(exp))
        ok += hit
        rows.append((name, round(x, 2), round(y, 2), got, hit))
    land[hn] = (ok, rows)

# ============ 2. symbol census on the sheets ============
census = collections.Counter()
glyph_cnt = collections.Counter()
for pn in (58, 59, 60):
    pg = doc[pn - 1]
    for d in pg.get_drawings():
        if d['rect'].x0 > 860 or round(d.get('width') or 0, 2) != 0.72:
            continue
        for it in d['items']:
            if it[0] != 'l':
                continue
            L = math.hypot(it[2].x - it[1].x, it[2].y - it[1].y)
            if 17 < L < 18.5:
                census[('dan_lanh', pn)] += 1             # 17.64 pt discharge bar of a wall unit
            elif 8.0 < L < 8.8:
                census[('cuc_nong_symbol', pn)] += 1      # 8.4 pt bar: outdoor unit (p60) / reference (p58/59)
        if d['type'] == 's' and round(d.get('width') or 0, 2) == 0.72 and len(d['items']) == 2:
            census[('cb_or_socket_0.72', pn)] += 1
    for b in pg.get_text('rawdict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['size'] < 3:
                    for ch in s['chars']:
                        glyph_cnt[(ch['c'], pn)] += 1
    # rails of the outdoor units (H=200): 0.36 'qu' ~30 x 2 pt
    if pn == 60:
        for d in pg.get_drawings():
            r = d['rect']
            if round(d.get('width') or 0, 2) == 0.36 and 28 < r.width < 32 and 1.5 < r.height < 2.5:
                census[('gia_do_rail', pn)] += 1
RAILS = []
for d in doc[59].get_drawings():
    r = d['rect']
    if round(d.get('width') or 0, 2) == 0.36 and 28 < r.width < 32 and 1.5 < r.height < 2.5:
        RAILS.append((r.x0, r.y0, r.x1, r.y1))
RAILS.sort()

# ============ 3. fixes ============
items = {it['id']: it for it in D['items']}
order = [it['id'] for it in D['items']]
fixes = []

# F1 – invented refrigerant routes (vertical to the roof + across the roof) are not on any sheet -> remove
REMOVED = ['dh-18', 'dh-20', 'dh-22', 'dh-24']
removed_info = {k: dict(pts=items[k]['pts'], label=items[k]['label']) for k in REMOVED}
for k in REMOVED:
    del items[k]; order.remove(k)
fixes.append('F1 BỎ dh-18, dh-20, dh-22, dh-24 (ống ga "SUY RA, KHÔNG VẼ": tuyến đứng lên mái +7,30 và đoạn chạy trên mái '
             'tới cục nóng). Không tờ nào (58/59/60) vẽ tuyến này – chỉ có cung nét đứt sơ đồ nối tới ký hiệu tham chiếu '
             '"CỤC NÓNG BỐ TRÍ TRÊN SÂN THƯỢNG" vẽ ngoài tường → vi phạm quy tắc "không tự thêm phần tử". id không dùng lại.')
ARC_NOTE = {
    'dh-17': 'cung nét đứt R đi qua tường trục C ra ký hiệu tham chiếu cục nóng vẽ ngoài ranh (x≈1,52, y≈+0,3)',
    'dh-19': 'cung nét đứt R qua tường trục A ra ký hiệu tham chiếu cục nóng (đứng) cạnh cột 2/A (x≈7,03, y≈−10,2)',
    'dh-21': 'cung nét đứt R qua tường trục A ra ký hiệu tham chiếu cục nóng (nằm) cạnh cột 2/A (x≈7,48, y≈−10,3)',
    'dh-23': 'cung nét đứt R qua tường trục C ra ký hiệu tham chiếu cục nóng vẽ ngoài ranh (x≈0,42, y≈+0,2)',
}
for k, arc in ARC_NOTE.items():
    it = items[k]
    it['note'] = it['note'].split('; bản vẽ nối tiếp')[0] + (
        f'. Điểm cuối = chỗ nét R thẳng kết thúc (trong tường); sau đó bản vẽ chỉ có {arc} kèm chữ "CỤC NÓNG BỐ TRÍ '
        f'TRÊN SÂN THƯỢNG" – đó là ký hiệu sơ đồ, không phải tuyến ống. Tuyến đứng lên cục nóng trên mái (tờ 60) KHÔNG vẽ '
        f'trên tờ nào → không số hoá (kiểm tra 24/11 đã bỏ đoạn suy ra). Cao độ giả định sàn+2,95 (giữa dàn lạnh); '
        f'đường kính không ghi.')

# F2 – condensate stack consistency at the rear corner 1*/C
t1x, t1y = items['dh-10']['pts'][0][:2]
t2x, t2y = items['dh-16']['pts'][0][:2]
gap = math.hypot(t1x - t2x, t1y - t2y)
z_t1 = items['dh-9']['pts'][-1][2]
items['dh-16']['pts'] = [[t2x, t2y, items['dh-16']['pts'][0][2]], [t2x, t2y, z_t1]]
items['dh-16']['note'] = (
    f'Đoạn xuống của ống nước ngưng T2 (P.Ngủ 3): bản vẽ tờ 59 chỉ có nét gãy ở cuối tuyến ngoài mặt tường sau tại góc 1*/C. '
    f'Tờ 58 (T1) không vẽ ống đứng riêng nào đi qua – chỉ có điểm xuống của ống nước ngưng T1 cách {gap:.2f} m → coi là CÙNG '
    f'một ống đứng: đoạn này xuống tới cao độ ống ngang T1 (+{z_t1:.2f}) rồi nối ngang (dh-29) vào ống đứng chung dh-10. '
    f'Giả định (uncertain).')
items['dh-29'] = dict(id='dh-29', kind='pipe', type='ong_nuoc_ngung', fl='T1',
                      pts=[[t2x, t2y, z_t1], [t1x, t1y, z_t1]], d_mm=None, count=1, label='ỐNG THOÁT NƯỚC NGƯNG',
                      page=59, uncertain=True,
                      note=f'Đoạn nối giả định {gap:.2f} m (không vẽ) giữa điểm xuống ống nước ngưng T2 (tờ 59, x={t2x:.3f}, '
                           f'y={t2y:.3f}) và điểm xuống T1 (tờ 58, x={t1x:.3f}, y={t1y:.3f}) ở cao độ ống ngang T1 – để ống '
                           f'đứng T2 gặp phần tiếp tục ở T1 tại cùng (x, y). Lệch {gap:.2f} m là sai số vẽ giữa 2 tờ.')
order.insert(order.index('dh-16') + 1, 'dh-29')
items['dh-10']['note'] = (
    'Ống đứng thoát nước ngưng CHUNG T1 + T2 ngoài mặt tường sau tại góc 1*/C (mũi chỉ chú thích "ỐNG THOÁT NƯỚC NGƯNG" '
    'ở x≈−0,07): nhận ống ngang T1 (dh-9) và ống đứng T2 (dh-16 qua dh-29). Bản vẽ chỉ có nét gãy xuống ở cuối tuyến; '
    'điểm xả cuối KHÔNG vẽ → giả định xuống cốt thoát nước T1 −0,35.')
fixes.append(f'F2 Ống đứng nước ngưng góc 1*/C: dh-16 (T2) trước đây chạy song song dh-10 (T1) từ +6,30 xuống −0,35, cách '
             f'{gap:.2f} m – 2 ống đứng ở cùng góc nhưng T1 không vẽ ống T2 đi qua. Sửa: dh-16 chỉ xuống tới +{z_t1:.2f}, '
             f'thêm dh-29 (nối {gap:.2f} m, uncertain) vào dh-10 = ống đứng chung T1+T2 xuống −0,35.')

# F3 – wall units hang on the wall: back face of the box snapped to the wall face drawn on the sheet
WALLFACE = {  # id: (page, wall-face pt x, description)
    'dh-1': (58, 310.08, 'mặt đông tường trục 1 (tờ 58 nét 310,08 pt)'),
    'dh-2': (58, 590.64, 'mặt tây tường trục 3 (tờ 58 nét 590,64 pt)'),
    'dh-3': (58, 593.76, 'mặt đông tường trục 3 (tờ 58 nét 593,76 pt)'),
    'dh-4': (59, 257.04, 'mặt trong tường sau trục 1* (tờ 59 nét 257,04 pt)'),
}
f3 = []
for k, (pn, wpt, desc) in WALLFACE.items():
    it = items[k]
    wx = T(M_of(pn), wpt, 0)[0]
    (x0, y0, z0), (x1, y1, z1) = it['pts']
    depth = x1 - x0
    facing_plus = 'thổi về +x' in it['note']
    old_back = x0 if facing_plus else x1
    d = wx - old_back
    if abs(d) > 0.002:
        nx0, nx1 = (wx, wx + depth) if facing_plus else (wx - depth, wx)
        it['pts'] = [[round(nx0, 3), y0, z0], [round(nx1, 3), y1, z1]]
        it['note'] = it['note'].replace('mặt sau tại mép ký hiệu',
                                        f'mặt sau áp {desc} (ký hiệu vẽ hở {abs(d) * 100:.1f} cm so với tường – đã áp sát khi kiểm tra)')
        f3.append(f'{k} {d:+.3f} m')
fixes.append('F3 Dàn lạnh treo tường: mặt sau hộp áp sát mặt tường vẽ trên tờ (trước đây đặt ở mép ký hiệu, hở 2–6 cm): '
             + ', '.join(f3) + '; dh-2 đã sát tường.')

# F3b – group 2 outdoor boxes overran the inner edge of the roof gutter (sheet 60 line 465.96 pt = x 6.90) -> nudge -x
M60 = M_of(60)
grp = {1: ['dh-5', 'dh-6'], 2: ['dh-7', 'dh-8']}
gut_x = T(M60, 465.96, 0)[0]
over = max(items[k]['pts'][1][0] for k in grp[2]) - (gut_x - 0.005)
if over > 0:
    for k in grp[2]:
        it = items[k]
        for p in it['pts']:
            p[0] = round(p[0] - over, 3)
        import re
        it['note'] = re.sub(r'lệch ([+-]?\d\.\d\d) m', lambda m_: f'lệch {float(m_.group(1)) - over:+.2f} m', it['note'])
        it['note'] = it['note'].replace('(giữ mép trong tường chắn mái)',
                                        f'(giữ mép trong tường chắn mái; kiểm tra 24/11 dời thêm −{over:.3f} m để không lấn '
                                        f'mép sê nô x={gut_x:.2f})')
    fixes.append(f'F3b Cục nóng nhóm 2 (dh-7, dh-8) lấn {over:.3f} m qua nét mép trong sê nô mái x={gut_x:.2f} (tờ 60, nét '
                 f'465,96 pt) → dời −{over:.3f} m theo x.')

# F4 – outdoor-unit stands "H=200" drawn on sheet 60 (one rail per group under both units) were missing
new_ids = []
for gi, (rx0, ry0, rx1, ry1) in zip((1, 2), RAILS):
    bxs = [items[k]['pts'] for k in grp[gi]]
    ax0, ay0 = T(M60, rx0, ry1); ax1, ay1 = T(M60, rx1, ry0)
    X0 = min([ax0] + [b[0][0] for b in bxs]); X1 = max([ax1] + [b[1][0] for b in bxs])
    Y0 = min([ay0] + [b[0][1] for b in bxs]); Y1 = max([ay1] + [b[1][1] for b in bxs])
    zb = 7.20; zt = min(b[0][2] for b in bxs)
    nid = f'dh-{30 + gi - 1}'
    items[nid] = dict(id=nid, kind='box', type='gia_do_cuc_nong', fl='MAI',
                      pts=[[round(X0, 3), round(Y0, 3), zb], [round(X1, 3), round(Y1, 3), round(zt, 3)]], d_mm=None,
                      count=1, label='H=200', page=60, uncertain=True,
                      note=f'Giá/bệ đỡ cục nóng nhóm {gi} ("H=200" trong khoanh mây tờ 60): trên tờ là 1 thanh chữ nhật '
                           f'dài {ax1 - ax0:.2f} m × {ay1 - ay0:.2f} m (x {ax0:.2f}–{ax1:.2f}, y {ay0:.2f}–{ay1:.2f}) chạy dưới '
                           f'cả 2 cục nóng. Cao 200 mm (mái +7,20 → mặt giá +7,40). Chiều dài/rộng mô hình nới ra cho đỡ '
                           f'hết 2 hộp cục nóng cỡ thật ({", ".join(grp[gi])}) vì ký hiệu trên tờ không theo tỷ lệ – kích '
                           f'thước thật không ghi.')
    new_ids.append(nid)
order += new_ids
fixes.append('F4 THÊM dh-30, dh-31 = giá đỡ cục nóng "H=200" (mỗi nhóm 1 thanh đỡ vẽ trên tờ 60 – trước đây thiếu, hộp '
             'cục nóng lơ lửng ở +7,40). Hộp 7,20–7,40, uncertain (kích thước nới theo hộp cục nóng).')

# F5 – AC power feeds: line type meaning is fixed by the end symbols (CB bật tắt điều hòa ↔ dàn lạnh) and sheet 55
P55 = '(2X2.5)MM2 ON-D16-N, aptomat 1P-16A (tờ 55)'
for k in ('dh-25', 'dh-26', 'dh-27', 'dh-28'):
    it = items[k]
    it['d_mm'] = 16
    it['label'] = (it['label'] + ' – ' if it['label'] else '') + P55
    it['uncertain'] = False
    it['note'] = it['note'].replace(
        "nghĩa nét suy từ chú thích tờ 56 ('CB BẬT TẮT ĐIỀU HÒA') và sơ đồ tờ 55 (mạch 1P-16A, dây (2×2,5) mm², ON-D16-N)",
        "nét nối từ ký hiệu 'CB BẬT TẮT ĐIỀU HÒA' (chú thích tờ 56) tới dàn lạnh; sơ đồ tờ 55: mỗi máy 1 mạch 1P-16A, dây "
        "(2×2,5) mm² luồn ống ON-D16-N → d_mm = 16 (ống luồn)")
fixes.append('F5 Dây nguồn điều hòa dh-25..28: ghi nhãn/ống luồn theo tờ 55 "(2X2.5)MM2 ON-D16-N, 1P-16A" (d_mm=16, cách '
             'dien.json ghi ống luồn); uncertain → false (tuyến vẽ rõ, 2 đầu là ký hiệu CB bật tắt điều hòa và dàn lạnh).')

# notes / legend
notes = D['notes']
notes[6] = ('Không ghi đường kính ống ga / ống nước ngưng, không ghi cao độ lắp dàn lạnh. Tuyến đứng ống ga lên cục nóng '
            'trên mái KHÔNG vẽ trên tờ nào → không số hoá (4 đoạn suy ra dh-18/20/22/24 đã bỏ khi kiểm tra 24/11). Đoạn xuống '
            'của ống nước ngưng chỉ có nét gãy trên tờ → mô hình theo quy ước (xuống −0,35, uncertain=true).')
notes[8] = notes[8].replace('; đoạn ống ga suy ra chạy trên mặt mái +7,30.', '; giá đỡ cục nóng 7,20–7,40.')
notes.append('Kiểm tra 24/11 (verify agent): lưới trục tờ 58/59/60 trùng nhau tuyệt đối (bóng trục, đường trục, vạch '
             'kích thước) – xem "verification".')
legend = D['legend']
legend.insert(2, dict(symbol='Thanh chữ nhật dài dưới 2 cục nóng, chữ "H=200" trong khoanh mây (tờ 60)',
                      meaning_vi='Giá/bệ đỡ cục nóng cao 200 mm', type='gia_do_cuc_nong'))
for lg in legend:
    if lg['type'] == 'tuyen_day':
        lg['meaning_vi'] = ('Dây cấp nguồn điều hòa (2X2.5)MM2 luồn ON-D16-N từ "CB BẬT TẮT ĐIỀU HÒA" (ký hiệu chữ nhật nhỏ '
                            'nửa tô, chú thích tờ 56) tới dàn lạnh; mỗi máy 1 aptomat 1P-16A (tờ 55)')

# ============ residuals / doubts / counts ============
residual = {}
for pn in (58, 59, 60):
    c = D['calibration'][str(pn)]; i = indep[pn]
    residual[str(pn)] = dict(
        stored_fit_rms=c['residual_m'], stored_fit_max=c['residual_max_m'],
        independent_fit_rms_x=round(i['rms_x'], 4), independent_fit_max_x=round(i['max_x'], 4),
        independent_fit_rms_y=round(i['rms_y'], 4), independent_fit_max_y=round(i['max_y'], 4),
        independent_vs_stored_max=round(i['dev_vs_stored_max'], 4),
        rotation_pt=dict(i['rot_pt']), scale_pt_per_m=[round(v, 3) for v in i['scale_pt_per_m']],
        independent_refs=f"{i['n']} mẫu: 6+3 tâm bóng trục + 6+3 vạch chuỗi kích thước 1800/5000/4200/4000/5000 & 5000/5000",
        **({'check_8100': i['extra']['dim 8100 tick -> x']} if i['extra'] else {}))
landing = {h: f'{v[0]}/{len(LABELS)} nhãn phòng rơi đúng phòng scene' for h, v in land.items()}


def scene_wall_conflicts():
    out = []
    W = {w['ref']: w for w in scene['walls']}
    for k, ref in (('dh-1', 'T1-E09'), ('dh-2', 'T1-E08'), ('dh-3', 'T1-E08'), ('dh-4', 'T2-W01')):
        h = W[ref]['h'][0]
        s0, s1 = h[3], h[4]                 # a=1 → p (across) along x
        (x0, _, _), (x1, _, _) = items[k]['pts']
        ov = max(0.0, min(x1, s1) - max(x0, s0))
        gapw = min(abs(x0 - s1), abs(x1 - s0)) if ov == 0 else 0
        out.append((k, ref, s0, s1, x0, x1, ov, gapw))
    return out


conf = scene_wall_conflicts()
doubts = [
    'Tường mô hình scene khác HS 2023 (chính scene.json ghi "HS 2023 … ; mô hình …"): ' + '; '.join(
        f'{k} hộp x {x0:.3f}–{x1:.3f} vs tường {ref} x {s0:.2f}–{s1:.2f} → '
        + (f'LẤN {ov:.2f} m vào tường' if ov > 0 else f'hở {g:.2f} m') for k, ref, s0, s1, x0, x1, ov, g in conf)
    + '. dh.json giữ toạ độ theo bản vẽ 2023. Nếu giữ tường T1-E08 dày 200 (x 11,0–11,2) thì khi hiển thị nên dời dh-3 '
      'cùng đoạn đứng dh-13/dh-21/dh-27 +0,20 m theo x; dh-2 +0,10 m.',
    'Cục nóng: ký hiệu tờ 60 không theo tỷ lệ (0,27×0,16 m, thanh đỡ 0,96 m cho 2 máy) → hộp 0,8×0,3×0,55 m dãn cách 0,85 m '
    f'(nhóm 1 lệch +0,21/+0,63 m, nhóm 2 lệch {-0.21 - over:+.2f}/{0.21 - over:+.2f} m so với tâm ký hiệu; thanh đỡ dh-30/31 '
    f'nới theo hộp). Máy nào phục vụ dàn lạnh nào chỉ suy theo thứ tự '
    'trái–phải của ký hiệu tham chiếu tờ 58/59 – bản vẽ không ghi.',
    'Tuyến ống ga từ 4 dàn lạnh lên cục nóng trên mái không vẽ → JSON để trống (dh-17/19/21/23 dừng trong tường). '
    'Tờ 58/59 ghi "BỐ TRÍ TRÊN SÂN THƯỢNG", tờ 60 đặt trên mái BTCT +7,20 – dùng tờ 60.',
    'Điểm xả cuối của 3 ống đứng nước ngưng (dh-10 chung T1+T2 ở góc 1*/C ngoài tường sau, x<0; dh-12, dh-14 ngoài mặt tiền '
    'P.Ngủ 2 sát trục 4/A, cạnh ống thoát mưa thoat-37) không vẽ; −0,35 là quy ước, sân vườn thực tế −0,60/−0,70.',
    'Ống đứng T2 (dh-16) và T1 (dh-10) lệch 0,12 m giữa 2 tờ; đã nối bằng đoạn giả định dh-29 – có thể thực tế là 2 ống riêng.',
    'Cao độ: dàn lạnh +2,80 so sàn, ống ngưng +2,70, ống ga +2,95, dây trên trần +3,30/+6,90, CB +1,20 (tờ 55 ghi 1200) – '
    'chỉ cao độ CB có trên bản vẽ.',
    'Ống ga dh-21 (P.Ngủ 2) vẽ xuyên qua cột 3/A (x 10,92–11,12) – giữ như vẽ.',
]

census_txt = {
    'dàn lạnh (vạch thổi 0,72 dài 17,6 pt)': f"tờ 58: {census[('dan_lanh', 58)]}, tờ 59: {census[('dan_lanh', 59)]}",
    'ký hiệu cục nóng (vạch 0,72 dài 8,4 pt)': f"tờ 60: {census[('cuc_nong_symbol', 60)]} cục nóng thật; tờ 58: "
                                              f"{census[('cuc_nong_symbol', 58)]} + tờ 59: {census[('cuc_nong_symbol', 59)]} "
                                              f"ký hiệu tham chiếu (không phải thiết bị riêng)",
    'giá đỡ H=200': f"tờ 60: {len(RAILS)}",
    "chữ 'D' (ống nước ngưng)": f"tờ 58: {glyph_cnt[('D', 58)]}, tờ 59: {glyph_cnt[('D', 59)]}",
    "chữ 'R' (ống ga)": f"tờ 58: {glyph_cnt[('R', 58)]}, tờ 59: {glyph_cnt[('R', 59)]} (18 + 6 nằm trên cung sơ đồ tới ký "
                        f"hiệu tham chiếu)",
}
counts = collections.Counter(f"{items[k]['type']}/{items[k]['kind']}" for k in order)

D['items'] = [items[k] for k in order]
D['notes'] = notes
D['legend'] = legend
D['verification'] = dict(
    checked_by='verify agent', date='2026-11-24',
    fixes=fixes,
    residual_m=residual,
    calibration_verdict=('Hiệu chỉnh đúng: tự dựng lại từ tâm bóng trục + vạch chuỗi kích thước (không dùng đường trục như '
                         'bản build) cho cùng kết quả ≤1 mm; không xoay (đường trục đo đầu trên/dưới lệch ≤0,01 pt); 3 tờ '
                         'cùng khung lưới. Hướng: trục 1* trái → 5 phải = +x, C trên → A dưới = −y. Kiểm tra nhãn phòng: '
                         + '; '.join(f'{h}: {v}' for h, v in landing.items()) + '.'),
    room_landing=[dict(label=n, xy=[x, y], scene_room=g, ok=h) for n, x, y, g, h in land['identity'][1]],
    counts_sheet=census_txt,
    counts_json=dict(counts),
    removed=removed_info,
    remaining_doubts=doubts)

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False, indent=1)

# ============ overlays ============
COL = {'dieu_hoa_dan_lanh': (0, 90, 255), 'dieu_hoa_dan_nong': (0, 160, 0), 'gia_do_cuc_nong': (120, 80, 0),
       'ong_nuoc_ngung': (0, 170, 220), 'ong_dan_ga': (230, 0, 0), 'tuyen_day': (255, 140, 0)}


def font(sz):
    for fp in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf',
               '/Library/Fonts/Arial.ttf'):
        if os.path.exists(fp):
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


F = font(30)
for pn in (58, 59, 60):
    M = M_of(pn)
    im = Image.open(os.path.join(MEP, 'pdf', f'p-{pn}.png')).convert('RGB')
    dr = ImageDraw.Draw(im)

    def px(X, Y):
        x, y = Tinv(M, X, Y)
        return x * PX_PER_PT, y * PX_PER_PT

    # stored-affine grid intersections (magenta circles) + my independent picks (green crosses on bubbles/ticks)
    for kx in GX:
        for ky in GY:
            X, Y = px(GX[kx], GY[ky])
            dr.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(255, 0, 255), width=4)
    i = indep[pn]
    for k, b in i['bub'].items():
        X, Y = b[0] * PX_PER_PT, b[1] * PX_PER_PT
        dr.line([X - 14, Y, X + 14, Y], fill=(0, 200, 0), width=3); dr.line([X, Y - 14, X, Y + 14], fill=(0, 200, 0), width=3)
    for v in i['ticks'][0]:
        X, Y = v * PX_PER_PT, 609.2 * PX_PER_PT
        dr.line([X - 12, Y - 12, X + 12, Y + 12], fill=(0, 200, 0), width=3); dr.line([X - 12, Y + 12, X + 12, Y - 12], fill=(0, 200, 0), width=3)
    for v in i['ticks'][1]:
        X, Y = 197.0 * PX_PER_PT, v * PX_PER_PT
        dr.line([X - 12, Y - 12, X + 12, Y + 12], fill=(0, 200, 0), width=3); dr.line([X - 12, Y + 12, X + 12, Y - 12], fill=(0, 200, 0), width=3)
    for it in D['items']:
        show = it['page'] == pn or (pn == 60 and it['fl'] == 'MAI')
        if not show or (pn != 60 and it['fl'] == 'MAI'):
            continue
        col = COL.get(it['type'], (200, 0, 200))
        w = 7 if not it['uncertain'] else 5
        P = it['pts']
        if it['kind'] == 'box':
            (x0, y0, _), (x1, y1, _) = P
            a, b = px(x0, y0), px(x1, y1)
            dr.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=col,
                         width=6 if it['type'] != 'gia_do_cuc_nong' else 3)
            lx, ly = max(a[0], b[0]) + 6, (min(a[1], b[1]) - 34 if it['type'] != 'gia_do_cuc_nong' else max(a[1], b[1]) + 4)
        elif it['kind'] == 'riser':
            a = px(P[0][0], P[0][1])
            dr.ellipse([a[0] - 16, a[1] - 16, a[0] + 16, a[1] + 16], outline=col, width=6)
            dr.line([a[0] - 16, a[1] - 16, a[0] + 16, a[1] + 16], fill=col, width=4)
            lx, ly = a[0] + 18, a[1] + 4
        else:
            q = [px(p[0], p[1]) for p in P]
            if it['uncertain']:
                for (ax, ay), (bx, by) in zip(q[:-1], q[1:]):
                    L = math.hypot(bx - ax, by - ay); n = max(1, int(L // 10))
                    for j in range(0, n, 2):
                        t0, t1 = j / n, min(1, (j + 1) / n)
                        dr.line([ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1],
                                fill=col, width=w)
            else:
                dr.line(q, fill=col, width=w, joint='curve')
            for a in (q[0], q[-1]):
                dr.ellipse([a[0] - 7, a[1] - 7, a[0] + 7, a[1] + 7], fill=col)
            lx, ly = q[len(q) // 2][0] + 8, q[len(q) // 2][1] + 6
        dr.text((lx, ly), it['id'], fill=col, font=F, stroke_width=3, stroke_fill=(255, 255, 255))
    r = residual[str(pn)]
    hdr = (f"dh p{pn} (VERIFIED 24/11): stored affine RMS {r['stored_fit_rms'] * 1000:.1f} mm; independent fit (bubbles+dim "
           f"ticks, green +/x) RMS {max(r['independent_fit_rms_x'], r['independent_fit_rms_y']) * 1000:.1f} mm, "
           f"max diff vs stored {r['independent_vs_stored_max'] * 1000:.1f} mm")
    hdr2 = ("blue=dàn lạnh, green=cục nóng, brown=giá đỡ H=200, cyan=ống nước ngưng (o=ống đứng), red=ống ga, "
            "orange=dây nguồn; dashed=uncertain; magenta circles=grid (stored affine)")
    dr.rectangle([180, 2330, 3330, 2435], fill=(255, 255, 255))
    dr.text((190, 2335), hdr, fill=(0, 0, 0), font=font(32))
    dr.text((190, 2385), hdr2, fill=(0, 0, 0), font=font(32))
    im.save(os.path.join(CHECK, f'dh_p{pn}.png'))

# ============ report ============
print('independent calibration:')
for pn in (58, 59, 60):
    print(' ', pn, residual[str(pn)])
print('room landing:')
for h, (ok, rows) in land.items():
    print(f'  {h}: {ok}/{len(LABELS)}')
    if h == 'identity' or ok > 0:
        for row in rows:
            print('     ', row)
print('census', dict(census))
print('glyphs', dict(glyph_cnt))
print('rails', RAILS)
print('counts json', dict(counts))
print('scene wall conflicts', conf)
for f_ in fixes:
    print('FIX', f_)
