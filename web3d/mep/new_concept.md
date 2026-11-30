# Điện – nước – điều hòa cho T2 + T3 mới: khái niệm chung (đề xuất 24/11/2026)

Bản này là đề xuất để anh bàn với kỹ sư M&E, chưa phải bản vẽ thi công. Tọa độ dùng như mô hình 3D: x tính từ trục 1* (mặt sau) ra đường, y tính từ trục C về trục A, cao độ tuyệt đối với sàn T1 ±0,00. Hình vẽ đi kèm: `check/dx_concept_T1.png`, `_T2.png`, `_T3.png`, `_MAI.png`. Số liệu máy đọc nằm trong `new_concept.json`.

## 1. Thoát nước: chỉ một điểm xuống đất là WC1 (theo quyết định của anh ngày 24/11)

| Trục | Vị trí | Tầng 1 | Tầng 2 | Tầng 3 | Chứa gì |
|---|---|---|---|---|---|
| **K1** (trục cũ 1*/A) | (0,42; −9,68) | hộp 0,60 × 0,30 ở góc khu sen WC1 | hộp HG-BE mở rộng thành 0,45 × 0,30 (WC B) | hộp 0,43 × 0,28 ở góc PN E, chỉ có ống khô | ống xí Ø110, ống nước xám Ø90, thông hơi Ø90 lên mái, ống bơm lên bồn, ống cấp cho T1 và căn B, ống gas căn B |
| **K2** (HG-AD) | (0,44; −4,12) | không có ống đứng, ống rẽ ngang ở trần | hộp HG-AD 0,45 × 0,25 trong WC A | hộp S-AD 0,20 × 0,25 trong WC D | ống rơi của căn D, thông hơi, ống cấp căn A, ống gas căn A |
| **K3** (góc 2/A) | (7,18; −9,63) | chỉ hộp trần ở góc phòng ăn | hộp 0,50 × 0,32 ở góc khu tắm WC VP, đúng chỗ ống C1 và TM cũ | hộp 0,24 × 0,30 giữa bồn cầu và lavabo G | ống rơi của căn E và G, thông hơi, ống cấp VP |

- **Tầng 2**: mọi thiết bị khoan sàn ngay dưới chân thiết bị. Ống chạy trong trần T1 theo hai tuyến, cả hai dốc 2 %:
  - tuyến **C-A** dọc trục A, từ K3 qua phòng ăn, bếp, WC1 về K1, dài khoảng 6,6 m;
  - tuyến **C-1\*** dọc trục 1*, từ K2 qua giặt–sấy, sân sau về K1, dài khoảng 5,6 m.

  Ống của bếp A là một nhánh Ø60 chạy trong dải trần hành lang, sát tường trục 2. Ống luồn **dưới** dầm, đỉnh ống thấp hơn +3,25, nên không phải khoan dầm. Trần thả +2,80 chỉ làm ở WC1, bếp, giặt–sấy, sân sau, dải hành lang và dải 0,7 m sát tường trục 2 trong phòng ăn. **Không có ống nào đi trên trần PN1, PN2, PN3.** Hộp T1-N08 trong giặt–sấy bỏ. Ở tầng 2 không có ống đứng nào khác xuống đất.
