"""Digitise the 2023 drainage sheets (p64 T1, p65 T2, p66 roof, p67 tank positions, p68 tank/manhole
details) of 'HO SO THI CONG 20.5.2023.pdf' into scene coordinates -> mep/thoat.json + check overlays.

Geometry source: pymupdf vectors. Drainage pipes on p64/p65 are the 1.08 pt strokes (dashed = TB
thoát bẩn D60, dash-dot with 'x' ticks = TP thoát phân D90); septic tank / manhole outlines are
0.84 pt dashed rectangles (p64) / 1.08 pt (p67); TM rain pipes are 1.92 pt circles at leader ends;
floor drains / terrace inlets are base-plan symbols (hatched square, square+dot, square+X+circle).
The pt coordinates below were copied from the vector dump (thoat_vec.segs) - arrow barbs and the
'x' ticks of the dash-dot lines are dropped, collinear dashes merged.
24/11 verify pass: + hộp gen boxes (thoat-42/43), note fixes. ALWAYS run tools/thoat_verify.py after this script – it adds the
"verification" object to thoat.json and re-renders check/thoat_p64..68.png (this script's overlays are then overwritten).
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/tools')
from thoat_calib import calibrate, apply, inverse, dim_ticks

ROOT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep'
SYS = 'thoat'

# ---------------------------------------------------------------- calibration
CAL = {pn: calibrate(pn) for pn in (64, 65, 66, 67)}
# p68 is a detail sheet: the "M.B HẦM TỰ HOẠI" plan (inner compartments x 196.08..264.72 pt = 1100 mm,
# y 214.76..389.36 pt) is drawn at 62.4 pt/m in the same orientation as p64/p67 (big 1300 chamber
# towards grid A, outlet ø90 towards the rear). Map its outer outline (inner - 200 mm walls) onto the
# tank position fixed on p67 (x 0.20..1.70, y -5.20..-8.40).
S68 = (264.72 - 196.08) / 1.1          # pt per m
OX68, OY68 = 196.08 - 0.2 * S68, 214.76 - 0.2 * S68   # outer top-left corner of the tank on p68
M68 = np.array([[1 / S68, 0, 0.2 - OX68 / S68], [0, -1 / S68, -5.2 + OY68 / S68]])
CAL[68] = dict(M=M68, residual_rms=0.0, residual_max=0.0,
               refs=['tank outline corners (outer 1500x3200 = inner 1100 + 2x200 walls) -> p67 position x0.20/1.70, y-5.20/-8.40'])

def P(pn, x, y):
    X, Y = apply(CAL[pn]['M'], x, y)
    return [round(float(X), 3), round(float(Y), 3)]

def xyz(pn, x, y, z):
    return P(pn, x, y) + [round(z, 3)]

# ---------------------------------------------------------------- heights (stated in notes)
Z_T1_UNDER = -0.35      # T1 under-slab drainage runs (slope ignored)
Z_T1_CEIL = 3.30        # T2 wet-room drainage in the T1 ceiling void
Z_T1_FL, Z_T2_FL, Z_ROOF = 0.0, 3.60, 7.25
Z_SINK = 0.45           # lavabo / chậu rửa: siphon outlet above floor
TANK_TOP = -0.10

items = []
def add(kind, typ, fl, pts, d, label, page, note='', uncertain=False, draw_on=None):
    it = dict(id=f'{SYS}-{len(items) + 1}', kind=kind, type=typ, fl=fl, pts=pts, d_mm=d, count=1,
              label=label, page=page, uncertain=uncertain, note=note)
    it['_draw'] = draw_on or [page]
    items.append(it)
    return it

def pipe_from(pn, start_xy, start_z, run_z, path_xy):
    """fixture outlet (vertical leg) + horizontal run at run_z through path_xy (pt)."""
    pts = []
    if start_xy is not None:
        pts.append(xyz(pn, *start_xy, start_z))
        pts.append(xyz(pn, *start_xy, run_z))
    for q in path_xy:
        pts.append(xyz(pn, *q, run_z))
    return pts

# ---------------------------------------------------------------- stacks in the shaft at 1*/A
# p64 & p65 draw a shaft (hộp gen) in the corner 1*/A with 4 circles and the tag table
# C1-D34PVC, TH-D42PVC, TP1-D90PVC, TB1-D60PVC, CB-D27PVC, TM-D60PVC (C1, CB = cấp nước, not here).
SH = {'TP1': (261.06, 547.94), 'TB1': (258.84, 547.70), 'TH': (260.46, 549.38), 'TM': (262.44, 549.56)}
SH_NOTE = ('Hộp gen góc trục 1*/A (p64, p65): 4 vòng tròn ống + bảng ký hiệu C1-D34PVC, TH-D42PVC, TP1-D90PVC, '
           'TB1-D60PVC, CB-D27PVC, TM-D60PVC. Gán vòng tròn↔ống là ước đoán: TP1 = vòng nơi 2 đường D90 nối vào, '
           'TB1 = vòng nơi ống phễu thu WC3 nối vào, TH = vòng nhỏ nhất (Ø vẽ 1,32 pt), TM = vòng còn lại; các vòng cách nhau ≤0,12 m.')

# ================================================================ p64  T1
pn = 64
# --- grey water (TB, nét đứt, D60) -> hố ga
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (262.86, 261.68), Z_T1_FL, Z_T1_UNDER,
    [(335.5, 272.0), (335.5, 453.9)]), 60, 'D60', pn,
    'Bồn tắm WC2 → ống đứng nét đứt dọc x≈2,73 → vào hố ga. Đầu xả bồn tắm ở cao độ sàn ±0,000, chạy ngang dưới sàn T1 z −0,35 (bỏ qua độ dốc).')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (259.32, 275.72), Z_T1_FL, Z_T1_UNDER,
    [(335.5, 287.7)]), 60, 'D60', pn,
    'Phễu thu (ô vuông có chấm) sát tường WC2 → nhập vào ống D60 thoát bồn tắm tại x≈2,73. Sàn ±0,000 → z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (266.94, 315.5), Z_SINK, Z_T1_UNDER,
    [(335.5, 324.4)]), 60, 'D60', pn,
    'Lavabo WC2 → nhập vào ống D60 tại x≈2,73. Đầu xả xi phông lavabo giả định +0,45, chạy ngang z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (268.9, 367.9), Z_T1_FL, Z_T1_UNDER,
    [(268.9, 370.9), (323.4, 370.9), (328.3, 376.5), (328.3, 453.7)]), 60, 'SẤY GIẶT D60', pn,
    'Thoát sàn chỗ máy SẤY → chạy dọc trục B (y≈−4,0) → xuống hố ga. Đầu xả ở sàn, chạy ngang z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (288.7, 367.9), Z_T1_FL, Z_T1_UNDER,
    [(288.7, 370.9)]), 60, 'SẤY GIẶT D60', pn,
    'Nhánh ngắn từ máy GIẶT nối vào ống D60 máy sấy. Đầu xả ở sàn, z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (349.5, 375.8), Z_SINK, Z_T1_UNDER,
    [(349.4, 455.8), (336.8, 455.8)]), 60, 'D60', pn,
    'Chậu rửa bếp (lỗ xả hộc phải) → xuống phía trục A → rẽ vào hố ga từ phía đông. Xi phông giả định +0,45, chạy ngang z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (322.74, 536.84), Z_SINK, Z_T1_UNDER,
    [(322.8, 467.2)]), 60, 'D60', pn,
    'Lavabo WC1 → thẳng lên phía trục B vào đáy hố ga. Xi phông giả định +0,45, chạy ngang z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', pipe_from(pn, (259.68, 538.16), Z_T1_FL, Z_T1_UNDER,
    [(259.7, 529.9), (261.5, 527.0), (267.81, 527.0), (321.1, 527.0), (322.8, 524.8)]), 60, 'D60', pn,
    'Phễu thu (ô vuông có chấm) WC1 → qua phễu thu sàn (ô lưới) WC1 → nhập vào ống lavabo WC1 tại x≈2,25. Sàn ±0,000 → z −0,35.')
add('pipe', 'ong_thoat_rua', 'T1', [xyz(pn, *SH['TB1'], Z_T1_UNDER)] + [xyz(pn, *q, Z_T1_UNDER) for q in
    [(276.4, 543.0), (331.1, 543.0), (334.1, 539.5), (334.1, 467.4)]], 60, 'D60', pn,
    'Chân ống đứng TB1 (thoát bẩn từ WC3 tầng 2) trong hộp gen 1*/A → chạy dọc trục A (y≈−9,55) → lên đáy hố ga. '
    'Trên bản vẽ đường bắt đầu ở (0,33; −9,81); điểm đầu dời 7 cm về vòng tròn gán cho TB1 để nối liền. z −0,35.')
# --- soil (TP, nét gạch chấm, D90) -> hầm tự hoại
add('pipe', 'ong_thoat_xi', 'T1', pipe_from(pn, (269.9, 342.1), Z_T1_FL, Z_T1_UNDER,
    [(292.6, 466.3)]), 90, 'D90', pn,
    'Bồn cầu WC2 → chéo qua sân sau → vào ngăn lớn (ngăn chứa) hầm tự hoại; mũi tên kết thúc trong ngăn 1300. Đầu xả sàn, z −0,35.')
add('pipe', 'ong_thoat_xi', 'T1', pipe_from(pn, (293.3, 533.5), Z_T1_FL, Z_T1_UNDER,
    [(288.7, 490.5)]), 90, 'D90', pn,
    'Bồn cầu WC1 → lên phía trục B vào ngăn lớn hầm tự hoại. Đầu xả sàn, z −0,35.')
add('pipe', 'ong_thoat_xi', 'T1', [xyz(pn, *SH['TP1'], Z_T1_UNDER), xyz(pn, 274.2, 492.1, Z_T1_UNDER)], 90, 'D90', pn,
    'Chân ống đứng TP1 (thoát phân từ WC3 tầng 2) trong hộp gen 1*/A → vào ngăn lớn hầm tự hoại. z −0,35.')
# --- outfalls -> mương thoát nước phía sau
add('pipe', 'ong_thoat_chinh', 'T1', [xyz(pn, *q, Z_T1_UNDER) for q in
    [(322.0, 452.5), (322.0, 396.7), (319.0, 393.6), (218.2, 393.6)]], 140, 'D140', pn,
    'Ống thoát chính D140 từ hố ga lên phía trục B rồi chạy ra phía sau (−x), qua trục 1* vào MƯƠNG THOÁT NƯỚC. '
    'Không phải ra cống phía đường: bản vẽ xả ra mương phía sau nhà. z −0,35 (bỏ qua độ dốc).')
add('pipe', 'ong_thoat_chinh', 'T1', [xyz(pn, *q, Z_T1_UNDER) for q in [(271.7, 416.2), (220.0, 416.2)]], 90, '', pn,
    'Ống từ ngăn lắng cuối (ngăn 650 phía trục B) của hầm tự hoại ra MƯƠNG THOÁT NƯỚC phía sau. Trên p64 không ghi cỡ ống; '
    'Ø90 lấy theo p68 "CT ỐNG TỪ BỂ RA ø90 – 1%". z −0,35.', uncertain=True)
# --- floor drains T1
add('point', 'phieu_thu_san', 'T1', [xyz(pn, 259.32, 275.72, Z_T1_FL)], None, '', pn,
    'WC2: ô vuông nhỏ có chấm sát tường – điểm đầu ống D60 → đọc là phễu thu sàn. Không có chữ trên bản vẽ.')
add('point', 'phieu_thu_san', 'T1', [xyz(pn, 271.08, 286.13, Z_T1_FL)], None, '', pn,
    'WC2: ô vuông lưới (phễu thu sàn/ga thu) của mặt bằng kiến trúc; KHÔNG có ống nào vẽ nối vào trên p64.', uncertain=True)
add('point', 'phieu_thu_san', 'T1', [xyz(pn, 259.68, 538.16, Z_T1_FL)], None, '', pn,
    'WC1: ô vuông nhỏ có chấm sát tường – điểm đầu ống D60 → đọc là phễu thu sàn.')
add('point', 'phieu_thu_san', 'T1', [xyz(pn, 267.81, 527.6, Z_T1_FL)], None, '', pn,
    'WC1: ô vuông lưới (phễu thu sàn) nằm trên tuyến ống D60.')
# --- structures
add('box', 'ham_tu_hoai', 'MONG', [[0.2, -8.4, round(TANK_TOP - 1.70, 3)], [1.7, -5.2, TANK_TOP]], None,
    'M.B HẦM TỰ HOẠI 1500×3200', 67,
    'Vị trí theo p67 (dim 200|1500 từ trục 1*, 200|3200|1600 từ trục B; vẽ khớp p64 ±0,005 m). Kích thước p68: ngoài 1500×3200, '
    'tường gạch thẻ 200, lòng rộng 1100; 3 ngăn từ phía trục B: 650 (ngăn lắng cuối, ống ra ø90 1%) | vách 100 | 650 | vách 100 | 1300 (ngăn chứa, ống vào ø90 2%). '
    'Cao: đan BTCT 100 + giằng 100 + 1300 + đáy BT đá 10x20 dày 200 = 1700 (mặt cắt 2-2) + BT lót đá 40x60 dày 100 rộng hơn 100 mỗi phía (1700×3400) → đáy lót −1,90. '
    'Đỉnh đan giả định −0,10 (sân sau ghi −0.100). Lưu ý: mặt cắt 1-1 ghi tổng 1500 (1100 lòng) mâu thuẫn với 2-2 (1700) – dùng 2-2; '
    'p64/p67 vẽ ngăn 700|100|700|100|1200 khác p68 (650|650|1300). Nắp: 2 đan Đ1 1600×750, 2 đan Đ2 1600×750 (có lỗ), 2 đan Đ3 240×240.',
    draw_on=[67, 64, 68])
add('box', 'ho_ga', 'MONG', [xyz(pn, 316.32, 474.56, TANK_TOP - 0.80), xyz(pn, 344.4, 446.48, TANK_TOP)], None,
    'HỐ GA KT 900X900 – SL: 01CK', pn,
    'Hố ga duy nhất (p68: SL 01CK). Vị trí theo nét đứt đậm trên p64 (không có kích thước định vị riêng). p68: ngoài 900×900, tường gạch 100, '
    'lòng 700×700, cao 700 (kể cả đan BT 100) + đáy BT đá 10x20 dày 100 → tổng 800. Nằm TRONG nhà (cuối bệ bếp, '
    'dưới sàn ±0,000; theo scene.json thuộc phòng T1-10 "Hành lang + sảnh trong"), không phải ở sân sau; đỉnh đan giả định −0,10 (dưới lớp lát). '
    'Nhận ống D60 từ WC2, máy sấy/giặt, bếp, WC1 và TB1; xả D140 ra mương.', draw_on=[64, 67])
add('box', 'muong_thoat_nuoc', 'SITE', [xyz(pn, 185.3, 504.2, -0.95), xyz(pn, 225.7, 273.4, Z_T1_UNDER)], None,
    'MƯƠNG THOÁT NƯỚC', pn,
    'Mương thoát nước phía sau nhà (ngoài trục 1*), vẽ bằng 2 nét đứt dài x −2,10…−0,81, y −1,00…−8,40. Bản vẽ không ghi cao độ/chiều sâu: '
    'hộp giả định đỉnh −0,35 (cao độ ống xả), sâu 0,60.', uncertain=True, draw_on=[64])
add('point', 'diem_xa', 'SITE', [xyz(pn, 218.2, 393.6, Z_T1_UNDER)], 140, 'D140', pn,
    'Điểm xả ống D140 (từ hố ga) vào mương thoát nước phía sau.')
add('point', 'diem_xa', 'SITE', [xyz(pn, 220.0, 416.2, Z_T1_UNDER)], 90, '', pn,
    'Điểm xả ống từ hầm tự hoại ra mương thoát nước phía sau.', uncertain=True)

# ================================================================ p65  T2 (WC3 + sân thượng)
pn = 65
add('pipe', 'ong_thoat_rua', 'T2', pipe_from(pn, (265.74, 502.58), Z_T2_FL + Z_SINK, Z_T1_CEIL,
    [(260.8, 506.4), (260.8, 548.6), SH['TB1']]), 60, 'D60', pn,
    'Lavabo WC3 → dọc tường trục 1* xuống hộp gen 1*/A → ống đứng TB1. Xi phông +4,05, chạy ngang trong trần T1 z +3,30.')
add('pipe', 'ong_thoat_xi', 'T2', pipe_from(pn, (269.8, 527.4), Z_T2_FL, Z_T1_CEIL,
    [(269.8, 546.0), (261.8, 547.4), SH['TP1']]), 90, 'D90', pn,
    'Bồn cầu WC3 → hộp gen 1*/A → ống đứng TP1. Đầu xả sàn +3,60, chạy ngang trong trần T1 z +3,30.')
add('pipe', 'ong_thoat_rua', 'T2', pipe_from(pn, (269.22, 548.78), Z_T2_FL, Z_T1_CEIL,
    [(259.8, 547.8), SH['TB1']]), 60, '', pn,
    'Phễu thu (ô vuông có chấm) WC3 → hộp gen → ống đứng TB1. Không ghi cỡ ống, nét đứt = TB → giả định D60. z +3,60 → +3,30.',
    uncertain=True)
add('point', 'phieu_thu_san', 'T2', [xyz(pn, 269.22, 548.78, Z_T2_FL)], None, '', pn,
    'WC3: ô vuông nhỏ có chấm cạnh bồn cầu – điểm đầu ống nối vào hộp gen → đọc là phễu thu sàn.')
add('point', 'phieu_thu_san', 'T2', [xyz(pn, 294.33, 536.96, Z_T2_FL)], None, '', pn,
    'WC3: ô vuông lưới (phễu thu sàn) của mặt bằng kiến trúc; KHÔNG có ống vẽ nối vào trên p65.', uncertain=True)
for (x, y, where) in [(494.70, 253.70, 'ban công trục 2–3 gần góc 2/C'),
                      (709.98, 377.66, 'dải ban công/sân thượng phía bắc trục B, cạnh trục 4'),
                      (709.98, 407.42, 'sân thượng sát cột 4/B (phía tây trục 4)'),
                      (740.04, 407.48, 'sân thượng sát cột 4/B (phía đông trục 4)'),
                      (709.98, 542.36, 'sân thượng gần góc 4/A')]:
    add('point', 'cau_thu_mai', 'T2', [xyz(pn, x, y, Z_T2_FL)], None, '', pn,
        f'Ký hiệu ô vuông có X và vòng tròn (cầu chắn rác/phễu thu nước mưa) – {where}. Không có chữ, không vẽ ống nối; '
        'mũi tên dốc trên sân thượng hướng về các điểm này / ống TM trục 4. z = sàn sân thượng +3,60.')

# ================================================================ rain-water downpipes (TM - D60PVC)
def mean_xy(lst):
    a = np.array([P(pn_, x, y) for pn_, x, y in lst]); m = a.mean(0)
    spread = float(np.max(np.linalg.norm(a - m, axis=1)))
    return [round(float(m[0]), 3), round(float(m[1]), 3)], spread

for name, lst, ztop, fl, page in [
        ('2/C', [(64, 468.84, 247.04), (65, 468.84, 247.04), (66, 468.84, 218.12)], Z_ROOF, 'MAI', 66),
        ('2/A', [(64, 468.84, 550.46), (65, 468.84, 549.32), (66, 468.84, 520.34)], Z_ROOF, 'MAI', 66),
        ('4/B', [(64, 716.16, 407.96), (65, 716.16, 407.96)], Z_T2_FL, 'T2', 65),
        ('4/A', [(64, 723.48, 551.00), (65, 723.48, 551.00)], Z_T2_FL, 'T2', 65)]:
    (x, y), sp = mean_xy(lst)
    pages = '/'.join(f'p{p}' for p, _, _ in lst)
    src = 'mái BTCT (sê nô dọc trục 2 dốc về 2 đầu C và A)' if ztop == Z_ROOF else 'sân thượng tầng 2'
    add('riser', 'ong_thoat_mua', fl, [[x, y, Z_T1_UNDER], [x, y, ztop]], 60, 'TM - D60PVC', page,
        f'Ống thoát mưa tại cột {name}, thu nước {src}; vẽ trên {pages} (lệch giữa các tờ ≤{sp:.3f} m, lấy trung bình). '
        f'Đỉnh {ztop:+.2f}, chân −0,35 giả định: điểm xả cuối ở tầng 1 KHÔNG thể hiện trên bản vẽ.',
        draw_on=[p for p, _, _ in lst])

# ================================================================ stacks in the shaft 1*/A
def shaft(tag, typ, d, z0, z1, fl, extra, unc):
    x, y = P(64, *SH[tag])
    add('riser', typ, fl, [[x, y, z0], [x, y, z1]], d, f'{tag}-D{d}PVC' if tag != 'TM' else 'TM-D60PVC', 64,
        extra + ' ' + SH_NOTE, uncertain=unc, draw_on=[64, 65])
shaft('TP1', 'ong_thoat_xi', 90, Z_T1_UNDER, Z_T1_CEIL, 'T2',
      'Ống đứng thoát phân D90: nhận bồn cầu WC3 (trong trần T1 +3,30) → xuống −0,35 → hầm tự hoại.', True)
shaft('TB1', 'ong_thoat_rua', 60, Z_T1_UNDER, Z_T1_CEIL, 'T2',
      'Ống đứng thoát bẩn D60: nhận lavabo + phễu thu WC3 (+3,30) → xuống −0,35 → hố ga.', True)
shaft('TH', 'ong_thong_hoi', 42, Z_T1_UNDER, Z_ROOF, 'T2',
      'Ống thông hơi D42: chỉ có trong bảng ký hiệu hộp gen T1 và T2; điểm đầu/cuối (nối ống đứng, thoát lên mái) KHÔNG vẽ – '
      'vẽ suốt từ −0,35 tới mặt mái +7,25 (p66 không thể hiện đầu thông hơi).', True)
shaft('TM', 'ong_thoat_mua', 60, Z_T1_UNDER, Z_ROOF, 'MAI',
      'Ống thoát mưa D60 trong hộp gen: chỉ có trong bảng ký hiệu; p66 KHÔNG có điểm thu mái ở góc 1*/A và p64 không vẽ điểm xả – '
      'vẽ giả định −0,35 → +7,25.', True)

# ---------------------------------------------------------------- shaft outlines (added by the verify pass 24/11)
# p64: rectangle with X, 0.24 pt, x 0.199–0.900, y −9.901…−9.700 (inner faces; = scene wall T1-E19 "Hộp gen trục ống WC1/WC3");
# p65: square with X x 0.200–0.400, y −9.901…−9.700, plus an L line at x 0.50 / y −9.60 (100 mm shaft wall).
add('box', 'hop_gen', 'T1', [[0.199, -9.901, Z_T1_FL], [0.9, -9.7, Z_T2_FL]], None, 'HỘP GEN T1 (C1, TH, TP1, TB1, CB, TM)', 64,
    'Hộp gen góc 1*/A trên p64: hình chữ nhật có dấu X (lòng 0,70×0,20), đầu đường dẫn tới bảng C1-D34PVC, TH-D42PVC, TP1-D90PVC, '
    'TB1-D60PVC, CB-D27PVC, TM-D60PVC; 4 chấm đặc trong hộp. Dùng chung với hệ cấp (C1, CB). Khớp tường T1-E19 trong scene.json '
    '(x 0,15–0,90, y −9,80…−9,70). Cao độ: sàn T1 ±0,00 → sàn T2 +3,60.', draw_on=[64])
add('box', 'hop_gen', 'T2', [[0.2, -9.901, Z_T2_FL], [0.4, -9.7, 7.20]], None, 'HỘP GEN T2 (C1, TH, TP1, TB1, CB, TM)', 65,
    'Hộp gen góc 1*/A trên p65 (WC3): ô vuông có dấu X lòng 0,20×0,20, tường gen 100 vẽ tới x 0,50 / y −9,60; cùng bảng ký hiệu và '
    '4 chấm như p64. Cao độ: sàn T2 +3,60 → sàn mái/T3 +7,20.', draw_on=[65])

# ================================================================ legend / notes
legend = [
    dict(symbol='TP1  ─ · ─ · ─ (nét gạch-chấm, dấu x)', meaning_vi='ỐNG THOÁT PHÂN D90', type='ong_thoat_xi'),
    dict(symbol='TB  - - - - (nét đứt ngắn)', meaning_vi='ỐNG THOÁT BẨN D60', type='ong_thoat_rua'),
    dict(symbol='CB  —  —  — (nét đứt dài)', meaning_vi='ỐNG BƠM NƯỚC LÊN BỒN (hệ cấp – không số hoá ở đây)', type='(cap)'),
    dict(symbol='C  —•—•— (nét liền có chấm)', meaning_vi='ỐNG CẤP NƯỚC LẠNH (hệ cấp – không số hoá ở đây)', type='(cap)'),
    dict(symbol='● chấm đặc nhỏ (Ø vẽ ≈0,06 m, đầu đường dẫn) + chú thích "TM - D60PVC"', meaning_vi='ỐNG THOÁT MƯA D60 PVC (ống đứng)', type='ong_thoat_mua'),
    dict(symbol='ô chữ nhật có dấu X ở góc 1*/A + bảng C1/TH/TP1/TB1/CB/TM', meaning_vi='HỘP GEN (trục ống đứng)', type='hop_gen'),
    dict(symbol='bảng "TH-D42PVC" ở hộp gen', meaning_vi='ỐNG THÔNG HƠI D42 PVC', type='ong_thong_hoi'),
    dict(symbol='nét đứt "D140" từ hố ga / ống ra từ hầm', meaning_vi='ỐNG THOÁT CHÍNH RA MƯƠNG THOÁT NƯỚC', type='ong_thoat_chinh'),
    dict(symbol='ô vuông lưới / ô vuông có chấm trong WC', meaning_vi='PHỄU THU SÀN (ký hiệu kiến trúc, không có trong bảng ghi chú)', type='phieu_thu_san'),
    dict(symbol='⊠ ô vuông có X + vòng tròn trên sân thượng/ban công', meaning_vi='CẦU CHẮN RÁC / PHỄU THU NƯỚC MƯA', type='cau_thu_mai'),
    dict(symbol='hình chữ nhật nét đứt đậm 3 ngăn', meaning_vi='HẦM TỰ HOẠI', type='ham_tu_hoai'),
    dict(symbol='hình vuông nét đứt đậm kép 900×900', meaning_vi='HỐ GA', type='ho_ga'),
    dict(symbol='2 nét đứt dài + chữ "MƯƠNG THOÁT NƯỚC"', meaning_vi='MƯƠNG THOÁT NƯỚC (nơi xả)', type='muong_thoat_nuoc'),
    dict(symbol='đầu mũi tên cuối ống tại mương', meaning_vi='ĐIỂM XẢ', type='diem_xa'),
]
notes = [
    'Tờ: p64 "MẶT BẰNG TẦNG 1 BỐ TRÍ THOÁT NƯỚC", p65 "MẶT BẰNG TẦNG 2 BỐ TRÍ THOÁT NƯỚC", p66 "MẶT BẰNG TẦNG MÁI BỐ TRÍ THOÁT NƯỚC", '
    'p67 "MẶT BẰNG TẦNG 1 ĐỊNH VỊ HẦM - BỂ NƯỚC", p68 chi tiết hầm tự hoại + hố ga.',
    'GHI CHÚ (p64–p68): Thi công theo kích thước đã được xác định ở BV, khi không hợp lý phải thông báo để kịp thay đổi.',
    'Bảng ký hiệu hộp gen góc 1*/A (p64, p65): C1-D34PVC, TH-D42PVC, TP1-D90PVC, TB1-D60PVC, CB-D27PVC, TM-D60PVC.',
    'Cỡ ống ghi trên bản vẽ: thoát bẩn (rửa, tắm, phễu, bếp, máy giặt) D60; thoát phân (bồn cầu) D90; ống ra mương từ hố ga D140; '
    'ống thoát mưa TM D60 PVC; thông hơi D42; ống vào/ra hầm tự hoại ø90 (vào dốc 2%, ra dốc 1%, đầu ra thấp hơn đầu vào 30 mm – p68).',
    'Sơ đồ: phân (WC1, WC2, WC3 qua TP1) → hầm tự hoại 3 ngăn → ống ø90 → mương thoát nước phía sau; nước bẩn (WC1, WC2, bếp, sấy/giặt, WC3 qua TB1) '
    '→ hố ga 900×900 → ống D140 → mương thoát nước phía sau (x≈−1,0; y −4,85 và −5,58). Bản vẽ KHÔNG thể hiện đấu nối ra cống phía đường.',
    'Nước mưa: mái BTCT (x 0…~7,3) dốc về sê nô dọc trục 2 → 2 ống TM D60 tại 2/C và 2/A; sân thượng tầng 2 dốc về phía trục 4 → phễu ⊠ + ống TM D60 tại 4/B, 4/A; '
    'ban công trục 2–3 dốc về phễu gần 2/C. Bản vẽ không thể hiện điểm xả chân ống TM ở tầng 1.',
    'Cao độ trên p64: sân sau −0.100, phòng khách ±0.000, hiên −0.150, sân vườn −0.600/−0.700/−0.750.',
    'p68 – HẦM TỰ HOẠI: xây gạch thẻ vữa XM M75; mạch no vữa dày không quá 12, trát trong vữa XM M150 dày 15 đánh màu XMNC, trát ngoài vữa XM M75 dày 15; '
    'đáy lót BT đá 4x6 vữa XM M150; đan BTCT M200, sỏi 10x20, thép CT3. Đan Đ1 1600×750 (14ø8 a150 + 6ø8 a150, 2 CK), Đ2 1600×750 có lỗ (2 CK), '
    'Đ3 240×240 dày 100 (ø8, 2 CK); giằng BTCT 200×100 2ø14, đai ø6 a150.',
    'p68 – HỐ GA KT 900X900, SL 01CK: xây gạch thẻ vữa XM M75 tường 100, lòng 700×700, cao 700; đáy BT đá 10x20 vữa XM M150 dày 100; đan BT hố ga 900×900 dày 100, 6ø8.',
    'Cao độ dùng khi bản vẽ không ghi: ống ngang T1 dưới sàn z −0,35 (bỏ qua độ dốc); ống ngang WC3 tầng 2 trong trần T1 z +3,30; mặt mái +7,25; '
    'sàn T1 ±0,00 / T2 +3,60; xi phông lavabo/chậu rửa +0,45 trên sàn; bồn cầu, phễu thu, bồn tắm, máy giặt xả tại mặt sàn; đỉnh hầm tự hoại & hố ga −0,10.',
    'Trường "fl" của ống đứng = tầng nguồn nước (MAI cho TM mái, T2 cho TM sân thượng và các ống đứng trong hộp gen phục vụ WC3).',
    'Không số hoá (thuộc hệ cấp nước): đường CB nét đứt dài chạy dưới cầu thang trên p64; bồn inox 1500L trên mái (p66, góc 1*/A); '
    'bể nước ngầm định vị trên p67: ngoài x 3,20…5,30, y −8,00…−9,80 (2100×1800, dim 400|2100|1500 tới trục 2, 1800; lòng x 3,40…5,10, '
    'y −8,20…−9,60).',
    'Tờ p65 ghi nhầm bóng trục bên trái là "1": đó là trục 1* (dim 1800 tới đường trục kế tiếp, chuỗi 8100|11900 = 20000, '
    'tường sau trùng đường này như p64) – hiệu chỉnh p65 dùng 1*.',
    'Ô vuông lưới 0,3 m (WC1, WC2, WC3) nằm ở khu tắm sen cạnh vòi trộn; cùng ký hiệu có trên mọi tờ nền T1/T2 (p56, p58, p61…) – '
    'đọc là phễu thu sàn của mặt bằng kiến trúc; chỉ ô ở WC1 nằm trên tuyến ống vẽ.',
]

# ---------------------------------------------------------------- write JSON
cal_out = {}
chk = {}
for pn in (64, 65, 66, 67):
    c = CAL[pn]
    t = dim_ticks(pn, c['M'], band_y=(560, 640), band_x=(160, 230))
    exp_x = [0, 0.2, 1.7, 1.8, 1.95, 3.2, 6.8, 11.0, 15.0, 20.0]
    exp_y = [0, -5.0, -5.2, -8.4, -10.0]
    dx = [min(abs(v - e) for e in exp_x) for k, v, _, _ in t if k == 'x']
    dy = [min(abs(v - e) for e in exp_y) for k, v, _, _ in t if k == 'y']
    dev = max(dx + dy) if (dx + dy) else None
    chk[pn] = (len(dx), len(dy), dev)
    cal_out[str(pn)] = dict(affine_px_or_pt_to_xy=np.round(c['M'], 8).tolist(), units='pt',
                            residual_m=round(c['residual_rms'], 4), refs=c['refs'],
                            check=f'grid-line fit rms {c["residual_rms"]:.4f} m (max {c["residual_max"]:.4f}); {len(dx)}+{len(dy)} '
                                  f'dimension-chain ticks (1800/5000/4200/4000/5000, 5000/5000{", hầm 200/1500/1250, 200/3200/1600" if pn == 67 else ""}) '
                                  f'land within {dev:.3f} m of their nominal values; '
                                  f'{"column 2/C outer face on grid C within 0.001 m; " if pn != 66 else "no columns drawn on the roof plan; "}'
                                  f'scale {c["scale_pt_per_m"]:.3f} pt/m')
cal_out['68'] = dict(affine_px_or_pt_to_xy=np.round(M68, 8).tolist(), units='pt', residual_m=0.0, refs=CAL[68]['refs'],
                     check='local transform valid only for the "M.B HẦM TỰ HOẠI" plan detail (62.4 pt/m = 1100 mm lòng); '
                           'sections / hố ga / đan details are dimension-only (no plan position).')

out = dict(system=SYS, source='HO SO THI CONG 20.5.2023.pdf', calibration=cal_out, legend=legend,
           items=[{k: v for k, v in it.items() if not k.startswith('_')} for it in items], notes=notes)
with open(f'{ROOT}/{SYS}.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- overlays
COL = dict(ong_thoat_xi=(220, 0, 220), ong_thoat_rua=(255, 80, 0), ong_thoat_chinh=(200, 0, 0),
           ong_thoat_mua=(0, 90, 255), ong_thong_hoi=(0, 170, 0), phieu_thu_san=(255, 0, 0),
           cau_thu_mai=(0, 120, 255), ham_tu_hoai=(0, 150, 150), ho_ga=(0, 150, 150),
           muong_thoat_nuoc=(90, 90, 255), diem_xa=(200, 0, 0), hop_gen=(120, 120, 120))
F = 220 / 72
try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 26)
    fontb = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', 40)
except Exception:
    font = fontb = ImageFont.load_default()

def to_px(pn, x, y):
    Mi = inverse(CAL[pn]['M'])
    u, v = apply(Mi, x, y)
    return u * F, v * F

def overlay(pn):
    im = Image.open(f'{ROOT}/pdf/p-{pn:02d}.png').convert('RGB')
    # fade the sheet so the overlay stands out
    im = Image.blend(im, Image.new('RGB', im.size, 'white'), 0.45)
    dr = ImageDraw.Draw(im)
    n = 0
    placed = []
    def label(x, y, txt, c):
        # simple collision avoidance so ids in the crowded shaft corner stay readable
        w, h = dr.textlength(txt, font=font), 28
        for _ in range(12):
            if not any(x < a + aw and a < x + w and y < b + h and b < y + h for a, b, aw in placed): break
            y += h
        placed.append((x, y, w)); dr.text((x, y), txt, fill=c, font=font)
    for it in items:
        show = pn in it['_draw'] or (pn == 67 and it['page'] == 64)   # p67 = same T1 base plan
        if not show: continue
        c = COL.get(it['type'], (255, 0, 0)); n += 1
        if it['kind'] == 'pipe':
            px = [to_px(pn, p[0], p[1]) for p in it['pts']]
            dr.line(px, fill=c, width=6)
            for q in (px[0], px[-1]): dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=c, width=3)
            m = px[len(px) // 2] if len(px) > 2 else ((px[0][0] + px[-1][0]) / 2, (px[0][1] + px[-1][1]) / 2)
            label(m[0] + 8, m[1] - 30, it['id'], c)
        elif it['kind'] in ('riser', 'point'):
            q = to_px(pn, *it['pts'][0][:2]); r = 16 if it['kind'] == 'riser' else 11
            dr.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=c, width=5)
            if it['kind'] == 'riser': dr.line([q[0] - r, q[1] + r, q[0] + r, q[1] - r], fill=c, width=3)
            label(q[0] + r + 2, q[1] - r - 22, it['id'], c)
        elif it['kind'] == 'box':
            (x0, y0, _), (x1, y1, _) = it['pts']
            a = to_px(pn, x0, y0); b = to_px(pn, x1, y1)
            dr.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], outline=c, width=6)
            label(max(a[0], b[0]) + 8, min(a[1], b[1]), it['id'], c)
            if it['type'] == 'ham_tu_hoai':
                # compartments per p68: walls at 0.2 / 0.2+0.65 / +0.1 / +0.65 / +0.1 / +1.3 / +0.2 from the B side
                ys = [-5.2, -5.4, -6.05, -6.15, -6.8, -6.9, -8.2, -8.4]
                for yy in ys[1:-1]:
                    p0 = to_px(pn, 0.4, yy); p1 = to_px(pn, 1.5, yy)
                    dr.line([p0, p1], fill=c, width=2)
                p0 = to_px(pn, 0.4, -5.4); p1 = to_px(pn, 1.5, -8.2)
                dr.rectangle([min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])], outline=c, width=2)
    # grid check marks
    if pn != 68:
        for gx in (0, 1.8, 6.8, 11.0, 15.0, 20.0):
            for gy in (0, -5, -10):
                q = to_px(pn, gx, gy)
                dr.line([q[0] - 14, q[1], q[0] + 14, q[1]], fill=(0, 200, 0), width=2)
                dr.line([q[0], q[1] - 14, q[0], q[1] + 14], fill=(0, 200, 0), width=2)
    hdr = (f'{SYS} p{pn}: {n} items drawn back through inverse affine (green + = scene grid points)' if pn != 68 else
           f'{SYS} p68: tank {n} item drawn through the local plan-detail transform (outline + p68 compartments)')
    dr.text((60, 40), hdr, fill=(200, 0, 0), font=fontb)
    y = 100
    for k, c in COL.items():
        dr.rectangle([60, y + 8, 100, y + 30], fill=c); dr.text((110, y), k, fill=c, font=font); y += 34
    im.save(f'{ROOT}/check/{SYS}_p{pn}.png')
    return n

drawn = {pn: overlay(pn) for pn in (64, 65, 66, 67, 68)}

if __name__ == '__main__':
    from collections import Counter
    print('items', len(items), Counter(it['type'] for it in items))
    print('drawn', drawn)
    for pn in (64, 65, 66, 67):
        print(pn, 'rms', round(CAL[pn]['residual_rms'], 4), 'ticks', chk[pn])
