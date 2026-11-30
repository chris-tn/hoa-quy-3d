#!/usr/bin/env python3
"""Owner 29/11/2026 (Telegram) – T1 (owner's home): the separate dining table goes, the kitchen peninsula becomes the dining place.
  10:59Z "hay. xem bỏ bàn ăn ở xanh lá + sửa thêm bếp thành khu ban ăn luôn được ko?" (photo_2628 / 2629)
  11:21Z "bỏ tủ này đi" (photo_2631: low oak sideboard + sage bench in the hall in front of the grey PN3 wall)
  11:26Z "vuông góc với góc L của bếp" (photo_2635)   11:27Z "ko! bằng mặt bếp chứ sao thấp hơn đc" (table top = counter top 0,85)

Scene part (config p2911/t1_dining.json):
  * remove: 2 bar stools, the hall sideboard + bench (kept in meta.p2911_t1_dining.removed as [index, object]);
  * edit: the dining table record moves to the peninsula (perpendicular, counter height, "top_only" → the P2911 index block draws only the
    stone top; "vl" = its Vật liệu part materials), the 6 dining chairs become counter stools around it, the stone overhang gets a note;
  * add: the oak open shelf under the far end of the table (type "table_shelf", drawn by the P2911 index block);
  * views ban-an-t1 / hanh-lang-t1 (hash #vat-lieu-ban-an-t1 / #vat-lieu-hanh-lang-t1, P2911 index block).
29/11 11:58Z the owner changed his mind (photo_2648): peninsula out, L leg along the WC1 wall with the hob (kitchen_scene_patch.py moves
the hob BEFORE p2611 so the hood follows), sink where the hob was, countertop dishwasher left of it, fridge at the end of the run, dining
table back where it was (the 11:30Z version is kept in t1_dining.json "superseded_1158"). "old_p" checks a polygon (counter) instead of a box.
Old objects are kept whole in meta (edited: full old copy), a run first restores them (strip → patch) → idempotent; refuses (exit 1) if an
object is missing or its box is not the expected one. Runs LAST (after landing_scene_patch.py); its meta key is popped + appended again.
Usage:  t1_dining_scene_patch.py <scene_in.json> <scene_out.json> [--cfg t1_dining.json]
"""
import copy
import json
import os
import sys

KEY = 'p2911_t1_dining'


def box_ok(o, exp):
    b = o.get('b') or []
    return len(b) == 1 and all(abs(a - e) <= 1e-6 for a, e in zip(b[0], exp))


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 't1_dining.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    raw = open(src, encoding='utf-8').read()
    S = json.loads(raw)
    meta = S.setdefault('meta', {})
    F = S['furniture']
    # ---- strip: drop what we added, restore edited objects whole, put removed objects back at their old index
    m = meta.pop(KEY, None) or {}
    added = list(m.get('added', []))
    F[:] = [o for o in F if o.get('id') not in added]
    byid = {o.get('id'): o for o in F}
    for e in m.get('edited', []):
        o = byid.get(e['id'])
        if o is None:
            sys.exit('p2911 t1 dining: strip – object %s not found' % e['id'])
        o.clear()
        o.update(e['old'])
    for idx, obj in sorted(m.get('removed', []), key=lambda r: r[0]):
        F.insert(idx, obj)
    # ---- patch
    def get(it):
        for k, o in enumerate(F):
            if o.get('id') == it['id']:
                bad_p = 'old_p' in it and [list(map(float, q)) for q in ((o.get('p') or {}).get('o') or [])] != [list(map(float, q)) for q in it['old_p']]
                if o.get('fl') != 'T1' or o.get('ref') != it['ref'] or ('old' in it and not box_ok(o, it['old'])) or bad_p:
                    sys.exit('p2911 t1 dining: %s %s is not the expected object (box %s, expected %s) – scene changed, check t1_dining.json'
                             % (it['id'], it['ref'], o.get('b'), it.get('old')))
                return k, o
        sys.exit('p2911 t1 dining: object %s %s not found' % (it['id'], it['ref']))
    removed = []
    for it in C['remove']:
        k, o = get(it)
        removed.append([k, copy.deepcopy(o)])
    for k, _ in sorted(removed, key=lambda r: -r[0]):
        del F[k]
    removed.sort(key=lambda r: r[0])
    edited = []
    for it in C['edit']:
        _, o = get(it)
        edited.append({'id': o['id'], 'old': copy.deepcopy(o)})
        if 'new' in it:
            o['b'] = [list(it['new'])]
        for k, v in (it.get('set') or {}).items():
            o[k] = copy.deepcopy(v)
        if it.get('name'):
            o['name'] = it['name']
        if it.get('info'):
            o['info'] = it['info']
        if it.get('add'):
            o['info'] = (o.get('info') or o.get('name') or '') + ' | ' + it['add']
    ids = {o.get('id') for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict)}
    new_ids = []
    for a in C.get('add', []):
        if a['id'] in ids or a['id'] >= 9001:
            sys.exit('p2911 t1 dining: new id %s already used (or ≥ 9001 – would shift the WC5 ids)' % a['id'])
        F.append(copy.deepcopy(a))
        new_ids.append(a['id'])
    vids = [v['id'] for v in C.get('views', [])]
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in vids] + [dict(v) for v in C.get('views', [])]
    meta[KEY] = {'source': C['source'], 'read_as': C['read_as'], 'generator': '3d/work/p2911/t1_dining_scene_patch.py',
                 'removed': removed, 'edited': edited, 'added': new_ids, 'views': vids}
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw:
        print('unchanged', out)
        return
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '· removed', ', '.join(r[1]['ref'] for r in removed), '· edited', len(edited), '· added', new_ids)


if __name__ == '__main__':
    main()
