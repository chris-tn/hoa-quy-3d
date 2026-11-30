// close-up QA of the 26/11 terrazzo 30×60 (floor + walls) and the removed shower glass (stage), Vật liệu mode.
// Usage: node terr_close.cjs <base-url> <out-dir>     e.g. node terr_close.cjs http://127.0.0.1:8816/ ../shots3d/terr2611
//   env PREFIX (default 'close_'), ONLY=<substring of shot name>
// One inside view per WC (floor tiles + 2 walls + where the glass was), extra views of the D/E vanity walls,
// and the two overview hashes #wc-moi-vat-lieu / #wc-moi-t2-vat-lieu. Camera = __hqDebug.look(pos, target) in Blender x, y, z.
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2] || 'http://127.0.0.1:8816/', out = process.argv[3] || '.';
const PREFIX = process.env.PREFIX || 'close_', ONLY = process.env.ONLY || '';
// [name, hash, camera position, target]  (null = keep the camera the hash sets)
const SH = [
  // A (T2-04, ±0 +3,600; door wall x 2,75 hidden by the hash): from above the door wall looking west →
  //   back wall x 0,15 (bồn cầu, hộp gen), wall y −3,89 (sen + bàn đá), wall y −4,975; glass was x 1,65 y −4,41…−3,91
  ['A_vl', 'wc-a-vat-lieu', [4.15, -4.43, 6.75], [1.25, -4.43, 4.25]],
  // B (T2-08; door wall x 1,80 hidden): looking south-west → shower wall y −9,85 (sen cây), back wall x 0,15 (lavabo), hộp ốp sau bồn cầu;
  //   glass was y −9,00 x 0,17–0,72 and x 1,00 y −9,83…−9,45
  ['B_vl', 'wc-b-vat-lieu', [3.2, -7.75, 6.75], [0.85, -9.15, 4.3]],
  // D (T3-04, ±0 +7,265; door wall x 2,37 hidden): looking west → back wall x 0,125 (cửa sổ, gờ chắn mái), wall y −3,55 (sen),
  //   wall y −4,95 (tủ lavabo 80×47); glass was x 0,95 y −4,05…−3,57
  ['D_vl', 'wc-d-vat-lieu', [3.75, -4.25, 10.3], [1.0, -4.25, 7.85]],
  // D vanity wall y −4,95 (T3-W10, tường chung D|E – tủ lavabo 80×47 + tủ gương), from inside next to the door
  ['D_van_vl', 'wc-d-vat-lieu', [2.25, -3.62, 9.35], [1.15, -4.9, 7.95]],
  // E (T3-08; door wall y −7,35 hidden): looking south → wall y −9,80 (gờ chắn mái + cửa sổ), wall x 6,66 (sen + tủ lavabo 60×47),
  //   wall x 5,26; glass was y −9,00 x 5,96–6,64
  ['E_vl', 'wc-e-vat-lieu', [5.96, -5.9, 10.3], [5.96, -8.75, 7.85]],
  // E vanity wall x 6,66 north part (T3-W15 – tủ lavabo 60×47 + tủ gương), from inside the shower corner
  ['E_van_vl', 'wc-e-vat-lieu', [5.32, -9.0, 9.35], [6.6, -7.75, 7.95]],
  // G (T3-11; wall y −8,30 to the server room hidden): looking south → wall y −9,80 (bồn cầu, lavabo, gờ chắn mái + xây bù, hộp gen),
  //   shower wall x 6,76 (T3-W14), door wall x 8,80; glass was x 7,50 y −8,92…−8,32
  ['G_vl', 'wc-g-vat-lieu', [7.78, -6.75, 10.3], [7.78, -9.1, 7.85]],
  ['wc-moi_vl', 'wc-moi-vat-lieu', null, null],
  ['wc-moi-t2_vl', 'wc-moi-t2-vat-lieu', null, null],
];
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let total = 0;
  for (const [name, hash, p, t] of SH) {
    if (ONLY && !name.includes(ONLY)) continue;
    const ctx = await browser.newContext({ viewport: { width: 1400, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/GL Driver Message|GPU stall/.test(m.text())) errs.push(m.type() + ': ' + m.text()); });
    page.on('pageerror', e => errs.push('pageerror: ' + e.message));
    page.on('response', r => { if (r.status() >= 400) errs.push('http ' + r.status() + ' ' + r.url()); });
    await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load', timeout: 90000 });
    await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
    await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 });
    await page.waitForTimeout(2500);
    if (p) await page.addStyleTag({ content: '#panel{display:none !important}' });   // close-ups: full-width 3D (the overview shots keep the panel)
    if (p) { await page.evaluate(([p, t]) => window.__hqDebug.look(p, t), [p, t]); await page.waitForTimeout(1200); }
    await page.screenshot({ path: path.join(out, PREFIX + name + '.png') });
    total += errs.length;
    console.log(name, 'errs', errs.length, errs.slice(0, 3).join(' | '));
    await ctx.close();
  }
  console.log('TOTAL errors', total);
  await browser.close();
})();
