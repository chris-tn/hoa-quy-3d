#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ve_alc_T1_T2.py – BẢN VẼ VỊ TRÍ LẮP TƯỜNG ALC – TẦNG 1 & 2 (30/11/2026 – BẢN 3)
Bản 3 (chủ nhà 30/11 13:09Z "T2-W05-D ko xây"): T2-W05d KHÔNG XÂY (nét đứt đỏ).

Bản 2 (chủ nhà 30/11 12:35Z): T1-N06 XÂY BỊT; T1-N04 KHÔNG XÂY; T2-W05c-B = tường cũ có sẵn (không ghi chú);
xây kín tới mặt tường/cột cũ (chiều dài mặt–mặt, dữ liệu từ alc_walls_3011_ban2.py); chữ ghi chú ≥ 1,8 mm;
làm tròn nửa lên; DXF mm thật (×50) trong dxf_T1_T2/mm_thuc/. Bản 1 lưu ở v1/.
Chạy:  python3 alc_walls_3011_ban2.py && python3 ve_alc_T1_T2.py

Chủ nhà 30/11: mặt bằng + mặt đứng vị trí thi công ALC, kích thước cụ thể; ALC tới trần (kết cấu);
KHÔNG vẽ lỗ ống (1 ghi chú chung); KHÔNG chia tấm / đếm tấm; chỉ tầng 1 & 2.

Nguồn (chỉ đọc):
  alc_walls_3011.json   – dữ liệu tường đã đối chiếu mô hình (alc_walls_3011.py)
  ../../web3d/site/scene.json – tường/cột/cửa/phòng hiện hữu để vẽ nền mặt bằng
Ra:
  ALC_thi_cong_T1_T2_3011.pdf, png_T1_T2/<tờ>.png (200 dpi), dxf_T1_T2/<tờ>.dxf (đơn vị = mm giấy A3),
  dxf_T1_T2/mm_thuc/<tờ>_mm.dxf (×50 = mm thật; mặt bằng: gốc toạ độ = trục 1* / trục C)
