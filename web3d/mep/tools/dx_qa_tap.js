// MEP-DX QA 24/11/2026 – tap-card checks on the live viewer (Playwright MCP browser_run_code_unsafe, filename):
// phone 390×844 (DPR 3, touch) plan T3 with the proposal on, real touch tap on a smoke detector → card "ĐỀ XUẤT"
// (mep/shots/dx/dx_phone.png); desktop plan T2 mouse click on a K1 drain item + a 2023 item with the 2023 layer on.
async (page) => {
  const OUT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/shots/dx/';
  const BASE = 'http://127.0.0.1:8800/';
  const br = page.context().browser();
  const res = {};
  // world (x, y) → screen via the grid bubbles (works for the desktop plan and the rotated phone "map" plan)
  const proj = async (p, x, y) => p.evaluate(({ x, y }) => {
    const lab = t => [...document.querySelectorAll('div,span')].filter(e => e.children.length === 0 && e.textContent.trim() === t && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().width < 60).map(e => { const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; });
    const line = t => { const L = lab(t); return Math.abs(L[0][0] - L[1][0]) < 3 ? ['x', L[0][0]] : ['y', L[0][1]]; };
    const g0 = line('1*'), g5 = line('5'), gC = line('C'), gA = line('A'), P = { x: 0, y: 0 };
    P[g0[0]] = g0[1] + (g5[1] - g0[1]) * x / 20;
    P[gC[0]] = gC[1] + (gA[1] - gC[1]) * (-y / 10);
    return P;
  }, { x, y });
  const card = p => p.evaluate(() => { const i = document.querySelector('#info'); return i.hidden ? null : { title: i.querySelector('.i-title') && i.querySelector('.i-title').textContent, text: i.innerText.slice(0, 700) }; });

  // --- phone
  {
    const ctx = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, reducedMotion: 'reduce' });
    const p = await ctx.newPage(); const errs = [];
    p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
    p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-de-xuat-t3');
    await p.waitForTimeout(3200);
    const q = await proj(p, 2.2, -5.95);          // dx-dien-102 đầu báo khói – khách + ăn E (ceiling +10,9: hidden before the QA fix)
    await p.touchscreen.tap(q.x, q.y);
    await p.waitForTimeout(700);
    res.phone = { at: q, card: await card(p), scrollW: await p.evaluate(() => document.documentElement.scrollWidth), errs };
    await p.screenshot({ path: OUT + 'dx_phone.png' });
    await ctx.close();
  }
  // --- desktop
  {
    const ctx = await br.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
    const p = await ctx.newPage(); const errs = [];
    p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
    p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-t2');
    await p.waitForTimeout(2600);
    await p.getByRole('button', { name: 'Thoát nước đề xuất', exact: true }).click();
    await p.waitForTimeout(500);
    let q = await proj(p, 0.37, -4.12);          // dx-thoat-95 lõi khoan K2 (under a "trần thả" before the QA fix)
    await p.mouse.click(q.x, q.y); await p.waitForTimeout(500);
    res.desk_dx = { card: await card(p) };
    await p.screenshot({ path: '/private/tmp/claude-501/-Users-tuongnm7-tmux-cc-workspace-amy-c0d0a51f19026395/79c7e323-8255-486f-abbf-dfe0c3b592d6/scratchpad/tap_desk_dx.png' });
    // 2023 layer: T1 plan, Thoát nước 2023, click the TP1 stack at 1*/A
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-t1');
    await p.waitForTimeout(2600);
    await p.getByRole('button', { name: 'Thoát nước 2023', exact: true }).click();
    await p.waitForTimeout(500);
    q = await proj(p, 0.328, -9.806);
    await p.mouse.click(q.x, q.y); await p.waitForTimeout(500);
    res.desk_2023 = { card: await card(p) };
    res.desk_errs = errs;
    await ctx.close();
  }
  return JSON.stringify(res, null, 1);
}
