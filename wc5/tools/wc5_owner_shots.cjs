// WC5 – owner screenshots of the live viewer (phone portrait, Vật liệu, light theme). Raw PNGs only; wc5_owner_compose.py
// assembles WC_<X>_3d.png (WC view + threshold inset) and WC_tong_3d.png (tầng 2 + tầng 3 overviews).
// Usage: node wc5_owner_shots.cjs <base-url> <raw-dir>
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2] || 'http://127.0.0.1:8800/';
const out = process.argv[3] || '.';
// threshold (ngạch) centre, floor level outside, outward direction of the door
const TH = {
  a: { c: [2.80, -4.425], z: 3.6, n: [1, 0] }, b: { c: [1.85, -8.40], z: 3.6, n: [1, 0] },
  d: { c: [2.42, -4.00], z: 7.2, n: [1, 0] }, e: { c: [5.71, -7.30], z: 7.2, n: [0, 1] }, g: { c: [8.85, -8.75], z: 7.2, n: [1, 0] },
};
const HIDE = '.bar,#caption,#panel,#loading,#info,#vt,#modeSeg,#modeSt,#scalebar,.lb{visibility:hidden!important}';
const K = { a: 1.12, b: 1.1, d: 1.12, e: 1.12, g: 1.08 };   // camera pulled in along the view direction (phone fit leaves the WC small)

async function open(browser, w, h, hash, errs) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, colorScheme: 'light', reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await page.goto(base + 'index.html?debug#' + hash, { waitUntil: 'load' });
  await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
  await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  await page.evaluate(async () => { window.__wcViews = (await (await fetch('scene.json')).json()).views; });
  return { ctx, page };
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const errs = [];
  for (const k of (process.env.ONLY_OVERVIEW ? [] : Object.keys(TH))) {
    // 1. the WC view as the owner opens it (#wc-x-vat-lieu); title box kept, other chrome hidden
    let { ctx, page } = await open(browser, 360, 393, 'wc-' + k + '-vat-lieu', errs);
    await page.addStyleTag({ content: HIDE });
    await page.evaluate(([id, kk]) => {
      const v = window.__wcViews.find(q => q.id === id), t = v.target, p = v.pos;
      const tt = [t[0], t[1], t[2] + 0.3];   // aim a bit higher: heater / shower head sit at +2,0 … +2,6
      window.__hqDebug.look([tt[0] + (p[0] - t[0]) * kk, tt[1] + (p[1] - t[1]) * kk, tt[2] + (p[2] - t[2]) * kk], tt);
    }, ['wc-' + k, K[k]]);
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(out, 'raw_' + k + '_main.png') });
    await ctx.close();
    // 2. threshold from outside: no section cut, doors opened 90°, camera in the room outside the WC door
    ({ ctx, page } = await open(browser, 360, 270, 'wc-' + k + '-vat-lieu', errs));
    await page.addStyleTag({ content: HIDE });
    const t = TH[k];
    await page.evaluate(([c, z, n]) => {
      document.querySelector('[data-cut="none"]').click();
      const d = document.getElementById('optDoors'); if (!d.checked) { d.checked = true; d.dispatchEvent(new Event('change')); }
      window.__hqDebug.look([c[0] + n[0] * 1.35, c[1] + n[1] * 1.35, z + 1.15], [c[0] - n[0] * 0.35, c[1] - n[1] * 0.35, z + 0.05]);
    }, [t.c, t.z, t.n]);
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(out, 'raw_' + k + '_nguong.png') });
    await ctx.close();
  }
  for (const [id, f, p, t] of [['wc-moi-t2-vat-lieu', 'raw_t2.png', [-0.9, -6.85, 12.6], [1.6, -6.85, 3.6]], ['wc-moi-vat-lieu', 'raw_t3.png', [4.45, -3.3, 18.2], [4.45, -6.7, 7.2]]]) {
    const { ctx, page } = await open(browser, 360, 200, id, errs);
    await page.addStyleTag({ content: HIDE.replace(',.lb', '') });
    if (p) await page.evaluate(([p, t]) => window.__hqDebug.look(p, t), [p, t]);
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(out, f) });
    await ctx.close();
  }
  console.log('errors', errs.length, errs.slice(0, 5));
  await browser.close();
})();
