"""Find dashed lines drawn as filled thin quads (CB pump line style). Prints chains (scene m)."""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *
from calib import calibrate
from zigzag import chains


def dash_quads(p):
    M, *_ = calibrate(p)
    doc, pg = open_page(p)
    out = []
    for i, d in enumerate(pg.get_drawings()):
        if d['type'] != 'f':
            continue
        segs = drawing_segments(d)
        pts = [apply(M, s[0], s[1]) for s in segs] + [apply(M, s[2], s[3]) for s in segs]
        if not pts:
            continue
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        L, T = max(w, h), min(w, h)
        if 0.04 < L < 0.16 and T < 0.03 and L / max(T, 1e-3) > 2.5:
            out.append(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, i, 'H' if w > h else 'V'))
    return out


if __name__ == '__main__':
    p = int(sys.argv[1])
    q = dash_quads(p)
    for ch in sorted(chains(q, 0.16), key=lambda c: -len(c)):
        xs = [a[0] for a in ch]; ys = [a[1] for a in ch]
        if len(ch) >= 3 and max(xs) < 23:
            H = [a for a in ch if a[3] == 'H']; V = [a for a in ch if a[3] == 'V']
            print(f'n={len(ch):3d} x {min(xs):6.2f}..{max(xs):6.2f} y {min(ys):6.2f}..{max(ys):6.2f}  H-rows {sorted(set(round(a[1],2) for a in H))[:6]} V-cols {sorted(set(round(a[0],2) for a in V))[:6]}')
