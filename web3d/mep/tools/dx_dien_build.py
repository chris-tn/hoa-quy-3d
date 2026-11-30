#!/usr/bin/env python3
"""dx_dien_build.py - ĐỀ XUẤT ĐIỆN cho T2 + T3 mới (+ phần T1/SITE/MÁI để đấu nối).
Đọc site/scene.json + mep/new_concept.json (+ 2023 dien/cap.json chỉ để tham chiếu id),
ghi mep/new_dien.json và in báo cáo tự kiểm tra va chạm. Không sửa file nào khác."""
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dx_dien_geom import (S, C, MEP, roof_under, roof_top, room_at, room, centroid, furn, furn_center,  # noqa: E402
                          obstacles, openings, door_swings, in_swing, inside_box, seg_samples, box_dist_xy, pip,
                          steel_members, steel_hit, mount_surfaces)

OUT = os.path.join(MEP, 'new_dien.json')
FL = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}

items = []
KEY = {}


def add(key, kind, typ, fl, flat, pts, label, circuit=None, d=None, conn=(), note='', unc=False, w=0.0):
    iid = f'dx-dien-{len(items) + 1}'
    it = {'id': iid, 'kind': kind, 'type': typ, 'fl': fl, 'flat': flat,
          'pts': [[round(float(v), 3) for v in p] for p in pts], 'd_mm': d, 'label': label,
          'connects_to': list(conn), 'circuit': circuit, 'note': note, 'uncertain': bool(unc)}
    it['_w'] = w
    it['_key'] = key
    items.append(it)
    if key:
        assert key not in KEY, key
        KEY[key] = iid
    return iid


def P(key, typ, fl, flat, x, y, z, label, circuit, conn=(), note='', unc=False, w=0.0):
    return add(key, 'point', typ, fl, flat, [[x, y, z]], label, circuit, None, conn, note, unc, w)


def t3c(x, drop=0.08):
    """cao độ đèn/đầu báo T3 dưới mái lộ (giữa các thanh đan) = mặt dưới tấm − 0,08"""
    return round(roof_under(x) - drop, 3)


# ============================================================ circuit catalogue
FLAT = {'A': 'Căn A', 'B': 'Căn B', 'VP': 'Văn phòng', 'D': 'Căn D', 'E': 'Căn E', 'G': 'Căn G'}
FCIR = {1: 'chiếu sáng', 2: 'WC (đèn + quạt hút + ổ cắm)', 3: 'ổ cắm phòng', 4: 'ổ cắm bếp + tủ lạnh + hút mùi',
        5: 'bếp từ', 6: 'bình nóng lạnh', 7: 'máy giặt', 8: 'điều hòa multi (dàn nóng mái)', 9: 'dự phòng'}
VPCIR = {1: 'chiếu sáng', 2: 'WC (đèn + quạt hút + ổ cắm)', 3: 'ổ cắm bàn làm việc', 4: 'ổ cắm phòng họp + máy in/pantry',
         6: 'bình nóng lạnh', 8: 'điều hòa multi cassette (dàn nóng mái)', 9: 'dự phòng'}
CCIR = {1: 'đèn sảnh + hành lang + lối đi T2 (cảm biến)', 2: 'đèn sảnh + hành lang + ban công T3 + phòng KT',
        3: 'đèn thang + chân thang + cửa ngõ (quang + hẹn giờ)', 4: 'SC-T2 đèn sự cố + EXIT T2 (không qua công tắc)',
        5: 'SC-T3 đèn sự cố + EXIT T3 (không qua công tắc)', 6: 'SC-THANG đèn sự cố + EXIT thang/sân (không qua công tắc)',
        7: 'server – ổ UPS đường 1', 8: 'server – ổ đường 2 / thiết bị mạng + camera', 9: 'máy lạnh phòng server',
        10: 'bơm tăng áp T3', 11: 'ổ cắm mái + phòng KT (bảo trì)', 12: 'ổ cắm sảnh T2/T3 (vệ sinh)',
        13: 'dự phòng tủ báo cháy trung tâm (PA3)', 14: 'dự phòng inverter pin mặt trời (chưa chốt)', 15: 'dự phòng'}


def fc(f, n):
    nm = (VPCIR if f == 'VP' else FCIR)[n]
    return f'DB-{f}/{n} – {nm}'


def cc(n):
    return f'TĐ-C/{n} – {CCIR[n]}'


# ============================================================ boards / meters (positions)
DB = {
    'A': dict(fl='T2', c=(7.50, -0.205, 5.10), box=[[7.35, -0.26, 4.85], [7.65, -0.15, 5.35]],
              where='tường đông T2-W02 (trục C) trong căn A, cách cửa căn 2,4 m',
              why='vị trí khái niệm (7,92; −2,00) nằm trong ô cửa sổ CS-A2 (y −2,50…−1,45, bệ +4,80); quanh cửa D-T2-01 chỉ có đầu tường 0,20/0,15 m'),
    'B': dict(fl='T2', c=(7.97, -6.25, 5.10), box=[[7.915, -6.40, 4.85], [8.025, -6.10, 5.35]],
              where='tường T2-W16a (x 8,025) phía căn B',
              why='vị trí khái niệm (7,97; −5,65) nằm sau cánh cửa D-T2-05 khi mở (cánh dọc x 7,76 tới y −5,79, khe 0,15 m)'),
    'VP': dict(fl='T2', c=(8.18, -6.60, 5.10), box=[[8.125, -6.75, 4.85], [8.235, -6.45, 5.35]],
               where='tường ALC T2-W16a (x 8,125) phía văn phòng, giữa bàn VP-ban-1 và chậu cây',
               why='vị trí khái niệm (10,70; −5,22) là vách kính T2-W22 – không gắn tủ được'),
    'D': dict(fl='T3', c=(6.75, -3.595, 8.70), box=[[6.60, -3.65, 8.45], [6.90, -3.54, 8.95]],
              where='tường T3-W12 phía căn D, trái cửa cu_3 (giữ vị trí khái niệm)',
              why='trùng đầu phải kệ TV D-ke-tv (x 5,60–6,95): thu kệ về x ≤ 6,50 hoặc dời tủ sang tường T3-W22 phía bếp'),
    'E': dict(fl='T3', c=(5.35, -5.105, 8.70), box=[[5.20, -5.16, 8.45], [5.50, -5.05, 8.95]],
              where='tường T3-W10 phía căn E, phía chốt khóa cửa cu_2 (giữ vị trí khái niệm)', why=''),
    'G': dict(fl='T3', c=(10.70, -5.105, 8.85), box=[[10.55, -5.16, 8.60], [10.85, -5.05, 9.10]],
              where='tường T3-W04 phía căn G, giữa cửa sổ WG-PK và cột thép C11',
              why='x 10,80 (khái niệm) chạm cột thép C11 (x 10,94–11,06); dời 0,10 m và nâng tâm lên +1,65 để cụm công tắc cửa nằm ngay dưới tủ'),
}
KT_BOX = [[6.76, -6.80, 8.35], [6.96, -6.00, 9.25]]
C_BOX = [[6.76, -7.45, 8.45], [6.94, -6.95, 9.05]]
TCT_BOX = [[19.95, -5.85, 0.45], [20.20, -5.25, 1.55]]
KDIEN = (7.76, -5.45)
RNG = (16.00, -4.20)
PAC = {'P-AC1': (3.25, -4.62), 'P-AC2': (3.25, -5.38), 'P-AC3': (6.40, -4.30)}   # P-AC3 dời từ (6,20; −4,45): cách giằng mái GM1 chỉ 0,035 m (mặt bằng)

# ============================================================ SITE: supply, metering, earthing, charging
add('TCT', 'box', 'hop_cong_to', 'SITE', 'Khu chung', TCT_BOX,
    'TCT – Tủ công tơ EVN 3 pha + tủ tổng (IP54) trên trụ cổng TRU-GRANITE-2',
    'TCT', None, ('dien-56', 'TĐ-KT', 'coc-TCT'),
    'Ngăn EVN: công tơ 3 pha 10(100) A (EVN niêm phong, đọc từ vỉa hè). Ngăn chủ nhà: MCCB 3P 100A Icu ≥ 10 kA; SPD 3P+N '
    'Imax 20 kA Up ≤ 1,5 kV; MCB 2P 63A + RCCB 2P 63A 300 mA loại S → TĐT-T1; MCCB 3P 80A → TĐ-KT; RCBO 1P+N 25A 30 mA '
    '+ timer + công tơ con → ổ sạc xe; thanh N, PE; nối cọc tiếp địa. Hộp đặt âm mặt trụ phía vỉa hè (trụ 0,30 sâu – thợ đá '
    'khoét), cửa có khóa; EVN chốt vị trí cuối cùng.', unc=True)
P('CT-EVN', 'cong_to', 'SITE', 'Khu chung', 20.12, -5.70, 1.20, 'Công tơ EVN 3 pha 10(100)A', 'TCT – đầu nguồn',
  ('TCT',), 'EVN cấp + niêm phong; hợp đồng 3 pha 40 kVA', True)
P('SPD-TCT', 'chong_set_lan_truyen', 'SITE', 'Khu chung', 20.12, -5.40, 0.80, 'Chống sét lan truyền SPD 3P+N (Iimp/Imax 20 kA)',
  'TCT – sau MCCB tổng', ('TCT',))
P('CT-SAC', 'cong_to', 'SITE', 'Khu chung', 20.12, -5.40, 1.20, 'Công tơ con sạc xe 1 pha + RCBO 25A 30 mA + timer',
  'TCT/3 – sạc xe', ('TCT',), 'tiền điện sạc thu theo công tơ con (hoặc gộp vào chung)')
P('coc-TCT', 'coc_tiep_dia', 'SITE', 'Khu chung', 19.45, -5.90, -0.80,
  'Cọc tiếp địa L63×6 dài 2,4 m ×3 (R ≤ 4 Ω) + hố kiểm tra', 'PE', ('TCT',),
  'TT: R_A × IΔn ≤ 50 V. Dây PE Cu 16 mm² về thanh PE TCT; đo R sau thi công, thêm cọc nếu > 4 Ω', w=0)
add('r-pe', 'pipe', 'day_tiep_dia', 'SITE', 'Khu chung', [[19.45, -5.90, -0.80], [19.95, -5.70, -0.80], [20.05, -5.55, 0.45]],
    'Dây tiếp địa Cu 1×16 (cọc → thanh PE TCT)', 'PE', 16, ('coc-TCT', 'TCT'))
add('r-evn', 'pipe', 'cap_vao_evn', 'SITE', 'Khu chung', [[20.70, -5.55, 1.00], [20.20, -5.55, 1.00]],
    'Cáp vào EVN 3 pha (ngành điện thi công từ trụ/ hộp phân phối vỉa hè)', 'EVN', 32, ('TCT',),
    'tuyến cáp EVN chưa biết (dò trụ hạ thế gần nhất); hiện hữu 1 pha 2×10 vào nhà chủ phải cắt chuyển về TCT', True)
add('r-sub-ngam', 'pipe', 'cap_ngam', 'SITE', 'Khu chung',
    [[20.05, -5.40, 0.45], [20.05, -5.40, -1.20], [19.60, -4.75, -1.20], [16.00, -4.75, -1.20], [RNG[0], RNG[1], -1.20]],
    'Cáp tổng cho thuê Cu/XLPE/PVC 4×25 + E16 trong HDPE gân Ø65, sâu 0,6 m dưới mặt sân', 'TCT/2 → TĐ-KT (3P 80A)', 65,
    ('TCT', 'R-NGOAI'), 'mương chung với ống chờ internet Ø32; cắt qua bồn hoa chân cổng BON-CHAN-CONG (thu theo PCCC FX21); '
    'băng báo cáp ở 0,3 m', w=0)
add('r-t1-ngam', 'pipe', 'cap_ngam', 'SITE', 'Nhà chủ',
    [[20.05, -5.30, 0.45], [20.05, -5.30, -1.00], [19.60, -4.65, -1.00], [11.70, -4.65, -1.00], [11.70, -4.65, -0.30],
     [11.05, -4.70, -0.25], [7.30, -5.10, -0.10], [7.18, -5.06, -0.10], [7.18, -5.06, 1.20]],
    'Cáp nhà chủ Cu/PVC 2×16 + E16 (HDPE Ø40) TCT → TĐT-T1', 'TCT/1 → TĐT-T1 (2P 63A)', 40, ('TCT', 'dien-56'),
    'chung mương với cáp cho thuê tới hiên, rồi âm nền hiên + nền phòng khách (đục rãnh ≈ 4 m). Nếu dò được ống luồn cáp '
    'vào cũ (2×10, 2023) thì luồn cáp mới qua ống cũ, không đục nền', True)

# charging (PCCC ĐC-20 / FX20 zone 15,6–19,6 × −2,62…−1,0; ≥ 2 m from stair foot)
add('r-sac', 'pipe', 'cap_ngam', 'SITE', 'Khu chung',
    [[20.05, -5.20, 0.45], [20.05, -5.20, -1.00], [19.60, -4.55, -1.00], [19.60, -1.10, -1.00], [16.60, -1.10, -1.00]],
    'Cáp sạc xe Cu/PVC 2×4 + E4 (HDPE Ø32) TCT → trụ ổ sạc', 'TCT/3 – sạc xe (RCBO 25A 30 mA + timer)', 32,
    ('TCT', 'SAC-1', 'SAC-2', 'SAC-3'), 'băng qua lối lát cổng → hiên (y −4,5…−2,7): luồn ống dưới gạch', True)
for i, x in enumerate((16.60, 17.60, 18.60), 1):
    P(f'SAC-{i}', 'o_cam_sac_xe', 'SITE', 'Khu chung', x, -1.05, 0.35,
      'Ổ cắm sạc xe máy điện ngoài trời IP55 16A, nắp tự đóng, trên trụ thấp +1,00', 'TCT/3 – sạc xe',
      ('r-sac',), 'khu xe FX20 (PCCC ĐC-20): cách chân thang ≥ 2 m, không trên lối thoát; biển cấm sạc trong nhà', True, 800)

# ============================================================ R-NGOAI riser + T3 corridor tray + tech-room boards
add('R-NGOAI', 'riser', 'truc_cap', 'SITE', 'Khu chung', [[RNG[0], RNG[1], -1.20], [RNG[0], RNG[1], 10.40]],
    'Trục cáp ngoài R-NGOAI: 2 ống thép mạ kẽm Ø50 (cáp 4×25+E16; internet/ camera) + 1 ống Ø25 (đèn thang)', 'TCT/2 + mạng', 50,
    ('r-sub-ngam', 'r-tray', 'r-th-ngoai'),
    'ốp ngoài mép dầm biên tại góc x 15,90/y −4,10: x 16,00 (khái niệm 15,95 chạm dầm thép DB2 mặt ngoài x 15,94). '
    'Nếu làm PCCC FX02/FX03 (ban công/lối đi ra x ≈ 16,20) thì dời trục ra x ≈ 16,30 hoặc đi trong mép console mới', True)
add('r-tray', 'pipe', 'mang_cap', 'T3', 'Khu chung',
    [[RNG[0], RNG[1], 10.40], [15.70, -4.25, 10.40], [8.10, -4.25, 10.40]],
    'Máng cáp sơn tĩnh điện 100×50 có nắp, trần hành lang T3 +10,40, y −4,25 (dưới DN-4; cách tuyến ống gas G/VP/SV của khái niệm ở y −4,40…−4,45 ≥ 0,15 m)', 'TCT/2 + TĐ-C + mạng', 100,
    ('R-NGOAI', 'r-sub-kt'), 'chứa: cáp 4×25+E16, cáp TĐ-KT → DB-G, mạch chung T3, cáp mạng, cáp điều hòa G; vách ngăn điện/mạng')
add('r-sub-kt', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[8.10, -4.25, 10.40], [8.10, -4.25, 10.55], [7.30, -4.70, 10.55], [7.30, -5.15, 10.55], [6.90, -5.15, 10.55],
     [6.90, -6.00, 10.55], [6.86, -6.00, 9.25]],
    'Cáp 4×25+E16 vào TĐ-KT: nâng +10,55 vượt trên ống gas G/VP/SV (+10,30), xuyên T3-W16 trên cửa phòng KT (ống lồng + chèn chống cháy)', 'TCT/2 → TĐ-KT', 50,
    ('r-tray', 'TĐ-KT'))
add('TĐ-KT', 'box', 'hop_cong_to', 'T3', 'Khu chung', KT_BOX,
    'TĐ-KT – Tủ tổng cho thuê + 7 công tơ con (phòng KT, tường T3-W15)', 'TCT/2 (3P 80A)', None,
    ('r-sub-kt', 'TĐ-C', 'DB-A', 'DB-B', 'DB-VP', 'DB-D', 'DB-E', 'DB-G'),
    'Tủ composite/ thép 800×900×200: MCCB 3P 80A vào; 7 công tơ điện tử 1 pha 10(60)A có kiểm định (cổng RS485/ Wi-Fi tùy chọn); '
    'ra 6 × RCBO 2P 40A 300 mA loại S (bảo vệ chạm vỏ cho hệ TT + cáp nhánh) → tủ căn; RCBO 2P 32A 300 mA S → TĐ-C. '
    'DỜI so với khái niệm (6,82; −5,75): chỗ đó bị cánh cửa phòng KT (mở vào, bản lề 6,86/−5,05, cánh 0,84) đập vào khi mở.')
for i, (f, ph) in enumerate((('A', 'L2'), ('B', 'L2'), ('VP', 'L3'), ('D', 'L2'), ('E', 'L3'), ('G', 'L1'), ('CHUNG', 'L3'))):
    P(f'CT-{f}', 'cong_to', 'T3', 'Khu chung', 6.92, -6.08 - i * 0.105, 9.05,
      f'Công tơ con {f if f != "CHUNG" else "dùng chung"} 1 pha 10(60)A (pha {ph})',
      f'TĐ-KT/{f} ({ph})', ('TĐ-KT',), 'người thuê được xem chỉ số (cửa tủ có ô kính / đọc từ xa)')
add('TĐ-C', 'box', 'tu_dien_chung', 'T3', 'Khu chung', C_BOX,
    'TĐ-C – Tủ điện dùng chung 18 module (cạnh TĐ-KT)', 'TĐ-KT/CHUNG (RCBO 2P 32A 300 mA S, Cu 2×6+E6)', None,
    ('TĐ-KT',), 'MCB 2P 32A tổng; 15 mạch theo bảng tính TĐ-C; nhãn đỏ "KHÔNG CẮT" cho 3 mạch đèn sự cố')
add('K-DIEN-hop', 'box', 'hop_ky_thuat_dien', 'T3', 'Khu chung', [[7.68, -5.53, 7.20], [7.84, -5.37, 10.00]],
    'Hộp gen điện K-DIEN 0,16 × 0,16 (thép/ALC) – phòng KT, cạnh khung cửa', 'TĐ-KT → T2', None, ('K-DIEN',),
    'DỜI từ (7,06; −5,36) (khái niệm): chỗ cũ nằm trong vùng quét cánh cửa phòng KT; chỗ mới cách bản lề 0,98 > 0,84')
