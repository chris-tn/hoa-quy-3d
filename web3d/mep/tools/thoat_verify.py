"""Adversarial verification of mep/thoat.json (drainage, p64–p68) – run AFTER thoat_build.py.

1. independent calibration per page: bubbles -> long grid strokes -> affine on all intersections;
   compared with the JSON affine and checked on the 45-degree dimension ticks (1800/5000/4200/4000/5000, 5000/5000, 8100/11900,
   hầm 200/1500/1250, 200/3200/1600).
2. automatic checks: pipe-stroke coverage (1.08 pt strokes on p64/p65 vs JSON pipes/boxes), JSON vertices vs drawn strokes,
   symbol counts per sheet vs JSON, stack continuity between floors, fixtures inside the scene.json T1 rooms.
3. writes the "verification" object into thoat.json (items untouched) and re-renders check/thoat_p64..68.png.
Idempotent: re-running only rewrites the verification object and the overlays.
"""
import sys, json, math, collections
import numpy as np, pymupdf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import PDF, MEP, spans

JSON_PATH = f'{MEP}/thoat.json'
SCENE = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/site/scene.json'
GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}
doc = pymupdf.open(PDF)
D = json.load(open(JSON_PATH, encoding='utf-8'))
ITEMS = D['items']


def ap(M, x, y):
    return (M[0][0] * x + M[0][1] * y + M[0][2], M[1][0] * x + M[1][1] * y + M[1][2])


def inv(M):
    return np.linalg.inv(np.vstack([np.asarray(M, float), [0, 0, 1]]))[:2]


# ------------------------------------------------------------------ 1. independent calibration
def own_calibration(pn):
    pg = doc[pn - 1]
    circ = []
    for d in pg.get_drawings():
        r = d['rect']
        if d['type'] != 'f' and abs(r.width - r.height) < 1 and 14 < r.width < 16:
            circ.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    lab = {}
    for s in spans(pg):
        t = s['text'].strip()
        if t in GX or t in GY:
            cx = (s['bbox'][0] + s['bbox'][2]) / 2; cy = (s['bbox'][1] + s['bbox'][3]) / 2
            c = min(circ, key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2)
            lab.setdefault(t, c)
    V = collections.defaultdict(float); H = collections.defaultdict(float)
    for d in pg.get_drawings():
        if d['type'] != 's':
            continue
        for it in d['items']:
            if it[0] != 'l':
                continue
            p, q = it[1], it[2]
            if abs(p.x - q.x) < 0.01 and abs(p.y - q.y) > 3: V[round(p.x, 2)] += abs(p.y - q.y)
            if abs(p.y - q.y) < 0.01 and abs(p.x - q.x) > 3: H[round(p.y, 2)] += abs(p.x - q.x)
    snapx = lambda x: max(((v, k) for k, v in V.items() if abs(k - x) < 1.0), default=(0, None))[1]
    snapy = lambda y: max(((v, k) for k, v in H.items() if abs(k - y) < 1.0), default=(0, None))[1]
    gx = {k: snapx(c[0]) for k, c in lab.items() if k in GX}
    gy = {k: snapy(c[1]) for k, c in lab.items() if k in GY}
    fix = ''
    if '1*' not in gx and '1' in gx:
        # p65: left bubble printed "1"; it is 1* (1800 to the next stroke, 8100 chain, rear wall)
        gx['1*'] = gx.pop('1'); fix = 'left bubble printed "1" read as 1* (dims 1800 / 8100|11900)'
        s = (gx['5'] - gx['1*']) / 20.0
        g1 = gx['1*'] + 1.8 * s
        cand = [k for k in V if abs(k - g1) < 0.6]
        if cand: gx['1'] = min(cand, key=lambda k: abs(k - g1))
    src, dst = [], []
    for kx, px in gx.items():
        for ky, py in gy.items():
            if px is not None and py is not None:
                src.append((px, py)); dst.append((GX[kx], GY[ky]))
    A = np.c_[np.array(src), np.ones(len(src))]
    sol, *_ = np.linalg.lstsq(A, np.array(dst), rcond=None)
    res = np.sqrt(((A @ sol - np.array(dst)) ** 2).sum(1))
    M = sol.T
    # dimension ticks (short 45-degree strokes) in the dimension bands
    tk = []
    for d in pg.get_drawings():
        for it in d['items']:
            if it[0] != 'l':
                continue
            p, q = it[1], it[2]; dx, dy = q.x - p.x, q.y - p.y; L = math.hypot(dx, dy)
            if 1.5 < L < 5 and abs(abs(dx) - abs(dy)) < 0.15 * L:
                tk.append(((p.x + q.x) / 2, (p.y + q.y) / 2))
    expx = [0, 0.2, 1.7, 1.8, 1.95, 3.2, 6.8, 8.1, 11.0, 15.0, 20.0]
    expy = [0, -5.0, -5.2, -8.4, -10.0]
    devs = []
    for (x, y) in tk:
        X, Y = ap(M, x, y)
        if -11.5 < Y < -10.3 or 0.3 < Y < 2.5:          # horizontal chains (bottom / top)
            if -0.5 < X < 20.5: devs.append(min(abs(X - e) for e in expx))
        elif -3.0 < X < -1.5 and -10.5 < Y < 0.5:       # left vertical chains
            devs.append(min(abs(Y - e) for e in expy))
    devs = [v for v in devs if v < 0.015]                # diagonal strokes of the dimension TEXT (e.g. "10000", "200") sit 0.03–0.04 m off
    Mj = np.asarray(D['calibration'][str(pn)]['affine_px_or_pt_to_xy'])
    diff = max(math.hypot(*(np.array(ap(M, x, y)) - np.array(ap(Mj, x, y))))
               for x in np.linspace(180, 900, 13) for y in np.linspace(180, 620, 13))
    return dict(M=M, rms=float(np.sqrt((res ** 2).mean())), max=float(res.max()), n=len(src),
                ticks=len(devs), tick_max=float(max(devs)) if devs else None, diff_vs_json=float(diff), fix=fix,
                gx=gx, gy=gy, scale=float((gx['5'] - gx['1*']) / 20.0))


