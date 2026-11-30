#!/usr/bin/env python3
"""dx_rv_dry_fix.py - reviewer FIXES for the dry proposals (mep/new_dien.json, mep/new_dh.json), 24/11/2026.

Idempotent: every change SETS explicit values by id (ids kept; new items appended only if missing).
Backups of the designers' versions: mep/backup/new_{dien,dh}.before-rv-dry.json (made before the first run).
After fixing, run tools/dx_rv_dry_check.py, tools/dx_dien_draw.py, tools/dx_dh_draw.py.
Writes the "review" object (built by dx_rv_dry_review.py) – this script only fixes geometry/calc text.
"""
import copy
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from dx_dien_geom import roof_top   # noqa: E402

PD, PH = os.path.join(MEP, 'new_dien.json'), os.path.join(MEP, 'new_dh.json')
D = json.load(open(PD, encoding='utf-8'))
H = json.load(open(PH, encoding='utf-8'))
DI = {i['id']: i for i in D['items']}
HI = {i['id']: i for i in H['items']}
LOG = {'dien': [], 'dh': []}
R = lambda v: round(v, 3)   # noqa: E731


def P(*pts):
    return [[R(a), R(b), R(c)] for a, b, c in pts]


def upd(sys_, iid, why, **kw):
    it = (DI if sys_ == 'dien' else HI)[iid]
    for k, v in kw.items():
        it[k] = v
    LOG[sys_].append('%s: %s' % (iid, why))


def add(sys_, it, why):
    tbl = DI if sys_ == 'dien' else HI
    src = D if sys_ == 'dien' else H
    if it['id'] in tbl:
        tbl[it['id']].update(it)
    else:
        src['items'].append(it)
        tbl[it['id']] = it
    LOG[sys_].append('%s (MỚI): %s' % (it['id'], why))


