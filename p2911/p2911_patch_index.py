#!/usr/bin/env python3
"""Owner 29/11/2026 07:47Z – kitchens of the 5 apartments (counters 0,90, fridge + washer each; see kitchen_scene_patch.py /
appl_scene_patch.py). Viewer part, one exact-anchor block (marker "/* ---- P2911:" … end marker "/* ---- /P2911 ---- */"), only
wrapping existing functions:
  * hash: "bep-a" / "bep-b" / "bep-d" / "bep-e" / "bep-g" as words (#bep-a …) open the views bep-a … bep-g of scene.json
    (appl_scene_patch.py, config p2911/appliances.json "views") through the WC5 view machinery (wc5SetView: camera, clip, framing);
  * caption: such a view (record flag "p2911") shows its own name + note;
  * 29/11 08:47Z landings tiled: in "Vật liệu" a scene.stairs record with "finish" (landing_scene_patch.py) keeps its steel body and
    gets a 12 mm tile layer of that material on its top (card: "Lát"); hash "chieu-toi-t2" / "chieu-toi-t3" opens the views of the same
    ids (#vat-lieu-chieu-toi-t2 …);
  * 29/11 10:59Z–11:27Z T1 dining table on the kitchen peninsula (t1_dining_scene_patch.py): a dining_table record with "top_only" is drawn
    as its stone top only (0,03, flush with the counter top), type "table_shelf" = open oak shelf under the far end (2 shelves, open
    towards the end of the table), a furniture record with "vl" takes its Vật liệu part materials from it (furnEntry); hash
    type "air_fryer" (13:08Z, nồi chiên không dầu) = rounded body + basket handle; type "tall_shelf" (13:50Z) = floor-to-ceiling cabinet
    with open niches 0,60 high; "bep-t1" / "hanh-lang-t1" opens the views of the same ids (#vat-lieu-bep-t1 …; 11:58Z the owner moved the table back, the old
    link "ban-an-t1" now opens bep-t1).
The block goes right BEFORE the PN3T1 block (or WALLNEW, P2611, or the final "boot();") → independent of the other index patches.
Usage: p2911_patch_index.py <index.html>     (idempotent; node --check of the main script)
"""
import os
import subprocess
import sys
import tempfile

MARK = '/* ---- P2911:'
END = '/* ---- /P2911 ---- */\n'
BEFORE = ['/* ---- PN3T1:', '/* ---- WALLNEW:', '/* ---- P2611:']
ANCHOR = 'boot();\n})();\n</script>'

