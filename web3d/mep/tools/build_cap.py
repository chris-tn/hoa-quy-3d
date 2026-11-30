"""Build mep/cap.json (2023 water supply, pages 61, 62, 63, 67, 69) + overlay check PNGs.

Geometry: every x/y below was read from the PDF vectors (tools/lines.py, zigzag.py, dashfill.py,
scrop.py) through the per-page grid-bubble affine (tools/calib.py); z comes from the height
conventions listed in NOTES_Z (the sheets give no heights).
"""
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *
from calib import calibrate

SYS = 'cap'
OUT = f'{MEP}/{SYS}.json'

# ---------------------------------------------------------------- heights (conventions)
Z_SITE = -0.90      # buried garden / sidewalk runs (garden finish -0.60...-0.75)
Z_SLAB = -0.35      # runs under the T1 slab-on-ground (city main inside the house, pump suction)
Z_T1 = 0.30         # T1 supply runs in walls / floor
Z_T2 = 3.90         # T2 supply runs (floor +3.60)
Z_ROOF = 7.35       # runs on the 2023 roof slab (+7.20)
Z_NN1 = 2.00        # wall water heater T1 (floor 0.00 + 2.00)
Z_NN2 = 5.60        # wall water heater T2 (floor 3.60 + 2.00)
TANK_TOP = -0.10    # underground tank top (convention)

# risers in the service shaft at grid 1*/A (positions spread ~8 cm, sheets differ by a few cm)
R_C1 = (0.27, -9.85)   # C1-D34PVC  (roof sheet: x 0.27 down to -9.84)
R_CB = (0.325, -9.79)  # CB-D27PVC  (T1 dashed line x 0.325 ends -9.80; roof dashed starts ~(0.30,-9.80))
R_HOT = (0.37, -9.72)  # hot D25 from WC3 heater (T2) down to WC1 (T1): T2 zig ends (0.34,-9.73), T1 zig (0.39,-9.71)
R_C1B = (7.06, -9.92)  # second C1-D34PVC at grid 2/A (roof diagonal end = T2 terrace line start)

items = []


def add(kind, typ, fl, pts, d=None, label='', page=61, note='', uncertain=False, count=1):
    items.append(dict(id=f'{SYS}-{len(items) + 1}', kind=kind, type=typ, fl=fl,
                      pts=[[round(float(v), 3) for v in p] for p in pts], d_mm=d, count=count,
                      label=label, page=page, uncertain=uncertain, note=note))
    return items[-1]['id']


def riser_split(xy, z0, z1, typ, d, label, page, note=''):
    """split a riser at the floor levels so each storey can be toggled: T1 <3.60, T2 3.60-7.20, MAI >7.20"""
    cuts = [(-9, 3.60, 'T1'), (3.60, 7.20, 'T2'), (7.20, 99, 'MAI')]
    lo, hi = min(z0, z1), max(z0, z1)
    for a, b, fl in cuts:
        s, e = max(lo, a), min(hi, b)
        if e - s > 1e-6:
            add('riser', typ, fl, [[xy[0], xy[1], s], [xy[0], xy[1], e]], d, label, page, note)


NB = 'Ø nhánh không ghi riêng – lấy theo tuyến D27 trên bản vẽ'

# ================================================================ SITE: city water (p61)
add('pipe', 'ong_cap_chinh', 'SITE', [[23.03, -9.66, Z_SITE], [21.25, -9.66, Z_SITE]], 27,
    'NƯỚC CẤP THUỶ CỤC', 61,
    'Đấu nối nước thuỷ cục từ phía đường (vỉa hè, ngoài ranh trục 5); đoạn trước đồng hồ không ghi Ø – lấy D27 như sau đồng hồ.',
    uncertain=True)
add('point', 'van', 'SITE', [[21.105, -9.66, Z_SITE]], 27, '', 61,
    'Van khoá cạnh đồng hồ (ô chữ nhật gạch chéo 20,96–21,25).')
add('point', 'dong_ho_nuoc', 'SITE', [[20.775, -9.66, Z_SITE]], 27, 'ĐỒNG HỒ NƯỚC', 61,
    'Đồng hồ nước ngoài ranh lô (x≈20,6–20,9, vỉa hè) – cao độ giả định −0,90 (hộp đồng hồ âm).')
add('pipe', 'ong_cap_chinh', 'SITE',
    [[20.60, -9.66, Z_SITE], [15.0, -9.66, Z_SITE], [15.0, -9.66, Z_SLAB], [4.04, -9.66, Z_SLAB], [3.90, -9.30, Z_SLAB]],
    27, 'D27', 61,
    'Ống cấp nước thuỷ cục dọc trục A (cách ranh 0,34 m), mũi tên chảy về bể nước ngầm; vào bể tại lỗ thăm Đ3. '
    'Ngoài sân (x>15) chôn −0,90, trong nhà (x<15) dưới nền −0,35 (bước đứng tại x=15 là giả định cao độ). '
    'Điểm cuối dời theo vị trí lỗ thăm p67 (p61 vẽ tại x 3,70).')
