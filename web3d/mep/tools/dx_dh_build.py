#!/usr/bin/env python3
"""dx_dh_build.py - ĐIỀU HÒA (air-con) proposal for the NEW T2 + T3 (24/11/2026).

Follows the MEP lead concept mep/new_concept.json (aircon section) and the current
model site/scene.json (read only).  Writes mep/new_dh.json and prints a self-check
report (geometry clashes, slopes, penetrations, server room, units vs beds/doors).

Coordinates = scene coords (m): x 0 = grid 1* (rear) -> 20 grid 5 (street);
y 0 = grid C -> -10 grid A; z absolute (T1 +-0, T2 +3.60, T3 +7.20).
Never edits scene / site / 2023 files.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
OUT = os.path.join(MEP, 'new_dh.json')
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
DH23 = json.load(open(os.path.join(MEP, 'dh.json'), encoding='utf-8'))


def r3(v):
    return round(float(v), 3)


def P(*pts):
    return [[r3(a) for a in p] for p in pts]


# ------------------------------------------------------------------ roof
def roof_under(x):
    return 10.84496 + 0.05883 * x if x <= 6.8 else 11.5767 - 0.04878 * x


def roof_top(x):
    return roof_under(x) + 0.105


def on_roof(x, y, h=0.15):
    return [r3(x), r3(y), r3(roof_top(x) + h)]


def roof_path(pts2d, h=0.15):
    return [on_roof(x, y, h) for x, y in pts2d]


# ------------------------------------------------------------------ items
ITEMS = []
IDX = {}


def add(key, kind, typ, fl, flat, pts, d=None, label='', conn=(), circuit=None, note='', unc=False, **extra):
    n = len(ITEMS) + 1
    it = {'id': f'dx-dh-{n}', 'kind': kind, 'type': typ, 'fl': fl, 'flat': flat, 'pts': pts, 'd_mm': d,
          'label': label, 'connects_to': list(conn), 'circuit': circuit, 'note': note, 'uncertain': unc}
    it.update(extra)
    ITEMS.append(it)
    IDX[key] = it['id']
    return it['id']


def ref(*keys):
    return [IDX[k] for k in keys]


# ================================================================== CAPACITY / LOAD
DT = 11.0          # 37 °C ngoài – 26 °C trong
W_LS = 1.23 * DT + 3010 * 0.0089     # W per l/s of outdoor air (sensible + latent, Δw 8,9 g/kg)


def load(name, area, roof=False, walls=(), glass=(), people=2, sleep=False, equip=100, kitchen=False,
         ach=0.5, light=8.0, H=3.0):
    parts = {}
    parts['mai'] = area * 1.15 * 22.0 if roof else 0.0
    parts['tuong'] = sum(a * u * dte for a, u, dte in walls)
    parts['kinh'] = sum(a * (5.8 * DT + shg) for a, shg in glass)
    parts['nguoi'] = people * ((65 + 40) if sleep else (75 + 55))
    parts['thiet_bi'] = equip + (450 if kitchen else 0)
    parts['den'] = light * area
    parts['gio_lot'] = ach * area * H / 3.6 * W_LS
    tot = sum(parts.values()) * 1.10
    return {'room': name, 'area_m2': r3(area), 'parts_W': {k: round(v) for k, v in parts.items()},
            'Q_W': round(tot), 'Q_BTU': round(tot * 3.412), 'W_per_m2': round(tot / area)}


LOADS = {
    'A-ML-ngu': load('PN A (T2-03)', 13.49, walls=[(9.85, 2.6, 8), (12.1, 2.6, 10), (8.8, 2.6, 4)], glass=[(1.98, 75)],
                     sleep=True),
    'A-ML-khach': load('Khách + ăn + bếp A (T2-01 + T2-02, mở thông)', 17.45,
                       walls=[(6.4, 1.1, 14), (13.1, 2.6, 10), (11.7, 2.6, 4)], glass=[(6.46, 60)], people=3, equip=250,
                       kitchen=True),
    'B-ML-ngu': load('PN B (T2-07)', 10.46, walls=[(7.1, 2.6, 8), (5.7, 2.6, 4)], glass=[(1.98, 75)], sleep=True),
    'B-ML-khach': load('Khách + bếp B (T2-05 + T2-06, mở thông, không cửa sổ)', 19.70,
                       walls=[(15.6, 2.6, 14), (3.4, 1.1, 4), (8.5, 1.1, 4)], people=3, equip=250, kitchen=True),
    'VP-ML-1': load('VP khu làm việc (T2-09)', 17.81, walls=[(12.3, 2.6, 14), (7.8, 1.1, 4)], glass=[(10.4, 100)],
                    people=6, equip=820, ach=1.0, light=10),
    'VP-ML-2': load('VP phòng họp (T2-10) – kính 2 mặt ≈ 25 m²', 14.47, walls=[(9.9, 2.6, 14)],
                    glass=[(15.0, 60), (9.9, 100)], people=8, equip=630, ach=1.0, light=10),
    'D-ML-ngu': load('PN D (T3-03)', 12.42, roof=True, walls=[(10.0, 1.1, 8), (13.8, 1.1, 10), (8.5, 1.1, 4)],
                     glass=[(1.98, 75)], sleep=True),
    'D-ML-khach': load('Khách + bệ kính + bếp D (T3-01 + 01b + 02)', 22.23, roof=True,
                       walls=[(20.0, 1.1, 10), (6.6, 1.1, 10), (9.4, 1.1, 4)], glass=[(10.8, 120)], people=3, equip=250,
                       kitchen=True),
    'E-ML-ngu': load('PN E (T3-07)', 8.47, roof=True, walls=[(7.0, 1.1, 8), (12.2, 1.1, 14)], glass=[(1.98, 75)],
                     sleep=True),
    'E-ML-khach': load('Khách + bếp E (T3-05 + T3-06)', 18.29, roof=True,
                       walls=[(5.9, 1.1, 8), (5.7, 1.1, 14), (4.4, 1.1, 4), (10.0, 1.1, 4)], glass=[(1.98, 75)],
                       people=3, equip=250, kitchen=True),
    'G-ML-khach': load('Khách + ăn + bếp G (T3-09)', 14.86, roof=True,
                       walls=[(11.4, 1.1, 14), (8.0, 1.1, 8), (1.76, 3.0, 11)], glass=[(1.68, 60)], people=3, equip=250,
                       kitchen=True),
    'G-ML-ngu': load('PN G (T3-10) – vách kính 17,3 m² hướng nam, mái đua 1,2 m', 13.85, roof=True,
                     walls=[(10.4, 1.1, 14), (10.4, 1.1, 8)], glass=[(17.3, 60)], sleep=True),
    'SV-ML': load('Phòng kỹ thuật – server (T3-15), thiết bị IT ≈ 1,0 kW chạy 24/7', 6.43, roof=True,
                  walls=[(3.6, 1.1, 8)], people=0, equip=1100, ach=0.3),
}
LOAD_ALT = {
    'D-ML-khach (dán phim Low-E, SHG ½)': load('Khách D – kính có phim', 22.23, roof=True,
                                                walls=[(20.0, 1.1, 10), (6.6, 1.1, 10), (9.4, 1.1, 4)],
                                                glass=[(10.8, 60)], people=3, equip=250, kitchen=True),
    'G-ML-ngu (không có bóng mái che)': load('PN G – kính không che', 13.85, roof=True,
                                             walls=[(10.4, 1.1, 14), (10.4, 1.1, 8)], glass=[(17.3, 120)], sleep=True),
    'VP-ML-2 (có phim + 6 người)': load('Phòng họp – phim + 6 người', 14.47, walls=[(9.9, 2.6, 14)],
                                        glass=[(15.0, 40), (9.9, 50)], people=6, equip=630, ach=1.0, light=10),
}
NOMINAL = {9000: 2.6, 12000: 3.5, 18000: 5.0, 24000: 7.0}
PIPE = {9000: (6.35, 9.52), 12000: (6.35, 9.52), 18000: (6.35, 12.7), 24000: (6.35, 15.88)}

# indoor unit table ---------------------------------------------------------
# key, flat, fl, room, kind, btu, box, faces, concept-id, scene ref, wall, note
IU = [
    ('A-ML-ngu', 'Căn A', 'T2', 'T2-03', 'treo tường', 9000, P([3.66, -2.45, 6.00], [3.86, -1.65, 6.29]), '−x',
     'tường T2-W06 (mặt PN), giữ vị trí mô hình', 'cạnh cửa PN (không ở trên cửa), cách giường 0,8 m'),
    ('A-ML-khach', 'Căn A', 'T2', 'T2-01', 'treo tường', 12000, P([3.96, -1.75, 6.00], [4.16, -0.95, 6.29]), '+x',
     'tường T2-W06 (mặt khách), giữ vị trí mô hình',
     'ĐỔI 9 000 → 12 000 BTU: khách + bếp mở thông 17,5 m², 3 cửa kính hướng nam 6,5 m² (tính tải ≈ 10 800 BTU/h)'),
    ('B-ML-ngu', 'Căn B', 'T2', 'T2-07', 'treo tường', 9000, P([1.35, -7.90, 6.00], [2.15, -7.70, 6.29]), '+y',
     'tường T2-W14 (mặt PN), giữ vị trí mô hình', 'thổi dọc giường về phía đầu giường (đầu giường ở y −5,1)'),
    ('B-ML-khach', 'Căn B', 'T2', 'T2-05', 'treo tường', 9000, P([3.965, -6.45, 6.00], [4.165, -5.65, 6.29]), '+x',
     'tường T2-W12a (mặt khách), giữ vị trí mô hình', 'khách + bếp B không cửa sổ: tải ≈ 8 300 BTU/h → 9 000 đủ'),
    ('VP-ML-1', 'Văn phòng', 'T2', 'T2-09', 'cassette âm trần 4 hướng (có bơm nước ngưng)', 18000,
     P([9.48, -7.92, 6.57], [10.32, -7.08, 6.86]), 'xuống',
     'giữ vị trí mô hình, mặt nạ ở trần thả +6,60', 'thân máy trong khoảng trần +6,60…+6,86, dưới đáy dầm thép DP (≥ +6,90)'),
    ('VP-ML-2', 'Văn phòng', 'T2', 'T2-10', 'cassette âm trần 4 hướng (có bơm nước ngưng)', 18000,
     P([13.08, -7.92, 6.57], [13.92, -7.08, 6.86]), 'xuống',
     'giữ vị trí mô hình', 'GIỮ 18 000 như mô hình (khái niệm ghi 12 000): kính 2 mặt ≈ 25 m² → tải 23 000 BTU/h; '
     'có phim cách nhiệt + rèm, 6 người ≈ 19 000 BTU/h (18k inverter chạy tăng tốc được); không dán phim nên dùng 24k'),
    ('D-ML-ngu', 'Căn D', 'T3', 'T3-03', 'treo tường', 9000, P([1.25, -3.45, 9.60], [2.05, -3.25, 9.89]), '+y',
     'tường T3-W27 (PN D | WC D), mặt PN – DỜI so với khái niệm',
     'khái niệm đặt (3,76; −1,80) nằm TRONG tủ áo D-tu-ao (x 3,31–3,86, cao tới +9,90) → dời sang tường đối diện đầu giường, '
     'trên kệ thấp, thổi dọc giường'),
    ('D-ML-khach', 'Căn D', 'T3', 'T3-01', 'treo tường', 18000, P([3.96, -2.10, 9.60], [4.19, -1.10, 9.90]), '+x',
     'tường T3-W21 (mặt khách) – như khái niệm',
     'ĐỔI 12 000 → 18 000 BTU: khách + bệ kính + bếp 22,2 m², vách kính hướng nam 10,8 m² không che (tải ≈ 17 000 BTU/h)'),
    ('E-ML-ngu', 'Căn E', 'T3', 'T3-07', 'treo tường', 9000, P([1.55, -7.55, 9.60], [2.35, -7.35, 9.89]), '−y',
     'tường T3-W23 (PN E | khách E), mặt PN – DỜI so với khái niệm',
     'khái niệm đặt (3,41; −8,60) nằm TRONG tủ áo E-tu-ao (x 2,91–3,51, cao tới +9,90) → dời sang tường đối diện đầu giường'),
    ('E-ML-khach', 'Căn E', 'T3', 'T3-05', 'treo tường', 12000, P([6.44, -7.15, 9.60], [6.66, -6.30, 9.89]), '−x',
     'tường T3-W15 (khách E | phòng server), mặt khách E – DỜI so với khái niệm',
     'phòng khách E dài 6,5 m × rộng 2,2 m: đặt ở đầu hồi thổi dọc phòng (khái niệm đặt trên tường dài, thổi ngang 2,2 m); '
     'nước ngưng chỉ 0,15 m tới WC E'),
    ('G-ML-khach', 'Căn G', 'T3', 'T3-09', 'treo tường', 12000, P([11.76, -7.85, 9.60], [11.98, -7.00, 9.89]), '−x',
     'tường T3-W26 (mặt khách) – như khái niệm', 'trên bàn ăn, không trên cửa T3-10 (y −6,70…−5,82)'),
    ('G-ML-ngu', 'Căn G', 'T3', 'T3-10', 'treo tường', 12000, P([12.08, -7.72, 9.60], [12.30, -6.87, 9.89]), '+x',
     'tường T3-W26 (mặt PN) – DỜI so với khái niệm (y −8,30…−7,50 → −7,72…−6,87)',
     'khái niệm (12,18; −7,90) nằm NGAY TRÊN giường G (giường x 12,08–14,02, y −9,79…−7,74 dọc tường T3-W26) → dời về '
     'đoạn tường giữa chân giường và cửa T3-10 (còn 1,04 m); tải 12 750 BTU/h nhờ mái đua 1,2 m che kính – 12k inverter (max ≈ 13 600) đủ, '
     'nếu bỏ mái đua/không rèm (16 600) thì dùng 18k'),
    ('SV-ML', 'Khu chung', 'T3', 'T3-15', 'treo tường – chạy 24/7', 9000, P([8.00, -5.25, 9.60], [8.80, -5.05, 9.89]), '−y',
     'tường T3-W19 (phòng server | hành lang), mặt server – như khái niệm',
     'không ở trên tủ TĐ-KT / TĐ-C (tường T3-W15) – tủ rack không đặt ngay dưới dàn'),
]
IU_BY = {u[0]: u for u in IU}

# outdoor units ---------------------------------------------------------------
OU = [
    # key, flat, indoor keys, box, spec, kW, isolator xy
    ('CN-A', 'Căn A', ['A-ML-ngu', 'A-ML-khach'], P([2.5, -4.95, 11.629], [3.3, -4.65, 12.179]),
     'multi 2 cổng inverter R32 ≈ 5,0–5,3 kW (18 000 BTU)', 5.2, (2.42, -4.62)),
    ('CN-D', 'Căn D', ['D-ML-ngu', 'D-ML-khach'], P([3.5, -4.95, 11.629], [4.3, -4.65, 12.179]),
     'multi loại 3 cổng (dùng 2) inverter R32 ≈ 6,8 kW (24 000 BTU) – hoặc 2 cổng 5,2 kW nếu bảng tổ hợp của hãng cho 9k + 18k', 6.8, (3.40, -4.60)),
    ('CN-VP', 'Văn phòng', ['VP-ML-1', 'VP-ML-2'], P([4.5, -4.95, 11.629], [5.3, -4.65, 12.179]),
     'multi loại 4 cổng (dùng 2) inverter R32 ≈ 8,0 kW (28 000 BTU) nối 2 cassette 18k (130 %, VP và phòng họp ít khi đỉnh cùng lúc) – '
     'nếu rộng > 0,90 m: ô giá 1,0 m vẫn vừa; nếu hãng không có multi + cassette → 2 dàn đơn, thêm 1 ô giá', 8.0, (5.40, -4.62)),
    ('CN-B', 'Căn B', ['B-ML-ngu', 'B-ML-khach'], P([2.5, -5.55, 11.629], [3.3, -5.25, 12.179]),
     'multi loại 3 cổng (dùng 2) inverter R32 ≈ 5,2 kW (18 000 BTU) – tổng ống ≈ 33 m vượt giới hạn 30 m của dàn 2 cổng',
     5.2, (2.42, -5.58)),
    ('CN-E', 'Căn E', ['E-ML-ngu', 'E-ML-khach'], P([3.5, -5.55, 11.629], [4.3, -5.25, 12.179]),
     'multi 2 cổng inverter R32 ≈ 5,0–5,3 kW (18 000 BTU)', 5.2, (3.40, -5.58)),
    ('CN-G', 'Căn G', ['G-ML-khach', 'G-ML-ngu'], P([4.5, -5.55, 11.629], [5.3, -5.25, 12.179]),
     'multi loại 3 cổng (dùng 2) inverter R32 ≈ 6,8 kW (24 000 BTU) – 12k + 12k; tổng ống ≈ 29 m', 6.8, (5.40, -5.58)),
    ('CN-SV', 'Khu chung', ['SV-ML'], P([5.5, -4.95, 11.629], [6.3, -4.65, 12.179]),
     'dàn đơn inverter R32 9 000 BTU chạy 24/7 (hoặc dùng lại bộ 12 000 BTU cũ của PN3 T2 – dh-4)', 2.6, (6.38, -4.62)),
]
SCENE_EQ = {e['ref']: e['id'] for e in S['equipment']}
SCENE_FU = {f['ref']: f['id'] for f in S['furniture']}

# ---------------------------------------------------------------- indoor units
for key, flat, fl, room, kind, btu, box, faces, wall, note in IU:
    lq, gq = PIPE[btu]
    ld = LOADS[key]
    sc = f'scene:{key} (furniture {SCENE_FU[key]})' if key in SCENE_FU else 'mới (chưa có trong mô hình)'
    add(key, 'box', 'dieu_hoa_dan_lanh', fl, flat, box, None,
        f'{key} – {"cassette" if "cassette" in kind else "ĐHTT"} {btu // 1000}k BTU',
        [f'concept:{key}', sc],
        note=f'{kind}, {btu} BTU/h (≈ {NOMINAL[btu]} kW), phòng {room}, thổi {faces}; ống {lq}/{gq}; '
             f'tải tính {ld["Q_BTU"]} BTU/h ({ld["area_m2"]} m²); {wall}; {note}',
        btu=btu, room=room)

# ---------------------------------------------------------------- outdoor units + rack
for key, flat, ins, box, spec, kw, iso in OU:
    eq = f'scene:{key} (equipment {SCENE_EQ[key]})' if key in SCENE_EQ else 'mới – giá GD-CN nối dài'
    tot = sum(IU_BY[i][5] for i in ins)
    add(key, 'box', 'dieu_hoa_dan_nong', 'MAI', flat, box, None, f'{key} – {spec.split(" ≈")[0]}',
        [eq, f'concept:{key}', 'scene:GD-CN'] + [IDX[i] for i in ins],
        note=f'{spec}; dàn lạnh nối: {", ".join(ins)} (tổng {tot} BTU/h, {sum(NOMINAL[IU_BY[i][5]] for i in ins):.1f} kW); '
             f'đáy dàn +11,629 trên giá GD-CN (chủ nhà chốt 09/11)',
        kw_nominal=kw)
add('GD-CN-EXT', 'box', 'gia_do_cuc_nong', 'MAI', 'Khu chung', P([5.40, -5.60, 11.05], [6.40, -4.60, 11.63]), None,
    'Giá GD-CN nối dài 1 ô (CN-SV)', ['scene:GD-CN', 'concept:CN-SV', IDX['CN-SV']],
    note='thêm 1 chân hộp 50×50×3 tại x 5,90 trên dầm mái DM-B2 (y −5,0) + nối dài 2 thanh ray y −4,80 / −5,40 tới x 6,40; '
         'KS kết cấu duyệt (khái niệm chốt nối dài ô x 5,50–6,30)')

# ================================================================== REFRIGERANT ROUTES
GAS = 'ong_dan_ga'


def pair(btu):
    lq, gq = PIPE[btu]
    return f'{lq}/{gq}'


def gas_label(keys, where):
    ps = ' + '.join(pair(IU_BY[k][5]) for k in keys)
    n = len(keys)
    return f'Ống đồng {"" if n == 1 else f"{n} cặp "}{ps} bọc bảo ôn – {where}'


# ---- Căn A (T2 → lỗ sàn LX-A trong sảnh T3 → hộp ống → mái P-AC4 → CN-A)
add('gA-ngu', 'pipe', GAS, 'T2', 'Căn A', P([3.84, -2.40, 6.15], [3.91, -2.40, 6.15], [4.03, -2.40, 6.15], [4.03, -2.40, 6.75]),
    9.52, gas_label(['A-ML-ngu'], 'xuyên T2-W06 sang mặt khách'), [IDX['A-ML-ngu']],
    note='ống ra sau dàn ở đầu y −2,40, xuyên tường T2-W06 (ống lồng PVC Ø60) lên trần; kèm cáp tín hiệu 4×1,5')
add('gA-khach', 'pipe', GAS, 'T2', 'Căn A', P([4.03, -1.75, 6.10], [4.03, -1.80, 6.75], [4.03, -2.40, 6.75]), 9.52,
    gas_label(['A-ML-khach'], 'lên trần'), [IDX['A-ML-khach']], note='kèm cáp tín hiệu 4×1,5')
add('gA-T2', 'pipe', GAS, 'T2', 'Căn A',
    P([4.03, -2.40, 6.75], [4.03, -4.40, 6.75], [5.76, -4.40, 6.75], [5.76, -4.40, 7.10]), 12.7,
    gas_label(['A-ML-ngu', 'A-ML-khach'], 'trần khách/bếp A (máng ốp 100×60, dưới đáy dầm +6,85)'),
    ref('gA-ngu', 'gA-khach'),
    note='chạy sát mặt khách tường T2-W06 rồi trần lối đi bếp A, luồn DƯỚI dầm D7/−3,7 (đáy +6,85, đỉnh máng +6,79); '
         'nên kéo dài trần thả +6,50 của dải bếp A (khái niệm) tới y −4,30 để che máng; cáp nguồn CN-A đi chung từ (5,76; −4,30)')
add('LX-A', 'point', 'lo_xuyen_san', 'T3', 'Căn A', P([5.76, -4.40, 7.15]), 110,
    'Lỗ khoan sàn Ø125 + ống lồng uPVC Ø110 – gas A', [IDX['gA-T2']],
    note='sàn mái BTCT cũ (+7,10…+7,20) dưới sảnh T3; cách dầm D7/−3,7 0,54 m, DM1/B 0,54 m, D3/2 0,88 m (≥ 0,10 ✓); '
         'scan thép trước khi khoan; chèn vữa không co + keo chống cháy quanh ống lồng')
add('hop-A', 'box', 'hop_ong_ga', 'T3', 'Khu chung', P([5.68, -4.52, 7.20], [5.86, -4.28, 11.18]), None,
    'Hộp ống gas căn A 180×240 (sảnh T3, áp tường T3-W13)', [IDX['LX-A']],
    note='ốp tấm xi măng/thạch cao chịu ẩm, có nắp thăm; cách cửa căn E (x 5,78–6,62, y −5,0) 0,48 m, tủ giày D 0,19 m; '
         'hành lang/sảnh vẫn ≥ 1,0 m thông thủy')
add('gA-T3', 'riser', GAS, 'T3', 'Căn A', P([5.76, -4.40, 7.15], [5.76, -4.40, r3(roof_under(5.76))]), 12.7,
    gas_label(['A-ML-ngu', 'A-ML-khach'], 'trục đứng trong hộp sảnh T3 + cáp nguồn CN-A'), [IDX['LX-A'], IDX['hop-A']])
add('P-AC4', 'point', 'lo_xuyen_mai', 'MAI', 'Căn A', [on_roof(5.76, -4.40, 0.0)], 110,
    'P-AC4 – lỗ xuyên mái Ø110 + chụp chống thấm (gas + cáp CN-A)', [IDX['gA-T3']],
    note='MỚI so với khái niệm (khái niệm cho A đi K2 → S-AD → P2). Cách xà gồ XG3/XG4 (x 5,15) 0,58 m, đan DAN-05/06 0,45/0,55 m, '
         'nóc DN-2 1,0 m; trên sảnh chung (không trên căn nào); có thể gộp vào P-AC3 nếu dùng chụp chữ nhật 300×150')
add('gA-MAI', 'pipe', GAS, 'MAI', 'Căn A',
    [[5.76, -4.40, r3(roof_under(5.76))]] + roof_path([(5.76, -4.40), (2.45, -4.40), (2.45, -4.75)]), 12.7,
    gas_label(['A-ML-ngu', 'A-ML-khach'], 'trên mặt mái (giá đỡ + máng che UV) → CN-A'), [IDX['P-AC4'], IDX['CN-A']],
    note='đi phía trước hàng dàn 1 (dưới miệng thổi), đấu van dịch vụ đầu tây CN-A (tránh chụp P-AC1)')

# ---- Căn B (T2 → WC B → K1 → PN E → P1 → mặt mái → CN-B)
add('gB-ngu', 'pipe', GAS, 'T2', 'Căn B', P([1.38, -7.88, 6.22], [1.38, -7.95, 6.22], [1.38, -8.08, 6.22], [1.38, -8.12, 6.75]),
    9.52, gas_label(['B-ML-ngu'], 'xuyên T2-W14a vào trần WC B'), [IDX['B-ML-ngu']],
    note='ống ra sau dàn ở đầu x 1,35, xuyên tường ở +6,22 (trên trần thả WC B +6,17)')
add('gB-khach', 'pipe', GAS, 'T2', 'Căn B',
    P([4.03, -6.45, 6.10], [4.03, -6.45, 6.75], [4.03, -8.10, 6.75], [1.95, -8.10, 6.75], [1.85, -8.10, 6.75],
      [1.38, -8.12, 6.75]), 9.52,
    gas_label(['B-ML-khach'], 'trần khách/bếp B → WC B'), [IDX['B-ML-khach']],
    note='dọc mặt khách tường T2-W12 (qua đầu cửa PN B ở +6,75), dọc tường T2-W14b phía bếp dưới dầm D7/−8,15 '
         '(đáy +6,85), xuyên T2-W15 trên cửa WC B')
add('gB-T2', 'pipe', GAS, 'T2', 'Căn B',
    P([1.38, -8.12, 6.75], [0.70, -8.12, 6.75], [0.70, -9.50, 6.75], [0.40, -9.645, 6.75], [0.40, -9.645, 7.10]), 9.52,
    gas_label(['B-ML-ngu', 'B-ML-khach'], 'trần WC B → hộp K1'), ref('gB-ngu', 'gB-khach'),
    note='trong khoảng trần WC B (+6,17…+7,10), vào hộp K1 (khái niệm) từ trên; cáp nguồn CN-B đi chung')
add('LX-B', 'point', 'lo_xuyen_san', 'T3', 'Căn B', P([0.40, -9.645, 7.15]), 90,
    'Lỗ sàn Ø90 trong hộp K1 – gas B (ưu tiên dùng lỗ gen cũ 1*/A)', [IDX['gB-T2'], 'concept:K1'],
    note='nếu lỗ gen cũ 1*/A không còn chỗ (TH Ø90, CB Ø32, C-T1 Ø32, C-B Ø25) thì khoan Ø90 tại đây: cách dầm D5/1* 0,155, '
         'DM1/A 0,11 (≥ 0,10 ✓, sát – scan thép); nằm trong hộp K1 T2 (0,15–0,60 × −9,85…−9,55) và T3 (0,125–0,55 × '
         '−9,875…−9,60)', unc=True)
add('gB-T3', 'riser', GAS, 'T3', 'Căn B', P([0.40, -9.645, 7.15], [0.40, -9.645, 10.70]), 9.52,
    gas_label(['B-ML-ngu', 'B-ML-khach'], 'trong hộp K1 góc PN E'), [IDX['LX-B'], 'concept:K1'],
    note='hộp K1 tầng 3 chỉ chứa ống khô + thông hơi (khái niệm) – ống gas là ống khô ✓; x 0,36–0,44 để tránh bàn treo E-ban-hoc '
         '(x ≥ 0,45). Hộp K1 khái niệm (y tới −9,60) lấn 5 cm vào bục gỗ E-buc-go-hop-ong (y ≥ −9,65) → cắt bục')
add('gB-MAI', 'pipe', GAS, 'MAI', 'Căn B',
    [[0.40, -9.645, 10.70], [0.32, -9.72, 10.75], [0.32, -9.72, r3(roof_under(0.32))]] +
    roof_path([(0.32, -9.72), (0.75, -9.30), (2.25, -9.30), (2.25, -5.75), (2.45, -5.45)]), 9.52,
    gas_label(['B-ML-ngu', 'B-ML-khach'], 'qua P1 → mặt mái → CN-B'), [IDX['gB-T3'], 'concept:P1', IDX['CN-B']],
    note='dùng chung chụp P1 của khái niệm; trên mái đi ngoài giá bồn (x ≥ 2,25, giá bồn x 0–1,80), không đè cụm đồng hồ CDH '
         '(1,00; −6,45) và bơm tăng áp (1,55; −6,45)')

# ---- Văn phòng (trần VP → lỗ sàn ALC phòng server → trần server → hành lang T3 → P-AC3 → CN-VP)
add('gVP-2', 'pipe', GAS, 'T2', 'Văn phòng',
    P([13.08, -7.25, 6.72], [13.00, -7.00, 6.75], [11.92, -7.00, 6.75], [10.40, -7.00, 6.75]), 12.7,
    gas_label(['VP-ML-2'], 'trần thả VP, xuyên vách phòng họp T2-W23 trên trần'), [IDX['VP-ML-2']],
    note='xuyên vách ngăn phòng họp T2-W23 ở +6,75 (trên trần thả +6,60) – chỉ được nếu đoạn trên trần là vách nhẹ/khung; '
         'nếu là kính tới dầm thì xuyên ở ô đặc trên cửa D-VP-PH (y −9,30)', unc=True)
add('gVP-1', 'pipe', GAS, 'T2', 'Văn phòng', P([10.32, -7.25, 6.72], [10.40, -7.00, 6.75]), 12.7,
    gas_label(['VP-ML-1'], 'trần thả VP'), [IDX['VP-ML-1']])
add('gVP-T2', 'pipe', GAS, 'T2', 'Văn phòng',
    P([10.40, -7.00, 6.75], [8.39, -7.00, 6.75], [8.39, -8.05, 6.75], [8.39, -8.05, 7.10]), 12.7,
    gas_label(['VP-ML-1', 'VP-ML-2'], 'trần thả VP (+6,60…+6,90, dưới dầm thép DP)'), ref('gVP-1', 'gVP-2'),
    note='KHÔNG đi ra trần hành lang T2 như khái niệm (lõi (8,40; −4,60)): vách kính T2-W22 cao tới +6,87 sát dầm DS-B1 '
         '(đáy +6,90) – không có khe để ống qua → lên thẳng phòng server')
add('LX-VP', 'point', 'lo_xuyen_san', 'T3', 'Văn phòng', P([8.39, -8.05, 7.15]), 110,
    'Lỗ tấm sàn ALC Ø110 (giữa DP1 và DP2) – gas VP', [IDX['gVP-T2']],
    note='cách dầm DP1 (x 8,10) 0,185 m, DP2 (x 8,65) 0,18 m, giằng GS1/GS2 ≥ 1,2 m; khoan theo hướng dẫn NSX tấm ALC '
         'hoặc chừa lỗ khi lắp tấm; chèn chống cháy (sàn phòng kỹ thuật)')
add('hop-VP', 'box', 'hop_ong_ga', 'T3', 'Khu chung', P([8.30, -8.20, 7.20], [8.48, -7.98, 10.30]), None,
    'Máng ống gas VP đứng 180×220 áp tường T3-W17 (phòng server)', [IDX['LX-VP']],
    note='ống đồng = ống KHÔ (không phải ống nước); bảo ôn kín mối, không đặt tủ rack ngay dưới; nước ngưng VP không đi vào phòng này')
add('gVP-T3r', 'riser', GAS, 'T3', 'Văn phòng', P([8.39, -8.05, 7.15], [8.39, -8.05, 10.30]), 12.7,
    gas_label(['VP-ML-1', 'VP-ML-2'], 'đứng trong phòng server'), [IDX['LX-VP'], IDX['hop-VP']])
add('gVP-T3', 'pipe', GAS, 'T3', 'Văn phòng',
    P([8.39, -8.05, 10.30], [8.45, -7.90, 10.30], [8.45, -5.10, 10.30], [8.45, -5.00, 10.30], [8.45, -4.75, 10.30],
      [8.45, -4.75, 10.15]), 12.7,
    gas_label(['VP-ML-1', 'VP-ML-2'], 'trần phòng server → xuyên T3-W19 → máng hành lang'), [IDX['gVP-T3r']],
    note='cao +10,30, trên dàn SV-ML (đỉnh +9,89); xuyên tường T3-W19 có chèn chống cháy')

# ---- Căn G (T3 → hành lang)
add('gG-ngu', 'pipe', GAS, 'T3', 'Căn G', P([12.15, -6.85, 9.72], [12.15, -6.85, 10.30]), 9.52,
    gas_label(['G-ML-ngu'], 'lên trần'), [IDX['G-ML-ngu']])
add('gG-khach', 'pipe', GAS, 'T3', 'Căn G',
    P([11.93, -7.00, 9.72], [11.93, -7.00, 10.30], [12.03, -6.92, 10.30], [12.15, -6.85, 10.30]), 9.52,
    gas_label(['G-ML-khach'], 'xuyên T3-W26 sang PN G'), [IDX['G-ML-khach']])
add('gG-T3', 'pipe', GAS, 'T3', 'Căn G',
    P([12.15, -6.85, 10.30], [12.15, -5.10, 10.30], [12.15, -5.00, 10.30], [12.15, -4.75, 10.30], [12.15, -4.75, 10.15]),
    9.52, gas_label(['G-ML-khach', 'G-ML-ngu'], 'dọc tường T3-W26 phía PN, trên tủ áo → xuyên T3-W04 ra hành lang'),
    ref('gG-ngu', 'gG-khach'),
    note='cao +10,30: trên đầu cửa T3-10 (+9,40) và nóc tủ áo G (+9,90); xuyên T3-W04 cách cửa cu_0 (x ≤ 11,92) 0,23 m')
add('gHL-1', 'pipe', GAS, 'T3', 'Khu chung', P([12.15, -4.75, 10.15], [8.45, -4.75, 10.15]), 9.52,
    gas_label(['G-ML-khach', 'G-ML-ngu'], 'máng hành lang T3 (máng ốp 150×80, y −4,75)'), [IDX['gG-T3']],
    note='máng ống gas riêng sát tường T3-W04 (y −4,75, +10,15); máng cáp điện của khái niệm ở y −4,40 +10,30…+10,40 – '
         'cách nhau ≥ 0,15 m; đi dưới DN-3 (đáy +10,80) và dưới cáp E-T3c xuống DB-G')
add('gSV', 'pipe', GAS, 'T3', 'Khu chung', P([8.05, -5.08, 9.70], [8.05, -5.00, 9.70], [8.05, -4.85, 9.70], [8.05, -4.75, 10.15]),
    9.52, gas_label(['SV-ML'], 'xuyên T3-W19 ra hành lang'), [IDX['SV-ML']],
    note='ống ra sau dàn ở đầu x 8,00; chèn chống cháy lỗ xuyên tường phòng kỹ thuật')
add('gHL-2', 'pipe', GAS, 'T3', 'Khu chung', P([8.45, -4.75, 10.15], [8.05, -4.75, 10.15]), 12.7,
    gas_label(['G-ML-khach', 'G-ML-ngu', 'VP-ML-1', 'VP-ML-2'], 'máng hành lang'), ref('gHL-1', 'gVP-T3'))
add('gHL-3', 'pipe', GAS, 'T3', 'Khu chung',
    P([8.05, -4.75, 10.15], [6.20, -4.75, 10.15], [6.20, -4.45, 10.15], [6.20, -4.45, r3(roof_under(6.20))]), 12.7,
    gas_label(['G-ML-khach', 'G-ML-ngu', 'VP-ML-1', 'VP-ML-2', 'SV-ML'], 'máng trần sảnh T3 → P-AC3'),
    ref('gHL-2', 'gSV'),
    note='5 cặp ống + 3 cáp tín hiệu + cáp nguồn CN-G/CN-VP/CN-SV; cách cột thép C8 (6,80; −5,00) 0,14 m; '
         'cắt dưới cáp E-SUB (+10,40) và trên cáp E-BTA (+10,00) của khái niệm')
add('P-AC3', 'point', 'lo_xuyen_mai', 'MAI', 'Khu chung', [on_roof(6.20, -4.45, 0.0)], 160,
    'P-AC3 – lỗ xuyên mái (2 ống lồng Ø110) + chụp chống thấm: gas G, VP, SV + cáp', [IDX['gHL-3'], 'concept:P-AC3'],
    note='vị trí theo khái niệm (giữa DAN-05/06, cách nóc 0,60); cũng nhận cáp bơm tăng áp + ổ cắm mái (E-BTA); chụp thấp '
         'hơn đáy CN-SV (+11,63)')
add('gVP-MAI', 'pipe', GAS, 'MAI', 'Văn phòng',
    [[6.20, -4.45, r3(roof_under(6.20))]] + roof_path([(6.20, -4.45), (5.40, -4.45), (5.33, -4.80)]), 12.7,
    gas_label(['VP-ML-1', 'VP-ML-2'], 'trên mái → CN-VP'), [IDX['P-AC3'], IDX['CN-VP']])
add('gG-MAI', 'pipe', GAS, 'MAI', 'Căn G',
    [[6.20, -4.45, r3(roof_under(6.20))]] + roof_path([(6.20, -4.45), (6.50, -4.45), (6.50, -5.70), (5.40, -5.70), (5.33, -5.40)]),
    9.52, gas_label(['G-ML-khach', 'G-ML-ngu'], 'trên mái, vòng đầu giá → CN-G'), [IDX['P-AC3'], IDX['CN-G']])
add('gSV-MAI', 'pipe', GAS, 'MAI', 'Khu chung',
    [[6.20, -4.45, r3(roof_under(6.20))]] + roof_path([(6.20, -4.45), (6.33, -4.80)]), 9.52,
    gas_label(['SV-ML'], 'trên mái → CN-SV'), [IDX['P-AC3'], IDX['CN-SV']])

# ---- Căn D (T3 dưới mái → P-AC1 → CN-D)
add('gD-ngu', 'pipe', GAS, 'T3', 'Căn D',
    P([2.05, -3.40, 9.70], [2.10, -3.40, 10.30], [3.25, -3.40, 10.30], [3.25, -3.50, 10.30], [3.25, -3.85, 10.30]), 9.52,
    gas_label(['D-ML-ngu'], 'dọc tường T3-W27/W22 phía PN, xuyên T3-W22 sang bếp D'), [IDX['D-ML-ngu']],
    note='không đi qua WC D; xuyên tường T3-W22 ở +10,30')
add('gD-khach', 'pipe', GAS, 'T3', 'Căn D',
    P([4.02, -2.10, 9.70], [4.02, -2.15, 10.30], [4.02, -3.85, 10.30], [3.25, -3.85, 10.30]), 12.7,
    gas_label(['D-ML-khach'], 'dọc mặt khách tường T3-W21 (trên cửa PN D) → bếp D'), [IDX['D-ML-khach']])
add('gD-T3', 'pipe', GAS, 'T3', 'Căn D', P([3.25, -3.85, 10.30], [3.25, -4.62, 10.30], [3.25, -4.62, r3(roof_under(3.25))]),
    12.7, gas_label(['D-ML-ngu', 'D-ML-khach'], 'trần bếp D → P-AC1'), ref('gD-ngu', 'gD-khach'),
    note='trên tủ bếp trên (+9,40); lên P-AC1 cách xà gồ XG1 (x 3,50) 0,22 m')
add('P-AC1', 'point', 'lo_xuyen_mai', 'MAI', 'Căn D', [on_roof(3.25, -4.62, 0.0)], 110,
    'P-AC1 – lỗ xuyên mái Ø110 + chụp (gas + cáp CN-D)', [IDX['gD-T3'], 'concept:P-AC1'], note='vị trí theo khái niệm')
add('gD-MAI', 'pipe', GAS, 'MAI', 'Căn D',
    [[3.25, -4.62, r3(roof_under(3.25))]] + roof_path([(3.25, -4.62), (3.42, -4.62), (3.47, -4.80)]), 12.7,
    gas_label(['D-ML-ngu', 'D-ML-khach'], 'trên mái → CN-D'), [IDX['P-AC1'], IDX['CN-D']])

# ---- Căn E (T3 dưới mái → P-AC2 → CN-E)
add('gE-ngu', 'pipe', GAS, 'T3', 'Căn E',
    P([2.35, -7.40, 9.70], [2.40, -7.40, 10.40], [2.40, -7.30, 10.40], [2.40, -7.20, 10.40], [3.25, -7.20, 10.40]), 9.52,
    gas_label(['E-ML-ngu'], 'xuyên T3-W23 sang khách E'), [IDX['E-ML-ngu']])
add('gE-khach', 'pipe', GAS, 'T3', 'Căn E', P([6.60, -6.30, 9.70], [6.60, -6.30, 10.40], [3.25, -6.30, 10.40]), 9.52,
    gas_label(['E-ML-khach'], 'dưới mái khách E (máng ốp)'), [IDX['E-ML-khach']],
    note='đi dưới xà gồ XG4 (x 5,15, đáy +10,90) và XG2 (x 3,50, đáy +10,81)')
add('gE-T3', 'pipe', GAS, 'T3', 'Căn E',
    P([3.25, -7.20, 10.40], [3.25, -6.30, 10.40], [3.25, -5.68, 10.40], [3.25, -5.68, r3(roof_under(3.25))]), 9.52,
    gas_label(['E-ML-ngu', 'E-ML-khach'], 'dưới mái khách E → P-AC2'), ref('gE-ngu', 'gE-khach'))
add('P-AC2', 'point', 'lo_xuyen_mai', 'MAI', 'Căn E', [on_roof(3.25, -5.68, 0.0)], 110,
    'P-AC2 – lỗ xuyên mái Ø110 + chụp (gas + cáp CN-E)', [IDX['gE-T3'], 'concept:P-AC2'],
    note='DỜI 0,30 m so với khái niệm (3,25; −5,38): vị trí khái niệm nằm NGAY DƯỚI dàn CN-B (x 2,50–3,30 × y −5,55…−5,25) – '
         'chụp chống thấm dưới dàn khó thi công/bảo trì; vị trí mới ra ngoài giá (giá y ≥ −5,60), cách đan DAN-07 0,37 m, '
         'xà gồ XG2 0,22 m, vẫn trên khách E')
add('gE-MAI', 'pipe', GAS, 'MAI', 'Căn E',
    [[3.25, -5.68, r3(roof_under(3.25))]] + roof_path([(3.25, -5.68), (3.47, -5.68), (3.47, -5.45)]), 9.52,
    gas_label(['E-ML-ngu', 'E-ML-khach'], 'trên mái → CN-E'), [IDX['P-AC2'], IDX['CN-E']])

# ================================================================== CONDENSATE
NG = 'ong_nuoc_ngung'
add('nA-khach', 'pipe', NG, 'T2', 'Căn A', P([4.02, -1.75, 5.99], [3.91, -1.80, 5.988], [3.84, -1.80, 5.987], [3.84, -2.45, 5.977]),
    21, 'Ống nước ngưng uPVC D21 bọc xốp – A khách (xuyên T2-W06)', [IDX['A-ML-khach']],
    note='đi âm mặt PN tường T2-W06 ngay dưới đáy dàn A-ML-ngu')
add('nA-ngu', 'pipe', NG, 'T2', 'Căn A', P([3.80, -2.45, 5.99], [3.84, -2.45, 5.977]), 21,
    'Ống nước ngưng D21 – A ngủ', [IDX['A-ML-ngu']])
add('nA', 'pipe', NG, 'T2', 'Căn A',
    P([3.84, -2.45, 5.977], [3.84, -3.72, 5.955], [2.70, -3.72, 5.935], [2.70, -3.84, 5.933], [2.70, -3.95, 5.931],
      [2.70, -3.95, 4.05], [2.28, -4.02, 3.98]), 27,
    'Ống nước ngưng uPVC D27 (2 dàn A) dốc 1,7 % → xi phông lavabo A', ref('nA-khach', 'nA-ngu'),
    note='dọc mặt PN tường T2-W06/T2-W07 qua đầu cửa PN A (+5,80) ở +5,94 – đoạn qua đầu cửa đi NỔI trong nẹp (không đục lanh tô); '
         'xuyên T2-W07a ở x 2,70 (ngoài nóc tủ áo x ≤ 2,60) vào góc WC A, đi âm tường WC xuống xi phông lavabo')
add('xp-A', 'point', 'xi_phong_nuoc_ngung', 'T2', 'Căn A', P([2.28, -4.02, 3.98]), 32,
    'Xi phông lavabo A 2 ngả (nhánh phụ nước ngưng)', [IDX['nA'], 'concept:lõi "lavabo A (dời lỗ)" (1,55; −4,15)',
                                                         'concept:C-1-RUA', 'concept:K1'],
    note='nối kín vào xi phông có nút nước (chặn mùi); lavabo A → lõi sàn (1,55; −4,15) → ống góp trần T1 C-1-RUA → K1')

add('nB-khach', 'pipe', NG, 'T2', 'Căn B',
    P([4.02, -6.45, 5.99], [4.01, -6.47, 5.989], [4.01, -7.85, 5.968], [3.915, -7.85, 5.967], [3.84, -7.85, 5.966],
      [2.18, -7.85, 5.935]), 21,
    'Ống nước ngưng D21 – B khách (mặt khách T2-W12, xuyên T2-W12c, dọc mặt PN B)', [IDX['B-ML-khach']],
    note='đi nổi trong nẹp mặt khách tường T2-W12 qua đầu cửa PN B (+5,80) ở +5,97 (tránh tủ áo B bên PN), xuyên T2-W12c '
         'ở y −7,85 (phần tường đặc), dọc mặt PN tường T2-W14b dưới dàn B-ML-ngu')
add('nB-ngu', 'pipe', NG, 'T2', 'Căn B', P([2.15, -7.86, 5.99], [2.18, -7.85, 5.935]), 21,
    'Ống nước ngưng D21 – B ngủ', [IDX['B-ML-ngu']])
add('nB', 'pipe', NG, 'T2', 'Căn B',
    P([2.18, -7.85, 5.935], [1.30, -7.85, 5.92], [1.30, -7.95, 5.918], [1.30, -8.05, 5.916], [0.75, -8.05, 5.905],
      [0.75, -8.05, 4.05], [0.55, -8.20, 3.98]), 27,
    'Ống nước ngưng D27 (2 dàn B) → xi phông lavabo B', ref('nB-khach', 'nB-ngu'),
    note='xuyên T2-W14a vào WC B, đi âm tường WC xuống xi phông lavabo B')
add('xp-B', 'point', 'xi_phong_nuoc_ngung', 'T2', 'Căn B', P([0.55, -8.20, 3.98]), 32,
    'Xi phông lavabo B 2 ngả (nhánh phụ nước ngưng)', [IDX['nB'], 'concept:lõi "lavabo B" (0,45; −8,40)', 'concept:K1'])

add('nVP-2', 'pipe', NG, 'T2', 'Văn phòng',
    P([13.10, -7.10, 6.86], [13.10, -6.85, 6.856], [11.92, -6.85, 6.840], [9.50, -6.85, 6.81]), 27,
    'Ống nước ngưng D27 bọc xốp – cassette phòng họp (bơm sẵn, đẩy lên +6,86)', [IDX['VP-ML-2']],
    note='xuyên vách T2-W23 trên trần thả cùng ống gas', unc=True)
add('nVP-1', 'pipe', NG, 'T2', 'Văn phòng', P([9.50, -7.10, 6.84], [9.50, -6.85, 6.83]), 27,
    'Ống nước ngưng D27 – cassette VP', [IDX['VP-ML-1']])
add('nVP', 'pipe', NG, 'T2', 'Văn phòng',
    P([9.50, -6.85, 6.81], [8.25, -6.85, 6.795], [8.25, -7.45, 6.787], [8.075, -7.45, 6.785], [7.95, -7.45, 6.783],
      [6.92, -7.45, 6.77], [6.92, -7.45, 4.05], [7.02, -7.72, 3.98]), 27,
    'Ống nước ngưng D27 (2 cassette) dốc 1,2 % → trần WC VP → xi phông lavabo VP', ref('nVP-2', 'nVP-1'),
    note='trong khoảng trần VP dưới đáy dầm thép DP (≥ +6,90); xuyên T2-W16b vào trần WC VP, xuống âm góc tường T2-W17/W18a')
add('xp-VP', 'point', 'xi_phong_nuoc_ngung', 'T2', 'Văn phòng', P([7.02, -7.72, 3.98]), 32,
    'Xi phông lavabo VP 2 ngả (nhánh phụ nước ngưng)',
    [IDX['nVP'], 'concept:lõi "lavabo VP" (7,05; −7,75)', 'concept:C-A-RUA', 'concept:K1'])

add('nD-ngu', 'pipe', NG, 'T3', 'Căn D', P([2.05, -3.40, 9.59], [2.10, -3.50, 9.588], [2.10, -3.60, 9.586], [2.32, -3.62, 9.582]),
    21, 'Ống nước ngưng D21 – D ngủ (xuyên T3-W27 vào WC D)', [IDX['D-ML-ngu']])
add('nD-khach', 'pipe', NG, 'T3', 'Căn D',
    P([4.02, -2.10, 9.59], [4.02, -3.45, 9.57], [4.02, -3.62, 9.567], [2.52, -3.62, 9.545], [2.42, -3.62, 9.543],
      [2.32, -3.62, 9.541]), 21,
    'Ống nước ngưng D21 – D khách (mặt khách T3-W21 → bếp D → xuyên T3-W28)', [IDX['D-ML-khach']],
    note='đi nổi trong nẹp: qua đầu cửa PN D (+9,40) ở +9,57, dọc mặt bếp tường T3-W22')
add('nD', 'pipe', NG, 'T3', 'Căn D',
    P([2.32, -3.62, 9.54], [2.32, -4.45, 9.525], [2.32, -4.45, 7.75], [2.18, -4.62, 7.70]), 27,
    'Ống nước ngưng D27 (2 dàn D) → xi phông lavabo D', ref('nD-ngu', 'nD-khach'),
    note='dọc mặt WC tường T3-W28 qua đầu cửa WC D (+9,40) ở +9,53, xuống âm tường cạnh lavabo')
add('xp-D', 'point', 'xi_phong_nuoc_ngung', 'T3', 'Căn D', P([2.18, -4.62, 7.70]), 32,
    'Xi phông lavabo D 2 ngả (nhánh phụ nước ngưng)',
    [IDX['nD'], 'concept:lõi "lavabo D" (1,55; −4,70)', 'concept:T3D-RUA', 'concept:K2'])

add('nE-ngu', 'pipe', NG, 'T3', 'Căn E',
    P([2.35, -7.40, 9.59], [3.46, -7.40, 9.573], [3.56, -7.42, 9.571], [3.66, -7.42, 9.570], [5.12, -7.42, 9.548],
      [5.21, -7.42, 9.547], [5.30, -7.42, 9.546], [6.55, -7.42, 9.528]), 21,
    'Ống nước ngưng D21 – E ngủ → WC E (đi nổi trong nẹp trên đầu cửa)', [IDX['E-ML-ngu']],
    note='qua đầu cửa T3-07, ô T3-06, cửa WC E (+9,40) ở +9,53…+9,57; xuyên T3-W25 và T3-W30; trên nóc tủ lạnh E (+9,05). '
         'Phương án khác: vào ống TM-D60 cũ trong K1 nếu dò được chân ống (khái niệm)')
add('nE-khach', 'pipe', NG, 'T3', 'Căn E', P([6.62, -7.15, 9.59], [6.62, -7.22, 9.589], [6.58, -7.30, 9.587], [6.58, -7.42, 9.585]),
    21, 'Ống nước ngưng D21 – E khách (xuyên T3-W29 vào WC E)', [IDX['E-ML-khach']],
    note='đi nổi mặt khách E (không đục tường T3-W15 phía phòng server)')
add('nE', 'pipe', NG, 'T3', 'Căn E', P([6.58, -7.42, 9.528], [6.58, -7.42, 7.75], [6.45, -7.70, 7.70]), 27,
    'Ống nước ngưng D27 (2 dàn E) → xi phông lavabo E', ref('nE-ngu', 'nE-khach'))
add('xp-E', 'point', 'xi_phong_nuoc_ngung', 'T3', 'Căn E', P([6.45, -7.70, 7.70]), 32,
    'Xi phông lavabo E 2 ngả (nhánh phụ nước ngưng)',
    [IDX['nE'], 'concept:lõi "lavabo E (dời về y −8,40)" (6,40; −8,40)', 'concept:T3E-RUA', 'concept:K3'])

add('nG-ngu', 'pipe', NG, 'T3', 'Căn G', P([12.12, -7.72, 9.59], [12.03, -7.80, 9.588], [11.93, -7.92, 9.582]), 21,
    'Ống nước ngưng D21 – G ngủ (xuyên T3-W26)', [IDX['G-ML-ngu']])
add('nG-khach', 'pipe', NG, 'T3', 'Căn G', P([11.93, -7.85, 9.59], [11.93, -7.92, 9.581]), 21,
    'Ống nước ngưng D21 – G khách', [IDX['G-ML-khach']])
add('nG', 'pipe', NG, 'T3', 'Căn G',
    P([11.93, -7.92, 9.58], [11.93, -9.40, 9.558], [10.62, -9.40, 9.538], [10.62, -9.86, 9.531], [10.62, -9.90, 9.53],
      [10.62, -9.90, 7.80], [10.60, -9.65, 7.75]), 27,
    'Ống nước ngưng D27 (2 dàn G) → xi phông chậu bếp G', ref('nG-ngu', 'nG-khach'),
    note='dọc mặt khách tường T3-W26, trên nóc tủ bếp trên (+9,40), xuống âm tường T3-W02 sau tủ bếp')
add('xp-G', 'point', 'xi_phong_nuoc_ngung', 'T3', 'Căn G', P([10.60, -9.65, 7.75]), 42,
    'Xi phông chậu bếp G có nhánh phụ nước ngưng',
    [IDX['nG'], 'concept:lõi "chậu bếp G (tấm ALC)" (10,55; −9,55)', 'concept:T3G-BEP', 'concept:K3'],
    note='nên kèm bẫy mỡ dưới chậu (khái niệm)')

add('nSV', 'pipe', NG, 'T3', 'Khu chung',
    P([8.78, -5.04, 9.59], [8.78, -5.00, 9.589], [8.78, -4.85, 9.586], [8.95, -4.05, 9.574], [15.80, -4.05, 9.47],
      [16.25, -4.05, 9.463], [16.30, -4.05, 9.40]), 21,
    'Ống nước ngưng D21 – máy lạnh server → mép hành lang → ống mưa DP-TRUOC-2', [IDX['SV-ML'], 'concept:DP-TRUOC-2'],
    note='ra khỏi phòng server ngay sau dàn (xuyên T3-W19), đi mép ngoài hành lang (y −4,05) dưới mái, dốc 1,5 %; '
         'cách trục cáp R-NGOAI (15,95; −4,20) ≈ 0,1 m')
add('xp-SV', 'point', 'pheu_nuoc_ngung', 'T3', 'Khu chung', P([16.30, -4.05, 9.40]), 60,
    'Phễu hở + tê nhánh vào ống mưa DP-TRUOC-2 Ø90', [IDX['nSV'], 'concept:DP-TRUOC-2'],
    note='xả gián tiếp (khe hở) – ống mưa không nối cống bẩn nên không cần xi phông; khái niệm chọn')

# ================================================================== POWER (DB → dàn nóng)  + isolators + MCB
CAB = 'tuyen_day'
LEN_CAB = {}


def cable(key, fl, flat, pts, sq, mcb, board, cn, join, note=''):
    add(key, 'pipe', CAB, fl, flat, pts, 20,
        f'Cáp nguồn {cn} Cu/PVC 3×{sq} mm² trong ống PVC Ø20 – MCB 2P {mcb}A tại {board}',
        [f'concept:{board}', join], circuit=f'{board} / ĐH-{cn}', note=note)


cable('cA', 'T2', 'Căn A', P([7.92, -2.00, 5.10], [7.92, -2.00, 6.80], [6.60, -2.00, 6.80], [6.60, -4.30, 6.80],
                             [5.82, -4.30, 6.80], [5.82, -4.30, 7.10]), '2,5', 20, 'DB-A', 'CN-A', IDX['gA-T2'],
      'lên trần cạnh tủ, dọc tường T2-W10 phía bếp, vào ống lồng LX-A cùng ống gas; lên mái theo hộp ống A → P-AC4')
cable('cB', 'T2', 'Căn B', P([7.97, -5.65, 5.10], [7.97, -5.65, 6.80], [4.10, -5.65, 6.80], [4.10, -6.45, 6.80]), '2,5', 20,
      'DB-B', 'CN-B', IDX['gB-khach'], 'nhập tuyến ống gas B tại dàn B-ML-khach rồi đi chung tới K1 → P1')
cable('cVP', 'T2', 'Văn phòng', P([10.70, -5.22, 5.10], [10.70, -5.30, 6.80], [10.70, -6.95, 6.80]), '4', 25, 'DB-VP', 'CN-VP',
      IDX['gVP-T2'], 'nhập tuyến ống gas VP trong trần thả → phòng server → hành lang → P-AC3')
cable('cD', 'T3', 'Căn D', P([6.70, -3.60, 8.70], [6.70, -3.58, 10.36], [4.08, -3.58, 10.36], [4.08, -3.85, 10.36]), '4', 25,
      'DB-D', 'CN-D', IDX['gD-T3'], 'dọc mặt khách tường T3-W12 rồi vào tuyến gas D → P-AC1')
cable('cE', 'T3', 'Căn E', P([5.35, -5.12, 8.70], [5.35, -5.12, 10.46], [3.32, -5.12, 10.46], [3.32, -5.68, 10.46]), '2,5', 20,
      'DB-E', 'CN-E', IDX['gE-T3'], 'dọc mặt E tường T3-W10 dưới mái → P-AC2')
cable('cG', 'T3', 'Căn G', P([10.80, -5.12, 8.70], [10.80, -5.12, 10.25], [10.80, -5.00, 10.25], [10.80, -4.78, 10.20]), '4', 25,
      'DB-G', 'CN-G', IDX['gHL-1'], 'xuyên T3-W04 (chung lỗ với cáp E-T3c của khái niệm) vào máng gas hành lang → P-AC3')
cable('cSV', 'T3', 'Khu chung', P([6.82, -6.45, 8.70], [6.82, -6.45, 10.05], [6.95, -5.20, 10.05], [6.95, -5.00, 10.05],
                                  [6.95, -4.80, 10.12]), '2,5', 16, 'TĐ-C', 'CN-SV', IDX['gHL-3'],
      'theo tuyến E-BTA của khái niệm, xuyên T3-W16 trên cửa phòng server (+10,05 > đầu cửa +9,40) → máng sảnh → P-AC3')
# roof cables penetration -> isolator -> unit
ROOFC = [('rcA', 'CN-A', 'Căn A', 'P-AC4', [(5.80, -4.36), (2.42, -4.36), (2.42, -4.62)]),
         ('rcB', 'CN-B', 'Căn B', 'concept:P1', [(0.36, -9.68), (0.79, -9.26), (2.21, -9.26), (2.21, -5.62), (2.42, -5.58)]),
         ('rcD', 'CN-D', 'Căn D', 'P-AC1', [(3.29, -4.58), (3.40, -4.60)]),
         ('rcE', 'CN-E', 'Căn E', 'P-AC2', [(3.29, -5.72), (3.40, -5.72), (3.40, -5.58)]),
         ('rcVP', 'CN-VP', 'Văn phòng', 'P-AC3', [(6.16, -4.41), (5.40, -4.41), (5.40, -4.62)]),
         ('rcG', 'CN-G', 'Căn G', 'P-AC3', [(6.24, -4.41), (6.54, -4.41), (6.54, -5.74), (5.40, -5.74), (5.40, -5.58)]),
         ('rcSV', 'CN-SV', 'Khu chung', 'P-AC3', [(6.24, -4.49), (6.38, -4.62)])]
OU_BY = {o[0]: o for o in OU}
for key, cn, flat, pen, pts in ROOFC:
    o = OU_BY[cn]
    pid = IDX.get(pen, pen)
    add(key, 'pipe', CAB, 'MAI', flat, roof_path(pts, 0.12), 20,
        f'Cáp nguồn + tín hiệu {cn} trên mái (ống PVC chống UV) → cầu dao cách ly',
        [pid, IDX[cn]], circuit=f'ĐH-{cn}')
MCB = {'CN-A': ('DB-A', 20, '2,5'), 'CN-B': ('DB-B', 20, '2,5'), 'CN-VP': ('DB-VP', 25, '4'), 'CN-D': ('DB-D', 25, '4'),
       'CN-E': ('DB-E', 20, '2,5'), 'CN-G': ('DB-G', 25, '4'), 'CN-SV': ('TĐ-C', 16, '2,5')}
for key, flat, ins, box, spec, kw, iso in OU:
    b, a, sq = MCB[key]
    add('iso-' + key, 'point', 'cau_dao_cach_ly', 'MAI', flat, [on_roof(iso[0], iso[1], 0.0)[:2] + [11.80]], None,
        f'Cầu dao cách ly 2P {a}A IP65 cạnh {key}', [IDX[key]], circuit=f'{b} / ĐH-{key}',
        note='ngắt tại chỗ khi bảo trì dàn nóng (trong tầm nhìn của thợ); hộp nhựa IP65 có nắp')
BOARDS = {b['id']: b for b in C['electrical']['boards']}
for key, (b, a, sq) in MCB.items():
    pos = BOARDS[b]['pos']
    flat = OU_BY[key][1]
    add('cb-' + key, 'point', 'cb_dieu_hoa', BOARDS[b]['fl'], flat, P([pos[0], pos[1], pos[2]]), None,
        f'MCB 2P {a}A – {key} (dàn nóng điều hòa)', [f'concept:{b}', IDX['iso-' + key]], circuit=f'{b} / ĐH-{key}',
        note=f'mạch riêng trong {b}; cáp 3×{sq} mm²; dàn lạnh lấy nguồn + tín hiệu từ dàn nóng qua cáp 4×1,5 đi kèm ống gas '
             f'(theo hãng; nếu hãng cấp nguồn ở dàn lạnh thì đổi điểm đấu, giữ tuyến)')

# ================================================================== T1: nhà chủ – dời 3 dàn nóng 2023
T1NOTE = ('ĐỀ XUẤT KÈM – CHỦ NHÀ CHỌN: 4 cục nóng 2023 trên mái BTCT cũ (dh-5…dh-8) mất chỗ vì mái cũ thành sàn T3; '
          'giá GD-CN chỉ có 6 ô cho 6 căn → 3 máy lạnh T1 của nhà chủ (dh-1, dh-2, dh-3) cần chỗ đặt dàn nóng mới')
add('CN-T1-1', 'box', 'dieu_hoa_dan_nong', 'T1', 'Nhà chủ', P([0.15, -6.00, 1.95], [0.45, -5.20, 2.50]), None,
    'CN-T1-1 – dàn nóng cũ 12k (PN1) treo tường lam sân sau', ['dh-1', 'dh-5'],
    note=T1NOTE + '; dàn thổi ra qua lam LAM-SS (tường hậu x 0), lấy gió từ sân sau; đáy +1,95, dưới ống hút mùi +2,60; '
         'nguồn giữ mạch CB 1P-16A 2023 (dh-25/26/27), cáp liên kết mới đi kèm ống gas', unc=True)
add('CN-T1-2', 'box', 'dieu_hoa_dan_nong', 'T1', 'Nhà chủ', P([0.15, -7.00, 1.95], [0.45, -6.15, 2.60]), None,
    'CN-T1-2 – dàn nóng cũ 18k (phòng ăn) treo tường lam sân sau', ['dh-2', 'dh-7'], note=T1NOTE, unc=True)
add('CN-T1-3', 'box', 'dieu_hoa_dan_nong', 'T1', 'Nhà chủ', P([0.15, -7.95, 1.95], [0.45, -7.15, 2.50]), None,
    'CN-T1-3 – dàn nóng cũ 12k (PN2) treo tường lam sân sau', ['dh-3', 'dh-8'], note=T1NOTE, unc=True)
add('gia-T1', 'box', 'gia_do_cuc_nong', 'T1', 'Nhà chủ', P([0.15, -8.00, 1.85], [0.50, -5.15, 1.95]), None,
    'Giá treo 3 dàn nóng T1 (thép V50 mạ kẽm) trên tường lam sân sau', ref('CN-T1-1', 'CN-T1-2', 'CN-T1-3'),
    note='đáy +1,85 chừa lối đi sân sau rộng ≈ 1,2 m và nắp hầm tự hoại; dàn cách nhau 0,15 m', unc=True)
add('gT1-1', 'pipe', GAS, 'T1', 'Nhà chủ',
    P([1.88, -2.85, 2.95], [1.88, -2.85, 3.10], [1.88, -3.95, 3.10], [1.88, -4.85, 3.10], [1.97, -4.92, 3.10],
      [1.97, -5.28, 3.10], [1.88, -5.45, 3.10], [1.77, -5.45, 3.10], [1.60, -5.45, 2.75], [0.62, -5.45, 2.75],
      [0.62, -5.60, 2.75], [0.50, -5.60, 2.30]), 9.52,
    'Ống đồng 6,35/9,52 mới + cáp liên kết 4×1,5 – dh-1 (PN1) → CN-T1-1', ['dh-1', 'dh-17', 'dh-25', IDX['CN-T1-1']],
    note=T1NOTE + '; dọc tường trục 1 dưới dầm D3/1 (+3,25), qua góc PN3, xuyên T1-E10 trên cửa sổ S7; ống cũ dh-17 cắt bịt', unc=True)
add('gT1-2', 'pipe', GAS, 'T1', 'Nhà chủ',
    P([10.80, -7.90, 2.95], [10.80, -7.97, 3.10], [6.95, -7.97, 3.10], [6.88, -7.97, 2.92], [6.25, -7.97, 2.92],
      [6.18, -7.97, 3.10], [1.97, -7.97, 3.10], [1.87, -7.97, 3.10], [1.60, -7.97, 2.75], [0.68, -7.97, 2.75],
      [0.68, -6.60, 2.75], [0.50, -6.60, 2.30]), 12.7,
    'Ống đồng 6,35/12,7 mới + cáp liên kết 4×1,5 – dh-2 (phòng ăn 18k) → CN-T1-2', ['dh-2', 'dh-19', 'dh-26', IDX['CN-T1-2']],
    note=T1NOTE + '; trần phòng ăn (hộp trần/máng ốp) rồi luồn dưới dầm D6 (y −7,93…−8,13) qua hành lang, xuyên T1-E11 '
                  'phần tường đặc y −8,10…−7,76; hạ xuống +2,92 ở dải trần thả hành lang (x 6,25–6,90) để chui dưới ống BR-BEP-A, '
                  'và +2,75 trong sân sau để chui dưới ống góp C-1-XI/C-1-RUA; dài ≈ 13 m (thêm gas theo hãng)', unc=True)
add('gT1-3', 'pipe', GAS, 'T1', 'Nhà chủ',
    P([11.12, -8.19, 2.95], [11.12, -8.19, 3.10], [11.10, -8.05, 3.10], [10.85, -8.05, 3.10], [6.95, -8.05, 3.10],
      [6.88, -8.05, 2.92], [6.25, -8.05, 2.92], [6.18, -8.05, 3.10], [1.97, -8.05, 3.10], [1.87, -8.05, 3.10],
      [1.60, -8.05, 2.75], [0.60, -8.05, 2.75], [0.60, -7.55, 2.75], [0.50, -7.55, 2.30]), 9.52,
    'Ống đồng 6,35/9,52 mới + cáp liên kết 4×1,5 – dh-3 (PN2) → CN-T1-3', ['dh-3', 'dh-21', 'dh-27', IDX['CN-T1-3']],
    note=T1NOTE + '; xuyên tường trục 3 (T1-E08) dưới dầm D4/3, đi cặp với ống dh-2', unc=True)

# ================================================================== 2023 items removed / kept
add('td-CN12', 'box', 'thao_do', 'T3', 'Nhà chủ', P([0.10, -0.46, 7.20], [1.80, -0.16, 7.95]), None,
    'Tháo 2 cục nóng 2023 + bệ H=200 góc 1*/C (sàn T3 mới)', ['dh-5', 'dh-6', 'dh-30'],
    note='thu hồi gas trước khi tháo; 1 cục (PN1 T1) dời xuống sân sau = CN-T1-1, cục còn lại (PN3 T2 cũ) dự phòng / dùng cho server')
add('td-CN34', 'box', 'thao_do', 'T3', 'Nhà chủ', P([5.25, -9.90, 7.20], [6.90, -9.60, 7.95]), None,
    'Tháo 2 cục nóng 2023 + bệ H=200 cạnh trục A (sàn bếp/WC E mới)', ['dh-7', 'dh-8', 'dh-31'],
    note='dời xuống sân sau = CN-T1-2 (18k) và CN-T1-3 (12k)')
add('td-T2', 'box', 'thao_do', 'T2', 'Căn A', P([-0.25, -2.30, 2.70], [0.50, 0.00, 6.75]), None,
    'Tháo dàn lạnh PN3 T2 cũ (dh-4) + ống gas/ngưng/dây cũ', ['dh-4', 'dh-15', 'dh-16', 'dh-23', 'dh-28', 'dh-29'],
    note='PN3 cũ nay là PN A (dàn mới A-ML-ngu ở tường x 3,86). Ống ngưng T1 dh-10 (góc 1*/C) GIỮ cho PN1 T1. '
         'Bộ dh-4 + 1 cục nóng cũ có thể dùng lại cho phòng server nếu còn tốt (12k ≥ 9k cần)')
add('td-T1ga', 'point', 'thao_do', 'T1', 'Nhà chủ', P([7.19, -9.89, 2.95]), None,
    'Cắt, hàn bịt đầu ống gas T1 cũ đi lên mái cũ (dh-17, dh-19, dh-21)', ['dh-17', 'dh-19', 'dh-21'],
    note='đoạn đứng lên mái +7,20 cũ (góc 1*/C và 2/A) không còn dùng; ống nước ngưng T1 dh-9…dh-14 GIỮ')

# ================================================================== write wall sleeves later (after check)
# =============================================================================================================
# CHECKS
# =============================================================================================================


def pip(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xi:
                ins = not ins
    return ins


def samples(pts, step=0.02):
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.dist(a, b)
        n = max(1, int(L / step))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / n
            yield [a[j] + t * (b[j] - a[j]) for j in range(3)], i


RAD = {GAS: 0.04, NG: 0.02, CAB: 0.012}

# obstacles --------------------------------------------------------------------
COLS = []
for c in S['columns']:
    for bb in c.get('b', []):
        COLS.append((c['ref'], bb))
for m in S['steel']:
    if m.get('role') == 'column':
        s, e = m['start'], m['end']
        w = (m.get('bh') or [100, 100])[0] / 2000.0
        COLS.append((m['tag'], [s[0] - w, s[1] - w, min(s[2], e[2]), s[0] + w, s[1] + w, max(s[2], e[2])]))
BEAMS = []
for b in S['beams']:
    if b['ref'] == 'SE-NO':
        continue
    for bb in b.get('b', []):
        BEAMS.append((b['ref'], bb))
STEEL = [m for m in S['steel'] if m.get('role') != 'column']


def in_box(p, bb, r=0.0):
    return (bb[0] - r < p[0] < bb[3] + r and bb[1] - r < p[1] < bb[4] + r and bb[2] - r < p[2] < bb[5] + r)


def steel_hit(p, m, r):
    s, e = m['start'], m['end']
    d = [e[i] - s[i] for i in range(3)]
    L2 = sum(v * v for v in d)
    if L2 == 0:
        return False
    t = sum((p[i] - s[i]) * d[i] for i in range(3)) / L2
    if t < -0.02 or t > 1.02:
        return False
    q = [s[i] + t * d[i] for i in range(3)]
    b, h = [(v or 50) / 1000.0 for v in (m.get('bh') or [50, 50])]
    if (m.get('kind') == 'rod') or m.get('sec', '').startswith('D'):
        return math.dist(p, q) < max(b, h) / 2 + r
    horiz = math.hypot(p[0] - q[0], p[1] - q[1])
    return horiz < b / 2 + r and abs(p[2] - q[2]) < h / 2 + r


WALLS = []
for w in S['walls']:
    if w.get('mat') == 'pipe_box':      # hộp gen: khái niệm mở rộng (K1/K2), ống đi TRONG hộp
        continue
    for h in w.get('h', []):
        WALLS.append((w['ref'], w['fl'], h))


def wall_hit(p):
    for ref_, fl, h in WALLS:
        a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
        u, v = (p[0], p[1]) if a == 0 else (p[1], p[0])
        if not (min(s0, s1) < u < max(s0, s1) and min(p0, p1) < v < max(p0, p1)):
            continue
        t = (u - s0) / (s1 - s0) if s1 != s0 else 0
        zb = zb0 + t * (zb1 - zb0)
        zt = zt0 + t * (zt1 - zt0)
        if zb < p[2] < zt:
            return ref_
    return None


OPEN = []      # wall openings (doors / windows / vents / glazing / grille / passage)
for w in S['walls']:
    if not w.get('op'):
        continue
    ax_ = w.get('ax')
    ac = w.get('across')
    for s0, s1, z0, z1, cls, oid in w['op']:
        if cls in ('I', 'C'):
            continue
        if ax_ == 'x':
            bb = [min(s0, s1), ac[0] - 0.03, z0, max(s0, s1), ac[1] + 0.03, z1]
        else:
            bb = [ac[0] - 0.03, min(s0, s1), z0, ac[1] + 0.03, max(s0, s1), z1]
        OPEN.append((f'{w["ref"]}:{oid}({cls})', bb))
for wd in S['windows']:
    if wd.get('kind') == 'frame':
        continue
    for bb in wd.get('b', []):
        OPEN.append((f'win:{wd["ref"]}', [bb[0] - 0.02, bb[1] - 0.02, bb[2], bb[3] + 0.02, bb[4] + 0.02, bb[5]]))

SERVER = next(r for r in S['rooms'] if r['ref'] == 'T3-15')['poly']

REPORT = []
R = REPORT.append
SLEEVES = {}       # (wall, rounded xy) -> data
CHASE = []
issues = 0

for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['type'] not in RAD:
        continue
    r = RAD[it['type']]
    hits = set()
    run_wall, run_pts = None, []

    def flush():
        global issues
        if run_wall is None:
            return
        L = math.dist(run_pts[-1], run_pts[0])
        mid = run_pts[len(run_pts) // 2]
        if L <= 0.26:
            k = (run_wall, round(mid[0], 1), round(mid[1], 1), round(mid[2], 1))
            SLEEVES.setdefault(k, {'wall': run_wall, 'pt': mid, 'items': set(), 'types': set()})
            SLEEVES[k]['items'].add(it['id'])
            SLEEVES[k]['types'].add(it['type'])
        else:
            CHASE.append((it['id'], run_wall, round(L, 2)))
    for p, seg in samples(it['pts']):
        w = wall_hit(p)
        if w != run_wall:
            flush()
            run_wall, run_pts = w, []
        if w:
            run_pts.append(p)
        for nm, bb in COLS:
            if in_box(p, bb, r * 0.5):
                hits.add('CỘT ' + nm)
        for nm, bb in BEAMS:
            if in_box(p, bb, r * 0.5):
                hits.add('DẦM ' + nm)
        for m in STEEL:
            if steel_hit(p, m, r * 0.5):
                hits.add('THÉP ' + m['tag'])
        for nm, bb in OPEN:
            if in_box(p, bb, 0.0):
                hits.add('Ô CỬA ' + nm)
        if it['type'] == NG and p[2] > 7.2 and pip(p[:2], SERVER):
            hits.add('NƯỚC NGƯNG TRONG PHÒNG SERVER')
    flush()
    if hits:
        issues += 1
        R(f'  XEM {it["id"]:<10} {it["label"][:60]:<60} → {sorted(hits)}')

R(f'\n[ống/cáp] {sum(1 for i in ITEMS if i["kind"] in ("pipe", "riser"))} tuyến kiểm tra, {issues} tuyến có va chạm')

# ---- slab / roof crossings must be at a declared core / penetration
R('\n[xuyên sàn / mái] mọi chỗ ống/cáp cắt sàn T2 (+3,55), sàn T3 (+7,15), mái phải trùng lỗ đã khai báo:')
DECL = [(i['pts'][0][:2], i['id']) for i in ITEMS if i['type'] in ('lo_xuyen_san', 'lo_xuyen_mai')] + [((0.32, -9.72), 'P1')]
undecl = 0
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['type'] not in RAD:
        continue
    pts = it['pts']
    for a, b in zip(pts, pts[1:]):
        for zc, nm in ((3.55, 'sàn T2'), (7.15, 'sàn T3')):
            if (a[2] - zc) * (b[2] - zc) < 0:
                t = (zc - a[2]) / (b[2] - a[2])
                xy = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                if not any(math.dist(xy, d[0]) < 0.12 for d in DECL):
                    undecl += 1
                    R(f'  XEM {it["id"]} cắt {nm} tại ({xy[0]:.2f}; {xy[1]:.2f}) – chưa có lỗ')
        for a2, b2 in ((a, b),):
            fa = a2[2] - roof_top(a2[0]) + 0.05
            fb = b2[2] - roof_top(b2[0]) + 0.05
            if fa * fb < 0:
                t = fa / (fa - fb)
                xy = (a2[0] + t * (b2[0] - a2[0]), a2[1] + t * (b2[1] - a2[1]))
                if not any(math.dist(xy, d[0]) < 0.12 for d in DECL):
                    undecl += 1
                    R(f'  XEM {it["id"]} cắt mái tại ({xy[0]:.2f}; {xy[1]:.2f}) – chưa có lỗ')
R(f'  {"OK – tất cả trùng lỗ đã khai báo" if not undecl else str(undecl) + " chỗ chưa có lỗ"}')

# ---- pipes vs furniture (tall furniture: tủ áo, tủ bếp trên, tủ lạnh, kệ…)
R('\n[ống/cáp] so với đồ nội thất mô hình:')
fhits = 0
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['type'] not in RAD:
        continue
    r = RAD[it['type']]
    hh = set()
    for p, _ in samples(it['pts'], 0.03):
        for f in S['furniture']:
            if f.get('type') in ('ac_indoor', 'ac_cassette', 'rug', 'plant'):
                continue
            if it['type'] == NG and f.get('type') in ('counter', 'kitchen_counter', 'sink', 'basin', 'vanity'):
                continue      # nước ngưng đấu vào xi phông dưới chậu/lavabo (chủ ý)
            for fb in f.get('b', []):
                if in_box(p, fb, r * 0.5):
                    hh.add(f['ref'])
    if hh:
        fhits += 1
        R(f'  XEM {it["id"]:<10} {it["label"][:50]:<50} chạm {sorted(hh)}')
R(f'  {"OK – không chạm" if not fhits else str(fhits) + " tuyến chạm"}')

# ---- condensate slope
R('\n[nước ngưng] độ dốc:')
for it in ITEMS:
    if it['type'] != NG:
        continue
    pts = it['pts']
    worst, bad = 9.9, []
    for a, b in zip(pts, pts[1:]):
        dh = math.hypot(b[0] - a[0], b[1] - a[1])
        dz = a[2] - b[2]
        if dz < -1e-4:
            bad.append('NGƯỢC DỐC')
        if dh > 0.15:
            s = dz / dh
            worst = min(worst, s)
            if s < 0.0099:
                bad.append(f'dốc {s * 100:.2f}%')
    R(f'  {"OK " if not bad else "XEM"} {it["id"]:<10} dốc nhỏ nhất {"-" if worst > 9 else f"{worst * 100:.1f}%"} {bad or ""}')

# ---- indoor units vs beds / furniture / doors / windows
R('\n[dàn lạnh] so với giường, tủ, cửa:')
for it in ITEMS:
    if it['type'] != 'dieu_hoa_dan_lanh':
        continue
    (x0, y0, z0), (x1, y1, z1) = it['pts']
    probs = []
    for f in S['furniture']:
        if f['fl'] != it['fl']:
            continue
        for fb in f.get('b', []):
            ov = min(x1, fb[3]) - max(x0, fb[0]) > 0.005 and min(y1, fb[4]) - max(y0, fb[1]) > 0.005
            if not ov:
                continue
            if f.get('type') in ('ac_indoor', 'ac_cassette', 'rug'):
                continue
            if f.get('type') == 'bed':
                probs.append(f'TRÊN GIƯỜNG {f["ref"]}')
            elif fb[5] > z0 - 0.05 and f.get('type') not in ('rug',):
                probs.append(f'chạm {f["ref"]} (đỉnh {fb[5]:+.2f})')
    for nm, bb in OPEN:
        ov = min(x1, bb[3]) - max(x0, bb[0]) > 0.005 and min(y1, bb[4]) - max(y0, bb[1]) > 0.005
        if ov and bb[5] > z0 - 0.6 and bb[2] < z1:
            probs.append(f'gần/ trên ô {nm} (đỉnh ô {bb[5]:+.2f})')
    for nm, bb in COLS:
        if in_box([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], bb, 0.05):
            probs.append('CỘT ' + nm)
    R(f'  {"OK " if not probs else "XEM"} {it["id"]:<9} {it["label"][:34]:<34} {probs or ""}')

# ---- slab cores / roof penetrations clearance
R('\n[lỗ sàn] khoảng cách mép lỗ tới dầm BTCT / thép (yêu cầu ≥ 0,10):')


def beam_rects(zlo, zhi):
    out = []
    for b in S['beams']:
        if b['ref'] == 'SE-NO':
            continue
        for bb in b.get('b', []):
            if bb[5] > zlo and bb[2] < zhi:
                out.append((b['ref'], bb[0], bb[1], bb[3], bb[4]))
    for m in S['steel']:
        if m.get('role') == 'column':
            continue
        s, e = m['start'], m['end']
        zc = (s[2] + e[2]) / 2
        if not (zlo - 0.15 < zc < zhi + 0.15):
            continue
        w = (m.get('bh') or [100, 100])[0] / 1000.0
        if abs(s[0] - e[0]) < 1e-6:
            out.append((m['tag'], s[0] - w / 2, min(s[1], e[1]), s[0] + w / 2, max(s[1], e[1])))
        elif abs(s[1] - e[1]) < 1e-6:
            out.append((m['tag'], min(s[0], e[0]), s[1] - w / 2, max(s[0], e[0]), s[1] + w / 2))
        else:   # diagonal bracing: sample
            for k in range(41):
                t = k / 40
                x, y = s[0] + t * (e[0] - s[0]), s[1] + t * (e[1] - s[1])
                out.append((m['tag'], x - w / 2, y - w / 2, x + w / 2, y + w / 2))
    return out


def rect_dist(pt, r):
    dx = max(r[1] - pt[0], 0, pt[0] - r[3])
    dy = max(r[2] - pt[1], 0, pt[1] - r[4])
    return math.hypot(dx, dy)


CORE_CHECK = {}
for it in ITEMS:
    if it['type'] != 'lo_xuyen_san':
        continue
    p = it['pts'][0]
    rad = it['d_mm'] / 2000.0 + 0.0075
    near = sorted({(round(rect_dist(p, b) - rad, 3), b[0]) for b in beam_rects(6.8, 7.2)})[:3]
    ok = near[0][0] >= 0.10
    CORE_CHECK[it['id']] = near
    R(f'  {"OK " if ok else "XEM"} {it["id"]:<9} {it["label"][:40]:<40} {p[:2]} gần nhất {near}')
R('\n[xuyên mái] khoảng cách tới thép mái (yêu cầu ≥ 0,08) và tới dàn nóng:')
roof_rects = []
for m in S['steel']:
    if m['fl'] != 'MAI' or m.get('role') in ('bracing',):
        continue
    s, e = m['start'], m['end']
    w = max((m.get('bh') or [100, 100])[0], 50) / 1000.0
    if abs(s[0] - e[0]) < 1e-6:
        roof_rects.append((m['tag'], s[0] - w / 2, min(s[1], e[1]), s[0] + w / 2, max(s[1], e[1])))
    elif abs(s[1] - e[1]) < 1e-6:
        roof_rects.append((m['tag'], min(s[0], e[0]), s[1] - w / 2, max(s[0], e[0]), s[1] + w / 2))
    else:
        roof_rects.append((m['tag'], s[0] - w / 2, s[1] - w / 2, s[0] + w / 2, s[1] + w / 2))
PEN = [('P1', (0.32, -9.72), 0.09)] + [(it['label'].split(' –')[0], tuple(it['pts'][0][:2]), it['d_mm'] / 2000.0)
                                         for it in ITEMS if it['type'] == 'lo_xuyen_mai']
for nm, xy, rad in PEN:
    near = sorted((round(rect_dist(xy, r) - rad, 3), r[0]) for r in roof_rects)[:3]
    unit = [o[0] for o in OU if o[3][0][0] - 0.02 < xy[0] < o[3][1][0] + 0.02 and o[3][0][1] - 0.02 < xy[1] < o[3][1][1] + 0.02]
    R(f'  {"OK " if near[0][0] >= 0.08 else "XEM"} {nm:<6} {xy} thép gần nhất {near} {"DƯỚI DÀN " + str(unit) if unit else ""}')

# ---- sleeves -> items
R('\n[lỗ xuyên tường] tự tạo từ các điểm ống/cáp cắt tường:')
for k, s in sorted(SLEEVES.items(), key=lambda kv: (kv[1]['pt'][2], kv[1]['wall'])):
    p = s['pt']
    fl = 'T1' if p[2] < 3.6 else 'T2' if p[2] < 7.2 else 'T3' if p[2] < roof_under(p[0]) else 'MAI'
    flats = {it['flat'] for it in ITEMS if it['id'] in s['items']}
    flat = sorted(flats)[0] if len(flats) == 1 else 'Khu chung'
    has_gas = GAS in s['types']
    has_ng = NG in s['types']
    d = 110 if has_gas and len(s['items']) > 2 else 75 if has_gas else 40 if has_ng else 32
    fire = s['wall'] in ('T3-W19', 'T3-W16', 'T3-W17', 'T3-W18', 'T3-W15', 'T3-W04', 'T3-W05', 'T3-W11', 'T3-W12')
    add(f'sl-{k}', 'point', 'lo_xuyen_tuong', fl, flat, [[r3(p[0]), r3(p[1]), r3(p[2])]], d,
        f'Lỗ xuyên tường {s["wall"]} – ống lồng uPVC Ø{d}' + (' + chèn chống cháy' if fire else ''),
        sorted(s['items']), note=('tường phòng kỹ thuật / hành lang thoát nạn: chèn vật liệu chống cháy (QCVN 06:2022) ; '
                                  if fire else '') + 'dốc ra phía ngoài/phía thấp, trám kín')
    R(f'  {s["wall"]:<10} {fl:<4} ({p[0]:.2f}; {p[1]:.2f}; {p[2]:+.2f})  {sorted(s["items"])}')
if CHASE:
    R('\n[đi âm/sát trong tường dài > 0,26 m] (đục rãnh ≤ 1/3 bề dày, không đục lanh tô):')
    for c in CHASE:
        R(f'  {c}')

# ---- concept proximity (drain collectors, water CB, electrical routes)
R('\n[khoảng cách tới tuyến của khái niệm] (< 0,08 m, bỏ qua lỗ dùng chung P-AC3 / P1):')
cpts = []
for c in C['drainage']['collectors']:
    cpts.append((c['id'], c['pts'], c['dia'] / 2000.0))
for k, rr in C['water_supply']['risers'].items():
    if isinstance(rr, dict) and 'pts' in rr:
        cpts.append(('cấp ' + k, rr['pts'], rr['dia'] / 2000.0))
for rr in C['electrical']['risers_routes']:
    cpts.append((rr['id'], rr['pts'], 0.03))
csamp = [(nm, p, rr) for nm, pts, rr in cpts for p, _ in samples(pts, 0.05)]
for it in ITEMS:
    if it['kind'] not in ('pipe', 'riser') or it['type'] not in RAD:
        continue
    r = RAD[it['type']]
    close = {}
    for p, _ in samples(it['pts'], 0.05):
        for nm, q, rr in csamp:
            dd = math.dist(p, q) - r - rr
            if dd < 0.08 and math.hypot(q[0] - 6.2, q[1] + 4.45) > 0.25 and math.hypot(q[0] - 0.32, q[1] + 9.72) > 0.3:
                close[nm] = min(close.get(nm, 9), dd)
    if close:
        share = it['type'] == CAB and all(k.startswith('E-') for k in close)
        R(f'  {"đi chung" if share else "XEM    "} {it["id"]:<10} {it["label"][:46]:<46} '
          f'{[(k, round(v, 3)) for k, v in close.items()]}')

# ================================================================== CALC (lengths, charge, electrical)
def plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


ROUTE = {   # per indoor unit: ordered gas item keys from unit to outdoor
    'A-ML-ngu': ['gA-ngu', 'gA-T2', 'gA-T3', 'gA-MAI'], 'A-ML-khach': ['gA-khach', 'gA-T2', 'gA-T3', 'gA-MAI'],
    'B-ML-ngu': ['gB-ngu', 'gB-T2', 'gB-T3', 'gB-MAI'], 'B-ML-khach': ['gB-khach', 'gB-T2', 'gB-T3', 'gB-MAI'],
    'VP-ML-1': ['gVP-1', 'gVP-T2', 'gVP-T3r', 'gVP-T3', 'gHL-2', 'gHL-3', 'gVP-MAI'],
    'VP-ML-2': ['gVP-2', 'gVP-T2', 'gVP-T3r', 'gVP-T3', 'gHL-2', 'gHL-3', 'gVP-MAI'],
    'D-ML-ngu': ['gD-ngu', 'gD-T3', 'gD-MAI'], 'D-ML-khach': ['gD-khach', 'gD-T3', 'gD-MAI'],
    'E-ML-ngu': ['gE-ngu', 'gE-T3', 'gE-MAI'], 'E-ML-khach': ['gE-khach', 'gE-T3', 'gE-MAI'],
    'G-ML-khach': ['gG-khach', 'gG-T3', 'gHL-1', 'gHL-2', 'gHL-3', 'gG-MAI'],
    'G-ML-ngu': ['gG-ngu', 'gG-T3', 'gHL-1', 'gHL-2', 'gHL-3', 'gG-MAI'],
    'SV-ML': ['gSV', 'gHL-3', 'gSV-MAI'],
}
BYKEY = {k: next(i for i in ITEMS if i['id'] == v) for k, v in IDX.items()}
lengths = {}
for k, keys in ROUTE.items():
    L = sum(plen(BYKEY[x]['pts']) for x in keys) + 1.0     # +1 m đấu nối, uốn
    zin = BYKEY[k]['pts'][0][2]
    lengths[k] = {'L_m': round(L, 1), 'dH_m': round(11.90 - zin, 1)}
sysrep = []
for key, flat, ins, box, spec, kw, iso in OU:
    Ls = [lengths[i]['L_m'] for i in ins]
    tot = sum(Ls)
    pre = 20.0 if len(ins) > 1 else 7.5
    extra = max(0.0, tot - pre) * 0.020
    area, smallest = min((next(r['area'] for r in S['rooms'] if r['ref'] == IU_BY[i][3]), IU_BY[i][3]) for i in ins)
    h0 = 2.2 if any('cassette' in IU_BY[i][4] for i in ins) else 1.8
    mmax = 2.5 * 0.307 ** 1.25 * h0 * math.sqrt(area)
    charge = (1.3 if len(ins) > 1 else 0.55) + extra
    big = kw >= 5.2 and ('3 cổng' in spec or kw >= 6.8)
    lim_room, lim_tot = (25, 50) if big else ((20, 30) if len(ins) > 1 else (15, 15))
    sysrep.append({'dan_nong': key, 'dan_lanh': ins, 'L_tung_nhanh_m': Ls, 'L_tong_m': round(tot, 1),
                   'chenh_cao_max_m': max(lengths[i]['dH_m'] for i in ins),
                   'gioi_han_tham_khao': (f'{"multi 3–4 cổng" if big else ("multi 2 cổng" if len(ins) > 1 else "dàn đơn 9k")}: '
                                          f'≤ {lim_room} m/nhánh, ≤ {lim_tot} m tổng, chênh cao ≤ 15 m (kiểm lại theo hãng)'),
                   'dat': all(x <= lim_room for x in Ls) and tot <= lim_tot,
                   'gas_nap_them_kg': round(extra, 2), 'nap_san_tinh_den_m': pre,
                   'R32_uoc_tong_kg': round(charge, 2), 'phong_nho_nhat': f'{smallest} {area} m²', 'h0_m': h0,
                   'R32_m_max_kg': round(mmax, 2),
                   'dat_R32': charge < mmax})
R('\n[chiều dài ống gas / R32]:')
for s in sysrep:
    R(f'  {s["dan_nong"]:<6} {s["L_tung_nhanh_m"]} tổng {s["L_tong_m"]} m  ΔH {s["chenh_cao_max_m"]} m  '
      f'nạp thêm {s["gas_nap_them_kg"]} kg  R32 {s["R32_uoc_tong_kg"]} < m_max {s["R32_m_max_kg"]} ({s["phong_nho_nhat"]}) '
      f'[{s["gioi_han_tham_khao"].split(":")[0]}] → '
      f'{"OK" if s["dat"] and s["dat_R32"] else "XEM"}')

# cable voltage drop
cabrep = []
RHO = 0.0225
for key, (b, a, sq) in MCB.items():
    k = {'CN-A': 'cA', 'CN-B': 'cB', 'CN-VP': 'cVP', 'CN-D': 'cD', 'CN-E': 'cE', 'CN-G': 'cG', 'CN-SV': 'cSV'}[key]
    rk = {'CN-A': 'rcA', 'CN-B': 'rcB', 'CN-VP': 'rcVP', 'CN-D': 'rcD', 'CN-E': 'rcE', 'CN-G': 'rcG', 'CN-SV': 'rcSV'}[key]
    # cable length = own part + shared part along the gas route of the first indoor unit (from join) + roof part
    ins = OU_BY[key][2]
    shared = {'CN-A': ['gA-T3'], 'CN-B': ['gB-khach', 'gB-T2', 'gB-T3'], 'CN-VP': ['gVP-T2', 'gVP-T3r', 'gVP-T3', 'gHL-2', 'gHL-3'],
              'CN-D': ['gD-T3'], 'CN-E': ['gE-T3'], 'CN-G': ['gHL-1', 'gHL-2', 'gHL-3'], 'CN-SV': ['gHL-3']}[key]
    L = plen(BYKEY[k]['pts']) + sum(plen(BYKEY[x]['pts']) for x in shared) * 0.8 + plen(BYKEY[rk]['pts']) + 1.0
    kw = OU_BY[key][5]
    Imax = kw / 3.0 * 1000 / 230 * 1.45    # COP ≈ 3, max ≈ 1,45 × định mức
    s = float(sq.replace(',', '.'))
    du = 2 * L * Imax * RHO / s / 230 * 100
    cabrep.append({'dan_nong': key, 'tu': b, 'MCB': f'2P {a}A', 'cap': f'Cu/PVC 3×{sq} mm²', 'L_m': round(L, 1),
                   'I_max_A': round(Imax, 1), 'sut_ap_%': round(du, 2), 'dat': du <= 3.0 and Imax < a})
R('\n[cáp nguồn dàn nóng] ΔU ≤ 3 %:')
for c in cabrep:
    R(f'  {c["dan_nong"]:<6} {c["tu"]:<6} {c["MCB"]:<8} {c["cap"]:<16} L {c["L_m"]:>5} m  Imax {c["I_max_A"]:>5} A  '
      f'ΔU {c["sut_ap_%"]:.2f}% {"OK" if c["dat"] else "XEM"}')

# condensate flow
cond = {}
for key, *_ in IU:
    btu = IU_BY[key][5]
    q_lat = NOMINAL[btu] * 0.30          # SHR ≈ 0,70 ở Đà Nẵng
    cond[key] = round(q_lat * 3600 / 2450, 1)    # kg/h ≈ l/h

calc = {
    'phuong_phap_tai_lanh': ('tính theo thành phần, đơn giản hóa (tham khảo TCVN 5687:2010): ngoài 37 °C / trong 26 °C (ΔT 11 K), '
                             'Δw 8,9 g/kg; mái ALC 100 U 1,15 W/m²K ΔTtđ 22 K; tường ALC U 1,1 / gạch 150 U 2,6, ΔTtđ: nắng 14, '
                             'bắc 8, ranh đông 10, giáp phòng không lạnh 4 K; kính đơn U 5,8 + bức xạ (nam có che 60, nam không che 120, '
                             'bắc 75, đông hành lang 100 W/m²); người 130 W (ngủ 105 W); thiết bị; đèn 8–10 W/m²; gió lọt 0,5 lần/h '
                             '(VP 1,0); hệ số an toàn 1,10. Kiểm tra chéo: 600–700 BTU/h·m² (kinh nghiệm VN)'),
    'tai_lanh_tung_phong': {k: v for k, v in LOADS.items()},
    'tai_lanh_phuong_an_khac': LOAD_ALT,
    'chon_dan_lanh': [{'dan_lanh': u[0], 'can': u[1], 'phong': u[3], 'dien_tich_m2': LOADS[u[0]]['area_m2'],
                       'tai_BTU_h': LOADS[u[0]]['Q_BTU'], 'chon_BTU_h': u[5],
                       'BTU_m2_chon': round(u[5] / LOADS[u[0]]['area_m2']),
                       'kieu': u[4], 'ong_long_hoi_mm': pair(u[5]),
                       'khac_khai_niem': ('12000→18000' if u[0] in ('D-ML-khach',) else
                                          '9000→12000' if u[0] == 'A-ML-khach' else
                                          '12000→18000 (giữ như mô hình)' if u[0] == 'VP-ML-2' else '')}
                      for u in IU],
    'chon_dan_nong': [{'dan_nong': o[0], 'can': o[1], 'dan_lanh': o[2], 'cong_suat_kW': o[5], 'mo_ta': o[4],
                       'ty_le_ket_noi_%': round(100 * sum(NOMINAL[IU_BY[i][5]] for i in o[2]) / o[5])}
                      for o in OU],
    'ong_gas': {'kich_thuoc': '9k/12k: 6,35/9,52 (1/4"–3/8"); 18k: 6,35/12,7 (1/4"–1/2"); 24k: 6,35/15,88; '
                              'ống đồng R32 dày ≥ 0,71 mm (6,35/9,52), ≥ 0,8 mm (12,7)',
                'bao_on': 'bảo ôn riêng từng ống, dày 13 mm (≥ 9 mm trong ống lồng), ngoài trời quấn băng + máng che UV',
                'chieu_dai_va_R32': sysrep,
                'thu_ap': 'thử kín N2 ≥ 4,15 MPa (R32) 24 h, hút chân không ≤ 500 micron trước khi mở van'},
    'nuoc_ngung': {'luu_luong_l_h_moi_dan': cond,
                   'tong_l_h_toan_nha_T2_T3': round(sum(cond.values()), 1),
                   'ong': 'uPVC D21 cho 1 dàn, D27 cho 2 dàn / cassette; bọc xốp 9 mm đoạn trong nhà; dốc ≥ 1 % (thực tế 1,2–2 %)',
                   'dau_noi': 'vào xi phông 2 ngả của lavabo/chậu trong CHÍNH căn (có nút nước chặn mùi); server: phễu hở vào ống mưa DP-TRUOC-2',
                   'cassette': 'bơm nước ngưng có sẵn đẩy ≥ 0,5 m lên +6,86 rồi chảy tự do'},
    'dien': {'cap_dan_nong': cabrep,
             'nguyen_tac': 'mỗi dàn nóng 1 mạch riêng từ tủ của căn (đo đếm qua công tơ con của căn), cáp Cu/PVC trong ống PVC, '
                           'cầu dao cách ly IP65 cạnh dàn; dàn lạnh nối dàn nóng bằng cáp 4×1,5 mm² đi kèm ống gas; '
                           'RCBO 30 mA cho toàn mạch ổ cắm/WC theo khái niệm (mạch điều hòa dùng MCB, vỏ máy nối PE)',
             'cong_suat_dien_dieu_hoa_kW': {o[0]: round(o[5] / 3.2, 2) for o in OU},
             'so_voi_khai_niem': 'A: 1,8 → ≈ 1,6 kW (multi 5,2 kW); D: 2,1 → ≈ 2,1 kW; VP 3,2 → ≈ 2,5 kW; G 2,4 → ≈ 2,1 kW – '
                                 'tổng phụ tải khái niệm không đổi đáng kể'},
    'xuyen_mai': ['P1 (khái niệm): gas B', 'P-AC1 (khái niệm): gas D', 'P-AC2 (khái niệm): gas E',
                  'P-AC3 (khái niệm): gas G + VP + SV (5 cặp) – 2 ống lồng Ø110', 'P-AC4 (MỚI): gas A'],
    'kiem_tra_lo_san': CORE_CHECK,
}

standards = [
    'TCVN 5687:2010 – Thông gió, điều hòa không khí – Tiêu chuẩn thiết kế (thông số ngoài trời, tải lạnh, ống gió/ống nước ngưng)',
    'QCVN 02:2009/BXD – Số liệu điều kiện tự nhiên dùng trong xây dựng (khí hậu Đà Nẵng)',
    'QCVN 09:2017/BXD – Các công trình xây dựng sử dụng năng lượng hiệu quả (hệ số truyền nhiệt kính / mái tham khảo)',
    'TCVN 7830:2021 / TCVN 10273 – Hiệu suất năng lượng máy điều hòa (chọn máy inverter có nhãn năng lượng)',
    'TCVN 5699-2-40 (IEC 60335-2-40) – An toàn thiết bị điện – bơm nhiệt, điều hòa: giới hạn nạp môi chất R32 theo diện tích phòng',
    'TCVN 4474:1987 – Thoát nước bên trong (nối nước ngưng vào thiết bị vệ sinh qua xi phông có nút nước)',
    'TCVN 9206:2012, TCVN 9207:2012, QCVN 12:2014/BXD – cấp điện, đặt đường dây, thiết bị đóng cắt cho thiết bị điều hòa',
    'QCVN 06:2022/BXD (sửa đổi 1:2023) – chèn bịt chống cháy lỗ xuyên tường/sàn phòng kỹ thuật và hành lang thoát nạn',
    'Hướng dẫn lắp đặt của hãng (chiều dài/chênh cao ống, bảng tổ hợp multi, khoảng hở dàn nóng ≥ 0,1–0,3 m)',
]

assumptions = [
    'Dùng định hướng khái niệm: mỗi căn 1 dàn nóng multi (2 dàn lạnh) trên giá GD-CN 6 ô (chủ nhà chốt 09/11) + 1 dàn nóng server '
    'CN-SV ở ô nối dài x 5,50–6,30; mã dàn nóng/dàn lạnh giữ đúng id khái niệm và mô hình.',
    'Dàn lạnh treo tường: đáy +2,40 so với sàn (T2 +6,00, T3 +9,60), cao hơn mô hình (+2,25) 0,15 m để ống nước ngưng vượt được đầu cửa '
    '(+2,20) mà vẫn dốc ≥ 1 %; vẫn cách đáy dầm/mái ≥ 0,5 m.',
    'LỆCH KHÁI NIỆM (có lý do): D-ML-ngu, E-ML-ngu khái niệm đặt trong tủ áo cao tới +9,90 → dời; G-ML-ngu khái niệm ở ngay trên giường → '
    'dời; E-ML-khach dời ra đầu hồi để thổi dọc phòng dài 6,5 m; công suất A-khach 9k→12k, D-khach 12k→18k, VP-ML-2 giữ 18k (khái niệm 12k) '
    'theo tính tải (kính lớn).',
    'LỆCH KHÁI NIỆM: gas A KHÔNG đi K2 → S-AD → P2: lõi sàn trong hộp S-AD (x 0,125–0,33) không giữ được 0,10 m tới dầm D5/1* (x 0–0,20) '
    'và hộp K2 đã kín ống rơi D; thay bằng lỗ LX-A (5,76; −4,40) + hộp ống trong sảnh T3 + lỗ mái P-AC4 (mới) – đi hoàn toàn qua khu chung, '
    'không qua WC của căn D.',
    'LỆCH KHÁI NIỆM: gas VP KHÔNG ra trần hành lang T2 (lõi (8,40; −4,60)) vì vách kính T2-W22 cao tới +6,87 sát đáy dầm DS-B1 (+6,90) – '
    'không có khe; thay bằng lỗ tấm ALC LX-VP (8,39; −8,05) lên phòng server (ống khô) rồi ra máng hành lang T3 → P-AC3.',
    'Vách ngăn phòng họp T2-W23 phía trên trần thả (+6,60…+6,87) giả định là vách nhẹ khoan được ống lồng (cần xác nhận).',
    'Nước ngưng mỗi căn vào xi phông 2 ngả của lavabo/chậu trong chính căn đó (khái niệm); đoạn qua đầu cửa đi nổi trong nẹp, không đục lanh tô.',
    'Dàn lạnh lấy nguồn + tín hiệu từ dàn nóng (đa số multi inverter); cáp nguồn dàn nóng đi từ tủ căn theo khái niệm (DB-x), '
    'server từ TĐ-C.',
    'Tải nhiệt thiết bị phòng server giả định 1,0 kW; nếu > 2 kW cần 12k hoặc 2 máy luân phiên.',
    'T1 (nhà chủ) ngoài phạm vi T2/T3 nhưng bị ảnh hưởng: 3 máy lạnh 2023 mất chỗ đặt cục nóng (mái cũ thành sàn T3, giá GD-CN đã đủ 6 ô) → '
    'đề xuất kèm (uncertain) đặt lại 3 cục nóng cũ ở tường lam sân sau; ống nước ngưng T1 2023 giữ nguyên.',
    'Cao độ trần: T2 dưới sàn T3 cũ +7,10 (đáy dầm +6,85), WC T2 trần thả +6,17, VP trần thả +6,60; T3 không trần (dưới mái ALC), WC T3 trần +9,80.',
]

open_q = [
    {'id': 'DH-Q1', 'to': 'chủ nhà', 'q': 'Công suất: khách A 12k (thay 9k), khách D 18k (thay 12k, vì vách kính 10,8 m² hướng nam), phòng họp VP 18k '
                                         '(giữ như mô hình) – đồng ý? Nếu dán phim cách nhiệt + rèm thì khách D vẫn cần ≈ 14 500 BTU/h (18k).'},
    {'id': 'DH-Q2', 'to': 'chủ nhà', 'q': 'Dời vị trí dàn lạnh T3: PN D sang tường đối diện đầu giường (T3-W27), PN E sang tường T3-W23, '
                                         'khách E ra đầu hồi tường phòng server, PN G về đoạn tường giữa chân giường và cửa – vì vị trí khái niệm '
                                         'rơi vào tủ áo / trên giường.'},
    {'id': 'DH-Q3', 'to': 'chủ nhà', 'q': 'Ống gas căn A đi hộp ống 180×240 ở góc sảnh T3 (tường bếp D) và thêm 1 lỗ mái P-AC4, thay cho đi qua '
                                         'WC A → WC D (S-AD) → P2. Đồng ý? (hoặc gộp P-AC4 vào P-AC3 bằng 1 chụp chữ nhật 300×150).'},
    {'id': 'DH-Q4', 'to': 'chủ nhà', 'q': 'Ống gas văn phòng đi đứng trong phòng server (máng áp tường T3-W17, chỉ là ống đồng khô) – chấp nhận? '
                                         'Phương án khác: đi hộp K3 (WC VP → WC G) – phải mở rộng hộp K3 tầng 3.'},
    {'id': 'DH-Q5', 'to': 'chủ nhà + thợ', 'q': 'Vách phòng họp T2-W23 phần trên trần thả là kính hay vách nhẹ? (để xuyên ống gas + nước ngưng '
                                               'cassette phòng họp).'},
    {'id': 'DH-Q6', 'to': 'chủ nhà', 'q': '3 máy lạnh T1 của nhà chủ: dời 3 cục nóng cũ xuống treo ở tường lam sân sau (thổi ra phía mương sau) '
                                         'hay thay bằng 1 dàn multi 1 nóng – 3 lạnh? Ống mới dài 5–12 m, trần phòng ăn/hành lang có máng ốp.'},
    {'id': 'DH-Q7', 'to': 'chủ nhà', 'q': 'Phòng server: tải thiết bị thật bao nhiêu kW? Có muốn dùng lại bộ 12k cũ (PN3 T2) cho server, '
                                         'hoặc 2 máy chạy luân phiên?'},
    {'id': 'DH-Q8', 'to': 'chủ nhà + hãng', 'q': 'Chọn hãng/dòng multi để chốt: bảng tổ hợp 9k + 18k (D), 12k + 12k (G), 2 cassette 18k (VP), '
                                                'kích thước dàn ≤ 0,95 m vừa ô giá 1,0 m; dàn VP 8 kW có thể cần ô riêng.'},
    {'id': 'DH-Q9', 'to': 'KS kết cấu', 'q': 'Duyệt 2 lỗ khoan sàn BTCT cũ (LX-A Ø125, LX-B Ø90 – hoặc dùng lỗ gen cũ 1*/A), 1 lỗ tấm sàn ALC '
                                            '(LX-VP Ø110), lỗ mái mới P-AC4 và chân giá GD-CN nối dài.'},
    {'id': 'DH-Q10', 'to': 'chủ nhà', 'q': 'Phòng WC VP, WC E, WC G không có cửa sổ → cần quạt hút + ống gió ra ngoài (phần thông gió, chưa vẽ '
                                          'trong file này) – đi ra mái (thêm lỗ) hay ra tường hậu?'},
]

CONCEPT_CLASHES = [
    'A-ML-ngu/khach, B-*, VP-*: vị trí giữ như mô hình; nâng đáy dàn +2,25 → +2,40 so sàn để ống nước ngưng vượt đầu cửa.',
    'D-ML-ngu (3,76; −1,80) và E-ML-ngu (3,41; −8,60) của khái niệm nằm TRONG tủ áo D-tu-ao / E-tu-ao (cao tới +9,90) → dời sang '
    'T3-W27 (x 1,25–2,05) và T3-W23 (x 1,55–2,35), đối diện đầu giường.',
    'G-ML-ngu (12,18; −7,90) của khái niệm nằm ngay TRÊN giường G (giường dọc tường T3-W26, y −9,79…−7,74) → dời về y −7,72…−6,87.',
    'E-ML-khach: khái niệm (1,80; −7,15) thổi ngang 2,2 m của phòng dài 6,5 m → dời ra đầu hồi T3-W15 (6,44–6,66; −7,15…−6,30), thổi dọc phòng.',
    'Công suất: A-khach 9k thiếu (tính 10 800 BTU/h) → 12k; D-khach 12k thiếu (tính ≈ 17 000, vách kính nam 10,8 m²) → 18k; '
    'VP-ML-2 khái niệm 12k thiếu (tính ≈ 23 000; có phim + 6 người ≈ 19 000) → 18k như mô hình và bảng phụ tải điện của khái niệm.',
    'Tuyến G-A (K2 → S-AD → P2): lõi sàn trong hộp S-AD (x 0,125–0,33) không giữ được 0,10 m tới dầm D5/1* (x 0–0,20), hộp K2 đã kín ống rơi D '
    '→ gas A đi lỗ LX-A (5,76; −4,40) + hộp ống sảnh T3 + lỗ mái MỚI P-AC4 (5,76; −4,40). P2 không còn ống gas A.',
    'Tuyến G-VP (trần hành lang T2 → lõi (8,40; −4,60)): vách kính T2-W22 cao tới +6,87, dầm DS-B1 đáy +6,90 → không có khe qua → '
    'gas VP lên lỗ tấm ALC LX-VP (8,39; −8,05) trong phòng server, xuyên T3-W19 ra máng hành lang → P-AC3. Lõi (8,40; −4,60) của khái niệm bỏ.',
    'P-AC2 khái niệm (3,25; −5,38) nằm NGAY DƯỚI dàn CN-B (x 2,50–3,30 × y −5,55…−5,25) → dời ra (3,25; −5,68), ngoài giá.',
    'Tuyến gas hành lang khái niệm (y −4,40, +10,30) trùng máng cáp E-SUB/E-T3c (y −4,40, +10,30…+10,40) → máng gas đặt y −4,75, +10,15.',
    'Hộp K1 tầng 3 khái niệm (0,125–0,55 × −9,875…−9,60) lấn bàn treo E-ban-hoc (x ≥ 0,45) và bục gỗ E-buc-go-hop-ong (y ≥ −9,65) '
    '→ cắt bục/bàn; ống gas B đặt x 0,40 để tránh bàn.',
    'Nước ngưng B-khach (khái niệm: chậu bếp B) và D-khach (khái niệm: chậu bếp D, âm tường T3-W21): không có tường nối từ chỗ dàn tới quầy bếp '
    '(bếp mở) → về xi phông lavabo B / lavabo D (cùng ống với dàn PN).',
    'Cáp E-BTA của khái niệm vẽ ở +11,10 – thấp hơn mặt mái khi x < 6,2 (nằm trong tấm mái) → phải đi trên mặt mái; cắt ngang ống gas B trên mái gần (2,25; −6,30).',
    'Dàn multi 2 cổng thường giới hạn tổng ống 30 m: CN-B ≈ 33 m → chọn loại 3 cổng (dùng 2); CN-A 28 m, CN-G 29 m sát giới hạn.',
    'Khái niệm/mô hình không còn chỗ cho 3 cục nóng nhà chủ T1 (dh-1…dh-3): mô hình ghi "dời CN-1…CN-4 lên giá GD-CN" nhưng 6 ô đã cho 6 căn '
    '→ đề xuất kèm treo 3 cục nóng cũ ở tường lam sân sau (uncertain, DH-Q6).',
]

out = {
    'system': 'dh', 'status': 'de_xuat', 'date': '2026-11-24', 'basis': 'site/scene.json (mặc định) + hiện trạng 2023',
    'concept': 'mep/new_concept.json (aircon) – theo, lệch có lý do ở assumptions',
    'generator': 'mep/tools/dx_dh_build.py',
    'assumptions': assumptions, 'calc': calc, 'standards': standards, 'open_questions': open_q,
    'concept_clashes': CONCEPT_CLASHES,
    'self_check': REPORT,
    'items': ITEMS,
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n'.join(REPORT))
from collections import Counter
print('\nitems', len(ITEMS), Counter((i['type'], i['fl']) for i in ITEMS))
print('wrote', OUT)
