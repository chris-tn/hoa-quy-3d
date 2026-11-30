#!/usr/bin/env python3
"""Owner 28/11/2026 05:31Z – PN3 tầng 1 ốp tấm than tre (see pn3t1_mat_patch.py). Scene part: 2 close-up views (same record shape as
the WC5 views, opened by the PN3T1 index block via #vat-lieu-pn3 / #vat-lieu-pn3-bep):
  pn3-t1      inside PN3 from above (T2+ hidden, cut at +2,70)
  pn3-t1-bep  the hall face that looks at the kitchen (sage) + the front face with the PN3 door (white)
Views are taken from p2811/pn3t1.json; existing records with the same ids are replaced (idempotent). Geometry untouched.
Usage:  pn3t1_scene_patch.py <scene_in.json> <scene_out.json> [--cfg pn3t1.json]
"""
import json
import os
import sys


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pn3t1.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    raw = open(src, encoding='utf-8').read()
    S = json.loads(raw)
    ids = {v['id'] for v in C['views']}
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in ids] + [dict(v) for v in C['views']]
    rooms = [r for r in S['rooms'] if r.get('ref') == C['room']]
    if len(rooms) != 1:
        sys.exit('pn3t1: room %s not found exactly once' % C['room'])
    S.setdefault('meta', {})['pn3t1_2811'] = {'source': C['source'], 'views': sorted(ids)}
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw:
        print('unchanged', out)
        return
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '· views', ', '.join(sorted(ids)))


if __name__ == '__main__':
    main()
