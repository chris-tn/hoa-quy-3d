// close-up QA of the 26/11 hoods + corridor: node p2611_close.cjs <base> <outdir> [only]
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2], out = process.argv[3], only = process.argv[4] || '';
const SH = [
  ['D_vl', 'vat-lieu-t3', [3.6, -3.4, 11.3], [2.92, -4.85, 8.9]],
  ['E_vl', 'vat-lieu-t3', [3.7, -8.2, 9.7], [5.1, -8.95, 9.0]],
  ['G_vl', 'vat-lieu-t3', [11.5, -7.6, 9.7], [11.55, -9.8, 8.95]],
  ['A_vl', 'vat-lieu-t2', [5.0, -3.1, 6.0], [6.6, -3.17, 5.35]],
  ['B_vl', 'vat-lieu-t2', [3.5, -7.8, 6.0], [3.5, -9.8, 5.35]],
  ['T1_vl', 'vat-lieu-t1', [5.4, -7.6, 2.3], [5.46, -9.8, 1.7]],
  ['T1_kc', 't1', [5.4, -7.6, 2.3], [5.46, -9.8, 1.7]],
  ['officewc_vl', 'vat-lieu-t2', [7.4, -6.6, 6.3], [7.4, -9.0, 3.9]],
  ['top_t3_vl', 'vat-lieu-t3', [11.5, -6.5, 13.5], [11.5, -4.45, 7.2]],
  ['roof_vl', 'vat-lieu', [6.0, -16.0, 16.0], [6.5, -7.0, 11.0]],
  ['corr_t3_vl', 'vat-lieu-t3', [14.6, -4.45, 8.8], [9.0, -4.45, 7.2]],
  ['corr_t2_vl', 'vat-lieu-t2', [15.4, -9.4, 5.3], [15.4, -4.6, 3.6]],
];
(async () => {
  const browser = await chromium.launch({ executablePath: '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let tot = 0;
  for (const [name, hash, p, t] of SH) {
    if (only && !name.startsWith(only)) continue;
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    page.on('pageerror', e => errs.push('pageerror: ' + e.message));
    await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load' });
    await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
    if (/vat-lieu/.test(hash)) { await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 }); await page.waitForTimeout(2500); }
    await page.waitForTimeout(1000);
    await page.evaluate(([p, t]) => window.__hqDebug.look(p, t), [p, t]);
    await page.waitForTimeout(1200);
    await page.screenshot({ path: path.join(out, name + '.png') });
    console.log(name, 'errs', errs.length, errs.slice(0, 3).join(' | '));
    tot += errs.length;
    await ctx.close();
  }
  console.log('TOTAL errors', tot);
  await browser.close();
})();
