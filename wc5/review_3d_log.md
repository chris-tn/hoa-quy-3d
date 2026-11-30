# WC5 3D – xử lý review (25/11/2026, finisher)

Stage trước review: scene a08fb6cf… / index a6dddb90…. Sau sửa + deploy: scene **da36a919a765cef65c907bb80f3eb8ed** (1 598 270 B), index **6b9c54ec44497d750b8459befeafda7f** (247 868 B), tex tile_60415.jpg 9e47a63e… (47 456 B).
Live trước deploy (backup): scene 8505e697… → `web3d/mep/backup/site_scene.before-wc5.json`, index 01e053a8… → `site_index.before-wc5.html`.

Tổng: 26 mục review, **26 chấp nhận** (1 chấp nhận một phần), **0 bác bỏ**. Tất cả đã kiểm lại trên code/dữ liệu trước khi sửa.

## Lens 1 – Fidelity (so với wc_layout.json R2)
| # | Mục | Kết luận | Đã sửa |
|---|---|---|---|
| F1 major | Thiếu hộp gen B (HG-K1-T2), D (S-AD/HG-K2-T3), G (HG-K3-T3) → lỗ trên sàn gạch | Chấp nhận (scene chỉ có HG-BE 104 cho B, không có D/G; floor_poly khoét đúng các rect này) | wc5_scene_patch.py: 3 `pipe_box` wc5_new từ `context.shaft.rect` (z theo dx-thoat-130/133/136), HG-BE 104 → wc5_old, card ghi "theo đề xuất MEP – lớp điện nước đề xuất chưa cập nhật" |
| F2 major | Bàn đá + lavabo G xoay 90° (back x0 thay vì y0) | Chấp nhận (back_side() chọn theo nhiễu float) | Bỏ suy luận: back = FB[faces[f.face]] cho ban_da/lavabo, guong, mang_khan, binh_nl → G y0, A máng khăn x0, D bình y0; 21 giá trị khác không đổi |
| F3 minor | Máng khăn A gắn sai tường | Chấp nhận | Cùng sửa F2 |
| F4 minor | Chân kính D lơ lửng 17–19 mm, kính E chôn 45–51 mm, cửa kính G hở 27 mm | Chấp nhận | Chân kính theo mặt gạch từng đầu (tile_top), cao 1,986; KT-WC-E sao chép mới (97 → wc5_old); cửa kính G đáy = gạch cao nhất trong cung mở + 8 = +7,241 |
| F5 minor | Xây bù G cao hơn gờ T3-P03 43 mm | Chấp nhận | Đỉnh = ffl + parapet.top = +8,200; card "bằng đỉnh gờ T3-P03" |
| F6 minor | Room info mất "chống trơn" / R10 | Chấp nhận | Room info 5 WC + ghi chú gạch: "khu tắm cần chống trơn R10 (người bán chưa công bố – thử ướt…, trơn thì cắt 300×300)" |
| F7 cosmetic | Ống xi phông E đi ngang vào tường thay vì xuống hộp 100×100 | Chấp nhận | trap 'box' + box_z; GEN stone_counter: ra sau tới cách tường 40 rồi xuống mặt hộp |
| F8 cosmetic | "47 viên + 10 % → 14 hộp" gộp sai | Chấp nhận | "47 viên + 10 % = 52 viên = 13 hộp vừa khít; đề nghị mua 14 hộp để dự phòng" |

