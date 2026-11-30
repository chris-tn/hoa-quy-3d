# -*- coding: utf-8 -*-
"""
wc_draw.py – vẽ bản vẽ bố trí 4 WC căn hộ A, D, E, G (FOTARI + gạch terrazzo 300×600 sàn + tường cao 2,7 m, bỏ kính – R4 26/11)
từ 3d/work/wc5/wc_layout.json. WC B giữ nguyên (chủ nhà 26/11 – kept_wcs): không có tờ riêng, chỉ ghi trên bìa.

Ra:  ban_ve/WC_<X>.png        A3 ngang 200 dpi: (a) mặt bằng thiết bị 1:20, (b) mặt bằng lát gạch 1:20,
                              (c) mặt đứng 1:40 + bảng ký hiệu, kiểm tra, cao độ, ghi chú, khung tên
     ban_ve/WC_<X>_phone.png  (a)+(b) cạnh nhau, rộng 1600 px, chữ to cho điện thoại
     bo_tri_4_WC.pdf          bìa (4 mặt bằng nhỏ + WC B giữ nguyên + khối lượng + chi phí) + 1 trang / WC (font TrueType, tìm chữ được)
Chạy: python3 tools/wc_draw.py   (cần matplotlib + shapely)
"""
import json, os, math, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Ellipse
from matplotlib.backends.backend_pdf import PdfPages
from shapely.geometry import box, Polygon, Point, LineString
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
D = json.load(open(os.path.join(ROOT, 'wc_layout.json'), encoding='utf-8'))
OUTD = os.path.join(ROOT, 'ban_ve')
os.makedirs(OUTD, exist_ok=True)
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['pdf.fonttype'] = 42          # TrueType – PDF giữ dấu tiếng Việt, tìm chữ được
plt.rcParams['hatch.linewidth'] = 0.5
A3W, A3H = 420.0, 297.0
PTMM = 72.0 / 25.4

C_ALC = '#e9e9e9'; C_BRICK = '#d9b99b'; C_BOX = '#f6c28b'; C_PAR = '#c8a27a'
C_CUT = '#fde4c8'; C_DIAG = '#f8cfcf'; C_FULL = '#ffffff'; C_GLASS = '#5aa9e6'
C_RED = '#c0392b'; C_BLUE = '#1f5f9e'; C_GREY = '#777777'; C_FX = '#222222'; C_WASTE = '#8d5524'; C_GREEN = '#2e7d32'


def vn(v, nd=2):
    s = ('%.' + str(nd) + 'f') % v
    return s.replace('.', ',').replace('-', '−')


def pct(v):
    t = ('%.2f' % v).rstrip('0').rstrip('.')
    return t.replace('.', ',')


def lvl(v):
    return ('+' if v >= 0 else '−') + vn(abs(v), 3)


def sg(v):
    r = round(v)
    return '±0' if r == 0 else ('%+d' % r).replace('-', '−')


def sg1(v):
    """mm có 1 số lẻ khi cần (−12,5)"""
    if abs(v - round(v)) < 0.05:
        return sg(v)
    return ('+' if v > 0 else '−') + vn(abs(v), 1)


def fmm(v):
    return '%d' % round(v)


class V:
    """mô hình (m) → giấy (mm)"""
    def __init__(self, ox, oy, scale, h0, v0):
        self.ox, self.oy, self.k, self.h0, self.v0 = ox, oy, 1000.0 / scale, h0, v0
        self.scale = scale

    def P(self, x, y):
        return (self.ox + (x - self.h0) * self.k, self.oy + (y - self.v0) * self.k)

    def pts(self, ps):
        return [self.P(x, y) for x, y in ps]


class Pen:
    def __init__(self, ax, fs=1.0):
        self.ax, self.fs = ax, fs

    def text(self, x, y, s, h=2.2, ha='center', va='center', color='k', bold=False, rot=0, bg=None, z=8, italic=False, alpha=0.9):
        kw = dict(fontsize=h * PTMM * self.fs, ha=ha, va=va, color=color, rotation=rot, zorder=z,
                  fontweight='bold' if bold else 'normal', style='italic' if italic else 'normal')
        if bg:
            kw['bbox'] = dict(boxstyle='square,pad=0.12', fc=bg, ec='none', alpha=alpha)
        return self.ax.text(x, y, s, **kw)

    def line(self, pts, lw=0.25, color='k', ls='-', z=4, alpha=1.0):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, lw=lw * PTMM, color=color, ls=ls, zorder=z, solid_capstyle='butt', alpha=alpha)

    def poly(self, pts, fc='none', ec='k', lw=0.25, hatch=None, z=3, ls='-', alpha=1.0):
        p = MPoly(pts, closed=True, fc=fc, ec=ec, lw=lw * PTMM, hatch=hatch, zorder=z, ls=ls, alpha=alpha)
        self.ax.add_patch(p)

    def rect(self, x0, y0, x1, y1, **kw):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **kw)

    def circle(self, x, y, r, fc='none', ec='k', lw=0.25, z=5, ls='-'):
        self.ax.add_patch(Circle((x, y), r, fc=fc, ec=ec, lw=lw * PTMM, zorder=z, ls=ls))

    def ell(self, x, y, w, h, ang=0, fc='none', ec='k', lw=0.25, z=5):
        self.ax.add_patch(Ellipse((x, y), w, h, angle=ang, fc=fc, ec=ec, lw=lw * PTMM, zorder=z))

    def tag(self, x, y, n, r=2.0, color=C_BLUE):
        self.circle(x, y, r, fc='white', ec=color, lw=0.3, z=9)
        self.text(x, y, str(n), h=r * 1.05 / self.fs, color=color, bold=True, z=10)

    def arrow(self, x0, y0, dx, dy, color=C_BLUE, w=0.35, hw=1.6, z=7):
        self.ax.annotate('', xy=(x0 + dx, y0 + dy), xytext=(x0, y0),
                         arrowprops=dict(arrowstyle='-|>,head_length=%.2f,head_width=%.2f' % (hw * 0.5 * self.fs ** 0.5, hw * 0.3 * self.fs ** 0.5),
                                         color=color, lw=w * PTMM), zorder=z)


def deep_point(poly):
    lo, hi = 0.0, 0.5
    best = poly.representative_point()
    for _ in range(14):
        mid = (lo + hi) / 2
        q = poly.buffer(-mid, join_style=2)
        if q.is_empty:
            hi = mid
        else:
            lo = mid
            parts = iter_polys(q)
            if parts:
                big = max(parts, key=lambda p_: p_.area)
                best = big.centroid if big.contains(big.centroid) else big.representative_point()
    return best, lo


