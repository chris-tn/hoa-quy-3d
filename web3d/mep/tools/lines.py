"""List merged straight thick (1.08 pt) segments of a page in scene coords.
usage: lines.py page [minlen_m] [width]"""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *
from calib import calibrate


def thick_segments(p, width=1.08, tol=0.01):
    M, *_ = calibrate(p)
    doc, pg = open_page(p)
    segs = []
    for i, d in enumerate(pg.get_drawings()):
        w = d.get('width') or 0
        if abs(w - width) < tol and d['type'] != 'f':
            for s in drawing_segments(d):
                a = apply(M, s[0], s[1]); b = apply(M, s[2], s[3])
                segs.append((a[0], a[1], b[0], b[1], i))
    return M, segs


def merge(segs, minlen=0.0, gap=0.12):
    """merge axis-aligned collinear segments (gap allowed for dashes)."""
    H, V, O = {}, {}, []
    for x0, y0, x1, y1, i in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-4:
            continue
        if abs(y1 - y0) < 0.004:
            H.setdefault(round((y0 + y1) / 2, 2), []).append((min(x0, x1), max(x0, x1), i))
        elif abs(x1 - x0) < 0.004:
            V.setdefault(round((x0 + x1) / 2, 2), []).append((min(y0, y1), max(y0, y1), i))
        else:
            O.append((x0, y0, x1, y1, i))
    out = []
    for key, dct in (('H', H), ('V', V)):
        for c, lst in dct.items():
            lst.sort()
            cur = list(lst[0][:2]); n = 1; ids = {lst[0][2]}
            for a, b, i in lst[1:]:
                if a <= cur[1] + gap:
                    cur[1] = max(cur[1], b); n += 1; ids.add(i)
                else:
                    out.append((key, c, cur[0], cur[1], n, ids)); cur = [a, b]; n = 1; ids = {i}
            out.append((key, c, cur[0], cur[1], n, ids))
    out = [o for o in out if o[3] - o[2] >= minlen]
    return out, O


if __name__ == '__main__':
    p = int(sys.argv[1]); minlen = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
    width = float(sys.argv[3]) if len(sys.argv) > 3 else 1.08
    M, segs = thick_segments(p, width)
    out, O = merge(segs, minlen)
    for k, c, a, b, n, ids in sorted(out, key=lambda o: (o[0], o[1], o[2])):
        print(f'{k} {"y" if k=="H" else "x"}={c:7.2f}  {a:7.2f} .. {b:7.2f}  len={b-a:5.2f}  nseg={n} d={sorted(ids)[:4]}')
    print('oblique', len(O))
    for x0, y0, x1, y1, i in O:
        if math.hypot(x1 - x0, y1 - y0) > minlen:
            print(f'O ({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f}) d={i}')
