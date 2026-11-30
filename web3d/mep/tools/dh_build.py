"""Digitise the 2023 air-conditioning sheets (pages 58, 59, 60) of
'HO SO THI CONG 20.5.2023.pdf' into 3D scene coordinates -> mep/dh.json + check/dh_pNN.png

Method
- calibration: grid lines (dash-dot) located from their vector segments next to the grid bubbles,
  18 grid intersections -> least-squares affine pt -> scene (x, y) per page; independent check on
  column / roof-outline corners.
- indoor / outdoor units: the AC block symbols (rectangle 'qu' + 0.72 pt bar on the discharge side,
  legend 'MÁY ĐIỀU HÒA' / 'CỤC NÓNG ĐIỀU HÒA' on sheet 56).
- pipes: the AutoCAD complex line types carry glyphs 'D' (condensate) and 'R' (refrigerant) in font
  VnAvantH; their dash segments (0.24 pt) are snapped run by run (median of collinear dashes).
- AC power feed: 1.08 pt dash-dot from the unit to the 'CB bật tắt điều hòa' symbol.
Run: .venv/bin/python tools/dh_build.py
"""
import json, math, os, statistics, sys
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dh_vn_decode import decode_span  # noqa: E402

PDF = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
MEP = os.path.dirname(HERE)
OUT_JSON = os.path.join(MEP, 'dh.json')
CHECK = os.path.join(MEP, 'check')
PX_PER_PT = 220 / 72.0

GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}

# ---------------- heights (scene z, absolute) ----------------
FFL = {'T1': 0.0, 'T2': 3.60}
IN_Z0, IN_H, IN_L, IN_D = 2.80, 0.30, 0.90, 0.25      # indoor unit: bottom FFL+2.80
COND_DZ = 2.70                                         # condensate horizontal runs FFL+2.70
REFR_DZ = 2.95                                         # refrigerant runs: mid-height of the indoor unit
CABLE_Z = {'T1': 3.30, 'T2': 6.90}                     # cables in ceiling (p55: dây đi trên trần/âm tường)
CB_DZ = 1.20                                           # p55 'vị trí lắp đặt aptomat công tắc' 1200
ROOF = 7.20
OUT_Z0 = ROOF + 0.20                                   # 'CỤC NÓNG H=200' -> on 200 mm stands
OUT_L, OUT_D, OUT_H, OUT_PITCH = 0.80, 0.30, 0.55, 0.85
ROOF_PIPE_Z = 7.30                                     # inferred links run on the roof under the raised units
DROP_Z = -0.35                                         # condensate drop end (T1 drainage level convention)

doc = pymupdf.open(PDF)


# ---------------- vector helpers ----------------
def axis_segments(page, widths, maxlen=1e9):
    out = []
    for d in page.get_drawings():
        w = round(d.get('width') or 0, 2)
        if w not in widths:
            continue
        for it in d['items']:
            if it[0] != 'l':
                continue
            a, b = it[1], it[2]
            if math.hypot(a.x - b.x, a.y - b.y) > maxlen:
                continue
            if abs(a.x - b.x) < 0.02 and abs(a.y - b.y) > 0.05:
                out.append(('v', a.x, min(a.y, b.y), max(a.y, b.y)))
            elif abs(a.y - b.y) < 0.02 and abs(a.x - b.x) > 0.05:
                out.append(('h', a.y, min(a.x, b.x), max(a.x, b.x)))
    return out


def grid_lines(page):
    """exact pt coordinate of each grid line, from segments in the zones between plan and bubbles"""
    lab = {}
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                t = s['text'].strip()
                if s['font'].startswith('Swiss721') and abs(s['size'] - 10.8) < 0.2 and (t in GX or t in GY):
                    x0, y0, x1, y1 = s['bbox']
                    lab[t] = ((x0 + x1) / 2, (y0 + y1) / 2)
    segs = axis_segments(page, (0.12, 0.24, 0.36))
    gx, gy = {}, {}
    for k in GX:
        ax = lab[k][0]
        c = [s[1] for s in segs if s[0] == 'v' and abs(s[1] - ax) < 1.5 and s[3] > 588 and s[2] < 640]
        gx[k] = statistics.median(c)
    for k in GY:
        ay = lab[k][1]
        c = [s[1] for s in segs if s[0] == 'h' and abs(s[1] - ay) < 1.5 and s[3] > 160 and s[2] < 245]
        gy[k] = statistics.median(c)
    return gx, gy


def fit_affine(src, dst):
    A = np.array([[x, y, 1.0] for x, y in src])
    B = np.array(dst)
    M, *_ = np.linalg.lstsq(A, B, rcond=None)      # 3x2
    M = M.T                                        # 2x3  [[a,b,c],[d,e,f]]
    pred = A @ M.T
    err = np.hypot(*(pred - B).T)
    return M, float(np.sqrt((err ** 2).mean())), float(err.max())