add('pipe', 'ong_cap_nhanh', 'SITE',
    [[19.69, -9.66, Z_SITE], [19.69, -0.06, Z_SITE], [12.04, -0.06, Z_SITE], [12.04, -0.15, Z_SITE], [12.04, -0.15, 0.0]],
    27, 'D27', 61, 'Nhánh nước thuỷ cục dọc tường rào mặt tiền (trục 5) rồi dọc ranh trục C tới vòi rửa sân vườn.')
add('pipe', 'ong_cap_nhanh', 'SITE', [[17.98, -0.06, Z_SITE], [17.98, -0.15, Z_SITE], [17.98, -0.15, 0.0]], 27, '', 61, NB)
add('point', 'voi', 'SITE', [[12.04, -0.15, 0.0]], None, 'VÒI RỬA', 61, 'Vòi rửa sân vườn – cao ~0,6 m trên sân (−0,60).')
add('point', 'voi', 'SITE', [[17.98, -0.15, 0.0]], None, 'VÒI RỬA', 61, 'Vòi rửa sân vườn – cao ~0,7 m trên sân (−0,70).')
add('pipe', 'ong_cap_nhanh', 'SITE',
    [[16.37, -9.66, Z_SITE], [16.37, -9.95, Z_SITE], [16.54, -9.95, Z_SITE], [16.54, -9.84, Z_SITE], [16.54, -9.84, 0.0]],
    27, '', 61, NB)
add('point', 'voi', 'SITE', [[16.54, -9.84, 0.0]], None, 'VÒI RỬA', 61, 'Vòi rửa sân trước (cạnh ranh trục A).')

# ================================================================ underground tank (p67 position, p69 size)
add('box', 'be_nuoc_ngam', 'MONG', [[3.20, -9.80, TANK_TOP - 1.50], [5.30, -8.00, TANK_TOP]], None,
    'BỂ NƯỚC NGẦM 2100×1800', 67,
    'Vị trí theo p67 (MB tầng 1 định vị hầm – bể nước: 1250 từ mép cột trục 1, 400|2100|1500 tới trục 2, rộng 1800 từ trục A); '
    'kích thước theo p69: ngoài 2100×1800, thành gạch thẻ 200, lòng 1700×1400×1200 (≈2,86 m³), nắp đan BTCT 100, '
    'đáy BT đá 1x2 M200 dày 200, lót BT đá 4x6 M100 dày 100 rộng 2300 (đáy lót −1,70). Đỉnh −0,10 (quy ước), tổng cao 1500. '
    'Nằm dưới cầu thang T1. p61 vẽ bể lệch 0,20 m về phía trục 1* (x 3,00–5,10) – dùng p67 vì có kích thước.')
add('box', 'lo_tham', 'MONG', [[3.60, -9.60, TANK_TOP], [4.20, -9.00, 0.0]], None, 'Đ3', 67,
    'Lỗ thăm / tấm đan Đ3 600×600 trên nắp bể (ô gạch chéo p67; p69: Đ3 600, cách mép trong 250). '
    'Đầu ống cấp vào và ống hút ra đều vẽ tới tâm ô này.')

# ================================================================ pump (p61, T1 sân sau)
add('pipe', 'ong_hut_bom', 'T1',
    [[3.90, -9.30, TANK_TOP - 1.30], [3.90, -9.30, Z_T1], [2.89, -9.30, Z_T1], [2.89, -7.87, Z_T1],
     [2.79, -7.78, Z_T1], [0.40, -7.78, Z_T1], [0.40, -7.78, 0.15]],
    27, 'D27', 61,
    'Ống hút từ bể nước ngầm (qua lỗ thăm) về máy bơm, vẽ nét đứt kiểu CB, mũi tên "D27 ◄" về phía máy bơm. '
    'Đầu hút trong bể giả định cách đáy ~0,1 m, ra khỏi bể qua lỗ thăm rồi chạy +0,30 (không chạy dưới nền vì cắt qua hầm tự hoại sân sau). Đầu bể dời theo p67 (p61 vẽ tâm 3,70).')
add('point', 'may_bom', 'T1', [[0.315, -7.86, 0.15]], None, 'MÁY BƠM', 61,
    'Máy bơm đặt sát tường trục 1* ở sân sau (−0,100), ký hiệu 0,15×0,48 m (x 0,24–0,39, y −8,10…−7,62).')
add('pipe', 'ong_bom_len_bon', 'T1',
    [[0.325, -8.10, 0.15], [0.325, -8.10, Z_T1], [0.325, -9.79, Z_T1]], 27, 'D27', 61,
    'Ống đẩy từ máy bơm (nét đứt CB, mũi tên ▼) xuống hộp gen góc 1*/A, nối ống đứng CB-D27PVC.')
riser_split(R_CB, Z_T1, 8.30, 'ong_bom_len_bon', 27, 'CB-D27PVC', 61,
            'Ống đứng bơm nước lên bồn trong hộp gen góc 1*/A (nhãn CB-D27PVC ở p61, p62, p63); đỉnh 8,30 để vượt bồn.')
