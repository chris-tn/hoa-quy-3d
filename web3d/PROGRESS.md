# web3d – PROGRESS

Owner request 09/11: "dựng 1 site 3d để xem online" → three.js viewer page (claude.ai Artifact).

## Step 1 – scene data (build_scene.py → scene.json)  [DONE 09/11 19:31]

Files (this folder):
- build_scene.py – builder (run: `~/.pyenv/versions/3.10.15/bin/python3 build_scene.py`, ~3 s)
- scene.json – 324 KB, compact, mm-rounded, integer ids, Blender coords (+x mặt tiền/nam, y=0 trục C, z up);
  `meta.coords.to_threejs`: three(X,Y,Z) = (x, z, −y); full schema in `meta.schema`
- plot_check.py → check_T1.png, check_T2.png, check_T3.png, check_MAI.png (top views; compared by eye with
  ban_ve_2d/png KT-01, KT-03, KT-04, KC-01-3 → walls, doors/swings, windows, rooms, furniture, steel, roof match)
- (folder `mat/` belongs to a parallel materials/texture task – not touched here)

Sources read (read-only):
- ban_ve_2d/mat_bang/data/mat_bang_T1/T2/T3.json – plan truth (wall footprints, doors, windows, rooms, furniture, railings, stairs, site)
- ban_ve_2d/data/kien_truc_2d.json – model.walls z-profiles (base/top, sloped T3 tops) + openings (s, z),
  slabs_existing, beams_existing, columns_existing, roof, misc_boxes, fence, stair, glass_roof, bay_D, foundations, demolition
- khoi_luong/thep/v2510/khung_final.json – 121 steel members (old khung_thep.json NOT used)
- khoi_luong/bo_tri_tam/layout_results.json – roof long ALC panel layout (158 pieces)
- khoi_luong/bo_tri_tam/geom_floors_roof.json – roof functions / floor F-T3 (cross-check)

scene.json top-level: meta, levels, level_marks, groups (MONG/SITE/T1/T2/T3/MAI), layers (17, with default visibility),
views (8 camera presets incl. per-floor cutaway), materials (44 colour classes; "tree" used by site_info.trees), flat_colors, steel_sections, flats,
site_info (lot, trees, grids, gates, north arrow), walls, windows, doors, slabs, beams, columns, steel, roof, roof_panels,
stairs, railings, rooms, furniture, equipment, site, foundations, demolition.
Geometry primitives only: b (boxes), h (hexa: box with linear sloped bottom/top along the run), p (prism: polygon+holes,
planar bottom a+bx·x+by·y, thickness t), c (vertical cylinders), steel start/end centroid lines + section.

Counts (objects): walls T1 29 / T2 41 / T3 38 (pre-split pieces 78 / 82 / 90); glazed openings 26 (+ frames, + 1 grille);
door leaves 33 (+30 frames); slabs 10; RC beams 23; RC columns+fins 40; steel 121 (4 922,6 kg = khung_final);
roof 2 planes + fascia/gutters/downpipes + glass roof; roof ALC panels 158; stairs 18; railings 30; rooms 43;
furniture 215 (T1 52, T2 90, T3 73); roof equipment 3; site 20; foundations 26; demolition ghosts 23.
Checks: 0 NaN, ids unique, all door leaves inside wall voids, all furniture inside a room, steel count/kg match.
bbox building x −0,40..18,96, y −10,07..0,07, z −0,85..13,18 (tank top).

Known gaps / assumptions (also in meta.notes / meta.conventions):
- Wall footprints from the plan JSON (some existing walls drawn 150 where HS2023 says 200); D-PN1/D-PN2/D-T2-07 voids follow
  the plan (D-PN2 differs 0,25 m from kien_truc_2d – sheet KT-01 note 12 already flags it).
- Viewer-only: T1/T2 wall tops with no beam above raised to slab soffit (T1-E07, E12, E14, E15, E17, E19, N08 → 3,50; T2-W21 → 7,10).
  RC beams under slabs topped at 3,50 / 7,10; RC columns inflated 3 mm (z-fighting).
- T3 furniture has no heights in the plan → height table (meta.furniture_heights); T1 living-room sofa/TV not drawn (LV-1 bác, chờ chốt).
- Stair V3: plans disagree (T1 sheet 10 treads × 0,20 used; T3 sheet 9 × 0,222; T2 sheet 12). Steps steel plate boxes + stringers.
- Glass roof slope direction assumed (3,58 at x 8,10 → 3,40 at x 11,20). Side fences E/W: no data → only lines in site_info.
- PV (v5), AC rack (đề xuất), DP-TRUOC-2 / DP-SAU / MANG-SAU are proposals (`proposal: true`).
- Steel: centroid lines with top-of-steel rules (deck +7,10, OT +3,50, roof = column-top line); no plates/bolts; C/L flange
  direction not specified. TH1–TH4 stair posts = KT stair posts 100×100 (section not in schedule).
- No façade finishes (rear "ốp tôn", paint) / lintels / ceilings (WC trần thả +9,80) / MEP; ext_v5 look not reproduced.
- Foundations simplified to pad boxes + tie beams (hidden layer); 5 floor drains + T1 hố ga hatch skipped.

## Step 2 – viewer page (index.html + three.js)  [DONE 09/11 20:10 – not yet published]

Files: index.html (single page, ~90 KB, own <title> "Nhà Hòa Quý 3D" + <style> + inline JS, NO html/head/body tags – publisher wraps it)
+ scene.json (fetched by relative URL). Publish as Artifact with files {"scene.json": "scene.json"}; do NOT ship mat/, check_*.png, build_scene.py.
CDN (curl 200 on 09/11): cdnjs three.js r128 three.min.js; jsdelivr three@0.128.0/examples/js/controls/OrbitControls.js. Fonts: Google Fonts
Be Vietnam Pro + IBM Plex Mono (fallback stacks). No other network. Local test: scratchpad serve.py (UTF-8 headers) on 127.0.0.1:8791
(plain `python3 -m http.server` sends no charset → Vietnamese mojibake locally only; the publisher adds <meta charset>).

Features
- Drafting look: paper #EEF0EC + 24 px grid, ink #1E2A2F, steel #D9822B (frame members), ALC #FAFAF7, masonry #B9B4AA, RC #8E9599, glass #9FC3D6;
  full dark palette (prefers-color-scheme guarded by :root:not([data-theme=light]) + :root[data-theme=dark]); 3D bg transparent over CSS paper.
- Geometry: manual merge per (floor group × layer) with vertex colours (≈100 draw calls), transparent buckets per material; flat normals;
  steel = real I / C (lip 20) / L / box profiles + Ø rods along centroid lines; walls with opening-aware outline edges (no fake joints);
  edge lines for slabs/furniture/doors/roof/panels; trees from site_info as translucent crowns.
- Cut faces: shader paints back faces as poché (mix of own colour + ink) for vertical cuts; plan views use precomputed flat caps at
  floor + 1,20 (walls, columns, frames, furniture, fences, vertical steel posts) so walls read solid like the KT sheets.
- Top bar: name + floor chips T1 / T2 / T3 / Mái / Tất cả (hide floors above + roof, dim floors below; Tất cả = whole house).
- Views: 3D (perspective, auto-fit to the free area via setViewOffset), Mặt bằng (ortho top, cut at +1,20 of the floor; drawing orientation
  x→right / C up on desktop, north-up map orientation on portrait phones), Mặt tiền / Mặt sau (ortho elevations with level marks
  ±0,000 / +3,600 / +7,200 / +10,800 / +11,300 / −0,600 and A/B/C grid bubbles). With "cắt ngang" an elevation becomes a cross-section.
- Section cut: Không cắt / Cắt dọc (plane ∥ x, slider along y) / Cắt ngang (plane ∥ y, slider along x), flip side button, readout with grid ref.
- Layers: Tường cũ, Tường ALC mới, Cửa & kính, Nội thất, Khung thép, Sàn & mái, Lưới trục + Màu sàn theo căn, Cột/dầm BTCT, Thang/lan can,
  Sân/cổng/đường, Móng (off), Phá dỡ (off); presets "Chỉ xem kết cấu" / "Về mặc định".
- Options: Mái xuyên thấu (default on in Tất cả → opening frame shows T3 + orange roof frame through the roof), Tấm ALC mái từng tấm (158),
  Mở cửa đi (animated 90° swing / slide from hinge+swing data), Đổ bóng (off by default).
- Tap → info card + blue highlight: room (tên, căn, diện tích m², cao độ sàn), steel (tag, tiết diện, dài, kg, vai trò, nhóm, trạng thái, cao độ),
  furniture (tên, kích thước, cao, phòng), wall (vật liệu, dày, dài, hiện trạng), roof panel k/158, others (name + info). Proposals tagged
  "ĐỀ XUẤT – CHƯA CHỐT". Double-tap / double-click = focus (orbit centre to that point).
- Labels: room name + m² in plan view only (collision-culled), grid bubbles (near end only in 3D), level marks in elevations; north arrow
  rotates with the camera; scale bar in ortho views; drawing-style view title (double underline) + sub-line with level / cut.
- Phone: bottom sheet (views row + "Lớp" button; expanded ≤56 % height, model re-centred/refit above it); desktop ≥860 px: right panel.
  Footer caption "Mô hình sơ bộ từ bộ bản vẽ 07/11/2026 – KS kết cấu phải kiểm tra" (+ data date on desktop); title block in panel.
- Performance/a11y: pixelRatio ≤2, render on demand, damping; reduced-motion → no auto-rotate, no tweens; visible focus rings;
  labelled buttons; canvas keyboard pan; Esc closes card/sheet. Deep links: #T2, #mat-bang-t3, #mat-tien, #mat-sau, #mai.

Checked 09/11 (Playwright, 400×820 / 390×780 phone, 1280–1440 desktop, light + dark): opening frame, T2/T1/T3 plans (poché walls, labels),
T3 3D isolation, front/rear elevations, long + cross cuts, roof + 158 panels + shadows + doors, room/steel/slab/column/roof taps;
console: 0 errors, 0 warnings (only favicon 404 from the bare local server).

Known limits: auto-rotate ~24 s on first load (stops on touch); plan cut caps only for objects fully spanning +1,20 (sloped pieces skipped);
flat class colours (materials from web3d/mat/ not wired in – separate task); grid bubbles can touch the scale bar in plan on small screens.

## Step 3 – browser verification (publisher-style wrapper)  [DONE 09/11 20:25 – still not published]

Method: `python3 -m http.server` on 127.0.0.1:8793 (stopped after), page wrapped exactly like the publisher
(`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" …></head><body>` + index.html + `</body></html>`,
temp file `_preview.html`, deleted after). Playwright: desktop 1440×900 (mouse) + phone 390×844 (isMobile, hasTouch, DPR 3), light + dark,
reduced motion. Screenshots: `shot_d*.png` (desktop), `shot_m*.png` (phone) – test evidence only, do NOT ship.

