# web3d/mat – thư viện vật liệu cho chế độ "Vật liệu" (09/11)

Owner hỏi 09/11: "bản dựng có vật liệu đã chọn ko". Mục tiêu: materials.json + tex/ (≤4 MB, ≤25 ảnh) + materials_sheet.png.
Không đụng index.html / scene.json (workflow khác). Không sửa .blend (chỉ probe, không save).

## Steps
- [x] 1. Probe 4 models (T3 v8_DE, T2 v3, T1 v2, ngoai-that v5) → _probe/*.json
- [x] 2. Classify materials by element → materials.json
- [x] 3. Export base-colour textures ≤512 px → tex/
- [x] 4. Contact sheet materials_sheet.png

## Log
- 19:1x created dir, read floor-plan finishes (mat_bang_T1/T2/T3.json) + kien_truc_2d.json façade zones
- 19:14 probes done (_probe/probe_{T1,T2,T3,EXT}.json, ~20 s each, read-only). T3 file: exterior context mats are flat EMISSION placeholders → exterior taken from ngoai-that_v5.
- 19:30 bake_base.py: bakes base-colour field (Emission rewire, temp scene, never saved) → mean colour + tileable textures; survey of 374 mats done (scratch). Interior paint identical all flats (#e6e5e0).
- Decisions: SPC planks 1.22×0.18 along +X (procedural SPC_PlankLayout); WC wall tile 600w×300h stack bond; backsplash 75w×300h; tôn vách ribs vertical period 0.20 m (bump only → synthesize stripes); roof per drawings = ALC + chống thấm xám (v5 'ton_mai' = legacy).
- 19:35 DONE all 4 steps.
  - materials.json: 80 web materials, 17 textures (tex/*.jpg 512², JPG q80, 438 KB total), mapping: room_finish_rules, rooms (43, + storey/flat/floor/walls/ceiling/skirting/backsplash/feature walls), flats (9), doors (33), windows (27), door_rules, furniture_type (57 types) + furniture_override (T1/D/E/G/B/VP) + furniture_item, walls (classes + aliases), facade, roof, railing, steel, site (fence parts), scene_json (by_scene_mat for every scene.json `mat` key + slab/roof/equipment/site refs), blender_material_index, gaps.
  - scene.json (other workflow, read-only) checked: all rooms/furniture types/doors/windows/site refs resolve.
  - materials_sheet.png: contact sheet (Vietnamese names), read OK.
  - _probe/inventory_models.json: per-model materials actually used (element, objects, area, colour, rough/metal, base texture file+packed).
- Rebuild: python _build/make_textures.py <bake npy dir> (needs Blender bake npy – rerun _probe/bake_base.py with _probe/jobs_final.json); python _build/build_materials.py _probe/bake_final; python _build/make_sheet.py.
- Runtime needs only materials.json + tex/ (≈0.6 MB). _probe/_build are tooling/evidence (≈4.4 MB) – do not ship.

## Review 09/11 (~19:50) – kiểm tra lại + sửa
- Kiểm: màu = albedo sRGB đúng (bake EMIT vào ảnh byte sRGB; vd. nhom_den lin 0.017 → #232629, bon_inox lin 0.624 → #cfd3d6 khớp). Ảnh render (AgX Medium High Contrast, +0,5–0,6 EV) sáng hơn 2–3× ở tông trung tính → không phải lỗi màu (vd. sofa B #67777f hiện xanh nhạt; bàn trà #805c3a hiện sồi mật ong). Thêm conventions.render_match + pbr_env.
- Kiểm: mọi rooms[].finish (43), door text (33), window/glass_wall (27), furniture type (T1 29 / T2 30 / T3 28 loại) trong mat_bang_T1/T2/T3 tra được – bằng regex JS (node, không cờ) lẫn Python; scene.json: mọi mat + ref resolve, 215 đồ → box_top/box_sides hợp lệ.
- Kiểm: tỉ lệ texture đếm ron: gạch 600 = 5/3 m, WC 300 = 4/1,2 m, ốp WC 2×4 (600w×300h), lưng bếp 8×2 (75×300), trần thả 2×2, tôn 8 sóng/1,6 m, gạch thẻ 5×16, SPC 2×12 ván. Tổng tex 446 KB + JSON 124 KB ≪ 4 MB.
- SỬA 1: furniture_override T1.kitchen_counter chỉ có {top} → override thay thế cả mục → mất cánh sage/lưng bếp/đế. Nay mục đầy đủ (dict(FT, top=da_marble_be)); conventions.furniture ghi rõ override = THAY THẾ.
- SỬA 2: scene.json vẽ mỗi đồ = 1 khối → thêm box_top / box_sides cho mọi mục furniture_type / override / item.
- SỬA 3: thêm mapping.window_rules (regex type_vi, cùng logic bảng windows) + mapping.facade_text_rules / facade_zone_text cho chuỗi kien_truc_2d (65 chuỗi zones/fence/items đều khớp; null = lõi kết cấu → theo facade).
- SỬA 4: terrazzo_E (vết cắt hạt thẳng mỗi 0,6 m) + da_van_may_trang: _build/fix_seams.py (cắt min-error 2 lượt, giữ 512 px, cùng tỉ lệ). Wrap diff terrazzo 89/96 → 17/26 (≈ chênh lệch pixel kề 19).
- SỬA 5: gaps[0] cũ ("scene.json chưa có") → cập nhật; counts thêm rooms/doors/windows/furniture_types (56 loại, không phải 57/58).
- Rebuild: python _build/build_materials.py _probe/bake_final (đã kiểm: chạy lại ra đúng file); nếu chạy lại make_textures.py thì chạy tiếp python _build/fix_seams.py tex/terrazzo_E.jpg tex/da_van_may_trang.jpg rồi build_materials + make_sheet.