def calibrate(pn):
    page = doc[pn - 1]
    gx, gy = grid_lines(page)
    src, dst, refs = [], [], []
    for kx, vx in gx.items():
        for ky, vy in gy.items():
            src.append((vx, vy)); dst.append((GX[kx], GY[ky])); refs.append(f'grid {kx}/{ky}')
    M, rms, mx = fit_affine(src, dst)
    return dict(M=M, rms=rms, max=mx, refs=refs, gx=gx, gy=gy)


def T(M, x, y):
    return (M[0][0] * x + M[0][1] * y + M[0][2], M[1][0] * x + M[1][1] * y + M[1][2])


def Tinv(M, X, Y):
    A = np.array([[M[0][0], M[0][1]], [M[1][0], M[1][1]]])
    p = np.linalg.solve(A, np.array([X - M[0][2], Y - M[1][2]]))
    return float(p[0]), float(p[1])


def snap_poly(segs, wps, tol=1.0):
    """wps: approximate axis-aligned waypoints (pt). Each run's fixed coordinate is replaced by the
    length-weighted median of the collinear dash segments lying on it. Returns snapped pts + diagnostics."""
    runs = []
    for (x0, y0), (x1, y1) in zip(wps[:-1], wps[1:]):
        horiz = abs(x1 - x0) >= abs(y1 - y0)
        if horiz:
            f0, lo, hi = (y0 + y1) / 2, min(x0, x1), max(x0, x1)
            c = [(s[1], s[3] - s[2]) for s in segs if s[0] == 'h' and abs(s[1] - f0) < tol
                 and s[3] > lo + 0.5 and s[2] < hi - 0.5]
        else:
            f0, lo, hi = (x0 + x1) / 2, min(y0, y1), max(y0, y1)
            c = [(s[1], s[3] - s[2]) for s in segs if s[0] == 'v' and abs(s[1] - f0) < tol
                 and s[3] > lo + 0.5 and s[2] < hi - 0.5]
        if c:
            vals = sorted(c)
            tot = sum(w for _, w in vals); acc = 0
            for v, w in vals:
                acc += w
                if acc >= tot / 2:
                    f = v; break
        else:
            f = f0
        runs.append(dict(h=horiz, f=f, n=len(c), shift=f - f0))
    pts = []
    for i, r in enumerate(runs):
        if i == 0:
            x, y = wps[0]
            pts.append((x, r['f']) if r['h'] else (r['f'], y))
        else:
            p = runs[i - 1]
            pts.append((r['f'], p['f']) if p['h'] else (p['f'], r['f']))
    r = runs[-1]; x, y = wps[-1]
    pts.append((x, r['f']) if r['h'] else (r['f'], y))
    return pts, runs


# ---------------- calibration ----------------
CAL = {pn: calibrate(pn) for pn in (58, 59, 60)}

# independent checks: corners that must land exactly on grid points
CHECKS = {
    58: [((250.80, 241.04), (0.0, 0.0), 'cột 1*/C – góc ngoài'), ((250.80, 552.80), (0.0, -10.0), 'cột 1*/A – góc ngoài'),
         ((718.44, 552.80), (15.0, -10.0), 'cột 4/A – mép đông / mép ngoài trục A')],
    59: [((250.80, 241.04), (0.0, 0.0), 'góc tường 1*/C (mép ngoài)')],
    60: [((250.80, 241.04), (0.0, 0.0), 'góc tường chắn mái 1*/C'), ((250.80, 552.80), (0.0, -10.0), 'góc tường chắn mái 1*/A')],
}
check_res = {}
for pn, lst in CHECKS.items():
    M = CAL[pn]['M']; r = []
    for (px, py), (ex, ey), name in lst:
        x, y = T(M, px, py)
        r.append((name, round(float(x), 3), round(float(y), 3), round(float(math.hypot(x - ex, y - ey)), 3)))
    check_res[pn] = r

# ---------------- items ----------------
items = []


def add(kind, typ, fl, pts, page, label='', note='', d_mm=None, uncertain=False, count=1):
    items.append(dict(id=f'dh-{len(items) + 1}', kind=kind, type=typ, fl=fl,
                      pts=[[round(float(v), 3) for v in p] for p in pts], d_mm=d_mm, count=count,
                      label=label, page=page, uncertain=uncertain, note=note))
    return items[-1]['id']


def xy(pn, p):
    return T(CAL[pn]['M'], *p)


