#!/usr/bin/env python3
"""Owner 29/11/2026 06:35Z (Telegram): "tủ lạnh căn hộ 55x55x155 / máy giặt 85x60x55".

Scene part: the fridges (W 0,55 × D 0,55 × H 1,55) and front-loading washers (H 0,85 × W 0,60 × D 0,55) of the apartments A, B, D, E, G
get the owner's sizes (config p2911/appliances.json: id + floor + ref + the expected old box + the new box; back face kept against the
wall, fridge kept in its wall corner, floor level kept). T1 (owner's home) untouched.
Every changed record keeps its old box / info in p2911_b_old / p2911_info_old; a run first restores them (strip → patch), so it is
idempotent and refuses (exit 1) if an object is missing or its box is not the expected old box (scene changed upstream).
Owner 29/11/2026 07:47Z: "có nâng hết các căn nhé! bố trí máy giăt + tủ lạnh đầy đủ" → config "add": new washer căn A (id 8901, under
the counter between sink and hob) + new fridge căn D (id 8902, corner at the lobby end of the shortened counter), both copied from a
template object and marked p2911_new (a run first removes them; ids below 9001 – wc5_scene_patch.py numbers its
objects from max(id) + 1, so a higher id would shift every WC5 id); D washer moved between hob and sink; config "mep": the M&E proposal
points / pipes that serve the moved appliances (mep_dx, checked against their expected old b / seg / z; old values kept in p2911_old).
The counters / hobs / upper cabinet are kitchen_scene_patch.py (run BEFORE p2611).
Usage:  appl_scene_patch.py <scene_in.json> <scene_out.json> [--cfg appliances.json]
"""
import json
import os
import re
import sys


