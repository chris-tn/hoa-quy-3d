# Bố trí 4 WC căn hộ A, D, E, G: thiết bị FOTARI, gạch terrazzo 30×60 sàn + tường cao 2,7 m, bỏ kính – WC B giữ nguyên (bản R4 26/11)

Ngày 26/11/2026. Bản này thay bản R3 (sáng 26/11, 5 WC, ốp tới trần).
- Bản vẽ: `ban_ve/WC_A.png`, `WC_D.png`, `WC_E.png`, `WC_G.png` + bìa `ban_ve/WC_00_bia.png`; bản xem điện thoại `ban_ve/WC_*_phone.png`; gộp 5 trang trong `bo_tri_4_WC.pdf`.
- Số liệu: `wc_layout.json` (meta.revision "R4 26/11 – WC B giữ nguyên, ốp tường 2,7 m"; WC B nằm ở mục `kept_wcs`).
- Bản R3 (5 WC) để tham khảo: `web3d/mep/backup/*.before-dropB.*` (gồm `tom_tat.before-dropB.md`, `bo_tri_5_WC.before-dropB.pdf`, `WC_B.before-dropB.png`).

## R4 – chủ nhà chốt trưa 26/11
1. **11:55 "wc ốp cao 2m7 thôi nhé":** gạch ốp tường cao **2,7 m tính từ sàn WC (±0)**.
   - Tầng 2 (WC A): gạch dừng ở **+6,300**. Từ đó tới trần thả +6,500 (0,2 m) sơn chống ẩm.
   - Tầng 3 (WC D, E, G): trần thả +9,800 thấp hơn 2,7 m (chỉ 2,53–2,57 m trên sàn WC) → **ốp tới trần**.
2. **11:56–11:58 "wc b là nvs cũ, ko ốp, dùng lại" + chọn (a):** **WC B (T2-08, căn B) giữ nguyên, dùng lại WC cũ.**
   - Không lát sàn, không ốp tường, không lắp bộ FOTARI.
   - Giữ nguyên thiết bị cũ (bồn cầu, sen, lavabo, bình nóng lạnh), vách kính tắm T2-G08a + T2-G08b, gạch sàn + phễu cũ, gạch ốp tường cũ.
   - Không xây hộp ốp sau bồn cầu, không dời ống điện nước riêng của WC B.
   - **Riêng góc WC B (hộp gen HG-BE) chưa chốt:** đề xuất MEP 24/11 cho trục ống đứng chung của cả nhà đi qua góc này (ống thông hơi TH1 Ø90 lên mái + ống cấp C-B) – xem mục MEP 10.
   - **Gói cải tạo còn 4 WC căn hộ A, D, E, G** (WC văn phòng T2-11 làm riêng, cùng gạch, ốp 2,7 m).

## R4 đã đổi so với R3
1. **Khối lượng gạch** chỉ tính 4 WC: sàn 12,09 m² + tường 70,24 m² = **82,33 m²** → **68 hộp** (R3: 5 WC, ốp tới trần, 90 hộp).
2. **Gạch tường A** thấp xuống 2,70 m: 17,81 m², 111 viên (R3 tới trần: 19,26 m², 124 viên). D, E, G không đổi (vẫn tới trần).
3. **Chi phí** cho 4 WC: combo FOTARI 4 bộ, phễu 4, xi phông có cổ phụ 3 (A, D, E), van góc 8, gioăng/ke/ngạch 4, bình NL 4; **bỏ dòng hộp ốp WC B**.
4. **Đề xuất MEP / 3D:** bỏ mọi mục của WC B (lõi xả, phễu, đầu chờ, van T, bình nóng lạnh, xi phông + nước ngưng B, hộp ốp, kính B, cao độ B). Thêm 1 mục "WC B giữ nguyên" để bên MEP rà lại đề xuất 24/11 (xem mục MEP bên dưới).
5. **Câu hỏi:** bỏ câu WC B (hộp ốp) và câu "ốp tới trần" vì đã chốt.
6. **3D (bản thử `wc5/stage/`):** WC B hiện đúng WC cũ cả khi bật lớp "WC mới 25/11" (thiết bị cũ, kính cũ, nền cũ, hộp gen HG-BE). Không còn hộp ốp B, hộp gen HG-K1-T2, lỗ sàn dưới B. Gạch tường WC A và WC văn phòng T2-11 trong chế độ Vật liệu dừng ở 2,7 m (kể cả tường sau WC văn phòng dọc trục A – trước đây bị sơn); thẻ phòng D, E, G ghi "ốp tới trần thả". Bật lớp điện nước đề xuất ở `#wc-b` → dòng nhắc "đề xuất 24/11 trong WC B chưa sửa theo WC B giữ nguyên".