add('pipe', 'ong_bom_len_bon', 'MAI',
    [[R_CB[0], R_CB[1], 8.30], [1.21, -9.07, 8.30], [1.21, -9.07, 8.21]], 27, 'D27', 63,
    'Trên mái: ống CB đi chéo từ hộp gen tới miệng (vòng tròn) trên đỉnh bồn inox (nét đứt, mũi tên ▲ "D27"). '
    'Cao độ 8,30 giả định (đi trên đỉnh bồn).')

# ================================================================ roof tank (p63)
add('box', 'bon_nuoc', 'MAI', [[0.46, -9.573, 7.20], [1.96, -8.564, 8.21]], None, 'BỒN INOX 1500L', 63,
    'Bồn inox nằm ngang 1500 L trên mái BTCT 2023 (+7,20) ở góc trục 1*/A; kích thước đo trên bản vẽ ≈1,50 m × Ø1,01 m '
    '(ký hiệu, không ghi kích thước). Khung chữ nhật đôi 0,0–2,4 × −10,0…−8,0 quanh bồn không có ghi chú (có thể là bệ đặt bồn). '
    'LƯU Ý: khi cải tạo, mái +7,20 thành sàn T3 → bồn dời lên mái mới (mô hình 3D hiện tại: bồn đứng 1 500 L trên giá thép ô 1*–1/B–A ≈ +11,5).')
add('point', 'van', 'MAI', [[0.35, -9.07, Z_ROOF]], 34, '', 63, 'Van khoá ở đầu ra bồn (ký hiệu van tay trên ống D34).')
add('pipe', 'ong_cap_chinh', 'MAI',
    [[0.46, -9.07, Z_ROOF], [0.27, -9.07, Z_ROOF], [R_C1[0], R_C1[1], Z_ROOF]], 34, 'D34', 63,
    'Ống ra bồn D34 (mũi tên ▼) xuống ống đứng C1 ở hộp gen góc 1*/A.')
add('pipe', 'ong_cap_chinh', 'MAI',
    [[0.27, -9.62, Z_ROOF], [6.49, -9.62, Z_ROOF], [R_C1B[0], R_C1B[1], Z_ROOF]], 34, 'D34', 63,
    'Nhánh D34 trên mái dọc trục A (mũi tên ►) tới ống đứng C1-D34PVC thứ hai ở trục 2/A.')
riser_split(R_C1, Z_T1, Z_ROOF, 'ong_cap_chinh', 34, 'C1-D34PVC', 63,
            'Ống đứng cấp nước từ bồn mái xuống T2 (WC3) và T1 (WC1, WC2, bếp…), hộp gen góc 1*/A.')
riser_split(R_C1B, Z_T2, Z_ROOF, 'ong_cap_chinh', 34, 'C1-D34PVC', 62,
            'Ống đứng C1 thứ hai tại trục 2/A: từ mái xuống sân thượng T2 cấp vòi rửa (nhãn ở p62 và p63).')

# ================================================================ T2 (p62)
add('pipe', 'ong_cap_nhanh', 'T2',
    [[R_C1B[0], R_C1B[1], Z_T2], [14.60, -9.92, Z_T2], [14.60, -9.70, Z_T2], [14.60, -9.70, 4.20]], 27, 'D27', 62,
    'Sân thượng T2 (mái T1): ống dọc lan can trục A (mũi tên ►) tới vòi rửa gần trục 4.')
add('point', 'voi', 'T2', [[14.60, -9.70, 4.20]], None, 'VÒI RỬA', 62, 'Vòi rửa sân thượng T2.')
add('pipe', 'ong_cap_nhanh', 'T2',
    [[R_C1[0], R_C1[1], Z_T2], [0.10, -9.66, Z_T2], [0.10, -8.43, Z_T2], [0.30, -8.43, Z_T2], [0.30, -8.43, 4.20]],
    27, 'D27', 62, 'WC3: tuyến lạnh dọc tường trục 1* (mũi tên ▲) tới lavabo.')
add('pipe', 'ong_cap_nhanh', 'T2', [[0.10, -9.08, Z_T2], [0.28, -9.08, Z_T2]], 27, '', 62, 'WC3: nhánh bồn cầu. ' + NB)
add('pipe', 'ong_cap_nhanh', 'T2',
    [[R_C1[0], R_C1[1], Z_T2], [0.31, -9.93, Z_T2], [1.30, -9.93, Z_T2], [1.30, -9.87, Z_T2], [1.30, -9.87, 4.70]],
    27, 'D27', 62, 'WC3: tuyến lạnh dọc tường trục A (mũi tên ►) tới sen tắm.')
add('pipe', 'ong_cap_nhanh', 'T2', [[0.88, -9.93, Z_T2], [0.88, -9.76, Z_T2], [0.88, -9.76, Z_NN2]], 27, '', 62,
    'WC3: nhánh lạnh vào bình nóng lạnh. ' + NB)
add('point', 'may_nuoc_nong', 'T2', [[0.825, -9.715, Z_NN2]], None, 'NN', 62,
    'Bình nóng lạnh WC3 (khung nét đứt 0,65–1,00 × −9,86…−9,57); treo tường, cao độ giả định +2,00 trên sàn.')