def plen(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# ====================================================================== 1. P-AC3 / roof holes / sảnh T3
# P-AC3 (gas) at (6,45; −4,25): khái niệm (6,20; −4,45) cách giằng GM1 0,035 m (dh-49 chạm GM1 – kiểm tra lại).
# Cáp điện điều hòa đi lỗ RIÊNG Ø50 "P-AC3e" ở (6,25; −4,12) (cách GM1 0,21 m, DAN-05 0,17 m).
GX, GY = 6.45, -4.25          # P-AC3 gas
EX, EY = 6.25, -4.12          # P-AC3e cable

# ---------------------------------------------------------------- dh: gas A + B (B rời khỏi hộp K1)
CORE = (5.84, -4.40)          # lõi gộp A + B Ø160 (thay LX-A Ø125)
AX, BX = 5.78, 5.90           # vị trí 2 bó ống trong lõi / hộp
upd('dh', 'dx-dh-24', 'gas A tới lõi gộp A+B (5,84; −4,40)',
    pts=P((4.03, -2.4, 6.75), (4.03, -4.4, 6.75), (AX, -4.4, 6.75), (AX, -4.4, 7.10)))
upd('dh', 'dx-dh-25', 'lõi sàn gộp gas A + B Ø160 (B không còn đi K1)',
    pts=P((CORE[0], CORE[1], 7.15)), d_mm=160,
    label='Lỗ khoan sàn mái cũ Ø160 + ống lồng uPVC Ø140 – gas A + B (gộp; KS kết cấu duyệt)',
    note='REVIEW 24/11: gộp gas B vào lõi của A vì hộp K1 tầng 3 đã kín (TH1 Ø90, CB, C-T1, C-B) – gas B '
         'trong K1 chạm TH1/C-B và 5 ống cấp trên mái quanh P1. Cách dầm M-D7/−3,7 0,52 m, M-DM1/B 0,52 m.')
upd('dh', 'dx-dh-26', 'hộp ống sảnh T3 nới cho 4 cặp ống (A + B)',
    pts=P((5.68, -4.58, 7.2), (5.98, -4.22, 11.18)),
    label='Hộp ống gas căn A + B 300×360 (sảnh T3, áp tường T3-W13)',
    note='REVIEW: nới 180×240 → 300×360 cho 4 cặp ống bọc bảo ôn; ổ cắm + tổ hợp báo cháy sảnh T3 dời ra y −4,75')
upd('dh', 'dx-dh-27', 'riser A dịch trong hộp gộp',
    pts=P((AX, -4.4, 7.15), (AX, -4.4, 11.18)),
    label='Ống đồng 2 cặp 6.35/9.52 + 6.35/9.52 bọc bảo ôn – căn A, trục đứng trong hộp sảnh T3')
upd('dh', 'dx-dh-28', 'P-AC4 nhận cả gas B', pts=P((CORE[0], CORE[1], 11.29)), d_mm=160,
    label='P-AC4 – lỗ xuyên mái (ống lồng chữ nhật 200×120 hoặc 2 × Ø110) + chụp chống thấm – gas A + B',
    note='REVIEW: P1 không còn gas B. Cách GM1 0,25 m, DAN-05 0,45 m (kiểm lại hiện trường)')
zA = lambda x: R(roof_top(x) + 0.14)   # noqa: E731
upd('dh', 'dx-dh-29', 'gas A trên mái tới sát mặt bên CN-A (+11,75), tránh ray giá y −4,80',
    pts=P((AX, -4.4, 11.18), (AX, -4.4, 11.44), (2.45, -4.4, zA(2.45)), (2.45, -4.70, zA(2.45)),
          (2.45, -4.70, 11.75), (2.50, -4.70, 11.75)))
# B
upd('dh', 'dx-dh-30', 'gas B ngủ: KHÔNG qua WC B/K1 – trần PN B sát tường T2-W12 → sang trần khách B',
    pts=P((2.15, -7.80, 6.15), (2.15, -7.80, 6.75), (3.78, -7.80, 6.75), (3.78, -5.28, 6.75), (4.07, -5.28, 6.75)),
    label='Ống đồng 6.35/9.52 bọc bảo ôn – B ngủ: trần PN B dọc tường T2-W12 (trên tủ áo) → xuyên T2-W12a sang khách B',
    note='REVIEW 24/11: bỏ tuyến WC B → hộp K1 (K1 tầng 3 kín ống nước, chạm TH1 Ø90)')
upd('dh', 'dx-dh-31', 'gas B khách lên trần',
    pts=P((4.07, -5.65, 6.15), (4.07, -5.65, 6.75), (4.07, -5.28, 6.75)),
    label='Ống đồng 6.35/9.52 bọc bảo ôn – B khách lên trần (máng ốp góc dầm M-DM1/B)')
upd('dh', 'dx-dh-32', 'gas B 2 cặp: trần khách B dọc dầm M-DM1/B → chui dưới dầm (+6,75 < đáy +6,85) qua T2-W05c → trần thả bếp A → lõi gộp',
    pts=P((4.07, -5.28, 6.75), (BX, -5.28, 6.75), (BX, -4.4, 6.75), (BX, -4.4, 7.10)),
    label='Ống đồng 2 cặp 6.35/9.52 + 6.35/9.52 bọc bảo ôn – B: trần khách B → dưới dầm M-DM1/B → trần thả bếp A (+6,50) → lõi gộp',
    note='đoạn 0,6 m trong trần thả bếp A (trên tủ lạnh A) – có nắp thăm; ống B không đi qua WC/ phòng ngủ của căn khác')
upd('dh', 'dx-dh-33', 'đổi công năng: lỗ xuyên tường T2-W05c cho gas B (lõi K1 bỏ)',
    type='lo_xuyen_tuong', kind='point', fl='T2', pts=P((BX, -5.03, 6.75)), d_mm=90,
    label='Lỗ xuyên tường T2-W05c (dưới dầm M-DM1/B) – ống lồng uPVC Ø90 – gas B',
    connects_to=['dx-dh-32'], uncertain=False,
    note='REVIEW: id cũ là lõi Ø90 trong hộp K1 – không dùng nữa')
upd('dh', 'dx-dh-34', 'riser B trong hộp sảnh T3 (thay riser trong K1)',
    pts=P((BX, -4.4, 7.15), (BX, -4.4, 11.18)), connects_to=['dx-dh-25', 'dx-dh-26'],
    label='Ống đồng 2 cặp 6.35/9.52 + 6.35/9.52 bọc bảo ôn – căn B, trục đứng trong hộp sảnh T3')
upd('dh', 'dx-dh-35', 'gas B trên mái từ P-AC4 → CN-B (song song gas A, y −4,28; x 2,20 ngoài đầu giá)',
    pts=P((BX, -4.4, 11.18), (BX, -4.28, 11.46), (2.20, -4.28, zA(2.20)), (2.20, -5.30, zA(2.20)),
          (2.20, -5.30, 11.75), (2.50, -5.30, 11.75)),
    connects_to=['dx-dh-34', 'dx-dh-28', 'dx-dh-17'],
    label='Ống đồng 2 cặp 6.35/9.52 + 6.35/9.52 bọc bảo ôn – B trên mái (giá đỡ + máng che UV) P-AC4 → CN-B')

# ---------------------------------------------------------------- dh: P-AC3 and roof lines G, VP, SV
upd('dh', 'dx-dh-49', 'máng sảnh tới P-AC3 mới (6,45; −4,25)',
    pts=P((8.05, -4.75, 10.15), (GX, -4.75, 10.15), (GX, GY, 10.15), (GX, GY, 11.21)))
upd('dh', 'dx-dh-50', 'P-AC3 dời khỏi giằng GM1', pts=P((GX, GY, 11.31)),
    label='P-AC3 – lỗ xuyên mái (ống lồng chữ nhật 250×120) + chụp chống thấm: gas G, VP, SV (5 cặp)',
    note='REVIEW: (6,20; −4,45) của khái niệm chỉ cách giằng GM1 0,035 m → (6,45; −4,25) cách GM1 0,30 m, '
         'DAN-05 0,30 m, DN-2a 0,32 m. Cáp điện điều hòa đi lỗ riêng P-AC3e Ø50 (6,25; −4,12) của hệ điện.')
upd('dh', 'dx-dh-51', 'gas VP trên mái +11,52 (vượt trên ống luồn cáp +11,40), nối mặt phải CN-VP',
    pts=P((GX, GY, 11.21), (GX, GY, 11.52), (GX, -4.50, 11.52), (5.42, -4.50, 11.52), (5.42, -4.70, 11.52),
          (5.42, -4.70, 11.75), (5.30, -4.70, 11.75)))
upd('dh', 'dx-dh-52', 'gas G trên mái vòng đầu giá x 6,55, nối mặt phải CN-G',
    pts=P((GX, GY, 11.21), (GX, GY, 11.52), (6.55, -4.40, 11.52), (6.55, -5.70, 11.52), (5.40, -5.70, 11.52),
          (5.40, -5.50, 11.52), (5.40, -5.50, 11.75), (5.30, -5.50, 11.75)))
upd('dh', 'dx-dh-53', 'gas SV trên mái, nối mặt phải CN-SV',
    pts=P((GX, GY, 11.21), (GX, GY, 11.52), (GX, -4.70, 11.52), (GX, -4.70, 11.75), (6.30, -4.70, 11.75)))
# D, E: nối tới mặt bên dàn (+11,75), tránh ray giá y −4,80 / −5,40
upd('dh', 'dx-dh-58', 'gas D nối sát mặt trái CN-D', pts=P((3.25, -4.62, 11.04), (3.25, -4.62, 11.30), (3.45, -4.70, 11.30),
                                                          (3.45, -4.70, 11.75), (3.50, -4.70, 11.75)))
upd('dh', 'dx-dh-63', 'gas E nối sát mặt trái CN-E (dưới CN-B ở +11,30)',
    pts=P((3.25, -5.68, 11.04), (3.25, -5.68, 11.30), (3.45, -5.50, 11.30), (3.45, -5.50, 11.75), (3.50, -5.50, 11.75)))

# ---------------------------------------------------------------- dh: VP gas riser out of the rack footprint
VPX, VPY = 8.39, -6.40
upd('dh', 'dx-dh-38', 'gas VP lên lõi mới (8,39; −6,40); hạ +6,68 khi cắt ống nước ngưng VP',
    pts=P((10.4, -7.0, 6.75), (8.55, -7.0, 6.75), (8.45, -7.0, 6.68), (VPX, -6.95, 6.68), (VPX, VPY, 6.68), (VPX, VPY, 7.10)))
upd('dh', 'dx-dh-39', 'lõi ALC dời ra khỏi chân tủ rack', pts=P((VPX, VPY, 7.15)),
    label='Lỗ tấm sàn ALC Ø110 (giữa DP1 x 8,10 và DP2 x 8,65; cách giằng GS1 0,8 m) – gas VP',
    note='REVIEW: lõi cũ (8,39; −8,05) + máng 8,30–8,48 × −8,20…−7,98 ĐÈ lên tủ rack 42U (7,80–8,40 × −8,15…−7,40)')
upd('dh', 'dx-dh-40', 'máng đứng gas VP áp tường T3-W18, cách mặt trước tủ rack 0,88 m',
    pts=P((8.28, -6.52, 7.2), (8.80, -6.28, 10.3)),
    label='Hộp ống gas VP đứng 520×240 áp tường T3-W18 (phòng server; ống đồng khô, bảo ôn kín, không mối nối trong phòng)')
upd('dh', 'dx-dh-41', 'riser VP tại lõi mới', pts=P((VPX, VPY, 7.15), (VPX, VPY, 10.3)))
upd('dh', 'dx-dh-42', 'gas VP trên cao phòng server → T3-W19 → máng hành lang',
    pts=P((VPX, VPY, 10.3), (8.45, -6.30, 10.3), (8.45, -5.10, 10.3), (8.45, -5.0, 10.3), (8.45, -4.75, 10.3), (8.45, -4.75, 10.15)))

# ---------------------------------------------------------------- dh: misc
upd('dh', 'dx-dh-124', 'tách 2 cặp ống T1 (dh-123/124) đang chạm nhau ở sân sau',
    pts=P((11.12, -8.19, 2.95), (11.12, -8.19, 3.1), (11.1, -8.05, 3.1), (10.85, -8.05, 3.1), (6.95, -8.05, 3.1),
          (6.88, -8.05, 2.92), (6.25, -8.05, 2.92), (6.18, -8.05, 3.1), (1.97, -8.05, 3.1), (1.87, -8.05, 3.1),
          (1.6, -8.05, 2.75), (0.52, -8.05, 2.75), (0.52, -7.55, 2.75), (0.45, -7.55, 2.3)))
upd('dh', 'dx-dh-123', 'tách khỏi dh-124',
    pts=P((10.8, -7.86, 2.95), (10.8, -7.93, 3.1), (6.95, -7.93, 3.1), (6.88, -7.93, 2.92), (6.25, -7.93, 2.92),
          (6.18, -7.93, 3.1), (1.97, -7.93, 3.1), (1.87, -7.93, 3.1), (1.6, -7.93, 2.75), (0.72, -7.93, 2.75),
          (0.72, -6.6, 2.75), (0.45, -6.6, 2.3)))

# condensate: snap to the siphons of new_thoat (dx-thoat-80…85 "xi phông có cổ nhận nước ngưng")
SIPH = {'dx-dh-66': (2.07, -3.95, 4.05), 'dx-dh-70': (0.45, -8.40, 4.05), 'dx-dh-74': (7.05, -7.75, 4.05),
        'dx-dh-78': (1.88, -4.75, 7.65), 'dx-dh-82': (6.43, -7.75, 7.65), 'dx-dh-86': (10.60, -9.53, 7.65)}
SIPP = {'dx-dh-67': 'dx-dh-66', 'dx-dh-71': 'dx-dh-70', 'dx-dh-75': 'dx-dh-74', 'dx-dh-79': 'dx-dh-78', 'dx-dh-83': 'dx-dh-82',
        'dx-dh-87': 'dx-dh-86'}
THN = {'dx-dh-67': 'dx-thoat-190', 'dx-dh-71': 'dx-thoat-192', 'dx-dh-75': 'dx-thoat-194', 'dx-dh-79': 'dx-thoat-196',
       'dx-dh-83': 'dx-thoat-198', 'dx-dh-87': 'dx-thoat-200', 'dx-dh-89': 'dx-thoat-202'}
for sid, tid in THN.items():
    ct = [c for c in (HI[sid].get('connects_to') or []) if not c.startswith('dx-thoat-')] + [tid]
    HI[sid]['connects_to'] = ct
for pid, (x, y, z) in SIPH.items():
    pts = HI[pid]['pts']
    new = [list(p) for p in pts[:-1]]
    new[-1][2] = max(new[-1][2], z + 0.05)
    new.append([x, y, z])
    upd('dh', pid, 'đầu ống nước ngưng nối đúng xi phông của new_thoat (%.2f; %.2f; %.2f)' % (x, y, z), pts=P(*new))
for sid, pid in SIPP.items():
    x, y, z = SIPH[pid]
    upd('dh', sid, 'trùng xi phông new_thoat', pts=P((x, y, z)))

# ====================================================================== 2. dien
# ---------------------------------------------------------------- 2a. feeders D, E from TĐ-KT; AC cables A/B/VP/G via P-AC3e
upd('dien', 'dx-dien-34', 'nối từ TĐ-KT (trước đây hở 1,3 m); +10,55 vượt trên máng gas sảnh (+10,15) và cáp P-AC3e (+10,40)',
    pts=P((6.86, -6.0, 9.25), (6.92, -6.0, 10.55), (6.92, -5.15, 10.55), (6.92, -4.6, 10.55), (6.75, -3.75, 10.55),
          (6.75, -3.6, 10.55), (6.75, -3.6, 8.95)))
upd('dien', 'dx-dien-35', 'nối từ TĐ-KT (trước đây hở 1,65 m); đi y −4,75 để tránh hộp gas A+B sảnh',
    pts=P((6.86, -6.0, 9.25), (6.96, -6.0, 10.50), (6.96, -5.15, 10.50), (6.96, -4.75, 10.50), (5.75, -4.75, 10.50),
          (5.75, -5.15, 10.50), (5.35, -5.15, 10.50), (5.35, -5.15, 8.95)))
upd('dien', 'dx-dien-33', 'cáp điều hòa A/B/VP: +10,40 vượt máng gas, lên lỗ cáp riêng P-AC3e (6,25; −4,12)',
    pts=P((7.76, -5.45, 10.0), (7.76, -5.45, 10.40), (7.76, -4.12, 10.40), (EX, EY, 10.40), (EX, EY, 11.45)),
    label='Cáp điều hòa A, B, VP (3 × 2×4+E4) từ tủ căn → ngược K-DIEN → sảnh T3 (+10,40) → lỗ cáp P-AC3e',
    connects_to=['dx-dien-27', 'dx-dien-44'])
upd('dien', 'dx-dien-41', 'cáp điều hòa G: hạ +9,95 cắt dưới máng gas, theo máng điện → P-AC3e',
    pts=P((10.7, -5.12, 9.1), (10.78, -5.12, 9.95), (10.78, -4.40, 9.95), (10.78, -4.40, 10.40), (10.78, -4.25, 10.40),
          (8.10, -4.25, 10.40), (7.76, -4.12, 10.40), (EX, EY, 10.40), (EX, EY, 11.45)),
    connects_to=['dx-dien-170', 'dx-dien-15', 'dx-dien-44'])
upd('dien', 'dx-dien-36', 'cáp căn G cắt dưới máng gas hành lang ở +9,95 (cũ +10,08 sát đáy máng +10,11)',
    pts=P((10.7, -4.25, 10.4), (10.7, -4.40, 10.4), (10.7, -4.40, 9.95), (10.7, -5.12, 9.95), (10.7, -5.12, 9.1)))
upd('dien', 'dx-dien-37', 'thêm TĐ-C/9 (dàn nóng server) vào tuyến lên máng',
    circuit='TĐ-C/2, 3, 5, 6, 9, 10, 11')
upd('dien', 'dx-dien-44', 'lỗ cáp điện riêng cạnh P-AC3 (P-AC3 gas dời (6,45; −4,25))',
    pts=P((EX, EY, 10.98), (EX, EY, 11.48)), d_mm=90,
    label='Xuyên mái P-AC3e Ø90 (MỚI, cạnh P-AC3 gas) – ống luồn cáp điều hòa A, B, VP, G, SV + bơm + ổ mái + DC pin (dự phòng)',
    note='REVIEW: P-AC3 khái niệm (6,20; −4,45) cách giằng GM1 0,035 m; dien đặt (6,40; −4,30) nhưng new_dh giữ (6,20; −4,45) '
         '→ thống nhất: gas P-AC3 (6,45; −4,25), cáp P-AC3e (6,25; −4,12) (GM1 0,21 m, DAN-05 0,17 m). Chụp chung 1 tấm diềm.')
# ---------------------------------------------------------------- 2b. D, E AC cables through P-AC1/P-AC2 (offset 0,13 m from gas)
upd('dien', 'dx-dien-39', 'cáp ĐH D lệch 0,13 m khỏi ống gas (cùng lỗ P-AC1), +10,45 vượt ống gas D (+10,30)',
    pts=P((6.75, -3.6, 8.95), (6.75, -3.6, 10.45), (3.12, -3.6, 10.45), (3.12, -4.62, 10.45), (3.12, -4.62, 11.25)))
upd('dien', 'dx-dien-40', 'P-AC2 theo new_dh (3,25; −5,68) – (3,25; −5,38) cũ nằm dưới dàn CN-B',
    pts=P((5.35, -5.12, 8.95), (5.35, -5.15, 10.50), (3.12, -5.15, 10.50), (3.12, -5.68, 10.50), (3.12, -5.68, 11.25)))
upd('dien', 'dx-dien-42', 'ống luồn cáp lệch 0,13 m trong lỗ P-AC1', pts=P((3.12, -4.62, 10.74), (3.12, -4.62, 11.25)),
    label='Xuyên mái P-AC1 (chung chụp với ống gas D) – ống luồn cáp điều hòa D')
upd('dien', 'dx-dien-43', 'P-AC2 dời theo new_dh', pts=P((3.12, -5.68, 10.74), (3.12, -5.68, 11.25)),
    label='Xuyên mái P-AC2 (3,25; −5,68) (chung chụp với ống gas E) – ống luồn cáp điều hòa E',
    note='REVIEW: (3,25; −5,38) cũ nằm ngay dưới dàn CN-B → theo new_dh (3,25; −5,68)')
upd('dien', 'dx-dien-53', 'cáp D dưới dàn CN-A tới cầu dao CN-D', pts=P((3.12, -4.62, 11.25), (3.12, -5.05, 11.38), (4.40, -5.05, 11.38),
                                                                      (4.40, -4.88, 11.38), (4.40, -4.88, 11.80), (4.40, -4.80, 11.85)))
upd('dien', 'dx-dien-54', 'cáp E dưới dàn CN-B tới cầu dao CN-E', pts=P((3.12, -5.68, 11.25), (3.12, -5.15, 11.38), (4.40, -5.15, 11.38),
                                                                      (4.40, -5.32, 11.38), (4.40, -5.32, 11.80), (4.40, -5.40, 11.85)))
# ---------------------------------------------------------------- 2c. roof conduit + isolators (dien positions; dh copies them)
upd('dien', 'dx-dien-52', 'ống luồn mái từ P-AC3e: +11,40 (dưới ống gas +11,52), xuống khe giữa 2 hàng dàn y −5,10',
    pts=P((EX, EY, 11.45), (EX, -4.30, 11.40), (6.10, -4.58, 11.40), (5.37, -4.58, 11.40), (5.37, -5.10, 11.40), (2.45, -5.10, 11.40)),
    connects_to=['dx-dien-44'])
ISO = {'dx-dien-45': ('A', 3.40, -4.80, '2P 20A', 'DB-A/8'), 'dx-dien-46': ('D', 4.40, -4.80, '2P 25A', 'DB-D/8'),
       'dx-dien-47': ('VP', 5.36, -4.80, '2P 25A', 'DB-VP/8'), 'dx-dien-48': ('B', 3.40, -5.40, '2P 20A', 'DB-B/8'),
       'dx-dien-49': ('E', 4.40, -5.40, '2P 20A', 'DB-E/8'), 'dx-dien-50': ('G', 5.36, -5.40, '2P 25A', 'DB-G/8'),
       'dx-dien-51': ('SV', 6.36, -4.80, '2P 16A', 'TĐ-C/9')}
for iid, (u, x, y, cb, c) in ISO.items():
    upd('dien', iid, 'cầu dao cách ly %s %s (dàn ≥ 6,8 kW: 25A)' % (u, cb), pts=P((x, y, 11.85)),
        label='Cầu dao cách ly %s IP65 cạnh dàn nóng CN-%s (gắn thanh giá, phía phải dàn)' % (cb, u))
STUB = {'A': ('dx-dien-45', 3.40, -4.80), 'VP': ('dx-dien-47', 5.36, -4.80), 'B': ('dx-dien-48', 3.40, -5.40),
        'G': ('dx-dien-50', 5.36, -5.40)}
nid = 357
STUB_IDS = {}
for u, (iso, x, y) in STUB.items():
    sy = y - 0.08 if y > -5.1 else y + 0.08
    pts = P((x, -5.10, 11.40), (x, sy, 11.40), (x, sy, 11.80), (x, y, 11.85))
    if u == 'VP':
        pts = P((5.37, -4.88, 11.40), (5.37, -4.88, 11.80), (x, y, 11.85))
    iid = 'dx-dien-%d' % nid
    STUB_IDS[u] = iid
    add('dien', {'id': iid, 'kind': 'pipe', 'type': 'tuyen_day', 'fl': 'MAI', 'flat': 'Khu chung', 'pts': pts, 'd_mm': 25,
                 'label': 'Nhánh ống chống UV Ø25 từ ống luồn mái tới cầu dao CN-%s' % u, 'connects_to': ['dx-dien-52', iso],
                 'circuit': {'A': 'DB-A/8', 'VP': 'DB-VP/8', 'B': 'DB-B/8', 'G': 'DB-G/8'}[u], 'note': 'REVIEW: nối kín tới cầu dao',
                 'uncertain': False}, 'nhánh cáp tới cầu dao CN-%s (trước đây ống luồn mái không chạm cầu dao)' % u)
    nid += 1
iid = 'dx-dien-%d' % nid
STUB_IDS['SV'] = iid
add('dien', {'id': iid, 'kind': 'pipe', 'type': 'tuyen_day', 'fl': 'MAI', 'flat': 'Khu chung',
             'pts': P((EX, -4.30, 11.40), (6.36, -4.50, 11.40), (6.36, -4.88, 11.40), (6.36, -4.88, 11.80), (6.36, -4.80, 11.85)),
             'd_mm': 20, 'label': 'Nhánh ống chống UV Ø20 tới cầu dao CN-SV', 'connects_to': ['dx-dien-52', 'dx-dien-51'],
             'circuit': 'TĐ-C/9', 'note': 'REVIEW', 'uncertain': False}, 'nhánh cáp tới cầu dao CN-SV')
nid += 1
# pump / float aligned with new_cap (dx-cap-9 bơm tăng áp (2,05; −6,30; +11,20), dx-cap-3 phao (1,15; −7,35))
upd('dien', 'dx-dien-55', 'cáp bơm tăng áp tới đúng vị trí bơm new_cap dx-cap-9',
    pts=P((2.45, -5.10, 11.40), (2.45, -5.85, 11.30), (2.05, -6.10, 11.25), (2.05, -6.30, 11.25)))
upd('dien', 'dx-dien-56', 'trùng bơm new_cap dx-cap-9 (cũ lệch 0,52 m)', pts=P((2.05, -6.30, 11.25)),
    connects_to=['dx-dien-55', 'dx-cap-9'])
upd('dien', 'dx-dien-58', 'trùng phao new_cap dx-cap-3', pts=P((1.15, -7.35, 13.22)))
upd('dien', 'dx-dien-59', 'nguồn bộ phát phao rẽ từ bơm mới',
    pts=P((2.05, -6.30, 11.25), (2.05, -6.30, 11.85), (1.34, -6.94, 11.85), (1.34, -7.01, 11.85), (1.34, -7.01, 13.26),
          (1.15, -7.35, 13.26), (1.15, -7.35, 13.22)))
upd('dien', 'dx-dien-60', 'ống chờ DC pin: tránh chùm gas quanh P-AC3, vào P-AC3e rồi tới chỗ inverter (trước đây hở 3,15 m)',
    pts=P((10.4, -7.2, 11.25), (7.0, -3.95, 11.47), (EX + 0.07, -3.95, 11.47), (EX + 0.07, EY, 11.47), (EX + 0.07, EY, 10.75),
          (7.20, -4.05, 10.75), (7.20, -5.30, 10.75), (8.70, -5.30, 10.75), (8.78, -5.95, 10.75), (8.78, -5.95, 8.72)),
    connects_to=['dx-dien-44', 'dx-dien-142'])
upd('dien', 'dx-dien-142', 'dời theo hộp ống gas VP mới (T3-W18 y −6,52…−6,28)', pts=P((8.78, -5.95, 8.70)))
upd('dien', 'dx-dien-143', 'dời theo hộp ống gas VP mới', pts=P((8.78, -5.55, 8.70)))
upd('dien', 'dx-dien-38', 'cáp nguồn dàn lạnh server: y −5,60 tránh trục K-DIEN và gas VP; CHỈ dùng nếu hãng cấp nguồn ở dàn lạnh',
    pts=P((6.85, -6.95, 9.05), (6.90, -6.95, 10.20), (6.90, -5.60, 10.20), (8.75, -5.60, 10.20), (8.75, -5.60, 9.55), (8.75, -5.10, 9.55)),
    label='DỰ PHÒNG: cáp nguồn dàn lạnh server 2×2,5+E (chỉ khi hãng cấp nguồn ở dàn lạnh; mặc định nguồn ở dàn nóng qua TĐ-C/9 → P-AC3e)',
    uncertain=True)
# ---------------------------------------------------------------- 2d. small geometry fixes
upd('dien', 'dx-dien-296', 'bình NL D dời +0,07 (new_cap dx-cap-111, x 0,40–0,86) → đầu nối dời theo', pts=P((0.97, -4.93, 9.40)))
upd('dien', 'dx-dien-222', 'trần thả WC B = +6,50 (new_thoat dx-thoat-214; ống cấp ở +6,55/+6,60)', pts=P((1.20, -8.45, 6.48)),
    label='Đèn LED âm trần IP44 12 W – WC B (trần thả +6,50)')
upd('dien', 'dx-dien-32', 'trục mạch chung T2 hạ +6,70 ở hành lang (cắt dưới ống thoát hành lang T3 dx-thoat-186 +6,75…6,78)',
    pts=P((7.76, -5.45, 6.78), (7.7, -4.9, 6.78), (7.4, -4.6, 6.78), (7.9, -4.3, 6.70), (15.55, -4.3, 6.70), (15.55, -9.3, 6.70)))
upd('dien', 'dx-dien-157', 'hạ +6,70 để không cắt ống thoát hành lang T3 dx-thoat-186 (+6,82)',
    pts=P((16.0, -4.2, 6.70), (16.0, -6.97, 6.70), (15.95, -6.97, 6.70), (15.95, -6.97, -0.4)))
upd('dien', 'dx-dien-355', 'ống gió WC G nâng +10,15 trên ống cấp WC E (+10,00)',
    pts=P((8.2, -8.6, 9.9), (8.2, -8.6, 10.15), (6.05, -8.85, 10.15), (5.97, -8.85, 10.15)))
upd('dien', 'dx-dien-354', 'ống gió E nhận nhánh G ở +10,15', pts=P((5.95, -8.85, 9.85), (5.95, -8.85, 11.55)))
upd('dien', 'dx-dien-136', 'ổ cắm sảnh T3 nằm trong hộp gas (dh-26) → y −4,75', pts=P((5.70, -4.75, 7.55)))
upd('dien', 'dx-dien-113', 'tổ hợp báo cháy sảnh T3 cạnh hộp gas → y −4,75', pts=P((5.70, -4.75, 8.60)))
upd('dien', 'dx-dien-262', 'hộp nối cassette VP-ML-1 ra mép dàn (trước nằm trong thân dàn)', pts=P((10.36, -7.50, 6.75)))
upd('dien', 'dx-dien-263', 'hộp nối cassette VP-ML-2 ra mép dàn', pts=P((13.96, -7.50, 6.75)))
# WC1 heater aligned with new_cap dx-cap-158 (tường trục 1*, trên khu sen)
upd('dien', 'dx-dien-62', 'theo vị trí bình WC1 của new_cap dx-cap-158 (cũ ở tường y −8,2 lệch 1,7 m)', pts=P((0.17, -8.82, 2.40)),
    label='Đầu nối cố định IPX4 bình nóng lạnh MỚI WC1 (+2,40 > 2,25 ngoài vùng 1–2; cạnh bình trên tường trục 1* theo new_cap)',
    connects_to=['dien-53', 'dx-cap-158'])
upd('dien', 'dx-dien-63', 'tuyến dây bình WC1 mới, +2,86 dưới ống góp thoát T2 (đáy ≈ +2,95)',
    pts=P((2.87, -9.27, 1.2), (2.87, -9.27, 2.86), (2.70, -8.82, 2.86), (0.17, -8.82, 2.86), (0.17, -8.82, 2.40)))
# charger posts: trench → each post (dangling before)
upd('dien', 'dx-dien-10', 'rãnh cáp sạc tới trụ đầu tiên', connects_to=['dx-dien-1', 'dx-dien-11', 'dx-dien-364', 'dx-dien-365'], pts=P((20.05, -5.2, 0.45), (20.05, -5.2, -1.0), (19.6, -4.55, -1.0),
                                                                  (19.6, -1.1, -1.0), (16.6, -1.1, -1.0), (16.6, -1.05, 0.35)))
for x in (17.6, 18.6):
    iid = 'dx-dien-%d' % nid
    add('dien', {'id': iid, 'kind': 'pipe', 'type': 'tuyen_day', 'fl': 'SITE', 'flat': 'Khu chung',
                 'pts': P((x, -1.1, -1.0), (x, -1.05, 0.35)), 'd_mm': 25,
                 'label': 'Ống HDPE Ø25 rẽ lên trụ ổ sạc x %.1f (hộp nối IP55 chân trụ)' % x,
                 'connects_to': ['dx-dien-10', 'dx-dien-12' if x == 17.6 else 'dx-dien-13'],
                 'circuit': 'TCT/3 – sạc xe', 'note': 'REVIEW', 'uncertain': True}, 'nối trụ sạc x %.1f' % x)
    nid += 1

# ---------------------------------------------------------------- 2e. smoke detectors ≥ 1,0 m from AC units (blow-off)
SMK = {'dx-dien-95': (2.10, -6.00, 7.08), 'dx-dien-96': (9.40, -6.00, 6.58), 'dx-dien-97': (13.50, -9.00, 6.58),
       'dx-dien-99': (2.20, -1.95, 10.95), 'dx-dien-102': (2.20, -5.95, 10.95), 'dx-dien-103': (1.80, -8.85, 10.92)}
for iid, xyz in SMK.items():
    upd('dien', iid, 'dời ≥ 1,0 m khỏi dàn lạnh (luồng gió làm chậm báo khói)', pts=P(xyz))

# ---------------------------------------------------------------- 2f. AC terminal points follow dh indoor units
ACMAP = {'dx-dien-201': 'dx-dh-2', 'dx-dien-202': 'dx-dh-1', 'dx-dien-232': 'dx-dh-4', 'dx-dien-233': 'dx-dh-3',
         'dx-dien-275': 'dx-dh-8', 'dx-dien-290': 'dx-dh-7', 'dx-dien-307': 'dx-dh-10', 'dx-dien-320': 'dx-dh-9',
         'dx-dien-336': 'dx-dh-11', 'dx-dien-347': 'dx-dh-12', 'dx-dien-141': 'dx-dh-13'}
WALLSIDE = {}
for did, hid in ACMAP.items():
    (x0, y0, z0), (x1, y1, z1) = HI[hid]['pts']
    p = DI[did]['pts'][0]
    if (x1 - x0) < (y1 - y0):       # unit along y on a wall at x
        x = x0 if abs(p[0] - x0) < abs(p[0] - x1) else x1
        y = min(max(p[1], y0 + 0.05), y1 - 0.05)
    else:
        y = y0 if abs(p[1] - y0) < abs(p[1] - y1) else y1
        x = min(max(p[0], x0 + 0.05), x1 - 0.05)
    z = z0 + 0.05
    if math.hypot(x - p[0], y - p[1]) > 0.03 or abs(z - p[2]) > 0.05:
        upd('dien', did, 'theo vị trí dàn lạnh %s của new_dh (cũ lệch %.2f m)' % (hid, math.hypot(x - p[0], y - p[1])),
            pts=P((x, y, z)))
DI['dx-dien-307']['label'] = 'Đầu chờ cáp liên kết dàn lạnh khách E 12k (DỜI ra đầu hồi T3-W15 theo new_dh)'
DI['dx-dien-320']['label'] = 'Đầu chờ cáp liên kết dàn lạnh PN E 9k (tường T3-W23, x 1,55–2,35 theo new_dh)'
DI['dx-dien-275']['label'] = 'Đầu chờ cáp liên kết dàn lạnh khách D 18k (từ CN-D)'

# ---------------------------------------------------------------- 2g. board sizes
for iid in ('dx-dien-160', 'dx-dien-162', 'dx-dien-166', 'dx-dien-168', 'dx-dien-170'):
    DI[iid]['label'] = DI[iid]['label'].replace('12 module', '24 module 2 hàng')
DI['dx-dien-164']['label'] = DI['dx-dien-164']['label'].replace('8 module', '24 module 2 hàng')
DI['dx-dien-25']['label'] = 'TĐ-C – Tủ điện dùng chung 36 module 3 hàng (cạnh TĐ-KT)'
LOG['dien'].append('dx-dien-160/162/164/166/168/170, dx-dien-25: số module tủ không đủ (12/8/18) → 24/24/36 (đếm thiết bị: '
                   'MCB 2P chính + 5 RCBO 1P+N (2 module) + 2 MCB 2P + MCB 1P + dự phòng ≈ 19–22 module)')

# ---------------------------------------------------------------- 2h. calc text
c = D['calc']
bm = c['bang_mach_tu_can']
LEN8 = {}
for db, (path_ids, roof_ids) in {'DB-A': (['dx-dien-31', 'dx-dien-33'], ['dx-dien-52', STUB_IDS['A']]),
                                 'DB-B': (['dx-dien-29', 'dx-dien-33'], ['dx-dien-52', STUB_IDS['B']]),
                                 'DB-VP': (['dx-dien-30', 'dx-dien-33'], ['dx-dien-52', STUB_IDS['VP']]),
                                 'DB-D': (['dx-dien-39'], ['dx-dien-53']), 'DB-E': (['dx-dien-40'], ['dx-dien-54']),
                                 'DB-G': (['dx-dien-41'], ['dx-dien-52', STUB_IDS['G']])}.items():
    L = sum(plen(DI[i]['pts']) for i in path_ids + roof_ids) + (3.25 if db in ('DB-A', 'DB-B', 'DB-VP') else 0)
    LEN8[db] = round(L * 1.1 + 1.5, 1)       # +10 % + đầu nối
for db, v in bm.items():
    for m in v['mạch']:
        if m['mạch'].startswith(db + '/8'):
            big = db in ('DB-VP', 'DB-D', 'DB-G')
            In = 25 if big else 20
            Ib = m.get('Ib_A', 10)
            L = LEN8[db]
            dU = round(2 * L * Ib * 0.0225 / 4 / 230 * 100, 2)
            old_m, old_t = m.get('ΔU_mạch_%', 0), m.get('ΔU_tổng_%', 0)
            m.update({'thiết bị': 'MCB 2P %dA' % In, 'In_A': In, 'L_m': L, 'ΔU_mạch_%': dU,
                      'ΔU_tổng_%': round(old_t - old_m + dU, 2), 'Ib≤In≤Iz': 'đạt' if Ib <= In <= 30.1 else 'KHÔNG',
                      'cáp': 'Cu/PVC 2×4.0+E4.0 trong ống Ø25 (tới cầu dao cách ly IP65 cạnh dàn)',
                      'ghi_chú_review': 'dàn multi ≥ 6,8 kW: MCB 25A theo khuyến cáo hãng (Imax ≈ 14–17 A); thống nhất với new_dh' if big else
                      'thống nhất với new_dh (cáp 2×4+E4, không dùng 3×2,5)'})
for m in c['bang_mach_TĐ-C']:
    if m['mạch'].startswith('TĐ-C/9'):
        m['thiết bị'] = 'MCB 1P+N 16A'
        m['cáp'] = 'Cu/PVC 2×2.5+E (TĐ-C → máng hành lang → P-AC3e → cầu dao CN-SV trên mái)'
        m['ghi_chú_review'] = 'nguồn ở dàn nóng (như multi); dx-dien-38 chỉ dự phòng nếu hãng cấp nguồn ở dàn lạnh'
ct = c['cap_tong']['TCT → TĐ-KT (cho thuê)']
ct['thiết bị'] = 'MCCB 3P 80A (Icu ≥ 10 kA) + rơ le dòng rò ELR 1 A trễ 0,3–0,5 s (hoặc RCCB 4P 100A 1 A loại S) tại TCT'
ct['ghi_chú_review'] = ('TT: MCCB 80A không tự cắt khi chạm vỏ (Id ≈ 230/(R_A+R_B) < 80 A) → cáp TCT → TĐ-KT (30 m, có đoạn ống thép '
                        'R-NGOAI) phải có RCD; 1 A trễ để chọn lọc với RCBO 300 mA S ở TĐ-KT; R_A × IΔn = 4 V ≤ 50 V')
c['tiep_dia']['kiểm tra'] += ' | REVIEW: thêm ELR/RCCB 1 A trễ cho nhánh cho thuê tại TCT; SPD nối kiểu 3+1 (CT2) do sơ đồ TT.'
c['su_co_exit']['đối_chiếu_review'] = ('đã đối chiếu 03_thuyet_minh_PCCC mục 10: 18 đèn sự cố + 8 EXIT – đủ (T2 4+3, T3 4+3, thang/sân 8+2, '
                                        'T1 2); mục 8: 15 đầu báo khói + 5 đầu báo nhiệt + 2 tổ hợp cho T2/T3 – đủ; T1 (6 khói + 1 nhiệt '
                                        '+ 1 tổ hợp) thuộc nhà chủ, phải cùng hãng để liên động không dây')
c['lech_khai_niem'].append('REVIEW 24/11: P-AC3 thống nhất với new_dh: gas (6,45; −4,25), cáp P-AC3e (6,25; −4,12); P-AC2 (3,25; −5,68); '
                           'cầu dao cách ly theo vị trí new_dien, new_dh chép lại; MCB dàn ≥ 6,8 kW = 25A.')
# open questions touched
oq = D['open_questions']
for i, q in enumerate(oq):
    if q.startswith('Q-Đ7'):
        oq[i] = ('Q-Đ7 (chủ nhà + bên điều hòa): Chốt điều hòa multi → nguồn ở dàn nóng (cầu dao cách ly cạnh dàn) như đề xuất? '
                 'Dàn lạnh D-ML-ngu, E-ML-ngu, E-ML-khach, G-ML-ngu đã dời theo new_dh. Lỗ mái: P-AC3 gas (6,45; −4,25) + P-AC3e cáp '
                 '(6,25; −4,12) thay (6,20; −4,45) sát giằng GM1; P-AC2 (3,25; −5,68). Gas B đi lõi gộp sảnh + P-AC4 (không qua K1).')
    if q.startswith('Q-Đ12'):
        oq[i] = ('Q-Đ12 (chủ nhà): Bình nóng lạnh mới WC1 treo tường trục 1* trên khu sen (theo new_cap dx-cap-158), đầu nối +2,55, '
                 'dùng lại CB dien-53 ngoài cửa – đồng ý? (bản dien trước đặt ở tường y −8,2 – nay bỏ)')
D['open_questions'] = oq

# ====================================================================== 3. dh copies of the power cables / isolators / CBs
DBPOS = {'A': (7.50, -0.20, 5.10), 'B': (7.97, -6.25, 5.10), 'VP': (8.18, -6.60, 5.10), 'D': (6.75, -3.60, 8.70),
         'E': (5.35, -5.11, 8.70), 'G': (10.70, -5.11, 8.85), 'SV': (6.85, -7.20, 8.75)}


def rev(pts):
    return [list(p) for p in reversed(pts)]


def cat(*ps):
    out = []
    for p in ps:
        for q in p:
            if not out or math.dist(out[-1], q) > 1e-6:
                out.append(list(q))
    return out


KUP = [[7.76, -5.45, 10.0]]
paths = {
    'A': (cat(rev(DI['dx-dien-31']['pts']), KUP, DI['dx-dien-33']['pts']), cat(DI['dx-dien-52']['pts'][:-1], [[3.40, -5.10, 11.40]], DI[STUB_IDS['A']]['pts'])),
    'B': (cat(rev(DI['dx-dien-29']['pts']), KUP, DI['dx-dien-33']['pts']), cat(DI['dx-dien-52']['pts'][:-1], [[3.40, -5.10, 11.40]], DI[STUB_IDS['B']]['pts'])),
    'VP': (cat(rev(DI['dx-dien-30']['pts']), KUP, DI['dx-dien-33']['pts']), cat(DI['dx-dien-52']['pts'][:3], DI[STUB_IDS['VP']]['pts'])),
    'D': (DI['dx-dien-39']['pts'], DI['dx-dien-53']['pts']),
    'E': (DI['dx-dien-40']['pts'], DI['dx-dien-54']['pts']),
    'G': (DI['dx-dien-41']['pts'], cat(DI['dx-dien-52']['pts'][:-1], [[5.36, -5.10, 11.40]], DI[STUB_IDS['G']]['pts'])),
    'SV': (cat(DI['dx-dien-37']['pts'], [[7.76, -4.12, 10.40], [EX, EY, 10.40], [EX, EY, 11.45]]), cat(DI['dx-dien-52']['pts'][:2], DI[STUB_IDS['SV']]['pts'])),
}
CAB = {'A': ('dx-dh-90', 'dx-dh-97', 'dx-dh-104', 'dx-dh-111', 'dx-dien-45', '2P 20A'),
       'B': ('dx-dh-91', 'dx-dh-98', 'dx-dh-107', 'dx-dh-112', 'dx-dien-48', '2P 20A'),
       'VP': ('dx-dh-92', 'dx-dh-101', 'dx-dh-106', 'dx-dh-113', 'dx-dien-47', '2P 25A'),
       'D': ('dx-dh-93', 'dx-dh-99', 'dx-dh-105', 'dx-dh-114', 'dx-dien-46', '2P 25A'),
       'E': ('dx-dh-94', 'dx-dh-100', 'dx-dh-108', 'dx-dh-115', 'dx-dien-49', '2P 20A'),
       'G': ('dx-dh-95', 'dx-dh-102', 'dx-dh-109', 'dx-dh-116', 'dx-dien-50', '2P 25A'),
       'SV': ('dx-dh-96', 'dx-dh-103', 'dx-dh-110', 'dx-dh-117', 'dx-dien-51', '1P+N 16A')}
DUP = {'A': ['dx-dien-31', 'dx-dien-27', 'dx-dien-33', 'dx-dien-52', STUB_IDS['A']],
       'B': ['dx-dien-29', 'dx-dien-27', 'dx-dien-33', 'dx-dien-52', STUB_IDS['B']],
       'VP': ['dx-dien-30', 'dx-dien-27', 'dx-dien-33', 'dx-dien-52', STUB_IDS['VP']],
       'D': ['dx-dien-39', 'dx-dien-42', 'dx-dien-53'], 'E': ['dx-dien-40', 'dx-dien-43', 'dx-dien-54'],
       'G': ['dx-dien-41', 'dx-dien-44', 'dx-dien-52', STUB_IDS['G']],
       'SV': ['dx-dien-37', 'dx-dien-15', 'dx-dien-44', 'dx-dien-52', STUB_IDS['SV']]}
cdn = []
for u, (cin, croof, iso, cb, diso, rating) in CAB.items():
    pin, proof = paths[u]
    cable = 'Cu/PVC 2×2,5+E2,5' if u == 'SV' else 'Cu/PVC 2×4+E4'
    dbn = 'TĐ-C' if u == 'SV' else 'DB-' + u
    upd('dh', cin, 'cáp nguồn dàn nóng CN-%s: CHÉP tuyến của new_dien (trước: xuất phát từ vị trí tủ khái niệm, khác tuyến new_dien)' % u,
        pts=P(*[tuple(p) for p in pin]), d_mm=25 if u != 'SV' else 20,
        label='Cáp nguồn CN-%s %s – MCB %s tại %s (BẢN CHÉP tuyến new_dien – không thi công 2 lần)' % (u, cable, rating, dbn),
        connects_to=['concept:' + dbn, croof], dup_of=DUP[u],
        note='REVIEW 24/11: tuyến cáp điện thuộc new_dien; mục này chỉ để hiển thị cùng hệ điều hòa')
    upd('dh', croof, 'đoạn mái cáp CN-%s chép new_dien, tới cầu dao cách ly' % u, pts=P(*[tuple(p) for p in proof]),
        d_mm=25 if u != 'SV' else 20, connects_to=[cin, iso], dup_of=DUP[u][-2:],
        label='Cáp nguồn CN-%s trên mái (ống chống UV, BẢN CHÉP new_dien) → cầu dao cách ly' % u)
    ip = DI[diso]['pts'][0]
    upd('dh', iso, 'cầu dao cách ly trùng vị trí new_dien %s' % diso, pts=P(tuple(ip)),
        label='Cầu dao cách ly %s IP65 cạnh CN-%s (= %s)' % (rating if u != 'SV' else '2P 16A', u, diso))
    upd('dh', cb, 'CB tại vị trí tủ new_dien (trước: vị trí tủ khái niệm)', pts=P(DBPOS[u]),
        label='MCB %s – CN-%s (dàn nóng điều hòa) trong %s' % (rating, u, dbn))
    Lm = LEN8.get('DB-' + u, round(plen(pin) + plen(proof), 1))
    Imax = {'A': 10.9, 'B': 10.9, 'E': 10.9, 'D': 14.3, 'G': 14.3, 'VP': 16.8, 'SV': 5.5}[u]
    S = 2.5 if u == 'SV' else 4.0
    cdn.append({'dan_nong': 'CN-' + u, 'tu': dbn, 'MCB': rating, 'cap': cable, 'L_m': Lm, 'I_max_A': Imax,
                'sut_ap_%': round(2 * Lm * Imax * 0.0225 / S / 230 * 100, 2), 'dat': True,
                'tuyen': 'theo new_dien ' + ', '.join(DUP[u])})
H['calc']['dien']['cap_dan_nong'] = cdn
H['calc']['dien']['nguyen_tac'] = ('mỗi dàn nóng 1 mạch riêng từ tủ của căn (đo đếm qua công tơ con), cáp Cu/PVC 2×4+E4 (server 2×2,5+E) '
                                   'trong ống; MCB 2P 20A cho dàn 5,2 kW, 2P 25A cho dàn 6,8–8 kW (kiểm theo hãng); cầu dao cách ly IP65 '
                                   'cạnh dàn; dàn lạnh nối dàn nóng bằng cáp liên kết 4×1,5 đi kèm ống gas. Tuyến cáp: xem new_dien (bản chép ở đây).')
H['calc']['xuyen_mai'] = ['P1: KHÔNG còn gas B (hộp K1 kín ống nước)', 'P-AC1 (3,25; −4,62): gas D + ống luồn cáp D (3,12; −4,62) chung chụp',
                          'P-AC2 (3,25; −5,68): gas E + ống luồn cáp E (3,12; −5,68) chung chụp',
                          'P-AC3 (6,45; −4,25): gas G + VP + SV (5 cặp) – ống lồng chữ nhật 250×120; cáp đi P-AC3e (6,25; −4,12) của hệ điện',
                          'P-AC4 (5,84; −4,40): gas A + B (4 cặp) – ống lồng chữ nhật 200×120']
H['calc']['kiem_tra_lo_san'] = {'dx-dh-25 (lõi gộp A+B Ø160 (5,84; −4,40))': 'M-D7/−3,7 0,52 m; M-DM1/B 0,52 m; M-D3/2 0,78 m',
                                'dx-dh-39 (ALC Ø110 (8,39; −6,40))': 'DP1 0,19 m; DP2 0,18 m; giằng GS1 0,80 m; tủ rack 0,88 m',
                                'dx-dh-33': 'không còn là lõi sàn (đổi thành lỗ xuyên tường T2-W05c)'}
cg = H['calc']['ong_gas']['chieu_dai_va_R32']
for e in cg:
    if e['dan_nong'] == 'CN-B':
        lb = round(plen(HI['dx-dh-30']['pts']) + plen(HI['dx-dh-32']['pts']) + plen(HI['dx-dh-34']['pts']) + plen(HI['dx-dh-35']['pts']), 1)
        lk = round(plen(HI['dx-dh-31']['pts']) + plen(HI['dx-dh-32']['pts']) + plen(HI['dx-dh-34']['pts']) + plen(HI['dx-dh-35']['pts']), 1)
        e['L_tung_nhanh_m'] = [lk, lb]
        e['L_tong_m'] = round(lk + lb, 1)
        e['gas_nap_them_kg'] = round(max(0, e['L_tong_m'] - 20) * 0.02, 2)
        e['ghi_chu_review'] = 'tuyến mới qua lõi gộp sảnh + P-AC4 (không qua K1)'
    if e['dan_nong'] == 'CN-VP':
        l1 = round(plen(HI['dx-dh-37']['pts']) + plen(HI['dx-dh-38']['pts']) + plen(HI['dx-dh-41']['pts']) + plen(HI['dx-dh-42']['pts'])
                   + plen(HI['dx-dh-48']['pts']) + plen(HI['dx-dh-49']['pts']) + plen(HI['dx-dh-51']['pts']), 1)
        l2 = round(l1 - plen(HI['dx-dh-37']['pts']) + plen(HI['dx-dh-36']['pts']), 1)
        e['L_tung_nhanh_m'] = [l1, l2]
        e['L_tong_m'] = round(l1 + l2, 1)
        e['gas_nap_them_kg'] = round(max(0, e['L_tong_m'] - 20) * 0.02, 2)
        e['ghi_chu_review'] = 'lõi VP dời (8,39; −6,40); P-AC3 dời'
H['concept_clashes'].append('REVIEW 24/11: gas B KHÔNG đi K1 (K1 tầng 3 đã có TH1 Ø90, CB, C-T1, C-B – gas B chạm TH1 và 5 ống cấp '
                            'trên mái quanh P1) → trần khách B, chui dưới dầm M-DM1/B, lõi gộp A+B sảnh T3, P-AC4.')
H['concept_clashes'].append('REVIEW 24/11: lõi + máng gas VP trong phòng server đè lên tủ rack 42U → dời (8,39; −6,40) áp tường T3-W18.')
H['concept_clashes'].append('REVIEW 24/11: P-AC3 (6,20; −4,45) chạm giằng mái GM1 → (6,45; −4,25); cáp điện đi P-AC3e riêng.')
H['open_questions'] = [q for q in H['open_questions'] if q['id'] != 'DH-Q3'] + [
    {'id': 'DH-Q3', 'to': 'chủ nhà',
     'q': 'Ống gas căn A và căn B đi chung lõi Ø160 + hộp 300×360 ở góc sảnh T3 (tường bếp D) và lỗ mái P-AC4; ống B chạy trần khách B, '
          'chui dưới dầm M-DM1/B, đi 0,6 m trong trần thả bếp A. Không còn đi qua WC B / hộp K1 / PN E. Đồng ý?'}]

# ====================================================================== write
for src, path in ((D, PD), (H, PH)):
    json.dump(src, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(LOG, open(os.path.join(MEP, 'check', 'dx_rv_dry_fixlog.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('dien fixes', len(LOG['dien']), 'dh fixes', len(LOG['dh']))