add('K-DIEN', 'riser', 'ong_cho', 'T3', 'Khu chung', [[KDIEN[0], KDIEN[1], 6.75], [KDIEN[0], KDIEN[1], 10.00]],
    'K-DIEN: 3 ống HDPE/uPVC Ø50 xuyên sàn mái cũ (khoan rút lõi Ø60 ×3, chèn chống cháy)', 'TĐ-KT/A, B, VP + TĐ-C/1, 4, 12 + mạng',
    50, ('K-DIEN-hop', 'r-t2-a', 'r-t2-b', 'r-t2-vp', 'r-t2-chung', 'r-dh-t2'),
    'ống 1: cáp 3 căn 2×10+E10; ống 2: 3 cáp điều hòa A/B/VP 2×4+E4 đi ngược lên mái + mạch chung T2; ống 3: mạng/camera '
    '+ dự phòng báo cháy PA3. Lõi khoan trong dải sê nô cũ (x 6,80–8,10) – KS kết cấu duyệt')
add('r-t3-kdien', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[6.86, -6.00, 9.25], [6.90, -6.00, 10.00], [6.90, -5.45, 10.00], [KDIEN[0], KDIEN[1], 10.00]],
    'Cáp TĐ-KT/TĐ-C → K-DIEN (+10,00, trên đầu cửa)', 'TĐ-KT/A, B, VP; TĐ-C/1, 4, 12', 50, ('TĐ-KT', 'K-DIEN'))

# ============================================================ T2 distribution routes
Z2 = 6.75
add('r-t2-b', 'pipe', 'tuyen_day', 'T2', 'Căn B',
    [[KDIEN[0], KDIEN[1], Z2], [7.97, -5.80, Z2], [7.97, -6.25, Z2], [7.97, -6.25, 5.35]],
    'Cáp căn B Cu/PVC 2×10 + E10 (ống Ø32 nổi sát trần/ trong phào)', 'TĐ-KT/B → DB-B', 32, ('K-DIEN', 'DB-B'))
add('r-t2-vp', 'pipe', 'tuyen_day', 'T2', 'Văn phòng',
    [[KDIEN[0], KDIEN[1], Z2], [8.00, -5.60, Z2], [8.30, -5.60, Z2], [8.30, -6.60, Z2], [8.18, -6.60, Z2], [8.18, -6.60, 5.35]],
    'Cáp VP Cu/PVC 2×10 + E10 – qua lối vào căn B 0,3 m, xuyên T2-W16a vào trần VP', 'TĐ-KT/VP → DB-VP', 32,
    ('K-DIEN', 'DB-VP'), 'đoạn 0,3 m đi trong trần lối vào căn B (ống kín, không hộp nối)')
add('r-t2-a', 'pipe', 'tuyen_day', 'T2', 'Căn A',
    [[KDIEN[0], KDIEN[1], Z2], [7.76, -4.90, Z2], [7.85, -4.80, Z2], [7.85, -2.50, Z2], [7.85, -0.45, Z2], [7.50, -0.45, Z2],
     [7.50, -0.26, Z2], [7.50, -0.26, 5.35]],
    'Cáp căn A Cu/PVC 2×10 + E10: dưới dầm DM1/B qua T2-W05d → trần sảnh → qua T2-W11 → trần khách A', 'TĐ-KT/A → DB-A', 32,
    ('K-DIEN', 'DB-A'), 'đoạn 0,35 m trong trần lối vào căn B; chui dưới dầm (đáy +6,85) ở +6,75')
add('r-t2-chung', 'pipe', 'tuyen_day', 'T2', 'Khu chung',
    [[KDIEN[0], KDIEN[1], 6.78], [7.70, -4.90, 6.78], [7.40, -4.60, 6.78], [7.90, -4.30, 6.78], [15.55, -4.30, 6.78],
     [15.55, -9.30, 6.78]],
    'Trục mạch chung T2 (đèn, sự cố, ổ cắm, camera) – ống Ø25 dưới dầm thép sàn T3', 'TĐ-C/1, 4, 12, 8', 25,
    ('K-DIEN',), 'hành lang/lối đi T2 không có trần: ống thép/ PVC sơn kẹp dưới đáy dầm DP (+6,95)')
add('r-dh-t2', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[KDIEN[0], KDIEN[1], 10.00], [7.76, -5.20, 10.10], [7.40, -5.15, 10.10], [7.40, -4.80, 10.10], [6.40, -4.50, 10.10],
     [6.40, -4.30, 10.10], [6.40, -4.30, 11.40]],
    'Cáp điều hòa A, B, VP (3 × 2×4+E4) từ tủ căn → ngược K-DIEN → sảnh T3 → xuyên mái P-AC3', 'DB-A/8, DB-B/8, DB-VP/8', 40,
    ('K-DIEN', 'P-AC3'), 'đoạn T2 đi song song cáp cấp nguồn từng căn (ống riêng)')
# T3 feeders
add('r-t3-d', 'pipe', 'tuyen_day', 'T3', 'Căn D',
    [[6.90, -5.15, 10.20], [6.95, -4.60, 10.20], [6.75, -3.75, 10.20], [6.75, -3.60, 10.20], [6.75, -3.60, 8.95]],
    'Cáp căn D Cu/PVC 2×10 + E10 qua trần sảnh T3, xuyên T3-W12 trên cửa', 'TĐ-KT/D → DB-D', 32, ('TĐ-KT', 'DB-D'))
add('r-t3-e', 'pipe', 'tuyen_day', 'T3', 'Căn E',
    [[6.95, -4.60, 10.25], [5.75, -4.60, 10.25], [5.75, -5.15, 10.25], [5.35, -5.15, 10.25], [5.35, -5.15, 8.95]],
    'Cáp căn E Cu/PVC 2×10 + E10 qua trần sảnh, xuyên T3-W11', 'TĐ-KT/E → DB-E', 32, ('TĐ-KT', 'DB-E'))
add('r-t3-g', 'pipe', 'tuyen_day', 'T3', 'Căn G',
    [[10.70, -4.25, 10.40], [10.70, -4.25, 10.08], [10.70, -5.12, 10.08], [10.70, -5.12, 9.10]],
    'Cáp căn G Cu/PVC 2×10 + E10 rời máng hành lang, hạ +10,08 (dưới ống gas G-G +10,30), xuyên T3-W04', 'TĐ-KT/G → DB-G', 32, ('r-tray', 'DB-G'))
add('r-c-t3', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[6.85, -6.95, 9.05], [6.95, -6.95, 10.62], [6.95, -5.20, 10.62], [7.38, -5.15, 10.62], [7.38, -4.70, 10.62],
     [8.18, -4.25, 10.62], [8.18, -4.25, 10.40]],
    'Mạch chung T3 từ TĐ-C → máng hành lang (đèn, sự cố, bơm, ổ mái, camera)', 'TĐ-C/2, 3, 5, 6, 10, 11', 32, ('TĐ-C', 'r-tray'))
add('r-dh-sv', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[6.85, -6.95, 9.05], [6.90, -6.95, 10.30], [6.90, -5.45, 10.30], [8.78, -5.45, 10.30], [8.78, -5.45, 9.40],
     [8.75, -5.08, 9.40]],
    'Cáp máy lạnh server Cu/PVC 2×2,5+E (ống Ø20 nổi trên cao)', 'TĐ-C/9', 20, ('TĐ-C', 'dc-SV'))
# T3 AC feeders
add('r-dh-d', 'pipe', 'tuyen_day', 'T3', 'Căn D',
    [[6.75, -3.60, 8.95], [6.75, -3.60, 10.40], [3.25, -3.60, 10.40], [3.25, -4.62, 10.40], [3.25, -4.62, 11.25]],
    'Cáp điều hòa D Cu/PVC 2×4+E4 dưới mái (máng ốp chung ống gas G-D) → P-AC1', 'DB-D/8', 25, ('DB-D', 'P-AC1'))
add('r-dh-e', 'pipe', 'tuyen_day', 'T3', 'Căn E',
    [[5.35, -5.12, 8.95], [5.35, -5.15, 10.40], [3.25, -5.38, 10.40], [3.25, -5.38, 11.25]],
    'Cáp điều hòa E Cu/PVC 2×4+E4 dưới mái → P-AC2', 'DB-E/8', 25, ('DB-E', 'P-AC2'))
add('r-dh-g', 'pipe', 'tuyen_day', 'T3', 'Căn G',
    [[10.70, -5.12, 9.10], [10.78, -5.12, 10.08], [10.78, -4.25, 10.08], [10.78, -4.25, 10.40], [6.60, -4.25, 10.40],
     [6.40, -4.30, 10.40], [6.40, -4.30, 11.40]],
    'Cáp điều hòa G Cu/PVC 2×4+E4 trong máng hành lang → P-AC3', 'DB-G/8', 25, ('DB-G', 'P-AC3'))
for k, (x, y) in PAC.items():
    add(k, 'riser', 'ong_cho', 'MAI', 'Khu chung', [[x, y, roof_under(x) - 0.30], [x, y, roof_top(x) + 0.15]],
        f'Xuyên mái {k} (chụp chống thấm, khái niệm) – ống luồn cáp điều hòa đi chung ống gas', 'xuyên mái', 50, (),
        'P-AC2 nằm ngay dưới dàn nóng CN-B (x 2,50–3,30, y −5,55…−5,25) – xem câu hỏi' if k == 'P-AC2' else '')

# ============================================================ ROOF items
ROOF_Z = 11.85
for k, (x, y, fl_) in {'CN-A': (3.40, -4.80, 'Căn A'), 'CN-D': (4.40, -4.80, 'Căn D'), 'CN-VP': (5.36, -4.80, 'Văn phòng'),
                       'CN-B': (3.40, -5.40, 'Căn B'), 'CN-E': (4.40, -5.40, 'Căn E'), 'CN-G': (5.36, -5.40, 'Căn G'),
                       'CN-SV': (6.36, -4.80, 'Khu chung')}.items():
    cir = {'CN-A': fc('A', 8), 'CN-B': fc('B', 8), 'CN-VP': fc('VP', 8), 'CN-D': fc('D', 8), 'CN-E': fc('E', 8),
           'CN-G': fc('G', 8), 'CN-SV': cc(9)}[k]
    P(f'cl-{k}', 'cau_dao_cach_ly', 'MAI', fl_, x, y, ROOF_Z, f'Cầu dao cách ly 2P 20A IP65 cạnh dàn nóng {k}', cir,
      ('r-mai-trunk',), 'bắt khung giá GD-CN; dàn nóng multi nhận nguồn trực tiếp, dàn lạnh lấy nguồn + tín hiệu qua cáp liên kết'
      if k != 'CN-SV' else 'giá nối dài 1 ô (khái niệm) – máy đơn: đấu nguồn theo NSX (dàn lạnh hoặc dàn nóng)',
      k == 'CN-SV')
add('r-mai-trunk', 'pipe', 'tuyen_day', 'MAI', 'Khu chung',
    [[6.40, -4.30, 11.45], [5.95, -4.45, 11.45], [5.45, -4.55, 11.50], [5.45, -5.10, 11.50], [2.45, -5.10, 11.45]],
    'Ống thép mạ kẽm/ HDPE chống UV Ø40 trên mặt mái (chân đỡ, không khoan tấm ALC): cáp điều hòa A, B, VP, G, SV + bơm + ổ mái',
    'DB-A/8, DB-B/8, DB-VP/8, DB-G/8, TĐ-C/9, 10, 11', 40, ('P-AC3',),
    'đi trong khe 0,30 m giữa 2 hàng dàn nóng (y −5,10), sau lưng dàn; rẽ ra cầu dao từng máy')
add('r-mai-d', 'pipe', 'tuyen_day', 'MAI', 'Căn D',
    [[3.25, -4.62, 11.25], [3.40, -4.58, 11.45], [4.40, -4.58, 11.45], [4.40, -4.80, 11.75]],
    'Cáp điều hòa D trên mái P-AC1 → cầu dao CN-D', 'DB-D/8', 25, ('P-AC1', 'cl-CN-D'))
add('r-mai-e', 'pipe', 'tuyen_day', 'MAI', 'Căn E',
    [[3.25, -5.38, 11.25], [3.40, -5.15, 11.45], [4.40, -5.15, 11.45], [4.40, -5.40, 11.75]],
    'Cáp điều hòa E trên mái P-AC2 → cầu dao CN-E', 'DB-E/8', 25, ('P-AC2', 'cl-CN-E'))
add('r-mai-bta', 'pipe', 'tuyen_day', 'MAI', 'Khu chung',
    [[2.45, -5.10, 11.45], [2.20, -5.70, 11.30], [1.55, -6.30, 11.25], [1.55, -6.45, 11.10]],
    'Cáp bơm tăng áp Cu/PVC/PVC 2×2,5+E (ống chống UV Ø20)', 'TĐ-C/10', 20, ('r-mai-trunk', 'BTA'))
P('BTA', 'bom_tang_ap', 'MAI', 'Khu chung', 1.55, -6.45, 11.10,
  'Bơm tăng áp T3 0,25–0,37 kW (biến tần/ điện tử) + rơ le áp – đầu cấp nguồn IP65', cc(10), ('r-mai-bta',),
  'theo khái niệm (BTA-T3 cạnh bồn, phục vụ D, E, G); RCBO 16A 30 mA tại TĐ-C; công tắc áp + chống chạy khô có sẵn trên bơm', w=370)
P('OC-MAI', 'o_cam', 'MAI', 'Khu chung', 2.35, -5.45, 11.65, 'Ổ cắm bảo trì mái IP66 16A (nắp tự đóng) đầu thanh giá GD-CN',
  cc(11), ('r-mai-trunk',), w=500)
P('PHAO', 'phao_dien', 'MAI', 'Khu chung', 1.15, -7.25, 13.22,
  'Phao điện bồn mái + bộ phát KHÔNG DÂY (433 MHz) trên nắp bồn – điều khiển bơm cấp T1', cc(11), ('r-mai-phao', 'BOM-T1'),
  'không kéo dây phao qua K1 (hộp K1 đã chật: ống xí, xám, thông hơi, CB, cấp T1, cấp B, gas B); bộ thu + rơ le ở hộp điều khiển '
  'bơm T1. Nếu chủ nhà muốn có dây: ống Ø20 tại (0,33; −9,64) trong K1 – thợ đo lại hộp', True, 10)
add('r-mai-phao', 'pipe', 'tuyen_day', 'MAI', 'Khu chung',
    [[1.55, -6.45, 11.10], [1.55, -6.55, 11.10], [1.40, -6.55, 11.60], [1.40, -6.90, 11.60], [1.30, -7.05, 11.60],
     [1.30, -7.05, 13.10], [1.15, -7.25, 13.22]],
    'Dây nguồn bộ phát phao (2×1,5, ống chống UV Ø20) rẽ từ cáp bơm tăng áp, vượt dầm giá bồn GB5 ở +11,60, men thân bồn',
    cc(11), 20, ('BTA', 'PHAO'), unc=True)
add('r-pv', 'pipe', 'ong_cho', 'MAI', 'Khu chung',
    [[10.40, -7.20, 11.25], [6.90, -5.60, 11.47], [6.40, -4.40, 11.45], [6.40, -4.30, 11.45]],
    'DỰ PHÒNG: ống chờ cáp DC pin mặt trời (mái G → P-AC3 → máng → phòng KT)', cc(14), 32, ('P-AC3', 'PV-INV'),
    'pin mặt trời chưa chốt – thiết kế riêng (cầu dao DC, chống sét DC, ngắt khẩn)', True)

# ============================================================ T1 (connections only)
add('TĐT-T1', 'box', 'tu_dien_tong', 'T1', 'Nhà chủ', [[7.05, -5.12, 1.20], [7.30, -5.00, 1.80]],
    'TĐT-T1 hiện hữu (dien-56) – GIỮ, đổi nguồn vào từ TCT (2×16), bổ sung mạch', 'TCT/1 (2P 63A)', None,
    ('dien-56', 'r-t1-ngam'),
    'thêm: RCBO 20A 30 mA bình NL WC1; MCB 6A 2 đèn sự cố nhà chủ (không qua công tắc); ổ thiết bị truyền tin báo cháy '
    '(nếu PC07 yêu cầu). Bỏ nhánh 25A 1P+N (2×6) đi "TĐ tầng 2" 2023 (dien-107) – T2 nay của người thuê. Tủ T1 2023 chưa có '
    'RCD: nên thay MCB tổng bằng RCBO/ thêm RCD 30 mA cho ổ cắm, WC (chủ nhà quyết)', True)
P('NL-WC1', 'dau_noi_binh_nl', 'T1', 'Nhà chủ', 1.80, -8.24, 2.35,
  'Đầu nối cố định IPX4 bình nóng lạnh MỚI WC1 (+2,35, trên vùng 1)', 'TĐT-T1 – bình NL WC1 (RCBO 20A 30 mA, 2×4+E)',
  ('dien-53', 'cap-39'), 'WC1 mất nước nóng từ bình WC3 cũ (khái niệm Q11) → bình 20–30 L treo tường y −8,2 trên khu sen; '
  'đặt trên tường y −8,2 đoạn x 1,10–1,95 (giữa cửa sổ S6-WC1 và cửa D-WC1), ngoài khu sen; dùng lại CB/công tắc dien-53 ngoài cửa WC1', True, 2500)
add('r-wc1-nl', 'pipe', 'tuyen_day', 'T1', 'Nhà chủ',
    [[2.87, -9.27, 1.20], [2.87, -9.27, 2.95], [1.80, -8.40, 2.95], [1.80, -8.24, 2.95], [1.80, -8.24, 2.35]],
    'Dây bình NL WC1 Cu 2×4+E (ống Ø20, trên trần thả WC1 +2,80)', 'TĐT-T1 – bình NL WC1', 20, ('dien-53', 'NL-WC1'), unc=True)
P('BOM-T1', 'tu_dieu_khien_bom', 'T1', 'Nhà chủ', 1.30, -8.08, 1.50,
  'Hộp điều khiển bơm cấp lên bồn + bộ thu phao không dây (phao bồn mái) + phao chống cạn bể ngầm', 'TĐT-T1 – bơm cấp (công tơ EVN – nhà chủ)',
  ('cap-14', 'PHAO'), 'bơm 2023 (cap-14) – khái niệm: cần cột áp ≥ 20 m @ 2 m³/h; nếu thay bơm 0,75 kW: MCB 16A + rơ le nhiệt', True, 750)
P('EL-T1-1', 'den_su_co', 'T1', 'Nhà chủ', 4.40, -7.55, 3.45, 'Đèn chiếu sáng sự cố LED pin ≥ 120 phút – hành lang nhà chủ',
  'TĐT-T1 – SC-T1 (MCB 6A, không qua công tắc)', ('TĐT-T1',), 'hồ sơ PCCC: "nhà chủ T1 (hành lang, cửa chính) 2" – chưa có tọa độ', True, 3)
