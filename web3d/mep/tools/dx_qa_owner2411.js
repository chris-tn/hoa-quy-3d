// MEP-DX QA after the owner decisions of 24/11/2026 (whole-house roof booster) – run with the Playwright MCP
// browser_run_code_unsafe (filename) against the live default viewer http://127.0.0.1:8800/ (read-only: nothing on the site
// is changed; labels are a temporary DOM overlay in the test page).
//   1. desktop plan #mat-bang-de-xuat-mai, zoomed on the roof plant: click the booster pump + the pressurised header → info card
//   2. same view, "Cấp nước đề xuất" + structure only, labelled close-up → mep/shots/dx/dx_MAI_bom.png
//   3. phone 390×844 touch tap on the pump in #mat-bang-de-xuat-mai → info card
// Returns JSON {cards, errs}. World→screen: plan bubbles before zooming, then the OrbitControls zoom about the free-rect centre
// (k = (1/0.95^zoomSpeed)^n, zoomSpeed 1.1) and a 1:1 right-drag pan.
async (page) => {
  const OUT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/shots/dx/';
  const BASE = 'http://127.0.0.1:8800/';
  const br = page.context().browser();
  const res = { cards: {}, errs: [] };
  const GX = { '1*': 0, '1': 1.8, '2': 6.8, '3': 11, '4': 15, '5': 20 }, GY = { 'A': -10, 'B': -5, 'C': 0 };
  const bubbles = p => p.evaluate(({ GX, GY }) => {
    const xs = {}, ys = {};
    for (const e of document.querySelectorAll('div,span')) {
      if (e.children.length) continue;
      const b = e.getBoundingClientRect(), t = e.textContent.trim();
      if (!b.width || b.width > 60 || b.left > 1240) continue;
      if (t in GX) xs[t] = b.left + b.width / 2; else if (t in GY) ys[t] = b.top + b.height / 2;
    }
    return { xs, ys };
  }, { GX, GY });
  const card = p => p.evaluate(() => { const i = document.querySelector('#info'); return i.hidden ? null : { title: (i.querySelector('.i-title') || {}).textContent, text: i.innerText.slice(0, 900) }; });
  const freeCentre = p => p.evaluate(() => {   // same formula as freeRect() in the viewer (desktop, plan view)
    const bar = document.querySelector('.bar'), panel = document.querySelector('#panel'), vt = document.querySelector('#vt'), sb = document.querySelector('#scalebar');
    const H = document.querySelector('#gl').clientHeight;
    let top = bar.getBoundingClientRect().bottom + 30, bottom = H - 34; const right = panel.getBoundingClientRect().left - 8;
    const v = vt.getBoundingClientRect(); if (v.height) top = Math.max(top, v.bottom + 8);
    if (!sb.hidden) { const r = sb.getBoundingClientRect(); if (r.height) bottom = Math.min(bottom, r.top - 6); }
    return [right / 2, (top + bottom) / 2];
  });

  // ---------------- 1 + 2: desktop close-up of the roof plant ----------------
  {
    const W = 1600, H = 1400;
    const ctx = await br.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
    const p = await ctx.newPage();
    p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') res.errs.push('desk ' + m.type() + ': ' + m.text()); });
    p.on('pageerror', e => res.errs.push('desk PAGEERROR ' + e.message));
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-de-xuat-mai');
    await p.waitForTimeout(3200);
    for (const k of ['Nội thất', 'Màu sàn theo căn']) await p.getByRole('button', { name: k, exact: true }).click();
    await p.waitForTimeout(400);
    const b0 = await bubbles(p);
    const s0 = (b0.xs['5'] - b0.xs['1*']) / 20, X0 = x => b0.xs['1*'] + s0 * x, Y0 = y => b0.ys['B'] - s0 * (y + 5);
    const N = 28, q = Math.pow(0.95, -1.1), k = Math.pow(q, N), k2 = q * q, kr = k / k2;
    // 1) pan the plant centre to the (formula) zoom centre; 2) two wheel steps → measure the real zoom centre c from the bubbles;
    // 3) pan so that after the remaining N-2 steps the plant centre PC lands on screen point D; 4) zoom N-2 steps.
    const PC = [1.5, -6.775], D = [20 + (PC[0] + 0.15) * s0 * k, 74 + (-5.35 - PC[1]) * s0 * k];
    let [cx, cy] = await freeCentre(p);
    const drag = async (ax, ay, bx, by) => { await p.mouse.move(ax, ay); await p.mouse.down({ button: 'right' }); for (let i = 1; i <= 24; i++) { await p.mouse.move(ax + (bx - ax) * i / 24, ay + (by - ay) * i / 24); await p.waitForTimeout(20); } await p.mouse.up({ button: 'right' }); await p.waitForTimeout(400); };
    await drag(X0(PC[0]), Y0(PC[1]), cx, cy);
    const b1 = await bubbles(p);
    const X1 = x => b1.xs['1*'] + s0 * x, Y1 = y => b1.ys['B'] - s0 * (y + 5);
    await p.mouse.move(cx, cy);
    for (let i = 0; i < 2; i++) { await p.mouse.wheel(0, -100); await p.waitForTimeout(90); }
    await p.waitForTimeout(900);
    const b2 = await bubbles(p);
    const cX = [], cY = [];
    for (const t of ['1*', '1', '2', '3', '4', '5']) if (t in b1.xs && t in b2.xs) cX.push((b2.xs[t] - k2 * b1.xs[t]) / (1 - k2));
    for (const t of ['A', 'B', 'C']) if (t in b1.ys && t in b2.ys && Math.abs(b1.ys[t] - b2.ys[t]) > 3) cY.push((b2.ys[t] - k2 * b1.ys[t]) / (1 - k2));
    res.centre = { formula: [cx, cy], cX, cY };
    if (cX.length) cx = cX.reduce((a, b) => a + b) / cX.length;
    if (cY.length) cy = cY.reduce((a, b) => a + b) / cY.length;
    const X2 = x => cx + k2 * (X1(x) - cx), Y2 = y => cy + k2 * (Y1(y) - cy);
    const dX = cx + (D[0] - cx) / kr - X2(PC[0]), dY = cy + (D[1] - cy) / kr - Y2(PC[1]);
    await drag(cx, cy, cx + dX, cy + dY);
    await p.mouse.move(cx + dX, cy + dY);
    for (let i = 2; i < N; i++) { await p.mouse.wheel(0, -100); await p.waitForTimeout(90); }
    await p.waitForTimeout(1200);
    const X = x => cx + kr * (X2(x) + dX - cx), Y = y => cy + kr * (Y2(y) + dY - cy);
    res.map = { s0, cx, cy, k, ppm: s0 * k, D, pc: [X(PC[0]), Y(PC[1])], sb: await p.evaluate(() => document.querySelector('#sbTxt').textContent + ' = ' + document.querySelector('#sbBar').getBoundingClientRect().width + ' px') };

    // taps (all 4 proposal layers on, as the owner opens #mat-bang-de-xuat-mai)
    const close = async () => { await p.evaluate(() => { const c = document.querySelector('#infoClose'); if (c && !document.querySelector('#info').hidden) c.click(); }); await p.waitForTimeout(200); };
    const tap = async (name, x, y) => { await close(); await p.mouse.click(X(x), Y(y)); await p.waitForTimeout(500); res.cards[name] = await card(p); };
    await tap('all_pump', 2.58, -6.88);
    await tap('all_header_6', 1.1, -6.45);
    await tap('all_header_7', 2.05, -6.45);
    await tap('all_bypass_valve', 1.98, -6.64);
    await tap('all_T1_meter_prv', 0.36, -6.53);
    await close();
    // only "Cấp nước đề xuất" of the proposal (the pump's electrical point dx-dien-56 has the same box as dx-cap-9)
    for (const kk of ['Điện đề xuất', 'Thoát nước đề xuất', 'Điều hòa đề xuất']) await p.getByRole('button', { name: kk, exact: true }).click();
    await p.waitForTimeout(600);
    await tap('cap_pump', 2.58, -6.88);
    await tap('cap_header_7', 2.05, -6.45);
    await tap('cap_pressure_tank', 2.65, -6.52);
    await tap('cap_float', 1.26, -7.8);
    await close();

    // close-up for the owner's phone: numbered markers on the plan + legend below (temporary DOM overlay, nothing saved)
    const PLAN = { x0: -0.15, x1: 3.15, y0: -5.35, y1: -8.2 };
    // [number, anchor x, y, marker x, y]
    const M = [[1, 0.55, -7.62, 0.55, -7.62], [2, 0.95, -6.82, 1.2, -7.17], [3, 1.26, -7.8, 1.75, -7.85], [4, 2.58, -6.88, 2.55, -7.4],
      [5, 2.66, -6.5, 2.66, -6.12], [6, 2.85, -6.95, 3.0, -7.3], [7, 2.05, -6.45, 2.05, -5.97], [8, 1.98, -6.74, 1.93, -7.4], [9, 0.36, -6.53, 0.04, -6.8]];
    const LEG = [[1, 'Bồn inox 1 500 L (giữ nguyên)'], [2, 'Van tổng + lọc Y Ø50 ở cổ ra bồn'], [3, 'Phao chống cạn: bồn còn +11,70 → ngắt bơm'],
      [4, '<b>BƠM TĂNG ÁP TOÀN NHÀ</b> – biến tần 0,75 kW, đặt 2,0 bar'], [5, 'Bình tích áp 24 L'], [6, 'Hộp che cách âm + khung chống rung (không đặt lên tấm ALC)'],
      [7, 'Ống góp có áp Ø50 – cấp cả 7 đồng hồ'], [8, 'Bypass Ø50 + van 1 chiều: mất điện nước vẫn tự chảy từ bồn'], [9, 'Van giảm áp nhánh T1, đặt 1,0 bar'],
      ['T1…G', '7 đồng hồ nước con: T1, B, A, VP, D, E, G – mỗi nhánh 1 ống riêng xuống lỗ mái P1 / P2 / P3']];
    const meters = [['T1', 0.36], ['B', 0.48], ['A', 0.76], ['VP', 0.9], ['D', 1.3], ['E', 1.5], ['G', 1.7]];
    const tagX = [0.05, 0.35, 0.65, 0.95, 1.25, 1.55, 1.85];
    const clip = await p.evaluate(({ M, LEG, meters, tagX, PLAN, P }) => {
      const pr = (x, y) => [P.cx + P.kr * (P.cx + P.k2 * (P.bx + P.s0 * x - P.cx) + P.dX - P.cx), P.cy + P.kr * (P.cy + P.k2 * (P.by - P.s0 * (y + 5) - P.cy) + P.dY - P.cy)];
      for (const s of ['#vt', '#scalebar', '#rose', '.bar', '#panel', '#info']) { const e = document.querySelector(s); if (e) e.style.visibility = 'hidden'; }
      document.querySelectorAll('body *').forEach(e => { const t = e.textContent || ''; if (e.children.length === 0 && /Mô hình sơ bộ|Đề xuất – cần|Dữ liệu dựng|Kéo để/.test(t)) e.style.visibility = 'hidden'; });
      const tl = pr(PLAN.x0, PLAN.y0), br = pr(PLAN.x1, PLAN.y1), hdr = 54;
      const c = { x: tl[0], y: tl[1] - hdr, w: br[0] - tl[0] };
      const ov = document.createElement('div'); ov.id = 'qaOverlay';
      ov.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:99;pointer-events:none;font-family:"Be Vietnam Pro",system-ui,sans-serif;color:#1E2A2F';
      const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('width', innerWidth); svg.setAttribute('height', innerHeight); svg.style.cssText = 'position:absolute;left:0;top:0';
      ov.appendChild(svg); document.body.appendChild(ov);
      const el = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const [a, v] of Object.entries(attrs)) e.setAttribute(a, v); svg.appendChild(e); return e; };
      const lead = (a, b, col) => { el('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: col, 'stroke-width': 2.5 }); el('circle', { cx: a[0], cy: a[1], r: 5, fill: col, stroke: '#fff', 'stroke-width': 1.5 }); };
      for (const [n, ax, ay, mx, my] of M) {
        const a = pr(ax, ay), m = pr(mx, my), key = n === 4, col = key ? '#C0392B' : '#1E2A2F';
        if (Math.hypot(a[0] - m[0], a[1] - m[1]) > 4) lead(a, m, col);
        el('circle', { cx: m[0], cy: m[1], r: key ? 22 : 19, fill: col, stroke: '#fff', 'stroke-width': 3 });
        const t = el('text', { x: m[0], y: m[1] + (key ? 9 : 8), 'text-anchor': 'middle', 'font-size': key ? 26 : 23, 'font-weight': 800, fill: '#fff' }); t.textContent = n;
      }
      meters.forEach(([n, mx], i) => {
        const a = pr(mx, -6.42), t = pr(tagX[i], -5.6);
        const d = document.createElement('div'); d.textContent = n;
        d.style.cssText = 'position:absolute;padding:2px 8px;border-radius:6px;background:#fff;border:2px solid #0B6E8E;color:#0B4F66;font-size:25px;font-weight:800;line-height:1.15';
        ov.appendChild(d); const r = d.getBoundingClientRect();
        d.style.left = (t[0] - r.width / 2) + 'px'; d.style.top = (t[1] - r.height / 2) + 'px';
        lead(a, [t[0], t[1] + r.height / 2], '#0B6E8E');
      });
      const tt = document.createElement('div');
      tt.style.cssText = `position:absolute;left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${hdr}px;box-sizing:border-box;padding:10px 14px;background:#1E2A2F;color:#fff;font-size:27px;font-weight:700;line-height:1.25;white-space:nowrap;overflow:hidden`;
      tt.textContent = 'Mái: bơm tăng áp toàn nhà + 7 đồng hồ nước';
      ov.appendChild(tt);
      const lg = document.createElement('div');
      lg.style.cssText = `position:absolute;left:${c.x}px;top:${br[1]}px;width:${c.w}px;box-sizing:border-box;padding:12px 14px 12px;background:#fff;border-top:2px solid #1E2A2F;font-size:24px;font-weight:500;line-height:1.28`;
      lg.innerHTML = LEG.map(([n, t]) => `<div style="display:flex;gap:10px;margin:3px 0"><span style="flex:none;min-width:${String(n).length > 2 ? 64 : 34}px;height:34px;padding:0 6px;box-sizing:border-box;border-radius:17px;background:${n === 4 ? '#C0392B' : String(n).length > 2 ? '#0B6E8E' : '#1E2A2F'};color:#fff;font-weight:800;font-size:${String(n).length > 2 ? 19 : 22}px;display:flex;align-items:center;justify-content:center">${n}</span><span>${t}</span></div>`).join('')
        + '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #bbb;font-size:21px;color:#33454c">Bơm chạy: sen T1 ≈ 14,6 m · T2 22–23 m · T3 17–18 m (10 m ≈ 1 bar). Mất điện: nước tự chảy từ bồn, T1 và T2 yếu hơn; T3 chỉ còn bồn cầu, lavabo.<br>Nhìn từ trên, bên trái là tường hậu (trục 1*), ô lưới 1 m · ĐỀ XUẤT 24/11/2026 – KS M&amp;E kiểm tra.</div>';
      ov.appendChild(lg);
      const lr = lg.getBoundingClientRect();
      return { x: c.x, y: c.y, width: c.w, height: lr.bottom - c.y };
    }, { M, LEG, meters, tagX, PLAN, P: { cx, cy, k2, kr, dX, dY, s0, bx: b1.xs['1*'], by: b1.ys['B'] } });
    await p.waitForTimeout(500);
    await p.screenshot({ path: OUT + 'dx_MAI_bom.png', clip });
    res.closeup = { clip, ppm: s0 * k };
    await ctx.close();
  }

  // ---------------- 3: phone touch tap on the pump ----------------
  {
    const ctx = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, reducedMotion: 'reduce' });
    const p = await ctx.newPage();
    p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') res.errs.push('phone ' + m.type() + ': ' + m.text()); });
    p.on('pageerror', e => res.errs.push('phone PAGEERROR ' + e.message));
    await p.goto(BASE + 'index.html?r=' + Date.now() + '#mat-bang-de-xuat-mai');
    await p.waitForTimeout(3400);
    const pt = await p.evaluate(({ x, y }) => {   // rotated phone plan: map via the grid lines
      const lab = t => [...document.querySelectorAll('div,span')].filter(e => e.children.length === 0 && e.textContent.trim() === t && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().width < 60).map(e => { const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; });
      const ln = t => { const L = lab(t); return Math.abs(L[0][0] - L[1][0]) < 3 ? ['x', L[0][0]] : ['y', L[0][1]]; };
      const g0 = ln('1*'), g5 = ln('5'), gC = ln('C'), gA = ln('A'), P = { x: 0, y: 0 };
      P[g0[0]] = g0[1] + (g5[1] - g0[1]) * x / 20; P[gC[0]] = gC[1] + (gA[1] - gC[1]) * (-y / 10);
      return P;
    }, { x: 2.5, y: -6.82 });
    await p.touchscreen.tap(pt.x, pt.y);
    await p.waitForTimeout(800);
    res.cards.phone_pump = await card(p);
    res.phone_at = pt;
    res.phone_scrollW = await p.evaluate(() => document.documentElement.scrollWidth);
    await p.screenshot({ path: '/private/tmp/claude-501/-Users-tuongnm7-tmux-cc-workspace-amy-c0d0a51f19026395/79c7e323-8255-486f-abbf-dfe0c3b592d6/scratchpad/phone_pump.png' });
    await ctx.close();
  }
  return JSON.stringify(res, null, 1);
}
