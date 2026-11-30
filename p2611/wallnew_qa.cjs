// QA of the 26/11 WALLNEW block (tường mới cam / tường cũ xám): node wallnew_qa.cjs <base-url> <out-dir> [only-prefix]
//   rev 2 (26/11 evening): WC close-ups OFF by default, steel dark while ON, new walls #E8873A (+ emissive), plan key beside the scale bar
//   (pixel parity with live / WC views / steel colours: scratchpad qa2/fix_qa.cjs)
//   base-url = a temporary static server on the STAGE (e.g. http://127.0.0.1:8897/), never the live site.
// Per case: console errors, switch / mode state, legend + caption, and pixel colours of walls picked on screen
// (wall face points from scene.json → __hqWN.probe → the tap there must hit that wall → colour of the screenshot pixel).
const PW = process.env.PW || 'playwright';
const { chromium } = require(PW);
const path = require('path');
const base = process.argv[2] || 'http://127.0.0.1:8897/';
const out = process.argv[3] || '.';
const only = process.argv[4] || '';
const DESK = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true };
const FZ = { T1: 0, T2: 3.6, T3: 7.2 };
let WALLS = null;

// candidate points: centre of each wall piece face (both faces, 5 mm out), or the plan cut cap centre (plan view)
function cands(floors, plan) {
  const P = [];
  for (const o of WALLS) {
    if (o.mat === 'glass' || !floors.includes(o.fl)) continue;
    for (const q of o.h || []) {
      const [a, s0, s1, p0, p1, zb0, zb1, zt0, zt1] = q, sm = (s0 + s1) / 2;
      const pt = (s, p, z) => (a === 0 ? [s, p, z] : [p, s, z]);
      if (plan) {
        const zc = FZ[o.fl] + 1.2;
        if (Math.max(zb0, zb1) < zc && Math.min(zt0, zt1) > zc) P.push({ id: o.id, ref: o.ref, fl: o.fl, x: pt(sm, (p0 + p1) / 2, zc - 0.003) });
        continue;
      }
      const zm = (Math.min(zb0, zb1) + Math.max(zt0, zt1)) / 2;
      for (const p of [p0 - 0.005, p1 + 0.005]) P.push({ id: o.id, ref: o.ref, fl: o.fl, x: pt(sm, p, zm) });
    }
  }
  return P;
}
const cls = c => { const [r, g, b] = c, mx = Math.max(r, g, b), mn = Math.min(r, g, b);   // by hue: shaded orange stays orange
  if (mx < 100) return 'dark';   // thin object in front (railing bars) / back face: not judged
  return r > g + 18 && g > b + 10 && r - b > 40 ? 'orange' : mx - mn < 34 ? (mn > 200 ? 'white' : 'grey') : 'other'; };