add('pipe', 'ong_cap_nong', 'T2',
    [[0.726, -9.57, Z_NN2], [0.726, -9.57, Z_T2], [0.726, -8.25, Z_T2], [0.25, -8.25, Z_T2], [0.25, -8.25, 4.20]],
    25, 'D25', 62, 'WC3: nước nóng từ bình NN lên lavabo (nét răng cưa, mũi tên ▲ "D25").')
add('pipe', 'ong_cap_nong', 'T2',
    [[1.00, -9.735, Z_NN2], [1.00, -9.735, Z_T2], [1.44, -9.735, Z_T2], [1.50, -9.80, Z_T2], [1.50, -9.85, Z_T2],
     [1.50, -9.85, 4.70]], 25, 'D25', 62, 'WC3: nước nóng từ bình NN tới sen tắm (mũi tên ► "D25").')
add('pipe', 'ong_cap_nong', 'T2',
    [[0.70, -9.631, Z_NN2], [0.70, -9.631, Z_T2], [0.364, -9.631, Z_T2], [R_HOT[0], R_HOT[1], Z_T2]], 25,
    'CẤP CHO WC T1', 62, 'WC3: nhánh nước nóng đi xuống hộp gen góc 1*/A cấp cho WC1 tầng 1. Ø không ghi riêng – lấy D25.')
riser_split(R_HOT, Z_T1, Z_T2, 'ong_cap_nong', 25, 'CẤP CHO WC T1 / CẤP TỪ BÌNH NÓNG LẠNH WC T2', 62,
            'Ống đứng nước nóng (không có nhãn riêng trong bảng ống đứng) – suy từ ghi chú p62 "CẤP CHO WC T1" và p61 "CẤP TỪ BÌNH NÓNG LẠNH WC T2".')
add('point', 'lavabo', 'T2', [[0.28, -8.35, 4.20]], None, 'WC3', 62, 'Lavabo WC3.')
add('point', 'bon_cau', 'T2', [[0.28, -9.08, 3.90]], None, 'WC3', 62, 'Bồn cầu WC3 (két nước sát tường trục 1*).')
add('point', 'sen_tam', 'T2', [[1.40, -9.86, 4.70]], None, 'WC3', 62, 'Sen tắm WC3 (sát tường trục A).')

# ================================================================ T1 (p61)
add('pipe', 'ong_cap_nhanh', 'T1',
    [[R_C1[0], R_C1[1], Z_T1], [0.07, -9.60, Z_T1], [0.07, -0.14, Z_T1], [1.59, -0.14, Z_T1], [1.59, -0.24, Z_T1],
     [1.59, -0.24, Z_NN1]], 27, 'D27', 61,
    'Tuyến lạnh chính T1 từ ống đứng C1 dọc tường trục 1* (mũi tên ▲) tới góc 1*/C rồi dọc trục C (mũi tên ►) vào bình NN WC2.')
for y, x1, z, nt in [(-0.60, 0.19, 0.60, 'WC2: nhánh vòi bồn tắm.'), (-1.50, 0.21, 1.10, 'WC2: nhánh sen tắm.'),
                     (-2.42, 0.32, 0.60, 'WC2: nhánh lavabo.'), (-3.34, 0.25, Z_T1, 'WC2: nhánh bồn cầu (kèm vòi xịt).')]:
    pts = [[0.07, y, Z_T1], [x1, y, Z_T1]] + ([[x1, y, z]] if z != Z_T1 else [])
    add('pipe', 'ong_cap_nhanh', 'T1', pts, 27, '', 61, nt + ' ' + NB)
add('pipe', 'ong_cap_nhanh', 'T1',
    [[0.07, -3.94, Z_T1], [2.91, -3.94, Z_T1], [2.91, -4.11, Z_T1], [2.91, -4.11, 0.60]], 27, 'D27', 61,
    'Tuyến lạnh dọc tường WC2/phòng giặt (mũi tên ►) tới chậu rửa bếp.')
add('pipe', 'ong_cap_nhanh', 'T1', [[0.54, -3.94, Z_T1], [0.54, -4.15, Z_T1], [0.54, -4.15, 0.90]], 27, '', 61,
    'Nhánh xuống ô "SẤY". ' + NB)
add('pipe', 'ong_cap_nhanh', 'T1', [[1.17, -3.94, Z_T1], [1.17, -4.12, Z_T1], [1.17, -4.12, 0.90]], 27, '', 61,
    'Nhánh xuống ô "GIẶT". ' + NB)
add('pipe', 'ong_cap_nhanh', 'T1',
    [[0.07, -8.22, Z_T1], [2.37, -8.22, Z_T1], [2.37, -8.08, Z_T1], [2.37, -8.08, 0.60]], 27, 'D27', 61,
    'Nhánh lạnh qua sân sau (mũi tên ►) tới bình lọc nước.')
add('pipe', 'ong_cap_nhanh', 'T1', [[0.58, -8.22, Z_T1], [0.58, -8.09, Z_T1], [0.58, -8.09, 0.50]], 27, '', 61,
    'Nhánh vòi rửa sân sau. ' + NB)