P('EL-T1-2', 'den_su_co', 'T1', 'Nhà chủ', 10.95, -4.98, 2.60, 'Đèn chiếu sáng sự cố LED pin ≥ 120 phút – cạnh cửa chính (ốp mặt cột 3/B)',
  'TĐT-T1 – SC-T1 (MCB 6A, không qua công tắc)', ('TĐT-T1',), 'như trên', True, 3)
P('FCOM', 'o_cam', 'T1', 'Nhà chủ', 7.42, -5.02, 1.20, 'Ổ cắm riêng + UPS nhỏ cho thiết bị truyền tin báo cháy (CHỈ khi PC07 yêu cầu)',
  'TĐT-T1 – truyền tin (MCB 6A)', ('TĐT-T1',), 'PCCC 2.1: chỉ bắt buộc nếu là "cơ sở" (hạn 01/7/2027)', True, 30)

# ============================================================ EMERGENCY / EXIT / detectors (PCCC dossier)
EL = [  # (key, fl, flat, x, y, z, circuit no, label-suffix, note, unc)
    ('EL-T2-1', 'T2', 9.80, -4.55, 6.85, 4, 'hành lang T2', 'dưới đáy dầm DP5 (treo)'),
    ('EL-T2-2', 'T2', 13.40, -4.55, 6.85, 4, 'hành lang T2', ''),
    ('EL-T2-3', 'T2', 15.45, -6.60, 6.85, 4, 'lối đi T2-14', ''),
    ('EL-T2-4', 'T2', 7.35, -4.90, 6.10, 4, 'sảnh T2 (trên cửa D-T2-05)', ''),
    ('EL-T3-1', 'T3', 9.90, -4.50, 9.70, 5, 'hành lang T3', 'ty treo từ mái/ tay đỡ tường T3-W04'),
    ('EL-T3-2', 'T3', 13.50, -4.50, 9.70, 5, 'hành lang T3', 'ty treo từ mái/ tay đỡ tường T3-W04'),
    ('EL-T3-3', 'T3', 15.45, -6.60, 9.70, 5, 'ban công T3-12', 'treo từ xà mái'),
    ('EL-T3-4', 'T3', 7.00, -4.20, 9.70, 5, 'sảnh T3', 'ty treo từ mái'),
    ('EL-TH-1', 'T2', 16.35, -7.45, 6.10, 6, 'chiếu tới T2', 'tay đỡ thép bắt trụ TH1, IP65'),
    ('EL-TH-2', 'T2', 18.00, -7.45, 6.10, 6, 'chiếu tới T2 mới (đầu thang trên)', 'cột đèn/ tay đỡ trên lan can chiếu tới, IP65'),
    ('EL-TH-3', 'T3', 16.20, -7.60, 10.40, 6, 'chiếu tới T3 (dưới diềm mái)', 'hồ sơ (16,35; −7,45) nằm ngoài diềm mái 0,15 m → gắn dưới xà gồ XG11'),
    ('EL-TH-4', 'SITE', 18.90, -7.25, 1.90, 6, 'chân thang', 'bắt trụ TH2, IP65'),
    ('EL-TH-5', 'SITE', 17.40, -9.60, 4.60, 6, 'thang dưới – vế giữa', 'gắn dưới bản thang trên (thang chồng), IP65'),
    ('EL-TH-6', 'SITE', 19.55, -6.00, 1.90, 6, 'cửa ngõ', 'bắt trụ cổng TRU-GRANITE-2 phía trong, IP65'),
    ('EL-TH-7', 'T2', 18.97, -9.75, 6.40, 6, 'thang trên – góc phải (BỔ SUNG)', 'hồ sơ PCCC đếm "thang trên 2" nhưng bản vẽ 06 chưa vẽ → thêm trên trụ TH4'),
    ('EL-TH-8', 'T3', 16.20, -8.70, 10.40, 6, 'thang trên – vế trái (BỔ SUNG)', 'như trên – gắn dưới xà gồ XG11 mép mái'),
]
for key, fl, x, y, z, n, where, note in EL:
    P(key, 'den_su_co', fl, 'Khu chung', x, y, z, f'Đèn chiếu sáng sự cố LED pin ≥ 120 phút – {where}', cc(n), (),
      ('vị trí theo hồ sơ PCCC 06_ban_ve; ' + note).strip('; '), 'BỔ SUNG' in where or 'cột đèn' in note, 3)
EXIT = [('EX-T2-1', 'T2', 8.75, -4.25, 5.90, 4, 'đầu hành lang T2'), ('EX-T2-2', 'T2', 15.45, -4.60, 5.90, 4, 'cuối hành lang T2 → lối đi'),
        ('EX-T2-3', 'T2', 15.50, -7.45, 5.90, 4, 'ô vào chiếu tới T2'),
        ('EX-T3-1', 'T3', 8.75, -4.30, 9.50, 5, 'đầu hành lang T3'), ('EX-T3-2', 'T3', 15.45, -4.60, 9.50, 5, 'cuối hành lang T3 → ban công'),
        ('EX-T3-3', 'T3', 15.50, -7.45, 9.50, 5, 'ô vào chiếu tới T3'),
        ('EX-TH-1', 'SITE', 19.45, -6.95, 1.70, 6, 'cửa ngõ'), ('EX-TH-2', 'SITE', 18.00, -7.30, 1.70, 6, 'chân thang – biển chỉ hướng')]
for key, fl, x, y, z, n, where in EXIT:
    P(key, 'den_exit', fl, 'Khu chung', x, y, z, f'Đèn EXIT/LỐI RA nền xanh pin ≥ 120 phút +2,30 – {where}', cc(n), (),
      'vị trí theo hồ sơ PCCC 06_ban_ve (mũi tên theo hướng thoát)', False, 3)

# smoke / heat detectors (wireless, battery) per dossier offsets
SD = {'T2-01': (0.9, 0.9), 'T2-03': (0.2, -1.2), 'T2-05': (-0.7, 0.9), 'T2-07': (0.6, -1.0), 'T2-09': (-0.6, -0.4),
      'T2-10': (0.0, 1.3), 'T2-12': (0.0, 0.85),
      'T3-03': (0.3, -0.6), 'T3-01': (-0.6, 0.6), 'T3-13': (-0.7, 0.0), 'T3-05': (-1.2, -0.4), 'T3-07': (0.4, 0.5),
      'T3-15': (0.0, -0.9), 'T3-09': (0.9, -1.5), 'T3-10': (0.0, 0.9)}


def ceil_z(fl, x, y):
    if fl == 'T3':
        r = room_at('T3', (x, y))
        if r and r['ref'] in ('T3-04', 'T3-08', 'T3-11'):
            return 9.78
        return t3c(x, 0.06)
    r = room_at('T2', (x, y))
    ref = r['ref'] if r else ''
    if ref in ('T2-09', 'T2-10'):
        return 6.58
    if ref in ('T2-13', 'T2-14'):
        return 6.88
    if ref in ('T2-04', 'T2-11'):
        return 6.48
    return 7.08


for ref, (dx, dy) in SD.items():
    r = room(ref)
    cx, cy = centroid(r['poly'])
    x, y = cx + dx, cy + dy
    fl = r['fl']
    P(f'SD-{ref}', 'dau_bao_khoi', fl, r['flat'], x, y, ceil_z(fl, x, y),
      f'Đầu báo khói quang điện không dây liên động (pin) – {r["name"][:28]}', 'pin – không dây (PCCC ĐC-10)', (),
      'vị trí = trọng tâm phòng + độ lệch như bản vẽ PCCC 06; trần dốc T3: cách đỉnh 0,5–1,5 m', False, 0)
for key, f, (dx, dy), fl in (('HD-A', 'A-bep-tu', (0.0, -0.03), 'T2'), ('HD-B', 'B-bep-tu', (0.0, 0.6), 'T2'),
                            ('HD-D', 'D-bep-tu', (0.0, 0.55), 'T3'), ('HD-E', 'E-bep-tu', (0.0, 0.55), 'T3')):
    cx, cy = furn_center(f)
    x, y = cx + dx, cy + dy
    P(key, 'dau_bao_nhiet', fl, {'A': 'Căn A', 'B': 'Căn B', 'D': 'Căn D', 'E': 'Căn E'}[key[-1]], x, y, ceil_z(fl, x, y),
      'Đầu báo nhiệt không dây liên động (pin) – bếp', 'pin – không dây (PCCC ĐC-10)', (), 'vị trí theo bản vẽ PCCC 06')
P('HD-G', 'dau_bao_nhiet', 'T3', 'Căn G', 11.40, -9.00, t3c(11.4, 0.06), 'Đầu báo nhiệt không dây liên động (pin) – bếp G',
  'pin – không dây (PCCC ĐC-10)', (), 'bản vẽ PCCC: tâm bếp G + (0,55; 0) = (12,10; −9,53) rơi vào PN G → dời vào khu bếp', False)
P('SN-T2', 'to_hop_bao_chay', 'T2', 'Khu chung', 6.80, -4.40, 5.00, 'Tổ hợp chuông – đèn – nút ấn báo cháy không dây (pin) – sảnh T2',
  'pin – không dây (PCCC ĐC-10)', (), 'hồ sơ (7,35; −4,40) giữa sảnh → gắn tường T2-W10 phía sảnh +1,40')
P('SN-T3', 'to_hop_bao_chay', 'T3', 'Khu chung', 5.70, -4.20, 8.60, 'Tổ hợp chuông – đèn – nút ấn báo cháy không dây (pin) – sảnh T3',
  'pin – không dây (PCCC ĐC-10)', (), 'hồ sơ (6,35; −4,20) giữa sảnh → gắn tường T3-W13 phía sảnh +1,40')

# ============================================================ COMMON lighting / sockets / cameras / tech room
for key, fl, x, y, z, n, lab, w in (
        ('CL-T2-S', 'T2', 7.40, -3.80, 7.08, 1, 'Đèn LED ốp trần 18 W – sảnh T2', 18),
        ('CL-T2-1', 'T2', 9.50, -4.55, 6.88, 1, 'Đèn LED ốp 18 W dưới sàn thép – hành lang T2', 18),
        ('CL-T2-2', 'T2', 12.25, -4.55, 6.88, 1, 'Đèn LED ốp 18 W – hành lang T2', 18),
        ('CL-T2-3', 'T2', 14.40, -4.55, 6.88, 1, 'Đèn LED ốp 18 W – hành lang T2', 18),
        ('CL-T2-4', 'T2', 15.55, -5.80, 6.88, 1, 'Đèn LED ốp 18 W IP44 – lối đi T2-14', 18),
        ('CL-T2-5', 'T2', 15.55, -8.80, 6.88, 1, 'Đèn LED ốp 18 W IP44 – lối đi T2-14', 18),
        ('CL-T3-S1', 'T3', 6.45, -3.77, 9.70, 2, 'Đèn ốp tường LED 12 W +2,50 – sảnh T3 (T3-W12)', 12),
        ('CL-T3-S2', 'T3', 7.85, -4.93, 9.70, 2, 'Đèn ốp tường LED 12 W +2,50 – sảnh T3 (T3-W16)', 12),
        ('CL-T3-1', 'T3', 9.00, -4.93, 9.70, 2, 'Đèn ốp tường LED 12 W +2,50 – hành lang T3 (T3-W19/W04)', 12),
        ('CL-T3-2', 'T3', 12.50, -4.93, 9.70, 2, 'Đèn ốp tường LED 12 W +2,50 – hành lang T3', 12),
        ('CL-T3-3', 'T3', 14.40, -4.93, 9.70, 2, 'Đèn ốp tường LED 12 W +2,50 – hành lang T3', 12),
        ('CL-T3-4', 'T3', 15.45, -5.60, t3c(15.45), 2, 'Đèn LED ốp 18 W IP44 dưới mái – ban công T3', 18),
        ('CL-T3-5', 'T3', 15.45, -8.80, t3c(15.45), 2, 'Đèn LED ốp 18 W IP44 dưới mái – ban công T3', 18),
        ('CL-KT', 'T3', 7.80, -6.60, t3c(7.8), 2, 'Đèn LED tuýp 1,2 m 18 W – phòng kỹ thuật', 18)):
    P(key, 'den_tran' if 'tường' not in lab else 'den_tuong', fl, 'Khu chung', x, y, z, lab, cc(n), (), '', False, w)
for key, fl, x, y, z, n, lab in (('CB-T2-S', 'T2', 7.40, -3.20, 7.08, 1, 'sảnh T2'), ('CB-T2-HL', 'T2', 11.20, -4.55, 6.88, 1, 'hành lang T2'),
                                 ('CB-T2-LD', 'T2', 15.55, -7.00, 6.88, 1, 'lối đi T2'), ('CB-T3-S', 'T3', 6.50, -4.35, t3c(6.5), 2, 'sảnh T3'),
                                 ('CB-T3-HL', 'T3', 11.50, -4.45, t3c(11.5), 2, 'hành lang T3'),
                                 ('CB-T3-BC', 'T3', 15.45, -7.00, t3c(15.45), 2, 'ban công T3')):
    P(key, 'cam_bien', fl, 'Khu chung', x, y, z, f'Cảm biến chuyển động hồng ngoại âm trần (hẹn giờ 1–3 phút) – {lab}', cc(n),
      (), 'thay công tắc: hành lang chung không có công tắc cho người thuê', False, 1)
P('SW-KT', 'cong_tac', 'T3', 'Khu chung', 7.82, -5.07, 8.45, 'Công tắc đèn phòng KT +1,25 (phía chốt cửa)', cc(2))
P('OC-T2-S', 'o_cam', 'T2', 'Khu chung', 6.80, -4.20, 3.95, 'Ổ cắm đôi +0,35 – sảnh T2 (vệ sinh)', cc(12), w=1000)
P('OC-T3-S', 'o_cam', 'T3', 'Khu chung', 5.70, -4.50, 7.55, 'Ổ cắm đôi +0,35 – sảnh T3 (vệ sinh)', cc(12), w=1000)
P('OC-KT', 'o_cam', 'T3', 'Khu chung', 7.30, -8.18, 7.55, 'Ổ cắm đôi +0,35 – phòng KT (bảo trì)', cc(11), w=500)
add('RACK', 'box', 'tu_rack', 'T3', 'Khu chung', [[7.80, -8.15, 7.20], [8.40, -7.40, 9.20]],
    'Tủ rack 42U 600×750 (server, switch PoE, ONT) – trên dầm x 8,10 (yêu cầu 08/09)', cc(7), None, ('UPS-1', 'UPS-2'),
    'mặt trước quay về cửa; không đặt dưới máy lạnh server', True)
P('UPS-1', 'o_cam_ups', 'T3', 'Khu chung', 8.78, -7.25, 7.60, 'Ổ cắm 16A riêng cho UPS server (đường 1) +0,40', cc(7), ('RACK',),
  'RCBO 16A 30 mA loại A', False, 1500)
P('UPS-2', 'o_cam_ups', 'T3', 'Khu chung', 8.78, -7.55, 7.60, 'Ổ cắm 16A đường 2 (bypass/ PDU B + switch PoE camera) +0,40', cc(8), ('RACK',),
  'nguồn kép cho server có 2 PSU', False, 300)
P('dc-SV', 'dau_cho_dieu_hoa', 'T3', 'Khu chung', 8.75, -5.07, 9.40, 'Đầu chờ nguồn máy lạnh server 9 000 BTU +2,20 (chạy 24/7)', cc(9),
  ('r-dh-sv', 'cl-CN-SV'), 'dàn lạnh SV-ML (khái niệm) trên T3-W19', False, 1000)
P('PV-INV', 'dau_cho_pv', 'T3', 'Khu chung', 8.78, -6.30, 8.70, 'DỰ PHÒNG chỗ inverter hòa lưới + tủ AC/DC (tường T3-W18)', cc(14),
  ('r-pv',), 'pin mặt trời chưa chốt; khái niệm ghi "tường nam" = tường x 8,80 (T3-W18) theo hệ tọa độ (bắc = −x)', True)
P('PV-DC', 'cau_dao_cach_ly', 'T3', 'Khu chung', 8.78, -5.85, 8.70, 'DỰ PHÒNG cầu dao cách ly DC 1000 V (cạnh inverter)', cc(14),
  ('PV-INV',), '', True)
for key, fl, x, y, z, lab in (('CAM-T2-1', 'T2', 8.30, -4.20, 6.80, 'đầu hành lang T2'), ('CAM-T2-2', 'T2', 15.70, -4.30, 6.80, 'lối đi T2 → thang'),
                              ('CAM-T3-1', 'T3', 7.90, -3.95, 9.90, 'sảnh T3'), ('CAM-T3-2', 'T3', 14.90, -4.10, 9.90, 'hành lang T3 → ban công'),
                              ('CAM-TH', 'SITE', 19.85, -6.30, 1.90, 'cửa ngõ + chân thang')):
    P(key, 'camera', fl, 'Khu chung', x, y, z, f'Camera IP PoE – {lab}', cc(8), ('RACK',),
      'chỉ khu chung; cáp Cat6 về switch PoE trong rack; chủ nhà chốt có lắp hay không', True, 6)

# ============================================================ stair lighting (normal) – TĐ-C/3
for key, x, y, z, lab in (('TH-L1', 18.97, -7.05, 1.90, 'chân thang (trụ TH2)'), ('TH-L2', 18.97, -9.75, 3.00, 'thang dưới góc phải (trụ TH4)'),
                          ('TH-L3', 16.02, -9.75, 4.40, 'thang dưới góc trái (trụ TH3)'), ('TH-L4', 16.02, -7.05, 6.10, 'chiếu tới T2 (trụ TH1)'),
                          ('TH-L5', 18.97, -9.75, 6.90, 'thang trên góc phải (đầu trụ TH4)'),
                          ('TH-L6', 16.20, -8.40, 10.45, 'thang trên vế trái + chiếu tới T3 (dưới xà gồ XG11)'),
                          ('TH-L7', 19.88, -5.95, 1.80, 'cửa ngõ (mặt trong trụ cổng)')):
    P(key, 'den_tran' if key == 'TH-L6' else 'den_tuong', 'SITE' if z < 3.0 else ('T2' if z < 7.2 else 'T3'), 'Khu chung', x, y, z,
      f'Đèn ốp tường LED 12 W IP65 – {lab}', cc(3), (), 'cảm biến ánh sáng + hẹn giờ; dây theo dầm thang/ trụ trong ống thép', True, 12)
