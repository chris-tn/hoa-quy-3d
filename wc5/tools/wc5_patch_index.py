#!/usr/bin/env python3
"""Patch the Hòa Quý 3D viewer (site index.html) to show the 25/11 layout of the 5 apartment WCs (scene from wc5_scene_patch.py).

Usage:  wc5_patch_index.py <index.html> [--check]

Adds (house style of web3d/mep/mep_patch_index.py – exact-text patches, unique anchors, marker "/* ---- WC5:"):
  * layer chip "WC mới FOTARI + gạch 60415 (25/11)" (main block, ON by default; hidden when the scene has no wc_tiles).
    Buckets are split by a tag: objects with wc5_new go to their own buckets shown only while the layer is on, objects
    with wc5_old (replaced originals) to buckets shown only while it is off → OFF = the old layout exactly as before.
  * parametric models of the new fixture types in BOTH modes (Kết cấu plain colours, Vật liệu library finishes):
    toilet_1pc (one-piece: stepped oval bowl, closed seat + lid, integrated tank, flush button), vessel_basin (rounded
    490×370 bowl with rim, inner walls, floor, drain), stone_counter (30 mm slab + 150 apron, bottle trap to wall / floor,
    angle valves), basin_mixer (tall body, spout, lever), shower_column (wall mixer + eccentric legs, column, wall stay,
    top arm, round Ø220 rain head, hand shower + hose), round_mirror (Ø600 black frame, leather strap V + hook),
    towel_rack2 (2-tier inox: shelf bars + front bar with hooks), bidet_spray (T-valve, holder, gun, drooping hose),
    floor_drain (square 120 grate with slots), stone_slab, glass_door_hw (2 hinges + knob); water_heater reused.
  * scene.wc_tiles: tile pieces (per-vertex top level → the slope to the drain, diagonal cuts as piece edges, 2 mm grout
    joints between the pieces + grout lines on every piece outline), bedding under the tiles, granite thresholds.
    Kết cấu: flat light grey; Vật liệu: texture mat/tex/tile_60415.jpg (material gach_60415 registered in the viewer).
  * tap cards from o.card (rows + notes) tagged "ĐỀ XUẤT 25/11"; room cards of the 5 WCs show the old text while the layer is off.
  * door leaves of the 5 WC doors are cut (bottom ≥ threshold + 8) only while the layer is on (leaves rebuilt on toggle).
  * views + URL hashes: #wc-moi (3D tầng 3: D, E, G), #wc-moi-t2 (A, B), #wc-a #wc-b #wc-d #wc-e #wc-g (camera, floor,
    vertical cut of the door-side wall, everything above WC floor + 2,75 clipped); combinable with #vat-lieu, and
    #mat-bang-wc-moi-t2 / -t3 = plan with the layer on. Quick buttons "WC A … G" in the layer panel.
  * while an MEP layer is on (and the WC layer too): caption + legend note
    "Điện nước đề xuất chưa cập nhật theo bố trí WC 25/11 (chờ duyệt)".

  * 26/11 (owner photo): block "WC5b" (JS_VAN) – wall-hung vanity + mirror cabinet; block "WC5c" (JS_TERR) – terrazzo 30×60:
    floor pieces carrying o.vl use that library material in Vật liệu mode (gach_terrazzo_san_3060 from mat/materials.json, else
    as before) and the colour of their scene material o.mat in Kết cấu (wc_tile_terrazzo). Both blocks sit after the boot
    marker (JS_VAN, then JS_TERR) and only re-assign functions of the 25/11 blocks, whose text never changes → a viewer that
    already carries the 25/11 / 26/11 blocks gets only the new block, and live index == patched pre-WC5 base, byte for byte.
    WC5c also: Vật liệu walls touching the 5 WCs are cut at the WC room edge (WC part = WC finish up to the ceiling), RC column
    faces with any of 5 points along them inside a WC get the WC wall tile, and tap cards of objects with o.wc5_badge
    (terrazzo pieces + 26/11 vanity set) show that badge ("ĐỀ XUẤT 26/11") instead of "ĐỀ XUẤT 25/11".

  * 26/11 R4 (owner: "wc b là nvs cũ, ko ốp, dùng lại"): block "WC5d" (JS_KEEP, after JS_TERR) – a WC view with keep: true
    (wc5_scene_patch.py: WC B, nothing new in it, old objects shown) is captioned "WC B (Căn B) · giữ nguyên" instead of
    "· bố trí mới 25/11", and its quick button tooltip says so. Same rule: new block only, older blocks untouched.
    dropB QA: the subtitle no longer repeats the note, the nav heading / "Tầng 2" tooltip say "WC B giữ nguyên", and while a
    proposal (DX) layer is on in #wc-b / #wc-moi-t2 a caption line (view.mep_cap) + legend line (view.mep_note) say the 24/11
    proposal inside WC B is not yet revised.
  * 26/11 dropB QA: block "WC5e" (JS_WALL, after JS_KEEP) – Vật liệu walls touching the office WC T2-11 (p2611) are cut at the
    WC room edges like WC5c (back wall along grid A was paint), RC column faces inside T2-11 get the WC tile, and the room card
    "Tường" row uses mapping.rooms[ref].wall_tile_txt when set ("ốp tới trần thả …" for D, E, G).

Idempotent: a patch whose result is already present is skipped, a missing / non-unique anchor aborts without writing.
Written via .tmp + os.replace; the main inline <script> is syntax-checked with `node --check`.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

MARK = '/* ---- WC5:'
NOTE = 'Điện nước đề xuất chưa cập nhật theo bố trí WC 25/11 (chờ duyệt)'

CSS = r'''/* ---- WC5: quick buttons for the new WC views ---- */
.wc5nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:2px}
.wc5nav .btn{height:32px;padding:0 10px}
'''

# block 1: tags, geometry helpers, KC parts, generators (placed after addFurn, before the three.js setup)
JS1 = r'''
/* ---- WC5: 5 WC căn hộ A, B, D, E, G – bộ FOTARI + gạch nền 60415 (đề xuất 25/11/2026, chờ chủ nhà duyệt) ----
   scene.json (← 3d/work/wc5/tools/wc5_scene_patch.py from wc5/wc_layout.json R2): new objects carry wc5_new, the replaced
   originals wc5_old. While the buckets are filled, WC5_TAG ('' | 'n' | 'o') splits them, so the layer chip "wc5" shows
   either the new layout (n) or exactly the old one (o). Fixtures are parametric furniture types drawn by the same
   furnPrims / addFurn / addFurnM machinery; tiles are scene.wc_tiles (one solid per piece, per-vertex top level). */
let WC5_TAG = '', LEAF_WC5 = true;
const WC5_MEP_NOTE = 'Điện nước đề xuất chưa cập nhật theo bố trí WC 25/11 (chờ duyệt)';
const WC5_LEAF = new Map();
const wc5Tag = o => (o && o.wc5_new ? 'n' : o && o.wc5_old ? 'o' : '');
function wc5Has() { return !!(DATA && DATA.wc_tiles && DATA.wc_tiles.length); }
function wc5Vis(b) { return !b.wc || (b.wc === 'n') === !!state.layers.wc5; }
function wc5Info(o) { return o && o.wc5_info_old && !state.layers.wc5 ? Object.assign({}, o, { info: o.wc5_info_old }) : o; }
function wc5Leaf(o) {   // WC door leaves: cut bottom (≥ threshold + 8) while the new layout is shown
  if (!o.wc5_z0 || !state.layers.wc5) return o;
  let c = WC5_LEAF.get(o.id);
  if (!c) { c = Object.assign({}, o, { b: [o.b[0].slice()] }); c.b[0][2] = o.wc5_z0; WC5_LEAF.set(o.id, c); }
  return c;
}
function wc5Sync() {    // layer toggled (chip, presets, hash): rebuild the door leaves
  if (LEAF_WC5 === !!state.layers.wc5) return;
  LEAF_WC5 = !!state.layers.wc5;
  for (const o of leafObjs) if (o.wc5_z0) LEAF_PARTS.delete(o.id);
  if (buckets.size) rebuildLeaves(doorT);
}
const WC5_KC = { tile: '#CBC9C4', bed: '#A9A59E', threshold: '#7E8184' };
/* one tile piece: top polygon with per-vertex level (p3), flat bottom at zb, side walls; edges = top outline only (grout lines) */
function wc5Piece(get, e, o) {
  let P = o.p3.map(q => ({ x: q[0], y: q[1], z: q[2] }));
  if (P.length < 3) return;
  let v2 = P.map(q => new THREE.Vector2(q.x, q.y));
  if (THREE.ShapeUtils.isClockWise(v2)) { P = P.slice().reverse(); v2 = v2.slice().reverse(); }
  let faces = [];
  try { faces = THREE.ShapeUtils.triangulateShape(v2.slice(), []); } catch (err) { faces = []; }
  const zb = o.zb, top = q => V(q.x, q.y, q.z), bot = q => V(q.x, q.y, zb);
  for (const f of faces) {
    let a = P[f[0]], q = P[f[1]], c = P[f[2]];
    if (!a || !q || !c) continue;
    if ((q.x - a.x) * (c.y - a.y) - (q.y - a.y) * (c.x - a.x) < 0) { const t = q; q = c; c = t; }
    tri(get('top'), top(a), top(q), top(c)); tri(get('bottom'), bot(a), bot(c), bot(q));
  }
  for (let i = 0; i < P.length; i++) {
    const p0 = P[i], p1 = P[(i + 1) % P.length], b0 = bot(p0), b1 = bot(p1), t0 = top(p0), t1 = top(p1), bs = get('side');
    tri(bs, b0, b1, t1); tri(bs, b0, t1, t0);
    if (e) ln(e, [t0[0], t0[1] + 0.0004, t0[2]], [t1[0], t1[1] + 0.0004, t1[2]]);
  }
}
function addWcTile(o) {
  const b = bkt(o.fl, 'wctile', 0, 'wctile'), e = o.kind === 'bed' ? null : ebkt(o.fl, 'wctile');
  b.cat = 'wctile';
  setCol(WC5_KC[o.kind] || WC5_KC.tile); begin(b, o.id);
  if (o.p3) wc5Piece(() => b, e, o);
  for (const q of o.b || []) hexa(b, e, boxK(q));
  if (o.p) prism(b, null, o.p);
}
Object.assign(KC_PART, { ceramic: '#F7F8FA', seat_wc: '#FFFFFF', inox: '#A9B0B5', stone: '#E2DFD8', strap: '#6B4630', slot: '#34383C', frame_black: '#26282B' });
/* local helpers for the generators: rounded rect / ellipse outlines in the item frame, prisms with holes, tubes */
const W5 = {
  rr(F, u0, u1, v0, v1, r, n) {
    const pts = [], seg = n || 4; r = Math.max(0.001, Math.min(r, (u1 - u0) / 2 - 1e-4, (v1 - v0) / 2 - 1e-4));
    const cs = [[u1 - r, v1 - r], [u0 + r, v1 - r], [u0 + r, v0 + r], [u1 - r, v0 + r]];
    cs.forEach(([cu, cv], k) => { for (let i = 0; i <= seg; i++) { const a = (k + i / seg) * Math.PI / 2; pts.push(F.map(cu + r * Math.cos(a), cv + r * Math.sin(a))); } });
    return pts;
  },
  el(F, u, v, ru, rv, n) { const pts = []; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; pts.push(F.map(u + ru * Math.cos(a), v + rv * Math.sin(a))); } return pts; },
  P: g => (p, pts, holes, za, zb, e) => g.out.push({ part: p, t: 'p', p: { o: pts, i: holes || [], pl: [g.F.z0 + za, 0, 0], t: zb - za }, e: !!e }),
  T: g => (p, a, b, r) => g.out.push({ part: p, t: 'tube', s: [a[0], a[1], a[2], b[0], b[1], b[2], r] }),
  L: g => (u, v, z) => { const xy = g.F.map(u, v); return [xy[0], xy[1], g.F.z0 + z]; },
  cyl: (g, p, x, y, z0, z1, r, n, e) => g.out.push({ part: p, t: 'c', q: [x, y, z0, z1, r], n: n || 12, e: !!e }),
  box: (g, p, q, e) => g.out.push({ part: p, t: 'b', q, e: !!e })
};
const add2 = (a, d, s) => [a[0] + d[0] * s, a[1] + d[1] * s];
Object.assign(GEN, {
  toilet_1pc: g => {   // FOTARI 1330: 650 deep × 360 wide × 740, one-piece (bowl + skirted body + tank in one), seat +0,41
    const { E, C, F, W, D, H, o } = g, P = W5.P(g), sh = o.seat_h || 0.41, tD = 0.2, c = W / 2;
    const bv = tD + (D - tD) / 2 - 0.005, rv = (D - tD) / 2 + 0.005;
    P('ceramic', W5.rr(F, 0.05, W - 0.05, 0.0, tD + 0.09, 0.06), [], 0, sh - 0.03, true);      // body into the tank
    E('ceramic', c, bv - 0.035, W * 0.30, rv * 0.70, 0, 0.1, 20);                            // foot
    E('ceramic', c, bv - 0.025, W * 0.36, rv * 0.79, 0.1, 0.18, 22);
    E('ceramic', c, bv - 0.012, W * 0.43, rv * 0.89, 0.18, 0.27, 24);
    E('ceramic', c, bv, W * 0.485, rv * 0.98, 0.27, sh - 0.032, 26, true);                   // bowl
    P('seat_wc', W5.el(F, c, bv, W * 0.49, rv * 0.985, 24), [W5.el(F, c, bv + 0.01, W * 0.3, rv * 0.6, 20)], sh - 0.032, sh - 0.012, true);
    E('seat_wc', c, bv + 0.008, W * 0.47, rv * 0.95, sh - 0.012, sh + 0.008, 24, true);      // closed lid
    P('ceramic', W5.rr(F, 0.008, W - 0.008, 0.0, tD, 0.05), [], sh - 0.03, H - 0.026, true);  // tank
    P('ceramic', W5.rr(F, 0.0, W, 0.0, tD + 0.012, 0.055), [], H - 0.026, H, true);           // tank lid
    C('inox', c, tD / 2 + 0.005, H, H + 0.007, 0.024, 14);                                   // dual flush button
  },
  vessel_basin: g => {  // H871 490 × 370 × 140, rounded rectangle, deck for the mixer at the back
    const { F, W, D, H } = g, P = W5.P(g), r = 0.07;
    P('ceramic', W5.rr(F, 0.012, W - 0.012, 0.012, D - 0.012, r - 0.012), [], 0, 0.035, true);
    P('ceramic', W5.rr(F, 0, W, 0, D, r), [W5.rr(F, 0.016, W - 0.016, 0.085, D - 0.016, r - 0.03)], 0.035, H, true);
    const [x, y] = F.map(W / 2, (0.085 + D) / 2);
    W5.cyl(g, 'inox', x, y, F.z0 + 0.035, F.z0 + 0.038, 0.022, 14);
  },
  basin_mixer: g => {   // tall deck-mounted mixer on the basin rim, spout towards the bowl
    const { o, F, H } = g, bb = g.M.bb, T = W5.T(g), s = o.spout || [0, 1], R = o.reach || 0.12;
    const x = (bb.x0 + bb.x1) / 2, y = (bb.y0 + bb.y1) / 2, z = F.z0;
    W5.cyl(g, 'inox', x, y, z, z + 0.012, 0.027, 14, true);
    W5.cyl(g, 'inox', x, y, z + 0.012, z + H - 0.03, 0.016, 12, true);
    W5.cyl(g, 'inox', x, y, z + H - 0.03, z + H - 0.018, 0.019, 12);
    T('inox', [x, y, z + H - 0.05], [x + s[0] * R, y + s[1] * R, z + H - 0.055], 0.011);
    T('inox', [x + s[0] * R, y + s[1] * R, z + H - 0.055], [x + s[0] * R, y + s[1] * R, z + H - 0.08], 0.011);
    T('inox', [x, y, z + H - 0.018], [x - s[0] * 0.075, y - s[1] * 0.075, z + H + 0.012], 0.006);   // lever
  },
  stone_counter: g => {  // BĐ-019T 700 × 440 × 150: 30 slab + 150 apron, wall-hung (hidden brackets), open below
    const { B, o, F, W, D, H } = g, P = W5.P(g), T = W5.T(g), L = W5.L(g);
    P('stone', W5.rr(F, 0, W, 0, D, 0.006, 2), [], H - 0.03, H, true);
    B('stone', 0, W, D - 0.025, D, 0, H - 0.03, true);
    B('stone', 0, 0.025, 0, D - 0.025, 0, H - 0.03, false); B('stone', W - 0.025, W, 0, D - 0.025, 0, H - 0.03, false);
    const bc = o.basin_c ? F.inv(o.basin_c[0], o.basin_c[1]) : [W / 2, D / 2];
    const bu = bc[0], bvv = bc[1], zt = 0.18;                    // bottle trap at floor + 0,45 (counter bottom = floor + 0,63)
    T('inox', L(bu, bvv, H - 0.03), L(bu, bvv, -zt + 0.02), 0.016);
    W5.cyl(g, 'inox', ...F.map(bu, bvv), F.z0 - zt - 0.15, F.z0 - zt + 0.02, 0.033, 14, true);
    if (o.trap === 'floor') T('inox', L(bu, bvv, -zt - 0.15), L(bu, bvv, -0.63), 0.016);
    else if (o.trap === 'box' && o.box_z != null) {   // WC E: outlet back to the wall, then down into the 100×100 skirting box
      const bv = o.box_v || 0.04, zb = o.box_z - F.z0;
      T('inox', L(bu, bvv, -zt - 0.1), L(bu, bv, -zt - 0.1), 0.016); T('inox', L(bu, bv, -zt - 0.1), L(bu, bv, zb), 0.016);
    } else { T('inox', L(bu, bvv, -zt - 0.1), L(bu, 0.0, -zt - 0.1), 0.016); g.Dk('inox', bu, 0, -zt - 0.1, 0.03, 0.01, 14); }
    for (const v of o.valves || []) {   // angle valves +0,55 + flexible hoses up to the slab
      const lv = F.inv(v[0], v[1]), zr = v[2] - F.z0;
      T('inox', L(lv[0], 0, zr), L(lv[0], 0.05, zr), 0.011);
      T('inox', L(lv[0], 0.04, zr), L(lv[0], 0.04, zr + 0.035), 0.006);
      T('inox', L(lv[0], 0.05, zr), L(bu + (lv[0] - bu) * 0.4, Math.min(bvv, 0.12), H - 0.03), 0.005);
    }
  },
  round_mirror: g => {   // GS-12 Ø600, thin black frame, leather strap from a hook
    const { o, F, W, H, Dk } = g, T = W5.T(g), L = W5.L(g), c = W / 2, zc = H / 2, R = Math.min(W, H) / 2;
    Dk('frame_black', c, 0.004, zc, R, 0.02, 44);
    Dk('mirror', c, 0.024, zc, R - 0.012, 0.003, 44);
    const hz = (o.hook_z || F.z0 + H + 0.2) - F.z0;
    Dk('inox', c, 0, hz, 0.009, 0.035, 10); Dk('inox', c, 0.033, hz, 0.014, 0.006, 12);
    const a = 52 * Math.PI / 180;
    for (const s of [-1, 1]) T('strap', L(c, 0.028, hz - 0.004), L(c + s * R * Math.sin(a), 0.028, zc + R * Math.cos(a)), 0.011);
    T('strap', L(c - 0.012, 0.03, hz + 0.012), L(c + 0.012, 0.03, hz + 0.012), 0.009);
  },
  towel_rack2: g => {    // MK22 600 × 200, 2 tiers: shelf of bars on top, front bar with hooks below
    const { W, D, H, Dk } = g, T = W5.T(g), L = W5.L(g);
    for (const u of [0.012, W - 0.012]) {
      Dk('inox', u, 0, H - 0.012, 0.02, 0.012, 12); Dk('inox', u, 0, 0.02, 0.02, 0.012, 12);
      T('inox', L(u, 0.01, H - 0.008), L(u, D, H - 0.008), 0.006);
      T('inox', L(u, 0.01, 0.02), L(u, D - 0.01, 0.02), 0.006);
      T('inox', L(u, D - 0.01, 0.02), L(u, D, H - 0.008), 0.005);
    }
    for (let i = 0; i < 5; i++) { const v = 0.045 + (D - 0.05) * i / 4; T('inox', L(0.012, v, H - 0.004), L(W - 0.012, v, H - 0.004), 0.0045); }
    T('inox', L(0.012, D - 0.01, 0.02), L(W - 0.012, D - 0.01, 0.02), 0.006);
    for (let i = 1; i <= 4; i++) { const u = W * i / 5; T('inox', L(u, D - 0.01, 0.02), L(u, D + 0.005, -0.02), 0.004); }
  },
  shower_column: g => {  // F-1026 inox 304: wall mixer (2 eccentric legs @150), column, wall stay, top arm, round Ø220 head, hand shower + hose
    const { o } = g, T = W5.T(g), s = o.sc, n = o.n || [1, 0], t = [-n[1], n[0]];
    if (!s) return;
    const m = s.mixer, zm = m[2], tp = s.top, hd = s.head;
    for (const q of [s.hot, s.cold]) T('inox', [q[0], q[1], zm], [q[0] + n[0] * 0.075, q[1] + n[1] * 0.075, zm], 0.011);
    T('inox', [m[0] - t[0] * 0.11, m[1] - t[1] * 0.11, zm], [m[0] + t[0] * 0.11, m[1] + t[1] * 0.11, zm], 0.024);
    for (const sg of [-1, 1]) T('inox', [m[0] + sg * t[0] * 0.11, m[1] + sg * t[1] * 0.11, zm], [m[0] + sg * t[0] * 0.135, m[1] + sg * t[1] * 0.135, zm], 0.02);
    T('inox', [m[0] + t[0] * 0.135, m[1] + t[1] * 0.135, zm + 0.01], [m[0] + t[0] * 0.135 + n[0] * 0.07, m[1] + t[1] * 0.135 + n[1] * 0.07, zm + 0.03], 0.005);
    T('inox', [tp[0], tp[1], zm + 0.02], [tp[0], tp[1], tp[2]], 0.0115);                    // column
    const wx = tp[0] - n[0] * 0.07, wy = tp[1] - n[1] * 0.07;
    T('inox', [wx, wy, tp[2] - 0.32], [tp[0], tp[1], tp[2] - 0.32], 0.007);                  // wall stay
    W5.cyl(g, 'inox', wx, wy, tp[2] - 0.35, tp[2] - 0.29, 0.02, 12);
    T('inox', [tp[0], tp[1], tp[2]], [hd[0], hd[1], tp[2] - 0.01], 0.009);                   // top arm
    T('inox', [hd[0], hd[1], tp[2] - 0.01], [hd[0], hd[1], hd[2] + 0.014], 0.008);
    W5.cyl(g, 'inox', hd[0], hd[1], hd[2], hd[2] + 0.014, 0.11, 28, true);                    // rain head Ø220
    const hz = zm + 0.5, hx = tp[0] + n[0] * 0.02, hy = tp[1] + n[1] * 0.02;                 // hand shower on its holder
    W5.cyl(g, 'inox', tp[0], tp[1], hz - 0.02, hz + 0.02, 0.019, 10);
    const a0 = [hx + n[0] * 0.03, hy + n[1] * 0.03, hz - 0.02], a1 = [hx + n[0] * 0.08, hy + n[1] * 0.08, hz + 0.19];
    T('inox', a0, a1, 0.013);
    T('inox', a1, [a1[0] + n[0] * 0.015, a1[1] + n[1] * 0.015, a1[2] + 0.03], 0.034);
    const h1 = [m[0] + n[0] * 0.03, m[1] + n[1] * 0.03, zm - 0.03], h2 = [m[0] + n[0] * 0.14, m[1] + n[1] * 0.14, zm - 0.38];
    T('inox', h1, h2, 0.006); T('inox', h2, [a0[0], a0[1], a0[2] - 0.01], 0.006);           // hose
  },
  bidet_spray: g => {    // Van T-01 at +0,20 + VX-20 spray gun on its holder, hose drooping
    const { o } = g, T = W5.T(g), v = o.valve, h = o.holder, nv = o.nv || [1, 0], nh = o.nh || nv;
    if (!v || !h) return;
    const ve = [v[0] + nv[0] * 0.045, v[1] + nv[1] * 0.045, v[2]];
    T('inox', v, ve, 0.014);
    T('inox', [v[0] + nv[0] * 0.03, v[1] + nv[1] * 0.03, v[2]], [v[0] + nv[0] * 0.03, v[1] + nv[1] * 0.03, v[2] + 0.04], 0.004);
    T('inox', [ve[0], ve[1], v[2]], [ve[0], ve[1], v[2] - 0.035], 0.008);
    T('inox', h, [h[0] + nh[0] * 0.035, h[1] + nh[1] * 0.035, h[2]], 0.008);
    const g0 = [h[0] + nh[0] * 0.05, h[1] + nh[1] * 0.05, h[2] + 0.035], g1 = [h[0] + nh[0] * 0.055, h[1] + nh[1] * 0.055, h[2] - 0.12];
    T('inox', g0, g1, 0.016); W5.cyl(g, 'inox', g0[0], g0[1], g0[2] - 0.01, g0[2] + 0.012, 0.022, 12);
    const mid = [(v[0] + h[0]) / 2 + nv[0] * 0.09, (v[1] + h[1]) / 2 + nv[1] * 0.09, Math.min(v[2], h[2]) - 0.1];
    T('inox', [ve[0], ve[1], v[2] - 0.035], mid, 0.005); T('inox', mid, [g1[0], g1[1], g1[2]], 0.005);
  },
  floor_drain: g => {    // CH 9 square 120 grate with slots
    const { B, W, D, H } = g;
    B('inox', 0, W, 0, D, 0, H, true);
    for (let i = 0; i < 5; i++) { const v = 0.02 + (D - 0.04) * i / 4; B('slot', 0.022, W - 0.022, v - 0.004, v + 0.004, H - 0.0006, H + 0.0006, false); }
  },
  stone_slab: g => g.B('stone', 0, g.W, 0, g.D, 0, g.H, true),
  glass_door_hw: g => {  // 2 glass-to-wall hinges + knob of the 600 shower door (WC G)
    const { o, F, H } = g, T = W5.T(g), [hx, hy] = o.hinge || [0, 0], dir = o.dir || [0, -1], L0 = o.leaf || 0.6;
    for (const zz of [0.25, H - 0.25]) W5.box(g, 'inox', [hx - 0.022, Math.min(hy, hy + dir[1] * 0.075), F.z0 + zz - 0.045, hx + 0.022, Math.max(hy, hy + dir[1] * 0.075), F.z0 + zz + 0.045], true);
    const ky = hy + dir[1] * (L0 - 0.07), kz = F.z0 + 1.0;
    T('inox', [hx - 0.045, ky, kz], [hx + 0.045, ky, kz], 0.008);
    for (const sg of [-1, 1]) W5.cyl(g, 'inox', hx + sg * 0.05, ky, kz - 0.02, kz + 0.02, 0.02, 12);
  }
});
'''

# block 2: Vật liệu mode (placed before "build the whole Vật liệu set")
JS2 = r'''/* ---- WC5: Vật liệu mode – library ids of the new parts, tile / grout / leather materials, tile pieces ---- */
Object.assign(PART_FB, { ceramic: 'su_trang', seat_wc: 'nhua_trang', inox: 'wc5_inox', stone: 'da_van_may_trang', strap: 'wc5_da_day', slot: 'den_mo', frame_black: 'den_mo' });
Object.assign(PART_VI, { ceramic: 'sứ trắng', seat_wc: 'nắp, bệ ngồi', inox: 'inox 304', stone: 'đá', strap: 'dây da', slot: 'khe phễu', frame_black: 'viền gương' });
function wc5Lib(lin) {
  const add = (id, name, short, hex, r, m, cat, tex, ts) => {
    if (!MLIB.has(id)) MLIB.set(id, { id, name, short, hex, lin: lin(hex), r, m, o: 1, tex: tex || null, ts: ts || [1, 1], cat, prov: false });
  };
  add('gach_60415', 'Gạch nền 60415 600×600 – KIS KS60415-Y, porcelain mờ, granito xám nhạt (đề xuất 25/11)', 'Gạch 60415 600×600 granito xám nhạt', '#CBCBC7', 0.6, 0, 'floor', 'tex/tile_60415.jpg', [0.6, 0.6]);
  add('wc5_ron', 'Ron 2 mm xám nhạt (thấy giữa các viên)', 'Ron xám nhạt 2 mm', '#BDBBB5', 0.9, 0, 'floor');
  add('wc5_da_day', 'Dây da nâu treo gương', 'Dây da nâu', '#5A3A28', 0.5, 0, 'sanitary');
  add('wc5_inox', 'Inox 304 xước (sen cây, vòi, máng khăn, phễu, van T)', 'Inox 304 xước', '#C2C7CA', 0.32, 0.25, 'sanitary');
}
function addWcTileM(o) {
  const id = mOK(o.kind === 'bed' ? 'wc5_ron' : o.kind === 'threshold' ? 'granite_xam' : 'gach_60415') || 'gach_wc_san_300';
  const b = vb(o, 'wctile', id);
  if (o.p3) wc5Piece(() => b, null, o);
  for (const q of o.b || []) hexa(b, null, boxK(q));
  if (o.p) prism(b, null, o.p);
  finAdd(o.id, o.kind === 'bed' ? 'Lớp vữa (thấy ở ron)' : o.kind === 'threshold' ? 'Ngạch' : 'Gạch', id);
}
'''

# block 3: views, hash, card, UI (placed before the boot section's parseHash)
JS3 = r'''/* ---- WC5: views #wc-moi / #wc-a … #wc-g, quick buttons, tap card, MEP note ---- */
function wc5SetView(id) {
  const v = ((DATA && DATA.views) || []).find(q => q.id === id); if (!v) return false;
  state.view = '3d'; state.floor = v.show_up_to || 'all';
  const c = v.cut || { mode: 'none' };
  state.cut.mode = c.mode || 'none'; state.cut.flip = !!c.flip;
  if (c.mode === 'long') state.cut.long = c.at; else if (c.mode === 'cross') state.cut.cross = c.at;
  for (const l of v.layers_on || []) state.layers[l] = true;
  state.wcView = v;
  return true;
}
function wc5Hash(h, fm, vm) {
  const m = h.match(/(?:^|-)wc-(moi-t2|moi-t3|moi|a|b|d|e|g)(?=$|-)/); if (!m || !wc5Has()) return;
  state.layers.wc5 = true;
  if (vm && vm[1] !== '3d') {                  // e.g. #mat-bang-wc-moi-t2(-vat-lieu): plan with the layer on
    if (!fm) state.floor = /^(moi-t2|a|b)$/.test(m[1]) ? 'T2' : 'T3';
    return;
  }
  const id = m[1] === 'moi-t2' ? 'wc-moi-t2' : m[1] === 'moi-t3' ? 'wc-moi' : m[1] === 'moi' ? (fm && fm[1] === 't2' ? 'wc-moi-t2' : 'wc-moi') : 'wc-' + m[1];
  if (wc5SetView(id)) auto = false;
}
function wc5Leave() {   // leaving a WC view (floor / view buttons, presets): drop its camera, clip and cut
  const v = state.wcView; if (!v) return;
  state.wcView = null;
  if (v.cut && v.cut.mode !== 'none' && state.cut.mode === v.cut.mode) { state.cut.mode = 'none'; state.cut.flip = false; }
}
function wc5Fit(animate) {
  const v = state.wcView, t = new THREE.Vector3(...V(v.target[0], v.target[1], v.target[2])), p = new THREE.Vector3(...V(v.pos[0], v.pos[1], v.pos[2]));
  const w = p.sub(t).normalize(), d = fitDist(t, w);
  fitUnderSheet = !deskMQ.matches && panel.classList.contains('open');
  tweenTo(t.clone().addScaledVector(w, d), t, animate ? 750 : 0);
}
function wc5Nav() {
  const el = $('#wc5Nav'), hd = $('#wc5Head'); if (!el) return;
  if (!wc5Has()) { el.hidden = true; if (hd) hd.hidden = true; return; }
  const items = [['wc-a', 'WC A'], ['wc-b', 'WC B'], ['wc-d', 'WC D'], ['wc-e', 'WC E'], ['wc-g', 'WC G'], ['wc-moi-t2', 'Tầng 2'], ['wc-moi', 'Tầng 3']];
  for (const [id, txt] of items) {
    if (!(DATA.views || []).some(q => q.id === id)) continue;
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'btn'; b.textContent = txt; b.title = 'Xem ' + txt + ' – bố trí mới 25/11';
    b.addEventListener('click', () => { stopAuto(); auto = false; wc5SetView(id); clearSel(); applyCamera(true); if (!deskMQ.matches) setSheet(false); });
    el.appendChild(b);
  }
}
function wc5Card(o) {
  const c = o.card || {}, rows = (c.rows || []).slice(), notes = (c.notes || []).filter(Boolean);
  if (o.cat === 'wctile') {
    const W = (DATA.meta && DATA.meta.wc5) || {};
    if (o.kind === 'tile') notes.push(...((W.tile_notes || {})[o.wc] || []));
    const R = o.room ? roomByRef.get(o.room) : null;   // the WC room overlay is hidden under the tiles → its card rides on them
    if (R) { rows.unshift(['Phòng', R.name + ' ' + (R.ref || '') + ' · ' + fmtN(R.area, 2) + ' m²', 1]); notes.unshift(...String(R.info || '').split(' | ').slice(1)); }
  }
  return { kind: c.kind, title: c.title || o.name, rows, notes: notes.filter(Boolean) };
}
'''

# block 4 (26/11, owner photo): wall-hung vanity with integrated basin + mirror cabinet – separate entries after JS1 / JS2 so a
# viewer already carrying the 25/11 blocks only gets this one added; it sits AFTER the boot marker so the JS3 entry (JS3 + marker)
# still matches exactly → every 25/11 entry reports "already"
JS_VAN = r"""/* ---- WC5b: 26/11 bộ tủ lavabo treo chậu liền + tủ gương (ảnh chủ nhà) – khối riêng, không sửa khối 25/11 ---- */
Object.assign(KC_PART, { cab_grey: '#D3CCC3', cab_door: '#D8D2CA' });
Object.assign(PART_FB, { cab_grey: 'wc5_tu_xam', cab_door: 'wc5_tu_xam' });
Object.assign(PART_VI, { cab_grey: 'thân tủ', cab_door: 'cánh tủ' });
{ const base = wc5Lib; wc5Lib = lin => {   // + màu tủ cho chế độ Vật liệu
  base(lin);
  if (!MLIB.has('wc5_tu_xam')) MLIB.set('wc5_tu_xam', { id: 'wc5_tu_xam', name: 'Tủ lavabo + tủ gương xám kem mờ (theo ảnh chủ nhà 26/11)', short: 'Tủ xám kem mờ', hex: '#D3CCC3', lin: lin('#D3CCC3'), r: 0.55, m: 0, o: 1, tex: null, ts: [1, 1], cat: 'sanitary', prov: false });
}; }
Object.assign(GEN, {
  vanity_basin: g => {   // thân + 2 cánh xám kem, rãnh tay nắm đen, mặt chậu sứ trắng dày 60 bo tròn góc trước phía tay phải, chậu lõm liền mặt
    const { B, F, W, D, H, o } = g, P = W5.P(g), T = W5.T(g), L = W5.L(g);
    const fw = F.fwd, a0 = F.map(0, 0), a1 = F.map(1, 0), rgt = (a1[0] - a0[0]) * -fw[1] + (a1[1] - a0[1]) * fw[0] > 0;
    const atW = rgt === ((o.hand || 'R') === 'R');   // rounded end at u = W ?
    const tT = 0.06, dF = 0.012, dT = 0.018, R = Math.min(0.14, D * 0.3), vB = D - dF - dT, rb = Math.max(0.03, R - dF - dT);
    const shape = (v1, r, r2) => {   // plan outline: back on the wall, front corner radius r at the rounded end, r2 at the other
      const pts = [F.map(0, 0), F.map(W, 0)];
      const arc = (cu, cv, rr, b0, b1, n) => { for (let i = 0; i <= n; i++) { const a = b0 + (b1 - b0) * i / n; pts.push(F.map(cu + rr * Math.cos(a), cv + rr * Math.sin(a))); } };
      if (atW) { arc(W - r, v1 - r, r, 0, Math.PI / 2, 10); arc(r2, v1 - r2, r2, Math.PI / 2, Math.PI, 3); }
      else { arc(W - r2, v1 - r2, r2, 0, Math.PI / 2, 3); arc(r, v1 - r, r, Math.PI / 2, Math.PI, 10); }
      return pts;
    };
    const zt = H - tT, dep = 0.12, bu = W / 2, bv = D * 0.57, ru = Math.min(0.28, W * 0.35), rv = Math.min(0.165, D * 0.35);
    const bowl = (k, n) => W5.el(F, bu, bv, ru * k, rv * k, n || 36);
    P('cab_grey', shape(vB, rb, 0.006), [], 0, zt - dep, true);                       // cabinet body
    P('cab_grey', shape(vB, rb, 0.006), [bowl(1.06)], zt - dep, zt, false);          // body around the bowl
    P('ceramic', shape(D, R, 0.012), [bowl(1)], zt, H, true);                         // ceramic top, bowl opening
    P('ceramic', bowl(1.06), [bowl(1)], zt - 0.035, zt, false);                       // bowl, stepped inwards
    P('ceramic', bowl(1.06), [bowl(0.8)], zt - 0.07, zt - 0.035, false);
    P('ceramic', bowl(1.06), [bowl(0.56)], zt - 0.1, zt - 0.07, false);
    P('ceramic', bowl(1.06), [], zt - dep, zt - 0.1, false);
    const [cx, cy] = F.map(bu, bv); W5.cyl(g, 'inox', cx, cy, F.z0 + zt - 0.1, F.z0 + zt - 0.097, 0.02, 14);   // drain
    W5.cyl(g, 'slot', ...F.map(bu, D - 0.03), F.z0 + zt - 0.03, F.z0 + zt - 0.022, 0.008, 8);                // overflow
    const s0 = atW ? 0 : rb, s1 = atW ? W - rb : W, sm = (s0 + s1) / 2;
    for (const [u0, u1] of [[s0 + 0.002, sm - 0.0015], [sm + 0.0015, s1 - 0.002]]) B('cab_door', u0, u1, vB, vB + dT, 0.004, zt - 0.03, true);   // 2 doors
    B('slot', s0, s1, vB - 0.02, vB + 0.004, zt - 0.03, zt - 0.002, false);          // handle groove under the top
    if (o.waste_xy && o.waste_z != null) {                                            // waste below the cabinet: to the floor core / skirting box
      const w = F.inv(o.waste_xy[0], o.waste_xy[1]);
      T('inox', L(w[0], w[1], 0.002), L(w[0], w[1], o.waste_z - F.z0), 0.016);
    }
  },
  mirror_cabinet: g => {   // khung xám kem, cửa gương bên trái (≈ 60 %), kệ hở 2 tầng bên phải (như ảnh)
    const { B, F, W, D, H, o } = g;
    const fw = F.fwd, a0 = F.map(0, 0), a1 = F.map(1, 0), rgt = (a1[0] - a0[0]) * -fw[1] + (a1[1] - a0[1]) * fw[0] > 0;
    const atW = rgt === ((o.hand || 'R') === 'R');   // open shelves at u = W ?
    const t = 0.016, mw = W * 0.6;
    const bx = (p, a, b, v0, v1, z0, z1, e) => (atW ? B(p, a, b, v0, v1, z0, z1, e) : B(p, W - b, W - a, v0, v1, z0, z1, e));
    bx('cab_grey', 0, W, 0, 0.01, 0, H, false);                                                   // back panel
    bx('cab_grey', 0, t, 0, D, 0, H, true); bx('cab_grey', W - t, W, 0, D, 0, H, true);          // sides
    bx('cab_grey', t, W - t, 0, D, 0, t, true); bx('cab_grey', t, W - t, 0, D, H - t, H, true);  // bottom, top
    bx('cab_grey', mw, mw + t, 0, D, t, H - t, true);                                             // divider
    bx('cab_door', t + 0.002, mw - 0.002, D - 0.022, D - 0.004, t + 0.002, H - t - 0.002, true); // mirror door
    bx('mirror', t + 0.012, mw - 0.012, D - 0.004, D - 0.001, t + 0.012, H - t - 0.012, false);
    bx('cab_grey', mw + t, W - t, 0.01, D - 0.012, H / 2 - t / 2, H / 2 + t / 2, true);           // shelf
  }
});
"""

# block 5 (26/11, owner photo + "ốp tường + nền nhà vệ sinh + bỏ kính"): terrazzo 30×60 on the WC floors – separate block right
# after JS_VAN (anchor = boot marker + JS_VAN, so the JS3 and JS_VAN entries still find their exact text → "already")
JS_TERR = r"""/* ---- WC5c: 26/11 gạch terrazzo 30×60 sàn + tường WC (ảnh chủ nhà) – khối riêng, không sửa khối 25/11 ---- */
{ const baseM = addWcTileM; addWcTileM = o => {   // Vật liệu: tile pieces with o.vl → that library material (mat/materials.json), else as before
  const id = o.vl ? mOK(o.vl) : null;
  if (!id) return baseM(o);
  const b = vb(o, 'wctile', id);
  if (o.p3) wc5Piece(() => b, null, o);
  for (const q of o.b || []) hexa(b, null, boxK(q));
  if (o.p) prism(b, null, o.p);
  finAdd(o.id, 'Gạch', id);
}; }
{ const baseK = addWcTile; addWcTile = o => {    // Kết cấu: tile pieces in the colour of their scene material (wc_tile_terrazzo)
  const m = o.kind === 'tile' && o.vl && MATS[o.mat];
  if (m && m.c) WC5_KC.tile = m.c;                // also the swatch of the tap card
  baseK(o);
}; }
/* Vật liệu – tường 5 WC ốp terrazzo tới trần: faceBands() lấy phòng ở GIỮA mỗi mặt tường, nên mặt dài chạy qua nhiều phòng
   (tường trục A sau sen WC B, tường chung D|E sau tủ lavabo D, tường E | server, gờ chắn mái + tường trục A của E, G…) mất gạch,
   còn mặt có giữa nằm trong WC thì gạch tràn sang phòng bên (gờ chắn mái PN D). Ở đây: mặt chạm WC được cắt đúng mép phòng WC –
   phần trong WC lấy vật liệu WC, phần ngoài giữ như cũ; mặt đỉnh thấp hơn mức ốp (gờ chắn mái, bệ cửa sổ, hộp ốp) cũng ốp gạch;
   mặt cột BTCT lộ trong WC lấy gạch tường WC. Tường không chạm 5 WC dựng đúng như cũ. */
{ const WCR = new Set(['T2-04', 'T2-08', 'T3-04', 'T3-08', 'T3-11']), baseW = vlWall, baseF = vlFaces, baseP = perimMat;
  let BB = null, COLS = null, CUR = null;
  const nearWc = o => {
    if (!BB) { BB = []; for (const fl of ['T2', 'T3']) for (const r of ROOMS_FL[fl] || []) if (WCR.has(r.ref) && r.poly) {
      const xs = r.poly.map(p => p[0]), ys = r.poly.map(p => p[1]);
      BB.push([fl, Math.min(...xs) - 0.3, Math.min(...ys) - 0.3, Math.max(...xs) + 0.3, Math.max(...ys) + 0.3]);
    } }
    return (o.h || []).some(([a, s0, s1, p0, p1]) => {
      const x0 = a === 0 ? s0 : Math.min(p0, p1), x1 = a === 0 ? s1 : Math.max(p0, p1), y0 = a === 0 ? Math.min(p0, p1) : s0, y1 = a === 0 ? Math.max(p0, p1) : s1;
      return BB.some(b => b[0] === o.fl && x1 >= b[1] && x0 <= b[3] && y1 >= b[2] && y0 <= b[4]);
    });
  };
  const refAt = (o, a, s, p) => { const r = a === 0 ? roomAt(o.fl, s, p) : roomAt(o.fl, p, s); return r ? r.ref : ''; };
  const scan = (o, q) => {   // does a face see a WC room? cut points (±0,1 mm) where the room seen changes into / out of a WC
    const [a, s0, s1, p0, p1] = q, cuts = [];
    let wc = false;
    for (const [p, sg] of [[p0, -1], [p1, 1]]) {
      const pp = p + sg * 0.12, n = Math.max(2, Math.ceil((s1 - s0) / 0.02)), ss = [], ks = [];
      for (let i = 0; i <= n; i++) { ss.push(s0 + (s1 - s0) * i / n); ks.push(refAt(o, a, ss[i], pp)); }
      if (!ks.some(k => WCR.has(k))) continue;
      wc = true;
      for (let i = 1; i <= n; i++) if (ks[i] !== ks[i - 1] && (WCR.has(ks[i]) || WCR.has(ks[i - 1]))) {
        let lo = ss[i - 1], hi = ss[i];
        for (let j = 0; j < 14; j++) { const m = (lo + hi) / 2; if (refAt(o, a, m, pp) === ks[i - 1]) lo = m; else hi = m; }
        cuts.push((lo + hi) / 2);
      }
    }
    cuts.sort((x, y) => x - y);
    return { wc, cuts: cuts.filter((c, i) => c - s0 > 1e-4 && s1 - c > 1e-4 && (!i || c - cuts[i - 1] > 1e-4)) };
  };
  vlWall = o => {
    if (o.mat === 'glass' || !(o.fl === 'T2' || o.fl === 'T3') || !nearWc(o)) return baseW(o);
    const sc = o.h.map(q => scan(o, q));
    if (!sc.some(r => r.wc)) return baseW(o);
    const layer = wallLayer(o);
    o.h.forEach((q, qi) => {
      const [a, s0, s1, p0, p1, zb0, zb1, zt0, zt1] = q, S = [s0, ...sc[qi].cuts, s1], smW = (s0 + s1) / 2;
      const zAt = (s, z0, z1) => s1 === s0 ? z0 : z0 + (z1 - z0) * (s - s0) / (s1 - s0);
      const P3 = (s, p, z) => a === 0 ? V(s, p, z) : V(p, s, z);
      const fb = (s, p, sg) => a === 0 ? faceBands(o, s, p, 0, sg) : faceBands(o, p, s, sg, 0);
      const pick = (sm, p, sg) => { const pp = p + sg * 0.12; return WCR.has(refAt(o, a, sm, pp)) || WCR.has(refAt(o, a, smW, pp)) ? fb(sm, p, sg) : fb(smW, p, sg); };
      const band = (f, z) => (f.bands.find(b => z <= b[0] + 1e-6) || f.bands[f.bands.length - 1])[1];
      for (let k = 0; k < S.length - 1; k++) {
        const sa = S[k], sb = S[k + 1], ba = zAt(sa, zb0, zb1), bb = zAt(sb, zb0, zb1), ta = zAt(sa, zt0, zt1), tb = zAt(sb, zt0, zt1);
        const K = hK([a, sa, sb, p0, p1, ba, bb, ta, tb]), C = [0, 0, 0];
        for (const v of K) { C[0] += v[0] / 8; C[1] += v[1] / 8; C[2] += v[2] / 8; }
        const sm = (sa + sb) / 2, f0 = pick(sm, p0, -1), f1 = pick(sm, p1, 1);
        // ends / top / bottom: the WC side first (a hộp gen buried in a party wall must not take the room behind that wall)
        const inner = WCR.has(refAt(o, a, sm, p1 + 0.12)) ? f1 : WCR.has(refAt(o, a, sm, p0 - 0.12)) ? f0 : f0.side === 'in' ? f0 : f1.side === 'in' ? f1 : f0;
        const side = [[sa, ba], [sb, bb], [sb, tb], [sa, ta]];
        emitBands(o, layer, side, (u, z) => P3(u, p0, z), C, f0, true);
        emitBands(o, layer, side, (u, z) => P3(u, p1, z), C, f1, true);
        if (k === 0) emitBands(o, layer, [[p0, ba], [p1, ba], [p1, ta], [p0, ta]], (u, z) => P3(sa, u, z), C, inner);
        if (k === S.length - 2) emitBands(o, layer, [[p0, bb], [p1, bb], [p1, tb], [p0, tb]], (u, z) => P3(sb, u, z), C, inner);
        quadO(vb(o, layer, band(inner, Math.max(ta, tb))), K[4], K[5], K[6], K[7], C);   // top: tiled when below the tile height
        quadO(vb(o, layer, inner.bands[0][1]), K[0], K[1], K[2], K[3], C);
      }
    });
  };
  vlFaces = (o, layer, ...r) => {   // RC columns: remember the column so perimMat() can tile its faces inside a WC
    CUR = layer === 'rc' && (COLS || (COLS = new Set(DATA.columns || []))).has(o) ? o : null;
    try { return baseF(o, layer, ...r); } finally { CUR = null; }
  };
  perimMat = f => {
    if (CUR && f && (CUR.fl === 'T2' || CUR.fl === 'T3')) {
      // 5 points along the face, 1,5 cm in from its ends and 1 cm in front of it (not only the centre): a column corner only
      // partly inside a WC – cột 1/A in WC B: west face centre y −9,90 is outside, north face centre x 1,80 is on the room
      // edge – is tiled too; 1 cm (not 5) so a face buried in the wall behind the room edge (cột 1*/B, góc WC A) stays as it was
      const tx = -f.ny, ty = f.nx;
      let lo = 0, hi = 0, r = null;
      for (const q of CUR.b || []) for (const [x, y] of [[q[0], q[1]], [q[3], q[1]], [q[3], q[4]], [q[0], q[4]]])
        if (Math.abs((x - f.cx) * f.nx + (y - f.cy) * f.ny) < 0.003) { const t = (x - f.cx) * tx + (y - f.cy) * ty; lo = Math.min(lo, t); hi = Math.max(hi, t); }
      const t0 = Math.min(lo + 0.015, 0), t1 = Math.max(hi - 0.015, 0);
      for (let i = 0; i <= 4 && !(r && WCR.has(r.ref)); i++) {
        const t = t0 + (t1 - t0) * i / 4;
        r = roomAt(CUR.fl, f.cx + tx * t + f.nx * 0.01, f.cy + ty * t + f.ny * 0.01);
      }
      const id = r && WCR.has(r.ref) && mOK(roomMap(r.ref).walls);
      if (id) { finAdd(CUR.id, 'Mặt trong WC', id); return id; }
    }
    return baseP(f);
  };
}
{ const baseI = showInfo; showInfo = (id, sub) => {   // tap card: parts of the 26/11 owner choice (terrazzo pieces, vanity set) carry o.wc5_badge
  baseI(id, sub);
  const rec = OBJ.get(id), o = rec && rec.o, t = o && o.wc5_badge && !info.hidden ? info.querySelector('.i-title .tag') : null;
  if (t && t.textContent === 'ĐỀ XUẤT 25/11') t.textContent = o.wc5_badge;
}; }
"""


JS_KEEP = r"""/* ---- WC5d: 26/11 WC giữ nguyên (view.keep – WC B "WC cũ dùng lại", chủ nhà 26/11) – khối riêng, không sửa khối 25/11 ---- */
{ const keepOf = () => {   // the kept-WC view in charge: the kept view itself, or an overview on the same floor (#wc-moi-t2)
    const wv = state.wcView; if (!wv || state.view !== '3d') return null;
    return wv.keep ? wv : ((DATA && DATA.views) || []).find(v => v.keep && v.wc && !wv.wc && v.show_up_to === wv.show_up_to) || null;
  };
  const baseT = updateTitles; updateTitles = () => {   // a kept WC has no new layout: never caption it "bố trí mới 25/11"
  baseT();
  const wv = state.wcView;
  if (wv && wv.keep && state.view === '3d') {
    $('#vtName').textContent = wv.name + ' · giữ nguyên (WC cũ dùng lại)';
    const sb = $('#vtSub');                          // the title already says it: no second "giữ nguyên" line (phone: 6 lines)
    if (wv.note && sb.textContent.indexOf(' · ' + wv.note) >= 0) sb.textContent = sb.textContent.replace(' · ' + wv.note, ' · chủ nhà 26/11');
  }
};
  const baseN = wc5Nav; wc5Nav = () => {               // quick buttons: tooltips + heading without "bố trí mới 25/11" for a kept WC
  baseN();
  const el = $('#wc5Nav'); if (!el || el.hidden) return;
  const VS = (DATA && DATA.views) || [], kept = VS.filter(v => v.keep && v.wc), OV = { 'Tầng 2': 'wc-moi-t2', 'Tầng 3': 'wc-moi' };
  if (!kept.length) return;
  for (const b of el.querySelectorAll('.btn')) {
    const k = kept.find(v => b.textContent === 'WC ' + v.wc), ov = VS.find(v => v.id === OV[b.textContent]);
    if (k) b.title = 'Xem ' + k.name + ' – giữ nguyên, WC cũ dùng lại (chủ nhà 26/11)';
    else if (ov && kept.some(v => v.show_up_to === ov.show_up_to)) b.title = 'Xem ' + ov.name;
  }
  const hd = $('#wc5Head'); if (hd) hd.textContent = 'WC 25/11 – xem nhanh (WC ' + kept.map(v => v.wc).join(', ') + ' giữ nguyên)';
};
  const baseU = mepUI; mepUI = () => {                 // proposal (24/11) still redraws the kept WC → own caption line while a DX layer is on
  baseU();
  let n = $('#wc5KeepNote');
  if (!n) { const a = $('#wc5MepNote'); if (!a) return; n = document.createElement('span'); n.className = 'warn'; n.id = 'wc5KeepNote'; n.hidden = true; a.after(n); }
  const k = dxOn() ? keepOf() : null, txt = k && k.mep_cap ? k.mep_cap : '';
  if (n.textContent !== txt || n.hidden !== !txt) { n.textContent = txt; n.hidden = !txt; measureCaption(); }
};
  const baseL = renderMepLegend; renderMepLegend = () => {
  baseL();
  const el = $('#mepLeg'), k = dxOn() ? keepOf() : null;
  if (el && !el.hidden && k && k.mep_note) el.insertAdjacentHTML('beforeend', '<li class="mn"><b>' + esc(k.mep_note) + '</b></li>');
}; }
"""


# block 7 (26/11 dropB QA): office WC T2-11 (p2611: terrazzo 30×60, ốp 2,7 m) is not in the WCR set of JS_TERR (whose text is
# live and never changes) → its back wall along grid A (T2-W03 x 0,15–8,00, middle in kitchen B) showed paint. New block after
# JS_KEEP: the same cut-at-room-edge logic for walls touching T2-11 (cuts at the edges of T2-11 AND of the other WCs, so the WC B
# part of T2-W03 is unchanged), RC column faces inside T2-11 tiled like the other WCs, and the room card row "Tường" reads
# mapping.rooms[ref].wall_tile_txt when set (mat_terrazzo_patch.py: D, E, G "ốp tới trần thả …" instead of "…, phía trên sơn").
JS_WALL = r"""/* ---- WC5e: 26/11 WC văn phòng T2-11 ốp 2,7 m cả tường sau (trục A) + thẻ phòng "ốp tới trần" – khối riêng, không sửa khối cũ ---- */
{ const XR = new Set(['T2-11']), WCR = new Set(['T2-04', 'T2-08', 'T3-04', 'T3-08', 'T3-11', 'T2-11']), baseW = vlWall, baseF = vlFaces, baseP = perimMat;
  let BB = null, COLS = null, CUR = null;
  const nearX = o => {     // wall within 0,3 m of an XR room (only those walls are rebuilt here; all others go to the older blocks)
    if (!BB) { BB = []; for (const fl of ['T2', 'T3']) for (const r of ROOMS_FL[fl] || []) if (XR.has(r.ref) && r.poly) {
      const xs = r.poly.map(p => p[0]), ys = r.poly.map(p => p[1]);
      BB.push([fl, Math.min(...xs) - 0.3, Math.min(...ys) - 0.3, Math.max(...xs) + 0.3, Math.max(...ys) + 0.3]);
    } }
    return (o.h || []).some(([a, s0, s1, p0, p1]) => {
      const x0 = a === 0 ? s0 : Math.min(p0, p1), x1 = a === 0 ? s1 : Math.max(p0, p1), y0 = a === 0 ? Math.min(p0, p1) : s0, y1 = a === 0 ? Math.max(p0, p1) : s1;
      return BB.some(b => b[0] === o.fl && x1 >= b[1] && x0 <= b[3] && y1 >= b[2] && y0 <= b[4]);
    });
  };
  const refAt = (o, a, s, p) => { const r = a === 0 ? roomAt(o.fl, s, p) : roomAt(o.fl, p, s); return r ? r.ref : ''; };
  const scan = (o, q) => {   // same as WC5c: cut points where the room seen changes into / out of any WC (incl. T2-11)
    const [a, s0, s1, p0, p1] = q, cuts = [];
    for (const [p, sg] of [[p0, -1], [p1, 1]]) {
      const pp = p + sg * 0.12, n = Math.max(2, Math.ceil((s1 - s0) / 0.02)), ss = [], ks = [];
      for (let i = 0; i <= n; i++) { ss.push(s0 + (s1 - s0) * i / n); ks.push(refAt(o, a, ss[i], pp)); }
      if (!ks.some(k => WCR.has(k))) continue;
      for (let i = 1; i <= n; i++) if (ks[i] !== ks[i - 1] && (WCR.has(ks[i]) || WCR.has(ks[i - 1]))) {
        let lo = ss[i - 1], hi = ss[i];
        for (let j = 0; j < 14; j++) { const m = (lo + hi) / 2; if (refAt(o, a, m, pp) === ks[i - 1]) lo = m; else hi = m; }
        cuts.push((lo + hi) / 2);
      }
    }
    cuts.sort((x, y) => x - y);
    return cuts.filter((c, i) => c - s0 > 1e-4 && s1 - c > 1e-4 && (!i || c - cuts[i - 1] > 1e-4));
  };
  const seesX = (o, q) => {  // does one face of this wall piece see T2-11?
    const [a, s0, s1, p0, p1] = q;
    for (const [p, sg] of [[p0, -1], [p1, 1]]) for (let i = 0; i <= 20; i++) if (XR.has(refAt(o, a, s0 + (s1 - s0) * i / 20, p + sg * 0.12))) return true;
    return false;
  };
  vlWall = o => {
    if (o.mat === 'glass' || o.fl !== 'T2' || !nearX(o) || !o.h.some(q => seesX(o, q))) return baseW(o);
    const sc = o.h.map(q => scan(o, q));
    const layer = wallLayer(o);
    o.h.forEach((q, qi) => {
      const [a, s0, s1, p0, p1, zb0, zb1, zt0, zt1] = q, S = [s0, ...sc[qi], s1], smW = (s0 + s1) / 2;
      const zAt = (s, z0, z1) => s1 === s0 ? z0 : z0 + (z1 - z0) * (s - s0) / (s1 - s0);
      const P3 = (s, p, z) => a === 0 ? V(s, p, z) : V(p, s, z);
      const fb = (s, p, sg) => a === 0 ? faceBands(o, s, p, 0, sg) : faceBands(o, p, s, sg, 0);
      const pick = (sm, p, sg) => { const pp = p + sg * 0.12; return WCR.has(refAt(o, a, sm, pp)) || WCR.has(refAt(o, a, smW, pp)) ? fb(sm, p, sg) : fb(smW, p, sg); };
      const band = (f, z) => (f.bands.find(b => z <= b[0] + 1e-6) || f.bands[f.bands.length - 1])[1];
      for (let k = 0; k < S.length - 1; k++) {
        const sa = S[k], sb = S[k + 1], ba = zAt(sa, zb0, zb1), bb = zAt(sb, zb0, zb1), ta = zAt(sa, zt0, zt1), tb = zAt(sb, zt0, zt1);
        const K = hK([a, sa, sb, p0, p1, ba, bb, ta, tb]), C = [0, 0, 0];
        for (const v of K) { C[0] += v[0] / 8; C[1] += v[1] / 8; C[2] += v[2] / 8; }
        const sm = (sa + sb) / 2, f0 = pick(sm, p0, -1), f1 = pick(sm, p1, 1);
        const inner = WCR.has(refAt(o, a, sm, p1 + 0.12)) ? f1 : WCR.has(refAt(o, a, sm, p0 - 0.12)) ? f0 : f0.side === 'in' ? f0 : f1.side === 'in' ? f1 : f0;
        const side = [[sa, ba], [sb, bb], [sb, tb], [sa, ta]];
        emitBands(o, layer, side, (u, z) => P3(u, p0, z), C, f0, true);
        emitBands(o, layer, side, (u, z) => P3(u, p1, z), C, f1, true);
        if (k === 0) emitBands(o, layer, [[p0, ba], [p1, ba], [p1, ta], [p0, ta]], (u, z) => P3(sa, u, z), C, inner);
        if (k === S.length - 2) emitBands(o, layer, [[p0, bb], [p1, bb], [p1, tb], [p0, tb]], (u, z) => P3(sb, u, z), C, inner);
        quadO(vb(o, layer, band(inner, Math.max(ta, tb))), K[4], K[5], K[6], K[7], C);
        quadO(vb(o, layer, inner.bands[0][1]), K[0], K[1], K[2], K[3], C);
      }
    });
  };
  vlFaces = (o, layer, ...r) => {
    CUR = layer === 'rc' && (COLS || (COLS = new Set(DATA.columns || []))).has(o) ? o : null;
    try { return baseF(o, layer, ...r); } finally { CUR = null; }
  };
  perimMat = f => {        // RC column faces inside T2-11 (cột C1 góc 6,80 / cột góc 8,00): WC wall tile, as WC5c does for the 5 WCs
    if (CUR && f && CUR.fl === 'T2') {
      const tx = -f.ny, ty = f.nx;
      let lo = 0, hi = 0, r = null;
      for (const q of CUR.b || []) for (const [x, y] of [[q[0], q[1]], [q[3], q[1]], [q[3], q[4]], [q[0], q[4]]])
        if (Math.abs((x - f.cx) * f.nx + (y - f.cy) * f.ny) < 0.003) { const t = (x - f.cx) * tx + (y - f.cy) * ty; lo = Math.min(lo, t); hi = Math.max(hi, t); }
      const t0 = Math.min(lo + 0.015, 0), t1 = Math.max(hi - 0.015, 0);
      for (let i = 0; i <= 4 && !(r && XR.has(r.ref)); i++) {
        const t = t0 + (t1 - t0) * i / 4;
        r = roomAt(CUR.fl, f.cx + tx * t + f.nx * 0.01, f.cy + ty * t + f.ny * 0.01);
      }
      const id = r && XR.has(r.ref) && mOK(roomMap(r.ref).walls);
      if (id) { finAdd(CUR.id, 'Mặt trong WC', id); return id; }
    }
    return baseP(f);
  };
}
{ const baseR = finishRows; finishRows = (o, cat, ...r) => {   // room card: "ốp tới trần thả …" where the tile reaches the ceiling (T3: D, E, G)
  const out = baseR(o, cat, ...r);
  const R = out && cat === 'room' && o && o.ref ? roomMap(o.ref) : null;
  if (R && R.wall_tile_txt) for (const row of out.rows) if (row[0] === 'Tường') row[2] = R.wall_tile_txt;
  return out;
}; }
"""


PATCHES = [
    ('css', '/* ---------- loading ---------- */', CSS + '/* ---------- loading ---------- */'),
    ('caption note', '<span class="warn" id="dxNote" hidden>Đề xuất – cần KS M&amp;E kiểm tra</span>',
     '<span class="warn" id="dxNote" hidden>Đề xuất – cần KS M&amp;E kiểm tra</span><span class="warn" id="wc5MepNote" hidden>' + NOTE + '</span>'),
    ('panel nav', '<div class="chips" id="chipsMain"></div>\n',
     '<div class="chips" id="chipsMain"></div>\n        <p class="sub-h" id="wc5Head">WC mới 25/11 – xem nhanh</p>\n        <div class="wc5nav" id="wc5Nav"></div>\n'),
    ('UI_OF', "mep_dh_dx: 'mep_dh_dx' };", "mep_dh_dx: 'mep_dh_dx', wctile: 'wc5' };"),
    ('LAYERS', "  { id: 'flatnames', name: 'Tên căn', sw: 'flat', on: true, main: true },   // labels only (no geometry bucket)\n",
     "  { id: 'flatnames', name: 'Tên căn', sw: 'flat', on: true, main: true },   // labels only (no geometry bucket)\n"
     "  { id: 'wc5', name: 'WC mới 25/11', sw: '#2F9E8F', on: true, main: true, wc5: true },   // FOTARI + gạch 60415   // WC5: đề xuất 25/11\n"),
    ('CAT_VI', "tree: 'Cây xanh', mep: 'Điện nước 2023' };", "tree: 'Cây xanh', mep: 'Điện nước 2023', wctile: 'Sàn WC mới' };"),
    ('bkt key', "  const key = tr ? fl + '|' + layer + '|' + mat + '|t' : fl + '|' + layer;\n  let b = buckets.get(key);\n"
                "  if (!b) { b = { key, fl, layer, tr: tr || 0, mat, pos: [], nor: [], col: [], r: [], n: 0, dyn: layer === 'leaf', mesh: null }; buckets.set(key, b); }",
     "  const key = (tr ? fl + '|' + layer + '|' + mat + '|t' : fl + '|' + layer) + (WC5_TAG ? '|w' + WC5_TAG : '');\n  let b = buckets.get(key);\n"
     "  if (!b) { b = { key, fl, layer, wc: WC5_TAG, tr: tr || 0, mat, pos: [], nor: [], col: [], r: [], n: 0, dyn: layer === 'leaf', mesh: null }; buckets.set(key, b); }"),
    ('ebkt key', "  const key = fl + '|' + layer;\n  let e = ebuckets.get(key);\n  if (!e) { e = { key, fl, layer, seg: [], line: null }; ebuckets.set(key, e); }",
     "  const key = fl + '|' + layer + (WC5_TAG ? '|w' + WC5_TAG : '');\n  let e = ebuckets.get(key);\n  if (!e) { e = { key, fl, layer, wc: WC5_TAG, seg: [], line: null }; ebuckets.set(key, e); }"),
    ('capBkt key', "  const key = 'cap|' + F + '|' + fl + '|' + layer;\n  let b = buckets.get(key);\n  if (!b) { b = { key, fl, layer, capF: F, cap: true,",
     "  const key = 'cap|' + F + '|' + fl + '|' + layer + (WC5_TAG ? '|w' + WC5_TAG : '');\n  let b = buckets.get(key);\n  if (!b) { b = { key, fl, layer, wc: WC5_TAG, capF: F, cap: true,"),
    ('vlBkt key', "  const key = 'M|' + fl + '|' + layer + '|' + (tr ? L.id + '|t' + tr : tex || 'u');",
     "  const key = 'M|' + fl + '|' + layer + '|' + (tr ? L.id + '|t' + tr : tex || 'u') + (WC5_TAG ? '|w' + WC5_TAG : '');"),
    ('vlBkt wc', "b = { key, fl, layer, M: true,", "b = { key, fl, layer, wc: WC5_TAG, M: true,"),
    ('vb tag', "function vb(o, layer, id, tr, sub) {", "function vb(o, layer, id, tr, sub) { WC5_TAG = wc5Tag(o);"),
    ('reg tag', "  const reg = (o, cat) => OBJ.set(o.id, { o, cat });", "  const reg = (o, cat) => { WC5_TAG = wc5Tag(o); OBJ.set(o.id, { o, cat }); };"),
    ('build tiles', "  for (const o of S.equipment || []) { reg(o, 'equipment');",
     "  for (const o of S.wc_tiles || []) { reg(o, 'wctile'); addWcTile(o); }   // WC5\n  for (const o of S.equipment || []) { reg(o, 'equipment');"),
    ('build end', "  for (const b of buckets.values()) if (b.layer === 'tree') b.cat = 'tree';\n",
     "  WC5_TAG = ''; LEAF_WC5 = !!state.layers.wc5;   // WC5\n  for (const b of buckets.values()) if (b.layer === 'tree') b.cat = 'tree';\n"),
    ('VL tiles', "  for (const o of S.furniture || []) addFurnM(o);\n",
     "  for (const o of S.furniture || []) addFurnM(o);\n  for (const o of S.wc_tiles || []) addWcTileM(o);   // WC5\n"),
    ('VL end', "  NO_CAPS = false;\n  finalizeVL();", "  NO_CAPS = false; WC5_TAG = '';\n  finalizeVL();"),
    ('VL lib', "  for (const [id, [hex, r, o]] of Object.entries(PSEUDO))",
     "  wc5Lib(lin);   // WC5: gạch 60415, ron, dây da\n  for (const [id, [hex, r, o]] of Object.entries(PSEUDO))"),
    ('leaf', "function addLeaf(o, t) {\n", "function addLeaf(o, t) {\n  o = wc5Leaf(o);\n"),
    ('leafM', "function addLeafM(o, t) {\n", "function addLeafM(o, t) {\n  o = wc5Leaf(o);\n"),
    ('pickBack', "function pickBack(M, bb, peers) {\n", "function pickBack(M, bb, peers) {\n  if (M.o.back) return M.o.back;   // WC5: explicit back side\n"),
    ('emit tube', "  else if (P.t === 'disk') diskF(typeof b === 'function' ? b('side') : b, P);\n",
     "  else if (P.t === 'disk') diskF(typeof b === 'function' ? b('side') : b, P);\n  else if (P.t === 'tube') tube(typeof b === 'function' ? b('side') : b, P.s);   // WC5\n"),
    ('JS1', '/* ================= three.js setup ================= */', JS1.lstrip('\n') + '\n/* ================= three.js setup ================= */'),
    ('JS2', '/* ---- build the whole Vật liệu set ---- */', JS2 + '/* ---- build the whole Vật liệu set ---- */'),
    ('JS3', '/* ================= boot ================= */', JS3 + '/* ================= boot ================= */'),
    ('JS_VAN', '/* ================= boot ================= */\n', '/* ================= boot ================= */\n' + JS_VAN),   # 26/11 – after the marker: JS3 + marker stays intact
    ('JS_TERR', '/* ================= boot ================= */\n' + JS_VAN, '/* ================= boot ================= */\n' + JS_VAN + JS_TERR),   # 26/11 terrazzo – after JS_VAN
    ('JS_KEEP', '/* ================= boot ================= */\n' + JS_VAN + JS_TERR,
     '/* ================= boot ================= */\n' + JS_VAN + JS_TERR + JS_KEEP),   # 26/11 R4 WC B giữ nguyên – after JS_TERR
    ('JS_WALL', '/* ================= boot ================= */\n' + JS_VAN + JS_TERR + JS_KEEP,
     '/* ================= boot ================= */\n' + JS_VAN + JS_TERR + JS_KEEP + JS_WALL),   # 26/11 dropB QA: WC văn phòng T2-11 tường sau + thẻ "ốp tới trần"
    ('refresh sync', "function refresh() {\n", "function refresh() {\n  wc5Sync();\n"),
    ('refresh vis', "    let vis = g !== 'hide' && layerOn(b.layer);", "    let vis = g !== 'hide' && layerOn(b.layer) && wc5Vis(b);"),
    ('refresh edges', "    e.line.visible = g !== 'hide' && layerOn(e.layer);", "    e.line.visible = g !== 'hide' && layerOn(e.layer) && wc5Vis(e);"),
    ('edge opacity', "e.layer === 'site' ? 0.18 : 0.3)", "e.layer === 'site' ? 0.18 : e.layer === 'wctile' ? 0.55 : 0.3)"),
    ('clip', "  renderer.clippingPlanes = planes;",
     "  if (state.wcView && state.view === '3d' && state.wcView.clip_z) planes.push(new THREE.Plane(new THREE.Vector3(0, -1, 0), state.wcView.clip_z));   // WC5\n"
     "  if (state.wcView && state.view === '3d' && state.wcView.wc && state.wcView.bb) planes.push(new THREE.Plane(new THREE.Vector3(0, 1, 0), -(state.wcView.bb[2] - 0.4)));   // WC5: hide the floor below\n"
     "  renderer.clippingPlanes = planes;"),
    ('titles', "  $('#vtName').textContent = name; $('#vtSub').textContent = sub;",
     "  if (state.wcView && v === '3d') {   // WC5\n"
     "    const wv = state.wcView, nw = !!state.layers.wc5;\n"
     "    name = wv.name + (nw ? ' · bố trí mới 25/11' : ' · bố trí cũ (trước 25/11)');\n"
     "    sub = (wv.cut && wv.cut.mode !== 'none' ? (wv.cut_txt || 'bỏ tường phía cửa') + ', ' : '') + 'ẩn phần trên ' + fmtLv(wv.clip_z) + ' để nhìn vào trong';\n"
     "    if (nw && wv.note) sub += ' · ' + wv.note;\n"
     "  }\n"
     "  $('#vtName').textContent = name; $('#vtSub').textContent = sub;"),
    ('regionFor', "function regionFor(fl) {\n", "function regionFor(fl) {\n  if (state.wcView && state.wcView.bb) return state.wcView.bb;   // WC5\n"),
    ('fit3D', "function fit3D(animate) {\n", "function fit3D(animate) {\n  if (state.wcView) { wc5Fit(animate); return; }   // WC5\n"),
    ('setFloor', "function setFloor(fl, opts) {\n", "function setFloor(fl, opts) {\n  wc5Leave();\n"),
    ('setView', "function setView(v) {\n", "function setView(v) {\n  wc5Leave();\n"),
    ('pStruct', "    for (const l of LAYERS) state.layers[l.id] = ['steel', 'rc', 'slab', 'grid'].includes(l.id);",
     "    for (const l of LAYERS) state.layers[l.id] = ['steel', 'rc', 'slab', 'grid'].includes(l.id);\n    wc5Leave();"),
    ('pReset', "    for (const l of LAYERS) state.layers[l.id] = l.on;", "    for (const l of LAYERS) state.layers[l.id] = l.on;\n    wc5Leave();"),
    ('chips skip', "if (l.mep && !(l.dx ? hasDx : hasMep)) continue;", "if (l.mep && !(l.dx ? hasDx : hasMep)) continue; if (l.wc5 && !wc5Has()) continue;"),
    ('chips nav', "  if (!hasMep && !hasDx) {", "  wc5Nav();   // WC5\n  if (!hasMep && !hasDx) {"),
    ('chip clear', "if (selKey && !state.layers[UI_OF[selKey.layer]]) clearSel();", "if (selKey && (!state.layers[UI_OF[selKey.layer]] || l.wc5)) clearSel();"),
    ('mepUI', "['#dxNote', dxOn()]]", "['#dxNote', dxOn()], ['#wc5MepNote', mepOn() && !!state.layers.wc5 && wc5Has()]]"),
    ('mep legend', "  if (dx.length) h += grp(dx) + '<li class=\"mn\">' + esc(DX_NOTE) + '</li>';\n",
     "  if (dx.length) h += grp(dx) + '<li class=\"mn\">' + esc(DX_NOTE) + '</li>';\n"
     "  if (state.layers.wc5 && wc5Has()) h += '<li class=\"mn\"><b>' + esc(WC5_MEP_NOTE) + '</b></li>';   // WC5\n"),
    ('hash', "  if (/vat-lieu/.test(h)) wantVL = true;     // e.g. #vat-lieu, #mat-bang-vat-lieu-t3\n",
     "  if (/vat-lieu/.test(h)) wantVL = true;     // e.g. #vat-lieu, #mat-bang-vat-lieu-t3\n  wc5Hash(h, fm, vm);   // WC5: #wc-moi, #wc-moi-t2, #wc-a … #wc-g (+ #vat-lieu)\n"),
    ('showInfo o', "  const o = rec.o, cat = rec.cat;", "  const o = wc5Info(rec.o), cat = rec.cat;"),
    ('showInfo card', "  if (cat === 'room') {\n    sw = o.col; title = o.name;",
     "  if (o.wc5_new && o.card) {   // WC5: rows + notes prepared by wc5_scene_patch.py\n"
     "    const c = wc5Card(o); kind = c.kind || kind; title = c.title; rows = c.rows; notes = c.notes;\n"
     "    sw = cat === 'wctile' ? (WC5_KC[o.kind] || WC5_KC.tile) : matColor(o.mat, cat === 'wall' ? 'wall' : 'furniture');\n"
     "  } else if (cat === 'room') {\n    sw = o.col; title = o.name;"),
    ('tag', "o.proposal ? '<span class=\"tag\">ĐỀ XUẤT – CHƯA CHỐT</span>'",
     "o.wc5_new && o.card ? '<span class=\"tag\">ĐỀ XUẤT 25/11</span>' : o.proposal ? '<span class=\"tag\">ĐỀ XUẤT – CHƯA CHỐT</span>'"),
    ('env noclip', "    const rt = pm.fromScene(es, 0.02);\n",
     "    const keepClip = renderer.clippingPlanes; renderer.clippingPlanes = [];   // WC5: the env map must not be cut by section / WC clip planes\n"
     "    const rt = pm.fromScene(es, 0.02);\n    renderer.clippingPlanes = keepClip;\n"),
    ('chip titles', "if (l.mep) { updateClip(); updateTitles(); }", "if (l.mep || l.wc5) { updateClip(); updateTitles(); }"),
    ('cap walls', "(S.walls || []).length + ' tường, '", "(S.walls || []).filter(o => !o.wc5_old).length + ' tường, '"),
    ('cap furn', "(S.furniture || []).length + ' đồ nội thất'", "(S.furniture || []).filter(o => !o.wc5_old).length + ' đồ nội thất'"),
]


def apply(src):
    out, log = src, []
    for name, anchor, repl in PATCHES:
        if repl in out:
            log.append((name, 'already'))
            continue
        n = out.count(anchor)
        if n != 1:
            raise SystemExit('patch "%s": anchor found %d times – viewer version not supported, nothing written' % (name, n))
        out = out.replace(anchor, repl, 1)
        log.append((name, 'applied'))
    if MARK not in out:
        raise SystemExit('marker missing after patch – nothing written')
    return out, log


def main_script(html):
    best, attrs = '', ''
    for m in re.finditer(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', html, re.S):
        if len(m.group(2)) > len(best):
            best, attrs = m.group(2), m.group(1)
    return best, 'type="module"' in attrs


def node_check(html):
    node = shutil.which('node')
    if not node:
        return 'node not found – syntax check skipped'
    js, module = main_script(html)
    with tempfile.NamedTemporaryFile('w', suffix='.mjs' if module else '.js', delete=False, encoding='utf-8') as f:
        f.write(js)
        tmp = f.name
    try:
        r = subprocess.run([node, '--check', tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if r.returncode:
        raise SystemExit('node --check failed:\n' + r.stderr)
    return 'node --check OK (%d chars)' % len(js)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    path = args[0]
    with open(path, encoding='utf-8') as f:
        src = f.read()
    out, log = apply(src)
    for name, st in log:
        print('%-16s %s' % (name, st))
    print(node_check(out))
    if '--check' in sys.argv or out == src:
        print('unchanged' if out == src else 'check only – not written')
        return
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, path)
    print('written', path)


if __name__ == '__main__':
    main()