# --- indoor units (dàn lạnh). rect = symbol 'qu' (pt), bar = x of the 0.72 pt discharge bar
INDOOR = [
    dict(k='PN1', pn=58, fl='T1', rect=(311.16, 307.16, 316.08, 324.80), bar=314.88, label='1.5HP',
         room='Phòng ngủ 1 (Bedroom 1)', btu='12000 BTU/h', wall='tường trục 1 (giáp WC2)'),
    dict(k='PK', pn=58, fl='T1', rect=(585.72, 463.16, 590.64, 480.80), bar=586.92, label='2HP',
         room='P.Khách', btu='18000 BTU/h', wall='mặt tây tường trục 3'),
    dict(k='PN2', pn=58, fl='T1', rect=(594.36, 473.36, 599.28, 491.12), bar=598.08, label='1.5HP',
         room='Phòng ngủ 2 (Bedroom 2)', btu='12000 BTU/h', wall='mặt đông tường trục 3'),
    dict(k='PN3', pn=59, fl='T2', rect=(258.96, 288.80, 263.88, 306.44), bar=262.68, label='1.5HP',
         room='P.Ngủ 3', btu='12000 BTU/h', wall='tường sau trục 1*'),
]
unit_geom = {}
for u in INDOOR:
    x0, y0, x1, y1 = u['rect']
    face = 1 if u['bar'] > (x0 + x1) / 2 else -1       # all four units hang on walls running along scene y
    back_pt = x0 if face > 0 else x1
    bx, cy = xy(u['pn'], (back_pt, (y0 + y1) / 2))
    z0 = FFL[u['fl']] + IN_Z0
    xa, xb = sorted((bx, bx + face * IN_D))
    box = [[xa, cy - IN_L / 2, z0], [xb, cy + IN_L / 2, z0 + IN_H]]
    unit_geom[u['k']] = dict(back=bx, cy=cy, face=face, z0=z0)
    add('box', 'dieu_hoa_dan_lanh', u['fl'], box, u['pn'], label=u['label'],
        note=f"Dàn lạnh treo tường – {u['room']}, {u['wall']}, thổi về {'+x' if face > 0 else '−x'}; "
             f"công suất {u['label']} ≈ {u['btu']} (sơ đồ tờ 55). Ký hiệu trên bản vẽ dài "
             f"{(y1 - y0) / 31.17:.2f} m (không theo tỷ lệ) → hộp chuẩn 0,9×0,25×0,3 m đặt giữa ký hiệu, "
             f"mặt sau tại mép ký hiệu; cao độ đáy giả định sàn+2,80 (bản vẽ không ghi).")

# --- outdoor units on the 2023 roof (sheet 60)
OUTDOOR = [  # rect (pt), bar y (pt)
    dict(g=1, rect=(257.40, 246.08, 265.68, 251.00), bar=249.80, serves='PN3'),
    dict(g=1, rect=(270.60, 246.08, 279.00, 251.00), bar=249.80, serves='PN1'),
    dict(g=2, rect=(430.20, 544.76, 438.48, 549.68), bar=546.00, serves='PK'),
    dict(g=2, rect=(443.40, 544.76, 451.80, 549.68), bar=546.00, serves='PN2'),
]
M60 = CAL[60]['M']
parapet_x_in = T(M60, 253.92, 300)[0]           # inner face of the rear parapet (roof outline 'qu' 253.92..490.92)
out_geom = {}
for g in (1, 2):
    grp = [o for o in OUTDOOR if o['g'] == g]
    cx = [T(M60, (o['rect'][0] + o['rect'][2]) / 2, 0)[0] for o in grp]
    mid = sum(cx) / len(cx)
    new = [mid + (i - (len(grp) - 1) / 2) * OUT_PITCH for i in range(len(grp))]
    shift = max(0.0, parapet_x_in + 0.05 - (new[0] - OUT_L / 2))
    new = [c + shift for c in new]
    for o, c_draw, c in zip(grp, cx, new):
        x0, y0, x1, y1 = o['rect']
        face = -1 if o['bar'] > (y0 + y1) / 2 else 1    # sheet +Y = scene −y
        back_pt = y0 if face < 0 else y1
        by = T(M60, 0, back_pt)[1]
        ya, yb = sorted((by, by + face * OUT_D))
        box = [[c - OUT_L / 2, ya, OUT_Z0], [c + OUT_L / 2, yb, OUT_Z0 + OUT_H]]
        out_geom[o['serves']] = dict(cx=c, cy=(ya + yb) / 2)
        src = {'PN1': 'dàn lạnh Phòng ngủ 1 (T1, 1.5HP)', 'PN3': 'dàn lạnh P.Ngủ 3 (T2, 1.5HP)',
               'PK': 'dàn lạnh P.Khách (T1, 2HP)', 'PN2': 'dàn lạnh Phòng ngủ 2 (T1, 1.5HP)'}[o['serves']]
        add('box', 'dieu_hoa_dan_nong', 'MAI', box, 60, label='CỤC NÓNG H=200',
            note=f"Cục nóng nhóm {g} ({'góc trục 1*/C' if g == 1 else 'cạnh trục A, sát trục 2'}) trên mái BTCT 2023 "
                 f"(+7,20), đặt trên giá/chân cao 200 (H=200) → đáy +7,40; khoanh mây (revision cloud) trên tờ 60. "
                 f"Ký hiệu trên bản vẽ chỉ 0,27×0,16 m (không theo tỷ lệ), tâm vẽ x={c_draw:.2f}; hộp chuẩn "
                 f"0,8×0,3×0,55 m dãn cách {OUT_PITCH} m quanh tâm nhóm (giữ mép trong tường chắn mái) – lệch "
                 f"{c - c_draw:+.2f} m so với tâm ký hiệu. Thổi về {'−y' if face < 0 else '+y'}. Phục vụ (suy đoán theo "
                 f"thứ tự trái-phải của ký hiệu tham chiếu trên tờ 58/59): {src}. "
                 f"CẢI TẠO: sàn mái này thành sàn T3 → cục nóng chuyển lên giá mái mới.",
            uncertain=False)