P('QD-TH', 'cam_bien', 'T2', 'Khu chung', 16.02, -7.05, 6.45, 'Cảm biến ánh sáng (quang) + timer cho đèn thang', cc(3), (), '', True, 1)
add('r-th-ngoai', 'pipe', 'tuyen_day', 'T2', 'Khu chung',
    [[RNG[0], RNG[1], 6.85], [RNG[0], -6.97, 6.85], [15.95, -6.97, 6.85], [15.95, -6.97, -0.40]],
    'Ống thép Ø25 mạch đèn thang + sự cố (TĐ-C/3, /6): rẽ từ R-NGOAI, kẹp dưới mép dầm DB2, xuống mặt bên trụ TH1', 'TĐ-C/3, TĐ-C/6',
    25, ('R-NGOAI',), 'nhánh lên trụ TH3/TH4 và dưới bản thang: kẹp theo dầm thang (thợ chốt)', True)
add('r-th-ngam', 'pipe', 'tuyen_day', 'SITE', 'Khu chung',
    [[15.95, -6.97, -0.40], [15.95, -6.85, -0.90], [19.70, -6.85, -0.90], [19.70, -6.00, -0.90], [19.88, -6.00, 1.70]],
    'Ống HDPE Ø25 ngầm sân: chân trụ TH1 → trụ TH2 → trụ cổng (đèn chân thang, cửa ngõ, EXIT)', 'TĐ-C/3, TĐ-C/6', 25,
    ('r-th-ngoai',), unc=True)
add('r-th-mai', 'pipe', 'tuyen_day', 'T3', 'Khu chung',
    [[RNG[0], RNG[1], 10.40], [16.15, -4.40, 10.40], [16.15, -8.70, 10.40]],
    'Ống Ø20 dưới mép mái (cạnh xà gồ XG11) cho đèn chiếu tới T3 + thang trên', 'TĐ-C/3, TĐ-C/6', 20, ('r-tray',), unc=True)

# ============================================================ FLAT POINTS
def flat_points(f, rows):
    fl = DB[f]['fl']
    for r in rows:
        key, typ, x, y, z, lab, n = r[:7]
        w = r[7] if len(r) > 7 else 0.0
        note = r[8] if len(r) > 8 else ''
        unc = r[9] if len(r) > 9 else False
        P(f'{f}-{key}', typ, fl, FLAT[f], x, y, z, lab, fc(f, n), (f'DB-{f}',), note, unc, w)


for f, d in DB.items():
    nmod = 8 if f == 'VP' else 12
    add(f'DB-{f}', 'box', 'tu_dien_can', d['fl'], FLAT[f], d['box'],
        f'Tủ điện {FLAT[f].lower()} DB-{f} {nmod} module âm/ nổi tường, tâm +1,50' + (' (+1,65)' if f == 'G' else ''),
        f'TĐ-KT/{f} (RCBO 2P 40A 300 mA S, Cu 2×10+E10)', None, ('TĐ-KT',),
        f'{d["where"]}. Trong tủ: MCB 2P 40A tổng (cầu dao chính của người thuê), RCBO 30 mA cho ổ cắm, toàn bộ WC, bình NL, '
        f'máy giặt; MCB riêng chiếu sáng, bếp từ, điều hòa. ' + (f'Lệch khái niệm: {d["why"]}' if d['why'] else ''),
        bool(d['why'] and f == 'D'))
    hm = {'A': (7.00, -0.17, 4.25), 'B': (8.00, -6.55, 4.10), 'VP': (8.15, -6.95, 4.10), 'D': (5.75, -3.63, 7.75),
          'E': (6.64, -5.75, 7.70), 'G': (10.30, -5.07, 7.70)}[f]
    P(f'{f}-HM', 'hop_mang', d['fl'], FLAT[f], *hm, 'Hộp mạng căn: ổ RJ45 Cat6 từ rack + router Wi-Fi + ổ cắm đôi',
      fc(f, 3), (f'DB-{f}', 'RACK'), 'cáp Cat6 home-run về rack phòng KT (T2 qua K-DIEN ống 3, T3 qua máng hành lang)', False, 30)

