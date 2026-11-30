# -*- coding: utf-8 -*-
"""
cad2d.py – lớp vẽ 2D kiểu CAD dùng chung cho ve_ban_ve.py

* Sheet: danh sách primitive trên giấy (đơn vị mm giấy, khổ A3 ngang 420×297).
* View: phép biến đổi toạ độ mô hình (m) → giấy (mm) theo tỉ lệ.
* Scene: khử nét khuất bằng shapely (vẽ gần → xa, phần bị vật gần che bị cắt bỏ),
  dùng chung cho PDF/PNG (matplotlib) và DXF (ezdxf) – không phụ thuộc màu nền.
* Hatch: BTCT (xám + gạch chéo), gạch cũ (gạch chéo), xây mới/AAC (lưới chéo), ALC (chấm),
  thép (đen đặc), kính (xanh nhạt), đất.
* Ký hiệu: cao độ ▽, trục, đường kích thước (mm), chú thích có đường dẫn, ký hiệu mặt cắt.
"""
import math
import numpy as np
import shapely
from shapely.geometry import (Polygon, MultiPolygon, LineString, MultiLineString,
                              GeometryCollection, Point, box)
from shapely.ops import unary_union
from shapely import affinity

A3W, A3H = 420.0, 297.0
PT = 72.0 / 25.4            # point / mm
CAP = 0.729                 # chiều cao chữ hoa DejaVu Sans / em

# --------------------------------------------------------------------------- hình học
def iter_lines(g):
    if g is None or g.is_empty:
        return
    t = g.geom_type
    if t in ('LineString', 'LinearRing'):
        yield LineString(g.coords)
    elif t == 'Polygon':
        yield LineString(g.exterior.coords)
        for r in g.interiors:
            yield LineString(r.coords)
    elif t in ('MultiLineString', 'MultiPolygon', 'GeometryCollection'):
        for p in g.geoms:
            yield from iter_lines(p)


def iter_polys(g):
    if g is None or g.is_empty:
        return
    t = g.geom_type
    if t == 'Polygon':
        yield g
    elif t in ('MultiPolygon', 'GeometryCollection'):
        for p in g.geoms:
            yield from iter_polys(p)


def fixpoly(g):
    if g is None or g.is_empty:
        return g
    if not g.is_valid:
        g = shapely.make_valid(g)
    ps = [p for p in iter_polys(g) if p.area > 1e-12]
    if not ps:
        return Polygon()
    return ps[0] if len(ps) == 1 else MultiPolygon(ps)


def rect(h0, h1, z0, z1):
    return box(min(h0, h1), min(z0, z1), max(h0, h1), max(z0, z1))


def ring(pts):
    return LineString(list(pts) + [pts[0]])