add('pipe', 'ong_cap_nhanh', 'T1',
    [[R_C1[0], R_C1[1], Z_T1], [0.50, -9.95, Z_T1], [2.38, -9.95, Z_T1], [2.38, -9.62, Z_T1], [2.38, -9.62, 0.60]],
    27, 'D27', 61, 'WC1: tuyến lạnh dọc tường trục A (mũi tên ►) tới lavabo.')
add('pipe', 'ong_cap_nhanh', 'T1', [[1.50, -9.95, Z_T1], [1.50, -9.69, Z_T1]], 27, '', 61, 'WC1: nhánh bồn cầu. ' + NB)
add('point', 'may_nuoc_nong', 'T1', [[1.60, -0.355, Z_NN1]], None, 'NN', 61,
    'Bình nóng lạnh WC2 (khung nét đứt 1,43–1,77 × −0,50…−0,21, phía đầu bồn tắm); treo tường, cao độ giả định +2,00.')
add('pipe', 'ong_cap_nong', 'T1',
    [[1.43, -0.43, Z_NN1], [1.43, -0.43, Z_T1], [0.36, -0.43, Z_T1], [0.36, -3.75, Z_T1], [3.00, -3.75, Z_T1],
     [3.00, -4.05, Z_T1], [3.00, -4.05, 0.60]], 25, 'D25', 61,
    'Nước nóng từ bình NN WC2 (mũi tên ◄, ▼, ►) dọc tường WC2 tới chậu rửa bếp.')
for y, x1, z, nt in [(-0.426, 0.22, 0.60, 'WC2: nhánh nóng vòi bồn tắm.'), (-1.296, 0.22, 1.10, 'WC2: nhánh nóng sen tắm.'),
                     (-2.285, 0.24, 0.60, 'WC2: nhánh nóng lavabo.')]:
    add('pipe', 'ong_cap_nong', 'T1', [[0.36, y, Z_T1], [x1, y, Z_T1], [x1, y, z]], 25, '', 61, nt + ' Ø lấy D25.')
add('pipe', 'ong_cap_nong', 'T1',
    [[R_HOT[0], R_HOT[1], Z_T1], [0.39, -9.56, Z_T1], [0.45, -9.50, Z_T1], [2.18, -9.50, Z_T1], [2.23, -9.59, Z_T1],
     [2.23, -9.59, 0.60]], 25, 'D25 – CẤP TỪ BÌNH NÓNG LẠNH WC T2', 61,
    'WC1: nước nóng lấy từ bình NN của WC3 tầng 2 qua hộp gen (mũi tên ► "D25") tới lavabo.')
add('pipe', 'ong_cap_nong', 'T1', [[0.65, -9.50, Z_T1], [0.65, -9.59, Z_T1], [0.65, -9.59, 1.10]], 25, '', 61,
    'WC1: nhánh nóng sen tắm. Ø lấy D25.')
# fixtures T1
add('point', 'bon_tam', 'T1', [[0.21, -0.52, 0.60]], None, 'WC2', 61, 'Vòi trộn bồn tắm WC2 (nhánh lạnh y −0,60 + nóng y −0,43).')
add('point', 'sen_tam', 'T1', [[0.21, -1.40, 1.10]], None, 'WC2', 61, 'Sen tắm WC2 (nhánh lạnh y −1,50 + nóng y −1,30).')
add('point', 'lavabo', 'T1', [[0.30, -2.36, 0.60]], None, 'WC2', 61, 'Lavabo WC2.')
add('point', 'bon_cau', 'T1', [[0.25, -3.34, 0.30]], None, 'WC2', 61, 'Bồn cầu WC2 (có ký hiệu vòi xịt cạnh bồn).')
add('point', 'chau_rua_bep', 'T1', [[2.95, -4.10, 0.60]], None, '', 61, 'Chậu rửa bếp (đôi) – nhận cả lạnh D27 và nóng D25.')
add('point', 'may_say', 'T1', [[0.54, -4.15, 0.90]], None, 'SẤY', 61,
    'Ô "SẤY" có nhánh cấp nước vẽ vào (có thể máy giặt-sấy); cao độ vòi giả định +0,90.', uncertain=True)
add('point', 'may_giat', 'T1', [[1.17, -4.12, 0.90]], None, 'GIẶT', 61, 'Máy giặt; cao độ vòi giả định +0,90.')
add('point', 'binh_loc_nuoc', 'T1', [[2.37, -8.05, 0.60]], None, 'BÌNH LỌC NƯỚC', 61,
    'Bình lọc nước – mũi tên ghi chú chỉ vào đầu ống (2,37; −8,08), cạnh ô chữ nhật 1,92–2,48 × −8,05…−7,72; '
    'vị trí thiết bị thực tế không rõ.', uncertain=True)
add('point', 'voi', 'T1', [[0.58, -8.09, 0.50]], None, 'VÒI RỬA', 61, 'Vòi rửa sân sau (sân −0,100).')
add('point', 'lavabo', 'T1', [[2.30, -9.60, 0.60]], None, 'WC1', 61, 'Lavabo WC1.')
add('point', 'bon_cau', 'T1', [[1.50, -9.69, 0.30]], None, 'WC1', 61, 'Bồn cầu WC1.')
add('point', 'sen_tam', 'T1', [[0.55, -9.57, 1.10]], None, 'WC1', 61,
    'Sen tắm WC1 – chỉ thấy nhánh nóng D25 vẽ tới; không thấy nhánh lạnh riêng.', uncertain=True)

