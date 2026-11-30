"""Find zig-zag (hot water) runs: chains of small 2-segment V drawings of a given width. Prints runs (scene m).
usage: zigzag.py page"""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *
from calib import calibrate


def zig_points(p, width=1.08):
    M, *_ = calibrate(p)
    doc, pg = open_page(p)
    pts = []
    for i, d in enumerate(pg.get_drawings()):
        w = d.get('width') or 0
        if abs(w - width) < 0.01 and len(d['items']) == 2 and all(it[0] == 'l' for it in d['items']):
            s = drawing_segments(d)
            L = sum(math.hypot(a[2] - a[0], a[3] - a[1]) for a in s) / 31.17
            if L < 0.12:
                a = apply(M, s[0][0], s[0][1]); c = apply(M, s[1][2], s[1][3]); b = apply(M, s[0][2], s[0][3])
                pts.append(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, i, a, b, c))
    return pts


def chains(pts, link=0.13):
    n = len(pts); par = list(range(n))
    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            if abs(pts[i][0] - pts[j][0]) < link and abs(pts[i][1] - pts[j][1]) < link:
                par[f(i)] = f(j)
    g = {}
    for i in range(n):
        g.setdefault(f(i), []).append(pts[i])
    return list(g.values())


if __name__ == '__main__':
    p = int(sys.argv[1])
    for ch in sorted(chains(zig_points(p)), key=lambda c: -len(c)):
        xs = [q[0] for q in ch]; ys = [q[1] for q in ch]
        print(f'n={len(ch):3d} x {min(xs):6.2f}..{max(xs):6.2f}  y {min(ys):6.2f}..{max(ys):6.2f}  ids {min(q[2] for q in ch)}-{max(q[2] for q in ch)}')