## Lens 2 – Trình duyệt / chủ nhà
| # | Mục | Kết luận | Đã sửa |
|---|---|---|---|
| B1 major | Gương đen + cảnh tối khi vào Vật liệu trong view WC (env map bị mặt cắt) | Chấp nhận (makeEnv chạy PMREM khi renderer.clippingPlanes còn mặt cắt) | Patch 'env noclip': tạm bỏ clippingPlanes khi pm.fromScene |
| B2 major | Gạch gần trắng như tường khi env đúng | Chấp nhận | make_tile_60415.py ×0,84 (mean 170); kiểm ảnh: gạch xám nhạt, tường trắng |
| B3 minor | Thanh đen (tay nắm cửa) nổi trên sàn B, D, E, G | Chấp nhận | Mặt cắt: B 1,79→1,74; D 2,36→2,31; E −7,36→−7,41; G đổi view |
| B4 minor | Máng khăn G che lavabo | Chấp nhận | View G nhìn từ phòng server: cắt dọc y −8,31, pos [7,9; −5,6; 11,6], target [7,78; −9,1; 8,0], cut_txt "bỏ tường phía phòng kỹ thuật – server" |
| B5 minor | Tắt lớp vẫn ghi "bố trí mới" | Chấp nhận | Tiêu đề "· bố trí cũ (trước 25/11)" khi tắt; chip wc5 gọi updateClip/updateTitles |
| B6 minor | #wc-moi-t2-vat-lieu mở tầng 3; #mat-bang-wc-moi-t2-vat-lieu mở T1 | Chấp nhận | wc5Hash: regex moi-t2/moi-t3/moi…; mặt bằng không có tầng ở cuối → T2 (A, B, moi-t2) / T3 |
| B7 minor | Ngạch không thấy trong view từng WC | Chấp nhận | Phụ đề view: "sàn WC cao hơn sàn phòng ≈ 65 mm, ngạch đá ở cửa +75 mm" (A/B: bằng sàn phòng, ngạch +10); ảnh chủ nhà có ô "ngạch nhìn từ ngoài" |
| B8 cosmetic | Dấu trừ ASCII trong card | Chấp nhận | owner_txt(): '-' trước số → '−' cho mọi row/note card |
| B9 cosmetic | Mã nội bộ dx-… và "trái(x−)" | Chấp nhận | owner_txt() bỏ "(dx-…)", "quạt dx-dien-194" → "quạt hút", dx-cap → "vị trí theo đề xuất cấp nước", thêm khoảng trắng "trái (x−)"; ghi chú chống trơn trên card gạch |
| B10 cosmetic | Thấy đồ tầng dưới qua mặt cắt | Chấp nhận | updateClip: view từng WC thêm mặt phẳng ẩn phần thấp hơn sàn WC − 0,4 (cần B1) |
| B11 cosmetic | Caption 17/11 + đếm cả đồ cũ | Chấp nhận | meta.generated = 2026-11-25 23:30 (bản cũ lưu meta.wc5.generated_before, strip trả lại); đếm `!wc5_old` |

## Lens 3 – Regression / an toàn
| # | Mục | Kết luận | Đã sửa |
|---|---|---|---|
| R1 major | Không mở được card phòng 5 WC khi lớp bật | Chấp nhận | wc5Card: đối tượng wctile thêm hàng "Phòng WC T2-08 · 2,99 m²" + các ghi chú room info (đã thử: chạm gạch #wc-b hiện "Phòng / WC T2-08 · 2,99 m²") |
| R2 major | Không có bước deploy / ghi chép; dx_integrate xoá WC5 âm thầm | Chấp nhận | wc5_build.sh ghi stage/SOURCE_MD5; **wc5_promote.sh** mới (kiểm site không đổi, backup không đè, tex → index → scene qua .tmp + mv, so md5); dx_integrate.py in "CHÚ Ý: site đang có WC5 …" trước bước thay file (backup `mep/backup/dx_integrate.before-wc5.py`); PROGRESS.md Step WC5 |
| R3 minor | Sàn S-T2-KHOI hiện tag ĐỀ XUẤT 25/11 | Chấp nhận | Tag chỉ khi `o.wc5_new && o.card` |
| R4 minor | Caption đếm trùng | Chấp nhận | = B11 |
| R5 minor | Build không kiểm idempotent của index | Chấp nhận | `grep -qx unchanged || exit 1` |
| R6 cosmetic | Chip 3 dòng | Chấp nhận một phần | Tên chip "WC mới 25/11" (buildChips không có title → tên đầy đủ nằm ở scene.layers[].title + tiêu đề nhóm "WC mới 25/11 – xem nhanh") |
| R7 cosmetic | scene nặng thêm 236 KB | Chấp nhận | Ghi chú gạch lưu 1 lần/WC (meta.wc5.tile_notes), info gạch = tiêu đề → scene 1 632 036 → 1 598 270 B dù thêm 4 hộp gen + 1 kính |

## Kiểm tra sau sửa
- Build: scene patch idempotent (cmp), index patch "unchanged" lần 2, node --check OK (212 871 ký tự).
- Stage (127.0.0.1:8817, đã tắt) và LIVE 8800: 43 ảnh mỗi lần (desktop 1440×900, phone 390×844 DPR 3, sáng/tối, Kết cấu/Vật liệu, mọi hash, bật/tắt lớp, chạm card, lớp MEP) – **0 lỗi console**, không cuộn ngang. Ảnh: `shots3d/fin/fin_*.png`, `shots3d/live/live_*.png`.
- Public: `curl --resolve … <link trang 3D (Funnel)>/` → 200.
- Ảnh chủ nhà: `shots3d/WC_{A,B,D,E,G}_3d.png`, `WC_tong_3d.png` (1080×1350) – tools `wc5_owner_shots.cjs` + `wc5_owner_compose.py`.