def fmt(v):
    return ('%.2f' % v).replace('.', ',')


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'appliances.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    C = json.load(open(cfg, encoding='utf-8'))
    raw = open(src, encoding='utf-8').read()
    S = json.loads(raw)
    # strip: remove what an earlier run added, restore what it changed
    S['furniture'] = [o for o in S['furniture'] if not o.get('p2911_new')]
    for o in S['furniture']:
        if 'p2911_b_old' in o:
            o['b'] = o.pop('p2911_b_old')
            o['info'] = o.pop('p2911_info_old', o.get('info'))
    for o in S.get('mep_dx', []):
        if 'p2911_old' in o:
            for k, v in o.pop('p2911_old').items():
                if v is None:
                    o.pop(k, None)
                else:
                    o[k] = v
    F = {o['id']: o for o in S['furniture']}
    done = []
    for it in C['items']:
        o = F.get(it['id'])
        if not o or o.get('fl') != it['fl'] or o.get('ref') != it['ref'] or o.get('type') != it['type']:
            sys.exit('p2911: object %s %s %s not found' % (it['id'], it['fl'], it['ref']))
        b = o.get('b') or []
        if len(b) != 1 or any(abs(a - e) > 1e-6 for a, e in zip(b[0], it['old'])):
            sys.exit('p2911: %s box %s is not the expected old box %s – scene changed, check appliances.json' % (it['ref'], b, it['old']))
        n = it['new']
        o['p2911_b_old'] = b
        o['p2911_info_old'] = o.get('info')
        o['b'] = [list(n)]
        info = o.get('info') or o.get('name') or ''
        for a, z in it.get('txt', []):
            info = info.replace(a, z)
        info = re.sub(r'cao \d+(?:\.\d+)? m', 'cao %.2f m' % (n[5] - n[2]), info, count=1)
        w, d = n[3] - n[0], n[4] - n[1]
        size = ('%s × %s × cao %s' % (fmt(min(w, d)), fmt(max(w, d)), fmt(n[5] - n[2]))) if it['type'] == 'washer' else \
            ('%s × %s × cao %s' % (fmt(w), fmt(d), fmt(n[5] - n[2])))
        info += ' | 29/11 chủ nhà: %s %s m' % ('máy giặt' if it['type'] == 'washer' else 'tủ lạnh', size)
        if it.get('note'):
            info += ' | ' + it['note']
        if it.get('flag'):
            info += ' | ⚠ ' + it['flag']
        o['info'] = info
        done.append(it['ref'] + '@' + it['fl'])
    # new appliances (copied from a template object of the same type)
    used = {o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)}
    added = []
    for a in C.get('add', []):
        t = F.get(a['template'])
        if not t or t.get('type') != a['type']:
            sys.exit('p2911: template %s for %s not found' % (a['template'], a['ref']))
        if a['id'] in used:
            sys.exit('p2911: id %s for %s already used' % (a['id'], a['ref']))
        if any(o.get('fl') == a['fl'] and o.get('ref') == a['ref'] for o in S['furniture']):
            sys.exit('p2911: %s already exists on %s' % (a['ref'], a['fl']))
        n = a['b']
        w, d = n[3] - n[0], n[4] - n[1]
        size = ('%s × %s × cao %s' % (fmt(min(w, d)), fmt(max(w, d)), fmt(n[5] - n[2]))) if a['type'] == 'washer' else \
            ('%s × %s × cao %s' % (fmt(w), fmt(d), fmt(n[5] - n[2])))
        o = {k: t[k] for k in ('fl', 'cat', 'mat', 'type') if k in t}
        o.update({'id': a['id'], 'fl': a['fl'], 'ref': a['ref'], 'name': a['name'], 'room': a['room'], 'b': [list(n)],
                  'info': a['info'] + ' | 29/11 chủ nhà: %s %s m' % ('máy giặt' if a['type'] == 'washer' else 'tủ lạnh', size),
                  'p2911_new': True})
        if a.get('back'):
            o['back'] = a['back']
        S['furniture'].append(o)
        used.add(a['id'])
        added.append(a['ref'] + '@' + a['fl'])
    # M&E proposal points / pipes that serve the moved appliances
    MX = {o['id']: o for o in S.get('mep_dx', [])}
    mep_done = []
    for e in C.get('mep', []):
        o = MX.get(e['id'])
        if not o:
            sys.exit('p2911: mep_dx %s not found' % e['id'])
        for k, v in (e.get('old') or {}).items():
            cur = o.get(k)
            flat_c = [x for r in cur for x in (r if isinstance(r, list) else [r])] if isinstance(cur, list) else None
            flat_v = [x for r in v for x in (r if isinstance(r, list) else [r])]
            if flat_c is None or len(flat_c) != len(flat_v) or any(abs(a - b) > 1e-6 for a, b in zip(flat_c, flat_v)):
                sys.exit('p2911: mep_dx %s %s %s is not the expected old value – scene changed, check appliances.json' % (e['id'], k, cur))
        keep = {k: o.get(k) for k in list(e.get('new') or {}) + ['name', 'info']}   # ordered (a set would make the JSON differ per run)
        o['p2911_old'] = keep
        for k, v in (e.get('new') or {}).items():
            o[k] = v
        for a_, z_ in e.get('txt', []):
            o['name'] = (o.get('name') or '').replace(a_, z_)
            o['info'] = (o.get('info') or '').replace(a_, z_)
        if e.get('add'):
            o['info'] = (o.get('info') or '') + ' | ' + e['add']
        mep_done.append(o.get('ref') or str(e['id']))
    # kitchen views #bep-a … #bep-g (opened by the P2911 index block); records with the same ids are replaced
    vids = [v['id'] for v in C.get('views', [])]
    S['views'] = [v for v in S.get('views', []) if v.get('id') not in vids] + [dict(v) for v in C.get('views', [])]
    S.setdefault('meta', {})['p2911_appliances'] = {'source': C['source'], 'read_as': C['read_as'], 'items': done, 'missing': C.get('missing', {}),
                                                   'source_0747': C.get('source_0747'), 'added': added, 'mep': mep_done,
                                                   'resolved_0747': C.get('resolved_0747', {}), 'views': vids}
    s = json.dumps(S, ensure_ascii=False, separators=(',', ':')) if '\n' not in raw.strip() else json.dumps(S, ensure_ascii=False, indent=1) + '\n'
    if src == out and s == raw:
        print('unchanged', out)
        return
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(out + '.tmp', out)
    print('patched', out, '·', ', '.join(done), '· added', ', '.join(added), '· mep', len(mep_done))


if __name__ == '__main__':
    main()