def union2(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return fixpoly(unary_union([a, b]))


# --------------------------------------------------------------------------- Sheet
class Sheet:
    def __init__(self, num, code, title, scale, kind='KT', fname=None, subtitle=''):
        self.num = num          # số hiệu tờ (KT-01 …)
        self.code = code        # mã bản vẽ (MĐ-01 …)
        self.title = title
        self.subtitle = subtitle
        self.scale = scale
        self.kind = kind
        self.fname = fname or num
        self.prims = []
        self.idx = 0
        self.total = 0

    # ---- primitive
    def pl(self, pts, layer='KT-KHAC', lw=0.18, ls='-', color='k', closed=False, z=3):
        pts = np.asarray(pts, float)
        if len(pts) < 2:
            return
        self.prims.append(dict(kind='pl', pts=pts, layer=layer, lw=lw, ls=ls,
                               color=color, closed=closed, z=z))

    def line(self, x0, y0, x1, y1, **kw):
        self.pl([(x0, y0), (x1, y1)], **kw)

    def rectp(self, x0, y0, x1, y1, **kw):
        self.pl([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], closed=True, **kw)

    def glines(self, g, **kw):
        for ls in iter_lines(g):
            c = np.asarray(ls.coords)
            if len(c) >= 2:
                self.pl(c, **kw)

    def fill(self, g, color, layer='HATCH', z=1):
        for p in iter_polys(g):
            if p.area > 1e-6:
                self.prims.append(dict(kind='fill', poly=p, color=color, layer=layer, z=z))

    def dots(self, xy, layer='HATCH', r=0.09, color='k', z=2):
        xy = np.asarray(xy, float).reshape(-1, 2)
        if len(xy):
            self.prims.append(dict(kind='dots', xy=xy, layer=layer, r=r, color=color, z=z))

    def text(self, x, y, s, h=1.8, layer='TEXT', ha='left', va='baseline', rot=0.0,
             color='k', bold=False, italic=False, mask=False, z=6):
        if s is None or s == '':
            return
        self.prims.append(dict(kind='text', x=x, y=y, s=str(s), h=h, layer=layer, ha=ha, va=va,
                               rot=rot, color=color, bold=bold, italic=italic, mask=mask, z=z))

    def circle(self, x, y, r, layer='KT-KHAC', lw=0.18, color='k', fill=None, z=3):
        self.prims.append(dict(kind='circle', x=x, y=y, r=r, layer=layer, lw=lw,
                               color=color, fillc=fill, z=z))


def text_w(s, h):
    """ước lượng bề rộng chữ (mm) – DejaVu Sans"""
    w = 0.0
    for ch in str(s):
        if ch in 'iIl.,:;|!\'’ ':
            w += 0.40
        elif ch in 'mwMW':
            w += 1.15
        elif ch.isupper() or ch.isdigit():
            w += 0.92
        else:
            w += 0.80
    return w * h


# --------------------------------------------------------------------------- View
class View:
    """toạ độ mô hình (h, v) [m] → giấy [mm]; (h0, v0) nằm tại (ox, oy) trên giấy"""

    def __init__(self, sh, ox, oy, scale, h0=0.0, v0=0.0):
        self.sh = sh
        self.k = 1000.0 / scale
        self.ox, self.oy, self.h0, self.v0 = ox, oy, h0, v0
        self.scale = scale

    def P(self, h, v):
        return (self.ox + (h - self.h0) * self.k, self.oy + (v - self.v0) * self.k)

    def X(self, h):
        return self.ox + (h - self.h0) * self.k

    def Y(self, v):
        return self.oy + (v - self.v0) * self.k

    def T(self, g):
        return affinity.affine_transform(
            g, [self.k, 0, 0, self.k, self.ox - self.h0 * self.k, self.oy - self.v0 * self.k])

    def pts(self, pts):
        return [self.P(h, v) for h, v in pts]

    # tiện ích vẽ trực tiếp theo toạ độ mô hình
    def pl(self, pts, **kw):
        self.sh.pl(self.pts(pts), **kw)

    def rect(self, h0, h1, v0, v1, **kw):
        self.sh.pl(self.pts([(h0, v0), (h1, v0), (h1, v1), (h0, v1)]), closed=True, **kw)

    def text(self, h, v, s, **kw):
        x, y = self.P(h, v)
        self.sh.text(x, y, s, **kw)


# --------------------------------------------------------------------------- vật liệu / hatch
MAT = {
    'BTCT':     dict(fill='#b4b4b4', lines=[(45, 1.0)], lc='#3c3c3c'),
    'BTCT_MOI': dict(fill='#b4b4b4', lines=[(45, 1.0), (135, 1.0)], lc='#3c3c3c'),
    'GACH':     dict(fill=None, lines=[(45, 0.65)], lc='#202020'),
    'GACH_MOI': dict(fill=None, lines=[(45, 0.65), (135, 0.65)], lc='#202020'),
    'AAC':      dict(fill=None, lines=[(45, 0.65), (135, 0.65)], lc='#202020'),
    'ALC':      dict(fill='#ffffff', dots=0.48, dr=0.085),
    'THEP':     dict(fill='#000000'),
    'KINH':     dict(fill='#d4e6f1'),
    'DAT':      dict(fill=None, lines=[(45, 1.1)], lc='#606060'),
    'BT_LOT':   dict(fill='#ececec', dots=0.9, dr=0.08),
    'NEN':      dict(fill='#e3e3e3', lines=[(45, 1.6)], lc='#8a8a8a'),
    'VUA':      dict(fill='#f1f1f1', dots=0.7, dr=0.06),
    'GO':       dict(fill='#e9dcc8'),
    'XAM_NHAT': dict(fill='#ececec'),
    'XAM':      dict(fill='#d2d2d2'),
    'THEP_NHAT': dict(fill='#cdd6de'),
    'CACH':     dict(fill='#fff6c8', lines=[(60, 1.2)], lc='#b09a40'),
}


def hatch_lines(poly, ang, sp):
    """đường gạch song song góc ang (độ), bước sp (mm) – căn theo lưới chung (gốc 0,0)"""
    r = affinity.rotate(poly, -ang, origin=(0, 0))
    minx, miny, maxx, maxy = r.bounds
    ys = np.arange(math.floor(miny / sp) * sp, maxy + sp, sp)
    if len(ys) == 0:
        return GeometryCollection()
    ml = MultiLineString([[(minx - 1, y), (maxx + 1, y)] for y in ys])
    inter = r.intersection(ml)
    return affinity.rotate(inter, ang, origin=(0, 0))


def dot_grid(poly, sp):
    minx, miny, maxx, maxy = poly.bounds
    pts = []
    j0 = math.floor(miny / sp)
    for j in range(j0, int(math.ceil(maxy / sp)) + 1):
        y = j * sp
        off = (sp / 2.0) if (j % 2) else 0.0
        xs = np.arange(math.floor(minx / sp) * sp + off, maxx + sp, sp)
        pts.extend([(x, y) for x in xs])
    if not pts:
        return np.zeros((0, 2))
    pts = np.array(pts)
    inner = poly.buffer(-0.12)
    if inner.is_empty:
        inner = poly
    m = shapely.contains_xy(inner, pts[:, 0], pts[:, 1])
    return pts[m]


def hatch(sh, g, mat, layer='HATCH', lw=0.09):
    spec = MAT.get(mat)
    if spec is None or g is None or g.is_empty:
        return
    for p in iter_polys(g):
        if p.area < 0.02:
            continue
        if spec.get('fill'):
            sh.fill(p, spec['fill'], layer=layer, z=1)
        for ang, sp in spec.get('lines', []):
            sh.glines(hatch_lines(p, ang, sp), layer=layer, lw=lw, color=spec.get('lc', 'k'), z=2)
        if spec.get('dots'):
            sh.dots(dot_grid(p, spec['dots']), layer=layer, r=spec.get('dr', 0.08), z=2)


# --------------------------------------------------------------------------- Scene (khử nét khuất)
class Scene:
    """obj: depth (nhỏ = gần), occ (đa giác che), lines [(geom, style)], fills [(poly, color, layer)],
    hatch [(poly, mat)], steel=True → nhìn xuyên kính, glass=True → occ là kính"""

    def __init__(self, eps=1e-5):
        self.objs = []
        self.n = 0
        self.eps = eps
        self.visible = {}

    def add(self, depth, occ=None, lines=(), fills=(), hatch=(), steel=False, glass=False,
            texts=(), noclip=False, key=None):
        self.n += 1
        if occ is not None:
            occ = fixpoly(occ)
            if occ is not None and occ.is_empty:
                occ = None
        self.objs.append(dict(depth=depth, n=self.n, occ=occ, lines=list(lines), fills=list(fills),
                              hatch=list(hatch), steel=steel, glass=glass, texts=list(texts),
                              noclip=noclip, key=key))

    def render(self, view, sh=None):
        sh = sh or view.sh
        objs = sorted(self.objs, key=lambda o: (o['depth'], o['n']))
        occ_op = None
        occ_gl = None
        occ_all = None
        cache = {}
        eps = self.eps

        def shrunk(key, g):
            if g is None:
                return None
            c = cache.get(key)
            if c is None or c[0] is not g:
                c = (g, g.buffer(-eps, join_style=2))
                cache[key] = c
            return c[1]
        for o in objs:
            if o['noclip']:
                clip = None
            else:
                clip = shrunk('op', occ_op) if o['steel'] else shrunk('all', occ_all)
            for g, st in o['lines']:
                if g is None or g.is_empty:
                    continue
                vis = g if clip is None else g.difference(clip)
                if not vis.is_empty:
                    sh.glines(view.T(vis), **st)
            for g, color, layer in o['fills']:
                if g is None or g.is_empty:
                    continue
                vis = g if clip is None else fixpoly(g.difference(clip))
                if vis is not None and not vis.is_empty:
                    sh.fill(view.T(vis), color, layer=layer, z=1)
            for g, mat in o['hatch']:
                if g is None or g.is_empty:
                    continue
                vis = g if clip is None else fixpoly(g.difference(clip))
                if vis is not None and not vis.is_empty:
                    hatch(sh, view.T(vis), mat)
            for (h, v, s, kw) in o['texts']:
                view.text(h, v, s, **kw)
            if o['key'] is not None and o['occ'] is not None:
                vis = o['occ'] if clip is None else fixpoly(o['occ'].difference(clip))
                if vis is not None and not vis.is_empty:
                    prev = self.visible.get(o['key'])
                    self.visible[o['key']] = vis if prev is None else union2(prev, vis)
            if o['occ'] is not None:
                if o['glass']:
                    occ_gl = union2(occ_gl, o['occ'])
                else:
                    occ_op = union2(occ_op, o['occ'])
                occ_all = union2(occ_op, occ_gl)


# --------------------------------------------------------------------------- ký hiệu
def fmt_level(z):
    if abs(z) < 5e-4:
        return '±0.000'
    return ('+' if z > 0 else '-') + f'{abs(z):.3f}'


def level_marker(sh, x, y, z, desc=None, side='right', x_from=None, tail=None, h=1.8,
                 layer='DIM', descmax=None):
    """ký hiệu cao độ: tam giác chạm vạch cao độ, số cao độ + mô tả trên vạch ngang"""
    d = 1 if side == 'right' else -1
    t = fmt_level(z)
    tw = text_w(t, h)
    hd = h * 0.74
    dw = text_w(desc, hd) + 1.2 if desc else 0.0
    tail = tail or (tw + 2.6 + dw)
    if x_from is not None:
        sh.line(x_from, y, x + d * 1.5, y, layer=layer, lw=0.13)
    else:
        sh.line(x - d * 2.0, y, x + d * 1.5, y, layer=layer, lw=0.13)
    s = 1.2
    sh.pl([(x, y), (x - s, y + 2.0), (x + s, y + 2.0)], closed=True, layer=layer, lw=0.18)
    sh.fill(Polygon([(x, y), (x - d * s, y + 2.0), (x, y + 2.0)]), '#000000', layer=layer, z=4)
    sh.line(x - d * s, y + 2.0, x + d * tail, y + 2.0, layer=layer, lw=0.18)
    sh.text(x + d * 1.6, y + 2.4, t, h=h, layer=layer, ha='left' if d > 0 else 'right')
    if desc:
        sh.text(x + d * (1.6 + tw + 1.2), y + 2.4, desc, h=hd, layer=layer,
                ha='left' if d > 0 else 'right', color='#383838')


def grid_bubble(sh, x, y, name, r=3.0, layer='TRUC'):
    sh.circle(x, y, r, layer=layer, lw=0.25)
    hh = 2.4 if len(name) <= 1 else 2.0
    sh.text(x, y, name, h=hh, layer=layer, ha='center', va='center', bold=False)


def grid_line(sh, x0, y0, x1, y1, layer='TRUC'):
    sh.line(x0, y0, x1, y1, layer=layer, lw=0.13, ls='dashdot', color='#404040')


def _tick(sh, x, y, layer, size=0.8):
    sh.line(x - size, y - size, x + size, y + size, layer=layer, lw=0.3)


def _place_level(levels, a, b):
    for lv, iv in enumerate(levels):
        if all(b < x0 - 0.4 or a > x1 + 0.4 for x0, x1 in iv):
            iv.append((a, b))
            return lv
    levels.append([(a, b)])
    return len(levels) - 1


def dim_h(sh, xs, y, ext_from=None, h=1.6, layer='DIM', values=None, gap=1.0, above=True,
          over=1.5, txt_min=None):
    """chuỗi kích thước ngang (giấy mm); values = chữ (mm) cho từng đoạn"""
    xs = list(xs)
    if len(xs) < 2:
        return
    sh.line(xs[0] - over, y, xs[-1] + over, y, layer=layer, lw=0.13)
    for i, x in enumerate(xs):
        if ext_from is not None:
            yf = ext_from[i] if isinstance(ext_from, (list, tuple)) else ext_from
            if yf is not None:
                s = 1 if yf > y else -1
                sh.line(x, yf - s * gap, x, y - s * 1.2, layer=layer, lw=0.13)
        _tick(sh, x, y, layer)
    levels = []
    order = sorted(range(len(xs) - 1), key=lambda i: -(xs[i + 1] - xs[i]))
    for i in order:
        a, b = xs[i], xs[i + 1]
        val = values[i] if values is not None else None
        if val is None:
            continue
        s = str(val)
        tw = text_w(s, h)
        xm = (a + b) / 2
        if tw + 0.6 <= (b - a):
            lv = _place_level(levels, xm - tw / 2, xm + tw / 2)
        else:
            lv = _place_level(levels, xm - tw / 2, xm + tw / 2)
            lv = max(lv, 1) if len(levels) > 1 or lv > 0 else lv
        yy = (y + 0.7 + lv * (h + 0.9)) if above else (y - 0.7 - h - lv * (h + 0.9))
        sh.text(xm, yy, s, h=h, layer=layer, ha='center', va='baseline')


def dim_v(sh, ys, x, ext_from=None, h=1.6, layer='DIM', values=None, gap=1.0, left=True, over=1.5):
    ys = list(ys)
    if len(ys) < 2:
        return
    sh.line(x, ys[0] - over, x, ys[-1] + over, layer=layer, lw=0.13)
    for i, y in enumerate(ys):
        if ext_from is not None:
            xf = ext_from[i] if isinstance(ext_from, (list, tuple)) else ext_from
            if xf is not None:
                s = 1 if xf > x else -1
                sh.line(xf - s * gap, y, x - s * 1.2, y, layer=layer, lw=0.13)
        sh.line(x - 0.8, y - 0.8, x + 0.8, y + 0.8, layer=layer, lw=0.3)
    levels = []
    order = sorted(range(len(ys) - 1), key=lambda i: -(ys[i + 1] - ys[i]))
    for i in order:
        a, b = ys[i], ys[i + 1]
        val = values[i] if values is not None else None
        if val is None:
            continue
        s = str(val)
        tw = text_w(s, h)
        ym = (a + b) / 2
        lv = _place_level(levels, ym - tw / 2, ym + tw / 2)
        xx = (x - 0.7 - lv * (h + 0.9)) if left else (x + 0.7 + h + lv * (h + 0.9))
        sh.text(xx, ym, s, h=h, layer=layer, ha='center', va='baseline', rot=90)


def leader(sh, x0, y0, x1, y1, lines, h=1.7, layer='TEXT', side=None, dot=True, color='k',
           shelf=True, bold_first=False):
    """đường dẫn chú thích: (x0,y0) điểm chỉ → (x1,y1) gối chữ; chữ nằm trên vạch ngang"""
    if isinstance(lines, str):
        lines = [lines]
    side = side or ('right' if x1 >= x0 else 'left')
    d = 1 if side == 'right' else -1
    w = max(text_w(s, h) for s in lines) + 1.0
    sh.line(x0, y0, x1, y1, layer=layer, lw=0.13, color=color)
    if shelf:
        sh.line(x1, y1, x1 + d * w, y1, layer=layer, lw=0.13, color=color)
    if dot:
        sh.circle(x0, y0, 0.35, layer=layer, lw=0.1, color=color, fill=color)
    n = len(lines)
    for i, s in enumerate(lines):
        yy = y1 + 0.6 + (n - 1 - i) * h * 1.45
        sh.text(x1 + d * 0.5, yy, s, h=h, layer=layer, ha='left' if d > 0 else 'right',
                color=color, bold=(bold_first and i == 0))


def view_title(sh, x, y, title, scale_txt=None, h=3.2, layer='TEXT', ha='center'):
    tw = text_w(title, h) * 1.04
    sh.text(x, y, title, h=h, layer=layer, ha=ha, bold=True)
    if ha == 'center':
        x0, x1 = x - tw / 2, x + tw / 2
    elif ha == 'left':
        x0, x1 = x, x + tw
    else:
        x0, x1 = x - tw, x
    sh.line(x0, y - 1.0, x1, y - 1.0, layer=layer, lw=0.5)
    sh.line(x0, y - 1.7, x1, y - 1.7, layer=layer, lw=0.13)
    if scale_txt:
        sh.text((x0 + x1) / 2, y - 4.6, scale_txt, h=2.0, layer=layer, ha='center')


def section_mark(sh, x0, y0, x1, y1, look, name, hl=True, layer='TRUC', color=None, ext=0):
    """ký hiệu mặt cắt trên mặt bằng: 2 vạch đậm ở 2 đầu + mũi tên hướng nhìn + chữ"""
    c = color or ('#c00000' if hl else '#404040')
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    lx, ly = look
    sh.line(x0, y0, x1, y1, layer=layer, lw=0.13, ls='dashdot', color=c)
    for (px, py), sgn in (((x0, y0), 1), ((x1, y1), -1)):
        qx, qy = px + sgn * ux * 4.0, py + sgn * uy * 4.0
        sh.line(px, py, qx, qy, layer=layer, lw=0.6 if hl else 0.4, color=c)
        # mũi tên hướng nhìn
        ax, ay = px + lx * 3.2, py + ly * 3.2
        sh.line(px, py, ax, ay, layer=layer, lw=0.25, color=c)
        tri = Polygon([(ax + lx * 1.6, ay + ly * 1.6), (ax - ly * 0.9, ay + lx * 0.9),
                       (ax + ly * 0.9, ay - lx * 0.9)])
        sh.fill(tri, c, layer=layer, z=4)
        tx, ty = px - sgn * ux * 2.6 + lx * 1.2, py - sgn * uy * 2.6 + ly * 1.2
        sh.text(tx, ty, name, h=2.6 if hl else 2.2, layer=layer, ha='center', va='center',
                bold=True, color=c)


def north_arrow(sh, x, y, ang_deg, r=5.0, layer='KT-KHAC'):
    """mũi tên chỉ hướng Bắc; ang_deg = góc của hướng Bắc trên giấy (0 = sang phải)"""
    a = math.radians(ang_deg)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    sh.circle(x, y, r, layer=layer, lw=0.25)
    tip = (x + ux * r * 1.05, y + uy * r * 1.05)
    left = (x - ux * r * 0.6 + px * r * 0.45, y - uy * r * 0.6 + py * r * 0.45)
    right = (x - ux * r * 0.6 - px * r * 0.45, y - uy * r * 0.6 - py * r * 0.45)
    sh.pl([tip, left, (x, y), right], closed=True, layer=layer, lw=0.25)
    sh.fill(Polygon([tip, left, (x, y)]), '#000000', layer=layer, z=4)
    sh.text(x + ux * (r + 4.6), y + uy * (r + 4.6), 'BẮC', h=1.9, layer=layer, ha='center',
            va='center', bold=True)


def break_line(sh, x0, y0, x1, y1, layer='KT-KHAC', lw=0.18):
    """nét cắt lửng (zig-zag ở giữa)"""
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    px, py = -uy, ux
    m = L / 2
    pts = [(x0, y0), (x0 + ux * (m - 1.2), y0 + uy * (m - 1.2)),
           (x0 + ux * (m - 0.5) + px * 1.6, y0 + uy * (m - 0.5) + py * 1.6),
           (x0 + ux * (m + 0.5) - px * 1.6, y0 + uy * (m + 0.5) - py * 1.6),
           (x0 + ux * (m + 1.2), y0 + uy * (m + 1.2)), (x1, y1)]
    sh.pl(pts, layer=layer, lw=lw)


def callouts(sh, items, xR=None, xL=None, yT=None, ylim=(14, 284), h=1.6, wrapw=44,
             layer='TEXT', xlimT=(22, 328)):
    """items: (x0, y0, text, side) toạ độ giấy; side 'R' cột phải (chữ trái-canh), 'L' cột trái,
    'T' dải trên. Tự dãn cách để chữ không chồng."""
    from_ = {'R': [], 'L': [], 'T': []}
    for it in items:
        x0, y0, txt, side = it[:4]
        if isinstance(txt, str):
            ls = []
            for part in txt.split('\n'):
                ls += _wrap(part, wrapw * h * 0.78 if side != 'T' else wrapw * h * 0.78, h)
        else:
            ls = list(txt)
        from_[side].append([x0, y0, ls])
    lh = h * 1.52
    for side, xc in (('R', xR), ('L', xL)):
        its = sorted(from_[side], key=lambda q: -q[1])
        if not its:
            continue
        ys = []
        prev = None
        for x0, y0, ls in its:
            blk = len(ls) * lh
            yt = y0 - 0.6
            if prev is not None:
                yt = min(yt, prev - blk - 1.6)
            ys.append(yt)
            prev = yt
        low = ys[-1] - 0.5
        if low < ylim[0]:
            sft = ylim[0] - low
            ys = [q + sft for q in ys]
            for i in range(1, len(ys)):
                blk = len(its[i][2]) * lh
                if ys[i] > ys[i - 1] - blk - 1.6:
                    ys[i] = ys[i - 1] - blk - 1.6
        for (x0, y0, ls), yy in zip(its, ys):
            d = 1 if side == 'R' else -1
            w = max(text_w(s, h) for s in ls) + 1.0
            xe = xc - d * 2.5
            sh.line(x0, y0, xe, yy, layer=layer, lw=0.13)
            sh.line(xe, yy, xc + d * w, yy, layer=layer, lw=0.13)
            sh.circle(x0, y0, 0.32, layer=layer, lw=0.1, fill='k')
            n = len(ls)
            for i, s in enumerate(ls):
                sh.text(xc + d * 0.3, yy + 0.55 + (n - 1 - i) * lh, s, h=h, layer=layer,
                        ha='left' if d > 0 else 'right')
    its = sorted(from_['T'], key=lambda q: q[0])
    nmax = max([len(q[2]) for q in its] or [1])
    rows = []
    for x0, y0, ls in its:
        w = max(text_w(s, h) for s in ls) + 1.0
        a, b = x0, x0 + w
        if b > xlimT[1]:
            a, b = xlimT[1] - w, xlimT[1]
        r = 0
        while True:
            if r >= len(rows):
                rows.append([])
            if all(b < q0 - 1.5 or a > q1 + 1.5 for q0, q1 in rows[r]):
                rows[r].append((a, b))
                break
            r += 1
        n = len(ls)
        yy = yT + r * (nmax * lh + 2.4)
        sh.line(x0, y0, x0, yy, layer=layer, lw=0.13)
        sh.line(min(a, x0), yy, b, yy, layer=layer, lw=0.13)
        sh.circle(x0, y0, 0.32, layer=layer, lw=0.1, fill='k')
        for i, s in enumerate(ls):
            sh.text(a + 0.3, yy + 0.55 + (n - 1 - i) * lh, s, h=h, layer=layer)


def num_notes(sh, items, xN, yN, colw=100.0, ncol=1, h=1.6, layer='TEXT', title=None,
              rows_per_col=None, r=1.75, start=0):
    """ghi chú đánh số: items = (x0, y0, text, dx, dy) toạ độ giấy; bóng số tại điểm + bảng chữ"""
    lh = h * 1.6
    # bóng số trên hình
    for i, it in enumerate(items):
        x0, y0, txt = it[:3]
        dx, dy = (it[3], it[4]) if len(it) >= 5 else (2.6, 2.6)
        bx, by = x0 + dx, y0 + dy
        L = math.hypot(dx, dy)
        if L > r + 0.2:
            ex, ey = bx - dx / L * r, by - dy / L * r
            sh.line(x0, y0, ex, ey, layer=layer, lw=0.13)
        sh.circle(x0, y0, 0.3, layer=layer, lw=0.1, fill='k')
        sh.circle(bx, by, r, layer=layer, lw=0.2, fill='#ffffff', z=5)
        sh.text(bx, by, str(i + 1 + start), h=1.45 if i + start < 9 else 1.25, ha='center',
                va='center', layer=layer, bold=True, z=7)
    # bảng chữ
    yy = yN
    if title:
        sh.text(xN, yy, title, h=1.8, bold=True, layer=layer)
        yy -= 4.0
    blocks = []
    for i, it in enumerate(items):
        ls = _wrap(it[2], colw - 8.0, h)          # 05/11: chừa 3 mm vì text_w ước hơi hẹp so với chữ thật
        blocks.append(ls)
    if rows_per_col is None:
        tot = sum(len(b) for b in blocks)
        rows_per_col = math.ceil(tot / ncol) + 1
    col = 0
    used = 0
    y = yy
    for i, ls in enumerate(blocks):
        if used + len(ls) > rows_per_col and col < ncol - 1 and used > 0:
            col += 1
            used = 0
            y = yy
        x = xN + col * colw
        sh.circle(x + 1.6, y + 0.55, 1.45, layer=layer, lw=0.18)
        sh.text(x + 1.6, y + 0.55, str(i + 1 + start), h=1.25 if i + start < 9 else 1.05,
                ha='center', va='center', layer=layer, bold=True)
        for j, t in enumerate(ls):
            sh.text(x + 4.0, y - j * lh, t, h=h, layer=layer)
        y -= len(ls) * lh + 1.1
        used += len(ls)
    return y


def _wrap(s, width, h):
    words = s.split(' ')
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if text_w(t, h) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------------- backend matplotlib
LS_MPL = {'-': 'solid', 'dash': (0, (5.0, 2.6)), 'hidden': (0, (3.0, 1.8)),
          'dashdot': (0, (11.0, 2.2, 1.2, 2.2)), 'dot': (0, (0.9, 1.8)),
          'phantom': (0, (11.0, 2.0, 1.2, 2.0, 1.2, 2.0))}


def _poly_path(p):
    from matplotlib.path import Path as MPath
    verts, codes = [], []
    for r in [p.exterior] + list(p.interiors):
        c = np.asarray(r.coords)
        if len(c) < 3:
            continue
        verts.extend(c.tolist())
        codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
    return MPath(verts, codes)


def render_mpl(sh):
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection, PatchCollection
    from matplotlib.patches import PathPatch, Circle as MCircle
    fig = plt.figure(figsize=(A3W / 25.4, A3H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, A3W)
    ax.set_ylim(0, A3H)
    ax.set_aspect('equal')
    ax.axis('off')
    fig.patch.set_facecolor('white')
    groups = {}
    fills = {}
    for p in sh.prims:
        k = p['kind']
        if k == 'pl':
            key = (p['lw'], p['ls'], p['color'], p['z'])
            pts = p['pts']
            if p['closed']:
                pts = np.vstack([pts, pts[:1]])
            groups.setdefault(key, []).append(pts)
        elif k == 'fill':
            fills.setdefault((p['color'], p['z']), []).append(PathPatch(_poly_path(p['poly'])))
        elif k == 'dots':
            d = 2 * p['r'] * PT
            ax.plot(p['xy'][:, 0], p['xy'][:, 1], linestyle='none', marker='o', ms=d, mew=0,
                    color=p['color'], zorder=p['z'])
        elif k == 'circle':
            c = MCircle((p['x'], p['y']), p['r'], fill=p['fillc'] is not None,
                        fc=p['fillc'] or 'none', ec=p['color'], lw=p['lw'] * PT, zorder=p['z'])
            ax.add_patch(c)
        elif k == 'text':
            fs = p['h'] / CAP * PT
            kw = dict(fontsize=fs, ha=p['ha'], va=p['va'], rotation=p['rot'], rotation_mode='anchor',
                      color=p['color'], fontweight='bold' if p['bold'] else 'normal',
                      fontstyle='italic' if p['italic'] else 'normal', zorder=p['z'],
                      family='DejaVu Sans')
            if p['mask']:
                # nền trắng vẽ RIÊNG, thấp hơn chữ một chút → nền của dòng sau không che chân chữ dòng trước
                # (chữ nhiều dòng / chữ sát nhau cùng z); vẫn che nét vẽ (z thấp hơn) như trước
                kw_m = dict(kw, color=(0, 0, 0, 0), zorder=p['z'] - 0.005,
                            bbox=dict(boxstyle='square,pad=0.12', fc='white', ec='none'))
                ax.text(p['x'], p['y'], p['s'], **kw_m)
            ax.text(p['x'], p['y'], p['s'], **kw)
    for (color, z), patches in fills.items():
        pc = PatchCollection(patches, facecolor=color, edgecolor='none', linewidth=0, zorder=z)
        ax.add_collection(pc)
    for (lw, ls, color, z), segs in groups.items():
        lc = LineCollection(segs, linewidths=lw * PT, linestyles=LS_MPL.get(ls, 'solid'),
                            colors=color, zorder=z, capstyle='butt', joinstyle='round')
        ax.add_collection(lc)
    return fig


# --------------------------------------------------------------------------- backend DXF
LAYERS = {
    'KT-TUONG': (7, 'Kiến trúc – tường, sàn, mái (nét cắt/thấy)'),
    'KT-CUA': (4, 'Kiến trúc – cửa, vách kính'),
    'KC-THEP': (5, 'Kết cấu thép mới'),
    'KC-BTCT': (8, 'Kết cấu BTCT hiện hữu'),
    'DIM': (3, 'Kích thước, cao độ'),
    'TEXT': (7, 'Chữ, chú thích'),
    'HATCH': (9, 'Vật liệu (hatch)'),
    'TRUC': (1, 'Lưới trục, ký hiệu mặt cắt'),
    'PHA-DO': (6, 'Phần phá dỡ'),
    'KT-KHAC': (9, 'Lan can, thang, sân, thiết bị'),
    'KHUNG': (7, 'Khung tên, khung bản vẽ'),
}
_LW_OK = [0, 5, 9, 13, 15, 18, 20, 25, 30, 35, 40, 50, 53, 60, 70, 80, 90, 100, 106, 120, 140,
          158, 200, 211]
LT_DXF = {'-': 'Continuous', 'dash': 'HD_DASH', 'hidden': 'HD_HIDDEN', 'dashdot': 'HD_DASHDOT',
          'dot': 'HD_DOT', 'phantom': 'HD_DASHDOT'}


def _lw(mm):
    v = int(round(mm * 100))
    return min(_LW_OK, key=lambda a: abs(a - v))


def _rgb(c):
    import matplotlib.colors as mc
    r, g, b = mc.to_rgb(c)
    return (int(r * 255), int(g * 255), int(b * 255))


def render_dxf(sh, path):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as TA
    doc = ezdxf.new('R2010')
    doc.header['$INSUNITS'] = 4
    doc.header['$MEASUREMENT'] = 1
    doc.header['$LTSCALE'] = 1.0
    doc.header['$LWDISPLAY'] = 1
    lts = doc.linetypes
    lts.add('HD_DASH', pattern=[3.75, 2.5, -1.25], description='__ __ __')
    lts.add('HD_HIDDEN', pattern=[2.4, 1.5, -0.9], description='_ _ _')
    lts.add('HD_DASHDOT', pattern=[7.0, 4.0, -1.0, 0.0, -1.0, 0.0, -1.0],
            description='____ . . ____')
    lts.add('HD_DOT', pattern=[0.8, 0.0, -0.8], description='. . . .')
    for name, (col, desc) in LAYERS.items():
        lay = doc.layers.add(name, color=col)
        lay.description = desc
    doc.styles.add('DEJAVU', font='DejaVuSans.ttf')
    doc.styles.add('DEJAVU_B', font='DejaVuSans-Bold.ttf')
    msp = doc.modelspace()
    amap = {('left', 'baseline'): TA.LEFT, ('center', 'baseline'): TA.CENTER,
            ('right', 'baseline'): TA.RIGHT,
            ('left', 'bottom'): TA.BOTTOM_LEFT, ('center', 'bottom'): TA.BOTTOM_CENTER,
            ('right', 'bottom'): TA.BOTTOM_RIGHT,
            ('left', 'center'): TA.MIDDLE_LEFT, ('center', 'center'): TA.MIDDLE_CENTER,
            ('right', 'center'): TA.MIDDLE_RIGHT,
            ('left', 'top'): TA.TOP_LEFT, ('center', 'top'): TA.TOP_CENTER,
            ('right', 'top'): TA.TOP_RIGHT}

    def colattr(c, d):
        if c in ('k', '#000000', 'black', '#000'):
            d['color'] = 256
        elif c == '#c00000' or c == 'red':
            d['color'] = 1
        else:
            d['true_color'] = ezdxf.colors.rgb2int(_rgb(c))
        return d

    for p in sh.prims:
        k = p['kind']
        if k == 'pl':
            d = colattr(p['color'], {'layer': p['layer'], 'lineweight': _lw(p['lw']),
                                     'linetype': LT_DXF.get(p['ls'], 'Continuous')})
            msp.add_lwpolyline([tuple(map(float, q)) for q in p['pts']], close=p['closed'],
                               dxfattribs=d)
        elif k == 'fill':
            h = msp.add_hatch(dxfattribs={'layer': p['layer']})
            h.set_solid_fill(color=7, style=0, rgb=_rgb(p['color']))
            poly = p['poly']
            ext = list(poly.exterior.coords)[:-1]
            if len(ext) >= 3:
                h.paths.add_polyline_path(ext, is_closed=True, flags=1)
            for r in poly.interiors:
                c = list(r.coords)[:-1]
                if len(c) >= 3:
                    h.paths.add_polyline_path(c, is_closed=True, flags=0)
        elif k == 'dots':
            d = colattr(p['color'], {'layer': p['layer']})
            for x, y in p['xy']:
                msp.add_circle((float(x), float(y)), p['r'], dxfattribs=d)
        elif k == 'circle':
            d = colattr(p['color'], {'layer': p['layer'], 'lineweight': _lw(p['lw'])})
            msp.add_circle((p['x'], p['y']), p['r'], dxfattribs=d)
            if p['fillc'] is not None:
                h = msp.add_hatch(dxfattribs={'layer': p['layer']})
                h.set_solid_fill(color=7, style=0, rgb=_rgb(p['fillc']))
                ed = h.paths.add_edge_path(flags=1)
                ed.add_arc((p['x'], p['y']), p['r'], 0, 360)
        elif k == 'text':
            d = colattr(p['color'], {'layer': p['layer'],
                                     'style': 'DEJAVU_B' if p['bold'] else 'DEJAVU'})
            t = msp.add_text(p['s'], height=p['h'], rotation=p['rot'], dxfattribs=d)
            t.set_placement((p['x'], p['y']), align=amap.get((p['ha'], p['va']), TA.LEFT))
    doc.saveas(str(path))
