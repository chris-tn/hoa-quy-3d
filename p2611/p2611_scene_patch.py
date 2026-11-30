#!/usr/bin/env python3
"""Owner decisions 26/11/2026 – scene.json part:
  * range hoods (máng hút mùi Nefa PLUS 70×40 + quạt nối ống + ống bạc Ø150) over the hob of the 6 kitchens T1, A, B, D, E, G
    (p2611/hoods.json): upper cabinet over the hob cut into left / cover (tủ che quạt) / right pieces, T1 built-in hood removed,
    E floating shelf cut around the hood; duct route: T1 through the boundary wall hole, T3 up through the roof + rain cap,
    T2 duct stub at the ceiling (route not decided);
  * corridor floor T2-13, T2-14, T3-14 → room info text "gạch terrazzo AD65077 600×600" (materials.json is p2611_mat_patch.py).

Usage:  p2611_scene_patch.py <scene_in.json> <scene_out.json> [--cfg hoods.json]
Idempotent: a scene that carries this patch is first stripped (new objects removed, originals put back at their index, room
texts restored), then patched again. New objects get FIXED ids 9001… (independent of other patches' id allocation), flag
"p2611_new": true. Meta: meta.p2611. Run it AFTER wc5_scene_patch.py (wc5_build.sh does).
"""
import copy
import json
import os
import re
import sys

ID0 = 9001
TAG = 'ĐỀ XUẤT 26/11 – chờ chủ nhà duyệt'


def r4(v):
    return round(v + 0.0, 4)


def fnum(v, d=2):
    s = ('%.' + str(d) + 'f') % abs(v)
    return ('−' if v < 0 and float(s) != 0 else '') + s.replace('.', ',')


def strip(S):
    m = (S.get('meta') or {}).pop('p2611', None)
    S['furniture'] = [o for o in S['furniture'] if not o.get('p2611_new')]
    if m:
        for idx, o in sorted(m.get('removed', []), key=lambda t: t[0]):
            S['furniture'].insert(min(idx, len(S['furniture'])), o)
        for idx, o in sorted(m.get('removed_walls', []), key=lambda t: t[0]):
            S['walls'].insert(min(idx, len(S['walls'])), o)
    for o in S.get('furniture', []):
        if 'p2611_name_old' in o:
            o['name'], o['info'] = o.pop('p2611_name_old'), o.pop('p2611_info_old', o.get('info'))
    for r in S.get('rooms', []):
        if 'p2611_info_old' in r:
            r['info'] = r.pop('p2611_info_old')


def roof_top(S, x, y):
    """z of the roof top surface above (x, y): roof[].p = plan polygon, pl = [z0, a, b] (z = z0 + a·x + b·y of the underside), t"""
    def inside(poly, x, y):
        c = False
        for i in range(len(poly)):
            a, b = poly[i], poly[i - 1]
            if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                c = not c
        return c
    for r in S.get('roof', []):
        p = r.get('p') or {}
        if p.get('o') and inside(p['o'], x, y):
            pl = p.get('pl', [0, 0, 0])
            return pl[0] + pl[1] * x + pl[2] * y + p.get('t', 0)
    return None


