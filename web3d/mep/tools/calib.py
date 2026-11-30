"""Grid-bubble calibration for the plan sheets (61, 62, 63, 67).
Bubbles = pairs of concentric circles (~15 pt) drawn as polylines; label text inside.
Affine fitted on all grid-line intersections (bubble x of the x-grids, bubble y of the y-grids)."""
import sys, json
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *

GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}


def bubbles(page):
    circ = []
    for d in page.get_drawings():
        r = d['rect']
        if d['type'] != 'f' and abs(r.width - r.height) < 0.6 and 14.8 < r.width < 15.6:
            circ.append(((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    out = {}
    for s in spans(page):
        t = s['text'].strip()
        if t in GX or t in GY:
            cx = (s['bbox'][0] + s['bbox'][2]) / 2; cy = (s['bbox'][1] + s['bbox'][3]) / 2
            best = min(circ, key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2)
            if (best[0] - cx) ** 2 + (best[1] - cy) ** 2 < 25:
                out[t] = best
    return out


def calibrate(p):
    doc, pg = open_page(p)
    b = bubbles(pg)
    src, dst, refs = [], [], []
    for gx, X in GX.items():
        for gy, Y in GY.items():
            if gx in b and gy in b:
                src.append((b[gx][0], b[gy][1])); dst.append((X, Y)); refs.append(f'grid {gx}/{gy}')
    M, resid, _ = fit_affine(src, dst)
    return M, resid, refs, b


if __name__ == '__main__':
    for p in map(int, sys.argv[1:]):
        M, r, refs, b = calibrate(p)
        print(p, np.round(M, 6).tolist(), 'resid', r, len(refs))
        print('  bubbles', {k: (round(v[0], 2), round(v[1], 2)) for k, v in b.items()})
