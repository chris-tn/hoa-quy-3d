"""Per-page affine calibration (PDF pt -> scene x,y metres) from grid lines + bubbles,
with independent checks on dimension-chain ticks and column faces."""
import sys, math, collections, json
import numpy as np, pymupdf
sys.path.insert(0, '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/tools')
from thoat_vec import PDF
GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}

def _lines(pg):
    V = collections.defaultdict(float); H = collections.defaultdict(float)
    for d in pg.get_drawings():
        if d['type'] != 's' or abs((d.get('width') or 0) - 0.24) > 0.01: continue
        for it in d['items']:
            if it[0] != 'l': continue
            p, q = it[1], it[2]
            if abs(p.x - q.x) < 0.02: V[round(p.x, 2)] += abs(p.y - q.y)
            elif abs(p.y - q.y) < 0.02: H[round(p.y, 2)] += abs(p.x - q.x)
    return V, H

def bubbles(pg):
    out = {}
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['font'].startswith('Swiss721') and abs(s['size'] - 10.8) < 0.2:
                    x0, y0, x1, y1 = s['bbox']
                    out.setdefault(s['text'].strip(), []).append(((x0 + x1) / 2, (y0 + y1) / 2))
    return out

def calibrate(pn):
    doc = pymupdf.open(PDF); pg = doc[pn - 1]
    V, H = _lines(pg); B = bubbles(pg)
    # vertical grid labels sit in the bottom row (largest y), horizontal ones in the left column
    vx = {}; hy = {}
    for k, lst in B.items():
        for (x, y) in lst:
            if k in GY and x < 200: hy[k] = y
            elif x > 200: vx.setdefault(k, x)
    # p65 labels the left-most bubble '1' although the dims show it is 1* (1800 to next line)
    if '1*' not in vx and '1' in vx and vx['1'] < 260:
        vx['1*'] = vx.pop('1')
    def snap(c, D, tol=2.5, minlen=120):
        cand = [(abs(k - c), k) for k, v in D.items() if abs(k - c) < tol and v > minlen]
        return min(cand)[1] if cand else None
    gxp = {k: snap(x, V) for k, x in vx.items()}
    gyp = {k: snap(y, H) for k, y in hy.items()}
    # rough scale for the grid without a bubble (grid 1 on p65)
    s = (gxp['5'] - gxp['1*']) / 20.0
    if '1' not in gxp or gxp.get('1') is None:
        gxp['1'] = snap(gxp['1*'] + 1.8 * s, V, tol=1.5, minlen=60)
    src = []; dst = []; refs = []
    for kx, px in gxp.items():
        for ky, py in gyp.items():
            if px is None or py is None: continue
            src.append((px, py)); dst.append((GX[kx], GY[ky])); refs.append(f'grid {kx}/{ky}')
    A = np.c_[np.array(src), np.ones(len(src))]
    sol, *_ = np.linalg.lstsq(A, np.array(dst), rcond=None)
    M = sol.T  # 2x3
    pred = A @ sol
    res = np.sqrt(((pred - np.array(dst)) ** 2).sum(1))
    return dict(M=M, residual_rms=float(np.sqrt((res ** 2).mean())), residual_max=float(res.max()),
                refs=refs, gxp=gxp, gyp=gyp, scale_pt_per_m=float(s))

def apply(M, x, y):
    return (M[0][0] * x + M[0][1] * y + M[0][2], M[1][0] * x + M[1][1] * y + M[1][2])

def inverse(M):
    M3 = np.vstack([np.array(M), [0, 0, 1]]); Mi = np.linalg.inv(M3); return Mi[:2]

def dim_ticks(pn, M, band_y=None, band_x=None):
    """45-degree tick marks of dimension chains: return scene coordinate along the chain."""
    doc = pymupdf.open(PDF); pg = doc[pn - 1]
    out = []; seen = set()
    for d in pg.get_drawings():
        if d['type'] != 'f': continue
        r = d['rect']
        if not (1.8 < r.width < 3.0 and 1.8 < r.height < 3.0): continue
        cx, cy = round((r.x0 + r.x1) / 2, 1), round((r.y0 + r.y1) / 2, 1)
        if (cx, cy) in seen: continue
        seen.add((cx, cy))
        if band_y and band_y[0] < cy < band_y[1]: out.append(('x', apply(M, cx, cy)[0], cx, cy))
        if band_x and band_x[0] < cx < band_x[1]: out.append(('y', apply(M, cx, cy)[1], cx, cy))
    # a dimension tick is drawn as two overlapping filled triangles -> keep only paired ones
    return [t for t in out if any(u is not t and u[0] == t[0] and abs(u[2] - t[2]) < 0.6 and abs(u[3] - t[3]) < 0.6 for u in out)]

if __name__ == '__main__':
    for pn in map(int, sys.argv[1:]):
        c = calibrate(pn)
        print(pn, 'scale pt/m %.4f' % c['scale_pt_per_m'], 'rms %.4f max %.4f' % (c['residual_rms'], c['residual_max']))
        print('  M', np.round(c['M'], 6).tolist()); print('  gx', c['gxp']); print('  gy', c['gyp'])