def patch(S, C):
    strip(S)
    F = S['furniture']
    by_id = {o['id']: (i, o) for i, o in enumerate(F)}
    used = {o['id'] for v in S.values() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)}
    nid = [ID0]

    def new_id():
        while nid[0] in used:
            nid[0] += 1
        used.add(nid[0])
        nid[0] += 1
        return nid[0] - 1

    removed, added, log = [], [], []
    rm_ids = set()
    Hd = C['hood']
    for K in C['kitchens']:
        hob = by_id[K['hob']][1]
        hb = hob['b'][0]
        top = hb[5]
        z0 = top + Hd['above_hob']
        z1 = z0 + Hd['h']
        along_x = K['back'] in ('y0', 'y1')
        c = (hb[0] + hb[3]) / 2 if along_x else (hb[1] + hb[4]) / 2
        a0, a1 = c - Hd['w'] / 2, c + Hd['w'] / 2
        wall, back = K['wall'], K['back']
        sgn = 1 if back in ('x0', 'y0') else -1                      # direction from the wall into the room
        d0, d1 = sorted([wall, wall + sgn * Hd['d']])
        box = [a0, d0, z0, a1, d1, z1] if along_x else [d0, a0, z0, d1, a1, z1]
        cv = wall + sgn * Hd['collar_v']                               # collar centre (distance from the wall)
        cxy = (c, cv) if along_x else (cv, c)
        zf = z1 + Hd['collar_h'] + Hd['fan_h']                         # top of the inline fan
        duct, extra = [[r4(cxy[0]), r4(cxy[1]), r4(zf)]], {}
        R = K['route']
        if R['kind'] == 'roof':
            zt = roof_top(S, *cxy)
            zc = zt + 0.25
            duct.append([r4(cxy[0]), r4(cxy[1]), r4(zc)])
            extra['cap'] = [r4(cxy[0]), r4(cxy[1]), r4(zc)]
            rt = 'lên mái: mặt mái tại ống %s, chụp mưa %s' % (fnum(zt, 3), fnum(zc, 3))
        elif R['kind'] == 'wall':
            zd = zf + 0.07
            n = R['n']
            out = R['out'] + (n[1] if along_x else n[0]) * 0.06
            p_out = [cxy[0], out] if along_x else [out, cxy[1]]
            duct += [[r4(cxy[0]), r4(cxy[1]), r4(zd)], [r4(p_out[0]), r4(p_out[1]), r4(zd)]]
            extra['cowl'] = [r4(p_out[0] if along_x else R['out']), r4(R['out'] if along_x else p_out[1]), r4(zd), n[0], n[1]]
            rt = 'ra tường ranh: tim ống %s' % fnum(zd, 3)
        elif R['kind'] == 'path':                                      # 29/11: duct along given points to a wall hole
            duct += [[r4(v) for v in q] for q in R['pts']]
            if R.get('roof_end'):                                      # … or, from the last point, straight up through the roof
                x, y = R['pts'][-1][0], R['pts'][-1][1]
                zt = roof_top(S, x, y)
                zc = zt + 0.25
                duct.append([r4(x), r4(y), r4(zc)])
                extra['cap'] = [r4(x), r4(y), r4(zc)]
                rt = 'ống dịch %d đoạn rồi lên mái tại %s; %s: mặt mái %s, chụp mưa %s' % (len(R['pts']) - 1, fnum(x), fnum(y), fnum(zt, 3), fnum(zc, 3))
            else:
                extra['cowl'] = [r4(v) for v in R['cowl']]
                rt = 'ống đi %d đoạn về lỗ tường tại %s, tim ống %s' % (len(R['pts']) - 1, fnum(R['cowl'][0] if abs(R['cowl'][3]) < 0.5 else R['cowl'][1]), fnum(R['cowl'][2], 3))
        else:
            duct.append([r4(cxy[0]), r4(cxy[1]), r4(R['z'])])
            extra['end'] = [r4(cxy[0]), r4(cxy[1]), r4(R['z'])]
            rt = 'ống chờ ở trần %s' % fnum(R['z'], 3)
        fl_z = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}[K['fl']]
        info = ' | '.join([
            'Máng hút mùi Nefa PLUS 70×40 + quạt nối ống – bếp %s' % K['label'],
            'Combo máng hút mùi inox sơn tĩnh điện đen 700×400 + quạt hút nối ống Ø150 + ống bạc mềm Ø150 (ảnh chủ nhà 26/11)',
            'Lắp: mép dưới %s (cách mặt bếp từ 650), tâm máng = tâm bếp từ; cao thân ≈ 180 + cổ ống Ø150 – ước theo ảnh' % ('+' + fnum(z0 - fl_z, 2)),
            'Ống thoát: ' + K['route_txt'],
            ('Tủ bếp trên: cắt đoạn 700 trên bếp; phía trên máng làm tủ che quạt + ống' if K.get('cabinet') else 'Không có tủ trên: quạt + ống bạc lộ trên máng; kệ nổi cắt chừa máng' if K.get('shelf') else ''),
            'Điện: ổ cắm cho máng + quạt trong tủ trên ≈ +2,10 (đề xuất M&E 24/11 ghi máy tuần hoàn → nay là loại có ống thoát, quạt nối ống cần ổ riêng hoặc đấu chung)',
            TAG])
        o = {'id': new_id(), 'fl': K['fl'], 'cat': 'furniture', 'mat': 'furn_dark', 'ref': '%s-hut-mui-nefa' % K['key'], 'type': 'range_hood',
             'name': 'Máng hút mùi Nefa PLUS 70×40 (đen) + quạt nối ống', 'room': K['room'], 'info': info.replace(' |  | ', ' | '),
             'b': [[r4(v) for v in box]], 'back': back, 'fan': True, 'duct': duct, 'p2611_new': True}
        o.update(extra)
        F.append(o)
        added.append(o['id'])
        log.append('%s: máng %s, %s' % (K['key'], ('x %s–%s' if along_x else 'y %s…%s') % (fnum(a0), fnum(a1)), rt))
        # T1: built-in hood out
        for i in K.get('remove', []):
            rm_ids.add(i)
        # upper cabinet → left / cover / right
        if K.get('cabinet'):
            idx, cab = by_id[K['cabinet']]
            q = cab['b'][0]
            lo, hi = (q[0], q[3]) if along_x else (q[1], q[4])
            rm_ids.add(cab['id'])
            pieces = [('trái' if along_x else 'phía −y', lo, a0, q[2]), ('che quạt', a0, a1, z1 + 0.005), ('phải' if along_x else 'phía +y', a1, hi, q[2])]
            for nm, s0, s1, zb in pieces:
                if s1 - s0 < 0.03:
                    continue
                nb = [s0, q[1], zb, s1, q[4], q[5]] if along_x else [q[0], s0, zb, q[3], s1, q[5]]
                n = copy.deepcopy(cab)
                n.update({'id': new_id(), 'b': [[r4(v) for v in nb]], 'p2611_new': True,
                          'name': (cab['name'] + ' – phần ' + nm) if nm != 'che quạt' else 'Tủ che quạt + ống hút mùi (đoạn 700 trên bếp)',
                          'info': (cab.get('info') or cab['name']) + ' | cắt 26/11 cho máng hút mùi Nefa 70×40' + (' – tủ che quạt nối ống + ống bạc Ø150, đáy tủ = đỉnh máng' if nm == 'che quạt' else '')})
                n.pop('card', None)
                F.append(n)
                added.append(n['id'])
        if K.get('shelf'):
            idx, sh = by_id[K['shelf']]
            q = sh['b'][0]
            lo, hi = (q[0], q[3]) if along_x else (q[1], q[4])
            rm_ids.add(sh['id'])
            for s0, s1 in ((lo, a0 - 0.05), (a1 + 0.05, hi)):
                if s1 - s0 < 0.1:
                    continue
                nb = [s0, q[1], q[2], s1, q[4], q[5]] if along_x else [q[0], s0, q[2], q[3], s1, q[5]]
                n = copy.deepcopy(sh)
                n.update({'id': new_id(), 'b': [[r4(v) for v in nb]], 'p2611_new': True, 'name': sh['name'] + ' (cắt chừa máng hút mùi)',
                          'info': (sh.get('info') or sh['name']) + ' | cắt 26/11 chừa máng hút mùi 700 + khe 50 hai bên'})
                F.append(n)
                added.append(n['id'])
    for i in sorted(rm_ids, key=lambda i: by_id[i][0]):
        removed.append([by_id[i][0], by_id[i][1]])
    S['furniture'] = [o for o in F if o['id'] not in rm_ids]
    # corridor floor text
    cor = C.get('corridor') or {}
    rooms_done = []
    for r in S.get('rooms', []):
        if r.get('ref') in cor.get('rooms', []):
            old = r.get('info') or ''
            new = old
            for ot in (cor['old_txt'] if isinstance(cor['old_txt'], list) else [cor['old_txt']]):
                if new == old:
                    new = re.sub(re.escape(ot), cor['new_txt'], old, flags=re.I)
            if new == old:
                new = old + ' | sàn: ' + cor['new_txt']
            r['p2611_info_old'] = old
            r['info'] = new
            rooms_done.append(r['ref'])
    # office WC T2-11: shower glass out, room text (materials.json part is p2611_mat_patch.py)
    ow = C.get('office_wc') or {}
    removed_walls = []
    if ow:
        rmw = set(ow.get('remove_walls', []))
        removed_walls = [[i, o] for i, o in enumerate(S['walls']) if o['id'] in rmw]
        S['walls'] = [o for o in S['walls'] if o['id'] not in rmw]
        for o in S['furniture']:
            nn = (ow.get('rename_furn') or {}).get(str(o['id']))
            if nn:
                o['p2611_name_old'], o['p2611_info_old'] = o['name'], o.get('info')
                o['name'] = nn
                o['info'] = (o.get('info') or '').replace(o['p2611_name_old'], nn) + ' | bỏ vách kính tắm T2-G11 (chủ nhà 26/11)'
        for r in S.get('rooms', []):
            if r.get('ref') == ow['room']:
                old = r.get('info') or ''
                new = old
                for ot in ow.get('old_txt', []):
                    if new == old:
                        new = re.sub(re.escape(ot), ow['new_txt'], old, flags=re.I)
                if new == old:
                    new = old + ' | ' + ow['new_txt']
                r['p2611_info_old'] = old
                r['info'] = new
                rooms_done.append(r['ref'])
    S.setdefault('meta', {})['p2611'] = {
        'source': '3d/work/p2611/hoods.json', 'generator': '3d/work/p2611/p2611_scene_patch.py', 'status': TAG,
        'removed': removed, 'removed_walls': removed_walls, 'added': added, 'hoods': log, 'corridor_rooms': rooms_done}
    return S


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hoods.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 2:
        print(__doc__)
        sys.exit(2)
    with open(argv[0], encoding='utf-8') as f:
        S = json.load(f)
    with open(cfg, encoding='utf-8') as f:
        C = json.load(f)
    S = patch(S, C)
    out = json.dumps(S, ensure_ascii=False, separators=(',', ':'))
    tmp = argv[1] + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, argv[1])
    m = S['meta']['p2611']
    print('written', argv[1], len(out.encode('utf-8')), 'B | added', len(m['added']), '| removed', len(m['removed']), '| corridor', m['corridor_rooms'])
    for h in m['hoods']:
        print('  ', h)


if __name__ == '__main__':
    main()
