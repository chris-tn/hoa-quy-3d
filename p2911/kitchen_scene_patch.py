#!/usr/bin/env python3
"""Owner 29/11/2026 07:47Z (Telegram): "có nâng hết các căn nhé! bố trí máy giăt + tủ lạnh đầy đủ".

Scene part (config p2911/kitchens.json), the kitchens BEFORE the range-hood patch:
  * T2 counters A, B 0,85 → 0,90 (sinks + hobs follow), so the 0,85 washers fit under the stone top (T3 counters are 0,90 already);
  * căn A: hob moved 0,12 m (room for the washer niche 0,60 between sink and hob);
  * căn D: counter shortened to 2,50 (fridge in the corner at the lobby end), upper cabinet 749 likewise.
The washer / fridge boxes themselves are appl_scene_patch.py (p2911/appliances.json, run last).
Run it BEFORE p2611_scene_patch.py: the hoods (bottom = hob top + 0,65, centred on the hob) and the upper-cabinet pieces cut around
them are recomputed there from the hobs / cabinets changed here. An object removed by p2611 (upper cabinet 749 of căn D lives in
meta.p2611.removed while the scene carries p2611) is changed where it is.
Old box / name / info of every changed object are kept in meta.p2911_kitchen; a run first restores them (strip → patch), so it is
idempotent, and it refuses (exit 1) if an object is missing or its box is not the expected old box (scene changed upstream).
Usage:  kitchen_scene_patch.py <scene_in.json> <scene_out.json> [--cfg kitchens.json]
"""
import json
import os
import re
import sys

KEY = 'p2911_kitchen'
FLZ = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}


def find(S, oid):
    for o in S.get('furniture', []):
        if o.get('id') == oid:
            return o, 'furniture'
    for e in ((S.get('meta') or {}).get('p2611') or {}).get('removed', []):
        if isinstance(e, list) and len(e) == 2 and isinstance(e[1], dict) and e[1].get('id') == oid:
            return e[1], 'meta.p2611.removed'
    return None, None


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kitchens.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    raw = open(src, encoding='utf-8').read()
    S = json.loads(raw)
    meta = S.setdefault('meta', {})
    # strip: put back what an earlier run changed; the meta key is popped and appended again (like wc5 / p2611, which run around
    # this patch – keeps the meta key order a fixed point of the whole build chain)
    for it in (meta.pop(KEY, None) or {}).get('items', []):
        o, _ = find(S, it['id'])
        if o is None:
            sys.exit('p2911 kitchen: strip – object %s not found' % it['id'])
        o['b'] = it['b_old']
        for k in ('name', 'info'):
            if it.get(k + '_old') is None:
                o.pop(k, None)
            else:
                o[k] = it[k + '_old']
    items, done = [], []
    for it in C['items']:
        o, where = find(S, it['id'])
        if o is None or o.get('fl') != it['fl'] or o.get('ref') != it['ref']:
            sys.exit('p2911 kitchen: object %s %s %s not found' % (it['id'], it['fl'], it['ref']))
        b = o.get('b') or []
        if len(b) != 1 or any(abs(a - e) > 1e-6 for a, e in zip(b[0], it['old'])):
            sys.exit('p2911 kitchen: %s box %s is not the expected old box %s – scene changed, check kitchens.json' % (it['ref'], b, it['old']))
        items.append({'id': o['id'], 'where': where, 'b_old': b, 'name_old': o.get('name'), 'info_old': o.get('info')})
        n = it['new']
        o['b'] = [list(n)]
        info = o.get('info') or o.get('name') or ''
        for a, z in it.get('txt', []):
            info = info.replace(a, z)
            if o.get('name'):
                o['name'] = o['name'].replace(a, z)
        if abs(n[5] - b[0][5]) > 1e-6:          # info "cao X m" = top above the floor of the storey
            info = re.sub(r'cao \d+(?:\.\d+)? m', 'cao %.2f m' % (n[5] - FLZ[it['fl']]), info, count=1)
        if it.get('add'):
            info += ' | ' + it['add']
        o['info'] = info
        done.append(it['ref'] + '@' + it['fl'])
    meta[KEY] = {'source': C['source'], 'read_as': C['read_as'], 'layout': C.get('layout', {}),
                 'generator': '3d/work/p2911/kitchen_scene_patch.py', 'items': items}
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw:
        print('unchanged', out)
        return
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '·', ', '.join(done))


if __name__ == '__main__':
    main()