# ================================================================ calibration
cal = {}
for p in (61, 62, 63, 67):
    M, resid, refs, b = calibrate(p)
    cal[str(p)] = dict(affine_px_or_pt_to_xy=np.round(M, 8).tolist(), units='pt', residual_m=round(resid, 4), refs=refs)

# column check on 61 / 67 (same sheet base): column 1*/A outer corner vs scene column (−0.003, −10.003)
def col_check(p):
    M = np.array(cal[str(p)]['affine_px_or_pt_to_xy'])
    doc, pg = open_page(p)
    best = None
    for d in pg.get_drawings():
        if abs((d.get('width') or 0) - 0.84) < 0.01:
            s = drawing_segments(d)
            P = [apply(M, a[0], a[1]) for a in s]
            X = [q[0] for q in P]; Y = [q[1] for q in P]
            if abs(min(X)) < 0.1 and abs(min(Y) + 10) < 0.1 and max(X) - min(X) < 0.3:
                best = (min(X), min(Y))
    return best

for p in (61, 62, 63, 67):
    c = col_check(p)
    if c:
        err = math.hypot(c[0] - (-0.003), c[1] - (-10.003))
        cal[str(p)]['refs'].append(f'check: cột 1*/A góc ngoài → ({c[0]:.3f}, {c[1]:.3f}); scene cột 265 (−0.003, −10.003) → sai {err:.3f} m')
    else:
        # roof sheet has no columns: check the parapet/outline corner 1*/A instead
        doc, pg = open_page(p)
        M = np.array(cal[str(p)]['affine_px_or_pt_to_xy'])
        best = None
        for d in pg.get_drawings():
            for s in drawing_segments(d):
                for u, v in ((s[0], s[1]), (s[2], s[3])):
                    q = apply(M, u, v)
                    e = math.hypot(q[0], q[1] + 10)
                    if best is None or e < best[0]:
                        best = (e, q)
        cal[str(p)]['refs'].append(f'check: đỉnh nét gần góc 1*/A nhất → ({best[1][0]:.3f}, {best[1][1]:.3f}), sai {best[0]:.3f} m')

# p69: detail sheet, no grid. Plan view (M.B BỂ NƯỚC NGẦM) outer rectangle 643.32,126.44 – 807.0,266.72 pt
# fitted to the p67 tank outline; rotated 180° (Đ3 x-position 3.60–4.20 on p67 matches only this way).
src = [(643.32, 126.44), (807.0, 126.44), (807.0, 266.72), (643.32, 266.72),      # outer 2100x1800
       (658.92, 142.04), (791.4, 142.04), (791.4, 251.12), (658.92, 251.12)]      # inner 1700x1400
dst = [(5.30, -9.80), (3.20, -9.80), (3.20, -8.00), (5.30, -8.00),
       (5.10, -9.60), (3.40, -9.60), (3.40, -8.20), (5.10, -8.20)]
M69, r69, _ = fit_affine(src, dst)
cal['69'] = dict(affine_px_or_pt_to_xy=np.round(M69, 8).tolist(), units='pt', residual_m=round(r69, 4),
                 refs=['tờ chi tiết, không có lưới trục: khung ngoài 2100×1800 + khung trong 1700×1400 của M.B BỂ NƯỚC NGẦM ↔ bể trên p67 (x 3,20–5,30, y −9,80…−8,00; lòng 3,40–5,10, −9,60…−8,20)',
                       'xoay 180° (vị trí lỗ Đ3 theo x trùng p67 3,60–4,20 chỉ khi xoay 180°); tỉ lệ 1 m = 77,94 pt (≈1:25 trên A3 thu nhỏ)'])