- **Tầng 3**: đề xuất về cùng trục K1. WC D và WC E **không nâng sàn**, để không thêm tải lên móng vốn đã yếu. Khoan rút lõi sàn mái cũ ngay dưới bồn cầu, phễu, lavabo, chậu và máy giặt. Ống chạy trong trần thả +6,50 của WC và bếp tầng 2 nằm ngay bên dưới, rồi vào K2 (căn D) hoặc K3 (căn E). WC G nằm trên sê nô cũ, đáy khoảng +6,95: lớp lấp sê nô vừa đủ để tạo dốc sàn, thiết bị xả xuyên đáy sê nô xuống trần WC VP rồi vào K3. Bếp G nằm trên sàn ALC: ống đi trong trần VP +6,60, dưới đáy dầm thép, rồi vào K3. Danh sách lỗ khoan có trong file JSON, các lỗ đều cách dầm ít nhất 0,10 m.
- **Phải thay**:
  - trong K1: ống xí TP1 D90 thay bằng Ø110, ống xám TB1 D60 thay bằng Ø90, ống thông hơi TH D42 thay bằng Ø90;
  - ống ngầm dưới nền T1: ống xí vào hầm tự hoại thay bằng Ø110 (khoảng 1,9 m), ống xám ra hố ga thay bằng Ø90 (khoảng 4,6 m). Hai việc này phải đập nền WC1 và một dải nền bếp/hành lang.

  Lý do: 6 WC đổ chung một ống xí Ø110 cho lưu lượng khoảng 2,5 l/s, vẫn nằm trong khả năng của ống. Ống D90/D60 cũ thì không đủ.
- **Hầm tự hoại**: hầm hiện có (x 0,20–1,70, y −8,40…−5,20) chứa được khoảng **2,7 m³** nước. Tính cho khoảng 19,4 người tương đương:
  - nếu hầm chỉ nhận nước xí, cần 2,3–3,0 m³: **đủ nhưng sát**, phải hút bùn 12 tháng một lần;
  - nếu đổ cả nước xám vào, cần 5,0–7,6 m³: **không đủ**.

  Vì vậy nước tắm, rửa, bếp, máy giặt phải đi riêng ra hố ga rồi ra mương sau, đúng như hồ sơ 2023. Nếu mỗi căn ở 3 người thì cần 2,8–3,8 m³: khi đó thêm một bể đúc sẵn khoảng 2 m³ nối tiếp, hoặc hút bùn 6 tháng một lần. Nên đặt bẫy mỡ dưới chậu của 5 bếp cho thuê.

## 2. Cấp nước
- Nhu cầu: 15 người ở × 150 l cộng văn phòng 11 người × 15 l, thêm 10 % dự phòng, ra khoảng **2,66 m³/ngày** (TCVN 4513:1988).
- **Giữ bồn 1 500 L** trên giá: bồn bằng khoảng 57 % nhu cầu một ngày; cộng bể ngầm khoảng 2,4 m³ thì dự trữ được khoảng 1,5 ngày.
- Bơm cũ ở sân sau đẩy nước qua K1 bằng ống Ø32 lên miệng bồn ở +13,2. Bơm cần cột áp **ít nhất 20 m** ở lưu lượng 2 m³/h; cần xem nhãn bơm 2023 để biết có đạt không.
- **Áp lực**: đáy bồn ở +11,50. Cột nước tĩnh tại đầu sen T3 (+9,20) chỉ còn 2,5–3,9 m; sau khi trừ tổn thất qua đồng hồ và bình nóng lạnh thì còn dưới 1 m, không đủ mức 3 m mà tiêu chuẩn yêu cầu. Vì vậy đặt **bơm tăng áp** 0,25–0,37 kW cạnh bồn, chỉ phục vụ D, E, G, có ống bypass để khi mất điện vẫn có nước tự chảy. Tầng 2 có 6,1–7,5 m cột nước tĩnh, đủ tự chảy nếu dùng đồng hồ DN20.
- **Đồng hồ nước con** gom thành một cụm trên mái cạnh bồn: T1, A, B, VP lấy nước tự chảy; D, E, G lấy nước sau bơm tăng áp. Mỗi căn một ống Ø25 PPR riêng, đi trên mặt mái (bọc cách nhiệt, có máng che) tới 3 lỗ xuyên mái:
  - P1 trên K1: cấp T1 và căn B;
  - P2 trên WC D: cấp căn A và D;
  - P3 trên WC E: cấp E, G và VP.

  Nước xuống thẳng vào trần các WC. Phải làm **thang leo mái cố định**.
