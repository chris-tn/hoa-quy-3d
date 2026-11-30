#!/usr/bin/env python3
"""Owner 29/11/2026 14:34Z: "thêm người đi trong khung và view của người đó đc ko" – a person walking inside the 3D model and that
person's view. Viewer part only, one exact-anchor block (marker "/* ---- WALK:" … end marker "/* ---- /WALK ---- */"), which only
WRAPS existing function declarations of the viewer IIFE (parseHash, applyCamera, fit3D, refitForSheet, setFloor, setView,
wc5SetView, wc5Leave, groupState, updateClip, updateTitles, syncButtons, stepDoors, resize, select, focusAt, setShadows):
  * entry: floating button "Người đi" above the bottom sheet / beside the side panel, hash words "nguoi-di" (+ t1/t2/t3,
    + "mat-nguoi" = eye view; e.g. #nguoi-di-t2-mat-nguoi, also with #…-vat-lieu); leave: "× Thoát" in the HUD, Esc, or any view
    button / Mái / Tất cả (like leaving a WC view); T1 / T2 / T3 while walking = the person goes to that floor's spawn;
  * low-poly person 1,65 m (feet on the room floor level under it, porch / platform steps walkable), legs and arms swing, faces
    the walking direction; spawn T1 inside the main door (10,4 / −4,2, looking −x), T2 lobby T2-12 (7,7 / −4,5), T3 lobby T3-13
    (7,3 / −4,4), both looking −x; the eye view starts in the T2 / T3 lobby looking north through the open door of Căn A / D;
  * 2 cameras: "Theo sau" (behind and above, clip plane floor + 2,4 m, lifted over / pulled in front of cut walls that hide the
    person, FOV 55, up to 72 on a portrait phone) and "Mắt người" (eye 1,55 m, FOV 66, up to 85 on a portrait phone, near 0,05,
    every floor shown so the slab above is the ceiling, person hidden); drag = orbit / look (pitch ±60°), pinch / wheel = arm
    1,5–6 m; near 0,3 / FOV 38 / orbit controls restored on leaving;
  * moving: tap the floor = walk there (A* on a 0,1 m grid per floor, built once per floor and layer state: rooms + doorways,
    walls / glass / railings / columns / steel posts / furniture 0,25–1,6 m above the floor grown by the body radius 0,21 m –
    chairs, stools, pot plants by their footprint only –, steps ≤ 0,5 m; tap on a wall / furniture = nearest free cell next to
    it), joystick bottom-left, W A S D / arrows (Shift faster); collision slides along walls; 1,2 m/s;
  * doors are opened while walking ("Mở cửa đi", closed again on leaving if it was off);
  * HUD (Theo sau / Mắt người, floor, Thoát), caption "Người đi – Tầng N · phòng"; no tap-select / double-tap focus while walking.
The block goes right BEFORE the P2911 block (or PN3T1, WALLNEW, P2611, or the final "boot();") → independent of the other index
patches (they strip / re-insert their own blocks at their own anchors).
Usage: walk_patch_index.py <index.html>     (idempotent; node --check of the main script; prints "patched <path>" or "unchanged")
"""
import os
import subprocess
import sys
import tempfile

MARK = '/* ---- WALK:'
END = '/* ---- /WALK ---- */\n'
BEFORE = ['/* ---- P2911:', '/* ---- PN3T1:', '/* ---- WALLNEW:', '/* ---- P2611:']
ANCHOR = 'boot();\n})();\n</script>'
NEED = ('function parseHash(', 'function applyCamera(', 'function fit3D(', 'function refitForSheet(', 'function setFloor(',
        'function setView(', 'function wc5SetView(', 'function wc5Leave(', 'function groupState(', 'function updateClip(',
        'function updateTitles(', 'function syncButtons(', 'function stepDoors(', 'function select(', 'function focusAt(',
        'function setShadows(', 'function pip(', 'function segD2(', 'const shortName = ', 'const ray = new THREE.Raycaster(), ndc = ',
        'function makeControls(', 'function applyViewOffset(', 'let tw = null;', 'function setSheet(', 'function measureCaption(',
        'function clipOK(', 'const allBuckets = ', 'function setDoors(', 'function resize(', 'stepTween(now); stepDoors(now);')