# --- pipes: waypoints (pt, approximate, read from the dash vectors / glyph chains) then snapped
segs_cache = {pn: axis_segments(doc[pn - 1], (0.24,), maxlen=4.5) for pn in (58, 59)}   # dash pieces only
cable_cache = {pn: axis_segments(doc[pn - 1], (1.08,), maxlen=6.0) for pn in (58, 59)}
snap_log = []


def pipe_xy(pn, wps, cable=False):
    pts, runs = snap_poly(cable_cache[pn] if cable else segs_cache[pn], wps)
    snap_log.append((pn, [(r['n'], round(r['shift'], 2)) for r in runs]))
    return [xy(pn, p) for p in pts]


LBL_D = 'ỐNG THOÁT NƯỚC NGƯNG'
LBL_R = 'ỐNG DẪN GA'

# condensate (glyph 'D'); last waypoint = end of the short down-tick that marks the vertical drop
COND = [
    dict(k='PN1', pn=58, fl='T1', wps=[(311.16, 310.16), (304.8, 310.16), (304.8, 249.44), (244.08, 249.44), (244.08, 251.5)],
         route='từ dàn lạnh xuyên tường trục 1 vào WC2, chạy dọc mép đông WC2 lên tường trục C, theo tường C ra góc 1*/C, '
               'xuyên tường sau ra ngoài (x≈−0,2) rồi xuống (nét gãy xuống)'),
    dict(k='PK', pn=58, fl='T1', wps=[(589.9, 480.80), (589.9, 544.3), (728.76, 544.3), (728.76, 545.6)],
         route='từ dàn lạnh P.Khách xuống dọc tường trục 3 tới tường trục A, xuyên sang P.Ngủ 2, chạy dọc tường A '
               'về phía đông, qua tường trục 4 ra dải bồn/khe sát sân vườn rồi xuống (nét gãy xuống)'),
    dict(k='PN2', pn=58, fl='T1', wps=[(597.3, 491.12), (597.3, 541.2), (725.04, 541.2), (725.04, 542.48)],
         route='từ dàn lạnh P.Ngủ 2 xuống dọc tường trục 3, chạy dọc tường A về phía đông, qua tường trục 4 rồi xuống'),
    dict(k='PN3', pn=59, fl='T2', wps=[(259.8, 288.80), (259.8, 249.68), (247.68, 249.68), (247.68, 251.84)],
         route='từ dàn lạnh P.Ngủ 3 lên dọc tường sau tới tường trục C, xuyên tường sau ra ngoài tại góc 1*/C rồi xuống'),
]
for c in COND:
    z = FFL[c['fl']] + COND_DZ
    P = pipe_xy(c['pn'], c['wps'])
    add('pipe', 'ong_nuoc_ngung', c['fl'], [[x, y, z] for x, y in P], c['pn'], label=LBL_D,
        note=f"Ống thoát nước ngưng (nét 'D') {c['route']}. Cao độ ống ngang giả định sàn+2,70 (bỏ qua dốc); "
             f"đường kính không ghi.")
    ex, ey = P[-1]
    if c['k'] in ('PN1', 'PN3'):
        where = ('ống đứng thoát nước ngưng ngoài mặt tường sau tại góc 1*/C (mũi chỉ chú thích ở x≈−0,07); '
                 'T1 và T2 có thể dùng chung một ống đứng (2 điểm vẽ cách nhau ~0,15 m)')
    else:
        where = ('ống xuống tại dải sát trục 4/A (sau tường đông P.Ngủ 2); tờ 64 có ống thoát mưa TM-D60PVC ngay cạnh '
                 '(x≈15,0, y≈−9,9) – có thể đấu vào đó hoặc xả xuống sân vườn')
    add('riser', 'ong_nuoc_ngung', c['fl'], [[ex, ey, z], [ex, ey, DROP_Z]], c['pn'], label=LBL_D, uncertain=True,
        note=f"Đoạn xuống của ống nước ngưng: bản vẽ chỉ có nét gãy xuống ở cuối tuyến; {where}. "
             f"Điểm xả cuối KHÔNG vẽ → giả định xuống cốt thoát nước T1 −0,35.")