## Chủ nhà chốt trước đó (26/11 sáng – vẫn giữ)
- **09:40** (ảnh gạch terrazzo trắng 30×60 mờ): "ốp tường + nền nhà vệ sinh + bỏ kính" – cùng 1 gạch cho sàn và tường, bỏ toàn bộ vách kính tắm (nay áp cho A, D, E, G).
- **Bộ tủ lavabo treo** (ảnh): 80×47 ở **WC D**, 60×47 ở **WC E**, thay bàn đá + lavabo + gương tròn của combo ở 2 WC đó.

## Từng WC
| WC | Bố trí / phải dời | Lưu ý (không đạt hoặc cần xác nhận) | Gạch sàn (cần/mua) · tường |
|---|---|---|---|
| **A** (T2-04) | Tim bồn cầu dời 140 mm, cách đều hộp gen K2 (300) và tường T2-W05a (395). Van T sang tường T2-W05a (tay phải người ngồi). Bàn đá giữ x 1,725–2,425. Máng khăn trên két. Bỏ kính T2-G04. | Hộp gen cách tim bồn cầu 300 (dưới 381). Bát sen cách bồn cầu 313 → nước văng sang bồn cầu (rèm tuỳ chọn). Ô thoáng bị hộp gen che 140 → thu về 450. Ống lavabo chạy trong lớp cán → phải đo bê tông. | 17/19 viên · 17,81 m² tới +6,300, 111 viên. Chỉ đúng khi hộp K2 kéo sát tường. |
| **B** (T2-08) | **GIỮ NGUYÊN – WC cũ dùng lại** (chủ nhà 26/11). | Không thuộc gói cải tạo. | – |
| **D** (T3-04) | **Tủ lavabo treo 80×47 + tủ gương**, chậu đúng trên lõi LK3-03, ke phía đông bắt vào cột thép C5. Bỏ kính KT-WC-D. Phễu dời. | **Chỗ đứng tắm 700 – dưới 762, LƯU Ý** (bồn cầu chặn). Bát sen cách bồn cầu chỉ 170 → nên có rèm tắm. **Chỉ lắp được bồn cầu sâu ≤ 660** (FOTARI 1330 sâu 650). Gờ chắn mái cũ phải chống thấm kỹ. | 20/22 viên · 16,41 m² tới trần, 97 viên. |
| **E** (T3-08) | **Tủ lavabo treo 60×47 + tủ gương** trên tường T3-W15 (bu lông xuyên + bản đệm phía server, tránh tủ điện TĐ-C). Van T dời sang tay phải. Ống lavabo đi hộp ốp chân tường 100×100, lõi LK3-09 dời. Bỏ kính KT-WC-E. Bình nóng lạnh nâng đáy +1,95. | Hộp ống lavabo sát góc sau chân bồn cầu: chân bồn 1330 thót phía sau nên có thể lọt, phải hỏi người bán. Cách khác: hộp ốp 80 sau bồn cầu. Dốc 1,15 % vì phòng dài. | 26/29 viên · 17,96 m² tới trần, 114 viên. 3 viên hàng sát gờ chắn mái cắt còn 148. |
| **G** (T3-11) | Bỏ kính KT-WC-G, **không làm cửa kính mở 600**. Bàn đá sát hộp gen K3. Bình nóng lạnh loại rộng ≤ 440. Công tắc / ổ cắm dưới máng khăn dời. Xây bù chân tường 75. Phễu dời. | Hộp gen cách tâm lavabo 350 (dưới 381) ở nửa sau bàn, mép trước còn 670. Sàn cửa là tấm ALC → WC cao hơn sàn phòng 32 mm. | 21/24 viên · 18,06 m² tới trần, 107 viên. |

