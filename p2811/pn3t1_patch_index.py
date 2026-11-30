#!/usr/bin/env python3
"""Owner 28/11/2026 05:31Z – PN3 tầng 1 ốp tấm than tre (see pn3t1_mat_patch.py). Viewer part, one exact-anchor block
(marker "/* ---- PN3T1:" … end marker "/* ---- /PN3T1 ---- */"), only wrapping existing functions:
  * Vật liệu: FEATURE += the hall face of T1-N02 (y −6,56, room T1-10) in than_tre_sage (the PN3 inside comes from
    mapping.rooms[T1-06].walls in materials.json);
  * vlWall: walls in SPLIT get their solid pieces cut at the given run coordinate before the finish faces are built
    (T1-E13 at x 5,42 inside the T1-N01 thickness): a face takes the finish of the room at its MIDDLE, so the piece x 1,82–5,70
    of T1-E13 would carry the PN3 navy 0,23 m into the hall; geometry of Kết cấu is untouched;
  * walls in cap_walls (around PN3) are built by an own copy of vlWall whose END faces take the finish of the room they look
    into (end of T1-E11 inside PN3 → navy, end of T1-N02 in the hall → white like the front face); jambs looking into an opening
    and the top / bottom faces take the PN3-side finish (window S7 reveals navy) – QA 28/11;
  * vlFaces + perimMat: faces of T1 RC columns that look into PN3 (cột 1/B beside S7) get the PN3 wall finish – QA 28/11;
  * hash: "pn3" as a word (#vat-lieu-pn3, #pn3, #vat-lieu-pn3-bep …) opens the view pn3-t1 / pn3-t1-bep of scene.json through
    the WC5 view machinery (wc5SetView: camera, clip, framing; floor / view buttons leave it as for a WC);
  * caption: a pn3 view shows its own name + note (not the WC5 "bố trí mới 25/11" text).
The block goes right BEFORE the WALLNEW block (or before the P2611 block, or before the final "boot();") → independent of the WC5 /
P2611 / WALLNEW patches, any order.
Usage: pn3t1_patch_index.py <index.html> [--cfg pn3t1.json]     (idempotent; node --check of the main script)
"""
import json
import os
import re
import subprocess
import sys
import tempfile

MARK = '/* ---- PN3T1:'
END = '/* ---- /PN3T1 ---- */\n'
BEFORE = ['/* ---- WALLNEW:', '/* ---- P2611:']
ANCHOR = 'boot();\n})();\n</script>'