JS = r"""/* ---- WALK: 29/11 "Người đi" – người đi trong nhà + góc nhìn của người đó (chủ nhà 29/11 14:34Z "thêm người đi trong khung và
   view của người đó đc ko") · nút "Người đi", #nguoi-di(-t1|-t2|-t3)(-mat-nguoi) · 2 góc nhìn: Theo sau (cắt ngang ở sàn + 2,4 m)
   / Mắt người (mắt 1,55 m, thấy trần) · chạm sàn để đi (A* lưới 0,1 m), cần điều khiển, phím W A S D / mũi tên ·
   khối riêng, chỉ bọc hàm cũ (parseHash, applyCamera, fit3D, refitForSheet, setFloor, setView, wc5SetView, wc5Leave, groupState,
   updateClip, updateTitles, syncButtons, stepDoors, resize, select, focusAt, setShadows) ---- */
{ const PI = Math.PI, TAU = 2 * PI, SQ2 = Math.SQRT2;
  const RES = 0.1, BODY_R = 0.21, DZ_MAX = 0.5;              // grid 0,1 m · body radius · highest step between 2 cells
  const WALL_LO = 0.1, WALL_HI = 1.8, FURN_LO = 0.25, FURN_HI = 1.6;   // z band above the local floor that blocks the body
  // chairs, stools, pot plants: pushed aside / brushed past – only their own footprint blocks (plant + shoe cabinet leave 0,30 m to Căn A's door)
  const SOFT = new Set(['chair', 'dining_chair', 'office_chair', 'stool', 'bar_stool', 'piano_bench', 'plant', 'basket']), SOFT_R = 0.02;
  const EYE = 1.55, CLIP_H = 2.43, SPEED = 1.2, TURN = 2.2, ARM_MIN = 1.5, ARM_MAX = 6, EL_MAX = 1.25;
  const FL3 = ['T1', 'T2', 'T3'];
  // spawn [x, y, heading] in scene coordinates (heading 0 = +x, counter-clockwise): T1 inside the main door looking into the house,
  // T2 / T3 in the common lobby, arriving from the corridor (looking −x, the camera behind in the corridor); the eye view starts in
  // the same lobby looking north through the open door of Căn A / Căn D (looking −x it would face the lobby wall 0,9–1,6 m away)
  const SPAWN = { T1: [10.4, -4.2, PI], T2: [7.7, -4.5, PI], T3: [7.3, -4.4, PI] };
  const SPAWN_EYE = { T1: SPAWN.T1, T2: [7.4, -4.5, PI / 2], T3: [7.43, -4.5, PI / 2] };
  const W = { on: false, booted: false, pending: null, fl: 'T1', mode: 'follow', x: 0, y: 0, z: 0, yaw: PI, pitch: -0.05,
    camYaw: PI, el: 0.62, arm: 4.5, path: null, pi: 0, turnTo: null, spd: 0, phase: 0, swing: 0, room: null, cell: -1, last: 0,
    prevCut: null, autoDoors: false, camInit: false, dragT: 0, msg: '', msgT: 0, kick: true };
  const K = { f: false, b: false, l: false, r: false, fast: false }, JOY = { f: 0, t: 0 };
  const wrap = a => { a = (a + PI) % TAU; return a < 0 ? a + TAU - PI : a - PI; };
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
  const vis5 = o => !(o.wc5_new && !state.layers.wc5) && !(o.wc5_old && state.layers.wc5);
  const gridKey = () => (state.layers.wc5 ? 1 : 0) + (state.layers.furn ? 2 : 0);

  /* ---------- walk grid per floor (built once, rebuilt only when the furniture / WC5 layer changes) ---------- */
  const GRIDS = {};
  const DIR8 = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, SQ2], [1, -1, SQ2], [-1, 1, SQ2], [-1, -1, SQ2]];
  const cellOf = (G, x, y) => {
    const i = Math.floor((x - G.x0) / RES), j = Math.floor((y - G.y0) / RES);
    return i < 0 || j < 0 || i >= G.nx || j >= G.ny ? -1 : j * G.nx + i;
  };
  const cX = (G, q) => G.x0 + (q % G.nx + 0.5) * RES, cY = (G, q) => G.y0 + (Math.floor(q / G.nx) + 0.5) * RES;
  function canStep(G, q, di, dj) {   // one 8-neighbour step from cell q: free, no corner cut, step height ≤ DZ_MAX
    const nx = G.nx, i = q % nx, j = (q - i) / nx, i2 = i + di, j2 = j + dj;
    if (i2 < 0 || j2 < 0 || i2 >= nx || j2 >= G.ny) return -1;
    const n = j2 * nx + i2;
    if (!G.free[n] || Math.abs(G.z[n] - G.z[q]) > DZ_MAX) return -1;
    if (di && dj && (!G.free[j * nx + i2] || !G.free[j2 * nx + i])) return -1;
    return n;
  }
  function buildGrid(fl) {
    const t0 = performance.now();
    const rooms = (DATA.rooms || []).filter(r => r.fl === fl && r.poly && r.poly.length > 2);
    let X0 = Infinity, Y0 = Infinity, X1 = -Infinity, Y1 = -Infinity;
    for (const r of rooms) for (const p of r.poly) { X0 = Math.min(X0, p[0]); X1 = Math.max(X1, p[0]); Y0 = Math.min(Y0, p[1]); Y1 = Math.max(Y1, p[1]); }
    X0 -= 0.6; Y0 -= 0.6; X1 += 0.6; Y1 += 0.6;
    const nx = Math.ceil((X1 - X0) / RES), ny = Math.ceil((Y1 - Y0) / RES), N = nx * ny, FZ = FLOOR_Z[fl] || 0;
    const G = { fl, nx, ny, N, x0: X0, y0: Y0, key: gridKey(), rooms, z: new Float32Array(N).fill(FZ), room: new Int16Array(N).fill(-1),
      floor: new Uint8Array(N), blk: new Uint8Array(N), free: new Uint8Array(N), hw: new Float32Array(N).fill(-1e9), lab: new Int32Array(N) };
    const iC = x => Math.ceil((x - X0) / RES - 0.5), iF = x => Math.floor((x - X0) / RES - 0.5);     // cells whose centre is ≥ / ≤ x
    const jC = y => Math.ceil((y - Y0) / RES - 0.5), jF = y => Math.floor((y - Y0) / RES - 0.5);
    const CX = i => X0 + (i + 0.5) * RES, CY = j => Y0 + (j + 0.5) * RES;
    // 1. room polygons (cell centre inside; the highest room wins: porch over garden)
    const zr = new Float32Array(N).fill(NaN);
    rooms.forEach((r, k) => {
      let a = Infinity, b = -Infinity, c = Infinity, d = -Infinity;
      for (const p of r.poly) { a = Math.min(a, p[0]); b = Math.max(b, p[0]); c = Math.min(c, p[1]); d = Math.max(d, p[1]); }
      const z = Number.isFinite(+r.z) ? +r.z : FZ, holes = r.holes || [];
      for (let j = Math.max(0, jC(c)); j <= Math.min(ny - 1, jF(d)); j++) for (let i = Math.max(0, iC(a)); i <= Math.min(nx - 1, iF(b)); i++) {
        const x = CX(i), y = CY(j);
        if (!pip(r.poly, x, y)) continue;
        let hole = false; for (const h of holes) if (pip(h, x, y)) { hole = true; break; }
        if (hole) continue;
        const q = j * nx + i;
        if (isNaN(zr[q]) || z > zr[q]) { zr[q] = z; G.room[q] = k; }
      }
    });
    // 2. distance (8-neighbour cells) to the nearest room cell, up to 3, carrying its floor level
    const dist = new Uint8Array(N).fill(255), Q = new Int32Array(N);
    let qh = 0, qt = 0;
    for (let q = 0; q < N; q++) if (!isNaN(zr[q])) { dist[q] = 0; G.z[q] = zr[q]; Q[qt++] = q; }
    while (qh < qt) {
      const q = Q[qh++], dq = dist[q]; if (dq >= 3) continue;
      const i = q % nx, j = (q - i) / nx;
      for (const [di, dj] of DIR8) {
        const i2 = i + di, j2 = j + dj; if (i2 < 0 || j2 < 0 || i2 >= nx || j2 >= ny) continue;
        const n = j2 * nx + i2; if (dist[n] !== 255) continue;
        dist[n] = dq + 1; G.z[n] = G.z[q]; Q[qt++] = n;
      }
    }
    // 3. floor = room cells + gaps narrower than 0,4 m between rooms (closing) + wall footprints next to a room (doorways)
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const q = j * nx + i;
      if (dist[q] === 0) { G.floor[q] = 1; continue; }
      if (dist[q] > 2) continue;
      let all = true;
      for (let b = -2; b <= 2 && all; b++) for (let a = -2; a <= 2; a++) {
        const i2 = i + a, j2 = j + b;
        if (i2 < 0 || j2 < 0 || i2 >= nx || j2 >= ny || dist[j2 * nx + i2] > 2) { all = false; break; }
      }
      if (all) G.floor[q] = 1;
    }
    for (const o of DATA.walls || []) {
      if (o.fl !== fl || !vis5(o) || !o.run || !o.across) continue;
      const ax = o.ax === 'x', x0 = (ax ? o.run : o.across)[0], x1 = (ax ? o.run : o.across)[1], y0 = (ax ? o.across : o.run)[0], y1 = (ax ? o.across : o.run)[1];
      for (let j = Math.max(0, jC(Math.min(y0, y1) - 0.03)); j <= Math.min(ny - 1, jF(Math.max(y0, y1) + 0.03)); j++)
        for (let i = Math.max(0, iC(Math.min(x0, x1) - 0.03)); i <= Math.min(nx - 1, iF(Math.max(x0, x1) + 0.03)); i++) {
          const q = j * nx + i; if (dist[q] <= 3) G.floor[q] = 1;
        }
    }
    // 4. walkable steps (porch steps, back-yard step, platform step): their top is the standing level
    const ov = new Float32Array(N).fill(NaN);
    const stepBox = q => {
      for (let j = Math.max(0, jC(Math.min(q[1], q[4]))); j <= Math.min(ny - 1, jF(Math.max(q[1], q[4]))); j++)
        for (let i = Math.max(0, iC(Math.min(q[0], q[3]))); i <= Math.min(nx - 1, iF(Math.max(q[0], q[3]))); i++) {
          const c = j * nx + i, top = Math.max(q[2], q[5]);
          if (G.floor[c] && Math.abs(top - G.z[c]) < 0.7 && (isNaN(ov[c]) || top > ov[c])) ov[c] = top;
        }
    };
    for (const o of DATA.stairs || []) if (o.mat === 'paving') for (const q of o.b || []) stepBox(q);
    for (const o of DATA.furniture || []) if (o.type === 'step' && vis5(o) && state.layers.furn) for (const q of o.b || []) stepBox(q);
    for (let q = 0; q < N; q++) if (!isNaN(ov[q])) G.z[q] = ov[q];
    let zmin = Infinity, zmax = -Infinity;
    for (let q = 0; q < N; q++) if (G.floor[q]) { zmin = Math.min(zmin, G.z[q]); zmax = Math.max(zmax, G.z[q]); }
    // 5. obstacles, grown by the body radius (exact rounded corners), only where they meet the body z band of that cell
    const CAP = FZ + CLIP_H;
    let R = BODY_R, R2 = R * R;
    const radius = r => { R = r; R2 = r * r; };
    const rect = (ax, ay, bx, by, zb, zt, lo, hi, camH) => {
      if (zt < zmin + lo || zb > zmax + hi) return;
      const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), y0 = Math.min(ay, by), y1 = Math.max(ay, by);
      const i0 = Math.max(0, iC(x0 - R)), i1 = Math.min(nx - 1, iF(x1 + R)), j0 = Math.max(0, jC(y0 - R)), j1 = Math.min(ny - 1, jF(y1 + R));
      for (let j = j0; j <= j1; j++) {
        const y = CY(j), dy = y < y0 ? y0 - y : y > y1 ? y - y1 : 0;
        for (let i = i0; i <= i1; i++) {
          const x = CX(i), dx = x < x0 ? x0 - x : x > x1 ? x - x1 : 0;
          if (dx * dx + dy * dy > R2) continue;
          const q = j * nx + i, z = G.z[q];
          if (zt > z + lo && zb < z + hi) G.blk[q] = 1;
        }
      }
      if (!camH) return;
      const zc = Math.min(zt, CAP);   // what the follow camera has to look over (walls are cut at floor + 2,4)
      for (let j = Math.max(0, Math.floor((y0 - Y0) / RES)); j <= Math.min(ny - 1, Math.floor((y1 - Y0) / RES)); j++)
        for (let i = Math.max(0, Math.floor((x0 - X0) / RES)); i <= Math.min(nx - 1, Math.floor((x1 - X0) / RES)); i++) {
          const q = j * nx + i; if (zt > G.z[q] + 0.3 && zb < G.z[q] + 1.0 && zc > G.hw[q]) G.hw[q] = zc;   // lintels: seen under
        }
    };
    const disk = (x, y, r0, zb, zt, lo, hi) => {
      if (zt < zmin + lo || zb > zmax + hi) return;
      const rr = r0 + R, r2 = rr * rr;
      for (let j = Math.max(0, jC(y - rr)); j <= Math.min(ny - 1, jF(y + rr)); j++) for (let i = Math.max(0, iC(x - rr)); i <= Math.min(nx - 1, iF(x + rr)); i++) {
        const dx = CX(i) - x, dy = CY(j) - y; if (dx * dx + dy * dy > r2) continue;
        const q = j * nx + i, z = G.z[q]; if (zt > z + lo && zb < z + hi) G.blk[q] = 1;
      }
    };
    const poly = (P, zb, zt, lo, hi) => {   // prism footprint polygon (L-shaped kitchen counter)
      if (zt < zmin + lo || zb > zmax + hi || !P || P.length < 3) return;
      let a = Infinity, b = -Infinity, c = Infinity, d = -Infinity;
      for (const p of P) { a = Math.min(a, p[0]); b = Math.max(b, p[0]); c = Math.min(c, p[1]); d = Math.max(d, p[1]); }
      for (let j = Math.max(0, jC(c - R)); j <= Math.min(ny - 1, jF(d + R)); j++) for (let i = Math.max(0, iC(a - R)); i <= Math.min(nx - 1, iF(b + R)); i++) {
        const x = CX(i), y = CY(j), q = j * nx + i, z = G.z[q];
        if (!(zt > z + lo && zb < z + hi)) continue;
        let hit = pip(P, x, y);
        for (let k = 0, m = P.length - 1; !hit && k < P.length; m = k++) hit = segD2(x, y, P[m][0], P[m][1], P[k][0], P[k][1]) <= R;   // segD2 = distance
        if (hit) G.blk[q] = 1;
      }
    };
    const hPiece = (q, lo, hi, camH) => {   // [axis, s0, s1, p0, p1, zb0, zb1, zt0, zt1]
      const zb = Math.min(q[5], q[6]), zt = Math.max(q[7], q[8]);
      if (q[0] === 0) rect(q[1], q[3], q[2], q[4], zb, zt, lo, hi, camH); else rect(q[3], q[1], q[4], q[2], zb, zt, lo, hi, camH);
    };
    const box = (q, lo, hi, camH) => rect(q[0], q[1], q[3], q[4], Math.min(q[2], q[5]), Math.max(q[2], q[5]), lo, hi, camH);
    for (const o of DATA.walls || []) if (vis5(o)) for (const q of o.h || []) hPiece(q, WALL_LO, WALL_HI, true);   // glass too: the follow camera looks over it, not through the tint
    for (const o of DATA.windows || []) if (vis5(o)) for (const q of o.b || []) box(q, WALL_LO, WALL_HI, true);
    for (const o of DATA.railings || []) { for (const q of o.h || []) hPiece(q, WALL_LO, WALL_HI, false); for (const q of o.b || []) box(q, WALL_LO, WALL_HI, false); }
    for (const o of DATA.columns || []) for (const q of o.b || []) box(q, WALL_LO, WALL_HI, true);
    for (const o of DATA.steel || []) {
      if (o.role !== 'column' || !o.start || !o.end || Math.hypot(o.start[0] - o.end[0], o.start[1] - o.end[1]) > 0.05) continue;
      const w = Math.max(...(o.bh || [100, 100])) / 2000;
      rect(o.start[0] - w, o.start[1] - w, o.start[0] + w, o.start[1] + w, Math.min(o.start[2], o.end[2]), Math.max(o.start[2], o.end[2]), WALL_LO, WALL_HI, true);
    }
    for (const o of DATA.stairs || []) {
      if (o.mat === 'paving') continue;
      for (const q of o.b || []) box(q, WALL_LO, WALL_HI, false);
      for (const p of o.ps || []) {
        const P = p.o || [], pl = p.pl || [0, 0, 0], t = p.t || 0; if (P.length < 3) continue;
        let a = Infinity, b = -Infinity, c = Infinity, d = -Infinity, zb = Infinity, zt = -Infinity;
        for (const v of P) { a = Math.min(a, v[0]); b = Math.max(b, v[0]); c = Math.min(c, v[1]); d = Math.max(d, v[1]); const z = pl[0] + pl[1] * v[0] + pl[2] * v[1]; zb = Math.min(zb, z, z + t); zt = Math.max(zt, z, z + t); }
        rect(a, c, b, d, zb, zt, WALL_LO, WALL_HI, false);
      }
    }
    if (state.layers.furn) for (const o of DATA.furniture || []) {
      if (!vis5(o) || o.type === 'step') continue;
      radius(SOFT.has(o.type) ? SOFT_R : BODY_R);
      for (const q of o.b || []) box(q, FURN_LO, FURN_HI, Math.max(q[2], q[5]) - Math.min(q[2], q[5]) > 1.6);
      for (const q of o.h || []) hPiece(q, FURN_LO, FURN_HI, false);
      for (const c of o.c || []) disk(c[0], c[1], c[4], Math.min(c[2], c[3]), Math.max(c[2], c[3]), FURN_LO, FURN_HI);
      if (o.p) { const z0 = (o.p.pl || [0])[0], t = o.p.t || 0.85; poly(o.p.o, Math.min(z0, z0 + t), Math.max(z0, z0 + t), FURN_LO, FURN_HI); }
    }
    radius(BODY_R);
    for (const o of DATA.equipment || []) { for (const q of o.b || []) box(q, FURN_LO, FURN_HI, false); for (const c of o.c || []) disk(c[0], c[1], c[4], c[2], c[3], FURN_LO, FURN_HI); }
    for (const o of DATA.site || []) for (const q of o.b || []) box(q, FURN_LO, FURN_HI, false);
    // 6. off the floor = blocked, and the body keeps its radius from the floor edge (balcony edge, garden boundary)
    const rr = Math.ceil(R / RES), offs = [];
    for (let b = -rr; b <= rr; b++) for (let a = -rr; a <= rr; a++) if ((a * a + b * b) * RES * RES <= R2 + 1e-9) offs.push(a, b);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const q = j * nx + i; if (G.floor[q]) continue;
      G.blk[q] = 1;
      if (!((i > 0 && G.floor[q - 1]) || (i < nx - 1 && G.floor[q + 1]) || (j > 0 && G.floor[q - nx]) || (j < ny - 1 && G.floor[q + nx]))) continue;
      for (let k = 0; k < offs.length; k += 2) {
        const i2 = i + offs[k], j2 = j + offs[k + 1];
        if (i2 >= 0 && j2 >= 0 && i2 < nx && j2 < ny) G.blk[j2 * nx + i2] = 1;
      }
    }
    // 7. free cells + connected parts (same step rule as walking)
    let nfree = 0;
    for (let q = 0; q < N; q++) if (G.floor[q] && !G.blk[q]) { G.free[q] = 1; nfree++; }
    let comp = 0, big = 0, bigN = 0;
    for (let s = 0; s < N; s++) {
      if (!G.free[s] || G.lab[s]) continue;
      comp++; let n = 0; qh = 0; qt = 0; Q[qt++] = s; G.lab[s] = comp;
      while (qh < qt) {
        const q = Q[qh++]; n++;
        for (const [di, dj] of DIR8) { const m = canStep(G, q, di, dj); if (m >= 0 && !G.lab[m]) { G.lab[m] = comp; Q[qt++] = m; } }
      }
      if (n > bigN) { bigN = n; big = comp; }
    }
    G.nfree = nfree; G.ncomp = comp; G.big = big; G.ms = performance.now() - t0;
    return G;
  }
  function grid(fl) {
    fl = fl || W.fl;
    let G = GRIDS[fl];
    if (!G || G.key !== gridKey()) {
      G = GRIDS[fl] = buildGrid(fl);
      if (W.on && fl === W.fl) { W.path = null; W.turnTo = null; MK.visible = false; settle(G); }
    }
    return G;
  }
  function nearestFree(G, x, y, lab, maxR) {   // closest free cell (of part `lab`, 0 = any) within maxR metres
    const i0 = Math.floor((x - G.x0) / RES), j0 = Math.floor((y - G.y0) / RES), M = Math.ceil(maxR / RES);
    let best = -1, bd = Infinity;
    for (let r = 0; r <= M; r++) {
      if (best >= 0 && (r - 1) * RES > Math.sqrt(bd)) break;
      for (let j = j0 - r; j <= j0 + r; j++) {
        if (j < 0 || j >= G.ny) continue;
        const edge = j === j0 - r || j === j0 + r;
        for (let i = i0 - r; i <= i0 + r; i += edge ? 1 : 2 * r || 1) {
          if (i < 0 || i >= G.nx) continue;
          const q = j * G.nx + i;
          if (!G.free[q] || (lab && G.lab[q] !== lab)) continue;
          const dx = cX(G, q) - x, dy = cY(G, q) - y, d = dx * dx + dy * dy;
          if (d < bd) { bd = d; best = q; }
        }
      }
    }
    return best;
  }
  function settle(G) {   // the person stands on a free cell (spawn, layer change)
    const q = cellOf(G, W.x, W.y);
    if (q >= 0 && G.free[q]) return;
    const n = nearestFree(G, W.x, W.y, 0, 4);
    if (n >= 0) { W.x = cX(G, n); W.y = cY(G, n); W.z = G.z[n]; }
  }
  // A* on the free cells (octile), typed buffers kept per grid (no garbage per search)
  function astar(G, s, t) {
    const N = G.N, nx = G.nx;
    if (!G.g) { G.g = new Float32Array(N); G.par = new Int32Array(N); G.seen = new Uint32Array(N); G.done = new Uint32Array(N); G.hq = new Int32Array(N * 4); G.hf = new Float32Array(N * 4); G.stamp = 0; }
    const st = ++G.stamp, ti = t % nx, tj = (t - ti) / nx, HQ = G.hq, HF = G.hf, CAPN = HQ.length - 1;
    let hn = 0;
    const H = q => { const i = q % nx, j = (q - i) / nx, dx = Math.abs(i - ti), dy = Math.abs(j - tj); return (dx + dy + (SQ2 - 2) * Math.min(dx, dy)) * RES; };
    const push = (q, f) => {
      let k = hn++;
      while (k > 0) { const p = (k - 1) >> 1; if (HF[p] <= f) break; HQ[k] = HQ[p]; HF[k] = HF[p]; k = p; }
      HQ[k] = q; HF[k] = f;
    };
    const pop = () => {
      const top = HQ[0], q = HQ[--hn], f = HF[hn];
      let k = 0;
      for (;;) { let c = 2 * k + 1; if (c >= hn) break; if (c + 1 < hn && HF[c + 1] < HF[c]) c++; if (HF[c] >= f) break; HQ[k] = HQ[c]; HF[k] = HF[c]; k = c; }
      HQ[k] = q; HF[k] = f;
      return top;
    };
    G.g[s] = 0; G.seen[s] = st; G.par[s] = -1; push(s, H(s));
    while (hn) {
      const q = pop();
      if (G.done[q] === st) continue;
      G.done[q] = st;
      if (q === t) break;
      for (const [di, dj, c] of DIR8) {
        const n = canStep(G, q, di, dj); if (n < 0 || G.done[n] === st) continue;
        const g2 = G.g[q] + c * RES;
        if (G.seen[n] !== st || g2 < G.g[n]) { G.seen[n] = st; G.g[n] = g2; G.par[n] = q; if (hn >= CAPN) return null; push(n, g2 + H(n)); }
      }
    }
    if (G.done[t] !== st) return null;
    const out = [];
    for (let q = t; q >= 0; q = G.par[q]) out.push(q);
    return out.reverse();
  }
  function los(G, ax, ay, bx, by) {   // straight walk from a to b stays on free cells with steps ≤ DZ_MAX
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / (RES * 0.4)));
    let p = cellOf(G, ax, ay);
    for (let k = 1; k <= n; k++) {
      const q = cellOf(G, ax + (bx - ax) * k / n, ay + (by - ay) * k / n);
      if (q < 0 || !G.free[q]) return false;
      if (q !== p && p >= 0) {
        if (Math.abs(G.z[q] - G.z[p]) > DZ_MAX) return false;
        const pi = p % G.nx, qi = q % G.nx;
        if (pi !== qi && (p - pi) !== (q - qi) && !G.free[(p - pi) + qi] && !G.free[(q - qi) + pi]) return false;
      }
      p = q;
    }
    return true;
  }

  /* ---------- the person: low-poly, 1,65 m, facing +x of its own frame ---------- */
  const AV = (() => {
    const g = new THREE.Group(), body = new THREE.Group(); g.visible = false; g.add(body);
    const M = c => new THREE.MeshPhongMaterial({ color: c, flatShading: true, shininess: 6, specular: 0x161616 });   // faceted low-poly
    const shirt = M('#5B7A8C'), pants = M('#3D454B'), skin = M('#C7A487'), hair = M('#3A3431'), shoe = M('#2A2C2F');
    const add = (par, geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); par.add(m); return m; };
    add(body, new THREE.CylinderGeometry(0.17, 0.145, 0.5, 8), shirt, 0, 1.17, 0).scale.set(0.66, 1, 1);       // torso
    add(body, new THREE.CylinderGeometry(0.152, 0.15, 0.16, 8), pants, 0, 0.88, 0).scale.set(0.68, 1, 1);      // hips
    add(body, new THREE.CylinderGeometry(0.045, 0.05, 0.09, 6), skin, 0, 1.45, 0);                              // neck
    add(body, new THREE.IcosahedronGeometry(0.105, 1), skin, 0.008, 1.54, 0).scale.set(1, 1.08, 0.9);          // head
    const hr = add(body, new THREE.SphereGeometry(0.112, 10, 6, 0, TAU, 0, PI * 0.56), hair, -0.012, 1.557, 0); // hair
    hr.rotation.z = 0.42; hr.scale.set(1, 1.05, 0.93);
    add(body, new THREE.ConeGeometry(0.017, 0.04, 4), skin, 0.113, 1.53, 0).rotation.z = -PI / 2;             // nose
    const leg = s => {
      const p = new THREE.Group(); p.position.set(0, 0.88, s * 0.082); body.add(p);
      add(p, new THREE.CylinderGeometry(0.068, 0.05, 0.8, 6), pants, 0, -0.42, 0);
      add(p, new THREE.BoxGeometry(0.25, 0.07, 0.1), shoe, 0.045, -0.845, 0);
      return p;
    };
    const arm = s => {
      const p = new THREE.Group(); p.position.set(0, 1.375, s * 0.195); body.add(p);
      const q = new THREE.Group(); q.rotation.x = -s * 0.07; p.add(q);
      add(q, new THREE.CylinderGeometry(0.05, 0.043, 0.3, 6), shirt, 0, -0.15, 0);
      add(q, new THREE.CylinderGeometry(0.04, 0.034, 0.29, 6), skin, 0, -0.44, 0);
      add(q, new THREE.IcosahedronGeometry(0.043, 0), skin, 0, -0.615, 0);
      return p;
    };
    const sh = new THREE.Mesh(new THREE.CircleGeometry(0.3, 20), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.16, depthWrite: false }));
    sh.rotation.x = -PI / 2; sh.position.y = 0.012; sh.renderOrder = 1; g.add(sh);
    scene.add(g);
    return { g, body, sh, legL: leg(-1), legR: leg(1), armL: arm(-1), armR: arm(1) };
  })();
  const MK = new THREE.Mesh(new THREE.RingGeometry(0.12, 0.19, 32), new THREE.MeshBasicMaterial({ color: 0x2E6CB4, transparent: true, opacity: 0.9, depthWrite: false, side: THREE.DoubleSide }));
  MK.rotation.x = -PI / 2; MK.visible = false; MK.renderOrder = 2; scene.add(MK);
  function pose() {
    const s = Math.sin(W.phase), A = W.swing;
    AV.legL.rotation.z = s * 0.42 * A; AV.legR.rotation.z = -s * 0.42 * A;
    AV.armL.rotation.z = -s * 0.36 * A; AV.armR.rotation.z = s * 0.36 * A;
    AV.body.position.y = (Math.abs(Math.cos(W.phase)) - 1) * 0.035 * A;
  }

  /* ---------- UI: entry button, HUD, joystick (made here, styled with the page tokens) ---------- */
  const st = document.createElement('style'); st.id = 'walkCss';
  st.textContent = '.walk-fab,.walk-hud button{touch-action:manipulation}.walk-fab{position:fixed;right:calc(12px + env(safe-area-inset-right,0px));bottom:calc(var(--peek) + var(--cap-h,34px) + 16px);z-index:14;display:flex;align-items:center;gap:7px;height:40px;padding:0 14px 0 10px;border:1px solid var(--rule);border-radius:10px;background:var(--paper-2);box-shadow:var(--shadow);font:600 13px var(--ui);color:var(--ink)}' +
    '.walk-fab.flat{bottom:calc(var(--peek) + var(--cap-h,34px) + 58px)}.walk-fab:hover,.wk-x:hover{border-color:var(--line)}.walk-fab svg,.wk-x svg{width:20px;height:20px;flex:none}' +
    '.walk-hud{position:fixed;right:calc(12px + env(safe-area-inset-right,0px));bottom:calc(var(--peek) + 12px);z-index:14;display:flex;flex-direction:column;gap:5px;padding:6px;border:1px solid var(--rule);border-radius:12px;background:var(--paper-2);box-shadow:var(--shadow)}' +
    '.wk-h{display:flex;align-items:center;gap:7px;padding-left:4px;font:600 10px var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-2)}' +
    '.wk-h b{font-weight:600}.wk-h span{font:600 10.5px/1.5 var(--mono);letter-spacing:0;padding:0 5px;border-radius:4px;background:var(--ink);color:var(--paper-2)}' +
    '.seg.wk-seg button{flex:1 0 auto;height:38px;padding:0 10px;font-size:12.5px}' +
    '.wk-x{display:flex;align-items:center;gap:3px;height:34px;margin-left:auto;padding:0 10px 0 6px;border:1px solid var(--rule);border-radius:9px;background:var(--paper);font:600 12.5px var(--ui);letter-spacing:0;text-transform:none;color:var(--ink)}' +
    '.walk-joy{position:fixed;left:calc(16px + env(safe-area-inset-left,0px));bottom:calc(var(--peek) + 16px);z-index:14;width:112px;height:112px;border-radius:50%;background:var(--halo);border:1px solid var(--rule);box-shadow:var(--shadow);touch-action:none;-webkit-user-select:none;user-select:none;cursor:grab}' +
    '.walk-joy svg{position:absolute;inset:0;width:100%;height:100%;color:var(--ink-2)}' +
    '.wj-k{position:absolute;left:50%;top:50%;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:var(--ink);opacity:.82;box-shadow:0 2px 6px rgba(0,0,0,.25);transition:transform .15s}' +
    '.walk-joy.on .wj-k{transition:none;opacity:.92}.walk-joy.on{cursor:grabbing}' +
    'body.walking #labels,body.walking .caption{visibility:hidden}' +
    '@media (min-width:860px){.walk-fab{right:calc(var(--panel-w) + 30px);bottom:calc(var(--cap-h,34px) + 22px)}.walk-fab.flat{bottom:calc(var(--cap-h,34px) + 60px)}' +
    '.walk-hud{right:calc(var(--panel-w) + 30px);bottom:16px}.walk-joy{bottom:16px;left:20px}}';
  document.head.appendChild(st);
  const ICON = '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="11.2" cy="3.3" r="1.75" fill="currentColor"/><path d="M10.3 6.6 8.6 11.2l2.5 2.3-.9 4.6M10.3 6.6l2.3 2.2 2.6.6M10.3 6.6 7.6 8.2 6.5 10.8M8.6 11.2l-1.5 2.9-2.5 1.7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const fab = document.createElement('button');
  fab.type = 'button'; fab.className = 'walk-fab'; fab.id = 'walkFab'; fab.hidden = true;
  fab.title = 'Thêm một người đi trong nhà – xem theo sau hoặc bằng mắt người đó';
  fab.innerHTML = ICON + '<span>Người đi</span>';
  const hud = document.createElement('div');
  hud.className = 'walk-hud'; hud.id = 'walkHud'; hud.hidden = true; hud.setAttribute('role', 'group'); hud.setAttribute('aria-label', 'Người đi');
  hud.innerHTML = '<div class="wk-h"><b>Người đi</b><span id="wkFl">T1</span>' +
    '<button type="button" class="wk-x" id="wkExit" title="Thoát chế độ người đi (Esc)"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6 6l8 8M14 6l-8 8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>Thoát</button></div>' +
    '<div class="seg wk-seg" role="group" aria-label="Góc nhìn người đi">' +
    '<button type="button" data-wk="follow" aria-pressed="true" title="Camera đi sau lưng, nhìn xuống người và phía trước">Theo sau</button>' +
    '<button type="button" data-wk="eye" aria-pressed="false" title="Nhìn bằng mắt người, cao 1,55 m">Mắt người</button></div>';
  const joy = document.createElement('div');
  joy.className = 'walk-joy'; joy.id = 'walkJoy'; joy.hidden = true; joy.setAttribute('aria-hidden', 'true');
  joy.innerHTML = '<svg viewBox="0 0 112 112"><path d="M50 19l6-6 6 6M50 93l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' +
    '<path d="M20 49a9 9 0 0 0 0 14M17 46l3 3-4 1M92 49a9 9 0 0 1 0 14M95 46l-3 3 4 1" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><i class="wj-k"></i>';
  const app = $('#app') || document.body;
  app.appendChild(fab); app.appendChild(hud); app.appendChild(joy);
  const knob = joy.querySelector('.wj-k');
  function ui() {
    fab.hidden = W.on || !W.booted;
    fab.classList.toggle('flat', state.view !== '3d');
    hud.hidden = !W.on; joy.hidden = !W.on;
    $$('[data-wk]', hud).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.wk === W.mode)));
    $('#wkFl', hud).textContent = W.fl;
  }

  /* ---------- enter / leave / camera ---------- */
  function camFov() {   // vertical FOV; a portrait phone gets a wider one so the view is not a slit (eye 66–85°, follow 55–72°)
    const eye = W.on && W.mode === 'eye', a = (canvas.clientWidth || innerWidth) / (canvas.clientHeight || innerHeight || 1);
    const v = h => 2 * Math.atan(Math.tan(h * PI / 360) / Math.max(0.2, a)) * 180 / PI;
    persp.fov = !W.on ? 38 : eye ? clamp(v(46), 66, 85) : clamp(v(42), 55, 72);
    persp.near = !W.on ? 0.3 : eye ? 0.05 : 0.12;
  }
  function camParams() { camFov(); applyViewOffset(); }
  function quietControls() {   // orbit controls stay (the render loop updates them) but take no input; the walk camera drives them
    controls.enabled = false; controls.autoRotate = false; controls.enableDamping = false;
    controls.minDistance = 0.01; controls.maxDistance = 1000; controls.minPolarAngle = 0; controls.maxPolarAngle = PI;
  }
  function spawn(fl) {
    const G = grid(fl), s = (W.mode === 'eye' ? SPAWN_EYE : SPAWN)[fl];
    W.x = s[0]; W.y = s[1]; W.yaw = s[2]; W.camYaw = s[2]; W.pitch = -0.05;
    const q0 = cellOf(G, W.x, W.y);
    if (q0 < 0 || !G.free[q0] || G.lab[q0] !== G.big) {
      const n = nearestFree(G, W.x, W.y, G.big, 4);
      if (n >= 0) { W.x = cX(G, n); W.y = cY(G, n); }
    }
    const q = cellOf(G, W.x, W.y);
    W.z = q >= 0 ? G.z[q] : FLOOR_Z[fl]; W.cell = -1; W.room = null;
    W.path = null; W.turnTo = null; W.spd = 0; W.swing = 0; MK.visible = false;
    W.spawnAt = [W.x, W.y];
    pose();
  }
  function walkEnter(fl, mode) {
    if (!DATA || !controls) { W.pending = { fl, mode }; return; }
    fl = FL3.includes(fl) ? fl : FL3.includes(state.floor) ? state.floor : 'T1';
    W.mode = mode === 'eye' ? 'eye' : 'follow';
    if (!W.on) {
      wc5Leave(); clearSel(); stopAuto(); auto = false;
      W.prevCut = state.cut.mode !== 'none' ? { mode: state.cut.mode, flip: state.cut.flip } : null;
      state.cut.mode = 'none';
      if (!deskMQ.matches && panel.classList.contains('open')) setSheet(false);
      W.on = true; state.view = '3d'; cam = persp;
      makeControls(persp); quietControls();
      document.body.classList.add('walking');
      for (const k in K) K[k] = false;
      W.autoDoors = !state.doors; if (W.autoDoors) setDoors(true);   // doors open while walking (no walking through closed leaves)
    }
    W.fl = fl; state.floor = fl; tw = null;
    spawn(fl);
    camParams();
    W.camInit = false; W.kick = true;
    $('#scalebar').hidden = true;
    updateClip(); refresh(); updateTitles(); setHint(); renderLegend(); syncButtons(); ui();
    dirty = true;
  }
  function walkLeave(restore) {
    if (!W.on) return;
    W.on = false; W.path = null; W.turnTo = null; MK.visible = false; AV.g.visible = false;
    PTR.clear(); for (const k in K) K[k] = false; JOY.f = JOY.t = 0; joyReset();
    document.body.classList.remove('walking');
    camParams();
    if (W.prevCut) { state.cut.mode = W.prevCut.mode; state.cut.flip = W.prevCut.flip; W.prevCut = null; }
    if (W.autoDoors && state.doors) setDoors(false);
    W.autoDoors = false;
    makeControls(persp);
    ui();
    if (restore) { state.view = '3d'; state.floor = W.fl; clearSel(); applyCamera(true); }
  }
  function setWalkMode(m) {
    if (!W.on || m === W.mode) return;
    if (m === 'follow') W.camYaw = W.yaw;
    const still = W.spawnAt && Math.hypot(W.x - W.spawnAt[0], W.y - W.spawnAt[1]) < 0.05;   // not moved since spawning → use that mode's spawn
    W.mode = m; if (still) spawn(W.fl); camParams(); W.camInit = false; W.kick = true;
    updateClip(); refresh(); ui(); dirty = true;
  }
  // camera goal (three coordinates): follow = behind and above, lifted over the cut walls (dollhouse) when a wall stands in
  // between, pulled in if even that is not enough · eye = 1,55 m above the floor, heading + pitch
  const _p = new THREE.Vector3(), _t = new THREE.Vector3();
  // sight line from the person (feet + 0,8 m) back to the camera: horizontal distance of the first cut wall that hides it
  const LOOK_AHEAD = 0.35, TGT_H = 1.05, SEE_H = 0.8;
  function camBlock(G, fx, fy, el, L) {
    const hp = L * Math.cos(el) - LOOK_AHEAD, z0 = W.z + SEE_H, k = (TGT_H + L * Math.sin(el) - SEE_H) / Math.max(0.05, hp);
    for (let s = 0.3; s < hp; s += RES * 0.7) {
      const q = cellOf(G, W.x - fx * s, W.y - fy * s); if (q < 0) continue;
      if (G.hw[q] > z0 + s * k - 0.05) return s;
    }
    return Infinity;
  }
  function camGoal(G) {
    if (W.mode === 'eye') {
      const ez = W.z + EYE, cp = Math.cos(W.pitch);
      _p.set(W.x, ez, -W.y);
      _t.set(W.x + Math.cos(W.yaw) * cp, ez + Math.sin(W.pitch), -(W.y + Math.sin(W.yaw) * cp));
      return;
    }
    const fx = Math.cos(W.camYaw), fy = Math.sin(W.camYaw), tz = W.z + TGT_H, tx = W.x + fx * LOOK_AHEAD, ty = W.y + fy * LOOK_AHEAD;
    let el = W.el, L = W.arm;
    for (let k = 0; k < 12; k++) {   // dollhouse: lift the camera over the cut walls, then pull it in if even that is not enough
      const s = camBlock(G, fx, fy, el, L);
      if (s === Infinity) break;
      if (el >= EL_MAX - 1e-3) { L = Math.max(0.9, (s - 0.15 + LOOK_AHEAD) / Math.cos(el)); break; }
      el = Math.min(EL_MAX, el + 0.1);
    }
    const h = L * Math.cos(el);
    _p.set(tx - fx * h, tz + L * Math.sin(el), -(ty - fy * h));
    _t.set(tx, tz, -ty);
  }

  /* ---------- per frame (called from the render loop through stepDoors) ---------- */
  function okAt(G, c0, x, y) { const c = cellOf(G, x, y); return c >= 0 && !!G.free[c] && (c === c0 || c0 < 0 || Math.abs(G.z[c] - G.z[c0]) <= DZ_MAX); }
  function tryMove(G, dx, dy) {   // move with collision; slide along walls (no garbage per frame)
    const c0 = cellOf(G, W.x, W.y);
    if (okAt(G, c0, W.x + dx, W.y + dy)) { W.x += dx; W.y += dy; return Math.hypot(dx, dy); }
    if (dx && okAt(G, c0, W.x + dx, W.y)) { W.x += dx; return Math.abs(dx); }
    if (dy && okAt(G, c0, W.x, W.y + dy)) { W.y += dy; return Math.abs(dy); }
    return 0;
  }
  function followPath(dt) {
    const P = W.path;
    let pt = P[W.pi], dx = pt[0] - W.x, dy = pt[1] - W.y, d = Math.hypot(dx, dy);
    while (d < 0.03 && W.pi < P.length - 1) { W.pi++; pt = P[W.pi]; dx = pt[0] - W.x; dy = pt[1] - W.y; d = Math.hypot(dx, dy); }
    if (d < 0.03) { W.path = null; MK.visible = false; W.spd = 0; return 0; }
    const diff = wrap(Math.atan2(dy, dx) - W.yaw), turn = 7 * dt;
    W.yaw = wrap(W.yaw + clamp(diff, -turn, turn));
    let rem = d;
    for (let k = W.pi + 1; k < P.length; k++) rem += Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1]);
    const ad = Math.abs(diff), want = (ad > 1.3 ? 0.12 : ad > 0.6 ? 0.55 : 1) * Math.min(SPEED, Math.max(0.35, rem * 1.6));
    W.spd += (want - W.spd) * Math.min(1, dt * 6);
    const step = Math.min(d, W.spd * dt);
    W.x += dx / d * step; W.y += dy / d * step;
    return step;
  }
  const _cp = new THREE.Vector3(), _ct = new THREE.Vector3();
  function walkStep(now) {
    if (!W.on || !controls) { W.last = now; return; }
    const dt = Math.min(0.05, Math.max(0, (now - (W.last || now)) / 1000)); W.last = now;
    tw = null;
    const G = grid();
    let moved = 0, act = false;
    const fwd = clamp((K.f ? 1 : 0) - (K.b ? 1 : 0) + JOY.f, -1, 1), turn = clamp((K.l ? 1 : 0) - (K.r ? 1 : 0) + JOY.t, -1, 1), fast = K.fast ? 2 : 1;
    if (fwd || turn) {
      if (W.path) { W.path = null; MK.visible = false; }
      W.turnTo = null;
      W.yaw = wrap(W.yaw + turn * TURN * (K.fast ? 1.4 : 1) * dt);
      if (fwd) { const v = fwd * (fwd > 0 ? SPEED : SPEED * 0.6) * fast * dt; moved = tryMove(G, Math.cos(W.yaw) * v, Math.sin(W.yaw) * v); }
      act = true;
    } else if (W.path) { moved = followPath(dt); act = true; }
    else if (W.turnTo != null) {
      const d = wrap(W.turnTo - W.yaw); W.yaw = wrap(W.yaw + clamp(d, -7 * dt, 7 * dt));
      if (Math.abs(d) < 0.01) W.turnTo = null;
      act = true;
    }
    // walking pose: swing follows the real speed, one step per 0,62 m
    const sw = dt > 0 ? Math.min(1, moved / dt / SPEED) : 0;
    W.swing += (sw - W.swing) * Math.min(1, dt * 8);
    if (W.swing < 0.004 && !moved) W.swing = 0;
    W.phase += moved / 0.62 * PI;
    if (W.swing || moved) { pose(); act = true; }
    // standing level, room under the feet
    const q = cellOf(G, W.x, W.y);
    if (q >= 0) {
      const zt = G.z[q];
      if (Math.abs(zt - W.z) > 1.5 || reduceMQ.matches) W.z = zt; else W.z += (zt - W.z) * Math.min(1, dt * 10);
      if (Math.abs(zt - W.z) > 1e-4) act = true;
      if (q !== W.cell) {
        W.cell = q;
        const r = G.room[q] >= 0 ? G.rooms[G.room[q]] : null;
        if (r && r !== W.room) { W.room = r; updateTitles(); }
      }
    }
    if (W.msg && now > W.msgT) { W.msg = ''; updateTitles(); }
    // follow camera swings back behind the walking person (not while the user is dragging)
    if (W.mode === 'follow' && moved && now - W.dragT > 700) W.camYaw = wrap(W.camYaw + wrap(W.yaw - W.camYaw) * (1 - Math.exp(-dt * 1.8)));
    AV.g.visible = W.mode === 'follow';
    AV.g.position.set(W.x, W.z, -W.y); AV.g.rotation.y = W.yaw;
    if (MK.visible && !reduceMQ.matches) { const s = 1 + 0.12 * Math.sin(now / 160); MK.scale.set(s, s, 1); act = true; }
    camGoal(G);
    if (!W.camInit || W.mode === 'eye' || reduceMQ.matches) { _cp.copy(_p); _ct.copy(_t); W.camInit = true; }
    else { const k = 1 - Math.exp(-dt * 7); _cp.lerp(_p, k); _ct.lerp(_t, k); }
    if (W.kick || act || cam.position.distanceToSquared(_cp) > 1e-8 || controls.target.distanceToSquared(_ct) > 1e-8) {
      cam.position.copy(_cp); controls.target.copy(_ct); cam.lookAt(_ct);
      W.kick = false; dirty = true;
    }
  }

  /* ---------- tap / drag / pinch / wheel on the canvas (capture phase: the select / focus handlers never see them) ---------- */
  const PTR = new Map();
  let multi = false, pinch0 = 1, arm0 = 3.4;
  const pair = () => { const it = PTR.values(), a = it.next().value, b = it.next().value; return Math.hypot(a.x - b.x, a.y - b.y) || 1; };
  window.addEventListener('pointerdown', e => {
    if (!W.on || e.target !== canvas) return;
    e.stopImmediatePropagation(); e.preventDefault();
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
    PTR.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), moved: false });
    multi = PTR.size > 1 || (multi && PTR.size > 0);
    if (PTR.size === 2) { pinch0 = pair(); arm0 = W.arm; }
  }, true);
  window.addEventListener('pointermove', e => {
    if (!W.on || !PTR.has(e.pointerId)) return;
    e.stopImmediatePropagation();
    const p = PTR.get(e.pointerId), dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (Math.hypot(p.x - p.x0, p.y - p.y0) > 8) p.moved = true;
    if (PTR.size >= 2) { if (W.mode === 'follow') { W.arm = clamp(arm0 * pinch0 / pair(), ARM_MIN, ARM_MAX); W.kick = true; } return; }
    const k = TAU / Math.max(320, canvas.clientHeight) * 0.85;
    if (W.mode === 'eye') { W.yaw = wrap(W.yaw + dx * k * 0.6); W.pitch = clamp(W.pitch + dy * k * 0.6, -PI / 3, PI / 3); W.turnTo = null; }
    else { W.camYaw = wrap(W.camYaw - dx * k); W.el = clamp(W.el + dy * k * 0.5, 0.17, EL_MAX); W.dragT = performance.now(); }
    W.kick = true;
  }, true);
  const ptrEnd = e => {
    if (!W.on || !PTR.has(e.pointerId)) return;
    e.stopImmediatePropagation();
    const p = PTR.get(e.pointerId); PTR.delete(e.pointerId);
    try { canvas.releasePointerCapture(e.pointerId); } catch (err) { /* already released */ }
    if (e.type === 'pointerup' && !p.moved && !multi && performance.now() - p.t < 600) walkTap(e.clientX, e.clientY);
    if (!PTR.size) multi = false;
    else if (PTR.size === 1) { const r = PTR.values().next().value; r.moved = true; }
  };
  window.addEventListener('pointerup', ptrEnd, true);
  window.addEventListener('pointercancel', ptrEnd, true);
  for (const t of ['dblclick', 'contextmenu']) window.addEventListener(t, e => { if (W.on && e.target === canvas) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  window.addEventListener('wheel', e => {
    if (!W.on || e.target !== canvas) return;
    e.stopImmediatePropagation(); e.preventDefault();
    if (W.mode === 'follow') { W.arm = clamp(W.arm * Math.exp(e.deltaY * 0.0012), ARM_MIN, ARM_MAX); W.kick = true; }
  }, { capture: true, passive: false });
  // keys: W A S D / arrows (Shift = faster), Esc = leave
  const KEYS = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r' };
  window.addEventListener('keydown', e => {
    if (!W.on || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
    K.fast = e.shiftKey;
    if (e.key === 'Escape') { if (info.hidden && !(panel.classList.contains('open') && !deskMQ.matches)) { e.stopImmediatePropagation(); walkLeave(true); } return; }
    const k = KEYS[e.code]; if (!k) return;
    K[k] = true; e.preventDefault(); e.stopImmediatePropagation();
  }, true);
  window.addEventListener('keyup', e => { const k = KEYS[e.code]; if (k) K[k] = false; K.fast = e.shiftKey; }, true);
  window.addEventListener('blur', () => { for (const k in K) K[k] = false; });
  // joystick: up/down = forward/back, left/right = turn
  let jId = null, jcx = 0, jcy = 0;
  function joyReset() { jId = null; JOY.f = JOY.t = 0; knob.style.transform = ''; joy.classList.remove('on'); }
  const joyMove = e => {
    const R = 36, ox = e.clientX - jcx, oy = e.clientY - jcy, l = Math.hypot(ox, oy), k = l > R ? R / l : 1;
    knob.style.transform = 'translate(' + (ox * k).toFixed(1) + 'px,' + (oy * k).toFixed(1) + 'px)';
    const dz = v => { const a = Math.abs(v); return a < 0.15 ? 0 : Math.sign(v) * Math.min(1, (a - 0.15) / 0.8); };
    JOY.f = dz(-oy * k / R); JOY.t = dz(-ox * k / R);
  };
  joy.addEventListener('pointerdown', e => {
    if (!W.on) return;
    e.preventDefault();
    const r = joy.getBoundingClientRect(); jcx = r.left + r.width / 2; jcy = r.top + r.height / 2;
    jId = e.pointerId; joy.classList.add('on');
    try { joy.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
    joyMove(e);
  });
  joy.addEventListener('pointermove', e => { if (e.pointerId === jId) joyMove(e); });
  for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) joy.addEventListener(t, e => { if (e.pointerId === jId) joyReset(); });

  /* ---------- tap to walk: floor point under the tap (or the object in front of it → nearest free cell next to it) ---------- */
  function walkTo(x, y, exact) {
    const G = grid();
    let s = cellOf(G, W.x, W.y);
    if (s < 0 || !G.free[s]) { settle(G); s = cellOf(G, W.x, W.y); if (s < 0 || !G.free[s]) return null; }
    const t = nearestFree(G, x, y, G.lab[s], 4);
    if (t < 0) return null;
    if (t === s) { W.turnTo = Math.atan2(y - W.y, x - W.x); return 0; }
    const cells = astar(G, s, t); if (!cells) return null;
    const ex = exact && cellOf(G, x, y) === t, gx = ex ? x : cX(G, t), gy = ex ? y : cY(G, t);
    const pts = [[W.x, W.y]];
    for (let k = 1; k < cells.length - 1; k++) pts.push([cX(G, cells[k]), cY(G, cells[k])]);
    pts.push([gx, gy]);
    const out = [];
    let i = 0;
    while (i < pts.length - 1) {
      let j = i + 1;
      while (j + 1 < pts.length && los(G, pts[i][0], pts[i][1], pts[j + 1][0], pts[j + 1][1])) j++;
      out.push(pts[j]); i = j;
    }
    W.path = out; W.pi = 0; W.turnTo = null;
    MK.material.color.set(TH.sel); MK.position.set(gx, G.z[t] + 0.015, -gy); MK.scale.set(1, 1, 1); MK.visible = true;
    let len = Math.hypot(out[0][0] - W.x, out[0][1] - W.y);
    for (let k = 1; k < out.length; k++) len += Math.hypot(out[k][0] - out[k - 1][0], out[k][1] - out[k - 1][1]);
    dirty = true;
    return len;
  }
  function walkTap(cx, cy) {
    const G = grid(), rc = canvas.getBoundingClientRect();
    ndc.set((cx - rc.left) / rc.width * 2 - 1, -((cy - rc.top) / rc.height) * 2 + 1);
    ray.setFromCamera(ndc, cam);
    const o = ray.ray.origin, d = ray.ray.direction, fz = W.z;
    let tP = Infinity;
    if (Math.abs(d.y) > 1e-6) { const t = (fz - o.y) / d.y; if (t > 0) tP = t; }
    const meshes = [];
    for (const b of allBuckets()) if (b.mesh && b.mesh.visible && !b.tr && !b.mep && !b.nopick && !b.ghost && !b.cap && (b.fl === W.fl || (W.fl === 'T1' && b.fl === 'SITE'))) meshes.push(b.mesh);
    let hit = null;
    for (const h of ray.intersectObjects(meshes, false)) if (clipOK(h.point)) { hit = h; break; }
    let x, y, exact = true;
    if (hit && hit.distance < tP - 0.05) {   // something in front of the floor point: step / platform / object → next to it
      x = hit.point.x - d.x * 0.08; y = -(hit.point.z - d.z * 0.08);
      exact = hit.point.y < fz + 0.7 && hit.face && hit.face.normal.y > 0.8;
    } else if (tP < Infinity) { x = o.x + d.x * tP; y = -(o.z + d.z * tP); }
    else if (hit) { x = hit.point.x; y = -hit.point.z; exact = false; }
    else return;
    const r = walkTo(x, y, exact);
    if (r == null) { W.msg = 'Không đi tới được chỗ đó'; W.msgT = performance.now() + 2200; updateTitles(); }
    W.kick = true;
    return r;
  }

  /* ---------- wrapped viewer functions ---------- */
  const baseH = parseHash; parseHash = () => {   // #nguoi-di, #nguoi-di-t2, #nguoi-di-t3-mat-nguoi, #nguoi-di-vat-lieu …
    baseH();
    const h = decodeURIComponent((location.hash || '').slice(1)).toLowerCase();
    if (!/(?:^|-)nguoi-di(?=$|-)/.test(h)) return;
    const f = h.match(/(?:^|-)(t1|t2|t3)(?=$|-)/);
    W.pending = { fl: f ? f[1].toUpperCase() : 'T1', mode: /(?:^|-)mat-nguoi(?=$|-)/.test(h) ? 'eye' : 'follow' };
    auto = false;
  };
  const baseAC = applyCamera; applyCamera = animate => {
    if (W.on) {   // e.g. phone ↔ desktop layout change: keep walking, re-frame the walk camera
      state.view = '3d'; cam = persp; $('#scalebar').hidden = true;
      camParams(); updateClip(); refresh(); updateTitles(); setHint(); measureCaption(); renderLegend(); syncButtons(); ui();
      W.camInit = false; W.kick = true; dirty = true;
      return;
    }
    baseAC(animate);
    if (!W.booted) { W.booted = true; ui(); }
    else ui();
    if (W.pending) { const p = W.pending; W.pending = null; walkEnter(p.fl, p.mode); }
  };
  const baseF3 = fit3D; fit3D = animate => { if (W.on) { W.camInit = false; W.kick = true; return; } baseF3(animate); };
  const baseRS = refitForSheet; refitForSheet = (open, prevH) => { if (W.on) { applyViewOffset(); W.kick = true; dirty = true; return; } baseRS(open, prevH); };
  const baseSF = setFloor; setFloor = (fl, opts) => {   // T1 / T2 / T3 while walking: the person goes to that floor; Mái / Tất cả: leave
    if (W.on) { if (FL3.includes(fl)) { walkEnter(fl, W.mode); return; } walkLeave(false); }
    baseSF(fl, opts);
  };
  const baseSV = setView; setView = v => { if (W.on) walkLeave(false); baseSV(v); };
  const baseWS = wc5SetView; wc5SetView = id => { if (W.on) walkLeave(false); return baseWS(id); };
  const baseWL = wc5Leave; wc5Leave = () => { if (W.on) walkLeave(false); baseWL(); };
  const baseGS = groupState; groupState = fl => W.on && W.mode === 'eye' ? (fl === 'MONG' && !state.layers.found ? 'hide' : 'on') : baseGS(fl);
  const CLIPP = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
  const baseUC = updateClip; updateClip = () => {
    baseUC();
    if (W.on && W.mode === 'follow') { CLIPP.constant = FLOOR_Z[W.fl] + CLIP_H; renderer.clippingPlanes = renderer.clippingPlanes.concat([CLIPP]); }
  };
  const baseT = updateTitles; updateTitles = () => {
    baseT();
    if (!W.on) return;
    const r = W.room, rn = r ? shortName(r.name) : '';
    const hint = coarseMQ.matches ? 'Chạm sàn để đi · kéo để nhìn quanh' : 'Bấm sàn để đi · W A S D / phím mũi tên · kéo để nhìn quanh';
    $('#vtName').textContent = 'Người đi – ' + FLOOR_NAME[W.fl] + (rn ? ' · ' + rn : '');
    $('#vtSub').textContent = W.msg || ((r ? (r.flat && !/^Ngoài/.test(r.flat) ? r.flat + ' · ' : '') + (r.ref || rn) + ' · ' : '') + hint);
  };
  const baseSB = syncButtons; syncButtons = () => {
    baseSB();
    if (!W.on) { ui(); return; }
    $$('.floors button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.floor === W.fl)));
    $$('.views button').forEach(b => b.setAttribute('aria-pressed', 'false'));
    ui();
  };
  const baseSD = stepDoors; stepDoors = now => { baseSD(now); walkStep(now); };
  const baseRZ = resize; resize = () => { if (W.on) camFov(); baseRZ(); };
  const baseSel = select; select = hit => { if (!W.on) baseSel(hit); };
  const baseFA = focusAt; focusAt = (cx, cy) => { if (!W.on) baseFA(cx, cy); };
  const baseSS = setShadows; setShadows = on => {
    baseSS(on);
    AV.g.traverse(m => { if (m.isMesh && m !== AV.sh) m.castShadow = on; });
  };
  fab.addEventListener('click', () => walkEnter(FL3.includes(state.floor) ? state.floor : 'T1', 'follow'));
  $$('[data-wk]', hud).forEach(b => b.addEventListener('click', () => setWalkMode(b.dataset.wk)));
  $('#wkExit', hud).addEventListener('click', () => walkLeave(true));
  if (/[?&]debug\b/.test(location.search)) window.__hqWalk = {   // QA hook (only with ?debug)
    st: () => ({ on: W.on, fl: W.fl, mode: W.mode, x: W.x, y: W.y, z: W.z, yaw: W.yaw, pitch: W.pitch, camYaw: W.camYaw, el: W.el, arm: W.arm,
      room: W.room ? W.room.ref : null, moving: !!W.path, left: W.path ? W.path.length - W.pi : 0, spd: W.spd, swing: W.swing, fov: persp.fov, near: persp.near,
      clip: renderer.clippingPlanes.map(p => [p.normal.x, p.normal.y, p.normal.z, p.constant]), floor: state.floor, view: state.view, ctrl: controls.enabled,
      cam: cam.position.toArray(), tgt: controls.target.toArray(), avatar: AV.g.visible, marker: MK.visible, title: $('#vtName').textContent, sub: $('#vtSub').textContent,
      fab: !fab.hidden, hud: !hud.hidden, joy: !joy.hidden, msg: W.msg }),
    grid: fl => { const G = grid(fl); return { nx: G.nx, ny: G.ny, N: G.N, ms: G.ms, free: G.nfree, comps: G.ncomp, big: G.big, bigN: G.lab.reduce((n, l) => n + (l === G.big ? 1 : 0), 0) }; },
    rebuild: fl => { delete GRIDS[fl]; return grid(fl).ms; },
    cell: (x, y, fl) => { const G = grid(fl), q = cellOf(G, x, y); return q < 0 ? null : { free: !!G.free[q], floor: !!G.floor[q], z: G.z[q], lab: G.lab[q], room: G.room[q] >= 0 ? G.rooms[G.room[q]].ref : null, hw: G.hw[q] }; },
    go: (x, y) => walkTo(x, y, true),
    tap: (cx, cy) => walkTap(cx, cy),
    screen: (x, y, z) => { const p = new THREE.Vector3(...V(x, y, z)).project(cam), r = canvas.getBoundingClientRect(); return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height, p.z]; },
    enter: (fl, m) => walkEnter(fl, m), leave: () => walkLeave(true), mode: m => setWalkMode(m), K, JOY,
    place: (x, y, yaw, pitch) => { W.x = x; W.y = y; if (yaw != null) { W.yaw = yaw; W.camYaw = yaw; } if (pitch != null) W.pitch = pitch; W.path = null; W.camInit = false; W.kick = true; },
    pathPts: () => W.path ? W.path.map(p => [+p[0].toFixed(2), +p[1].toFixed(2)]) : null,
    dump: fl => { const G = grid(fl); return { nx: G.nx, ny: G.ny, x0: G.x0, y0: G.y0, floor: Array.from(G.floor), blk: Array.from(G.blk), lab: Array.from(G.lab), z: Array.from(G.z, v => +v.toFixed(3)), hw: Array.from(G.hw, v => v < -1e8 ? null : +v.toFixed(2)) }; }
  };
}
/* ---- /WALK ---- */
"""