## Gạch terrazzo trắng 30×60 porcelain mờ (sàn + tường)
- **Thông số chưa có:** tên/mã gạch, số viên/hộp (đang **giả định 8 viên = 1,44 m²/hộp**), giá (**chờ báo giá**), hệ số chống trơn.
- **Chống trơn:** thử ướt có xà phòng tại cửa hàng trước khi mua gạch sàn. Nếu trơn thì đổi gạch sàn nhám cùng tông.

### Sàn (300×600, ron 2 mm)
| WC | Hướng viên / phễu | Sàn m² | Viên cần / mua | Mảnh nhỏ nhất | Mảnh < 150 |
|---|---|---|---|---|---|
| A | dài theo x (vuông góc tường cửa); phễu giữa mạch cạnh dài | 2,66 | 17 / 19 | 196 | 0 |
| D | dài theo x; phễu giữa mạch cạnh dài | 2,99 | 20 / 22 | 245 | 0 |
| E | dài theo x; phễu giữa mạch cạnh ngắn | 3,43 | 26 / 29 | 148 | 3 (hàng sát gờ chắn mái rộng 148) |
| G | dài theo y; phễu giữa mạch cạnh ngắn | 3,01 | 21 / 24 | 228 | 1 (viên khấc quanh hộp K3, chân 148) |
| **Cộng** | | **12,09** | **84 / 94** (tính riêng từng WC) | | |

Không có mảnh < 100 và không có tam giác vụn.

### Tường (nằm ngang, cao 2,7 m từ sàn WC; T3 tới trần)
| WC | Gạch tới | Cao trên ±0 | Diện tích ốp (đã trừ cửa, ô thoáng) | Viên cần | Mua riêng (+10 %) |
|---|---|---|---|---|---|
| A | +6,300 (trần +6,500, phía trên sơn) | 2,70 m | 17,81 m² | 111 | 123 |
| D | trần +9,800 | 2,54 m | 16,41 m² | 97 | 107 |
| E | trần +9,800 | 2,53 m | 17,96 m² | 114 | 126 |
| G | trần +9,800 | 2,57 m | 18,06 m² | 107 | 118 |
| **Cộng** | | | **70,24 m²** | **429** | **474** |

### Mua chung sàn + tường 4 WC
- Sàn 12,09 m² + tường 70,24 m² = **82,33 m²**.
- Mua chung thì mẩu thừa phòng này dùng được cho phòng kia: cần **490 viên** (sàn 83 + tường 409). Cộng 10 % là **539 viên**.
- **Đề nghị đặt 68 hộp = 544 viên ≈ 97,92 m²** (theo giả định 8 viên/hộp). Số dư để phòng vỡ khi cắt và giữ 3–4 viên cùng lô màu để thay sau này.
- WC văn phòng T2-11 (cùng gạch) chưa tính trong số này.
- Mua 1 lần, cùng 1 lô màu cho cả sàn và tường.

## Cao độ sàn WC
- Tại phễu, lớp chống thấm + vữa tạo dốc + keo + gạch tối thiểu **41 mm** (làm lớp mỏng được 30).
- **Dốc phong bì 4 phía về phễu:** A, G 1,5 %; D 1,3 %; E 1,15 %. Phễu thấp hơn sàn tại cửa: A −22,5; D −24,3; E −24,7; G −24,9 mm.
- **WC tầng 3 (D, E):** sàn mái cũ theo mô hình ở +7,200 → ±0 = +7,265 (D) / +7,266 (E), tức **cao hơn sàn phòng 65 / 66 mm**. Nếu khi bóc nền thấy bê tông thấp hơn 2–4 cm thì bậc còn 2,5–4,5 cm.
- **WC G:** đoạn sát cửa là tấm ALC mới, đỉnh +7,200, dán gạch mỏng không cán → ±0 = **+7,232**, **cao hơn sàn phòng 32 mm**; mặt ngạch +7,242. Muốn bằng sàn thì phải hạ tấm ALC dưới WC G ≥ 32 mm (hỏi bên kết cấu thép).
- **WC A (tầng 2):** ±0 = +3,600 nếu mặt bê tông ≤ +3,537. Lớp nền cũ dày 30–50 mm, nên sàn WC bằng hoặc cao hơn sàn phòng tới 3,5 cm.
- **WC A:** ống lavabo của MEP chạy 170 mm trong lớp vữa sàn khu tắm; chỗ đó bê tông phải thấp hơn sàn WC ít nhất 85 mm. Không đủ thì chọn: bệ nhỏ ở góc khu tắm che ống, đổi ống Ø34, hoặc nâng sàn WC A.
- **Ở cửa:** ngạch đá granite dày 20, vát 2 cạnh, cao hơn sàn WC 10 mm. Cánh cửa cắt chân, cách mặt ngạch ít nhất 8 mm.
- **Sẽ đo mặt bê tông khi bóc nền rồi chốt cao độ.**

