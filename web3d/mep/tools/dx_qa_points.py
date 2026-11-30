#!/usr/bin/env python3
"""MEP-DX QA (24/11/2026): list one representative plan point per proposal object and floor (T2 / T3 / MAI) from
site/scene.json "mep_dx", for the Playwright pick test (click there in the plan → the tap card must show that object).
Also reports objects that the plan view of their own floor cannot show (above the MEP plan cut floor + 3,45 m).
Usage: dx_qa_points.py OUT.json"""
import json, os, sys, collections
WEB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
FZ = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}
CUT = {'T1': 3.45, 'T2': 3.45, 'T3': 11.25 - 7.2}   # MEP plan cut above floor; T3 with a proposal layer on: under the ridge panels (QA fix 24/11)
pts, above = [], collections.defaultdict(list)
for o in S['mep_dx']:
    cand = []   # (floor, x, y, zlo, zhi, weight)
    for s in o.get('seg', []):
        L = ((s[3] - s[0]) ** 2 + (s[4] - s[1]) ** 2) ** 0.5
        cand.append((o['fl'], (s[0] + s[3]) / 2, (s[1] + s[4]) / 2, min(s[2], s[5]), max(s[2], s[5]), L))
    for q in o.get('b', []):
        cand.append((o['fl'], (q[0] + q[3]) / 2, (q[1] + q[4]) / 2, q[2], q[5], max(q[3] - q[0], q[4] - q[1])))
    for i, q in enumerate(o.get('c', [])):
        f = (o.get('cfl') or [o['fl']] * len(o['c']))[i]
        cand.append((f, q[0], q[1], q[2], q[3], 1.0 + q[4]))
    byfl = collections.defaultdict(list)
    for c in cand:
        byfl[c[0]].append(c)
    for f, cs in byfl.items():
        best = max(cs, key=lambda c: c[5])
        if f in FZ:
            vis = [c for c in cs if c[3] <= FZ[f] + CUT[f]]
            if not vis:
                above[f].append((o['id'], o['ref'], o['name'][:70], round(min(c[3] for c in cs), 2)))
                continue
            best = max(vis, key=lambda c: c[5])
        pts.append({'id': o['id'], 'ref': o['ref'], 'sys': o['sys'], 'fl': f, 'x': round(best[1], 3), 'y': round(best[2], 3),
                    'name': o['name'], 'kind': o.get('kind'), 'mat': o['mat']})
json.dump(pts, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
print('points', len(pts), collections.Counter((p['fl'], p['sys']) for p in pts))
for f, L in above.items():
    print('ABOVE plan cut on', f, len(L))
    for r in L:
        print('   ', r)