def strip(H):
    i = H.find(MARK)
    if i < 0:
        return H
    j = H.find(END, i)
    if j < 0:
        sys.exit('WALK: end marker missing')
    return H[:i] + H[j + len(END):]


def main():
    if len(sys.argv) != 2:
        sys.exit('usage: walk_patch_index.py <index.html>')
    path = sys.argv[1]
    raw = open(path, encoding='utf-8').read()
    H = strip(raw)
    for need in NEED:
        if need not in H:
            sys.exit('WALK: anchor %r not found – viewer version not supported' % need)
    pos = -1
    for b in BEFORE:
        pos = H.find(b)
        if pos >= 0:
            break
    if pos < 0:
        pos = H.find(ANCHOR)
        if pos < 0 or H.count(ANCHOR) != 1:
            sys.exit('WALK: final boot() anchor not found exactly once')
    out = H[:pos] + JS + H[pos:]
    if out == raw:
        print('unchanged')
        return
    st = out.find("'use strict';")
    s0 = out.rfind('<script', 0, st)
    s1 = out.find('</script>', st)
    if st < 0 or s0 < 0 or s1 < 0:
        sys.exit('WALK: main script not found')
    body = out[out.find('>', s0) + 1:s1]
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(body)
        tmp = f.name
    try:
        r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    if r.returncode != 0:
        sys.exit('WALK: node --check failed:\n' + r.stderr[-2000:])
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(path + '.tmp', path)
    print('patched', path)


if __name__ == '__main__':
    main()
