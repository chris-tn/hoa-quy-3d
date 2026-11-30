#!/usr/bin/env python3
"""dx_cap_build.py - ĐỀ XUẤT CẤP NƯỚC (system "cap") cho mặt bằng MỚI T2 + T3 (24/11/2026).

Theo khái niệm của trưởng nhóm MEP (mep/new_concept.json / .md):
  bồn 1 500 L trên giá mái (đáy +11,50) -> cụm đồng hồ CDH 2 khoang trên mái
  (tự chảy: T1, A, B, VP / sau bơm tăng áp: D, E, G) -> 3 lỗ xuyên mái P1, P2, P3
  -> trần WC từng căn -> ống nhánh xuống từng thiết bị.  Bơm cũ (sân sau) -> CB -> K1 -> bồn.

Ghi: mep/new_cap.json  (items + calc + assumptions + open questions).
Chỉ đọc site/scene.json, mep/new_concept.json, mep/cap.json (2023).  Không sửa file nào khác.
Tọa độ: như scene (m); x 0 = trục 1* -> 20 trục 5; y 0 = trục C -> -10 trục A; z tuyệt đối.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
OUT = os.path.join(MEP, 'new_cap.json')
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
CAP23 = json.load(open(os.path.join(MEP, 'cap.json'), encoding='utf-8'))


def r3(v):
    return round(float(v), 3)


# ----------------------------------------------------------------- key levels
def roof_top(x):
    """mặt mái ALC (mặt trên tấm) – mái sau, dốc 5,9 % từ +10,95 (trục 1*) lên +11,35 (trục 2)."""
    x = max(-0.2, min(6.8, x))
    return 10.9498 + 0.05886 * x


def zr(x):
    """tâm ống chạy trên mặt mái (trên giá đỡ, bọc cách nhiệt + máng che)."""
    return r3(roof_top(x) + 0.10)


ZC2, ZH2 = 6.55, 6.60      # T2: tâm ống lạnh / nóng trong trần (trần thả WC +6,50; đáy dầm +6,85; đáy ống thoát T3 ≥ +6,64)
ZC3, ZH3 = 10.00, 10.06    # T3: trong trần WC (+9,80); đáy thép mái thấp nhất ≈ +10,59
ZVP3 = 10.16               # ống C-VP đi qua trần WC E / WC G (trên ống nóng G)
F2, F3 = 3.60, 7.20        # cao độ sàn hoàn thiện
H_WC, H_LAV, H_SEN, H_CHAU = 0.20, 0.55, 1.10, 0.55
HDR_Z = 11.30              # ống góp cụm đồng hồ
MTR_Z = 11.45              # đồng hồ

# ----------------------------------------------------------------- items
items, KEY = [], {}


def add(key, kind, typ, fl, flat, pts, d, label, conn=(), note='', unc=False, circuit=None):
    iid = f'dx-cap-{len(items) + 1}'
    it = {'id': iid, 'kind': kind, 'type': typ, 'fl': fl, 'flat': flat,
          'pts': [[r3(v) for v in p] for p in pts], 'd_mm': d, 'label': label,
          'connects_to': list(conn), 'circuit': circuit, 'note': note, 'uncertain': bool(unc)}
    items.append(it)
    if key:
        assert key not in KEY, key
        KEY[key] = iid
    return iid


def pipe(key, typ, fl, flat, pts, d, label, conn=(), note='', unc=False):
    return add(key, 'pipe', typ, fl, flat, pts, d, label, conn, note, unc)


def riser(key, typ, fl, flat, x, y, z0, z1, d, label, conn=(), note='', unc=False):
    return add(key, 'riser', typ, fl, flat, [[x, y, z0], [x, y, z1]], d, label, conn, note, unc)


def point(key, typ, fl, flat, p, label, conn=(), note='', unc=False, d=None, circuit=None):
    return add(key, 'point', typ, fl, flat, [p], d, label, conn, note, unc, circuit)


def box(key, typ, fl, flat, p0, p1, label, conn=(), note='', unc=False):
    return add(key, 'box', typ, fl, flat, [p0, p1], None, label, conn, note, unc)


def plen(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# =================================================================== MÁI (MAI)
FL_M = 'MAI'
box('tank', 'bon_nuoc', FL_M, 'Khu chung', [0.325, -8.075, 11.496], [1.475, -6.925, 13.18],
    'Bồn inox đứng 1 500 L (giữ, trên giá GB1–GB8)', ['scene:BON-1500L', 'cap-20'],
    'Đáy +11,50, miệng +13,18; phao điện bật bơm ở +12,20 (đề xuất; khái niệm +11,70), tắt ở ≈ +13,00. Cổ ra Ø50 (hoặc theo cổ bồn + côn), '
    'cổ vào trên nắp, cổ tràn Ø42 sát miệng, cổ xả cặn Ø27 ở đáy; ống thông hơi nắp có lưới chắn côn trùng. '
    'Không đặt trên phòng server (yêu cầu 08/09 – đạt).')
point('tank_in', 'van', FL_M, 'Khu chung', [0.62, -7.50, 13.25], 'Van khóa + rắc co đầu vào bồn (CB)', ['key:cb_roof'])
point('float_roof', 'phao_dien', FL_M, 'Khu chung', [1.15, -7.35, 13.18],
      'Phao điện bồn mái – bật/tắt bơm cấp', ['key:pump'],
      'Phao điện 2 mức: BẬT bơm ở +12,20 (khái niệm +11,70 – nâng 0,5 m để T2 tự chảy đủ 3 m ở đầu sen), TẮT ở +13,00; '
      'dây về tủ T1 (mạch bơm của chủ nhà theo khái niệm).',
      circuit='Tủ T1 – mạch bơm cấp (BOM-CAP)')
pipe('tank_out', 'ong_cap_chinh', FL_M, 'Khu chung',
     [[0.62, -7.00, 11.56], [0.62, -6.45, 11.56], [0.62, -6.45, HDR_Z]], 50,
     'Ống ra bồn PPR Ø50 PN10', ['key:tank', 'key:hdr_g'],
     'Đi trên dầm giá GB5 (đỉnh ≈ +11,39) rồi xuống ống góp; van tổng + Y lọc ngay cổ bồn.')
point('tank_valve', 'van', FL_M, 'Khu chung', [0.62, -6.82, 11.56], 'Van tổng ra bồn + Y lọc Ø50', ['key:tank_out'])
pipe('hdr_g', 'ong_gop', FL_M, 'Khu chung', [[0.30, -6.45, HDR_Z], [1.00, -6.45, HDR_Z]], 50,
     'Ống góp tự chảy Ø50 (T1 · B · A · VP)', ['key:tank_out'],
     'Khoang 1 của cụm CDH. Muốn tăng áp cho T2 sau này: chuyển rắc co đầu ống C-A/C-B/C-VP sang khoang 2 '
     '(không làm van nối 2 khoang – sẽ đẩy ngược về bồn).')
pipe('hdr_b', 'ong_gop', FL_M, 'Khu chung', [[1.15, -6.45, HDR_Z], [1.80, -6.45, HDR_Z]], 40,
     'Ống góp sau bơm tăng áp Ø40 (D · E · G)', ['key:bta_out', 'key:bypass'])
pipe('bta_in', 'ong_cap_chinh', FL_M, 'Khu chung',
     [[1.00, -6.45, HDR_Z], [1.00, -6.18, 11.35], [1.90, -6.18, 11.35], [1.95, -6.28, 11.25]], 40,
     'Ống hút bơm tăng áp PPR Ø40', ['key:hdr_g', 'key:bta'])
point('bta', 'bom_tang_ap', FL_M, 'Khu chung', [2.05, -6.30, 11.20],
      'Bơm tăng áp BTA-T3 0,25–0,37 kW (Q 2,4 m³/h, H ≥ 15 m)', ['key:bta_in', 'key:bta_out'],
      'Loại tự động (rơ le áp 1,5/2,2 bar + bình tích áp 8–19 L) hoặc biến tần êm; đế cao su chống rung trên khung '
      'bắt vào cột giá bồn; hộp che mưa nắng. Chỉ cấp D, E, G. Điện: TĐ-C (công tơ CHUNG) theo khái niệm.',
      circuit='TĐ-C – mạch bơm tăng áp (16A, RCBO 30 mA)')
point('bta_tank', 'binh_tich_ap', FL_M, 'Khu chung', [2.05, -6.12, 11.20], 'Bình tích áp 8–19 L + đồng hồ áp',
      ['key:bta'])
pipe('bta_out', 'ong_cap_chinh', FL_M, 'Khu chung',
     [[2.10, -6.36, 11.25], [2.10, -6.45, HDR_Z], [1.80, -6.45, HDR_Z]], 32,
     'Ống đẩy bơm tăng áp PPR Ø32 + van 1 chiều', ['key:bta', 'key:hdr_b'])
pipe('bypass', 'ong_cap_chinh', FL_M, 'Khu chung', [[1.00, -6.45, HDR_Z], [1.15, -6.45, HDR_Z]], 32,
     'Ống bypass tự chảy Ø32 + van 1 chiều', ['key:hdr_g', 'key:hdr_b'],
     'Mất điện / bơm hỏng: nước tự chảy từ khoang 1 sang khoang 2 (T3 yếu nhưng vẫn có nước).')
point('bypass_cv', 'van_mot_chieu', FL_M, 'Khu chung', [1.075, -6.45, HDR_Z], 'Van 1 chiều bypass Ø32', ['key:bypass'])
box('cdh', 'hop_dong_ho', FL_M, 'Khu chung', [0.25, -6.62, 11.08], [2.30, -6.05, 11.80],
    'Cụm đồng hồ nước CDH + bơm tăng áp (khung + mái che)', ['key:hdr_g', 'key:hdr_b'],
    'Khung thép mạ kẽm bắt vào cột giá bồn GB1–GB2 (không bắt xuyên tấm ALC); mái che tôn; lối đọc số từ thang leo mái cố định (Q6).')

# ---- đồng hồ con (7) + tuyến trên mặt mái
METERS = [  # key, flat label, x on header, size, dest note
    ('T1', 'Nhà chủ', 0.36, 'DN25', 'tùy chọn – chủ nhà có thể chỉ để ống nối (đo tổng = ĐH DAWACO)'),
    ('B', 'Căn B', 0.48, 'DN25', 'tự chảy – DN25 để giảm tổn thất (khái niệm ghi DN20)'),
    ('A', 'Căn A', 0.76, 'DN25', 'tự chảy – DN25 để giảm tổn thất (khái niệm ghi DN20)'),
    ('VP', 'Văn phòng', 0.90, 'DN25', 'tự chảy – DN25 để giảm tổn thất (khái niệm ghi DN20)'),
    ('D', 'Căn D', 1.30, 'DN20', 'sau bơm'),
    ('E', 'Căn E', 1.50, 'DN20', 'sau bơm'),
    ('G', 'Căn G', 1.70, 'DN20', 'sau bơm'),
]
for k, fl_name, x, sz, nt in METERS:
    point(f'dh_{k}', 'dong_ho_nuoc', FL_M, fl_name, [x, -6.45, MTR_Z],
          f'ĐH-{k} {sz} + van khóa 2 đầu + van 1 chiều',
          ['key:hdr_b' if k in ('D', 'E', 'G') else 'key:hdr_g', f'key:roof_{k}'],
          ('Đồng hồ cơ cấp B/C có kiểm định; tùy chọn loại phát xung đọc từ xa. ' + nt).strip(),
          unc=(k == 'T1'))

# riser positions (in P1 / P2 / P3 groups)
XY = {'CB': (0.20, -9.70), 'T1': (0.25, -9.84), 'B': (0.44, -9.64),
      'A': (0.318, -4.80), 'D': (0.42, -4.72),
      'VP': (6.14, -9.66), 'E': (6.22, -9.58), 'G': (6.30, -9.50)}


def roofrun(pts2d):
    return [[p[0], p[1], zr(p[0])] for p in pts2d]


ROOF = {
    'T1': [[0.36, -6.45, MTR_Z]] + roofrun([[0.32, -6.62], [0.32, -9.84], [0.25, -9.84]]),
    'B': [[0.48, -6.45, MTR_Z]] + roofrun([[0.44, -6.62], [0.44, -9.64]]),
    'A': [[0.76, -6.45, MTR_Z], [0.76, -6.36, MTR_Z]] + roofrun([[0.76, -6.36], [0.76, -6.10], [0.318, -6.10], [0.318, -4.80]]),
    'D': [[1.30, -6.45, MTR_Z], [1.30, -6.36, MTR_Z]] + roofrun([[1.30, -6.36], [1.30, -5.98], [0.42, -5.98], [0.42, -4.72]]),
    'VP': [[0.90, -6.45, MTR_Z]] + roofrun([[1.50, -6.62], [1.50, -9.66], [6.14, -9.66]]),
    'E': [[1.50, -6.45, MTR_Z]] + roofrun([[1.58, -6.62], [1.58, -9.58], [6.22, -9.58]]),
    'G': [[1.70, -6.45, MTR_Z]] + roofrun([[1.66, -6.62], [1.66, -9.50], [6.30, -9.50]]),
}
DIA = {'T1': 32, 'B': 32, 'A': 32, 'VP': 32, 'D': 25, 'E': 25, 'G': 25}   # chốt sau calc (xem calc.pipe_choice)
FLATN = {'T1': 'Nhà chủ', 'A': 'Căn A', 'B': 'Căn B', 'VP': 'Văn phòng', 'D': 'Căn D', 'E': 'Căn E', 'G': 'Căn G'}
PEN = {'T1': 'P1', 'B': 'P1', 'A': 'P2', 'D': 'P2', 'VP': 'P3', 'E': 'P3', 'G': 'P3'}
for k, pts in ROOF.items():
    pipe(f'roof_{k}', 'ong_cap_chinh', FL_M, FLATN[k], pts, DIA[k],
         f'C-{k} PPR Ø{DIA[k]} trên mái (bọc cách nhiệt + máng che UV) → {PEN[k]}',
         [f'key:dh_{k}', f'key:pen_{PEN[k]}'],
         'Kẹp vào thanh đan (DAN) qua mạch tấm, không bắt xuyên tấm ALC; gối đỡ ≤ 0,8 m; chừa giãn nở nhiệt; '
         'đi dưới dầm giá bồn GB5/GB6 (đáy ≈ +11,17) – không đặt mối nối dưới bồn.' if k in ('T1', 'B') else
         'Kẹp vào thanh đan (DAN) qua mạch tấm, không bắt xuyên tấm ALC; gối đỡ ≤ 0,8 m; chừa giãn nở nhiệt.')

# penetrations (concept P1, P2, P3) – carried pipes
point('pen_P1', 'lo_xuyen_mai', FL_M, 'Khu chung', [0.32, -9.72, r3(roof_top(0.32))],
      'Lỗ xuyên mái P1 (chụp chống thấm) – CB Ø32, C-T1 Ø32, C-B Ø32 (+ TH Ø90, gas B)',
      ['concept:P1', 'key:roof_T1', 'key:roof_B', 'key:cb_roof'],
      'Ống cấp: CB (0,20; −9,70), C-T1 (0,25; −9,84), C-B (0,44; −9,64); giữa DAN-10 (y −9,40) và DM-A1/DAN-11 (y −10,0).')
point('pen_P2', 'lo_xuyen_mai', FL_M, 'Khu chung', [0.25, -4.78, r3(roof_top(0.25))],
      'Lỗ xuyên mái P2 – C-A Ø32, C-D Ø25 (+ thông hơi K2, gas A)', ['concept:P2', 'key:roof_A', 'key:roof_D'],
      'Ống cấp: C-A (0,318; −4,80) xuống hộp S-AD; C-D (0,42; −4,72) chỉ xuống trần WC D. Nhóm ống lệch 0,07–0,17 m về x+ so với tâm P2 khái niệm.')
point('pen_P3', 'lo_xuyen_mai', FL_M, 'Khu chung', [6.22, -9.58, r3(roof_top(6.22))],
      'Lỗ xuyên mái P3 – C-VP Ø32, C-E Ø25, C-G Ø25 (+ thông hơi K3)', ['concept:P3', 'key:roof_VP', 'key:roof_E', 'key:roof_G'],
      'Ống cấp: C-VP (6,14; −9,66), C-E (6,22; −9,58), C-G (6,30; −9,50); cách DAN-10 (y −9,45) ≥ 0,04, cách DN-2b (x 6,75) 0,45.')

# CB on roof + overflow / drain
pipe('cb_roof', 'ong_bom_len_bon', FL_M, 'Khu chung',
     [[0.20, -9.70, zr(0.20)], [0.20, -7.50, zr(0.20)], [0.20, -7.50, 13.32], [0.62, -7.50, 13.32], [0.62, -7.50, 13.20]], 32,
     'Ống bơm lên bồn CB PPR Ø32 PN16 → miệng bồn', ['key:cb_t3', 'key:tank_in'],
     'Đi dưới dầm giá GB6 (đáy ≈ +11,16), lên sát thành bồn phía trục 1* (cách thành 0,11).')
pipe('overflow', 'ong_tran', FL_M, 'Khu chung',
     [[0.70, -8.06, 13.00], [0.70, -8.45, 13.00], [0.70, -8.45, 11.20], [-0.30, -8.45, 11.20]], 42,
     'Ống tràn bồn uPVC Ø42 → máng sau MANG-SAU', ['key:tank', 'concept:MANG-SAU', 'concept:DP-SAU-2'],
     'Xuống ngoài giá bồn (phía y −8,45, ngoài dầm GB6) rồi đi ngang ở +11,20 VƯỢT TRÊN 3 ống CB / C-T1 / C-B (đỉnh ≈ +11,10); '
     'xả hở (khe khí ≥ 0,10) vào máng sau → DP-SAU-2 → mương sau; đầu ống có lưới chắn côn trùng.')
pipe('drain', 'ong_xa_can', FL_M, 'Khu chung',
     [[0.70, -8.03, 11.52], [0.70, -8.45, 11.52]], 27,
     'Ống xả cặn đáy bồn PPR Ø27 + van → nhập ống tràn', ['key:tank', 'key:overflow'])
point('drain_v', 'van', FL_M, 'Khu chung', [0.70, -8.12, 11.52], 'Van xả cặn Ø27 (đóng thường xuyên)', ['key:drain'])
point('roof_tap', 'voi', FL_M, 'Nhà chủ', [0.30, -6.25, 11.30], 'Vòi rửa mái / pin mặt trời (tùy chọn)',
      ['key:hdr_g'], 'Lấy sau ĐH-T1 (nếu lắp) – nước chung do chủ nhà trả.', unc=True)

# =================================================================== RISERS through T3 (+ slab holes) and T1/T2 ties
# CB: giữ CB-D27 cũ tới +7,20; nối PPR Ø32 trong hộp K1 tầng 3
pipe('cb_t3', 'ong_bom_len_bon', 'T3', 'Khu chung',
     [[0.30, -9.725, 7.25], [0.20, -9.70, 7.25], [0.20, -9.70, zr(0.20)]], 32,
     'Ống bơm lên bồn CB PPR Ø32 PN16 (trong hộp K1, góc PN E)', ['cap-17', 'key:cb_roof'],
     'Nối đầu ống CB-D27 cũ (cap-17) tại +7,25 ngay trên lỗ sàn cũ (0,30; −9,725); thử áp 1,5 × P làm việc (≥ 6 bar) đoạn cũ, '
     'không đạt thì thay cả đoạn T1–T2 bằng PPR Ø32 trong hộp K1 (đằng nào hộp K1 T1/T2 cũng mở rộng).', unc=True)
riser('ct1_t3', 'ong_cap_chinh', 'T3', 'Nhà chủ', 0.25, -9.84, 7.20, zr(0.25), 32,
      'Ống đứng C-T1 PPR Ø32 (trong hộp K1) – cấp nhà chủ', ['key:roof_T1', 'cap-25'],
      'Nối đỉnh ống C1-D34 cũ tại +7,20 (vị trí số hóa 2023 (0,25; −9,86) nằm sát/ trên dầm DM1/A → dò thực tế, dùng lại lỗ sàn cũ). '
      'Giữ C1-D34 cũ từ +7,20 xuống T1 (khái niệm) nếu thử áp đạt; cắt + bịt 2 tê cũ +3,90 sang WC3 cũ.', unc=True)
riser('rB_t3', 'ong_cap_chinh', 'T3', 'Căn B', 0.44, -9.64, 7.10, zr(0.44), 32,
      'Ống đứng C-B PPR Ø32 (trong hộp K1, góc PN E)', ['key:roof_B', 'key:rB_t2'],
      'Lõi khoan mới Ø40 sàn mái cũ tại (0,44; −9,64): cách dầm D5/1* 0,22, DM1/A 0,14.')
riser('rB_t2', 'ong_cap_chinh', 'T2', 'Căn B', 0.44, -9.64, ZC2, 7.10, 32,
      'Ống C-B xuống trần WC B (hộp K1 tầng 2)', ['key:rB_t3', 'key:B_trunk'])
point('holeB', 'lo_xuyen_san', 'T3', 'Căn B', [0.44, -9.64, 7.15], 'Lõi khoan Ø40 sàn mái cũ – C-B',
      ['key:rB_t3'], 'Scan thép trước khi khoan; cổ ống chống thấm + vữa không co ngót.', d=40)
riser('rA_t3', 'ong_cap_chinh', 'T3', 'Căn A', 0.318, -4.80, 7.10, zr(0.318), 32,
      'Ống đứng C-A PPR Ø32 trong hộp S-AD (WC D)', ['key:roof_A', 'key:rA_t2'],
      'Lõi khoan mới Ø40 sàn mái cũ tại (0,318; −4,80): mép lỗ cách dầm D5/1* 0,098 ≈ 0,10, DM1/B 0,18. '
      'Ống sát mặt trong hộp S-AD (x 0,33) – nếu chật, nới S-AD thêm 0,05 về phía y −4,65.', unc=True)
riser('rA_t2', 'ong_cap_chinh', 'T2', 'Căn A', 0.318, -4.80, ZC2, 7.10, 32,
      'Ống C-A xuống trần WC A', ['key:rA_t3', 'key:A_trunk'])
point('holeA', 'lo_xuyen_san', 'T3', 'Căn A', [0.318, -4.80, 7.15], 'Lõi khoan Ø40 sàn mái cũ – C-A',
      ['key:rA_t3'], 'KS kết cấu duyệt (sát 0,10 với dầm D5/1*).', unc=True, d=40)
riser('rD_t3', 'ong_cap_chinh', 'T3', 'Căn D', 0.42, -4.72, ZC3, zr(0.42), 25,
      'Ống C-D PPR Ø25 từ P2 xuống trần WC D', ['key:roof_D', 'key:D_trunk'])
riser('rVP_t3a', 'ong_cap_chinh', 'T3', 'Văn phòng', 6.14, -9.66, ZVP3, zr(6.14), 32,
      'Ống C-VP PPR Ø32 từ P3 xuống trần WC E', ['key:roof_VP', 'key:VP_t3'])
pipe('VP_t3', 'ong_cap_chinh', 'T3', 'Văn phòng',
     [[6.14, -9.66, ZVP3], [6.14, -9.80, ZVP3], [7.63, -9.80, ZVP3], [7.63, -9.66, ZVP3]], 32,
     'C-VP Ø32 trong trần WC E → xuyên T3-W14 → trần WC G → hộp K3', ['key:rVP_t3a', 'key:rVP_t3b'],
     'Đi sát tường trục A (y −9,80) để tránh ống thông hơi K3 (7,50; −9,64); xuyên vách ALC T3-W14 bằng ống lồng. '
     'Ống của VP đi qua trần 2 căn E, G (khái niệm) – van tổng VP đặt ở trần WC VP.')
riser('rVP_t3b', 'ong_cap_chinh', 'T3', 'Văn phòng', 7.63, -9.66, 7.00, ZVP3, 32,
      'Ống đứng C-VP Ø32 trong hộp K3 (WC G)', ['key:VP_t3', 'key:rVP_t2'],
      'Lõi khoan Ø40 đáy sê nô cũ tại (7,63; −9,66) – đã có trong danh sách lõi của khái niệm.')
riser('rVP_t2', 'ong_cap_chinh', 'T2', 'Văn phòng', 7.63, -9.66, ZC2, 7.00, 32,
      'Ống C-VP xuống trần WC VP', ['key:rVP_t3b', 'key:VP_trunk'])
point('holeVP', 'lo_xuyen_san', 'T3', 'Văn phòng', [7.63, -9.66, 7.0], 'Lõi khoan Ø40 đáy sê nô – C-VP',
      ['key:rVP_t3b', 'concept:core "cấp VP xuống"'], d=40)
riser('rE_t3', 'ong_cap_chinh', 'T3', 'Căn E', 6.22, -9.58, ZC3, zr(6.22), 25,
      'Ống C-E PPR Ø25 từ P3 xuống trần WC E', ['key:roof_E', 'key:E_trunk'])
riser('rG_t3', 'ong_cap_chinh', 'T3', 'Căn G', 6.30, -9.50, ZC3, zr(6.30), 25,
      'Ống C-G PPR Ø25 từ P3 xuống trần WC E', ['key:roof_G', 'key:G_in'])


# =================================================================== fixtures helper
def fixture(key, typ, fl, flat, p, label, scene_refs, note='', unc=False):
    return point(key, typ, fl, flat, p, label, ['scene:' + r for r in scene_refs], note, unc)


def valve(key, fl, flat, p, label, conn=(), note=''):
    return point(key, 'van_khoa_tong', fl, flat, p, label, conn, note)


# =================================================================== T2 – CĂN A  (WC A + bếp A)
fl, fa = 'T2', 'Căn A'
valve('A_v', fl, fa, [0.318, -4.80, 6.75], 'Van khóa tổng căn A Ø32 (trần WC A, nắp thăm)', ['key:rA_t2'])
pipe('A_trunk', 'ong_cap_nhanh', fl, fa, [[0.318, -4.80, ZC2], [0.318, -4.86, ZC2], [6.655, -4.86, ZC2]], 25,
     'Ống lạnh chính căn A PPR Ø25 (trần WC A → dải trần bếp A)', ['key:rA_t2'],
     'Trong trần thả +6,50 WC A và dải trần bếp A (y −4,97…−4,55) của khái niệm; dưới ống xám T3D-RUA (đáy ≥ +6,64); '
     'qua vách ALC T2-W08 trên đầu cửa WC (+5,80).')
pipe('A_wc', 'ong_cap_nhanh', fl, fa, [[0.318, -4.80, ZC2], [0.13, -4.80, ZC2], [0.13, -4.80, F2 + H_WC]], 20,
     'Nhánh bồn cầu A Ø20', ['key:A_trunk', 'key:A_fx_wc'],
     'Âm tường gạch trục 1*, cách ô thoáng OT-A-WC (y −4,70) 0,10.')
pipe('A_nl_c', 'ong_cap_nhanh', fl, fa, [[0.52, -4.86, ZC2], [0.52, -4.995, ZC2], [0.52, -4.995, 5.36]], 20,
     'Nhánh lạnh vào bình NL A Ø20', ['key:A_trunk', 'key:A_fx_nl'], 'Rãnh đứng vách ALC T2-W05a (≤ 30 mm).')
pipe('A_sen_c', 'ong_cap_nhanh', fl, fa, [[1.20, -4.86, ZC2], [1.20, -3.875, ZC2], [1.20, -3.875, F2 + H_SEN]], 20,
     'Nhánh lạnh sen A Ø20', ['key:A_trunk', 'key:A_fx_sen'])
pipe('A_lav_c', 'ong_cap_nhanh', fl, fa, [[2.00, -4.86, ZC2], [2.00, -3.875, ZC2], [2.00, -3.875, F2 + H_LAV]], 20,
     'Nhánh lạnh lavabo A Ø20', ['key:A_trunk', 'key:A_fx_lav'])
pipe('A_bep', 'ong_cap_nhanh', fl, fa,
     [[6.655, -4.86, ZC2], [6.655, -4.86, 3.85], [6.655, -4.06, 3.85], [6.655, -4.06, F2 + H_CHAU]], 20,
     'Nhánh lạnh chậu bếp A Ø20 (chỉ nước lạnh)', ['key:A_trunk', 'key:A_fx_chau'],
     'Đi nổi sát vách ALC T2-W10 sau tủ lạnh, dưới gầm tủ bếp – không đục vách.')
pipe('A_nl_h', 'ong_cap_nong', fl, fa, [[0.72, -4.995, 5.36], [0.72, -4.995, ZH2], [0.72, -4.93, ZH2], [2.15, -4.93, ZH2]], 25,
     'Ống nóng căn A PPR Ø25 PN20 (từ bình NL)', ['key:A_fx_nl'], 'Bọc cách nhiệt 9 mm.')
pipe('A_sen_h', 'ong_cap_nong', fl, fa, [[1.30, -4.93, ZH2], [1.30, -3.875, ZH2], [1.30, -3.875, F2 + H_SEN]], 20,
     'Nhánh nóng sen A Ø20 PN20', ['key:A_nl_h', 'key:A_fx_sen'])
pipe('A_lav_h', 'ong_cap_nong', fl, fa, [[2.15, -4.93, ZH2], [2.15, -3.875, ZH2], [2.15, -3.875, F2 + H_LAV]], 20,
     'Nhánh nóng lavabo A Ø20 PN20', ['key:A_nl_h', 'key:A_fx_lav'])
fixture('A_fx_wc', 'bon_cau', fl, fa, [0.16, -4.78, F2 + H_WC], 'Bồn cầu A + vòi xịt (van góc T)', ['A-bon-cau'])
fixture('A_fx_nl', 'may_nuoc_nong', fl, fa, [0.62, -4.80, 5.40], 'Bình nóng lạnh A 20–30 L (vào lạnh / ra nóng)',
        ['A-binh-nong'], 'Van an toàn 1 chiều + van khóa ở đầu vào lạnh.')
fixture('A_fx_sen', 'sen_tam', fl, fa, [1.25, -3.90, F2 + H_SEN], 'Sen tắm A (vòi trộn nóng lạnh)', ['A-sen', 'A-vung-tam'])
fixture('A_fx_lav', 'lavabo', fl, fa, [2.075, -3.90, F2 + H_LAV], 'Lavabo A (nóng + lạnh)', ['A-lavabo'])
fixture('A_fx_chau', 'chau_rua_bep', fl, fa, [6.655, -4.06, F2 + H_CHAU], 'Chậu rửa bếp A (lạnh)', ['A-chau'])
point('A_mg_cho', 'van_cho', fl, fa, [2.60, -4.86, ZC2], 'Tê chờ Ø20 + van – máy giặt căn A (chưa có chỗ đặt)',
      ['key:A_trunk'], 'Mô hình căn A chưa có máy giặt (khái niệm: “chưa có máy giặt”) → Q-C5.', unc=True, d=20)

# =================================================================== T2 – CĂN B  (WC B + bếp B)
fa = 'Căn B'
valve('B_v', fl, fa, [0.44, -9.48, ZC2], 'Van khóa tổng căn B Ø32 (trần WC B, nắp thăm)', ['key:rB_t2'])
pipe('B_trunk', 'ong_cap_nhanh', fl, fa,
     [[0.44, -9.64, ZC2], [0.44, -9.48, ZC2], [1.60, -9.48, ZC2], [1.60, -9.70, ZC2], [4.55, -9.70, ZC2]], 25,
     'Ống lạnh chính căn B PPR Ø25 (trần WC B → bếp B)', ['key:rB_t2'],
     'Qua tường gạch T2-W15 tại y −9,70 (cách cột 1/A 0,085); trong bếp B đi trong dải trần thả +6,50 trên tủ bếp '
     '(nối dài dải trần bếp B của khái niệm từ x 3,60 về x 1,90).')
pipe('B_nl_c', 'ong_cap_nhanh', fl, fa, [[0.44, -9.42, ZC2], [0.13, -9.42, ZC2], [0.13, -9.42, 5.36]], 20,
     'Nhánh lạnh vào bình NL B Ø20', ['key:B_trunk', 'key:B_fx_nl'])
pipe('B_lav_c', 'ong_cap_nhanh', fl, fa,
     [[0.44, -9.48, ZC2], [0.44, -8.78, ZC2], [0.13, -8.78, ZC2], [0.13, -8.78, 4.40], [0.13, -8.30, 4.40], [0.13, -8.30, F2 + H_LAV]], 20,
     'Nhánh lạnh lavabo B Ø20', ['key:B_trunk', 'key:B_fx_lav'],
     'Xuống ở y −8,78 (ngoài ô thoáng OT-B-WC y −8,65…−8,05, đáy +5,55) rồi đi ngang âm tường dưới ô thoáng.')
pipe('B_sen_c', 'ong_cap_nhanh', fl, fa, [[0.75, -9.48, ZC2], [0.75, -9.865, ZC2], [0.75, -9.865, F2 + H_SEN]], 20,
     'Nhánh lạnh sen B Ø20', ['key:B_trunk', 'key:B_fx_sen'])
pipe('B_wc', 'ong_cap_nhanh', fl, fa, [[1.12, -9.48, ZC2], [1.12, -9.865, ZC2], [1.12, -9.865, F2 + H_WC]], 20,
     'Nhánh bồn cầu B Ø20', ['key:B_trunk', 'key:B_fx_wc'], 'Giữa vách kính tắm (x 1,00) và bồn cầu (x 1,22); tránh cột 1/A.')
pipe('B_chau_c', 'ong_cap_nhanh', fl, fa, [[2.85, -9.70, ZC2], [2.85, -9.865, ZC2], [2.85, -9.865, F2 + H_CHAU]], 20,
     'Nhánh lạnh chậu bếp B Ø20', ['key:B_trunk', 'key:B_fx_chau'])
pipe('B_mg', 'ong_cap_nhanh', fl, fa, [[4.55, -9.70, ZC2], [4.55, -9.865, ZC2], [4.55, -9.865, 4.50]], 20,
     'Nhánh vòi máy giặt B Ø20', ['key:B_trunk', 'key:B_fx_mg'], 'Vòi ở đầu quầy (x 4,55), cao +0,90 so sàn.')
pipe('B_nl_h', 'ong_cap_nong', fl, fa,
     [[0.13, -9.18, 5.36], [0.13, -9.18, ZH2], [1.60, -9.18, ZH2], [1.60, -9.62, ZH2], [2.95, -9.62, ZH2]], 25,
     'Ống nóng căn B PPR Ø25 PN20 (bình NL → sen, lavabo, chậu bếp)', ['key:B_fx_nl'], 'Bọc cách nhiệt 9 mm.')
pipe('B_sen_h', 'ong_cap_nong', fl, fa, [[0.85, -9.18, ZH2], [0.85, -9.865, ZH2], [0.85, -9.865, F2 + H_SEN]], 20,
     'Nhánh nóng sen B Ø20 PN20', ['key:B_nl_h', 'key:B_fx_sen'])
pipe('B_lav_h', 'ong_cap_nong', fl, fa,
     [[0.22, -9.18, ZH2], [0.22, -8.85, ZH2], [0.13, -8.85, ZH2], [0.13, -8.85, 4.30], [0.13, -8.50, 4.30], [0.13, -8.50, F2 + H_LAV]], 20,
     'Nhánh nóng lavabo B Ø20 PN20', ['key:B_nl_h', 'key:B_fx_lav'])
pipe('B_chau_h', 'ong_cap_nong', fl, fa, [[2.95, -9.62, ZH2], [2.95, -9.865, ZH2], [2.95, -9.865, F2 + H_CHAU]], 20,
     'Nhánh nóng chậu bếp B Ø20 PN20', ['key:B_nl_h', 'key:B_fx_chau'])
fixture('B_fx_nl', 'may_nuoc_nong', fl, fa, [0.295, -9.30, 5.40], 'Bình nóng lạnh B 20–30 L (dời +0,10 về y −9,53…−9,07)',
        ['B-binh-nong'], 'Mô hình (y −9,63…−9,17) chạm hộp K1 tầng 2 (y ≥ −9,55) → dời 0,10 (Q3 của khái niệm).', unc=True)
fixture('B_fx_sen', 'sen_tam', fl, fa, [0.80, -9.84, F2 + H_SEN], 'Sen tắm B – vòi trộn dời sang tường trục A (x 0,80)',
        ['B-sen', 'B-vung-tam'],
        'Bát sen mô hình (x 0,28–0,68 × y −9,83…−9,67) nằm trong hộp K1 mở rộng (0,15–0,60 × −9,85…−9,55) → dời vòi + bát sen '
        'sang đoạn tường trục A giữa hộp K1 và vách kính (x 0,60–1,00).', unc=True)
fixture('B_fx_wc', 'bon_cau', fl, fa, [1.12, -9.84, F2 + H_WC], 'Bồn cầu B + vòi xịt', ['B-bon-cau'])
fixture('B_fx_lav', 'lavabo', fl, fa, [0.16, -8.40, F2 + H_LAV], 'Lavabo B (nóng + lạnh)', ['B-lavabo'])
fixture('B_fx_chau', 'chau_rua_bep', fl, fa, [2.90, -9.84, F2 + H_CHAU], 'Chậu rửa bếp B (nóng + lạnh)', ['B-chau'])
fixture('B_fx_mg', 'may_giat', fl, fa, [4.55, -9.84, 4.50], 'Vòi máy giặt B (lạnh)', ['B-may-giat'])

# =================================================================== T2 – VĂN PHÒNG (WC VP)
fa = 'Văn phòng'
valve('VP_v', fl, fa, [7.63, -9.66, 6.75], 'Van khóa tổng VP Ø32 (trần WC VP, nắp thăm)', ['key:rVP_t2'])
pipe('VP_trunk', 'ong_cap_nhanh', fl, fa,
     [[7.63, -9.66, ZC2], [7.63, -9.45, ZC2], [6.88, -9.45, ZC2], [6.88, -7.72, ZC2]], 25,
     'Ống lạnh chính WC VP PPR Ø25', ['key:rVP_t2'],
     'Trong trần thả +6,50 WC VP, dưới các ống thoát T3G-* (đáy ≥ +6,66); đi sát ngoài hộp K3 (y −9,48).')
pipe('VP_nl_c', 'ong_cap_nhanh', fl, fa, [[7.63, -9.66, ZC2], [7.63, -9.865, ZC2], [7.63, -9.865, 5.36]], 20,
     'Nhánh lạnh vào bình NL VP Ø20', ['key:VP_trunk', 'key:VP_fx_nl'])
pipe('VP_sen_c', 'ong_cap_nhanh', fl, fa, [[7.63, -9.45, ZC2], [7.63, -9.30, ZC2], [8.045, -9.30, ZC2], [8.045, -9.30, F2 + H_SEN]], 20,
     'Nhánh lạnh sen VP Ø20', ['key:VP_trunk', 'key:VP_fx_sen'], 'Rãnh đứng vách ALC T2-W16b.')
pipe('VP_wc', 'ong_cap_nhanh', fl, fa, [[6.88, -8.92, ZC2], [6.785, -8.92, ZC2], [6.785, -8.92, F2 + H_WC]], 20,
     'Nhánh bồn cầu VP Ø20', ['key:VP_trunk', 'key:VP_fx_wc'])
pipe('VP_lav_c', 'ong_cap_nhanh', fl, fa, [[6.88, -7.72, ZC2], [6.785, -7.72, ZC2], [6.785, -7.72, F2 + H_LAV]], 20,
     'Nhánh lạnh lavabo VP Ø20', ['key:VP_trunk', 'key:VP_fx_lav'])
pipe('VP_nl_h', 'ong_cap_nong', fl, fa,
     [[7.88, -9.865, 5.36], [7.88, -9.865, ZH2], [7.88, -9.40, ZH2], [6.95, -9.40, ZH2], [6.95, -7.88, ZH2]], 25,
     'Ống nóng WC VP PPR Ø25 PN20', ['key:VP_fx_nl'], 'Bọc cách nhiệt 9 mm.')
pipe('VP_sen_h', 'ong_cap_nong', fl, fa, [[7.88, -9.40, ZH2], [8.045, -9.40, ZH2], [8.045, -9.40, F2 + H_SEN]], 20,
     'Nhánh nóng sen VP Ø20 PN20', ['key:VP_nl_h', 'key:VP_fx_sen'])
pipe('VP_lav_h', 'ong_cap_nong', fl, fa, [[6.95, -7.88, ZH2], [6.785, -7.88, ZH2], [6.785, -7.88, F2 + H_LAV]], 20,
     'Nhánh nóng lavabo VP Ø20 PN20', ['key:VP_nl_h', 'key:VP_fx_lav'])
fixture('VP_fx_nl', 'may_nuoc_nong', fl, fa, [7.75, -9.705, 5.40], 'Bình nóng lạnh VP 15–20 L', ['VP-binh-nong'])
fixture('VP_fx_sen', 'sen_tam', fl, fa, [8.00, -9.35, F2 + H_SEN], 'Sen tắm VP – vòi trộn dời sang vách x 8,0',
        ['VP-sen', 'VP-vung-tam'],
        'Bát sen mô hình (x 7,02–7,42 × y −9,83…−9,67) nằm trong hộp K3 tầng 2 (6,90–7,40 × −9,80…−9,48) và ngay dưới bình NL '
        '→ dời vòi + bát sen sang vách T2-W16b (x 8,0; y −9,35) trong khu tắm.', unc=True)
fixture('VP_fx_wc', 'bon_cau', fl, fa, [6.81, -8.92, F2 + H_WC], 'Bồn cầu VP + vòi xịt', ['VP-bon-cau'])
fixture('VP_fx_lav', 'lavabo', fl, fa, [6.81, -7.80, F2 + H_LAV], 'Lavabo VP (nóng + lạnh)', ['VP-lavabo'])

# =================================================================== T3 – CĂN D
fl, fa = 'T3', 'Căn D'
valve('D_v', fl, fa, [0.42, -4.72, 10.20], 'Van khóa tổng căn D Ø25 (trần WC D, nắp thăm)', ['key:rD_t3'])
pipe('D_trunk', 'ong_cap_nhanh', fl, fa, [[0.42, -4.72, ZC3], [0.42, -4.86, ZC3], [2.30, -4.86, ZC3]], 25,
     'Ống lạnh chính căn D PPR Ø25 (trần WC D)', ['key:rD_t3'], 'Trong trần thả +9,80 WC D; dưới thép mái (đáy ≥ +10,59).')
pipe('D_nl_c', 'ong_cap_nhanh', fl, fa, [[0.46, -4.86, ZC3], [0.46, -4.97, ZC3], [0.46, -4.97, 8.96]], 20,
     'Nhánh lạnh vào bình NL D Ø20', ['key:D_trunk', 'key:D_fx_nl'])
pipe('D_wc', 'ong_cap_nhanh', fl, fa, [[0.86, -4.86, ZC3], [0.86, -4.97, ZC3], [0.86, -4.97, F3 + H_WC]], 20,
     'Nhánh bồn cầu D Ø20', ['key:D_trunk', 'key:D_fx_wc'], 'Rãnh đứng vách ALC T3-W10 (≤ 30 mm).')
pipe('D_sen_c', 'ong_cap_nhanh', fl, fa, [[0.50, -4.86, ZC3], [0.50, -3.53, ZC3], [0.50, -3.53, F3 + H_SEN]], 20,
     'Nhánh lạnh sen D Ø20', ['key:D_trunk', 'key:D_fx_sen'], 'Vòi trộn trên vách T3-W27 (không đục tường ngoài trục 1* có giằng GT5/GT6).')
pipe('D_lav_c', 'ong_cap_nhanh', fl, fa, [[1.62, -4.86, ZC3], [1.62, -4.97, ZC3], [1.62, -4.97, F3 + H_LAV]], 20,
     'Nhánh lạnh lavabo D Ø20', ['key:D_trunk', 'key:D_fx_lav'], 'Tránh cột thép C5 (x 1,75–1,85) ở tường trục B.')
pipe('D_bep_c', 'ong_cap_nhanh', fl, fa,
     [[2.30, -4.86, ZC3], [2.30, -4.88, ZC3], [2.30, -4.88, 7.46], [2.52, -4.88, 7.46], [4.92, -4.88, 7.46], [4.92, -4.88, 7.70]], 20,
     'Nhánh lạnh bếp D Ø20 (chậu + máy giặt)', ['key:D_trunk', 'key:D_fx_chau', 'key:D_fx_mg'],
     'Xuống ở góc WC D, xuyên vách ALC T3-W28 tại +7,46 (ống lồng), đi nổi sau lưng tủ bếp dưới.')
pipe('D_chau_c', 'ong_cap_nhanh', fl, fa, [[4.55, -4.88, 7.46], [4.55, -4.88, F3 + H_CHAU]], 20,
     'Van lạnh chậu bếp D', ['key:D_bep_c', 'key:D_fx_chau'])
pipe('D_nl_h', 'ong_cap_nong', fl, fa,
     [[0.66, -4.97, 8.96], [0.66, -4.97, ZH3], [0.66, -4.91, ZH3], [2.36, -4.91, ZH3], [2.36, -4.92, ZH3], [2.36, -4.92, 7.36],
      [2.52, -4.92, 7.36], [4.65, -4.92, 7.36], [4.65, -4.92, F3 + H_CHAU]], 25,
     'Ống nóng căn D PPR Ø25/Ø20 PN20 (bình NL → lavabo, chậu bếp)', ['key:D_fx_nl', 'key:D_fx_chau'],
     'Bọc cách nhiệt; đoạn trong tủ bếp Ø20.')
pipe('D_sen_h', 'ong_cap_nong', fl, fa, [[0.66, -4.91, ZH3], [0.66, -3.53, ZH3], [0.66, -3.53, F3 + H_SEN]], 20,
     'Nhánh nóng sen D Ø20 PN20', ['key:D_nl_h', 'key:D_fx_sen'])
pipe('D_lav_h', 'ong_cap_nong', fl, fa, [[2.05, -4.91, ZH3], [2.05, -4.97, ZH3], [2.05, -4.97, F3 + H_LAV]], 20,
     'Nhánh nóng lavabo D Ø20 PN20', ['key:D_nl_h', 'key:D_fx_lav'])
fixture('D_fx_nl', 'may_nuoc_nong', fl, fa, [0.56, -4.805, 9.00], 'Bình nóng lạnh D 20–30 L', ['D-binh-nong'])
fixture('D_fx_wc', 'bon_cau', fl, fa, [0.86, -4.94, F3 + H_WC], 'Bồn cầu D + vòi xịt', ['D-bon-cau'])
fixture('D_fx_sen', 'sen_tam', fl, fa, [0.58, -3.56, F3 + H_SEN], 'Sen tắm D (vòi trộn trên vách T3-W27)', ['D-tam'])
fixture('D_fx_lav', 'lavabo', fl, fa, [1.875, -4.94, F3 + H_LAV], 'Lavabo D (nóng + lạnh)', ['D-lavabo'])
fixture('D_fx_chau', 'chau_rua_bep', fl, fa, [4.60, -4.90, F3 + H_CHAU], 'Chậu rửa bếp D (nóng + lạnh)', ['D-chau-rua'])
fixture('D_fx_mg', 'may_giat', fl, fa, [4.92, -4.90, 7.70], 'Vòi máy giặt D (trong tủ chậu)', ['D-may-giat'])

# =================================================================== T3 – CĂN E
fa = 'Căn E'
valve('E_v', fl, fa, [6.22, -9.58, 10.20], 'Van khóa tổng căn E Ø25 (trần WC E, nắp thăm)', ['key:rE_t3'])
pipe('E_trunk', 'ong_cap_nhanh', fl, fa, [[6.22, -9.58, ZC3], [6.22, -7.72, ZC3]], 25,
     'Ống lạnh chính căn E PPR Ø25 (trần WC E)', ['key:rE_t3'])
pipe('E_nl_c', 'ong_cap_nhanh', fl, fa,
     [[6.22, -9.30, ZC3], [5.45, -9.30, ZC3], [5.45, -9.895, ZC3], [5.45, -9.895, 8.96]], 20,
     'Nhánh lạnh vào bình NL E Ø20', ['key:E_trunk', 'key:E_fx_nl'])
pipe('E_sen_c', 'ong_cap_nhanh', fl, fa, [[6.22, -9.30, ZC3], [6.64, -9.30, ZC3], [6.64, -9.30, F3 + H_SEN]], 20,
     'Nhánh lạnh sen E Ø20', ['key:E_trunk', 'key:E_fx_sen'], 'Vòi trộn trên vách T3-W14 (giữa WC E – WC G).')
pipe('E_wc', 'ong_cap_nhanh', fl, fa, [[6.22, -8.92, ZC3], [6.64, -8.92, ZC3], [6.64, -8.92, F3 + H_WC]], 20,
     'Nhánh bồn cầu E Ø20', ['key:E_trunk', 'key:E_fx_wc'])
pipe('E_lav_c', 'ong_cap_nhanh', fl, fa, [[6.22, -7.72, ZC3], [6.64, -7.72, ZC3], [6.64, -7.72, F3 + H_LAV]], 20,
     'Nhánh lạnh lavabo E Ø20', ['key:E_trunk', 'key:E_fx_lav'],
     'Trên mặt vách T3-W15 phía WC E (vách giáp phòng server): ống liền không mối nối trong rãnh, chống thấm mặt vách; '
     'không xuyên sang / đi trên phòng server.', unc=True)
pipe('E_bep_c', 'ong_cap_nhanh', fl, fa,
     [[6.22, -8.60, ZC3], [5.24, -8.60, ZC3], [5.24, -8.60, 7.46], [5.10, -8.60, 7.46], [5.10, -8.45, 7.46], [5.10, -8.45, F3 + H_CHAU]], 20,
     'Nhánh lạnh chậu bếp E Ø20', ['key:E_trunk', 'key:E_fx_chau'],
     'Xuống trên vách T3-W30 phía WC E, xuyên vách tại +7,46 vào lưng tủ bếp E.')
pipe('E_mg', 'ong_cap_nhanh', fl, fa, [[5.10, -8.60, 7.46], [5.10, -9.22, 7.46], [5.10, -9.22, 7.70]], 20,
     'Nhánh vòi máy giặt E Ø20', ['key:E_bep_c', 'key:E_fx_mg'])
pipe('E_nl_h', 'ong_cap_nong', fl, fa,
     [[5.70, -9.895, 8.96], [5.70, -9.895, ZH3], [5.70, -9.42, ZH3], [5.70, -7.84, ZH3], [6.64, -7.84, ZH3], [6.64, -7.84, F3 + H_LAV]], 25,
     'Ống nóng căn E PPR Ø25 PN20 (bình NL → sen, lavabo, chậu bếp)', ['key:E_fx_nl', 'key:E_fx_lav'], 'Bọc cách nhiệt 9 mm.')
pipe('E_sen_h', 'ong_cap_nong', fl, fa, [[5.70, -9.42, ZH3], [6.64, -9.42, ZH3], [6.64, -9.42, F3 + H_SEN]], 20,
     'Nhánh nóng sen E Ø20 PN20', ['key:E_nl_h', 'key:E_fx_sen'])
pipe('E_chau_h', 'ong_cap_nong', fl, fa,
     [[5.70, -8.70, ZH3], [5.24, -8.70, ZH3], [5.24, -8.70, 7.36], [5.10, -8.70, 7.36], [5.10, -8.30, 7.36], [5.10, -8.30, F3 + H_CHAU]], 20,
     'Nhánh nóng chậu bếp E Ø20 PN20', ['key:E_nl_h', 'key:E_fx_chau'])
fixture('E_fx_nl', 'may_nuoc_nong', fl, fa, [5.575, -9.725, 9.00], 'Bình nóng lạnh E 20–30 L', ['E-binh-nong'])
fixture('E_fx_sen', 'sen_tam', fl, fa, [6.64, -9.36, F3 + H_SEN], 'Sen tắm E (vòi trộn trên vách T3-W14)', ['E-tam'])
fixture('E_fx_wc', 'bon_cau', fl, fa, [6.65, -8.92, F3 + H_WC], 'Bồn cầu E + vòi xịt', ['E-bon-cau'])
fixture('E_fx_lav', 'lavabo', fl, fa, [6.65, -7.78, F3 + H_LAV], 'Lavabo E (nóng + lạnh)', ['E-lavabo'],
        'Hệ thoát (khái niệm) dời lỗ xả lavabo E về y −8,40; nếu dời lavabo thì dời van theo.', unc=True)
fixture('E_fx_chau', 'chau_rua_bep', fl, fa, [5.10, -8.38, F3 + H_CHAU], 'Chậu rửa bếp E (nóng + lạnh)', ['E-chau'])
fixture('E_fx_mg', 'may_giat', fl, fa, [5.10, -9.22, 7.70], 'Vòi máy giặt E', ['E-may-giat'])

# =================================================================== T3 – CĂN G
fa = 'Căn G'
pipe('G_in', 'ong_cap_nhanh', fl, fa, [[6.30, -9.50, ZC3], [6.82, -9.50, ZC3]], 25,
     'C-G Ø25 trong trần WC E → xuyên T3-W14 sang WC G', ['key:rG_t3', 'key:G_trunk'], 'Ống lồng qua vách ALC.')
valve('G_v', fl, fa, [6.82, -9.50, ZC3], 'Van khóa tổng căn G Ø25 (trần WC G, nắp thăm)', ['key:G_in'])
pipe('G_trunk', 'ong_cap_nhanh', fl, fa, [[6.82, -9.50, ZC3], [8.78, -9.50, ZC3]], 25,
     'Ống lạnh chính căn G PPR Ø25 (trần WC G)', ['key:G_in'],
     'Cách ống thông hơi K3 (7,50; −9,64) 0,10; không vào phòng server (y ≥ −8,20).')
pipe('G_sen_c', 'ong_cap_nhanh', fl, fa, [[6.86, -9.50, ZC3], [6.86, -8.56, ZC3], [6.78, -8.56, ZC3], [6.78, -8.56, F3 + H_SEN]], 20,
     'Nhánh lạnh sen G Ø20', ['key:G_trunk', 'key:G_fx_sen'], 'Vòi trộn trên vách T3-W14; cách vách server T3-W17 (y −8,30) 0,26.')
pipe('G_wc', 'ong_cap_nhanh', fl, fa, [[6.90, -9.50, ZC3], [6.90, -9.895, ZC3], [6.90, -9.895, F3 + H_WC]], 20,
     'Nhánh bồn cầu G Ø20', ['key:G_trunk', 'key:G_fx_wc'], 'Dưới +8,20 đi trong tường gạch chắn mái cũ T3-P03.')
pipe('G_nl_c', 'ong_cap_nhanh', fl, fa, [[7.10, -9.50, ZC3], [7.10, -9.895, ZC3], [7.10, -9.895, 8.96]], 20,
     'Nhánh lạnh vào bình NL G Ø20', ['key:G_trunk', 'key:G_fx_nl'])
pipe('G_lav_c', 'ong_cap_nhanh', fl, fa, [[7.95, -9.50, ZC3], [7.95, -9.895, ZC3], [7.95, -9.895, F3 + H_LAV]], 20,
     'Nhánh lạnh lavabo G Ø20', ['key:G_trunk', 'key:G_fx_lav'])
pipe('G_bep_c', 'ong_cap_nhanh', fl, fa,
     [[8.78, -9.50, ZC3], [8.82, -9.50, ZC3], [8.82, -9.865, ZC3], [8.82, -9.865, 7.36], [10.25, -9.865, 7.36], [10.25, -9.865, 7.70]], 20,
     'Nhánh lạnh bếp G Ø20 (máy giặt + chậu)', ['key:G_trunk', 'key:G_fx_mg', 'key:G_fx_chau'],
     'Xuống trong góc vách T3-W31 / tường trục A, đi nổi sát chân tường trục A (+7,36) sau tủ lạnh (khe 25 mm) rồi trong lưng tủ bếp.')
pipe('G_chau_c', 'ong_cap_nhanh', fl, fa, [[10.25, -9.865, 7.36], [10.55, -9.865, 7.36], [10.55, -9.865, F3 + H_CHAU]], 20,
     'Van lạnh chậu bếp G', ['key:G_bep_c', 'key:G_fx_chau'])
pipe('G_nl_h', 'ong_cap_nong', fl, fa,
     [[7.30, -9.895, 8.96], [7.30, -9.895, ZH3], [7.30, -9.42, ZH3], [8.68, -9.42, ZH3], [8.68, -9.895, ZH3], [8.68, -9.895, 7.28],
      [8.68, -9.865, 7.28], [10.65, -9.865, 7.28], [10.65, -9.865, F3 + H_CHAU]], 25,
     'Ống nóng căn G PPR Ø25/Ø20 PN20 (bình NL → lavabo, chậu bếp)', ['key:G_fx_nl', 'key:G_fx_chau'],
     'Bọc cách nhiệt; đoạn từ góc WC G tới chậu Ø20 đi dưới ống lạnh (+7,28), đoạn sau tủ lạnh (khe 25 mm) không bọc.')
pipe('G_sen_h', 'ong_cap_nong', fl, fa, [[7.30, -9.42, ZH3], [6.92, -9.42, ZH3], [6.92, -8.68, ZH3], [6.78, -8.68, ZH3], [6.78, -8.68, F3 + H_SEN]], 20,
     'Nhánh nóng sen G Ø20 PN20', ['key:G_nl_h', 'key:G_fx_sen'])
pipe('G_lav_h', 'ong_cap_nong', fl, fa, [[8.15, -9.42, ZH3], [8.15, -9.895, ZH3], [8.15, -9.895, F3 + H_LAV]], 20,
     'Nhánh nóng lavabo G Ø20 PN20', ['key:G_nl_h', 'key:G_fx_lav'])
fixture('G_fx_nl', 'may_nuoc_nong', fl, fa, [7.20, -9.705, 9.00], 'Bình nóng lạnh G 20–30 L', ['G-binh-nong'])
fixture('G_fx_sen', 'sen_tam', fl, fa, [6.77, -8.62, F3 + H_SEN], 'Sen tắm G (vòi trộn trên vách T3-W14)', ['G-tam'],
        'Khu tắm G sát vách phòng server T3-W17: chống thấm sàn + chân vách cao ≥ 0,3 m, ống không đi trong vách T3-W17.')
fixture('G_fx_wc', 'bon_cau', fl, fa, [6.90, -9.86, F3 + H_WC], 'Bồn cầu G + vòi xịt', ['G-bon-cau'])
fixture('G_fx_lav', 'lavabo', fl, fa, [8.05, -9.86, F3 + H_LAV], 'Lavabo G (nóng + lạnh)', ['G-lavabo'])
fixture('G_fx_mg', 'may_giat', fl, fa, [10.25, -9.865, 7.70], 'Vòi máy giặt G (trong tủ chậu)', ['G-may-giat'])
fixture('G_fx_chau', 'chau_rua_bep', fl, fa, [10.60, -9.865, F3 + H_CHAU], 'Chậu rửa bếp G (nóng + lạnh)', ['G-chau-rua'])

# =================================================================== T1 – nối với hiện trạng 2023
fl, fa = 'T1', 'Nhà chủ'
point('pump', 'may_bom', fl, 'Khu chung', [0.315, -7.86, 0.15], 'Bơm cấp lên bồn hiện hữu – kiểm tra H ≥ 20 m @ 2 m³/h',
      ['cap-14', 'cap-13', 'cap-15', 'key:float_roof', 'key:float_ug'],
      'Đẩy từ bể ngầm (đáy −1,30) lên miệng bồn +13,30: cần ~19 m (xem calc.pump). Xem nhãn bơm 2023; thiếu thì thay bơm '
      'ly tâm 0,5–0,75 kW (Q 2 m³/h, H 22–25 m). Nguồn: tủ T1 (khái niệm).', unc=True, circuit='Tủ T1 – mạch bơm cấp')
point('pump_v', 'van_mot_chieu', fl, 'Khu chung', [0.30, -8.00, 0.30], 'Van 1 chiều + van khóa + đồng hồ áp đầu đẩy bơm',
      ['key:pump', 'cap-15'], 'Kiểm tra / bổ sung nếu bộ 2023 chưa có.')
point('float_ug', 'phao_dien', fl, 'Khu chung', [3.90, -9.00, -0.50], 'Phao chống cạn bể ngầm (bảo vệ bơm)',
      ['cap-11', 'key:pump'], 'Nối tiếp với phao bồn mái trong mạch điều khiển bơm.', circuit='Tủ T1 – mạch bơm cấp')
valve('T1_v', fl, fa, [0.25, -9.80, 2.95], 'Van khóa tổng cấp T1 trên ống C1 cũ (trần WC1, nắp thăm)', ['cap-24', 'key:ct1_t3'],
      'Theo khái niệm “van cấp T1 tại K1 trần WC1”; vị trí ống C1 dò thực tế.')
pipe('T1_nl_c', 'ong_cap_nhanh', fl, fa,
     [[0.25, -9.80, 2.45], [0.25, -9.55, 2.45], [0.16, -9.55, 2.45], [0.16, -9.30, 2.45], [0.16, -9.30, 1.98]], 20,
     'Nhánh lạnh bình NL WC1 mới Ø20 (tê trên C1 cũ)', ['cap-24', 'key:T1_fx_nl'],
     'Trong hộp K1 tầng 1 rồi âm tường trục 1*.', unc=True)
pipe('T1_nl_h', 'ong_cap_nong', fl, fa,
     [[0.16, -9.05, 1.98], [0.16, -9.05, 2.55], [0.16, -9.55, 2.55], [0.37, -9.72, 2.55]], 20,
     'Ống nóng bình WC1 mới Ø20 PN20 → nối ống nóng cũ (cap-39)', ['key:T1_fx_nl', 'cap-39', 'cap-61'],
     'Cắt ống nóng cũ từ bình WC3 tầng 2 ở +2,60, bịt đầu trên; nối vào nhánh nóng T1 cũ (cap-61/62) đang cấp lavabo + sen WC1.', unc=True)
fixture('T1_fx_nl', 'may_nuoc_nong', fl, fa, [0.28, -9.17, 2.00], 'Bình nóng lạnh WC1 mới 20–30 L (tường trục 1*, trên khu sen)',
        [], 'Khái niệm: WC3 tầng 2 bị bỏ → WC1 mất nguồn nóng → lắp bình riêng. Mạch điện từ tủ T1.', unc=True)
point('cap_hot_old', 'bit_ong', fl, fa, [0.37, -9.72, 2.62], 'Cắt + bịt ống nóng cũ WC3 → WC1 (phần trên +2,60)',
      ['cap-39', 'cap-40', 'cap-38'])
point('cap_c1_t2', 'bit_ong', 'T2', 'Căn B', [0.25, -9.86, 3.90], 'Cắt + bịt 2 tê cũ trên C1 sang WC3 cũ',
      ['cap-25', 'cap-31', 'cap-33'], 'Làm khi mở tường WC B; hoặc thay đoạn C1 +3,60…+7,20 bằng PPR Ø32 trong hộp K1 (khuyên).')
point('cap_2A_old', 'bit_ong', 'T2', 'Văn phòng', [7.06, -9.92, 3.90], 'Tháo ống C1-D34 cũ 2/A + nhánh vòi cũ (cap-29) – bịt',
      ['cap-27', 'cap-28', 'cap-29', 'cap-30', 'cap-23'], 'Mái BTCT cũ thành sàn T3 → hết nguồn; dùng lại chỗ cho hộp K3.')

# =================================================================== resolve keys
for it in items:
    it['connects_to'] = [KEY[c[4:]] if c.startswith('key:') else c for c in it['connects_to']]

# =================================================================== CALCULATIONS (TCVN 4513:1988)
ID = {('PN10', 20): 16.2, ('PN10', 25): 20.4, ('PN10', 32): 26.2, ('PN10', 40): 32.6, ('PN10', 50): 40.8,
      ('PN16', 32): 23.2, ('PN20', 20): 13.2, ('PN20', 25): 16.6, ('PVC', 27): 23.4, ('PVC', 34): 30.0}
CHW = 140.0
KLOC = 1.30                      # tổn thất cục bộ = 30 % dọc đường (mạng sinh hoạt)
A_EXP, K_N = 2.14, 0.002         # nhà ở, q_tc 150 l/ng.ngđ, N ≤ 300 (TCVN 4513 – q = 0,2·N^(1/a) + K·N)
ALPHA_VP = 1.5                   # cơ quan hành chính: q = 0,2·α·√N
S_MTR = {'DN15': 14.4, 'DN20': 5.2, 'DN25': 2.64}   # h = S·q² (m; l/s)
NU = {'bon_cau': (0.5, 0.10), 'voi_xit': (0.33, 0.07), 'lavabo': (0.33, 0.07), 'sen': (1.0, 0.20),
      'chau_bep': (1.0, 0.20), 'may_giat': (1.0, 0.20)}


def q_res(N):
    return 0.2 * N ** (1.0 / A_EXP) + K_N * N if N > 0 else 0.0


def q_vp(N, qsum):
    return min(0.2 * ALPHA_VP * math.sqrt(N), qsum)


def hw(q_ls, d_mm, L):
    """Hazen-Williams: hf (m) for q (l/s), ID (mm), L (m)."""
    if q_ls <= 0 or L <= 0:
        return 0.0
    Q, D = q_ls / 1000.0, d_mm / 1000.0
    return 10.67 * Q ** 1.852 / (CHW ** 1.852 * D ** 4.87) * L


def vel(q_ls, d_mm):
    return q_ls / 1000.0 / (math.pi * (d_mm / 1000.0) ** 2 / 4)


FLAT_FIX = {
    'A': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep'],
    'B': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep', 'may_giat'],
    'VP': ['bon_cau', 'voi_xit', 'lavabo', 'sen'],
    'D': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep', 'may_giat'],
    'E': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep', 'may_giat'],
    'G': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep', 'may_giat'],
    # T1 hiện hữu (HS2023 + bếp 16/11): WC1, WC2 (có bồn tắm), bếp + máy rửa bát, giặt, lọc nước, vòi sân sau
    'T1': ['bon_cau', 'voi_xit', 'lavabo', 'sen', 'bon_cau', 'voi_xit', 'lavabo', 'sen', 'chau_bep', 'may_giat'],
}
T1_EXTRA_N = 1.5 + 1.0 + 0.33 + 1.0      # bồn tắm WC2, máy rửa bát, bình lọc, vòi sân sau
T1_EXTRA_Q = 0.30 + 0.20 + 0.07 + 0.20
flat_calc = {}
for k, fx in FLAT_FIX.items():
    N = sum(NU[f][0] for f in fx) + (T1_EXTRA_N if k == 'T1' else 0)
    qs = sum(NU[f][1] for f in fx) + (T1_EXTRA_Q if k == 'T1' else 0)
    q = q_vp(N, qs) if k == 'VP' else min(q_res(N), qs)
    flat_calc[k] = {'N': round(N, 2), 'q_sum_ls': round(qs, 3), 'q_tt_ls': round(q, 3)}

N_g = sum(flat_calc[k]['N'] for k in ('T1', 'A', 'B'))
N_b = sum(flat_calc[k]['N'] for k in ('D', 'E', 'G'))
q_g = q_res(N_g) + flat_calc['VP']['q_tt_ls']
q_b = q_res(N_b)
q_tot = q_res(N_g + N_b) + flat_calc['VP']['q_tt_ls']


def seg(name, q, dn, cls, L, local=KLOC):
    d = ID[(cls, dn)]
    h = hw(q, d, L) * local
    return {'doan': name, 'q_ls': round(q, 3), 'ong': f'PPR Ø{dn} {cls}' if cls != 'PVC' else f'PVC D{dn} (cũ)',
            'ID_mm': d, 'v_ms': round(vel(q, d), 2), 'L_m': round(L, 2), 'h_m': round(h, 3)}


mains = [
    seg('ra bồn → ống góp (Ø50)', q_tot, 50, 'PN10', plen(items[[i['id'] for i in items].index(KEY['tank_out'])]['pts']) + 1.0),
    seg('ống góp tự chảy (Ø50)', q_g, 50, 'PN10', 0.7),
    seg('hút bơm tăng áp (Ø40)', q_b, 40, 'PN10', 1.3),
    seg('ống góp sau bơm (Ø40)', q_b, 40, 'PN10', 0.65),
]
sel = {}


def item_by_key(k):
    return items[[i['id'] for i in items].index(KEY[k])]


# supply length (meter -> flat valve) from drawn geometry
def supply_L(k):
    L = plen(item_by_key(f'roof_{k}')['pts'])
    for rk in {'A': ['rA_t3', 'rA_t2'], 'B': ['rB_t3', 'rB_t2'], 'VP': ['rVP_t3a', 'VP_t3', 'rVP_t3b', 'rVP_t2'],
               'D': ['rD_t3'], 'E': ['rE_t3'], 'G': ['rG_t3', 'G_in'], 'T1': ['ct1_t3']}[k]:
        L += plen(item_by_key(rk)['pts'])
    return L


# in-flat critical path: valve -> heater (cold Ø25 trunk part + Ø20 branch) -> hot to shower mixer
CRIT = {  # flat: (cold trunk length to heater tee, heater cold branch key, hot keys to shower, z shower head, z mixer)
    'A': (0.06 + 0.20, 'A_nl_c', ['A_nl_h', 'A_sen_h'], 5.60),
    'B': (0.22, 'B_nl_c', ['B_nl_h', 'B_sen_h'], 5.60),
    'VP': (0.0, 'VP_nl_c', ['VP_nl_h', 'VP_sen_h'], 5.60),
    'D': (0.18, 'D_nl_c', ['D_nl_h', 'D_sen_h'], 9.20),
    'E': (0.28, 'E_nl_c', ['E_nl_h', 'E_sen_h'], 9.20),
    'G': (0.98, 'G_nl_c', ['G_nl_h', 'G_sen_h'], 9.20),
}
Z_LOW, Z_FULL = 11.70, 13.00
H_HEATER = 1.0         # bình chứa + van an toàn 1 chiều
H_CV = 0.3             # van 1 chiều sau đồng hồ
H_YLOC = 0.3
H_FREE_SEN = 3.0       # TCVN 4513: áp lực tự do tối thiểu ở vòi sen
q_hot = 0.15           # phần nóng của vòi sen (l/s)
h_main_g = sum(m['h_m'] for m in mains[:2]) + H_YLOC
h_main_b = mains[0]['h_m'] + mains[2]['h_m'] + mains[3]['h_m'] + H_YLOC

pressure = {}
pipe_choice = {}
for k in ('A', 'B', 'VP', 'D', 'E', 'G'):
    q = flat_calc[k]['q_tt_ls']
    Ls = supply_L(k)
    trunkL, ck, hk, zhead = CRIT[k]
    Lc = trunkL + plen(item_by_key(ck)['pts'])
    # hot path: heater outlet to shower branch tee + shower branch (approx: whole hot trunk up to the tee + shower branch)
    hot_main = item_by_key(hk[0])['pts']
    br = item_by_key(hk[1])['pts']
    # length of hot trunk from heater to the tee point (first point of shower branch)
    tee = br[0]
    Lh_main, acc = 0.0, 0.0
    for i in range(len(hot_main) - 1):
        a, b = hot_main[i], hot_main[i + 1]
        acc += math.dist(a, b)
        # stop when tee lies on this segment
        if abs(math.dist(a, tee) + math.dist(tee, b) - math.dist(a, b)) < 1e-3:
            Lh_main = acc - math.dist(tee, b)
            break
    else:
        Lh_main = acc
    Lh = Lh_main + plen(br)
    h_mtr = S_MTR['DN25' if k in ('A', 'B', 'VP') else 'DN20'] * q * q
    res = {}
    for dn in ((25, 32) if k in ('A', 'B', 'VP') else (25,)):
        h_sup = hw(q, ID[('PN10', dn)], Ls) * KLOC
        h_in = hw(q, ID[('PN10', 25)], trunkL) * KLOC + hw(min(q, 0.2), ID[('PN10', 20)], Lc - trunkL) * KLOC
        h_hot = hw(q_hot, ID[('PN20', 25)], Lh_main) * KLOC + hw(q_hot, ID[('PN20', 20)], Lh - Lh_main) * KLOC
        h_tot = (h_main_g if k in ('A', 'B', 'VP') else h_main_b) + h_mtr + H_CV + h_sup + h_in + H_HEATER + h_hot
        res[dn] = {'h_sup': h_sup, 'h_in': h_in, 'h_hot': h_hot, 'h_tot': h_tot, 'v_sup': vel(q, ID[('PN10', dn)])}
    if k in ('A', 'B', 'VP'):
        var = {}
        for dn in (25, 32):
            for mt in ('DN20', 'DN25'):
                ht = res[dn]['h_tot'] - h_mtr + S_MTR[mt] * q * q
                var[f'ống Ø{dn} + ĐH {mt}'] = {'bồn +11,70': round(Z_LOW - zhead - ht, 2),
                                             'bồn +12,20': round(12.20 - zhead - ht, 2),
                                             'bồn +13,00': round(Z_FULL - zhead - ht, 2)}
        r25, r32 = res[25], res[32]
        avail25 = Z_LOW - zhead - r25['h_tot']
        avail32 = Z_LOW - zhead - r32['h_tot']
        choose = 32 if avail25 < H_FREE_SEN + 0.5 else 25   # (ĐH DN25 ở cả 2 phương án)
        r = res[choose]
        pipe_choice[k] = {'Ø25_ap_du_m': round(avail25, 2), 'Ø32_ap_du_m': round(avail32, 2), 'chon': f'Ø{choose}',
                          'ly_do': 'Ø25 thiếu áp ở đầu sen T2 (< 3,5 m kể cả khi bồn +12,20)' if choose == 32 else 'Ø25 đủ'}
        pressure[k] = {
            'nguon': 'tự chảy', 'phuong_an_ap_du_dau_sen_m': var, 'L_cap_m': round(Ls, 2), 'L_trong_can_m': round(Lc + Lh, 2), 'q_ls': q,
            'v_ong_dung_ms': round(r['v_sup'], 2),
            'ton_that_m': {'ong_chinh+Y_loc': round(h_main_g, 2), 'dong_ho_DN25': round(h_mtr, 2), 'van_1_chieu': H_CV,
                           'ong_cap_can': round(r['h_sup'], 2), 'trong_can_lanh': round(r['h_in'], 2),
                           'binh_NL': H_HEATER, 'ong_nong_toi_sen': round(r['h_hot'], 2)},
            'tong_ton_that_m': round(r['h_tot'], 2),
            'z_dau_sen': zhead,
            'ap_du_dau_sen_m (bồn +11,70 – mực bật bơm của khái niệm)': round(Z_LOW - zhead - r['h_tot'], 2),
            'ap_du_dau_sen_m (bồn +12,20 – mực bật bơm đề xuất)': round(12.20 - zhead - r['h_tot'], 2),
            'ap_du_dau_sen_m (bồn đầy +13,00)': round(Z_FULL - zhead - r['h_tot'], 2),
            'yeu_cau_m': H_FREE_SEN,
            'ket_luan': ('ĐẠT tự chảy với Ø32 + ĐH DN25 + phao bật bơm ở +12,20' if 12.20 - zhead - r['h_tot'] >= H_FREE_SEN
                         else 'CHƯA ĐẠT – chuyển sang khoang sau bơm'),
        }
        sel[k] = choose
    else:
        r = res[25]
        static = Z_LOW - zhead
        pressure[k] = {
            'nguon': 'sau bơm tăng áp', 'L_cap_m': round(Ls, 2), 'L_trong_can_m': round(Lc + Lh, 2), 'q_ls': q,
            'v_ong_dung_ms': round(r['v_sup'], 2),
            'ton_that_m': {'ong_chinh+Y_loc': round(h_main_b, 2), 'dong_ho_DN20': round(h_mtr, 2), 'van_1_chieu': H_CV,
                           'ong_cap_can': round(r['h_sup'], 2), 'trong_can_lanh': round(r['h_in'], 2),
                           'binh_NL': H_HEATER, 'ong_nong_toi_sen': round(r['h_hot'], 2)},
            'tong_ton_that_m': round(r['h_tot'], 2),
            'z_dau_sen': zhead,
            'ap_du_tu_chay_m (bồn mực thấp, bơm tắt)': round(static - r['h_tot'], 2),
            'ap_du_tu_chay_m (bồn đầy, bơm tắt)': round(Z_FULL - zhead - r['h_tot'], 2),
            'ket_luan_tu_chay': 'KHÔNG ĐẠT (< 3 m) → bơm tăng áp (khái niệm đúng)' if static - r['h_tot'] < H_FREE_SEN else 'đạt',
            '_h_tot': r['h_tot'],
        }
        sel[k] = 25

# booster duty: highest required among D/E/G for target free head
H_TARGET = 10.0   # 1 bar ở đầu sen T3 (tiện nghi); tối thiểu TCVN 3 m
Z_BTA = 11.20
req = {}
for k in ('D', 'E', 'G'):
    p = pressure[k]
    h_after = p['_h_tot'] - h_main_b                       # tổn thất sau bơm
    p_set_min = pressure[k]['z_dau_sen'] + H_FREE_SEN + h_after - Z_BTA
    p_set_tt = pressure[k]['z_dau_sen'] + H_TARGET + h_after - Z_BTA
    req[k] = (p_set_min, p_set_tt)
    p['ap_du_dau_sen_khi_bom_chay_m (đặt 1,5 bar)'] = round(15.0 + Z_BTA - pressure[k]['z_dau_sen'] - h_after, 2)
    del p['_h_tot']
P_set_min = max(v[0] for v in req.values())
P_set_tt = max(v[1] for v in req.values())
H_suct = (Z_LOW - Z_BTA) - h_main_b                      # cột nước dương phía hút
booster = {
    'Q_m3h': round(q_b * 3.6, 2), 'q_ls': round(q_b, 3), 'N_DEG': round(N_b, 2),
    'ap_ra_toi_thieu_m (3 m ở sen xa nhất)': round(P_set_min, 2),
    'ap_ra_tien_nghi_m (10 m ở sen T3)': round(P_set_tt, 2),
    'cot_nuoc_duong_phia_hut_m': round(H_suct, 2),
    'H_bom_can_m': round(P_set_tt - H_suct, 2),
    'chon': 'bơm tăng áp tự động 0,25–0,37 kW, Q ≥ 2,4 m³/h tại H ≥ 15 m; rơ le áp bật 1,5 bar / tắt 2,2 bar (đo tại +11,20) + bình tích áp 8–19 L; hoặc bơm biến tần đặt 1,5 bar',
    'ap_tinh_lon_nhat_T3_bar': round((22.0 + Z_BTA - 7.40) / 10.0, 2),
    'ghi_chu': 'Áp tĩnh lớn nhất ở van bồn cầu T3 (+7,40) khi bơm tắt ở 2,2 bar ≈ 2,6 bar < 4 bar → không cần van giảm áp. '
               'Mất điện: bypass tự chảy (T3 còn ≈ 0,5–2 m ở sen – yếu).',
}

# pump (existing) – suction cap-13 + discharge cap-15/16/17 (D27 cũ) + new PPR Ø32 PN16
Lsuc = plen(next(i for i in CAP23['items'] if i['id'] == 'cap-13')['pts'])
Lold = plen(next(i for i in CAP23['items'] if i['id'] == 'cap-15')['pts']) + (7.20 - 0.30)
Lnew = plen(item_by_key('cb_t3')['pts']) + plen(item_by_key('cb_roof')['pts'])
Qp = 2.0 / 3.6
h_suc = hw(Qp, ID[('PVC', 27)], Lsuc) * KLOC + 0.5          # + van đáy/lọc
h_old = hw(Qp, ID[('PVC', 27)], Lold) * KLOC
h_new = hw(Qp, ID[('PN16', 32)], Lnew) * KLOC
H_static_p = 13.30 - (-1.10)
H_pump = H_static_p + h_suc + h_old + h_new + 0.5 + 1.5      # van 1 chiều + cột áp xả tự do
h_old_if_ppr = hw(Qp, ID[('PN16', 32)], Lold) * KLOC
pump = {
    'Q_m3h': 2.0, 'z_hut_thap_nhat': -1.10, 'z_mieng_xa': 13.30, 'H_tinh_m': round(H_static_p, 2),
    'L_hut_D27_m': round(Lsuc, 2), 'L_day_D27_cu_m': round(Lold, 2), 'L_day_PPR32_moi_m': round(Lnew, 2),
    'v_D27_ms': round(vel(Qp, ID[('PVC', 27)]), 2), 'v_PPR32PN16_ms': round(vel(Qp, ID[('PN16', 32)]), 2),
    'h_hut_m': round(h_suc, 2), 'h_day_cu_m': round(h_old, 2), 'h_day_moi_m': round(h_new, 2),
    'H_can_m': round(H_pump, 1),
    'H_can_neu_thay_ca_doan_cu_bang_PPR32_m': round(H_pump - h_old + h_old_if_ppr, 1),
    'ket_luan': f'Bơm phải cho ≥ {math.ceil(H_pump + 1)} m tại 2 m³/h (≈ khái niệm 20 m). Bơm 2023 chỉ cần đẩy lên bồn cũ +8,4 '
                '(≈ 10 m tĩnh) → nhiều khả năng phải thay bơm 0,5–0,75 kW (Q 2 m³/h, H 22–25 m) – xem nhãn.',
    'thoi_gian_bom_day_bon_phut': round(1.5 / 2.0 * 60),
}

Q_day = C['water_supply']['demand']['Q_day_m3']
tank = {
    'V_bon_m3': 1.5, 'Q_ngay_m3': Q_day, 'ty_le': round(1.5 / Q_day, 3),
    'W_dieu_hoa_can_m3 (bơm tự động, n = 4 lần/h)': round(2.0 / (2 * 4), 3),
    'W_bon_toi_thieu_m3 (K = 1,3)': round(1.3 * 2.0 / (2 * 4), 3),
    'gio_du_tru_khi_mat_dien_h': round(1.5 / (Q_day / 24) * 1.0, 1),
    'phao_bat_bom_de_xuat': '+12,20 (khái niệm +11,70) → thể tích điều hòa (+12,20…+13,00) ≈ ' + str(round(0.80 * math.pi * 0.575 ** 2, 2)) +
                            ' m³, bơm chạy ≈ 25 phút/lần, ≈ 3–4 lần/ngày; phần dưới +12,20 (≈ 0,5 m³) là dự trữ khi mất điện',
    'ket_luan': 'GIỮ bồn 1 500 L (đủ điều hòa cho bơm tự động; dự trữ ≈ 13 h dùng trung bình). Không tăng bồn (tải lên khung mái + móng yếu).',
    'tran': 'ống tràn uPVC Ø42 ≥ ống vào Ø32, xả 0,56 l/s (lưu lượng bơm) – đủ; xả hở vào máng sau MANG-SAU',
    'xa_can': 'Ø27 + van ở đáy, nhập ống tràn',
}
hotw = {
    'phuong_an': 'bình nóng lạnh điện riêng từng WC (khái niệm): A, B, D, E, G 20–30 L 2,5 kW; VP 15–20 L; WC1 (T1) thêm bình mới',
    'thoi_gian_dun_30L_phut': round(30 * 4.186 * 35 / 2.5 / 60, 0),
    'ong_nong': 'PPR PN20 Ø25 (chính) / Ø20 (nhánh), bọc cách nhiệt 9 mm trong trần; chậu bếp B, D, E, G có nóng; A, VP chỉ lạnh',
    'an_toan': 'van an toàn 1 chiều (6–7 bar) + van khóa ở đầu vào lạnh từng bình; aptomat chống giật 30 mA (hệ điện)',
}
calc = {
    'cong_thuc': {
        'nha_o': 'q = 0,2·N^(1/a) + K·N (TCVN 4513:1988), a = 2,14 (q_tc 150 l/ng.ngđ), K = 0,002 (N ≤ 300); lấy min với Σq thiết bị',
        'van_phong': 'q = 0,2·α·√N, α = 1,5 (cơ quan hành chính); lấy min với Σq thiết bị',
        'ton_that': 'Hazen-Williams C = 140 (PPR), cục bộ + 30 %; đồng hồ h = S·q² (S DN15 14,4 / DN20 5,2 / DN25 2,64)',
        'duong_luong': {k: {'N': v[0], 'q_ls': v[1]} for k, v in NU.items()},
        'duong_luong_ghi_chu': 'vòi xịt và máy giặt không có riêng trong Bảng 13 → lấy như vòi lavabo / vòi chậu giặt (giả định); sen lấy N = 1 (thiên an toàn)',
    },
    'nhu_cau_ngay': {'Q_ngay_m3': Q_day, 'Q_ngay_toi_da_m3': C['water_supply']['demand']['Q_day_m3_max_occupancy'],
                     'nguon': 'khái niệm (15 người ở × 150 l + 11 VP × 15 l, +10 %)'},
    'luu_luong_tung_can': flat_calc,
    'luu_luong_nhom': {'tu_chay_T1_A_B_VP_ls': round(q_g, 3), 'sau_bom_D_E_G_ls': round(q_b, 3), 'tong_ls': round(q_tot, 3),
                       'N_tu_chay_khong_VP': round(N_g, 2), 'N_sau_bom': round(N_b, 2)},
    'ong_chinh': mains,
    'chon_ong_dung_T2_tu_chay': pipe_choice,
    'kiem_tra_ap_luc': pressure,
    'bom_tang_ap': booster,
    'bom_cap_len_bon': pump,
    'bon_mai': tank,
    'nuoc_nong': hotw,
    'T1_ap_luc': {'z_dau_sen_WC1': 2.0, 'ap_tinh_m (bồn thấp/đầy)': [round(Z_LOW - 2.0, 1), round(Z_FULL - 2.0, 1)],
                  'q_T1_ls': flat_calc['T1']['q_tt_ls'],
                  'ton_that_den_K1_m': round(h_main_g + S_MTR['DN25'] * flat_calc['T1']['q_tt_ls'] ** 2 + H_CV +
                                             hw(flat_calc['T1']['q_tt_ls'], ID[('PN10', 32)], supply_L('T1')) * KLOC +
                                             hw(flat_calc['T1']['q_tt_ls'], ID[('PVC', 34)], 7.2) * KLOC, 2),
                  'ket_luan': 'đủ (áp tại T1 tăng từ ≈ 6 m lên ≈ 10–11 m so với bồn cũ +7,35…+8,36; ống PVC cũ chịu được)'},
    'vat_lieu': 'PPR PN10 lạnh (Ø20–Ø50), PN20 nóng (Ø20–Ø25), PN16 ống bơm CB Ø32; uPVC Ø42 ống tràn; ống trên mái bọc cách nhiệt + máng che UV',
    'thu_ap': 'thử áp 1,5 × áp làm việc, ≥ 6 bar (lạnh) / 9 bar (nóng) giữ 30 phút trước khi đóng trần, ốp tường',
}
calc['lech_khai_niem'] = [
    {'muc': 'Áp lực T2 tự chảy', 'khai_niem': 'T2 6,1–7,5 m tĩnh, ≈ 4 m sau tổn thất với ĐH DN20, ống Ø25',
     'de_xuat': 'Tính đủ chuỗi (ĐH, van 1 chiều, bình NL + van an toàn, ống nóng): Ø25 + DN20 chỉ còn 0,5–2,3 m ở đầu sen khi bồn +11,70 '
                '→ dùng ống Ø32 + ĐH DN25 cho A, B, VP và phao bật bơm +12,20 → 3,1 (VP) / 3,4 (B) / 3,6 (A) m.'},
    {'muc': 'Hộp K1 tầng 2 ↔ bát sen B', 'khai_niem': 'hộp 0,15–0,60 × −9,85…−9,55 (WC B)',
     'de_xuat': 'Bát sen B trong mô hình (x 0,28–0,68 × y −9,83…−9,67) nằm trong hộp → dời vòi trộn + bát sen sang tường trục A tại x 0,80.'},
    {'muc': 'Hộp K3 tầng 2 ↔ bát sen VP', 'khai_niem': 'hộp 6,90–7,40 × −9,80…−9,48 (WC VP)',
     'de_xuat': 'Bát sen VP (x 7,02–7,42) nằm trong hộp và dưới bình NL → dời sang vách T2-W16b (x 8,0; y −9,35).'},
    {'muc': 'Hộp S-AD (K2 T3) quá chật', 'khai_niem': 'S-AD 0,125–0,33 × −4,95…−4,70 chứa thông hơi Ø60 + C-A + gas A',
     'de_xuat': 'Lõi C-A phải ở x ≥ 0,318 để cách dầm D5/1* ≈ 0,10 → ống chạm mặt hộp x 0,33; nên nới S-AD về y −4,65. C-D không đi trong S-AD (xuống trần WC D tại (0,42; −4,72)).'},
    {'muc': 'Ống đứng CB lên bồn', 'khai_niem': 'CB đi lên đúng tâm bồn (0,90; −7,50) từ +11,00 lên +13,20',
     'de_xuat': 'Lên sát thành bồn phía trục 1* tại (0,20; −7,50) rồi vào miệng bồn (0,62; −7,50; +13,32); đoạn mái ở x 0,20 dưới dầm giá GB6.'},
    {'muc': 'Cao độ ống góp CDH', 'khai_niem': 'header z 11,05', 'de_xuat': 'Mặt mái tại x 1,0 ≈ +11,01 → ống góp +11,30 trên khung bắt vào cột giá bồn; ống mái cao hơn mặt tấm 0,10.'},
    {'muc': 'Ống cấp căn B qua P1', 'khai_niem': 'C-B Ø25', 'de_xuat': 'C-B Ø32 (áp lực T2).'},
    {'muc': 'Vị trí bơm tăng áp', 'khai_niem': '(1,55; −6,45)', 'de_xuat': '(2,05; −6,30) – cụm CDH dài tới x 2,30 (vẫn cách giá GD-CN x 2,40) để bơm không nằm trên đường ống ra của các đồng hồ.'},
    {'muc': 'Ống tràn / xả cặn bồn', 'khai_niem': 'không có', 'de_xuat': 'Ø42 + Ø27 ra máng sau tại y −8,45, đi ngang +11,20 VƯỢT TRÊN 3 ống CB / C-T1 / C-B (đường ra máng nào cũng phải cắt 3 ống này).'},
    {'muc': 'Lavabo E', 'khai_niem': 'hệ thoát dời lỗ xả lavabo E về y −8,40', 'de_xuat': 'Bồn cầu E ở y −8,80…−8,40 nên chỗ y −8,40 bị chồng; cấp nước giữ lavabo ở vị trí mô hình (vách giáp server, ống chỉ ở mặt vách WC) – cần chủ nhà chốt (Q-C5).'},
    {'muc': 'Ống C1 / CB cũ 2023', 'khai_niem': 'giữ C1-D34 dưới +7,20', 'de_xuat': 'Tọa độ số hóa 2023 (0,25; −9,86) / (0,30; −9,725) nằm trên/sát dầm DM1/A → dò thực tế trước khi nối; nếu không dùng được thì chạy PPR Ø32 mới trong hộp K1.'},
    {'muc': 'Dải trần thả bếp B', 'khai_niem': 'x 3,60–6,70', 'de_xuat': 'Nối dài về x 1,90 (dải ≈ 0,6 m trên tủ bếp) để giấu ống B; hoặc ốp hộp.'},
    {'muc': 'Lỗ P2 / P3', 'khai_niem': 'P2 (0,25; −4,78), P3 (6,25; −9,65)', 'de_xuat': 'Nhóm ống cấp ở P2 (0,32–0,42; −4,72…−4,80), P3 (6,14–6,30; −9,50…−9,66): lệch ≤ 0,17 m để không cắt nhau trên mái và cách thanh đan DAN-10 ≥ 0,04.'},
]
for k in ('A', 'B', 'VP'):
    if sel[k] != DIA[k]:
        print('WARN: diameter for', k, 'calc says', sel[k], 'drawn', DIA[k])

# =================================================================== assumptions / standards / questions
assumptions = [
    'Theo khái niệm MEP 24/11 (new_concept.json): bồn 1 500 L giữ; cụm đồng hồ CDH 2 khoang trên mái cạnh bồn; bơm tăng áp chỉ cho D, E, G; '
    'ống cấp xuống qua 3 lỗ mái P1 (T1, B), P2 (A, D), P3 (E, G, VP); mỗi WC một bình nóng lạnh riêng.',
    'LỆCH KHÁI NIỆM – T2 tự chảy: tính đủ chuỗi tổn thất (đồng hồ, van 1 chiều, bình NL + van an toàn, ống nóng tới sen) thì với Ø25 + ĐH DN20 '
    'như khái niệm, đầu sen T2 chỉ còn 0,5–2,3 m khi bồn ở +11,70 (TCVN ≥ 3 m), không phải ≈ 4 m. Đề xuất 3 biện pháp rẻ: (1) ống C-A, C-B, C-VP '
    'Ø32 (khái niệm Ø25), (2) đồng hồ A, B, VP DN25 (khái niệm DN20), (3) phao bồn bật bơm ở +12,20 thay vì +11,70 → 3,1–3,6 m: đạt. '
    'D, E, G (sau bơm) giữ Ø25 + DN20.',
    'Vị trí ống trong lỗ P2/P3 lệch 0,07–0,17 m so với tâm khái niệm để các ống không cắt nhau trên mái và cách thanh đan DAN ≥ 0,04 m.',
    'Cao độ ống: T2 lạnh +6,55 / nóng +6,60 trong trần thả +6,50 (dưới đáy dầm +6,85 và dưới ống thoát T3 của khái niệm, đáy ≥ +6,64); '
    'T3 lạnh +10,00 / nóng +10,06 trong trần WC +9,80 (đáy thép mái thấp nhất ≈ +10,59); ống trên mái cao hơn mặt tấm 0,10.',
    'WC B coi như có trần thả +6,50 như các WC khác; dải trần thả bếp B của khái niệm (x 3,60–6,70) nối dài về x 1,90 (rộng ≈ 0,6 m trên tủ bếp) để giấu ống B.',
    'Tầng 3 vách ALC 100 mm: chỉ đục rãnh ĐỨNG ≤ 30 mm cho ống Ø20; ống ngang đi trong trần WC hoặc đi nổi sau lưng tủ bếp; '
    'không đục tường ngoài trục 1* / trục A tầng 3 (có giằng thép GT); dưới +8,20 dọc trục A là tường gạch chắn mái cũ (đục được).',
    'Cao độ đầu ra: van bồn cầu +0,20; lavabo +0,55; chậu bếp +0,55; vòi trộn sen +1,10; vòi máy giặt +0,50…+0,90; đầu vào/ra bình NL ở đáy bình.',
    'Giữ ống CB-D27 (bơm → +7,20) và C1-D34 (+7,20 → T1) của HS2023 nếu thử áp đạt (khái niệm); vị trí thực của 2 ống này trong góc 1*/A phải dò – '
    'tọa độ số hóa 2023 nằm trên mép dầm DM1/A.',
    'Đương lượng theo TCVN 4513:1988 Bảng 13; vòi xịt (0,33) và máy giặt (1,0) là giả định; T1 tính theo thiết bị HS2023 + bếp 16/11.',
    'Mỗi căn 2 người (tối đa 3), VP ≤ 11 người – như khái niệm; nhu cầu ngày 2,66 m³ lấy từ khái niệm.',
    'Văn phòng: mô hình không có chậu pantry → không cấp; chừa tê chờ nếu chủ nhà muốn (Q-C4).',
    'Căn A: mô hình chưa có máy giặt → chỉ chừa tê chờ + van trong trần WC A.',
]
standards = [
    'TCVN 4513:1988 – Cấp nước bên trong, tiêu chuẩn thiết kế (q tính toán, đương lượng, áp lực tự do, két nước, trạm bơm)',
    'QCVN 01:2021/BXD & QCVN 07-1:2016/BXD (hệ thống cấp nước) – tham khảo',
    'TCVN 4474:1987 – Thoát nước bên trong (ống tràn / xả cặn bồn ra hệ thoát mưa)',
    'QCVN 06:2022/BXD – PCCC (ống xuyên sàn/vách phải chèn kín chống cháy)',
    'TCVN 9206:2012 / QCVN 12:2014/BXD – điện cho bơm, bình nóng lạnh (do hệ điện thực hiện)',
    'Hướng dẫn nhà sản xuất PPR (DIN 8077/8078) và tấm ALC (đục rãnh, khoan lỗ)',
]
open_questions = [
    {'id': 'Q-C1', 'to': 'chủ nhà', 'q': 'Đồng hồ nước con của 6 căn đặt trên mái cạnh bồn (cần thang leo mái cố định) – đồng ý? Có muốn loại phát xung đọc từ xa về phòng kỹ thuật không?'},
    {'id': 'Q-C2', 'to': 'chủ nhà + thợ', 'q': 'Bơm cấp 2023 (sân sau) có đẩy được ≥ 20 m tại 2 m³/h không (xem nhãn)? Nếu không: thay bơm 0,5–0,75 kW.'},
    {'id': 'Q-C3', 'to': 'chủ nhà', 'q': 'Dời bát sen + vòi trộn căn B sang tường trục A (x 0,80) và của VP sang vách x 8,0 (vì hộp K1/K3 mở rộng chiếm chỗ bát sen trong mô hình) – đồng ý?'},
    {'id': 'Q-C4', 'to': 'chủ nhà', 'q': 'Văn phòng có cần chậu pantry không (mô hình chưa có)? Căn A có chỗ đặt máy giặt không (đã chừa tê chờ trong trần WC A)?'},
    {'id': 'Q-C5', 'to': 'chủ nhà', 'q': 'Lavabo E nằm trên vách giáp phòng server: giữ (ống chỉ trên mặt vách phía WC, chống thấm kỹ) hay dời về phía bồn cầu như hệ thoát đề xuất?'},
    {'id': 'Q-C6', 'to': 'chủ nhà', 'q': 'Ống cấp VP đi qua trần WC E và WC G; ống cấp E, G, VP chung lỗ P3 trong trần WC E – chấp nhận việc sửa chữa phải vào căn E/G?'},
    {'id': 'Q-C7', 'to': 'chủ nhà', 'q': 'WC1 tầng 1: vị trí bình nóng lạnh mới (đề xuất tường trục 1* trên khu sen) và có lắp đồng hồ riêng cho nhà chủ (DN25) không?'},
    {'id': 'Q-C8', 'to': 'KS kết cấu', 'q': 'Lõi khoan Ø40 sàn mái cũ cho C-A tại (0,318; −4,80) cách dầm D5/1* ≈ 0,10 (sát); C-B (0,44; −9,64); C-VP (7,63; −9,66) đáy sê nô – duyệt.'},
    {'id': 'Q-C9', 'to': 'thợ', 'q': 'Dò vị trí thực ống C1-D34 và CB-D27 cũ trong góc 1*/A (tọa độ 2023 rơi vào mép dầm), thử áp trước khi quyết định giữ hay thay.'},
    {'id': 'Q-C10', 'to': 'chủ nhà + trưởng nhóm MEP', 'q': 'Căn A, B, VP tự chảy chỉ đạt 3,1–3,6 m ở đầu sen (vừa đủ tối thiểu TCVN, sen yếu hơn T3) dù đã dùng Ø32 + ĐH DN25 + phao bật bơm +12,20. '
     'Muốn sen T2 mạnh như T3: chuyển 3 ống sang khoang sau bơm, khi đó bơm tăng áp phải lớn hơn (≈ 0,55 kW, Q ≈ 4,5 m³/h, H 15 m) – chọn phương án nào?'},
]

out = {
    'system': 'cap', 'status': 'de_xuat', 'date': '2026-11-24', 'basis': 'site/scene.json (mặc định) + hiện trạng 2023',
    'title': 'Đề xuất cấp nước lạnh + nóng cho mặt bằng mới T2, T3 (kèm phần nối T1 / mái)',
    'generator': '3d/work/web3d/mep/tools/dx_cap_build.py',
    'concept': 'mep/new_concept.json (khái niệm trưởng nhóm MEP 24/11/2026)',
    'assumptions': assumptions, 'calc': calc, 'standards': standards, 'open_questions': open_questions,
    'items': items,
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wrote', OUT, len(items), 'items')
print(json.dumps({'flat': flat_calc, 'groups': calc['luu_luong_nhom'], 'pipe_choice': pipe_choice}, ensure_ascii=False, indent=1))
for k, v in pressure.items():
    print(k, json.dumps(v, ensure_ascii=False))
print(json.dumps(booster, ensure_ascii=False, indent=1))
print(json.dumps(pump, ensure_ascii=False, indent=1))
print(json.dumps(mains, ensure_ascii=False))