async function run(browser, name, prof, hash, opt) {
  if (only && !name.startsWith(only)) return null;
  opt = opt || {};
  const ctx = await browser.newContext(Object.assign({ colorScheme: opt.dark ? 'dark' : 'light' }, prof));
  const page = await ctx.newPage();
  const errs = [];
  page.on('console', m => { if ((m.type() === 'error' || m.type() === 'warning') && !/GL Driver Message|GPU stall|swiftshader|WebGL/i.test(m.text())) errs.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));
  page.on('requestfailed', r => errs.push('requestfailed: ' + r.url()));
  page.on('response', r => { if (r.status() >= 400) errs.push('http ' + r.status() + ' ' + r.url()); });
  await page.goto(base + 'index.html?debug' + (hash ? '#' + hash : ''), { waitUntil: 'load' });
  await page.waitForFunction(() => document.getElementById('loading') && document.getElementById('loading').hidden, null, { timeout: 30000 });
  if (/vat-lieu/.test(hash || '')) { await page.waitForFunction(() => window.__hqDebug && window.__hqDebug.info().matReady, null, { timeout: 30000 }); await page.waitForTimeout(2500); }
  await page.waitForTimeout(1200);
  const res = { name, hash, errs, steps: [] };
  const step = async (label, o) => {   // o: { look:[p,t], floors, plan, expect:{wall_new, wall_old}, shot }
    o = o || {};
    if (o.look) { await page.evaluate(([p, t]) => window.__hqDebug.look(p, t), o.look); await page.waitForTimeout(900); }
    const st = await page.evaluate(() => ({ s: window.__hqWN.state(), sw: !!(document.getElementById('optWallNew') || {}).checked,
      cap: !(document.getElementById('wnCap') || { hidden: true }).hidden,
      leg: [...document.querySelectorAll('#legend li')].slice(0, 3).map(l => l.textContent),
      mleg: document.getElementById('mlegend').hidden ? '' : (document.querySelector('#mlegend .mg') || {}).textContent || '',
      chipOld: (document.querySelector('.chip[data-layer="old"] .sw') || {}).style.background, chipAlc: (document.querySelector('.chip[data-layer="alc"] .sw') || {}).style.background,
      painted: window.__hqWN.buckets().filter(b => !b.M).every(b => b.painted), anyPainted: window.__hqWN.buckets().some(b => b.painted),
      dpr: window.devicePixelRatio, W: innerWidth, H: innerHeight, card: document.getElementById('info').hidden ? '' : document.getElementById('info').innerText.replace(/\s+/g, ' ').slice(0, 260),
      hscroll: document.documentElement.scrollWidth > innerWidth }));
    const file = path.join(out, name + (label ? '_' + label : '') + '.png');
    let samples = null;
    if (o.floors) {
      const C = cands(o.floors, o.plan);
      const hits = await page.evaluate(([C, plan]) => {
        const W = innerWidth, H = innerHeight, desk = W >= 860, out = { wall_new: [], wall_old: [] }, seen = new Set();
        for (const c of C) {
          const pr = window.__hqWN.probe(...c.x);
          if (!pr || pr.id !== c.id || !out[pr.cls] || seen.has(c.id)) continue;
          if (pr.sx < 8 || pr.sy < 120 || pr.sx > (desk ? W - 380 : W - 8) || pr.sy > H - (desk ? 60 : 150)) continue;
          if (out[pr.cls].length >= 6) continue;
          seen.add(c.id); out[pr.cls].push({ ref: c.ref, sx: pr.sx, sy: pr.sy, M: pr.M, layer: pr.layer });
        }
        return out;
      }, [C, !!o.plan]);
      const buf = await page.screenshot({ path: file });
      const pts = [...hits.wall_new, ...hits.wall_old];
      const cols = await page.evaluate(async ([b64, pts]) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0); const k = devicePixelRatio;
        return pts.map(p => { const d = g.getImageData(Math.round(p.sx * k) - 1, Math.round(p.sy * k) - 1, 3, 3).data, px = [];   // 3×3, the pixel of median brightness
          for (let i = 0; i < d.length; i += 4) px.push([d[i], d[i + 1], d[i + 2]]);
          px.sort((u, v) => (u[0] + u[1] + u[2]) - (v[0] + v[1] + v[2])); return px[4]; });
      }, [buf.toString('base64'), pts]);
      pts.forEach((p, i) => { p.rgb = cols[i]; p.c = cls(cols[i]); });
      samples = {};
      for (const k of ['wall_new', 'wall_old']) {
        const L = hits[k].filter(p => p.c !== 'dark'), want = (o.expect || {})[k];
        const n = L.filter(p => !want || (Array.isArray(want) ? want.includes(p.c) : p.c === want)).length;
        samples[k] = { n: L.length, ok: n, want: want || null, pts: L.map(p => p.ref + (p.M ? '(VL)' : '') + ' ' + p.c + ' ' + p.rgb.join(',') + ' @' + Math.round(p.sx) + ',' + Math.round(p.sy)) };
        if (want && (!L.length || n < Math.ceil(L.length * 0.75))) res.fail = (res.fail || []).concat(label + ': ' + k + ' expected ' + want + ' (' + n + '/' + L.length + ')');
      }
    } else await page.screenshot({ path: file });
    for (const [k, v] of Object.entries(o.state || {})) if (st.s[k] !== v) res.fail = (res.fail || []).concat(label + ': state.' + k + ' = ' + st.s[k] + ' (want ' + v + ')');
    if (o.check) { const m = o.check(st); if (m) res.fail = (res.fail || []).concat(label + ': ' + m); }
    if (st.hscroll) res.fail = (res.fail || []).concat(label + ': horizontal scroll');
    res.steps.push({ label, st, samples });
  };
  await opt.act(page, step);
  res.counts = await page.evaluate(() => window.__hqWN.counts());
  await ctx.close();
  if (errs.length) res.fail = (res.fail || []).concat('console errors: ' + errs.length);
  console.log(JSON.stringify(res));
  return res;
}
const click = (sel, ms) => async p => { await p.evaluate(s => document.querySelector(s).click(), sel); await p.waitForTimeout(ms || 900); };
const EAST = [[8, 14, 7.5], [8, -5, 5.2]];          // camera east of the house (party wall y = 0): T1/T2 old brick, T3 parapet + ALC above
const EAST3 = [[8, 9.5, 10.5], [8, -5, 8.4]];       // T3 only (upper floors hidden)
const IN3 = [[13.5, -1.2, 10.2], [4.5, -6.5, 7.2]];  // T3 from above the front, inside walls (all new)
const IN2 = [[12.5, -1.0, 7.8], [4.0, -5.5, 3.6]];   // T2 from above the front (upper floors hidden)
const KC_ON = { wall_new: 'orange', wall_old: 'grey' }, KC_OFF = { wall_new: ['white', 'grey'], wall_old: 'grey' };
const legOn = st => /^Tường xây mới/.test(st.leg[0] || '') && /^Tường cũ giữ lại/.test(st.leg[1] || '') ? '' : 'legend not new/old: ' + st.leg.join(' / ');
const legOff = st => /^Tường gạch hiện hữu/.test(st.leg[0] || '') ? '' : 'legend not restored: ' + st.leg.join(' / ');