def iter_polys(g):
    if g.is_empty:
        return []
    if g.geom_type == 'Polygon':
        return [g]
    return [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']


# ------------------------------------------------------------------ kích thước
def dim(pen, v, kind, at, a, b, txt=None, h=2.0, color='k', side=1, tpos=None):
    """kind 'h': đường kích thước ngang tại y=at từ x=a→b (toạ độ mô hình); 'v': dọc tại x=at"""
    if kind == 'h':
        p0, p1 = v.P(a, at), v.P(b, at)
    else:
        p0, p1 = v.P(at, a), v.P(at, b)
    pen.line([p0, p1], lw=0.18, color=color, z=6)
    t = 0.8 * pen.fs ** 0.5
    for p in (p0, p1):
        pen.line([(p[0] - t, p[1] - t), (p[0] + t, p[1] + t)], lw=0.35, color=color, z=6)
    s = txt if txt is not None else fmm(abs(b - a) * 1000)
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    if tpos is not None:
        tx, ty = v.P(*tpos[:2])
        pen.text(tx, ty, s, h=h, color=color, ha=tpos[2] if len(tpos) > 2 else 'center', bg='white', z=7)
        return
    if kind == 'h':
        pen.text(mx, my + side * 1.5 * pen.fs, s, h=h, color=color, va='center', bg='white', z=7)
    else:
        pen.text(mx + side * 1.5 * pen.fs, my, s, h=h, color=color, rot=90, va='center', bg='white', z=7)


# ------------------------------------------------------------------ nền: tường, hộp, cửa, kính
def window(w, pad=0.40, door=True):
    b = Polygon(w['room_poly']).bounds
    g = box(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
    if door:
        dr = w['context']['door']
        hx, hy = dr['hinge']
        L = dr['leaf'] / 1000.0
        cd, od = dr['closed_dir'], dr['open_dir']
        pts = [(hx, hy), (hx + cd[0] * L, hy + cd[1] * L), (hx + od[0] * L, hy + od[1] * L), (hx + (cd[0] + od[0]) * L, hy + (cd[1] + od[1]) * L)]
        sw = Polygon(pts).envelope.buffer(0.06, join_style=2)
        g = g.union(sw)
    return g.envelope


def draw_context(pen, v, w, win, tiles=False, small=False):
    ctx = w['context']
    room = Polygon(w['room_poly'])
    for wl in ctx['walls']:
        r = box(*wl['rect'])
        for op in wl['openings']:
            if op['cls'] == 'D':
                s0, s1 = sorted(op['s'])
                if wl['axis'] == 'x':
                    r = r.difference(box(s0, wl['rect'][1] - 0.01, s1, wl['rect'][3] + 0.01))
                else:
                    r = r.difference(box(wl['rect'][0] - 0.01, s0, wl['rect'][2] + 0.01, s1))
        r = r.intersection(win).difference(room)
        for p in iter_polys(r):
            kind = wl['kind']
            if kind == 'hộp gen':
                continue
            fc, hatch = (C_BRICK, '////') if kind.startswith('gạch') else (C_ALC, '....')
            pen.poly(v.pts(list(p.exterior.coords)), fc=fc, ec='#333333', lw=0.35, hatch=hatch, z=2)
        for op in wl['openings']:
            if op['cls'] in ('V', 'W') and op.get('sill', 0) > 1.2:
                s0, s1 = sorted(op['s'])
                if wl['axis'] == 'y':
                    xm = (wl['rect'][0] + wl['rect'][2]) / 2
                    pen.line([v.P(xm, s0), v.P(xm, s1)], lw=0.5, color=C_BLUE, ls='--', z=5)
                    if not tiles and not small:
                        pen.text(*v.P(xm - 0.085, (s0 + s1) / 2), '%s bệ +%s' % (op['id'], vn(op['sill'])), h=1.5, rot=90, color=C_BLUE, z=7, bg='white')
                else:
                    ym = (wl['rect'][1] + wl['rect'][3]) / 2
                    pen.line([v.P(s0, ym), v.P(s1, ym)], lw=0.5, color=C_BLUE, ls='--', z=5)
    for cl in ctx['columns']:
        r = box(*cl['box']).intersection(win)
        for p in iter_polys(r):
            pen.poly(v.pts(list(p.exterior.coords)), fc='#555555', ec='k', lw=0.3, z=2)
    if 'parapet' in ctx:
        pr = box(*ctx['parapet']['rect'])
        pen.poly(v.pts(list(pr.exterior.coords)), fc=C_PAR, ec='#6b4a2b', lw=0.3, hatch='xx', z=3)
        if 'infill' in ctx['parapet']:
            fi = box(*ctx['parapet']['infill'])
            pen.poly(v.pts(list(fi.exterior.coords)), fc='#e8d5c0', ec='#6b4a2b', lw=0.3, hatch='..', z=3)
    if 'shaft' in ctx:
        sr = box(*ctx['shaft']['rect'])
        pen.poly(v.pts(list(sr.exterior.coords)), fc=C_BOX, ec='#b35c00', lw=0.35, hatch='\\\\', z=3)
        c = sr.centroid
        if not tiles and not small:
            pen.text(*v.P(c.x, c.y), 'hộp gen', h=1.5, color='#7a3d00', bg=C_BOX, z=8)
    if 'falsewall' in ctx:
        fr = box(*ctx['falsewall']['rect'])
        pen.poly(v.pts(list(fr.exterior.coords)), fc='#cfcfcf', ec='k', lw=0.35, hatch='///', z=3)
        if not tiles and not small:
            c = fr.centroid
            pen.text(*v.P(c.x - 0.12, c.y - 0.13), 'hộp ốp 70 cao 1,00', h=1.4, color='#333333', bg='white', z=8)
    if 'glass_old' in ctx and not small and not tiles:
        for i_, g in enumerate(ctx['glass_old']):
            pen.line(v.pts(g), lw=0.5, color='#9fc8e8', ls=(0, (2, 1.5)), z=5)
            (gx0, gy0), (gx1, gy1) = g
            vert = abs(gx0 - gx1) < 1e-6
            mx_, my_ = (gx0 + gx1) / 2, (gy0 + gy1) / 2
            pen.text(*v.P(mx_ + (0.035 if vert else 0), my_ + (0 if vert else 0.035)), 'kính cũ – bỏ', h=1.2, color='#5d8fb8', rot=90 if vert else 0, z=7, bg='white', alpha=0.8)
    gd = ctx.get('glass_door')
    for g in ctx['glass']:
        if gd:
            hx, hy = gd['hinge']
            L = gd['leaf']
            cd, od = gd['closed'], gd['open']
            pen.line([v.P(hx, hy), v.P(hx + cd[0] * L, hy + cd[1] * L)], lw=1.1, color=C_GLASS, z=6)
            arc = [(hx + L * math.cos(math.atan2(cd[1], cd[0]) + (math.atan2(od[1], od[0]) - math.atan2(cd[1], cd[0])) * t / 30),
                    hy + L * math.sin(math.atan2(cd[1], cd[0]) + (math.atan2(od[1], od[0]) - math.atan2(cd[1], cd[0])) * t / 30)) for t in range(31)]
            pen.line(v.pts(arc), lw=0.25, color=C_GLASS, ls=(0, (3, 2)), z=6)
            pen.line([v.P(hx, hy), v.P(hx + od[0] * L, hy + od[1] * L)], lw=0.4, color=C_GLASS, z=6)
        else:
            pen.line(v.pts(g), lw=1.1, color=C_GLASS, z=6)
    dr = ctx['door']
    hx, hy = dr['hinge']
    L = dr['leaf'] / 1000.0
    od, cd = dr['open_dir'], dr['closed_dir']
    pen.line([v.P(hx, hy), v.P(hx + od[0] * L, hy + od[1] * L)], lw=0.5, color='k', z=6)
    a0 = math.atan2(cd[1], cd[0])
    a1 = math.atan2(od[1], od[0])
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    arc = [(hx + L * math.cos(a0 + da * t / 30), hy + L * math.sin(a0 + da * t / 30)) for t in range(31)]
    pen.line(v.pts(arc), lw=0.2, color='k', ls=(0, (3, 2)), z=6)


def fx_by(w, key):
    for f in w['fixtures']:
        if f['key'] == key:
            return f


def draw_waste(pen, v, w, small=False):
    ws = w.get('waste') or {}
    for bx in ws.get('boxes', []):
        pen.rect(*v.P(bx[0], bx[1]), *v.P(bx[2], bx[3]), fc='#efe3d3', ec=C_WASTE, lw=0.35, hatch='xx', z=4)
    for ln in ws.get('lines', []):
        pen.line(v.pts(ln), lw=0.6, color=C_WASTE, ls=(0, (4, 1.5)), z=5)
    for (x, y, dd, ref) in ws.get('cores', []):
        pen.circle(*v.P(x, y), dd / 2 * v.k, fc='none', ec=C_WASTE, lw=0.45, z=8)
        pen.line([v.P(x - dd / 2, y), v.P(x + dd / 2, y)], lw=0.2, color=C_WASTE, z=8)
        pen.line([v.P(x, y - dd / 2), v.P(x, y + dd / 2)], lw=0.2, color=C_WASTE, z=8)


def draw_fixtures(pen, v, w, small=False):
    t = fx_by(w, 'bon_cau')
    b = t['box']
    fxd, fyd = t['facing']
    if fxd != 0:
        back = b[0] if fxd > 0 else b[3]
        tank = (back, b[1], back + fxd * 0.19, b[4])
        pen.rect(*v.P(tank[0], tank[1]), *v.P(tank[2], tank[3]), fc='white', ec=C_FX, lw=0.4, z=5)
        cx = back + fxd * (0.19 + 0.23)
        pen.ell(*v.P(cx, (b[1] + b[4]) / 2), 0.46 * v.k, 0.34 * v.k, fc='white', ec=C_FX, lw=0.4, z=5)
        pen.ell(*v.P(cx + fxd * 0.02, (b[1] + b[4]) / 2), 0.30 * v.k, 0.22 * v.k, fc='none', ec=C_FX, lw=0.25, z=5)
    else:
        back = b[1] if fyd > 0 else b[4]
        tank = (b[0], back, b[3], back + fyd * 0.19)
        pen.rect(*v.P(tank[0], tank[1]), *v.P(tank[2], tank[3]), fc='white', ec=C_FX, lw=0.4, z=5)
        cy = back + fyd * (0.19 + 0.23)
        pen.ell(*v.P((b[0] + b[3]) / 2, cy), 0.34 * v.k, 0.46 * v.k, fc='white', ec=C_FX, lw=0.4, z=5)
        pen.ell(*v.P((b[0] + b[3]) / 2, cy + fyd * 0.02), 0.22 * v.k, 0.30 * v.k, fc='none', ec=C_FX, lw=0.25, z=5)
    e = t['envelope']
    pen.rect(*v.P(e[0], e[1]), *v.P(e[3], e[4]), fc='none', ec=C_GREY, lw=0.15, ls=(0, (1, 1.5)), z=5)
    dx, dy = t['drain']
    pen.circle(*v.P(dx, dy), 0.055 * v.k, fc='#8b5a2b', ec='k', lw=0.2, z=6)
    draw_waste(pen, v, w, small)
    c = fx_by(w, 'ban_da')['box']
    pen.rect(*v.P(c[0], c[1]), *v.P(c[3], c[4]), fc='#e6e6e6', ec=C_FX, lw=0.45, z=4, alpha=0.92)
    l = fx_by(w, 'lavabo')['box']
    pen.rect(*v.P(l[0], l[1]), *v.P(l[3], l[4]), fc='white', ec=C_FX, lw=0.4, z=5)
    pen.rect(*v.P(l[0] + 0.03, l[1] + 0.03), *v.P(l[3] - 0.03, l[4] - 0.03), fc='none', ec=C_FX, lw=0.2, z=5)
    tp = fx_by(w, 'voi')['point']
    pen.circle(*v.P(tp[0], tp[1]), 0.022 * v.k, fc=C_FX, ec=C_FX, z=6)
    g = fx_by(w, 'guong')['box']
    pen.rect(*v.P(g[0], g[1]), *v.P(g[3], g[4]), fc='#555555', ec='#555555', lw=0.2, z=6)
    s = fx_by(w, 'sen_cay')
    m = s['box']
    pen.rect(*v.P(m[0], m[1]), *v.P(m[3], m[4]), fc='#cccccc', ec=C_FX, lw=0.35, z=6)
    hd = s['head']
    ct = s['column_top']
    pen.line([v.P(ct[0], ct[1]), v.P(hd[0], hd[1])], lw=0.6, color='#555555', z=6)
    pen.circle(*v.P(hd[0], hd[1]), 0.11 * v.k, fc='none', ec='#555555', lw=0.3, ls=(0, (2, 1)), z=6)
    for k_, col in (('hot', C_RED), ('cold', C_BLUE)):
        o = s['outlets'][k_]
        pen.circle(*v.P(o[0], o[1]), 0.015 * v.k, fc=col, ec=col, z=7)
    p = fx_by(w, 'pheu')['box']
    pen.rect(*v.P(p[0], p[1]), *v.P(p[3], p[4]), fc='#9ad19a', ec='k', lw=0.3, z=6)
    pen.line([v.P(p[0], p[1]), v.P(p[3], p[4])], lw=0.2, z=7)
    pen.line([v.P(p[0], p[4]), v.P(p[3], p[1])], lw=0.2, z=7)
    r = fx_by(w, 'mang_khan')['box']
    pen.rect(*v.P(r[0], r[1]), *v.P(r[3], r[4]), fc='none', ec=C_GREEN, lw=0.4, ls=(0, (3, 1.5)), z=6)
    hb = fx_by(w, 'binh_nl')['box']
    pen.rect(*v.P(hb[0], hb[1]), *v.P(hb[3], hb[4]), fc='none', ec='#c62828', lw=0.4, ls=(0, (3, 1.5)), z=6)
    for rr in w.get('risers', []):
        if rr['kind'] == 'ngưng' and rr['z'][1] - rr['z'][0] > 1.0 and 'nổi' in rr['label']:
            fa = w['context']['faces'][rr['face']]
            px, py = (fa[1] + fa[2] * 0.06, rr['s']) if fa[0] == 'x' else (rr['s'], fa[1] + fa[2] * 0.06)
            pen.circle(*v.P(px, py), 0.0135 * v.k, fc=C_GREEN, ec='k', lw=0.2, z=8)
    vt = fx_by(w, 'van_t')
    pen.circle(*v.P(vt['point'][0], vt['point'][1]), 0.025 * v.k, fc='#ffd400', ec='k', lw=0.25, z=7)
    hp = vt['holder']
    pen.rect(*v.P(hp[0] - 0.025, hp[1] - 0.025), *v.P(hp[0] + 0.025, hp[1] + 0.025), fc='#ffffff', ec='k', lw=0.3, z=7)


def fixture_tags(pen, v, w, r=1.9):
    K = w['key']
    pos = {}
    for f in w['fixtures']:
        if 'box' in f:
            b = f['box']
            pos[f['no']] = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2)
        else:
            pos[f['no']] = tuple(f['point'][:2])
    pos.update(TAGS.get(K, {}))
    for n, (x, y) in pos.items():
        pen.tag(*v.P(x, y), n, r=r)


TAGS = {
    'A': {1: (0.66, -4.56), 2: (0.25, -4.80), 3: (1.25, -4.12), 4: (1.40, -4.58), 5: (1.80, -4.28), 6: (1.98, -4.15),
          7: (2.18, -4.03), 8: (2.38, -3.99), 9: (0.27, -4.36), 10: (0.66, -4.86)},
    'B': {1: (1.39, -9.30), 2: (1.64, -9.62), 3: (0.80, -9.72), 4: (0.47, -9.27), 5: (0.55, -8.68), 6: (0.40, -8.45),
          7: (0.27, -8.30), 8: (0.25, -8.60), 9: (1.14, -9.70), 10: (0.32, -9.18)},
    'D': {1: (0.62, -4.48), 2: (0.93, -4.76), 3: (0.58, -3.72), 4: (0.71, -4.20), 5: (1.28, -4.58), 6: (1.42, -4.66),
          7: (1.70, -4.84), 8: (1.80, -4.89), 9: (1.29, -3.68), 10: (0.70, -4.84)},
    'E': {1: (6.25, -8.60), 2: (6.52, -8.30), 3: (6.45, -9.36), 4: (5.77, -9.40), 5: (6.30, -8.08), 6: (6.42, -7.81),
          7: (6.53, -7.64), 8: (6.55, -7.99), 9: (5.37, -8.55), 10: (5.57, -9.70)},
    'G': {1: (7.20, -9.30), 2: (6.93, -9.62), 3: (6.97, -8.62), 4: (7.22, -8.84), 5: (8.32, -9.42), 6: (8.05, -9.56),
          7: (7.88, -9.70), 8: (8.25, -9.74), 9: (8.69, -9.47), 10: (7.19, -9.68)},
}

# ('h', y, x0, x1, nhãn, tpos) / ('v', x, y0, y1, ...) – mm tới MẶT TƯỜNG THÔ (mô hình); * = tới mặt ốp 20
DIMS = {
    'A': [('h', -5.33, 0.15, 2.75, None), ('v', -0.12, -4.975, -3.89, None),
          ('h', -3.64, 0.15, 0.48, 'tâm xả 330 (310*)', (0.30, -3.54)), ('h', -3.64, 0.48, 1.25, None), ('h', -3.64, 1.25, 1.65, None),
          ('h', -3.64, 1.65, 2.075, None), ('h', -3.64, 2.075, 2.75, None),
          ('v', 0.92, -4.975, -4.56, None), ('v', 0.92, -4.56, -4.24, None), ('v', 1.52, -4.975, -4.45, None),
          ('h', -4.40, 1.725, 2.425, 'bàn đá 700')],
    'B': [('h', -10.20, 0.15, 1.80, None), ('v', -0.13, -9.85, -8.00, None),
          ('v', 1.70, -9.85, -9.45, 'tâm xả 400 (310*)', (1.66, -9.00, 'right')), ('h', -8.93, 1.03, 1.39, None), ('h', -8.93, 1.39, 1.80, None),
          ('h', -10.05, 0.15, 0.59, None), ('h', -10.05, 0.59, 0.80, None), ('h', -10.05, 0.80, 1.80, None),
          ('v', 0.76, -8.77, -8.42, None), ('v', 0.76, -8.42, -8.00, None), ('v', 1.95, -8.75, -8.05, 'cửa 700')],
    'D': [('h', -5.30, 0.125, 2.37, None), ('v', -0.12, -4.95, -3.55, None),
          ('v', 0.86, -4.95, -4.62, 'tâm xả 330 (310*)', (0.89, -4.55, 'left')), ('h', -4.38, 0.20, 0.62, None), ('h', -4.38, 0.62, 1.20, None),
          ('h', -5.15, 0.125, 1.20, None), ('h', -5.15, 1.20, 1.55, None), ('h', -5.15, 1.55, 1.90, None), ('h', -5.15, 1.90, 2.37, None),
          ('h', -3.38, 0.125, 0.58, None), ('h', -3.38, 0.58, 2.37, None), ('v', 0.30, -4.10, -3.55, None), ('h', -3.85, 0.20, 0.50, None, (0.35, -3.80))],
    'E': [('h', -10.15, 5.26, 6.66, None), ('v', 5.03, -9.875, -7.35, None),
          ('h', -8.88, 6.33, 6.66, 'tâm xả 330 (310*)', (6.30, -8.93, 'right')), ('v', 5.85, -9.00, -8.60, None), ('v', 5.85, -8.60, -8.16, None),
          ('v', 6.90, -7.46, -7.35, None, (7.00, -7.40, 'left')), ('v', 6.90, -8.16, -7.46, None), ('v', 6.90, -8.60, -8.16, None),
          ('v', 6.90, -9.36, -8.60, None), ('v', 6.90, -9.875, -9.36, None), ('h', -9.60, 5.26, 5.60, None, (5.43, -9.66))],
    'G': [('h', -10.15, 6.76, 8.80, None), ('v', 6.54, -9.875, -8.30, None),
          ('v', 7.46, -9.80, -9.47, 'tâm xả 330 (310*)', (7.45, -9.17, 'left')), ('h', -9.05, 6.76, 7.20, None), ('h', -9.05, 7.20, 7.70, None),
          ('h', -9.24, 7.70, 8.05, None), ('h', -9.24, 8.05, 8.80, None), ('v', 6.62, -8.62, -8.30, None),
          ('h', -8.48, 6.76, 7.14, None, (6.95, -8.43)), ('v', 7.35, -8.72, -8.30, None)],
}


def plan_fixtures(pen, v, w, win, small=False):
    draw_context(pen, v, w, win, small=small)
    for z in w['context']['zone']:
        pen.poly(v.pts(z), fc='#e3f1fb', ec='#7fb3d5', lw=0.2, ls=(0, (2, 1)), z=1)
    draw_fixtures(pen, v, w, small)
    if not small:
        for d_ in DIMS[w['key']]:
            kind, at, a, b, txt = d_[:5]
            dim(pen, v, kind, at, a, b, txt=txt, h=1.8, tpos=d_[5] if len(d_) > 5 else None)
        for (tx, ty, s, ha, rot) in PLANNOTE.get(w['key'], []):
            pen.text(*v.P(tx, ty), s, h=1.35, ha=ha, color=C_WASTE, bg='white', z=9, rot=rot)
    fixture_tags(pen, v, w, r=1.9 if not small else 1.6)


PLANNOTE = {
    'A': [(1.72, -4.60, 'ống lavabo Ø42 (MEP) đi 170 mm\ntrong lớp cán khu tắm → lõi LK2-03', 'left', 0),
          (0.26, -5.17, 'van T x 0,25 · móc vòi xịt x 0,62 (tường T2-W05a)', 'left', 0)],
    'B': [(0.62, -8.30, 'LK2-09', 'left', 0)],
    'D': [(1.30, -4.32, 'chậu trên lõi LK3-03 – ke đông bắt cột C5', 'left', 0)],
    'E': [(6.17, -8.28, 'hộp 100×100 ống lavabo → LK3-09', 'right', 0)],
    'G': [(7.25, -10.035, '↑ ống lavabo Ø42 xuống sàn tại (7,85; −9,62), đi trong lớp lấp sê nô → LK3-16', 'left', 0)],
}


# ------------------------------------------------------------------ (b) mặt bằng lát gạch
def plan_tiles(pen, v, w, win, small=False, label_h=1.7, corners=True, door_spot=True, gdims=True, slope_txt=True, phone=False):
    tile = w['tile']
    draw_context(pen, v, w, win, tiles=True, small=small)
    cells = {c['id']: c for c in tile['cells']}
    for p in tile['pieces']:
        c = cells[p['cell']]
        fc = C_DIAG if c['diag'] else (C_FULL if c['kind'] == 'full' else C_CUT)
        pen.poly(v.pts(p['poly']), fc=fc, ec='none', lw=0, z=2)
    for c in tile['cells']:
        pen.poly(v.pts(c['poly']), fc='none', ec='#555555', lw=0.3, z=3)
    dx, dy = tile['start_point']
    fp = unary_union([Polygon(q) for q in w['floor_poly']])
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        ln = LineString([(dx, dy), (dx + sx * 5, dy + sy * 5)]).intersection(fp)
        for g in ([ln] if ln.geom_type == 'LineString' else getattr(ln, 'geoms', [])):
            if g.geom_type == 'LineString' and g.length > 0:
                pen.line(v.pts(list(g.coords)), lw=0.45, color=C_RED, ls=(0, (4, 2)), z=5)
    dc = None
    for wl in w['context']['walls']:
        for op in wl['openings']:
            if op['cls'] == 'D':
                s0, s1 = sorted(op['s'])
                r = (s0, wl['rect'][1], s1, wl['rect'][3]) if wl['axis'] == 'x' else (wl['rect'][0], s0, wl['rect'][2], s1)
                pen.rect(*v.P(r[0], r[1]), *v.P(r[2], r[3]), fc='#a8a8a8', ec='k', lw=0.3, hatch='....', z=4)
                dc = (r, wl['axis'])
    if 'alc_strip' in w['context'] and not small:
        st = w['context']['alc_strip']
        b = fp.bounds
        pen.line([v.P(st['x0'], b[1]), v.P(st['x0'], b[3])], lw=0.35, color='#6a1b9a', ls=(0, (6, 2, 1, 2)), z=6)
        if not phone:
            pen.text(*v.P(st['x0'] + 0.035, (b[1] + b[3]) / 2 + 0.02), 'mép tấm ALC x 8,10 – dán lưới chống thấm', h=1.3, rot=90, color='#6a1b9a', bg='white', z=9)
    for c in ([] if small else tile['cells']):
        poly = Polygon(c['poly'])
        tdim = '%d×%d' % (c['w_mm'], c['h_mm'])
        if c['kind'] == 'full':
            txt = tdim
        elif c.get('whole_tile') and c['diag'] and c.get('drain_notch', '') and 'khoét' in (c.get('drain_notch') or ''):
            txt = tdim + '\ncắt 4 mảnh'
        elif c.get('whole_tile') and c['diag']:
            txt = tdim + '\ncắt chéo'
        elif c.get('whole_tile') and c['shape'] != 'rect':
            txt = tdim + '\nkhấc'
        else:
            txt = '%d×%d' % (c['w_mm'], c['h_mm'])
            if c['shape'] != 'rect':
                txt += '\nkhấc'
            if c['diag']:
                txt += '\ncắt chéo'
        if c['diag']:
            subs = [Polygon(p['poly']) for p in tile['pieces'] if p['cell'] == c['id']]
            big = max(subs, key=lambda q: q.area)
            pt, r_ = deep_point(big)
        else:
            pt, r_ = deep_point(poly)
        bb = poly.bounds
        ww, hh = bb[2] - bb[0], bb[3] - bb[1]
        rot = 90 if hh > ww * 1.3 else 0
        OFF = (TILEOFF_P if phone else TILEOFF).get(w['key'], {}).get(c['id'], (0, 0))
        lines = txt.split('\n')
        along = (hh if rot else ww) * v.k * 0.90
        across = (ww if rot else hh) * v.k * 0.90
        hl = label_h
        wtxt = max(len(l_) for l_ in lines) * 0.62 * hl * pen.fs
        htxt = len(lines) * 1.25 * hl * pen.fs
        f_ = min(1.0, along / wtxt, across / htxt)
        pen.text(*v.P(pt.x + OFF[0], pt.y + OFF[1]), txt, h=hl * max(f_, 0.75), color='#5a3200' if c['kind'] == 'cut' else '#777777', rot=rot, z=8,
                 bg=('#ffffff' if phone else None), alpha=0.65, bold=c['kind'] == 'cut' and not small)
    p = fx_by(w, 'pheu')['box']
    pen.rect(*v.P(p[0], p[1]), *v.P(p[3], p[4]), fc='#9ad19a', ec='k', lw=0.35, z=7)
    pen.ax.plot(*v.P(dx, dy), marker='*', ms=(5 if small else 8) * pen.fs ** 0.8, color=C_RED, zorder=11, mec='k', mew=0.4)
    sl = w['levels']['slope_pct']
    st = 'i=%s%%' % pct(sl)
    off = 0.15 if tile['mode'] == 'center' else 0.0
    for (ux, uy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ray = LineString([(dx, dy), (dx + ux * 5, dy + uy * 5)]).intersection(fp)
        segs = [g for g in ([ray] if ray.geom_type == 'LineString' else getattr(ray, 'geoms', [])) if g.geom_type == 'LineString']
        if not segs:
            continue
        Lr = max(Point(dx, dy).distance(Point(q)) for g in segs for q in g.coords)
        if Lr < 0.30:
            continue
        d1 = min(Lr - 0.09, 0.50)
        d0 = 0.20 if off else 0.13
        px, py = -uy * off, ux * off
        a0 = v.P(dx + ux * d1 + px, dy + uy * d1 + py)
        a1 = v.P(dx + ux * d0 + px, dy + uy * d0 + py)
        pen.arrow(a0[0], a0[1], a1[0] - a0[0], a1[1] - a0[1], color=C_BLUE, w=0.5, hw=1.3)
        if not small and slope_txt:
            so = SLOPETXT.get(w['key'], 0.06)
            tx, ty = v.P(dx + ux * (d1 - 0.02) + px + abs(uy) * so, dy + uy * (d1 - 0.02) + py + abs(ux) * so)
            pen.text(tx, ty, st, h=1.35, color=C_BLUE, bg='white', z=9, rot=90 if ux == 0 else 0,
                     ha='right' if ux > 0 else ('left' if ux < 0 else 'center'))
    lv = w['levels']
    b = fp.bounds
    for sp in lv['spots']:
        x, y = sp['xy']
        nm = sp['name']
        rel = sp['rel_mm']
        if nm == 'phễu':
            DS = (DRAINSPOT_P if phone else DRAINSPOT).get(w['key'], (0.10, -0.11))
            tx, ty = v.P(x + DS[0], y + DS[1])
            s1 = '▽' + sg1(rel)
            if not small and slope_txt:
                s1 += ' (%s)' % lvl(lv['design_zero'] + rel / 1000)
            pen.text(tx, ty, s1, h=1.6, bold=True, z=12, bg='white', ha='left')
        elif nm.startswith('tim cửa'):
            if dc is None or small or not door_spot:
                continue
            (r, axw) = dc
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            DO = DOORSPOT.get(w['key'], (0, 0))
            tx, ty = v.P(cx + DO[0], cy + DO[1])
            pen.text(tx, ty, '▽±0 = sàn WC tại cửa\n(%s – xem CAO ĐỘ)\nngạch đá ±0 + 10' % lvl(lv['design_zero']), h=1.35, z=12, bg='white',
                     ha='left' if DO[0] > 0 else ('right' if DO[0] < 0 else 'center'))
        elif corners and not small:
            ix = 1 if x <= (b[0] + b[2]) / 2 else -1
            iy = 1 if y <= (b[1] + b[3]) / 2 else -1
            if nm == 'gãy dốc':
                onx = min(abs(x - b[0]), abs(x - b[2])) < 0.02
                tx, ty = v.P(x + (ix * 0.02 if onx else 0.02), y + (0 if onx else iy * 0.035))
                ha = ('left' if ix > 0 else 'right') if onx else 'left'
                va = 'center' if onx else ('bottom' if iy > 0 else 'top')
            else:
                tx, ty = v.P(x + ix * 0.015, y + iy * 0.015)
                ha = 'left' if ix > 0 else 'right'
                va = 'bottom' if iy > 0 else 'top'
            pen.ax.plot(*v.P(x, y), marker='o', ms=1.2, color='#333333', zorder=12)
            pen.text(tx, ty, '▽' + sg1(rel), h=1.3, z=12, ha=ha, va=va, color='#222222', bg='white', alpha=0.8)
    if not small and gdims:
        grid_dims(pen, v, w)


TILEOFF = {'A': {'A06': (-0.14, -0.01)}, 'B': {'B12': (0.0, -0.02)}}
TILEOFF_P = {'E': {'E07': (0.05, 0.10)}, 'G': {'G05': (0.09, 0.0)}}
SLOPETXT = {'A': -0.07}
DRAINSPOT = {'A': (0.09, 0.06), 'B': (0.10, 0.07), 'D': (0.10, -0.09), 'E': (0.10, 0.10), 'G': (0.10, -0.10)}
DRAINSPOT_P = {'A': (0.08, 0.09), 'B': (0.08, 0.08), 'D': (-0.35, 0.17), 'E': (-0.32, 0.12), 'G': (0.08, -0.14)}
DOORSPOT = {'A': (0.18, 0.38), 'B': (0.14, 0.33), 'D': (-0.42, 0.70), 'E': (-0.66, 0.16), 'G': (0.13, 0.42)}


def grid_dims(pen, v, w):
    """kích thước từng viên (thực, không kể ron 2)"""
    tile = w['tile']
    fp = unary_union([Polygon(q) for q in w['floor_poly']])
    b = fp.bounds
    xs, ys = set(), set()
    for c in tile['cells']:
        tr = c['tile_rect']
        x0, x1 = max(tr[0], b[0]), min(tr[2], b[2])
        y0, y1 = max(tr[1], b[1]), min(tr[3], b[3])
        if x1 - x0 > 0.01:
            xs.add((round(x0, 4), round(x1, 4)))
        if y1 - y0 > 0.01:
            ys.add((round(y0, 4), round(y1, 4)))
    GD = GRIDDIM.get(w['key'], {})
    yat = GD.get('y', b[1] - 0.22)
    xat = GD.get('x', b[0] - 0.22)
    for a, c in sorted(xs):
        dim(pen, v, 'h', yat, a, c, h=1.6, color='#5a3200')
    for a, c in sorted(ys):
        dim(pen, v, 'v', xat, a, c, h=1.6, color='#5a3200')


GRIDDIM = {'A': dict(y=-5.30, x=-0.10), 'B': dict(y=-10.15, x=-0.12), 'D': dict(y=-5.22, x=-0.10), 'E': dict(y=-10.14, x=5.03), 'G': dict(y=-10.15, x=6.52)}


# ------------------------------------------------------------------ (c) mặt đứng
def elev_frame(w, el):
    faces = w['context']['faces']
    f0 = faces[el['faces'][0]]
    ax_, val, n = f0
    b = Polygon(w['room_poly']).bounds
    if ax_ == 'y':
        sgn = -n
        H = lambda x, y: sgn * x
        hr = sorted([sgn * b[0], sgn * b[2]])
    else:
        sgn = n
        H = lambda x, y: sgn * y
        hr = sorted([sgn * b[1], sgn * b[3]])
    return H, hr, f0


def face_same(fa, fb):
    return fa[0] == fb[0] and abs(fa[1] - fb[1]) <= 0.10


def draw_elev(pen, ox, oy, scale, w, el, title, marks_x=5):
    H, (h0, h1), f0 = elev_frame(w, el)
    k = 1000.0 / scale
    zf = w['ffl']
    ceil = w['context']['ceiling']
    X = lambda h: ox + (h - h0) * k
    Y = lambda z: oy + z * k
    Hs = lambda s: H(s, 0) if f0[0] == 'y' else H(0, s)
    pen.rect(X(h0), Y(0), X(h1), Y(ceil), fc='#fbfbfb', ec='#999999', lw=0.25, z=1)
    pen.line([(X(h0) - 2, Y(0)), (X(h1) + 2, Y(0))], lw=0.7, z=3)
    pen.line([(X(h0), Y(ceil)), (X(h1), Y(ceil))], lw=0.3, ls=(0, (4, 2)), color='#555555', z=3)
    wt_ = w.get('wall_tile') or {}
    ztop = min(ceil, wt_.get('height_above_ffl_m', ceil)) if wt_ else ceil
    if wt_ and wt_.get('kept_old'):
        pen.text(X(h1) - 1, Y(ceil) + 1.5, 'trần thả (sàn phòng + %s) – GIỮ tường ốp cũ, không ốp mới (chủ nhà 26/11)' % vn(ceil), h=1.4, ha='right', color='#555555')
    elif ztop < ceil - 1e-3:
        pen.line([(X(h0), Y(ztop)), (X(h1), Y(ztop))], lw=0.4, color='#777777', z=3)
        pen.text(X(h1) - 1, Y(ceil) + 1.5, 'trần thả (sàn phòng + %s) · gạch ốp tới %s (cao 2,7 m từ sàn WC), phía trên sơn chống ẩm' % (vn(ceil), lvl(wt_['top_abs'])), h=1.4, ha='right', color='#555555')
    else:
        pen.text(X(h1) - 1, Y(ceil) + 1.5, 'trần thả %s (sàn phòng + %s) – gạch ốp tới trần' % (lvl(wt_.get('top_abs', zf + ceil)), vn(ceil)), h=1.4, ha='right', color='#555555')
    if wt_ and not wt_.get('kept_old'):      # lưới gạch ốp tường 300×600 nằm ngang (hàng theo cao độ chung, cột từ góc trái – minh hoạ)
        zb_ = wt_['row_base_rel_mm'] / 1000.0
        zz = zb_
        while zz < ztop - 1e-3:
            pen.line([(X(h0), Y(zz)), (X(h1), Y(zz))], lw=0.12, color='#c9c9c9', z=1.2)
            zz += 0.302
        hh_ = h0 + 0.02
        while hh_ < h1 - 1e-3:
            pen.line([(X(hh_), Y(max(0.0, zb_))), (X(hh_), Y(ztop))], lw=0.12, color='#c9c9c9', z=1.2)
            hh_ += 0.602
    for hh, sgx in ((h0, -1), (h1, 1)):
        pen.rect(X(hh), Y(0), X(hh) + sgx * 3, Y(ceil), fc=C_ALC, ec='#333333', lw=0.3, hatch='....', z=2)
    faces = el['faces']
    ctx = w['context']
    if 'parapet' in ctx:
        pr = ctx['parapet']['rect']
        par_face_axis = 'y' if (pr[2] - pr[0]) > (pr[3] - pr[1]) else 'x'
        if par_face_axis == f0[0]:
            a, c = sorted([H(pr[0], pr[1]), H(pr[2], pr[3])])
            a, c = max(a, h0), min(c, h1)
            if c > a:
                pen.rect(X(a), Y(0), X(c), Y(1.0), fc=C_PAR, ec='#6b4a2b', lw=0.3, hatch='xx', z=2, alpha=0.55)
                if 'infill' in ctx['parapet']:
                    fi = ctx['parapet']['infill']
                    a2, c2 = sorted([H(fi[0], fi[1]), H(fi[2], fi[3])])
                    pen.rect(X(a2), Y(0), X(c2), Y(1.0), fc='#e8d5c0', ec='#6b4a2b', lw=0.3, hatch='..', z=2, alpha=0.8)
                    pen.text(X((a2 + c2) / 2), Y(0.07), 'xây bù 75', h=1.25, color='#5b3a1b', bg='white', z=6)
                pen.text(X((a + c) / 2) - 5, Y(0.07), 'gờ chắn mái cũ +1,00', h=1.25, color='#5b3a1b', bg='white', z=6)
        else:
            a, c = sorted([H(pr[0], pr[1]), H(pr[2], pr[3])])
            if c >= h0 - 0.01 and a <= h1 + 0.01:
                a, c = max(a, h0), min(c, h1)
                pen.rect(X(a), Y(0), X(c) if c > a else X(a) + 1.5, Y(1.0), fc=C_PAR, ec='#6b4a2b', lw=0.3, hatch='xx', z=3)
    if 'shaft' in ctx:
        sr = ctx['shaft']['rect']
        if touches(sr, f0):
            a, c = sorted([H(sr[0], sr[1]), H(sr[2], sr[3])])
            pen.rect(X(a), Y(0), X(c), Y(ceil), fc=C_BOX, ec='#b35c00', lw=0.3, hatch='\\\\', z=3)
            pen.text(X((a + c) / 2), Y(ceil * 0.55), 'hộp gen', h=1.5, rot=90, bg=C_BOX, color='#7a3d00', z=6)
    if 'falsewall' in ctx and any(fc_ in ('A', 'FW') for fc_ in faces):
        fr = ctx['falsewall']
        a, c = sorted([H(fr['rect'][0], 0), H(fr['rect'][2], 0)])
        pen.rect(X(a), Y(0), X(c), Y(fr['z'][1]), fc='#d6d6d6', ec='k', lw=0.3, hatch='///', z=3, alpha=0.6)
        pen.text(X((a + c) / 2), Y(0.93), 'hộp ốp 70, mặt đá +1,00', h=1.3, bg='white', z=6)
    for g, gh in zip(ctx['glass'], ctx.get('glass_h', [2.0] * len(ctx['glass']))):
        (x0, y0), (x1, y1) = g
        gaxis = 'x' if abs(x0 - x1) < 1e-6 else 'y'
        perp = (gaxis == 'x' and f0[0] == 'y') or (gaxis == 'y' and f0[0] == 'x')
        if perp:
            near = min(abs((y0 if f0[0] == 'y' else x0) - f0[1]), abs((y1 if f0[0] == 'y' else x1) - f0[1]))
            if near < 0.08:
                hh = H(x0, y0)
                pen.rect(X(hh) - 0.6, Y(0), X(hh) + 0.6, Y(gh), fc=C_GLASS, ec=C_GLASS, lw=0.2, z=4)
                pen.text(X(hh) + 1.6, Y(gh) - 3, 'kính 8', h=1.3, color=C_BLUE, rot=90, z=6)
    for wl in ctx['walls']:
        for op in wl['openings']:
            if op['cls'] in ('V', 'W') and op.get('sill', 0) > 1.2:
                r = wl['rect']
                if (wl['axis'] == 'y' and f0[0] == 'x' and abs((r[0] + r[2]) / 2 - f0[1]) < 0.2) or (wl['axis'] == 'x' and f0[0] == 'y' and abs((r[1] + r[3]) / 2 - f0[1]) < 0.2):
                    s0, s1 = sorted(op['s'])
                    a, c = sorted([Hs(s0), Hs(s1)])
                    pen.rect(X(a), Y(op['sill']), X(c), Y(op['head']), fc='#eaf4fb', ec=C_BLUE, lw=0.3, ls=(0, (3, 1.5)), z=3)
                    pen.text(X((a + c) / 2), Y((op['sill'] + op['head']) / 2), '%s\nbệ +%s' % (op['id'], vn(op['sill'])), h=1.3, color=C_BLUE, z=6)
    for bx in (w.get('waste') or {}).get('boxes', []):
        if touches(bx, f0):
            a_, c_ = sorted([H(bx[0], bx[1]), H(bx[2], bx[3])])
            pen.rect(X(a_), Y(0), X(c_), Y(0.10), fc='#efe3d3', ec=C_WASTE, lw=0.35, hatch='xx', z=4)
            pen.text(X((a_ + c_) / 2), Y(0.10) + 1.6, 'hộp ốp ống lavabo 100×100', h=1.2, color=C_WASTE, bg='white', z=7)
    # ống âm tường + dải cấm khoan ±50
    for rr in w.get('risers', []):
        if not face_same(ctx['faces'][rr['face']], f0):
            continue
        hh = Hs(rr['s'])
        if hh < h0 - 0.01 or hh > h1 + 0.01:
            continue
        col = {'nóng': C_RED, 'lạnh': C_BLUE, 'ngưng': C_GREEN}[rr['kind']]
        pen.rect(X(hh - 0.05), Y(rr['z'][0]), X(hh + 0.05), Y(rr['z'][1]), fc=col, ec='none', z=2.5, alpha=0.10)
        pen.line([(X(hh), Y(rr['z'][0])), (X(hh), Y(rr['z'][1]))], lw=0.35, color=col, ls=(0, (2, 1)), z=3, alpha=0.9)
        if 'jog_from' in rr:
            pen.line([(X(Hs(rr['jog_from'])), Y(rr['z'][1])), (X(hh), Y(rr['z'][1]))], lw=0.35, color=col, ls=(0, (2, 1)), z=3)
    marks = []
    for f in w['fixtures']:
        fface = f.get('face')
        k_ = f['key']
        onface = fface in faces or (fface in ctx['faces'] and face_same(ctx['faces'][fface], f0))
        if not onface and not (k_ == 'van_t' and f.get('holder_face') in faces):
            # nhìn cạnh: bình NL trên tường vuông góc
            if k_ == 'binh_nl' and ctx['faces'][fface][0] != f0[0]:
                b = f['box']
                a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
                a, c = max(a, h0), min(c, h1)
                if c > a:
                    z0, z1 = b[2] - zf, b[5] - zf
                    pen.rect(X(a), Y(z0), X(c), Y(z1), fc='none', ec='#c62828', lw=0.35, ls=(0, (2, 1.2)), z=5)
                    pen.tag(X((a + c) / 2), Y((z0 + z1) / 2), 10, r=1.3)
                    marks.append((z0, 'đáy bình NL +%s (cạnh)' % vn(z0)))
            if k_ == 'van_t' and ctx['faces'][f.get('holder_face')][0] != f0[0]:
                p = f['holder']
                hh = H(p[0], p[1])
                if h0 - 0.01 <= hh <= h1 + 0.01:
                    zz = p[2] - zf
                    pen.rect(X(hh) - 0.4 if hh > (h0 + h1) / 2 else X(hh), Y(zz) - 1.2, X(hh) if hh > (h0 + h1) / 2 else X(hh) + 0.4, Y(zz) + 1.2, fc='white', ec='k', lw=0.3, z=6)
            continue
        if k_ == 'bon_cau':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            m = (a + c) / 2
            pen.rect(X(a), Y(0.40), X(c), Y(0.74), fc='white', ec=C_FX, lw=0.4, z=5)
            pen.poly([(X(m - 0.16), Y(0)), (X(m + 0.16), Y(0)), (X(c), Y(0.40)), (X(a), Y(0.40))], fc='white', ec=C_FX, lw=0.4, z=5)
            pen.tag(X(m), Y(0.25), 1, r=1.6)
            marks.append((0.41, 'mặt ngồi ≈ +0,41'))
            marks.append((0.74, 'đỉnh két +0,74'))
        elif k_ == 'van_t':
            if fface in faces or face_same(ctx['faces'][fface], f0):
                p = f['point']
                hh = H(p[0], p[1])
                pen.circle(X(hh), Y(0.20), 1.0, fc='#ffd400', ec='k', z=6)
                pen.tag(X(hh) + 3.2, Y(0.20) + 1.5, 2, r=1.4)
                marks.append((0.20, 'van T +0,20'))
            hf = f.get('holder_face')
            if hf in faces or face_same(ctx['faces'][hf], f0):
                p = f['holder']
                hh = H(p[0], p[1])
                zz = p[2] - zf
                pen.rect(X(hh) - 0.8, Y(zz) - 1.5, X(hh) + 0.8, Y(zz) + 1.5, fc='white', ec='k', lw=0.3, z=6)
                marks.append((zz, 'móc vòi xịt +%s' % vn(zz)))
        elif k_ == 'sen_cay':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            m = (a + c) / 2
            pen.rect(X(a), Y(1.06), X(c), Y(1.14), fc='#cccccc', ec=C_FX, lw=0.35, z=6)
            pen.line([(X(m), Y(1.14)), (X(m), Y(2.25))], lw=0.8, color='#555555', z=6)
            pen.line([(X(m), Y(2.25)), (X(m) + 0.6, Y(2.25))], lw=0.8, color='#555555', z=6)
            pen.ell(X(m), Y(2.15), 0.22 * k, 0.05 * k, fc='#dddddd', ec='#555555', lw=0.3, z=6)
            pen.rect(X(m) - 0.6, Y(1.50), X(m) + 0.6, Y(1.70), fc='#555555', ec='#555555', z=6)
            for kk, col in (('hot', C_RED), ('cold', C_BLUE)):
                o = f['outlets'][kk]
                pen.circle(X(H(o[0], o[1])), Y(1.10), 0.6, fc=col, ec=col, z=7)
            pen.tag(X(m) + 4.5, Y(1.85), 3, r=1.5)
            marks += [(1.10, 'củ sen +1,10 (nóng trái – lạnh phải, cách 150)'), (2.15, 'bát sen ≈ +2,15'), (2.25, 'đỉnh cần ≤ +2,25')]
        elif k_ == 'ban_da':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            pen.rect(X(a), Y(0.63), X(c), Y(0.78), fc='#e6e6e6', ec=C_FX, lw=0.45, z=5)
            m = (a + c) / 2
            pen.line([(X(m), Y(0.63)), (X(m), Y(0.45)), (X(m) + 1.6, Y(0.45))], lw=0.5, color='#777777', z=5)
            bo = f['basin_outlets']
            for kk, col in (('hot', C_RED), ('cold', C_BLUE)):
                o = bo[kk]
                pen.circle(X(H(o[0], o[1])), Y(0.55), 0.7, fc=col, ec=col, z=6)
            for bk in f.get('brackets', []):
                hb_ = Hs(bk)
                pen.poly([(X(hb_) - 0.5, Y(0.63)), (X(hb_) + 0.5, Y(0.63)), (X(hb_) + 0.5, Y(0.50))], fc='#444444', ec='#444444', lw=0.2, z=6)
            pen.tag(X(a) + 3, Y(0.70), 5, r=1.4)
            marks += [(0.78, 'mặt bàn đá +0,78'), (0.45, 'xi phông +0,45'), (0.55, 'van góc +0,55 (đỏ nóng / xanh lạnh)')]
        elif k_ == 'lavabo':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            pen.rect(X(a), Y(0.78), X(c), Y(0.92), fc='white', ec=C_FX, lw=0.4, z=6)
            pen.tag(X(a) + 2.2, Y(0.85), 6, r=1.3)
            marks.append((0.92, 'miệng chậu +0,92'))
        elif k_ == 'voi':
            p = f['point']
            hh = H(p[0], p[1])
            pen.line([(X(hh), Y(0.92)), (X(hh), Y(1.10)), (X(hh) + 0.10 * k, Y(1.10))], lw=0.8, color='#444444', z=7)
            pen.tag(X(hh) - 2.6, Y(1.02), 7, r=1.2)
            marks.append((1.10, 'đỉnh vòi ≈ +1,10'))
        elif k_ == 'guong':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            m = (a + c) / 2
            zc = f['mount']['tâm gương']
            pen.circle(X(m), Y(zc), 0.30 * k, fc='#eef3f6', ec='#333333', lw=0.6, z=5)
            hook = f['mount']['móc treo']
            pen.line([(X(m - 0.20), Y(zc + 0.22)), (X(m), Y(hook)), (X(m + 0.20), Y(zc + 0.22))], lw=0.5, color='#5b3a1b', z=6)
            pen.tag(X(m), Y(zc), 8, r=1.5)
            marks += [(zc, 'tâm gương +%s' % vn(zc)), (hook, 'móc treo gương +%s' % vn(hook))]
        elif k_ == 'mang_khan':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            pen.rect(X(a), Y(1.60), X(c), Y(1.75), fc='none', ec=C_GREEN, lw=0.5, z=6)
            pen.line([(X(a), Y(1.675)), (X(c), Y(1.675))], lw=0.4, color=C_GREEN, z=6)
            pen.tag(X(c) + 2.2, Y(1.675), 9, r=1.4)
            marks.append((1.75, 'mép trên máng khăn +1,75'))
        elif k_ == 'binh_nl':
            b = f['box']
            a, c = sorted([H(b[0], b[1]), H(b[3], b[4])])
            z0, z1 = b[2] - zf, b[5] - zf
            pen.rect(X(a), Y(z0), X(c), Y(z1), fc='#fdecea', ec='#c62828', lw=0.45, z=5)
            pen.text(X((a + c) / 2), Y((z0 + z1) / 2), 'bình NL', h=1.4, color='#c62828', z=6)
            marks.append((z0, 'đáy bình NL +%s' % vn(z0)))
    marks = sorted(set(marks))
    xr = X(h1) + marks_x
    last = -99
    for zz, s in marks:
        yy = Y(zz)
        ty = max(yy, last + 2.3)
        pen.line([(X(h1) + 0.5, yy), (xr, yy), (xr + 1.5, ty)], lw=0.15, color='#444444', z=6)
        pen.text(xr + 2, ty, s, h=1.35, ha='left', z=7)
        last = ty
    for i_, l_ in enumerate(wraptext(title, 50)):
        pen.text(X(h0) - 4, Y(ceil) + 8.0 - i_ * 3.0, l_, h=1.9, ha='left', bold=True)
    pen.text(X(h0), Y(0) - 3.0, '±0 = sàn WC tại cửa · dải mờ đỏ/xanh = ống âm tường, cấm khoan ±50', h=1.3, ha='left', color='#555555')
    return X(h1) + 45


def touches(r, f0):
    ax_, val, n = f0
    if ax_ == 'x':
        return min(abs(r[0] - val), abs(r[2] - val)) < 0.06
    return min(abs(r[1] - val), abs(r[3] - val)) < 0.06


# ------------------------------------------------------------------ bảng, ghi chú, khung tên
def table(pen, x, y, cols, rows, h=1.6, rowh=3.4, head_bg='#e8eef5', colors=None):
    W = sum(c[1] for c in cols)
    pen.rect(x, y - rowh, x + W, y, fc=head_bg, ec='k', lw=0.25, z=2)
    cx = x
    for (t, cw, al) in cols:
        pen.text(cx + 1 if al == 'left' else cx + cw / 2, y - rowh / 2, t, h=h, ha='left' if al == 'left' else 'center', bold=True)
        cx += cw
    yy = y - rowh
    for ri, r in enumerate(rows):
        nl = max(str(c).count('\n') + 1 for c in r)
        rh = rowh + (nl - 1) * h * 1.25
        pen.rect(x, yy - rh, x + W, yy, fc='white', ec='#888888', lw=0.15, z=2)
        cx = x
        for ci, ((t, cw, al), c) in enumerate(zip(cols, r)):
            col = 'k'
            if colors and colors.get((ri, ci)):
                col = colors[(ri, ci)]
            pen.text(cx + 1 if al == 'left' else cx + cw / 2, yy - rh / 2, str(c), h=h, ha='left' if al == 'left' else 'center', color=col,
                     bold=col != 'k')
            cx += cw
        yy -= rh
    return yy


def wraptext(s, n):
    out = []
    for para in str(s).split('\n'):
        words = para.split(' ')
        cur = ''
        for wd in words:
            if len(cur) + len(wd) + 1 > n and cur:
                out.append(cur)
                cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        if cur:
            out.append(cur)
    return out


def paragraph(pen, x, y, items, width_chars, h=1.6, gap=0.5, bullet='– ', color='k', ymin=None):
    for it in items:
        ls = wraptext(it, width_chars)
        if ymin is not None and y - len(ls) * h * 1.35 < ymin:
            pen.text(x, y, '(… xem tom_tat.md / wc_layout.json)', h=h, ha='left', va='top', color='#555555')
            return y - h * 1.35
        for i, l in enumerate(ls):
            pen.text(x, y, (bullet if i == 0 else '  ') + l, h=h, ha='left', va='top', color=color)
            y -= h * 1.35
        y -= gap
    return y


def title_block(pen, w, code, title, sub, page):
    x0 = A3W - 10 - 78
    pen.rect(10, 10, A3W - 10, A3H - 10, fc='none', ec='k', lw=0.6, z=1)
    pen.rect(5, 5, A3W - 5, A3H - 5, fc='none', ec='k', lw=0.25, z=1)
    pen.rect(x0, 10, A3W - 10, A3H - 10, fc='none', ec='k', lw=0.5, z=1)
    y = A3H - 12
    pen.rect(x0 + 2, y - 18, A3W - 12, y, fc='none', ec=C_RED, lw=0.6)
    pen.text((x0 + A3W - 10) / 2, y - 5.5, 'BẢN VẼ SƠ BỘ – CHỜ DUYỆT', h=2.9, color=C_RED, bold=True)
    pen.text((x0 + A3W - 10) / 2, y - 10.5, 'mặt bằng gửi chủ nhà duyệt trước,', h=1.7, color=C_RED)
    pen.text((x0 + A3W - 10) / 2, y - 14.3, 'bản R4 26/11: WC B giữ nguyên, ốp tường 2,7 m', h=1.7, color=C_RED)
    y -= 22
    pen.text(x0 + 3, y, 'CÔNG TRÌNH', h=1.4, ha='left', color='#555555')
    pen.text(x0 + 3, y - 4.5, 'NHÀ Ở LÔ 113-114 B2-135 HÒA QUÝ', h=2.0, ha='left', bold=True)
    pen.text(x0 + 3, y - 8.5, 'cải tạo 3 tầng – Đà Nẵng', h=1.7, ha='left')
    y -= 12
    pen.line([(x0, y), (A3W - 10, y)], lw=0.4)
    return x0, y


def footer(pen, x0, code, title, page, npages, scale_txt):
    y = 52
    pen.line([(x0, y), (A3W - 10, y)], lw=0.4)
    pen.text(x0 + 3, y - 3.5, 'TÊN BẢN VẼ', h=1.4, ha='left', color='#555555')
    for i, l in enumerate(wraptext(title, 32)):
        pen.text(x0 + 3, y - 7.5 - i * 3.4, l, h=2.0, ha='left', bold=True)
    y = 30
    pen.line([(x0, y), (A3W - 10, y)], lw=0.4)
    pen.line([(x0 + 39, 10), (x0 + 39, y)], lw=0.4)
    pen.text(x0 + 3, y - 3.5, 'TỈ LỆ', h=1.3, ha='left', color='#555555')
    pen.text(x0 + 19.5, y - 8, scale_txt, h=1.9)
    pen.text(x0 + 42, y - 3.5, 'NGÀY', h=1.3, ha='left', color='#555555')
    pen.text(x0 + 58.5, y - 8, '26/11/2026', h=1.9)
    pen.line([(x0, 19), (A3W - 10, 19)], lw=0.4)
    pen.text(x0 + 3, 16.5, 'SỐ HIỆU', h=1.3, ha='left', color='#555555')
    pen.text(x0 + 19.5, 12.8, code, h=3.0, bold=True)
    pen.text(x0 + 42, 16.5, 'TỜ', h=1.3, ha='left', color='#555555')
    pen.text(x0 + 58.5, 12.8, '%d/%d' % (page, npages), h=2.8, bold=True)


# ------------------------------------------------------------------ tờ A3 cho 1 WC
# pa/pb: góc trên-trái mặt bằng 1:20; e1/e2: (x, y_top, tỉ lệ, cột chữ cao độ); tb: bảng ký hiệu (x, y_top, rộng); tb2: bảng kiểm tra
LAYOUT = {
    'A': dict(pa=(14, 285), pb='below', e1=(214, 285, 40), e2=(214, 196, 40), tb=(14, 64, 192), tb2=(214, 100, 116), nt=(214, None, 116)),
    'B': dict(pa=(14, 285), pb=(146, 285), e1=(14, 136, 40), e2=(112, 136, 40), tb=(208, 136, 122), tb2=(208, None, 122), nt=(14, 44, 186)),
    'D': dict(pa=(14, 285), pb=(170, 285), e1=(14, 160, 40), e2=(122, 160, 40), tb=(224, 160, 106), tb2=(224, None, 106), nt=(14, 74, 204)),
    'E': dict(pa=(14, 285), pb=(124, 285), e1=(14, 104, 40), e2=None, tb=(130, 100, 100), tb2=(238, 282, 92), nt=(238, None, 92)),
    'G': dict(pa=(14, 285), pb=(160, 285), e1=(14, 156, 40), e2=(118, 156, 40), tb=(212, 156, 118), tb2=(212, None, 118), nt=(14, 70, 190)),
}


def view_top(x, ytop, w, win, scale, title_gap=9):
    wb = win.bounds
    k = 1000.0 / scale
    return V(x, ytop - title_gap - (wb[3] - wb[1]) * k, scale, wb[0], wb[1])


def sheet(w, page, npages, pdf=None):
    K = w['key']
    LY = LAYOUT[K]
    fig = plt.figure(figsize=(A3W / 25.4, A3H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, A3W)
    ax.set_ylim(0, A3H)
    ax.set_aspect('equal')
    ax.axis('off')
    pen = Pen(ax)
    win = window(w, pad=WINPAD.get(K, 0.40))
    va = view_top(LY['pa'][0], LY['pa'][1], w, win, 20)
    plan_fixtures(pen, va, w, win)
    pen.text(LY['pa'][0], LY['pa'][1] - 2.5, '(a) MẶT BẰNG THIẾT BỊ FOTARI – 1:20', h=2.4, ha='left', bold=True)
    pen.text(LY['pa'][0], LY['pa'][1] - 5.8, 'kích thước mm tới mặt tường thô; * = tới mặt ốp 20 · nét nâu đứt = ống thoát lavabo · ○ lõi khoan sàn · xanh nhạt = chỗ đứng tắm (không kính) · nét xanh đứt = kính cũ bỏ',
             h=1.4, ha='left', color='#555555')
    if LY['pb'] == 'below':
        pbx, pby = LY['pa'][0], va.oy - 8
    else:
        pbx, pby = LY['pb']
    vb = view_top(pbx, pby, w, win, 20)
    plan_tiles(pen, vb, w, win)
    pen.text(pbx, pby - 2.5, '(b) MẶT BẰNG LÁT GẠCH SÀN TERRAZZO 300×600 – 1:20', h=2.4, ha='left', bold=True)
    pen.text(pbx, pby - 5.8, '★ bắt đầu lát tại tâm phễu · nét đỏ = đường cắt chéo (gãy dốc) · ▽ mm so với ±0 (sàn WC tại cửa) · kích thước = viên thực rộng×cao trên bản vẽ (không kể ron 2)',
             h=1.35, ha='left', color='#555555')
    for i, el in enumerate(w['context']['elev']):
        e = LY['e1'] if i == 0 else LY['e2']
        k = 1000.0 / e[2]
        oy = e[1] - 11 - w['context']['ceiling'] * k
        draw_elev(pen, e[0] + 4, oy, e[2], w, el, '(c%d) %s – 1:%d' % (i + 1, el['title'], e[2]))
    tb = LY['tb']
    y = legend_block(pen, w, tb[0], tb[1], tb[2])
    if LY['tb2'][1] is not None:
        yc = checks_block(pen, w, LY['tb2'][0], LY['tb2'][1], LY['tb2'][2])
    else:
        yc = checks_block(pen, w, LY['tb2'][0], y - 5, LY['tb2'][2])
    nt = LY['nt']
    ny = nt[1] if nt[1] is not None else yc - 4
    pen.text(nt[0], ny, 'GHI CHÚ BỐ TRÍ', h=1.7, ha='left', bold=True)
    paragraph(pen, nt[0], ny - 2.6, w.get('notes', []), int(nt[2] / (1.32 * 0.56)), h=1.32, gap=0.25, ymin=13)
    x0, y = title_block(pen, w, 'WC-' + K, '', '', page)
    side_block(pen, w, x0, y)
    footer(pen, x0, 'WC-' + K, 'WC %s – %s (%s): thiết bị FOTARI + gạch terrazzo sàn + tường cao 2,7 m, bỏ kính' % (K, w['flat'], w['room']), page, npages, '1:20 / 1:40')
    out = os.path.join(OUTD, 'WC_%s.png' % K)
    fig.savefig(out, dpi=200)
    if pdf:
        pdf.savefig(fig)
    plt.close(fig)
    return out


WINPAD = {'A': 0.36, 'B': 0.40, 'D': 0.38, 'E': 0.36, 'G': 0.38}


def fmt_mount(k, v_):
    if isinstance(v_, (int, float)):
        return '%s %s' % (k, ('+' if v_ >= 0 else '−') + vn(abs(v_)) if k != 'mặt phễu' else ('%s mm' % sg1(v_ * 1000)))
    return '%s %s' % (k, v_)


def legend_block(pen, w, x, y, width):
    rows = []
    wn = int((width - 6) * 0.46 / 1.5 * 1.6)
    wm = int((width - 6) * 0.54 / 1.5 * 1.6)
    for f in w['fixtures']:
        mt = '; '.join(fmt_mount(k, v_) for k, v_ in f['mount'].items())
        rows.append([f['no'], '\n'.join(wraptext(f['name'] + ' – ' + f['model'], wn)), '\n'.join(wraptext(mt, wm))])
    pen.text(x, y + 2, 'KÝ HIỆU THIẾT BỊ (số trong vòng tròn trên mặt bằng/mặt đứng)', h=1.7, ha='left', bold=True)
    return table(pen, x, y, [('#', 6, 'c'), ('Thiết bị FOTARI – mã tương đương', (width - 6) * 0.46, 'left'), ('Cao lắp (m so với sàn WC tại chỗ)', (width - 6) * 0.54, 'left')],
                 rows, h=1.4, rowh=3.1)


def check_text(c):
    it = c['item']
    if it.startswith('Khu tắm'):
        return 'Khu tắm không kính – chỗ đứng trống quanh sen %s (tối thiểu 762 × 762, 0,58 m²)%s' % (c['at'].split(';')[0], ('; ' + c['note'].split(';')[0]) if c.get('note', '').startswith('thiếu') else ''), '%s' % c['value_mm']
    if it.startswith('Tim bồn cầu'):
        s = it.replace('Tim bồn cầu → ', 'Tim bồn cầu → ') + ' – %s' % c['at']
        if c.get('note'):
            s += '; ' + c['note']
        return s, '%s' % c['value_mm']
    if c['value_mm'] is None:
        return c['at'], '–'
    s = '%s (%s)' % (it, c['at'])
    if c.get('note'):
        s += '; ' + c['note']
    return s, '%s' % c['value_mm']


def checks_block(pen, w, x, y, width):
    rows = []
    colors = {}
    nc = int((width - 34) / 1.35 * 1.62)
    for i, c in enumerate(w['checks']):
        it, vs = check_text(c)
        lim = c.get('limit_mm')
        rows.append(['\n'.join(wraptext(it, nc)), vs, ('≥%s' % lim) if lim is not None else '', '–' if c.get('info') else ('ĐẠT' if c['ok'] else 'LƯU Ý')])
        if not c['ok']:
            colors[(i, 3)] = C_RED
    pen.text(x, y + 2, 'KIỂM TRA KHOẢNG HỞ (mm, tới mặt hoàn thiện)', h=1.7, ha='left', bold=True)
    return table(pen, x, y, [('Hạng mục', width - 34, 'left'), ('Đo', 9, 'c'), ('Mức', 11, 'c'), ('KL', 14, 'c')], rows, h=1.3, rowh=2.9, colors=colors)


def mep_short(c):
    to = c['to'] if isinstance(c['to'], str) else vn(c['to'])
    return '%s → %s' % (c['item'], to)


def side_block(pen, w, x0, y):
    tc = w['tile']['counts']
    lv = w['levels']
    x = x0 + 2.5
    y -= 3.5
    WCH = 50
    pen.text(x, y, 'GẠCH TERRAZZO 30×60 – SÀN + TƯỜNG', h=1.8, ha='left', bold=True)
    y -= 3.2
    wt = w['wall_tile']
    wp = w['waterproof']
    items = [
        'Gạch trắng 30×60 porcelain mờ (ảnh chủ nhà 26/11), ron 2; giả định 8 viên = 1,44 m²/hộp, giá chờ báo; chống trơn: thử ướt tại cửa hàng.',
        'Sàn %s m², %s: %d viên nguyên + %d ô cắt (%d cắt chéo); mảnh hẹp nhất %d; < 150: %d; cần %d viên.' % (
            vn(tc['floor_m2']), w['tile']['orient_text'].split(' – ')[0].replace('cạnh dài 600 theo phương', 'cạnh dài theo'), tc['full'], tc['cut'], tc['diag_cells'], tc['min_cut_mm'], tc['slivers_lt150'], tc['tiles_net']),
        'Phễu CH 9: ' + w['tile']['mode_text'].split(' – ')[0] + '; cắt chéo dùng bàn cắt ≥ 900.',
        'Tường: ốp nằm ngang tới %s (cao %s trên ±0%s): %s m² (trừ cửa/ô thoáng %s), %d viên; mua chung %d WC: %d hộp (xem bìa).' % (
            lvl(wt['top_abs']), vn(wt['height_m']), '' if wt['top_abs'] < wt['ceiling_abs'] - 1e-3 else ' = tới trần', vn(wt['area_m2']), vn(wt['openings_m2']), wt['tiles_net'],
            len(D['wcs']), D['totals']['boxes']),
        'Dốc phong bì i = %s %%: phễu %s, cao nhất %s mm (so với ±0); vữa 20 → %d.' % (pct(lv['slope_pct']), sg1(lv['drain_rel_mm']), sg1(lv['high_rel_mm']), lv['screed_mm']['at_high']),
        'Không kính → cả WC ướt: chống thấm %s m² (sàn + chân tường 300 + tường quanh sen 1,8 m).' % vn(wp['total_m2'], 1),
    ]
    y = paragraph(pen, x, y, items, 48, h=1.32, gap=0.25)
    y -= 0.8
    y -= 0.6
    pen.text(x, y, 'CAO ĐỘ ±0 (sàn WC tại cửa) – ĐO BTCT KHI BÓC NỀN', h=1.8, ha='left', bold=True)
    y -= 3.2
    bu = lv['build_up']
    its = ['Lớp tại phễu %d (chống thấm 3 + vữa 20 + keo 8 + gạch 10); mỏng %d → tại cửa %s (%s) mm.' % (bu['at_drain_std'], bu['at_drain_thin'], fmm(bu['at_door_std']), fmm(bu['at_door_thin']))]
    for cs in lv['zero_cases']:
        t_ = '%s: ±0 = %s' % (cs['name'], lvl(cs['zero']))
        if cs.get('step_mm'):
            t_ += ' (cao hơn sàn phòng %d' % cs['step_mm'] + ('; lớp mỏng %d)' % cs['step_thin_mm'] if 'step_thin_mm' in cs else ')')
        its.append(t_)
    its.append('Bản vẽ ghi: ' + lv['design_note'] + '. Ngạch đá = ±0 + 10, vát 2 cạnh; cắt chân cánh cửa ≥ ngạch + 8.')
    y = paragraph(pen, x, y, its, 48, h=1.36, gap=0.25)
    y -= 0.8
    r = w['rough_in']
    pen.text(x, y, 'TÂM XẢ BỒN CẦU (FOTARI 300, thiết kế 310*)', h=1.8, ha='left', bold=True)
    y -= 3.2
    s_ = 'Lõi %s (%s; %s): %d tới mặt ốp*. ' % (r['core_ref'], vn(r['core_old'][0]), vn(r['core_old'][1]), r['rough_in_finished_mm'])
    s_ += ('Lõi mới (%s; %s), dời %+d / %+d mm.' % (vn(r['core_new'][0], 3), vn(r['core_new'][1], 3), r['shift_mm'][0], r['shift_mm'][1])).replace('-', '−') if r['shift_mm'] != [0, 0] else 'Giữ lõi.'
    if r.get('note'):
        s_ += ' ' + r['note'] + '.'
    y = paragraph(pen, x, y, [s_], 48, h=1.36)
    y -= 0.8
    pen.text(x, y, 'ĐỔI ĐỀ XUẤT MEP / 3D (chỉ liệt kê, chưa sửa)', h=1.8, ha='left', bold=True)
    y -= 3.2
    chs = [c for c in D['mep_changes'] if w['key'] in [t.strip() for t in c['wc'].split(',')] or c['wc'] == 'tất cả']
    y = paragraph(pen, x, y, [mep_short(c) for c in chs], 48, h=1.32, gap=0.22, ymin=55)
    return y


# ------------------------------------------------------------------ ảnh điện thoại
def phone(w):
    K = w['key']
    win = window(w, pad=0.28)
    wb = win.bounds
    Wm, Hm = wb[2] - wb[0], wb[3] - wb[1]
    gap = 10
    paper_w = 400.0
    sc = (Wm * 2 * 1000) / (paper_w - gap - 12)
    k = 1000.0 / sc
    head = 34
    foot = 16
    ph = Hm * k + head + foot
    fig = plt.figure(figsize=(paper_w / 25.4, ph / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, paper_w)
    ax.set_ylim(0, ph)
    ax.set_aspect('equal')
    ax.axis('off')
    fsc = 3.4 if sc > 15 else 3.9
    pen = Pen(ax, fs=fsc)
    va = V(6, foot, sc, wb[0], wb[1])
    draw_context(pen, va, w, win, small=True)
    for z in w['context']['zone']:
        pen.poly(va.pts(z), fc='#e3f1fb', ec='#7fb3d5', lw=0.2, ls=(0, (2, 1)), z=1)
    draw_fixtures(pen, va, w)
    fixture_tags(pen, va, w, r=1.15 * fsc)
    fb0 = unary_union([Polygon(q) for q in w['floor_poly']]).bounds
    rb = Polygon(w['room_poly']).bounds
    dim(pen, va, 'h', rb[1] - 0.17, rb[0], rb[2], h=1.4, side=-1)
    dim(pen, va, 'v', rb[0] - 0.17, fb0[1], fb0[3], h=1.4, side=-1)
    for d_ in PHONEDIMS.get(K, []):
        kind, at, a, b2 = d_[:4]
        dim(pen, va, kind, at, a, b2, txt=d_[4] if len(d_) > 4 else None, h=1.3, side=1, color='#333333')
    vb = V(6 + Wm * k + gap, foot, sc, wb[0], wb[1])
    plan_tiles(pen, vb, w, win, small=False, label_h=1.4, corners=False, door_spot=False, gdims=False, slope_txt=False, phone=True)
    fp = unary_union([Polygon(q) for q in w['floor_poly']])
    fb = fp.bounds
    dx, dy = w['tile']['start_point']
    xb_ = fb[0] if dx - fb[0] <= fb[2] - dx else fb[2]
    yb_ = fb[1] if dy - fb[1] <= fb[3] - dy else fb[3]
    yat = fb[1] - 0.22 if yb_ == fb[1] else fb[3] + 0.22
    xat = fb[0] - 0.22 if xb_ == fb[0] else fb[2] + 0.22
    dim(pen, vb, 'h', yat, xb_, dx, h=1.4, side=-1 if yb_ == fb[1] else 1, color=C_RED)
    dim(pen, vb, 'v', xat, yb_, dy, h=1.4, side=-1 if xb_ == fb[0] else 1, color=C_RED)
    tc = w['tile']['counts']
    pen.text(6, ph - 3, 'WC %s (%s) – thiết bị FOTARI' % (K, w['flat']), h=2.2, ha='left', va='top', bold=True)
    leg = [' · '.join('%d %s' % (f['no'], SHORT[f['key']]) for f in w['fixtures'][:5]), ' · '.join('%d %s' % (f['no'], SHORT[f['key']]) for f in w['fixtures'][5:])]
    pen.text(6, ph - 3 - 2.6 * fsc * 1.15, leg[0] + '\n' + leg[1], h=1.3, ha='left', va='top', color=C_BLUE)
    xb = 6 + Wm * k + gap
    pen.text(xb, ph - 3, 'Gạch sàn terrazzo 30×60: cần %d viên' % tc['tiles_net'], h=2.2, ha='left', va='top', bold=True)
    pen.text(xb, ph - 3 - 2.6 * fsc * 1.15, 'tường %s m: %d viên · %d WC: %d hộp · phễu %s mm · dốc %s %%\ntrắng = nguyên · cam = cắt thẳng · hồng = cắt chéo · ★ bắt đầu' % (
        vn(w['wall_tile']['height_m']), w['wall_tile']['tiles_net'], len(D['wcs']), D['totals']['boxes'], sg1(w['levels']['drain_rel_mm']), pct(w['levels']['slope_pct'])), h=1.3, ha='left', va='top', color=C_BLUE)
    out = os.path.join(OUTD, 'WC_%s_phone.png' % K)
    dpi = 1600 / (paper_w / 25.4)
    fig.savefig(out, dpi=dpi)
    plt.close(fig)
    return out


PHONEDIMS = {   # vài kích thước định vị cho ảnh điện thoại (mm tới tường thô)
    'A': [('h', -3.70, 0.15, 1.25), ('h', -3.70, 1.25, 1.65), ('h', -3.70, 1.65, 2.075), ('h', -3.70, 2.075, 2.75), ('v', 1.52, -4.975, -4.45)],
    'B': [('h', -7.78, 0.15, 0.59), ('h', -7.78, 0.59, 1.39), ('h', -7.78, 1.39, 1.80), ('v', 2.02, -8.42, -8.00), ('v', 2.02, -9.39, -8.42), ('v', 2.02, -9.85, -9.39)],
    'D': [('h', -3.33, 0.125, 0.58), ('h', -3.33, 0.58, 1.55), ('h', -3.33, 1.55, 2.37)],
    'E': [('v', 6.90, -7.81, -7.35), ('v', 6.90, -8.60, -7.81), ('v', 6.90, -9.36, -8.60), ('v', 6.90, -9.875, -9.36)],
    'G': [('h', -8.06, 6.76, 7.20), ('h', -8.06, 7.20, 8.05), ('h', -8.06, 8.05, 8.80)],
}

SHORT = dict(bon_cau='bồn cầu', van_t='van T+vòi xịt', sen_cay='sen cây', pheu='phễu', ban_da='bàn đá', lavabo='lavabo',
             voi='vòi', guong='gương', mang_khan='máng khăn', binh_nl='bình NL')


# ------------------------------------------------------------------ bìa
def cover(pdf):
    fig = plt.figure(figsize=(A3W / 25.4, A3H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, A3W)
    ax.set_ylim(0, A3H)
    ax.set_aspect('equal')
    ax.axis('off')
    pen = Pen(ax)
    x0, y = title_block(pen, None, 'WC-00', '', '', 1)
    order = list(D['wcs'])          # R4: A, D, E, G (WC B giữ nguyên – kept_wcs)
    kept = D.get('kept_wcs') or {}
    pen.text(16, A3H - 19, 'BỐ TRÍ %d NHÀ VỆ SINH CĂN HỘ (%s) – FOTARI + GẠCH TERRAZZO 30×60 SÀN + TƯỜNG CAO 2,7 m, BỎ KÍNH (R4)' % (len(order), ', '.join(order)), h=3.4, ha='left', bold=True)
    pen.text(16, A3H - 25.5, 'Chủ nhà 25/11: "bố trí 5 nhà vệ sinh mới" (combo FOTARI 5.690.000đ/bộ). 26/11: "ốp tường + nền nhà vệ sinh + bỏ kính" (gạch terrazzo trắng 30×60 mờ theo ảnh, bỏ vách kính tắm); '
             '11:55 "wc ốp cao 2m7 thôi nhé"; 11:56 "wc b là nvs cũ, ko ốp, dùng lại" → WC B giữ nguyên.', h=1.6, ha='left')
    sc = 50
    xx = 16
    ytop = A3H - 33
    for K in order:
        w = D['wcs'][K]
        win = window(w, pad=0.15)
        wb = win.bounds
        k = 1000.0 / sc
        Hm = (wb[3] - wb[1]) * k
        Wm = (wb[2] - wb[0]) * k
        v = V(xx, ytop - 8 - Hm, sc, wb[0], wb[1])
        plan_tiles(pen, v, w, win, small=True)
        draw_fixtures(pen, v, w, small=True)
        pen.text(xx, ytop - 3, 'WC %s – %s (%s, %s)' % (K, w['flat'], w['room'], w['fl']), h=1.9, ha='left', bold=True)
        pen.text(xx, ytop - 10 - Hm - 3, 'sàn %d · tường %d viên · phễu %s' % (w['tile']['counts']['tiles_net'], w['wall_tile']['tiles_net'], sg1(w['levels']['drain_rel_mm'])), h=1.4, ha='left')
        xx += Wm + 7
    for K, k_ in kept.items():       # WC giữ nguyên: ô chữ thay cho mặt bằng
        bw, bh = 62, 34
        pen.rect(xx, ytop - 8 - bh, xx + bw, ytop - 8, fc='#f4f4f4', ec=C_GREY, lw=0.4, ls=(0, (3, 2)))
        pen.text(xx, ytop - 3, 'WC %s – %s (%s, %s)' % (K, k_['flat'], k_['room'], k_['fl']), h=1.9, ha='left', bold=True)
        yk = paragraph(pen, xx + 2.5, ytop - 12.5, ['GIỮ NGUYÊN – WC cũ dùng lại (chủ nhà 26/11).', 'Giữ: ' + '; '.join(k_['keeps']) + '.',
                                                   'Không thuộc gói: FOTARI, gạch terrazzo, chống thấm, hộp ốp, dời ống.'], 64, h=1.5, gap=0.6, bullet='')
        if k_.get('pending_short'):      # trục đứng chung qua góc WC B (đề xuất MEP 24/11) – chưa chốt
            paragraph(pen, xx + 2.5, yk, ['CHỜ MEP: ' + k_['pending_short'] + '.'], 64, h=1.5, gap=0.6, bullet='', color=C_RED)
        xx += bw + 7
    pen.text(16, ytop - 96, 'Mặt bằng nhỏ 1:50 (gạch sàn 300×600): trắng = viên nguyên, cam = mảnh cắt thẳng, hồng = cắt chéo về phễu, ★ = điểm bắt đầu lát, nét đỏ = đường gãy dốc. Không còn vách kính.',
             h=1.4, ha='left', color='#555555')
    y0 = ytop - 102
    rows = []
    for K in order:
        w = D['wcs'][K]
        tc = w['tile']['counts']
        lv = w['levels']
        wt = w['wall_tile']
        rows.append([K + ' (' + w['room'] + ')', vn(tc['floor_m2']), tc['full'], tc['cut'], tc['diag_cells'], tc['min_cut_mm'], tc['tiles_net'],
                     vn(wt['area_m2'], 1), wt['tiles_net'], tc['tiles_buy'] + wt['tiles_buy'], pct(lv['slope_pct']), sg1(lv['drain_rel_mm']), PHEU_O.get(w['tile']['mode'], '')])
    T_ = D['totals']
    rows.append(['TỔNG (tính riêng)', vn(T_['floor_m2']), T_['tiles_full'], T_['cut_cells'], T_['diag_cells'], '', T_['floor']['tiles_net_if_separate'],
                 vn(T_['wall_m2'], 1), T_['wall']['tiles_net_if_separate'], T_['tiles_buy_sum_per_wc'], '', '', ''])
    rows.append(['MUA CHUNG %d WC' % len(order), '', '', '', '', '', T_['floor']['tiles_net'], '', T_['wall']['tiles_net'], '%d viên → %d hộp*' % (T_['tiles_buy'], T_['boxes']), '', '', ''])
    cols = [('WC', 22, 'left'), ('Sàn m²', 12, 'c'), ('Nguyên', 12, 'c'), ('Ô cắt', 11, 'c'), ('Cắt chéo', 14, 'c'), ('Mảnh nhỏ nhất', 20, 'c'),
            ('Viên sàn', 14, 'c'), ('Tường m²', 14, 'c'), ('Viên tường', 16, 'c'), ('Mua sàn+tường (+10 %)', 34, 'c'), ('Dốc %', 11, 'c'), ('Phễu mm', 13, 'c'), ('Phễu ở', 24, 'c')]
    pen.text(16, y0 + 2, 'KHỐI LƯỢNG GẠCH TERRAZZO 30×60 – %d WC, SÀN + TƯỜNG CAO 2,7 m (T3 tới trần; giả định 8 viên = 1,44 m²/hộp; WC B giữ nguyên – không tính)' % len(order), h=2.1, ha='left', bold=True)
    yy = table(pen, 16, y0, cols, rows, h=1.4, rowh=3.5)
    pen.text(16, yy - 3.2, '* ' + T_['boxes_note'] + '.', h=1.35, ha='left')
    yy -= 3.2
    for i_, l_ in enumerate(wraptext('Giá gạch: chờ báo giá (chưa có mã/giá). Gạch mờ – thử ướt có xà phòng tại cửa hàng cho sàn. ' + T_['note'], 160)):
        pen.text(16, yy - 3.2 - i_ * 2.3, l_, h=1.35, ha='left')
    yy -= 2.3 * (i_)
    y1 = yy - 9
    cs = D['costs']
    pen.text(16, y1 + 2, 'CHI PHÍ (combo + đồ ngoài combo – ước tính, phải hỏi báo giá)', h=2.1, ha='left', bold=True)
    rows = []
    for it in cs['items']:
        tot = it['total']
        ts = 'chờ báo giá' if tot is None else (('%s–%s' % (vn(tot[0] / 1e6, 2), vn(tot[1] / 1e6, 2))) if isinstance(tot, list) else vn(tot / 1e6, 2))
        rows.append([it['item'], ('%s %s' % (vn(it['qty'], 1) if isinstance(it['qty'], float) else it['qty'], it['unit'])), ts, it['src']])
    rows.append(['TỔNG %d dòng đầu (chưa gồm gạch – chờ giá; không kể bình NL)' % cs['core_items'], '', vn(cs['sum_core'][0] / 1e6, 1), 'đã bỏ vách kính + cửa kính G'])
    rows.append(['TỔNG tất cả các dòng (chưa gồm gạch)', '', vn(cs['sum_all'][0] / 1e6, 1), ''])
    yy = table(pen, 16, y1, [('Hạng mục', 104, 'left'), ('SL', 18, 'c'), ('Thành tiền (tr)', 24, 'c'), ('Nguồn giá', 72, 'left')], rows, h=1.3, rowh=2.9)
    for i_, l_ in enumerate(wraptext(cs['note'], 150)):
        pen.text(16, yy - 2.8 - i_ * 2.2, l_, h=1.3, ha='left', color='#555555')
    qx, qy = 238, y0 + 2
    pen.text(qx, qy, 'ĐÃ CHỐT 26/11', h=2.1, ha='left', bold=True, color=C_GREEN)
    qy = paragraph(pen, qx, qy - 3.6, D['meta'].get('decided', []), 98, h=1.55, gap=0.6, color=C_GREEN) - 2.5
    pen.text(qx, qy, 'CẦN CHỦ NHÀ TRẢ LỜI', h=2.1, ha='left', bold=True)
    paragraph(pen, qx, qy - 3.6, ['%d. %s' % (i_ + 1, q_) for i_, q_ in enumerate(D['questions'])], 98, h=1.55, gap=0.6, bullet='', ymin=13)
    x = x0 + 2.5
    y -= 3.5
    pen.text(x, y, 'ĐIỂM CHÍNH', h=1.8, ha='left', bold=True)
    y -= 3.4
    pts = []
    for K in order:
        w = D['wcs'][K]
        bad = []
        for c in w['checks']:
            if not c['ok']:
                nm = next((v_ for k_, v_ in BADSHORT if c['item'].startswith(k_)), c['item'])
                if nm not in bad:
                    bad.append(nm)
        pts.append('%s: %s' % (K, COVERPT[K]) + ('. LƯU Ý: ' + ', '.join(bad) if bad else ''))
    for K, k_ in kept.items():
        pts.append('%s: GIỮ NGUYÊN – WC cũ dùng lại (chủ nhà 26/11): không gạch mới, không FOTARI, giữ kính G08a + G08b, phễu + nền + ống cũ' % K
                   + ('; chờ MEP: ' + k_['pending_short'] if k_.get('pending_short') else ''))
    pts.append('Sen cây: 2 đầu chờ cách 150, nóng trái; sửa ở cả %d WC. Lavabo: đầu chờ tâm chậu ±100.' % len(order))
    pts.append('Gạch terrazzo 30×60: sàn lát 300×600 – mỗi WC chọn hướng viên + vị trí phễu ít mảnh hẹp nhất (phễu D, G chưa khoan dời ≤ 50 mm); tường nằm ngang cao 2,7 m từ sàn WC (T3 tới trần thả). Không kính → cả WC ướt, chống thấm thêm.')
    pts.append('Cao độ: lớp chống thấm + cán dốc + gạch tối thiểu 41 mm tại phễu → WC T3 (D, E) cao hơn sàn phòng ≈ 6,5 cm, G ≈ 3 cm nếu BTCT đúng +7,200; T2 (A) 0–3,5 cm tuỳ lớp nền cũ – đo khi bóc nền rồi chốt.')
    y = paragraph(pen, x, y, pts, 42, h=1.55, gap=0.6, ymin=56)
    footer(pen, x0, 'WC-00', 'Bìa – %d WC căn hộ (WC B giữ nguyên): mặt bằng nhỏ, gạch terrazzo sàn + tường, chi phí' % len(order), 1, len(order) + 1, '1:50')
    fig.savefig(os.path.join(OUTD, 'WC_00_bia.png'), dpi=200)
    pdf.savefig(fig)
    plt.close(fig)


PHEU_O = {'corner': 'góc 4 viên', 'edge_long': 'giữa mạch dài', 'edge_short': 'giữa mạch ngắn', 'center': 'giữa 1 viên'}

BADSHORT = [('Tim bồn cầu', 'khoảng 2 bên bồn cầu < 381'), ('Trống trước bồn cầu tới cung', 'cánh cửa mở vào trước bồn cầu'),
            ('Trống trước bồn cầu nếu', 'bồn cầu sâu > 660 không lọt'), ('Khu tắm', 'chỗ đứng tắm < 762'), ('Tim lavabo', 'lavabo cách hộp gen 350'), ('Hộp/lõi ống lavabo', 'hộp ống lavabo sát chân bồn cầu')]

COVERPT = {
    'A': 'bồn cầu dời tim −140 (cách đều hộp K2), van T sang tường T2-W05a; ống lavabo qua lớp cán cần BTCT thấp; bỏ kính T2-G04',
    'D': 'bàn đá dời 325 lên trên lõi thoát; bỏ kính; bồn cầu sâu ≤ 660; bát sen sát bồn cầu – nên rèm',
    'E': 'ống lavabo đi hộp chân tường, lõi LK3-09 dời; bàn đá −30; bình NL nâng +1,95; bỏ kính',
    'G': 'bỏ kính (không làm cửa kính mở 600); công tắc/ổ cắm dời; sàn ALC → WC cao hơn phòng %d mm' % round((D['wcs']['G']['levels']['design_zero'] - D['wcs']['G']['levels']['ffl']) * 1000),
}


def main():
    only = sys.argv[1:]
    order = list(D['wcs'])          # R4: A, D, E, G
    npg = len(order) + 1
    pdfp = os.path.join(ROOT, 'bo_tri_%d_WC.pdf' % len(order))
    if only:
        for i, K in enumerate(order):
            if K in only:
                print(sheet(D['wcs'][K], i + 2, npg, None))
                print(phone(D['wcs'][K]))
        if 'cover' in only:
            class _N:
                def savefig(self, f):
                    pass
            cover(_N())
        return
    with PdfPages(pdfp) as pdf:
        cover(pdf)
        for i, K in enumerate(order):
            print(sheet(D['wcs'][K], i + 2, npg, pdf))
            print(phone(D['wcs'][K]))
    print(pdfp)


if __name__ == '__main__':
    main()
