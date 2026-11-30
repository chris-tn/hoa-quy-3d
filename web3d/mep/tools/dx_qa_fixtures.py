#!/usr/bin/env python3
"""MEP-DX QA: every wet / powered fixture of T2–T3 (scene furniture) → nearest proposal object end of each needed system
(cấp nước, thoát nước, điện; điều hòa for AC indoor units). Prints fixtures whose nearest end is farther than LIM m in plan."""
import json, os, math
WEB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
NEED = {'toilet': ('cap_dx', 'thoat_dx'), 'basin': ('cap_dx', 'thoat_dx'), 'sink': ('cap_dx', 'thoat_dx'), 'washer': ('cap_dx', 'thoat_dx', 'dien_dx'),
        'water_heater': ('cap_dx', 'dien_dx'), 'shower': ('cap_dx',), 'shower_head': ('cap_dx',), 'shower_area': ('thoat_dx',),
        'hob': ('dien_dx',), 'fridge': ('dien_dx',), 'ac_indoor': ('dh_dx', 'dien_dx'), 'ac_cassette': ('dh_dx',)}
LIM = 0.6
pts = {}
for o in S['mep_dx']:
    L = pts.setdefault(o['sys'], [])
    for s in o.get('seg', []):
        L += [(s[0], s[1], s[2], o['ref']), (s[3], s[4], s[5], o['ref'])]
    for q in o.get('b', []):
        L.append(((q[0] + q[3]) / 2, (q[1] + q[4]) / 2, (q[2] + q[5]) / 2, o['ref']))
    for q in o.get('c', []):
        L += [(q[0], q[1], q[2], o['ref']), (q[0], q[1], q[3], o['ref'])]
bad = ok = 0
for f in S['furniture']:
    if f.get('fl') not in ('T2', 'T3') or f.get('type') not in NEED:
        continue
    q = f['b'][0]
    x0, y0, z0, x1, y1, z1 = q
    for sys_ in NEED[f['type']]:
        best = None
        for (x, y, z, ref) in pts.get(sys_, []):
            dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1); dz = max(z0 - z, 0, z - z1)
            d = math.hypot(dx, dy, dz)
            if best is None or d < best[0]:
                best = (d, ref)
        if best[0] > LIM:
            bad += 1
            print('FAR %-4s %-13s %-40s %s nearest %s %.2f m' % (f['fl'], f['type'], f['name'][:40], sys_, best[1], best[0]))
        else:
            ok += 1
print('fixture-system pairs within %.1f m: %d, farther: %d' % (LIM, ok, bad))
