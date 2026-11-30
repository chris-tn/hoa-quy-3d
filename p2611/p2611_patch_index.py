#!/usr/bin/env python3
"""Owner decisions 26/11/2026 – viewer part: GEN.range_hood (máng hút mùi Nefa PLUS 70×40 đen: thân hộp + mặt vát trước, lưới lọc,
núm + công tắc, cổ ống Ø150, quạt nối ống Ø250, ống bạc Ø150 theo o.duct, chụp mưa trên mái / chụp tường / đầu ống chờ) + part colours
(Kết cấu) + Vật liệu fallbacks.

One exact-anchor patch (marker "/* ---- P2611:"): the block goes right BEFORE the final "boot();" of the viewer IIFE, i.e. outside every
WC5 block (WC5 anchors are the three.js-setup / boot section markers) → independent of the WC5 patches, any order.
Usage: p2611_patch_index.py <index.html> [--check]     (idempotent; node --check of the main script)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

MARK = '/* ---- P2611:'
ANCHOR = 'boot();\n})();\n</script>'
JS = r"""/* ---- P2611: máng hút mùi Nefa PLUS 70×40 + quạt nối ống + ống bạc Ø150 (chủ nhà 26/11) ---- */
Object.assign(KC_PART, { hood_black: '#222326', hood_filter: '#45484C', hood_knob: '#C4C8CB', fan_white: '#E4E4E0', duct_alu: '#C3C7CB', cap_grey: '#8A8E92', duct_end: '#C0392B' });
Object.assign(PART_FB, { hood_black: 'den_mo', hood_filter: 'den_mo', hood_knob: 'crom', fan_white: 'nhua_trang', duct_alu: 'inox_xuoc', cap_grey: 'inox_xuoc', duct_end: 'den_mo' });
Object.assign(PART_VI, { hood_black: 'thân máng inox sơn đen', hood_filter: 'lưới lọc mỡ', hood_knob: 'núm, công tắc', fan_white: 'quạt hút nối ống', duct_alu: 'ống bạc mềm Ø150', cap_grey: 'chụp thoát khí', duct_end: 'đầu ống chờ' });
GEN.range_hood = g => {   // o.b = thân máng W × D × H (mặt trước đứng 100, nửa trước vát lên nửa sau phẳng); o.duct = điểm ống (toạ độ thật)
  const { B, F, W, D, H, o, Dk } = g, T = W5.T(g);
  const hf = Math.min(0.1, H * 0.6), vb = D * 0.5, t = H / 2;
  B('hood_black', 0, W, 0, D, 0, hf, true);                                   // thân dưới + mặt trước đứng
  B('hood_black', 0, W, 0, vb, hf, H, true);                                  // nửa sau phẳng
  const k = (H - hf) / (D - vb), fw = F.fwd, w0 = F.map(0, 0), c0 = F.z0 + H - t + k * vb;   // mặt vát: lăng trụ trên mặt phẳng nghiêng
  g.out.push({ part: 'hood_black', t: 'p', p: { o: [F.map(0, vb), F.map(W, vb), F.map(W, D), F.map(0, D)], i: [],
    pl: [c0 + k * (fw[0] * w0[0] + fw[1] * w0[1]), -k * fw[0], -k * fw[1]], t }, e: true });
  B('hood_filter', 0.025, W - 0.025, 0.025, D - 0.025, -0.003, 0.0005, false);   // lưới lọc mỡ
  Dk('hood_knob', W - 0.13, D, hf / 2, 0.014, 0.014, 14);                       // núm chỉnh lực hút
  B('fan_white', W - 0.085, W - 0.065, D, D + 0.006, hf / 2 - 0.014, hf / 2 + 0.014, false);   // công tắc
  const [cx, cy] = F.map(W / 2, 0.1), z1 = F.z0 + H;
  W5.cyl(g, 'hood_black', cx, cy, z1, z1 + 0.06, 0.077, 18, true);             // cổ ống Ø150
  if (o.fan) {
    W5.cyl(g, 'fan_white', cx, cy, z1 + 0.06, z1 + 0.36, 0.125, 22, true);      // quạt hút nối ống
    for (const zz of [0.1, 0.31]) W5.cyl(g, 'duct_alu', cx, cy, z1 + zz, z1 + zz + 0.012, 0.128, 22);
  }
  const P = o.duct || [];
  for (let i = 0; i + 1 < P.length; i++) T('duct_alu', P[i], P[i + 1], 0.078);
  if (o.cap) { const [x, y, z] = o.cap; W5.cyl(g, 'cap_grey', x, y, z + 0.08, z + 0.11, 0.17, 22, true); W5.cyl(g, 'cap_grey', x, y, z, z + 0.08, 0.08, 16); }
  if (o.cowl) {
    const [x, y, z, nx, ny] = o.cowl, a = 0.11, d = 0.07;
    W5.box(g, 'cap_grey', nx ? [Math.min(x, x + nx * d), y - a, z - a, Math.max(x, x + nx * d), y + a, z + a] : [x - a, Math.min(y, y + ny * d), z - a, x + a, Math.max(y, y + ny * d), z + a], true);
  }
  if (o.end) { const [x, y, z] = o.end; W5.cyl(g, 'duct_end', x, y, z, z + 0.015, 0.085, 18, true); }
};
"""


def apply(src):
    if MARK in src:
        i = src.index(MARK)
        j = src.index(ANCHOR, i)
        cur = src[i:j]
        if cur == JS:
            return src, 'already'
        src = src[:i] + src[j:]          # older version of the block → replace
    n = src.count(ANCHOR)
    if n != 1:
        raise SystemExit('anchor found %d times – viewer version not supported, nothing written' % n)
    return src.replace(ANCHOR, JS + ANCHOR, 1), 'applied'


def node_check(html):
    node = shutil.which('node')
    if not node:
        return 'node not found – syntax check skipped'
    best = ''
    for m in re.finditer(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', html, re.S):
        if len(m.group(2)) > len(best):
            best = m.group(2)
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
    print('P2611 block', st)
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
