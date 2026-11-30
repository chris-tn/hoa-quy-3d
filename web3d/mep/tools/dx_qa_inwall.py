#!/usr/bin/env python3
"""MEP-DX QA: horizontal proposal runs at wall height (floor +0,25 … +2,50) must lie inside / on a wall of that floor
(plan rectangle inflated by TOL); runs at ceiling / floor level are listed by zone only. Usage: dx_qa_inwall.py"""
import json, os, math, collections
WEB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
FZ = {'T2': 3.6, 'T3': 7.2}
TOL = 0.12
W = collections.defaultdict(list)
for w in S['walls']:
    if w.get('ax') == 'y':
        r = (w['across'][0], min(w['run']), w['across'][1], max(w['run']))
    else:
        r = (min(w['run']), w['across'][0], max(w['run']), w['across'][1])
    W[w['fl']].append((r, w['ref']))
def inwall(fl, x, y):
    for (x0, y0, x1, y1), ref in W[fl]:
        if x0 - TOL <= x <= x1 + TOL and y0 - TOL <= y <= y1 + TOL:
            return ref
    return None
zone = collections.Counter(); bad = []
for o in S['mep_dx']:
    for s in o.get('seg', []):
        L = math.hypot(s[3] - s[0], s[4] - s[1])
        if L < 0.4 or abs(s[5] - s[2]) > 0.3:
            continue
        z = (s[2] + s[5]) / 2
        fl = 'T3' if z >= 7.2 else 'T2' if z >= 3.6 else None
        if fl is None or o['fl'] not in ('T2', 'T3'):
            continue
        h = z - FZ[fl]
        zn = 'floor' if h < 0.25 else 'ceiling' if h > 2.5 else 'wall'
        zone[(o['fl'], o['sys'], zn)] += 1
        if zn == 'wall':
            n = 7
            out = [k for k in range(n + 1) if not inwall(fl, s[0] + (s[3] - s[0]) * k / n, s[1] + (s[4] - s[1]) * k / n)]
            if out:
                bad.append((o['ref'], o['sys'], fl, round(h, 2), round(L, 2), '%d/%d sample pts off-wall' % (len(out), n + 1), o['name'][:60]))
for k in sorted(zone):
    print(k, zone[k])
print('wall-zone runs not inside a wall:', len(bad))
for b in bad:
    print('  ', b)