- **Nước nóng**: mỗi WC một bình nóng lạnh điện riêng 20–30 L (mô hình đã có). WC1 tầng 1 trước đây lấy nước nóng từ bình WC3 cũ trên tầng 2, nay WC3 bỏ nên **phải lắp bình riêng cho WC1**.

## 3. Điện
- Phụ tải từng nhóm:

  | Nhóm | Phụ tải (kW) |
  |---|---|
  | Mỗi căn | 5,2–6,3 |
  | Văn phòng | 6,4 |
  | Dùng chung | 3,6 |
  | Sạc xe | 1,9 |
  | Nhà chủ | 10,2 |

  Tổng 51,3 kW, nhân hệ số đồng thời 0,7 còn khoảng **36 kW (40 kVA)**. Nếu giữ 1 pha thì dòng lên tới 181 A, không cấp được. Vì vậy **xin EVN nâng lên 3 pha**: khoảng 61 A mỗi pha, chia pha L1 16,5 / L2 16,9 / L3 17,9 kW.
- **Tủ TCT ở trụ cổng**, giữa cổng chính và cửa ngõ, gồm:
  - công tơ EVN 3 pha;
  - MCCB 3P 100A và bộ chống sét lan truyền;
  - nhánh 2P 63A về tủ T1 hiện có;
  - nhánh 3P 80A cho khu cho thuê, cáp 4×25 + E16;
  - nhánh sạc xe RCBO 30 mA có hẹn giờ;
  - cọc tiếp địa R ≤ 4 Ω.
- **Đường cáp lên**: cáp 3 pha đi ngầm qua sân tới trục cáp ngoài ở góc mép sàn (15,95; −4,20), đi theo máng trần hành lang T3, vào **tủ TĐ-KT trong phòng kỹ thuật T3**, gắn trên tường tây. Tủ này chứa 7 công tơ con có kiểm định: A, B, VP, D, E, G và CHUNG. Nhà chủ dùng bằng chỉ số EVN trừ đi các công tơ con. Phương án này chỉ cần 1 cáp 3 pha thay vì 7 cáp 1 pha dài 35–40 m, và người thuê không phải vào T1.
- **Tủ căn** đặt cạnh cửa trong mỗi căn, cao 1,5 m: A (7,92; −2,00), B (7,97; −5,65), VP (10,70; −5,22), D (6,70; −3,60), E (5,35; −5,12), G (10,80; −5,12). Cáp T2 đi xuống qua ống chờ K-DIEN ở (7,06; −5,36). Trong mỗi tủ: RCBO 30 mA cho ổ cắm và toàn bộ WC, mạch riêng cho bếp từ, bình nóng lạnh và từng máy lạnh. Không đặt tủ trong WC hay dưới quầy có máy giặt (QCVN 12:2014; PCCC ĐC-19).
- **Tủ dùng chung TĐ-C**, đặt cạnh TĐ-KT, cấp cho:
  - đèn hành lang, sảnh và thang;
  - 3 mạch riêng không qua công tắc cho đèn sự cố và biển EXIT theo hồ sơ PCCC: mạch T2 (4 đèn, 3 EXIT), mạch T3 (4 đèn, 3 EXIT), mạch thang và sân (5 đèn, 2 EXIT). 2 đèn trong nhà chủ lấy từ tủ T1;
  - server và máy lạnh server;
  - bơm tăng áp;
  - ổ cắm bảo trì trên mái.

  Đầu báo cháy là loại không dây chạy pin, không cần kéo dây. Vẫn chừa ống chờ và chỗ trong tủ phòng khi PC07 yêu cầu tủ báo cháy trung tâm.

