#!/usr/bin/env python3
"""dx_concept_build.py - MEP lead CONCEPT for the NEW T2 + T3 layout (24/11/2026).

Writes 3d/work/web3d/mep/new_concept.json (machine-readable concept that the four
system designers - drainage, water supply, electrical, air-con - follow).

Pure data + small calculations (occupancy, water demand, tank/pump/pressure,
septic, loads, rain). Coordinates = scene.json coords (m): x 0 = grid 1* (rear)
-> 20 grid 5 (street); y 0 = grid C -> -10 grid A; z absolute (T1 +-0, T2 +3.60,
T3 +7.20).  Reads nothing from site/ except for sanity; never edits scene files.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
OUT = os.path.join(MEP, 'new_concept.json')


def r3(v):
    return round(float(v), 3)


def run(pts2d, z0, slope):
    """polyline [[x,y],..] -> [[x,y,z],..] with invert z0 at the first point,
    falling `slope` (m/m) along the path. Returns (pts3d, length, drop)."""
    out, z, L, prev = [], z0, 0.0, None
    for p in pts2d:
        if prev is not None:
            d = math.hypot(p[0] - prev[0], p[1] - prev[1])
            L += d
            z -= slope * d
        out.append([r3(p[0]), r3(p[1]), r3(z)])
        prev = p
    return out, round(L, 2), round(z0 - z, 3)


def flat(pts2d, z):
    return [[r3(p[0]), r3(p[1]), r3(z)] for p in pts2d]


# ---------------------------------------------------------------- occupancy
occupancy = {
    'basis': 'PCCC ĐC-01 (≤ 5 người T1, ≤ 11 người VP, ≤ 15 người T2, ≤ 6 người T3) + 1 PN/căn = giường đôi',
    'units': [
        {'id': 'T1', 'name': 'Nhà chủ (T1)', 'persons': 5, 'persons_max': 5, 'kind': 'ở'},
        {'id': 'A', 'name': 'Căn A (T2)', 'persons': 2, 'persons_max': 3, 'kind': 'ở'},
        {'id': 'B', 'name': 'Căn B (T2)', 'persons': 2, 'persons_max': 3, 'kind': 'ở'},
        {'id': 'VP', 'name': 'Văn phòng (T2)', 'persons': 6, 'persons_max': 11, 'kind': 'làm việc ban ngày'},
        {'id': 'D', 'name': 'Căn D (T3)', 'persons': 2, 'persons_max': 3, 'kind': 'ở'},
        {'id': 'E', 'name': 'Căn E (T3)', 'persons': 2, 'persons_max': 3, 'kind': 'ở'},
        {'id': 'G', 'name': 'Căn G (T3)', 'persons': 2, 'persons_max': 3, 'kind': 'ở'},
    ],
}
residents = sum(u['persons'] for u in occupancy['units'] if u['kind'] == 'ở')
residents_max = sum(u['persons_max'] for u in occupancy['units'] if u['kind'] == 'ở')
office_max = 11
occupancy.update({'residents': residents, 'residents_max': residents_max,
                  'office_staff_max': office_max})

# ---------------------------------------------------------------- water demand / storage
Q_RES, Q_OFF = 150, 15          # l/người.ngđ (TCVN 4513:1988 – nhà có WC + hương sen + nước nóng cục bộ; cơ quan 10–15 l/người.ca)
q_day = residents * Q_RES + office_max * Q_OFF          # l
q_day_tot = q_day * 1.10                                 # +10 % rửa, rò rỉ
q_day_max = (residents_max * Q_RES + office_max * Q_OFF) * 1.10
TANK = 1.50
ug_inner = (1.70, 1.40, 1.20)                            # bể ngầm lòng (HS2023 tr.69)
ug_gross = ug_inner[0] * ug_inner[1] * ug_inner[2]
ug_use = ug_inner[0] * ug_inner[1] * 1.00                # trừ 0,2 m (đáy hút + khoảng trống)

# pump head: suction foot -1.20 (đáy lòng bể -1.30), delivery tank top +13.10
pump_static = 13.10 - (-1.20)
# Hazen-Williams, PPR Ø32 PN10 (ID 26.2 mm), Q 2 m3/h, L 30 m x 1.3 fittings
Qp = 2.0 / 3600
J = 10.67 * Qp ** 1.852 / (140 ** 1.852 * 0.0262 ** 4.87)
pump_fric = J * 30 * 1.3
pump_H = pump_static + pump_fric + 2.0

# gravity heads (tank low level +11.70 / full +13.10)
LOW, FULL = 11.70, 13.10
heads = {
    'T3_shower_head_+9.20': [r3(LOW - 9.20), r3(FULL - 9.20)],
    'T3_heater_inlet_+9.00': [r3(LOW - 9.00), r3(FULL - 9.00)],
    'T2_shower_head_+5.60': [r3(LOW - 5.60), r3(FULL - 5.60)],
    'T1_shower_head_+2.00': [r3(LOW - 2.00), r3(FULL - 2.00)],
}

# ---------------------------------------------------------------- septic
sep_inner = {'width': 1.10, 'compartments_len': [1.30, 0.65, 0.65], 'water_depth_est': 0.95}
sep_wet = sep_inner['width'] * sum(sep_inner['compartments_len']) * sep_inner['water_depth_est']
PE = residents + round(office_max * 0.4, 1)              # người tương đương (VP ban ngày ≈ 0,4)
PE_max = residents_max + round(office_max * 0.4, 1)
q_black = 0.040                                          # m3/người.ngđ nước đen (xí + rửa)
def wc(n, a=0.5, T=365):                                 # cặn: a l/ng.ngđ, T ngày hút, W1 95 %, W2 90 %, b 0,7, c 1,2
    return a * T * (100 - 95) * 0.7 * 1.2 * n / ((100 - 90) * 1000)
sep = {
    'existing': 'Hầm tự hoại 3 ngăn xây gạch HS2023 tr.68: ngoài 1,50 × 3,20 m, lòng rộng 1,10, ngăn 1,30 + 0,65 + 0,65 m; '
                'x 0,20–1,70 × y −8,40…−5,20 dưới sân sau; ống vào/ra ø90',
    'wet_volume_m3_est': r3(sep_wet),
    'design_PE': PE, 'design_PE_max': PE_max,
    'blackwater_only': {
        'Q_m3_day': r3(PE * q_black),
        'W_liquid_1day': r3(PE * q_black), 'W_liquid_2day': r3(2 * PE * q_black),
        'W_sludge_pump_12mo': r3(wc(PE)), 'W_sludge_pump_24mo': r3(wc(PE, T=730)),
        'W_total_range_m3': [r3(PE * q_black + wc(PE)), r3(2 * PE * q_black + wc(PE))],
        'W_total_range_m3_PEmax': [r3(PE_max * q_black + wc(PE_max)), r3(2 * PE_max * q_black + wc(PE_max))],
    },
    'if_greywater_added': {
        'Q_m3_day': r3(PE * 0.135),
        'W_total_range_m3': [r3(PE * 0.135 + wc(PE, a=0.8)), r3(2 * PE * 0.135 + wc(PE, a=0.8))],
    },
    'method': 'W = Wn + Wc (TCVN 7957:2008 / TCVN 4474:1987): Wn = 1–2 ngày lưu nước; Wc = a·T·(100−W1)·b·c·N / ((100−W2)·1000), '
              'a 0,5 l/ng.ngđ (chỉ nước đen; 0,8 khi gộp nước xám), T 365 ngày, W1 95 %, W2 90 %, b 0,7, c 1,2',
}
sep['verdict'] = ('ĐỦ (sát) nếu CHỈ nhận nước đen (xí) + hút bùn 12 tháng/lần; nước xám (tắm, rửa, bếp, máy giặt) '
                  'BẮT BUỘC đi riêng ra hố ga như HS2023. Nếu mỗi căn 3 người hoặc muốn hút 2–3 năm/lần → thêm 1 bể '
                  'đúc sẵn/composite ≈ 2 m³ nối tiếp (bể đúc sẵn theo TCVN 10334:2014) hoặc hút 6 tháng/lần.')

# ---------------------------------------------------------------- electrical loads (kW)
def load(uid, name, items, ks, phase, board, feeder):
    inst = round(sum(v for v in items.values()), 2)
    dem = round(sum(items[k] * ks.get(k, 1.0) for k in items), 1)
    return {'id': uid, 'name': name, 'items_kW': items, 'P_installed_kW': inst,
            'P_demand_kW': dem, 'I_A_1ph': round(dem * 1000 / (220 * 0.9), 1),
            'phase': phase, 'board': board, 'feeder': feeder}

KS = {'den': 1.0, 'o_cam': 0.3, 'dieu_hoa': 0.9, 'binh_nong_lanh': 0.5, 'bep_tu': 0.5,
      'hut_mui': 0.5, 'tu_lanh': 1.0, 'may_giat': 0.5, 'quat_hut_wc': 1.0}
flat_items = lambda ac, hob, washer: {
    'den': 0.25, 'o_cam': 1.2, 'dieu_hoa': ac, 'binh_nong_lanh': 2.5, 'bep_tu': hob,
    'hut_mui': 0.15, 'tu_lanh': 0.15, 'may_giat': washer, 'quat_hut_wc': 0.03}
F2 = 'MCB 2P 40A tại TĐ-KT → cáp Cu/PVC 2×10 + E10 trong ống (≤ 20 m); tủ căn: MCB tổng 2P 40A + RCBO 30 mA'
loads = [
    load('A', 'Căn A (T2) – 2 máy lạnh 9 000 BTU, bếp domino 2 vùng, chưa có máy giặt', flat_items(1.8, 3.0, 0.0), KS, 'L2', 'DB-A', F2),
    load('B', 'Căn B (T2) – 2 máy lạnh 9 000 BTU', flat_items(1.8, 3.5, 0.5), KS, 'L2', 'DB-B', F2),
    load('VP', 'Văn phòng (T2) – 2 cassette 18 000 BTU, 8 máy tính, pantry', {
        'den': 0.6, 'o_cam': 2.0, 'dieu_hoa': 3.2, 'binh_nong_lanh': 2.5, 'pantry': 1.5, 'quat_hut_wc': 0.03},
        {'den': 1.0, 'o_cam': 0.6, 'dieu_hoa': 0.9, 'binh_nong_lanh': 0.5, 'pantry': 0.3}, 'L3', 'DB-VP', F2),
    load('D', 'Căn D (T3) – 9 000 + 12 000 BTU (đề xuất thêm)', flat_items(2.1, 3.5, 0.5), KS, 'L2', 'DB-D', F2),
    load('E', 'Căn E (T3) – 9 000 + 12 000 BTU (đề xuất thêm)', flat_items(2.1, 3.5, 0.5), KS, 'L3', 'DB-E', F2),
    load('G', 'Căn G (T3) – 2 × 12 000 BTU (PN kính hướng tây) (đề xuất thêm)', flat_items(2.4, 3.5, 0.5), KS, 'L1', 'DB-G', F2),
    load('CHUNG', 'Dùng chung (TĐ-C): đèn hành lang/sảnh/thang, đèn sự cố + EXIT, server + máy lạnh server 24/7, bơm tăng áp T3, ổ cắm mái', {
        'den_chung': 0.35, 'den_su_co_exit': 0.15, 'server_ups': 1.5, 'dieu_hoa_server': 1.0,
        'bom_tang_ap': 0.37, 'o_cam_mai_bao_tri': 0.5, 'mang_camera': 0.1},
        {'o_cam_mai_bao_tri': 0.2}, 'L3', 'TĐ-C', 'MCB 2P 32A tại TĐ-KT → Cu 2×6 + E6'),
    load('SAC', 'Sạc xe máy/xe đạp điện ngoài trời (ĐC-20) – 3 ổ, hẹn giờ', {'sac_xe': 2.4}, {'sac_xe': 0.8}, 'L3', 'TCT',
         'RCBO 1P+N 25A 30 mA + timer tại TCT (công tơ con riêng)'),
    load('T1', 'Nhà chủ T1 (giữ tủ TĐT T1 hiện hữu) – 3 máy lạnh (2HP + 2×1,5HP), bếp từ, 2 bình NL (thêm bình WC1), giặt + sấy, bơm cấp, cổng', {
        'dieu_hoa': 4.2, 'bep_tu': 3.5, 'hut_mui': 0.2, 'binh_nong_lanh': 5.0, 'may_giat': 0.5, 'may_say': 2.0,
        'tu_lanh': 0.2, 'den': 0.6, 'o_cam': 1.5, 'bom_cap_len_bon': 0.75, 'cong_tu_dong': 0.4},
        {'dieu_hoa': 0.8, 'bep_tu': 0.5, 'hut_mui': 0.5, 'binh_nong_lanh': 0.4, 'may_giat': 0.5, 'may_say': 0.5,
         'o_cam': 0.3, 'bom_cap_len_bon': 0.5, 'cong_tu_dong': 0.2}, 'L1', 'TĐT-T1 (hiện hữu)',
        'MCB 2P 63A tại TCT → Cu 2×16 + E16 (cáp vào 2×10 hiện hữu không đủ)'),
]
sum_dem = round(sum(l['P_demand_kW'] for l in loads), 1)
K_DT = 0.70
P_tt = round(sum_dem * K_DT, 1)
S_tt = round(P_tt / 0.9, 1)
I_3ph = round(S_tt * 1000 / (math.sqrt(3) * 380), 1)
I_1ph = round(S_tt * 1000 / 220, 1)
phase = {}
for l in loads:
    phase[l['phase']] = round(phase.get(l['phase'], 0) + l['P_demand_kW'], 1)
tenant_ids = ('A', 'B', 'VP', 'D', 'E', 'G', 'CHUNG')
sub_dem = round(sum(l['P_demand_kW'] for l in loads if l['id'] in tenant_ids), 1)
sub_phase = {}
for l in loads:
    if l['id'] in tenant_ids:
        sub_phase[l['phase']] = round(sub_phase.get(l['phase'], 0) + l['P_demand_kW'], 1)
sub_I_max = round(max(sub_phase.values()) * 0.85 * 1000 / (220 * 0.9), 1)

# ---------------------------------------------------------------- key heights
key_heights = {
    'T1_floor': 0.0, 'T1_beam_bottom': 3.25, 'T2_slab_underside': 3.50, 'T2_floor': 3.60,
    'T1_service_ceiling': 2.80,
    'T1_service_ceiling_zones': 'WC1; bếp T1 (dải dọc trục A y −9,80…−9,15); dải hành lang sảnh trong x 6,40–6,85 (y −4,0…−8,2); '
                                'giặt–sấy; sân sau (dải x 0,15–0,80); phòng ăn T1 dải sát tường trục 2 (x 6,875–7,60 × y −9,80…−7,40)',
    'T1_collectors_invert': 'ống góp trần T1: đáy ống bắt đầu +3,06…+3,13 (đỉnh ống < đáy dầm +3,25) → về K1 +2,93…+3,01 (dốc 2 %)',
    'T2_beam_bottom': 6.85, 'T3_slab_underside': 7.10, 'T3_floor': 7.20,
    'T2_ceiling_under_T3_pipes': 6.50,
    'T2_ceiling_under_T3_pipes_zones': 'WC A; dải bếp A dọc tường trục B (y −4,97…−4,55); bếp B phần x 3,60–6,70 × y −9,80…−8,30; WC VP',
    'VP_ceiling_existing': 6.60,
    'seno_old_bottom_assumed': 6.95,
    'T3_WC_floor_finish': 7.20,
    'T3_WC_floor_note': 'không nâng sàn; cán tạo dốc 1 % dày 20–40 trên chống thấm; phễu thu có lõi chống mùi; xả xuyên sàn cũ (khoan rút lõi) xuống trần T2',
    'T3_WC_ceiling': 9.80, 'T3_heater': [9.00, 9.50], 'T3_shower_head': 9.20, 'T2_shower_head': 5.60,
    'roof_eave_steel': 10.80, 'roof_ridge_top': 11.35,
    'tank_bottom': 11.50, 'tank_outlet': 11.55, 'tank_low_level': LOW, 'tank_top': 13.18,
    'ac_rack_top': 11.63,
    'T1_underfloor_pipes': -0.35, 'septic_inlet_invert': -0.44, 'manhole_inlet_invert': -0.45,
    'underground_tank_inner_bottom': -1.30,
    'vent_top_min': 'đầu ống thông hơi ≥ 0,7 m trên mặt mái (≈ +11,6 ở trục 1*; ≈ +11,9 ở P2/P3)',
}

# ---------------------------------------------------------------- shafts / boxes
shafts = [
    {'id': 'K1', 'name': 'Trục chính 1*/A – góc WC1 (chủ nhà chốt 24/11: mọi thoát nước T2 xuống đây)',
     'x': 0.42, 'y': -9.68, 'z_from': -0.45, 'z_to': 11.60,
     'boxes': {
         'T1': {'box': [0.15, -9.80, 0.75, -9.50], 'room': 'T1-07 WC1 (góc khu sen)', 'z': [-0.45, 3.50],
                'note': 'mở rộng hộp gen T1-E19 (0,15–0,90 × −9,80…−9,70) thành 0,60 × 0,30'},
         'T2': {'box': [0.15, -9.85, 0.60, -9.55], 'room': 'T2-08 WC B (góc tắm)', 'z': [3.60, 7.10],
                'note': 'HG-BE 0,30 × 0,20 → 0,45 × 0,30'},
         'T3': {'box': [0.125, -9.875, 0.55, -9.60], 'room': 'T3-07 PN E (góc)', 'z': [7.20, 10.85],
                'note': 'T3-W20 0,33 × 0,225 → 0,43 × 0,28; chỉ ống khô + thông hơi, KHÔNG có ống thoát nước'},
     },
     'size': '0,60×0,30 (T1) / 0,45×0,30 (T2) / 0,43×0,28 (T3)',
     'carries': [
         'TP – ống đứng xí Ø110 uPVC −0,45 → +3,05 (THAY TP1 D90): nhận ống góp xí C-A, C-1*, WC B',
         'TB – ống đứng nước xám Ø90 uPVC −0,45 → +3,05 (THAY TB1 D60): nhận C-A, C-1*, WC B, bếp B',
         'TH – thông hơi Ø90 từ đỉnh TP/TB +3,05 lên qua WC B, PN E → mái P1, đầu ống ≥ +11,6 (THAY TH D42)',
         'CB – ống bơm lên bồn PPR Ø32 (thay/nối CB-D27, kéo từ +7,20 lên bồn mới +13,2)',
         'C-T1 – cấp xuống T1 PPR Ø32 (giữ C1-D34 cũ dưới +7,20 nếu còn tốt)',
         'C-B – cấp căn B PPR Ø25 (sau đồng hồ B trên mái)',
         'ĐH-B – ống gas + dây tín hiệu điều hòa căn B (lên P1 → giá GD-CN)',
         'TM-D60 cũ 1*/A: hết nhận mưa → bịt đầu trên +7,20 hoặc dùng làm ống nước ngưng nếu dò được chân ống',
         'ống nóng cũ WC3→WC1 (0,37; −9,72): bỏ – WC1 phải có bình nóng lạnh riêng',
     ],
     'reuse': 'giữ VỊ TRÍ trục + hộp; thay toàn bộ ống thoát (D90/D60/D42 quá nhỏ cho 6 WC)'},
    {'id': 'K2', 'name': 'Hộp HG-AD (WC A) + S-AD (WC D) – ống rơi của căn D xuống trần T1, KHÔNG xuống đất',
     'x': 0.44, 'y': -4.12, 'z_from': 3.10, 'z_to': 11.90,
     'boxes': {
         'T1': {'box': None, 'room': 'T1-09 giặt–sấy', 'z': None,
                'note': 'KHÔNG có ống đứng qua T1 (bỏ hộp T1-N08 theo quyết định 24/11) – ống rẽ ngang ở trần +3,1 thành C-1*'},
         'T2': {'box': [0.15, -4.24, 0.60, -3.99], 'room': 'T2-04 WC A (sát đầu bồn cầu A)', 'z': [3.60, 7.10],
                'note': 'HG-AD 0,30 × 0,25 → 0,45 × 0,25 để 2 ống rơi cách dầm D5/1* (x 0–0,20) ≥ 0,10: xí Ø110 tại (0,37; −4,12), xám Ø90 tại (0,53; −4,12)'},
         'T3': {'box': [0.125, -4.95, 0.33, -4.70], 'room': 'T3-04 WC D (góc trái bồn cầu, dưới bình NL)', 'z': [7.20, 10.85],
                'note': 'S-AD mới 0,20 × 0,25; ống thoát D xuyên sàn ngay dưới thiết bị, trong hộp chỉ có thông hơi + cấp A + gas A'},
     },
     'size': '0,45×0,25 (T2) / 0,20×0,25 (T3)',
     'carries': [
         'ống rơi xí căn D Ø110 (+7,10 → +3,12)', 'ống rơi nước xám căn D Ø90 (WC D + bếp D + máy giặt D)',
         'thông hơi Ø60 → S-AD → mái P2', 'C-A Ø25 (đồng hồ A trên mái → P2 → S-AD → trần WC A)',
         'ĐH-A – ống gas điều hòa căn A (→ S-AD → P2 → giá)'],
     'reuse': 'hộp HG-AD kiến trúc đã vẽ'},
    {'id': 'K3', 'name': 'Hộp 2/A (WC VP + WC G) – ống rơi của căn E, G xuống trần T1, KHÔNG xuống đất',
     'x': 7.18, 'y': -9.63, 'z_from': 3.10, 'z_to': 11.90,
     'boxes': {
         'T1': {'box': [6.90, -9.80, 7.40, -9.48], 'room': 'T1-03 phòng ăn (góc cột 2/A) – chỉ hộp trần +2,80', 'z': [2.80, 3.50],
                'note': 'ống rẽ ngang ngay dưới sàn T2, luồn dưới dầm D3/2 sang trần bếp T1'},
         'T2': {'box': [6.90, -9.80, 7.40, -9.48], 'room': 'T2-11 WC VP (góc khu tắm, chỗ ống C1-D34 + TM-D60 cũ tại 2/A)', 'z': [3.60, 7.10],
                'note': 'hộp mới 0,50 × 0,32 – khu tắm VP còn ≈ 0,7 × 0,8 + 0,5 × 0,5; xí Ø110 tại (7,10; −9,63), xám Ø90 tại (7,27; −9,63) (cách dầm D1/A, D3/2 ≥ 0,10)'},
         'T3': {'box': [7.44, -9.875, 7.68, -9.58], 'room': 'T3-11 WC G (giữa bồn cầu và lavabo G, sát tường trục A)', 'z': [7.20, 9.80],
                'note': 'hộp 0,24 × 0,30 chỉ chứa thông hơi K3 Ø60 (lõi (7,50; −9,64)) + ống cấp VP Ø25 (lõi (7,63; −9,66)); '
                        'KHÔNG đặt ở góc x 6,76–6,96 vì ngay trên dầm D3/2; thiết bị G xả xuyên đáy sê nô ngay dưới thiết bị'},
     },
     'size': '0,50×0,32 (T2) / 0,24×0,30 (T3)',
     'carries': [
         'ống rơi xí Ø110 (WC G + WC E)', 'ống rơi nước xám Ø90 (WC G, bếp G, WC E, bếp E, máy giặt E, G)',
         'thông hơi Ø60 → trần WC G → P3', 'C-VP Ø25 (đồng hồ VP trên mái → P3 → hộp → trần WC VP)',
         'C1-D34 + TM-D60 cũ tại 2/A: hết chức năng (mái cũ) → tháo/bịt, dùng lại lỗ sàn + vị trí'],
     'reuse': 'vị trí ống cũ 2/A (lỗ sàn, sê nô cũ chảy về đây)'},
    {'id': 'K-DIEN', 'name': 'Ống chờ điện/mạng T3 → T2 (sàn phòng kỹ thuật)',
     'x': 7.06, 'y': -5.36, 'z_from': 6.60, 'z_to': 8.20,
     'boxes': {'T3': {'box': [6.98, -5.44, 7.14, -5.28], 'room': 'T3-15 phòng kỹ thuật (góc cửa)', 'z': [7.20, 8.20],
                      'note': 'mép lỗ cách dầm D3/2 (x 6,70–6,90) và DM1/B (y −5,20…−5,00) ≥ 0,10'}},
     'size': '3 ống HDPE/uPVC Ø50 xuyên sàn cũ (sê nô) + chèn chống cháy',
     'carries': ['cáp DB-A, DB-B, DB-VP (2×10 + E10)', 'mạng LAN/camera T2', '1 ống dự phòng (báo cháy có tủ – PA3)'],
     'reuse': 'mới'},
    {'id': 'R-NGOAI', 'name': 'Trục cáp ngoài nhà – góc mép sàn T2/T3 tại (15,95; −4,20)',
     'x': 15.95, 'y': -4.20, 'z_from': -0.90, 'z_to': 10.40,
     'boxes': {},
     'size': '2 ống thép mạ kẽm Ø50 (hoặc HDPE gân + máng chống UV) ốp mép dầm biên',
     'carries': ['cáp tổng tầng cho thuê 3 pha Cu/XLPE 4×25 + E16 (TCT → TĐ-KT)', 'cáp mạng internet vào phòng server'],
     'reuse': 'mới'},
]

# ---------------------------------------------------------------- drainage routes (T1 ceiling, T2 ceiling, underfloor)
S = 0.02
cA_xi, LcAxi, dcAxi = run([[7.10, -9.63], [6.55, -9.62], [2.00, -9.62], [0.45, -9.66]], 3.11, S)
cA_ru, LcAru, dcAru = run([[7.27, -9.63], [7.20, -9.42], [6.55, -9.42], [2.00, -9.42], [0.58, -9.62]], 3.06, S)
bA_ru, LbA, dbA = run([[6.40, -4.15], [6.55, -4.30], [6.55, -9.42]], 3.18, S)
c1_xi, Lc1xi, dc1xi = run([[0.37, -4.12], [0.33, -4.60], [0.33, -9.40], [0.45, -9.66]], 3.12, S)
c1_ru, Lc1ru, dc1ru = run([[0.53, -4.12], [0.55, -4.60], [0.55, -9.35], [0.58, -9.62]], 3.13, S)
d_xi, _, _ = run([[0.43, -4.55], [0.37, -4.12]], 6.95, S)
d_ru, LdRu, ddRu = run([[5.25, -4.72], [2.00, -4.75], [0.70, -4.75], [0.53, -4.12]], 6.74, S)
e_xi, _, _ = run([[6.31, -8.60], [6.55, -9.40], [7.10, -9.63]], 6.74, S)
e_ru, LeRu, deRu = run([[4.85, -8.40], [4.85, -9.40], [6.55, -9.40], [7.27, -9.45], [7.27, -9.63]], 6.80, S)
g_bep, LgB, dgB = run([[10.55, -9.55], [7.40, -9.55], [7.27, -9.63]], 6.78, S)
g_xi, _, _ = run([[7.20, -9.45], [7.10, -9.63]], 6.95, S)
g_ru, _, _ = run([[7.15, -8.70], [7.30, -9.20], [7.27, -9.63]], 6.82, S)
g_lav, _, _ = run([[7.65, -9.55], [7.27, -9.60]], 6.80, S)
uf_xi, _, _ = run([[0.45, -9.66], [0.75, -8.40], [0.75, -8.00]], -0.40, S)
uf_ru, Lufru, dufru = run([[0.58, -9.66], [0.82, -9.65], [2.58, -9.65], [2.67, -9.53], [2.67, -7.22]], -0.35, S)

drainage = {
    'owner_decision': 'Chủ nhà 24/11/2026 10:59: “tất cả tầng 2 là xuống trục chỗ nvs 1 luôn” – toàn bộ thoát nước T2 '
                      '(WC, bếp, máy giặt, phễu thu của A, B, VP) gom ngang trong trần T1 về trục K1 góc 1*/A. Không có ống đứng T2 nào khác xuống đất.',
    'principles': [
        'Một điểm xuống đất duy nhất: K1 (1*/A). K2, K3 chỉ là ống RƠI của T3 qua WC tầng 2, kết thúc ở trần T1 rồi đi ngang về K1.',
        'Tách 2 hệ như HS2023: nước đen (xí) → hầm tự hoại; nước xám (tắm, lavabo, bếp, máy giặt, phễu) → hố ga → mương sau. '
        'Không gộp vì hầm tự hoại chỉ đủ cho nước đen (xem septic_check).',
        'Ống ngang trần T1 đi sát dưới đáy dầm (+3,25), qua dầm bằng cách luồn DƯỚI (không khoan dầm BTCT); trần thả +2,80 chỉ ở khu dịch vụ, '
        'KHÔNG đi trên trần phòng ngủ PN1, PN2, PN3 nhà chủ.',
        'Lỗ xuyên sàn T2 (bê tông cũ D100) đặt ngay dưới thiết bị, chỉ ở khu WC/bếp; lavabo A đặt lỗ ở x ≤ 1,60 (trên giặt–sấy, không trên PN3); '
        'bếp B, máy giặt B xuyên tấm ALC lấp ô thang cũ: khoan theo hướng dẫn NSX hoặc chừa ô khi lắp tấm, tránh OT1/OT2/OT3.',
        'T3: KHÔNG nâng sàn WC (tránh thêm tải lên móng/cột yếu). Phễu thu + bồn cầu xả đứng, khoan rút lõi sàn mái cũ Ø90–Ø140 (scan thép, '
        'tránh dầm), ống ngang chạy trong trần thả +6,50 của WC/bếp tầng 2 bên dưới rồi vào K2/K3. WC G nằm trên sê nô cũ (đáy ≈ +6,95): '
        'lớp lấp sê nô cho dốc sàn, thiết bị G cũng xả xuyên đáy sê nô xuống trần WC VP rồi vào K3.',
        'Độ dốc (TCVN 4474:1987): Ø110 ≥ 1,2 % (dùng 2 %); Ø90 ≥ 1,5 % (dùng 2 %); Ø60 ≥ 2,5 % (dùng 3 %). Ống đứng nối bằng chếch 45° + Y.',
        'Thông hơi: K1 Ø90, K2/K3 Ø60 lên mái ≥ 0,7 m; ống góp trần T1 được thông hơi 2 đầu (K2/K3 ở đầu, K1 ở cuối). '
        'Cửa thông tắc ở chân mỗi ống rơi và mỗi chỗ đổi hướng; nắp thăm trần 450 × 450 ở trần T1/T2.',
        'Không đi ống nước trong/trên phòng server (yêu cầu 08/09).',
    ],
    'sizes': {'xi_branch': 'Ø110 (bồn cầu)', 'xi_stack': 'Ø110', 'grey_branch': 'Ø60 (sen, phễu, lavabo, chậu bếp, máy giặt)',
              'grey_collector': 'Ø90', 'grey_stack': 'Ø90', 'vent': 'Ø90 (K1) / Ø60 (K2, K3)',
              'capacity_note': 'ống đứng Ø110 nhận 6 WC (A, B, VP, D, E, G): q ≈ 2,5 l/s < 3,2 l/s (nối 90°) / 4,3 l/s (nối 45°) – đạt; '
                               'ống xám Ø90 nhận 6 khu tắm + 5 bếp + 4 máy giặt q ≈ 2,2 l/s – đạt (D60 cũ KHÔNG đạt)'},
    'replace': [
        'TP1 D90 trong K1 (−0,35…+3,30) → Ø110',
        'TB1 D60 trong K1 → Ø90',
        'TH D42 → Ø90 (kéo dài lên mái mới)',
        'ống xí ngầm D90 từ K1 vào hầm tự hoại (thoat-12, ≈ 1,9 m dưới nền WC1/sân sau) → Ø110 + mở rộng cổ vào hầm ø90 → ø110',
        'ống xám ngầm D60 từ K1 về hố ga (thoat-9, ≈ 4,6 m dưới nền WC1 + dải bếp/hành lang x 2,6–2,7) → Ø90',
        'các nhánh T2 2023 (WC3 cũ, thoat-24/25/26) → bỏ, bịt',
    ],
    'collectors': [
        {'id': 'C-A-XI', 'sys': 'xi', 'dia': 110, 'level': 'trần T1', 'pts': cA_xi, 'L': LcAxi, 'drop': dcAxi,
         'serves': ['K3 (E, G)', 'WC VP', 'WC B (nối cuối, ngay trên K1)'],
         'note': 'dọc tường trục A (y ≈ −9,60) từ góc 2/A qua phòng ăn (dải sát tường) → luồn dưới dầm D3/2 → trần bếp T1 (song song OT3 y −9,0) → luồn dưới D3/1 → WC1 → K1'},
        {'id': 'C-A-RUA', 'sys': 'xam', 'dia': 90, 'level': 'trần T1', 'pts': cA_ru, 'L': LcAru, 'drop': dcAru,
         'serves': ['K3 (E, G)', 'WC VP', 'nhánh bếp A', 'bếp B + máy giặt B', 'WC B'], 'note': 'song song C-A-XI, cách 0,18'},
        {'id': 'BR-BEP-A', 'sys': 'xam', 'dia': 60, 'level': 'trần T1', 'pts': bA_ru, 'L': LbA, 'drop': dbA,
         'serves': ['chậu rửa bếp A'],
         'note': 'xuyên sàn tại (6,40; −4,15) (cách dầm D6A 0,15) → dải trần hành lang sảnh trong sát tường trục 2 → luồn dưới D1/B, D6 → nhập C-A-RUA tại (6,55; −9,42); đáy ống nhánh cao hơn ống góp'},
        {'id': 'C-1-XI', 'sys': 'xi', 'dia': 110, 'level': 'trần T1', 'pts': c1_xi, 'L': Lc1xi, 'drop': dc1xi,
         'serves': ['K2 (D)', 'WC A'],
         'note': 'dọc tường trục 1* (x ≈ 0,32) qua trần giặt–sấy → luồn dưới dầm D1/B (đỉnh ống +3,21 < +3,25) → sân sau → WC1 → K1'},
        {'id': 'C-1-RUA', 'sys': 'xam', 'dia': 90, 'level': 'trần T1', 'pts': c1_ru, 'L': Lc1ru, 'drop': dc1ru,
         'serves': ['K2 (D: WC + bếp + máy giặt)', 'WC A (sen, lavabo)'], 'note': 'song song C-1-XI'},
        {'id': 'T3D-XI', 'sys': 'xi', 'dia': 110, 'level': 'trần WC A (T2)', 'pts': d_xi, 'serves': ['bồn cầu D'], 'note': 'ngắn, vào K2'},
        {'id': 'T3D-RUA', 'sys': 'xam', 'dia': 90, 'level': 'trần bếp A + WC A (T2)', 'pts': d_ru, 'L': LdRu, 'drop': ddRu,
         'serves': ['chậu + máy giặt D', 'sen + lavabo D'],
         'note': 'dải trần +6,50 sát tường trục B trong bếp A; luồn dưới dầm D3/1 (đáy +6,85) → K2'},
        {'id': 'T3E-XI', 'sys': 'xi', 'dia': 110, 'level': 'trần bếp B (T2)', 'pts': e_xi,
         'serves': ['bồn cầu E'], 'note': 'lỗ sàn (6,31; −8,60) – phía nam dầm D7/−8,15; luồn dưới D3/2 vào K3'},
        {'id': 'T3E-RUA', 'sys': 'xam', 'dia': 90, 'level': 'trần bếp B (T2)', 'pts': e_ru, 'L': LeRu, 'drop': deRu,
         'serves': ['chậu + máy giặt E', 'sen + lavabo E (lavabo đi trong sàn về y ≤ −8,30 rồi mới khoan)']},
        {'id': 'T3G-BEP', 'sys': 'xam', 'dia': 90, 'level': 'trần thả VP +6,60 (T2)', 'pts': g_bep, 'L': LgB, 'drop': dgB,
         'serves': ['chậu + máy giặt G'],
         'note': 'xuyên tấm ALC sàn mới giữa DP5/DP6/DP7; đi dưới đáy dầm thép DP (≥ +6,875) và DS-A1; vào trần WC VP → K3'},
        {'id': 'T3G-XI', 'sys': 'xi', 'dia': 110, 'level': 'trần WC VP (T2)', 'pts': g_xi,
         'serves': ['bồn cầu G'], 'note': 'lỗ ngay dưới bồn cầu G qua đáy sê nô cũ; lớp lấp sê nô (≈ 0,25) cho phép tạo dốc sàn WC G mà không nâng cốt'},
        {'id': 'T3G-RUA', 'sys': 'xam', 'dia': 90, 'level': 'trần WC VP (T2)', 'pts': g_ru, 'serves': ['phễu sen G']},
        {'id': 'T3G-LAV', 'sys': 'xam', 'dia': 60, 'level': 'trần WC VP (T2)', 'pts': g_lav, 'serves': ['lavabo G (ống đi trong sàn về x 7,65 – tránh dầm D5/8.1)']},
        {'id': 'NGAM-XI', 'sys': 'xi', 'dia': 110, 'level': 'dưới nền T1', 'pts': uf_xi, 'serves': ['K1 → hầm tự hoại'], 'note': 'thay D90 (thoat-12)'},
        {'id': 'NGAM-RUA', 'sys': 'xam', 'dia': 90, 'level': 'dưới nền T1', 'pts': uf_ru, 'L': Lufru, 'drop': dufru,
         'serves': ['K1 → hố ga 900×900 → D140 → mương sau'], 'note': 'thay D60 (thoat-9); đập nền WC1 + dải bếp/hành lang'},
    ],
    'slab_cores': {
        'T2_slab_into_T1_ceiling': [
            {'fix': 'bồn cầu A', 'xy': [0.45, -4.42], 'd': 110}, {'fix': 'phễu sen A', 'xy': [1.25, -4.45], 'd': 90},
            {'fix': 'lavabo A (dời lỗ)', 'xy': [1.55, -4.15], 'd': 60}, {'fix': 'chậu bếp A', 'xy': [6.40, -4.15], 'd': 60},
            {'fix': 'ống rơi K2 – xí', 'xy': [0.37, -4.12], 'd': 130}, {'fix': 'ống rơi K2 – xám', 'xy': [0.53, -4.12], 'd': 110},
            {'fix': 'bồn cầu B', 'xy': [1.40, -9.45], 'd': 110}, {'fix': 'phễu sen B', 'xy': [0.60, -9.42], 'd': 90},
            {'fix': 'lavabo B', 'xy': [0.45, -8.40], 'd': 60},
            {'fix': 'chậu bếp B (tấm ALC)', 'xy': [2.90, -9.60], 'd': 60}, {'fix': 'máy giặt B (tấm ALC)', 'xy': [4.10, -9.60], 'd': 60},
            {'fix': 'bồn cầu VP', 'xy': [7.10, -8.62], 'd': 110}, {'fix': 'phễu sen VP', 'xy': [7.55, -9.40], 'd': 90},
            {'fix': 'lavabo VP', 'xy': [7.05, -7.75], 'd': 60},
            {'fix': 'ống rơi K3 – xí', 'xy': [7.10, -9.63], 'd': 130}, {'fix': 'ống rơi K3 – xám', 'xy': [7.27, -9.63], 'd': 110},
        ],
        'T3_slab_into_T2_ceiling': [
            {'fix': 'bồn cầu D', 'xy': [0.43, -4.55], 'd': 110}, {'fix': 'phễu sen D', 'xy': [0.55, -4.05], 'd': 90},
            {'fix': 'lavabo D (dời khỏi dầm D3/1)', 'xy': [1.55, -4.70], 'd': 60},
            {'fix': 'chậu bếp D', 'xy': [4.60, -4.72], 'd': 60}, {'fix': 'máy giặt D', 'xy': [5.25, -4.72], 'd': 60},
            {'fix': 'bồn cầu E', 'xy': [6.31, -8.60], 'd': 110}, {'fix': 'phễu sen E', 'xy': [5.60, -9.50], 'd': 90},
            {'fix': 'lavabo E (dời về y −8,40)', 'xy': [6.40, -8.40], 'd': 60},
            {'fix': 'chậu bếp E', 'xy': [4.85, -8.40], 'd': 60}, {'fix': 'máy giặt E', 'xy': [4.85, -9.50], 'd': 60},
            {'fix': 'chậu bếp G (tấm ALC)', 'xy': [10.55, -9.55], 'd': 60}, {'fix': 'máy giặt G (tấm ALC)', 'xy': [9.95, -9.55], 'd': 60},
            {'fix': 'bồn cầu G (đáy sê nô)', 'xy': [7.20, -9.45], 'd': 110}, {'fix': 'phễu sen G (đáy sê nô)', 'xy': [7.15, -8.70], 'd': 90},
            {'fix': 'lavabo G (đáy sê nô, dời về x 7,65)', 'xy': [7.65, -9.55], 'd': 60},
            {'fix': 'thông hơi K3 lên WC G', 'xy': [7.50, -9.64], 'd': 75}, {'fix': 'cấp VP xuống', 'xy': [7.63, -9.66], 'd': 40},
            {'fix': 'ống chờ điện K-DIEN (3 × Ø50)', 'xy': [7.06, -5.36], 'd': 110},
            {'fix': 'ống lồng gas VP qua sàn hành lang (tấm ALC)', 'xy': [8.40, -4.60], 'd': 80},
        ],
        'rule': 'khoan rút lõi, scan thép trước; tránh dầm (T2: D1/A, D1/B, D3/1, D3/2, D5/1*, D6, D6A; T3: DM1/A, DM1/B, D3/1, D3/2, D5/1*, D5/8.1, D7/−3,7, D7/−8,15) ≥ 0,10 m; '
                'mỗi lỗ có cổ ống chống thấm + vữa không co ngót; KS kết cấu duyệt danh sách lỗ',
    },
    'septic_check': sep,
    'manhole': 'Hố ga 900×900 (x 2,10–3,00 × y −7,45…−6,55) giữ; nên thêm ngăn tách mỡ hoặc bẫy mỡ dưới chậu từng bếp (5 bếp thuê).',
    'grey_bypass': True,
}

# ---------------------------------------------------------------- water supply
CB_pts = flat([[0.315, -7.86], [0.30, -8.10], [0.30, -9.72]], 0.30) + flat([[0.30, -9.72]], 10.95) + \
    flat([[0.30, -9.72], [0.80, -8.30], [0.90, -7.50]], 11.00) + [[0.90, -7.50, 13.20]]
HDR = [1.00, -6.45]
water = {
    'source': 'Nước thủy cục → đồng hồ tổng DAWACO hiện hữu (vỉa hè x ≈ 20,8; y −9,66) → bể ngầm hiện hữu dưới bếp T1 → bơm hiện hữu (sân sau) → bồn mái mới BON-1500L → phân phối tự chảy (T1, T2) / bơm tăng áp (T3).',
    'demand': {'norm_resident_l': Q_RES, 'norm_office_l': Q_OFF, 'residents': residents, 'office_max': office_max,
               'Q_day_m3': r3(q_day_tot / 1000), 'Q_day_m3_max_occupancy': r3(q_day_max / 1000),
               'standard': 'TCVN 4513:1988'},
    'roof_tank': {'id': 'BON-1500L', 'volume_m3': TANK, 'pos': [0.90, -7.50], 'z': [11.50, 13.18],
                  'ratio_of_day': r3(TANK / (q_day_tot / 1000)),
                  'verdict': f'GIỮ 1 500 L: ≈ {round(100 * TANK / (q_day_tot / 1000))} % nhu cầu ngày – với bơm tự động phao điện là đủ điều hòa, '
                             'còn dự trữ ≈ 12–14 h khi mất điện/mất nước. Không tăng bồn (tải lên khung mái + móng yếu).'},
    'underground_tank': {'existing': 'x 3,20–5,30 × y −9,80…−8,00 (ngoài 2,1 × 1,8), lòng 1,70 × 1,40 × 1,20',
                         'gross_m3': r3(ug_gross), 'useful_m3': r3(ug_use),
                         'total_storage_days': r3((TANK + ug_use) / (q_day_tot / 1000))},
    'pump': {'id': 'BOM-CAP', 'pos': [0.315, -7.86, 0.15], 'existing': True,
             'H_static_m': r3(pump_static), 'H_friction_m': r3(pump_fric), 'H_required_m': r3(pump_H),
             'Q_m3h': 2.0, 'pipe': 'CB PPR Ø32 qua K1 lên miệng trên bồn (+13,2)',
             'control': 'phao điện bồn mái + phao chống cạn bể ngầm',
             'note': 'kiểm tra nhãn bơm 2023: cần cột áp ≥ 20 m tại 2 m³/h; nếu thấp → thay bơm 0,5–1 HP. Nguồn bơm giữ ở tủ T1 (chủ nhà).'},
    'pressure_check': {'gravity_head_m_low_full': heads,
                       'requirement': 'áp lực tự do tối thiểu ≈ 3 m ở vòi sen, 2 m ở vòi chậu (TCVN 4513:1988); bình nóng lạnh + đồng hồ DN15 mất thêm 1–2,5 m',
                       'verdict': 'T3: KHÔNG đủ áp tự chảy (2,5–3,9 m tĩnh tại đầu sen, còn < 1 m sau đồng hồ + bình) → BƠM TĂNG ÁP cho nhánh T3. '
                                  'T2: đủ (≈ 4 m sau tổn thất) nếu dùng đồng hồ DN20 tổn thất thấp. T1: đủ.'},
    'booster': {'id': 'BTA-T3', 'pos': [1.55, -6.45, 11.05], 'serves': ['D', 'E', 'G'],
                'spec': 'bơm tăng áp điện tử/biến tần 0,25–0,37 kW, Q ≈ 2 m³/h, đặt ~1,5–2,0 bar, bình tích áp + van 1 chiều + ống bypass tự chảy (mất điện vẫn có nước yếu); '
                        'đế cao su chống rung trên giá bồn, hộp che mưa nắng', 'power': 'TĐ-C (công tơ chung)',
                'option': 'nếu T2 kêu yếu: van chuyển A/B/VP sang ống sau bơm (ống góp 2 khoang có van nối)'},
    'meters': {
        'location': 'CỤM ĐỒNG HỒ NƯỚC CDH trên mái cạnh bồn (ngoài giá bồn phía y −6,45, dưới mái che nhỏ) – chủ nhà đọc số; cần thang leo mái cố định (đã thiếu cho bồn, pin, dàn nóng).',
        'header': {'pos': HDR, 'z': 11.05, 'pipe': 'ống ra bồn PPR Ø50 + van khóa + rắc co; ống góp 2 khoang: tự chảy (T1, A, B, VP) / sau bơm (D, E, G)'},
        'items': [
            {'id': 'DH-T1', 'flat': 'T1', 'size': 'không bắt buộc (chủ nhà) – lắp DN25 nếu muốn tách', 'riser': 'C-T1 Ø32 → P1 → K1'},
            {'id': 'DH-A', 'flat': 'A', 'size': 'DN20', 'riser': 'C-A Ø25 → P2 → S-AD → trần WC A'},
            {'id': 'DH-B', 'flat': 'B', 'size': 'DN20', 'riser': 'C-B Ø25 → P1 → K1 → trần WC B'},
            {'id': 'DH-VP', 'flat': 'VP', 'size': 'DN20', 'riser': 'C-VP Ø25 → P3 → trần WC E/G → K3 → trần WC VP'},
            {'id': 'DH-D', 'flat': 'D', 'size': 'DN15–20 (sau bơm)', 'riser': 'C-D Ø25 → P2 → trần WC D'},
            {'id': 'DH-E', 'flat': 'E', 'size': 'DN15–20 (sau bơm)', 'riser': 'C-E Ø25 → P3 → trần WC E'},
            {'id': 'DH-G', 'flat': 'G', 'size': 'DN15–20 (sau bơm)', 'riser': 'C-G Ø25 → P3 → trần WC E → xuyên T3-W14 → trần WC G'},
        ],
        'spec': 'đồng hồ con cơ cấp B/C có kiểm định, mỗi đồng hồ: van khóa trước/sau + van 1 chiều; tùy chọn loại phát xung đọc từ xa về phòng kỹ thuật',
        'main_valves': ['van tổng ra bồn (mái)', 'van khóa đầu mỗi ống đứng (mái)', 'van khóa tổng trong mỗi căn (trần WC, có nắp thăm)', 'van cấp T1 tại K1 trần WC1'],
    },
    'risers': {
        'CB': {'dia': 32, 'pts': CB_pts, 'note': 'bơm (sân sau) → K1 → P1 → miệng trên bồn'},
        'roof_runs': 'ống trên mặt mái từ CDH tới P1 (3,4 m), P2 (1,8 m), P3 (≈ 6,2 m dọc mép trục A) – PPR bọc cách nhiệt + máng che UV, kẹp vào đan, không kẹp xuyên tấm ALC',
        'pipe_material': 'PPR PN10 nước lạnh, PN20 nước nóng; ống đứng căn Ø25, T1 Ø32, CB Ø32, ra bồn Ø50',
    },
    'hot_water': {'decision': 'Bình nóng lạnh điện riêng từng WC (đã có trong mô hình: A, B, VP, D, E, G) 20–30 L, 2,5 kW, ống nóng PPR PN20; '
                              'cấp nóng chậu bếp chỉ khi bếp sát WC (B, D, E, G); A, VP chỉ nước lạnh ở chậu.',
                  'why': 'rẻ, mỗi căn tự trả tiền điện trên công tơ của mình, không cần ống nóng chung/công tơ nhiệt',
                  'T1_note': 'WC1 (T1) mất nguồn nóng cũ từ bình WC3 tầng 2 → phải lắp bình riêng cho WC1'},
}

# ---------------------------------------------------------------- electrical
boards = [
    {'id': 'TCT', 'name': 'Tủ công tơ + tủ tổng (ngoài trời IP54) trên trụ cổng giữa cổng chính và cửa ngõ', 'fl': 'SITE',
     'pos': [19.85, -5.55, 0.90],
     'content': ['công tơ EVN 3 pha (EVN niêm phong)', 'MCCB tổng 3P 100A Icu ≥ 10 kA (tối thiểu 80A – theo bảng tính)', 'chống sét lan truyền SPD 3P+N',
                 'MCB 2P 63A → TĐT-T1 (nhà chủ)', 'MCCB 3P 80A → TĐ-KT (tổng cho thuê)', 'RCBO 25A 30 mA + timer + công tơ con → ổ sạc xe ngoài trời',
                 'cọc tiếp địa R ≤ 4 Ω (TT)'],
     'note': 'EVN đọc số từ ngoài cổng; không ai phải vào nhà chủ'},
    {'id': 'TĐT-T1', 'name': 'Tủ điện tổng T1 hiện hữu (nhà chủ) – giữ', 'fl': 'T1', 'pos': [7.176, -5.256, 1.50],
     'content': ['giữ', 'thêm mạch bình nóng lạnh WC1', '2 đèn sự cố T1 + nguồn thiết bị truyền tin báo cháy (nếu PC07 yêu cầu)', 'mạch bơm cấp lên bồn'],
     'note': 'nhận cáp mới từ TCT; bỏ tủ “TĐ tầng 2” 2023 (1,925; −4,825; +5,10)'},
    {'id': 'TĐ-KT', 'name': 'Tủ tổng tầng cho thuê + 7 công tơ con (phòng kỹ thuật T3, tường tây)', 'fl': 'T3',
     'pos': [6.82, -5.75, 8.70],
     'content': ['MCCB 3P 80A vào', '7 công tơ điện tử 1 pha có kiểm định (A, B, VP, D, E, G, CHUNG), đọc từ xa RS485/Wi-Fi (tùy chọn)',
                 '6 × MCB 2P 40A ra tủ căn', 'MCB 2P 32A → TĐ-C', 'thanh N, PE'],
     'note': 'không đặt dưới máy lạnh server; cáp vào qua tường T3-W16 trên cửa (+9,6)'},
    {'id': 'TĐ-C', 'name': 'Tủ dùng chung (cạnh TĐ-KT)', 'fl': 'T3', 'pos': [6.82, -6.45, 8.70],
     'content': ['đèn hành lang/sảnh T2 (cảm biến + hẹn giờ)', 'đèn hành lang/sảnh/ban công T3', 'đèn thang + chân thang',
                 'SC-T2, SC-T3, SC-THANG: đèn sự cố + EXIT, mạch riêng không qua công tắc, MCB 1P 10A',
                 'server: 2 × 16A (qua UPS)', 'máy lạnh server 16A', 'bơm tăng áp T3 RCBO 16A 30 mA', 'ổ cắm mái bảo trì RCBO 16A 30 mA',
                 'dự phòng: inverter pin mặt trời (chưa chốt), tủ báo cháy trung tâm (PA3)']},
    {'id': 'DB-A', 'name': 'Tủ điện căn A', 'fl': 'T2', 'pos': [7.92, -2.00, 5.10], 'note': 'trong căn, cạnh cửa D-T2-01 (tường x 7,97)'},
    {'id': 'DB-B', 'name': 'Tủ điện căn B', 'fl': 'T2', 'pos': [7.97, -5.65, 5.10], 'note': 'trong căn, tường x 8,03 cạnh cửa D-T2-05'},
    {'id': 'DB-VP', 'name': 'Tủ điện văn phòng', 'fl': 'T2', 'pos': [10.70, -5.22, 5.10], 'note': 'cạnh cửa D-VP-HL'},
    {'id': 'DB-D', 'name': 'Tủ điện căn D', 'fl': 'T3', 'pos': [6.70, -3.60, 8.70], 'note': 'tường T3-W12 phía căn D, trái cửa cu_3'},
    {'id': 'DB-E', 'name': 'Tủ điện căn E', 'fl': 'T3', 'pos': [5.35, -5.12, 8.70], 'note': 'tường T3-W10 phía căn E, trái cửa cu_2'},
    {'id': 'DB-G', 'name': 'Tủ điện căn G', 'fl': 'T3', 'pos': [10.80, -5.12, 8.70], 'note': 'tường T3-W04, trái cửa cu_0'},
]
flat_db_spec = ('Tủ căn 8–12 module, cao +1,50, không đặt trong WC/dưới quầy bếp có máy giặt: MCB 2P 40A tổng; RCBO 30 mA cho ổ cắm + toàn bộ WC; '
                'mạch riêng: đèn 10A (1,5 mm²), ổ cắm 20A (2,5), bình NL 20A (4), bếp từ 32A (6), mỗi máy lạnh 16A (2,5), máy giặt 16A (2,5)')
ac_sym = lambda pts, z: flat(pts, z)
el_routes = [
    {'id': 'E-SUB', 'sys': 'dien', 'desc': 'Cáp tổng cho thuê 3P Cu/XLPE 4×25 + E16: TCT → ngầm sân (HDPE Ø65, sâu 0,7) → trục ngoài R-NGOAI → máng cáp trần hành lang T3 → TĐ-KT',
     'pts': flat([[19.85, -5.55], [19.60, -5.00], [15.95, -4.20]], -0.90) + flat([[15.95, -4.20]], 10.40) +
            flat([[15.00, -4.40], [8.90, -4.40], [7.30, -4.95], [6.85, -5.40], [6.82, -5.75]], 10.40)},
    {'id': 'E-T1', 'sys': 'dien', 'desc': 'Cáp nhà chủ Cu 2×16 + E16: TCT → ngầm sân → hiên → TĐT-T1 (hoặc dùng tuyến cáp hiện hữu nếu dò được)',
     'pts': flat([[19.85, -5.55], [12.60, -4.60], [11.10, -4.60]], -0.90) + [[11.10, -4.60, 0.30], [7.176, -5.256, 1.50]]},
    {'id': 'E-T3', 'sys': 'dien', 'desc': 'TĐ-KT → DB-D / DB-E (qua trần sảnh T3) và DB-G (máng hành lang)',
     'pts': flat([[6.82, -5.75], [6.95, -5.20], [6.90, -4.40], [6.70, -3.70]], 9.60)},
    {'id': 'E-T3b', 'sys': 'dien', 'desc': 'nhánh DB-E', 'pts': flat([[6.40, -4.40], [5.40, -4.90], [5.35, -5.12]], 9.60)},
    {'id': 'E-T3c', 'sys': 'dien', 'desc': 'nhánh DB-G theo máng hành lang', 'pts': flat([[8.90, -4.40], [10.80, -4.40], [10.80, -5.12]], 10.30)},
    {'id': 'E-T2', 'sys': 'dien', 'desc': 'TĐ-KT → ống chờ K-DIEN (7,06; −5,36) → trần T2: DB-B (0,9 m), DB-VP (trần VP), DB-A (trần sảnh T2 dưới dầm DM1/B)',
     'pts': flat([[7.06, -5.36], [7.95, -5.40], [7.97, -5.65]], 6.75)},
    {'id': 'E-T2b', 'sys': 'dien', 'desc': 'nhánh DB-VP', 'pts': flat([[7.95, -5.40], [10.70, -5.40], [10.70, -5.22]], 6.75)},
    {'id': 'E-T2c', 'sys': 'dien', 'desc': 'nhánh DB-A qua trần sảnh T2', 'pts': flat([[7.06, -5.36], [7.85, -4.90], [7.85, -2.60], [7.92, -2.00]], 6.75)},
    {'id': 'E-SAC', 'sys': 'dien', 'desc': 'TCT → 2–3 ổ sạc ngoài trời IP55 tại khu xe ĐC-20 (vị trí chờ chốt, ≥ 2 m từ chân thang)',
     'pts': flat([[19.85, -5.55], [15.60, -5.60]], -0.90)},
    {'id': 'E-BTA', 'sys': 'dien', 'desc': 'TĐ-C → máng hành lang → P-AC3 → mặt mái → bơm tăng áp + ổ cắm mái',
     'pts': flat([[6.82, -6.45], [6.95, -5.20], [6.20, -4.45]], 10.0) + flat([[6.20, -4.45], [2.20, -6.30], [1.55, -6.45]], 11.10)},
]
pccc_el = {
    'source': 'pccc/ho_so 03_thuyet_minh_PCCC (mục 10, 12, ĐC-12, ĐC-19, ĐC-20) + 04_du_toan (4.1–4.3, 9.1–9.2) + 06_ban_ve (vị trí)',
    'emergency_lights': {'count_total_dossier': 18, 'exit_total_dossier': 8,
                         'circuits': [
                             {'id': 'SC-T2', 'board': 'TĐ-C', 'EL': [[9.80, -4.55], [13.40, -4.55], [15.45, -6.60], [7.35, -4.90]],
                              'EXIT': [[8.75, -4.25], [15.45, -4.60], [15.50, -7.45]], 'z_floor': 3.60},
                             {'id': 'SC-T3', 'board': 'TĐ-C', 'EL': [[9.90, -4.50], [13.50, -4.50], [15.45, -6.60], [7.00, -4.20]],
                              'EXIT': [[8.75, -4.30], [15.45, -4.60], [15.50, -7.45]], 'z_floor': 7.20},
                             {'id': 'SC-THANG', 'board': 'TĐ-C', 'EL': [[16.35, -7.45], [18.00, -7.45], [18.90, -7.25], [17.40, -9.60], [19.55, -6.00]],
                              'EXIT': [[19.45, -6.95], [18.00, -7.30]], 'note': 'thang hở ngoài trời: đèn chống nước IP65; chiếu tới T2/T3 + chân thang + cửa ngõ'},
                             {'id': 'SC-T1', 'board': 'TĐT-T1', 'EL': 2, 'note': 'hành lang + cửa chính nhà chủ'},
                         ],
                         'spec': 'pin ≥ 120 phút (TCVN 13456:2022), mạch nguồn riêng nạp liên tục, cáp 2×1,5 + E trong ống, MCB 1P 10A riêng'},
    'fire_detection': 'đầu báo khói/nhiệt không dây liên động dùng pin (21 khói + 6 nhiệt + 3 tổ hợp chuông-đèn-nút) → không đi dây; '
                      'chừa ống chờ Ø20 mỗi tầng trong K-DIEN/R-NGOAI + chỗ trong TĐ-C cho tủ báo cháy trung tâm nếu PC07 áp PA3',
    'transmitter': 'thiết bị truyền tin báo cháy (FCOM) nếu bắt buộc: đặt T1 cạnh TĐT-T1, ổ cắm riêng + UPS',
    'rules': ['tách dây khu cho thuê/VP khỏi nhà chủ, thiết bị đóng cắt riêng từng căn, từng tầng, từng thiết bị công suất lớn (TCVN 13967 7.3.5)',
              'RCBO/RCD ≤ 30 mA cho ổ cắm và toàn bộ mạch khu tắm (QCVN 12:2014 2.4.2, 2.10.2.4)',
              'không đặt tủ trong WC, phòng tắm, khu giặt, dưới quầy bếp có máy giặt (QCVN 12 2.1.12; ĐC-19)',
              'chèn kín chống cháy mọi lỗ cáp/ống xuyên sàn, tường (QCVN 12 2.1.9.2)',
              'phòng server: bình CO2, không ống nước đi qua/trên trần',
              'ổ sạc xe máy điện ngoài trời mạch riêng RCD 30 mA + MCB + hẹn giờ (ĐC-20); cấm sạc trong căn/hành lang/gầm thang'],
}
electrical = {
    'supply': {'decision': 'NÂNG LÊN 3 PHA 380/220 V (đơn EVN Điện lực Ngũ Hành Sơn)',
               'why': f'tổng phụ tải yêu cầu ≈ {sum_dem} kW × hệ số đồng thời {K_DT} ≈ {P_tt} kW ({S_tt} kVA) → {I_1ph} A nếu 1 pha (không cấp được), {I_3ph} A/pha nếu 3 pha. '
                      'Hiện hữu 1 pha MCB 50 A ≈ 11 kVA.',
               'main_breaker': 'MCCB 3P 100A tại cổng (tối thiểu 80A – chọn lại theo bảng tính); nhánh T1 2P 63A; nhánh cho thuê 3P 80A; mỗi căn 2P 40A',
               'earthing': 'TT: cọc tiếp địa tại cổng R ≤ 4 Ω, dây PE tới mọi tủ; nối đẳng thế WC; chống sét đánh thẳng cho bồn/dàn nóng/pin trên mái theo TCVN 9385:2012 (tiếp địa riêng ≤ 10 Ω, liên kết)'},
    'metering': {'decision': '1 công tơ EVN 3 pha tại cổng (TCT) + 7 công tơ con có kiểm định (A, B, VP, D, E, G, CHUNG) trong TĐ-KT ở phòng kỹ thuật T3; '
                             'nhà chủ = tổng EVN − các công tơ con.',
                 'why': 'nhà riêng lẻ 1 chủ: EVN thường chỉ ký 1 hợp đồng/1 công tơ; công tơ con của chủ nhà + giá điện cho người thuê theo hướng dẫn của Bộ Công Thương. '
                        'Đặt công tơ con trong phòng kỹ thuật: 1 cáp 3 pha đi lên thay vì 7 cáp 1 pha dài 35–40 m, người thuê không vào T1.',
                 'option_B': 'nếu EVN Đà Nẵng đồng ý lắp công tơ EVN riêng từng căn: cụm hộp công tơ composite 7–8 công tơ tại TCT ở cổng + 7 cáp 1 pha 2×10 riêng lên từng căn (đắt hơn ≈ 15–20 triệu cáp)'},
    'boards': boards, 'flat_board_spec': flat_db_spec,
    'loads': loads,
    'totals': {'sum_demand_kW': sum_dem, 'k_dt_between_groups': K_DT, 'P_tt_kW': P_tt, 'S_tt_kVA': S_tt,
               'I_3ph_A': I_3ph, 'I_if_1ph_A': I_1ph, 'phase_demand_kW': phase,
               'tenant_submain_demand_kW': sub_dem, 'tenant_submain_phase_kW': sub_phase, 'tenant_submain_Imax_A': sub_I_max,
               'note': 'ước sơ bộ; KS điện lập bảng tính theo TCVN 9206:2012 / QCVN 12:2014 rồi chốt CB, cáp, pha'},
    'risers_routes': el_routes,
    'pccc': pccc_el,
    'weak_current': 'internet vào phòng server theo R-NGOAI; mỗi căn 1 ổ mạng + wifi; camera hành lang/thang từ TĐ-C – chung ống chờ K-DIEN',
    'pv_reserve': 'pin mặt trời mái G (chưa chốt): chừa chỗ inverter + cầu dao DC trong phòng kỹ thuật (tường tây không còn chỗ – đặt tường nam), đấu vào TĐ-C/TCT – thiết kế riêng',
}

# ---------------------------------------------------------------- air-con
indoor = [
    {'id': 'A-ML-khach', 'flat': 'A', 'room': 'T2-01', 'type': 'treo tường', 'btu': 9000, 'pos': [4.06, -1.35, 5.95], 'existing_in_scene': True},
    {'id': 'A-ML-ngu', 'flat': 'A', 'room': 'T2-03', 'type': 'treo tường', 'btu': 9000, 'pos': [3.76, -2.05, 5.95], 'existing_in_scene': True},
    {'id': 'B-ML-khach', 'flat': 'B', 'room': 'T2-05', 'type': 'treo tường', 'btu': 9000, 'pos': [4.07, -6.05, 5.95], 'existing_in_scene': True},
    {'id': 'B-ML-ngu', 'flat': 'B', 'room': 'T2-07', 'type': 'treo tường', 'btu': 9000, 'pos': [1.75, -7.80, 5.95], 'existing_in_scene': True},
    {'id': 'VP-ML-1', 'flat': 'VP', 'room': 'T2-09', 'type': 'cassette âm trần (có bơm nước ngưng)', 'btu': 18000, 'pos': [9.90, -7.50, 6.58], 'existing_in_scene': True},
    {'id': 'VP-ML-2', 'flat': 'VP', 'room': 'T2-10', 'type': 'cassette âm trần (có bơm nước ngưng)', 'btu': 12000, 'pos': [13.50, -7.50, 6.58], 'existing_in_scene': True,
     'note': 'phòng họp 14,5 m² → 12 000 đủ (mô hình đang 18 000)'},
    {'id': 'D-ML-ngu', 'flat': 'D', 'room': 'T3-03', 'type': 'treo tường', 'btu': 9000, 'pos': [3.76, -1.80, 9.75], 'existing_in_scene': False},
    {'id': 'D-ML-khach', 'flat': 'D', 'room': 'T3-01', 'type': 'treo tường', 'btu': 12000, 'pos': [4.06, -1.40, 9.75], 'existing_in_scene': False},
    {'id': 'E-ML-ngu', 'flat': 'E', 'room': 'T3-07', 'type': 'treo tường', 'btu': 9000, 'pos': [3.41, -8.60, 9.75], 'existing_in_scene': False},
    {'id': 'E-ML-khach', 'flat': 'E', 'room': 'T3-05', 'type': 'treo tường', 'btu': 12000, 'pos': [1.80, -7.15, 9.75], 'existing_in_scene': False},
    {'id': 'G-ML-khach', 'flat': 'G', 'room': 'T3-09', 'type': 'treo tường', 'btu': 12000, 'pos': [11.88, -7.40, 9.75], 'existing_in_scene': False},
    {'id': 'G-ML-ngu', 'flat': 'G', 'room': 'T3-10', 'type': 'treo tường', 'btu': 12000, 'pos': [12.18, -7.90, 9.75], 'existing_in_scene': False},
    {'id': 'SV-ML', 'flat': 'CHUNG', 'room': 'T3-15', 'type': 'treo tường chạy 24/7', 'btu': 9000, 'pos': [8.40, -5.15, 9.75], 'existing_in_scene': False,
     'note': 'tường T3-W19 phía hành lang, không đặt trên tủ điện/tủ rack'},
]
outdoor = [
    {'id': 'CN-A', 'flat': 'A', 'pos': [2.90, -4.80, 11.63], 'kind': 'multi 1 nóng – 2 lạnh ≈ 18 000 BTU'},
    {'id': 'CN-D', 'flat': 'D', 'pos': [3.90, -4.80, 11.63], 'kind': 'multi 1–2 ≈ 21 000 BTU'},
    {'id': 'CN-VP', 'flat': 'VP', 'pos': [4.90, -4.80, 11.63], 'kind': 'multi 1–2 (cassette) ≈ 30 000 BTU – nếu không vừa ô 800 thì 2 dàn đơn, thêm ô giá'},
    {'id': 'CN-B', 'flat': 'B', 'pos': [2.90, -5.40, 11.63], 'kind': 'multi 1–2 ≈ 18 000 BTU'},
    {'id': 'CN-E', 'flat': 'E', 'pos': [3.90, -5.40, 11.63], 'kind': 'multi 1–2 ≈ 21 000 BTU'},
    {'id': 'CN-G', 'flat': 'G', 'pos': [4.90, -5.40, 11.63], 'kind': 'multi 1–2 ≈ 24 000 BTU'},
    {'id': 'CN-SV', 'flat': 'CHUNG', 'pos': [5.90, -4.80, 11.63], 'kind': 'dàn đơn 9 000 BTU – NỐI DÀI giá GD-CN 1 ô (x 5,50–6,30), đề xuất'},
]
ac_routes = [
    {'id': 'G-A', 'flat': 'A', 'desc': 'dàn lạnh A (tường x 3,9) → trần A → dải trần bếp A → trần WC A → K2 → S-AD (WC D) → P2 → mặt mái → CN-A',
     'pts': flat([[3.90, -1.70], [3.90, -3.85], [2.85, -4.60], [0.30, -4.12]], 6.70) + flat([[0.25, -4.78]], 10.9) + flat([[0.25, -4.78], [2.90, -4.80]], 11.2)},
    {'id': 'G-B', 'flat': 'B', 'desc': 'dàn lạnh B → trần bếp B / WC B → K1 → hộp PN E → P1 → mặt mái → CN-B (kiến trúc đã ghi)',
     'pts': flat([[4.07, -6.05], [3.90, -7.95], [1.90, -9.20], [0.40, -9.70]], 6.70) + flat([[0.32, -9.72]], 10.9) + flat([[0.32, -9.72], [2.90, -5.40]], 11.2)},
    {'id': 'G-VP', 'flat': 'VP', 'desc': 'cassette → trần VP → trần hành lang T2 → ống lồng xuyên sàn hành lang T3 (8,40; −4,60) → máng hành lang T3 → sảnh → P-AC3 → CN-VP. '
                                       '(KHÔNG đi qua căn B/HG-BE như ghi chú cũ – ngắn hơn ≈ 8 m)',
     'pts': flat([[13.50, -7.50], [13.50, -5.30], [8.40, -4.60]], 6.75) + flat([[8.40, -4.60], [6.20, -4.45]], 10.3) + flat([[6.20, -4.45], [4.90, -4.80]], 11.2)},
    {'id': 'G-D', 'flat': 'D', 'desc': 'dưới mặt dưới mái (máng ốp) → P-AC1 → CN-D', 'pts': flat([[3.90, -1.60], [3.90, -3.60], [3.25, -4.62]], 10.6) + flat([[3.25, -4.62], [3.90, -4.80]], 11.2)},
    {'id': 'G-E', 'flat': 'E', 'desc': 'dưới mái → P-AC2 → CN-E', 'pts': flat([[3.41, -8.60], [3.30, -7.20], [1.80, -7.15], [3.25, -5.38]], 10.6) + flat([[3.25, -5.38], [3.90, -5.40]], 11.2)},
    {'id': 'G-G', 'flat': 'G', 'desc': 'xuyên T3-W04 → máng hành lang T3 → sảnh → P-AC3 → CN-G', 'pts': flat([[12.03, -7.60], [12.03, -5.00], [12.0, -4.40], [6.20, -4.45]], 10.3) + flat([[6.20, -4.45], [4.90, -5.40]], 11.2)},
    {'id': 'G-SV', 'flat': 'CHUNG', 'desc': 'xuyên T3-W19 → hành lang → P-AC3 → CN-SV', 'pts': flat([[8.40, -5.15], [8.40, -4.50], [6.20, -4.45]], 10.3) + flat([[6.20, -4.45], [5.90, -4.80]], 11.2)},
]
condensate = {
    'rule': 'mỗi dàn lạnh xả tự chảy Ø21–27 uPVC bọc cách nhiệt, dốc ≥ 1 %, về phễu/xi phông có nút chặn mùi trong CHÍNH căn đó; không xả ra mặt tường, ranh hàng xóm; không đi qua phòng server',
    'items': [
        {'unit': 'A-ML-*', 'to': 'xi phông chậu bếp A / phễu WC A (trong dải trần)'},
        {'unit': 'B-ML-khach', 'to': 'xi phông chậu bếp/máy giặt B'}, {'unit': 'B-ML-ngu', 'to': 'phễu WC B'},
        {'unit': 'VP-ML-1/2 (bơm sẵn)', 'to': 'phễu WC VP qua trần'},
        {'unit': 'D-ML-*', 'to': 'xi phông chậu bếp D (đi âm tường T3-W21 xuống)'},
        {'unit': 'E-ML-*', 'to': 'xi phông bếp E / phễu WC E'}, {'unit': 'G-ML-*', 'to': 'xi phông chậu bếp G'},
        {'unit': 'SV-ML', 'to': 'ra hành lang → ống đứng thoát mưa DP-TRUOC-2 (16,33; −4,05) – không đi trong phòng server'},
        {'unit': 'ống TM-D60 cũ 2/C (6,99; −0,15)', 'to': 'có thể dùng làm ống đứng nước ngưng cho A/D phía trục C nếu dò được chân ống'},
    ],
}
aircon = {'indoor': indoor, 'outdoor': outdoor, 'routes': ac_routes, 'condensate': condensate,
          'decision': '1 dàn nóng multi (2 dàn lạnh) cho mỗi căn trên giá GD-CN như chủ nhà chốt 09/11 (6 ô); thêm 6 dàn lạnh T3 (PN + khách D, E, G); '
                      'thêm 1 dàn riêng cho phòng server (CN-SV, nối dài giá 1 ô). Ống gas T3 đi dưới mái trong máng ốp, T2 đi trong K1/K2 hoặc hành lang.',
          'roof_penetrations_note': 'xuyên mái gom ở 3 chụp chống thấm P-AC1/2/3 sát giá + P1/P2 (chung trục)'}

# ---------------------------------------------------------------- rain
QR = 0.05   # l/s.m2 (q5 ≈ 500 l/s.ha – giả định)
rain = {
    'intensity_assumed': 'q ≈ 500 l/s·ha (0,05 l/s·m²) – giả định cho Đà Nẵng, KS lấy số liệu theo TCVN 4474 / khí tượng',
    'roofs': [
        {'id': 'R-REAR', 'area_m2': 70.7, 'Q_ls': r3(70.7 * QR), 'to': 'MANG-SAU x −0,40…−0,20 (dốc 0,5 % về 2 đầu)',
         'downpipes': [{'id': 'DP-SAU-1', 'pos': [-0.30, -0.40], 'dia': 90}, {'id': 'DP-SAU-2', 'pos': [-0.30, -9.60], 'dia': 90}],
         'discharge': 'chân ống → máng/ống ngắn ra mương thoát nước phía sau (x −2,1…−0,8; y −8,4…−1,0) như các cửa xả D140 hiện hữu'},
        {'id': 'R-FRONT (phần x 9,2→16,2)', 'area_m2': round(67.29 - 9.48, 1), 'Q_ls': r3((67.29 - 9.48) * QR), 'to': 'MANG-TRUOC x 16,20–16,45',
         'downpipes': [{'id': 'DP-TRUOC-1', 'pos': [16.325, -9.805], 'dia': 90}, {'id': 'DP-TRUOC-2', 'pos': [16.325, -4.05], 'dia': 90}],
         'discharge': 'hố thu 300×300 ở chân ống → ống ngầm Ø110 dọc ranh A → cống khu đô thị phía đường (xin đấu nối) hoặc giếng thấm'},
        {'id': 'R-FRONT (phần D x 6,8→9,2, y 0…−3,9)', 'area_m2': 9.48, 'Q_ls': r3(9.48 * QR), 'to': 'MANG-D x 9,20–9,42',
         'downpipes': [{'id': 'DP-D', 'pos': [9.31, -0.30], 'dia': 90}],
         'discharge': 'v5 dừng ở +3,60 trên mái kính PK → nối tiếp: đi dọc ranh C trên mái kính (y −0,25) ra x 11,30 rồi xuống sân vườn (không đi trong phòng khách T1)'},
    ],
    'capacity': 'Ø90 ≈ 3–4 l/s/ống với phễu thu → 2 ống/mái đủ, dư khi tắc 1 ống',
    'old_TM': [
        {'id': 'TM 1*/A (0,372; −9,858)', 'fate': 'trong K1, mái cũ thành sàn T3 → hết nhận mưa: bịt hoặc dùng làm ống nước ngưng'},
        {'id': 'TM 2/A (6,993; −9,862)', 'fate': 'trong K3 → tháo, dùng lại lỗ sàn/sê nô cho ống rơi G'},
        {'id': 'TM 2/C (6,993; −0,152)', 'fate': 'góc khách A/khách D → ống nước ngưng (tùy chọn)'},
        {'id': 'TM 4/A (15,161; −9,904)', 'fate': 'GIỮ: phễu thu lối đi T2 trước VP + ống Ø60 từ phễu ban công T3 (T3-12) đổ vào'},
        {'id': 'TM 4/B (14,927; −5,314)', 'fate': 'nay nằm trong phòng họp VP → bịt phễu sàn'},
    ],
    'open_areas': 'hành lang T3 + ban công T3 (sàn ALC) dốc 1 % về phễu ở ban công (x ≈ 15,7; y ≈ −9,7) → TM 4/A; hành lang T2 dốc về phễu cũ 4/A',
}

# ---------------------------------------------------------------- roof penetrations
penetrations = [
    {'id': 'P1', 'xy': [0.32, -9.72], 'over': 'hộp K1 (góc PN E)', 'carries': ['TH Ø90', 'CB Ø32', 'C-T1 Ø32', 'C-B Ø25', 'gas B'],
     'clear': 'giữa đan DAN-10 (y −9,40) và DAN-11 (y −10,0)'},
    {'id': 'P2', 'xy': [0.25, -4.78], 'over': 'hộp S-AD (WC D)', 'carries': ['thông hơi K2 Ø60', 'C-A Ø25', 'C-D Ø25', 'gas A'],
     'clear': 'giữa DAN-05 (y −3,90) và DAN-06 (y −5,00), cách DN-1*b'},
    {'id': 'P3', 'xy': [6.25, -9.65], 'over': 'trần WC E', 'carries': ['thông hơi K3 Ø60 (lệch từ WC G qua T3-W14)', 'C-E Ø25', 'C-G Ø25', 'C-VP Ø25'],
     'clear': 'giữa DAN-10/21 (y −9,40) và DAN-11/22 (y −10,0); cách nóc DN-2b (x 6,80) 0,55'},
    {'id': 'P-AC1', 'xy': [3.25, -4.62], 'over': 'bếp D', 'carries': ['gas D'], 'clear': 'cạnh giá GD-CN, tránh XG1 (x 3,50)'},
    {'id': 'P-AC2', 'xy': [3.25, -5.38], 'over': 'khách E', 'carries': ['gas E'], 'clear': 'cạnh giá GD-CN'},
    {'id': 'P-AC3', 'xy': [6.20, -4.45], 'over': 'sảnh T3 (khu chung)', 'carries': ['gas G, VP, server', 'cáp bơm tăng áp + ổ cắm mái'],
     'clear': 'giữa DAN-05/06, cách nóc 0,60'},
]

# ---------------------------------------------------------------- questions / assumptions
open_questions = [
    {'id': 'Q1', 'to': 'chủ nhà', 'q': 'T3 cũng về trục WC1: ống rơi của D qua hộp HG-AD trong WC A, của E + G qua hộp 2/A trong WC văn phòng, rồi đi ngang trần T1 về K1. Đồng ý? '
                                     '(Phương án khác: ống đứng riêng từ 2/A xuống đất ở góc phòng ăn T1 – chủ nhà chưa nói gì về T3.)'},
    {'id': 'Q2', 'to': 'chủ nhà', 'q': 'Trần thả +2,80 ở WC1, bếp T1, dải hành lang sảnh trong, giặt–sấy, sân sau và dải 0,7 m sát tường trục 2 trong phòng ăn T1 (ống WC VP). '
                                     'Hoặc nâng sàn WC VP 0,15 m để phòng ăn chỉ còn hộp góc 2/A.'},
    {'id': 'Q3', 'to': 'chủ nhà', 'q': 'Hộp K1 lớn hơn: 0,60 × 0,30 ở góc khu sen WC1, 0,45 × 0,30 ở WC B, 0,43 × 0,28 ở góc PN E.'},
    {'id': 'Q4', 'to': 'chủ nhà + thợ', 'q': 'Đập nền WC1 + dải bếp/hành lang T1 để thay ống ngầm (xí Ø110 ≈ 1,9 m, xám Ø90 ≈ 4,6 m) và mở hầm tự hoại kiểm tra kích thước thật.'},
    {'id': 'Q5', 'to': 'EVN', 'q': 'Cấp 3 pha; có lắp công tơ EVN riêng từng căn không (nếu có → phương án B cụm công tơ ở cổng)?'},
    {'id': 'Q6', 'to': 'chủ nhà', 'q': 'Công tơ con đặt trong phòng kỹ thuật T3 (đề xuất) hay gom ở cổng? Đồng hồ nước con đặt trên mái cạnh bồn (cần thang leo mái cố định).'},
    {'id': 'Q7', 'to': 'chủ nhà', 'q': 'Bơm tăng áp T3 trên giá bồn (trên PN E) – chấp nhận tiếng ồn nhỏ hay muốn bơm loại biến tần êm?'},
    {'id': 'Q8', 'to': 'chủ nhà', 'q': 'Điều hòa multi 1 nóng – 2 lạnh mỗi căn (6 dàn nóng như đã chốt) + thêm 6 dàn lạnh T3 + 1 dàn nóng server (nối dài giá). Công suất ghi trong bảng đúng ý?'},
    {'id': 'Q9', 'to': 'chủ nhà + phường', 'q': 'Ống xả mưa mái sau DP-SAU-1/2 ốp mặt ngoài tường hậu (lấn ranh x 0 như diềm/máng mái) xả ra mương sau; điểm xả mưa sân trước vào cống khu đô thị.'},
    {'id': 'Q10', 'to': 'KS kết cấu', 'q': 'Duyệt danh sách lỗ khoan sàn T2/T3 cũ (Ø60–Ø140), lỗ tấm ALC (bếp B, bếp G), 6 lỗ xuyên mái ALC; đo đáy sê nô (WC G).'},
    {'id': 'Q11', 'to': 'chủ nhà', 'q': 'WC1 (T1) mất nước nóng từ bình WC3 cũ → lắp bình riêng cho WC1.'},
    {'id': 'Q12', 'to': 'chủ nhà', 'q': 'Pin mặt trời (chưa chốt) – vị trí inverter (phòng kỹ thuật, tường nam) và đấu nối.'},
]
assumptions = [
    'Mỗi căn 2 người (tối đa 3); VP ≤ 11 người ban ngày (tương đương 0,4 người/ngày cho bể tự hoại); T1 5 người.',
    'Tiêu chuẩn nước 150 l/người.ngđ (ở), 15 l/người.ca (VP) – TCVN 4513:1988.',
    'Kích thước hầm tự hoại, bể ngầm, ống ngầm lấy theo hồ sơ thi công 2023 (mep/thoat.json, cap.json) – phải dò, mở nắp đo thực tế.',
    'Đáy sê nô cũ ≈ +6,95 (giả định trong mô hình).',
    'Phụ tải căn: đèn 0,25, ổ cắm 1,2, 2 máy lạnh 1,8–2,4, bình NL 2,5, bếp từ 3–3,5, máy giặt 0,5 kW; hệ số như bảng; đồng thời giữa các nhóm 0,7.',
    'Mưa q ≈ 500 l/s·ha.',
    'Không có tòa nhà nào khác dùng chung hầm/ống; đường ống thủy cục/EVN phía đường như hiện hữu.',
]

concept = {
    'meta': {
        'title': 'Khái niệm điện – nước – điều hòa cho mặt bằng MỚI T2 + T3 (đề xuất của trưởng nhóm MEP)',
        'date': '2026-11-24', 'status': 'ĐỀ XUẤT – để chủ nhà bàn với KS M&E; chưa phải bản vẽ thi công',
        'generator': '3d/work/web3d/mep/tools/dx_concept_build.py',
        'coords': 'như site/scene.json: x 0 = trục 1* (sau) → 20 trục 5 (đường); y 0 = trục C → −10 trục A; z tuyệt đối (T1 ±0, T2 +3,60, T3 +7,20)',
        'scene': 'site/scene.json (generated 2026-11-17 02:13)',
        'existing_2023': ['mep/dien.json', 'mep/cap.json', 'mep/thoat.json', 'mep/dh.json'],
        'standards': ['TCVN 4513:1988 cấp nước bên trong', 'TCVN 4474:1987 thoát nước bên trong', 'TCVN 7957:2008 thoát nước – bể tự hoại',
                      'TCVN 10334:2014 bể tự hoại đúc sẵn (khi bổ sung bể)', 'TCVN 9206:2012 đặt thiết bị điện', 'TCVN 9207:2012 đặt đường dẫn điện',
                      'QCVN 12:2014/BXD hệ thống điện nhà ở', 'QCVN 06:2022/BXD an toàn cháy', 'TCVN 13456:2022 chiếu sáng sự cố',
                      'TCVN 9385:2012 chống sét', 'quy định EVN về cấp điện/công tơ'],
        'owner_decisions': ['24/11/2026 10:59 – toàn bộ thoát nước T2 xuống trục chỗ WC1 (góc 1*/A)',
                            '09/11 – 6 dàn nóng trên giá mái GD-CN', '08/09 – không đặt bồn nước trên phòng server'],
        'legend_sys': {'xi': 'nước đen (xí) → hầm tự hoại', 'xam': 'nước xám → hố ga', 'th': 'thông hơi', 'cap': 'cấp lạnh',
                       'cb': 'bơm lên bồn', 'dien': 'điện', 'gas': 'ống gas điều hòa', 'ngung': 'nước ngưng', 'mua': 'nước mưa'},
    },
    'occupancy': occupancy,
    'key_heights': key_heights,
    'shafts': shafts,
    'drainage': drainage,
    'water_supply': water,
    'electrical': electrical,
    'aircon': aircon,
    'rain': rain,
    'roof_penetrations': penetrations,
    'open_questions': open_questions,
    'assumptions': assumptions,
}

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(concept, f, ensure_ascii=False, indent=1)
print('wrote', OUT)
print('water day m3', water['demand']['Q_day_m3'], 'tank ratio', water['roof_tank']['ratio_of_day'],
      'storage days', water['underground_tank']['total_storage_days'])
print('pump H', water['pump']['H_required_m'], 'static', water['pump']['H_static_m'], 'fric', water['pump']['H_friction_m'])
print('heads', heads)
print('septic wet', sep['wet_volume_m3_est'], 'PE', PE, sep['blackwater_only'], sep['if_greywater_added'])
print('loads', [(l['id'], l['P_installed_kW'], l['P_demand_kW'], l['I_A_1ph']) for l in loads])
print('totals', electrical['totals'])
print('collectors', [(c['id'], c.get('L'), c.get('drop'), c['pts'][0][2], c['pts'][-1][2]) for c in drainage['collectors']])