# ---------------- Căn A (T2, z0 = 3.6)
flat_points('A', [
    ('SW1', 'cong_tac', 6.87, -2.585, 4.85, 'Công tắc 4 hạt +1,25 (khách, ăn, cửa, bếp) – phía chốt cửa D-T2-01', 1),
    ('L1', 'den_tran', 5.30, -1.30, 7.08, 'Đèn LED ốp trần 24 W – khách A', 1, 24),
    ('L2', 'den_tran', 4.55, -3.10, 7.08, 'Đèn thả/ ốp 18 W – bàn ăn A', 1, 18),
    ('L3', 'den_tran', 7.20, -1.60, 7.08, 'Đèn LED ốp 12 W – lối vào A', 1, 12),
    ('L4', 'den_tran', 6.00, -3.40, 7.08, 'Đèn LED ốp 18 W – quầy bếp A', 1, 18),
    ('L5', 'den_tran', 4.40, -4.35, 7.08, 'Đèn LED ốp 12 W – lối đi A (trước WC/ PN)', 1, 12),
    ('SW2', 'cong_tac', 2.87, -3.96, 4.85, 'Công tắc 3 hạt +1,25 (đèn WC, quạt hút WC, đèn lối đi) – mặt 70 mm dọc', 2),
    ('SW2b', 'cong_tac_2_cuc', 2.87, -3.96, 5.05, 'Công tắc 2 cực 20A có đèn báo – bình NL WC A +1,45', 6),
    ('SW3', 'cong_tac', 2.80, -3.76, 4.85, 'Công tắc 1 hạt +1,25 – PN A (phía chốt cửa, cạnh tủ áo)', 1),
    ('L6', 'den_tran', 2.45, -2.55, 7.08, 'Đèn LED ốp trần 24 W – PN A', 1, 24),
    ('S1', 'o_cam', 6.40, -0.17, 3.95, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S2', 'o_cam', 4.05, -0.17, 3.95, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S3', 'o_cam', 3.98, -2.30, 3.95, 'Ổ cắm đôi +0,35 – tường TV (T2-W06)', 3, 300),
    ('TV1', 'internet_tv', 3.98, -2.05, 3.95, 'Ổ mạng RJ45 + ổ TV +0,35 – tường TV khách A', 3),
    ('S4', 'o_cam', 3.98, -3.40, 3.95, 'Ổ cắm đôi +0,35 – bàn ăn', 3, 300),
    ('S5', 'o_cam', 7.20, -0.17, 3.95, 'Ổ cắm đôi +0,35 – lối vào (máy hút bụi)', 3, 200),
    ('K1', 'o_cam', 6.66, -2.80, 4.70, 'Ổ cắm đôi mặt bếp +1,10 (đầu quầy)', 4, 1000),
    ('K2', 'o_cam', 6.66, -3.58, 4.70, 'Ổ cắm đôi mặt bếp +1,10 (giữa bếp từ – chậu, cách chậu 0,26)', 4, 500),
    ('K3', 'o_cam', 6.66, -4.62, 4.10, 'Ổ cắm tủ lạnh +0,50 (sau tủ)', 4, 150),
    ('K4', 'o_cam', 6.66, -3.17, 5.70, 'Ổ cắm máy hút mùi tuần hoàn (trong tủ trên) +2,10', 4, 150),
    ('BT', 'dau_cho_bep_tu', 6.66, -3.17, 4.10, 'Đầu chờ bếp từ domino 32A (hộp nối trong tủ dưới) +0,50', 5, 3000),
    ('WL', 'den_tran', 1.25, -4.45, 6.48, 'Đèn LED âm trần IP44 12 W – WC A (trần thả +6,50)', 2, 12),
    ('WQ', 'quat_hut', 0.10, -4.40, 5.85, 'Quạt hút gắn ô thoáng OT-A-WC (thay 1 ô kính lật) 25 W', 2, 25),
    ('WS', 'o_cam', 2.45, -3.91, 4.85, 'Ổ cắm có nắp IP44 +1,25 cạnh lavabo (vùng 3, cách khu tắm 0,8 m)', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 0.30, -4.955, 6.05, 'Đầu nối cố định IPX4 bình NL WC A +2,45 (ngoài vùng 1)', 6, 2500),
    ('S6', 'o_cam', 0.60, -0.17, 4.30, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S7', 'o_cam', 3.08, -0.17, 4.30, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S8', 'o_cam', 3.84, -3.20, 3.95, 'Ổ cắm đôi +0,35 – PN A (bàn/ TV)', 3, 200),
    ('TV2', 'internet_tv', 3.84, -2.95, 3.95, 'Ổ mạng RJ45 + TV +0,35 – PN A', 3),
    ('DH1', 'dau_cho_dieu_hoa', 3.98, -0.85, 5.80, 'Đầu chờ cáp liên kết dàn lạnh khách A (từ dàn nóng multi CN-A) +2,20', 8, 0),
    ('DH2', 'dau_cho_dieu_hoa', 3.84, -2.55, 5.80, 'Đầu chờ cáp liên kết dàn lạnh PN A +2,20', 8, 0),
    ('MG', 'o_cam', 6.66, -4.25, 4.80, 'DỰ PHÒNG ổ cắm máy giặt IP44 +1,20 (căn A chưa có máy giặt)', 7, 0, 'mạch DB-A/7 để trống', True),
])
# ---------------- Căn B
flat_points('B', [
    ('SW1', 'cong_tac', 6.80, -5.225, 4.85, 'Công tắc 3 hạt +1,25 (khách, lối vào, bếp-ăn) – hộp nổi trên mặt cột 2/B (phía chốt cửa)', 1),
    ('L1', 'den_tran', 5.60, -6.40, 7.08, 'Đèn LED ốp trần 24 W – khách B', 1, 24),
    ('L2', 'den_tran', 7.40, -5.90, 7.08, 'Đèn LED ốp 12 W – lối vào B', 1, 12),
    ('SW4', 'cong_tac', 6.68, -8.10, 4.85, 'Công tắc 2 hạt +1,25 (bếp, bàn ăn) – T2-W18a', 1),
    ('L3', 'den_tran', 3.10, -9.00, 7.08, 'Đèn LED ốp 18 W – bếp B', 1, 18),
    ('L4', 'den_tran', 5.55, -9.10, 6.48, 'Đèn thả 18 W – bàn ăn B (trần thả +6,50)', 1, 18),
    ('S1', 'o_cam', 4.40, -5.12, 3.95, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S2', 'o_cam', 3.99, -6.62, 3.95, 'Ổ cắm đôi +0,35 – tường T2-W12a (cạnh tủ thấp)', 3, 300),
    ('TV1', 'internet_tv', 3.99, -6.25, 4.30, 'Ổ mạng RJ45 + TV +0,70 – khách B', 3),
    ('S3', 'o_cam', 8.00, -6.85, 3.95, 'Ổ cắm đôi +0,35 – lối vào', 3, 200),
    ('K1', 'o_cam', 4.10, -9.83, 4.70, 'Ổ cắm đôi mặt bếp +1,10 (trên máy giặt, cách bếp từ 0,31)', 4, 1000),
    ('K2', 'o_cam', 2.25, -9.83, 4.10, 'Ổ cắm tủ lạnh +0,50', 4, 150),
    ('K3', 'o_cam', 3.50, -9.83, 5.70, 'Ổ cắm máy hút mùi tuần hoàn (trong tủ trên) +2,10', 4, 150),
    ('K4', 'o_cam', 6.68, -9.30, 3.95, 'Ổ cắm đôi +0,35 – bàn ăn', 3, 200),
    ('BT', 'dau_cho_bep_tu', 3.50, -9.83, 4.10, 'Đầu chờ bếp từ 32A +0,50', 5, 3500),
    ('MG', 'o_cam', 4.50, -9.83, 4.20, 'Ổ cắm máy giặt IP44 +0,60 (đầu quầy, ngoài hốc máy)', 7, 2000),
    ('SW2', 'cong_tac', 1.92, -8.82, 4.85, 'Công tắc 2 hạt +1,25 (đèn WC, quạt) – ngoài cửa WC B (phía chốt)', 2),
    ('SW2b', 'cong_tac_2_cuc', 1.92, -8.82, 5.05, 'Công tắc 2 cực 20A có đèn báo – bình NL WC B +1,45', 6),
    ('WL', 'den_tran', 1.20, -8.45, 6.58, 'Đèn LED âm trần IP44 12 W – WC B (trần thả +6,60, giả định)', 2, 12),
    ('WQ', 'quat_hut', 0.10, -8.35, 5.85, 'Quạt hút gắn ô thoáng OT-B-WC 25 W', 2, 25),
    ('WS', 'o_cam', 0.85, -8.02, 4.85, 'Ổ cắm có nắp IP44 +1,25 cạnh lavabo (cách khu tắm 1,0 m)', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 0.17, -8.95, 6.05, 'Đầu nối cố định IPX4 bình NL WC B +2,45 (ngoài vách kính tắm)', 6, 2500,
     'bình dời 0,1 m theo khái niệm (hộp K1 mở rộng)'),
    ('SW3', 'cong_tac', 3.99, -6.78, 4.85, 'Công tắc PN B +1,25 – đặt PHÍA PHÒNG KHÁCH (trong PN, tường bị tủ áo che)', 1),
    ('L5', 'den_tran', 2.40, -6.50, 7.08, 'Đèn LED ốp trần 24 W – PN B', 1, 24),
    ('S4', 'o_cam', 0.42, -5.10, 4.30, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S5', 'o_cam', 2.75, -5.10, 4.30, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S6', 'o_cam', 3.84, -5.35, 3.95, 'Ổ cắm đôi +0,35 – PN B (cạnh tủ áo)', 3, 200),
    ('TV2', 'internet_tv', 3.84, -5.50, 4.30, 'Ổ mạng RJ45 + TV +0,70 – PN B', 3),
    ('DH1', 'dau_cho_dieu_hoa', 3.99, -5.55, 5.80, 'Đầu chờ cáp liên kết dàn lạnh khách B (từ CN-B) +2,20', 8),
    ('DH2', 'dau_cho_dieu_hoa', 2.25, -7.88, 5.80, 'Đầu chờ cáp liên kết dàn lạnh PN B +2,20', 8),
])
# ---------------- Văn phòng
flat_points('VP', [
    ('SW1', 'cong_tac', 8.15, -6.20, 4.85, 'Cụm công tắc 4 hạt +1,25 khu làm việc (cạnh DB-VP – cửa và vách đều kính)', 1),
    ('L1', 'den_tran', 9.00, -6.30, 6.58, 'Đèn LED panel 600×600 40 W âm trần', 1, 40),
    ('L2', 'den_tran', 11.00, -6.30, 6.58, 'Đèn LED panel 600×600 40 W âm trần', 1, 40),
    ('L3', 'den_tran', 9.00, -8.70, 6.58, 'Đèn LED panel 600×600 40 W âm trần', 1, 40),
    ('L4', 'den_tran', 11.00, -8.70, 6.58, 'Đèn LED panel 600×600 40 W âm trần', 1, 40),
    ('SW2', 'cong_tac', 12.20, -9.88, 4.85, 'Công tắc 2 hạt +1,25 – phòng họp (tường T2-W21)', 1),
    ('L5', 'den_tran', 12.45, -7.50, 6.58, 'Đèn LED panel 600×600 40 W – phòng họp', 1, 40),
    ('L6', 'den_tran', 14.55, -7.50, 6.58, 'Đèn LED panel 600×600 40 W – phòng họp', 1, 40),
    ('F1', 'o_cam_san', 8.90, -5.45, 3.60, 'Hộp ổ cắm âm sàn (2 ổ + 2 RJ45) – bàn VP-ban-1', 3, 400,
     'bàn sát vách kính → không có tường; phụ thuộc lớp láng sàn sân thượng cũ (≥ 40 mm) – nếu không đủ dùng máng sàn nổi', True),
    ('F2', 'o_cam_san', 9.80, -5.45, 3.60, 'Hộp ổ cắm âm sàn (2 ổ + 2 RJ45) – bàn VP-ban-2', 3, 400, 'như trên', True),
    ('F3', 'o_cam_san', 11.60, -7.10, 3.60, 'Hộp ổ cắm âm sàn (2 ổ + 2 RJ45) – bàn VP-ban-5', 3, 400, 'như trên', True),
    ('F4', 'o_cam_san', 11.60, -8.00, 3.60, 'Hộp ổ cắm âm sàn (2 ổ + 2 RJ45) – bàn VP-ban-6', 3, 400, 'như trên', True),
    ('S1', 'o_cam', 9.15, -9.88, 4.60, 'Ổ cắm đôi + 2 RJ45 +1,00 trên mặt bàn VP-ban-3', 3, 400),
    ('S2', 'o_cam', 10.05, -9.88, 4.60, 'Ổ cắm đôi + 2 RJ45 +1,00 trên mặt bàn VP-ban-4', 3, 400),
    ('S3', 'o_cam', 8.15, -5.60, 3.95, 'Ổ cắm đôi +0,35 – tường T2-W16a', 3, 200),
    ('S4', 'o_cam', 8.15, -8.70, 4.45, 'Ổ cắm đôi + RJ45 +0,85 – máy in/ tủ hồ sơ', 4, 600),
    ('S5', 'o_cam', 8.15, -9.45, 4.70, 'Ổ cắm pantry (ấm, tủ lạnh mini) +1,10 – vị trí chờ chốt', 4, 1500, 'mô hình chưa có pantry', True),
    ('S6', 'o_cam', 12.30, -9.88, 3.95, 'Ổ cắm đôi +0,35 – phòng họp', 4, 200),
    ('S7', 'o_cam', 14.70, -9.88, 3.95, 'Ổ cắm đôi +0,35 – phòng họp', 4, 200),
    ('TV', 'internet_tv', 13.50, -9.88, 4.90, 'Ổ cắm + RJ45 + HDMI sau TV phòng họp +1,30', 4, 200),
    ('F5', 'o_cam_san', 13.47, -7.40, 3.60, 'Hộp ổ cắm âm sàn dưới bàn họp (2 ổ + RJ45 + HDMI)', 4, 300, 'như F1', True),
    ('AP', 'wifi_ap', 10.00, -6.00, 6.58, 'Wi-Fi AP ốp trần (PoE)', 3, 15),
    ('SW3', 'cong_tac', 8.15, -8.22, 4.85, 'Công tắc 2 hạt +1,25 (đèn WC, quạt) – ngoài cửa WC VP (phía chốt)', 2),
    ('SW3b', 'cong_tac_2_cuc', 8.15, -8.22, 5.05, 'Công tắc 2 cực 20A có đèn báo – bình NL WC VP +1,45', 6),
    ('WL', 'den_tran', 7.55, -8.30, 6.48, 'Đèn LED âm trần IP44 12 W – WC VP (trần thả +6,50)', 2, 12),
    ('WQ', 'quat_hut', 7.75, -8.70, 6.48, 'Quạt hút âm trần nối ống Ø100 (100 m³/h, 80 Pa) – WC VP', 2, 30,
     'WC VP không có tường ra ngoài (trục A là tường ranh, vách kính) → ống gió đi trong trần VP ra mặt tiền', True),
    ('WS', 'o_cam', 7.25, -7.37, 4.85, 'Ổ cắm có nắp IP44 +1,25 – WC VP', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 7.75, -9.83, 6.10, 'Đầu nối cố định IPX4 bình NL WC VP +2,50 (trên vùng 1)', 6, 2500),
    ('DH1', 'dau_cho_dieu_hoa', 9.90, -7.50, 6.62, 'Hộp nối dàn lạnh cassette VP-ML-1 (liên kết từ CN-VP)', 8),
    ('DH2', 'dau_cho_dieu_hoa', 13.50, -7.50, 6.62, 'Hộp nối dàn lạnh cassette VP-ML-2', 8),
])
add('VP-QH', 'pipe', 'ong_hut_khi', 'T2', 'Văn phòng',
    [[7.75, -8.70, 6.55], [7.75, -9.20, 6.70], [15.00, -9.20, 6.70], [15.08, -9.20, 6.70]],
    'Ống gió Ø100 quạt hút WC VP trong trần thả VP → cửa gió lá sách thay 1 ô kính trên cùng mặt tiền T2-W24', 'DB-VP/2', 100,
    ('VP-WQ',), 'cách ống thoát bếp G trong trần VP (y −9,55) 0,35 m; xả ra lối đi T2-14 dưới ban công – phương án khác xem câu hỏi', True)

# ---------------- Căn D (T3)
flat_points('D', [
    ('SW1', 'cong_tac', 6.95, -3.67, 8.45, 'Công tắc 4 hạt +1,25 (khách, ăn, cửa, bệ ngắm mưa) – phía chốt cửa cu_3', 1),
    ('L1', 'den_tran', 4.85, -0.80, t3c(4.85), 'Đèn thả 18 W – bàn ăn D (trần mái lộ, giữa các thanh đan)', 1, 18),
    ('L2', 'den_tran', 6.60, -2.00, t3c(6.6), 'Đèn LED ốp 24 W – khách D', 1, 24),
    ('L3', 'den_tran', 7.40, -3.20, t3c(7.4), 'Đèn LED ốp 12 W – lối vào D', 1, 12),
    ('L4', 'den_tran', 8.50, -1.90, t3c(8.5), 'Đèn LED ốp 12 W – bệ ngắm mưa (hộp kính)', 1, 12),
    ('S1', 'o_cam', 5.75, -0.15, 7.55, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S2', 'o_cam', 7.88, -0.15, 7.55, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S3', 'o_cam', 6.10, -3.63, 7.55, 'Ổ cắm đôi +0,35 – kệ TV', 3, 300),
    ('TV1', 'internet_tv', 6.45, -3.63, 7.55, 'Ổ mạng RJ45 + TV +0,35 – kệ TV', 3),
    ('S4', 'o_cam', 3.98, -1.95, 7.55, 'Ổ cắm đôi +0,35 – bàn ăn (T3-W21)', 3, 200),
    ('DH1', 'dau_cho_dieu_hoa', 3.98, -0.95, 9.42, 'Đầu chờ cáp liên kết dàn lạnh khách D 12k (từ CN-D) +2,22', 8),
    ('SW2', 'cong_tac', 5.56, -3.85, 8.45, 'Công tắc 1 hạt +1,25 – đèn bếp D (T3-W13 phía bếp)', 1),
    ('L5', 'den_tran', 4.00, -4.15, t3c(4.0), 'Đèn LED ốp 18 W – bếp D', 1, 18),
    ('K1', 'o_cam', 3.55, -4.93, 8.30, 'Ổ cắm đôi mặt bếp +1,10 (cách bếp từ 0,34)', 4, 1000),
    ('K2', 'o_cam', 3.95, -4.93, 8.30, 'Ổ cắm đôi mặt bếp +1,10 (cách chậu 0,39)', 4, 500),
    ('K3', 'o_cam', 2.92, -4.93, 9.30, 'Ổ cắm máy hút mùi tuần hoàn (trong tủ trên) +2,10', 4, 150),
    ('K4', 'o_cam', 3.40, -3.57, 7.55, 'Ổ cắm tủ lạnh/ đồ gia dụng +0,35 (mô hình chưa có tủ lạnh D)', 4, 150, '', True),
    ('BT', 'dau_cho_bep_tu', 2.92, -4.93, 7.70, 'Đầu chờ bếp từ 32A +0,50', 5, 3500),
    ('MG', 'o_cam', 5.40, -4.93, 8.40, 'Ổ cắm máy giặt IP44 +1,20 (trên hốc máy, cách chậu 0,54)', 7, 2000),
    ('SW3', 'cong_tac', 3.98, -2.42, 8.45, 'Công tắc PN D +1,25 – đặt PHÍA PHÒNG KHÁCH (trong PN, tường bị tủ áo che)', 1),
    ('L6', 'den_tran', 2.40, -2.25, t3c(2.4), 'Đèn LED ốp 24 W – PN D', 1, 24),
    ('S5', 'o_cam', 2.95, -0.15, 7.90, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S6', 'o_cam', 0.55, -0.15, 8.20, 'Ổ cắm đôi +1,00 trên bàn treo (đầu giường trái)', 3, 200),
    ('TV2', 'internet_tv', 0.80, -0.15, 8.20, 'Ổ mạng RJ45 +1,00 – bàn treo PN D', 3),
    ('S7', 'o_cam', 1.90, -3.43, 8.05, 'Ổ cắm đôi +0,85 trên kệ thấp PN D (T3-W27)', 3, 200),
    ('DH2', 'dau_cho_dieu_hoa', 2.10, -3.43, 9.42, 'Đầu chờ cáp liên kết dàn lạnh PN D 9k (DỜI lên T3-W27) +2,22', 8, 0,
     'khái niệm đặt D-ML-ngu (3,76; −1,80; +9,75) trong khối tủ áo D-tu-ao cao tới +9,90 → đề xuất tường T3-W27 (1,60; −3,42)', True),
    ('SW4', 'cong_tac', 2.35, -4.42, 8.45, 'Công tắc 2 hạt IP44 +1,25 (đèn WC, quạt) – trong WC D phía chốt (cách khu tắm 1,4 m)', 2),
    ('SW4b', 'cong_tac_2_cuc', 2.35, -4.42, 8.65, 'Công tắc 2 cực 20A có đèn báo IP44 – bình NL WC D +1,45', 6),
    ('WL', 'den_tran', 1.30, -4.20, 9.78, 'Đèn LED âm trần IP44 12 W – WC D (trần thả +9,80)', 2, 12),
    ('WQ', 'quat_hut', 0.10, -4.40, 9.45, 'Quạt hút gắn ô thoáng WD-WC 25 W', 2, 25),
    ('WS', 'o_cam', 2.35, -4.80, 8.45, 'Ổ cắm có nắp IP44 +1,25 – WC D', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 0.90, -4.935, 9.40, 'Đầu nối cố định IPX4 bình NL WC D +2,20 (cách khu tắm 0,69)', 6, 2500),
])
# ---------------- Căn E (T3)
flat_points('E', [
    ('SW1', 'cong_tac', 5.66, -5.07, 8.45, 'Công tắc 3 hạt +1,25 (khách, ăn, cửa) – phía chốt cửa cu_2', 1),
    ('L1', 'den_tran', 1.20, -6.30, t3c(1.2), 'Đèn LED ốp 24 W – khách E', 1, 24),
    ('L2', 'den_tran', 4.20, -5.65, t3c(4.2), 'Đèn thả 18 W – bàn ăn E', 1, 18),
    ('L3', 'den_tran', 6.10, -5.60, t3c(6.1), 'Đèn LED ốp 12 W – lối vào E', 1, 12),
    ('S1', 'o_cam', 1.85, -5.07, 7.55, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S2', 'o_cam', 0.145, -5.30, 7.55, 'Ổ cắm đôi +0,35 – góc sofa (tường sau)', 3, 300),
    ('S3', 'o_cam', 0.75, -7.23, 8.35, 'Ổ cắm đôi sau TV treo +1,15', 3, 200),
    ('TV1', 'internet_tv', 1.15, -7.23, 8.35, 'Ổ mạng RJ45 + TV sau TV treo +1,15', 3),
    ('S4', 'o_cam', 3.30, -5.07, 7.55, 'Ổ cắm đôi +0,35 – bàn ăn', 3, 200),
    ('S5', 'o_cam', 6.64, -5.50, 7.55, 'Ổ cắm đôi +0,35 – lối vào', 3, 200),
    ('DH1', 'dau_cho_dieu_hoa', 2.30, -7.23, 9.42, 'Đầu chờ cáp liên kết dàn lạnh khách E 12k (từ CN-E) +2,22', 8),
    ('SW2', 'cong_tac', 4.60, -7.23, 8.45, 'Công tắc 1 hạt +1,25 – đèn bếp E (phía phòng khách, cạnh ô cửa bếp)', 1),
    ('L4', 'den_tran', 4.30, -8.60, t3c(4.3), 'Đèn LED ốp 18 W – bếp E', 1, 18),
    ('K1', 'o_cam', 5.14, -9.45, 8.30, 'Ổ cắm đôi mặt bếp +1,10 (cách bếp từ 0,25)', 4, 1000),
    ('K2', 'o_cam', 5.14, -7.70, 7.70, 'Ổ cắm tủ lạnh +0,50', 4, 150),
    ('K3', 'o_cam', 5.14, -8.95, 9.30, 'Ổ cắm máy hút mùi tuần hoàn +2,10 (trên kệ nổi)', 4, 150),
    ('BT', 'dau_cho_bep_tu', 5.14, -8.95, 7.70, 'Đầu chờ bếp từ 32A +0,50', 5, 3500),
    ('MG', 'o_cam', 5.14, -9.75, 8.40, 'Ổ cắm máy giặt IP44 +1,20 (trên hốc máy)', 7, 2000),
    ('SW3', 'cong_tac', 2.55, -7.37, 8.45, 'Công tắc 1 hạt +1,25 – PN E (phía chốt cửa)', 1),
    ('L5', 'den_tran', 2.20, -8.75, t3c(2.2), 'Đèn LED ốp 24 W – PN E', 1, 24),
    ('S6', 'o_cam', 2.75, -9.85, 7.90, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('S7', 'o_cam', 0.68, -9.85, 8.25, 'Ổ cắm đôi +1,05 trên bàn treo (đầu giường trái)', 3, 200),
    ('TV2', 'internet_tv', 0.88, -9.85, 8.25, 'Ổ mạng RJ45 +1,05 – bàn treo PN E', 3),
    ('DH2', 'dau_cho_dieu_hoa', 0.70, -7.37, 9.42, 'Đầu chờ cáp liên kết dàn lạnh PN E 9k (DỜI lên T3-W23) +2,22', 8, 0,
     'khái niệm đặt E-ML-ngu (3,41; −8,60; +9,75) trong khối tủ áo E-tu-ao cao tới +9,90 → đề xuất tường T3-W23 (1,20; −7,40)', True),
    ('SW4', 'cong_tac', 6.25, -7.23, 8.45, 'Công tắc 2 hạt +1,25 (đèn WC, quạt) – ngoài cửa WC E', 2),
    ('SW4b', 'cong_tac_2_cuc', 6.25, -7.23, 8.65, 'Công tắc 2 cực 20A có đèn báo – bình NL WC E +1,45', 6),
    ('WL', 'den_tran', 5.95, -8.30, 9.78, 'Đèn LED âm trần IP44 12 W – WC E', 2, 12),
    ('WQ', 'quat_hut', 5.95, -8.85, 9.78, 'Quạt hút âm trần nối ống Ø100 → chụp mái P-QH1 25 W', 2, 25),
    ('WS', 'o_cam', 6.40, -7.37, 8.45, 'Ổ cắm có nắp IP44 +1,25 cạnh gương – WC E (cách khu tắm 1,6 m)', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 5.95, -9.86, 9.62, 'Đầu nối cố định IPX4 bình NL WC E +2,42 (trên vùng 1)', 6, 2500),
])
# ---------------- Căn G (T3)
flat_points('G', [
    ('SW1', 'cong_tac', 10.70, -5.07, 8.45, 'Công tắc 3 hạt +1,25 (khách, ăn, bếp) – ngay dưới tủ DB-G (phía chốt bị cột C11)', 1),
    ('L1', 'den_tran', 9.90, -6.60, t3c(9.9), 'Đèn LED ốp 24 W – khách G', 1, 24),
    ('L2', 'den_tran', 11.50, -7.70, t3c(11.5), 'Đèn thả 18 W – bàn ăn G', 1, 18),
    ('L3', 'den_tran', 10.60, -8.85, t3c(10.6), 'Đèn LED ốp 18 W – bếp G', 1, 18),
    ('S1', 'o_cam', 8.92, -6.05, 7.55, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S2', 'o_cam', 8.92, -8.28, 7.55, 'Ổ cắm đôi +0,35 – đầu sofa', 3, 300),
    ('S3', 'o_cam', 11.96, -7.15, 7.55, 'Ổ cắm đôi +0,35 – tường TV (T3-W26, đối diện sofa)', 3, 300),
    ('TV1', 'internet_tv', 11.96, -7.40, 7.55, 'Ổ mạng RJ45 + TV +0,35', 3),
    ('S4', 'o_cam', 11.96, -8.40, 7.55, 'Ổ cắm đôi +0,35 – bàn ăn', 3, 200),
    ('DH1', 'dau_cho_dieu_hoa', 11.96, -6.90, 9.42, 'Đầu chờ cáp liên kết dàn lạnh khách G 12k (từ CN-G) +2,22', 8),
    ('K1', 'o_cam', 9.95, -9.86, 8.30, 'Ổ cắm đôi mặt bếp +1,10 (trên máy giặt, cách chậu 0,39)', 4, 1000),
    ('K2', 'o_cam', 9.25, -9.86, 7.70, 'Ổ cắm tủ lạnh +0,50', 4, 150),
    ('K3', 'o_cam', 11.80, -9.86, 9.25, 'Ổ cắm máy hút mùi tuần hoàn (trong tủ trên) +2,05', 4, 150),
    ('BT', 'dau_cho_bep_tu', 11.55, -9.86, 7.70, 'Đầu chờ bếp từ 32A +0,50', 5, 3500),
    ('MG', 'o_cam', 9.70, -9.86, 8.40, 'Ổ cắm máy giặt IP44 +1,20 (trên hốc máy)', 7, 2000),
    ('SW2', 'cong_tac', 12.10, -6.80, 8.45, 'Công tắc 1 hạt +1,25 – PN G (phía chốt cửa)', 1),
    ('L4', 'den_tran', 13.30, -7.60, t3c(13.3), 'Đèn LED ốp 24 W – PN G', 1, 24),
    ('S5', 'o_cam', 14.25, -9.86, 7.90, 'Ổ cắm đôi đầu giường +0,70 (trên tab)', 3, 200),
    ('S6', 'o_cam', 12.10, -9.55, 7.90, 'Ổ cắm đôi đầu giường +0,70', 3, 200),
    ('TV2', 'internet_tv', 12.10, -7.05, 7.55, 'Ổ mạng RJ45 + TV +0,35 – PN G', 3),
    ('DH2', 'dau_cho_dieu_hoa', 12.10, -7.35, 9.42, 'Đầu chờ cáp liên kết dàn lạnh PN G 12k +2,22', 8),
    ('SW3', 'cong_tac', 8.78, -9.20, 8.45, 'Công tắc 2 hạt IP44 +1,25 (đèn WC, quạt) – trong WC G phía chốt (cách khu tắm 1,3 m)', 2),
    ('SW3b', 'cong_tac_2_cuc', 8.78, -9.20, 8.65, 'Công tắc 2 cực 20A có đèn báo IP44 – bình NL WC G +1,45', 6),
    ('WL', 'den_tran', 8.00, -8.80, 9.78, 'Đèn LED âm trần IP44 12 W – WC G', 2, 12),
    ('WQ', 'quat_hut', 8.20, -8.60, 9.78, 'Quạt hút âm trần nối ống Ø100 → qua T3-W14 → chụp mái P-QH1 25 W', 2, 25),
    ('WS', 'o_cam', 8.78, -9.55, 8.45, 'Ổ cắm có nắp IP44 +1,25 – WC G', 2, 1000),
    ('NL', 'dau_noi_binh_nl', 6.86, -9.86, 9.62, 'Đầu nối cố định IPX4 bình NL WC G +2,42', 6, 2500),
])
add('QH-E', 'pipe', 'ong_hut_khi', 'T3', 'Căn E', [[5.95, -8.85, 9.85], [5.95, -8.85, roof_top(5.95) + 0.25]],
    'Ống gió Ø100 quạt hút WC E → chụp thông gió mái P-QH1 (MỚI)', 'DB-E/2', 100, ('E-WQ', 'P-QH1'),
    'WC E, WC G không có tường ngoài được mở (T3-W02 là tường ranh trục A) → thoát lên mái', True)
add('QH-G', 'pipe', 'ong_hut_khi', 'T3', 'Căn G', [[8.20, -8.60, 9.90], [6.71, -8.60, 9.90], [6.05, -8.80, 9.95]],
    'Ống gió Ø100 quạt hút WC G trong trần WC G → xuyên T3-W14 → nối chữ Y vào ống WC E (có van một chiều)', 'DB-G/2', 100,
    ('G-WQ', 'QH-E'), 'đi qua trần WC E (căn khác) 0,7 m – hoặc chụp mái riêng trên WC G nếu chủ nhà không muốn', True)
add('P-QH1', 'riser', 'ong_cho', 'MAI', 'Khu chung', [[5.95, -8.85, roof_under(5.95) - 0.2], [5.95, -8.85, roof_top(5.95) + 0.3]],
    'Xuyên mái P-QH1 MỚI (5,95; −8,85): chụp thông gió Ø110 cho quạt WC E + WC G', 'DB-E/2, DB-G/2', 110, ('QH-E',),
    'lỗ thứ 7 trên mái ALC (khái niệm có 6) – cách DAN-09c/DAN-10 0,55, xà gồ XG4 0,80; KS kết cấu duyệt (Q10)', True)

# ============================================================ resolve connects_to
for it in items:
    it['connects_to'] = [KEY.get(c, c) for c in it['connects_to']]

# ============================================================ SELF-CHECK
OBS = obstacles()
OPN = openings()
SWG = door_swings()
BRACE = [m for m in S['steel'] if m.get('role') == 'bracing']
STEEL = steel_members()
# chủ ý: quạt gắn ô thoáng; ống gió ra cửa gió thay ô kính; ổ cắm sau tủ lạnh/ TV/ trên bàn
EXEMPT_OPEN = {('A-WQ', 'OT-A-WC'), ('B-WQ', 'OT-B-WC'), ('D-WQ', 'WD-WC'), ('VP-QH', 'T2-W24-KINH')}
EXEMPT_FURN = ('fridge', 'tv', 'desk')
rep = []
issues = defaultdict(list)


def seg_point_dist(p, a, b):
    ax, ay, az = a
    bx, by, bz = b
    vx, vy, vz = bx - ax, by - ay, bz - az
    L2 = vx * vx + vy * vy + vz * vz
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - ax) * vx + (p[1] - ay) * vy + (p[2] - az) * vz) / L2))
    return math.dist(p, (ax + t * vx, ay + t * vy, az + t * vz))


EXEMPT_OBS = {  # (item key, obstacle ref) intended contacts
    ('B-SW1', '2/B'),            # hộp nổi trên mặt cột (chủ ý)
}
for it in items:
    r = (it['d_mm'] or 20) / 2000.0
    k = it['_key']
    if it['kind'] in ('pipe', 'riser'):
        pts = it['pts']
        hits = set()
        ohits = set()
        bhits = set()
        for a, b in zip(pts[:-1], pts[1:]):
            for p in seg_samples(a, b, 0.02):
                for kind, ref, bx in OBS:
                    if inside_box(p, bx, r * 0.9):
                        if it['type'] in ('cap_ngam',) and kind == 'cột BTCT':
                            continue
                        hits.add(f'{kind} {ref}')
                for kind, ref, bx, fl in OPN:
                    if inside_box(p, bx, 0.0) and (k, ref) not in EXEMPT_OPEN:
                        ohits.add(f'{kind} {ref}')
                for tag in steel_hit(p, r, STEEL):
                    hits.add(f'thép {tag}')
                for m in BRACE:
                    if seg_point_dist(p, m['start'], m['end']) < r + (m.get('bh') or [16])[0] / 2000.0 + 0.005:
                        bhits.add(f'giằng {m["tag"]}')
        allh = sorted(hits | ohits | bhits)
        if allh:
            issues[it['id']].append('VA CHẠM: ' + ', '.join(allh))
    elif it['kind'] == 'point':
        p = it['pts'][0]
        for kind, ref, bx in OBS:
            if inside_box(p, bx, 0.0) and (k, ref) not in EXEMPT_OBS:
                issues[it['id']].append(f'điểm nằm trong {kind} {ref}')
        for kind, ref, bx, fl in OPN:
            if inside_box(p, bx, 0.0) and (k, ref) not in EXEMPT_OPEN:
                issues[it['id']].append(f'điểm nằm trong ô {kind} {ref}')
        for tag in steel_hit(p, 0.0, STEEL):
            issues[it['id']].append(f'điểm nằm trong thép {tag}')
    elif it['kind'] == 'box':
        b0, b1 = it['pts']
        bx = (b0[0], b0[1], b0[2], b1[0], b1[1], b1[2])
        for kind, ref, ob in OBS:
            if all(min(bx[i + 3], ob[i + 3]) - max(bx[i], ob[i]) > 0.005 for i in range(3)):
                if it['type'] == 'hop_cong_to' and k == 'TCT':
                    continue
                issues[it['id']].append(f'hộp giao {kind} {ref}')
        for kind, ref, ob, fl in OPN:
            if all(min(bx[i + 3], ob[i + 3]) - max(bx[i], ob[i]) > 0.005 for i in range(3)):
                issues[it['id']].append(f'hộp giao ô {kind} {ref}')
        probe = [(x, y, z) for x in (bx[0], (bx[0] + bx[3]) / 2, bx[3]) for y in (bx[1], (bx[1] + bx[4]) / 2, bx[4])
                 for z in (bx[2], (bx[2] + bx[5]) / 2, bx[5])]
        sh = sorted({t for q in probe for t in steel_hit(q, -0.005, STEEL)})
        if sh:
            issues[it['id']].append('hộp giao thép ' + ', '.join(sh))

# door-swing check for wall points / boxes (below door top)
for it in items:
    if it['kind'] not in ('point', 'box') or it['fl'] not in ('T1', 'T2', 'T3'):
        continue
    if it['kind'] == 'point':
        cand = [it['pts'][0]]
    else:
        b0, b1 = it['pts']
        cand = [[x, y, b0[2]] for x in (b0[0], b1[0]) for y in (b0[1], b1[1])]
    for sw in SWG:
        if sw[1] != it['fl']:
            continue
        if any(p[2] < sw[6] + 0.02 and in_swing(p, sw, 0.03) for p in cand):
            if it['type'] in ('dau_bao_khoi', 'dau_bao_nhiet', 'den_tran', 'cam_bien', 'o_cam_san'):
                continue
            issues[it['id']].append(f'trong vùng quét cánh cửa {sw[0]}')

# furniture clash for wall-mounted points (switch/socket/board behind tall furniture)
TALL = ('wardrobe', 'fridge', 'shoe_cabinet', 'tv', 'kitchen_counter', 'counter', 'low_cabinet', 'upper_cabinet', 'sideboard',
        'shelf', 'dresser', 'window_bench', 'desk', 'water_heater', 'washer', 'toilet', 'basin', 'vanity', 'bed', 'sofa')
for it in items:
    if it['kind'] != 'point' or it['type'] in ('dau_bao_khoi', 'dau_bao_nhiet', 'den_tran', 'cam_bien', 'wifi_ap',
                                                 'o_cam_san', 'quat_hut', 'den_su_co', 'den_exit', 'camera'):
        continue
    p = it['pts'][0]
    for f in S['furniture']:
        if f['fl'] != it['fl'] or f.get('type') not in TALL or not f.get('b'):
            continue
        for b in f['b']:
            if b[0] - 0.01 <= p[0] <= b[3] + 0.01 and b[1] - 0.01 <= p[1] <= b[4] + 0.01 and b[2] - 0.02 <= p[2] <= b[5] + 0.02:
                if f['type'] in ('kitchen_counter', 'counter', 'upper_cabinet') and it['type'] in ('dau_cho_bep_tu', 'o_cam'):
                    continue   # ổ trong tủ bếp / trên mặt quầy (chủ ý)
                if f['type'] == 'shelf' and it['_key'] == 'E-K3':
                    continue
                if f['type'] in EXEMPT_FURN and it['type'] in ('o_cam', 'internet_tv'):
                    continue   # ổ sau tủ lạnh / sau TV / trên mặt bàn (chủ ý)
                issues[it['id']].append(f'sau/ trong đồ {f["ref"]} ({f["type"]})')

# wall-mounted devices must sit on a wall / column / post (plan distance ≤ 0,07 m, z within the surface)
WALL_TYPES = ('cong_tac', 'cong_tac_2_cuc', 'o_cam', 'internet_tv', 'hop_mang', 'dau_noi_binh_nl', 'dau_cho_bep_tu',
              'o_cam_ups', 'dau_cho_pv', 'cau_dao_cach_ly', 'den_tuong', 'to_hop_bao_chay', 'tu_dieu_khien_bom')
MS = {fl: mount_surfaces(fl) for fl in ('T1', 'T2', 'T3', 'SITE', 'MAI')}
GLASS_WALLS = {w['ref'] for w in S['walls'] if str(w.get('mat', '')).startswith('glass')}
for it in items:
    if it['kind'] != 'point' or it['type'] not in WALL_TYPES:
        continue
    if it['type'] == 'dau_cho_dieu_hoa' and it['pts'][0][2] < 7.0 and 'cassette' in it['label']:
        continue
    p = it['pts'][0]
    fls = [it['fl']] + (['T1'] if it['fl'] == 'SITE' else []) + (['T2', 'T3', 'SITE'] if it['fl'] in ('T2', 'T3') else [])
    best, bref = 9.9, ''
    for fl in fls:
        for x0, y0, x1, y1, z0, z1, ref in MS.get(fl, []):
            if z0 - 0.05 <= p[2] <= z1 + 0.05:
                dd = box_dist_xy(p, (x0, y0, 0, x1, y1, 0))
                if dd < best:
                    best, bref = dd, ref
    if bref in GLASS_WALLS and best <= 0.07:
        issues[it['id']].append(f'thiết bị gắn trên vách kính {bref}')
    if it['type'] == 'cau_dao_cach_ly' and it['fl'] == 'MAI':
        continue                     # bắt khung giá GD-CN (thanh ray) – kiểm bằng mắt trên hình MÁI
    if best > 0.07:
        issues[it['id']].append(f'thiết bị gắn tường cách mặt tường/ cột gần nhất {best:.2f} m')

# boards not in WC / kitchen
BAD_ROOMS = ('WC', 'Bếp')
for f in DB:
    it = [i for i in items if i['_key'] == f'DB-{f}'][0]
    c = {'A': (7.50, -0.30), 'B': (7.90, -6.25), 'VP': (8.30, -6.60), 'D': (6.75, -3.50), 'E': (5.35, -5.20),
         'G': (10.70, -5.20)}[f]
    rr = room_at(DB[f]['fl'], c)
    nm = rr['name'] if rr else '?'
    rep.append(f'  DB-{f}: phòng {rr["ref"] if rr else "?"} {nm[:30]}' + ('  ← XEM' if any(b in nm for b in BAD_ROOMS) else ''))

# risers: plan distance to beams/steel at each slab they cross
slab_bands = [('sàn T2 (+3,50…3,60)', 3.20, 3.60), ('sàn T3/ mái cũ (+7,10…7,20)', 6.80, 7.20), ('mái ALC', 10.55, 11.40)]
riser_rep = []
for it in items:
    if it['kind'] != 'riser':
        continue
    a, b = it['pts'][0], it['pts'][-1]
    x, y = a[0], a[1]
    rr = (it['d_mm'] or 20) / 2000.0
    rows = []
    for nm, z0, z1 in slab_bands:
        if not (min(a[2], b[2]) <= z1 and max(a[2], b[2]) >= z0 - 0.3):
            continue
        near = []
        for kind, ref, bx in OBS:
            if bx[5] > z0 and bx[2] < z1 + 0.6:
                dd = box_dist_xy((x, y), bx) - rr
                near.append((round(dd, 3), f'{kind} {ref}'))
        for tag, ax, s_, e_, bw, hh in STEEL:
            i_, j_ = (0, 1) if ax == 'x' else (1, 0)
            lo, hi = min(s_[i_], e_[i_]), max(s_[i_], e_[i_])
            q = (x, y)
            t_ = max(0.0, min(1.0, (q[i_] - s_[i_]) / (e_[i_] - s_[i_])))
            zc = s_[2] + t_ * (e_[2] - s_[2])
            if not (z0 - 0.3 <= zc <= z1 + 0.3):
                continue
            d_al = max(lo - q[i_], 0, q[i_] - hi)
            d_ac = max(abs(q[j_] - s_[j_]) - bw / 2, 0)
            near.append((round(math.hypot(d_al, d_ac) - rr, 3), f'thép {tag}'))
        near.sort()
        rows.append(f'{nm}: gần nhất {near[0] if near else "-"}')
    rooms = []
    for fl in ('T1', 'T2', 'T3'):
        zf = FL[fl]
        if min(a[2], b[2]) <= zf + 2.5 and max(a[2], b[2]) >= zf:
            r_ = room_at(fl, (x, y))
            rooms.append(f'{fl}:{r_["ref"] if r_ else "ngoài nhà"}')
    riser_rep.append(f'  {it["id"]:<12} {it["_key"]:<10} ({x:.2f}; {y:.2f}) z {a[2]:.2f}→{b[2]:.2f}  {", ".join(rooms)}  | ' + ' | '.join(rows))

# server room: nothing wet; boards not under AC
srv = room('T3-15')['poly']
wet_in_srv = [i['id'] for i in items if i['fl'] == 'T3' and i['kind'] == 'pipe' and i['type'] == 'ong_hut_khi'
              and any(pip(p, srv) for p in i['pts'])]


# ============================================================ COVERAGE: every fixture / room of T2, T3 served
NEED = {'water_heater': (('dau_noi_binh_nl',), '', 0.8), 'hob': (('dau_cho_bep_tu',), '', 0.6),
        'washer': (('o_cam',), 'máy giặt', 1.0), 'fridge': (('o_cam',), 'tủ lạnh', 0.9),
        'ac_indoor': (('dau_cho_dieu_hoa',), '', 1.0), 'ac_cassette': (('dau_cho_dieu_hoa',), '', 0.6),
        'tv': (('internet_tv',), '', 1.2), 'bed': (('o_cam',), '', 1.6), 'desk': (('o_cam', 'o_cam_san'), '', 1.3),
        'meeting_table': (('o_cam_san',), '', 1.5), 'sink': (('o_cam',), 'mặt bếp', 1.6)}
cov_rows, cov_bad = [], []
pts_by = defaultdict(list)
for it in items:
    if it['kind'] == 'point':
        pts_by[(it['fl'], it['type'])].append(it)
for f in S['furniture']:
    if f['fl'] not in ('T2', 'T3') or f.get('type') not in NEED or not f.get('b'):
        continue
    types, kw, dmax = NEED[f['type']]
    if f['type'] == 'sink' and f['room'] in ('T2-04', 'T2-08', 'T2-11'):
        continue
    b = f['b'][0]
    best = (99, None)
    for t in types:
        for it in pts_by[(f['fl'], t)]:
            if kw and kw not in it['label']:
                continue
            d_ = box_dist_xy(it['pts'][0], (b[0], b[1], 0, b[3], b[4], 0))
            if d_ < best[0]:
                best = (d_, it['id'])
    ok = best[0] <= dmax
    (cov_rows if ok else cov_bad).append(f"{f['ref']} ({f['type']}) → {best[1]} {best[0]:.2f} m")
# concept T3 indoor units (not in scene) + server unit
for u in C['aircon']['indoor']:
    if u.get('existing_in_scene'):
        continue
    x, y, z = u['pos']
    best = min(((math.dist((x, y), it['pts'][0][:2]), it['id']) for it in pts_by[('T3', 'dau_cho_dieu_hoa')]), default=(99, None))
    moved = {'D-ML-ngu': (1.60, -3.42), 'E-ML-ngu': (1.20, -7.40)}.get(u['id'])
    if moved:
        best = min(((math.dist(moved, it['pts'][0][:2]), it['id']) for it in pts_by[('T3', 'dau_cho_dieu_hoa')]))
    (cov_rows if best[0] <= 1.0 else cov_bad).append(f"dàn lạnh khái niệm {u['id']} → {best[1]} {best[0]:.2f} m"
                                                    + (' (vị trí dời)' if moved else ''))
# rooms: light + (switch | sensor) + smoke detector where the PCCC dossier puts one
for r in S['rooms']:
    if r['fl'] not in ('T2', 'T3'):
        continue
    inside = [it for it in items if it['kind'] == 'point' and it['fl'] == r['fl'] and pip(it['pts'][0], r['poly'])]
    lights = [i for i in inside if i['type'] in ('den_tran', 'den_tuong')]
    ctrl = [i for i in items if i['kind'] == 'point' and i['fl'] == r['fl'] and i['type'] in ('cong_tac', 'cam_bien')
            and any(i['circuit'] == l['circuit'] for l in lights)]
    msg = f"{r['ref']} {r['name'][:22]}: {len(lights)} đèn, {len(ctrl)} công tắc/cảm biến (cùng mạch)"
    (cov_rows if lights and (ctrl or r['ref'] in ('T3-01b',)) else cov_bad).append(msg)
print('\n[F] phục vụ thiết bị/ phòng T2+T3 – KHÔNG ĐẠT:', cov_bad or 'không có')
print(f'    đạt: {len(cov_rows)} mục')


# ============================================================ cross-check with concept services (pipes of other systems)
def _poly_samples(pts, step=0.05):
    for a, b in zip(pts[:-1], pts[1:]):
        yield from seg_samples(a, b, step)


CON = []
for c in C['drainage']['collectors']:
    CON.append((f"thoát {c['id']}", c['pts'], c['dia'] / 2000.0))
for k_, r_ in C['water_supply']['risers'].items():
    if isinstance(r_, dict) and 'pts' in r_:
        CON.append((f'cấp {k_}', r_['pts'], r_.get('dia', 32) / 2000.0))
for g in C['aircon']['routes']:
    CON.append((f"gas {g['id']}", g['pts'], 0.035))
xcheck = []
for it in items:
    if it['kind'] not in ('pipe', 'riser'):
        continue
    r = (it['d_mm'] or 20) / 2000.0
    for nm, pts, rc in CON:
        dmin = 9.9
        for p in _poly_samples(it['pts'], 0.05):
            for q in _poly_samples(pts, 0.05):
                if abs(p[0] - q[0]) < 0.4 and abs(p[1] - q[1]) < 0.4 and abs(p[2] - q[2]) < 0.4:
                    dmin = min(dmin, math.dist(p, q) - r - rc)
        if dmin < 0.03:
            shared = it['_key'] in ('r-dh-d', 'r-dh-e', 'P-AC1', 'P-AC2', 'P-AC3', 'r-mai-d', 'r-mai-e') and nm.startswith('gas')
            xcheck.append(f"{it['id']} {it['_key']} ↔ {nm}: khe {dmin:.2f} m" + (' (chủ ý: chung máng/ chụp với ống gas)' if shared else ''))
# concept aircon / gas routes vs structure & openings (info for the aircon author)
con_ac = []
for g in C['aircon']['routes']:
    hits = set()
    for p in _poly_samples(g['pts'], 0.03):
        for kind, ref, bx in OBS:
            if inside_box(p, bx, 0.0):
                hits.add(f'{kind} {ref}')
        for kind, ref, bx, fl in OPN:
            if inside_box(p, bx, 0.0):
                hits.add(f'{kind} {ref}')
        for tag in steel_hit(p, 0.0, STEEL):
            hits.add(f'thép {tag}')
    if hits:
        con_ac.append(f"{g['id']}: " + ', '.join(sorted(hits)))
print('\n[G] tuyến điện sát ống của hệ khác (khái niệm):', xcheck or 'không')
print('[H] tuyến gas khái niệm cắt kết cấu/ ô cửa (thông tin):', con_ac or 'không')

# ============================================================ CALCULATIONS
U1, U3, COS, RHO = 230.0, 400.0, 0.9, 0.0225


def du1(L, I, S_, cos=COS):
    return round(200.0 * L * I * (RHO / S_) * cos / U1, 2)


def du3(L, I, S_, cos=COS, x=0.00008):
    return round(100.0 * math.sqrt(3) * L * I * ((RHO / S_) * cos + x * math.sqrt(1 - cos * cos)) / U3, 2)


IZ = {1.5: 17.5, 2.5: 24.0, 4.0: 32.0, 6.0: 41.0, 10.0: 57.0, 16.0: 76.0}   # Cu/PVC B1 2 dây mang tải, 30 °C (IEC 60364-5-52 B.52.4)
K_T = 0.94   # 35 °C, PVC

CIRDEF = {  # n: (thiết bị, cáp mm², ống, cosφ)
    1: ('MCB 1P 10A 6 kA', 1.5, 'Ø20', 0.95), 2: ('RCBO 1P+N 16A 30 mA', 2.5, 'Ø20', 0.95),
    3: ('RCBO 1P+N 20A 30 mA', 2.5, 'Ø20', 0.9), 4: ('RCBO 1P+N 20A 30 mA', 2.5, 'Ø20', 0.9),
    5: ('MCB 2P 32A', 6.0, 'Ø25 (ống riêng)', 1.0), 6: ('RCBO 1P+N 20A 30 mA', 4.0, 'Ø20', 1.0),
    7: ('RCBO 1P+N 16A 30 mA', 2.5, 'Ø20', 0.95), 8: ('MCB 2P 20A', 4.0, 'Ø25', 0.9), 9: ('MCB 1P 16A (trống)', None, '-', 1)}
IN = {1: 10, 2: 16, 3: 20, 4: 20, 5: 32, 6: 20, 7: 16, 8: 20}
DH_W = {'A': 1800, 'B': 1800, 'VP': 3200, 'D': 2100, 'E': 2100, 'G': 2400}
FEEDER_L = {}


def route_len(key):
    it = [i for i in items if i['_key'] == key][0]
    return sum(math.dist(a, b) for a, b in zip(it['pts'][:-1], it['pts'][1:]))


# feeder lengths TĐ-KT → DB (along drawn routes)
L_kt_kdien = route_len('r-t3-kdien') + route_len('K-DIEN')
FEEDER_L['A'] = L_kt_kdien + route_len('r-t2-a')
FEEDER_L['B'] = L_kt_kdien + route_len('r-t2-b')
FEEDER_L['VP'] = L_kt_kdien + route_len('r-t2-vp')
FEEDER_L['D'] = 1.0 + 0.85 + route_len('r-t3-d')
FEEDER_L['E'] = 1.0 + 0.85 + 0.6 + route_len('r-t3-e')
FEEDER_L['G'] = route_len('r-sub-kt') + (10.70 - 8.10) + route_len('r-t3-g')
L_sub = route_len('r-sub-ngam') + route_len('R-NGOAI') + (RNG[0] - 8.10 + 0.4) + route_len('r-sub-kt')
L_t1 = route_len('r-t1-ngam')
DEMAND = {'A': 5.2, 'B': 5.7, 'VP': 6.4, 'D': 6.0, 'E': 6.0, 'G': 6.3, 'CHUNG': 3.6, 'SAC': 1.9, 'T1': 10.2}
PHASE = {'A': 'L2', 'B': 'L2', 'D': 'L2', 'VP': 'L3', 'E': 'L3', 'CHUNG': 'L3', 'SAC': 'L3', 'G': 'L1', 'T1': 'L1'}

ph_kw = defaultdict(float)
for g, kw in DEMAND.items():
    ph_kw[PHASE[g]] += kw
I_sub = round(16.9 * 0.85 * 1000 / (230 * COS), 1)          # pha L2 khu cho thuê (A+B+D) × k_đt 0,85
du_sub = du3(L_sub, I_sub, 25.0)

sched = {}
du_worst = []
for f in DB:
    b = DB[f]['c']
    Ib_f = round(DEMAND[f] * 1000 / (230 * COS), 1)
    du_f = du1(FEEDER_L[f], Ib_f, 10.0)
    rows = []
    cmap = VPCIR if f == 'VP' else FCIR
    for n in cmap:
        pts = [i for i in items if i['circuit'] == fc(f, n) and i['kind'] == 'point']
        dev, S_, cond, cos = CIRDEF[n]
        if n == 8:
            P_w = DH_W[f]
        else:
            P_w = sum(i['_w'] for i in pts)
            if n in (3, 4):
                P_w = min(P_w, 2500 if n == 3 else 2800)
        if n == 9 or S_ is None:
            rows.append({'mạch': fc(f, n), 'thiết bị': 'MCB 1P 16A (dự phòng)', 'cáp': '-', 'P_đặt_W': 0})
            continue
        if (not pts or not any(i['_w'] for i in pts)) and n != 8 and n != 1 and n != 2:
            rows.append({'mạch': fc(f, n), 'thiết bị': dev + ' (dự phòng, chưa dùng)', 'cáp': f'Cu/PVC 2×{S_}+E', 'P_đặt_W': 0})
            continue
        zc = (FL['T2'] if DB[f]['fl'] == 'T2' else FL['T3']) + 3.0
        if n == 8:
            L = route_len({'A': 'r-t2-a', 'B': 'r-t2-b', 'VP': 'r-t2-vp', 'D': 'r-dh-d', 'E': 'r-dh-e', 'G': 'r-dh-g'}[f])
            if f in ('A', 'B', 'VP'):
                L += route_len('K-DIEN') + route_len('r-dh-t2') + 4.0
            else:
                L += 3.5 if f != 'G' else 1.5
        else:
            L = max(abs(p['pts'][0][0] - b[0]) + abs(p['pts'][0][1] - b[1]) + abs(zc - b[2]) + abs(zc - p['pts'][0][2])
                    for p in pts) * 1.15
        Ib = round(P_w / (230 * cos), 1)
        Iz = round(IZ[S_] * K_T, 1)
        du_c = du1(L, Ib, S_, cos)
        ok = Ib <= IN[n] <= Iz
        tot = round(du_sub + du_f + du_c, 2)
        du_worst.append((tot, fc(f, n)))
        rows.append({'mạch': fc(f, n), 'thiết bị': dev, 'cáp': f'Cu/PVC 2×{S_}+E{S_ if S_ <= 16 else 16} trong ống {cond}',
                     'số điểm': len(pts), 'P_đặt_W': round(P_w), 'Ib_A': Ib, 'In_A': IN[n], 'Iz_A (35 °C)': Iz,
                     'Ib≤In≤Iz': 'đạt' if ok else 'XEM', 'L_m': round(L, 1), 'ΔU_mạch_%': du_c, 'ΔU_tổng_%': tot,
                     'pha': PHASE[f]})
    sched[f'DB-{f}'] = {'vị trí': f'({b[0]:.2f}; {b[1]:.2f}; {b[2]:+.2f}) {DB[f]["fl"]}', 'cấp từ': f'TĐ-KT/{f} RCBO 2P 40A 300 mA S',
                        'cáp nhánh': f'Cu/PVC 2×10+E10, L ≈ {FEEDER_L[f]:.1f} m, Ib = {Ib_f} A (P_tt {DEMAND[f]} kW), '
                                     f'Iz = {IZ[10.0] * K_T * 0.8:.1f} A (35 °C, 3 mạch chung ống ×0,8), ΔU = {du_f} %',
                        'tổng tủ': 'MCB 2P 40A 6 kA (cầu dao chính người thuê)', 'mạch': rows}

c_rows = []
for n in CCIR:
    pts = [i for i in items if i['circuit'] == cc(n) and i['kind'] == 'point']
    P_w = sum(i['_w'] for i in pts)
    dev = {1: 'MCB 1P 10A', 2: 'MCB 1P 10A', 3: 'MCB 1P 10A + timer + quang', 4: 'MCB 1P 10A (nhãn KHÔNG CẮT)',
           5: 'MCB 1P 10A (nhãn KHÔNG CẮT)', 6: 'MCB 1P 10A (nhãn KHÔNG CẮT)', 7: 'RCBO 1P+N 16A 30 mA loại A',
           8: 'RCBO 1P+N 16A 30 mA loại A', 9: 'MCB 1P 16A', 10: 'RCBO 1P+N 16A 30 mA', 11: 'RCBO 1P+N 16A 30 mA',
           12: 'RCBO 1P+N 16A 30 mA', 13: 'MCB 1P 6A (dự phòng)', 14: 'MCB 2P 25A (dự phòng)', 15: 'MCB 1P 16A (dự phòng)'}[n]
    S_ = 1.5 if n in (1, 2, 3, 4, 5, 6, 13) else 2.5
    c_rows.append({'mạch': cc(n), 'thiết bị': dev, 'cáp': f'Cu/PVC 2×{S_}+E' if n not in (14, 15) else '-',
                   'số điểm': len(pts), 'P_đặt_W': round(P_w), 'Ib_A': round(P_w / (230 * 0.9), 2)})

counts = Counter((i['fl'], i['type']) for i in items)
by_fl = defaultdict(dict)
for (fl, t), n in sorted(counts.items()):
    by_fl[fl][t] = n

calc = {
    'phu_tai': {
        'nguồn': 'số phụ tải tính toán từng nhóm giữ theo khái niệm (new_concept.json electrical.loads); bảng mạch bên dưới kiểm lại từng mạch',
        'P_tt_kW': DEMAND, 'tổng_kW': round(sum(DEMAND.values()), 1), 'k_đt_giữa_nhóm': 0.7,
        'P_tt_nhà_kW': round(sum(DEMAND.values()) * 0.7, 1), 'S_kVA (cosφ 0,9)': round(sum(DEMAND.values()) * 0.7 / 0.9, 1),
        'I_nếu_1_pha_A': round(sum(DEMAND.values()) * 0.7 * 1000 / (220 * 0.9), 1),
        'I_3_pha_A': round(sum(DEMAND.values()) * 0.7 * 1000 / (math.sqrt(3) * 380 * 0.9), 1),
        'kết luận': 'phải nâng 3 pha 380/220 V (1 pha hiện hữu MCB 50 A ≈ 11 kVA không đủ); xin EVN 40 kVA',
        'chia_pha_kW (tổng, chưa k_đt)': {k: round(v, 1) for k, v in sorted(ph_kw.items())},
        'chia_pha_nhóm': PHASE,
        'lệch_pha_%': round(100 * (max(ph_kw.values()) - min(ph_kw.values())) / (sum(ph_kw.values()) / 3), 1),
    },
    'cap_tong': {
        'TCT → TĐ-KT (cho thuê)': {
            'thiết bị': 'MCCB 3P 80A (Icu ≥ 10 kA) tại TCT', 'cáp': 'Cu/XLPE/PVC 4×25 + E16',
            'L_m': round(L_sub, 1), 'Ib_pha_max_A': I_sub,
            'Iz_A': '≈ 94 A (XLPE, 3 dây mang tải, ống trên tường/ máng, 30 °C) × 0,96 (35 °C) ≈ 90 A ≥ 80 A',
            'ΔU_%': du_sub, 'ghi_chú': 'Ib pha L2 = (A+B+D) 16,9 kW × k_đt 0,85 / (230 × 0,9)'},
        'TCT → TĐT-T1 (nhà chủ)': {'thiết bị': 'MCB 2P 63A + RCCB 2P 63A 300 mA S', 'cáp': 'Cu/PVC 2×16 + E16 (HDPE Ø40)',
                                    'L_m': round(L_t1, 1), 'Ib_A': round(10.2 * 1000 / (230 * COS), 1),
                                    'Iz_A': round(IZ[16.0] * K_T, 1), 'ΔU_%': du1(L_t1, round(10.2 * 1000 / (230 * COS), 1), 16.0)},
        'TĐ-KT → TĐ-C (dùng chung)': {'thiết bị': 'RCBO 2P 32A 300 mA S', 'cáp': 'Cu/PVC 2×6 + E6', 'L_m': 1.0,
                                      'Ib_A': round(3.6 * 1000 / (230 * COS), 1), 'Iz_A': round(IZ[6.0] * K_T, 1)},
        'TCT → ổ sạc': {'thiết bị': 'RCBO 1P+N 25A 30 mA + timer', 'cáp': 'Cu/PVC 2×4 + E4', 'L_m': round(route_len('r-sac'), 1),
                        'Ib_A': round(2400 / 230, 1), 'ΔU_%': du1(route_len('r-sac'), round(2400 / 230, 1), 4.0, 1.0)},
        'nhánh tủ căn': {f'DB-{f}': {'L_m': round(FEEDER_L[f], 1), 'Ib_A': round(DEMAND[f] * 1000 / (230 * COS), 1),
                                    'ΔU_%': du1(FEEDER_L[f], round(DEMAND[f] * 1000 / (230 * COS), 1), 10.0)} for f in DB},
        'MCCB_tổng_TCT': '3P 100A (≥ 1,25 × 60,6 A; chọn lọc với 80A + 63A phía dưới); công tơ EVN trực tiếp 10(100) A',
    },
    'sut_ap': {'giới_hạn': '3 % chiếu sáng, 5 % mạch khác tính từ điểm đấu EVN (IEC 60364-5-52 G.52.1 – TCVN 9207:2012 dẫn chiếu)',
               'xấu_nhất': sorted(du_worst, reverse=True)[:5],
               'kết_luận': 'đạt' if max(du_worst)[0] <= 5.0 else 'XEM'},
    'bang_mach_tu_can': sched,
    'bang_mach_TĐ-C': c_rows,
    'TĐ-KT': {'vào': 'MCCB 3P 80A', 'ra': [f'TĐ-KT/{f}: công tơ con → RCBO 2P 40A 300 mA S → DB-{f} (pha {PHASE[f]})' for f in DB]
              + ['TĐ-KT/CHUNG: công tơ con → RCBO 2P 32A 300 mA S → TĐ-C (pha L3)'],
              'chọn lọc RCD': '300 mA S (trễ) ở TĐ-KT trên 30 mA tức thời ở tủ căn → lỗi ổ cắm/WC chỉ nhảy RCBO trong căn',
              'kích thước': '≈ 800 × 900 × 200 (7 công tơ + 7 RCBO 2P + MCCB) – tường T3-W15 y −6,00…−6,80'},
    'tiep_dia': {'sơ đồ': 'TT (theo khái niệm): cọc tại TCT R_A ≤ 4 Ω; PE Cu 16 tới TĐ-KT, PE theo từng cáp nhánh tới mọi tủ',
                 'kiểm tra': 'R_A × IΔn = 4 Ω × 0,3 A = 1,2 V ≤ 50 V (RCD 300 mA S bảo vệ chạm gián tiếp cho cả mạch chỉ có MCB: '
                             'đèn, bếp từ, điều hòa); 30 mA cho ổ cắm + toàn bộ WC + bình NL + máy giặt + bơm + ổ mái',
                 'đẳng thế phụ': 'mỗi WC: nối đẳng thế ống kim loại, bình NL, khung kim loại về PE (QCVN 12:2014)',
                 'mái': 'giá GD-CN, giá bồn, bồn inox, khung pin (sau này) nối PE qua cáp điều hòa/ bơm; chống sét đánh thẳng: xem câu hỏi'},
    'su_co_exit': {'số_lượng': {'đèn sự cố': sum(1 for i in items if i['type'] == 'den_su_co'),
                                'EXIT': sum(1 for i in items if i['type'] == 'den_exit')},
                   'hồ sơ PCCC': '18 đèn sự cố + 8 EXIT (03_thuyet_minh mục 10, 04_du_toan 4.1–4.2)',
                   'mạch': 'SC-T2 (4 đèn + 3 EXIT), SC-T3 (4 + 3), SC-THANG (8 + 2) từ TĐ-C; SC-T1 (2) từ TĐT-T1; MCB 1P 10A '
                           'riêng, không qua công tắc, cáp 2×1,5+E trong ống thép (ngoài trời) / PVC chống cháy (trong nhà)',
                   'thiết bị': 'pin ≥ 120 phút (TCVN 13456:2022), tự kiểm tra; ngoài trời IP65; EXIT nền xanh chữ trắng +2,0…2,7 m'},
    'ong_luon_K-DIEN': {'ống 1 Ø50': '3 × (2×10 + E10) → tiết diện ≈ 3 × 3 × 33 mm² ≈ 300 mm² / 1 960 mm² ≈ 15 % (≤ 40 %)',
                        'ống 2 Ø50': '3 × (2×4 + E4) điều hòa + 3 × (2×1,5/2,5 + E) mạch chung T2 ≈ 330 mm² ≈ 17 %',
                        'ống 3 Ø50': '4 × Cat6 + 2 × Cat6 camera + dự phòng báo cháy'},
    'diem_dien_theo_tang': {fl: by_fl[fl] for fl in ('SITE', 'T1', 'T2', 'T3', 'MAI') if fl in by_fl},
    'self_check': {},
}

# ============================================================ report
rep_all = ['=== dx_dien_build: tự kiểm tra ===', f'tổng hạng mục: {len(items)}']
rep_all.append('\n[A] va chạm / điểm không hợp lệ:')
for it in items:
    if it['id'] in issues:
        rep_all.append(f'  {it["id"]:<12} {it["_key"]:<12} {it["type"]:<18} ' + '; '.join(sorted(set(issues[it["id"]]))))
rep_all.append('\n[B] tủ điện căn – phòng:')
rep_all += rep
rep_all.append('\n[C] trục đứng / lỗ xuyên – phòng từng tầng + khoảng cách mép lỗ tới dầm/thép:')
rep_all += riser_rep
rep_all.append(f'\n[D] ống gió/ nước trong phòng server: {wet_in_srv or "không"}')
rep_all.append(f'\n[E] sụt áp xấu nhất: {sorted(du_worst, reverse=True)[:3]}')
print('\n'.join(rep_all))

calc['self_check'] = {
    'phương pháp': 'tools/dx_dien_build.py: lấy mẫu 2 cm dọc mọi tuyến/ trục so với hộp cột BTCT, dầm BTCT (trừ sê nô), thép '
                   'thẳng (cột, dầm, xà gồ, đan, giá), giằng tròn (khoảng cách tới tim), ô cửa đi/ cửa sổ (dày 0,26 m); điểm/ hộp so '
                   'với cùng vật cản + vùng quét cánh cửa + đồ nội thất cao; trục đứng: khoảng cách mép lỗ tới dầm/ thép ở từng sàn.',
    'kết_quả': {it['id']: sorted(set(v)) for it in items for k_, v in issues.items() if k_ == it['id']},
    'trục_đứng': [r.strip() for r in riser_rep],
    'tủ_căn_trong_phòng': [r.strip() for r in rep],
    'phục_vụ_thiết_bị_phòng': {'đạt': cov_rows, 'không_đạt': cov_bad},
    'sát_ống_hệ_khác': xcheck,
    'tuyến_gas_khái_niệm_cắt_kết_cấu (thông tin)': con_ac,
}


ASSUMPTIONS = [
    'Sơ đồ tiếp địa TT như khái niệm: cọc tại TCT R_A ≤ 4 Ω, PE đi theo mọi cáp. Vì TT nên mỗi nhánh tủ căn ở TĐ-KT dùng RCBO 2P 40A 300 mA loại S (bảo vệ chạm gián tiếp cho cả mạch chỉ có MCB: đèn, bếp từ, điều hòa); 30 mA tức thời cho ổ cắm, toàn bộ WC, bình NL, máy giặt, bơm, ổ mái (QCVN 12:2014).',
    'Điều hòa: mỗi căn 1 dàn nóng multi trên mái (chủ nhà chốt 09/11). Máy multi nhận nguồn ở DÀN NÓNG, dàn lạnh lấy nguồn + tín hiệu qua cáp liên kết đi chung ống gas → mỗi căn 1 mạch MCB 2P 20A, Cu 2×4+E4 từ tủ căn lên mái + cầu dao cách ly IP65 cạnh dàn nóng (khái niệm ghi "mỗi máy lạnh 16A" – chỉ đúng với máy đơn). Ở dàn lạnh chỉ có "đầu chờ cáp liên kết" +2,20. Máy server là máy đơn 9 000 BTU: đấu nguồn theo NSX.',
    'Phụ tải tính toán từng nhóm giữ theo khái niệm (A 5,2 / B 5,7 / VP 6,4 / D 6,0 / E 6,0 / G 6,3 / chung 3,6 / sạc 1,9 / T1 10,2 kW; k_đt 0,7). Từng mạch tính Ib = P/(230·cosφ) (cosφ 0,9; đèn 0,95; bếp, bình 1,0); ρ Cu 70 °C = 0,0225 Ω·mm²/m; Iz theo IEC 60364-5-52 bảng B.52.4 (PVC, cách B1, 2 dây mang tải) × 0,94 (35 °C); mỗi mạch nhánh một ống riêng, cáp nhánh tủ căn × 0,8 (3 cáp chung ống).',
    'Cao độ từ sàn hoàn thiện: công tắc +1,25 (phía chốt khóa cửa); ổ cắm +0,35; đầu giường +0,70; mặt bếp +1,10; máy giặt +1,20 (B: +0,60 ngoài hốc máy); tủ lạnh +0,50; hút mùi +2,10 trong tủ trên; đầu chờ điều hòa +2,20; đầu nối bình NL +2,20…2,50 (trên vùng 1 khi bình nằm trong khu tắm); tủ căn tâm +1,50 (G +1,65); EXIT +2,30; đèn sự cố +2,50 hoặc ốp trần.',
    'Trần: căn A, B = mặt dưới sàn cũ +7,10 (ống nổi sát trần, sơn hoặc trong phào); trần thả +6,50 ở WC A, dải bếp A, bếp B (x ≥ 3,6), WC VP (khái niệm); WC B trần thả +6,60 (giả định); VP trần +6,60 (hiện có); hành lang và lối đi T2 không trần → ống kẹp dưới dầm thép sàn T3 (đáy +6,95) ở +6,78. T3 là mái lộ: đèn ốp giữa các thanh đan, cáp trong máng ốp (chung máng ống gas); WC T3 trần thả +9,80.',
    'Tường ALC chỉ cắt rãnh đứng nông theo hướng dẫn NSX (không cắt ngang tấm). Cột, dầm BTCT và thép KHÔNG đục: thiết bị trên cột dùng hộp nổi (cột 2/B, cột 3/B), ống kẹp bằng đai.',
    'Đầu báo khói/ nhiệt và tổ hợp chuông–đèn–nút: loại không dây chạy pin theo hồ sơ PCCC (ĐC-10) → không đi dây. Chừa ống K-DIEN số 3 + MCB TĐ-C/13 nếu PC07 buộc hệ có tủ trung tâm (PA3).',
    'Máy hút mùi 5 bếp: loại tuần hoàn lọc than (không ống thải) – các bếp đều nằm sát tường ranh hoặc tường trong.',
    'Quạt hút: WC A, B, D gắn vào ô thoáng có sẵn ở tường sau (thay 1 ô kính lật); WC E, G không có tường ngoài được mở (T3-W02 là tường ranh) → ống Ø100 lên chụp mái mới P-QH1; WC VP → ống Ø100 trong trần VP ra cửa gió mặt tiền.',
    'Mạng: chủ nhà kéo internet về rack phòng KT (ONT + switch PoE); mỗi căn 1 Cat6 home-run tới hộp mạng (router Wi-Fi) + ổ RJ45 ở phòng khách, PN; camera chỉ ở khu chung (tùy chọn).',
    'Vị trí đồ nội thất, cửa, tường lấy theo site/scene.json (17/11); thiết bị 2023 (dien-*, cap-*, dh-*) theo bản số hóa – phải dò lại tại chỗ trước khi đục.',
    'Đèn sự cố + EXIT: số lượng theo 03_thuyet_minh_PCCC mục 10 (18 đèn + 8 EXIT), vị trí theo 06_ban_ve_PCCC; 2 đèn "thang trên" có trong bảng đếm nhưng chưa vẽ → tự đặt (đánh dấu không chắc).',
    'Chia pha như khái niệm: L1 = G + nhà chủ; L2 = A, B, D; L3 = VP, E, dùng chung, sạc xe (lệch pha ≈ 8 %).',
    'Hệ tọa độ: theo scene (bắc = −x). Khái niệm gọi tường T3-W15 (x 6,76) là "tường tây" – trong file này ghi theo mã tường để khỏi nhầm.',
]
STANDARDS = [
    'QCVN 12:2014/BXD – Hệ thống điện của nhà ở và nhà công cộng: RCD ≤ 30 mA cho ổ cắm và toàn bộ mạch khu tắm; không đặt tủ trong WC, khu giặt; chèn kín lỗ cáp xuyên sàn/ tường; nối đẳng thế phụ WC.',
    'TCVN 9206:2012 – Đặt thiết bị điện trong nhà ở và công trình công cộng: tủ, công tắc, ổ cắm; mạch riêng cho thiết bị công suất lớn (bếp, bình NL, điều hòa).',
    'TCVN 9207:2012 – Đặt đường dẫn điện trong nhà ở và công trình công cộng: ống luồn, đi trong tường/ trần, khoảng cách với ống nước, ống gas.',
    'IEC 60364-5-52 (khả năng mang dòng B.52.4, sụt áp G.52.1: 3 % chiếu sáng, 5 % mạch khác) và IEC 60364-7-701 (vùng 0/1/2 khu tắm) – dùng để tính khi TCVN không cho bảng số.',
    'QCVN 06:2022/BXD (+ Sửa đổi 1:2023) – An toàn cháy: chèn bịt chống cháy lỗ xuyên, cáp cấp thiết bị PCCC.',
    'TCVN 13456:2022 – Chiếu sáng sự cố và chỉ dẫn thoát nạn: pin ≥ 120 phút, EXIT +2,0…2,7 m, mạch nguồn riêng.',
    'Hồ sơ PCCC (pccc/ho_so 03, 04, 06): ĐC-10 báo cháy không dây, ĐC-12 đèn sự cố/ EXIT, ĐC-19 thiết kế điện/ tủ nhánh/ RCBO/ công tơ riêng, ĐC-20 sạc xe ngoài trời; dẫn chiếu TCVN 13967 7.3.5 (tách dây khu cho thuê, đóng cắt riêng từng căn/ tầng/ thiết bị lớn), Luật PCCC 55/2024 Đ.24.',
    'TCVN 9385:2012 – Chống sét cho công trình xây dựng (đánh giá rủi ro, liên kết đẳng thế thiết bị trên mái).',
    'Quy định EVN/ Bộ Công Thương về cấp điện và bán lẻ điện cho người thuê nhà: nhà riêng lẻ 1 chủ thường chỉ 1 hợp đồng/ 1 công tơ EVN; công tơ con do chủ nhà lắp (có kiểm định) – nếu EVN Đà Nẵng đồng ý lắp công tơ riêng từng căn thì dùng phương án B. Cần xác minh với Điện lực Ngũ Hành Sơn.',
    'TCVN 4513:1988, TCVN 4474:1987 (cấp, thoát nước) – chỉ dùng để phối hợp: khoảng cách ống điện với ống nước/ thoát, không đặt thiết bị điện dưới ống nước, không có ống nước trong/ trên phòng server.',
]
OPEN_Q = [
    'Q-Đ1 (EVN): Điện lực Ngũ Hành Sơn có cấp 3 pha 40 kVA không? Có chịu lắp công tơ EVN riêng từng căn không? Nếu có → phương án B: cụm 8 công tơ ở TCT + 7 cáp 1 pha 2×10 lên R-NGOAI (thêm 2 ống Ø50, ≈ +15–20 triệu); nếu không → phương án đề xuất (1 công tơ EVN 3 pha + 7 công tơ con trong TĐ-KT).',
    'Q-Đ2 (chủ nhà): Công tơ con đặt trong phòng KT (khóa) – người thuê xem chỉ số bằng cửa có ô kính, ảnh chụp hằng tháng hay công tơ đọc từ xa (RS485/ Wi-Fi, +≈ 0,5–1 triệu/công tơ)?',
    'Q-Đ3 (chủ nhà): Tủ căn A đặt ở tường đông (trục C) cách cửa 2,4 m vì quanh cửa không có mảng tường (cửa sổ CS-A2 bệ 1,2 m) – đồng ý?',
    'Q-Đ4 (chủ nhà): Tủ căn D (khái niệm) đè đầu phải kệ TV D-ke-tv: thu kệ TV về x ≤ 6,50 hay dời tủ sang tường bếp T3-W22?',
    'Q-Đ5 (chủ nhà): Văn phòng: cửa và vách hành lang đều kính → cụm công tắc đặt cạnh tủ DB-VP (cách cửa 3 m) hay hộp nổi trên đố nhôm vách kính T2-W23 cạnh cửa? Bàn sát vách kính cần hộp ổ cắm âm sàn (lớp láng sân thượng cũ ≥ 40 mm?) hay máng sàn nổi? Vị trí pantry?',
    'Q-Đ6 (chủ nhà + KS kết cấu): Cửa phòng KT mở vào trong quét vùng 0,84 m – đã dời TĐ-KT, TĐ-C và ống K-DIEN ra khỏi vùng quét (K-DIEN mới (7,76; −5,45), lõi khoan cách dầm M-D5/8.1 0,115 m). Đồng ý, hay đổi cửa mở ra ngoài (sảnh – cần PCCC xem)?',
    'Q-Đ7 (chủ nhà + bên điều hòa): Chốt điều hòa multi → nguồn ở dàn nóng như đề xuất? 2 dàn lạnh khái niệm nằm trong tủ áo (D-ML-ngu, E-ML-ngu) → đề xuất dời lên tường T3-W27 / T3-W23. Lỗ P-AC3 cách giằng mái GM1 chỉ 0,035 m (mặt bằng) → đề xuất dời (6,40; −4,30); P-AC2 nằm ngay dưới dàn nóng CN-B. Tuyến gas G-VP (khái niệm) cắt vách kính T2-W22.',
    'Q-Đ8 (chủ nhà + KS kết cấu): Quạt hút WC E + WC G thoát lên chụp mái mới P-QH1 (5,95; −8,85) – lỗ xuyên mái thứ 7, ống WC G đi qua trần WC E 0,7 m. WC VP: ống Ø100 trong trần VP ra cửa gió thay ô kính trên cùng mặt tiền (xả ra lối đi T2-14) – hay đi lên mái qua hộp K3 mở rộng (phải khoan thêm sàn sê nô)?',
    'Q-Đ9 (chủ nhà): Ổ sạc xe: 3 ổ trên trụ thấp trong khu xe FX20 (x 16,6–18,6; y −1,05) theo hồ sơ PCCC, cách chân thang ≥ 2 m (khái niệm đặt ở (15,6; −5,6) – cách thang < 2 m). Giờ cho phép sạc (timer)? Thu tiền sạc theo công tơ con?',
    'Q-Đ10 (KS kết cấu + PCCC): Nếu làm FX02/FX03 (dời thang, nới ban công/ lối đi ra x ≈ 16,20) thì trục R-NGOAI (x 16,00) và tuyến đèn thang dưới mép DB2 phải dời ra x ≈ 16,30. Các đèn thang/ đèn sự cố trên trụ TH1–TH4 và dưới bản thang cần tay đỡ – thợ thép chốt.',
    'Q-Đ11 (chủ nhà): 3 dàn nóng điều hòa nhà chủ 2023 (dh-5…dh-8) đang ở mái BTCT cũ – nay là sàn T3 → phải dời (bên điều hòa đề xuất chỗ); mạch nguồn T1 giữ. Tủ TĐT-T1 2023 chưa có RCD → có muốn thêm RCBO 30 mA cho ổ cắm/ WC nhà chủ không?',
    'Q-Đ12 (chủ nhà): Bình nóng lạnh mới WC1 treo trên tường y −8,2 đoạn x 1,10–1,95 (giữa cửa sổ S6-WC1 và cửa D-WC1), dùng lại CB dien-53 ngoài cửa – đồng ý?',
    'Q-Đ13 (chủ nhà + KS điện): Chống sét đánh thẳng: nhà 3 tầng, đỉnh bồn +13,2 – cần đánh giá rủi ro theo TCVN 9385:2012. Tối thiểu nối đẳng thế giá bồn, giá dàn nóng, khung pin về PE; nếu cần: kim thu trên giá bồn + dây xuống góc trước (x 16,25; y −9,95) + cọc riêng ≤ 10 Ω liên kết cọc TCT.',
    'Q-Đ14 (chủ nhà): Có cấp Wi-Fi cho từng căn (hộp mạng + router) và lắp 5 camera khu chung (sảnh, hành lang, chân thang) không?',
    'Q-Đ15 (PC07): Có buộc thiết bị truyền tin báo cháy (ổ + UPS cạnh TĐT-T1) và tủ báo cháy trung tâm (PA3) không? Đã chừa ống + MCB.',
    'Q-Đ16 (chủ nhà): Pin mặt trời: chừa chỗ inverter + cầu dao DC trên tường T3-W18 phòng KT, ống chờ DC mái G → P-AC3 → máng hành lang; thiết kế riêng khi chốt.',
    'Q-Đ17 (chủ nhà): Bơm tăng áp T3 tính vào công tơ CHUNG; bơm cấp lên bồn (T1) vẫn ở tủ nhà chủ (công tơ EVN) – chia tiền điện bơm vào giá nước?',
]
DEVIATIONS = [
    'K-DIEN (7,06; −5,36) nằm trong vùng quét cánh cửa phòng KT (bản lề (6,86; −5,05), cánh 0,84 mở vào) và mép lỗ chỉ cách dầm DM1/B 0,08 m → dời (7,76; −5,45): cách bản lề 0,98 m, cách dầm M-D5/8.1 0,115 m, DM1/B 0,225 m.',
    'TĐ-KT (6,82; −5,75) nằm sau cánh cửa phòng KT khi mở (cánh nằm dọc x 6,86 tới y −5,89) → TĐ-KT (6,86; −6,40), TĐ-C (6,85; −7,20) trên cùng tường T3-W15.',
    'DB-A (7,92; −2,00) rơi vào ô cửa sổ CS-A2 (y −2,50…−1,45, bệ +4,80) → tường đông T2-W02 (7,50; −0,20).',
    'DB-B (7,97; −5,65) nằm sau cánh cửa D-T2-05 khi mở (cánh dọc x 7,76 tới y −5,79, khe tới mặt tủ 0,15 m – chỉ mở tủ được khi đóng cửa) → (7,97; −6,25).',
    'DB-VP (10,70; −5,22) là vách kính T2-W22 → tường ALC T2-W16a (8,18; −6,60).',
    'DB-G (10,80; −5,12) chạm cột thép C11 (x 10,94–11,06) → (10,70; −5,10), tâm +1,65; DB-D giữ nhưng trùng kệ TV (câu hỏi Q-Đ4).',
    'Dàn lạnh D-ML-ngu (3,76; −1,80) và E-ML-ngu (3,41; −8,60) nằm trong khối tủ áo cao tới +9,90 → đề xuất (1,60; −3,42) tường T3-W27 và (1,20; −7,40) tường T3-W23.',
    'Khái niệm "mỗi máy lạnh 16A (2,5)" → với multi chỉ 1 mạch/căn 2P 20A (2×4) tới dàn nóng.',
    'P-AC3 (6,20; −4,45) cách giằng mái GM1 0,035 m (mặt bằng) → dùng (6,40; −4,30) (cách GM1 0,21 m, DAN-05 0,33 m, dàn CN-SV 0,35 m). P-AC2 (3,25; −5,38) nằm dưới dàn nóng CN-B – để bên điều hòa xem.',
    'Tuyến sạc E-SAC tới (15,6; −5,6) cách thang < 2 m → ổ sạc trong khu xe FX20 của hồ sơ PCCC.',
    'Đèn sự cố: khái niệm 15 đèn (4 + 4 + 5 + 2) – hồ sơ PCCC đếm 18: đèn chiếu tới (16,35; −7,45) có ở cả T2 và T3, thêm 2 đèn thang trên. Đầu báo nhiệt bếp G theo độ lệch hồ sơ rơi vào PN G → dời vào bếp.',
    'R-NGOAI (15,95; −4,20) chạm mặt ngoài dầm thép DB2 (x 15,86–15,94) → x 16,00.',
    'Thông tin cho bên điều hòa: tuyến gas khái niệm G-VP (13,5; −5,3 → 8,4; −4,6 ở +6,75) cắt vách kính T2-W22 (kính cao tới +6,87, dầm thép DS-B1 ngay trên) – phải đi qua trần VP tới tường T2-W16a hoặc lên sàn T3 trong phòng KT; tuyến gas G/VP/SV ở +10,30 dọc hành lang T3 → máng cáp điện dời sang y −4,25 và các đoạn cáp cắt ngang nâng +10,55…10,62 hoặc hạ +10,08.',
    'Điều khiển bơm cấp theo phao bồn mái: khái niệm chưa có tín hiệu → đề xuất phao + bộ phát không dây trên nắp bồn (nguồn từ ổ mái TĐ-C/11), bộ thu ở hộp điều khiển bơm T1; không thêm ống vào K1 (hộp chật: ống Ø20 đặt giữa CB và ống xí sẽ sát cả hai).',
]
CONN2023 = [
    'dien-56 TĐT-T1 (tủ tổng 2023): GIỮ, đổi nguồn vào cáp 2×16 từ TCT (cáp vào cũ 2×10 + MCB 2P 50A theo tờ 55 không đủ 63A → bỏ/ làm dự phòng).',
    'dien-107 "TĐ tầng 2" + nhánh 25A 1P+N (2×6) từ TĐT: tháo – T2 nay thuộc người thuê, cấp từ TĐ-KT.',
    'dien-79…dien-121 (thiết bị T2 2023, đèn cầu thang trong cũ): bỏ khi phá dỡ T2 và lấp lỗ thang.',
    'dien-53 CB bình nước nóng WC1: dùng lại làm công tắc/ CB cho bình NL mới WC1 (NL-WC1).',
    'dien-57 hộp chờ nguồn cổng: giữ (nhà chủ).',
    'cap-14 máy bơm cấp lên bồn: giữ/ thay theo khái niệm; điều khiển bằng phao bồn mái mới (bộ phát/ thu không dây).',
    'dh-5…dh-8 dàn nóng nhà chủ trên mái cũ: phải dời; dh-25…dh-27 dây cấp điều hòa T1: giữ; dh-28 (PN3 T2 cũ): bỏ.',
]

calc['lech_khai_niem'] = DEVIATIONS
calc['dau_noi_hien_trang_2023'] = CONN2023

# ============================================================ assemble
for it in items:
    it.pop('_w', None)
    it.pop('_key', None)
OUTJ = {
    'system': 'dien', 'status': 'de_xuat', 'date': '2026-11-24',
    'basis': 'site/scene.json (mặc định) + hiện trạng 2023',
    'assumptions': ASSUMPTIONS,
    'calc': calc, 'standards': STANDARDS, 'open_questions': OPEN_Q, 'items': items}
json.dump(OUTJ, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nwrote', OUT, len(items), 'items')
