async (page) => {
  // MEP-DX QA 24/11/2026 pick test: needs pts.json (dx_qa_points.py OUT) served at http://127.0.0.1:8824/pts.json; result → window.__qa
  // of the main tab (save with browser_evaluate filename), classify with dx_qa_pick_analyse.py. window.__qaBase = viewer URL.
  const SHOT = null;
  const ctx = page.context();
  const BASE = (await page.evaluate(() => window.__qaBase || 'http://127.0.0.1:8800/'));
  for (const pg of ctx.pages()) if (pg !== page) await pg.close();
  const tp = await ctx.newPage();
  await tp.goto('http://127.0.0.1:8824/pts.json');
  const PTS = JSON.parse(await tp.evaluate(() => document.body.innerText));
  await tp.close();
  const p = await ctx.newPage();
  await p.emulateMedia({ reducedMotion: 'reduce' });
  await p.setViewportSize({ width: 1600, height: 1000 });
  const errs = [];
  p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  const SYS = { dien_dx: 'Điện đề xuất', cap_dx: 'Cấp nước đề xuất', thoat_dx: 'Thoát nước đề xuất', dh_dx: 'Điều hòa đề xuất' };
  const out = {};
  for (const F of ["T2","T3","MAI"]) {
    for (const s of Object.keys(SYS)) {
      await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-' + F.toLowerCase());
      await p.waitForTimeout(2500);
      await p.getByRole('button', { name: SYS[s], exact: true }).click();
      await p.waitForTimeout(700);
      const pts = PTS.filter(q => q.fl === F && q.sys === s);
      if (SHOT) await p.screenshot({ path: SHOT + F + '_' + s + '.png' });
      const r = await p.evaluate(({ pts }) => {
        const lab = t => [...document.querySelectorAll('div,span')].filter(e => e.children.length === 0 && e.textContent.trim() === t && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().width < 60).map(e => { const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; });
        const g0 = lab('1*'), g5 = lab('5'), gC = lab('C'), gA = lab('A');
        if (!g0.length || !g5.length || !gC.length || !gA.length) return { err: 'grid labels not found', n: [g0.length, g5.length, gC.length, gA.length] };
        const X0 = g0[0][0], X5 = g5[0][0], YC = gC[0][1], YA = gA[0][1];
        const sx = x => X0 + (X5 - X0) * x / 20, sy = y => YC + (YA - YC) * (y / -10);
        const cv = document.querySelector('canvas'), info = document.querySelector('#info');
        const norm = t => String(t).replace(/(\d)\.(\d)/g, '$1,$2').replace(/\s+/g, ' ').trim();
        const res = { ok: 0, other: [], none: [], map: [X0, X5, YC, YA] };
        for (const q of pts) {
          const X = sx(q.x), Y = sy(q.y);
          const ev = (t) => cv.dispatchEvent(new PointerEvent(t, { clientX: X, clientY: Y, isPrimary: true, pointerType: 'mouse', pointerId: 1, bubbles: true }));
          ev('pointerdown'); ev('pointerup');
          const h = info.hidden ? null : info.querySelector('.i-title');
          const t = h ? h.childNodes[0].textContent : null;
          const tag = h ? h.textContent.includes('ĐỀ XUẤT') : false;
          if (t === null) res.none.push([q.ref, q.x, q.y]);
          else if (norm(t) === norm(q.name)) { res.ok++; if (!tag) res.other.push('NO TAG ' + q.ref); }
          else res.other.push([q.ref, q.x, q.y, t]);
        }
        return res;
      }, { pts });
      out[F + '/' + s] = { n: pts.length, ...r };
    }
  }
  await p.close();
  await page.evaluate(d => { window.__qa = d; }, JSON.stringify({ out, errs }));
  return JSON.stringify({ errs, sum: Object.fromEntries(Object.entries(out).map(([k, v]) => [k, [v.n, v.ok, v.other.length, v.none.length]])) });
}