## 4. Điều hòa
- Mỗi căn 1 dàn nóng multi (1 nóng – 2 lạnh) trên giá GD-CN, đúng 6 ô anh đã chốt ngày 09/11.
- Thêm **6 dàn lạnh cho T3**: phòng ngủ 9 000 BTU, phòng khách 12 000 BTU; căn G dùng 2 × 12 000 BTU vì có vách kính hướng tây.
- Thêm **1 máy cho phòng server** 9 000 BTU, dàn nóng CN-SV đặt trên giá nối dài thêm 1 ô (x 5,50–6,30).
- Đường ống gas:

  | Căn | Đường đi |
  |---|---|
  | A | K2 lên P2 |
  | B | K1 lên P1, rồi chạy trên mặt mái tới giá |
  | D, E | dưới mái, trong máng ốp, ra P-AC1 / P-AC2 |
  | G, VP, server | theo máng hành lang T3 về sảnh, ra P-AC3 |

  Riêng VP đổi tuyến: **không đi qua căn B** như ghi chú cũ nữa.
- **Nước ngưng** chảy về phễu hoặc xi phông ngay trong căn đó. Riêng máy server xả ra hành lang rồi vào ống thoát mưa DP-TRUOC-2, không đi qua phòng server.

## 5. Nước mưa mái mới
- Mái sau (70,7 m², khoảng 3,5 l/s): máng sau, xả xuống 2 ống Ø90 là DP-SAU-1 (−0,30; −0,40) và DP-SAU-2 (−0,30; −9,60), ra mương sau.
- Mái trước (57,8 m²): máng trước, xả xuống DP-TRUOC-1 và DP-TRUOC-2, qua hố thu ở sân rồi ra cống phía đường.
- Phần mái D (9,5 m²): ống DP-D hiện dừng ở +3,60 trên mái kính, cần nối dài dọc ranh C ra sân vườn.
- Các ống TM D60 cũ (1*/A, 2/A, 2/C) thoát cho mái bê tông cũ nên nay hết dùng: bịt lại, hoặc tận dụng làm ống nước ngưng. Ống TM 4/A cũ giữ lại để thu nước lối đi T2 và ban công T3.

## 6. Cần anh trả lời
1. Đồng ý cho tầng 3 dùng chung trục WC1 không? Tức là ống của căn D đi qua hộp trong WC A, ống của E và G đi qua hộp trong WC VP.
2. Đồng ý làm trần thả +2,80 ở các khu trong T1 nêu ở mục 1, kể cả dải 0,7 m trong phòng ăn không? Nếu không, cách khác là nâng sàn WC VP 0,15 m.
3. Chấp nhận kích thước các hộp K1/K2/K3, và việc dời bình nóng lạnh căn B khoảng 0,1 m?
4. Đồng ý đập nền WC1 và dải nền bếp để thay ống ngầm, đồng thời mở nắp đo thực tế hầm tự hoại?
5. EVN có cấp 3 pha không, và có chịu lắp công tơ riêng từng căn không? Nếu có thì dùng phương án B: cụm công tơ đặt ở cổng.
6. Để công tơ con trong phòng kỹ thuật được không? Để đồng hồ nước trên mái thì cần thang leo.
7. Bơm tăng áp đặt trên giá bồn, ngay trên PN E: anh có ngại tiếng ồn không?
8. Chọn điều hòa multi cho từng căn, cộng thêm máy cho server?
9. Ống mưa mái sau ốp mặt ngoài tường hậu (lấn qua ranh như diềm mái), và xin đấu nối thoát mưa sân trước vào cống: anh thấy được không?
10. Kỹ sư kết cấu cần duyệt các lỗ khoan sàn, lỗ tấm ALC, 6 lỗ xuyên mái, và đo độ sâu sê nô.
11. Pin mặt trời: chừa chỗ đặt inverter ở tường nam phòng kỹ thuật?

**Giả định**: mỗi căn 2 người (tối đa 3); văn phòng tối đa 11 người. Kích thước hầm tự hoại, bể ngầm và ống ngầm lấy theo hồ sơ 2023, phải dò lại ngoài hiện trường. Cường độ mưa giả định khoảng 500 l/s·ha. Số phụ tải là ước sơ bộ; kỹ sư điện sẽ lập bảng tính theo TCVN 9206:2012 và QCVN 12:2014 rồi chốt.
