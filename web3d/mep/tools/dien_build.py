"""(dien) Build mep/dien.json + check overlays from the 2023 electrical sheets 55-57.

Symbols were identified visually (zoomed crops) and their positions are taken from the
vector primitives (dien_vec.anchors / rings / rects) so every point is the exact symbol
centre on the sheet.  Sheet -> scene affine is fitted on the grid-line intersections.
run:  .venv/bin/python tools/dien_build.py
then: .venv/bin/python tools/dien_verify.py   (re-applies the verified fixes + "verification" block + overlays)
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont
import dien_vec as V

MEP = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep'
SCENE = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/site/scene.json'
PX_PER_PT = 220 / 72.0
GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}

# ---------------------------------------------------------------- calibration
def grid_lines(pn):
    pg = V.DOC[pn - 1]
    labels = {}
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                t = s['text'].strip()
                if s['font'].startswith('Swiss') and (t in GX or t in GY):
                    x0, y0, x1, y1 = s['bbox']
                    labels[t] = ((x0 + x1) / 2, (y0 + y1) / 2)
    vx, hy = {}, {}
    for p in V.paths(pn):
        for it in p['items']:
            if it[0] != 'l':
                continue
            a, b = it[1], it[2]
            if abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 2:
                vx.setdefault(round(a.x, 2), 0.0)
                vx[round(a.x, 2)] += abs(a.y - b.y)
            if abs(a.y - b.y) < 0.05 and abs(a.x - b.x) > 2:
                hy.setdefault(round(a.y, 2), 0.0)
                hy[round(a.y, 2)] += abs(a.x - b.x)
    gx, gy = {}, {}
    for t, (cx, cy) in labels.items():
        if t in GX:   # bubble below the plan -> vertical grid line near cx, long
            cand = [(abs(x - cx), x) for x, L in vx.items() if L > 300 and abs(x - cx) < 4]
            gx[t] = min(cand)[1]
        else:
            cand = [(abs(y - cy), y) for y, L in hy.items() if L > 500 and abs(y - cy) < 4]
            gy[t] = min(cand)[1]
    return gx, gy


def calibrate(pn):
    gx, gy = grid_lines(pn)
    src, dst, refs = [], [], []
    for a, X in gx.items():
        for b, Y in gy.items():
            src.append((X, Y)); dst.append((GX[a], GY[b])); refs.append(f'grid {a}/{b}')
    S = np.array([[X, Y, 1.0] for X, Y in src]); D = np.array(dst)
    M, *_ = np.linalg.lstsq(S, D, rcond=None)      # 3x2
    A = M.T                                         # 2x3
    res = np.hypot(*(S @ M - D).T)
    return A, float(res.max()), refs, gx, gy


def to_xy(A, X, Y):
    return (A[0][0] * X + A[0][1] * Y + A[0][2], A[1][0] * X + A[1][1] * Y + A[1][2])


def to_pt(A, x, y):
    M = np.array([[A[0][0], A[0][1]], [A[1][0], A[1][1]]])
    v = np.linalg.solve(M, np.array([x - A[0][2], y - A[1][2]]))
    return float(v[0]), float(v[1])

# ---------------------------------------------------------------- symbol anchors
def rings(pn):
    """1.08 light rings with cross orientation: '+' = LED D250, 'x' = LED noi"""
    P = V.paths(pn); out = []
    for p in P:
        r = p['rect']
        if p['type'] != 's' or round(p.get('width') or 0, 2) != 1.08: continue
        if len(p['items']) not in (12, 16) or not (3 < r.width < 6.5 and 3 < r.height < 6.5): continue
        if not (V.PLAN[0] < r.x0 < V.PLAN[2] and V.PLAN[1] < r.y0 < V.PLAN[3]): continue
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        angs = set()
        for q in P:
            if q['type'] != 's' or round(q.get('width') or 0, 2) != 0.24 or len(q['items']) > 2: continue
            for it in q['items']:
                if it[0] != 'l': continue
                a, b = it[1], it[2]
                L = math.hypot(b.x - a.x, b.y - a.y)
                if L < 2: continue
                d = abs((b.y - a.y) * cx - (b.x - a.x) * cy + b.x * a.y - b.y * a.x) / L
                if d < 0.4 and min(a.x, b.x) - 1 < cx < max(a.x, b.x) + 1 and min(a.y, b.y) - 1 < cy < max(a.y, b.y) + 1:
                    angs.add(round(math.degrees(math.atan2(b.y - a.y, b.x - a.x)) % 180 / 45) % 4)
        kind = '+' if angs & {0, 2} else ('x' if angs & {1, 3} else '?')
        out.append({'c': (cx, cy), 'kind': kind, 'd': r.width})
    return out


def snap(pn, xy, kinds, tol=1.6):
    """return exact anchor centre of the given kind(s) nearest to xy (pt)"""
    best = None
    for a in ANCH[pn]:
        if a['k'] in kinds:
            d = math.hypot(a['c'][0] - xy[0], a['c'][1] - xy[1])
            if d < tol and (best is None or d < best[0]): best = (d, a['c'])
    if best is None:
        raise SystemExit(f'no anchor {kinds} near {xy} on p{pn}')
    return best[1]

# ---------------------------------------------------------------- rooms (sheet pt rects)
ROOMS = {
    56: [('WC2', (251, 247, 306, 362)), ('Phòng sấy-giặt', (251, 362, 306, 397)),
         ('P.ngủ 1 – lối vào WC2', (306, 296, 333, 336)), ('P.ngủ 1', (306, 247, 462, 362)), ('Bếp - P.ăn - đảo', (306, 362, 462, 495)),
         ('Sân sau', (245, 397, 306, 495)), ('WC1', (251, 495, 338, 553)),
         ('Hành lang trước WC1', (338, 495, 395, 553)), ('Cầu thang', (395, 495, 462, 553)), ('P.khách (+ kệ thấp, tủ điện)', (462, 397, 593, 553)),
         ('Hiên', (462, 241, 593, 400)), ('Hiên (dải trước P.ngủ 2)', (593, 362, 718, 400)),
         ('P.ngủ 2', (593, 400, 718, 553)), ('Sân vườn (tường rào trục C)', (593, 230, 880, 362)),
         ('Sân trước (trục 4–5)', (718, 362, 880, 560))],
    57: [('P.ngủ 3', (251, 247, 375, 362)), ('Kệ kho / lối vào WC3', (251, 362, 307, 485)),
         ('WC3', (251, 485, 307, 553)), ('P.Gym (ban công kín)', (375, 247, 462, 397)),
         ('Ban công ngoài trục 2 (trụ lam)', (462, 241, 512, 397)), ('P.thờ', (375, 397, 462, 466)),
         ('Sảnh/hành lang T2', (307, 362, 375, 495)), ('Sảnh/hành lang T2', (375, 466, 462, 495)),
         ('Cầu thang', (307, 495, 462, 553)),
         ('Sân thượng ngoài trục 2 (trên P.khách / P.ngủ 2)', (462, 397, 880, 560))],
}


def room_of(pn, X, Y):
    for name, (x0, y0, x1, y1) in ROOMS[pn]:
        if x0 <= X <= x1 and y0 <= Y <= y1:
            return name
    return '?'

# ---------------------------------------------------------------- item table
ITEMS = []      # built below; coordinates in sheet pt, z in m (absolute)
FLOOR = {56: 0.0, 57: 3.60}
CEIL = {56: 3.40, 57: 7.00}
SW_H = 1.20     # sheet 55 detail: aptomat / công tắc 1200 above finished floor
SOCK_H = 0.40   # sheet 55 detail: ổ cắm 400 (đầu giường 700)
BOARD_H = 1.50  # task convention


def add(pn, kind, typ, pts_pt, z, label, note='', unc=False, d=None, fl=None, count=1, circuit=None, room=None, zs=None):
    ITEMS.append(dict(pn=pn, kind=kind, type=typ, pts=pts_pt, z=z, zs=zs, label=label, note=note,
                      uncertain=unc, d=d, fl=fl, count=count, circuit=circuit, room=room))


def build_items():
    # ======================= T1 (sheet 56) =======================
    p = 56; f0 = FLOOR[p]; c = CEIL[p]
    for r in RINGS[p]:
        X, Y = r['c']
        if r['kind'] == '+':
            add(p, 'point', 'den_tran', [(X, Y)], c, 'Đèn LED D250 (ốp trần)',
                note='ký hiệu vòng + chữ thập (+); cao độ = trần T1 quy ước +3,40')
        else:
            add(p, 'point', 'den_tran_noi', [(X, Y)], c, 'Đèn LED nổi',
                note='ký hiệu vòng + chữ X; cao độ = trần/mặt dưới sàn T2 quy ước +3,40')
    # fluorescent tube sân sau (box = tube extent)
    add(p, 'box', 'den_huynh_quang', [(297.6, 419.4), (299.0, 457.4)], (c - 0.05, c),
        'Đèn huỳnh quang 1 bóng dài 1,2 m',
        note='ống đèn vẽ dọc tường trục 1 phía sân sau (dài trên bản vẽ ~1,22 m); cao độ không ghi – đặt sát trần +3,35…+3,40')
    # exhaust fans (WC) + hood
    for xy, rm in (((262.56, 342.38), 'WC2'), ((294.48, 541.10), 'WC1')):
        add(p, 'point', 'quat_hut', [xy], c, 'Quạt hút/khử mùi WC',
            note='ký hiệu ô vuông có cánh quạt (không có trong chú thích; gần nhất: "máy khử mùi 100W"); nối tuyến đèn WC; trần +3,40',
            unc=True)
    add(p, 'box', 'may_hut_mui', [(313.7, 407.5), (325.0, 424.4)], (1.60, 1.90), 'MÁY HÚT MÙI (ký hiệu "máy khử mùi 100W")',
        note='chữ "MÁY HÚT MÙI" có mũi chỉ trên bản vẽ; ổ cắm cấp H=1500; cao độ thân máy không ghi – giả định +1,60…+1,90', unc=True)
    # ducts drawn on the sheet (not electrical, kept for 3D context)
    add(p, 'pipe', 'ong_hut_khi', [(313.7, 411.9), (300.0, 411.9), (297.5, 405.6), (249.3, 405.6)], 2.60,
        'ỐNG THOÁT D90 (ống thoát khí máy hút mùi)', d=90, unc=True,
        note='nét đứt đôi dày trên bản vẽ, ra ranh trục 1*; cao độ không ghi – giả định +2,60')
    add(p, 'pipe', 'ong_hut_khi', [(261.0, 344.35), (249.5, 344.35)], 3.30, 'Ống thoát khí quạt hút WC2', unc=True,
        note='nét đứt đôi từ quạt hút ra tường trục 1*; cao độ giả định trần +3,30')
    add(p, 'pipe', 'ong_hut_khi', [(291.0, 543.7), (274.1, 543.7)], 3.30, 'Ống thoát khí quạt hút WC1', unc=True,
        note='nét đứt đôi từ quạt hút vào hộp gen (ô gạch chéo); cao độ giả định trần +3,30')
    # sockets  (xy-hint, H in m above local floor, label H text)
    sockets = [((348.4, 249.0), 0.70, 'H=700', 'đầu giường'),
               ((455.5, 249.0), 0.40, 'H=400', ''),
               ((305.8, 347.1), 2.40, 'H=2400', 'cấp bình nước nóng (vẽ hình ô-van trên tường)'),
               ((420.0, 361.1), 0.40, 'H=400', 'chung cụm với công tắc + CB điều hòa'),
               ((377.1, 361.6), 1.00, 'H=1000', 'ổ cắm TV, cạnh ổ anten'),
               ((260.9, 367.0), 0.40, 'H=400', 'máy sấy/giặt'),
               ((386.0, 367.0), 0.90, 'H=900', 'mặt bếp'),
               ((416.8, 367.0), 0.40, 'H=400', 'tủ lạnh (TL)'),
               ((311.7, 370.2), 0.90, 'H=900', 'mặt bếp'),
               ((707.3, 404.5), 0.40, 'H=400', ''),
               ((311.5, 407.7), 1.50, 'H=1500', 'cấp máy hút mùi'),
               ((466.4, 409.5), 0.40, 'H=400', 'dưới tủ điện chính'),
               ((366.2, 453.5), None, '', 'trên đảo bếp; H không ghi'),
               ((595.1, 460.9), 0.40, 'H=400', 'cạnh cửa'),
               ((589.5, 492.1), 1.00, 'H=1000', 'ổ cắm TV P.khách (mặt tây tường trục 3), cạnh ổ anten'),
               ((294.5, 499.4), 2.40, 'H=2400', 'cấp bình nước nóng'),
               ((469.7, 545.3), 0.40, 'H=400', ''),
               ((585.8, 545.3), 0.40, 'H=400', 'góc tây nam P.khách'),
               ((640.2, 545.3), 0.70, 'H=700', 'đầu giường'),
               ((665.8, 545.3), 0.70, 'H=700', 'đầu giường')]
    for xy, H, lab, nt in sockets:
        X, Y = snap(p, xy, ('hump06',))
        unc = H is None
        h = SOCK_H if H is None else H
        add(p, 'point', 'o_cam', [(X, Y)], f0 + h, 'Ổ cắm điện' + (f' ({lab})' if lab else ''),
            note=(nt + '; ' if nt else '') + ('H không ghi trên mặt bằng – lấy 400 theo chi tiết tờ 55' if H is None else 'cao độ theo chữ H trên bản vẽ'),
            unc=unc)
    # TV antenna outlets (rect centre)
    for (x0, y0, x1, y1), nt in (((370.6, 353.7, 383.6, 360.0), 'tường nam P.ngủ 1'),
                                 ((581.8, 485.6, 588.0, 498.7), 'mặt tây tường trục 3 – vách TV P.khách')):
        add(p, 'point', 'internet_tv', [((x0 + x1) / 2, (y0 + y1) / 2)], f0 + 1.00, 'Ổ cắm anten TV (⊙TV)',
            note=nt + '; cùng nhóm ổ cắm H=1000')
    # switches
    sw = [((311.3, 301.8), 'Công tắc', 'đèn + quạt hút WC2 (tuyến nối tới)'),
          ((424.9, 361.2), 'Công tắc', 'cạnh cửa P.ngủ 1 (không có tuyến/đèn trong phòng trên bản vẽ)'),
          ((595.1, 465.8), 'Công tắc', 'cạnh cửa P.ngủ 2 (không có tuyến/đèn trong phòng trên bản vẽ)'),
          ((334.8, 493.8), 'Công tắc', 'điều khiển đèn huỳnh quang sân sau (tuyến nối tới)'),
          ((339.3, 526.9), 'Công tắc', 'đèn + quạt hút WC1 (tuyến nối tới)')]
    for xy, lab, nt in sw:
        X, Y = snap(p, xy, ('dot',))
        add(p, 'point', 'cong_tac', [(X, Y)], f0 + SW_H, lab, note=nt + '; cao 1200 theo chi tiết tờ 55')
    a = snap(p, (470.9, 409.0), ('dot',)); b = snap(p, (474.4, 409.0), ('dot',))
    add(p, 'point', 'cong_tac', [((a[0] + b[0]) / 2, a[1])], f0 + SW_H, 'Công tắc đôi (2 phím)',
        note='2 chấm cạnh nhau dưới tủ điện chính; không vẽ tuyến; cao 1200 theo chi tiết tờ 55 (chữ H=400 cạnh đó là của ổ cắm)')
    tw = [((458.1, 263.3), 'đầu bắc hiên (trong P.ngủ 1, sát tường trục 2) – có tuyến tới 2 đèn LED nổi ở hiên; cặp với công tắc 2 nhánh cạnh tủ điện'),
          ((483.7, 409.3), 'đầu nam hiên, dưới tủ điện chính – không vẽ tuyến; hiểu là cặp 2 chiều với công tắc ở đầu bắc hiên'),
          ((455.0, 544.9), 'chân cầu thang T1 – tuyến chạy dọc tường trục A dưới thang; cặp với công tắc 2 nhánh đầu thang T2')]
    for xy, nt in tw:
        X, Y = snap(p, xy, ('dot',))
        add(p, 'point', 'cong_tac_den_cau_thang', [(X, Y)], f0 + SW_H, 'Công tắc 2 chiều (ký hiệu chấm + 2 nhánh)',
            note=nt + '; ký hiệu 2 nhánh không có trong chú thích – hiểu là công tắc đảo chiều; cao 1200', unc=True)
    # CB bật tắt điều hòa – bình NLMT (rect centres)
    cbs = [((414.6, 358.2, 416.8, 362.2), 'CB điều hòa P.ngủ 1', 'BĐ1.2 – nhánh 1P-16A (2x2.5)mm2 ON-D16-N cấp điều hòa 12000BTU/h'),
           ((310.4, 297.8, 314.5, 300.0), 'CB bình NLMT/nước nóng WC2', 'BĐ1.2 (P.ngủ 1 - WC2)'),
           ((338.3, 528.9, 342.4, 531.1), 'CB bình NLMT/nước nóng WC1', 'BĐ1.1 (P.khách, P.ăn-bếp, WC1)'),
           ((594.0, 455.5, 598.1, 457.6), 'CB điều hòa P.ngủ 2', 'BĐ1.3 – nhánh 1P-16A (2x2.5)mm2 ON-D16-N cấp điều hòa 12000BTU/h'),
           ((478.1, 408.0, 480.2, 412.0), 'CB điều hòa P.khách', 'BĐ1.1 – nhánh 1P-16A (2x2.5)mm2 ON-D16-N cấp điều hòa 18000BTU/h')]
    for (x0, y0, x1, y1), lab, circ in cbs:
        add(p, 'point', 'aptomat', [((x0 + x1) / 2, (y0 + y1) / 2)], f0 + SW_H, lab + ' (ký hiệu "CB bật tắt điều hòa - bình NLMT")',
            note='mạch suy ra theo phòng từ sơ đồ tờ 55 (mặt bằng không ghi tên mạch): ' + circ + '; cao 1200 (aptomat) theo chi tiết tờ 55')
    # boards
    add(p, 'point', 'tu_dien_tong', [((466.7 + 482.4) / 2, (402.0 + 407.8) / 2)], f0 + BOARD_H,
        'Bảng điện chính (TĐT tầng 1)', circuit='TĐT T1: vào (2X6)MM2 từ TĐ chính (40A 1P+N); ra BĐ1.1 40A, BĐ1.2 20A, BĐ1.3 20A, cổng 16A',
        note='ký hiệu "bảng điện chính" ở kệ thấp cạnh cửa hiên/P.khách; mặt bằng không ghi tên – hiểu là TĐ tầng 1 (tờ 55); vị trí TĐ chính (MFD 50A) không vẽ riêng – có thể chung vị trí; cao +1,50 quy ước',
        unc=True)
    add(p, 'point', 'tu_dien_tang', [((866.3 + 870.8) / 2, (264.1 + 267.4) / 2)], -0.70 + BOARD_H,
        'HỘP ĐẤU NỐI CHỜ CẤP NGUỒN CHO CỔNG', circuit='TĐT T1 – MCB1P 16A – (2X4) PVC Ø20 – cấp chờ cho cổng tự động',
        fl='SITE', note='ký hiệu "bảng điện tầng" có chữ chú thích trên bản vẽ; cạnh trụ cổng trục 5/C; cao +1,50 trên sân trước (−0,70) = +0,80 (giả định)', unc=True)
    # wall lights
    for X in (627.1, 664.5, 717.5, 754.9, 807.3, 844.7):
        XY = snap(p, (X, 245.8), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], -0.60 + 1.80, 'Đèn ốp tường trang trí (H=1800)', fl='SITE',
            note='trên tường rào trục C, nhìn vào sân vườn; H=1800 tính từ sân vườn −0,600 → +1,20 (nếu H tính từ ±0,000 thì +1,80)')
    for X in (625.0, 656.1, 687.3):
        XY = snap(p, (X, 395.4), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], -0.15 + 0.60, 'Đèn ốp tường trang trí (H=600)',
            note='mặt ngoài tường bắc P.ngủ 2, hướng ra dải hiên; H=600 tính từ hiên −0,150 → +0,45 (cao độ dải hiên suy ra)', unc=True)
    for Y in (421.9, 453.1, 484.2):
        XY = snap(p, (720.1, Y), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], -0.70 + 0.60, 'Đèn ốp tường trang trí (H=600)', fl='SITE',
            note='mặt ngoài tường trục 4 (P.ngủ 2) hướng ra sân trước; H=600 từ sân trước −0,700 → −0,10')
    for X in (780.8, 812.0, 843.2):
        XY = snap(p, (X, 548.1), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], -0.70 + 0.60, 'Đèn ốp tường trang trí (H=600)', fl='SITE',
            note='trên tường rào trục A ở sân trước; H=600 từ sân trước −0,700 → −0,10')
    # cable routes (dash-dot thick lines) -----------------------------------------
    R = [
        ('Tuyến dây đèn + quạt hút WC2', [(311.3, 301.8, 'sw'), (303, 301), (294, 294), (286, 286), (282.0, 278.48),
                                          (279, 291), (279, 305), (279, 319), (282.0, 331.52), (272, 334), (262.56, 342.38)], 15, ''),
        ('Tuyến dây đèn huỳnh quang sân sau', [(334.8, 493.8, 'sw'), (325, 492), (317, 490), (306, 485), (298, 476),
                                                (294, 467), (293, 458), (293, 449), (298.3, 438.4)], 15, ''),
        ('Tuyến dây đèn hiên', [(458.1, 263.3, 'sw'), (459, 273), (466, 280), (475, 284), (484.68, 284.72),
                                 (488, 297), (490, 313), (488, 328), (484.68, 340.88)], 15, ''),
        ('Tuyến dây đèn + quạt hút WC1', [(339.3, 526.9, 'sw'), (330, 519), (323, 518), (305, 519), (294.48, 522.44),
                                          (297, 527), (297, 531), (294.48, 541.1)], 15, ''),
        ('Tuyến dây đèn cầu thang T1', [(455.0, 544.9, 'sw'), (453.5, 540.6), (402.4, 540.6)], 15,
         'đầu tây dừng ở đường cắt thang (x≈398 pt) – phần đi lên T2 không vẽ trên tờ 56'),
    ]
    for lab, pts, dmm, nt in R:
        add(p, 'pipe', 'tuyen_day', pts, c, lab, d=dmm,
            note='nét chấm gạch đậm trên bản vẽ; chạy ngang ở trần +3,40 (giả định), xuống công tắc +1,20; ống ON-Ø15 (2x1,5)mm2 theo sơ đồ bảng điện phòng tờ 55'
                 + ('; ' + nt if nt else ''), unc=False)
    add(p, 'pipe', 'tuyen_day', [(474.55, 404.9, 'board'), (469.5, 402.0), (469.5, 246.0, 'drop'), (474.8, 242.7), (870.2, 242.7),
                                 (870.2, 265.75, 'gate')], c, 'Tuyến cấp chờ cổng tự động + đèn tường rào',
        d=20, fl='T1', unc=True, circuit='TĐT T1 – MCB1P 16A – (2X4) PVC Ø20',
        note='nét chấm gạch đậm: từ tủ điện chính lên theo tường trục 2a (x≈6,8–6,9) tới tường rào trục C, chạy dọc tường rào qua 6 đèn ốp tường rồi xuống trục 5 tới hộp đấu nối cổng; cao độ giả định: trần hiên +3,40 → trong tường rào +1,20 → hộp +0,80')

    # ======================= T2 (sheet 57) =======================
    p = 57; f0 = FLOOR[p]; c = CEIL[p]
    for r in RINGS[p]:
        X, Y = r['c']
        if r['kind'] == '+':
            add(p, 'point', 'den_tran', [(X, Y)], c, 'Đèn LED D250 (ốp trần)', note='vòng + chữ thập; trần T2 quy ước +7,00')
        else:
            add(p, 'point', 'den_tran_noi', [(X, Y)], c, 'Đèn LED nổi',
                note='vòng + chữ X; dãy đèn dọc trục 2 phía ngoài (ban công / trước cửa P.thờ); trần/mái quy ước +7,00')
    add(p, 'point', 'quat_hut', [(262.56, 527.9)], c, 'Quạt hút/khử mùi WC3', unc=True,
        note='ô vuông có cánh quạt (không có trong chú thích); trần +7,00')
    add(p, 'pipe', 'ong_hut_khi', [(260.8, 528.2), (260.8, 544.9)], 6.90, 'Ống thoát khí quạt hút WC3', unc=True,
        note='nét đứt đôi từ quạt xuống hộp gen góc trục 1*/A (ô gạch chéo); cao độ giả định +6,90')
    sockets = [((319.1, 248.5), 0.70, 'H=700', 'đầu giường'),
               ((380.5, 248.5), 0.40, 'H=400', ''),
               ((470.5, 248.5), 0.40, 'H=400', 'ngoài trục 2 (ban công)'),
               ((377.0, 356.4), None, '', 'cạnh cửa P.Gym'),
               ((284.1, 357.4), 1.00, 'H=1000', 'ổ cắm TV, cạnh ổ anten'),
               ((333.6, 357.7), 0.40, 'H=400', 'cụm với CB điều hòa + công tắc'),
               ((377.5, 404.4), 1.40, 'H=1400', 'bàn thờ'),
               ((377.5, 459.3), 1.40, 'H=1400', 'bàn thờ'),
               ((458.5, 463.2), 0.40, 'H=400', 'cạnh cửa P.thờ'),
               ((305.8, 524.8), 2.40, 'H=2400', 'cấp bình nước nóng WC3')]
    for xy, H, lab, nt in sockets:
        X, Y = snap(p, xy, ('hump06',))
        h = SOCK_H if H is None else H
        add(p, 'point', 'o_cam', [(X, Y)], f0 + h, 'Ổ cắm điện' + (f' ({lab})' if lab else ''),
            note=(nt + '; ' if nt else '') + ('H không ghi – lấy 400 theo chi tiết tờ 55' if H is None else 'cao độ theo chữ H trên bản vẽ'),
            unc=H is None)
    add(p, 'point', 'internet_tv', [((277.6 + 290.6) / 2, (349.6 + 355.9) / 2)], f0 + 1.00, 'Ổ cắm anten TV (⊙TV)',
        note='cùng nhóm ổ cắm H=1000')
    sw = [((338.5, 357.8), 'Công tắc', 'cụm với ổ cắm H=400 + CB điều hòa (không có đèn/tuyến trong phòng)'),
          ((371.0, 336.2), 'Công tắc', 'cạnh cửa P.ngủ 3 (không có tuyến)'),
          ((458.5, 458.2), 'Công tắc', 'cạnh cửa P.thờ (không có tuyến)'),
          ((276.9, 482.4), 'Công tắc', 'đèn + quạt hút WC3 (tuyến nối tới)'),
          ((311.9, 487.4), 'Công tắc', 'đầu cầu thang T2, cạnh công tắc 2 chiều (không có tuyến riêng)')]
    for xy, lab, nt in sw:
        X, Y = snap(p, xy, ('dot',))
        add(p, 'point', 'cong_tac', [(X, Y)], f0 + SW_H, lab, note=nt + '; cao 1200 theo chi tiết tờ 55')
    for xy, nt, u in (((311.6, 491.1), 'đầu cầu thang T2 (bậc 21) – tuyến đi dọc giếng thang tới đèn tường thang; cặp với công tắc chân thang T1', True),
                      ((376.7, 361.8), 'cạnh cửa P.Gym (ban công kín) – không có tuyến, không thấy công tắc cặp', True)):
        X, Y = snap(p, xy, ('dot',))
        add(p, 'point', 'cong_tac_den_cau_thang', [(X, Y)], f0 + SW_H, 'Công tắc 2 chiều (ký hiệu chấm + 2 nhánh)',
            note=nt + '; ký hiệu 2 nhánh không có trong chú thích – hiểu là công tắc đảo chiều; cao 1200', unc=u)
    add(p, 'point', 'aptomat', [((328.2 + 330.4) / 2, (354.8 + 358.8) / 2)], f0 + SW_H,
        'CB điều hòa P.ngủ 3 (ký hiệu "CB bật tắt điều hòa - bình NLMT")',
        note='mạch suy ra từ sơ đồ tờ 55: BĐ2.1 – nhánh 1P-16A (2x2.5)mm2 ON-D16-N cấp điều hòa 12000BTU/h; cao 1200')
    add(p, 'point', 'tu_dien_tang', [((309.2 + 312.5) / 2, (389.1 + 393.8) / 2)], f0 + BOARD_H, 'TĐ TẦNG 2',
        circuit='TĐT T2: vào (2X6)MM2 PVC Ø20 từ TĐ chính (25A 1P+N); MCB tổng 25A; ra BĐ2.1 20A, BĐ2.2 20A, BĐ2.3 20A',
        note='chữ "TĐ TẦNG 2" có mũi chỉ trên bản vẽ; tại cột trục 1/B phía hành lang; cao +1,50 quy ước')
    for Y in (263.7, 302.7, 341.6, 380.6):
        XY = snap(p, (505.0, Y), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], f0 + 0.25, 'Đèn ốp tường trang trí (H=250)',
            note='trên các trụ lam (ô gạch chéo) mép ban công ngoài trục 2, hướng ra phía trước; H=250 từ sàn T2'
                 + (' (đèn đầu tiên không ghi H – lấy như các đèn còn lại)' if Y < 270 else ''), unc=Y < 270)
    for X in (509.6, 540.8, 571.9, 631.1, 662.3, 693.5):
        XY = snap(p, (X, 544.9), ('hump072',))
        add(p, 'point', 'den_tuong', [XY], f0 + 0.60, 'Đèn ốp tường trang trí (H=600)',
            note='tường lan can sân thượng trục A; H=600 từ sàn sân thượng (lấy = sàn T2 +3,60)')
    XY = snap(p, (388.6, 544.8), ('hump072',))
    add(p, 'point', 'den_tuong', [XY], f0 + 2.20, 'Đèn ốp tường trang trí (đèn cầu thang)', unc=True,
        note='trên tường trục A của giếng thang, nằm trên tuyến dây cầu thang; H không ghi – quy ước +2,20 trên sàn T2')
    add(p, 'pipe', 'tuyen_day', [(262.56, 527.9), (266, 528), (271, 529), (277, 528), (280, 525), (282.0, 518.54),
                                 (275, 510), (271, 500), (271, 489), (276.9, 482.4, 'sw')], c, 'Tuyến dây đèn + quạt hút WC3', d=15,
        note='nét chấm gạch đậm; trần +7,00 (giả định), xuống công tắc +4,80; ON-Ø15 (2x1,5)mm2 theo tờ 55')
    add(p, 'pipe', 'tuyen_day', [(311.6, 491.1, 'sw'), (316.0, 493.2), (316.0, 540.9), (384.2, 540.9), (388.6, 544.8, 'wl')], c,
        'Tuyến dây đèn cầu thang T2 (công tắc 2 chiều → đèn tường)', d=15,
        note='nét chấm gạch đậm dọc mép giếng thang; trần +7,00 (giả định), xuống công tắc +4,80 và đèn tường +5,80')
    add(p, 'pipe', 'tuyen_day', [(388.6, 544.8, 'wl'), (386.4, 543.2), (453.6, 543.2), (458.3, 536.8), (458.3, 505.6)], c,
        'Tuyến dây đèn cầu thang T2 (đèn tường → chân thang)', d=15, unc=True,
        note='tiếp tục sau đèn tường dọc trục A rồi lên theo trục 2 tới bậc 1 (x 7,0 / y −8,4); đầu cuối không nối thiết bị trên tờ 57 – hiểu là đi xuống công tắc chân thang T1; cao độ giả định +7,00')


# ---------------------------------------------------------------- assemble
def main():
    global ANCH, RINGS
    ANCH = {p: V.anchors(p) for p in (56, 57)}
    RINGS = {p: rings(p) for p in (56, 57)}
    scene = json.load(open(SCENE))
    cal, A = {}, {}
    for p in (56, 57):
        M, res, refs, gx, gy = calibrate(p)
        A[p] = M
        # independent check: outer corners of grid-flush columns vs scene columns
        cols = {c['ref']: c['b'][0] for c in scene['columns'] if c['fl'] == 'T1'}
        chk = []
        for ref, X, Y, sx, sy in (('1*/C', gx['1*'], gy['C'], 0, 4), ('1*/A', gx['1*'], gy['A'], 0, 1),
                                  ('2/A', 466.0, gy['A'], 3, 1)):
            b = cols[ref]
            xy = to_xy(M, X, Y)
            sc = (b[sx], b[sy])
            chk.append(f'cột {ref} góc ngoài: tờ → ({xy[0]:.3f}, {xy[1]:.3f}) / scene ({sc[0]:.3f}, {sc[1]:.3f}) Δ={math.hypot(xy[0]-sc[0], xy[1]-sc[1]):.3f} m')
        cal[str(p)] = {'affine_px_or_pt_to_xy': [[round(v, 7) for v in M[0]], [round(v, 7) for v in M[1]]],
                       'units': 'pt', 'residual_m': round(res, 4), 'refs': refs,
                       'grid_lines_pt': {'x': {k: v for k, v in gx.items()}, 'y': {k: v for k, v in gy.items()}},
                       'scale': f'{1/abs(M[0][0]):.3f} pt/m (≈1:{1000/(abs(1/M[0][0])*25.4/72):.0f})',
                       'orientation': 'sheet +X (phải) = scene +x (trục 1* → 5); sheet +Y (xuống, PDF) = scene −y (trục C → A)',
                       'check': chk + ['chuỗi kích thước 1800/5000/4200/4000/5000 và 5000/5000 trùng vị trí trục (đều 31,176 pt/m)']}
    cal['55'] = {'affine_px_or_pt_to_xy': None, 'units': 'pt', 'residual_m': None, 'refs': [],
                 'note': 'tờ 55 là sơ đồ nguyên lý (không có mặt bằng) – chỉ đọc số liệu mạch vào "notes"'}

    build_items()
    out_items = []
    for k, it in enumerate(ITEMS, 1):
        p = it['pn']; M = A[p]
        f0 = FLOOR[p]
        fl = it['fl'] or ('T1' if p == 56 else 'T2')
        X0, Y0 = it['pts'][0][0], it['pts'][0][1]
        room = it['room'] or room_of(p, X0, Y0) if it['kind'] != 'pipe' else None
        if it['kind'] == 'point':
            x, y = to_xy(M, X0, Y0)
            pts = [[round(x, 3), round(y, 3), round(it['z'], 3)]]
        elif it['kind'] == 'box':
            (Xa, Ya), (Xb, Yb) = it['pts']
            xa, ya = to_xy(M, Xa, Ya); xb, yb = to_xy(M, Xb, Yb)
            z0, z1 = it['z']
            pts = [[round(min(xa, xb), 3), round(min(ya, yb), 3), round(z0, 3)],
                   [round(max(xa, xb), 3), round(max(ya, yb), 3), round(z1, 3)]]
        else:   # pipe
            zr = it['z']; pts = []
            for q in it['pts']:
                x, y = to_xy(M, q[0], q[1])
                tag = q[2] if len(q) > 2 else None
                if tag == 'sw':
                    dz = f0 + SW_H
                elif tag == 'board':
                    dz = f0 + BOARD_H
                elif tag == 'wl':
                    dz = f0 + 2.20
                elif tag == 'gate':
                    dz = -0.70 + BOARD_H
                else:
                    dz = None
                if tag == 'drop':     # garden route: ceiling -> in-wall 1.20
                    pts.append([round(x, 3), round(y, 3), round(zr, 3)])
                    pts.append([round(x, 3), round(y, 3), 1.20]); zr = 1.20
                    continue
                if dz is not None:
                    if pts:      # arrive then drop
                        pts.append([round(x, 3), round(y, 3), round(zr, 3)])
                        pts.append([round(x, 3), round(y, 3), round(dz, 3)])
                    else:        # start at device then rise
                        pts.append([round(x, 3), round(y, 3), round(dz, 3)])
                        pts.append([round(x, 3), round(y, 3), round(zr, 3)])
                else:
                    pts.append([round(x, 3), round(y, 3), round(zr, 3)])
            # remove consecutive duplicates
            clean = [pts[0]]
            for q in pts[1:]:
                if q != clean[-1]: clean.append(q)
            pts = clean
            room = room_of(p, X0, Y0)
        d = {'id': f'dien-{k}', 'kind': it['kind'], 'type': it['type'], 'fl': fl, 'pts': pts,
             'd_mm': it['d'], 'count': it['count'], 'label': it['label'], 'page': p,
             'uncertain': bool(it['uncertain']), 'note': it['note'], 'room': room}
        if it['circuit']: d['circuit'] = it['circuit']
        d['_pt'] = [list(q[:2]) for q in it['pts']]
        out_items.append(d)

    # per-room counts
    from collections import OrderedDict, Counter
    TYPE_VI = {'den_tran': 'đèn LED D250', 'den_tran_noi': 'đèn LED nổi', 'den_huynh_quang': 'đèn huỳnh quang 1,2 m',
               'den_tuong': 'đèn ốp tường', 'o_cam': 'ổ cắm', 'internet_tv': 'ổ anten TV', 'cong_tac': 'công tắc',
               'cong_tac_den_cau_thang': 'công tắc 2 chiều', 'aptomat': 'CB điều hòa/bình NLMT', 'quat_hut': 'quạt hút',
               'may_hut_mui': 'máy hút mùi', 'tu_dien_tong': 'bảng điện chính', 'tu_dien_tang': 'bảng/hộp điện tầng'}
    room_counts = OrderedDict()
    for d in out_items:
        if d['kind'] == 'pipe': continue
        key = ('T1' if d['page'] == 56 else 'T2') + ' – ' + (d['room'] or '?')
        room_counts.setdefault(key, Counter())[TYPE_VI.get(d['type'], d['type'])] += d['count']
    count_notes = ['ĐẾM KÝ HIỆU THEO PHÒNG (vị trí ký hiệu trên mặt bằng): ' + '; '.join(
        f"{rk}: " + ', '.join(f'{n} {t}' for t, n in c.items()) for rk, c in room_counts.items())]

    legend = [
        {'symbol': 'vòng tròn đậm + vòng mảnh + chữ thập (+)', 'meaning_vi': 'Đèn LED D250', 'type': 'den_tran'},
        {'symbol': 'vòng tròn đậm + chữ X', 'meaning_vi': 'Đèn LED nổi', 'type': 'den_tran_noi'},
        {'symbol': 'thanh dài 2 đầu tô đen', 'meaning_vi': 'Đèn huỳnh quang 1 bóng dài 1,2 m', 'type': 'den_huynh_quang'},
        {'symbol': 'ô chữ nhật nhỏ nửa tô đen + chân', 'meaning_vi': 'CB bật tắt điều hòa - bình NLMT', 'type': 'aptomat'},
        {'symbol': 'chữ nhật lớn có tam giác tô đen', 'meaning_vi': 'Bảng điện chính', 'type': 'tu_dien_tong'},
        {'symbol': 'chữ nhật có chéo X + nút', 'meaning_vi': 'Máy khử mùi 100W (trên mặt bằng dùng cho MÁY HÚT MÙI bếp)', 'type': 'may_hut_mui'},
        {'symbol': 'bán nguyệt kép + chữ V + gạch xiên', 'meaning_vi': 'Đèn ốp tường trang trí', 'type': 'den_tuong'},
        {'symbol': 'chấm tròn đen + que có móc (1 hoặc 2 chấm)', 'meaning_vi': 'Công tắc điện', 'type': 'cong_tac'},
        {'symbol': 'bán nguyệt tô đen + 2 chân', 'meaning_vi': 'Ổ cắm điện', 'type': 'o_cam'},
        {'symbol': 'ô vuông nhỏ có tam giác tô đen', 'meaning_vi': 'Bảng điện tầng', 'type': 'tu_dien_tang'},
        {'symbol': 'chữ nhật 3 vạch + tia', 'meaning_vi': 'Máy điều hòa (không xuất hiện trên tờ 56/57 – xem tờ 58–60)', 'type': 'dieu_hoa_dan_lanh'},
        {'symbol': 'chữ nhật đứng + tia', 'meaning_vi': 'Cục nóng điều hòa (không xuất hiện trên tờ 56/57)', 'type': 'dieu_hoa_dan_nong'},
        {'symbol': 'chữ nhật có "⊙TV"', 'meaning_vi': 'Ổ cắm anten', 'type': 'internet_tv'},
        {'symbol': 'ô vuông có "@"', 'meaning_vi': 'Internet (không xuất hiện trên tờ 56/57)', 'type': 'internet_tv'},
        {'symbol': '(ngoài chú thích) chấm đen + 2 nhánh có móc', 'meaning_vi': 'Công tắc 2 chiều / cầu thang (suy luận)', 'type': 'cong_tac_den_cau_thang'},
        {'symbol': '(ngoài chú thích) ô vuông có cánh quạt trong WC', 'meaning_vi': 'Quạt hút / khử mùi WC (suy luận)', 'type': 'quat_hut'},
        {'symbol': 'nét chấm-gạch đậm (1,08 pt)', 'meaning_vi': 'Tuyến dây điện (đi trần/âm tường, luồn ống)', 'type': 'tuyen_day'},
        {'symbol': 'nét đứt đôi đậm vừa (0,6 pt)', 'meaning_vi': 'Ống thoát khí máy hút mùi D90 / quạt hút WC (không phải điện)', 'type': 'ong_hut_khi'},
    ]
    notes = [
        'Tờ 55 – SƠ ĐỒ NGUYÊN LÝ CẤP ĐIỆN TĐ CHÍNH: nguồn lấy từ lưới điện thành phố, cáp vào (2X10)MM2; TĐT có MFD DỰ PHÒNG; MCB2P 50A tổng; ra TĐ TẦNG 1 qua 40A 1P+N cáp (2X6)MM2 PVC Ø20; ra TĐ TẦNG 2 qua 25A 1P+N cáp (2X6)MM2 PVC Ø20; có tiếp địa E.',
        'Tờ 55 – SƠ ĐỒ NGUYÊN LÝ CẤP ĐIỆN TẦNG 1 (TĐT T1, cáp vào (2X6)MM2, MCB1P 40A tổng, tiếp địa E): '
        '(1) MCB1P 40A → (2X6+1X2.5)MM2-E PVC Ø25 → BĐ1.1 PHÒNG KHÁCH, P.ĂN - BẾP, WC1; nhánh 1P-16A (2X2.5)MM2 ON-D16-N → ĐIỀU HÒA P.KHÁCH 18000BTU/H. '
        '(2) MCB1P 20A → (2X6+1X2.5)MM2-E PVC Ø25 → BĐ1.2 P.NGỦ 1 - WC2; nhánh 1P-16A (2X2.5)MM2 ON-D16-N → điều hòa 12000BTU/H (sơ đồ ghi "ĐIỀU HÒA P.KHÁCH" – theo nhánh là P.ngủ 1). '
        '(3) MCB1P 20A → (2X6+1X2.5)MM2-E PVC Ø25 → BĐ1.3 P.NGỦ 2; nhánh 1P-16A (2X2.5)MM2 ON-D16-N → điều hòa 12000BTU/H (ghi "ĐIỀU HÒA P.KHÁCH" – theo nhánh là P.ngủ 2). '
        '(4) MCB1P 16A → (2X4) PVC Ø20 → CẤP CHỜ CHO CỔNG TỰ ĐỘNG.',
        'Tờ 55 – SƠ ĐỒ NGUYÊN LÝ CẤP ĐIỆN TẦNG 2 (TĐT T2, cáp vào (2X6)MM2, MCB1P 25A tổng, tiếp địa E): '
        '(1) MCB1P 20A → (2X4+1X2.5)MM2-E PVC Ø25 → BĐ2.1 P.NGỦ 3; nhánh 1P-16A (2X2.5)MM2 ON-D16-N → điều hòa 12000BTU/H (ghi "ĐIỀU HÒA P.KHÁCH"). '
        '(2) MCB1P 20A → (2X4+1X2.5)MM2-E PVC Ø25 → BĐ2.2 P.THỜ, WC 3. '
        '(3) MCB1P 20A → (2X4+1X2.5)MM2-E PVC Ø25 → BĐ2.3 P.GYM (BAN CÔNG).',
        'Tờ 55 – SƠ ĐỒ NGUYÊN LÝ BẢNG ĐIỆN CHO CÁC PHÒNG: cáp vào (2X4)MM2-E ON-Ø25-N; 1P-10A → (2X1.5)MM2 ON-Ø15-N → ĐÈN HQ CHOÁ THƯỜNG, ĐÈN ỐP TRẦN TRANG TRÍ, ĐÈN ỐP TƯỜNG TRANG TRÍ (mỗi đèn 1 công tắc); 1P-16A → (2X2.5+1X1.5)MM2 ON-Ø15-N → CÁC Ổ CẮM ÂM TƯỜNG; có thanh N và E.',
        'Tờ 55 – VỊ TRÍ LẮP ĐẶT Ổ CẮM, CÔNG TẮC, APTOMAT TRÊN TƯỜNG: aptomat/công tắc cao 1200 từ sàn hoàn thiện; ổ cắm điện 400; ổ cắm điện vị trí đầu giường 700 (từ cos nền). Áp dụng trong file này: công tắc + CB = sàn + 1,20; ổ cắm không ghi H = sàn + 0,40.',
        'Tờ 55 – GHI CHÚ CHUNG: Nguồn điện lấy từ nguồn điện lưới thành phố. Khi thi công không chỉ dựa vào kích thước bản vẽ mà phải thường xuyên kiểm tra và đối chiếu để điều chỉnh phù hợp với kích thước thực tế trên công trường. Các ghi chú trong bản vẽ nếu không phù hợp với kích thước thực tế của công trình thì phải thông báo cho đơn vị thiết kế biết để kịp thời điều chỉnh; ngoài các ghi chú trong bản vẽ các chỉ tiêu kỹ thuật khác phải tuân theo quy định hiện hành của Bộ Xây dựng. Quy cách, chủng loại, kích thước, thông số kỹ thuật của tất cả vật tư phải đúng theo thiết kế; nếu có thay đổi phải được trình duyệt của chủ đầu tư và đơn vị thiết kế. Tất cả dây điện đi trên trần, âm tường, âm sàn phải được luồn ống HDPE nhưng thay dây được khi cần thiết.',
        'Tờ 56/57 – ghi chú khung tên: "Thi công theo kích thước đã được xác định ở BV, khi không hợp lý phải thông báo để kịp thay đổi".',
        'Mặt bằng 56/57 KHÔNG ghi tên mạch cạnh thiết bị (chỉ có chữ "TĐ TẦNG 2" và "HỘP ĐẤU NỐI CHỜ CẤP NGUỒN CHO CỔNG"); mạch của CB/điều hòa được suy ra theo phòng và ghi trong "note". Các BĐ1.1/1.2/1.3 và BĐ2.1/2.2/2.3 không vẽ ký hiệu riêng trên mặt bằng.',
        'Mặt bằng chỉ vẽ đèn ở WC, hiên, sân sau, ngoài nhà, ban công; P.khách, P.ngủ 1/2/3, bếp, P.thờ, P.Gym KHÔNG có ký hiệu đèn trần và không có tuyến dây – file này không thêm gì cho các phòng đó.',
        'Cao độ: ổ cắm/đèn tường theo chữ H trên bản vẽ (tính từ sàn/sân hoàn thiện tại chỗ: sân vườn −0,600, hiên −0,150, sân trước −0,700, T2 +3,600); công tắc + CB +1,20 trên sàn (chi tiết tờ 55); đèn trần/quạt hút ở trần quy ước T1 +3,40 / T2 +7,00; bảng điện +1,50; tuyến dây chạy ngang ở trần (+3,40 / +7,00) rồi xuống thiết bị – cao độ tuyến là giả định.',
        'Không phải thiết bị điện, có trên bản vẽ nhưng KHÔNG số hoá: vòi nước sân vườn (2 chỗ ở tường rào trục C và trục A), đèn bàn đầu giường (đồ nội thất), bình nước nóng (hình ô-van trên tường WC1/WC2/WC3), phễu thu sàn. Đã số hoá kèm (type ong_hut_khi) 4 đoạn ống thoát khí (máy hút mùi D90 + quạt hút 3 WC) vì vẽ cùng ký hiệu điện.',
        'Chú thích tờ 56 có "MÁY ĐIỀU HÒA", "CỤC NÓNG ĐIỀU HÒA", "INTERNET" nhưng các ký hiệu này không xuất hiện trên mặt bằng 56/57 (điều hòa ở tờ 58–60).',
    ] + count_notes
    for d in out_items:
        d.pop('_pt', None)
    data = {'system': 'dien', 'source': 'HO SO THI CONG 20.5.2023.pdf', 'pages': [55, 56, 57],
            'calibration': cal, 'legend': legend, 'items': out_items, 'notes': notes}
    with open(f'{MEP}/dien.json', 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    # keep pt coords for the overlay
    overlay(A, ITEMS, out_items)
    from collections import Counter as C2
    print(C2(d['type'] for d in out_items))
    print({k: v['residual_m'] for k, v in cal.items()})
    for k in ('56', '57'):
        print(k, cal[k]['check'])
    print('uncertain', sum(d['uncertain'] for d in out_items))


COL = {'den_tran': (230, 0, 0), 'den_tran_noi': (230, 0, 0), 'den_huynh_quang': (230, 0, 0), 'den_tuong': (255, 120, 0),
       'o_cam': (0, 60, 255), 'internet_tv': (0, 160, 200), 'cong_tac': (0, 170, 0), 'cong_tac_den_cau_thang': (0, 120, 0),
       'aptomat': (160, 0, 200), 'tu_dien_tong': (200, 0, 120), 'tu_dien_tang': (200, 0, 120), 'quat_hut': (120, 60, 0),
       'may_hut_mui': (120, 60, 0), 'tuyen_day': (255, 0, 200), 'ong_hut_khi': (90, 90, 90)}


def overlay(A, ITEMS, out_items):
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 22)
        fsmall = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 40)
    except Exception:
        font = fsmall = ImageFont.load_default()
    os.makedirs(f'{MEP}/check', exist_ok=True)
    for p in (56, 57):
        im = Image.open(f'{MEP}/pdf/p-{p:02d}.png').convert('RGB')
        im = Image.blend(im, Image.new('RGB', im.size, 'white'), 0.45)
        dr = ImageDraw.Draw(im)
        M = A[p]
        # grid refs
        for gxv in GX.values():
            for gyv in GY.values():
                X, Y = to_pt(M, gxv, gyv)
                dr.ellipse([X * PX_PER_PT - 7, Y * PX_PER_PT - 7, X * PX_PER_PT + 7, Y * PX_PER_PT + 7], outline=(0, 200, 0), width=3)
        for d in out_items:
            if d['page'] != p: continue
            col = COL.get(d['type'], (255, 0, 0))
            pts = [to_pt(M, q[0], q[1]) for q in d['pts']]
            P = [(X * PX_PER_PT, Y * PX_PER_PT) for X, Y in pts]
            n = d['id'].split('-')[1]
            if d['kind'] == 'pipe':
                dr.line(P, fill=col, width=5)
                for q in P: dr.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=col)
                mid = P[len(P) // 2]
                dr.text((mid[0] + 6, mid[1] + 4), n, fill=col, font=font)
            elif d['kind'] == 'box':
                (x0, y0), (x1, y1) = P
                dr.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], outline=col, width=4)
                dr.text((max(x0, x1) + 4, min(y0, y1)), n, fill=col, font=font)
            else:
                x, y = P[0]
                dr.ellipse([x - 11, y - 11, x + 11, y + 11], outline=col, width=4)
                dr.text((x + 10, y - 26), n, fill=col, font=font)
        dr.text((60, 60), f'dien – tờ {p}: điểm/ống/hộp vẽ lại từ dien.json qua affine nghịch (xanh lá = giao trục)', fill=(0, 0, 0), font=fsmall)
        im.save(f'{MEP}/check/dien_p{p}.png')
    # page 55: frame the schematic blocks that were read into notes
    im = Image.open(f'{MEP}/pdf/p-55.png').convert('RGB')
    dr = ImageDraw.Draw(im)
    for (x0, y0, x1, y1), t in (((95, 115, 500, 315), 'notes[0] TĐ chính'), ((505, 60, 990, 400), 'notes[1] tầng 1'),
                                ((505, 410, 990, 640), 'notes[2] tầng 2'), ((90, 335, 500, 520), 'notes[3] bảng điện phòng'),
                                ((110, 555, 400, 760), 'notes[4] cao độ lắp'), ((420, 640, 860, 780), 'notes[5] ghi chú chung')):
        dr.rectangle([x0 * PX_PER_PT, y0 * PX_PER_PT, x1 * PX_PER_PT, y1 * PX_PER_PT], outline=(255, 0, 200), width=6)
        dr.text((x0 * PX_PER_PT + 10, y0 * PX_PER_PT + 10), t, fill=(255, 0, 200), font=fsmall)
    im.save(f'{MEP}/check/dien_p55.png')


if __name__ == '__main__':
    main()