# refrigerant (glyph 'R'), drawn part only (ends where the line enters the wall and the schematic arc to the
# outdoor-unit reference symbol starts)
REFR = [
    dict(k='PN1', pn=58, fl='T1', wps=[(312.72, 307.16), (312.72, 245.36)], exit=(312.72, 244.16),
         route='từ đầu trên dàn lạnh chạy dọc tường trục 1 (phía phòng ngủ) lên tới tường trục C'),
    dict(k='PK', pn=58, fl='T1', wps=[(587.1, 480.80), (587.1, 549.0), (475.0, 549.0)], exit=None,
         route='từ dàn lạnh P.Khách xuống dọc mặt tây tường trục 3 tới tường A, chạy trong tường A về phía tây tới gần cột 2/A'),
    dict(k='PN2', pn=58, fl='T1', wps=[(595.3, 491.12), (595.3, 551.2), (496.3, 551.2)], exit=None,
         route='từ dàn lạnh P.Ngủ 2 xuống trong tường trục 3 tới tường A, chạy trong tường A về phía tây tới gần cột 2/A'),
    dict(k='PN3', pn=59, fl='T2', wps=[(262.1, 288.80), (262.1, 245.0)], exit=(262.1, 244.16),
         route='từ đầu trên dàn lạnh chạy dọc tường sau lên tới tường trục C'),
]
for r in REFR:
    z = FFL[r['fl']] + REFR_DZ
    P = pipe_xy(r['pn'], r['wps'])
    add('pipe', 'ong_dan_ga', r['fl'], [[x, y, z] for x, y in P], r['pn'], label=LBL_R,
        note=f"Ống dẫn ga (ống đồng môi chất lạnh, nét 'R') {r['route']}; bản vẽ nối tiếp bằng cung nét đứt tới ký hiệu "
             f"'CỤC NÓNG BỐ TRÍ TRÊN SÂN THƯỢNG' vẽ ngoài tường. Cao độ giả định sàn+2,95 (giữa dàn lạnh); "
             f"đường kính không ghi.")
    # inferred link to the roof unit (NOT drawn)
    ex, ey = P[-1]          # link starts where the drawn line ends (in the wall)
    o = out_geom[r['k']]
    link = [[ex, ey, z], [ex, ey, ROOF_PIPE_Z], [o['cx'], ey, ROOF_PIPE_Z], [o['cx'], o['cy'], ROOF_PIPE_Z],
            [o['cx'], o['cy'], OUT_Z0]]
    clean = [link[0]]
    for p in link[1:]:
        if math.dist(p, clean[-1]) > 0.005:
            clean.append(p)
    add('pipe', 'ong_dan_ga', 'MAI', clean, r['pn'], label='(không vẽ) nối lên cục nóng trên mái', uncertain=True,
        note='SUY RA, KHÔNG VẼ: bản vẽ chỉ có cung nét đứt nối ống ga ra ký hiệu cục nóng kèm chữ "CỤC NÓNG BỐ TRÍ TRÊN '
             'SÂN THƯỢNG"; tuyến đứng lên mái và đoạn trên mái không có trên tờ 58/59/60. Vẽ tạm: đi đứng trong tường tại '
             'điểm ống ra khỏi tường, lên mặt mái (+7,30), chạy tới dưới cục nóng tương ứng. Vị trí thật chưa xác định.')

# AC power feed (1.08 pt dash-dot) from 'CB bật tắt điều hòa' (legend sheet 56) to the unit
CABLE = [
    dict(k='PN1', pn=58, fl='T1', cb=(415.68, 360.20), wps=[(415.68, 356.5), (405.6, 358.8), (313.5, 358.8), (313.5, 324.80)],
         label='', where='CB cạnh cửa Phòng ngủ 1'),
    dict(k='PK', pn=58, fl='T1', cb=(480.12, 410.36), wps=[(480.12, 414.1), (587.3, 414.1), (587.3, 463.16)],
         label='2HP', where='CB tại góc cột 2/B (cạnh bảng điện chính)'),
    dict(k='PN2', pn=58, fl='T1', cb=(596.04, 456.56), wps=[(599.76, 456.56), (599.76, 468.44), (598.08, 473.36)],
         label='', where='CB trên tường trục 3 cạnh cửa P.Ngủ 2'),
    dict(k='PN3', pn=59, fl='T2', cb=(329.28, 356.78), wps=[(329.28, 353.1), (263.0, 353.1), (263.0, 306.44)],
         label='', where='CB cạnh cửa P.Ngủ 3'),
]
for c in CABLE:
    zc = CABLE_Z[c['fl']]
    cbx, cby = xy(c['pn'], c['cb'])
    if c['k'] == 'PN1':      # last approach to the CB is a short curve: keep its drawn vertices as is
        P = pipe_xy(c['pn'], c['wps'][1:], cable=True)
        P = [xy(c['pn'], c['wps'][0])] + P
    elif c['k'] == 'PN2':
        P = pipe_xy(c['pn'], c['wps'][:2], cable=True) + [xy(c['pn'], c['wps'][2])]
    else:
        P = pipe_xy(c['pn'], c['wps'], cable=True)
    u = unit_geom[c['k']]
    pts = [[cbx, cby, FFL[c['fl']] + CB_DZ], [cbx, cby, zc]] + [[x, y, zc] for x, y in P] + \
          [[P[-1][0], P[-1][1], u['z0'] + IN_H]]
    add('pipe', 'tuyen_day', c['fl'], pts, c['pn'], label=c['label'], uncertain=True,
        note=f"Dây cấp nguồn điều hòa (nét chấm gạch đậm 1,08) từ {c['where']} tới dàn lạnh; nghĩa nét suy từ chú thích tờ 56 "
             f"('CB BẬT TẮT ĐIỀU HÒA') và sơ đồ tờ 55 (mạch 1P-16A, dây (2×2,5) mm², ON-D16-N). Cao độ: CB +1,20 so sàn "
             f"(tờ 55), dây chạy trên trần {zc:+.2f} (tờ 55: dây đi trên trần/âm tường) – giả định.")

