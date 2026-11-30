#!/usr/bin/env python3
"""MEP-DX QA: classify the pick-test misses (dx_qa_pick.js output) – overlap in plan (another object really drawn at the
click point), covered by a semi-transparent "mờ" object, or genuinely misplaced. Usage: dx_qa_pick_analyse.py PICK.json"""
import json, os, re, sys, collections
WEB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
R = json.load(open(sys.argv[1], encoding='utf-8'))
if isinstance(R, str):
    R = json.loads(R)
vn = lambda t: re.sub(r'(\d)\.(\d)', r'\1,\2', str(t))
norm = lambda t: re.sub(r'\s+', ' ', vn(t)).strip()
byname = collections.defaultdict(list)
for o in S['mep_dx']:
    byname[norm(o['name'])].append(o)
MAT = S.get('materials', {})


def dist(o, x, y):
    d = 9
    for s in o.get('seg', []):
        ax, ay, bx, by = s[0], s[1], s[3], s[4]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L < 1e-12 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
        d = min(d, max(0, ((x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2) ** 0.5 - s[6]))
    for q in o.get('b', []):
        d = min(d, (max(q[0] - x, 0, x - q[3]) ** 2 + max(q[1] - y, 0, y - q[4]) ** 2) ** 0.5)
    for q in o.get('c', []):
        d = min(d, max(0, ((x - q[0]) ** 2 + (y - q[1]) ** 2) ** 0.5 - q[4]))
    return d


tot = collections.Counter()
for k, v in R['out'].items():
    cls = collections.Counter()
    bad = []
    for m in v['other']:
        if isinstance(m, str):
            bad.append(m); continue
        ref, x, y, t = m
        cands = byname.get(norm(t), [])
        if not cands:
            bad.append((ref, 'picked non-dx: ' + t[:60])); continue
        o = min(cands, key=lambda o: dist(o, x, y))
        d = dist(o, x, y)
        tr = (MAT.get(o['mat']) or {}).get('o')
        if d <= 0.25:
            cls['overlap, semi-transparent ' + o['mat'] if tr else 'overlap'] += 1
        else:
            bad.append((ref, x, y, 'picked %s (%s) %.2f m away' % (o['ref'], t[:40], d)))
    tot.update(cls)
    print(k, 'n', v['n'], 'ok', v['ok'], dict(cls))
    for b in bad:
        print('   CHECK', b)
print('total', dict(tot))