Checked OK: scene.json loads (≈0,4 s locally), only allowed origins requested (cdnjs three r128, jsdelivr OrbitControls, Google Fonts css
+ fonts.gstatic files, scene.json); 0 page errors / 0 console warnings (only the bare server's favicon 404); no horizontal scroll at 390 px
in all 20 floor × view combinations; Vietnamese diacritics render (Be Vietnam Pro + Plex Mono); model placement vs KT-01/03/04/07/08/09
(walls, rooms, stair at grid 4–5 side A, T3 balcony to x 16,20, roof L-shape + 15 PV + tank + 6 AC, rear T3 windows at 1,025 / 2,855 /
6,92 m from A with sill +8,05, X-bracing on rear C–B bay and front T3); steel frame over T2/T3 + roof frame; taps → room / steel (C13 hộp
125×125×4, GXG-03 Ø12) / wall / furniture / window cards; double-tap focus; all chips, presets, cut modes + slider + flip, 4 options,
Esc, deep links #T2 #mat-bang-t3 #mat-tien #mat-sau #mai; reduced motion = no auto-rotate.
Performance (hooked WebGL): 82 draw calls, ≈17 k triangles per frame; 120 fps on the test Mac, unchanged with 4× CPU throttle.

Fixed in index.html (build_scene.py / scene.json unchanged):
1. Cross-section from an elevation showed the façade, not the cut (flip flag shared between cut modes, e.g. after flipping the long cut).
   Now: flip resets to the useful side when the cut type changes, and Mặt tiền + Cắt ngang keeps the rear part / Mặt sau keeps the front part.
2. Phone plan/elevation: top grid bubbles sat on the view subtitle and the bottom-left bubble under the scale bar → ortho framing now
   reserves the title block and the scale bar (freeRect for non-3D views; scale bar shown before fitting).
3. Room labels: long names spilled over neighbouring rooms / off screen (T2 "Chiếu tới cầu thang + lối trước văn phòng", T3 "Bếp D (chữ I…)",
   "Ban công + lối từ thang ngoài (chung)") and many small rooms were culled. Plan labels now use the short name (remarks in "(…)" dropped,
   full name kept in the card + tooltip), choose 1 line → 2 lines → turned 90° for narrow tall rooms (like the KT sheets), and are kept on screen.
4. Level marks +11,300 (nóc) and −0,600 (sân) were always culled (overlap with +10,800 / ±0,000): the ▼ stays on its level and the text is
   nudged above/below the neighbour → all 6 marks show on desktop and phone.
5. Dark mode: the light lot/street ground made the white view title unreadable in plan → site layer toned 50 % toward the dark paper in dark
   theme (refresh on theme change); view title and north arrow get a halo plate (both themes).
6. Areas always 2 decimals like the drawings (19,30 m², Nhà chủ 112,40 m²); card notes show decimal commas (0,85 not 0.85).
7. Phone: after "Chỉ xem kết cấu" (fit made above the open sheet) the model stayed small when the sheet closed → re-fits distance on close.
8. 3D grid bubbles clamped inside the free area (bubble A was half cut at the phone edge); gesture hint matches the view (plan/elevation: kéo để dời).

Publish set (unchanged rule): index.html (100 289 B) + scene.json (331 735 B) with files {"scene.json": "scene.json"} – total ≈ 432 KB.

## Step 4 – parametric furniture + "Vật liệu" mode  [DONE 09/11 ~21:25 – deployed to site/]

Owner 09/11 20:45: "sao ko có vật liệu? giường tủ đâu". Live site = `site/` served by serve_site.py on 127.0.0.1:8800 (tailscale,
<link trang 3D (Funnel)>/) – NOT restarted; my tests used my own server on 127.0.0.1:8811.
State found: a stopped earlier attempt had added only UI scaffolding (CSS .mode/.mode-st/.i-fin/.msw/.mlegend, Kết cấu|Vật liệu buttons,
MB bucket map, UV code in tri(), highlight/pick over all buckets, hooks) but called functions that did not exist (setMode, renderMatLegend,
finishRows, finChip, addLeafM, matReady, VL_EDGE) → kept the scaffolding, wrote the missing modules. Backup of that state: scratchpad only.

A – furniture (both modes): `prepFurniture` + `GEN` table in index.html. Each of the 215 items → parts with keys (frame, headboard,
headboard_panel, mattress, pillow, blanket, base, body, doors, drawer, top, legs, handle, seat, cushion, fabric, screen, mirror, basin,
cabinet, fittings, plinth, backsplash, leaves, pot, soil, floor, drain, porthole, trim, vent, mark, shelf, panel). Back side inferred from the
wall pieces next to the footprint (+ bed hints "đầu … tường đông/tây/A", nightstands, platform wardrobe; chairs face the nearest table/desk).
Models: bed (base, frame, mattress, headboard, leather panel for căn D/E, 2 pillows, blanket + turned edge; T2 beds 1,07 incl. headboard;
T1 PN3 "nệm" on platform = mattress only), bed_platform (drawers + handles + oak top), wardrobe hinged (N leaves from "n cánh", paired handles)
/ sliding ("lùa": 2 planes, pulls; "không tay nắm" → none), raised wardrobe with open niche (PN3), desk (legs; wall-hung with drawers or
brackets; VP desks 1,20 → monitor), chair / dining chair (ladder back), office chair (star base, column, seat, back), bar stool, stool/pouf,
sofa (legs, base, arms, back, 2–3 seat + back cushions), coffee table (+shelf), dining/meeting/outdoor table (round when c), outdoor set,
nightstand / sideboard / low cabinet / dresser / shoe cabinet / upper cabinet (carcass + split fronts + handles), TV (wall panel or console +
wall TV), fridge (1 or 2 doors), washer/dryer (porthole), dishwasher, toilet (tank + elliptic bowl + seat), basin/vanity (cabinet or slab,
vessel bowl, faucet, mirror), shower tray + drain, shower head, bathtub (rim + floor), utility sink, water heater (oval), AC wall / cassette,
hob (black glass + 2/4 ring marks), sink (bowl in a HOLE cut through worktop + carcass, rim, faucet), kitchen runs (L polygon split into
rects; plinth, carcass, 0,6 m doors with handles, worktop with overhang, gaps for under-counter washer/dishwasher, backsplash up to the upper
cabinets or +0,6), floating worktops (bar, laundry top + shelf +1,55), floating shelves, window bench / bay seat (+cushion), bench, rug,
basket, plants (pot, soil, 3 low-poly foliage blobs), built-in planter, drying rack. Kết cấu mode colours parts by class (mattress/pillows
white, blanket blue-grey, legs/handles dark, worktops stone…); plan poché caps unchanged.

B – "Kết cấu | Vật liệu" switch (top right, under the bar; desktop left of the panel). Vật liệu = second mesh set built once on first use
(buildVL): buckets per floor × layer × (texture id | untextured | glass id). Untextured finishes share one draw call per floor×layer:
albedo in vertex colours (linear), roughness/metalness in a per-vertex attribute read by a patched MeshStandardMaterial (customProgramCacheKey
'vl-rm'); glass = transparent per material. Linear lighting with LinearTosRGB at the end of the VL shaders only (Kết cấu look unchanged), soft
PMREM gradient env (+sun spot) for metals, hemi 0,30 / sun 0,85 / fill 0,16 / env 0,55 in VL. Textures (mat/tex, sRGB, RepeatWrapping,
mipmaps, anisotropy ≤4) lazy-loaded on first switch; planar UV from world coords, repeat = size / texture_scale_m.
Mapping: rooms[ref].floor (rules on info as fallback) on the room overlays; walls per FACE: probe 0,12 m in front of the face → room →
walls (WC tiles to wall_tile_height_m then paint, skirting 80 mm, feature walls T1-01 gạch thẻ at y −0,20 / −4,85, T1-09 tiles 1,30 at
y −4,0); no room → façade: rear x≈0 and party sides y≈0/−10 = tôn sóng up to +8,20, sơn ghi above (both "tạm"), others sơn ngoài trắng;
same perimeter rule on slab edges / RC columns/beams; glass walls: vách kính tắm → kính tắm 8 ly, T2-W24 → kính tối, else kính trong.
Doors: doors[ref].materials (leaf/frame/handle) else door_rules; leaves get lever handles (both faces), glass leaves get an alu frame + pull
bar; frames → nhôm đen fallback. Windows: windows[ref] / window_rules. Slabs: slab_refs top, ceiling below tran_son_trang, edges sơn ngoài.
Roof ALC: top chống thấm xám (tạm), underside trần ALC sơn, edges diềm xám (tạm); trims/glass by roof_refs; 158 panels same. Steel: thép sơn
đen (tạm màu), C purlins thép mạ kẽm. Stairs thép sơn đen / gạch lát sân; railings thép sơn đen (screen 55 %). Site: site_refs; road,
sidewalks and "Đất trống xung quanh" kept as drawing colours (context, not finishes – deviation from site_refs DAT-TRONG→dat_trong which
turned the whole surroundings dark brown). Furniture: furniture_item → override[flat|storey] → furniture_type, part → material chain
(PART_CHAIN / PART_FB); backsplash from rooms[room].backsplash.
Cards: in Vật liệu mode room cards add "Hoàn thiện đã chọn" (Sàn, Tường + ốp cao, Ốp lưng bếp, Len, Trần, điểm nhấn), other cards list
the materials actually used per part/face (merged labels, swatch with texture thumbnail, "(tạm)"). Legend "Vật liệu đang thấy" = materials of
the visible meshes grouped Sàn / Tường, trần / Cửa, kính / Ngoài nhà, mái, thép / Nội thất, bếp, WC (collapsed), sorted by area, "(tạm)" on
ton_song, son_ngoai_ghi, mai_alc_chong_tham, diem_mai_xam, thep_son_den, san_ky_thuat, pin_mat_troi + note. Rooms chip → "Sàn hoàn thiện".
Deep link #vat-lieu (also #mat-bang-vat-lieu-t3 …). Test hook window.__hqDebug only with ?debug in the URL.

Checked 09/11 (Playwright on 8811, desktop 1440×900 + 390×844, light + dark): 0 page errors / 0 console warnings (favicon 404 only),
no 4xx; no horizontal scroll at 390; materials.json + textures requested only after the first switch (0 before, JSON + 17 textures after);
switch ≈0,1 s build + textures ≈0,2 s locally. Perf (hooked WebGL, shadows off): Kết cấu 82 draw calls / ≈40 k tris (Tất cả);
Vật liệu ≤139 draw calls / ≈42 k tris (Tất cả, worst); sun shadows on (optional, off by default) ≈218 calls. Views checked: plans T1/T2/T3
both modes, 3D close-ups D/E/G/VP/A/T1 kitchen/T1 bedrooms, roof (PV, tank, AC), front + rear elevations, cross-section, doors open
animation, shadows, tap cards (bed, room, WC, wardrobe, sofa, kitchen E), phone sheet legend. Evidence screenshots: _shots4/*.png (do not ship).

Deployed 09/11 21:23 (server untouched): site/index.html (wrapper + source, 179 729 B), site/scene.json (331 735 B, unchanged),
site/mat/materials.json (123 941 B), site/mat/tex/*.jpg (17 files, 446 153 B). Source of truth stays web3d/index.html (unwrapped,
179 315 B) + mat/. Publish set if it ever goes to an Artifact: index.html + scene.json + mat/materials.json + mat/tex/<17>.jpg (same paths).
publish/ (Step 3 Artifact staging) is stale – not updated.

Known limits: bedding is white in Vật liệu (library chan_ga for mattress, pillows and blanket) – shapes read via edges/shading; ceilings
are not modelled (ceiling finishes only on cards); AC cassettes float at ceiling height; textures are base colour only; door-leaf textures
are world-mapped (grain slides while a door swings); legend areas include hidden faces (e.g. slab tops under room overlays).

## Step 5 – live-site verification (Tailscale) + fixes  [DONE 09/11 ~21:50 – redeployed to site/]

Tested the DEPLOYED site <link trang 3D (Funnel)>/ (server on 127.0.0.1:8800, pid 82065, never restarted)
with Playwright: desktop 1440×900 (mouse) + phone 390×844 (isMobile, hasTouch, DPR 3), light + dark; fixes tested first on my
own server 127.0.0.1:8811 (scratch copy, stopped after). Evidence: shot_vl_*.png in this folder (do NOT ship).

Checked OK: furniture reads in 3D + plan, both modes (T3 D/E/G beds with headboard + leather panel + 2 pillows + blanket, wardrobes
with doors/handles, sofas with cushions, dining sets with ladder-back chairs, kitchens with hob rings / sink holes / backsplash, WC
toilet/basin/shower; T1 PN3 platform + mattress + raised wardrobe on the platform; T1 L-kitchen sage/white/beige as render T1-02;
T2 office desks + monitors + office chairs, meeting table; flats A/B). Vật liệu on Tất cả / T1 / T2 / T3 / Mái, 3D, plan, front,
rear, long cut, cross-section, doors open; E kitchen = render T3-06 (terrazzo backsplash, black top, oak doors, floating shelf),
E bedroom = T3-07 (terracotta panel, bouclé frame, sage bench cushion), exterior = ext_v5 (stone/granite posts, brown gates, grey
roof + PV + tank; rear/party walls tôn to +8,20 + grey above). Texture scale: SPC 2,44×2,16 m tile = 12 planks → 0,18 m; WC 300
tiles 4×4/1,2 m; terrazzo 0,6 m. Glass transparent (T3/T2 fronts show interiors). Tap cards (bed, wardrobe, sofa, hob, sink, room,
WC "ốp cao 2,6 m", hành lang, server "(tạm)"). Switching back to Kết cấu is pixel-identical to a fresh Kết cấu load.
Network: only own host + cdnjs + jsdelivr + Google Fonts; materials.json + textures only after the first switch. 0 page errors,
0 console warnings, no horizontal scroll at 390. Draw calls (hooked WebGL): Kết cấu 82 / Vật liệu 139 (Tất cả). 120 fps on
desktop and on the phone profile, also with 4× CPU throttle; first switch ≈0,3 s (4× throttle). Total transfer ≈1,87 MB.

Fixed in index.html (scene.json / mat/ unchanged), redeployed:
1. Legend "Vật liệu đang thấy" listed "Bê tông thô" as the biggest floor finish on T1 (and 2nd on T3 / Tất cả) although no raw
   concrete floor is visible: slab tops under the room floor overlays and the underside of the on-grade T1 slabs were counted.
   Now slab tops ≥75 % covered by rooms (sampled) count only when "Sàn hoàn thiện" is off for that floor; on-grade undersides never
   count (LEG_TAG '~' / '_' on b.mats keys). Concrete left = real exposed edges + the existing concrete planter.
2. Each texture was downloaded twice (TextureLoader CORS request + CSS background no-cors request for the legend/card swatches →
   2 × 446 KB on the phone). Swatches now use 48×36 thumbnails drawn from the already loaded texture images (THUMB map, data
   URLs); legend + open card re-render when textures finish. Now 17 requests (JSON + 16 textures) instead of 32.
3. favicon.ico 404 on the live server (console error on desktop Chrome): the site wrapper now carries an inline SVG
   <link rel="icon"> (wrapper only; source stays unwrapped for the Artifact publisher).
Debug hook (?debug only) gained matAreas() (visible VL buckets with per-material areas).

Deploy: site/index.html = wrapper + source (built by `~/.pyenv/versions/3.10.15/bin/python3 build_site.py site` – tooling, not shipped:
wrapper head as before + favicon, writes index.html atomically, copies scene.json + mat/materials.json + used textures; body byte-identical
to web3d/index.html), site/scene.json, site/mat/materials.json, site/mat/tex/<17>.jpg. publish/ still stale (Step-3 files).
Remaining limits (unchanged): bedding all white in Vật liệu (library chan_ga), ceilings not modelled, AC cassettes float, window
bench cushion sage per library (render T3-07 shows white), planters show bare soil (dat_trong) without shrubs.

## Step 6 – đợt 2 (C1–C5, owner 09/11 21:01–21:09) + flat names  [DONE 10/11 00:25 – deployed to site/]

Owner 09/11: new steel stair (photo_2046 + thang_sat_so_sanh.png "ok"), T3 balcony edge x 15,90, lobby→corridor doors removed (full-height
openings), WD-WC, and 21:03 "đánh số căn lên site luôn". Data rebuilt by the Drawings step (ban_ve_2d/PROGRESS_dot2.md B/C). Started after the
"Vật liệu" workflow had been quiet > 1 h; all of its work kept. Backups of the state before this step: v8_truoc_dot2/luc_bat_dau_C5/
(index.html a8cf6489…, build_scene.py 5bb39bf6…, scene.json f39e9a87…, site/index.html d9a0d4d1…, _md5.txt). A first attempt (09/11 23:25–23:44)
had written build_scene.py + index.html and tested on 8812 but never deployed; this run reviewed its diff, kept it, finished + deployed.
Its screenshots are in _shots_dot2_lan1/ (superseded).

build_scene.py (diff vs backup = only these):
- Stair = ban_ve_2d/thang_sat_geom.py (TS, reads layout_ADE/thang_sat/thang_sat_spec.json – no stair number typed here), replacing the old
  V1–V4 / CN1 / CN2 / COT-THANG model: per flight a tread object (new field 'ps' = list of prisms: steel slats ≈36 + gap 14 parallel to the
  nosing, winders clipped to the triangles; 10 objects / 34 treads / 246 slats), stringers 200×10 per stair (TS bands → hexa), landings
  TOI-T2 (existing) + TOI-T2-MOI (new) at +3,600 (fl T2) and TOI-T3 at +7,200 (fl T3), posts TH1–TH4 per segment split at +3,60
  (TH2 new full height; TH1/3/4 lower = existing, upper = new; asserted equal to KT model.stair.posts), stair railings 0,90 over the nosings
  + landing guards 1,10 (balusters @≈120, 217), LC-GIENG-T2 (proposal=true, drawn 50 % in both modes). Materials: stair_old #4b5357
  (thang dưới hiện hữu), stair_new #3e6a80 (thang trên + chiếu tới + đoạn trụ MỚI); cards give flight, treads k, rise × going, levels, status.
- T2 walkway / T3 balcony railings drawn as real guards (top rail 50×50, bottom rail, balusters @120; T2 110, T3 113) from mat_bang railings
  (x 15,86–15,90, gap y −7,90…−7,00 into TOI-T2 / TOI-T3). T3_SLAB from KT new_floors F-T3 (x 15,90); S-T2-BC = KT rectangle x 15,0–15,9.
- Walls/doors/windows/rooms come from the rebuilt plan data: D-T2-12 + GT-SANH gone (leaf + frame), T2-W04 y −4,10…−0,15, T3-W05 only
  y −4,10…−3,75, T3-W19 x 7,95–8,85; WD-WC 600×600 sill +9,15 on T3-W03; G/D 09/11 changes now on the web (cu_0 x 9,05 → 11,12;
  D-ke-tv 1,35 at x 5,60; G-tu-giay x 10,55); BC-ban-ghe removed; rooms T3-12 4,74 / T2-14 4,77 / T2-13 6,53 / T3-14 6,04.
- Wall cards: where the plan/KT note carries "09/11 đợt 2 (C3)", the title shows the real run (upstream name_vi of T2-W04 still says
  "y −0,15..−5,10", T3-W19 "x 8.05–8.85") and the C3 note is appended (data upstream unchanged).
- flats[].lbl = {t: CĂN A/B/D/E/G, VĂN PHÒNG, NHÀ CHỦ; a: area 1 decimal as the sheets' label_text; xy: grid-searched point inside the flat away
  from the room labels; z}. Steel 120 members / 4 851,9 kg (= khung_final, DP19 gone). meta.sources/disclaimer read dates/totals from the data.
- plot_check.py draws 'ps' + flat names → check_T1/T2/T3/MAI.png refreshed (00:08).

index.html (diff vs backup; Vật liệu / furniture code untouched except the 'ps' hooks):
- 'ps' prims in addGeo / vlSimple / bboxOf; legend rows "Thang sắt hiện hữu (sân → T2)" / "Thang sắt MỚI (T2 → T3, chiếu tới mới)";
  railings with proposal → 50 % in Vật liệu too; dates 09/11, frame "25/10 · sửa 05/11, 09/11".
- Layer "Tên căn" (main chips, default ON, labels only). 3D: pill (dot in flat colour, name, m²) at floor +1,45; one floor → that floor;
  Tất cả → only the top floor (T3, tagged "T3"); fade with distance (≥ 55 %); NEW: dimmed to 30 % when the camera is outside that
  floor's walls and below their top (street/rear close-ups – the names no longer float on the façade). Plan: drawing-style title
  (underlined name + m²), placed before room labels (room labels slide inside their room or hide); NEW: 4 measured forms chosen by
  the flat's screen size (full → small → name only → tiny) so the phone plan with the sheet open stays readable. Never in elevations.

Checked 10/11 (Playwright; own server 127.0.0.1:8812 on a scratch copy built by build_site.py, then the live site via 127.0.0.1:8800):
desktop 1440×900 + phone 390×844 (isMobile, touch, DPR 3), light + dark, Kết cấu + Vật liệu: 0 page errors, 0 console warnings, 0 failed
requests, no horizontal scroll; hosts only own + cdnjs + jsdelivr + Google Fonts. Stair 3D (street side, above, side A), plan T1 (treads
below +1,20 + TH cut), T2 (both landings, well, walkway rail gap), T3 (TOI-T3 + balcony rail gap) – 3× crops; lobby openings in plan crops +
long section y −4,55; rear elevation + 3D WD-WC; front elevation (stair); stair / landing cards; layer toggle off → 0 names (3D + plan);
labels T1/T2/T3/Tất cả. Evidence: shot_dot2_*.png (d = desktop, m = phone, c = 3× plan crops, live_d / live_m = live site) – do NOT ship.

Deploy 10/11 00:16 (server untouched): build_site.py site → site/index.html 191 698 B (0564f3ae…), site/scene.json 393 411 B
(d4f13d95… = scene.json), site/mat/materials.json + 17 textures unchanged; md5 site = scratch copy for every file; 8800 serves them.
Source of truth: web3d/index.html 190 915 B (dd57bc59…), build_scene.py (3a227b8f…).

Known limits / open: stair section sizes (tread 40, stringer 200×10, posts 100) are drawing conventions (đo hiện trường); LC-GIENG-T2 is a
proposal; TH1/TH3 clash with DB2 / CS-A shown as modelled (engineer to decide); walkway/balcony rail and the left-flight rail run side by side
at x 15,86–15,90 (flagged on the sheets: one shared rail on site); flat-name anchors are fixed points (not centroid of the polygon when that
falls on a label/wall); the 3D façade dimming is a box test (no ray-cast), interior views through glass also dim.

## Step 7 – sửa lỗi kiểm tra đợt 2 (10/11 01:00–01:20) [DONE – deployed]
Backup before: v9_truoc_sua_dot2/ (index.html, build_scene.py, scene.json, build_site.py, plot_check.py, site/index.html, site/scene.json).
- Plan view stair symbols (verifier: T1 showed only the right flight; no LÊN/XUỐNG, no levels): scene.json 'stair_plan' (from
  mat_bang_T*.json stairs[0]) → overlay drawn only in Mặt bằng for that floor with the "Thang, lan can" layer: visible treads/landings
  outlined in the theme ink (also fixes dark theme + Vật liệu readability), treads/landings above the cut dashed (T1), break symbol at the
  first riser above the cut (T1 riser 8, T2 riser 7 of the upper stair), walk lines with start dot + end arrow (pixel-sized), LÊN / XUỐNG
  labels (placed before room labels; rooms slide off them), landing levels / notes (yield to room labels).
- Room labels: compact forms (name before " + " / " – " / ",") used only when no full-name form fits; a label with a compact form that would
  still sit < 30 % inside its room is hidden → phone T3 "Ban công 4,74 m²" inside the 0,81 m strip. Desktop room labels unchanged (checked
  label-by-label against the previous site); phone T2 walkway label hidden at fit (it spilled before), shows when zoomed.
- Cards: TOI-T2-MOI support note (TH2 + edge beam TH1→TH2 ≈ 2,95 m – assumption), stair foot (V-phải lower stair), CUA-NGO gate +
  BON-CHAN-CONG planter (planter blocks ~½ of the gate, 0,57 m clear – proposal: trim to y ≥ −6,15, owner to decide), tree beside the
  stair (site_info.trees[i][5]), T2-14 / T3-12 PCCC line.
- ?debug hook: __hqDebug.labels(kind).
Deployed with build_site.py site (index ba558d23… 199 052 B, scene e5ee02bb… 400 674 B, mat/ unchanged); verified on 8812 copy then
http://127.0.0.1:8800/ (1440×900 + 390×844 DPR3, light/dark, Kết cấu/Vật liệu): 0 errors/warnings/failed requests, no horizontal scroll.
Shots: shot_fix_*.png (not shipped). Flat titles CĂN G / CĂN E still sit on furniture on the phone plan (readable; left as is).

## Step 8 – đợt 2b (R1 mái 1 loại tấm + đan, R2 bục = bệ cửa, R3 cục nóng trên mái, R4 chữ) [DONE 10/11 03:40 – deployed]
Owner 09/11 23:11 + 10/11 00:04–00:07. Data rebuilt upstream by Structure / Drawings (ban_ve_2d/PROGRESS_dot2b.md A/B). Backup of the state
before: v9_truoc_dot2b/ (md5 = live files at start: index fc35d516…, build_scene 5d46a02f…, scene e5ee02bb…, site/index ba558d23…).
build_scene.py:
- Roof underside from kien_truc_2d model.roof (ridge x 6,80, z_under 11,245 = 09/11 + 0,05 lattice, slopes 5,883 / 4,878 %), asserted against
  geom_floors_roof roof.levels_1011 (≤ 1,5 mm). Planes / fascia / gutters / downpipes / PV follow (+0,05); roof card = 1 panel type + build-up.
- roof_panels ← layout_results['roof'] (schema 10/11; 'roof_long' gone): 232 pieces 1100×600×100 as hexas + 'pi' per piece
  [id, l_mm, h_mm, zone, row, cell, cut text]; info: 169 full + 63 cut, house total 942 (walls 619 / floors 91 / roof 232), joints, waste 10,8 %.
- Steel 144 members / 5 549,9 kg (= khung_final; check kept): DAN-01…22 (24 bars, 697,96 kg) mat 'steel_lattice', line = TOP of the flat
  50×100 bar → centroid −0,025 (same roof rule); cards: rule, purlins below, cut at GB3/GB4. DS-B2 / CS-B / DM-B3 cards: "CHỜ CHỐT" sentence
  from khung_final owner_decisions_1011.pending_owner_engineer (R4a).
- T3 walls whose top is on the 09/11 underside line (29) drawn +0,05 to the new underside (50 mm slot filled on site – noted per wall card);
  glass T3-W08 / T3-W09 tops (11,14 / 10,83) come from KT.
- R3: equipment GD-CN = rack (3 legs □50 on DAN-06/DM-B2, 3 arms along y, 2 runners along x, flashing collars – same boxes as the sheets'
  ac_boxes) + 6 units CN-A/D/VP/B/E/G 800×300×550 on +11,629 + fan grilles on the blowing face; badge "CHỦ NHÀ CHỐT 09/11"; cards: gas pipes
  T3 direct / T2 via HG-AD / HG-BE, roof ladder still to be proposed, penetration + flashing, rack steel ≈ 47,3 kg not in the tables.
  v8 wall-mounted units not drawn (roof.ac_rack.wall_mounted_rejected listed in notes); old CN-1…4 (demolition layer) "dời lên giá GD-CN".
- R2: benches D-buc-go / E-buc-go / E-buc-go-hop-ong 0,85 (top +8,050 = WD-PN / WE-PN sill, asserted vs top_z) + 'sill' flag + decision text.
- R4: T3-12 / LC-T3-12 / T2-W04 / T3-W19 names from the rebuilt data (viewer C3 rename hack removed); TH1 / TH3 upper post cards: clash
  DB2 I150 +6,900…+7,050 / CS-A I200 +6,850…+7,050 (khung_final clash_deck_T3).
- meta: roof_levels, steel_summary, disclaimer / conventions / sources 10/11; levels + NOC-MAI +11,350; SCENE_OUT env = scratch output.
index.html: option "Tấm ALC mái từng tấm" text from data (232 tấm 1100×600×100, cả nhà 942); per-panel card (id, size, cut, zone, row/cell,
level); lattice green #5C9A45 in Kết cấu (+ legend row, role 'lattice'); badge tag (.tag.ok, --ok token light/dark); elevation marks from
meta.roof_levels: mép mái +10,891 (Mặt tiền) / +10,938 (Mặt sau), nóc +11,350; MAI titles; steel line "144 cấu kiện · 5 549,9 kg (gồm đan
24 thanh · 698,0 kg) · cách chủ nhà 6 047 kg"; window_bench with o.sill → no seat cushion (top flush with the sill); plan labels keep
"(chung)" (+ compact "Ban công (chung)" before "Ban công"); dates 10/11, frame "25/10 · sửa 05/11, 09/11, 10/11". VL: lattice/rack thép sơn
đen, units thiết bị trắng (mat/ untouched). plot_check.py: MAI title counts panels.
Tests: own server 127.0.0.1:8814 (scratch build_site copy, stopped after), then live http://127.0.0.1:8800/ after `build_site.py site`:
1440×900 + 390×844 (isMobile, DPR 3), light + dark, Kết cấu + Vật liệu – 0 console errors / warnings, 0 failed requests, no horizontal scroll,
hosts own + cdnjs + jsdelivr + Google Fonts. Shots shot_dot2b_{d,dd,m,md}*.png (58; d = desktop light, dd = desktop dark, m / md = phone):
roof panels (option on), AC rack + unit card, panel card, lattice (structure only), lattice card, benches D / E (both modes), front / rear
elevation marks, section x 4,40, long cut y −6,40 (lattice on purlins), plans T3 (T3-12 "(chung)") / MAI, sheet.
Deployed 10/11 03:22: site/index.html 7203333… (202 078 B), site/scene.json ab00ac4a… (467 798 B) = scene.json; mat/ unchanged.
Source: index.html 89f00f97…, build_scene.py aad3f18b…. Servers 8800 / 8801 / tailscale untouched.
Known limits: interior close-ups under the roof are hard to frame (near plane) – lattice shown via structure view / cuts; phone T3 plan keeps
the compact "Ban công 4,74 m²" (strip 0,81 m; "(chung)" in card + desktop label); rack / unit sizes and unit-to-flat allocation are the
sheets' assumptions; the 50 mm wall-top slot is drawn filled.

## Step 9 – PN3-14 "theo MB1" (11/11 00:29–00:55) [DONE – deployed]
Owner 10/11 23:55 "pn3 cần bố trí lại, đưa cửa về lại phía PN 1 như hình mb1.pdf" + "update ở web3d"; 11/11 00:08 "giường 1m6 thôi", "bỏ bàn 2400 đi".
Data only (build_geom → layout_alc → build_arch → build_T1; details layout_T1/pn3/PROGRESS_PN3_14.md); build_scene.py / index.html unchanged.
Backup before: web3d/v10_truoc_PN3_14/ (index, build_scene, scene, build_site, site/index, site/scene, site/mat/materials.json – md5 list inside).
scene.json diff (content, ids ignored): T1-N01 door void (was infill T1-N01-BIT), T1-N02 solid, D-PN3 frame + leaf on T1-N01 (hinge 5,37/−4,683, PN1 side),
PN3 furniture = bed 1,90–3,60 × −6,10..−4,00 (0,50) + wardrobe 2 sliding doors 3,60–5,37 × −4,60..−4,00 (2,40) instead of the 4 PN3-13 items,
hall sideboard / bench back to 3,10–4,70 / 4,82–5,40, PN3 label 4,45/−5,95, NHÀ CHỦ label auto-moved −3,25 → −3,35.
Deployed `build_site.py site`: site/scene.json 0dec9982… (466 308 B) = scene.json, site/index.html 61699856… unchanged; servers untouched.
Playwright on 8800 (1440×900 + 390×844 DPR 3, Kết cấu + Vật liệu): 0 errors / warnings / failed requests, no horizontal scroll.
Shots: shot_pn3_14_{d,m}_{kc,vl}_*.png (32). Phone full-plan hides the "Phòng ngủ 3" label (room too small at fit) – same as before (checked with the
old scene on a temporary 127.0.0.1:8815 copy, stopped).

## Step – Đá bếp T1 đen kim sa (25/11 23:00–23:05) [DONE – live]
Chủ nhà nhắn 25/11 16:00Z: "t1 đá bếp là đen kim sa".
- `mat_kimsa_patch.py <materials.json> <tex_dir>` (idempotent) thêm vật liệu `da_den_kim_sa`:
  - granite đen, hạt ánh kim đồng
  - texture tạo bằng code `tex/da_den_kim_sa.jpg`, 512², 43 KB, scale 0,6 m
- Đặt `da_den_kim_sa` cho `furniture_override.T1.kitchen_counter.top/box_top` (bếp L K-mat-bep-L + mặt nhô K-mat-nho) và `flats.NHA-CHU.kitchen.top`.
- Đã áp vào nguồn `mat/` và `site/mat/`, nên `build_site.py` chạy lại vẫn giữ.
- Backup: `mep/backup/site_materials.before-kimsa.json`, `mep/backup/mat_materials.before-kimsa.json`.
- Chế độ Kết cấu không đổi (màu sơ đồ).
- Các bản phụ (co-pn3, ban-truoc, …) KHÔNG đổi.
- Kiểm tra 8800 `?debug#vat-lieu-t1`: mặt đá đen hạt vàng hiển thị đúng.

## Step – WC5 FOTARI + gạch 60415 (25/11 19:00–23:10) [DONE – live, ĐỀ XUẤT chờ chủ nhà duyệt]
What: 5 WC căn hộ A, B (T2) và D, E, G (T3) theo `3d/work/wc5/wc_layout.json` R2 – bồn cầu 1 khối FOTARI 1330, van T + vòi xịt,
sen cây inox Ø220, phễu vuông CH 9 120, bàn đá treo 700 + lavabo đặt bàn + vòi cao, gương tròn Ø600 dây da, máng khăn MK22, bình nóng
lạnh (vị trí R2); 92 viên/mảnh gạch 60415 (`scene.wc_tiles`, dốc về phễu, cắt chéo, ron 2 mm) + lớp chống thấm/vữa + ngạch đá; sàn T3
nâng (D +65, E +66, G +31 mm); thay đổi xây dựng R2 (hộp ốp B, kính G08a / KT-WC-D rút, cửa kính G 600, xây bù G 75, hộp 100×100 E,
hộp gen A kéo sát tường + hộp gen B/D/G theo đề xuất MEP, ô thoáng A 450, cánh cửa WC cắt chân, sàn S-T2-KHOI khoét dưới A/B).
Lớp "WC mới 25/11" (id wc5) BẬT mặc định; tắt = bố trí cũ y nguyên (đối tượng cũ giữ, cờ wc5_old). Hash: #wc-a #wc-b #wc-d #wc-e #wc-g,
#wc-moi (T3), #wc-moi-t2, #mat-bang-wc-moi-t2 / -t3, ghép được -vat-lieu. 46 mục mep_changes (36 MEP) CHƯA áp: ống mep_dx không dời;
khi bật lớp điện nước có ghi chú "Điện nước đề xuất chưa cập nhật theo bố trí WC 25/11 (chờ duyệt)".
Files (3d/work/wc5/tools/): wc5_scene_patch.py (scene, idempotent, strip → patch), wc5_patch_index.py (50 exact-text patch, marker
"/* ---- WC5:", node --check), make_tile_60415.py (tex/tile_60415.jpg), wc5_build.sh (→ wc5/stage/ + SOURCE_MD5), wc5_promote.sh
(deploy), wc5_qa.cjs (QA ảnh + lỗi console), wc5_owner_shots.cjs + wc5_owner_compose.py (ảnh chủ nhà). Review: wc5/review_3d_log.md.
md5 before: site/scene.json 8505e6978d971771043d7fab063af31f (1 417 129 B), site/index.html 01e053a8896f8c80bf57901b97f0c928 (224 780 B)
  → backup mep/backup/site_scene.before-wc5.json / site_index.before-wc5.html.
md5 after (deployed 25/11 ≈22:55): scene.json da36a919a765cef65c907bb80f3eb8ed (1 598 270 B), index.html 6b9c54ec44497d750b8459befeafda7f
  (247 868 B), mat/tex/tile_60415.jpg 9e47a63eef6bf47468ce2ca9af4bd06e (47 456 B); mat/materials.json không đổi (vật liệu gach_60415
  đăng ký trong index.html).
How to rebuild (thứ tự bắt buộc):
  1. `python3 3d/work/web3d/mep/tools/dx_integrate.py` – CHỈ khi dựng lại MEP; bước này thay site/ từ backup trước-MEP nên XOÁ WC5
     (script in "CHÚ Ý: site đang có WC5…").
  2. `bash 3d/work/wc5/tools/wc5_build.sh` – stage từ site hiện tại (kiểm idempotent cả scene và index).
  3. `bash 3d/work/wc5/tools/wc5_promote.sh` – từ chối nếu site đổi sau khi build; backup (không đè, thêm .N); tex → index → scene
     (.tmp + mv; index trước vì index mới + scene cũ hiển thị y như cũ). Không khởi động lại server.
  4. QA: `node 3d/work/wc5/tools/wc5_qa.cjs http://127.0.0.1:8800/ <out>` (PREFIX=… đặt tên ảnh) → "TOTAL errors 0".
Tests: stage 127.0.0.1:8817 + live 8800, 43 ảnh mỗi lần, 0 lỗi console; public link 200.
Known limits: bậc 65 mm ở cửa T3 không thấy trong view từng WC (mặt cắt bỏ tường cửa) – ghi ở phụ đề + ảnh chủ nhà có ô ngạch nhìn từ
ngoài; bồn cầu dựng bằng các elip xếp tầng (gần thấy bậc); gạch ốp tường vẫn là 300×600 tạm (chưa chọn); hộp gen B/D/G theo đề xuất
MEP (chưa duyệt) trùng hình với hộp trong lớp điện nước khi bật; kính T2 (G04, G08a/b) giữ chân +3,600 (gạch dốc ±5 mm); ống mep_dx
chưa theo bố trí mới.

## Step – Tủ lavabo treo chậu liền + tủ gương ở WC D (80×47) và WC E (60×47) – 26/11/2026 ~09:00
- Chủ nhà (Telegram 01:19Z, ảnh inbox/photo_2470.jpg): "đổi 1 nvs dùng bộ này kt 80x47 và 1 cái khác 60x47". Không chỉ WC → chọn D (80) + E (60); lý do + cách đổi trong `wc5/vanity_2611.json`.
- Dữ liệu: `wc5/vanity_2611.json` (WC, kích thước, vị trí dọc tường, thoát nước; mặc định mặt chậu +0,85, thân 500, tủ gương cao 700 sâu 130 đáy +1,15 – ước theo ảnh).
- `wc5/tools/wc5_scene_patch.py`: đọc vanity_2611.json (mặc định cạnh wc_layout.json; `--vanity` / `--no-vanity`) → ở WC có trong file: bỏ bàn đá + lavabo H871 + gương tròn, thêm `vanity_basin` + `basin_mixer` (thấp 170) + `mirror_cabinet`; checks 25/11 của WC đó tính lại (bồn cầu → tủ, trống trước, cánh cửa, tủ gương ↔ bình NL).
- `wc5/tools/wc5_patch_index.py`: khối mới `JS_VAN` (marker "/* ---- WC5b:") chèn SAU dòng "/* ===== boot ===== */" → các mục 25/11 vẫn "already"; GEN.vanity_basin / mirror_cabinet, KC_PART cab_grey/cab_door, VL material `wc5_tu_xam`. Build từ index gốc (before-wc5) cho kết quả giống hệt.
- Live: scene.json dbf84b93176ab4b8bc0163992efe4c49 · index.html 3c89845abac07471c9e27ff82918bcbe. Backup: mep/backup/site_*.before-wc5.1.*, tools *.before-vanity2611.*. QA: 0 lỗi console (wc-d, wc-e, default, mobile, chip off).

## Step – 26/11 ~10:40: WC terrazzo 30×60 sàn + tường, bỏ kính tắm; máng hút mùi 6 bếp; gạch hành lang AD65077 (LIVE)
- Chủ nhà (Telegram 01:40–01:50Z): photo_2473 "ốp tường + nền nhà vệ sinh + bỏ kính"; photo_2475 máng hút mùi Nefa PLUS 70×40 "các vị trí bếp" + "cho luôn ... tầng 1"; photo_2479 "gạch ốp hành lan t2,t3" (AD65077 600×600 matt).
- WC (workflow wf_a386f2b9-ca8, 7 agents): wc_layout.py/json R3 (gạch 300×600 nền, phễu B/D/G dời ≤ 65 mm, wall_tile kịch trần T2 2,90 / T3 ≈ 2,55, 0 kính, checks/notes/costs/tom_tat R3, 2D vẽ lại); mat_terrazzo_patch.py + make_tile_terrazzo.py (gach_terrazzo_san_3060 / _tuong_3060, 5 phòng WC); wc5_scene_patch.py (kính 56/57/58/96/97/98 → wc5_old, không kính mới, vl floor); wc5_patch_index.py khối JS_TERR "/* ---- WC5c:" (addWcTileM/addWcTile, mặt tường cắt tại mép WC, cột 1/A 1/B, badge 26/11). Tổng gạch ≈ 105 m² → 90 hộp (giả định 8 viên/hộp).
- 3d/work/p2611/: hoods.json + p2611_scene_patch.py (máng range_hood ids cố định 9001…, tủ trên cắt trái/che quạt/phải, T1 bỏ hút mùi âm tủ 609, kệ nổi E cắt; ống: T1 ra tường ranh T1-E04, D/E/G xuyên mái + chụp, A/B ống chờ trần 6,80 – CHƯA có đường ra ngoài) + p2611_patch_index.py (GEN.range_hood trước boot()) + p2611_mat_patch.py (gach_terrazzo_ad65077 → T2-13, T2-14, T3-14; T3-12 giữ chống trơn) ; nối vào wc5_build.sh / wc5_promote.sh (chạy SAU các patch WC5).
- Live: scene 3f1d7afe…, index e4ffedb8…, mat/materials.json cf8b7ed9… (= web3d/mat). Backup: mep/backup/site_*.before-wc5.2.*, mat_materials.before-terrazzo2611.json, mat_materials.before-p2611.json, tools *.before-terrazzo2611.* / *.before-p2611.*. QA 0 lỗi (stage + live).

## Step – 26/11 13:15: R4 – WC B giữ nguyên, ốp tường 2,7 m, WC văn phòng, sảnh chung AD65077 (LIVE)
- Chủ nhà 04:50–04:58Z: WC văn phòng T2-11 làm như các WC (p2611 office_wc: terrazzo sàn + tường, bỏ kính T2-G11); sảnh chung T2-12, T3-13 → AD65077; "wc ốp cao 2m7"; WC B là WC cũ dùng lại, chọn (a) giữ nguyên hoàn toàn.
- Workflow wf_77e3af2f-d06: wc_layout R4 (wcs A, D, E, G + kept_wcs.B; costs 4 combo), wc_draw (bo_tri_4_WC.pdf), wc5_scene_patch (B không đụng), wc5_patch_index (JS_KEEP, JS_WALL "WC5e" – mặt tường T2-11), mat_terrazzo_patch (T2-08 trả về mapping cũ; 2,7 m), p2611 texts.
- Live: scene 2f6878489375d5a1f4a93383be5ddbe5, index f12246b436daf2fee0117ce40ed0d4ca, materials 8c1d91a80c71c71f6e8897ce5b733483. QA 0 lỗi. Chờ MEP: ống thoát chung TH1 Ø90 + nước ngưng ĐH căn B khi giữ WC B.

## Step – 26/11 ~16:00: Tường mới / cũ 2 màu – công tắc, chú giải, #tuong-moi (STAGE, chờ promote)
- Chủ nhà (Telegram 14:17Z): "quay lại site 3d, tường nào xây mới thì thêm màu cho phân biệt với tường cũ".
- `3d/work/p2611/wallnew_patch_index.py`: khối "/* ---- WALLNEW:" … "/* ---- /WALLNEW ---- */" chèn TRƯỚC khối P2611 (p2611_patch_index.py coi đoạn marker P2611 → boot() là của nó); chỉ bọc hàm refresh, loadTextures, renderLegend, renderMatLegend, syncButtons, showInfo, parseHash, buildChips. scene.json không đổi.
- Phân loại = wallLayer(): mới = wall_new (ALC xây mới, xây bịt, hộp gen mới / đề xuất), cũ = wall_old (gạch hiện hữu, hộp gen hiện hữu), kính giữ nguyên. Số tường (lớp WC mới bật): T1 6 mới / 18 cũ, T2 19 / 16, T3 33 / 4 (T3 cũ = 4 tường chắn mái P01–P04; ALC trên đó là tường riêng → cam).
- Màu: 3D #F5B27A cam nhạt (nhạt hơn thép #D9822B để cột thép vẫn thấy), poché mặt bằng #E8873A, cũ #A9A39A (poché xám đậm). Công tắc "Tường mới / cũ" đầu mục Lớp hiển thị: mặc định BẬT ở Kết cấu, TẮT ở Vật liệu (bật ở VL = mặt tường cam / xám, bỏ vân, ánh sáng VL giữ); "Về mặc định" trả về mặc định. Chú giải KC (2 ô thay "gạch hiện hữu" + "tường, sàn ALC" → "Sàn ALC 100 mới"), nhóm riêng trong chú giải VL (+ dòng phá dỡ khi bật lớp đó), dòng caption 2 màu, chip Tường cũ / Tường ALC mới đổi màu, thẻ tường thêm hàng "Mới / cũ: Xây mới / Hiện hữu – giữ".
- Hash: #tuong-moi ở bất kỳ đâu (#tuong-moi-t3, #mat-bang-tuong-moi-t2, #vat-lieu-tuong-moi-t3 …) = bật ở cả 2 chế độ; hash cũ không đổi.
- `wc5/tools/wc5_build.sh`: thêm bước wallnew + kiểm idempotent (WC5 + P2611 index patch vẫn "unchanged" trên kết quả). Stage index 3f231c91c03fb7d0189a41b33dc28d05 (scene 2f687848…, materials 8c1d91a8… = live). Deploy: `wc5_promote.sh` như cũ.
- QA (stage, server tạm 8897): `p2611/wallnew_qa.cjs` 17 case (màu pixel tường lấy qua __hqWN.probe ?debug: KC cam / xám, tắt → trắng / xám, mặt bằng poché, VL tắt / bật, sáng + tối, thẻ tường, hash cũ #wc-moi #vat-lieu-t2 #mat-bang-t3 #mat-bang-de-xuat-t3 #de-xuat-dien-nuoc) + `p2611/wallnew_shots.cjs` 11 ảnh → 0 lỗi console, 0 case hỏng.

## Step – 26/11 tối: Tường mới / cũ – sửa sau QA, bản 2 (STAGE, chờ promote)
- `p2611/wallnew_patch_index.py` bản 2 (khối WALLNEW thay tại chỗ, vẫn idempotent; wc5_build.sh không đổi): (1) xem cận WC (#wc-moi, #wc-moi-t2, #wc-a … #wc-g, nút WC nhanh) mặc định TẮT → giống hệt live (0 px khác); bật tay trong WC thì giữ cho các WC sau, #wc-moi-tuong-moi = bật, "Về mặc định" tắt lại; ghi chú nhỏ dưới công tắc khi đang tắt sẵn. (2)+(3) tường mới #E8873A (đúng như đã hứa) + tự sáng 15 % → mặt khuất vẫn cam (trung vị 204,117,49; trước 179,128,86); khi bật + lớp "Tường ALC mới" hiện: khung thép tô sẫm #30363B (galv #7A8389, giằng #24282C; đan mái giữ xanh) ở 3D KC và poché mặt bằng (cả VL) → cột thép là ô sẫm trên poché cam; chú giải / chip / thẻ thép theo; "Chỉ xem kết cấu" (tắt tường) giữ thép cam. (4) mặt bằng / mặt đứng: chú giải ngắn đặt cạnh thước tỷ lệ (absolute, không đổi khung) thay dòng caption → khung mặt bằng như live (#mat-bang-t1/t2/t3, de-xuat-t3, mat-tien, mat-sau-t2, phone t2/t3: tắt công tắc = 0 px khác live, không cần bấm lại tầng); 3D vẫn có dòng caption.
- Stage index 91e362e0918c7d8bea9bc15641d475ca (scene 2f687848…, materials 8c1d91a8… = live; SOURCE_MD5 = live hiện tại).
- QA (server tạm 8896 stage / 8899 bản sao live, đã tắt): scratchpad wallnew/qa2/fix_qa.cjs ALL PASS (7 WC = live, luồng WC, 8 khung mặt bằng = live, thép sẫm 3D 23/24 · mặt bằng T3 14/14 · T2 4/4 · VL 14/14, cam lại khi tắt / tắt lớp ALC / Chỉ xem kết cấu) + `p2611/wallnew_qa.cjs` 19 case (thêm wc-a, wc-moi-tuong-moi) 0 hỏng + `wallnew_shots.cjs` 11 ảnh, 0 lỗi console.

## Step – 26/11 tối: Tường mới / cũ – PROMOTED (LIVE)
- wc5_promote.sh: backup site_*.before-wc5.6; live index 91e362e0918c7d8bea9bc15641d475ca (scene, materials không đổi). QA trên live 127.0.0.1:8800: `p2611/wallnew_qa.cjs` 19 case, 0 hỏng, 0 lỗi console. Đã gửi chủ nhà link #tuong-moi, #tuong-moi-t3, #mat-bang-tuong-moi-t1/t2/t3.

## Step – 27/11 sáng: 2 tường T2 → tường cũ (LIVE)
- Chủ nhà (photo_2566, "cam thành xám"): T2-W06-B (id 31) và T2-W04 (id 26) đổi alc_new → existing_brick ("hiện hữu – giữ").
- Patch 3d/work/p2611/wallold2711_scene_patch.py, gọi trong wc5_build.sh sau p2611_scene_patch.
- Promote: backup site_*.before-wc5.7; scene.json md5 9f2207ca799a7577336fe8aae58da864. index.html và materials.json không đổi.
- QA: 19/19 trên stage và live, 0 lỗi console. Pixel diff chỉ khác ở 2 bức tường.
- Chưa sửa: khối lượng (qty_t2.csv, tong_hop, bo_tri_tam_tuong.csv: 14 tấm), dữ liệu 2D, PCCC, đánh giá báo giá thợ nề. Chờ chủ nhà xác nhận.
- Lưu ý: web3d/scene.json gốc chưa đổi → luôn deploy bằng wc5_build.sh + wc5_promote.sh.

## Step – 28/11 sáng: PN3 tầng 1 ốp than tre (LIVE ~05:57Z)
- Chủ nhà 05:31Z: "ốp pn3 tầng 1 nhé! mặt hướng bếp thì ốp màu bếp! mặt trước sơn trắng, mặt trong màu xanh đậm – hãy tìm vật liệu tấm ốp tường than tre".
- Cách làm: patch 3d/work/p2811/ (cấu hình pn3t1.json), gọi trong wc5_build.sh sau wallnew. TEX của wc5_promote.sh thêm 2 texture than_tre_*.
  - pn3t1_mat_patch.py:
    - thêm vật liệu than_tre_xanh_dam #24324A và than_tre_sage #8F9888 (= cánh tủ bếp dưới tu_bep_duoi_xanh); texture tấm 1,22 m có khe;
    - T1-06 walls = navy, bỏ len;
    - T1-10 feature_walls += sage.
  - pn3t1_scene_patch.py: thêm view pn3-t1 / pn3-t1-bep.
  - pn3t1_patch_index.py, khối PN3T1 đặt trước WALLNEW:
    - FEATURE sage cho mặt N02 phía hành lang (y −6,56);
    - tách khối E13 tại x 5,42;
    - capWall cho E10/E11/N01/N02/N07/E13: mặt đầu tường lấy màu của phòng nó nhìn vào;
    - cột BTCT T1 có mặt nhìn vào PN3 → navy;
    - hash #vat-lieu-pn3 / #vat-lieu-pn3-bep, kèm caption riêng.
- QA độc lập (wf_f7ad81f5-792) phát hiện cột 1/B còn trắng, dải 10 cm đầu E11 màu be, mép ô cửa sổ màu be. Đã sửa, rồi kiểm lại bằng mắt; live 0 lỗi console.
- Live: scene cbbe41fc…, index 32aa3cb7…, materials 7e1ccb41…. Backup: mep/backup/site_*.before-wc5.8 (hậu tố N tiếp theo), wc5_build.before-pn3t1.sh, wc5_promote.before-pn3t1.sh.
- Nghiên cứu vật liệu (wf_dab53304-47f):
  - Navy trơn gần như không có. Gần nhất: VHOME TT18 xanh coban (mặt mờ, sáng hơn), TT20 xanh ghi.
  - Sage: iWood iS-10 (bóng, ~350k/m²), Hobi Wood HB305 (mờ, xanh hơn, ~243k/m²).
  - Giá: 8 mm trơn 285–350k/m²; trọn gói ĐN 405–630k/m².
  - Khối lượng: PN3 trong ~37 m² ≈ 12 tấm 1220×3000; mặt sage ~11,5 m² ≈ 4 tấm; tổng ~20–30 tr.
- CHỜ chủ nhà: giữ xanh đậm hay chuyển 3D sang màu TT18/TT20; xin mẫu thật để so.
- Không áp vào web3d/mat nguồn. Lý do: các bản co-pn3/ko-pn3 có PN3 khác vị trí. Chạy lại wc5_build.sh là có lại patch.

## Step – 29/11 sáng: PN3 đổi màu + bếp T1 theo ảnh + hành lang T3-12 + tủ lạnh/máy giặt căn hộ (LIVE ~07:00Z)
- Chủ nhà 06:24Z (+ photo_2614 bếp T1 thật: cánh tủ trắng kem bóng, đá đen, kính ốp lưng bếp xám): "mặt ngoài bếp đang màu xám này mà sao thành xanh – 1/ đổi màu xanh ngoài vào trong, 2/ sửa màu xám cho bếp"
  → p2811/pn3t1.json: trong PN3 = than_tre_sage; mặt T1-N02 phía hành lang = than_tre_xam #4A4E52 (đo trên ảnh kính ốp bếp); than_tre_xanh_dam giữ trong thư viện (không dùng);
    kitchen_t1: vật liệu kinh_op_bep_xam #4A4E52 (kính sơn, roughness 0,06), rooms[T1-02].backsplash + furniture_override.T1.kitchen_counter.backsplash → kính xám,
    doors/box_sides → tu_bep_trang (trước tu_bep_duoi_xanh sage), flats.NHA-CHU.kitchen tương tự; giá trị cũ ở rooms[T1-02].before_2911.
  → pn3t1_patch_index.py: GEN.kitchen_counter của phòng T1-02 dời tấm ốp lưng ra trước tường 2–14 mm (trước đó nằm lọt vào tường, mặt trùng mặt tường → z-fighting lộ ra khi đổi sang xám).
  → góc nhìn pn3-t1-bep mới: pos [10.2,−8.3,5.2] target [4.4,−8.1,1.0] (thấy bếp + mặt xám + trong PN3 sage).
- Chủ nhà 06:27Z "Hành lang trước căn G sao khác vật liệu với hành lang bên?? … tầng 2 cũng thế": T3-12 (ban công + lối từ thang, trước căn G) gach_ngoai_600 → AD65077 (p2611/hoods.json corridor.rooms);
  T2-14 (lối trước văn phòng) đã là AD65077 từ 26/11. Tổng AD65077 hành lang + sảnh chung 29,3 m² (+4,9). Chiếu tới thang sắt T2/T3 vẫn là thép tấm của thang (chưa đổi).
- Chủ nhà 06:35Z "tủ lạnh căn hộ 55x55x155 / máy giặt 85x60x55": p2911/appliances.json + appl_scene_patch.py (strip→patch, kiểm hộp cũ) – tủ lạnh A, B, E, G 0,55×0,55×1,55 (giữ góc tường);
  máy giặt B, D, E, G cao 0,85 × rộng 0,60 × sâu 0,55. Cờ: quầy B cao 0,85 → máy 0,85 không lọt (cần quầy 0,90 như T3); căn D chưa có tủ lạnh, căn A chưa có máy giặt trong 3D.
- wc5_build.sh: + P29 appliances patch + kiểm idempotent; need/tex list + than_tre_xam, kinh_op_bep_xam; wc5_promote.sh TEX + than_tre_xam.jpg.
- Live: scene 4e16a1bd297fa00030cc013a12a38796 · index b5f5c94a1e46c2d457f229f49896de9a · materials 4acad7ef0146d5cbccb226e441da5f3c (backup suffix .9); source web3d/mat có T3-12 (p2611, backup mat_materials.before-p2611.4.json).
- Backup cấu hình: web3d/mep/backup/{pn3t1.before-2911.json, pn3t1_mat_patch.before-2911.py, hoods.before-2911.json, wc5_build.before-2911.sh, wc5_promote.before-2911.sh}.
- Kiểm stage 127.0.0.1:8877 (Playwright): 0 lỗi console; ốp lưng bếp xám liền, không z-fight; T3-12 trắng như hành lang.

## Step – 29/11 08:15Z: nâng quầy T2 0,90 + đủ tủ lạnh / máy giặt 5 căn hộ (LIVE)
- Chủ nhà 07:47Z: "có nâng hết các căn nhé! bố trí máy giăt + tủ lạnh đầy đủ" (trả lời 3 câu hỏi a/b/c lúc 07:05Z).
- `3d/work/p2911/kitchens.json` + `kitchen_scene_patch.py` (chạy TRƯỚC p2611 để máng hút mùi + tủ trên cắt tính lại): quầy A, B 0,85 → 0,90 (chậu, bếp từ +0,05; máng +0,05 → vẫn cách mặt bếp 0,65); bếp từ A dời +0,12 m (y −3,203…−2,903) chừa hốc máy giặt; quầy D rút còn x 2,47–4,97 (2,50 m), tủ trên D (id 749, nằm trong meta.p2611.removed) cũng dừng tại 4,97. Giá trị cũ trong meta.p2911_kitchen (pop + append lại → thứ tự meta ổn định).
- `appliances.json` + `appl_scene_patch.py`: thêm A-may-giat (id 8901, T2-02, x 6,08–6,63 · y −3,835…−3,235, giữa chậu và bếp từ) và D-tu-lanh (id 8902, T3-02, x 5,02–5,57 · y −4,95…−4,40, back y0, góc cuối quầy phía sảnh); D-may-giat dời vào x 3,70–4,30 (giữa bếp từ và chậu); bỏ cờ ⚠ B. Id < 9001 vì wc5_scene_patch đánh id từ max(id)+1 (id 99xx làm lệch toàn bộ id WC5). mep_dx (đề xuất M&E 24/11) – 9 mục theo máy: ổ cắm máy giặt A đổi tên (bỏ "dự phòng"), đầu chờ bếp từ A +0,12, ổ cắm tủ lạnh D ra sau tủ +0,50, ổ cắm/vòi/phễu máy giặt D + ống phễu Ø60 dời theo máy, ống góp nước xám D bỏ đoạn đầu x 5,25–4,60, nhánh lạnh bếp D lên tại x 4,40. Căn A còn THIẾU vòi + phễu máy giặt (KS M&E).
- Góc nhìn mới #bep-a #bep-b #bep-d #bep-e #bep-g (views p2911 trong appliances.json; khối index "P2911" trước PN3T1 – `p2911_patch_index.py`).
- Build: mọi patch idempotent; build lại từ bản live mới cho cùng md5 (điểm cố định). LIVE scene a16c0941afd808746817753ce1749bc9, index 496bbb67911a8f61f340fa332198351a, materials không đổi; backup .10. Kiểm trên localhost:8800: 5 góc bếp + pn3 + wc-a mở đúng, 0 lỗi console.
- T1 (bếp nhà chủ đang dùng) giữ 0,85.

## Step – 29/11 ~09:15Z: chiếu tới thang sắt T2/T3 lát AD65077 (LIVE)
- Chủ nhà 08:47Z "có" (trả lời "có lát gạch luôn chiếu tới thang sắt T2/T3 không?").
- `3d/work/p2911/landings.json` + `landing_scene_patch.py` (patch scene CUỐI chuỗi; key meta p2911_landings pop + append → điểm cố định): stairs TOI-T2 (0,81 m²), TOI-T2-MOI (1,935), TOI-T3 (0,81) → "finish": gach_terrazzo_ad65077 + ghi chú (sàn thép kín + lớp lót; mặt gạch = mặt hành lang, bậc cuối đều; KS kiểm tải ≈ 50–100 kg/m²). Tổng +3,555 m² (không chồng với T2-14 / T3-12 – phòng dừng ở x 15,90 / 15,86). AD65077 hành lang + sảnh + chiếu ≈ 32,8 m² chưa hao hụt.
- Khối "P2911" trong index: bọc vlSimple (stair có finish → giữ thân thép + lớp gạch 12 mm trên mặt, card "Lát") + finAdd; hash #vat-lieu-chieu-toi-t2 / -t3 (views trong landings.json).
- LIVE scene 65d233df5cd8660d8bbcac7c62c2a6af, index 59839e5748de929d18e17cd785f42b4e (backup .11); build lại = cùng md5; localhost:8800 0 lỗi console.

## 29/11/2026 ~11:40Z – T1 bàn ăn nối đảo bếp + bỏ tủ thấp hành lang (LIVE)
- Chủ nhà 10:59Z (photo_2628/2629) "bỏ bàn ăn ở xanh lá + sửa thêm bếp thành khu bàn ăn", 11:21Z "bỏ tủ này đi" (photo_2631), 11:26Z "vuông góc với góc L của bếp" (photo_2635), 11:27Z "bằng mặt bếp" → 11:30Z "để bàn thấp hơn" (chốt bàn 0,75 + ghế ăn thường).
- `3d/work/p2911/t1_dining.json` + `t1_dining_scene_patch.py` (scene patch CUỐI, sau landings): bàn 571 dời về x 6,725–9,125 / y −8,85…−7,95, mặt đá trắng vân mây 0,75 (luồn 0,30 dưới mặt đá nhô 568), kệ gỗ sồi đầu bàn id 8903 (type table_shelf), 6 ghế 572–577 dời 3 + 3; bỏ 569/570 (ghế quầy), 580/581 (tủ thấp + ghế băng hành lang) – lưu nguyên vẹn trong meta.p2911_t1_dining.
- Khối P2911 (`p2911_patch_index.py`, backup .before-1059): dining_table "top_only" chỉ vẽ mặt, GEN.table_shelf, furnEntry đọc o.vl, hash #ban-an-t1 / #hanh-lang-t1. `wc5_build.sh` backup .before-1059.
- Live scene 42ef2368…, index 3afcd9f9…, materials 4acad7ef… (không đổi); build lại từ live ra cùng md5; 0 lỗi console.

## 29/11/2026 ~12:00Z – HỦY lát AD65077 trên chiếu thang sắt (LIVE)
- Chủ nhà 11:42Z "chỗ hành lang ốp ra ngoài sắt làm gì" + 11:47Z "ko đang nói chỗ ốp gạch ad65077" → bỏ gạch trên TOI-T2, TOI-T2-MOI, TOI-T3 (đã lát 09:15Z theo câu "có" 08:47Z). Gạch AD65077 dừng ở mép hành lang T2-14 / ban công T3-12; AD65077 ≈ 29,3 m².
- `p2911/landings.json` (backup .before-1147): items / views rỗng, bản cũ giữ trong "cancelled_1147"; `landing_scene_patch.py` (backup .before-1147) strip thêm cả views của lần chạy trước → stairs 479–481 trả info gốc, không "finish", bỏ views chieu-toi-t2/-t3. Khối P2911 giữ nguyên (không có finish → không vẽ lớp gạch; hash chieu-toi không còn view → bỏ qua).
- Live scene 647666b1…, index 3afcd9f9… (không đổi); build lại từ live cùng md5; 0 lỗi console. Báo giá thợ nề (workflow quote-revert-landings, có kiểm độc lập OK): bỏ TOI_T2/TOI_T3/LOT, giữ T3-12 → AD65077; mọi tổng về đúng số 26/11 (cả nhà đủ việc +15–20% 199–208 tr, + giàn giáo 209–228 tr; 215 tr trong khoảng); backup .before-1147; sửa thêm 2 lỗi làm tròn có từ 26/11 trong .md (dòng phá tường T2 1,3→1,2; vá nền chân thang 0,7→0,6).

## 29/11/2026 ~12:25Z – bếp T1 đổi bố trí (chủ nhà 11:58Z "tôi đổi ý", photo_2648) (LIVE)
- Bỏ bán đảo (563 phần chân L cũ, 568 mặt đá nhô, 567 máy rửa bát âm tủ, 569/570 ghế quầy); chân L mới dọc vách WC1 x 2,87–3,47, y −9,20…−8,20; bếp từ 565 xoay đặt trên chân L (chỗ tủ lạnh cũ) – trong `p2911/kitchens.json` (chạy trước p2611 để máng hút mùi theo); tủ trên 608 rút về x 6,125 (không còn bị p2611 cắt).
- `p2611/hoods.json` T1: back x0, wall 2,87, bỏ "cabinet", route mới kind "path" (ống Ø150 lên +2,35, về tường tây rồi dọc tường tới lỗ cũ x ≈ 5,46) – `p2611_scene_patch.py` thêm kind "path" (backup .before-1158; bản cũ trong hoods.json "before_2911").
- `p2911/t1_dining.json` (bản bàn đá nối đảo lưu ở "superseded_1158"): chậu 564 x 4,90–5,40, tủ lạnh 566 x 6,125–6,825 sát tường tây, máy rửa chén để bàn mới id 8904 (x 5,53–6,08 trên mặt đá), bàn ăn + 6 ghế về chỗ cũ, view bep-t1 (#vat-lieu-bep-t1; hash cũ ban-an-t1 → bep-t1), hanh-lang-t1 giữ. `t1_dining_scene_patch.py` thêm "old_p" (kiểm đa giác).
- Build lần 1 lệch md5 một lần (meta p2911_kitchen.where của 608: removed → furniture) → promote 2 lần; live scene 5b8b9249…, index aa82b438…; build lại từ live cùng md5; 0 lỗi console.
- Báo chủ nhà M&E: ống hút mùi ≈ 3,5 m + 3 co về lỗ cũ; dây bếp từ CB riêng sang vách WC1; cấp/thoát chậu dời ≈ 0,85 m, máy rửa chén lấy nước van chia + xả chung xi phông; công tắc 2 chiều cầu thang tường tây x ≈ 6,55 bị tủ lạnh che.

## 29/11/2026 ~13:10Z – ống hút mùi T1 ra sau nhà + tủ lạnh sang phía phòng ăn (LIVE)
- Chủ nhà 12:58Z "tất cả ống thoát nhà bếp phải đưa ra sau nhà" (photo_2651 khoanh ống dọc tường tây) + "tủ lạnh qua đây để bếp dài thêm" (photo_2652).
- `p2611/hoods.json` T1 route path: ống Ø150 lên +2,95, thẳng qua trần WC1 ra tường sau T1-E01 (x 0), chụp mưa hướng −x (không còn đi tường ranh tây T1-E04 "cấm"). Backup .before-1258.
- `p2911/kitchens.json` 608 tủ trên x 2,87–6,875; `t1_dining.json` quầy dài x 2,87–6,875 (4,005), tủ lạnh 566 x 6,885–7,585 phòng T1-03 sát tường tây (ổ cắm cũ dien-36 sau tủ; công tắc cầu thang x 6,55 nằm ở ốp lưng). Backup .before-1258.
- Ống thoát nước chậu + máy rửa chén: chỉ ghi chú (D60 âm sàn dọc tường tây về sau, nhập đường thoát lavabo WC1 → hố ga → bể phốt), chưa vẽ 3D. Đã hỏi chủ nhà "tất cả" có gồm bếp T2 A/B (đang ống chờ trần) không.
- Live scene 31096e75…, index aa82b438…; build lại từ live cùng md5; 0 lỗi console.

## 29/11/2026 ~13:25Z – bếp T1: tủ lạnh 2 cánh, máy rửa chén sát tủ lạnh, nồi chiên góc L (LIVE)
- Chủ nhà 13:08Z "t1 tủ lạnh 2 cánh, thêm nồi chiên ko dầu trong góc L, máy rửa chén cạnh tủ lạnh r tới lavabo rửa chén, k có trống như hiện tại".
- `p2911/t1_dining.json` (backup .before-1308): tủ lạnh 566 side by side 0,91×0,72×1,78 (x 6,885–7,795; viewer vẽ 2 cánh đứng khi W ≥ 0,8), máy rửa chén 8904 x 6,31–6,86, chậu 564 x 5,73–6,23, nồi chiên không dầu mới id 8905 (type air_fryer, góc L x 2,92–3,27 y −9,77…−9,42, back x0). Khối P2911 (`p2911_patch_index.py`, backup .before-1308): GEN.air_fryer.
- Live scene 9efd508b…, index 9d479feb…; build lại từ live cùng md5; 0 lỗi console.

## 29/11/2026 ~13:55Z – ống hút mùi căn A, B, D, E ra tường sau; G tạm giữ lên mái (LIVE)
- Chủ nhà 13:08Z "đổi các phòng abdeg" (theo 12:58Z "tất cả ống thoát nhà bếp phải đưa ra sau nhà"). Workflow hood-ducts-to-rear (5 agent dò tuyến theo hình học scene + 1 agent kiểm độc lập).
- `p2611/hoods.json` (backup .before-1308; bản cũ mỗi bếp trong "before_2911"): A path 8,3 m (dưới dầm D7, trần khách + dọc tường PN A trên tủ áo, ra trục 1* y −3,70 z 6,74); B 5,0 m (dải trần bếp + trần WC B, y −9,38 z 6,735); D 5,0 m (trên bếp + trần WC D, y −3,80 z 10,30); E 6,5 m (sát vách WC + PN E, y −9,30 z 10,35); G: ra sau phải đi ≈ 6,7 m qua căn E + đụng chụp E → TẠM giữ lên mái, dịch y −9,59 né kèo DM-A4 (ống thẳng cũ chạm 0,08 m). `p2611_scene_patch.py` (backup .before-1308): kind "path" thêm "roof_end".
- Đã hỏi chủ nhà G: (1) giữ mái (2) qua căn E (13–15 m, vòng chặn lửa T3-W14, chụp phải dời E sang y −7,46) (3) máy hút mùi tuần hoàn.
- Cần KS M&E chỉnh bản đề xuất 24/11: A ống đồng dx-dh-24 luồn dưới ống tại x 4,03; B ống lạnh dx-cap-70 vòng ống đứng + ổ cắm dx-dien-216; D ổ cắm dx-dien-280; E ổ cắm dx-dien-312; chụp ≤ 200 × 300 (B né DP-SAU-2; D/E dưới máng xối sau).
- Live scene c78ddc26…, index 9d479feb…; build lại từ live cùng md5; 0 lỗi console (bep-t1, bep-a…g, mat-sau).

## 29/11/2026 ~14:10Z – quạt hút WC không lên mái (LIVE)
- Chủ nhà 13:39Z "các nvs đều có ống hút mùi nvs, nên nối ra theo ống hút mùi bếp luôn, ra sau nhà, ko lên mái".
- `p2911/appliances.json` "mep" (backup .before-1339): dx-dien-354 ống Ø100 WC E lên +10,15 → ngang 0,85 m xuyên T3-W30 → nối chữ Y vào ống đứng hút mùi bếp E; dx-dien-356 (xuyên mái P-QH1) đổi thành chạc Y + van một chiều tại (5,10; −8,85; +10,15), fl T3; dx-dien-355 (nhánh WC G) + quạt 324/351 sửa chữ. `p2611/hoods.json` (backup .before-1339): route_txt E ghi nhận nhánh WC; T1 ghi chú quạt WC1 nối Y vào ống bếp T1 trên trần WC1.
- Giữ: WC A/B/D quạt ô thoáng tường sau; WC VP cửa gió mặt tiền (hỏi chủ nhà nếu muốn ra sau qua trần bếp B). Ống thông hơi thoát nước vẫn lên mái.
- Bếp G: chủ nhà "ko lên mái" → chờ chọn: qua căn E ra sau (13–15 m) hoặc máy tuần hoàn; 3D tạm vẫn lên mái.
- Live scene 42627a1f…, index 9d479feb…; build lại từ live cùng md5.

## 29/11/2026 ~14:40Z – bếp G ra sau qua căn E + tủ đứng T1 (LIVE)
- Chủ nhà 13:50Z "1/ qua căn E 2/ thêm 1 tủ đứng giữa tủ lạnh và máy rửa chén, dời máy rửa chén vào 50cm, tủ cao tới trần để nhiều ngăn cao 60cm…".
- `p2611/hoods.json` (backup .before-1350): G path thẳng y −9,35 z 10,35 qua T3-W31/W14 (vòng chặn lửa)/W30/W25/W03, 13,1 m 2 co; E dời y −7,46 (7,7 m, trụ giữa WE-PN/WE-PK); chụp T3 sâu ≤ 150 (dưới máng xối sau). Workflow verify-g-e-ducts: G đạt; E sửa 3 lỗi → `p2911/appliances.json` mep (backup .before-1350): dx-dh-59 + ống lồng dx-dh-158 xuyên T3-W23 hạ +10,15 (cách ống E 0,114), chạc Y dx-dien-356 về tim ống đứng E (5,06; −8,95), nhánh dx-dien-354 theo; ổ cắm dx-dien-312/216/280 dời 0,20–0,22 m khỏi quạt.
- T1: tủ đứng mới id 8906 (type tall_shelf, x 6,375–6,875, 0–3,25 đáy dầm, 5 ngăn 0,60), máy rửa chén x 5,81–6,36, chậu x 5,23–5,73, quầy + tủ trên 608 về x 6,375 (`t1_dining.json`, `kitchens.json`, GEN.tall_shelf trong `p2911_patch_index.py`; backup .before-1350). Công tắc cầu thang x 6,55 bị tủ đứng che → dời.
- Live scene dc6e1269…, index 34035584…; build lại từ live cùng md5; 0 lỗi console.

## 29/11/2026 ~16:05Z – chế độ "Người đi" (LIVE)
- Chủ nhà 14:34Z "thêm người đi trong khung và view của người đó đc ko". Workflow walk-mode-viewer (agent viết + agent kiểm độc lập: pass, chỉ lỗi nhỏ).
- `p2911/walk_patch_index.py`: khối index "WALK" (trước khối P2911; bọc parseHash, applyCamera, fit3D, refitForSheet, setFloor, setView, wc5SetView, wc5Leave, groupState, updateClip, updateTitles, syncButtons, stepDoors, resize, select, focusAt, setShadows). Người 1,65 m, lưới A* 0,1 m mỗi tầng (tường, lan can, kính, đồ đạc nở theo bán kính thân 0,21), chạm sàn để đi, cần điều khiển, WASD/mũi tên; "Theo sau" (cắt ngang sàn + 2,43) / "Mắt người" (1,55 m, near 0,05, hiện mọi tầng làm trần); hash #nguoi-di[-t1|-t2|-t3][-mat-nguoi]; cửa tự mở khi đi. `wc5_build.sh` (backup wc5_build.before-walk.sh) thêm bước + kiểm idempotent mọi index patch.
- Sửa thêm sau kiểm: CLIP_H 2,40 → 2,43 (lốm đốm ở đỉnh tường/cửa sổ cao đúng 2,40 / 6,00); đổi sang "Mắt người" khi chưa đi thì dùng điểm đứng hướng cửa căn A/D (backup walk_patch_index.before-fix1.py).
- Lỗi nhỏ còn lại (đã báo chủ nhà phần chính): không đi cầu thang; cửa ẩn trong lưới (tắt "Mở cửa đi" lúc đi thì xuyên cánh cửa); ghế/chậu cây chỉ chặn đúng chân (người chồng lên ghế); camera theo sau dốc trong phòng chật; chạm lần đầu ở T1 có thể đi ra sân trước.
- Live scene dc6e1269… (không đổi), index 6f74820f…; build lại từ live cùng md5; 0 lỗi console (phone 390×844 + desktop).

## 30/11/2026 – bản vẽ vị trí lắp tường ALC tầng 1 + 2 (gửi chủ nhà bản 1 ~12:30Z, bản 2 ~13:00Z)
- Chủ nhà 11:19Z "mặt bằng + mặt đứng vị trí thi công alc, kích thước cụ thể"; 11:32Z "alc tới trần"; 11:38Z bỏ lỗ ống; 11:40Z không chia tấm, chỉ vị trí + kích thước vùng lắp; 12:01Z chỉ T1 + T2; 12:35Z "T1-N06 có xây bít / T1-N04 ko xây / T2-W05c-B ko xây, đã có sẵn k cần ghi chú".
- `3d/work/ban_ve_2d/alc_thi_cong_3011/`: alc_walls_3011.py (+ _ban2.py hậu xử lý) → alc_walls_3011.json; ve_alc_T1_T2.py → ALC_thi_cong_T1_T2_3011.pdf (6 tờ A3 1:50: ALC-00 ghi chú + bảng m², ALC-01/02 mặt bằng định vị, ALC-11/12/13 mặt đứng), png_T1_T2/, dxf_T1_T2/ (mm giấy) + dxf_T1_T2/mm_thuc/; bản 1 trong v1/.
- Bản 2: T1 3 tường (N01 2460, N02 3550, N06 800 bịt tới +2,20) net 20,77 m²; T2 14 tường net 55,97 m²; tổng net 76,74 m² (gross 88,87). Kích thước tới mặt cột/tường cũ (W05d 1097, W08 1085, W10 2387, W11 1200, W12c 750, W17 1225).
- 3D: T2-W05c-B → tường cũ (thêm vào `p2611/wallold2711_scene_patch.py`, backup .before-3011); LIVE scene f2a3325c…. CHƯA sửa 3D: T1-N04, T1-N07 (không xây) vẫn vẽ như ALC mới.
- 30/11 ~13:20Z BẢN 3 (chủ nhà 13:09Z "T2-W05-D ko xây"): T2-W05d KHÔNG XÂY (nét đứt đỏ), bỏ khỏi mặt đứng/bảng; bỏ chữ T2-W05c-B ở bìa; tên W12c y −7,25..−8,00. Net T1 20,77 + T2 54,16 = 74,93 m² (gross 85,30); T2 13 tường. Bản 2 lưu ở v2/. Kiểm v2 còn lỗi nhỏ chưa sửa: vài đường dẫn nhãn cắt qua số (W07b-B, W14a-B, W12c, W16a, W10), chữ "lanh tô" 1,65 mm, đầu T2-W10 chồng 25×47 với đầu tường cũ T2-W05c. 3D chưa bỏ T1-N04, T1-N07, T2-W05d.
- 30/11 ~13:25Z BẢN 4 (chủ nhà 13:15Z "cửa pn3 là 940x2200"): D-PN3 trong T1-N01 900 → 940, giữ tim (900 | 940 | 620), thêm khối A5 trong alc_walls_3011_ban2.py; net T1 20,68 + T2 54,16 = 74,84 m². v3/ = PDF bản 3 (đã gồm cửa 940, nhãn "bản 3"). VIỆC TIẾP: cập nhật 3D – cửa D-PN3 940, bỏ T1-N04, T1-N07 (trả cửa sổ S6), T2-W05d (đã hứa chủ nhà).
- 30/11 ~13:45Z 3D LIVE (scene 7444d1f3…): `p3011/walls3011.json` + `walls3011_scene_patch.py` (bước mới sau wallold2711 trong wc5_build.sh, backup wc5_build.before-3011.sh): bỏ T1-N04, T1-N07 (trả cửa sổ S6-PN3 id 8907/8908), T1-N06 st "xây bịt", cửa D-PN3 940×2200 giữ tim (tường T1-N01 + cánh + khuôn). Build lại từ live cùng md5. CHỜ chủ nhà: T2-W05d là tường cũ có sẵn hay để trống (3D vẫn vẽ ALC mới).
- 30/11 ~13:55Z: chủ nhà 13:29Z "t2-w05d đã có sẵn tường và cửa" → 3D LIVE (scene 40bad751…): T2-W05d thêm vào wallold2711 (tường cũ + cửa D-T2-05 có sẵn); bản vẽ BẢN 5 (W05d như tường cũ, không ghi chú; v4/ = bản 4). Net 74,84 m² (T1 20,68 + T2 54,16, 13 tường). CHỜ chủ nhà duyệt cửa D-T2-07 940×2200: PA2 = phá mẩu gạch cũ W12b 450 (y −6,80…−7,25), xây 1 bức ALC 1 200 (y −8,00…−6,80) có cửa 940 giữa (má ≈ 130), chống tạm sàn T3 khi phá. (PA1 cắt cửa trong tường cũ: không được – tủ áo PN B chiếm y −5,62…−6,80.)
- 30/11 ~14:20Z bản vẽ ALC BẢN 7 gửi chủ nhà (chủ nhà 14:00Z "chạy t1&t2 trc đi"): công thức cửa đi 920 / WC 710 cho T2 trong tường ALC (A7 trong alc_walls_3011_ban2.py): D-T2-01 920 giữa W11 (140|920|140), D-T2-04 710 (175|710|200), D-T2-07 920 giữa W12c 1 200 (PA2 phá mẩu gạch cũ T2-W12b), T2-W07b-B KHÔNG XÂY (D-T2-03 920 trong ô cũ 940, chèn vữa); bảng m² tờ cuối ALC-20 (7 tờ). Net T1 20,73 + T2 53,98 = 74,71 m² (T2 12 tường). v6/ = bản 6.
- Đang chạy workflow door-standard-3d-t2-t3: 3D cửa T1–T3 theo 920/710 (gen_doors3011.py → p3011/walls3011.json), khớp bản vẽ bản 7; chưa promote.
- 30/11 ~15:00Z 3D LIVE (scene 8c5bd382…): công thức cửa 920/710 cho mọi cửa mới T1–T3 (18 cửa) – `p3011/gen_doors3011.py` → `walls3011.json` (doors, remove_walls T2-W12b/T2-W07b-B, remove_doors khuôn cũ, 38 edit_objects: công tắc, ngạch WC5, kệ TV D −60, tủ áo D −70, tủ áo E −120, K-DIEN +80); kiểm độc lập pass; sửa thêm: công tắc dx-dien-256/257 dời −60 (WC VP), quầy bếp D sâu 0,59 (`p2911/kitchens.json`, backup .before-3011). Khớp bản vẽ ALC T2 bản 7 (0 mm). Lưu ý báo chủ nhà: cu_0 má bản lề 0 sát T3-W26, cu_2 má 30/30, K-DIEN cách dầm M-D5/8.1 ≈ 30 mm.
- Đang chạy: workflow wc-g-relayout-options (3 PA WC G: 2 trên sàn BTCT cũ, 1 trên sàn ALC mới) → PDF cho chủ nhà; sau khi chọn → 3D + bản vẽ ALC tầng 3.