# ---------------- legend / notes ----------------
legend = [
    dict(symbol="Hình chữ nhật dài sát tường + vạch đậm phía thổi + 3 mũi tên gió (ghi 1.5HP / 2HP)",
         meaning_vi='Máy điều hòa – dàn lạnh treo tường (chú thích "MÁY ĐIỀU HÒA", tờ 56)', type='dieu_hoa_dan_lanh'),
    dict(symbol='Hình chữ nhật nhỏ + vạch đậm + 3 mũi tên gió (khoanh mây, ghi "CỤC NÓNG H=200")',
         meaning_vi='Cục nóng điều hòa (chú thích "CỤC NÓNG ĐIỀU HÒA", tờ 56); H=200 = đặt trên chân/giá cao 200 mm',
         type='dieu_hoa_dan_nong'),
    dict(symbol="Nét đứt chèn chữ 'D'", meaning_vi='Ống thoát nước ngưng (chú thích dẫn "ỐNG THOÁT NƯỚC NGƯNG")',
         type='ong_nuoc_ngung'),
    dict(symbol="Nét đứt chèn chữ 'R'", meaning_vi='Ống dẫn ga – ống đồng môi chất lạnh (chú thích dẫn "ỐNG DẪN GA")',
         type='ong_dan_ga'),
    dict(symbol='Nét chấm-gạch đậm (1,08 pt) từ CB tới dàn lạnh',
         meaning_vi='Dây cấp nguồn điều hòa từ "CB BẬT TẮT ĐIỀU HÒA" (ký hiệu chữ nhật nhỏ đứng, chú thích tờ 56) – nghĩa suy ra, '
                    'tờ 58/59 không có bảng chú thích', type='tuyen_day'),
    dict(symbol='Ký hiệu cục nóng vẽ ngoài tường + chữ "CỤC NÓNG BỐ TRÍ TRÊN SÂN THƯỢNG" (tờ 58, 59)',
         meaning_vi='Chỉ dẫn: cục nóng của dàn lạnh này đặt trên mái (xem tờ 60) – không phải thiết bị riêng, không số hoá thành hộp',
         type='(tham chiếu)'),
]


def ghi_chu(pn):
    lines = []
    for b in doc[pn - 1].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['font'].startswith('VNI') and 860 < s['bbox'][0] < 870 and s['bbox'][1] > 760:
                    lines.append((s['bbox'][1], decode_span(s['text'], s['font'])))
    return ' '.join(' '.join(t.split()) for _, t in sorted(lines))