## Kiểm tra khi không còn kính (4 WC)
1. **Chỗ đứng tắm trống quanh sen** (ô 1 200 × 1 200 quanh sen, trừ bồn cầu, bàn đá / tủ lavabo, hộp, khe < 300):
   | WC | Chỗ đứng | Khung | Sàn trống còn | Kết quả |
   |---|---|---|---|---|
   | A | 895 | 1 200 × 1 045 | 1,10 m² | đạt |
   | D | 700 | 960 × 1 200 | 0,86 m² | **LƯU Ý** – bồn cầu chặn |
   | E | 1 000 | 1 200 × 1 020 | 1,21 m² | đạt |
   | G | 800 | 1 200 × 900 | 1,02 m² | đạt |
2. **Lối từ cửa tới chỗ tắm:** A 605, D 701, E 700, G 803 – đều đạt (tối thiểu 500).
3. **Bát sen ↔ bồn cầu (nước văng):** A 313, D 170, E 470, G 390. Dưới 600 thì bồn cầu ướt khi tắm. D nên có rèm tắm.
4. **Chống thấm** (cả WC ướt: sàn + chân tường 300 + tường quanh sen 1,8 m): A 10,4; D 10,2; E 10,7; G 9,3 → **40,5 m²**.

## Chi phí ước tính (4 WC)
- **Combo FOTARI:** 4 bộ × 5.690.000 = **22.760.000đ**.
- **Đồ ngoài combo, công (phần lớn là ước tính):**
  - phễu thu CH 9 (4): 0,62 tr
  - xi phông có cổ phụ (A, D, E): 0,9 tr
  - van góc + dây cấp (8 bộ): 1,44 tr
  - gioăng chân bồn cầu (4): 0,4 tr
  - ke đỡ bàn đá / tủ lavabo treo (4): 1,0 tr
  - ngạch đá (4): 1,0 tr
  - chống thấm ≈ 40,5 m²: 7,29 tr
  - vữa cán dốc + keo + ron sàn (12,1 m²): 1,45 tr
  - công lát sàn 300×600: 2,42 tr
  - keo + ron tường (70,2 m²): 4,21 tr
  - công ốp tường cao 2,7 m: 11,24 tr
  - hộp ốp ống lavabo WC E: 0,3 tr
- **Cộng 15 dòng ≈ 55,0 tr**, chưa gồm tiền gạch terrazzo (**chờ báo giá**: 68 hộp ≈ 97,92 m²).
- Thêm 4 bình nóng lạnh (≈ 10,0 tr) thì ≈ **65,0 tr**.
- WC B giữ nguyên nên không tính gì cho B (R3 5 WC ốp tới trần: ≈ 69,8 tr + 12,5 tr bình NL).
- **Chưa gồm:** tiền gạch, 2 bộ tủ lavabo treo D/E (chưa có giá), WC văn phòng T2-11, điện và ống cấp/thoát (hạng mục MEP), bậc ngạch nâng sàn tầng 3 nếu phải nâng.