legend = [
    dict(symbol='C – nét liền đậm có chấm tròn', meaning_vi='Ống cấp nước lạnh', type='ong_cap_chinh / ong_cap_nhanh'),
    dict(symbol='CB – nét đứt dài', meaning_vi='Ống bơm nước lên bồn', type='ong_bom_len_bon (và ong_hut_bom: đoạn hút từ bể về máy bơm, cùng nét)'),
    dict(symbol='TP1 – nét gạch chấm', meaning_vi='Ống thoát phân D90', type='(hệ thoát nước – không số hoá ở đây)'),
    dict(symbol='TB – nét đứt', meaning_vi='Ống thoát bẩn D60', type='(hệ thoát nước – không số hoá ở đây)'),
    dict(symbol='nét răng cưa đậm (không có trong bảng ghi chú)', meaning_vi='Ống cấp nước nóng D25 từ bình nóng lạnh', type='ong_cap_nong'),
    dict(symbol='chữ NN trong khung nét đứt bo góc', meaning_vi='Bình nóng lạnh (máy nước nóng)', type='may_nuoc_nong'),
    dict(symbol='vòng tròn + ô chữ nhật gạch chéo trên ống (ĐỒNG HỒ NƯỚC)', meaning_vi='Đồng hồ nước + van khoá', type='dong_ho_nuoc / van'),
    dict(symbol='ô chữ nhật gạch chéo kèm cuộn dây (MÁY BƠM)', meaning_vi='Máy bơm', type='may_bom'),
    dict(symbol='ký hiệu vòi + chữ VÒI RỬA', meaning_vi='Vòi rửa', type='voi'),
    dict(symbol='khung nét đứt đậm 2 lớp (thành 200)', meaning_vi='Bể nước ngầm', type='be_nuoc_ngam'),
    dict(symbol='ô vuông gạch chéo trong bể', meaning_vi='Lỗ thăm / tấm đan Đ3 600×600', type='lo_tham'),
    dict(symbol='bồn trụ nằm có đai (BỒN INOX 1500L)', meaning_vi='Bồn nước inox 1500 L trên mái', type='bon_nuoc'),
    dict(symbol='C1-D34PVC / CB-D27PVC (bảng nhãn ống đứng)', meaning_vi='Ống đứng cấp nước từ bồn / ống đứng bơm lên bồn', type='riser ong_cap_chinh / ong_bom_len_bon'),
    dict(symbol='ký hiệu lavabo, bồn cầu, sen, bồn tắm, chậu bếp (kiến trúc)', meaning_vi='Thiết bị dùng nước (điểm cấp)', type='lavabo / bon_cau / sen_tam / bon_tam / chau_rua_bep / may_giat / may_say / binh_loc_nuoc'),
]

notes = [
    'Ghi chú khung tên (p61–69): "Thi công theo kích thước đã được xác định ở BV, khi không hợp lý phải thông báo để kịp thay đổi".',
    'Bảng ghi chú p61–p63: TP1 ống thoát phân D90; TB ống thoát bẩn D60; CB ống bơm nước lên bồn; C ống cấp nước lạnh.',
    'Bảng nhãn ống đứng góc 1*/A: p61, p62: C1-D34PVC, TH-D42PVC, TP1-D90PVC, TB1-D60PVC, CB-D27PVC; p63 (mái): C1-D34PVC, TH-D42PVC, CB-D27PVC. '
    'Thêm một C1-D34PVC tại trục 2/A (p62, p63). TH/TP1/TB1 thuộc hệ thoát – không số hoá ở đây.',
    'Cỡ ống ghi trên bản vẽ: D34 (ống ra bồn mái + ống đứng C1), D27 (nước thuỷ cục, tuyến lạnh T1/T2, ống bơm CB, ống hút), D25 (nước nóng). Các nhánh ngắn tới thiết bị không ghi Ø riêng.',
    'Sơ đồ: nước thuỷ cục → đồng hồ + van (vỉa hè, x≈20,6–21,3) → D27 dọc trục A → bể nước ngầm dưới thang (p67). Vòi rửa sân trước/sân vườn (3 vòi) lấy trực tiếp nước thuỷ cục. '
    'Máy bơm ở sân sau hút từ bể (D27) → CB-D27 lên BỒN INOX 1500L trên mái 2023 → C1-D34 xuống hộp gen góc 1*/A cấp WC3 (T2) và T1 (WC1, WC2, máy giặt/sấy, chậu bếp, bình lọc, vòi sân sau); '
    'C1-D34 thứ hai ở trục 2/A cấp vòi rửa sân thượng T2.',
    'Nước nóng: bình NN ở WC2 (T1) cấp bồn tắm, sen, lavabo WC2 và chậu bếp; bình NN ở WC3 (T2) cấp lavabo, sen WC3 và đi xuống hộp gen cấp WC1 tầng 1 (ghi chú "CẤP CHO WC T1" p62 / "CẤP TỪ BÌNH NÓNG LẠNH WC T2" p61).',
    'p69 bể nước ngầm: M.B 2100×1800, thành 200, lòng 1700×1400; mặt cắt 1-1: đan BTCT 100, lòng cao 1200, đáy BT đá 1x2 vữa XM M200 dày 200, BT lót đá 4x6 vữa XM M100 dày 100 (rộng 2300), tổng 1500; '
    'đan Đ1 (2 cái) 1800×700×80 thép Ø6a150; đan Đ2 (3 cái) 1800×700×80 Ø6a150 có khoét 600×300; Đ3 600×600 (lỗ thăm). '
    'Ghi chú p69: bể nước xây bằng gạch đặc mác 75 vữa XM M75; trát láng 2 lần bằng vữa XM M75 đánh màu bằng XM nguyên chất; đan dùng bêtông M200 đá 10x20 rửa sạch; dùng thép AI có Ra=2100 kG/cm².',
    'p69 chuỗi kích thước dưới mặt cắt 1-1 ghi 100|200|900|200|600|200|100 (có thêm một đoạn 200 ở giữa) nhưng mặt cắt và mặt bằng không vẽ vách ngăn – có thể là lỗi ghi kích thước; không mô hình vách ngăn.',
    'p67 định vị bể nước ngầm: 1250 từ mép cột trục 1 tới mép bể, 400|2100|1500 tới trục 2, rộng 1800 từ trục A (x 3,20–5,30; y −9,80…−8,00). p61 vẽ bể ở x 3,00–5,10 (lệch 0,20 m) – dùng p67.',
    'CAO ĐỘ (bản vẽ không ghi): tuyến T1 +0,30 (kể cả ống hút/ống đẩy máy bơm); tuyến T2 +3,90; tuyến trên mái +7,35 (ống CB vượt bồn ở +8,30); tuyến ngoài sân/vỉa hè chôn −0,90; ống thuỷ cục đoạn trong nhà (x<15) dưới nền −0,35; '
    'lavabo/bồn tắm/chậu bếp/bình lọc +0,60, bồn cầu +0,30, sen +1,10 trên sàn; máy giặt/sấy +0,90; vòi rửa ≈0,6 m trên mặt sân (0,00 ở sân vườn −0,60/−0,70, +0,50 ở sân sau −0,10, +4,20 ở sân thượng T2); '
    'bình nóng lạnh +2,00 trên sàn; máy bơm +0,15; bồn mái đặt +7,20; bể ngầm đỉnh −0,10.',
    'Ống đứng trong hộp gen góc 1*/A (x 0,2–0,9; y −9,92…−9,72): các tầng vẽ lệch nhau vài cm; lấy C1 (0,27; −9,85), CB (0,325; −9,79), nước nóng WC3→WC1 (0,37; −9,72). Ống đứng được tách theo tầng (T1 <+3,60, T2 +3,60…+7,20, MAI >+7,20).',
    'CẢI TẠO: sàn mái +7,20 (2023) trở thành sàn T3 → bồn nước mái và các ống trên mái 2023 sẽ phải dời lên mái mới; hệ cấp nước hiện trạng 2023 chỉ phục vụ T1–T2.',
]