notes = [
    'Tờ 58: "MẶT BẰNG TẦNG 1 BỐ TRÍ ĐIỀU HÒA"; tờ 59: "MẶT BẰNG TẦNG 2 BỐ TRÍ ĐIỀU HÒA"; tờ 60: "MẶT BẰNG TẦNG MÁI BỐ TRÍ '
    'CỤC NÓNG ĐIỀU HÒA" (APE workshop / Việt Phi Long, bản vẽ thi công 2023).',
    'Ghi chú khung tên (tờ 58–60): ' + ghi_chu(58),
    'Tờ 58–60 không có bảng chú thích riêng; ký hiệu đối chiếu chú thích tờ 56 (MÁY ĐIỀU HÒA, CỤC NÓNG ĐIỀU HÒA, CB BẬT TẮT ĐIỀU HÒA).',
    'Phần lớn chữ trên tờ là nét vẽ SHX (không phải text) → đọc bằng mắt: 1.5HP, 2HP, ỐNG DẪN GA, CỤC NÓNG BỐ TRÍ TRÊN SÂN '
    'THƯỢNG, CỤC NÓNG H=200, MÁI BTCT. Chỉ "ỐNG THOÁT NƯỚC NGƯNG" là text TCVN3 (giải mã từ "èNG THO¸T N¦íC NG¦NG").',
    'Tổng: 4 dàn lạnh (T1: P.Ngủ 1 1.5HP, P.Khách 2HP, P.Ngủ 2 1.5HP; T2: P.Ngủ 3 1.5HP) – 4 cục nóng trên mái 2023 (2 nhóm '
    '× 2: góc 1*/C và cạnh A gần trục 2), khớp số mạch điều hòa trên sơ đồ tờ 55.',
    'Sơ đồ nguyên lý tờ 55 (đối chiếu): Tầng 1 – BĐ1.1 P.Khách/P.Ăn-Bếp/WC1 kèm "ĐIỀU HÒA P.KHÁCH 18000BTU/H"; BĐ1.2 P.Ngủ 1-WC2 '
    'kèm điều hòa 12000BTU/H; BĐ1.3 P.Ngủ 2 kèm điều hòa 12000BTU/H; Tầng 2 – BĐ2.1 P.Ngủ 3 kèm điều hòa 12000BTU/H; mỗi máy '
    '1 aptomat 1P-16A, dây (2X2.5)MM2 luồn ON-D16-N (chữ "ĐIỀU HÒA P.KHÁCH" lặp lại ở cả 4 dòng – lỗi chép, theo nhóm BĐ thì '
    'là P.Ngủ 1, P.Ngủ 2, P.Ngủ 3). Aptomat/công tắc cao 1200 so sàn hoàn thiện.',
    'Không ghi đường kính ống ga / ống nước ngưng, không ghi cao độ lắp dàn lạnh; tuyến đứng ống ga lên mái và điểm xả cuối ống '
    'nước ngưng không vẽ (các đoạn này trong JSON đều uncertain=true, chỉ minh hoạ).',
    'Tờ 58/59 ghi "CỤC NÓNG BỐ TRÍ TRÊN SÂN THƯỢNG" nhưng tờ 60 đặt cả 4 cục nóng trên mái BTCT (+7,20) → dùng vị trí tờ 60.',
    'Cao độ dùng (giả định, bản vẽ không ghi): dàn lạnh đáy sàn+2,80 (hộp 0,9×0,25×0,3); ống nước ngưng ngang sàn+2,70, đoạn '
    'xuống tới −0,35; ống ga ngang sàn+2,95; dây nguồn trên trần T1 +3,30 / T2 +6,90, CB +1,20 so sàn; cục nóng đáy +7,40 '
    '(mái +7,20 + chân H=200), hộp 0,8×0,3×0,55; đoạn ống ga suy ra chạy trên mặt mái +7,30.',
    'CẢI TẠO 2026: sàn mái +7,20 thành sàn T3 → 4 vị trí cục nóng 2023 trên mái không còn dùng; cục nóng chuyển lên giá mái mới '
    '(mô hình hiện có 6 cục nóng trên giá mái). Ống nước ngưng/ống ga của 4 dàn lạnh cũ cần đi lại theo vị trí mới.',
    'Không số hoá: bồn nước "BỒN INOX 1500L" và mũi tên dốc mái trên tờ 60 (thuộc hệ cấp/thoát nước), nhãn "TĐ TẦNG 2" (hệ điện), '
    'các ký hiệu CB/ổ cắm/công tắc ở đầu dây nguồn (thuộc hệ điện, tờ 56/57).',
]

calibration = {}
for pn in (58, 59, 60):
    c = CAL[pn]
    calibration[str(pn)] = dict(
        affine_px_or_pt_to_xy=[[round(float(v), 8) for v in row] for row in c['M']], units='pt',
        residual_m=round(c['rms'], 4), residual_max_m=round(c['max'], 4), refs=c['refs'],
        grid_pt=dict(x={k: round(v, 2) for k, v in c['gx'].items()}, y={k: round(v, 2) for k, v in c['gy'].items()}),
        check=[dict(ref=n, xy=[x, y], err_m=e) for n, x, y, e in check_res[pn]],
        dim_chain_check_mm={f'{a}-{b}': round((T(c['M'], c['gx'][b], 0)[0] - T(c['M'], c['gx'][a], 0)[0]) * 1000 - (GX[b] - GX[a]) * 1000, 1)
                            for a, b in zip(list(GX)[:-1], list(GX)[1:])} |
                           {f'{a}-{b}': round((T(c['M'], 0, c['gy'][a])[1] - T(c['M'], 0, c['gy'][b])[1]) * 1000 - (GY[a] - GY[b]) * 1000, 1)
                            for a, b in zip(list(GY)[1:], list(GY)[:-1])},
        orientation='sheet +X (phải) = scene +x (trục 1*→5, ra mặt tiền); sheet +Y (xuống) = scene −y (trục C→A)')

