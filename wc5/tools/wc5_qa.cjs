// WC5 stage QA – screenshots + console errors (node + playwright).
// Usage: node wc5_qa.cjs <base-url> <out-dir> [only-prefix]
//   base-url e.g. http://127.0.0.1:8816/   out-dir e.g. ../shots3d
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2] || 'http://127.0.0.1:8816/';
const out = process.argv[3] || '.';
const only = process.argv[4] || '';

const DESK = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true };

async function shot(browser, name, prof, hash, opt) {
  if (only && !name.startsWith(only)) return null;
  opt = opt || {};
  const ctx = await browser.newContext(Object.assign({ colorScheme: opt.dark ? 'dark' : 'light' }, prof));
  const page = await ctx.newPage();
  const errs = [];
  page.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/GL Driver Message|GPU stall/.test(m.text())) errs.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));
  page.on('requestfailed', r => errs.push('requestfailed: ' + r.url()));
  page.on('response', r => { if (r.status() >= 400) errs.push('http ' + r.status() + ' ' + r.url()); });
  await page.goto(base + 'index.html?debug' + (hash ? '#' + hash : ''), { waitUntil: 'load' });
  await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
  if (/vat-lieu/.test(hash || '') || opt.vl) {
    if (opt.vl && !/vat-lieu/.test(hash || '')) await page.click('[data-mode="vl"]');
    await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 });
    await page.waitForTimeout(2500);
  }
  await page.waitForTimeout(opt.wait || 1500);
  if (opt.act) await opt.act(page);
  const file = path.join(out, (process.env.PREFIX || 'stage_') + name + '.png');
  await page.screenshot({ path: file });
  const info = await page.evaluate(() => ({ title: document.getElementById('vtName').textContent + ' | ' + document.getElementById('vtSub').textContent,
    notes: [...document.querySelectorAll('#caption .warn')].filter(n => !n.hidden).map(n => n.textContent).join(' / '),
    card: document.getElementById('info').hidden ? '' : document.getElementById('info').innerText.slice(0, 600),
    hscroll: document.documentElement.scrollWidth > window.innerWidth }));
  await ctx.close();
  console.log(JSON.stringify({ name, errs, ...info }));
  return { name, errs, info };
}

async function tapAt(page, x, y) { await page.mouse.click(x, y); await page.waitForTimeout(500); }

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME || '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const L = [];
  const S = (...a) => shot(browser, ...a).then(r => r && L.push(r));
  await S('d_default', DESK, '');
  await S('d_wc-moi', DESK, 'wc-moi');
  await S('d_wc-moi-t2', DESK, 'wc-moi-t2');
  for (const k of ['a', 'b', 'd', 'e', 'g']) {
    await S('d_wc-' + k, DESK, 'wc-' + k);
    await S('d_wc-' + k + '_vl', DESK, 'wc-' + k + '-vat-lieu');
    await S('m_wc-' + k, PHONE, 'wc-' + k);
    await S('m_wc-' + k + '_vl', PHONE, 'wc-' + k + '-vat-lieu');
  }
  await S('m_default', PHONE, '');
  await S('m_wc-g_vl_dark', PHONE, 'wc-g-vat-lieu', { dark: true });
  await S('m_wc-moi_vl', PHONE, 'wc-moi-vat-lieu');
  await S('m_hash_wc-moi-t2-vat-lieu', PHONE, 'wc-moi-t2-vat-lieu');
  await S('d_hash_mb-wc-moi-t2-vat-lieu', DESK, 'mat-bang-wc-moi-t2-vat-lieu');
  await S('m_wc-e_chipoff', PHONE, 'wc-e', { act: async p => { await p.evaluate(() => document.querySelector('.chip[data-layer="wc5"]').click()); await p.waitForTimeout(800); } });
  await S('d_vl_then_wcb', DESK, '', { vl: true, act: async p => { await p.evaluate(() => [...document.querySelectorAll('#wc5Nav .btn')].find(b => b.textContent === 'WC B').click()); await p.waitForTimeout(1500); } });
  await S('m_wc-moi_dark', PHONE, 'wc-moi', { dark: true });
  await S('d_wc-e_dark_vl', DESK, 'wc-e-vat-lieu', { dark: true });
  await S('d_wc-a_off', DESK, 'wc-a', { act: async p => { await p.evaluate(() => document.querySelector('.chip[data-layer="wc5"]').click()); await p.waitForTimeout(800); } });
  await S('d_plan_t2', DESK, 'mat-bang-wc-moi-t2');
  await S('d_plan_t3_vl', DESK, 'mat-bang-vat-lieu-wc-moi-t3');
  const tap = (x, y) => async p => { await p.mouse.click(x, y); await p.waitForTimeout(700); };
  // taps on the NEW parts (R4: WC B is kept as is → taps moved to #wc-a; the old B toilet is tapped once to check its old card)
  await S('d_tap_toilet', DESK, 'wc-a', { act: tap(495, 395) });
  await S('d_tap_basin', DESK, 'wc-a', { act: tap(610, 575) });
  await S('d_tap_tile', DESK, 'wc-a', { act: tap(520, 720) });
  await S('d_tap_tile_vl', DESK, 'wc-a-vat-lieu', { act: tap(520, 720) });
  await S('m_tap_toilet', PHONE, 'wc-a', { act: async p => { await p.touchscreen.tap(159, 343); await p.waitForTimeout(700); } });
  await S('d_tap_wcb_old', DESK, 'wc-b', { act: tap(440, 585) });
  await S('d_wc-b_mep', DESK, 'wc-b', { act: async p => { await p.evaluate(() => document.querySelector('.chip[data-layer="mep_thoat_dx"]').click()); await p.waitForTimeout(800); } });
  await S('m_wc-b_mep', PHONE, 'wc-b', { act: async p => { await p.evaluate(() => document.querySelector('.chip[data-layer="mep_thoat_dx"]').click()); await p.waitForTimeout(800); } });
  await S('d_dexuat', DESK, 'de-xuat-dien-nuoc');
  await S('d_dexuat_t3', DESK, 'de-xuat-dien-nuoc-t3', { act: async p => { await p.evaluate(() => document.getElementById('moreBtn').click()); } });
  console.log('TOTAL errors', L.reduce((s, r) => s + r.errs.length, 0));
  await browser.close();
})();