JS = r"""/* ---- PN3T1: 28/11 PN3 tầng 1 ốp tấm than tre – trong xanh đậm, mặt hành lang nhìn sang bếp màu bếp (sage), mặt trước sơn trắng
   (chủ nhà 28/11) · mặt điểm nhấn hành lang, tách khối tường SPLIT để mặt hành lang không lấy màu PN3, góc nhìn #vat-lieu-pn3 /
   #vat-lieu-pn3-bep · khối riêng, chỉ bọc hàm cũ (vlWall, vlFaces, perimMat, parseHash, updateTitles) ---- */
{ const P3C = __CFG__;
  FEATURE.push({ room: P3C.hall_room, ax: P3C.feature_hall.ax, at: P3C.feature_hall.at, mat: P3C.feature_hall.material });
  const CAPW = new Set(P3C.cap_walls), ROOM = P3C.room;
  // walls around PN3: same faces as vlWall, but each END face (door/window jamb, wall end) takes the finish of the room it looks
  // into (wall end of T1-E11 inside PN3 → navy, end of T1-N02 in the hall → white like the front face); a jamb looking into an
  // opening (no room there) and the top / bottom faces take the PN3-side finish when the wall has a PN3 face (window S7 reveals navy)
  const capWall = o => {
    const layer = wallLayer(o);
    for (const q of o.h || []) {
      const [a, s0, s1, p0, p1, zb0, zb1, zt0, zt1] = q, K = hK(q), C = [0, 0, 0];
      for (const k of K) { C[0] += k[0] / 8; C[1] += k[1] / 8; C[2] += k[2] / 8; }
      const P3 = (s, p, z) => a === 0 ? V(s, p, z) : V(p, s, z), sm = (s0 + s1) / 2, pm = (p0 + p1) / 2;
      const at = (s, p, sg) => a === 0 ? faceBands(o, s, p, 0, sg) : faceBands(o, p, s, sg, 0);
      const rIn = (p, sg) => { const r = a === 0 ? roomAt(o.fl, sm, p + sg * 0.12) : roomAt(o.fl, p + sg * 0.12, sm); return !!r && r.ref === ROOM; };
      const f0 = at(sm, p0, -1), f1 = at(sm, p1, 1), inner0 = f0.side === 'in' ? f0 : f1.side === 'in' ? f1 : f0;
      const inner = rIn(p0, -1) ? f0 : rIn(p1, 1) ? f1 : inner0;
      const cap = (s, sg) => { const fb = a === 0 ? faceBands(o, s, pm, sg, 0) : faceBands(o, pm, s, 0, sg); return fb.side === 'in' ? fb : inner; };
      const side = [[s0, zb0], [s1, zb1], [s1, zt1], [s0, zt0]];
      emitBands(o, layer, side, (u, z) => P3(u, p0, z), C, f0, true);
      emitBands(o, layer, side, (u, z) => P3(u, p1, z), C, f1, true);
      emitBands(o, layer, [[p0, zb0], [p1, zb0], [p1, zt0], [p0, zt0]], (u, z) => P3(s0, u, z), C, cap(s0, -1));
      emitBands(o, layer, [[p0, zb1], [p1, zb1], [p1, zt1], [p0, zt1]], (u, z) => P3(s1, u, z), C, cap(s1, 1));
      quadO(vb(o, layer, inner.bands[inner.bands.length - 1][1]), K[4], K[5], K[6], K[7], C);
      quadO(vb(o, layer, inner.bands[0][1]), K[0], K[1], K[2], K[3], C);
    }
  };
  const baseVW = vlWall; vlWall = o => {
    if (!o || !o.h || o.mat === 'glass') return baseVW(o);
    const at = P3C.split[o.ref];
    if (at != null) {
      const h = [];
      for (const q of o.h) {
        const [a, s0, s1, p0, p1, zb0, zb1, zt0, zt1] = q;
        if (s0 < at - 1e-6 && s1 > at + 1e-6) {
          const t = (at - s0) / (s1 - s0), zb = zb0 + (zb1 - zb0) * t, zt = zt0 + (zt1 - zt0) * t;
          h.push([a, s0, at, p0, p1, zb0, zb, zt0, zt], [a, at, s1, p0, p1, zb, zb1, zt, zt1]);
        } else h.push(q);
      }
      o = Object.assign({}, o, { h });
    }
    return CAPW.has(o.ref) ? capWall(o) : baseVW(o);
  };
  // RC columns standing in PN3 (cột 1/B beside window S7): their faces looking into PN3 are clad like the walls
  let COL = null, COLS3 = null;
  const baseF3 = vlFaces; vlFaces = (o, layer, ...r) => {
    COL = layer === 'rc' && o && o.fl === 'T1' && (COLS3 || (COLS3 = new Set(DATA.columns || []))).has(o) ? o : null;
    try { return baseF3(o, layer, ...r); } finally { COL = null; }
  };
  const baseP3 = perimMat; perimMat = f => {
    if (COL && f) {
      for (const q of COL.b || []) {
        const xf = Math.abs(f.nx) > 0.7, lo = xf ? q[1] : q[0], hi = xf ? q[4] : q[3];
        for (const k of [0.1, 0.3, 0.5, 0.7, 0.9]) {
          const u = lo + (hi - lo) * k, x = xf ? f.cx + f.nx * 0.03 : u, y = xf ? u : f.cy + f.ny * 0.03, r = roomAt('T1', x, y);
          if (r && r.ref === ROOM) return mOK(roomMap(ROOM).walls) || baseP3(f);
        }
      }
    }
    return baseP3(f);
  };
  // 29/11 T1 kitchen with the grey glass backsplash (photo): the counter generator puts the backsplash 12 mm INTO the wall, its face on
  // the wall face (z-fighting, invisible while both were white) – for the kitchen counter of this room it stands 2–14 mm in front instead
  if (P3C.kitchen_room && GEN.kitchen_counter) {
    const baseKC = GEN.kitchen_counter;
    GEN.kitchen_counter = g => {
      if (!g || !g.o || g.o.room !== P3C.kitchen_room) return baseKC(g);
      const B0 = g.B;
      return baseKC(Object.assign({}, g, { B: (p, u0, u1, v0, v1, ...r) => B0(p, u0, u1, p === 'backsplash' ? v0 + 0.014 : v0, p === 'backsplash' ? v1 + 0.014 : v1, ...r) }));
    };
  }
  const baseH = parseHash; parseHash = () => {
    baseH();
    const h = decodeURIComponent((location.hash || '').slice(1)).toLowerCase(), m = h.match(/(?:^|-)pn3(-bep)?(?=$|-)/);
    if (m && wc5SetView(m[1] ? 'pn3-t1-bep' : 'pn3-t1')) auto = false;
  };
  const baseT = updateTitles; updateTitles = () => {
    baseT();
    const wv = state.wcView;
    if (wv && wv.pn3 && state.view === '3d') { $('#vtName').textContent = wv.name; $('#vtSub').textContent = wv.note || ''; }
  };
}
/* ---- /PN3T1 ---- */
"""