out = dict(system='dh', source='HO SO THI CONG 20.5.2023.pdf', pages=[58, 59, 60],
           calibration=calibration, legend=legend, items=items, notes=notes)
with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

# ---------------- overlays ----------------
COL = {'dieu_hoa_dan_lanh': (0, 90, 255), 'dieu_hoa_dan_nong': (0, 160, 0), 'ong_nuoc_ngung': (0, 170, 220),
       'ong_dan_ga': (230, 0, 0), 'tuyen_day': (255, 140, 0)}


def font(sz):
    for fp in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf',
               '/Library/Fonts/Arial.ttf'):
        if os.path.exists(fp):
            return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


F = font(30)
os.makedirs(CHECK, exist_ok=True)
for pn in (58, 59, 60):
    M = CAL[pn]['M']
    im = Image.open(os.path.join(MEP, 'pdf', f'p-{pn}.png')).convert('RGB')
    dr = ImageDraw.Draw(im)

    def px(X, Y):
        x, y = Tinv(M, X, Y)
        return x * PX_PER_PT, y * PX_PER_PT

    # grid refs
    for kx, vx in CAL[pn]['gx'].items():
        for ky, vy in CAL[pn]['gy'].items():
            X, Y = px(GX[kx], GY[ky])
            dr.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(255, 0, 255), width=4)
    for it in items:
        show = it['page'] == pn or (pn == 60 and it['fl'] == 'MAI')
        if not show:
            continue
        col = COL.get(it['type'], (200, 0, 200))
        w = 7 if not it['uncertain'] else 5
        P = it['pts']
        if it['kind'] == 'box':
            (x0, y0, _), (x1, y1, _) = P
            a, b = px(x0, y0), px(x1, y1)
            dr.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=col, width=6)
            lx, ly = max(a[0], b[0]) + 6, min(a[1], b[1]) - 34
        elif it['kind'] == 'riser':
            a = px(P[0][0], P[0][1])
            dr.ellipse([a[0] - 16, a[1] - 16, a[0] + 16, a[1] + 16], outline=col, width=6)
            dr.line([a[0] - 16, a[1] - 16, a[0] + 16, a[1] + 16], fill=col, width=4)
            lx, ly = a[0] + 18, a[1] + 4
        else:
            q = [px(p[0], p[1]) for p in P]
            if it['uncertain'] and it['type'] == 'ong_dan_ga':   # inferred link: dashed
                for (ax, ay), (bx, by) in zip(q[:-1], q[1:]):
                    L = math.hypot(bx - ax, by - ay); n = max(1, int(L // 22))
                    for i in range(0, n, 2):
                        t0, t1 = i / n, min(1, (i + 1) / n)
                        dr.line([ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1],
                                fill=(200, 0, 200), width=5)
                col = (200, 0, 200)
            else:
                dr.line(q, fill=col, width=w, joint='curve')
            for a in (q[0], q[-1]):
                dr.ellipse([a[0] - 7, a[1] - 7, a[0] + 7, a[1] + 7], fill=col)
            lx, ly = q[len(q) // 2][0] + 8, q[len(q) // 2][1] + 6
        dr.text((lx, ly), it['id'], fill=col, font=F, stroke_width=3, stroke_fill=(255, 255, 255))
    # check points
    for (pxy, exy, name) in CHECKS[pn]:
        X, Y = px(*exy)
        dr.rectangle([X - 14, Y - 14, X + 14, Y + 14], outline=(255, 0, 255), width=4)
    hdr = (f"dh p{pn}: affine pt->scene, grid RMS {CAL[pn]['rms'] * 1000:.1f} mm (max {CAL[pn]['max'] * 1000:.1f}); "
           f"blue=dàn lạnh, green=cục nóng, cyan=ống nước ngưng (o=đoạn xuống), red=ống ga, magenta dashed=ống ga SUY RA, "
           f"orange=dây nguồn; magenta circles=grid refs")
    dr.rectangle([180, 2380, 3300, 2430], fill=(255, 255, 255))
    dr.text((190, 2385), hdr, fill=(0, 0, 0), font=font(32))
    im.save(os.path.join(CHECK, f'dh_p{pn}.png'))

# ---------------- report ----------------
print('calibration:')
for pn in (58, 59, 60):
    c = CAL[pn]
    print(f"  p{pn}: rms {c['rms'] * 1000:.2f} mm  max {c['max'] * 1000:.2f} mm  gx {c['gx']} gy {c['gy']}")
    for r in check_res[pn]:
        print('     check', r)
print('snap (n dashes, shift pt) per run:')
for s in snap_log:
    print('  ', s)
from collections import Counter
print('items', len(items), Counter(i['type'] + '/' + i['kind'] for i in items))
for it in items:
    print(it['id'], it['kind'], it['type'], it['fl'], it['page'], it['uncertain'], it['pts'])
