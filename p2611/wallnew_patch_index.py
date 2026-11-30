#!/usr/bin/env python3
"""Owner request 26/11/2026 ("tường nào xây mới thì thêm màu cho phân biệt với tường cũ") – viewer part: walls NEW / OLD in 2 colours.

One exact-anchor block (marker "/* ---- WALLNEW:" … end marker "/* ---- /WALLNEW ---- */"), only wrapping existing functions:
  * switch "Tường mới / cũ" at the top of the panel section "Lớp hiển thị"; ON by default in Kết cấu, OFF by default in Vật liệu
    and in the Kết cấu WC close-ups (#wc-moi, #wc-a … #wc-g, WC quick buttons: the wood furniture would blend into orange walls,
    so these keep their 25/11 look); state per mode (Kết cấu / WC close-up / Vật liệu) for this page session.
    ON: every wall the viewer files under wall_new (ALC 100 xây mới, xây bịt, new / proposed pipe boxes) orange #E8873A (3D and
    plan poché; in 3D + 15 % emissive so the faces away from the sun stay orange instead of brown), wall_old (existing brick, existing pipe boxes) neutral grey #A9A39A (poché dark grey); glass walls unchanged.
    ON while the "Tường ALC mới" layer is shown: the orange steel frame (#D9822B, galv #E8A866, rod #B3611A) turns dark
    (#30363B / #7A8389 / #24282C, like the black-painted steel of Vật liệu) in the Kết cấu 3D and in the plan poché (both modes),
    so the posts stay visible on the orange walls; the green roof lattice is unchanged; "Chỉ xem kết cấu" (walls off) keeps the
    orange frame.
    Vật liệu + ON: the wall finish meshes keep their lighting / visibility rules but get the 2 colours as albedo (vertex colours,
    texture + tint taken off; a texture loading meanwhile is kept back for OFF).
  * legend: Kết cấu = 2 swatches instead of "Tường gạch hiện hữu" + "Tường, sàn ALC" (→ "Sàn ALC 100 mới"), steel row dark;
    Vật liệu = own group on top of the material legend (+ demolition line when that layer is on); the chips "Tường cũ" /
    "Tường ALC mới" / "Khung thép" take the colours while ON. On-canvas key while ON: in 3D an extra caption line; in plan /
    elevations a short key to the right of the scale bar (absolutely placed – the plan framing is the same as with the switch
    OFF, which the extra caption line used to shift by ~11 px; wraps on a narrow phone instead of running off the screen).
  * tap card of a wall: row "Mới / cũ" = "Xây mới" / "Hiện hữu – giữ" (+ head swatch in the ON colour in Kết cấu); steel card
    head swatch dark while the frame is dark.
  * hash: #tuong-moi anywhere in the hash (word between "-") = ON everywhere (also WC close-ups), e.g. #tuong-moi, #tuong-moi-t3,
    #mat-bang-tuong-moi-t2, #vat-lieu-tuong-moi-t2, #wc-moi-tuong-moi; "Về mặc định" resets the switch to the defaults.
The block goes right BEFORE the P2611 block ("/* ---- P2611:", whose patch owns the text from its marker to the final boot()),
or before the final "boot();" when there is no P2611 block → independent of the WC5 / P2611 patches, any order.
Usage: wallnew_patch_index.py <index.html> [--check]     (idempotent; node --check of the main script)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

MARK = '/* ---- WALLNEW:'
END = '/* ---- /WALLNEW ---- */\n'
P26 = '/* ---- P2611:'
ANCHOR = 'boot();\n})();\n</script>'
JS = r"""/* ---- WALLNEW: 26/11 tường xây mới cam / tường cũ giữ lại xám – công tắc "Tường mới / cũ", chú giải, #tuong-moi (chủ nhà 26/11) ----
   new = wallLayer() 'wall_new' (ALC 100 xây mới, xây bịt, hộp gen mới / đề xuất) · old = 'wall_old' (gạch hiện hữu, hộp gen hiện hữu)
   · kính giữ nguyên. Kết cấu + bật: khung thép tô sẫm (như thép sơn đen ở Vật liệu) để không lẫn vào tường cam. Mặc định bật ở
   Kết cấu; tắt khi xem cận WC (#wc-moi, #wc-a … – đồ gỗ lẫn vào tường cam) và ở Vật liệu. Khối riêng, chỉ bọc hàm cũ (refresh,
   loadTextures, renderLegend, renderMatLegend, syncButtons, showInfo, parseHash, buildChips). */
{ const NEW = '#E8873A', OLD = '#A9A39A', LIFT = 0.15, WL = new Set(['wall_new', 'wall_old']);   // LIFT: emissive share of the 3D new walls
  // Kết cấu + ON: an orange steel frame vanishes in orange walls → dark like the black-painted steel of Vật liệu (lattice stays green)
  const STL = [[STEEL_COL.steel, '#30363B'], [STEEL_COL.steel_galv, '#7A8389'], [STEEL_COL.steel_rod, '#24282C']], STEEL_ON = STL[0][1];
  const T_NEW = 'Tường xây mới (ALC 100, xây bịt, hộp gen mới)', T_OLD = 'Tường cũ giữ lại';
  const WN = { kc: true, vl: false, wc: false };            // Kết cấu / Vật liệu / Kết cấu WC close-up (#wc-…), this page session only
  const vlNow = () => state.mode === 'vl' && matReady;
  const wcNow = () => !vlNow() && !!state.wcView && state.view === '3d';
  const key = () => (vlNow() ? 'vl' : wcNow() ? 'wc' : 'kc');
  const on = () => WN[key()];
  const darkSteel = () => on() && !!state.layers.alc;   // the frame only turns dark next to the orange walls (Vật liệu: its 3D steel is dark anyway, the plan poché is shared)
  const rgb = (hex, k) => { _c.set(hex).lerp(CAP_INK, k || 0); return [_c.r, _c.g, _c.b]; };
  let SP = null;   // steel recolour pairs [from, to]: 3D members (s3) and plan poché (cap), same colour maths as setCol / capColor
  const pairs = () => SP || (SP = { s3: STL.map(([a, b]) => [rgb(a), rgb(b)]), cap: STL.map(([a, b]) => [capColor(a, 'steel'), capColor(b, 'steel')]) });
  const near = (A, i, c) => Math.abs(A[i] - c[0]) < 2e-3 && Math.abs(A[i + 1] - c[1]) < 2e-3 && Math.abs(A[i + 2] - c[2]) < 2e-3;
  const sw = c => '<i class="wn-sw' + (c === STEEL_ON ? ' wn-dk' : '') + '" style="background:' + c + '"></i>';
  const KEY = sw(NEW) + 'Tường xây mới · ' + sw(OLD) + 'tường cũ giữ lại';
  const paint = (vw, vs) => {   // Kết cấu walls (vw) + steel (vs), 3D and plan poché: vertex colours ← new / old / dark steel, or back
    for (const b of buckets.values()) {
      const st = b.layer === 'steel', v = st ? vs : vw;
      if (!b.mesh || b.tr || !(st || WL.has(b.layer)) || !!b.wnOn === v) continue;
      const a = b.mesh.geometry.attributes.color; if (!a) continue;
      if (!b.wn0) b.wn0 = a.array.slice();
      const A = a.array;
      if (v && st) {
        const P = pairs()[b.cap ? 'cap' : 's3'];
        for (let i = 0; i < A.length; i += 3) for (const [f, t] of P) if (near(A, i, f)) { A[i] = t[0]; A[i + 1] = t[1]; A[i + 2] = t[2]; break; }
      } else if (v) {
        const c = b.layer === 'wall_new' ? rgb(NEW, b.cap ? 0.1 : 0) : rgb(OLD, b.cap ? 0.5 : 0);
        for (let i = 0; i < A.length; i += 3) { A[i] = c[0]; A[i + 1] = c[1]; A[i + 2] = c[2]; }
      } else A.set(b.wn0);
      const m = b.mesh.material;   // 3D new walls: a little self-light so faces away from the sun read orange, not brown
      if (!st && !b.cap && b.layer === 'wall_new' && m.emissive) { if (v) m.emissive.set(NEW).multiplyScalar(LIFT); else m.emissive.setRGB(0, 0, 0); }
      a.needsUpdate = true; b.wnOn = v;
    }
  };
  const strip = b => {   // ON: no texture, no tint – the vertex colour is the albedo (a texture loaded meanwhile is kept for OFF)
    const m = b.mesh.material;
    if (!b.wnS) b.wnS = { map: null, col: m.color.clone() };
    if (m.map) { b.wnS.map = m.map; b.wnS.col.copy(m.color); m.map = null; m.needsUpdate = true; }
    m.color.setRGB(1, 1, 1);
  };
  const paintVL = v => {   // Vật liệu wall meshes (finish per face): albedo ← new / old colour (linear) without texture, or back to the finishes
    for (const b of MB.values()) {
      if (!b.mesh || b.tr || !WL.has(b.layer) || !!b.wnOn === v) continue;
      const a = b.mesh.geometry.attributes.color; if (!a) continue;
      if (!b.wn0) b.wn0 = a.array.slice();
      if (v) {
        _c.set(b.layer === 'wall_new' ? NEW : OLD).convertSRGBToLinear();
        const A = a.array; for (let i = 0; i < A.length; i += 3) { A[i] = _c.r; A[i + 1] = _c.g; A[i + 2] = _c.b; }
        strip(b);
      } else {
        a.array.set(b.wn0);
        const m = b.mesh.material, s = b.wnS;
        if (s) { if (s.map) { m.map = s.map; m.needsUpdate = true; } m.color.copy(s.col); b.wnS = null; }
      }
      a.needsUpdate = true; b.wnOn = v;
    }
  };
  const ui = () => {
    const v = on(), ds = darkSteel(), el = $('#optWallNew');
    if (el) el.checked = v;
    for (const [id, c, d, w] of [['old', OLD, 'var(--masonry)', v], ['alc', NEW, 'var(--alc)', v], ['steel', STEEL_ON, 'var(--steel)', ds]]) {
      const s = $('.chip[data-layer="' + id + '"] .sw'); if (s) { s.style.background = w ? c : d; if (id === 'steel') s.classList.toggle('wn-dk', w); }
    }
    for (const s of $$('.wn-st')) { s.hidden = !ds; const i = s.querySelector('i'); if (i) i.style.background = STEEL_ON; }
    const wc = $('#wnWc'); if (wc) wc.hidden = !wcNow() || v;
    const sb = $('#wnSb'); if (sb) sb.hidden = !v || state.view === '3d';   // plan / elevations: key beside the scale bar, out of the layout
    const c3 = v && state.view === '3d', cp = $('#wnCap'); if (cp && cp.hidden === c3) { cp.hidden = !c3; measureCaption(); }
  };
  const css = () => {
    if ($('#wnCss')) return;
    const s = document.createElement('style'); s.id = 'wnCss';
    s.textContent = '.wn-row{margin:0 0 10px}.wn-sw{display:inline-block;width:12px;height:9px;border-radius:2px;border:1px solid var(--rule);vertical-align:-1px;margin:0 4px 0 0}' +
      '.wn-row small{line-height:1.5}.caption .wn-cap{color:var(--ink)}.i-rows dd .wn-sw{margin-right:6px}' +
      '.wn-note{margin:6px 0 0;font-size:11.5px;line-height:1.4;color:var(--ink-2)}' +
      '.wn-sb{position:absolute;left:calc(100% + 14px);bottom:-2px;width:max-content;max-width:calc(100vw - 100% - 50px);padding:2px 6px;border-radius:4px;background:var(--halo);' +
      'font:500 10.5px/1.4 var(--ui);color:var(--ink);text-shadow:none}.wn-st{font-style:normal}' +
      '.wn-dk{box-shadow:inset 0 0 0 1px rgba(255,255,255,.3)}';   // dark steel swatch: still visible on the dark theme panel
    document.head.appendChild(s);
  };
  const baseRf = refresh; refresh = () => { baseRf(); const v = on(); paint(v, darkSteel()); if (vlNow()) paintVL(v); ui(); dirty = true; };
  const baseLT = loadTextures; loadTextures = onEach => baseLT((d, n) => {   // a texture arriving while ON stays off the wall meshes
    for (const b of MB.values()) if (b.wnOn && b.mesh && b.mesh.material.map && WL.has(b.layer)) strip(b);
    if (onEach) onEach(d, n);
  });
  const baseSB = syncButtons; syncButtons = () => { baseSB(); ui(); };
  const baseLg = renderLegend; renderLegend = () => {   // Kết cấu legend: 2 swatches instead of "gạch hiện hữu" / "tường, sàn ALC"; steel row dark
    baseLg();
    const ul = $('#legend'); if (!ul || vlNow() || !on()) return;
    const ds = darkSteel();
    for (const li of [...ul.children]) {
      const t = li.textContent, i = li.querySelector('i');
      if (/^Tường gạch hiện hữu/.test(t)) li.remove();
      else if (/^Tường, sàn ALC/.test(t) && li.lastChild) li.lastChild.textContent = 'Sàn ALC 100 mới';
      else if (ds && /^Khung thép mới/.test(t) && i) { i.style.background = STEEL_ON; i.classList.add('wn-dk'); }
    }
    ul.insertAdjacentHTML('afterbegin', [[NEW, T_NEW], [OLD, T_OLD]].map(i => '<li><i style="background:' + i[0] + '"></i>' + esc(i[1]) + '</li>').join(''));
  };
  const baseML = renderMatLegend; renderMatLegend = () => {   // Vật liệu legend: own group on top while ON, wall finishes not counted
    const hid = [];
    if (vlNow() && on()) for (const b of MB.values()) if (b.mesh && b.mesh.visible && WL.has(b.layer)) { b.mesh.visible = false; hid.push(b); }
    try { baseML(); } finally { for (const b of hid) b.mesh.visible = true; }
    const el = $('#mlegend'); if (!el || !vlNow() || !on()) return;
    const li = (c, t, st) => '<li class="mi"><span class="fi"><i class="msw" style="background-color:' + c + (st || '') + '"></i>' + esc(t) + '</span></li>';
    el.insertAdjacentHTML('afterbegin', '<p class="mg">Tường mới / cũ</p><ul>' + li(NEW, T_NEW) + li(OLD, T_OLD) +
      (state.layers.demo ? li('#E0554A', 'Phần phá dỡ / dời (bóng đỏ)', ';opacity:.6') : '') + '</ul>' +
      '<p class="wn-note">Đang che sơn, gạch ốp của tường – tắt “Tường mới / cũ” (mục Lớp hiển thị) để xem lại.</p>');
  };
  const baseSI = showInfo; showInfo = (id, sub) => {   // wall card: row "Mới / cũ"; steel card: dark head swatch while the frame is dark
    baseSI(id, sub);
    const rec = OBJ.get(id); if (!rec || info.hidden) return;
    if (rec.cat === 'steel') {
      const p = darkSteel() && STL.find(q => q[0] === (STEEL_COL[rec.o.mat] || STEEL_COL.steel)), s = info.querySelector('.i-kind i');
      if (p && s) s.style.background = p[1];
      return;
    }
    if (rec.cat !== 'wall') return;
    const L = wallLayer(rec.o); if (!WL.has(L)) return;
    const nw = L === 'wall_new', row = '<dt>Mới / cũ</dt><dd class="t">' + sw(nw ? NEW : OLD) + (nw ? 'Xây mới' : 'Hiện hữu – giữ') + '</dd>';
    const dl = info.querySelector('.i-rows'), st = dl && [...dl.querySelectorAll('dt')].find(d => d.textContent === 'Hiện trạng');
    if (st && st.nextElementSibling) st.nextElementSibling.insertAdjacentHTML('afterend', row);
    else if (dl) dl.insertAdjacentHTML('beforeend', row);
    else { const t = info.querySelector('.i-title'); if (t) t.insertAdjacentHTML('afterend', '<dl class="i-rows">' + row + '</dl>'); }
    if (on() && !vlNow()) { const s = info.querySelector('.i-kind i'); if (s) s.style.background = nw ? NEW : OLD; }
  };
  const basePH = parseHash; parseHash = () => {   // #tuong-moi, #tuong-moi-t3, #mat-bang-tuong-moi-t2, #vat-lieu-tuong-moi, #wc-moi-tuong-moi …
    basePH();
    const h = decodeURIComponent((location.hash || '').slice(1)).toLowerCase();
    if (/(^|-)tuong-moi($|-)/.test(h)) { WN.kc = true; WN.vl = true; WN.wc = true; }
  };
  const baseBC = buildChips; buildChips = () => {
    baseBC();
    css();
    const main = $('#chipsMain');
    if (main && !$('#optWallNew')) {
      main.insertAdjacentHTML('beforebegin', '<div class="sw-list wn-row"><label class="sw"><input type="checkbox" role="switch" id="optWallNew"><span class="tr"></span>' +
        '<span>Tường mới / cũ<small>' + sw(NEW) + 'cam = tường xây mới (ALC 100, xây bịt, hộp gen mới) · ' + sw(OLD) + 'xám = tường cũ giữ lại' +
        '<em class="wn-st" hidden> · ' + sw(STEEL_ON) + 'khung thép tô sẫm</em></small>' +
        '<small id="wnWc" hidden>Xem cận WC: tắt sẵn để đồ gỗ không lẫn vào tường cam – bật để tô màu.</small></span></label></div>');
      $('#optWallNew').addEventListener('change', e => {
        WN[key()] = e.target.checked;
        refresh(); renderLegend();
        if (selKey) showInfo(selKey.id, selKey.sub);
      });
    }
    const gen = $('#capGen');
    if (gen && !$('#wnCap')) gen.insertAdjacentHTML('beforebegin', '<span class="wn-cap" id="wnCap" hidden>' + KEY + '<em class="wn-st" hidden> · ' + sw(STEEL_ON) + 'khung thép</em></span>');
    const sbx = $('#scalebar');
    if (sbx && !$('#wnSb')) sbx.insertAdjacentHTML('beforeend', '<span class="wn-sb" id="wnSb" hidden>' + sw(NEW) + 'Tường mới · ' + sw(OLD) + 'tường cũ<em class="wn-st" hidden> · ' + sw(STEEL_ON) + 'thép</em></span>');
    const pr = $('#pReset'); if (pr) pr.addEventListener('click', () => { WN.kc = true; WN.vl = false; WN.wc = false; });   // runs before the bindUI handler
  };
  if (/[?&]debug\b/.test(location.search)) window.__hqWN = {   // QA hook (only with ?debug)
    state: () => ({ kc: WN.kc, vl: WN.vl, wc: WN.wc, on: on(), key: key(), darkSteel: darkSteel(), mode: state.mode, vlNow: vlNow(), floor: state.floor, view: state.view, wcView: state.wcView ? state.wcView.id : null }),
    counts: () => {   // walls drawn new / old per floor (WC5 layer state respected), glass apart
      const r = {};
      for (const o of (DATA && DATA.walls) || []) {
        if (!wc5Vis({ wc: wc5Tag(o) })) continue;
        const L = wallLayer(o), k = L === 'wall_new' ? 'new' : L === 'wall_old' ? 'old' : 'glass';
        (r[o.fl] = r[o.fl] || { new: 0, old: 0, glass: 0 })[k]++;
      }
      return r;
    },
    buckets: () => [...allBuckets()].filter(b => b.mesh && (WL.has(b.layer) || b.layer === 'steel')).map(b => ({ key: b.key, layer: b.layer, M: !!b.M, cap: !!b.cap, painted: !!b.wnOn, vis: b.mesh.visible })),
    probe: (x, y, z) => {   // Blender point → screen px + what a tap there hits (QA pixel sampling)
      const p = new THREE.Vector3(...V(x, y, z)).project(cam), r = canvas.getBoundingClientRect();
      const sx = r.left + (p.x + 1) / 2 * r.width, sy = r.top + (1 - p.y) / 2 * r.height, h = pickAt(sx, sy), rec = h && OBJ.get(h.r.id);
      return { sx, sy, id: h ? h.r.id : null, ref: rec ? rec.o.ref : null, layer: h ? h.b.layer : null, M: h ? !!h.b.M : null, cls: rec && rec.cat === 'wall' ? wallLayer(rec.o) : null };
    },
    set: (v, k) => { WN[k || key()] = !!v; refresh(); renderLegend(); }
  };
}
/* ---- /WALLNEW ---- */
"""


def apply(src):
    if MARK in src:
        i = src.index(MARK)
        j = src.find(END, i)
        if j < 0:
            raise SystemExit('WALLNEW block without its end marker – nothing written')
        j += len(END)
        if src[i:j] == JS:
            return src, 'already'
        return src[:i] + JS + src[j:], 'replaced'      # older version of the block → replaced in place
    if src.count(ANCHOR) != 1:
        raise SystemExit('anchor "boot();" found %d times – viewer version not supported, nothing written' % src.count(ANCHOR))
    n26 = src.count(P26)
    if n26 > 1:
        raise SystemExit('P2611 marker found %d times – nothing written' % n26)
    anchor = P26 if n26 == 1 else ANCHOR             # before the P2611 block: its patch owns marker → final boot()
    if anchor == P26 and src.index(P26) > src.index(ANCHOR):
        raise SystemExit('P2611 block after the final boot() – nothing written')
    return src.replace(anchor, JS + anchor, 1), 'applied'


def node_check(html):
    node = shutil.which('node')
    if not node:
        return 'node not found – syntax check skipped'
    best = ''
    for m in re.finditer(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', html, re.S):
        if len(m.group(2)) > len(best):
            best = m.group(2)
    if MARK not in best:
        raise SystemExit('WALLNEW block not in the main script – nothing written')
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(best)
        tmp = f.name
    try:
        r = subprocess.run([node, '--check', tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if r.returncode:
        raise SystemExit('node --check failed:\n' + r.stderr)
    return 'node --check OK (%d chars)' % len(best)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    path = args[0]
    with open(path, encoding='utf-8') as f:
        src = f.read()
    out, st = apply(src)
    print('WALLNEW block', st)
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