def strip(H):
    i = H.find(MARK)
    if i < 0:
        return H
    j = H.find(END, i)
    if j < 0:
        sys.exit('PN3T1 end marker missing')
    return H[:i] + H[j + len(END):]


def main():
    argv = sys.argv[1:]
    cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pn3t1.json')
    if '--cfg' in argv:
        i = argv.index('--cfg')
        cfg = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    path = argv[0]
    C = json.load(open(cfg, encoding='utf-8'))
    P = {'room': C['room'], 'hall_room': C['hall_room'], 'feature_hall': C['feature_hall'], 'split': C['split'],
         'cap_walls': C['cap_walls'], 'kitchen_room': (C.get('kitchen_t1') or {}).get('room')}
    js = JS.replace('__CFG__', json.dumps(P, ensure_ascii=False))
    raw = open(path, encoding='utf-8').read()
    H = strip(raw)
    for need in ('const FEATURE = [', 'function vlWall(', 'GEN.kitchen_counter = GEN.counter;', 'function parseHash(', 'function updateTitles(', 'function wc5SetView(',
                 'function vlFaces(', 'function perimMat(', 'function faceBands(', 'function roomAt(', 'function emitBands('):
        if need not in H:
            sys.exit('PN3T1: anchor %r not found – viewer version not supported' % need)
    pos = -1
    for b in BEFORE:
        pos = H.find(b)
        if pos >= 0:
            break
    if pos < 0:
        pos = H.find(ANCHOR)
        if pos < 0 or H.count(ANCHOR) != 1:
            sys.exit('PN3T1: final boot() anchor not found exactly once')
    out = H[:pos] + js + H[pos:]
    if out == raw:
        print('unchanged')
        return
    # syntax check of the main script
    st = out.find("'use strict';")
    s0 = out.rfind('<script', 0, st)
    s1 = out.find('</script>', st)
    body = out[out.find('>', s0) + 1:s1]
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(body)
        tmp = f.name
    try:
        r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if r.returncode != 0:
        sys.exit('PN3T1: node --check failed:\n' + r.stderr[-2000:])
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(path + '.tmp', path)
    print('patched', path)


if __name__ == '__main__':
    main()