(async () => {
  WALLS = (await (await fetch(base + 'scene.json')).json()).walls;
  const browser = await chromium.launch({ executablePath: process.env.CHROME || '/Users/tuongnm7/Library/Caches/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-mac-arm64/chrome-headless-shell', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const R = [];
  const S = (...a) => run(browser, ...a).then(r => r && R.push(r));
  // 1. default (Kết cấu, no hash): ON; toggle off / on; pReset; mode switch → VL default OFF → back to KC ON
  await S('d_default', DESK, '', { act: async (p, step) => {
    await step('start', { state: { on: true, mode: 'kc' }, check: st => (st.sw && st.cap && st.painted ? '' : 'switch/caption/paint not on') || legOn(st) });
    await step('east', { look: EAST, floors: ['T1', 'T2', 'T3'], expect: KC_ON });
    await click('#optWallNew')(p);
    await step('east_off', { floors: ['T1', 'T2', 'T3'], expect: KC_OFF, state: { on: false, kc: false }, check: st => (!st.sw && !st.cap && !st.anyPainted ? '' : 'not off') || legOff(st) });
    await click('#optWallNew')(p);
    await step('east_on_again', { floors: ['T1', 'T2', 'T3'], expect: KC_ON, state: { on: true } });
    await click('#optWallNew')(p);
    await click('#pReset')(p, 1500);
    await step('after_reset', { state: { on: true, kc: true, vl: false }, check: st => st.sw && st.cap ? '' : 'reset did not turn it on' });
    await p.click('[data-mode="vl"]'); await p.waitForFunction(() => window.__hqDebug.info().matReady && window.__hqWN.state().mode === 'vl', null, { timeout: 30000 }); await p.waitForTimeout(2500);
    await step('vl_default', { look: EAST, floors: ['T1', 'T2', 'T3'], state: { on: false, mode: 'vl' }, check: st => !st.sw && !st.cap ? '' : 'VL default not off' });
    await p.click('[data-mode="kc"]'); await p.waitForTimeout(1200);
    await step('kc_back', { floors: ['T1', 'T2', 'T3'], expect: KC_ON, state: { on: true, mode: 'kc' } });
  } });
  // 2. #tuong-moi-t3 (T3 only): parapet old grey, ALC above orange; light + dark
  for (const dark of [false, true]) await S('d_tuong-moi-t3' + (dark ? '_dark' : ''), DESK, 'tuong-moi-t3', { dark, act: async (p, step) => {
    await step('east', { look: EAST3, floors: ['T3'], expect: KC_ON, state: { on: true, floor: 'T3', view: '3d' } });
    await step('inside', { look: IN3, floors: ['T3'], expect: { wall_new: 'orange' } });
  } });
  await S('d_tuong-moi', DESK, 'tuong-moi', { act: async (p, step) => { await step('start', { state: { on: true, kc: true, vl: true, floor: 'all' }, check: legOn }); } });
  // 3. plan T2 with #mat-bang-tuong-moi-t2: poché caps orange / dark grey; then toggle off
  await S('d_mat-bang-tuong-moi-t2', DESK, 'mat-bang-tuong-moi-t2', { act: async (p, step) => {
    await step('plan', { floors: ['T2'], plan: true, expect: { wall_new: 'orange', wall_old: 'grey' }, state: { on: true, floor: 'T2', view: 'plan' } });
    await click('#optWallNew')(p);
    await step('plan_off', { floors: ['T2'], plan: true, expect: { wall_new: ['grey', 'white', 'other'], wall_old: 'grey' }, state: { on: false } });
  } });
  await S('d_mat-bang-tuong-moi-t3_dark', DESK, 'mat-bang-tuong-moi-t3', { dark: true, act: async (p, step) => {
    await step('plan', { floors: ['T3'], plan: true, expect: { wall_new: 'orange' }, state: { on: true, floor: 'T3', view: 'plan' } });   // T3 parapets (old) end below the cut
  } });
  // 4. #vat-lieu-t2: VL default OFF (finishes) → switch ON (2 colours, KC wall meshes) → legend group → demo layer line → OFF
  await S('d_vat-lieu-t2', DESK, 'vat-lieu-t2', { act: async (p, step) => {
    await step('off', { look: IN2, floors: ['T2'], state: { on: false, mode: 'vl', floor: 'T2' }, check: st => !st.mleg.startsWith('Tường mới') ? '' : 'VL legend shows new/old while off' });
    await click('#optWallNew')(p, 1200);
    await step('on', { floors: ['T2'], expect: KC_ON, state: { on: true, vl: true, kc: true }, check: st => st.mleg === 'Tường mới / cũ' && st.cap ? '' : 'VL legend group / caption missing' });
    await click('.chip[data-layer="demo"]')(p, 1200);
    await step('on_demo', { check: st => '' });
    const demoLine = await p.evaluate(() => /Phần phá dỡ/.test(document.getElementById('mlegend').textContent));
    if (!demoLine) console.log('WARN demo line missing in VL legend');
    await click('.chip[data-layer="demo"]')(p, 800);
    await click('#optWallNew')(p, 1200);
    await step('off_again', { floors: ['T2'], state: { on: false }, check: st => !st.mleg.startsWith('Tường mới') && !st.cap ? '' : 'VL legend / caption not removed' });
  } });
  await S('d_vat-lieu-tuong-moi-t3', DESK, 'vat-lieu-tuong-moi-t3', { act: async (p, step) => {
    await step('on', { look: EAST3, floors: ['T3'], expect: KC_ON, state: { on: true, mode: 'vl', floor: 'T3' } });
    await step('inside', { look: IN3, floors: ['T3'], expect: { wall_new: 'orange' } });
    await click('#optWallNew')(p, 1200);
    await step('inside_off', { floors: ['T3'], state: { on: false }, check: st => !st.cap && !st.mleg.startsWith('Tường mới') ? '' : 'not off' });
  } });
  // 5. existing hashes keep working
  // WC close-ups keep their 25/11 look: switch OFF by default (wood furniture would blend into orange walls); #…-tuong-moi turns it on
  await S('d_wc-moi', DESK, 'wc-moi', { act: async (p, step) => { await step('start', { state: { on: false, key: 'wc', floor: 'T3' }, check: st => !st.anyPainted && !st.cap ? '' : 'WC view painted' }); } });
  await S('d_wc-a', DESK, 'wc-a', { act: async (p, step) => { await step('start', { state: { on: false, key: 'wc' } });
    await click('#optWallNew')(p, 1200);
    await step('on', { state: { on: true, wc: true, darkSteel: true }, check: st => st.painted ? '' : 'not painted after switching on' });
    await click('.floors button[data-floor="T2"]')(p, 1500);
    await step('t2', { state: { on: true, key: 'kc', floor: 'T2' } }); } });
  await S('d_wc-moi-tuong-moi', DESK, 'wc-moi-tuong-moi', { act: async (p, step) => { await step('start', { state: { on: true, key: 'wc' }, check: st => st.painted ? '' : 'not painted' }); } });
  await S('d_wc-moi_vl', DESK, 'wc-moi-vat-lieu', { act: async (p, step) => { await step('start', { state: { on: false, mode: 'vl' } }); } });
  await S('d_mat-bang-t3', DESK, 'mat-bang-t3', { act: async (p, step) => { await step('start', { state: { on: true, floor: 'T3', view: 'plan' } }); } });
  await S('d_mat-bang-de-xuat-t3', DESK, 'mat-bang-de-xuat-t3', { act: async (p, step) => { await step('start', { state: { on: true, floor: 'T3', view: 'plan' } }); } });
  await S('d_de-xuat-dien-nuoc', DESK, 'de-xuat-dien-nuoc', { act: async (p, step) => { await step('start', { state: { on: true } }); } });
  // 6. tap cards (Kết cấu): a new and an old wall picked through the probe
  await S('d_tap', DESK, 'tuong-moi-t3', { act: async (p, step) => {
    await p.evaluate(([pp, t]) => window.__hqDebug.look(pp, t), EAST3); await p.waitForTimeout(900);
    for (const [ref, want] of [['T3-W01', 'Mới / cũ Xây mới'], ['T3-P02', 'Mới / cũ Hiện hữu – giữ']]) {
      const o = WALLS.find(w => w.ref === ref);
      const pr = await p.evaluate(([o, C]) => C.map(x => window.__hqWN.probe(...x)).find(r => r.id === o.id && r.sx < innerWidth - 380 && r.sy > 120) || null,
        [o, cands([o.fl], false).filter(c => c.id === o.id).map(c => c.x)]);
      if (!pr) { console.log('WARN no tap point for', ref); continue; }
      await p.mouse.click(pr.sx, pr.sy); await p.waitForTimeout(700);
      await step('card_' + ref, { check: st => st.card.indexOf(want) >= 0 ? '' : 'card of ' + ref + ' lacks "' + want + '": ' + st.card });
    }
  } });
  // 7. phone: #tuong-moi-t2 (caption legend), panel open (switch visible), dark
  await S('m_tuong-moi-t2', PHONE, 'tuong-moi-t2', { act: async (p, step) => {
    await step('start', { state: { on: true, floor: 'T2' }, check: st => st.cap ? '' : 'caption legend hidden' });
    await click('#moreBtn')(p, 900);
    await step('panel', {});
  } });
  await S('m_default_dark', PHONE, '', { dark: true, act: async (p, step) => { await step('start', { state: { on: true } }); } });
  await S('m_mat-bang-tuong-moi-t2', PHONE, 'mat-bang-tuong-moi-t2', { act: async (p, step) => { await step('start', { state: { on: true, view: 'plan', floor: 'T2' } }); } });
  await browser.close();
  const fails = R.filter(r => r.fail && r.fail.length);
  console.log('SUMMARY cases', R.length, 'console errors', R.reduce((s, r) => s + r.errs.length, 0), 'failed cases', fails.length);
  for (const r of fails) console.log('FAIL', r.name, r.fail.join(' | '));
})();
