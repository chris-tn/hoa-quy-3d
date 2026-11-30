#!/usr/bin/env python3
"""dx_thoat_build.py - detailed DRAINAGE proposal (thoát nước) for the NEW T2 + T3 layout.

Follows the MEP lead concept mep/new_concept.json (K1 = only stack to the ground at 1*/A, K2/K3 = T3 drops
ending in the T1 ceiling, T1 ceiling collectors C-A / C-1, T3 wet rooms not raised, septic = blackwater only,
grey bypass to the manhole, new roof gutters + downpipes, AC condensate to traps inside each flat).
Reads site/scene.json + new_concept.json + thoat.json (2023) READ-ONLY; writes mep/new_thoat.json only.

Conventions
  * coordinates = scene.json (m): x 0 = trục 1* → 20 trục 5; y 0 trục C → −10 trục A; z absolute (T1 ±0)
  * horizontal drainage pipe z = BOP (đáy ngoài ống), like new_concept.json; flow = first → last point
  * riser pts = [[x,y,z0],[x,y,z1]]
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
OLD = {i['id']: i for i in json.load(open(os.path.join(MEP, 'thoat.json'), encoding='utf-8'))['items']}

R3 = lambda v: round(v, 3)  # noqa: E731
FAL = {'ngung': 0.01}


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def run(xy, z_end, s):
    """xy upstream→downstream; BOP falls at slope s and ends at z_end."""
    acc = [0.0]
    for i in range(1, len(xy)):
        acc.append(acc[-1] + dist(xy[i - 1], xy[i]))
    tot = acc[-1]
    return [[R3(x), R3(y), R3(z_end + s * (tot - a))] for (x, y), a in zip(xy, acc)]


def z_on(pts, x, y):
    """BOP of a polyline at the point nearest to (x, y) (linear interpolation)."""
    best = None
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
        px, py = a[0] + t * dx, a[1] + t * dy
        d = math.hypot(x - px, y - py)
        if best is None or d < best[0]:
            best = (d, a[2] + t * (b[2] - a[2]), px, py)
    return best[1], best[2], best[3]


def plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def hz(pts):
    """(first, last) point of the horizontal run (skips the vertical drop from the fixture)."""
    i = 0
    while i < len(pts) - 1 and math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) < 0.01:
        i += 1
    return pts[i], pts[-1]


def hlen(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


ITEMS = []
REF = {}


def add(ref, kind, typ, fl, flat, pts, d, label, conn=(), note='', unc=False):
    it = {'id': None, 'ref': ref, 'kind': kind, 'type': typ, 'fl': fl, 'flat': flat,
          'pts': [[R3(v) for v in p] for p in pts], 'd_mm': d, 'label': label,
          'connects_to': list(conn), 'circuit': None, 'note': note, 'uncertain': bool(unc)}
    ITEMS.append(it)
    REF[ref] = it
    return it


# =============================================================== key elevations (concept key_heights)
KH = C['key_heights']
T2F, T3F = 3.60, 7.20
TRAP = 0.45            # xi phông lavabo / chậu ≈ FFL + 0,45
S110, S90, S60, S42, S21 = 0.02, 0.02, 0.025, 0.025, 0.01   # độ dốc dùng (TCVN 4474: min 1,2 / 1,5 / 2,5 / 2,5 %)

# =============================================================== K1 – stacks (refined positions inside the K1 box)
S1 = (0.42, -9.645)   # ống đứng xí K1 (concept K1 (0,42; −9,68)); moved 3,5 cm so the vent core is ≥ 0,10 from dầm D1/A
G1 = (0.62, -9.555)   # ống đứng xám K1 – east/north of S1 so that C-A-XI can pass SOUTH of it (concept had C-A-XI through G1)
S2, G2 = (0.37, -4.12), (0.53, -4.12)     # K2 (HG-AD) – concept
S3, G3 = (7.10, -9.63), (7.27, -9.63)     # K3 (WC VP) – concept

# ---------------------------------------------------------------- T1-ceiling collectors (concept C-A / C-1, refined)
CA_XI = run([S3, (6.55, -9.62), (2.0, -9.62), (1.00, -9.62), (0.85, -9.725), (0.50, -9.725), S1], 2.977, S110)
CA_RUA = run([G3, (7.20, -9.42), (6.55, -9.42), (2.0, -9.42), (0.90, -9.42), G1], 2.923, S90)
C1_XI = run([S2, (0.33, -4.60), (0.33, -9.40), S1], 3.009, S110)
C1_RUA = run([G2, (0.55, -4.60), (0.55, -9.35), G1], 3.02, S90)
zj, _, _ = z_on(CA_RUA, 6.55, -9.42)
BR_BEP_A = run([(6.40, -4.15), (6.55, -4.30), (6.55, -9.42)], R3(zj + 0.005), S60)

# ---------------------------------------------------------------- T2-ceiling collectors for T3 fixtures
T3D_RUA = run([(5.25, -4.72), (4.60, -4.72), (2.0, -4.75), (1.55, -4.75), (0.70, -4.75), G2], 6.636, S90)
XI_E_RUN = run([(6.31, -8.60), (6.31, -9.63), S3], 6.70, S110)
T3E_RUA = run([(4.85, -8.40), (4.85, -9.30), (7.33, -9.30), (7.33, -9.56), G3], 6.56, S90)
T3G_BEP = run([(10.55, -9.55), (9.95, -9.55), (7.40, -9.55), G3], 6.70, S90)

# ---------------------------------------------------------------- underground (replace thoat-12 / thoat-9)
NG_XI = run([S1, (0.75, -8.40), (0.75, -8.00)], -0.44, S110)
NG_RUA = run([G1, (0.85, -9.65), (2.58, -9.65), (2.67, -9.53), (2.67, -7.22)], -0.44, S90)

# ============================================================================================ ITEMS
# ---------- stacks ---------------------------------------------------------------------------
add('K1-S1', 'riser', 'ong_thoat_xi', 'T2', 'Khu chung', [[*S1, NG_XI[0][2]], [*S1, 3.12]], 110,
    'Ống đứng xí S1 (K1) uPVC Ø110 – THAY TP1 D90',
    ['thoat-38', 'C-A-XI', 'C-1-XI', 'NGAM-XI', 'TH1'],
    'Trục K1 góc 1*/A trong hộp WC1 (T1). Nhận C-A-XI (bồn cầu B, VP, E, G) và C-1-XI (bồn cầu A, D) ở trần T1 rồi xuống −0,41 → ống ngầm → hầm tự hoại. '
    'Thay ống TP1 D90 cũ (thoat-38): 6 bồn cầu ≈ 2,5 l/s, D90 cũ không đủ. Vị trí tinh chỉnh từ (0,42; −9,68) của khái niệm.')
add('K1-G1', 'riser', 'ong_thoat_rua', 'T2', 'Khu chung', [[*G1, NG_RUA[0][2]], [*G1, 3.08]], 90,
    'Ống đứng nước xám G1 (K1) uPVC Ø90 – THAY TB1 D60',
    ['thoat-39', 'C-A-RUA', 'C-1-RUA', 'NGAM-RUA', 'TH1b'],
    'Nhận C-A-RUA + C-1-RUA (tắm, lavabo, bếp, máy giặt của A, B, VP, D, E, G) → ống ngầm → hố ga (KHÔNG vào hầm tự hoại). '
    'Đặt phía đông-bắc S1 để ống góp xí C-A-XI đi phía nam qua được (khái niệm cũ: C-A-XI cắt ngang ống xám).')
add('K2-S2', 'riser', 'ong_thoat_xi', 'T3', 'Căn D', [[*S2, 3.12], [*S2, 6.95]], 110,
    'Ống rơi xí K2 uPVC Ø110 (căn D)', ['XI-D', 'C-1-XI', 'TH2', 'CO-S2'],
    'Trong hộp HG-AD (WC A, T2) 0,45 × 0,25; đầu trên +6,95 (trần WC A) nhận bồn cầu D; chân +3,12 (trần giặt–sấy T1) rẽ 2 chếch 45° thành C-1-XI. Không xuống đất.')
add('K2-G2', 'riser', 'ong_thoat_rua', 'T3', 'Căn D', [[*G2, C1_RUA[0][2]], [*G2, 6.80]], 90,
    'Ống rơi nước xám K2 uPVC Ø90 (căn D)', ['T3D-RUA', 'RUA-D-SEN', 'C-1-RUA', 'TH2b', 'CO-G2'],
    'Đầu trên nhận phễu sen D (rơi thẳng) + ống góp T3D-RUA (bếp, máy giặt, lavabo D); chân +3,13 thành C-1-RUA.')
add('K3-S3', 'riser', 'ong_thoat_xi', 'T2', 'Khu chung', [[*S3, CA_XI[0][2]], [*S3, 6.80]], 110,
    'Ống rơi xí K3 uPVC Ø110 (căn E, G + nhánh VP)', ['XI-E', 'XI-G', 'XI-VP', 'C-A-XI', 'TH3', 'CO-S3'],
    'Hộp K3 0,50 × 0,32 góc khu tắm WC VP (chỗ ống C1 + TM 2/A cũ). Đầu +6,80 ngay dưới đáy sê nô cũ (+6,85); chân +3,11 rẽ thành C-A-XI. '
    'Nhánh xí WC VP nối Y 45° vào thân ống ở +3,28 (sát chân ống – xem câu hỏi).')
add('K3-G3', 'riser', 'ong_thoat_rua', 'T2', 'Khu chung', [[*G3, CA_RUA[0][2]], [*G3, 6.78]], 90,
    'Ống rơi nước xám K3 uPVC Ø90 (căn E, G + VP)', ['T3E-RUA', 'T3G-BEP', 'RUA-VP-LAV', 'C-A-RUA', 'TH3b', 'CO-G3'],
    'Nhận T3E-RUA (E + sen G) từ phía bắc, T3G-BEP (bếp, máy giặt, lavabo G) từ phía đông; chân +3,06 thành C-A-RUA.')

# ---------- T1 ceiling collectors ------------------------------------------------------------
add('C-A-XI', 'pipe', 'ong_thoat_xi', 'T2', 'Khu chung', CA_XI, 110,
    'Ống góp xí C-A uPVC Ø110 i=2% (trần T1)', ['K3-S3', 'XI-B', 'K1-S1'],
    'Trần thả +2,80 dải sát tường trục A: phòng ăn (x 6,88–7,60) → luồn dưới dầm D3/2 → trần bếp T1 → luồn dưới D3/1 → WC1; '
    'đoạn cuối lệch về y −9,725 để đi phía nam ống xám G1 rồi vào S1. Đỉnh ống dưới đáy dầm +3,25 ở mọi chỗ qua dầm.')
add('C-A-RUA', 'pipe', 'ong_thoat_rua', 'T2', 'Khu chung', CA_RUA, 90,
    'Ống góp nước xám C-A uPVC Ø90 i=2% (trần T1)', ['K3-G3', 'BR-BEP-A', 'RUA-B-BEP', 'RUA-B-MG', 'K1-G1'],
    'Song song C-A-XI, cách 0,20 m (y −9,42); nhận nhánh bếp A, chậu + máy giặt B rơi thẳng từ trên; cuối vào G1 từ phía đông.')
add('C-1-XI', 'pipe', 'ong_thoat_xi', 'T2', 'Khu chung', C1_XI, 110,
    'Ống góp xí C-1* uPVC Ø110 i=2% (trần T1)', ['K2-S2', 'XI-A', 'K1-S1'],
    'Dọc tường trục 1* (x 0,33): trần giặt–sấy → luồn dưới dầm D1/B → dải trần sân sau → WC1 → S1.')
add('C-1-RUA', 'pipe', 'ong_thoat_rua', 'T2', 'Khu chung', C1_RUA, 90,
    'Ống góp nước xám C-1* uPVC Ø90 i=2% (trần T1)', ['K2-G2', 'RUA-A-SEN', 'RUA-B-SEN', 'RUA-B-LAV', 'K1-G1'],
    'Song song C-1-XI (x 0,55).')
add('BR-BEP-A', 'pipe', 'ong_thoat_rua', 'T2', 'Căn A', [[6.40, -4.15, T2F]] + BR_BEP_A, 60,
    'Nhánh bếp A uPVC Ø60 i=2,5% (trần hành lang T1)', ['A-chau', 'XP-A-BEP', 'C-A-RUA'],
    'Khái niệm ghi 2 % < 2,5 % tối thiểu cho Ø60 → dùng 2,5 % và hạ điểm nối vào C-A-RUA (đáy +3,05) để đỉnh ống vẫn dưới dầm D1/B (+3,21 < +3,25). '
    'Nhánh dài 5,3 m → van thông hơi AAV dưới chậu A.')

# ---------- T2 fixtures → T1 ceiling -----------------------------------------------------------
cz, px, py = z_on(C1_XI, 0.45, -4.42)
add('XI-A', 'pipe', 'ong_thoat_xi', 'T2', 'Căn A', [[0.45, -4.42, T2F], [0.45, -4.42, 3.26], [px, py, cz + 0.03]], 110,
    'Ống xả bồn cầu A uPVC Ø110', ['A-bon-cau', 'C-1-XI'], 'Lõi khoan sàn T2 (0,45; −4,42) ngay dưới bồn cầu; chếch 45° vào đỉnh C-1-XI trên trần giặt–sấy.')
cz, px, py = z_on(C1_RUA, 0.55, -4.55)
sen_a = [[1.25, -4.45, T2F]] + run([(1.25, -4.45), (1.10, -4.55), (0.65, -4.55)], 3.22, S60) + [[px, py, cz + 0.03]]
add('RUA-A-SEN', 'pipe', 'ong_thoat_rua', 'T2', 'Căn A', sen_a, 60, 'Ống thoát phễu sen A uPVC Ø60 i=3%', ['A-vung-tam', 'PT-A', 'RUA-A-LAV', 'C-1-RUA'],
    'Phễu (1,25; −4,45) khoan sàn → trần giặt–sấy → C-1-RUA. Nhận cả lavabo A.')
zl, _, _ = z_on(sen_a, 1.10, -4.55)
add('RUA-A-LAV-S', 'pipe', 'ong_thoat_rua', 'T2', 'Căn A', [[2.07, -3.95, T2F + TRAP], [2.07, -3.95, 3.625], [1.55, -4.15, 3.61]], 42,
    'Ống lavabo A Ø42 trong lớp cán sàn WC', ['A-lavabo', 'XP-A-LAV', 'RUA-A-LAV'],
    'Lavabo A nằm trên PN3 T1 → lõi khoan dời về (1,55; −4,15) (khái niệm); ống Ø42 đi trong lớp cán dốc sàn WC (dày ≥ 50) chui dưới chân vách kính T2-G04.', unc=True)
add('RUA-A-LAV', 'pipe', 'ong_thoat_rua', 'T2', 'Căn A', [[1.55, -4.15, 3.61], [1.55, -4.15, 3.30], [1.10, -4.55, zl + 0.01]], 60,
    'Ống lavabo A uPVC Ø60 (trần giặt–sấy)', ['RUA-A-LAV-S', 'RUA-A-SEN'], 'Không đi trên trần PN3 (x ≥ 1,82).')
cz, px, py = z_on(CA_XI, 1.40, -9.62)
add('XI-B', 'pipe', 'ong_thoat_xi', 'T2', 'Căn B', [[1.40, -9.45, T2F], [1.40, -9.45, 3.10], [px, py, cz + 0.03]], 110,
    'Ống xả bồn cầu B uPVC Ø110', ['B-bon-cau', 'C-A-XI'],
    'Rơi tới +3,10 (trên đỉnh C-A-RUA +3,03) rồi chếch 45° vào đỉnh C-A-XI trên trần WC1.')
cz, px, py = z_on(C1_RUA, 0.60, -9.42)
add('RUA-B-SEN', 'pipe', 'ong_thoat_rua', 'T2', 'Căn B', [[0.60, -9.42, T2F], [0.60, -9.42, 3.20], [px, py, cz + 0.03]], 60,
    'Ống thoát phễu sen B uPVC Ø60', ['B-vung-tam', 'PT-B', 'C-1-RUA'], 'Phễu ngoài hộp K1 (cách 0,13); rơi thẳng vào đỉnh C-1-RUA.')
cz, px, py = z_on(C1_RUA, 0.45, -8.40)
add('RUA-B-LAV', 'pipe', 'ong_thoat_rua', 'T2', 'Căn B', [[0.45, -8.40, T2F + TRAP], [0.45, -8.40, 3.22], [px, py, cz + 0.03]], 60,
    'Ống lavabo B uPVC Ø60', ['B-lavabo', 'XP-B-LAV', 'C-1-RUA'], 'Lõi ngay dưới lavabo; ống đi giữa C-1-XI và C-1-RUA rồi chếch vào C-1-RUA.')
cz, px, py = z_on(CA_RUA, 2.90, -9.42)
add('RUA-B-BEP', 'pipe', 'ong_thoat_rua', 'T2', 'Căn B', [[2.90, -9.55, T2F + TRAP], [2.90, -9.42, 3.62], [2.90, -9.42, cz + 0.03]], 60,
    'Ống chậu bếp B uPVC Ø60 (qua tấm ALC lấp ô thang)', ['B-chau', 'BM-B', 'C-A-RUA'],
    'Lõi dời từ (2,90; −9,60) của khái niệm về y −9,42: chỗ cũ nằm ngay trên ống xí C-A-XI; chỗ mới rơi thẳng vào C-A-RUA. Khoan tấm ALC theo NSX, tránh OT2/OT3.')
cz, px, py = z_on(CA_RUA, 4.10, -9.42)
add('RUA-B-MG', 'pipe', 'ong_thoat_rua', 'T2', 'Căn B', [[4.10, -9.42, T2F], [4.10, -9.42, cz + 0.03]], 60,
    'Ống phễu máy giặt B uPVC Ø60 (qua tấm ALC)', ['B-may-giat', 'PM-B', 'C-A-RUA'], 'Lõi dời về y −9,42 như chậu B.')
xi_vp = [[7.10, -8.62, T2F]] + run([(7.10, -8.62), (7.10, -9.56)], 3.28, S110) + [[*S3, 3.278]]
add('XI-VP', 'pipe', 'ong_thoat_xi', 'T2', 'Văn phòng', xi_vp, 110,
    'Ống xả bồn cầu VP uPVC Ø110 i=2% (hộp trần phòng ăn)', ['VP-bon-cau', 'K3-S3'],
    'Qua TRÊN C-A-RUA (+3,28 > đỉnh +3,14) rồi Y 45° vào thân S3 ở +3,28 – sát chân ống (cút chân +3,11…+3,22).')
lav_vp = run([(7.05, -7.75), (7.36, -8.05), (7.36, -9.40), G3], 3.235, S60)
add('RUA-VP-LAV', 'pipe', 'ong_thoat_rua', 'T2', 'Văn phòng', [[7.05, -7.75, T2F + TRAP], [7.05, -7.75, lav_vp[0][2]]] + lav_vp[1:], 60,
    'Ống lavabo VP uPVC Ø60 i=2,5% (hộp trần phòng ăn)', ['VP-lavabo', 'XP-VP-LAV', 'RUA-VP-SEN', 'K3-G3'],
    'Dải trần 0,7 m sát tường trục 2 trong phòng ăn T1; vào G3 phía trên C-A-RUA.')
zs, _, _ = z_on(lav_vp, 7.36, -9.40)
add('RUA-VP-SEN', 'pipe', 'ong_thoat_rua', 'T2', 'Văn phòng', [[7.55, -9.40, T2F], [7.55, -9.40, 3.27], [7.36, -9.40, zs + 0.01]], 60,
    'Ống thoát phễu sen VP uPVC Ø60', ['VP-vung-tam', 'PT-VP', 'RUA-VP-LAV'], '')

# ---------- T3 fixtures → T2 ceiling -----------------------------------------------------------
add('XI-D', 'pipe', 'ong_thoat_xi', 'T3', 'Căn D', [[0.43, -4.55, T3F], [0.43, -4.55, 6.96], [0.45, -4.30, 6.955], [*S2, 6.95]], 110,
    'Ống xả bồn cầu D uPVC Ø110 (trần WC A)', ['D-bon-cau', 'K2-S2'], 'Khoan rút lõi sàn mái cũ (0,43; −4,55); không nâng sàn WC D.')
add('RUA-D-SEN', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', [[0.55, -4.05, T3F], [0.55, -4.05, 6.86], [*G2, 6.80]], 60,
    'Ống thoát phễu sen D uPVC Ø60', ['D-tam', 'PT-D', 'K2-G2'], 'Rơi thẳng vào đỉnh ống xám G2 trong hộp HG-AD.')
add('T3D-RUA', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', T3D_RUA, 90,
    'Ống góp nước xám căn D uPVC Ø90 i=2% (trần thả +6,50 bếp A + WC A)', ['RUA-D-MG', 'RUA-D-BEP', 'RUA-D-LAV', 'K2-G2'],
    'Dải trần sát tường trục B trong bếp A; luồn dưới dầm D3/1 (đỉnh ống +6,77 < +6,85).')
add('RUA-D-MG', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', [[5.25, -4.72, T3F], [5.25, -4.72, T3D_RUA[0][2] + 0.0]], 60,
    'Ống phễu máy giặt D uPVC Ø60', ['D-may-giat', 'PM-D', 'T3D-RUA'], 'Đầu ống góp T3D-RUA; có đầu thông tắc.')
cz, px, py = z_on(T3D_RUA, 4.60, -4.72)
add('RUA-D-BEP', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', [[4.60, -4.64, T3F + TRAP], [4.60, -4.72, 7.25], [px, py, cz + 0.03]], 60,
    'Ống chậu bếp D uPVC Ø60', ['D-chau-rua', 'BM-D', 'T3D-RUA'], '')
cz, px, py = z_on(T3D_RUA, 1.55, -4.75)
add('RUA-D-LAV-S', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', [[1.88, -4.75, T3F + TRAP], [1.88, -4.75, 7.26], [1.55, -4.70, 7.25]], 42,
    'Ống lavabo D Ø42 trong tủ lavabo', ['D-lavabo', 'XP-D-LAV', 'RUA-D-LAV'], 'Lõi dời về x 1,55 để tránh dầm D3/1 (x 1,70–1,90).')
add('RUA-D-LAV', 'pipe', 'ong_thoat_rua', 'T3', 'Căn D', [[1.55, -4.70, 7.25], [1.55, -4.70, 6.80], [px, py, cz + 0.03]], 60,
    'Ống lavabo D uPVC Ø60 (trần WC A)', ['RUA-D-LAV-S', 'T3D-RUA'], '')
xe = [[6.31, -8.60, T3F]] + XI_E_RUN
add('XI-E', 'pipe', 'ong_thoat_xi', 'T3', 'Căn E', xe, 110,
    'Ống xả bồn cầu E uPVC Ø110 i=2% (trần bếp B)', ['E-bon-cau', 'K3-S3'],
    'Lõi (6,31; −8,60) phía nam dầm D7/−8,15; đi dọc x 6,31 rồi dọc y −9,63 luồn dưới dầm D3/2 (đỉnh +6,82 < +6,85) vào S3. '
    'Khái niệm cho XI-E và ống xám E chung điểm (6,55; −9,40) → tách tuyến.')
add('T3E-RUA', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E', T3E_RUA, 90,
    'Ống góp nước xám căn E uPVC Ø90 i=2% (trần thả bếp B → trần WC VP)', ['RUA-E-BEP', 'RUA-E-MG', 'RUA-E-SEN', 'RUA-E-LAV', 'RUA-G-SEN', 'K3-G3'],
    'Dọc y −9,30, chui DƯỚI ống xí XI-E tại x 6,31 (đỉnh +6,68 < đáy +6,72), dưới dầm D3/2, vào trần WC VP rồi vào G3 từ phía bắc. Đáy cuối +6,56 > trần thả +6,50.')
add('RUA-E-BEP', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E', [[4.88, -8.35, T3F + TRAP], [4.85, -8.40, 7.25], [4.85, -8.40, T3E_RUA[0][2]]], 60,
    'Ống chậu bếp E uPVC Ø60', ['E-chau', 'BM-E', 'T3E-RUA'], 'Đầu ống góp, có đầu thông tắc.')
cz, px, py = z_on(T3E_RUA, 4.85, -9.30)
add('RUA-E-MG', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E', [[4.85, -9.50, T3F], [4.85, -9.50, 6.72], [px, py, cz + 0.03]], 60,
    'Ống phễu máy giặt E uPVC Ø60', ['E-may-giat', 'PM-E', 'T3E-RUA'], '')
cz, px, py = z_on(T3E_RUA, 5.60, -9.30)
add('RUA-E-SEN', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E', [[5.60, -9.50, T3F], [5.60, -9.50, 6.72], [px, py, cz + 0.03]], 60,
    'Ống thoát phễu sen E uPVC Ø60', ['E-tam', 'PT-E', 'T3E-RUA'], '')
cz, px, py = z_on(T3E_RUA, 6.47, -9.30)
lav_e = run([(6.40, -8.40), (6.47, -8.50), (6.47, -9.20)], cz + 0.06, S60)
add('RUA-E-LAV-S', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E',
    [[6.43, -7.75, T3F + TRAP], [6.43, -7.75, 7.28], [6.62, -7.80, 7.275], [6.62, -8.30, 7.262], [6.40, -8.40, 7.255]], 42,
    'Ống lavabo E Ø42 hộp ốp chân tường', ['E-lavabo', 'XP-E-LAV', 'RUA-E-LAV'],
    'Lavabo E nằm phía bắc dầm D7/−8,15 (trên khách B) → lõi dời về (6,40; −8,40) (khái niệm); ống đi hộp ốp gạch chân tường x 6,62, sát mép bồn cầu E.', unc=True)
add('RUA-E-LAV', 'pipe', 'ong_thoat_rua', 'T3', 'Căn E', [[6.40, -8.40, 7.255], [6.40, -8.40, lav_e[0][2]]] + lav_e[1:] + [[px, py, cz + 0.03]], 60,
    'Ống lavabo E uPVC Ø60 (trần bếp B)', ['RUA-E-LAV-S', 'T3E-RUA'], 'Song song XI-E (x 6,47 / 6,31).')
add('XI-G', 'pipe', 'ong_thoat_xi', 'T3', 'Căn G', [[7.20, -9.45, T3F], [7.20, -9.45, 6.73], [*S3, 6.705]], 110,
    'Ống xả bồn cầu G uPVC Ø110 (xuyên đáy sê nô)', ['G-bon-cau', 'K3-S3'],
    'Khoan đáy sê nô cũ ngay dưới bồn cầu G; đoạn ngang nằm DƯỚI đáy sê nô (+6,85) trong trần WC VP – khái niệm để +6,95 (trong lớp đáy sê nô).')
cz, px, py = z_on(T3E_RUA, 7.33, -9.30)
sen_g = run([(7.15, -8.70), (7.33, -8.88), (7.33, -9.25)], cz + 0.05, 0.03)
add('RUA-G-SEN', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G', [[7.15, -8.70, T3F], [7.15, -8.70, sen_g[0][2]]] + sen_g[1:] + [[px, py, cz + 0.03]], 60,
    'Ống thoát phễu sen G uPVC Ø60 i=3% (trần WC VP)', ['G-tam', 'PT-G', 'T3E-RUA'], 'Xuyên đáy sê nô; nối Y vào T3E-RUA tại (7,33; −9,30).')
add('T3G-BEP', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G', T3G_BEP, 90,
    'Ống góp bếp + máy giặt G uPVC Ø90 i=2% (trần VP +6,60)', ['RUA-G-BEP', 'RUA-G-MG', 'RUA-G-LAV', 'K3-G3'],
    'Dưới đáy dầm thép DP1…DP7 (≥ +6,90) và dầm BT D5/8.1 (+6,85): đỉnh ống ≤ +6,86 → +6,80; xuyên vách ALC T2-W16b phía trên cửa.')
add('RUA-G-BEP', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G', [[10.60, -9.53, T3F + TRAP], [10.55, -9.55, 7.25], [10.55, -9.55, T3G_BEP[0][2]]], 60,
    'Ống chậu bếp G uPVC Ø60 (qua tấm ALC)', ['G-chau-rua', 'BM-G', 'T3G-BEP'], 'Lõi giữa DP6 (x 10,30) và DP7 (x 10,85); đầu ống góp.')
cz, px, py = z_on(T3G_BEP, 9.95, -9.55)
add('RUA-G-MG', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G', [[9.95, -9.55, T3F], [9.95, -9.55, cz + 0.03]], 60,
    'Ống phễu máy giặt G uPVC Ø60 (qua tấm ALC)', ['G-may-giat', 'PM-G', 'T3G-BEP'], 'Lõi giữa DP5 (x 9,75) và DP6 (x 10,30).')
cz, px, py = z_on(T3G_BEP, 7.65, -9.55)
add('RUA-G-LAV-S', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G',
    [[8.00, -9.62, T3F + TRAP], [8.00, -9.62, 7.30], [7.75, -9.62, 7.29], [7.65, -9.55, 7.05]], 42,
    'Ống lavabo G Ø42 (tủ lavabo → lớp lấp sê nô)', ['G-lavabo', 'XP-G-LAV', 'RUA-G-LAV'],
    'Lavabo G nằm trên dầm D5/8.1 → lõi dời về x 7,65 (khái niệm); đoạn ngang trong tủ lavabo rồi xuống lớp lấp sê nô.')
add('RUA-G-LAV', 'pipe', 'ong_thoat_rua', 'T3', 'Căn G', [[7.65, -9.55, 7.05], [7.65, -9.55, 6.80], [px, py, cz + 0.03]], 60,
    'Ống lavabo G uPVC Ø60 (xuyên đáy sê nô)', ['RUA-G-LAV-S', 'T3G-BEP'], 'Rơi thẳng vào đỉnh T3G-BEP.')

# ---------- vents ----------------------------------------------------------------------------
def roof_top(x):
    """top of the ALC roof surface at x (R-REAR / R-FRONT planes, + panel 0,105)."""
    if x <= 6.8:
        return 10.845 + 0.0588 * x + 0.105
    return 11.5767 - 0.0488 * x + 0.105


VT1 = R3(roof_top(S1[0]) + 0.70)
VT2 = R3(roof_top(0.25) + 0.70)
VT3 = R3(roof_top(6.25) + 0.70)
add('TH1', 'pipe', 'ong_thong_hoi', 'T2', 'Khu chung',
    [[*S1, 3.12], [*S1, VT1]], 90,
    'Ống thông hơi TH1 uPVC Ø90 lên mái (P1) – THAY TH D42', ['thoat-40', 'K1-S1', 'TH1b', 'P1', 'DT-1'],
    f'Nối đỉnh S1 (+3,12), đi thẳng qua hộp K1 WC B (T2) và góc PN E (T3), xuyên mái tại (0,42; −9,645) – cạnh lỗ P1 (0,32; −9,72), gộp chung 1 bệ chống thấm P1 ≈ 0,35 × 0,25 '
    f'(khái niệm cho TH, CB, cấp T1/B, gas B cùng qua P1: ống CB khái niệm ở (0,30; −9,72) – cách TH1 0,14). Đầu ống +{VT1:.2f} (≥ 0,7 m trên mặt mái). '
    'Trong hộp K1 T2/T3, TH1 chiếm x 0,375–0,465 × y −9,69…−9,60: ống khô (CB, cấp, gas B) đặt ở dải x 0,15–0,37. '
    'Lõi sàn T2/T3 tại (0,42; −9,645): cách mặt dầm D1/A 0,10, D5/1* 0,17. Bình nóng lạnh B phải dời ≈ 0,1 m (khái niệm Q3).')
add('TH1b', 'pipe', 'ong_thong_hoi', 'T2', 'Khu chung', [[*G1, 3.08], [*G1, 3.20], [*S1, 3.27]], 60,
    'Nhánh thông hơi ống xám G1 → TH1 Ø60', ['K1-G1', 'TH1'], 'Trong hộp K1 trần WC1, trên các ống góp.')
add('TH2', 'pipe', 'ong_thong_hoi', 'T3', 'Căn D',
    [[*S2, 6.95], [0.28, -4.22, 6.99], [0.28, -4.83, 7.00], [0.28, -4.83, 10.55], [0.25, -4.78, 10.70], [0.25, -4.78, VT2]], 60,
    'Ống thông hơi TH2 uPVC Ø60 (K2) lên mái (P2)', ['K2-S2', 'TH2b', 'P2', 'DT-2'],
    'Đầu S2 → trần WC A dọc x 0,28 → lõi sàn mái cũ (0,28; −4,83) vào hộp S-AD (WC D) → P2. '
    'Lõi chỉ cách mặt dầm D5/1* 0,04 m (< 0,10 quy tắc khái niệm): KS kết cấu duyệt, nếu không → van thông hơi AAV DN50 ở đầu S2 (trần WC A).', unc=True)
add('TH2b', 'pipe', 'ong_thong_hoi', 'T3', 'Căn D', [[0.53, -4.18, 6.78], [0.53, -4.40, 6.80], [0.30, -4.40, 6.83], [0.28, -4.40, 6.995]], 60,
    'Nhánh thông hơi ống xám G2 → TH2 Ø60', ['K2-G2', 'TH2'], 'Chui dưới ống xả bồn cầu D (đáy +6,95).')
add('TH3', 'pipe', 'ong_thong_hoi', 'T3', 'Căn G',
    [[7.10, -9.68, 6.775], [7.10, -9.735, 6.775], [7.50, -9.735, 6.779], [7.50, -9.64, 6.78], [7.50, -9.64, 10.00],
     [6.25, -9.65, 10.0125], [6.25, -9.65, VT3]], 60,
    'Ống thông hơi TH3 uPVC Ø60 (K3) lên mái (P3)', ['K3-S3', 'TH3b', 'P3', 'DT-3'],
    'Đầu S3 bị đáy sê nô chặn phía trên → nhánh ra ngang phía nam (+6,78) rồi lên tại lõi khái niệm (7,50; −9,64) trong hộp WC G, '
    f'trên trần WC G (+10,0) sang WC E, lên lỗ P3; đầu ống +{VT3:.2f} (mặt mái tại P3 ≈ +{roof_top(6.25):.2f}; khái niệm ghi ≈ +11,9 là thấp).')
add('TH3b', 'pipe', 'ong_thong_hoi', 'T3', 'Khu chung', [[7.27, -9.68, 6.77], [7.27, -9.735, 6.777]], 60,
    'Nhánh thông hơi ống xám G3 → TH3 Ø60', ['K3-G3', 'TH3'], '')
for k, (xy, z, p) in {'DT-1': (S1, VT1, 'P1'), 'DT-2': ((0.25, -4.78), VT2, 'P2'), 'DT-3': ((6.25, -9.65), VT3, 'P3')}.items():
    add(k, 'point', 'dau_thong_hoi', 'MAI', 'Khu chung', [[*xy, z]], 90 if k == 'DT-1' else 60,
        f'Chụp thông hơi {p} (+{z:.2f})', ['TH' + k[-1], p], 'Chụp chắn mưa + lưới chắn côn trùng; ống lồng + chụp chống thấm qua tấm ALC.')
add('AAV-A', 'point', 'van_thong_hoi', 'T2', 'Căn A', [[6.30, -4.05, 4.30]], 40,
    'Van thông hơi AAV DN40 dưới chậu bếp A', ['BR-BEP-A', 'A-chau'], 'Nhánh bếp A dài 5,3 m không có thông hơi riêng → van một chiều trong tủ bếp, chống hút cạn xi phông.')

# ---------- underground ----------------------------------------------------------------------
add('NGAM-XI', 'pipe', 'ong_thoat_xi', 'T1', 'Khu chung', NG_XI, 110,
    'Ống xí ngầm uPVC Ø110 i=2% → hầm tự hoại – THAY thoat-12', ['K1-S1', 'thoat-12', 'thoat-19'],
    'Đập nền WC1 (≈ 1,7 m); mở rộng cổ vào hầm ø90 → ø110. Cắt ngang ống thoát sàn WC1 cũ (thoat-8) → đặt lại thoat-8 chui trên/nối sang NGAM-RUA.')
add('NGAM-RUA', 'pipe', 'ong_thoat_rua', 'T1', 'Khu chung', NG_RUA, 90,
    'Ống nước xám ngầm uPVC Ø90 i=2% → hố ga – THAY thoat-9', ['K1-G1', 'thoat-9', 'thoat-20'],
    'Cùng tuyến D60 cũ (thoat-9): dưới nền WC1 + dải bếp/hành lang x 2,6–2,7 → hố ga 900×900 → D140 (thoat-13) → mương sau. KHÔNG vào hầm tự hoại.')
add('CO-S1', 'point', 'lo_thong_tac', 'T1', 'Khu chung', [[*S1, 0.40]], 110, 'Cửa thông tắc chân S1 (+0,40)', ['K1-S1'],
    'Có nắp thăm 300×300 trên vách hộp K1 trong WC1.')
add('CO-G1', 'point', 'lo_thong_tac', 'T1', 'Khu chung', [[*G1, 0.40]], 90, 'Cửa thông tắc chân G1 (+0,40)', ['K1-G1'], '')
add('CO-S2', 'point', 'lo_thong_tac', 'T1', 'Căn D', [[*S2, 3.20]], 110, 'Thông tắc chân ống rơi K2 xí (trần giặt–sấy)', ['K2-S2', 'NT-T1-GS'], '')
add('CO-G2', 'point', 'lo_thong_tac', 'T1', 'Căn D', [[*G2, 3.20]], 90, 'Thông tắc chân ống rơi K2 xám', ['K2-G2', 'NT-T1-GS'], '')
add('CO-S3', 'point', 'lo_thong_tac', 'T1', 'Khu chung', [[*S3, 3.20]], 110, 'Thông tắc chân ống rơi K3 xí (hộp trần phòng ăn)', ['K3-S3', 'NT-T1-PA'], '')
add('CO-G3', 'point', 'lo_thong_tac', 'T1', 'Khu chung', [[*G3, 3.16]], 90, 'Thông tắc chân ống rơi K3 xám', ['K3-G3', 'NT-T1-PA'], '')
add('CO-BEPA', 'point', 'lo_thong_tac', 'T2', 'Căn A', [[6.55, -4.30, BR_BEP_A[1][2] + 0.03]], 60, 'Đầu thông tắc nhánh bếp A', ['BR-BEP-A', 'NT-T1-HL'], '')
add('CO-CA', 'point', 'lo_thong_tac', 'T2', 'Khu chung', [[2.0, -9.52, 3.10]], 110, 'Lỗ kiểm tra giữa ống góp C-A (trần bếp T1)', ['C-A-XI', 'C-A-RUA', 'NT-T1-BEP'],
    'Ống góp dài 6,7 m: thêm 1 nắp kiểm tra/Y thông tắc giữa tuyến trên mỗi ống.')
add('CO-D', 'point', 'lo_thong_tac', 'T3', 'Căn D', [[5.25, -4.72, 6.80]], 90, 'Đầu thông tắc ống góp T3D-RUA', ['T3D-RUA', 'NT-T2-BEPA'], '')
add('CO-E', 'point', 'lo_thong_tac', 'T3', 'Căn E', [[4.85, -8.40, 6.68]], 90, 'Đầu thông tắc ống góp T3E-RUA', ['T3E-RUA', 'NT-T2-BEPB'], '')
add('CO-G', 'point', 'lo_thong_tac', 'T3', 'Căn G', [[10.55, -9.55, 6.84]], 90, 'Đầu thông tắc ống góp T3G-BEP', ['T3G-BEP', 'NT-T2-VP'], '')
add('CO-S2T', 'point', 'lo_thong_tac', 'T3', 'Căn D', [[*S2, 7.00]], 110, 'Nút thông tắc đỉnh S2 (trần WC A)', ['K2-S2', 'NT-T2-WCA'], '')
add('CO-S3T', 'point', 'lo_thong_tac', 'T3', 'Khu chung', [[*S3, 6.80]], 110, 'Nút thông tắc đỉnh S3 (trần WC VP)', ['K3-S3', 'NT-T2-WCVP'], '')

# ---------- fixtures: floor drains, washer drains, traps, grease traps -------------------------
for k, xy, z, fl, flat, fx, lab in [
        ('PT-A', (1.25, -4.45), T2F, 'T2', 'Căn A', 'A-vung-tam', 'Phễu thu sàn tắm A Ø60 (lõi chống mùi)'),
        ('PT-B', (0.60, -9.42), T2F, 'T2', 'Căn B', 'B-vung-tam', 'Phễu thu sàn tắm B Ø60'),
        ('PT-VP', (7.55, -9.40), T2F, 'T2', 'Văn phòng', 'VP-vung-tam', 'Phễu thu sàn tắm VP Ø60'),
        ('PT-D', (0.55, -4.05), T3F, 'T3', 'Căn D', 'D-tam', 'Phễu thu sàn tắm D Ø60'),
        ('PT-E', (5.60, -9.50), T3F, 'T3', 'Căn E', 'E-tam', 'Phễu thu sàn tắm E Ø60'),
        ('PT-G', (7.15, -8.70), T3F, 'T3', 'Căn G', 'G-tam', 'Phễu thu sàn tắm G Ø60')]:
    add(k, 'point', 'phieu_thu_san', fl, flat, [[*xy, z]], 60, lab, [fx],
        'Phễu inox có lõi chống mùi, bẫy nước ≥ 50 mm; sàn tắm cán dốc 1–2 % về phễu, chống thấm cổ ống.')
for k, xy, z, fl, flat, fx in [('PM-B', (4.10, -9.42), T2F, 'T2', 'Căn B', 'B-may-giat'), ('PM-D', (5.25, -4.72), T3F, 'T3', 'Căn D', 'D-may-giat'),
                               ('PM-E', (4.85, -9.50), T3F, 'T3', 'Căn E', 'E-may-giat'), ('PM-G', (9.95, -9.55), T3F, 'T3', 'Căn G', 'G-may-giat')]:
    add(k, 'point', 'phieu_thu_may_giat', fl, flat, [[*xy, z]], 60, f'Phễu thu máy giặt {k[-1]} Ø60 (khay đế có phễu)', [fx],
        'Ống xả máy giặt cắm vào phễu có cổ nhận ống mềm; khay đế inox hứng nước rò. Vị trí lõi theo khái niệm, thợ chỉnh theo khay.')
for k, xy, z, fl, flat, fx in [('XP-A-LAV', (2.07, -3.95), T2F + TRAP, 'T2', 'Căn A', 'A-lavabo'),
                               ('XP-B-LAV', (0.45, -8.40), T2F + TRAP, 'T2', 'Căn B', 'B-lavabo'),
                               ('XP-VP-LAV', (7.05, -7.75), T2F + TRAP, 'T2', 'Văn phòng', 'VP-lavabo'),
                               ('XP-D-LAV', (1.88, -4.75), T3F + TRAP, 'T3', 'Căn D', 'D-lavabo'),
                               ('XP-E-LAV', (6.43, -7.75), T3F + TRAP, 'T3', 'Căn E', 'E-lavabo'),
                               ('XP-G-LAV', (8.00, -9.62), T3F + TRAP, 'T3', 'Căn G', 'G-lavabo')]:
    add(k, 'point', 'xi_phong', fl, flat, [[*xy, z]], 42, f'Xi phông lavabo {k.split("-")[1]} (có cổ nhận nước ngưng)', [fx],
        'Xi phông chữ P có nhánh phụ Ø21 nhận ống nước ngưng điều hòa (nếu có).')
for k, xy, z, fl, flat, fx in [('BM-A', (6.35, -4.05), T2F + TRAP, 'T2', 'Căn A', 'A-chau'), ('BM-B', (2.90, -9.55), T2F + TRAP, 'T2', 'Căn B', 'B-chau'),
                               ('BM-D', (4.60, -4.64), T3F + TRAP, 'T3', 'Căn D', 'D-chau-rua'), ('BM-E', (4.88, -8.35), T3F + TRAP, 'T3', 'Căn E', 'E-chau'),
                               ('BM-G', (10.60, -9.53), T3F + TRAP, 'T3', 'Căn G', 'G-chau-rua')]:
    add(k, 'point', 'bay_mo', fl, flat, [[*xy, z]], 60, f'Bẫy mỡ dưới chậu bếp {k[-1]} (+ xi phông)', [fx],
        '5 bếp cho thuê đổ chung ống xám về hố ga: bẫy mỡ nhỏ dưới chậu (≈ 10–15 L) để chống tắc ống góp trần T1.')
REF['RUA-B-BEP']['connects_to'] = ['B-chau', 'BM-B', 'C-A-RUA']
REF['BR-BEP-A']['connects_to'] = ['A-chau', 'BM-A', 'AAV-A', 'C-A-RUA']
REF['RUA-D-BEP']['connects_to'] = ['D-chau-rua', 'BM-D', 'T3D-RUA']
REF['RUA-E-BEP']['connects_to'] = ['E-chau', 'BM-E', 'T3E-RUA']
REF['RUA-G-BEP']['connects_to'] = ['G-chau-rua', 'BM-G', 'T3G-BEP']

# ---------- slab cores (lõi khoan) -------------------------------------------------------------
CORES = [
    # T2 slab (+3,50…+3,60) into T1 ceiling
    ('LK2-01', (0.45, -4.42), 110, 'T2', 'Căn A', 'bồn cầu A', 'XI-A'),
    ('LK2-02', (1.25, -4.45), 90, 'T2', 'Căn A', 'phễu sen A', 'RUA-A-SEN'),
    ('LK2-03', (1.55, -4.15), 60, 'T2', 'Căn A', 'lavabo A (dời lỗ)', 'RUA-A-LAV'),
    ('LK2-04', (6.40, -4.15), 60, 'T2', 'Căn A', 'chậu bếp A', 'BR-BEP-A'),
    ('LK2-05', S2, 130, 'T2', 'Căn D', 'ống rơi K2 – xí', 'K2-S2'),
    ('LK2-06', G2, 110, 'T2', 'Căn D', 'ống rơi K2 – xám', 'K2-G2'),
    ('LK2-07', (1.40, -9.45), 110, 'T2', 'Căn B', 'bồn cầu B', 'XI-B'),
    ('LK2-08', (0.60, -9.42), 90, 'T2', 'Căn B', 'phễu sen B', 'RUA-B-SEN'),
    ('LK2-09', (0.45, -8.40), 60, 'T2', 'Căn B', 'lavabo B', 'RUA-B-LAV'),
    ('LK2-10', (2.90, -9.42), 60, 'T2', 'Căn B', 'chậu bếp B (tấm ALC, dời về y −9,42)', 'RUA-B-BEP'),
    ('LK2-11', (4.10, -9.42), 60, 'T2', 'Căn B', 'máy giặt B (tấm ALC, dời về y −9,42)', 'RUA-B-MG'),
    ('LK2-12', (7.10, -8.62), 110, 'T2', 'Văn phòng', 'bồn cầu VP', 'XI-VP'),
    ('LK2-13', (7.55, -9.40), 90, 'T2', 'Văn phòng', 'phễu sen VP', 'RUA-VP-SEN'),
    ('LK2-14', (7.05, -7.75), 60, 'T2', 'Văn phòng', 'lavabo VP', 'RUA-VP-LAV'),
    ('LK2-15', S3, 130, 'T2', 'Khu chung', 'ống rơi K3 – xí', 'K3-S3'),
    ('LK2-16', G3, 110, 'T2', 'Khu chung', 'ống rơi K3 – xám', 'K3-G3'),
    ('LK2-17', S1, 110, 'T2', 'Khu chung', 'thông hơi TH1 (mở rộng lỗ hộp gen cũ)', 'TH1'),
    ('LK2-18', (15.40, -9.80), 90, 'T2', 'Khu chung', 'phễu lối đi T2 → TM 4/A', 'RUA-LD-T2'),
    # T3 slab (old roof +7,10…+7,20 / ALC) into T2 ceiling
    ('LK3-01', (0.43, -4.55), 110, 'T3', 'Căn D', 'bồn cầu D', 'XI-D'),
    ('LK3-02', (0.55, -4.05), 90, 'T3', 'Căn D', 'phễu sen D', 'RUA-D-SEN'),
    ('LK3-03', (1.55, -4.70), 60, 'T3', 'Căn D', 'lavabo D (dời khỏi dầm D3/1)', 'RUA-D-LAV'),
    ('LK3-04', (4.60, -4.72), 60, 'T3', 'Căn D', 'chậu bếp D', 'RUA-D-BEP'),
    ('LK3-05', (5.25, -4.72), 60, 'T3', 'Căn D', 'máy giặt D', 'RUA-D-MG'),
    ('LK3-06', (0.28, -4.83), 75, 'T3', 'Căn D', 'thông hơi TH2 (hộp S-AD) – SÁT DẦM D5/1*', 'TH2'),
    ('LK3-07', (6.31, -8.60), 110, 'T3', 'Căn E', 'bồn cầu E', 'XI-E'),
    ('LK3-08', (5.60, -9.50), 90, 'T3', 'Căn E', 'phễu sen E', 'RUA-E-SEN'),
    ('LK3-09', (6.40, -8.40), 60, 'T3', 'Căn E', 'lavabo E (dời về y −8,40)', 'RUA-E-LAV'),
    ('LK3-10', (4.85, -8.40), 60, 'T3', 'Căn E', 'chậu bếp E', 'RUA-E-BEP'),
    ('LK3-11', (4.85, -9.50), 60, 'T3', 'Căn E', 'máy giặt E', 'RUA-E-MG'),
    ('LK3-12', (10.55, -9.55), 60, 'T3', 'Căn G', 'chậu bếp G (tấm ALC)', 'RUA-G-BEP'),
    ('LK3-13', (9.95, -9.55), 60, 'T3', 'Căn G', 'máy giặt G (tấm ALC)', 'RUA-G-MG'),
    ('LK3-14', (7.20, -9.45), 110, 'T3', 'Căn G', 'bồn cầu G (đáy sê nô)', 'XI-G'),
    ('LK3-15', (7.15, -8.70), 90, 'T3', 'Căn G', 'phễu sen G (đáy sê nô)', 'RUA-G-SEN'),
    ('LK3-16', (7.65, -9.55), 60, 'T3', 'Căn G', 'lavabo G (đáy sê nô, dời về x 7,65)', 'RUA-G-LAV'),
    ('LK3-17', (7.50, -9.64), 75, 'T3', 'Căn G', 'thông hơi TH3 (đáy sê nô)', 'TH3'),
    ('LK3-18', S1, 110, 'T3', 'Khu chung', 'thông hơi TH1 (mở rộng lỗ hộp gen cũ)', 'TH1'),
    ('LK3-19', (15.60, -9.55), 60, 'T3', 'Khu chung', 'phễu ban công T3 (tấm ALC)', 'RUA-BC-T3'),
    ('LK3-20', (15.55, -4.45), 60, 'T3', 'Khu chung', 'phễu hành lang T3 (tấm ALC)', 'RUA-HL-T3'),
]
for k, xy, d, fl, flat, what, pipe in CORES:
    zc = 3.55 if fl == 'T2' else 7.15
    add(k, 'point', 'lo_khoan_san', fl, flat, [[*xy, zc]], d, f'Lõi khoan sàn Ø{d} – {what}', [pipe],
        'Khoan rút lõi (scan thép trước), cổ ống chống thấm + vữa không co ngót; KS kết cấu duyệt danh sách lỗ.'
        + (' Sàn ALC: khoan theo hướng dẫn NSX, không cắt mép tấm.' if 'ALC' in what else ''),
        unc=('SÁT DẦM' in what))

# ---------- shafts (hop_gen) + service ceilings (tran_tha) + access hatches -------------------
for k, b, fl, flat, lab, conn, note in [
        ('HG-K1-T1', [[0.15, -9.80, 0.0], [0.75, -9.50, 3.50]], 'T1', 'Khu chung', 'Hộp gen K1 T1 0,60×0,30 (WC1)', ['thoat-42', 'K1-S1', 'K1-G1'],
         'Mở rộng hộp T1-E19 cũ; dùng chung ống bơm CB, cấp T1 (hệ cấp).'),
        ('HG-K1-T2', [[0.15, -9.85, 3.60], [0.60, -9.55, 7.10]], 'T2', 'Căn B', 'Hộp gen K1 T2 0,45×0,30 (WC B)', ['thoat-43', 'TH1'],
         'HG-BE mở rộng; chỉ ống thông hơi TH1 + ống khô (CB, cấp, gas B). Bình nóng lạnh B dời ≈ 0,1 m.'),
        ('HG-K1-T3', [[0.125, -9.875, 7.20], [0.55, -9.60, 10.85]], 'T3', 'Căn E', 'Hộp gen K1 T3 0,43×0,28 (góc PN E)', ['TH1'],
         'Chỉ ống khô + thông hơi TH1; không có ống thoát nước.'),
        ('HG-K2-T2', [[0.15, -4.24, 3.60], [0.60, -3.99, 7.10]], 'T2', 'Căn A', 'Hộp gen K2 (HG-AD) 0,45×0,25 (WC A)', ['K2-S2', 'K2-G2'], ''),
        ('HG-K2-T3', [[0.125, -4.95, 7.20], [0.33, -4.70, 10.85]], 'T3', 'Căn D', 'Hộp S-AD 0,20×0,25 (WC D)', ['TH2'], 'Thông hơi TH2 + cấp A/D + gas A.'),
        ('HG-K3-T1', [[6.90, -9.80, 2.80], [7.40, -9.48, 3.50]], 'T1', 'Khu chung', 'Hộp trần K3 (góc phòng ăn T1)', ['K3-S3', 'K3-G3'], 'Chỉ hộp trần, chân ống rơi rẽ ngang.'),
        ('HG-K3-T2', [[6.90, -9.80, 3.60], [7.40, -9.48, 6.85]], 'T2', 'Văn phòng', 'Hộp gen K3 0,50×0,32 (WC VP)', ['K3-S3', 'K3-G3'], 'Chỗ ống C1 + TM 2/A cũ.'),
        ('HG-K3-T3', [[7.44, -9.875, 7.20], [7.68, -9.58, 9.80]], 'T3', 'Căn G', 'Hộp K3 T3 0,24×0,30 (WC G)', ['TH3'], 'Thông hơi TH3 + cấp VP.')]:
    add(k, 'box', 'hop_gen', fl, flat, b, None, lab, conn, note + ' Hộp dùng chung với hệ cấp nước / gas (khái niệm).')
for k, (x0, y0, x1, y1), z, fl, flat, lab in [
        ('TT-T1-WC1', (0.15, -9.80, 2.77, -8.20), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 WC1'),
        ('TT-T1-BEP', (2.87, -9.80, 6.88, -9.15), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 dải bếp T1'),
        ('TT-T1-HL', (6.40, -8.20, 6.85, -4.00), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 dải hành lang'),
        ('TT-T1-GS', (0.15, -5.00, 1.72, -4.00), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 giặt–sấy'),
        ('TT-T1-SS', (0.15, -8.10, 0.80, -5.00), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 dải sân sau'),
        ('TT-T1-PA', (6.875, -9.80, 7.60, -7.40), 2.80, 'T1', 'Nhà chủ', 'Trần thả +2,80 dải phòng ăn sát trục 2'),
        ('TT-T2-WCA', (0.15, -5.00, 2.75, -3.89), 6.50, 'T2', 'Căn A', 'Trần thả +6,50 WC A'),
        ('TT-T2-BEPA', (2.85, -4.97, 6.67, -4.55), 6.50, 'T2', 'Căn A', 'Trần thả +6,50 dải bếp A'),
        ('TT-T2-BEPB', (3.60, -9.80, 6.70, -8.30), 6.50, 'T2', 'Căn B', 'Trần thả +6,50 bếp B'),
        ('TT-T2-WCVP', (6.80, -9.85, 8.03, -7.35), 6.50, 'T2', 'Văn phòng', 'Trần thả +6,50 WC VP')]:
    add(k, 'box', 'tran_tha', fl, flat, [[x0, y0, z - 0.02], [x1, y1, z]], None, lab, [],
        'Vùng trần thả che ống thoát (theo khái niệm). Không có ống thoát nào trên trần phòng ngủ T1 (PN1, PN2, PN3) và T2 (PN A, PN B).')
for k, xy, z, fl, flat, lab in [
        ('NT-T1-WC1', (0.95, -9.35), 2.80, 'T1', 'Nhà chủ', 'Nắp thăm trần 450×450 WC1 (chân K1, cuối C-A/C-1)'),
        ('NT-T1-GS', (0.70, -4.35), 2.80, 'T1', 'Nhà chủ', 'Nắp thăm trần giặt–sấy (chân K2)'),
        ('NT-T1-PA', (7.20, -9.15), 2.80, 'T1', 'Nhà chủ', 'Nắp thăm trần phòng ăn (chân K3)'),
        ('NT-T1-BEP', (2.20, -9.50), 2.80, 'T1', 'Nhà chủ', 'Nắp thăm trần bếp T1 (giữa C-A)'),
        ('NT-T1-HL', (6.62, -4.45), 2.80, 'T1', 'Nhà chủ', 'Nắp thăm trần hành lang (đầu nhánh bếp A)'),
        ('NT-T2-WCA', (0.65, -4.35), 6.50, 'T2', 'Căn A', 'Nắp thăm trần WC A (đầu K2)'),
        ('NT-T2-BEPA', (5.10, -4.76), 6.50, 'T2', 'Căn A', 'Nắp thăm trần bếp A (đầu T3D-RUA)'),
        ('NT-T2-BEPB', (4.90, -8.75), 6.50, 'T2', 'Căn B', 'Nắp thăm trần bếp B (đầu T3E-RUA)'),
        ('NT-T2-WCVP', (7.35, -9.15), 6.50, 'T2', 'Văn phòng', 'Nắp thăm trần WC VP (đầu K3)'),
        ('NT-T2-VP', (10.40, -9.30), 6.60, 'T2', 'Văn phòng', 'Nắp thăm trần VP (đầu T3G-BEP)')]:
    add(k, 'box', 'nap_tham_tran', fl, flat, [[xy[0] - 0.225, xy[1] - 0.225, z - 0.03], [xy[0] + 0.225, xy[1] + 0.225, z]], None, lab, [],
        'Nắp thăm 450×450 để thông tắc / kiểm tra mối nối.')

# ---------- rain: gutters, outlets, downpipes, feet, yard gullies -----------------------------
MS_B, MT_B, MD_B = 10.533, 10.486, 10.858        # gutter bottoms in scene (MANG-SAU / TRUOC / D)
DPS = {'DP-SAU-1': ((-0.30, -0.22), MS_B, 'MANG-SAU'), 'DP-SAU-2': ((-0.30, -9.60), MS_B, 'MANG-SAU'),
       'DP-TRUOC-1': ((16.325, -9.90), MT_B, 'MANG-TRUOC'), 'DP-TRUOC-2': ((16.325, -4.05), MT_B, 'MANG-TRUOC'),
       'DP-D': ((9.31, -0.30), MD_B, 'MANG-D')}
add('MX-SAU-1', 'pipe', 'mang_xoi', 'MAI', 'Khu chung', [[-0.30, -4.91, MS_B + 0.005 * 4.69], [-0.30, -0.22, MS_B]], None,
    'Máng sau (nửa C) dốc 0,5 % → DP-SAU-1', ['MANG-SAU', 'CT-SAU-1'], 'Máng tôn/inox 200 × 250 của mô hình; điểm cao giữa máng y −4,91.')
add('MX-SAU-2', 'pipe', 'mang_xoi', 'MAI', 'Khu chung', [[-0.30, -4.91, MS_B + 0.005 * 4.69], [-0.30, -9.60, MS_B]], None,
    'Máng sau (nửa A) dốc 0,5 % → DP-SAU-2', ['MANG-SAU', 'CT-SAU-2'], '')
add('MX-TRUOC-1', 'pipe', 'mang_xoi', 'MAI', 'Khu chung', [[16.325, -6.975, MT_B + 0.005 * 2.925], [16.325, -9.90, MT_B]], None,
    'Máng trước (nửa A) dốc 0,5 % → DP-TRUOC-1', ['MANG-TRUOC', 'CT-TRUOC-1'], '')
add('MX-TRUOC-2', 'pipe', 'mang_xoi', 'MAI', 'Khu chung', [[16.325, -6.975, MT_B + 0.005 * 2.925], [16.325, -4.05, MT_B]], None,
    'Máng trước (nửa B) dốc 0,5 % → DP-TRUOC-2', ['MANG-TRUOC', 'CT-TRUOC-2'], '')
add('MX-D', 'pipe', 'mang_xoi', 'MAI', 'Khu chung', [[9.31, -3.75, MD_B + 0.005 * 3.45], [9.31, -0.30, MD_B]], None,
    'Máng mái D dốc 0,5 % → DP-D', ['MANG-D', 'CT-D'], '')
for k, (xy, zb, g) in DPS.items():
    ck = 'CT-' + k[3:]
    add(ck, 'point', 'cau_thu_mai', 'MAI', 'Khu chung', [[*xy, zb]], 90, f'Phễu thu máng + cầu chắn rác {k}', [g, k], 'Phễu thu có cầu chắn rác inox, cổ Ø90.')
add('DP-SAU-1', 'riser', 'ong_thoat_mua', 'MAI', 'Khu chung', [[-0.30, -0.22, -0.25], [-0.30, -0.22, MS_B]], 90,
    'Ống đứng thoát mưa DP-SAU-1 uPVC Ø90 (ốp mặt ngoài tường hậu)', ['CT-SAU-1', 'DPF-SAU-1', 'DP-SAU-1'],
    'Mô hình đặt y −0,40 – ngay trước ô thoáng S5a của T1 (y −0,9…−0,3) → dời về y −0,22. Nằm ngoài ranh x 0 (như diềm mái) – chờ chủ nhà/phường.', unc=True)
add('DP-SAU-2', 'riser', 'ong_thoat_mua', 'MAI', 'Khu chung', [[-0.30, -9.60, -0.25], [-0.30, -9.60, MS_B]], 90,
    'Ống đứng thoát mưa DP-SAU-2 uPVC Ø90 (ốp mặt ngoài tường hậu)', ['CT-SAU-2', 'DPF-SAU-2', 'DP-SAU-2'], 'Ngoài ranh x 0 – chờ chủ nhà/phường.', unc=True)
add('DP-TRUOC-1', 'riser', 'ong_thoat_mua', 'MAI', 'Khu chung', [[16.325, -9.90, -0.35], [16.325, -9.90, MT_B]], 90,
    'Ống đứng thoát mưa DP-TRUOC-1 uPVC Ø90', ['CT-TRUOC-1', 'DPF-TRUOC-1', 'DP-TRUOC-1'],
    'Mô hình đặt (16,325; −9,805): cắt vào chiếu rẻ quạt thang sắt (y ≥ −9,79 trong x 15,91–16,79) → dời về y −9,90 (giữa thang và ranh A).')
add('DP-TRUOC-2', 'riser', 'ong_thoat_mua', 'MAI', 'Khu chung', [[16.325, -4.05, -0.35], [16.325, -4.05, MT_B]], 90,
    'Ống đứng thoát mưa DP-TRUOC-2 uPVC Ø90', ['CT-TRUOC-2', 'DPF-TRUOC-2', 'RUA-HL-T3', 'NN-SV', 'DP-TRUOC-2'],
    'Nhận thêm phễu hành lang T3 (+6,80) và nước ngưng máy lạnh server (+9,5).')
add('DP-D', 'riser', 'ong_thoat_mua', 'MAI', 'Khu chung', [[9.31, -0.30, 3.75], [9.31, -0.30, MD_B]], 90,
    'Ống đứng thoát mưa DP-D uPVC Ø90 (mái hộp kính D)', ['CT-D', 'DPF-D', 'DP-D'], 'Bản v5 dừng ở +3,60 trên mái kính PK → nối tiếp DPF-D.')
add('DPF-SAU-1', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', [[-0.30, -0.22, -0.25], [-0.55, -0.80, -0.28], [-0.90, -1.10, -0.32]], 90,
    'Chân DP-SAU-1 → mương sau uPVC Ø90', ['DP-SAU-1', 'thoat-21'], 'Cao độ đất ngoài tường hậu chưa đo – giả định −0,25.', unc=True)
add('DPF-SAU-2', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', [[-0.30, -9.60, -0.25], [-0.60, -8.90, -0.28], [-0.90, -8.30, -0.32]], 90,
    'Chân DP-SAU-2 → mương sau uPVC Ø90', ['DP-SAU-2', 'thoat-21'], '', unc=True)
add('DPF-TRUOC-1', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', [[16.325, -9.90, -0.35], [16.45, -9.62, -0.55]], 90,
    'Chân DP-TRUOC-1 → hố thu HT-1', ['DP-TRUOC-1', 'HT-1'], '')
add('DPF-TRUOC-2', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', [[16.325, -4.05, -0.35], [16.40, -3.85, -0.55]], 90,
    'Chân DP-TRUOC-2 → hố thu HT-2', ['DP-TRUOC-2', 'HT-2'], 'Hố thu dời lên phía bắc (y −3,85) để cách cáp điện ngầm E-SUB (đi về R-NGOAI) ≥ 0,25 m.')
add('DPF-D', 'pipe', 'ong_thoat_mua', 'T2', 'Khu chung', [[9.31, -0.30, 3.75], [9.31, -0.12, 3.745], [11.30, -0.12, 3.65], [11.30, -0.12, -0.35]], 90,
    'Nối dài DP-D Ø90: trên đỉnh dầm D2/C dọc ranh C → xuống bồn cây ranh đông', ['DP-D', 'GT-D'],
    'Đi trên đỉnh dầm D2/C (y −0,12, đáy ống +3,75→+3,65) qua đỉnh cột 3/C, ngoài mép mái kính (x 11,30) xuống; không đi trong phòng khách T1.')
add('HT-1', 'box', 'ho_thu', 'SITE', 'Khu chung', [[16.30, -9.77, -0.95], [16.60, -9.47, -0.60]], None,
    'Hố thu nước mưa HT-1 300×300 (dưới chiếu thang)', ['DPF-TRUOC-1', 'TM4A-NGAM', 'FM-1'], 'Nắp gang/composite có song chắn; nhận cả nước mặt sân.')
add('HT-2', 'box', 'ho_thu', 'SITE', 'Khu chung', [[16.25, -4.00, -0.95], [16.55, -3.70, -0.60]], None,
    'Hố thu nước mưa HT-2 300×300', ['DPF-TRUOC-2', 'FM-2'], '')
add('GT-D', 'box', 'gieng_tham', 'SITE', 'Khu chung', [[11.15, -0.45, -1.30], [11.55, -0.05, -0.60]], None,
    'Giếng thấm sỏi 0,4×0,4×0,7 trong bồn cây ranh đông (mái D 9,5 m²)', ['DPF-D'],
    'Mái D nhỏ (0,47 l/s): xả vào giếng thấm trong bồn cây, tràn ra mặt sân; hoặc nối ống ngầm về HT-2 nếu chủ nhà muốn.', unc=True)
add('TM4A-NGAM', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', [[15.161, -9.904, -0.35], [15.161, -9.904, -0.75], [15.70, -9.62, -0.78], [16.45, -9.62, -0.80]], 110,
    'Chân TM 4/A (cũ) → HT-1 uPVC Ø110', ['thoat-37', 'HT-1'], 'HS2023 không vẽ điểm xả chân TM 4/A – phải dò; tránh móng cột 4/A, BT-16.2/A, trụ thang TH3.', unc=True)
add('FM-1', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', run([(16.45, -9.62), (19.40, -9.62), (19.60, -7.00), (20.40, -6.75)], -0.93, 0.012), 110,
    'Ống mưa ngầm sân trước FM-1 uPVC Ø110 i=1,2% → cống đường (qua cửa ngõ)', ['HT-1', 'cống khu đô thị'],
    'Đi dưới thang sắt (giữa thang và ranh A), lên cửa ngõ (y −6,75) ra vỉa hè; xin đấu nối cống khu đô thị. Phải dò móng trụ thang TH4, tường rào.', unc=True)
add('FM-2', 'pipe', 'ong_thoat_mua', 'SITE', 'Khu chung', run([(16.40, -3.85), (20.40, -3.85)], -0.90, 0.012), 110,
    'Ống mưa ngầm sân trước FM-2 uPVC Ø110 i=1,2% → cống đường (dưới cổng chính)', ['HT-2', 'cống khu đô thị'],
    'Tách khỏi FM-1 để KHÔNG cắt cáp ngầm 3 pha E-SUB (TCT → R-NGOAI); phía bắc cáp. Xin đấu nối hoặc giếng thấm.', unc=True)

# ---------- T2 walkway / T3 balcony + corridor drains -----------------------------------------
add('PT-BC-T3', 'point', 'cau_thu_mai', 'T3', 'Khu chung', [[15.60, -9.55, T3F]], 60, 'Phễu thu ban công T3 Ø60 (cầu chắn rác)', ['RUA-BC-T3'],
    'Khái niệm đặt (15,7; −9,7) – ngay trên console thép CS-A (y −9,83…−9,73) → dời về (15,60; −9,55).')
add('RUA-BC-T3', 'pipe', 'ong_thoat_mua', 'T3', 'Khu chung',
    [[15.60, -9.55, T3F], [15.60, -9.55, 6.82], [15.20, -9.86, 6.80], [15.20, -9.86, 3.65], [15.161, -9.904, 3.62]], 60,
    'Ống thoát ban công T3 uPVC Ø60 → TM 4/A', ['PT-BC-T3', 'thoat-37'],
    'Dưới sàn ALC (đỉnh ống +6,86 < đáy console CS-A +6,90) → ống đứng góc lối đi T2 (x 15,20, cạnh cột 4/A, cách con tiện lan can 0,03) → nối Y vào đầu TM 4/A sát sàn T2 (+3,62, dưới chân con tiện +3,70). '
    'Lưu ý: TM 4/A cũ (15,161; −9,904) trùng chân con tiện đầu tiên của lan can LC-T2-2 → dời con tiện ≈ 3 cm khi làm lan can.')
add('PT-HL-T3', 'point', 'cau_thu_mai', 'T3', 'Khu chung', [[15.55, -4.45, T3F]], 60, 'Phễu thu hành lang T3 Ø60', ['RUA-HL-T3'],
    'Bổ sung: hành lang T3 dài 7 m + ban công 5,7 m nếu chỉ dốc về 1 phễu ở ban công phải cán chênh ≈ 0,13 m trên sàn ALC.')
add('RUA-HL-T3', 'pipe', 'ong_thoat_mua', 'T3', 'Khu chung',
    [[15.55, -4.45, T3F], [15.55, -4.45, 6.84], [16.10, -4.45, 6.82], [16.325, -4.05, 6.80]], 60,
    'Ống thoát hành lang T3 uPVC Ø60 → DP-TRUOC-2', ['PT-HL-T3', 'DP-TRUOC-2'], 'Dưới dầm biên DB2 (+6,95), cách trục cáp R-NGOAI ≥ 0,25 m.')
add('PT-LD-T2', 'point', 'cau_thu_mai', 'T2', 'Khu chung', [[15.40, -9.80, T2F]], 60, 'Phễu thu lối đi T2 trước VP Ø60', ['RUA-LD-T2'],
    'Thay phễu cũ thoat-33 (nay nằm trong phòng họp VP).')
add('RUA-LD-T2', 'pipe', 'ong_thoat_mua', 'T2', 'Khu chung', [[15.40, -9.80, T2F], [15.40, -9.80, 3.35], [15.18, -9.90, 3.32]], 60,
    'Ống thoát lối đi T2 Ø60 → TM 4/A (dưới sàn T2)', ['PT-LD-T2', 'thoat-37'], 'Dưới sàn console S-T2-BC (ngoài nhà).')

# ---------- tank overflow ----------------------------------------------------------------------
add('TRAN-BON', 'pipe', 'ong_tran_bon', 'MAI', 'Khu chung', [[0.30, -7.50, 13.05], [0.30, -7.50, 11.08], [-0.30, -7.50, 11.00], [-0.30, -7.50, 10.70]], 34,
    'Ống tràn + xả cặn bồn 1 500 L Ø34 → máng sau', ['BON-1500L', 'MX-SAU-2'],
    'Ống tràn (miệng +13,05) + van xả cặn đáy bồn gom chung, đi trên mặt mái, xả vào máng sau; lưới chắn côn trùng đầu tràn.', unc=True)

# ---------- AC condensate (ống nước ngưng) -----------------------------------------------------
SN = 0.012   # dốc ống nước ngưng dùng 1,2 % (≥ 1 %)


def nn(xy, z0, tail=()):
    """gravity condensate line: horizontal path xy (first = unit outlet) from z0 at SN, then tail points [x,y,z]."""
    acc = 0.0
    out = [[xy[0][0], xy[0][1], z0]]
    for i in range(1, len(xy)):
        acc += dist(xy[i - 1], xy[i])
        out.append([xy[i][0], xy[i][1], R3(z0 - SN * acc)])
    return out + [list(t) for t in tail]


NN = [
    ('NN-A', 'T2', 'Căn A', nn([(3.97, -1.72), (3.91, -1.72), (3.91, -0.25), (3.96, -0.08), (6.60, -0.08), (6.66, -0.23), (6.95, -0.23)], 5.86,
                               [(6.993, -0.20, 5.78)]),
     27, 'Ống nước ngưng căn A uPVC Ø27 i=1,2% → ống TM 2/C cũ (dùng lại)', ['A-ML-khach', 'NN-A2', 'thoat-34'],
     'Âm tường T2-W06 lên phía ranh C, âm tường T2-W02 (không có cửa), vòng mặt nam cột 2/C trong nẹp rồi nối Y vào thân ống TM D60 2/C cũ (thoat-34) ở +5,78. '
     'Không đi được về WC A / bếp A bằng tự chảy: phải qua đầu cửa PN A (đỉnh cửa +5,80, lanh tô tới ≈ +5,95, dàn lạnh đáy +5,85). '
     'Cần dò chân TM 2/C ở T1 (HS2023 không vẽ điểm xả); nếu không dùng được → bơm nước ngưng mini theo tuyến gas A về xi phông lavabo A.'),
    ('NN-A2', 'T2', 'Căn A', nn([(3.85, -2.42), (3.91, -2.42)], 5.885), 21, 'Nước ngưng A-ML-ngủ Ø21', ['A-ML-ngu', 'NN-A'], ''),
    ('NN-B', 'T2', 'Căn B', nn([(1.37, -7.88), (1.37, -7.95), (0.75, -7.95), (0.75, -8.03)], 5.86, [(0.75, -8.03, 4.10), (0.45, -8.10, 4.05)]),
     27, 'Ống nước ngưng B-ML-ngủ uPVC Ø27 → xi phông lavabo B', ['B-ML-ngu', 'XP-B-LAV', 'B-lavabo'],
     'Đầu trái dàn lạnh nằm trên WC B (x < 1,80): xuyên tường T2-W14a (ô cửa cũ đã xây bịt) sang WC B, âm tường xuống xi phông lavabo B; không qua cửa nào.'),
    ('NN-B2', 'T2', 'Căn B', [[3.97, -6.20, 5.95], [3.97, -6.20, 6.70], [3.95, -7.95, 6.70], [2.90, -8.57, 6.69], [2.90, -9.87, 6.68],
                              [2.90, -9.87, 4.10], [2.90, -9.60, 4.05]],
     16, 'Ống nước ngưng B-ML-khách (bơm mini) Ø16 → xi phông chậu bếp B', ['B-ML-khach', 'BM-B', 'B-chau'],
     'Tự chảy không được (đường âm tường phải qua 2 cửa PN B ở +5,80). Bơm nước ngưng mini trong dàn lạnh, ống đẩy lên trần đi cùng tuyến gas B (khái niệm G-B) '
     'trên bếp B, xuống âm tường trục A tại x 2,90 vào xi phông chậu B (khái niệm: "xi phông chậu bếp B").'),
    ('NN-VP', 'T2', 'Văn phòng', [[13.50, -7.50, 6.86], [8.20, -7.50, 6.796], [6.85, -7.50, 6.780], [6.78, -7.70, 6.777], [6.78, -7.70, 4.10],
                                  [7.05, -7.80, 4.05]],
     27, 'Ống nước ngưng VP uPVC Ø27 i=1,2% → xi phông lavabo VP', ['VP-ML-2', 'NN-VP1', 'XP-VP-LAV', 'VP-lavabo'],
     'Cassette có bơm sẵn đẩy lên +6,86; ống trong trần VP dưới dầm thép (≥ +6,90) → qua vách ALC trên cửa WC VP → âm tường T2-W18a xuống lavabo VP. '
     'Phải luồn qua vách kính phòng họp T2-W23 ở +6,84: thay phần kính trên trần thả (+6,60…+6,87) bằng tấm bịt.'),
    ('NN-VP1', 'T2', 'Văn phòng', [[9.90, -7.50, 6.62], [9.90, -7.50, 6.84]], 21, 'Nước ngưng VP-ML-1 (bơm sẵn trong cassette) Ø21', ['VP-ML-1', 'NN-VP'], ''),
    ('NN-D', 'T3', 'Căn D', nn([(4.07, -1.75), (3.91, -1.75), (3.91, -3.50), (2.42, -3.50), (2.42, -4.85)], 9.62, [(2.42, -4.85, 7.85), (1.88, -4.75, 7.65)]),
     27, 'Ống nước ngưng căn D uPVC Ø27 i=1,2% → xi phông lavabo D', ['D-ML-khach', 'NN-D2', 'XP-D-LAV', 'D-lavabo'],
     'Âm tường ALC T3-W21 → T3-W22 → T3-W28, đi trên lanh tô cửa PN D và WC D (đỉnh cửa +9,40) → lavabo D. Khái niệm ghi chậu bếp D: không có tường dẫn tới chậu.'),
    ('NN-D2', 'T3', 'Căn D', nn([(3.85, -2.15), (3.91, -2.15)], 9.625), 21, 'Nước ngưng D-ML-ngủ Ø21', ['D-ML-ngu', 'NN-D'], ''),
    ('NN-E', 'T3', 'Căn E', nn([(2.15, -7.22), (2.15, -7.30), (3.56, -7.30), (5.21, -7.30), (5.21, -8.30)], 9.62, [(5.21, -8.30, 7.85), (4.88, -8.35, 7.65)]),
     27, 'Ống nước ngưng căn E uPVC Ø27 i=1,2% → xi phông chậu bếp E', ['E-ML-khach', 'NN-E2', 'BM-E', 'E-chau'],
     'Âm tường T3-W23/W24 (trên lanh tô cửa PN E, bếp E) → T3-W30 → chậu bếp E.'),
    ('NN-E2', 'T3', 'Căn E', nn([(3.50, -8.25), (3.56, -8.25), (3.56, -7.30)], 9.64), 21, 'Nước ngưng E-ML-ngủ Ø21', ['E-ML-ngu', 'NN-E'], ''),
    ('NN-G', 'T3', 'Căn G', nn([(11.98, -7.75), (12.03, -7.75), (12.03, -9.90), (10.60, -9.90)], 9.62, [(10.60, -9.90, 7.85), (10.60, -9.53, 7.65)]),
     27, 'Ống nước ngưng căn G uPVC Ø27 i=1,2% → xi phông chậu bếp G', ['G-ML-khach', 'NN-G2', 'BM-G', 'G-chau-rua'],
     'Âm tường T3-W26 → T3-W02 (tường ranh A, không có ô cửa) → chậu bếp G.'),
    ('NN-G2', 'T3', 'Căn G', nn([(12.08, -8.25), (12.03, -8.25)], 9.62), 21, 'Nước ngưng G-ML-ngủ Ø21', ['G-ML-ngu', 'NN-G'], ''),
    ('NN-SV', 'T3', 'Khu chung', nn([(8.75, -5.10), (8.75, -4.90), (15.90, -4.90), (16.325, -4.05)], 9.64),
     21, 'Ống nước ngưng máy lạnh server Ø21 i=1,2% → DP-TRUOC-2', ['SV-ML', 'DP-TRUOC-2'],
     'Xuyên T3-W19 ra hành lang ngay tại máy, đi nổi trong nẹp sát trần (+9,64 → +9,53, trên đầu cửa sổ WG-PK +9,50 và cửa +9,40) → ống mưa DP-TRUOC-2. Không đi trong phòng server.'),
]
for k, fl, flat, pts, d, lab, conn, note in NN:
    add(k, 'pipe', 'ong_nuoc_ngung', fl, flat, pts, d, lab, conn, note)

# ---------- 2023 items to remove / cap -----------------------------------------------------------
for k, oid, pt, lab, note in [
        ('BIT-24', 'thoat-24', (0.478, -8.351, 3.60), 'Bỏ nhánh lavabo WC3 cũ (thoat-24)', 'WC3 2023 bỏ; tháo ống trần T1, bịt lỗ sàn.'),
        ('BIT-25', 'thoat-25', (0.609, -9.147, 3.60), 'Bỏ nhánh bồn cầu WC3 cũ (thoat-25)', ''),
        ('BIT-26', 'thoat-26', (0.59, -9.833, 3.60), 'Bỏ nhánh phễu WC3 cũ (thoat-26/27)', 'Gồm phễu thoat-27.'),
        ('BIT-28', 'thoat-28', (1.395, -9.454, 3.60), 'Bịt phễu thu WC3 cũ (thoat-28)', 'Nằm gần lõi bồn cầu B mới (1,40; −9,45) – khoan lõi mới, bịt phần thừa.'),
        ('BIT-41', 'thoat-41', (0.372, -9.858, 3.50), 'Tháo đoạn TM D60 1*/A trong hộp K1 (thoat-41)', 'Mái cũ thành sàn T3 → hết nhận mưa; tháo đoạn trong hộp để lấy chỗ, bịt chân.'),
        ('BIT-35', 'thoat-35', (6.993, -9.862, 6.95), 'Tháo TM D60 2/A (thoat-35)', 'Nằm trong hộp K3 – dùng lại lỗ sê nô/sàn.'),
        ('BIT-34', 'thoat-34', (6.993, -0.152, 6.95), 'Bịt đầu trên TM D60 2/C (thoat-34) trong lớp lấp sê nô', 'Hết nhận mưa; THÂN ỐNG dùng lại làm ống đứng nước ngưng căn A (NN-A) nếu dò được chân ống.'),
        ('BIT-29', 'thoat-29', (7.823, -0.365, 3.60), 'Bịt phễu sân thượng cũ (thoat-29, nay trong khách A)', ''),
        ('BIT-31', 'thoat-31', (14.728, -5.297, 3.60), 'Bịt phễu cũ trong phòng họp (thoat-31)', ''),
        ('BIT-33', 'thoat-33', (14.728, -9.627, 3.60), 'Bịt phễu cũ trong phòng họp (thoat-33)', 'Thay bằng phễu lối đi PT-LD-T2.'),
        ('BIT-36', 'thoat-36', (14.927, -5.314, 3.60), 'Bịt miệng TM 4/B trong phòng họp (thoat-36)', 'Giữ thân ống cho phễu lối đi thoat-32 nếu dò được đường nối dưới sàn.')]:
    flb = 'T3' if pt[2] > 6.0 else 'T2'
    add(k, 'point', 'bit_ong', flb, 'Khu chung', [list(pt)], None, lab, [oid], note)

# ============================================================================== resolve ids
for n, it in enumerate(ITEMS, 1):
    it['id'] = f'dx-thoat-{n}'
idmap = {it['ref']: it['id'] for it in ITEMS}
for it in ITEMS:
    it['connects_to'] = [idmap.get(c, c) for c in it['connects_to']]

# ============================================================================== calculations
def manning_half(d_out, wall, s, n=0.010):
    D = (d_out - 2 * wall) / 1000.0
    A = math.pi * D * D / 8
    R = D / 4
    return 1000 * A * (1 / n) * R ** (2 / 3) * s ** 0.5


DU = {'xi': 2.5, 'lav': 0.5, 'sen': 0.6, 'bep': 0.8, 'mg': 0.8}   # EN 12056-2 hệ I (l/s) – tham khảo
flats_T23 = ['A', 'B', 'VP', 'D', 'E', 'G']
fix = {'A': ['xi', 'lav', 'sen', 'bep'], 'B': ['xi', 'lav', 'sen', 'bep', 'mg'], 'VP': ['xi', 'lav', 'sen'],
       'D': ['xi', 'lav', 'sen', 'bep', 'mg'], 'E': ['xi', 'lav', 'sen', 'bep', 'mg'], 'G': ['xi', 'lav', 'sen', 'bep', 'mg']}


def qww(fl_list, kinds, K=0.5):
    du = [DU[k] for f in fl_list for k in fix[f] if k in kinds]
    if not du:
        return 0, 0
    q = K * math.sqrt(sum(du))
    return round(sum(du), 1), round(max(q, max(du)), 2)


soil = {'K1-S1 (A,B,VP,D,E,G)': qww(flats_T23, {'xi'}), 'K2-S2 (D)': qww(['D'], {'xi'}), 'K3-S3 (E,G,VP)': qww(['E', 'G', 'VP'], {'xi'}),
        'C-A-XI (B,VP,E,G)': qww(['B', 'VP', 'E', 'G'], {'xi'}), 'C-1-XI (A,D)': qww(['A', 'D'], {'xi'})}
greyk = {'lav', 'sen', 'bep', 'mg'}
grey = {'K1-G1 (6 căn)': qww(flats_T23, greyk), 'K2-G2 (D)': qww(['D'], greyk), 'K3-G3 (E,G,VP)': qww(['E', 'G', 'VP'], greyk),
        'C-A-RUA (A bếp,B,VP,E,G)': qww(['B', 'VP', 'E', 'G'], greyk), 'C-1-RUA (A WC, D)': qww(['A', 'D'], greyk)}
cap = {'Ø110 i=2%': round(manning_half(110, 3.2, 0.02), 2), 'Ø110 i=1,2%': round(manning_half(110, 3.2, 0.012), 2),
       'Ø90 i=2%': round(manning_half(90, 2.9, 0.02), 2), 'Ø90 i=1,5%': round(manning_half(90, 2.9, 0.015), 2),
       'Ø60 i=2,5%': round(manning_half(60, 2.0, 0.025), 2), 'Ø110 ngầm i=2%': round(manning_half(110, 3.2, 0.02), 2)}


def roof_q(F, q=500):
    return round(F * q / 10000, 2)


def downpipe_cap(d_mm, f=0.33, kb=0.25):
    """EN 12056-3 công thức Wyly–Eaton cho ống đứng mưa, f = hệ số đầy."""
    return round(2.5e-4 * kb ** (-0.167) * d_mm ** (8 / 3) * f ** (5 / 3), 1)


def gutter_cap(w, h, s, n=0.013):
    A = w * h
    P = w + 2 * h
    return round(1000 * A * (1 / n) * (A / P) ** (2 / 3) * s ** 0.5, 1)


sep = C['drainage']['septic_check']

calc = {
    'phuong_phap': 'Lưu lượng: phương pháp đương lượng thoát nước EN 12056-2 (hệ I, K = 0,5 nhà ở) dùng để kiểm; '
                   'KS M&E đối chiếu TCVN 4474:1987 (q_th = q_c + q_dc,max, q_dc,max bồn cầu 1,4–1,6 l/s). Sức chuyển ống ngang: Manning n = 0,010 (uPVC), đầy 1/2.',
    'luu_luong_xi_l_s': {k: {'tong_DU': v[0], 'q_l_s': v[1]} for k, v in soil.items()},
    'luu_luong_xam_l_s': {k: {'tong_DU': v[0], 'q_l_s': v[1]} for k, v in grey.items()},
    'suc_chuyen_ong_dung_l_s': {'Ø110 (DN100) nối 45°': '4,3 (TCVN 4474 – theo khái niệm) / 5,2 (EN 12056-2 bảng 11, chếch)',
                                'Ø110 nối 90°': '3,2', 'Ø90 (DN80) nối 45°': '≈ 2,6 (EN 12056-2)', 'Ø60 (DN50)': '≈ 0,7 – D60 cũ không đủ cho 6 căn'},
    'suc_chuyen_ong_ngang_day_nua_l_s': cap,
    'ket_luan_kich_thuoc': [
        f"S1 Ø110: q ≈ {soil['K1-S1 (A,B,VP,D,E,G)'][1]} l/s < 4,3 l/s – đạt; TP1 D90 cũ phải thay.",
        f"G1 Ø90: q ≈ {grey['K1-G1 (6 căn)'][1]} l/s < 2,6 l/s – đạt; TB1 D60 cũ phải thay.",
        f"C-A-XI Ø110 i 2 %: q ≈ {soil['C-A-XI (B,VP,E,G)'][1]} l/s < {cap['Ø110 i=2%']} l/s – đạt.",
        f"C-A-RUA Ø90 i 2 %: q ≈ {grey['C-A-RUA (A bếp,B,VP,E,G)'][1]} l/s < {cap['Ø90 i=2%']} l/s – đạt.",
        f"Ngầm Ø110 / Ø90 i 2 %: {cap['Ø110 ngầm i=2%']} / {cap['Ø90 i=2%']} l/s – đạt.",
        'Nhánh 1 thiết bị: lavabo, sen, chậu, máy giặt Ø60 (lavabo đoạn trên sàn Ø42); bồn cầu Ø110 (TCVN 4474 bảng 1: xí d100, thiết bị rửa d40–50).'],
    'do_doc': {'quy_dinh_TCVN_4474': 'tối thiểu: d100 (Ø110) 1,2 %; d75 (Ø90) 1,5 %; d50 (Ø60) 2,5 %; nước ngưng ≥ 1 %',
               'dung': 'Ø110 2 %; Ø90 2 %; Ø60 2,5–3 %; Ø27/Ø21 nước ngưng 1 %; máng xối 0,5 %',
               'cao_do_ong_gop_tran_T1': {c: f"đáy +{hz(REF[c]['pts'])[0][2]:.3f} → +{hz(REF[c]['pts'])[1][2]:.3f}, dài ngang {hlen(REF[c]['pts']):.2f} m"
                                         for c in ('C-A-XI', 'C-A-RUA', 'C-1-XI', 'C-1-RUA', 'BR-BEP-A', 'XI-VP', 'RUA-VP-LAV')},
               'cao_do_ong_gop_tran_T2': {c: f"đáy +{hz(REF[c]['pts'])[0][2]:.3f} → +{hz(REF[c]['pts'])[1][2]:.3f}, dài ngang {hlen(REF[c]['pts']):.2f} m"
                                         for c in ('T3D-RUA', 'T3E-RUA', 'T3G-BEP', 'XI-E', 'XI-D', 'XI-G')},
               'cao_do_ngam': {c: f"đáy {REF[c]['pts'][0][2]:+.3f} → {REF[c]['pts'][-1][2]:+.3f} (cổ hầm −0,44 / cổ hố ga −0,45)" for c in ('NGAM-XI', 'NGAM-RUA')}},
    'khong_gian_tran': {
        'T1': 'đáy dầm T2 +3,25, mặt dưới sàn +3,50; ống góp đáy +2,92…+3,13 → đỉnh ≤ +3,22 khi qua dầm (dư ≥ 0,03); trần thả +2,80 chỉ ở vùng dịch vụ.',
        'T2': 'đáy dầm cũ +6,85, đáy sê nô +6,85 (WC VP), đáy dầm thép ≥ +6,90; ống T3 đáy +6,56…+6,84 → đỉnh ≤ +6,85; trần thả +6,50 (WC A, bếp A, bếp B, WC VP), trần VP +6,60.'},
    'thong_hoi': {'TH1': f'Ø90, đầu ống +{VT1:.2f} (mặt mái +{roof_top(0.32):.2f})', 'TH2': f'Ø60, đầu ống +{VT2:.2f} (mặt mái +{roof_top(0.25):.2f})',
                  'TH3': f'Ø60, đầu ống +{VT3:.2f} (mặt mái +{roof_top(6.25):.2f})',
                  'ghi_chu': 'TCVN 4474 thường lấy ống thông hơi bằng ống đứng; Ø90 cho K1 (≈ 67 % tiết diện Ø110) là chọn của khái niệm vì hộp K1 T3 hẹp – nếu KS yêu cầu Ø110 thì hộp K1 T3 rộng thêm ≈ 3 cm. '
                             'Ống xám G1/G2/G3 thông hơi bằng nhánh Ø60 nối vào TH1/TH2/TH3.'},
    'ham_tu_hoai': {'the_tich_uot_m3': sep['wet_volume_m3_est'], 'nguoi_tuong_duong': sep['design_PE'],
                    'chi_nuoc_den_m3': sep['blackwater_only']['W_total_range_m3'], 'neu_gop_nuoc_xam_m3': sep['if_greywater_added']['W_total_range_m3'],
                    'moi_can_3_nguoi_m3': sep['blackwater_only']['W_total_range_m3_PEmax'],
                    'cong_thuc': sep['method'],
                    'ket_luan': 'Hầm 2,7 m³ đủ (sát) cho nước đen + hút bùn 12 tháng/lần; nước xám BẮT BUỘC đi riêng ra hố ga (G1 → NGAM-RUA). '
                                'Mỗi căn 3 người → 2,8–3,8 m³: thêm bể 2 m³ hoặc hút 6 tháng/lần (sân sau không còn chỗ đặt bể – xem câu hỏi).'},
    'mua': {'cuong_do': 'q ≈ 500 l/s·ha (giả định của khái niệm cho Đà Nẵng)',
            'mai_sau': {'F_m2': 70.7, 'Q_l_s': roof_q(70.7), 'ong': '2 × Ø90', 'Q_moi_ong': roof_q(70.7 / 2)},
            'mai_truoc': {'F_m2': 57.8, 'Q_l_s': roof_q(57.8), 'ong': '2 × Ø90', 'Q_moi_ong': roof_q(57.8 / 2)},
            'mai_D': {'F_m2': 9.48, 'Q_l_s': roof_q(9.48), 'ong': '1 × Ø90'},
            'ban_cong_hanh_lang_T3': {'F_m2': round(0.81 * 6.03 + 7.1 * 1.02, 1), 'ghi_chu': 'mái che phía trên, chỉ nước hắt → 2 phễu Ø60'},
            'suc_chuyen_ong_dung_Ø90_l_s': downpipe_cap(84, 0.33),
            'suc_chuyen_may_200x250_i0,5%_l_s': gutter_cap(0.20, 0.15, 0.005),
            'ket_luan': f'Mỗi ống Ø90 nhận ≤ {roof_q(70.7 / 2)} l/s (×1,5 vẫn ≤ {round(roof_q(70.7 / 2) * 1.5, 2)}) ≪ {downpipe_cap(84, 0.33)} l/s; '
                        f'máng (nước sâu 0,15) ≈ {gutter_cap(0.20, 0.15, 0.005)} l/s – dư; 2 ống/mái để còn 1 khi tắc.'},
    'nuoc_ngung': '9 000–12 000 BTU ≈ 1–2 L/h/dàn; 2 dàn/căn ≤ 0,001 l/s → Ø21 nhánh, Ø27 trục căn, dốc ≥ 1 %; nối vào xi phông có cổ phụ (không nối thẳng ống thoát không bẫy).',
}

out = {
    'system': 'thoat',
    'status': 'de_xuat',
    'date': '2026-11-24',
    'basis': 'site/scene.json (mặc định) + hiện trạng 2023',
    'concept': 'mep/new_concept.json (K1 duy nhất xuống đất; K2/K3 là ống rơi T3 dừng ở trần T1)',
    'generator': '3d/work/web3d/mep/tools/dx_thoat_build.py',
    'conventions': {'z_ong_ngang': 'đáy ngoài ống (BOP), như new_concept.json; dòng chảy từ điểm đầu → điểm cuối',
                    'riser': '[[x,y,z0],[x,y,z1]]', 'fl': 'tầng của thiết bị được phục vụ (quy ước HS2023); ống trong trần tầng dưới ghi rõ trong label/note; ngầm = T1; mái = MAI; ngoài nhà = SITE',
                    'ref': 'mã ngắn trên bản vẽ kiểm tra (check/dx_thoat_*.png)', 'connects_to': 'id dx-thoat-*, id HS2023 (thoat-*), hoặc ref thiết bị trong scene.furniture / khái niệm'},
    'assumptions': [
        'Theo khái niệm của trưởng nhóm MEP (new_concept.json): một điểm xuống đất K1 (1*/A); K2 (HG-AD, WC A) và K3 (WC VP) chỉ là ống rơi của T3, dừng ở trần T1 rồi đi ngang về K1; tách nước đen → hầm tự hoại, nước xám → hố ga như HS2023.',
        'Cao độ: sàn T2 +3,60 / T3 +7,20 là cao độ hoàn thiện, WC không nâng sàn; sàn tắm cán dốc 20–50 mm. Xi phông lavabo/chậu ≈ sàn + 0,45; bồn cầu, phễu, máy giặt xả tại sàn.',
        'Đáy sê nô cũ (dưới WC G, WC VP) theo mô hình: mặt dưới +6,85, mặt trong +6,95, lớp lấp 0,25 → ống ngang của G nằm DƯỚI +6,85 trong trần WC VP (khái niệm để +6,95).',
        'Vị trí ống đứng trong K1 tinh chỉnh: S1 (0,42; −9,645), G1 (0,62; −9,555) thay cho (0,45; −9,66)/(0,58; −9,62) của khái niệm, vì ống góp xí C-A-XI cũ cắt ngang ống xám.',
        'Vị trí hầm tự hoại, hố ga, mương, ống ngầm, TM cũ lấy theo HS2023 (thoat.json) – phải dò, mở nắp đo thực tế trước khi đục.',
        'Ống uPVC thoát nước loại dày (≥ PN6), nối keo, chếch 45° + Y ở mọi chỗ đổi hướng; ống trần treo kẹp ≤ 1,0 m; mỗi lỗ sàn có cổ chống thấm + vữa không co ngót (chèn vật liệu chống cháy nếu PC07 yêu cầu).',
        'Lưu lượng tính theo đương lượng EN 12056-2 (tham khảo) + TCVN 4474; mưa q ≈ 500 l/s·ha (khái niệm); mỗi căn 2 người (tối đa 3), VP ≤ 11 người.',
        'Thông hơi: chọn Ø90 (K1) / Ø60 (K2, K3) như khái niệm; ống xám thông hơi qua nhánh Ø60 nối vào ống thông hơi xí. Nhánh bếp A dài → van AAV.',
        'Nước ngưng điều hòa đưa vào hệ thoát này (khái niệm: về xi phông trong chính căn đó); dàn lạnh T3 + server theo vị trí khái niệm (chưa có trong scene). Bình nóng lạnh: van an toàn xả về phễu sàn WC (không vẽ).',
        'Lỗ xuyên mái dùng chung P1/P2/P3 của khái niệm cho ống thông hơi; tuyến ngầm sân trước chỉ minh hoạ (dò móng trụ thang, tường rào, cáp điện ngầm trước khi đào).'],
    'deviations_from_concept': [
        'K1: đổi vị trí S1/G1 và cho C-A-XI đi phía nam G1 (y −9,725) – khái niệm cho C-A-XI đi xuyên qua ống xám (0,58; −9,62).',
        'Lõi chậu bếp B, máy giặt B dời từ y −9,60 về y −9,42: chỗ cũ nằm ngay trên ống xí C-A-XI; chỗ mới rơi thẳng vào C-A-RUA.',
        'BR-BEP-A Ø60: khái niệm dốc 2 % (< 2,5 % tối thiểu) → 2,5 %, hạ điểm nối vào C-A-RUA; đỉnh ống qua dầm D1/B +3,21 < +3,25.',
        'T3E-XI và T3E-RUA của khái niệm chung điểm (6,55; −9,40) cùng cao độ → tách: XI-E dọc x 6,31 / y −9,63; T3E-RUA dọc y −9,30 chui dưới XI-E, vào G3 từ phía bắc.',
        'T3G-XI/T3G-RUA/T3G-LAV của khái niệm ở +6,79…+6,95 nằm trong đáy sê nô → hạ toàn bộ ống ngang G xuống dưới +6,85 trong trần WC VP; chỉ đoạn rơi xuyên đáy sê nô.',
        'Thông hơi K2 không có lõi sàn T3 trong danh sách khái niệm → thêm LK3-06 (0,28; −4,83) trong hộp S-AD: chỉ cách mặt dầm D5/1* 0,04 m.',
        'Đầu thông hơi P3: khái niệm ghi ≈ +11,9, mặt mái tại P3 là +11,32 → đầu ống ≥ +12,02.',
        'DP-SAU-1 dời y −0,40 → −0,22 (trước ô thoáng S5a T1); DP-TRUOC-1 dời y −9,805 → −9,90 (cắt chiếu rẻ quạt thang sắt).',
        'Phễu ban công T3 dời (15,7; −9,7) → (15,60; −9,55) (ngay trên console CS-A); thêm phễu hành lang T3 → DP-TRUOC-2.',
        'Ống mưa ngầm sân trước: thay 1 tuyến "dọc ranh A" bằng 2 tuyến FM-1 (cửa ngõ) và FM-2 (cổng chính) để không cắt cáp ngầm 3 pha E-SUB.',
        'Nước ngưng A, D: khái niệm ghi "chậu bếp / trong dải trần" → không tự chảy được; đổi về xi phông lavabo A, D qua tường (trên lanh tô cửa).',
        'Nhánh xí WC VP phải nối vào thân S3 ngay trên cút chân ống (+3,28 so với cút +3,11…+3,22) vì C-A-RUA chặn đường vào C-A-XI.'],
    'phoi_hop_he_khac': [
        'Gas điều hòa A (khái niệm G-A, +6,70 qua trần bếp A/WC A tới (0,30; −4,12)) trùng cao độ ống T3D-RUA (+6,64…+6,74) và đâm vào 2 ống rơi K2 (0,37/0,53; −4,12): '
        'đề nghị hệ ĐH đi gas A ở +6,90…+7,05 sát dầm D5/1* (x 0,20–0,25) rồi lên S-AD.',
        'Hộp S-AD (WC D) lòng thật chỉ x 0,20–0,33 (tường chắn mái cũ T3-P01 chiếm x 0–0,20) × y −4,86…−4,70 để khoan sàn (cách dầm DM1/B): '
        'không đủ cho TH2 Ø60 + cấp A Ø25 + cấp D + cặp ống gas A. Đề nghị nới S-AD tới x 0,40 (dời bồn cầu D sang phải ≈ 0,07) hoặc cho cấp/gas đi lỗ riêng.',
        'Hộp K1 T2/T3: TH1 Ø90 đặt ở (0,42; −9,645) chiếm x 0,375–0,465 × y −9,69…−9,60; ống bơm CB (khái niệm (0,30; −9,72)), cấp T1, cấp B, gas B đặt dải x 0,15–0,37. '
        'Gas B khái niệm (0,40; −9,70) trùng TH1 → dời về x ≤ 0,33. Bình nóng lạnh WC B phải dời ≈ 0,1 m.',
        'Nước ngưng B-khách (bơm mini) đi chung tuyến gas B (khái niệm G-B) trên trần bếp B ở +6,70.',
        'Nước ngưng (ong_nuoc_ngung) thuộc đề xuất này: hệ điều hòa không vẽ lại để tránh trùng.',
        'Cáp ngầm 3 pha E-SUB (TCT → R-NGOAI): ống mưa FM-2/HT-2 đặt phía bắc tuyến cáp, FM-1 phía nam – không cắt nhau.'],
    'calc': calc,
    'standards': [
        'TCVN 4474:1987 Thoát nước bên trong – tiêu chuẩn thiết kế (cỡ ống, độ dốc, thông hơi ≥ 0,7 m trên mái, thông tắc, lưu lượng mưa)',
        'TCVN 4513:1988 Cấp nước bên trong (lưu lượng q_c dùng trong q_th = q_c + q_dc,max)',
        'TCVN 7957:2008 Thoát nước – mạng lưới và công trình bên ngoài (bể tự hoại, công thức thể tích)',
        'TCVN 10334:2014 Bể tự hoại bê tông cốt thép đúc sẵn (khi bổ sung bể)',
        'QCVN 06:2022/BXD An toàn cháy – chèn kín lỗ xuyên sàn/tường ngăn cháy',
        'Nghị định 80/2014/NĐ-CP về thoát nước và xử lý nước thải (đấu nối hộ thoát nước, bể tự hoại)',
        'EN 12056-2/-3:2000 (tham khảo – đương lượng DU, sức chuyển ống đứng/ống mưa)'],
    'open_questions': [],
    'items': ITEMS,
}

OQ = [
    ('Chủ nhà', 'T3 về cùng trục WC1 (K1): ống căn D rơi qua hộp HG-AD trong WC A, ống E + G rơi qua hộp K3 trong WC VP, rồi đi ngang trần T1 về K1 – đồng ý? '
                '(Nếu không: thêm 1 ống đứng riêng từ góc 2/A xuống đất ở góc phòng ăn T1 → hầm tự hoại/hố ga – phải đục nền phòng ăn, bếp.)'),
    ('Chủ nhà', 'Trần thả +2,80 ở WC1, dải bếp T1, dải hành lang, giặt–sấy, dải sân sau, dải 0,7 m trong phòng ăn sát tường trục 2 – đồng ý?'),
    ('Chủ nhà + KS M&E', 'Nhánh xí WC VP nối vào thân ống rơi K3 ngay trên cút chân (+3,28): chấp nhận, hay nâng sàn WC VP 0,15 m để nối xa chân ống?'),
    ('KS kết cấu', 'Lõi khoan thông hơi K2 (0,28; −4,83) chỉ cách mặt dầm D5/1* 0,04 m; cùng chỗ còn ống cấp A/D, gas A đi qua S-AD. Cho khoan không? Nếu không → van thông hơi AAV DN50 ở đầu K2 (trần WC A), bỏ ống TH2 lên mái.'),
    ('KS kết cấu', f'Duyệt {len(CORES)} lõi khoan sàn (lo_khoan_san: {sum(1 for c in CORES if c[3] == "T2")} sàn T2, {sum(1 for c in CORES if c[3] == "T3")} sàn T3), '
                   f'trong đó {sum(1 for c in CORES if "ALC" in c[5])} lỗ trên tấm ALC và {sum(1 for c in CORES if "sê nô" in c[5])} lỗ xuyên đáy sê nô (đo chiều dày đáy sê nô, lớp lấp 0,25 giả định).'),
    ('Chủ nhà', 'Đập nền WC1 + dải bếp/hành lang T1 để thay 2 ống ngầm (Ø110 ≈ 1,7 m, Ø90 ≈ 4,4 m); ống thoát sàn WC1 cũ (thoat-8) cắt ngang tuyến xí mới phải đặt lại. Đồng ý? Mở nắp hầm tự hoại đo thực tế.'),
    ('Chủ nhà', 'Hầm tự hoại 2,7 m³ chỉ đủ khi mỗi căn 2 người + hút bùn 12 tháng. Nếu cho 3 người/căn: hút 6 tháng/lần hay làm thêm bể 2 m³ (sân sau không còn chỗ – có thể đặt ngoài tường hậu nếu phường cho)?'),
    ('Chủ nhà + phường', 'Ống mưa mái sau DP-SAU-1/2 ốp ngoài tường hậu (ngoài ranh x 0) xả ra mương sau; mưa sân trước: 2 điểm đấu nối cống khu đô thị (dưới cửa ngõ y −6,75 và cổng chính y −3,85) hay làm giếng thấm?'),
    ('Chủ nhà', 'Dời DP-TRUOC-1 về y −9,90 (sát ranh A, ngoài thang sắt) và DP-SAU-1 về y −0,22 – được không?'),
    ('Chủ nhà', 'Vách kính phòng họp VP (T2-W23): phần kính trên trần thả (+6,60…+6,87) thay bằng tấm bịt để luồn ống nước ngưng cassette – hoặc bơm nước ngưng riêng về phễu cũ thoat-33?'),
    ('Chủ nhà', 'Lavabo A: ống Ø42 đi trong lớp cán sàn WC A (≥ 50 mm) chui dưới chân vách kính tắm về lỗ (1,55; −4,15); lavabo E: hộp ốp chân tường 80×80 dọc tường x 6,62 – chấp nhận?'),
    ('Chủ nhà', 'Đặt bẫy mỡ dưới 5 chậu bếp cho thuê (A, B, D, E, G) và van thông hơi AAV dưới chậu A?'),
    ('Chủ nhà', 'Thêm phễu thu hành lang T3 (15,55; −4,45) xả vào DP-TRUOC-2 để không phải cán sàn ALC chênh ≈ 0,13 m về 1 phễu ở ban công?'),
    ('Chủ nhà', 'Bình nóng lạnh WC B dời ≈ 0,1 m cho ống thông hơi TH1 (Ø90) đi qua hộp K1 T2 (khái niệm Q3).'),
    ('Thợ / KS M&E', 'Dò chân ống TM 4/A (thoat-37) và đường nối phễu lối đi thoat-32 → TM 4/B; dò cao độ đất ngoài tường hậu và đáy mương sau.'),
    ('PC07 / KS M&E', 'Có yêu cầu vòng chặn cháy (fire collar) cho ống uPVC Ø90–Ø110 xuyên sàn giữa các căn không?'),
]
out['open_questions'] = [{'id': f'TN-Q{i}', 'to': to, 'q': q} for i, (to, q) in enumerate(OQ, 1)]

import re  # noqa: E402
_DEC = re.compile(r'(?<=\d)\.(?=\d)')


def vn_text(o, key=None):
    """Vietnamese decimal comma in human-readable strings (labels, notes, calc text); ids / refs / types untouched."""
    if isinstance(o, dict):
        return {k: (v if k in ('id', 'ref', 'type', 'kind', 'fl', 'flat', 'connects_to', 'generator', 'script', 'system', 'status', 'date')
                    else vn_text(v, k)) for k, v in o.items()}
    if isinstance(o, list):
        return [vn_text(v, key) for v in o]
    if isinstance(o, str):
        return _DEC.sub(',', o)
    return o


out = vn_text(out)

if __name__ == '__main__':
    p = os.path.join(MEP, 'new_thoat.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print('wrote', p, len(ITEMS), 'items')
    print(Counter((i['type'], i['fl']) for i in ITEMS))