JS = r"""/* ---- P2911: 29/11 bếp 5 căn hộ (quầy 0,90, đủ tủ lạnh + máy giặt – chủ nhà 29/11) · góc nhìn #bep-a #bep-b #bep-d #bep-e #bep-g ·
   chiếu tới thang sắt T2/T3 lát AD65077 (stairs[].finish) + góc nhìn #vat-lieu-chieu-toi-t2 / -t3 ·
   T1 bếp (29/11) + góc nhìn #vat-lieu-bep-t1 / #vat-lieu-hanh-lang-t1 ·
   khối riêng, chỉ bọc hàm cũ (parseHash, updateTitles, vlSimple, finAdd, furnEntry, GEN.dining_table) ---- */
{ const baseH = parseHash; parseHash = () => {
    baseH();
    const h = decodeURIComponent((location.hash || '').slice(1)).toLowerCase(), m = h.match(/(?:^|-)bep-(a|b|d|e|g)(?=$|-)/);
    if (m && wc5SetView('bep-' + m[1])) auto = false;
    const c = h.match(/(?:^|-)chieu-toi-(t2|t3)(?=$|-)/);
    if (c && wc5SetView('chieu-toi-' + c[1])) auto = false;
    const t = h.match(/(?:^|-)(bep-t1|ban-an-t1|hanh-lang-t1)(?=$|-)/);           // ban-an-t1 (11:30Z link) → bep-t1 since 11:58Z
    if (t && wc5SetView(t[1] === 'ban-an-t1' ? 'bep-t1' : t[1])) auto = false;
  };
  // T1 dining table on the peninsula (29/11): stone top only (the end shelf is its own record), open oak end shelf, per-record materials
  const baseDT = GEN.dining_table;
  GEN.dining_table = g => g.o && g.o.top_only ? g.B('top', 0, g.W, 0, g.D, g.H - 0.03, g.H) : baseDT(g);
  GEN.table_shelf = g => {
    const { B, W, D, H } = g, s = 0.025;
    B('body', 0, s, 0, D, 0, H); B('body', W - s, W, 0, D, 0, H); B('body', s, W - s, 0, 0.018, 0.04, H);
    B('body', s, W - s, 0, D, 0.04, 0.06); B('body', s, W - s, 0, D - 0.01, H * 0.5, H * 0.5 + 0.02);
    B('base', s, W - s, 0.03, D - 0.03, 0, 0.04, false);
  };
  // 29/11 13:08Z T1 air fryer in the L corner: rounded black body, basket handle on the front
  GEN.air_fryer = g => {
    const { B, E, W, D, H } = g;
    B('base', W * 0.12, W * 0.88, D * 0.12, D * 0.88, 0, 0.015, false);
    E('body', W / 2, D / 2, W / 2, D / 2, 0.015, H - 0.01, 20, true);
    B('panel', W * 0.25, W * 0.75, D * 0.45, D * 0.85, H - 0.012, H, false);
    B('handle', W * 0.38, W * 0.62, D - 0.01, D + 0.045, H * 0.28, H * 0.42, false);
  };
  // 29/11 13:50Z T1 tall cabinet at the end of the run: open niches 0,60 high for small appliances, recessed black plinth, closed top to the beam
  GEN.tall_shelf = g => {
    const { B, W, D, H } = g, t = 0.018, p0 = 0.1, step = 0.6;
    B('plinth', t, W - t, 0.02, D - 0.06, 0, p0, false);
    B('body', 0, t, 0, D, 0, H); B('body', W - t, W, 0, D, 0, H); B('body', t, W - t, 0, t, p0, H);
    for (let z = p0; z < H - 0.05; z += step) B('body', t, W - t, t, D, z, Math.min(z + t, H));
    const zt = p0 + step * Math.floor((H - p0) / step);
    if (H - zt > 0.03) B('body', t, W - t, t, D, zt, H, true);
  };
  const baseFE = furnEntry; furnEntry = o => (o && o.vl) || baseFE(o);
  // "Vật liệu": a stair record with "finish" (landing tiled, 29/11) keeps its steel body and gets a 12 mm tile layer on its top,
  // listed on the card as "Lát"
  const baseVS = vlSimple; vlSimple = (o, layer, id, ...r) => {
    baseVS(o, layer, id, ...r);
    if (layer === 'stair' && o && o.finish && mOK(o.finish) && o.b && o.b.length) {
      baseVS(Object.assign({}, o, { b: o.b.map(q => [q[0], q[1], q[5], q[3], q[4], q[5] + 0.012]), h: undefined, c: undefined, p: undefined, ps: undefined }), layer, o.finish, ...r);
      finAdd(o.id, 'Lát', o.finish);
    }
  };
  const baseT = updateTitles; updateTitles = () => {
    baseT();
    const wv = state.wcView;
    if (wv && wv.p2911 && state.view === '3d') { $('#vtName').textContent = wv.name; $('#vtSub').textContent = wv.note || ''; }
  };
}
/* ---- /P2911 ---- */
"""


def strip(H):
    i = H.find(MARK)
    if i < 0:
        return H
    j = H.find(END, i)
    if j < 0:
        sys.exit('P2911 end marker missing')
    return H[:i] + H[j + len(END):]


def main():
    path = sys.argv[1]
    raw = open(path, encoding='utf-8').read()
    H = strip(raw)
    for need in ('function parseHash(', 'function updateTitles(', 'function wc5SetView(', 'function vlSimple(', 'function finAdd(', 'const mOK = ',
                 'function furnEntry(', '  dining_table: g => {', '(GEN[M.type] || GEN._box)(g);',
                 "for (const o of S.stairs || []) { const id = o.mat === 'paving'"):
        if need not in H:
            sys.exit('P2911: anchor %r not found – viewer version not supported' % need)
    pos = -1
    for b in BEFORE:
        pos = H.find(b)
        if pos >= 0:
            break
    if pos < 0:
        pos = H.find(ANCHOR)
        if pos < 0 or H.count(ANCHOR) != 1:
            sys.exit('P2911: final boot() anchor not found exactly once')
    out = H[:pos] + JS + H[pos:]
    if out == raw:
        print('unchanged')
        return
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
        sys.exit('P2911: node --check failed:\n' + r.stderr[-2000:])
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(path + '.tmp', path)
    print('patched', path)


if __name__ == '__main__':
    main()