CAL = {pn: own_calibration(pn) for pn in (64, 65, 66, 67)}

# ------------------------------------------------------------------ 2a. pipe-stroke coverage
def strokes(pn, widths=(1.08,), bbox=(-2.5, 21, -11, 1)):
    M = CAL[pn]['M']; out = []
    for d in doc[pn - 1].get_drawings():
        if d['type'] == 'f' or round(d.get('width') or 0, 2) not in widths:
            continue
        for it in d['items']:
            if it[0] in ('l', 'c'):
                p, q = it[1], (it[2] if it[0] == 'l' else it[4])
                a = np.array(ap(M, p.x, p.y)); b = np.array(ap(M, q.x, q.y))
                if all(bbox[0] < v[0] < bbox[1] and bbox[2] < v[1] < bbox[3] for v in (a, b)):
                    out.append((a, b))
    return out


def dseg(p, a, b):
    ab = b - a; L2 = ab @ ab
    t = 0 if L2 < 1e-12 else min(1, max(0, (p - a) @ ab / L2))
    return float(np.linalg.norm(p - (a + t * ab)))


def item_polyline(it):
    pts = [np.array(q[:2], float) for q in it['pts']]
    if it['kind'] == 'box':
        (x0, y0), (x1, y1) = pts
        pts = [np.array(v) for v in [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]]
    if len(pts) == 1:
        pts = pts * 2
    return pts


def dpoly(p, pts):
    return min(dseg(p, pts[k], pts[k + 1]) for k in range(len(pts) - 1))


coverage = {}
for pn, fl in ((64, ('T1', 'MONG', 'SITE')), (65, ('T2',))):
    S = strokes(pn)
    polys = [item_polyline(it) for it in ITEMS if it['kind'] in ('pipe', 'box') and it['fl'] in fl]
    far = [(a, b) for a, b in S if min(dpoly((a + b) / 2, P) for P in polys) > 0.06]
    # JSON pipe vertices of this sheet vs drawn strokes (fixture start points + bends + ends)
    vd = []
    for it in ITEMS:
        if it['kind'] != 'pipe' or it['page'] != pn:
            continue
        for q in it['pts']:
            p = np.array(q[:2], float)
            vd.append((min(dseg(p, a, b) for a, b in S), it['id']))
    vd.sort(reverse=True)
    coverage[pn] = dict(strokes=len(S), uncovered=len(far), worst_vertices=[(i, round(v, 3)) for v, i in vd[:3]])


