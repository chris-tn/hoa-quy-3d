#!/usr/bin/env python3
"""Patch the Hòa Quý 3D viewer (index.html) to show the 2023 MEP layout written by mep_merge.py (scene.json "mep").

Usage:  mep_patch_index.py <index.html> [--check]

Adds, without touching the default view while every MEP layer is off:
  * four layers "Điện 2023" (#D93A2B), "Cấp nước 2023" (#1F6FD1), "Thoát nước 2023" (#8A5A2B), "Điều hòa 2023" (#149C8E),
    off by default, in their own block "Điện nước hiện trạng (2023)" of the layer panel;
  * rendering of scene.mep: "seg" tubes (6-sided prisms), risers "c" (each piece in the bucket of its floor, "cfl"),
    boxes "b"; one merged bucket per floor × system, matcap material → same colours in Kết cấu and Vật liệu;
  * tap card for MEP objects (system, Ø, levels, length, sheet page, "CHƯA CHẮC CHẮN" tag, notes);
  * floor filter / dimming / section cut / selection through the normal bucket machinery;
  * while an MEP layer is on: the note "Điện nước theo hồ sơ 2023 – vị trí cần dò thực tế" in the caption, an MEP legend,
    the plan cut raised to floor +3,45 (ceiling lights, AC units visible) and – option "Nhà mờ khi xem điện nước", on by
    default – every other mesh drawn semi-transparent and not pickable, so pipes in walls / under floors can be seen and tapped;
  * URL hash "#dien-nuoc" (combinable: #mat-bang-dien-nuoc-t1 …) opens with the four MEP layers on and the house see-through.
  * tap tolerance for MEP (thin pipes): when the exact pick misses, the MEP object nearest to the tap on screen within
    10 px (mouse) / 18 px (touch) is selected; in "nhà mờ" furniture writes depth and is drawn last (no dark blocks).

MEP-DX (24/11/2026) – second stage, applied on top of the complete 2023 stage: the PROPOSED layout for the new T2 + T3
(scene.json "mep_dx" ← mep_merge.py from mep/new_*.json) as a SEPARATE block "Điện nước đề xuất (T2–T3)" with four chips,
off by default: "Điện đề xuất" #E0218A, "Cấp nước đề xuất" #00A6D6, "Thoát nước đề xuất" #E8890C, "Điều hòa đề xuất" #2FAE4E.
Same tube rendering, ghost mode ("Nhà mờ"), plan cut, tap tolerance and floor filter as 2023; caption note
"Đề xuất – cần KS M&E kiểm tra"; legend rows; tap card tagged "ĐỀ XUẤT" (Ký hiệu, Mạch, Căn / khu, Nguồn, notes with
"Nối với"); URL hash "#de-xuat-dien-nuoc" (combinable: #mat-bang-de-xuat-t2, #mat-bang-de-xuat-t3, #de-xuat-dien-nuoc-t3 …)
turns the four proposal chips on (+ nhà mờ) – "de-xuat" hashes do NOT turn on the 2023 layers. The 2023 group behaves as before.

Usage:  mep_patch_index.py <index.html> [--check] [--only-2023]
  --only-2023  apply the 2023 stage only (byte-identical to the viewer before MEP-DX existed)

Idempotent: every patch is an exact-text replacement; a patch whose result is already present is skipped, a patch whose
anchor is missing (or not unique) aborts without writing. The dx stage extends some texts written by the 2023 stage, so a
file that already carries the dx block (marker "/* ---- MEP-DX:") counts as having the whole 2023 stage and only the dx
patches are checked. Re-run from the pre-MEP backup (mep/backup/site_index.before-mep.html) to rebuild.
Written via .tmp + os.replace. --check only reports.
After patching, the main inline <script> is syntax-checked with `node --check` when node is available.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

MEP_JS = r'''
/* ---- MEP-2023: điện nước hiện trạng (scene.mep ← mep/mep_merge.py, hồ sơ thi công 20/5/2023) ----
   Pipes / cable routes = 6-sided tubes between two points ("seg"), risers = cylinders ("c", each piece in the bucket of its
   floor "cfl"), point symbols and tanks = boxes / discs. One merged bucket per floor × system (layer mep_<sys>), drawn with a
   matcap material: no dependence on the scene lights, so the colours are the same in Kết cấu and Vật liệu. Floor filter,
   dimming, section cut, tap card and selection use the same bucket machinery as every other object. */
const MEP_LAYERS = ['mep_dien', 'mep_cap', 'mep_thoat', 'mep_dh'];
const MEP_SYS = { dien: 'Điện 2023', cap: 'Cấp nước 2023', thoat: 'Thoát nước 2023', dh: 'Điều hòa 2023' };
const MEP_COL = { mep_dien: '#D93A2B', mep_dien_ong: '#E58A7F', mep_cap: '#1F6FD1', mep_cap_nong: '#6A4BC8', mep_cap_bom: '#58A6EE', mep_cap_be: '#8DB8EC',
  mep_thoat: '#8A5A2B', mep_thoat_mua: '#C08A4E', mep_thoat_th: '#D6B283', mep_thoat_be: '#A9784A', mep_thoat_gen: '#C9B79C',
  mep_dh: '#149C8E', mep_dh_ngung: '#62C3B7', mep_dh_day: '#0E6B62', mep_dh_gia: '#6F8F8B' };
const MEP_LEG = {   // [material, legend text, 1 = drawn as a line]
  dien: [['mep_dien', 'Đèn, ổ cắm, công tắc, tủ điện, tuyến dây', 0], ['mep_dien_ong', 'Ống thoát khí quạt hút, máy hút mùi', 1]],
  cap: [['mep_cap', 'Nước lạnh – ống và điểm dùng nước', 1], ['mep_cap_nong', 'Nước nóng D25', 1], ['mep_cap_bom', 'Ống bơm lên bồn, ống hút bơm', 1],
    ['mep_cap_be', 'Bể nước ngầm, bồn nước mái (mờ)', 0]],
  thoat: [['mep_thoat', 'Thoát phân, thoát rửa, ống chính', 1], ['mep_thoat_mua', 'Thoát nước mưa, phễu thu', 1], ['mep_thoat_th', 'Ống thông hơi', 1],
    ['mep_thoat_be', 'Hầm tự hoại, hố ga, mương (mờ)', 0], ['mep_thoat_gen', 'Hộp gen kỹ thuật (mờ)', 0]],
  dh: [['mep_dh', 'Dàn lạnh, cục nóng, ống ga', 0], ['mep_dh_ngung', 'Ống nước ngưng', 1], ['mep_dh_day', 'Dây nguồn điều hòa', 1], ['mep_dh_gia', 'Bệ đỡ cục nóng', 0]]
};
const MEP_CUT_H = 3.45;          // plan view with MEP on: cut just under the ceiling (lights, AC units, ceiling runs)
const MEP_GHOST = { rooms: 0.2, steel: 0.3, furn: 0.1, tree: 0.06, site: 0.12, cap: 0.45 };   // "nhà mờ" opacity per layer, default 0.14
const mepCol = mat => MEP_COL[mat] || (MATS[mat] && MATS[mat].c) || '#D93A2B';
function mepOn() { return MEP_LAYERS.some(l => state.layers[l]); }
function mepXray() { return !!state.mepX && mepOn(); }
function planCutH() { return mepOn() ? MEP_CUT_H : CUT_H; }
function tube(b, s) {
  const [x0, y0, z0, x1, y1, z1, r] = s, d = [x1 - x0, y1 - y0, z1 - z0], L = Math.hypot(d[0], d[1], d[2]);
  if (!(L > 1e-6) || !(r > 0)) return;
  const k = [d[0] / L, d[1] / L, d[2] / L], ex = r * 0.9;                     // overlap: polyline joints close
  const A = [x0 - k[0] * ex, y0 - k[1] * ex, z0 - k[2] * ex], B = [x1 + k[0] * ex, y1 + k[1] * ex, z1 + k[2] * ex];
  const u = nrm3(Math.abs(k[2]) > 0.9 ? cross3(k, [1, 0, 0]) : cross3(k, [0, 0, 1])), w = cross3(k, u);
  const P = [], Q = [], n = 6;
  for (let i = 0; i < n; i++) {
    const t = i / n * Math.PI * 2, c = Math.cos(t) * r, sn = Math.sin(t) * r;
    const q = [u[0] * c + w[0] * sn, u[1] * c + w[1] * sn, u[2] * c + w[2] * sn];
    P.push(V(A[0] + q[0], A[1] + q[1], A[2] + q[2])); Q.push(V(B[0] + q[0], B[1] + q[1], B[2] + q[2]));
  }
  const C = V((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, (A[2] + B[2]) / 2), ca = V(A[0], A[1], A[2]), cb = V(B[0], B[1], B[2]);
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    quadO(b, P[i], P[j], Q[j], Q[i], C); triO(b, ca, P[j], P[i], C); triO(b, cb, Q[i], Q[j], C);
  }
}
function addMep(o) {
  const layer = 'mep_' + o.sys, tr = (MATS[o.mat] && MATS[o.mat].o) || 0;
  const get = fl => { const b = bkt(fl, layer, tr, o.mat); b.cat = 'mep'; b.mep = true; setCol(mepCol(o.mat)); begin(b, o.id); return b; };
  const b = get(o.fl);
  for (const s of o.seg || []) tube(b, s);
  for (const q of o.b || []) hexa(b, null, boxK(q));
  (o.c || []).forEach((q, i) => { const f = o.cfl && o.cfl[i]; cyl(f && f !== o.fl ? get(f) : b, null, q, q[4] < 0.08 ? 8 : 16); });
}
let MEP_MC = null;
function mepMat(b) {
  if (!MEP_MC) {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), gr = g.createRadialGradient(25, 21, 2, 32, 32, 33);
    gr.addColorStop(0, '#ffffff'); gr.addColorStop(0.55, '#ebebeb'); gr.addColorStop(1, '#8f8f8f');
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    MEP_MC = new THREE.CanvasTexture(c);
  }
  const m = b.tr
    ? new THREE.MeshMatcapMaterial({ matcap: MEP_MC, color: mepCol(b.mat), transparent: true, opacity: b.tr, depthWrite: false, side: THREE.DoubleSide })
    : new THREE.MeshMatcapMaterial({ matcap: MEP_MC, vertexColors: true, side: THREE.DoubleSide });
  return patch(m, b.tr ? 0 : 1);
}
/* "nhà mờ": every non-MEP mesh semi-transparent + not pickable while an MEP layer is on (option optMepX) */
function mepGhostOff(b, m) {
  const g0 = m.userData.g0; if (!g0) return;
  m.transparent = g0.t; m.depthWrite = g0.dw; m.opacity = g0.op; m.userData.u.uCutOn.value = g0.cut; b.mesh.renderOrder = g0.ro;
  m.needsUpdate = true; delete m.userData.g0; b.xg = false;
}
function mepGhostOn(b, m) {
  if (!m.userData.g0) m.userData.g0 = { t: m.transparent, dw: m.depthWrite, op: m.opacity, cut: m.userData.u.uCutOn.value, ro: b.mesh.renderOrder };
  // furniture: wardrobes with doors, hangers, slats… stack dozens of faces – at 10 % each they added up to opaque dark blocks.
  // Furniture writes depth and is drawn after every other transparent mesh, so only its front-most faces are blended.
  const dw = b.layer === 'furn';
  if (!m.transparent || m.depthWrite !== dw) { m.transparent = true; m.depthWrite = dw; m.needsUpdate = true; }
  if (dw) b.mesh.renderOrder = 7;
  const k = b.cap ? MEP_GHOST.cap : MEP_GHOST[b.layer] != null ? MEP_GHOST[b.layer] : 0.14;
  m.opacity = Math.min(m.opacity, k); m.userData.u.uCutOn.value = 0; b.xg = true;
}
/* tap tolerance: pipes are 1–3 px wide at the fitted zoom (under 1 px on a phone). When the exact ray hits nothing, take the
   visible MEP triangle nearest to the tap on screen, within 10 px (mouse) / 18 px (touch); nearer to the camera wins a tie. */
const _mv = new THREE.Vector3(), _mm = new THREE.Matrix4(), _mx = [0, 0, 0], _my = [0, 0, 0];
function segD2(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
  let t = L > 1e-12 ? ((px - ax) * dx + (py - ay) * dy) / L : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}
function triD2(px, py, X, Y) {
  const A = (X[1] - X[0]) * (Y[2] - Y[0]) - (Y[1] - Y[0]) * (X[2] - X[0]);
  if (Math.abs(A) > 1e-6) {
    const s = (X[1] - X[0]) * (py - Y[0]) - (Y[1] - Y[0]) * (px - X[0]), t = (X[2] - X[1]) * (py - Y[1]) - (Y[2] - Y[1]) * (px - X[1]),
      u = (X[0] - X[2]) * (py - Y[2]) - (Y[0] - Y[2]) * (px - X[2]);
    if ((s >= 0 && t >= 0 && u >= 0) || (s <= 0 && t <= 0 && u <= 0)) return 0;
  }
  return Math.min(segD2(px, py, X[0], Y[0], X[1], Y[1]), segD2(px, py, X[1], Y[1], X[2], Y[2]), segD2(px, py, X[2], Y[2], X[0], Y[0]));
}
function mepNear(cx, cy) {
  const rect = canvas.getBoundingClientRect(), W = rect.width, H = rect.height, x = cx - rect.left, y = cy - rect.top;
  const tol = coarseMQ.matches ? 18 : 10;
  _mm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  let best = null, bd = Infinity, bz = Infinity;
  for (const b of allBuckets()) {
    if (!b.mep || !b.mesh || !b.mesh.visible) continue;
    const a = b.mesh.geometry.attributes.position.array;
    for (let f = 0; f < b.n; f++) {
      let z = 0, out = false;
      for (let k = 0; k < 3; k++) {
        const i = f * 9 + k * 3;
        _mv.set(a[i], a[i + 1], a[i + 2]).applyMatrix4(_mm);
        if (!(_mv.z >= -1 && _mv.z <= 1)) { out = true; break; }
        _mx[k] = (_mv.x + 1) / 2 * W; _my[k] = (1 - _mv.y) / 2 * H; z += _mv.z;
      }
      if (out || x < Math.min(_mx[0], _mx[1], _mx[2]) - tol || x > Math.max(_mx[0], _mx[1], _mx[2]) + tol ||
        y < Math.min(_my[0], _my[1], _my[2]) - tol || y > Math.max(_my[0], _my[1], _my[2]) + tol) continue;
      const d = triD2(x, y, _mx, _my);
      if (d > tol || d > bd + 0.5 || (d > bd - 0.5 && z >= bz)) continue;
      const i = f * 9, c = new THREE.Vector3((a[i] + a[i + 3] + a[i + 6]) / 3, (a[i + 1] + a[i + 4] + a[i + 7]) / 3, (a[i + 2] + a[i + 5] + a[i + 8]) / 3);
      if (!clipOK(c)) continue;          // section cut / plan cut
      best = { b, f, c }; bd = d; bz = z;
    }
  }
  const r = best && findRange(best.b, best.f);
  return r ? { b: best.b, r, point: best.c } : null;
}
function mepUI() {
  const n = $('#mepNote'); if (!n) return;
  const hide = !mepOn();
  if (n.hidden !== hide) { n.hidden = hide; measureCaption(); }
}
function mepLen(o) {
  let L = 0;
  for (const s of o.seg || []) L += Math.hypot(s[3] - s[0], s[4] - s[1], s[5] - s[2]);
  if (o.kind === 'riser') for (const q of o.c || []) L += Math.abs(q[3] - q[2]);
  return L;
}
function mepFlTxt(o) {
  if (o.src_fl === 'MONG') return 'Ngầm dưới tầng 1';
  if (o.src_fl === 'MAI' && o.kind !== 'riser') return 'Mái 2023 – nay sàn tầng 3';
  const f = [...new Set(o.cfl || [o.fl])];
  return f.length > 1 ? 'Tầng ' + f[0].slice(1) + '–' + f[f.length - 1].slice(1) : (FLOOR_NAME[f[0]] || '');
}
function renderMepLegend() {
  const el = $('#mepLeg'); if (!el) return;
  const on = MEP_LAYERS.filter(l => state.layers[l]);
  el.hidden = !on.length;
  if (!on.length) { el.innerHTML = ''; return; }
  const cnt = {};
  for (const o of (DATA && DATA.mep) || []) cnt[o.mat] = (cnt[o.mat] || 0) + 1;
  let h = '';
  for (const l of on) {
    const sys = l.slice(4), rows = (MEP_LEG[sys] || []).filter(r => cnt[r[0]]);
    h += '<li class="mg">' + esc(MEP_SYS[sys]) + '</li>' + rows.map(r => '<li><i' + (r[2] ? ' class="ln"' : '') + ' style="background:' + mepCol(r[0]) + '"></i>' + esc(r[1]) + '</li>').join('');
  }
  el.innerHTML = h + '<li class="mn">Hiện trạng theo hồ sơ thi công 20/5/2023 – vị trí phải dò thực tế trước khi khoan, đục. Ổ cắm, đèn, công tắc… vẽ thành khối nhỏ tượng trưng.</li>';
}
'''

MEP_CSS = r'''/* ---------- MEP-2023: điện nước hiện trạng ---------- */
.sub-h.mep-h{display:flex;align-items:center;gap:8px;margin-top:14px;font-weight:600;color:var(--ink)}
.sub-h.mep-h::after{content:"";flex:1;height:0;border-top:1px dashed var(--rule)}
#mepLeg{margin-top:10px;padding-top:10px;border-top:1px dashed var(--rule)}
#mepLeg li.mg{margin-top:6px;font:600 10px var(--ui);letter-spacing:.07em;text-transform:uppercase;color:var(--ink-2)}
#mepLeg li.mg:first-child{margin-top:0}
#mepLeg i.ln{height:5px;border:0;border-radius:3px}
#mepLeg li.mn{display:block;margin-top:4px;font-size:11.5px;line-height:1.45;color:var(--ink-2)}

'''

SHOWINFO_MEP = r'''  } else if (cat === 'mep') {
    sw = mepCol(o.mat); kind = MEP_SYS[o.sys] || kind; title = o.name || ref;
    const z = o.z, L = mepLen(o), q = o.kind === 'box' && o.b && o.b[0];
    if (o.d) rows.push([o.type === 'tuyen_day' ? 'Ống luồn dây' : 'Đường kính', 'Ø' + o.d + ' mm']);
    if (z) rows.push(['Cao độ', Math.abs(z[1] - z[0]) < 0.005 ? fmtLv(z[0]) : fmtLv(z[0]) + ' → ' + fmtLv(z[1])]);
    if (L) rows.push(['Dài', fmtN(L, 2) + ' m']);
    if (q) rows.push(['Kích thước', fmtN(q[3] - q[0], 2) + ' × ' + fmtN(q[4] - q[1], 2) + ' × ' + fmtN(q[5] - q[2], 2) + ' m']);
    rows.push(['Theo bản vẽ', 'HS thi công 20/5/2023 · trang ' + o.page, 1]);
    notes = String(o.info || '').split(' | ').map(s => s.trim()).filter((s, i) => s && i > 0 && !/^Hiện trạng theo hồ sơ/.test(s) && !/^Ø\d/.test(s) && s !== '(chưa chắc chắn)');
'''

# (name, anchor, replacement) – the replacement always contains the anchor's meaning; applied in order
PATCHES = [
    ('css', '/* ---------- loading ---------- */', MEP_CSS + '/* ---------- loading ---------- */'),
    ('caption note', '<span class="gen mono" id="capGen">',
     '<span class="warn" id="mepNote" hidden>Điện nước theo hồ sơ 2023 – vị trí cần dò thực tế</span><span class="gen mono" id="capGen">'),
    ('panel chips', '<div class="chips" id="chipsMore"></div>',
     '<div class="chips" id="chipsMore"></div>\n        <p class="sub-h mep-h" id="mepHead">Điện nước hiện trạng (2023)</p>\n        <div class="chips" id="chipsMep"></div>'),
    ('option', 'id="optShadow"><span class="tr"></span><span>Đổ bóng nắng<small>đẹp hơn nhưng nặng hơn trên điện thoại</small></span></label>',
     'id="optShadow"><span class="tr"></span><span>Đổ bóng nắng<small>đẹp hơn nhưng nặng hơn trên điện thoại</small></span></label>\n'
     '          <label class="sw" id="optMepXRow"><input type="checkbox" role="switch" id="optMepX" checked><span class="tr"></span><span>Nhà mờ khi xem điện nước'
     '<small>khi bật lớp điện nước 2023: tường, sàn, đồ đạc mờ đi để thấy ống, dây bên trong</small></span></label>'),
    ('legend list', '<ul class="flats" id="flats"></ul>', '<ul class="flats" id="flats"></ul>\n        <ul class="legend" id="mepLeg" hidden></ul>'),
    ('UI_OF', "site: 'site', tree: 'site', found: 'found', demo: 'demo' };",
     "site: 'site', tree: 'site', found: 'found', demo: 'demo',\n  mep_dien: 'mep_dien', mep_cap: 'mep_cap', mep_thoat: 'mep_thoat', mep_dh: 'mep_dh' };"),
    ('LAYERS', "  { id: 'demo', name: 'Phần phá dỡ', sw: '#E0554A', on: false }\n];",
     "  { id: 'demo', name: 'Phần phá dỡ', sw: '#E0554A', on: false },\n"
     "  // MEP-2023: điện nước hiện trạng theo hồ sơ thi công 20/5/2023 (scene.mep) – off by default, own block in the panel\n"
     "  { id: 'mep_dien', name: 'Điện 2023', sw: '#D93A2B', on: false, mep: true },\n"
     "  { id: 'mep_cap', name: 'Cấp nước 2023', sw: '#1F6FD1', on: false, mep: true },\n"
     "  { id: 'mep_thoat', name: 'Thoát nước 2023', sw: '#8A5A2B', on: false, mep: true },\n"
     "  { id: 'mep_dh', name: 'Điều hòa 2023', sw: '#149C8E', on: false, mep: true }\n];"),
    ('CAT_VI', "demolition: 'Phá dỡ', tree: 'Cây xanh' };", "demolition: 'Phá dỡ', tree: 'Cây xanh', mep: 'Điện nước 2023' };"),
    ('state', '  roofX: true, panels: false, doors: false, shadow: false,',
     '  roofX: true, panels: false, doors: false, shadow: false, mepX: true,   // mepX: house see-through while an MEP layer is on'),
    ('MEP code', '/* ---- plan-cut caps (poché)', MEP_JS.lstrip('\n') + '\n/* ---- plan-cut caps (poché)'),
    ('makeMat', 'function makeMat(b) {\n', 'function makeMat(b) {\n  if (b.mep) return mepMat(b);\n'),
    ('build', "  for (const o of S.demolition || []) { reg(o, 'demolition'); addGeo(o, 'demolition', 'demo', { edges: false }); }\n",
     "  for (const o of S.demolition || []) { reg(o, 'demolition'); addGeo(o, 'demolition', 'demo', { edges: false }); }\n"
     "  for (const o of S.mep || []) { reg(o, 'mep'); addMep(o); }\n"),
    ('refresh xg', "  const xr = seeThrough(), vl = state.mode === 'vl' && matReady;",
     "  const xr = seeThrough(), vl = state.mode === 'vl' && matReady, xg = mepXray();"),
    ('refresh modes', '    else if (b.M ? !vl : vl) vis = false;',
     '    else if (!b.mep && (b.M ? !vl : vl)) vis = false;   // MEP: the same matcap mesh in both modes'),
    ('refresh restore', '    b.mesh.visible = vis;\n    if (!vis) continue;\n',
     '    b.mesh.visible = vis;\n    if (!vis) continue;\n    if (m.userData.g0 && !(xg && !b.mep)) mepGhostOff(b, m);\n'),
    ('refresh ghost', '      b.ghost = want;\n    }\n  }\n',
     '      b.ghost = want;\n    }\n    if (xg && !b.mep) mepGhostOn(b, m);\n  }\n'),
    ('refresh edges', "e.layer === 'site' ? 0.18 : 0.3) * (vl && !ghost ? VL_EDGE : 1);",
     "e.layer === 'site' ? 0.18 : 0.3) * (vl && !ghost ? VL_EDGE : 1) * (xg ? 0.5 : 1);"),
    ('refresh ui', '  if (vl) renderMatLegend();\n  dirty = true;\n}',
     '  if (vl) renderMatLegend();\n  mepUI();\n  dirty = true;\n}'),
    ('clip', 'planes.push(new THREE.Plane(new THREE.Vector3(0, -1, 0), FLOOR_Z[state.floor] + CUT_H));',
     'planes.push(new THREE.Plane(new THREE.Vector3(0, -1, 0), FLOOR_Z[state.floor] + planCutH()));'),
    ('title', "'▽ ' + lv + ' · mặt cắt ngang ở ' + fmtLv(FLOOR_Z[fl] + CUT_H);",
     "'▽ ' + lv + ' · mặt cắt ngang ở ' + fmtLv(FLOOR_Z[fl] + planCutH()) + (mepOn() ? ' · điện nước: thấy tới trần' : '');"),
    ('pick', '!b.nopick && !b.ghost)', '!b.nopick && !b.ghost && !b.xg)'),
    ('flTxt', "  const flTxt = cat === 'roof' ||", "  const flTxt = cat === 'mep' ? mepFlTxt(o) : cat === 'roof' ||"),
    ('showInfo', "  } else if (cat === 'tree') {\n", SHOWINFO_MEP + "  } else if (cat === 'tree') {\n"),
    ('tag', "h += '<h2 class=\"i-title\">' + esc(vn(title)) + (o.proposal ?",
     "h += '<h2 class=\"i-title\">' + esc(vn(title)) + (cat === 'mep' && o.unc ? '<span class=\"tag\">CHƯA CHẮC CHẮN</span>' : o.proposal ?"),
    ('chips', "    b.addEventListener('click', () => { stopAuto(); state.layers[l.id] = !state.layers[l.id]; if (selKey && !state.layers[UI_OF[selKey.layer]]) clearSel(); refresh(); syncButtons(); renderLegend(); });",
     "    b.addEventListener('click', () => { stopAuto(); state.layers[l.id] = !state.layers[l.id]; if (selKey && !state.layers[UI_OF[selKey.layer]]) clearSel(); if (l.mep) { updateClip(); updateTitles(); } refresh(); syncButtons(); renderLegend(); });"),
    ('chips place', "  for (const l of LAYERS) (l.main ? $('#chipsMain') : $('#chipsMore')).appendChild(mk(l));",
     "  const hasMep = !!(DATA && DATA.mep && DATA.mep.length);\n"
     "  for (const l of LAYERS) { if (l.mep && !hasMep) continue; (l.mep ? $('#chipsMep') : l.main ? $('#chipsMain') : $('#chipsMore')).appendChild(mk(l)); }\n"
     "  if (!hasMep) for (const s of ['#mepHead', '#chipsMep', '#optMepXRow']) { const el = $(s); if (el) el.hidden = true; }"),
    ('legend', "  $('#legendFloor').textContent = fl === 'all' ? 'toàn nhà' : (FLOOR_NAME[fl] || '').toLowerCase();\n}",
     "  $('#legendFloor').textContent = fl === 'all' ? 'toàn nhà' : (FLOOR_NAME[fl] || '').toLowerCase();\n  renderMepLegend();\n}"),
    ('sync', "$('#optShadow').checked = state.shadow;",
     "$('#optShadow').checked = state.shadow; $('#optMepX').checked = state.mepX;"),
    ('bind', "  $('#optShadow').addEventListener('change', e => setShadows(e.target.checked));",
     "  $('#optShadow').addEventListener('change', e => setShadows(e.target.checked));\n"
     "  $('#optMepX').addEventListener('change', e => { state.mepX = e.target.checked; refresh(); });"),
    ('reset', 'state.roofX = true; state.panels = false;', 'state.roofX = true; state.panels = false; state.mepX = true;'),
    ('hash', '  if (/vat-lieu/.test(h)) wantVL = true;     // e.g. #vat-lieu, #mat-bang-vat-lieu-t3\n',
     "  if (/vat-lieu/.test(h)) wantVL = true;     // e.g. #vat-lieu, #mat-bang-vat-lieu-t3\n"
     "  if (/dien-nuoc/.test(h)) { for (const l of MEP_LAYERS) state.layers[l] = true; state.mepX = true; }   // e.g. #dien-nuoc, #mat-bang-dien-nuoc-t1\n"),
    ('pick tolerance', '  return null;\n}\nfunction findRange(b, face) {',
     '  return mepOn() ? mepNear(cx, cy) : null;   // MEP-2023: thin pipes – nearest MEP object within a few px\n}\nfunction findRange(b, face) {'),
]


# =====================================================================================================================
# MEP-DX stage: điện nước ĐỀ XUẤT cho mặt bằng mới T2–T3 (scene.mep_dx). Anchors are texts of the 2023-patched viewer.
# =====================================================================================================================
DX_MARK = '/* ---- MEP-DX:'

DX_JS = r'''/* ---- MEP-DX: điện nước ĐỀ XUẤT cho mặt bằng mới T2–T3 (scene.mep_dx ← mep/mep_merge.py từ mep/new_*.json, 24/11/2026) ----
   Drawn, tapped, ghosted ("nhà mờ") and floor-filtered with the MEP-2023 machinery above (cat 'mep', buckets in layers
   mep_<sys>_dx, sys = dien_dx | cap_dx | thoat_dx | dh_dx); own panel block of four chips (off by default), own caption note,
   legend rows, tap card tag "ĐỀ XUẤT" and URL hash #de-xuat-dien-nuoc (#mat-bang-de-xuat-t2, #mat-bang-de-xuat-t3 …). */
const DX_LAYERS = ['mep_dien_dx', 'mep_cap_dx', 'mep_thoat_dx', 'mep_dh_dx'];
const DX_NOTE = 'Đề xuất 24/11/2026 cho mặt bằng mới T2–T3 – KS M&E phải kiểm tra trước khi thi công; thiết bị, ống ngầm, hầm, bể 2023 phải dò thực tế. Ổ cắm, đèn, lỗ khoan… vẽ thành khối nhỏ tượng trưng.';
Object.assign(MEP_SYS, { dien_dx: 'Điện đề xuất', cap_dx: 'Cấp nước đề xuất', thoat_dx: 'Thoát nước đề xuất', dh_dx: 'Điều hòa đề xuất' });
Object.assign(MEP_COL, { mep_dien_dx: '#E0218A', mep_dien_dx_day: '#F27DBC', mep_dien_dx_pccc: '#9B1260', mep_dien_dx_tu: '#B0186E', mep_dien_dx_ong: '#F6B3D7',
  mep_dien_dx_gen: '#E0218A', mep_cap_dx: '#00A6D6', mep_cap_dx_nong: '#0B6E8E', mep_cap_dx_bom: '#6FD6F2', mep_cap_dx_be: '#7FD3EA',
  mep_thoat_dx: '#E8890C', mep_thoat_dx_mua: '#FFC04D', mep_thoat_dx_th: '#F7D7A6', mep_thoat_dx_lo: '#9A4F00', mep_thoat_dx_gen: '#E8890C', mep_thoat_dx_tran: '#F2B66A',
  mep_dh_dx: '#2FAE4E', mep_dh_dx_ngung: '#8EDC9F', mep_dh_dx_day: '#1D6E33', mep_dh_dx_lo: '#4F8A5B', mep_dh_dx_gia: '#2FAE4E', mep_dh_dx_bo: '#9AA5A0' });
Object.assign(MEP_LEG, {   // [material, legend text, 1 = drawn as a line]
  dien_dx: [['mep_dien_dx', 'Đèn, ổ cắm, công tắc, đầu chờ', 0], ['mep_dien_dx_tu', 'Tủ điện, công tơ, cầu dao', 0], ['mep_dien_dx_pccc', 'PCCC: đèn sự cố, EXIT, đầu báo cháy', 0],
    ['mep_dien_dx_day', 'Tuyến cáp, ống luồn, máng cáp', 1], ['mep_dien_dx_ong', 'Ống gió quạt hút', 1], ['mep_dien_dx_gen', 'Hộp gen điện, tủ rack (mờ)', 0]],
  cap_dx: [['mep_cap_dx', 'Nước lạnh – ống, điểm dùng nước, van, đồng hồ', 1], ['mep_cap_dx_nong', 'Nước nóng', 1],
    ['mep_cap_dx_bom', 'Bơm, ống lên bồn, ống góp, tràn, lỗ xuyên', 1], ['mep_cap_dx_be', 'Bồn mái 1 500 L, cụm đồng hồ (mờ)', 0]],
  thoat_dx: [['mep_thoat_dx', 'Xí, rửa, ống góp, phễu, xi phông', 1], ['mep_thoat_dx_mua', 'Nước mưa – máng, ống đứng, phễu', 1], ['mep_thoat_dx_th', 'Ống thông hơi', 1],
    ['mep_thoat_dx_lo', 'Lõi khoan sàn, cửa thông tắc, cắt bịt ống cũ', 0], ['mep_thoat_dx_gen', 'Hộp gen K1, K2, K3, hố thu (mờ)', 0], ['mep_thoat_dx_tran', 'Trần thả, nắp thăm trần (mờ)', 0]],
  dh_dx: [['mep_dh_dx', 'Dàn lạnh, dàn nóng, ống gas', 0], ['mep_dh_dx_ngung', 'Ống nước ngưng', 1], ['mep_dh_dx_day', 'Dây nguồn dàn nóng, CB, cầu dao', 1],
    ['mep_dh_dx_lo', 'Lỗ xuyên tường, sàn, mái', 0], ['mep_dh_dx_gia', 'Giá đỡ, hộp ống gas (mờ)', 0], ['mep_dh_dx_bo', 'Tháo dỡ máy 2023 (mờ)', 0]]
});
function dxOn() { return DX_LAYERS.some(l => state.layers[l]); }
function dxFlTxt(o) {
  const f = [...new Set(o.cfl || [o.fl])], nm = k => FLOOR_NAME[k] || k;
  return f.length > 1 ? nm(f[0]) + ' → ' + nm(f[f.length - 1]).toLowerCase() : nm(f[0]);
}
/* QA 24/11: the T3 ceiling is the sloped roof (steel +10,80 … +11,20, panels from +11,245), so the MEP plan cut at floor +3,45
   (+10,65) hid every T3 ceiling light, smoke / heat detector and motion sensor of the proposal. With a proposal layer on, the
   T3 plan is cut just under the ridge panels instead (the roof itself is floor MAI, hidden in the T3 plan anyway). */
function dxCutT3() { return (RL().ridge_under || 11.245) + 0.005 - FLOOR_Z.T3; }
'''

DX_CSS = r'''/* ---------- MEP-DX: điện nước đề xuất T2–T3 ---------- */
.sub-h.mep-h.dx-h{margin-top:16px}
.mep-sub{margin:-2px 0 6px;font-size:11.5px;line-height:1.4;color:var(--ink-2)}
'''

LEGEND_2023 = r'''function renderMepLegend() {
  const el = $('#mepLeg'); if (!el) return;
  const on = MEP_LAYERS.filter(l => state.layers[l]);
  el.hidden = !on.length;
  if (!on.length) { el.innerHTML = ''; return; }
  const cnt = {};
  for (const o of (DATA && DATA.mep) || []) cnt[o.mat] = (cnt[o.mat] || 0) + 1;
  let h = '';
  for (const l of on) {
    const sys = l.slice(4), rows = (MEP_LEG[sys] || []).filter(r => cnt[r[0]]);
    h += '<li class="mg">' + esc(MEP_SYS[sys]) + '</li>' + rows.map(r => '<li><i' + (r[2] ? ' class="ln"' : '') + ' style="background:' + mepCol(r[0]) + '"></i>' + esc(r[1]) + '</li>').join('');
  }
  el.innerHTML = h + '<li class="mn">Hiện trạng theo hồ sơ thi công 20/5/2023 – vị trí phải dò thực tế trước khi khoan, đục. Ổ cắm, đèn, công tắc… vẽ thành khối nhỏ tượng trưng.</li>';
}
'''
LEGEND_DX = r'''function renderMepLegend() {   // MEP-2023 + MEP-DX
  const el = $('#mepLeg'); if (!el) return;
  const on = MEP_LAYERS.filter(l => state.layers[l]), dx = DX_LAYERS.filter(l => state.layers[l]);
  el.hidden = !on.length && !dx.length;
  if (el.hidden) { el.innerHTML = ''; return; }
  const cnt = {};
  for (const o of ((DATA && DATA.mep) || []).concat((DATA && DATA.mep_dx) || [])) cnt[o.mat] = (cnt[o.mat] || 0) + 1;
  const grp = ls => ls.map(l => {
    const sys = l.slice(4), rows = (MEP_LEG[sys] || []).filter(r => cnt[r[0]]);
    return '<li class="mg">' + esc(MEP_SYS[sys]) + '</li>' + rows.map(r => '<li><i' + (r[2] ? ' class="ln"' : '') + ' style="background:' + mepCol(r[0]) + '"></i>' + esc(r[1]) + '</li>').join('');
  }).join('');
  let h = '';
  if (on.length) h += grp(on) + '<li class="mn">Hiện trạng theo hồ sơ thi công 20/5/2023 – vị trí phải dò thực tế trước khi khoan, đục. Ổ cắm, đèn, công tắc… vẽ thành khối nhỏ tượng trưng.</li>';
  if (dx.length) h += grp(dx) + '<li class="mn">' + esc(DX_NOTE) + '</li>';
  el.innerHTML = h;
}
'''

CARD_2023 = r'''    rows.push(['Theo bản vẽ', 'HS thi công 20/5/2023 · trang ' + o.page, 1]);
    notes = String(o.info || '').split(' | ').map(s => s.trim()).filter((s, i) => s && i > 0 && !/^Hiện trạng theo hồ sơ/.test(s) && !/^Ø\d/.test(s) && s !== '(chưa chắc chắn)');
'''
CARD_DX = r'''    if (o.dx) {   // MEP-DX: proposal – info = "ĐỀ XUẤT … | label | Ø | Mạch: | Căn / khu: | Nối với: … | note | Nguồn: …"
      if (o.code) rows.push(['Ký hiệu', o.code, 1]);
      if (o.circuit) rows.push(['Mạch', o.circuit, 1]);
      if (o.flat) rows.push(['Căn / khu', o.flat, 1]);
      rows.push(['Nguồn', 'Đề xuất 24/11/2026 · mep/' + (o.src || ''), 1]);
      notes = String(o.info || '').split(' | ').map(s => s.trim()).filter((s, i) => s && i > 1 && !/^Ø\d/.test(s) && !/^(Mạch|Căn \/ khu|Nguồn):/.test(s) && s !== '(chưa chắc chắn)');
    } else {
      rows.push(['Theo bản vẽ', 'HS thi công 20/5/2023 · trang ' + o.page, 1]);
      notes = String(o.info || '').split(' | ').map(s => s.trim()).filter((s, i) => s && i > 0 && !/^Hiện trạng theo hồ sơ/.test(s) && !/^Ø\d/.test(s) && s !== '(chưa chắc chắn)');
    }
'''

PATCHES_DX = [
    ('dx css', '#mepLeg li.mn{display:block;margin-top:4px;font-size:11.5px;line-height:1.45;color:var(--ink-2)}\n',
     '#mepLeg li.mn{display:block;margin-top:4px;font-size:11.5px;line-height:1.45;color:var(--ink-2)}\n' + DX_CSS),
    ('dx caption', '<span class="warn" id="mepNote" hidden>Điện nước theo hồ sơ 2023 – vị trí cần dò thực tế</span>',
     '<span class="warn" id="mepNote" hidden>Điện nước theo hồ sơ 2023 – vị trí cần dò thực tế</span>'
     '<span class="warn" id="dxNote" hidden>Đề xuất – cần KS M&amp;E kiểm tra</span>'),
    ('dx panel', '<div class="chips" id="chipsMep"></div>',
     '<div class="chips" id="chipsMep"></div>\n'
     '        <p class="sub-h mep-h dx-h" id="dxHead">Điện nước đề xuất (T2–T3)</p>\n'
     '        <p class="mep-sub" id="dxSub">Đề xuất 24/11/2026 cho mặt bằng mới – KS M&amp;E phải kiểm tra trước khi thi công</p>\n'
     '        <div class="chips" id="chipsDx"></div>'),
    ('dx option', '<small>khi bật lớp điện nước 2023: tường, sàn, đồ đạc mờ đi để thấy ống, dây bên trong</small>',
     '<small>khi bật lớp điện nước (2023 hoặc đề xuất): tường, sàn, đồ đạc mờ đi để thấy ống, dây bên trong</small>'),
    ('dx UI_OF', "  mep_dien: 'mep_dien', mep_cap: 'mep_cap', mep_thoat: 'mep_thoat', mep_dh: 'mep_dh' };",
     "  mep_dien: 'mep_dien', mep_cap: 'mep_cap', mep_thoat: 'mep_thoat', mep_dh: 'mep_dh',\n"
     "  mep_dien_dx: 'mep_dien_dx', mep_cap_dx: 'mep_cap_dx', mep_thoat_dx: 'mep_thoat_dx', mep_dh_dx: 'mep_dh_dx' };"),
    ('dx LAYERS', "  { id: 'mep_dh', name: 'Điều hòa 2023', sw: '#149C8E', on: false, mep: true }\n];",
     "  { id: 'mep_dh', name: 'Điều hòa 2023', sw: '#149C8E', on: false, mep: true },\n"
     "  // MEP-DX: điện nước ĐỀ XUẤT cho mặt bằng mới T2–T3 (scene.mep_dx, 24/11/2026) – off by default, own block in the panel\n"
     "  { id: 'mep_dien_dx', name: 'Điện đề xuất', sw: '#E0218A', on: false, mep: true, dx: true },\n"
     "  { id: 'mep_cap_dx', name: 'Cấp nước đề xuất', sw: '#00A6D6', on: false, mep: true, dx: true },\n"
     "  { id: 'mep_thoat_dx', name: 'Thoát nước đề xuất', sw: '#E8890C', on: false, mep: true, dx: true },\n"
     "  { id: 'mep_dh_dx', name: 'Điều hòa đề xuất', sw: '#2FAE4E', on: false, mep: true, dx: true }\n];"),
    ('dx code', '/* ---- plan-cut caps (poché)', DX_JS + '\n/* ---- plan-cut caps (poché)'),
    ('dx mepOn', 'function mepOn() { return MEP_LAYERS.some(l => state.layers[l]); }',
     'function mepOn() { return MEP_LAYERS.some(l => state.layers[l]) || DX_LAYERS.some(l => state.layers[l]); }   // 2023 or proposal'),
    ('dx mepUI', "function mepUI() {\n  const n = $('#mepNote'); if (!n) return;\n  const hide = !mepOn();\n"
                 "  if (n.hidden !== hide) { n.hidden = hide; measureCaption(); }\n}",
     "function mepUI() {   // caption notes: 2023 (#mepNote) and proposal (#dxNote) separately\n"
     "  let ch = false;\n"
     "  for (const [s, on] of [['#mepNote', MEP_LAYERS.some(l => state.layers[l])], ['#dxNote', dxOn()]]) {\n"
     "    const n = $(s); if (n && n.hidden !== !on) { n.hidden = !on; ch = true; }\n"
     "  }\n"
     "  if (ch) measureCaption();\n}"),
    ('dx flTxt', "function mepFlTxt(o) {\n  if (o.src_fl === 'MONG')",
     "function mepFlTxt(o) {\n  if (o.dx) return dxFlTxt(o);\n  if (o.src_fl === 'MONG')"),
    ('dx legend', LEGEND_2023, LEGEND_DX),
    ('dx build', "  for (const o of S.mep || []) { reg(o, 'mep'); addMep(o); }\n",
     "  for (const o of S.mep || []) { reg(o, 'mep'); addMep(o); }\n"
     "  for (const o of S.mep_dx || []) { reg(o, 'mep'); addMep(o); }   // MEP-DX: đề xuất T2–T3\n"),
    ('dx card d', "    if (o.d) rows.push([o.type === 'tuyen_day' ? 'Ống luồn dây' : 'Đường kính', 'Ø' + o.d + ' mm']);",
     "    if (o.d) rows.push([/^(tuyen_day|cap_ngam|cap_vao_evn|truc_cap|ong_cho)$/.test(o.type) ? 'Ống luồn dây' : 'Đường kính', 'Ø' + String(o.d).replace('.', ',') + ' mm']);"),
    ('dx card', CARD_2023, CARD_DX),
    ('dx tag', "(cat === 'mep' && o.unc ? '<span class=\"tag\">CHƯA CHẮC CHẮN</span>' : o.proposal ?",
     "(cat === 'mep' && o.dx ? '<span class=\"tag\">ĐỀ XUẤT</span>' + (o.unc ? '<span class=\"tag\">CHƯA CHẮC CHẮN</span>' : '') : "
     "cat === 'mep' && o.unc ? '<span class=\"tag\">CHƯA CHẮC CHẮN</span>' : o.proposal ?"),
    ('dx chips place',
     "  const hasMep = !!(DATA && DATA.mep && DATA.mep.length);\n"
     "  for (const l of LAYERS) { if (l.mep && !hasMep) continue; (l.mep ? $('#chipsMep') : l.main ? $('#chipsMain') : $('#chipsMore')).appendChild(mk(l)); }\n"
     "  if (!hasMep) for (const s of ['#mepHead', '#chipsMep', '#optMepXRow']) { const el = $(s); if (el) el.hidden = true; }",
     "  const hasMep = !!(DATA && DATA.mep && DATA.mep.length), hasDx = !!(DATA && DATA.mep_dx && DATA.mep_dx.length);\n"
     "  for (const l of LAYERS) { if (l.mep && !(l.dx ? hasDx : hasMep)) continue; (l.dx ? $('#chipsDx') : l.mep ? $('#chipsMep') : l.main ? $('#chipsMain') : $('#chipsMore')).appendChild(mk(l)); }\n"
     "  if (!hasMep) for (const s of ['#mepHead', '#chipsMep']) { const el = $(s); if (el) el.hidden = true; }\n"
     "  if (!hasDx) for (const s of ['#dxHead', '#dxSub', '#chipsDx']) { const el = $(s); if (el) el.hidden = true; }\n"
     "  if (!hasMep && !hasDx) { const el = $('#optMepXRow'); if (el) el.hidden = true; }"),
    # QA 24/11 – T3 plan cut under the sloped roof while a proposal layer is on (2023-only views keep +3,45)
    ('dx cut T3', 'function planCutH() { return mepOn() ? MEP_CUT_H : CUT_H; }',
     "function planCutH() { return mepOn() ? (state.floor === 'T3' && dxOn() ? dxCutT3() : MEP_CUT_H) : CUT_H; }   // MEP-DX: T3 ceiling = sloped roof"),
    # QA 24/11 – a see-through proposal object (drop ceiling "trần thả", duct box, roof tank / meter cage, AC bracket…) caught
    # every tap on the pipes, lights… inside or under it; it now wins only when no solid MEP object is under / near the tap
    ('dx pick soft',
     "  const hits = ray.intersectObjects(meshes, false);\n"
     "  for (const h of hits) {\n"
     "    if (!clipOK(h.point)) continue;\n"
     "    const b = h.object.userData.bk, r = findRange(b, h.faceIndex);\n"
     "    if (r) return { b, r, point: h.point };\n"
     "  }\n"
     "  return mepOn() ? mepNear(cx, cy) : null;   // MEP-2023: thin pipes – nearest MEP object within a few px\n",
     "  const hits = ray.intersectObjects(meshes, false);\n"
     "  let soft = null;   // MEP-DX: see-through proposal object (trần thả, hộp gen, bồn, giá…) – only if nothing solid of MEP is there\n"
     "  for (const h of hits) {\n"
     "    if (!clipOK(h.point)) continue;\n"
     "    const b = h.object.userData.bk, r = findRange(b, h.faceIndex);\n"
     "    if (!r) continue;\n"
     "    if (b.mep && b.tr && DX_LAYERS.includes(b.layer)) { if (!soft) soft = { b, r, point: h.point }; continue; }\n"
     "    if (soft && !b.mep) break;\n"
     "    return { b, r, point: h.point };\n"
     "  }\n"
     "  if (soft) return mepNear(cx, cy, true) || soft;\n"
     "  return mepOn() ? mepNear(cx, cy) : null;   // MEP-2023: thin pipes – nearest MEP object within a few px\n"),
    ('dx near solid', 'function mepNear(cx, cy) {', 'function mepNear(cx, cy, solid) {   // solid: skip see-through MEP buckets (MEP-DX pick)'),
    ('dx near skip', '    if (!b.mep || !b.mesh || !b.mesh.visible) continue;',
     '    if (!b.mep || !b.mesh || !b.mesh.visible || (solid && b.tr)) continue;'),
    ('dx hash',
     "  if (/dien-nuoc/.test(h)) { for (const l of MEP_LAYERS) state.layers[l] = true; state.mepX = true; }   // e.g. #dien-nuoc, #mat-bang-dien-nuoc-t1\n",
     "  if (/de-xuat/.test(h)) { for (const l of DX_LAYERS) state.layers[l] = true; state.mepX = true; }   // MEP-DX: #de-xuat-dien-nuoc, #mat-bang-de-xuat-t2, #mat-bang-de-xuat-t3\n"
     "  else if (/dien-nuoc/.test(h)) { for (const l of MEP_LAYERS) state.layers[l] = true; state.mepX = true; }   // e.g. #dien-nuoc, #mat-bang-dien-nuoc-t1\n"),
]


def apply_list(out, patches, log):
    for name, anchor, repl in patches:
        if repl in out:
            log.append((name, 'already'))
            continue
        n = out.count(anchor)
        if n != 1:
            raise SystemExit('patch "%s": anchor found %d times – viewer version not supported, nothing written' % (name, n))
        out = out.replace(anchor, repl, 1)
        log.append((name, 'applied'))
    return out


def apply(src, only2023=False):
    out, log = src, []
    if DX_MARK in out:      # the dx stage was applied on top of a complete 2023 stage (and extends some of its texts)
        log.append(('2023 stage', 'already (MEP-DX present)'))
    else:
        out = apply_list(out, PATCHES, log)
    if not only2023:
        out = apply_list(out, PATCHES_DX, log)
    return out, log


def main_script(html):
    best = ''
    for m in re.finditer(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', html, re.S):
        if len(m.group(2)) > len(best):
            best, attrs = m.group(2), m.group(1)
    return best, 'type="module"' in (attrs if best else '')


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
    out, log = apply(src, '--only-2023' in sys.argv)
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