## Cần sửa trong đề xuất MEP / 3D
Chỉ liệt kê, chưa sửa ống MEP. Chi tiết toạ độ (42 mục cho A, D, E, G + 1 mục "WC B giữ nguyên") trong `wc_layout.json` (mục `mep_changes`) và cột phải mỗi bản vẽ.
1. **Lỗ xả bồn cầu:** LK2-01 (A), LK3-01 (D), LK3-07 (E), LK3-14 (G), kèm điểm đầu các ống XI-A, XI-D, XI-E, XI-G.
2. **Phễu thu (hợp gạch 300×600):** PT-D (0,500; −4,100), PT-G (7,140; −8,720), kèm lõi và ống RUA-*-SEN. A, E giữ.
3. **Đầu chờ sen:** cả 4 WC, cách 150, nóng trái, ống xuống lệch 150 rồi bẻ vào.
4. **Đầu chờ lavabo:** cách tâm chậu 100, nóng trái; A, E đảo nóng/lạnh; D, E theo tủ lavabo treo (van góc trong tủ).
5. **Van T:** A sang tường T2-W05a; E dời sang y −8,32.
6. **Ống thoát lavabo:** A giữ tuyến nhưng phải đo bê tông; D bỏ đoạn ống ngang (chậu trên lõi); E hộp ốp chân tường + dời lõi LK3-09; G ống đi trong lớp lấp sê nô.
7. **Xi phông:** loại chai có cổ phụ cho A, D, E. Đoạn cuối ống nước ngưng đi âm tường.
8. **Bình nóng lạnh:** E nâng đáy lên +1,95; A, D, G hạ đầu chờ xuống +1,60; G dùng bình rộng ≤ 440.
9. **Điện:** công tắc + ổ cắm WC D dời 50 mm; công tắc WC G ra mặt phòng khách G cạnh khuôn cửa; ổ cắm WC G (IP44) lên tường trục A.
10. **WC B giữ nguyên – MEP phải rà lại đề xuất 24/11:** đề xuất điện nước 24/11 đang làm lại WC B (lõi LK2-07/08/09, bịt các nhánh WC3 cũ BIT-24…28, đầu chờ mới, bình nóng lạnh B dời, nước ngưng 2 dàn lạnh căn B dẫn vào xi phông lavabo B). Giữ WC cũ thì giữ ống cũ; **nước ngưng căn B cần đường khác** (hoặc chấp nhận thay riêng xi phông lavabo B có cổ phụ).
    - **Trục đứng chung qua góc WC B không bỏ được theo WC B:** ống thông hơi TH1 uPVC Ø90 (đỉnh ống đứng xí S1 +3,12 → chụp P1 trên mái, dx-thoat-45) phục vụ cả nhà, đi xuyên sàn T2 và trần WC B; cạnh đó ống cấp C-B xuống trần WC B (dx-cap-39/40). TH1 (x 0,375–0,465 × y −9,69…−9,60) nằm phần lớn ngoài hộp gen HG-BE cũ (300×200). MEP phải chốt: xếp vừa HG-BE cũ, hoặc vẫn mở hộp gen trong WC B lên 450×300 (dx-thoat-130) + 2 lõi khoan (sàn T2 dưới WC B, sàn mái cũ phía trên) – khi đó phải đục, chống thấm và ốp vá góc WC B bằng gạch cũ hoặc gạch tương tự.
11. **3D (đã làm, bản thử):** hộp gen K2 ở A kéo sát tường; thu nhỏ ô thoáng OT-A-WC; bỏ vách kính A, D, E, G (kính cũ chỉ hiện lại khi tắt lớp WC mới); xây bù chân tường ở WC G; cắt chân cánh cửa 4 WC; WC B giữ nguyên.
12. **Cao độ:** ghi chú "T3 không nâng sàn, +7,200" trong khái niệm MEP không làm được. Phải chốt cao độ sàn WC theo mặt bê tông đo được: D/E +7,265 / +7,266, G +7,232.