data = {'system': SYS, 'source': 'HO SO THI CONG 20.5.2023.pdf', 'calibration': cal, 'legend': legend,
        'items': items, 'notes': notes}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print('wrote', OUT, len(items), 'items')

# ================================================================ overlays
PAGE_FL = {61: ('T1', 'SITE', 'MONG'), 62: ('T2',), 63: ('MAI',), 67: ('MONG',), 69: ('MONG',)}
try:
    FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 22)
except Exception:
    FONT = ImageFont.load_default()
COL = {'pipe': (230, 0, 40), 'riser': (0, 150, 0), 'point': (0, 60, 230), 'box': (200, 0, 200)}


def show(it, p):
    if p == 69:
        return it['type'] in ('be_nuoc_ngam', 'lo_tham')
    if p == 67:
        return it['fl'] == 'MONG' or (it['page'] == 61 and it['type'] in ('ong_cap_chinh', 'ong_hut_bom') and
                                      any(3.0 < q[0] < 5.5 and -9.9 < q[1] < -7.9 for q in it['pts']))
    return it['fl'] in PAGE_FL[p]


for p in (61, 62, 63, 67, 69):
    Mi = inverse(np.array(cal[str(p)]['affine_px_or_pt_to_xy']))
    im = Image.open(f'{MEP}/pdf/p-{p:02d}.png').convert('RGB')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    def px(x, y):
        u, v = apply(Mi, x, y)
        return (u * PX_PER_PT, v * PX_PER_PT)

    n = 0
    for it in items:
        if not show(it, p):
            continue
        n += 1
        c = COL[it['kind']] + (235,)
        P = [px(q[0], q[1]) for q in it['pts']]
        if it['kind'] == 'pipe':
            w = 7 if it['type'] in ('ong_cap_chinh',) else 5
            dr.line(P, fill=c, width=w, joint='curve')
            if it['type'] in ('ong_bom_len_bon', 'ong_hut_bom'):
                dr.line(P, fill=(255, 255, 255, 255), width=1)
            if it['type'] == 'ong_cap_nong':
                dr.line(P, fill=(255, 170, 0, 255), width=2)
            tx, ty = P[len(P) // 2] if len(P) > 2 else ((P[0][0] + P[-1][0]) / 2, (P[0][1] + P[-1][1]) / 2)
        elif it['kind'] == 'riser':
            x, y = P[0]
            dr.ellipse([x - 13, y - 13, x + 13, y + 13], outline=c, width=5)
            tx, ty = x + 14, y + 8 + 22 * (it['fl'] != 'T1')
        elif it['kind'] == 'point':
            x, y = P[0]
            dr.ellipse([x - 11, y - 11, x + 11, y + 11], fill=c)
            tx, ty = x + 12, y - 26
        else:
            xs = [q[0] for q in P]; ys = [q[1] for q in P]
            dr.rectangle([min(xs), min(ys), max(xs), max(ys)], outline=c, width=6)
            tx, ty = min(xs) + 4, min(ys) + 4
        dr.text((tx, ty), it['id'], fill=c[:3] + (255,), font=FONT, stroke_width=3, stroke_fill=(255, 255, 255, 255))
    out = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    hdr = ImageDraw.Draw(out)
    hdr.text((40, 30), f'{SYS} p{p}: {n} items overlaid (red pipe / green riser / blue point / magenta box); '
                       f'calib residual {cal[str(p)]["residual_m"]} m', fill=(230, 0, 40), font=FONT)
    path = f'{MEP}/check/{SYS}_p{p:02d}.png'
    out.save(path)
    print('overlay', path, n)
