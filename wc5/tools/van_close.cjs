// close-up QA of the 26/11 vanity sets (stage): node van_close.cjs <base> <outdir>
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2], out = process.argv[3];
const SH = process.env.WIDE ? [
  ['D_wide_vl', 'wc-d-vat-lieu', [3.6, -3.9, 9.3], [1.55, -4.85, 8.4]],
  ['E_wide_vl', 'wc-e-vat-lieu', [5.9, -6.0, 9.3], [6.55, -7.76, 8.4]],
] : [
  ['D_front_vl', 'wc-d-vat-lieu', [1.55, -3.70, 8.55], [1.55, -4.90, 8.05]],
  ['D_front', 'wc-d', [1.55, -3.70, 8.55], [1.55, -4.90, 8.05]],
  ['E_front_vl', 'wc-e-vat-lieu', [5.35, -7.70, 8.55], [6.62, -7.76, 8.05]],
  ['D_side_vl', 'wc-d-vat-lieu', [2.25, -3.75, 8.3], [1.4, -4.85, 7.85]],
];
(async () => {
  const browser = await chromium.launch({ executablePath: '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const [name, hash, p, t] of SH) {
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 } });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    page.on('pageerror', e => errs.push('pageerror: ' + e.message));
    await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load' });
    await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
    if (/vat-lieu/.test(hash)) { await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 }); await page.waitForTimeout(2500); }
    await page.waitForTimeout(1200);
    await page.evaluate(([p, t]) => window.__hqDebug.look(p, t), [p, t]);
    await page.waitForTimeout(1200);
    await page.screenshot({ path: path.join(out, 'close_' + name + '.png') });
    if (name === 'D_front') { await page.mouse.click(560, 700); await page.waitForTimeout(800);
      console.log('CARD', (await page.evaluate(() => document.getElementById('info').hidden ? '' : document.getElementById('info').innerText)).slice(0, 1500)); }
    console.log(name, 'errs', errs.length, errs.slice(0, 3).join(' | '));
    await ctx.close();
  }
  await browser.close();
})();