## Anh cần trả lời
1. **Gạch terrazzo 30×60:** tên/mã gạch, 1 hộp mấy viên (đang giả định 8 viên = 1,44 m²), giá 1 m² hoặc 1 hộp? Dùng cùng 1 mã cho sàn và tường, mua chung 1 lô màu.
2. **Chống trơn:** nhờ thử ướt có xà phòng tại cửa hàng, hoặc hỏi hệ số R10/R11. Sàn không còn kính nên cả sàn là vùng ướt.
3. **Rèm tắm:** bỏ kính cả 4 WC, anh có muốn thanh rèm tắm (thẳng hoặc chữ L) không? Không rèm thì nước văng sang bồn cầu, gần nhất ở D (≈ 0,2 m).
4. **Cao độ:** WC tầng 3 cao hơn sàn phòng khoảng 6,5 cm (D, E) và 3,2 cm (G), có ngạch vát ở cửa. WC A 0–3,5 cm tuỳ lớp nền cũ. Anh đồng ý? Sẽ đo bê tông khi bóc nền rồi chốt.
5. **Vòi xịt** để bên tay phải ở A, E được không? G để tay trái (bên phải là hộp gen) được không?
6. **WC D:** chỉ lắp được bồn cầu sâu ≤ 660. Chỗ đứng tắm 700 vì bồn cầu chặn, anh chấp nhận?
7. **Tủ lavabo treo:** bộ 80×47 ở D và 60×47 ở E như đang vẽ, hay anh muốn đặt ở WC khác?
8. **WC E:** ống lavabo đi hộp ốp chân tường 100×100 cạnh bồn cầu được không? Cách khác là hộp ốp 80 sau bồn cầu, bồn cầu ra trước 80.
9. **Cửa WC:** cửa gỗ cũ ở D và G có thay bằng nhựa hoặc nhôm không? Cửa D, E, G đang mở vào trong, anh có muốn đổi sang mở ra hoặc cửa trượt?
10. **Hỏi người bán (mua 4 combo):**
    - Mã từng món trong combo 5,69 tr.
    - Bồn cầu có đúng tâm xả 300 không, đầu cấp nước của két ở bên nào, chân bồn 1330 thót bao nhiêu phía sau.
    - Bàn đá có kèm ke đỡ không.
    - Giá đã gồm VAT, ship ra Đà Nẵng và công lắp chưa.
    - Bảo hành 20 năm chỉ cho men sứ; phụ kiện chỉ 12 tháng.
    - Giấy hợp quy ghi nhà máy ở Trung Quốc, không phải "công nghệ Thái Lan".

## 3D (bản R4)
- Đã dựng ở bản thử `wc5/stage/`, **chưa lên link nhà**. Lên link bằng `wc5/tools/wc5_promote.sh`.
- Link nhà: <link trang 3D (Funnel)>/. Lớp **"WC mới 25/11"** bật sẵn (tắt = bố trí cũ, có kính cũ).
- Xem nhanh: `#wc-a` `#wc-d` `#wc-e` `#wc-g`, tổng `#wc-moi` (tầng 3) / `#wc-moi-t2` (tầng 2). Thêm `-vat-lieu` để xem gạch terrazzo (vd `#wc-a-vat-lieu`).
- `#wc-b` vẫn mở được: hiện **WC B cũ**, tiêu đề "WC B (Căn B) · giữ nguyên (WC cũ dùng lại)". Bật lớp điện nước đề xuất ở đây sẽ có dòng nhắc: ống đề xuất 24/11 trong WC B chưa sửa theo "WC B giữ nguyên" – bỏ qua phần làm lại WC B; riêng trục đứng chung ở góc WC B (TH1, C-B) chờ MEP.
- Chạm vào viên gạch sàn hoặc tủ lavabo D/E: thẻ "ĐỀ XUẤT 26/11". Các thiết bị khác vẫn là thẻ "ĐỀ XUẤT 25/11".
- Ảnh kiểm tra R4 (bản cuối, sau soát 26/11): `shots3d/dropBfix/dropBfix_close_*.png` (cận cảnh A, B, D, E, G + tổng tầng 2/3, chế độ Vật liệu), `shots3d/dropBfix/dropBfix_x_VP_*.png` (WC văn phòng T2-11: tường sau dọc trục A đã ốp, dừng 2,7 m như 2 tường bên), `shots3d/dropBfix/dropBfix_x_*card*.png` (thẻ phòng A "ốp cao 2,7 m, phía trên sơn", D "ốp tới trần thả +9,80"), `shots3d/dropBfix/dropBfix_x_wcb_dx_legend.png` + `dropBfix_x_m_wcb_dx.png` (WC B + điện nước đề xuất: dòng nhắc riêng), `shots3d/dropBfix/dropBfix_*.png` (kiểm tra chung, 0 lỗi). Ảnh cũ `shots3d/dropB/` chụp trước bản cuối.
- Ống điện nước đề xuất CHƯA dời theo bố trí này (chờ duyệt 42 mục + rà lại WC B).
