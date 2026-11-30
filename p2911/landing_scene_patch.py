#!/usr/bin/env python3
"""Owner 29/11/2026 08:47Z (Telegram): "có" – the steel stair landings T2 / T3 (chiếu tới TOI-T2, TOI-T2-MOI, TOI-T3) are tiled
with terrazzo AD65077 600×600 like the corridors.

Scene part (config p2911/landings.json): the 3 landing records (scene.stairs) get "finish": <material id> + an info note (the steel
landing itself stays – the P2911 index block draws a 12 mm tile layer on its top in "Vật liệu" and lists it on the card); views
chieu-toi-t2 / chieu-toi-t3 (hash #vat-lieu-chieu-toi-t2 / -t3, P2911 index block). Old info kept in p2911_info_old; a run first
restores it (strip → patch) → idempotent; refuses (exit 1) if a landing is missing or its box is not the expected one.
29/11 11:47Z the owner cancelled it ("chỗ hành lang ốp ra ngoài sắt làm gì" – AD65077 must not go out onto the steel): landings.json
items / views are now empty (kept under "cancelled_1147"), so a run only strips the earlier finish / info / views → landings plain steel.
Usage:  landing_scene_patch.py <scene_in.json> <scene_out.json> [--cfg landings.json]
"""
import json
import os
import sys


def fnum(v):
    return ('%.2f' % v).replace('.', ',')


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'landings.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    raw = open(src, encoding='utf-8').read()
    S = json.loads(raw)
    old = (S.get('meta') or {}).pop('p2911_landings', None) or {}   # popped + appended again → meta key order is a fixed point
    for o in S.get('stairs', []):
        if 'p2911_info_old' in o:
            o['info'] = o.pop('p2911_info_old')
            o.pop('finish', None)
    ST = {o.get('id'): o for o in S.get('stairs', [])}
    done, tot = [], 0.0
    for it in C['items']:
        o = ST.get(it['id'])
        if not o or o.get('fl') != it['fl'] or o.get('ref') != it['ref']:
            sys.exit('p2911 landings: %s %s %s not found' % (it['id'], it['fl'], it['ref']))
        b = o.get('b') or []
        if len(b) != 1 or any(abs(a - e) > 1e-6 for a, e in zip(b[0], it['old'])):
            sys.exit('p2911 landings: %s box %s is not the expected %s – scene changed, check landings.json' % (it['ref'], b, it['old']))
        o['p2911_info_old'] = o.get('info')
        o['finish'] = C['finish']
        o['info'] = (o.get('info') or o.get('name') or '') + ' | %s – %s m² | %s' % (C['finish_txt'], fnum(it['area']), C['build_note'])
        done.append(it['ref'])
        tot += it['area']
    vids = [v['id'] for v in C.get('views', [])]
    drop = vids + [i for i in old.get('views', []) if i not in vids]     # also the views of an earlier run (11:47Z: landings cancelled)
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in drop] + [dict(v) for v in C.get('views', [])]
    S.setdefault('meta', {})['p2911_landings'] = {'source': C['source'], 'finish': C['finish'], 'items': done, 'area_m2': round(tot, 3), 'views': vids}
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw:
        print('unchanged', out)
        return
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '·', ', '.join(done) or 'no landing tiled', '· %.3f m²' % tot)


if __name__ == '__main__':
    main()