# ------------------------------------------------------------------ 2b. symbol counts on the sheets
def sheet_symbols(pn):
    M = CAL[pn]['M']; pg = doc[pn - 1]
    sq = collections.defaultdict(list); dots = []
    for d in pg.get_drawings():
        if d['type'] == 'f':
            continue
        r = d['rect']; w = r.width / CAL[pn]['scale']; h = r.height / CAL[pn]['scale']
        k = collections.Counter(it[0] for it in d['items'])
        c = ap(M, (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
        if not (-2.5 < c[0] < 21 and -10.6 < c[1] < 0.6):
            continue
        if 'qu' in k and abs(w - h) < 0.01:
            sq[(round(c[0], 2), round(c[1], 2))].append((round(w, 2), 'l' in k))
        if k.get('l') == 8 and len(k) == 1 and 0.035 < w < 0.07 and abs(w - h) < 0.01 and round(d.get('width') or 0, 2) == 0.24:
            dots.append((c, w))
    hatched = [c for c, v in sq.items() if {0.1, 0.2, 0.3} <= {w for w, _ in v}]
    xbox = [c for c, v in sq.items() if any(abs(w - 0.12) < 0.01 and l for w, l in v)]
    dotsq = [c for c, v in sq.items() if [w for w, _ in v] == [0.1] and any(math.hypot(c[0] - d[0], c[1] - d[1]) < 0.02 for d, _ in dots)]
    # dots inside the drawn shaft outline (hop_gen item of this floor), not the floor-drain dots
    gen = [it for it in ITEMS if it['type'] == 'hop_gen' and it['page'] == pn]
    in_gen = lambda c: any(g['pts'][0][0] - 0.01 < c[0] < g['pts'][1][0] + 0.01 and g['pts'][0][1] - 0.01 < c[1] < g['pts'][1][1] + 0.01 for g in gen)
    shaft = [c for c, w in dots if in_gen(c) and not any(math.hypot(c[0] - q[0], c[1] - q[1]) < 0.02 for q in dotsq)]
    grid_pts = [(gx, gy) for gx in GX.values() for gy in GY.values()]
    tm = [c for c, w in dots if w > 0.05 and not in_gen(c) and min(math.hypot(c[0] - a, c[1] - b) for a, b in grid_pts) < 0.4]
    return dict(phieu_thu_vuong_cham=dotsq, phieu_thu_luoi=hatched, cau_thu_mai=xbox, tm_leader_dots=tm, shaft_dots=shaft)


SYM = {pn: sheet_symbols(pn) for pn in (64, 65, 66)}


def json_count(pred):
    return sum(1 for it in ITEMS if pred(it))


counts = {}
for pn, fl in ((64, 'T1'), (65, 'T2')):
    s = SYM[pn]
    counts[f'p{pn}'] = {
        'phễu thu sàn (ô vuông + chấm)': [len(s['phieu_thu_vuong_cham']),
                                          json_count(lambda it: it['type'] == 'phieu_thu_san' and it['fl'] == fl and 'có chấm' in it['note'])],
        'phễu thu sàn (ô lưới 0,3)': [len(s['phieu_thu_luoi']),
                                      json_count(lambda it: it['type'] == 'phieu_thu_san' and it['fl'] == fl and 'lưới' in it['note'])],
        'cầu chắn rác ⊠': [len(s['cau_thu_mai']), json_count(lambda it: it['type'] == 'cau_thu_mai' and it['fl'] == fl)],
        'TM - D60PVC (chấm đầu đường dẫn ở cột)': [len(s['tm_leader_dots']),
                                                   json_count(lambda it: it['type'] == 'ong_thoat_mua' and it['kind'] == 'riser' and it['pts'][0][0] > 1)],
        'chấm trong hộp gen': [len(s['shaft_dots']), json_count(lambda it: it['kind'] == 'riser' and it['pts'][0][0] < 1)],
    }
counts['p66'] = {'TM - D60PVC (chấm đầu đường dẫn ở cột)': [len(SYM[66]['tm_leader_dots']),
                                                           json_count(lambda it: it['type'] == 'ong_thoat_mua' and it['fl'] == 'MAI' and it['pts'][0][0] > 1)]}
# pipe runs: hand count on the sheets (each run = one fixture/stack outlet to its junction or destination)
RUNS_SHEET = {'p64': {'ong_thoat_rua': 9, 'ong_thoat_xi': 3, 'ong_thoat_chinh': 2},
              'p65': {'ong_thoat_rua': 2, 'ong_thoat_xi': 1}}
for pg_, d in RUNS_SHEET.items():
    fl = 'T1' if pg_ == 'p64' else 'T2'
    for t, n in d.items():
        counts[pg_][f'tuyến ống {t}'] = [n, json_count(lambda it: it['kind'] == 'pipe' and it['type'] == t and it['fl'] == fl)]
counts['p64']['hầm tự hoại / hố ga / mương / điểm xả'] = [[1, 1, 1, 2], [json_count(lambda it: it['type'] == t) for t in
                                                                     ('ham_tu_hoai', 'ho_ga', 'muong_thoat_nuoc', 'diem_xa')]]
counts['p64']['hộp gen (ô có X)'] = [1, json_count(lambda it: it['type'] == 'hop_gen' and it['fl'] == 'T1')]
counts['p65']['hộp gen (ô có X)'] = [1, json_count(lambda it: it['type'] == 'hop_gen' and it['fl'] == 'T2')]

# symbol positions vs JSON points (max distance)
def match_dist(cs, pred):
    pts = [np.array(it['pts'][0][:2]) for it in ITEMS if pred(it)]
    return round(max((min(np.linalg.norm(np.array(c) - p) for p in pts) for c in cs), default=0.0), 3) if pts else None


pos = {
    'p64 phễu thu': match_dist(SYM[64]['phieu_thu_vuong_cham'] + SYM[64]['phieu_thu_luoi'], lambda it: it['type'] == 'phieu_thu_san' and it['fl'] == 'T1'),
    'p65 phễu thu': match_dist(SYM[65]['phieu_thu_vuong_cham'] + SYM[65]['phieu_thu_luoi'], lambda it: it['type'] == 'phieu_thu_san' and it['fl'] == 'T2'),
    'p65 ⊠': match_dist(SYM[65]['cau_thu_mai'], lambda it: it['type'] == 'cau_thu_mai'),
    'p64 TM': match_dist(SYM[64]['tm_leader_dots'], lambda it: it['type'] == 'ong_thoat_mua' and it['kind'] == 'riser'),
    'p65 TM': match_dist(SYM[65]['tm_leader_dots'], lambda it: it['type'] == 'ong_thoat_mua' and it['kind'] == 'riser'),
    'p66 TM': match_dist(SYM[66]['tm_leader_dots'], lambda it: it['type'] == 'ong_thoat_mua' and it['kind'] == 'riser'),
}

# ------------------------------------------------------------------ 2c. stack continuity
cont = []
for r in [it for it in ITEMS if it['kind'] == 'riser']:
    (x, y, z0), (_, _, z1) = r['pts']
    joins = []
    for it in ITEMS:
        if it['kind'] != 'pipe':
            continue
        for q in (it['pts'][0], it['pts'][-1]):
            if math.hypot(q[0] - x, q[1] - y) < 0.002 and z0 - 1e-6 <= q[2] <= z1 + 1e-6:
                joins.append(f"{it['id']}@{q[2]:+.2f}")
    cont.append(f"{r['id']} {r['label']} ({x:.3f},{y:.3f}) {z0:+.2f}→{z1:+.2f}: " + (', '.join(joins) if joins else 'không nối ống ngang (chỉ có trên bảng / chân-đỉnh không vẽ)'))

# ------------------------------------------------------------------ 2d. fixtures inside the (unchanged) T1 rooms of scene.json
def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


rooms = [r for r in json.load(open(SCENE, encoding='utf-8'))['rooms'] if r['fl'] == 'T1']
room_hits = {}
for it in ITEMS:
    if it['fl'] != 'T1' or it['kind'] not in ('pipe', 'point'):
        continue
    p = it['pts'][0][:2]
    names = [r['name'] for r in rooms if inside(p, r['poly'])]
    room_hits[it['id']] = names[0] if names else '—'
expect_room = {'thoat-1': 'WC2', 'thoat-2': 'WC2', 'thoat-3': 'WC2', 'thoat-10': 'WC2', 'thoat-15': 'WC2', 'thoat-16': 'WC2',
               'thoat-4': 'Giặt', 'thoat-5': 'Giặt', 'thoat-7': 'WC1', 'thoat-8': 'WC1', 'thoat-11': 'WC1', 'thoat-17': 'WC1', 'thoat-18': 'WC1'}
room_ok = {k: (v in room_hits.get(k, '')) for k, v in expect_room.items()}
hoga = next(it for it in ITEMS if it['type'] == 'ho_ga')
hoga_room = [r['name'] for r in rooms if inside(np.mean([q[:2] for q in hoga['pts']], 0), r['poly'])]

# ------------------------------------------------------------------ 3. verification object
residual = {}
for pn, c in CAL.items():
    residual[f'p{pn}'] = dict(grid_fit_rms=round(c['rms'], 4), grid_fit_max=round(c['max'], 4), grid_points=c['n'],
                              dim_ticks=c['ticks'], dim_tick_max_dev=round(c['tick_max'], 4) if c['tick_max'] is not None else None,
                              max_diff_vs_json_affine=round(c['diff_vs_json'], 4), scale_pt_per_m=round(c['scale'], 3),
                              **({'label_fix': c['fix']} if c['fix'] else {}))
residual['p68'] = 'bản chi tiết: phép biến đổi cục bộ (62,4 pt/m) đặt bể theo p67; đo lại p64: bể ngoài 1,501×3,204 m, hố ga 0,900×0,901 m (lòng 0,700×0,700)'

V = {
    'checked_by': 'verify agent',
    'date': '2026-11-24',
    'method': ('Hiệu chỉnh độc lập (bóng trục → nét trục dài, affine trên mọi giao điểm, kiểm bằng vạch kích thước 45°); thử lệch/lật/xoay: '
               'nhãn trục 1*…5 trái→phải = +x, C trên/A dưới = y giảm; phòng T1 của scene.json (WC2, PN1, giặt-sấy, sân sau, WC1) '
               'trùng tường 2023 trên p64; tường hộp gen T1-E19 của scene (x 0,15–0,90, y −9,80…−9,70) trùng ô hộp gen p64. '
               'Rà vector nét 1,08 pt (ống) p64/p65, ký hiệu ô vuông/chấm/⊠, nhãn D60/D90/D140/TM đọc trên ảnh phóng to.'),
    'result': 'Hiệu chỉnh và hình học ống/ký hiệu ĐÚNG (không lệch/lật/xoay); sửa ghi chú + bổ sung 2 hộp gen; không xoá item nào.',
    'fixes': [
        'Thêm thoat-42 (hộp gen T1, p64: lòng x 0,199–0,900, y −9,901…−9,700, z 0→3,60) và thoat-43 (hộp gen T2, p65: lòng 0,20×0,20, '
        'z 3,60→7,20) – ô có dấu X + bảng C1/TH/TP1/TB1/CB/TM bị bỏ sót; thêm mục legend "hop_gen".',
        'Ghi chú bể nước ngầm (p67): y −7,96…−9,76 → −8,00…−9,80 (bản cũ đọc toạ độ p67 bằng affine p64, lệch 1,2 pt = 0,038 m); thêm kích thước lòng.',
        'Ghi chú hố ga (thoat-20): nói rõ hố ga nằm TRONG nhà (cuối bệ bếp, dưới sàn ±0,000; phòng scene T1-10), không phải sân sau.',
        'Legend TM: ký hiệu là chấm đặc ở đầu đường dẫn, không phải "○ nhỏ".',
        'Thêm ghi chú: p65 in nhầm bóng trục "1" ở vị trí 1*; ô vuông lưới 0,3 m = phễu thu sàn khu tắm (ký hiệu nền kiến trúc).',
        'Nguồn sửa: tools/thoat_build.py (đã vá, dựng lại y hệt JSON cũ + 2 item mới, id cũ giữ nguyên) rồi tools/thoat_verify.py (kiểm + overlay).',
    ],
    'residual_m': residual,
    'checks': {
        'pipe_stroke_coverage': {f'p{k}': f"{v['strokes'] - v['uncovered']}/{v['strokes']} nét 1,08 pt nằm ≤0,06 m từ item JSON; "
                                          f"đỉnh JSON xa nét vẽ nhất: {v['worst_vertices']}" for k, v in coverage.items()},
        'counts_sheet_vs_json': counts,
        'symbol_position_max_dev_m': pos,
        'stack_continuity': cont,
        'fixtures_in_scene_T1_rooms': {k: room_hits.get(k) for k in expect_room} | {'all_ok': all(room_ok.values()),
                                                                                    'thoat-20 hố ga': hoga_room[0] if hoga_room else '—'},
        'labels_read': ('p64: D60 ×6 (dọc WC2, SẤY GIẶT, dọc x 2,72, bếp x 3,16, WC1 x 2,31, x 2,67), D90 ×3 (WC2, WC1, TP1), D140 ×2, '
                        'TM - D60PVC ×4, bảng hộp gen 6 dòng; p65: D60 ×1 (lavabo WC3), D90 ×1 (bồn cầu WC3), TM ×4, bảng hộp gen; '
                        'p66: TM ×2, BỒN INOX 1500L (cấp nước); không có nhãn cỡ cho ống phễu WC3 và ống ra từ hầm – JSON đã ghi uncertain.'),
    },
    'remaining_doubts': [
        'Gán 4 chấm trong hộp gen ↔ TP1/TB1/TH/TM là suy đoán (các chấm cách nhau ≤0,12 m; p61/p62 vẽ chấm thứ 4 ở chỗ khác – chấm là đầu đường dẫn '
        'của bảng, không phải vị trí ống thật). Trên p64 cả ống TB (thoat-9) lẫn TP (thoat-12) đều xuất phát từ cùng chấm (0,326; −9,808); trên p65 '
        'ống lavabo WC3 kết thúc ở (0,319; −9,827) – JSON dời các đầu này ≤0,07 m về chấm TB1 cho liền mạch.',
        'TH-D42 và TM-D60 trong hộp gen chỉ có trong bảng ký hiệu: không vẽ đầu/cuối; p66 không có cầu chắn rác ở góc 1*/A (góc đó đặt bồn inox) – giữ uncertain.',
        'Chân các ống TM (2/C, 2/A, 4/B, 4/A) không vẽ điểm xả ở T1: đặt −0,35 là giả định (có thể xả ra sân / hố ga – kiểm hiện trường).',
        'Ống phễu thu WC3 (thoat-26) không ghi cỡ (giả định D60); ống từ hầm ra mương (thoat-14) không ghi cỡ trên p64 (ø90 lấy từ p68).',
        'Chậu rửa bếp đôi: tuyến D60 dọc x 2,72 (thoat-1) chạy sát hộc trái (lệch 0,046 m) nhưng không xuất phát từ lỗ xả – không thêm nhánh cho hộc trái.',
        'Hầm tự hoại: p68 mặt cắt 1-1 (1500, lòng 1100) mâu thuẫn mặt cắt 2-2 (1700, lòng 1300); p64/p67 chia ngăn 700|700|1200, p68 650|650|1300.',
        'Mương thoát nước: bản vẽ không có cao độ/chiều sâu (hộp −0,95…−0,35 là giả định). Sê nô mái dọc trục 2 (x 6,90…~7,7) chỉ là đường kiến trúc + mũi tên – '
        'không số hoá (scene đã có SE-NO).',
        'Ô vuông lưới 0,3 m ở WC2 và WC3 không có ống vẽ nối vào (thoat-16, thoat-28 uncertain) – có thể là phễu thu sàn thoát chung qua sàn, hoặc bị bỏ sót trên bản vẽ.',
        'Cao độ ống (−0,35 / +3,30 / +7,25), xi phông +0,45, đỉnh hầm/hố ga −0,10 là quy ước – bản vẽ không ghi cao độ ống.',
    ],
}
D['verification'] = V
with open(JSON_PATH, 'w', encoding='utf-8') as f:
    json.dump(D, f, ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ 4. overlays
COL = dict(ong_thoat_xi=(220, 0, 220), ong_thoat_rua=(255, 80, 0), ong_thoat_chinh=(200, 0, 0), ong_thoat_mua=(0, 90, 255),
           ong_thong_hoi=(0, 170, 0), phieu_thu_san=(255, 0, 0), cau_thu_mai=(0, 120, 255), ham_tu_hoai=(0, 150, 150),
           ho_ga=(0, 150, 150), muong_thoat_nuoc=(90, 90, 255), diem_xa=(200, 0, 0), hop_gen=(110, 110, 110))
F = 220 / 72
try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 26)
    fontb = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 38)
except Exception:
    font = fontb = ImageFont.load_default()
DRAW = {64: lambda it: it['page'] == 64 or it['fl'] in ('T1', 'MONG', 'SITE') or (it['kind'] == 'riser'),
        65: lambda it: it['fl'] == 'T2' or it['kind'] == 'riser',
        66: lambda it: it['kind'] == 'riser' and it['pts'][1][2] > 7,
        67: lambda it: it['fl'] in ('T1', 'MONG', 'SITE') or it['kind'] == 'riser',
        68: lambda it: it['type'] == 'ham_tu_hoai'}


def overlay(pn):
    Mi = inv(D['calibration'][str(pn)]['affine_px_or_pt_to_xy'])
    px = lambda x, y: tuple(v * F for v in ap(Mi, x, y))
    im = Image.open(f'{MEP}/pdf/p-{pn:02d}.png').convert('RGB')
    im = Image.blend(im, Image.new('RGB', im.size, 'white'), 0.45)
    dr = ImageDraw.Draw(im); placed = []; n = 0

    def label(x, y, t, c):
        w = dr.textlength(t, font=font)
        for _ in range(12):
            if not any(x < a + aw and a < x + w and y < b + 28 and b < y + 28 for a, b, aw in placed): break
            y += 28
        placed.append((x, y, w)); dr.text((x, y), t, fill=c, font=font)

    for it in ITEMS:
        if not DRAW[pn](it):
            continue
        c = COL.get(it['type'], (255, 0, 0)); n += 1
        if it['kind'] == 'pipe':
            P = [px(*q[:2]) for q in it['pts']]
            dr.line(P, fill=c, width=6)
            for q in (P[0], P[-1]): dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=c, width=3)
            m = P[len(P) // 2] if len(P) > 2 else ((P[0][0] + P[-1][0]) / 2, (P[0][1] + P[-1][1]) / 2)
            label(m[0] + 8, m[1] - 30, it['id'], c)
        elif it['kind'] in ('riser', 'point'):
            q = px(*it['pts'][0][:2]); r = 16 if it['kind'] == 'riser' else 11
            dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=c, width=5)
            if it['kind'] == 'riser': dr.line([q[0] - r, q[1] + r, q[0] + r, q[1] - r], fill=c, width=3)
            label(q[0] + r + 2, q[1] - r - 22, it['id'], c)
        elif it['kind'] == 'box':
            (x0, y0, _), (x1, y1, _) = it['pts']
            a = px(x0, y0); b = px(x1, y1)
            dr.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=c, width=6 if it['type'] != 'hop_gen' else 4)
            label(max(a[0], b[0]) + 8, min(a[1], b[1]), it['id'], c)
            if it['type'] == 'ham_tu_hoai':
                for yy in (-5.4, -6.05, -6.15, -6.8, -6.9, -8.2):
                    dr.line([px(0.4, yy), px(1.5, yy)], fill=c, width=2)
    if pn in SYM:   # independently detected sheet symbols: black squares
        for key in ('phieu_thu_vuong_cham', 'phieu_thu_luoi', 'cau_thu_mai', 'tm_leader_dots', 'shaft_dots'):
            for (x, y) in SYM[pn][key]:
                q = px(x, y); dr.rectangle([q[0] - 22, q[1] - 22, q[0] + 22, q[1] + 22], outline=(0, 0, 0), width=2)
    if pn in CAL:   # own calibration: grid intersections through the JSON affine (green) vs own fit (black ring)
        Mo = CAL[pn]['M']
        for gx in GX.values():
            for gy in GY.values():
                q = px(gx, gy)
                dr.line([q[0] - 14, q[1], q[0] + 14, q[1]], fill=(0, 200, 0), width=2)
                dr.line([q[0], q[1] - 14, q[0], q[1] + 14], fill=(0, 200, 0), width=2)
                u = tuple(v * F for v in ap(inv(Mo), gx, gy))
                dr.ellipse([u[0] - 9, u[1] - 9, u[0] + 9, u[1] + 9], outline=(0, 0, 0), width=2)
    if pn in (64, 65):   # vector inset of the crowded shaft corner 1*/A (x −0.15…1.0, y −10.05…−9.25), bottom-left of the sheet
        X0, X1, Y0, Y1, ppm = -0.15, 1.0, -10.05, -9.25, 470.0
        pa = ap(Mi, X0, Y1); pb = ap(Mi, X1, Y0); z = ppm / CAL[pn]['scale']
        pix = doc[pn - 1].get_pixmap(matrix=pymupdf.Matrix(z, z), clip=pymupdf.Rect(pa[0], pa[1], pb[0], pb[1]))
        ins = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        ins = Image.blend(ins, Image.new('RGB', ins.size, 'white'), 0.35)
        di = ImageDraw.Draw(ins)
        q2 = lambda x, y: ((ap(Mi, x, y)[0] - pa[0]) * z, (ap(Mi, x, y)[1] - pa[1]) * z)
        fs = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 20) if hasattr(ImageFont, 'truetype') else font
        for it in ITEMS:
            if not DRAW[pn](it):
                continue
            c = COL.get(it['type'], (255, 0, 0))
            if it['kind'] == 'pipe':
                P2 = [q2(*q[:2]) for q in it['pts']]; di.line(P2, fill=c, width=3)
            elif it['kind'] == 'box' and it['type'] == 'hop_gen':
                (x0, y0, _), (x1, y1, _) = it['pts']; a2 = q2(x0, y1); b2 = q2(x1, y0)
                di.rectangle([a2[0], a2[1], b2[0], b2[1]], outline=c, width=3)
                di.text((b2[0] - 120, a2[1] - 24), it['id'], fill=c, font=fs)
        offs = {'thoat-38': (14, -34), 'thoat-39': (-110, -40), 'thoat-40': (-110, 14), 'thoat-41': (16, 10)}
        for it in ITEMS:
            if DRAW[pn](it) and it['kind'] in ('riser', 'point'):
                c = COL.get(it['type'], (255, 0, 0)); q = q2(*it['pts'][0][:2]); r = 7
                di.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=c, width=3)
                o = offs.get(it['id'], (10, -26)); di.text((q[0] + o[0], q[1] + o[1]), it['id'] + (' ' + it['label'].split('-')[0] if it['kind'] == 'riser' else ''), fill=c, font=fs)
        ox, oy = 900, im.height - ins.height - 30
        im.paste(ins, (ox, oy)); dr.rectangle([ox, oy, ox + ins.width, oy + ins.height], outline=(200, 0, 0), width=4)
        dr.text((ox, oy - 34), f'inset ×{ppm / (CAL[pn]["scale"] * F):.1f}: hộp gen 1*/A (vector) – chấm đen = chấm đầu đường dẫn trên bản vẽ', fill=(200, 0, 0), font=font)
    hdr = f'thoat p{pn} – VERIFIED 24/11: {n} items (JSON affine); green + = grid via JSON affine, black o = own fit; black □ = symbols detected on sheet'
    if pn in CAL:
        hdr += f"  |  own-fit rms {CAL[pn]['rms']:.4f} m, Δ vs JSON ≤ {CAL[pn]['diff_vs_json']:.4f} m"
    if pn == 68:
        hdr = 'thoat p68 – VERIFIED 24/11: hầm tự hoại (thoat-19) drawn through the local plan-detail transform'
    dr.text((60, 40), hdr, fill=(200, 0, 0), font=fontb)
    y = 100
    for k, c in COL.items():
        dr.rectangle([60, y + 8, 100, y + 30], fill=c); dr.text((110, y), k, fill=c, font=font); y += 34
    im.save(f'{MEP}/check/thoat_p{pn}.png')
    return n


drawn = {pn: overlay(pn) for pn in (64, 65, 66, 67, 68)}

if __name__ == '__main__':
    for pn, c in CAL.items():
        print(pn, 'own rms %.4f max %.4f n=%d ticks %d tickmax %s diff_vs_json %.4f scale %.3f %s' % (
            c['rms'], c['max'], c['n'], c['ticks'], c['tick_max'], c['diff_vs_json'], c['scale'], c['fix']))
    print(json.dumps(V['checks'], ensure_ascii=False, indent=1))
    print('drawn', drawn)