"""
import sys
import json
import math
import re
from pathlib import Path

sys.dont_write_bytecode = True                     # không ghi __pycache__ ra ngoài thư mục này
HERE = Path(__file__).resolve().parent
BV = HERE.parent                                   # ban_ve_2d
WORK = BV.parent                                   # 3d/work
sys.path.insert(0, str(BV))
import cad2d as C                                  # noqa: E402  (chỉ import, không sửa)

import matplotlib                                  # noqa: E402
matplotlib.use('Agg')
matplotlib.rcParams['pdf.fonttype'] = 42
import matplotlib.pyplot as plt                    # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages   # noqa: E402
from shapely.geometry import box, Polygon          # noqa: E402
from shapely.ops import unary_union                # noqa: E402

DATA = json.load(open(HERE / 'alc_walls_3011.json', encoding='utf-8'))
SCENE = json.load(open(WORK / 'web3d' / 'site' / 'scene.json', encoding='utf-8'))
OUT_PDF = HERE / 'ALC_thi_cong_T1_T2_3011.pdf'
OUT_PNG = HERE / 'png_T1_T2'
OUT_DXF = HERE / 'dxf_T1_T2'
DPI = 200
DATE = '30/11/2026 – bản 7'
FLOORS = ('T1', 'T2')
FZ = {'T1': 0.0, 'T2': 3.6}
WALLS = [w for w in DATA['walls'] if w['floor'] in FLOORS]
WMAP = {w['id']: w for w in WALLS}
EXCL = [e for e in DATA['excluded'] if e['floor'] in FLOORS]
assert DATA['meta'].get('patch_ban2'), 'chạy alc_walls_3011_ban2.py trước'
SUM = DATA['summary']
TN = 1.8                                           # cỡ chữ ghi chú / tên phòng / ĐẦU–CUỐI (mm giấy A3)
GX = {g['name']: g['x'] for g in DATA['grid']['x']}
GY = {g['name']: g['y'] for g in DATA['grid']['y']}
K = 20.0                                           # mm giấy / m ở 1:50

# lớp DXF riêng (thêm vào bảng lớp của cad2d lúc chạy – không sửa file cad2d.py)
C.LAYERS.update({
    'ALC-MOI': (30, 'Tường ALC xây mới – khu vực lắp'),
    'ALC-BIT': (94, 'Tường ALC xây bịt ô cũ'),
    'KHONG-XAY': (1, 'Không xây (chủ nhà 27/11, 30/11)'),
    'KT-NEN': (8, 'Nền: tường/cột/cửa hiện hữu'),
    'PHONG': (8, 'Tên phòng'),
})

# --------------------------------------------------------------------------- định dạng
def mm(v):
    """mm làm tròn nửa lên (−4,975 → −4 975; 0,0125 → 13)"""
    return int(math.floor(v * 1000.0 + 0.5 + 1e-7))


def mmd(pts):
    """chuỗi kích thước: làm tròn từng mốc tới mm rồi trừ → các đoạn cộng đúng tổng"""
    q = [mm(p) for p in pts]
    return [q[i + 1] - q[i] for i in range(len(q) - 1)]


def n_sp(n):
    s = f'{abs(int(n)):,}'.replace(',', ' ')
    return ('−' if n < 0 else '') + s


def m2(a, nd=2):
    return f'{a:.{nd}f}'.replace('.', ',')


def lvl(z):
    if abs(z) < 5e-4:
        return '±0,000'
    return ('+' if z > 0 else '−') + f'{abs(z):.3f}'.replace('.', ',')


def wrap(s, width, h):
    out = []
    for part in str(s).split('\n'):
        out += C._wrap(part, width, h)
    return out


# --------------------------------------------------------------------------- kiểu tô
STY = {
    'ALC': dict(fill='#fde3c8', lines=[(45, 0.9)], lc='#e07b26', ec='#b5530f', elw=0.45,
                layer='ALC-MOI'),
    'BIT': dict(fill='#d7eed5', lines=[(45, 0.9), (135, 0.9)], lc='#2e7d32', ec='#1e5e23', elw=0.45,
                layer='ALC-BIT'),
    'ALC_E': dict(fill='#fff1e3', lines=[(45, 1.8)], lc='#f0a868', ec='#b5530f', elw=0.45,
                  layer='ALC-MOI'),
    'BIT_E': dict(fill='#eaf6e8', lines=[(45, 1.8), (135, 1.8)], lc='#7cbf80', ec='#1e5e23', elw=0.45,
                  layer='ALC-BIT'),
    'GACH': dict(fill='#cdcdcd', ec='#4a4a4a', elw=0.3, layer='KT-NEN'),
    'GACH_E': dict(fill='#e4e4e4', lines=[(45, 1.2)], lc='#9a9a9a', ec='#6a6a6a', elw=0.2, layer='KT-NEN'),
    'KINH': dict(fill='#d6eaf8', ec='#2874a6', elw=0.2, layer='KT-CUA'),
    'GEN': dict(fill='#ececf4', lines=[(135, 1.0)], lc='#9a9ab0', ec='#6a6a80', elw=0.2, layer='KT-NEN'),
    'COT': dict(fill='#6f6f6f', ec='#202020', elw=0.3, layer='KC-BTCT'),
    'BTCT_E': dict(fill='#c4c4c4', lines=[(45, 1.0)], lc='#5a5a5a', ec='#3a3a3a', elw=0.25,
                   layer='KC-BTCT'),
}
RED = '#c00000'


def paint(sh, g, style, ls='-'):
    st = STY[style]
    for p in C.iter_polys(g):
        if p.area < 1e-4:
            continue
        if st.get('fill'):
            sh.fill(p, st['fill'], layer=st['layer'], z=1)
        for ang, sp in st.get('lines', []):
            sh.glines(C.hatch_lines(p, ang, sp), layer=st['layer'], lw=0.08, color=st['lc'], z=2)
        if st.get('ec'):
            sh.glines(p, layer=st['layer'], lw=st['elw'], color=st['ec'], ls=ls, z=3)


# --------------------------------------------------------------------------- khung tên
TB0 = 340.0
TITLE_PROJ = 'NHÀ HÒA QUÝ – BẢN VẼ VỊ TRÍ LẮP TƯỜNG ALC – TẦNG 1 & 2'


def frame(sh, notes=None):
    L = 'KHUNG'
    sh.rectp(5, 5, 415, 292, layer=L, lw=0.18)
    sh.rectp(20, 10, 410, 287, layer=L, lw=0.6)
    x0, x1 = TB0, 410.0
    xm = (x0 + x1) / 2
    sh.line(x0, 10, x0, 287, layer=L, lw=0.5)
    sh.text(x0 + 2, 283.4, 'CÔNG TRÌNH', h=1.35, color='#505050', layer=L)
    sh.text(xm, 277.6, 'NHÀ HÒA QUÝ –', h=3.0, ha='center', bold=True, layer=L)
    sh.text(xm, 272.6, 'BẢN VẼ VỊ TRÍ LẮP TƯỜNG ALC', h=2.3, ha='center', bold=True, layer=L)
    sh.text(xm, 268.4, '– TẦNG 1 & 2', h=2.3, ha='center', bold=True, layer=L)
    sh.text(xm, 264.2, 'Lô 113-114 B2-135, KĐT Hòa Quý', h=1.45, ha='center', layer=L)
    sh.text(xm, 261.4, 'P. Hòa Quý, Q. Ngũ Hành Sơn, TP. Đà Nẵng', h=1.45, ha='center', layer=L)
    sh.line(x0, 258.5, x1, 258.5, layer=L, lw=0.35)
    # dấu sơ bộ
    sh.rectp(x0 + 2, 244.5, x1 - 2, 256.8, layer=L, lw=0.6, color=RED)
    sh.text(xm, 251.6, 'Sơ bộ – đo lại tại chỗ', h=2.6, ha='center', bold=True, color=RED, layer=L)
    sh.text(xm, 247.0, 'trước khi lắp', h=2.6, ha='center', bold=True, color=RED, layer=L)
    sh.line(x0, 242.5, x1, 242.5, layer=L, lw=0.35)
    if notes:
        notes(sh, x0 + 2.0, 238.6)
    # ghi chú DXF (mọi tờ)
    sh.line(x0, 83.0, x1, 83.0, layer=L, lw=0.18)
    sh.text(x0 + 2, 79.4, 'DXF = mm giấy A3, tỉ lệ 1:50 –', h=TN, layer=L, bold=True)
    sh.text(x0 + 2, 76.4, 'đo trong CAD nhân 50.', h=TN, layer=L, bold=True)
    sh.text(x0 + 2, 72.6, 'DXF mm thật (×50): dxf_T1_T2/mm_thuc/', h=TN, layer=L)
    sh.line(x0, 70, x1, 70, layer=L, lw=0.35)
    sh.text(x0 + 2, 66.6, 'TÊN BẢN VẼ', h=1.35, color='#505050', layer=L)
    tl = wrap(sh.title, 52, 2.4)
    yy = 61.6 if len(tl) <= 2 else 62.6
    for s in tl[:4]:
        sh.text(xm, yy, s, h=2.4 if len(tl) <= 3 else 2.1, ha='center', bold=True, layer=L)
        yy -= 3.7
    if sh.subtitle:
        sl = wrap(sh.subtitle, 58, 1.35)[:2]
        for k, q in enumerate(sl):
            sh.text(xm, 48.4 + (len(sl) - 1 - k) * 2.3, q, h=1.35, ha='center', color='#303030', layer=L)
    sh.line(x0, 46, x1, 46, layer=L, lw=0.35)
    sh.line(xm, 10, xm, 46, layer=L, lw=0.18)
    sh.line(x0, 33, x1, 33, layer=L, lw=0.18)
    sh.text(x0 + 2, 42.6, 'TỈ LỆ', h=1.35, color='#505050', layer=L)
    sh.text((x0 + xm) / 2, 36.0, sh.scale, h=2.4, ha='center', layer=L)
    sh.text(xm + 2, 42.6, 'NGÀY', h=1.35, color='#505050', layer=L)
    sh.text((xm + x1) / 2, 36.0, DATE, h=2.0, ha='center', layer=L)
    sh.text(x0 + 2, 29.6, 'SỐ HIỆU TỜ', h=1.35, color='#505050', layer=L)
    sh.text((x0 + xm) / 2, 17.0, sh.num, h=5.2, ha='center', bold=True, layer=L)
    sh.text(xm + 2, 29.6, 'TỜ', h=1.35, color='#505050', layer=L)
    sh.text((xm + x1) / 2, 17.0, f'{sh.idx}/{sh.total}', h=4.2, ha='center', layer=L)
    sh.text(22, 6.6, 'Nguồn: alc_walls_3011.json (mô hình 3D scene.json) + alc_walls_3011_ban2.py (chủ nhà 30/11 '
            '12:35Z, xây kín) – ve_alc_T1_T2.py. Kích thước mm, cao độ m (±0,000 = sàn hoàn thiện T1). '
            'Không chia tấm, không vẽ lỗ ống.',
            h=1.3, color='#606060', layer=L)
    sh.text(408, 6.6, TITLE_PROJ + ' · ' + DATE, h=1.3, ha='right', color='#606060', layer=L)


def text_block(sh, x, y, blocks, h=1.5, width=66.0, lead=1.62, color='k'):
    """blocks: chuỗi; '##' đầu = tiêu đề đậm; '•' = gạch đầu dòng"""
    for b in blocks:
        bold = b.startswith('##')
        s = b[2:].strip() if bold else b
        ind = 2.2 if s.startswith('•') else 0.0
        ls = wrap(s, width - ind, h)
        for i, t in enumerate(ls):
            sh.text(x + (ind if i else 0.0), y, t, h=h, bold=bold, color=color)
            y -= h * lead
        y -= 0.6 if bold else 0.35
    return y


def notes_fn(blocks, h=TN):
    def f(sh, x, y):
        yy = text_block(sh, x, y, blocks, h=h, width=66.0, lead=1.5)
        assert yy > 83.0, f'ghi chú tràn khung tên tờ {sh.num}: y = {yy:.1f}'
    return f


def table(sh, x0, y0, cw, rows, h=1.5, rh=4.0, align=None, bold_rows=(0,), fills=None, layer='TEXT'):
    W = sum(cw)
    n = len(rows)
    if fills:
        for i, c in fills.items():
            sh.fill(box(x0, y0 - (i + 1) * rh, x0 + W, y0 - i * rh), c, layer='HATCH', z=0.5)
    sh.rectp(x0, y0 - n * rh, x0 + W, y0, layer=layer, lw=0.3)
    for i in range(1, n):
        sh.line(x0, y0 - i * rh, x0 + W, y0 - i * rh, layer=layer, lw=0.25 if i == 1 else 0.08)
    xx = x0
    for c in cw[:-1]:
        xx += c
        sh.line(xx, y0, xx, y0 - n * rh, layer=layer, lw=0.08)
    for i, r in enumerate(rows):
        xx = x0
        for j, s in enumerate(r):
            a = (align[j] if align else 'left')
            yb = y0 - (i + 1) * rh + rh * 0.3
            bold = i in bold_rows
            if a == 'right':
                sh.text(xx + cw[j] - 0.8, yb, s, h=h, ha='right', bold=bold, layer=layer)
            elif a == 'center':
                sh.text(xx + cw[j] / 2, yb, s, h=h, ha='center', bold=bold, layer=layer)
            else:
                sh.text(xx + 0.8, yb, s, h=h, bold=bold, layer=layer)
            xx += cw[j]
    return y0 - n * rh


# --------------------------------------------------------------------------- tiện ích dữ liệu tường
def is_bit(w):
    return 'bịt' in w['status']


def s0_of(w):
    return w['start'][0] if w['axis'] == 'x' else w['start'][1]


def eff_range(w):
    """đoạn ALC thực dọc tường (trừ cột BTCT ở đầu/cuối) – toạ độ dọc (m)"""
    a, b = 0.0, w['length']
    for c in w['columns_in_wall']:
        if c['d0'] <= 1e-3:
            a = max(a, c['d1'])
        elif c['d1'] >= w['length'] - 1e-3:
            b = min(b, c['d0'])
    s0 = s0_of(w)
    return s0 + a, s0 + b


def axis_coord(name):
    return GX[name] if name in GX else GY[name]


def wall_poly(w, t=None):
    t = w['thickness'] if t is None else t
    if w['axis'] == 'x':
        y = w['start'][1]
        return box(min(w['start'][0], w['end'][0]), y - t / 2, max(w['start'][0], w['end'][0]), y + t / 2)
    x = w['start'][0]
    return box(x - t / 2, min(w['start'][1], w['end'][1]), x + t / 2, max(w['start'][1], w['end'][1]))


def seg_box(w, a, b, t=None):
    """hộp mặt bằng cho đoạn dọc a..b (toạ độ dọc)"""
    t = w['thickness'] if t is None else t
    if w['axis'] == 'x':
        y = w['start'][1]
        return box(a, y - t / 2, b, y + t / 2)
    x = w['start'][0]
    return box(x - t / 2, a, x + t / 2, b)


def short_src(s):
    if s is None:
        return ''
    t = s
    rep = [('mặt dưới sàn S-T2-KHOI', 'mặt dưới sàn T2'), ('mặt dưới sàn S-MAI-CU', 'mặt dưới sàn mái cũ'),
           ('đáy dầm BTCT ', 'đáy dầm '), ('đáy sê nô BTCT SE-NO', 'đáy sê nô'),
           ('mặt dưới sàn F-T2-LT', 'mặt dưới sàn T2')]
    for a, b in rep:
        t = t.replace(a, b)
    if t.startswith('đỉnh ô cũ'):
        t = 'đáy lanh tô cũ'
    if t.startswith('bệ ô cũ'):
        t = 'bệ ô cũ'
    if t.startswith('đỉnh tường ranh cũ'):
        t = 'đỉnh tường cũ (GIẢ ĐỊNH)'
    if t.startswith('mặt sàn T'):
        t = 'sàn ' + t.split()[2]
    return t


def room_side(w, side):
    out = []
    for f in w['faces'].get(side, []):
        if f.get('room'):
            lab = f['label']
            if lab not in out:
                out.append(lab)
    return out


def view_side(w):
    """phía nhìn mặt đứng sao cho chiều dọc tường tăng sang phải"""
    return '-' if w['axis'] == 'x' else '+'


MATX = {'alc_new': 'ALC', 'existing_brick': 'cũ', 'glass': 'kính'}


def jshort(j):
    """mối nối rút gọn – bỏ chi tiết khe mô hình (đã xây kín / chèn kín: ghi chú chung)"""
    t = j['type']
    o = j['with']
    mat = MATX.get(j.get('mat') or '', '')
    if t.startswith('trùng tuyến') or 'chồng theo phương đứng' in t or 'nằm trong / sát tuyến' in t:
        return None
    if 'tựa vào mặt tường này' in t or 'tựa vào cạnh tường này' in t:
        s = f'{o} ({mat}) tựa vào' if mat else f'{o} tựa vào'
    elif 'tựa vào giữa' in t:
        s = f'tựa giữa {o}' + (f' ({mat})' if mat else '')
    elif 'tựa vào mặt' in t:
        s = f'tựa mặt {o}' + (f' ({mat})' if mat else '')
    elif t.startswith('nối tiếp'):
        s = f'nối tiếp {o}' + (f' ({mat})' if mat else '')
    elif 'áp cột' in t:
        s = f'áp cột {o}'
    else:
        s = t
    return s


def end_refs(w):
    """chữ ĐẦU / CUỐI: mốc trục + gặp gì (+ xây kín tới mặt)"""
    L = w['length']
    so = w['setting_out']
    tg = w.get('tight') or {}
    st, en = [], []
    mid = []
    for j in w['junctions']:
        s = jshort(j)
        if s is None or j.get('d') is None:
            continue
        if j['d'] <= 0.06:
            st.append(s)
        elif j['d'] >= L - 0.06:
            en.append(s)
        else:
            mid.append((j['d'], j['with']))
    for c in w['columns_in_wall']:
        txt = f'cột {c["column"]} ({c["width_mm"]}) – ALC dừng mặt cột'
        (st if c['d0'] <= 1e-3 else en).append(txt)
    if w['infill_lintel']:
        h = w['infill_lintel']['host']
        st.append(f'má ô cũ {h}')
        en.append(f'má ô cũ {h}')
    def head(k):
        t = so[k]['along']
        if tg.get(f'ext_{k}_mm'):
            t += f' = {so[k]["meets"]} (xây KÍN)'
        return t
    a = 'ĐẦU (trái) = ' + head('start') + ': ' + ('; '.join(dict.fromkeys(st)) or '—')
    b = 'CUỐI (phải) = ' + head('end') + ': ' + ('; '.join(dict.fromkeys(en)) or '—')
    return a, b, mid


# =========================================================================== MẶT BẰNG
CUT = 1.2                                     # cao độ cắt mặt bằng trên sàn
XR = (-0.45, 11.45)
YR = (-10.35, 0.35)


SCN_REF = {w['ref']: w for w in SCENE['walls']}
# tường cũ có sẵn (chủ nhà 30/11, không ghi chú): vẽ liền với tường chủ, đủ bề dày tường chủ
AS_HOST = {e['id']: SCN_REF[e['infill_lintel']['host']]['across'] for e in EXCL
           if e.get('annotate') is False and e.get('infill_lintel') and e['infill_lintel']['host'] in SCN_REF}


def scene_floor(fl):
    zc = FZ[fl] + CUT
    clip = box(XR[0], YR[0], XR[1], YR[1])
    by = {}
    for w in SCENE['walls']:
        if w['fl'] != fl:
            continue
        mat = w['mat']
        if w['ref'] in AS_HOST:
            mat = 'existing_brick'
        elif mat == 'alc_new':
            continue
        for h in w['h']:
            a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
            if w['ref'] in AS_HOST:
                p0, p1 = AS_HOST[w['ref']]
            if not (min(zb0, zb1) - 1e-6 <= zc <= max(zt0, zt1) + 1e-6):
                continue
            r = box(min(s0, s1), min(p0, p1), max(s0, s1), max(p0, p1)) if a == 0 else \
                box(min(p0, p1), min(s0, s1), max(p0, p1), max(s0, s1))
            by.setdefault(mat, []).append(r)
    out = {k: unary_union(v).intersection(clip) for k, v in by.items()}
    cols = []
    for c in SCENE['columns']:
        b = c['b'][0]
        if b[2] - 1e-6 <= zc <= b[5] + 1e-6:
            cols.append(box(b[0], b[1], b[3], b[4]))
    out['cols'] = unary_union(cols).intersection(clip) if cols else None
    doors = [d for d in SCENE['doors'] if d['fl'] == fl]
    wins = [d for d in SCENE['windows'] if d['fl'] == fl and d['b'][0][2] - 1e-6 <= zc <= d['b'][0][5] + 1e-6]
    rooms = [r for r in SCENE['rooms'] if r['fl'] == fl]
    return out, doors, wins, rooms


# cấu hình đặt kích thước / nhãn trên mặt bằng (toạ độ mô hình m)
#  side: phía đặt chuỗi dọc (+1 = phía +y / +x), off: khoảng cách chuỗi chi tiết tới tim tường,
#  ax: (dùng trục đầu, dùng trục cuối), acr: vị trí (toạ độ dọc) chuỗi ngang tới trục (None = ghi chữ),
#  lab: (x, y, ha) nhãn
PCFG = {
    'T1-N01': dict(side=-1, off=0.62, ax=(True, True), acr=-6.12, lab=(5.6, -4.3, 'left')),
    'T1-N02': dict(side=-1, off=0.55, ax=(True, True), acr=2.35, lab=(2.75, -6.05, 'left')),
    'T1-N06': dict(side=+1, off=0.5, ax=(True, True), acr=-9.5, lab=(3.75, -8.2, 'left')),
    'T2-W05a': dict(side=-1, off=0.55, ax=(True, True), acr=None, lab=(0.3, -6.2, 'left')),
    'T2-W05b': dict(side=-1, off=0.55, ax=(True, True), acr=None, lab=(2.25, -6.2, 'left')),
    'T2-W05d': dict(side=-1, off=0.55, ax=(True, True), acr=None, lab=(8.55, -4.55, 'left')),
    'T2-W07b-B': dict(side=+1, off=0.55, ax=(True, False), acr=None, tag=0.2, lab=(2.35, -2.25, 'left')),
    'T2-W08': dict(side=+1, off=0.55, ax=(False, False), acr=-4.32, lab=(3.95, -4.68, 'left')),
    'T2-W10': dict(side=-1, off=0.55, ax=(False, False), acr=None, lab=(4.55, -3.6, 'left')),
    'T2-W11': dict(side=+1, off=0.55, ax=(False, False), acr=7.76, lab=(6.95, -1.25, 'left')),
    'T2-W12c': dict(side=+1, off=0.55, ax=(True, False), acr=-7.5, lab=(5.0, -7.68, 'left')),
    'T2-W14a-B': dict(side=-1, off=0.55, ax=(True, True), acr=None, lab=(0.25, -9.5, 'left')),
    'T2-W14b': dict(side=-1, off=0.55, ax=(True, False), acr=3.45, lab=(2.05, -9.35, 'left')),
    'T2-W16a': dict(side=+1, off=0.55, ax=(False, True), acr=-6.45, lab=(9.3, -6.3, 'left')),
    'T2-W16b': dict(side=+1, off=0.55, ax=(True, False), acr=None, lab=(9.3, -8.9, 'left')),
    'T2-W17': dict(side=+1, off=0.5, ax=(False, False), acr=7.45, acr_axis='A', lab=(5.45, -6.85, 'left')),
    'T2-W18b-B': dict(side=-1, off=0.55, ax=(True, False), acr=None, lab=(4.6, -9.55, 'left')),
}
ROOM_LP = {   # chỉnh vị trí tên phòng cho khỏi đè kích thước
    'T1-10': (3.2, -7.75), 'T1-06': (3.6, -5.35), 'T1-01': (9.6, -3.2), 'T1-03': (9.3, -6.3),
    'T1-02': (5.4, -9.35), 'T1-07': (1.0, -8.75), 'T1-04': (3.4, -2.2), 'T1-08': (0.95, -1.4),
    'T1-09': (0.95, -4.75), 'T1-12': (0.95, -6.4),
    'T2-01': (5.2, -1.0), 'T2-02': (5.3, -4.35), 'T2-03': (1.0, -1.6), 'T2-04': (0.95, -4.6),
    'T2-05': (4.75, -6.75), 'T2-06': (5.0, -8.6), 'T2-07': (1.35, -7.05), 'T2-08': (0.7, -8.7),
    'T2-09': (10.0, -9.6), 'T2-11': (7.45, -9.55), 'T2-12': (7.2, -3.6), 'T2-13': (10.95, -4.45),
}
ROOM_NM = {'T2-13': 'Hành lang chung', 'T2-05': 'Phòng khách\n(+ lối vào)', 'T2-12': 'Sảnh chung\ntầng 2',
           'T1-08': 'WC2 (phòng\ntắm PN1)'}


def plan_bg(sh, v, fl):
    geo, doors, wins, rooms = scene_floor(fl)
    for mat, g in geo.items():
        if mat == 'cols' or g is None or g.is_empty:
            continue
        sty = {'existing_brick': 'GACH', 'glass': 'KINH', 'pipe_box': 'GEN'}.get(mat, 'GACH')
        paint(sh, v.T(g), sty)
    if geo.get('cols') is not None:
        paint(sh, v.T(geo['cols']), 'COT')
    clip = box(XR[0], YR[0], XR[1], YR[1])
    for d in doors:
        b = d['b'][0]
        r = box(b[0], b[1], b[3], b[4])
        if not r.intersects(clip):
            continue
        sh.glines(v.T(r.intersection(clip)), layer='KT-CUA', lw=0.15, color='#7a5230', z=3)
    for d in wins:
        b = d['b'][0]
        r = box(b[0], b[1], b[3], b[4])
        if r.intersects(clip):
            sh.glines(v.T(r.intersection(clip)), layer='KT-CUA', lw=0.15, color='#2874a6', z=3)
    for r in rooms:
        lp = ROOM_LP.get(r['ref'], tuple(r['lp']))
        if not (XR[0] + 0.3 < lp[0] < XR[1] - 0.3 and YR[0] < lp[1] < YR[1]):
            continue
        nm = ROOM_NM.get(r['ref']) or r['name'].split('–')[0].strip()
        x, y = v.P(*lp)
        sh.text(x, y + 0.6, r['ref'], h=TN, ha='center', color='#6a6a6a', layer='PHONG', bold=True)
        for i, q in enumerate(wrap(nm, 24.0, TN)[:2]):
            sh.text(x, y - 2.2 - i * 2.4, q, h=TN, ha='center', color='#6a6a6a', layer='PHONG')


def plan_grid(sh, v, fl):
    xs = {k: GX[k] for k in ('1*', '1', '2', '3')}
    ys = GY
    Yt = v.Y(YR[1])
    Xl = v.X(XR[0])
    yb = Yt + 22.0
    for nm, gx in xs.items():
        x = v.X(gx)
        C.grid_line(sh, x, v.Y(YR[0]) + 1, x, yb - 3.2)
        C.grid_bubble(sh, x, yb, nm, r=3.2)
    xb = Xl - 22.0
    for nm, gy in ys.items():
        y = v.Y(gy)
        C.grid_line(sh, xb + 3.2, y, v.X(XR[1]) - 1, y)
        C.grid_bubble(sh, xb, y, nm, r=3.2)
    gx = sorted(xs.values())
    C.dim_h(sh, [v.X(q) for q in gx], Yt + 6.0, h=1.9, values=mmd(gx))
    C.dim_h(sh, [v.X(gx[0]), v.X(gx[-1])], Yt + 12.0, h=1.9, values=[mm(gx[-1] - gx[0])])
    gy = sorted(ys.values())
    C.dim_v(sh, [v.Y(q) for q in gy], Xl - 6.0, h=1.9, values=mmd(gy))
    C.dim_v(sh, [v.Y(gy[0]), v.Y(gy[-1])], Xl - 12.0, h=1.9, values=[mm(gy[-1] - gy[0])])


def _end_shift(i, n, a, b, tw):
    """chữ của đoạn đầu/cuối ngắn: đoạn ≤ 2,6 mm (dày tường…) → đặt RA NGOÀI mút chuỗi (ra khỏi dải tường);
    đoạn dài hơn nhưng chữ không lọt → chữ bắt đầu từ mút, chạy vào trong (không lấn sang cấu kiện bên cạnh)"""
    seg = b - a
    m = (a + b) / 2
    if n < 2 or tw + 0.6 <= seg:
        return m
    if i == 0:
        return (a - 0.5 - tw / 2) if seg <= 2.6 else (a + 0.3 + tw / 2)
    if i == n - 1:
        return (b + 0.5 + tw / 2) if seg <= 2.6 else (b - 0.3 - tw / 2)
    return m


def dim_h2(sh, xs, y, ext_from=None, h=1.8, layer='DIM', values=None, gap=1.0, over=1.5):
    """như cad2d.dim_h (chữ phía trên) + _end_shift; xs tăng dần"""
    xs = list(xs)
    if len(xs) < 2:
        return
    sh.line(xs[0] - over, y, xs[-1] + over, y, layer=layer, lw=0.13)
    for i, x in enumerate(xs):
        if ext_from is not None:
            yf = ext_from[i] if isinstance(ext_from, (list, tuple)) else ext_from
            if yf is not None:
                sg = 1 if yf > y else -1
                sh.line(x, yf - sg * gap, x, y - sg * 1.2, layer=layer, lw=0.13)
        sh.line(x - 0.8, y - 0.8, x + 0.8, y + 0.8, layer=layer, lw=0.3)
    levels = []
    n = len(xs) - 1
    for i in sorted(range(n), key=lambda k: -(xs[k + 1] - xs[k])):
        if values is None or values[i] is None:
            continue
        t = str(values[i])
        tw = C.text_w(t, h)
        xm = _end_shift(i, n, xs[i], xs[i + 1], tw)
        lv = C._place_level(levels, xm - tw / 2, xm + tw / 2)
        sh.text(xm, y + 0.7 + lv * (h + 0.9), t, h=h, layer=layer, ha='center', va='baseline')


def dim_v2(sh, ys, x, ext_from=None, h=1.8, layer='DIM', values=None, gap=1.0, left=True, over=1.5):
    """như cad2d.dim_v + _end_shift; ys tăng dần"""
    ys = list(ys)
    if len(ys) < 2:
        return
    sh.line(x, ys[0] - over, x, ys[-1] + over, layer=layer, lw=0.13)
    for i, y in enumerate(ys):
        if ext_from is not None:
            xf = ext_from[i] if isinstance(ext_from, (list, tuple)) else ext_from
            if xf is not None:
                sg = 1 if xf > x else -1
                sh.line(xf - sg * gap, y, x - sg * 1.2, y, layer=layer, lw=0.13)
        sh.line(x - 0.8, y - 0.8, x + 0.8, y + 0.8, layer=layer, lw=0.3)
    levels = []
    n = len(ys) - 1
    for i in sorted(range(n), key=lambda k: -(ys[k + 1] - ys[k])):
        if values is None or values[i] is None:
            continue
        t = str(values[i])
        tw = C.text_w(t, h)
        ym = _end_shift(i, n, ys[i], ys[i + 1], tw)
        lv = C._place_level(levels, ym - tw / 2, ym + tw / 2)
        xx = (x - 0.7 - lv * (h + 0.9)) if left else (x + 0.7 + h + lv * (h + 0.9))
        sh.text(xx, ym, t, h=h, layer=layer, ha='center', va='baseline', rot=90)


CHAINS = []


def draw_chains(sh, v):
    """gộp các chuỗi dọc tường cùng tuyến (cùng hàng kích thước, chạm nhau) rồi vẽ 1 lần → chữ không đè"""
    groups = []
    for c in CHAINS:
        lo, hi = min(c['model']), max(c['model'])
        for g in groups:
            if g['o'] == c['o'] and abs(g['line'] - c['line']) < 0.05 and lo <= g['hi'] + 1e-3 and hi >= g['lo'] - 1e-3:
                g['lo'], g['hi'] = min(g['lo'], lo), max(g['hi'], hi)
                g['pts'] |= set(round(p, 4) for p in c['model'])
                for k, e in c['ext'].items():
                    if e is not None:
                        g['ext'][k] = e
                    else:
                        g['ext'].setdefault(k, None)
                break
        else:
            groups.append(dict(o=c['o'], line=c['line'], lo=lo, hi=hi, left=c['left'],
                               pts=set(round(p, 4) for p in c['model']), ext=dict(c['ext'])))
    for g in groups:
        pts = sorted(g['pts'])
        vals = mmd(pts)
        ext = [g['ext'].get(p) for p in pts]
        if g['o'] == 'h':
            dim_h2(sh, [v.X(p) for p in pts], g['line'], ext_from=ext, h=1.8, values=vals)
        else:
            dim_v2(sh, [v.Y(p) for p in pts], g['line'], ext_from=ext, h=1.8, values=vals, left=g['left'])
    CHAINS.clear()


def plan_wall(sh, v, w, cfg, cols_geo):
    bit = is_bit(w)
    sty = 'BIT' if bit else 'ALC'
    above_cut = w['base']['z_min'] > w['floor_z'] + CUT + 1e-6      # T1-N04: trên cao độ cắt
    poly = wall_poly(w)
    s0 = s0_of(w)
    for o in w['openings']:
        if o['sill_h'] <= CUT <= o['head_h']:
            poly = poly.difference(seg_box(w, s0 + o['d0'], s0 + o['d1'], t=0.3))
    if cols_geo is not None:
        poly = poly.difference(cols_geo)
    if above_cut:
        sty = 'ALC_E'
    paint(sh, v.T(poly), sty, ls='dash' if above_cut else '-')
    # --- chuỗi kích thước dọc
    sd, off = cfg['side'], cfg['off']
    a, b = eff_range(w)
    so = w['setting_out']
    pts = [a, b]
    if cfg['ax'][0]:
        pts.append(axis_coord(so['start']['axis_along']))
    if cfg['ax'][1]:
        pts.append(axis_coord(so['end']['axis_along']))
    for o in w['openings']:
        pts += [s0 + o['d0'], s0 + o['d1']]
    pts = sorted(set(round(p, 4) for p in pts))
    t = w['thickness']
    inner = [p for p in pts if a + 1e-4 < p < b - 1e-4]
    if w['axis'] == 'x':
        yc = w['start'][1]
        face = yc + sd * t / 2
        ydim = v.Y(yc + sd * off)
        CHAINS.append(dict(o='h', line=round(ydim, 2), model=pts,
                           ext={round(p, 4): (v.Y(face) if (a - 1e-4 <= p <= b + 1e-4) else None) for p in pts},
                           left=True))
        if inner:
            C.dim_h(sh, [v.X(a), v.X(b)], v.Y(yc + sd * (off + 0.34)), h=1.8,
                    ext_from=[ydim, ydim], values=mmd([a, b]))
    else:
        xc = w['start'][0]
        face = xc + sd * t / 2
        xdim = v.X(xc + sd * off)
        CHAINS.append(dict(o='v', line=round(xdim, 2), model=pts,
                           ext={round(p, 4): (v.X(face) if (a - 1e-4 <= p <= b + 1e-4) else None) for p in pts},
                           left=(sd < 0)))
        if inner:
            C.dim_v(sh, [v.Y(a), v.Y(b)], v.X(xc + sd * (off + 0.34)), h=1.8, left=(sd < 0),
                    ext_from=[xdim, xdim], values=mmd([a, b]))
    # --- chuỗi ngang tới trục
    acr_txt = None
    if cfg.get('acr') is not None:
        axn = cfg.get('acr_axis') or so['axis_across']
        ac = axis_coord(axn)
        lo, hi = (w['start'][1] - t / 2, w['start'][1] + t / 2) if w['axis'] == 'x' else \
            (w['start'][0] - t / 2, w['start'][0] + t / 2)
        q = sorted({round(ac, 4), round(lo, 4), round(hi, 4)})
        vals = mmd(q)
        if w['axis'] == 'x':
            dim_v2(sh, [v.Y(p) for p in q], v.X(cfg['acr']), h=1.8, values=vals, left=True)
        else:
            dim_h2(sh, [v.X(p) for p in q], v.Y(cfg['acr']), h=1.8, values=vals)
    else:
        acr_txt = so['centre_line'].split(';')[0].replace('tim tường', 'tim')
    # --- tag cửa
    for o in w['openings']:
        sm = s0 + (o['d0'] + o['d1']) / 2
        tofs = cfg.get('tag', -sd * 0.28)
        if w['axis'] == 'x':
            x, y = v.P(sm, w['start'][1] + tofs)
            sh.text(x, y - 0.6, f'{o["id"]} ({o["width_mm"]})', h=1.5, ha='center', color='#7a5230',
                    mask=True)
        else:
            x, y = v.P(w['start'][0] + tofs, sm)
            sh.text(x, y, f'{o["id"]} ({o["width_mm"]})', h=1.5, ha='center', va='center', rot=90,
                    color='#7a5230', mask=True)
    # --- nhãn
    lx, ly, ha = cfg['lab']
    L_eff = mm(b - a)
    lines = [w['id'] + ('  ' + w['status_label'] if w.get('status_label') else ('  XÂY BỊT' if bit else ''))]
    if L_eff != w['length_mm']:
        lines.append(f'dài {w["length_mm"]} (ALC {L_eff}) · dày 100')
    else:
        lines.append(f'dài {w["length_mm"]} · dày 100')
    if above_cut:
        lines.append(f'TRÊN CAO: {lvl(w["base"]["z_min"])} → {lvl(w["top"]["z_max"])}')
    if acr_txt:
        lines.append(acr_txt)
    col = STY['BIT' if bit else 'ALC']['ec']
    x, y = v.P(lx, ly)
    for i, s in enumerate(lines):
        sh.text(x, y - i * 2.45, s, h=2.0 if i == 0 else 1.6, ha=ha, bold=(i == 0), color=col if i == 0 else 'k',
                mask=True, z=7)
    # đường dẫn tới tim tường
    mx = (a + b) / 2
    px, py = v.P(mx, w['start'][1]) if w['axis'] == 'x' else v.P(w['start'][0], mx)
    tw = max(C.text_w(s, 2.0 if i == 0 else 1.6) for i, s in enumerate(lines))
    tx = x - 0.6 if ha == 'left' else x + 0.6
    ty = y + 0.8
    if math.hypot(px - tx, py - ty) > 4.0:
        # chọn điểm gần nhất trên khung nhãn
        cands = [(x + (tw / 2 if ha == 'left' else -tw / 2), y + 2.6), (tx, y - (len(lines) - 1) * 2.45 + 0.5),
                 (tx, ty), (x + (tw if ha == 'left' else -tw), ty)]
        qx, qy = min(cands, key=lambda c: math.hypot(c[0] - px, c[1] - py))
        sh.line(qx, qy, px, py, layer='TEXT', lw=0.13, color=col)
        sh.circle(px, py, 0.45, layer='TEXT', lw=0.1, color=col, fill=col)


def plan_excluded(sh, v, e, lab):
    if e.get('annotate') is False:
        # T2-W05c-B (chủ nhà 30/11): tường cũ có sẵn – đã vẽ trong nền như tường gạch cũ (AS_HOST), KHÔNG ghi chú
        return
    od = e.get('owner_date', '27/11')
    if e['status'].startswith('KHÔNG XÂY –'):
        # tường gạch cũ giữ lại (đã vẽ là tường cũ) – chỉ ghi chú
        x, y, rot = lab
        sh.text(*v.P(x, y), f'{e["id"]}: tường gạch cũ GIỮ – không lắp ALC (chủ nhà {od})', h=1.6,
                rot=rot, color='#505050', italic=True, mask=True, ha='center', va='center', z=7)
        return
    poly = wall_poly(e)
    sh.glines(v.T(poly), layer='KHONG-XAY', lw=0.35, color=RED, ls='dash', z=4)
    x, y, rot = lab
    sh.text(*v.P(x, y), f'{e["id"]} KHÔNG XÂY (chủ nhà {od})', h=TN, rot=rot, color=RED, bold=True,
            mask=True, ha='left', va='center', z=7)


def north(sh, x, y):
    C.north_arrow(sh, x, y, 180.0, r=5.0)


def plan_sheet(fl, num, code, idx):
    title = f'MẶT BẰNG TẦNG {fl[1]} – VỊ TRÍ TƯỜNG ALC'
    sh = C.Sheet(num, code, title, '1:50', subtitle=f'cắt ở {lvl(FZ[fl] + CUT)} (sàn + 1 200)')
    v = C.View(sh, 62.0, 30.0, 50, h0=XR[0], v0=YR[0])
    geo, _, _, _ = scene_floor(fl)
    plan_bg(sh, v, fl)
    plan_grid(sh, v, fl)
    ws = [w for w in WALLS if w['floor'] == fl]
    for w in ws:
        plan_wall(sh, v, w, PCFG[w['id']], geo.get('cols'))
    draw_chains(sh, v)
    exl = {'T1-N04': (8.25, -0.55, 0), 'T1-N07': (1.98, -4.45, 0),
           'T2-W04': (8.33, -2.2, 90), 'T2-W06-B': (4.15, -2.0, 90), 'T2-W05d': (7.42, -5.55, 0),
           'T2-W07b-B': (0.45, -3.3, 0)}
    for e in EXCL:
        if e['floor'] == fl:
            plan_excluded(sh, v, e, exl.get(e['id']))
    # khung phạm vi (cắt lửng)
    xr = v.X(XR[1])
    C.break_line(sh, xr, v.Y(YR[0]) - 2, xr, v.Y(YR[1]) + 2)
    C.view_title(sh, v.X(5.6), 18.0, f'MẶT BẰNG TẦNG {fl[1]} ({lvl(FZ[fl])}) – VỊ TRÍ LẮP TƯỜNG ALC',
                 scale_txt=None, h=3.2)
    sh.text(v.X(5.6), 12.6, f'TL 1:50 · phạm vi trục 1*–3 (trục 4 = trục 3 + 4 000, trục 5 = trục 4 + 5 000: '
            f'không có tường ALC) · mặt bằng cắt ở {lvl(FZ[fl] + CUT)}', h=1.8, ha='center')
    north(sh, 322.0, 268.0)
    # chú thích nhanh
    lx, ly = 304.5, 236.0
    leg = [('ALC', 'ALC xây mới'), ('BIT', 'ALC xây bịt ô cũ'), ('GACH', 'tường gạch cũ'),
           ('COT', 'cột BTCT'), ('KINH', 'kính'), ('GEN', 'hộp gen')]
    if any(e['status'] == 'KHÔNG XÂY' for e in EXCL if e['floor'] == fl):
        leg.append(('X', 'KHÔNG XÂY'))
    for i, (m, t) in enumerate(leg):
        y = ly - i * 5.0
        r = box(lx, y, lx + 7, y + 3)
        if m == 'X':
            sh.glines(r, layer='KHONG-XAY', lw=0.35, color=RED, ls='dash')
        else:
            paint(sh, r, m, ls='dash' if m == 'ALC_E' else '-')
        sh.text(lx + 8.5, y + 0.6, t, h=TN)
    # ghi chú khung tên
    tot = SUM[fl]
    rows = []
    for w in ws:
        rows.append(f'• {w["id"]}: dài {w["length_mm"]}, cao {mm(w["height_alc"]["min"])}'
                    + (f'–{mm(w["height_alc"]["max"])}' if abs(w['height_alc']['max'] - w['height_alc']['min']) > 1e-3 else '')
                    + f', net {m2(w["area_2dp"]["net_m2"])} m²')
    kin = [w['id'] for w in ws if w.get('tight')]
    notes = ['## CÁCH ĐỌC',
             'Số = mm. Chuỗi sát tường: trục → đầu tường → mép ô cửa → cuối tường → trục; chuỗi ngoài = dài ALC. '
             'Chuỗi vuông góc: trục → MẶT tường + dày 100.',
             'Kích thước tới mặt tường/cột cũ – xây kín.',
             'ALC lên TỚI KẾT CẤU (đáy sàn / dầm); tường bịt tới đáy lanh tô cũ – cao: mặt đứng ALC-1x.',
             'Lỗ ống: khoan/cắt tại chỗ sau khi lắp (không vẽ).',
             f'## TƯỜNG ALC TẦNG {fl[1]} ({tot["walls"]} tường)'] + rows + \
            [f'## TỔNG T{fl[1]}: net {m2(tot["net_m2_2dp"])} m² (gross {m2(tot["gross_m2_2dp"])} m²)',
             'm² làm tròn 0,01 từng tường; tổng = cộng số đã làm tròn.']
    if fl == 'T1':
        notes += ['## LƯU Ý (chủ nhà 30/11)',
                  'T1-N06 XÂY BỊT: bịt cửa WC1 cũ, sàn → đáy lanh tô cũ +2,200.',
                  'KHÔNG XÂY: T1-N04 (30/11), T1-N07 (27/11).']
    else:
        notes += ['## LƯU Ý',
                  'T2-W04, T2-W06-B: tường gạch cũ giữ – không lắp ALC (chủ nhà 27/11).',
                  'T2-W12b: PHÁ BỎ mẩu gạch cũ 450 – T2-W12c xây liền 1 200 (cửa D-T2-07 920).',
                  'T2-W07b-B KHÔNG XÂY: cửa D-T2-03 920 trong ô cũ 940, chèn vữa.',
                  'Xây kín tới mặt cấu kiện gặp: ' + ', '.join(k.replace('T2-', '') for k in kin) + '.',
                  'Khe nhỏ chỗ tường cũ / kính tựa vào mặt ALC: chèn kín.']
    sh.notes = notes_fn(notes)
    sh.view = v
    return sh


# =========================================================================== MẶT ĐỨNG
def top_z_at(w, d):
    for s in w['top']['segments']:
        if s['d0'] - 1e-6 <= d <= s['d1'] + 1e-6:
            return s['z0'] + (s['z1'] - s['z0']) * ((d - s['d0']) / max(s['d1'] - s['d0'], 1e-9))
    return w['top']['z_max']


def elev_geom(w):
    L = w['length']
    fz = w['floor_z']
    base = w['base']['z_min']
    inf = w['infill_lintel']
    zlow = min(fz, base)
    host_top = inf['host_piece_z'][1] if inf else None
    ztop = w['top']['z_max']
    zhi = max(ztop, host_top or ztop)
    ext = 0.25 if inf else 0.0
    return L, fz, base, inf, zlow, zhi, ext, host_top


def lv_desc(src):
    t = short_src(src)
    if t.startswith('đáy dầm'):
        return 'đáy dầm'
    if t == 'mặt dưới sàn T2':
        return 'đáy sàn T2'
    if t == 'mặt dưới sàn mái cũ':
        return 'đáy sàn mái'
    return t


def level_list(w):
    L, fz, base, inf, zlow, zhi, ext, host_top = elev_geom(w)
    lv = {}

    def add(z, d):
        k = round(z, 3)
        if k in lv:
            if d not in lv[k]:
                lv[k].append(d)
        else:
            lv[k] = [d]
    add(fz, f'sàn {w["floor"]}')
    if base > fz + 1e-3:
        add(base, lv_desc(w['base']['segments'][0]['src']))
    for o in w['openings']:
        if o['sill_z'] > base + 1e-3:
            add(o['sill_z'], 'bệ ô')
        if o['head_z'] < ztop_min(w) - 1e-3:
            add(o['head_z'], 'đỉnh cửa')
    for s in w['top']['segments']:
        add(s['z0'], lv_desc(s['src']))
    if host_top:
        add(host_top, 'đỉnh tường cũ')
    return sorted(lv.items())


def ztop_min(w):
    return w['top']['z_min']


def elev_texts(w, width):
    vs = view_side(w)
    other = '+' if vs == '-' else '-'
    st = w.get('status_label') or ('XÂY BỊT' if is_bit(w) else 'XÂY MỚI')
    t1 = f'{w["id"]} · {st}'
    lines = []
    lines += [(s, TN, False, 'k') for s in wrap(w['name'], width, TN)]
    lines += [(s, TN, False, '#1f4e79') for s in wrap('Nhìn từ: ' + '; '.join(room_side(w, vs)), width, TN)]
    bk = room_side(w, other)
    if bk:
        lines += [(s, TN, False, '#505050') for s in wrap('Phía sau: ' + '; '.join(bk), width, TN)]
    ar = w['area_2dp']
    s = f'Gross {m2(ar["gross_m2"])} m²'
    if ar['openings_m2'] > 0:
        s += f' − cửa {m2(ar["openings_m2"])}'
    if ar['columns_m2'] > 0:
        s += f' − cột {m2(ar["columns_m2"])}'
    s += f' = NET {m2(ar["net_m2"])} m²'
    lines += [(q, TN, True, '#b5530f' if not is_bit(w) else '#1e5e23') for q in wrap(s, width, TN)]
    a, b, mid = end_refs(w)
    hb = TN
    bot = [(q, hb) for q in wrap(a, width, hb)] + [(q, hb) for q in wrap(b, width, hb)]
    segs = w['top']['segments']
    if len({round(q['z0'], 3) for q in segs}) > 1:
        tt = '; '.join(f'{mm(q["d0"])}–{mm(q["d1"])}: {short_src(q["src"])} {lvl(q["z0"])}' for q in segs)
        bot += [(q, hb) for q in wrap('Đỉnh tới kết cấu: ' + tt, width, hb)]
    if w['infill_lintel']:
        il = w['infill_lintel']
        bot += [(q, hb) for q in wrap(f'Phía trên: giữ lanh tô / tường cũ {il["host"]} '
                                      f'({lvl(il["host_piece_z"][0])} → {lvl(il["host_piece_z"][1])})', width, hb)]
    return t1, lines, bot, mid


def bot_top(w):
    """khoảng từ đáy hình (zlow) xuống tới hết hàng bóng trục"""
    L = w['length']
    names = GX if w['axis'] == 'x' else GY
    s0 = s0_of(w)
    has_ax = any(-0.005 <= c - s0 <= L + 0.005 for c in names.values())
    dp = {0.0, round(L, 4)}
    for c in w['columns_in_wall']:
        dp |= {round(c['d0'], 4), round(c['d1'], 4)}
    for o in w['openings']:
        dp |= {round(min(max(o['d0'], 0), L), 4), round(min(max(o['d1'], 0), L), 4)}
    y2 = 11.5 if len(dp) > 2 else 6.0
    return (y2 + 9.6) if has_ax else (y2 + 2.0)


def elev_size(w):
    L, fz, base, inf, zlow, zhi, ext, host_top = elev_geom(w)
    lv = level_list(w)
    rw = max(C.text_w(lvl(z) + ' ' + '/'.join(d), 1.6) for z, d in lv) + 7.0
    lw_ = 15.0
    draw_w = (L + 2 * ext) * K
    W = lw_ + draw_w + rw
    t1, lines, bot, mid = elev_texts(w, max(W - 2.0, 50.0))
    top_h = 4.2 + sum(h * 1.5 for _, h, _, _ in lines) + 5.0
    bot_h = bot_top(w) + 4.2 + sum(h * 1.5 for _, h in bot) + 1.0
    H = top_h + (zhi - zlow + 0.15) * K + bot_h
    return dict(W=W, H=H, lw=lw_, rw=rw, top_h=top_h, bot_h=bot_h, draw_w=draw_w)


def elev_block(sh, w, x0, ytop, sz):
    """x0 = mép trái khối, ytop = mép trên khối (giấy mm)"""
    L, fz, base, inf, zlow, zhi, ext, host_top = elev_geom(w)
    ox = x0 + sz['lw'] + ext * K
    oy = ytop - sz['top_h'] - (zhi - zlow + 0.15) * K

    def P(d, z):
        return (ox + d * K, oy + (z - zlow) * K)

    def R(d0, d1, z0, z1):
        (a, b), (c, d) = P(d0, z0), P(d1, z1)
        return box(min(a, c), min(b, d), max(a, c), max(b, d))
    bit = is_bit(w)
    col = STY['BIT' if bit else 'ALC']['ec']
    # ---- tiêu đề
    t1, lines, bot, mid = elev_texts(w, max(sz['W'] - 2.0, 50.0))
    y = ytop - 3.6
    sh.text(x0, y, t1, h=2.5, bold=True, color=col)
    sh.line(x0, y - 0.9, x0 + min(C.text_w(t1, 2.5) * 1.05, sz['W']), y - 0.9, lw=0.35, color=col)
    y -= 4.4
    for s, h, b, c in lines:
        sh.text(x0, y, s, h=h, bold=b, color=c)
        y -= h * 1.5
    # ---- vùng khu vực lắp
    parts = []
    for s in w['top']['segments']:
        a, b = P(s['d0'], base), P(s['d1'], base)
        c, d = P(s['d1'], s['z1']), P(s['d0'], s['z0'])
        parts.append(Polygon([a, b, c, d]))
    area = unary_union(parts).buffer(0.01, join_style=2).buffer(-0.01, join_style=2)
    ops = [R(o['d0'], o['d1'], o['sill_z'], o['head_z']) for o in w['openings']]
    cols = [R(c['d0'], c['d1'], c['z'][0], c['z'][1]) for c in w['columns_in_wall']]
    net = area
    for g in ops + cols:
        net = net.difference(g)
    # nền: tường cũ dưới / quanh ô bịt
    if inf:
        host = R(-ext, L + ext, fz, host_top).difference(area)
        paint(sh, host, 'GACH_E')
        sh.text(*P(-ext + 0.03, host_top - 0.12), f'tường cũ {inf["host"]}', h=1.25, color='#404040',
                va='top', mask=True)
        band = R(-ext - 0.1, L + ext + 0.1, host_top, host_top + 0.15)
        paint(sh, band, 'BTCT_E')
    else:
        if base > fz + 1e-3:
            under = R(0, L, max(fz, base - 2.4), base)
            paint(sh, under, 'GACH_E')
            hostname = [j['with'] for j in w['junctions'] if 'chồng theo phương đứng' in j['type']]
            sh.text(*P(0.1, base - 0.25), f'tường cũ {hostname[0] if hostname else ""} (giữ)', h=1.35,
                    color='#404040', mask=True)
        for s in w['top']['segments']:
            band = Polygon([P(s['d0'], s['z0']), P(s['d1'], s['z1']), P(s['d1'], s['z1'] + 0.15),
                            P(s['d0'], s['z0'] + 0.15)])
            paint(sh, band, 'BTCT_E')
    paint(sh, net, 'BIT_E' if bit else 'ALC_E')
    sh.glines(area, layer=STY['BIT' if bit else 'ALC']['layer'], lw=0.55, color=col, z=4)
    # cột
    for c, g in zip(w['columns_in_wall'], cols):
        paint(sh, g, 'BTCT_E')
        cx = (g.bounds[0] + g.bounds[2]) / 2
        cy = (g.bounds[1] + g.bounds[3]) / 2
        sh.text(cx, cy, f'cột {c["column"]} ({c["width_mm"]})', h=1.3, rot=90, ha='center', va='center',
                mask=True, z=7)
    # ô cửa
    ztm = ztop_min(w)
    for o, g in zip(w['openings'], ops):
        sh.fill(g, '#ffffff', layer='KT-CUA', z=3)
        sh.glines(g, layer='KT-CUA', lw=0.35, color='#7a5230', z=4)
        bx0, by0, bx1, by1 = g.bounds
        sh.line(bx0, by0, (bx0 + bx1) / 2, by1, layer='KT-CUA', lw=0.1, color='#7a5230', ls='dash', z=4)
        sh.line(bx1, by0, (bx0 + bx1) / 2, by1, layer='KT-CUA', lw=0.1, color='#7a5230', ls='dash', z=4)
        t_a = o['id']
        t_b = f'{o["width_mm"]}×{mm(o["height"])}'
        if (bx1 - bx0) >= max(C.text_w(t_a, 1.5), C.text_w(t_b, 1.5)) + 1.5:
            sh.text((bx0 + bx1) / 2, (by0 + by1) / 2 + 1.0, t_a, h=1.5, ha='center', bold=True, mask=True, z=7)
            sh.text((bx0 + bx1) / 2, (by0 + by1) / 2 - 2.2, t_b, h=1.5, ha='center', mask=True, z=7)
        else:
            sh.text((bx0 + bx1) / 2, (by0 + by1) / 2, f'{t_a} {t_b}', h=1.35, ha='center', va='center',
                    rot=90, mask=True, z=7)
        # lanh tô khi có tấm phía trên
        if o['head_z'] < ztm - 0.05:
            d0 = max(0.0, o['d0'] - 0.2)
            d1 = min(L, o['d1'] + 0.2)
            (lx0, ly), (lx1, _) = P(d0, o['head_z']), P(d1, o['head_z'])
            sh.fill(box(lx0, ly, lx1, ly + 1.0), '#404040', layer='KC-THEP', z=5)
            sh.text((lx0 + lx1) / 2, ly + 1.5, 'lanh tô', h=1.2, ha='center', color='#303030', mask=True, z=7)
    # tường khác tựa vào giữa
    for d, nm in mid:
        if any(c['d0'] - 0.01 <= d <= c['d1'] + 0.01 for c in w['columns_in_wall']):
            continue
        (xx, y0), (_, y1) = P(d, base), P(d, top_z_at(w, d))
        sh.line(xx, y0, xx, y1, lw=0.25, ls='dash', color='#1f4e79', z=5)
        sh.text(xx + 0.6, y0 + 3.0, f'{nm} tựa vào (phía sau)', h=1.25, rot=90, color='#1f4e79', mask=True, z=7)
    # sàn
    (fx0, fy), (fx1, _) = P(-ext - 0.15, fz), P(L + ext + 0.15, fz)
    sh.line(fx0, fy, fx1, fy, lw=0.6, color='k', layer='KT-TUONG', z=4)
    # ---- chuỗi ngang
    dpts = [0.0, L]
    for c in w['columns_in_wall']:
        dpts += [c['d0'], c['d1']]
    for o in w['openings']:
        dpts += [o['d0'], o['d1']]
    dpts = sorted(set(round(min(max(p, 0.0), L), 4) for p in dpts))
    yb = P(0, base)[1]
    y1 = oy - 6.0
    C.dim_h(sh, [P(p, 0)[0] for p in dpts], y1, ext_from=yb, h=1.8, values=mmd(dpts), above=True)
    y2 = y1
    if len(dpts) > 2:
        y2 = oy - 11.5
        C.dim_h(sh, [P(0, 0)[0], P(L, 0)[0]], y2, ext_from=y1, h=1.8, values=mmd([0.0, L]))
    # trục trong phạm vi tường / trùng đầu tường
    names = GX if w['axis'] == 'x' else GY
    s0 = s0_of(w)
    yb2 = y2 - 7.0
    for nm, c in names.items():
        d = c - s0
        if -0.005 <= d <= L + 0.005:
            xx = P(d, 0)[0]
            C.grid_line(sh, xx, yb2 + 2.4, xx, P(d, zhi + 0.15)[1] + 1.0)
            C.grid_bubble(sh, xx, yb2, nm, r=2.4)
    ytxt = oy - bot_top(w) - 4.2
    # ---- chuỗi đứng (trái)
    zs = {round(zlow, 3), round(base, 3)}
    for o in w['openings']:
        if o['sill_z'] > base + 1e-3:
            zs.add(round(o['sill_z'], 3))
        zs.add(round(o['head_z'], 3))
    for s in w['top']['segments']:
        zs.add(round(s['z0'], 3))
        zs.add(round(s['z1'], 3))
    if host_top:
        zs.add(round(host_top, 3))
    zs = sorted(zs)
    xl = ox - ext * K - 5.0
    C.dim_v(sh, [P(0, z)[1] for z in zs], xl, h=1.8, left=True, values=mmd(zs))
    # chiều cao ALC tổng (base → đỉnh lớn nhất) – chỉ khi có điểm trung gian
    if any(base + 1e-3 < z < w['top']['z_max'] - 1e-3 for z in zs):
        C.dim_v(sh, [P(0, base)[1], P(0, w['top']['z_max'])[1]], xl - 5.4, h=1.8, left=True,
                values=mmd([base, w['top']['z_max']]))
    # bậc đỉnh (dầm thấp hơn sàn) – kích thước tại chỗ
    tz = sorted({round(s['z0'], 3) for s in w['top']['segments']})
    if len(tz) > 1:
        for s in w['top']['segments']:
            if abs(s['z0'] - tz[0]) < 1e-3 and s['d1'] - s['d0'] < L:
                dm = (s['d0'] + s['d1']) / 2
                C.dim_v(sh, [P(dm, tz[0])[1], P(dm, tz[-1])[1]], P(dm, 0)[0] + 3.2, h=1.3, left=False,
                        values=mmd([tz[0], tz[-1]]), over=0.8)
    # ---- cao độ (phải)
    lv = level_list(w)
    xr = ox + (L + ext) * K + 1.5
    last = -1e9
    for z, ds in lv:
        yy = P(0, z)[1]
        ty = max(yy, last + 3.1)
        last = ty
        sh.line(ox + L * K, yy, xr + 2.0, yy, lw=0.13, color='#404040', layer='DIM')
        sh.pl([(xr + 2.0, yy), (xr + 1.0, yy + 1.6), (xr + 3.0, yy + 1.6)], closed=True, lw=0.18, layer='DIM')
        sh.fill(Polygon([(xr + 2.0, yy), (xr + 1.0, yy + 1.6), (xr + 2.0, yy + 1.6)]), '#000000', layer='DIM', z=4)
        if abs(ty - yy) > 0.1:
            sh.line(xr + 3.0, yy + 1.6, xr + 4.0, ty + 1.6, lw=0.1, layer='DIM')
        s = lvl(z) + ' ' + '/'.join(ds)
        sh.line(xr + 3.0, ty + 1.6, xr + 4.0 + C.text_w(s, 1.6), ty + 1.6, lw=0.13, layer='DIM')
        sh.text(xr + 4.0, ty + 2.0, s, h=1.6, layer='DIM')
    # ---- chữ dưới: đầu / cuối
    y = ytxt
    for s, h in bot:
        sh.text(x0, y, s, h=h, color='#202020')
        y -= h * 1.5


ROW_W = 318.0
ROW_GAP = 3.0
SHEET_H = 274.0


def row_fit(ids):
    szs = [(i, elev_size(WMAP[i])) for i in ids]
    tot = sum(sz['W'] for _, sz in szs) + ROW_GAP * (len(szs) - 1)
    return szs, tot


def pack_rows(groups):
    """groups: danh sách hàng mong muốn; hàng quá rộng → tách"""
    rows = []
    for ids in groups:
        cur = []
        for i in ids:
            szs, tot = row_fit(cur + [i])
            if cur and tot > ROW_W:
                rows.append(row_fit(cur)[0])
                cur = [i]
            else:
                cur.append(i)
        if cur:
            rows.append(row_fit(cur)[0])
    return rows


def elev_sheets(fl, groups, nums, notes):
    rows = pack_rows(groups)
    pages, cur, hh = [], [], 0.0
    for r in rows:
        H = max(sz['H'] for _, sz in r)
        if cur and hh + H > SHEET_H:
            pages.append(cur)
            cur, hh = [], 0.0
        cur.append(r)
        hh += H + 3.0
    if cur:
        pages.append(cur)
    out = []
    for k, rows_ in enumerate(pages):
        num = nums[k]
        ids = [i for r in rows_ for i, _ in r]
        part = f' ({k + 1}/{len(pages)})' if len(pages) > 1 else ''
        sh = C.Sheet(num, num, f'MẶT ĐỨNG KHU VỰC LẮP ALC – TẦNG {fl[1]}{part}', '1:50',
                     subtitle=', '.join(ids))
        ytop = 285.0
        for row in rows_:
            H = max(sz['H'] for _, sz in row)
            tot = sum(sz['W'] for _, sz in row) + ROW_GAP * (len(row) - 1)
            x = 22.0 + max(0.0, (ROW_W - tot) / 2)
            for i, sz in row:
                elev_block(sh, WMAP[i], x, ytop, sz)
                x += sz['W'] + ROW_GAP
            ytop -= H + 3.0
            if ytop > 14:
                sh.line(22, ytop + 1.5, TB0 - 2, ytop + 1.5, lw=0.1, color='#b0b0b0', ls='dash')
        sh.notes = notes_fn(notes)
        out.append(sh)
    return out


ELEV_NOTES = [
    '## CÁCH ĐỌC MẶT ĐỨNG',
    'Mỗi hình = 1 khu vực lắp, nhìn từ phòng ghi dưới tên tường; TRÁI = ĐẦU, PHẢI = CUỐI tường (mốc ghi dưới hình).',
    'Viền đậm + tô nhạt = khu vực lắp ALC. Ô trắng gạch chéo = ô cửa để trống (mã, rộng×cao). '
    'Dải xám chéo trên = sàn/dầm BTCT; xám nhạt = tường cũ.',
    'Chuỗi ngang: mép cột/ô cửa tính từ ĐẦU; chuỗi ngoài = tổng dài. Chuỗi đứng: chân → đỉnh cửa → kết cấu.',
    'Kích thước tới mặt tường/cột cũ – xây kín.',
    'Cao độ: ±0,000 = sàn hoàn thiện T1; sàn T2 +3,600.',
    '## THI CÔNG',
    '• Tấm 1100×600×100 NẰM NGANG; chia, cắt tấm: đội lắp tự bố trí.',
    '• Lên TỚI kết cấu (chủ nhà 30/11); khe đỉnh theo hãng ALC.',
    '• Lanh tô thép (L75×75×6 / hộp, KS chốt) gối ≥ 200; má < 200 → khuôn thép hộp ôm ô.',
    '• Lỗ ống: khoan/cắt tại chỗ sau khi lắp (không vẽ).',
    '• ĐO LẠI TẠI CHỖ đáy dầm/sàn, vị trí cột trước khi cắt tấm.',
    '• m² làm tròn 0,01 từng tường.',
]


# =========================================================================== TỜ BÌA
def legend_swatch(sh, x, y, kind, label, w=9.0, hh=4.0, h=1.6):
    r = box(x, y, x + w, y + hh)
    if kind == 'X':
        sh.glines(r, layer='KHONG-XAY', lw=0.4, color=RED, ls='dash')
    elif kind == 'GRID':
        C.grid_line(sh, x, y + hh / 2, x + w - 4.5, y + hh / 2)
        C.grid_bubble(sh, x + w - 2.0, y + hh / 2, 'B', r=2.0)
    elif kind == 'DOOR':
        sh.fill(r, '#ffffff', layer='KT-CUA')
        sh.glines(r, layer='KT-CUA', lw=0.35, color='#7a5230')
        sh.line(x, y, x + w / 2, y + hh, lw=0.1, color='#7a5230', ls='dash', layer='KT-CUA')
        sh.line(x + w, y, x + w / 2, y + hh, lw=0.1, color='#7a5230', ls='dash', layer='KT-CUA')
    else:
        paint(sh, r, kind, ls='dash' if kind == 'ALC_E' else '-')
    sh.text(x + w + 2.0, y + 1.0, label, h=h)


def cover_sheet():
    sh = C.Sheet('ALC-00', 'ALC-00', 'BÌA – DANH MỤC – CHÚ GIẢI – GHI CHÚ', '—')
    X0 = 24.0
    sh.text(X0, 278.0, 'BẢN VẼ VỊ TRÍ LẮP TƯỜNG ALC – TẦNG 1 & 2', h=5.0, bold=True)
    sh.text(X0, 271.0, 'Nhà Hòa Quý – lô 113-114 B2-135 · tường ngăn / tường bao mới bằng tấm ALC 1100×600×100 '
            '(1 lõi thép), xếp nằm ngang, 1 lớp dày 100', h=2.0)
    sh.text(X0, 266.6, 'Theo yêu cầu chủ nhà 30/11/2026: chỉ vị trí + kích thước khu vực lắp (không chia tấm, '
            'không vẽ lỗ ống), ALC lên tới kết cấu, chỉ tầng 1 & 2.', h=2.0, color='#1f4e79')
    sh.text(X0, 262.2, 'BẢN 7 (30/11): cửa đi 920 / cửa WC 710 · D-T2-07 phá mẩu gạch cũ W12b · bỏ dải T2-W07b-B · T1-N06 xây bịt · T1-N04 không xây · bảng m² tờ cuối · '
            'kích thước tới mặt tường/cột cũ – xây kín · chữ ≥ 1,8 mm · DXF mm thật.', h=2.0, bold=True, color=RED)
    # ---- ghi chú chung (trái)
    notes = [
        '## GHI CHÚ CHUNG',
        '1. Tấm ALC 1100×600×100, 1 lõi thép, xếp NẰM NGANG (cạnh 1100 chạy dọc tường, hàng cao 600), 1 lớp '
        'dày 100 – 1 loại tấm cho cả nhà. Bản vẽ chỉ cho VỊ TRÍ và KÍCH THƯỚC KHU VỰC LẮP; chia tấm, cắt tấm do '
        'đơn vị lắp đặt tự bố trí (không thể hiện, không đếm tấm).',
        '2. MỌI tường ALC xây mới lên TỚI KẾT CẤU phía trên: mặt dưới sàn BTCT / đáy dầm (chủ nhà 30/11 "alc '
        'tới trần luôn") – không dừng ở trần thả. Đoạn có dầm thấp hơn đáy sàn: tường hạ theo đáy dầm (xem mặt đứng).',
        '3. Tường XÂY BỊT (bịt / thu hẹp ô cũ): lắp đầy ô cũ tới đáy lanh tô cũ hiện có; giữ nguyên lanh tô và '
        'tường cũ phía trên.',
        '4. Liên kết với cột, dầm, sàn BTCT và tường gạch cũ: bằng thép góc / bát liên kết theo chỉ dẫn hãng ALC. '
        'KÍCH THƯỚC TỚI MẶT TƯỜNG/CỘT CŨ – XÂY KÍN: chỗ mô hình hở 10–50 mm, chiều dài + m² đã tính tới mặt cấu '
        'kiện gặp (T2-W08, W10, W11, W12c, W17); khe nhỏ chỗ tường cũ/kính tựa vào mặt ALC: chèn kín.',
        '5. Lanh tô trên ô cửa (khi phía trên ô còn tấm): thép góc L75×75×6 hoặc thép hộp theo hãng ALC (KS chốt), '
        'gối mỗi bên ≥ 200; má cửa < 200 → khuôn thép hộp ôm ô / gối vào cấu kiện bên cạnh.',
        '6. Lỗ ống kỹ thuật: KHOAN/CẮT TẠI CHỖ SAU KHI LẮP TẤM (không vẽ, không trừ diện tích).',
        '7. Kích thước mm; cao độ m (±0,000 = sàn hoàn thiện T1, sàn T2 +3,600). Định vị tường theo lưới trục '
        '(1*, 1, 2, 3 / A, B, C); "tim" = tim tường, "mặt" = mặt tường.',
        '8. Bản vẽ SƠ BỘ lấy từ mô hình 3D: ĐO LẠI TẠI CHỖ trước khi cắt tấm – cao độ đáy dầm/sàn, vị trí cột.',
        '9. Chủ nhà 30/11 12:35Z: T1-N06 XÂY BỊT (bịt cửa WC1 cũ tới đáy lanh tô cũ); T1-N04 KHÔNG XÂY. '
        'KHÔNG XÂY khác: T1-N07 (27/11). T2-W04, T2-W06-B là tường gạch cũ giữ lại – không lắp ALC.',
        '10. Diện tích: gross = dài × cao khu vực lắp; net = gross − ô cửa − phần cột BTCT trên tuyến tường. '
        'Làm tròn 0,01 m² từng tường (nửa lên); tổng = cộng số đã làm tròn. Chưa tính hao hụt cắt tấm.',
        '11. DXF = mm giấy A3, tỉ lệ 1:50 – đo trong CAD nhân 50. Bản mm thật (×50): dxf_T1_T2/mm_thuc/ '
        '(mặt bằng: gốc toạ độ = giao trục 1* / C).',
    ]
    text_block(sh, X0, 255.0, notes, h=2.05, width=180.0, lead=1.5)
    # ---- danh mục tờ (phải trên)
    XR_ = 212.0
    sh.text(XR_, 258.0, 'DANH MỤC BẢN VẼ', h=2.2, bold=True)
    rows = [('Số hiệu', 'Tên bản vẽ', 'Tỉ lệ')] + [(s.num, s.title, s.scale) for s in SHEETS]
    table(sh, XR_, 255.0, [16, 90, 14], rows, h=TN, rh=4.4, align=['left', 'left', 'center'])
    # ---- chú giải
    yl = 255.0 - len(rows) * 4.4 - 7.0
    sh.text(XR_, yl, 'CHÚ GIẢI', h=2.2, bold=True)
    items = [('ALC', 'Tường ALC XÂY MỚI (khu vực lắp) – tô cam gạch chéo'),
             ('BIT', 'Tường ALC XÂY BỊT ô cũ – tô xanh lưới chéo'),
             ('ALC_E', 'Khu vực lắp ALC ở mặt đứng (tô nhạt)'),
             ('GACH', 'Tường gạch hiện hữu (giữ) – xám'),
             ('COT', 'Cột BTCT hiện hữu'),
             ('BTCT_E', 'Sàn / dầm BTCT phía trên (mặt đứng)'),
             ('KINH', 'Kính / vách kính'),
             ('GEN', 'Hộp gen kỹ thuật (không phải ALC)'),
             ('X', 'KHÔNG XÂY (nét đứt đỏ)'),
             ('DOOR', 'Ô cửa để trống trong tường ALC (mặt đứng)'),
             ('GRID', 'Trục định vị')]
    for i, (k, t) in enumerate(items):
        legend_swatch(sh, XR_, yl - 7.0 - i * 5.4, k, t, h=TN)
    sh.notes = notes_fn([
        '## BẢNG DIỆN TÍCH',
        'Xem tờ cuối ALC-20 (chủ nhà 30/11: để trang tính diện tích vào sau cùng).',
        '## NGUỒN',
        'alc_walls_3011.json (mô hình 3D) + alc_walls_3011_ban2.py.',
        'Chủ nhà 27/11: bỏ T1-N07; T2-W04, T2-W06-B là tường cũ.',
        'Chủ nhà 30/11: ALC tới trần; không vẽ lỗ ống; không chia tấm; chỉ T1 & T2.',
        'Chủ nhà 30/11 12:35Z: T1-N06 xây bịt; T1-N04 không xây.',
        'Chủ nhà 30/11 13:40Z: cửa PN3 920×2200 (giữ tim); D-T2-11 710×2200.',
        'Chủ nhà 30/11 13:42Z: cửa đi 920, cửa WC 710.',
    ])
    return sh


def area_sheet():
    sh = C.Sheet('ALC-20', 'ALC-20', 'BẢNG DIỆN TÍCH KHU VỰC LẮP ALC – TẦNG 1 & 2', '—')
    X0 = 24.0
    # ---- bảng diện tích (dưới)
    yt = 270.0
    sh.text(X0, yt + 3.0, 'BẢNG DIỆN TÍCH NET KHU VỰC LẮP ALC – TẦNG 1 & 2 (m² net = đã trừ ô cửa và cột; làm tròn 0,01 từng tường; tổng = cộng '
            'số đã làm tròn)', h=2.4, bold=True)
    hdr = ('Mã tường', 'Tầng', 'Loại', 'Dài (mm)', 'Cao (mm)', 'Từ → tới (cao độ)', 'NET m²', 'Ghi chú (net = đã trừ cửa, cột)')
    cw = [24, 12, 18, 20, 24, 44, 22, 150]
    rows = [hdr]
    fills = {}
    for fl in FLOORS:
        ws = [w for w in WALLS if w['floor'] == fl]
        for w in ws:
            hmin, hmax = mm(w['height_alc']['min']), mm(w['height_alc']['max'])
            hh = n_sp(hmin) if hmin == hmax else f'{n_sp(hmin)}–{n_sp(hmax)}'
            zt = lvl(w['top']['z_min']) if abs(w['top']['z_max'] - w['top']['z_min']) < 1e-3 else \
                f'{lvl(w["top"]["z_min"])}/{lvl(w["top"]["z_max"])}'
            ft = f'{lvl(w["base"]["z_min"])} → {zt}'
            nt = []
            for o in w['openings']:
                nt.append(f'{o["id"]} {o["width_mm"]}×{mm(o["height"])}')
            for c in w['columns_in_wall']:
                nt.append(f'trừ cột {c["column"]} {c["width_mm"]}')
            if len(w['top']['segments']) > 1 and abs(w['top']['z_max'] - w['top']['z_min']) > 1e-3:
                nt.append('đỉnh hạ theo đáy dầm')
            if w['infill_lintel']:
                nt.append(f'bịt ô cũ trong {w["infill_lintel"]["host"]}, tới đáy lanh tô cũ')
            if w.get('status_label'):
                nt.append(w['status_label'].replace('XÂY BỊT – ', ''))
            if w.get('tight'):
                tg = w['tight']
                nt.append(f'tới mặt (xây kín), mô hình {n_sp(tg["model"]["length_mm"])}')
            if w['id'] == 'T2-W12c':
                nt.append('PA2: phá mẩu gạch cũ T2-W12b 450')
            a2 = w['area_2dp']
            rows.append((w['id'], fl, 'xây bịt' if is_bit(w) else 'xây mới', n_sp(w['length_mm']), hh, ft,
                         m2(a2['net_m2']), '; '.join(nt)))
        s = SUM[fl]
        fills[len(rows)] = '#f3e6d8'
        rows.append((f'TỔNG {fl}', '', f'{s["walls"]} tường', n_sp(s['length_mm']), '', '',
                     m2(s['net_m2_2dp']), f'{s["xay_moi"]} xây mới + {s["xay_bit"]} xây bịt'))
    s = SUM['T1T2']
    fills[len(rows)] = '#e9c9a8'
    rows.append(('TỔNG T1+T2', '', f'{s["walls"]} tường', n_sp(s['length_mm']), '', '', m2(s['net_m2_2dp']),
                 'chưa tính hao hụt cắt tấm; không trừ lỗ ống kỹ thuật'))
    # kiểm cộng: số hiển thị cộng khớp
    for fl in FLOORS:
        ws_ = [w for w in WALLS if w['floor'] == fl]
        for k in ('gross_m2', 'openings_m2', 'columns_m2', 'net_m2'):
            assert abs(sum(w['area_2dp'][k] for w in ws_) - SUM[fl][k + '_2dp']) < 0.005, (fl, k)
        assert sum(w['length_mm'] for w in ws_) == SUM[fl]['length_mm']
    bold_rows = (0, len(rows) - 1) + tuple(k for k in fills)
    table(sh, X0 - 2.0, yt, cw, rows, h=TN, rh=4.4,
          align=['left', 'center', 'left', 'right', 'right', 'left', 'right', 'left'],
          bold_rows=bold_rows, fills=fills)
    b1 = SUM['ban1_30_11']
    sh.notes = notes_fn([
        '## TỔNG DIỆN TÍCH NET (bản 7)',
        f'Tầng 1: {m2(SUM["T1"]["net_m2_2dp"])} m² ({SUM["T1"]["walls"]} tường)',
        f'Tầng 2: {m2(SUM["T2"]["net_m2_2dp"])} m² ({SUM["T2"]["walls"]} tường)',
        f'T1 + T2: {m2(SUM["T1T2"]["net_m2_2dp"])} m² NET',
        f'Bản 1: T1 {m2(b1["T1"]["net_m2"])} + T2 {m2(b1["T2"]["net_m2"])} m² net.',
        '## NGUỒN',
        'alc_walls_3011.json (mô hình 3D) + alc_walls_3011_ban2.py.',
        'Chủ nhà 27/11: bỏ T1-N07; T2-W04, T2-W06-B là tường cũ.',
        'Chủ nhà 30/11: ALC tới trần; không vẽ lỗ ống; không chia tấm; chỉ T1 & T2.',
        'Chủ nhà 30/11 12:35Z: T1-N06 xây bịt; T1-N04 không xây.',
        'Chủ nhà 30/11 13:40Z: cửa PN3 920×2200 (giữ tim); D-T2-11 710×2200.',
    ])
    return sh


# =========================================================================== MAIN
SHEETS = []


def build():
    global SHEETS
    t1 = [w['id'] for w in WALLS if w['floor'] == 'T1']
    t2a = ['T2-W05a', 'T2-W05b', 'T2-W08', 'T2-W10', 'T2-W11']
    t2b = ['T2-W12c', 'T2-W14a-B', 'T2-W14b', 'T2-W17', 'T2-W16b', 'T2-W16a', 'T2-W18b-B']
    assert sorted(t2a + t2b) == sorted(w['id'] for w in WALLS if w['floor'] == 'T2')
    assert t1 == ['T1-N01', 'T1-N02', 'T1-N06'], t1
    p1 = plan_sheet('T1', 'ALC-01', 'ALC-01', 2)
    p2 = plan_sheet('T2', 'ALC-02', 'ALC-02', 3)
    n1 = list(ELEV_NOTES) + ['## LƯU Ý T1',
                             'T1-N01: đoạn 200 dưới dầm T2-D1/B hạ tới +3,250.',
                             'T1-N06 XÂY BỊT (chủ nhà 30/11): bịt cửa WC1 cũ trong vách T1-E15, sàn → đáy lanh tô '
                             'cũ +2,200; giữ lanh tô / tường cũ phía trên.',
                             'T1-N04 KHÔNG XÂY (chủ nhà 30/11) – không có mặt đứng.']
    kin = '; '.join(f'{w["id"].replace("T2-", "")} {w["tight"]["model"]["length_mm"]} → {w["length_mm"]}'
                    for w in WALLS if w['floor'] == 'T2' and w.get('tight'))
    n2 = list(ELEV_NOTES) + ['## LƯU Ý T2',
                             'Cửa đi 920×2200, cửa WC 710×2200 (chủ nhà 30/11).',
                             'T2-W07b-B KHÔNG XÂY: cửa D-T2-03 920 trong ô cũ 940, chèn vữa 10 mỗi bên.',
                             'T2-W12c: PHÁ BỎ mẩu gạch cũ T2-W12b (y −7,25…−6,80); xây ALC liền 1 200, cửa D-T2-07 920 giữa; chống tạm sàn khi phá.',
                             'T2-W16a/b: ALC dừng ở mặt cột BT-8.1/A, BT-8.1/B (đã trừ m² cột).',
                             'Dài tới mặt (xây kín), mô hình → bản vẽ: ' + kin + '.']
    e1 = elev_sheets('T1', [t1], ['ALC-11'], n1)
    e2 = elev_sheets('T2', [t2a[:4], t2a[4:], t2b[:4], t2b[4:]], ['ALC-12', 'ALC-13', 'ALC-14', 'ALC-15'], n2)
    SHEETS = [None, p1, p2] + e1 + e2 + [area_sheet()]
    # bìa cần danh sách tờ → tạo tạm
    cov_stub = C.Sheet('ALC-00', 'ALC-00', 'BÌA – DANH MỤC – CHÚ GIẢI – GHI CHÚ', '—')
    SHEETS[0] = cov_stub
    cov = cover_sheet()
    SHEETS[0] = cov
    tot = len(SHEETS)
    for i, s in enumerate(SHEETS):
        s.idx, s.total = i + 1, tot
        frame(s, getattr(s, 'notes', None))
    return SHEETS


def dxf_mm(sh, path):
    """DXF mm thật: toàn tờ ×50 (1:50); mặt bằng dời gốc để toạ độ = toạ độ mô hình mm (trục 1* x=0, trục C y=0)"""
    from shapely import affinity
    import ezdxf
    f = 50.0
    v = getattr(sh, 'view', None)
    if v is not None:
        dx, dy = -v.ox * f + v.h0 * 1000.0, -v.oy * f + v.v0 * 1000.0
    else:
        dx = dy = 0.0
    t = C.Sheet(sh.num, sh.code, sh.title, sh.scale, subtitle=sh.subtitle)
    for p in sh.prims:
        q = dict(p)
        k = p['kind']
        if k == 'pl':
            q['pts'] = p['pts'] * f + [dx, dy]
        elif k == 'fill':
            q['poly'] = affinity.affine_transform(p['poly'], [f, 0, 0, f, dx, dy])
        elif k == 'dots':
            q['xy'] = p['xy'] * f + [dx, dy]
            q['r'] = p['r'] * f
        elif k == 'circle':
            q['x'], q['y'], q['r'] = p['x'] * f + dx, p['y'] * f + dy, p['r'] * f
        elif k == 'text':
            q['x'], q['y'], q['h'] = p['x'] * f + dx, p['y'] * f + dy, p['h'] * f
        t.prims.append(q)
    C.render_dxf(t, path)
    doc = ezdxf.readfile(str(path))
    doc.header['$LTSCALE'] = f
    doc.saveas(str(path))


def render(sheets, only=None):
    OUT_PNG.mkdir(exist_ok=True)
    OUT_DXF.mkdir(exist_ok=True)
    (OUT_DXF / 'mm_thuc').mkdir(exist_ok=True)
    with PdfPages(OUT_PDF) as pdf:
        for s in sheets:
            fig = C.render_mpl(s)
            pdf.savefig(fig)
            fig.savefig(OUT_PNG / f'{s.num}.png', dpi=DPI)
            plt.close(fig)
            C.render_dxf(s, OUT_DXF / f'{s.num}.dxf')
            if s.scale == '1:50':
                dxf_mm(s, OUT_DXF / 'mm_thuc' / f'{s.num}_mm.dxf')
            print('ok', s.num, len(s.prims))
        d = pdf.infodict()
        d['Title'] = TITLE_PROJ
        d['Subject'] = 'Vị trí + kích thước khu vực lắp tường ALC T1 & T2 – sơ bộ, đo lại tại chỗ'
        d['Author'] = 've_alc_T1_T2.py'


if __name__ == '__main__':
    render(build())
