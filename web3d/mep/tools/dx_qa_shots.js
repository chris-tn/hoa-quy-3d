// MEP-DX QA 24/11/2026 – screenshots of the proposal layers on the live default viewer (http://127.0.0.1:8800/), run with the
// Playwright MCP browser_run_code_unsafe (filename). Writes mep/shots/dx/*.png (1600×1000 css, DPR 2). window.__qaOnly (main tab)
// = list of shot names to limit the run.
async (page) => {
  const OUT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/shots/dx/';
  const BASE = 'http://127.0.0.1:8800/';
  const only = await page.evaluate(() => window.__qaOnly || null);
  const want = n => !only || only.includes(n);
  const br = page.context().browser();
  const ctx = await br.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
  const p = await ctx.newPage();
  const errs = [];
  p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
  p.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  const SYS = { dien: 'Điện đề xuất', cap: 'Cấp nước đề xuất', thoat: 'Thoát nước đề xuất', dh: 'Điều hòa đề xuất' };
  const done = [];
  // zoom the plan (wheel steps about the fitted centre) and pan by (dx, dy) css px with a right-drag
  async function zoomPan(steps, dx, dy) {
    const cx = 620, cy = 520;
    await p.mouse.move(cx, cy);
    for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, -120); await p.waitForTimeout(60); }
    if (dx || dy) {
      await p.mouse.move(cx, cy); await p.mouse.down({ button: 'right' });
      for (let k = 1; k <= 10; k++) { await p.mouse.move(cx + dx * k / 10, cy + dy * k / 10); await p.waitForTimeout(20); }
      await p.mouse.up({ button: 'right' });
    }
    await p.waitForTimeout(600);
  }
  async function plan(F, s, name) {
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-' + F.toLowerCase());
    await p.waitForTimeout(2600);
    for (const k of s) await p.getByRole('button', { name: SYS[k], exact: true }).click();
    await p.waitForTimeout(500);
    await zoomPan(4, 75, -15);
    await p.screenshot({ path: OUT + name, clip: { x: 0, y: 56, width: 1245, height: 944 } });
    done.push(name);
  }
  for (const F of ['T2', 'T3']) for (const s of ['cap', 'thoat', 'dien', 'dh']) {
    const n = 'dx_' + F + '_' + s + '.png';
    if (want(n)) await plan(F, [s], n);
  }
  if (want('dx_MAI.png')) {   // roof: tank + meter cage, outdoor units, vents, rain – all four proposal layers
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-de-xuat-mai');
    await p.waitForTimeout(2600);
    for (const k of ['Nội thất', 'Màu sàn theo căn']) await p.getByRole('button', { name: k, exact: true }).click();   // less T3 clutter under the see-through roof
    await p.waitForTimeout(400);
    await zoomPan(4, 75, -15);
    await p.screenshot({ path: OUT + 'dx_MAI.png', clip: { x: 0, y: 56, width: 1245, height: 944 } });
    done.push('dx_MAI.png');
  }
  if (want('dx_3d_all.png')) {   // 3D, all four proposal layers, ghost on, camera on T2–T3 from the rear-west corner (1*/A side)
    await p.goto(BASE + 'index.html?debug&r=' + Date.now() + '#de-xuat-dien-nuoc');
    await p.waitForTimeout(3000);
    await p.evaluate(() => window.__hqDebug.look([-9.5, -22.5, 15.5], [8.2, -5.0, 6.6]));
    await p.waitForTimeout(900);
    await p.screenshot({ path: OUT + 'dx_3d_all.png', clip: { x: 0, y: 56, width: 1245, height: 944 } });
    done.push('dx_3d_all.png');
  }
  await ctx.close();
  await page.evaluate(d => { window.__qaShots = d; }, JSON.stringify({ done, errs }));
  return JSON.stringify({ done, errs });
}
