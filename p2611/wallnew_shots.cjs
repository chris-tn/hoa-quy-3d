// Overview shots of the WALLNEW block (default framing, legend panel, VL legend): node wallnew_shots.cjs <base-url> <out-dir>
const { chromium } = require(process.env.PW || 'playwright');
const path = require('path');
const base = process.argv[2] || 'http://127.0.0.1:8897/', out = process.argv[3] || '.';
const DESK = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
(async () => {
  const browser = await chromium.launch({ executablePath: '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let errs = 0;
  for (const [name, hash, dark, act] of [
    ['o_t3', 'tuong-moi-t3', false], ['o_t3_dark', 'tuong-moi-t3', true], ['o_t1', 'tuong-moi-t1', false],
    ['o_all_dark', 'tuong-moi', true], ['o_vl_t3', 'vat-lieu-tuong-moi-t3', false], ['o_vl_t3_dark', 'vat-lieu-tuong-moi-t3', true],
    ['o_legend_kc', 'tuong-moi-t2', false, 'legend'], ['o_legend_vl', 'vat-lieu-tuong-moi-t2', false, 'legend'], ['o_legend_kc_dark', 'mat-bang-tuong-moi-t3', true, 'legend'],
    ['o_plan_t1', 'mat-bang-tuong-moi-t1', false], ['o_plan_t3_vl', 'mat-bang-vat-lieu-tuong-moi-t3', false]]) {
    const ctx = await browser.newContext(Object.assign({ colorScheme: dark ? 'dark' : 'light' }, DESK));
    const page = await ctx.newPage(), E = [];
    page.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/GL Driver Message|GPU stall/.test(m.text())) E.push(m.text()); });
    page.on('pageerror', e => E.push('pageerror: ' + e.message));
    await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load' });
    await page.waitForFunction(() => document.getElementById('loading').hidden, null, { timeout: 30000 });
    if (/vat-lieu/.test(hash)) { await page.waitForFunction(() => window.__hqDebug.info().matReady, null, { timeout: 30000 }); await page.waitForTimeout(3000); }
    await page.waitForTimeout(1800);
    if (act === 'legend') { await page.evaluate(() => { const s = document.getElementById('legend').closest('.sec'); s.scrollIntoView({ block: 'start' }); }); await page.waitForTimeout(400); }
    await page.screenshot({ path: path.join(out, name + '.png') });
    console.log(name, '#' + hash, 'errs', E.length, E.slice(0, 2).join(' | '));
    errs += E.length;
    await ctx.close();
  }
  console.log('TOTAL errors', errs);
  await browser.close();
})();
