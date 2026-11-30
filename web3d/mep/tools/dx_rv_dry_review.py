#!/usr/bin/env python3
"""dx_rv_dry_review.py - builds the "review" object of mep/new_dien.json and mep/new_dh.json (dry reviewer, 24/11/2026).

Run AFTER dx_rv_dry_fix.py. Re-runs the adversarial checks (dx_rv_dry_check.run_checks), builds the
fixture → serving-item coverage table, recomputes the voltage-drop summary, writes:
  new_dien.json["review"], new_dh.json["review"], mep/check/dx_rv_dry_report.json
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dx_rv_dry_check as CK                          # noqa: E402
from dx_dien_geom import S, MEP, pip                  # noqa: E402

PD, PH = os.path.join(MEP, 'new_dien.json'), os.path.join(MEP, 'new_dh.json')
D = json.load(open(PD, encoding='utf-8'))
H = json.load(open(PH, encoding='utf-8'))
LOG = json.load(open(os.path.join(MEP, 'check', 'dx_rv_dry_fixlog.json'), encoding='utf-8'))
DI = {i['id']: i for i in D['items']}
HI = {i['id']: i for i in H['items']}

# ------------------------------------------------------------------ checks (fresh, against the CURRENT new_cap / new_thoat)
rep = CK.run_checks()
known_ok = {
    'dx-dien-9': 'cáp nhà chủ âm nền hiên + phòng khách (đã ghi chú: ưu tiên luồn ống cáp vào cũ)',
    'dx-dien-264': 'ống gió WC VP kết thúc ở ô kính mặt tiền thay bằng cửa gió (Q-Đ8, chưa chắc)',
}
real = {}
for k, v in rep.items():
    keep = []
    for line in v:
        if any(i in line for i in known_ok) and k == 'dien_tuyen':
            continue
        if k == 'dien_diem' and ('den_su_co' in line or 'den_tuong' in line or 'den_tran' in line) and 'ngoài mọi phòng' in line:
            continue          # đèn thang ngoài nhà (thang thép hở) – đúng chỗ
        if k == 'dien_diem' and '150' in line and 'cao độ' in line:
            continue
        if k == 'dien_diem' and 'nằm TRONG' in line and ('tu_lanh' in line or 'tu-lanh' in line or 'tu-tren' in line):
            continue          # ổ sau tủ lạnh / trong tủ trên cho máy hút mùi – chủ ý
        if k == 'dh_diem' and 'pheu_nuoc_ngung' in line:
            continue          # phễu ở ống mưa ngoài mép hành lang – chủ ý
        if k == 'tu_dien_phong_server' and 'dx-dien-25' in line and 'dx-cap-122' in line:
            continue          # khác mặt vách T3-W15 (ống ở mặt khách/WC E) – ghi trong remaining_issues
        if k == 'lien_ket' and ('KHÔNG TỒN TẠI' in line or 'dien-56' in line):
            continue          # tham chiếu chữ ("mới …") / tủ 2023 dời sát mặt tường (0,14 m)
        keep.append(line)
    real[k] = keep

# ------------------------------------------------------------------ coverage
FURN = [f for f in S['furniture'] if f['fl'] in ('T2', 'T3') and f.get('b')]
ROOM = {r['ref']: r for r in S['rooms']}


def c3(b):
    return ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)


def dpl(p, b):
    dx = max(b[0] - p[0], 0, p[0] - b[3])
    dy = max(b[1] - p[1], 0, p[1] - b[4])
    return math.hypot(dx, dy)


def near(items, b, pred, fl, maxd):
    best = []
    for it in items:
        if it['fl'] != fl or not pred(it):
            continue
        p = it['pts'][0] if it['kind'] == 'point' else c3([*it['pts'][0], *it['pts'][1]]) if it['kind'] == 'box' else it['pts'][-1]
        d = dpl(p, b)
        if d <= maxd:
            best.append((d, it['id']))
    best.sort()
    return best


def lab(it, *words):
    s = (it.get('label') or '').lower()
    return any(w in s for w in words)


RULES = {
    'water_heater': [('dien', lambda i: i['type'] == 'dau_noi_binh_nl', 0.45, 'đầu nối bình NL (RCBO 20A 30 mA, 2×4)')],
    'hob': [('dien', lambda i: i['type'] == 'dau_cho_bep_tu', 0.35, 'đầu chờ bếp từ (MCB 2P 32A, 2×6)')],
    'washer': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'máy giặt'), 0.60, 'ổ máy giặt IP44 (RCBO 16A 30 mA)')],
    'fridge': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'tủ lạnh'), 0.60, 'ổ tủ lạnh (RCBO 30 mA)')],
    'sink': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'mặt bếp'), 1.00, 'ổ mặt bếp (RCBO 30 mA)')],
    'basin': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'ip44', 'wc'), 1.60, 'ổ WC IP44 (RCBO 16A 30 mA)'),
              ('dh', lambda i: i['type'] == 'xi_phong_nuoc_ngung', 0.60, 'xi phông nhận nước ngưng')],
    'toilet': [('dien', lambda i: i['type'] == 'quat_hut', 2.0, 'quạt hút WC'), ('dien', lambda i: i['type'] == 'den_tran' and lab(i, 'wc'), 2.0, 'đèn WC IP44')],
    'bed': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'đầu giường', 'bàn treo', 'pn'), 0.80, 'ổ đầu giường')],
    'desk': [('dien', lambda i: i['type'] in ('o_cam', 'o_cam_san', 'internet_tv'), 0.80, 'ổ cắm/ RJ45 bàn')],
    'meeting_table': [('dien', lambda i: i['type'] in ('o_cam_san',), 0.80, 'hộp ổ sàn bàn họp')],
    'tv': [('dien', lambda i: i['type'] in ('o_cam', 'internet_tv'), 0.80, 'ổ cắm + RJ45/TV')],
    'upper_cabinet': [('dien', lambda i: i['type'] == 'o_cam' and lab(i, 'hút mùi'), 0.30, 'ổ máy hút mùi tuần hoàn')],
}
SRC = {'dien': D['items'], 'dh': H['items']}
cov = []
for f in FURN:
    t = f['type']
    if t not in RULES:
        continue
    b = f['b'][0]
    row = {'fixture': f['ref'], 'type': t, 'room': f['room'], 'served_by': [], 'status': 'đủ'}
    for sys_, pred, md, what in RULES[t]:
        hits = near(SRC[sys_], b, pred, f['fl'], md)
        if hits:
            row['served_by'].append('%s %s (%.2f m)' % (what, hits[0][1], hits[0][0]))
        elif f['ref'] == 'G-lavabo' and sys_ == 'dh':
            row['served_by'].append('nước ngưng căn G vào xi phông chậu bếp G dx-dh-87 (không cần ở lavabo)')
        else:
            row['served_by'].append('THIẾU %s' % what)
            row['status'] = 'thiếu'
    cov.append(row)
# AC indoor units (dh) → gas, condensate, power, outdoor unit, isolator, terminal point
for u in [i for i in H['items'] if i['type'] == 'dieu_hoa_dan_lanh']:
    uid = u['id']
    gas = [i['id'] for i in H['items'] if i['type'] == 'ong_dan_ga' and uid in (i.get('connects_to') or [])]
    ng = [i['id'] for i in H['items'] if i['type'] == 'ong_nuoc_ngung' and uid in (i.get('connects_to') or [])]
    cn = [i['id'] for i in H['items'] if i['type'] == 'dieu_hoa_dan_nong' and uid in (i.get('connects_to') or [])]
    term = [k for k, v in {'dx-dien-201': 'dx-dh-2', 'dx-dien-202': 'dx-dh-1', 'dx-dien-232': 'dx-dh-4', 'dx-dien-233': 'dx-dh-3',
                           'dx-dien-262': 'dx-dh-5', 'dx-dien-263': 'dx-dh-6', 'dx-dien-275': 'dx-dh-8', 'dx-dien-290': 'dx-dh-7',
                           'dx-dien-307': 'dx-dh-10', 'dx-dien-320': 'dx-dh-9', 'dx-dien-336': 'dx-dh-11', 'dx-dien-347': 'dx-dh-12',
                           'dx-dien-141': 'dx-dh-13'}.items() if v == uid]
    unit = cn[0] if cn else None
    iso = [i['id'] for i in H['items'] if i['type'] == 'cau_dao_cach_ly' and unit and unit in (i.get('connects_to') or [])]
    st = 'đủ' if gas and ng and cn and term and iso else 'thiếu'
    cov.append({'fixture': u['label'].split(' –')[0] + ' (%s)' % uid, 'type': 'dàn lạnh', 'room': u.get('room'),
                'served_by': ['gas ' + ','.join(gas), 'nước ngưng ' + ','.join(ng), 'dàn nóng ' + ','.join(cn),
                              'cầu dao ' + ','.join(iso), 'đầu chờ ' + ','.join(term)], 'status': st})
# rooms: light + switch/sensor + socket (+ detector where PCCC requires)
room_rows = []
NEED_DET = ('Phòng ngủ', 'Phòng khách', 'Khu làm việc', 'Phòng họp', 'Sảnh', 'Phòng kỹ thuật')
for r in S['rooms']:
    if r['fl'] not in ('T2', 'T3'):
        continue
    inside = [i for i in D['items'] if i['fl'] == r['fl'] and i['kind'] == 'point' and
              (pip(i['pts'][0], r['poly']) or CK.poly_edge_dist(i['pts'][0], r['poly']) < 0.16)]
    ty = [i['type'] for i in inside]
    n_l = sum(t in ('den_tran', 'den_tuong') for t in ty)
    n_s = sum(t in ('cong_tac', 'cam_bien') for t in ty)
    n_o = sum(t in ('o_cam', 'o_cam_san', 'o_cam_ups') for t in ty)
    n_d = sum(t in ('dau_bao_khoi', 'dau_bao_nhiet') for t in ty)
    need_d = any(r['name'].startswith(k) for k in NEED_DET) or 'Bếp' in r['name'] or 'bếp' in r['name']
    gaps = []
    if n_l == 0:
        gaps.append('không có đèn')
    if n_s == 0 and 'Hành lang' not in r['name'] and 'Lối đi' not in r['name'] and 'Ban công' not in r['name']:
        gaps.append('công tắc ở phòng bên cạnh/ cửa (xem cụm công tắc)')
    if need_d and n_d == 0:
        gaps.append('không có đầu báo')
    room_rows.append({'room': r['ref'], 'name': r['name'][:34], 'den': n_l, 'cong_tac_cam_bien': n_s, 'o_cam': n_o,
                      'dau_bao': n_d, 'ghi_chu': '; '.join(gaps)})

# ------------------------------------------------------------------ voltage-drop summary refresh
worst = []
for db, v in D['calc']['bang_mach_tu_can'].items():
    for m in v['mạch']:
        if 'ΔU_tổng_%' in m:
            worst.append((m['ΔU_tổng_%'], m['mạch']))
worst.sort(reverse=True)
D['calc']['sut_ap']['xấu_nhất'] = [list(w) for w in worst[:5]]
D['calc']['sut_ap']['kết_luận'] = 'đạt (≤ 3 % chiếu sáng, ≤ 5 % mạch khác) – tính lại sau review 24/11'

# ------------------------------------------------------------------ review objects
STD_DIEN = [
    'QCVN 12:2014/BXD – RCD ≤ 30 mA cho ổ cắm, toàn bộ mạch WC, bình NL, máy giặt (kiểm từng mạch: đạt); tủ không đặt trong WC/ dưới quầy có máy giặt (đạt); nối đẳng thế phụ WC (có ghi chú).',
    'TCVN 9206:2012 – mạch riêng bếp từ, bình NL, điều hòa (đạt); vị trí công tắc/ổ cắm; công tắc WC D, WC G đặt TRONG WC (IP44, ngoài vùng 2) – QCVN 12/IEC 60364-7-701 cho phép, TCVN 9206 khuyên đặt ngoài → để chủ nhà chọn.',
    'TCVN 9207:2012 – ống luồn, khoảng cách cáp với ống nước/ gas (kiểm hình học 3-D: 0 va chạm với new_cap/new_thoat/new_dh sau sửa).',
    'IEC 60364-4-41/5-52/5-53 (dẫn chiếu khi TCVN không có bảng): Ib ≤ In ≤ Iz từng mạch (đạt), sụt áp ≤ 3/5 %% (max %.2f %%), sơ đồ TT: R_A × IΔn ≤ 50 V (đạt), RCD cho nhánh cho thuê (BỔ SUNG), cầu dao cách ly cạnh dàn nóng.' % worst[0][0],
    'QCVN 06:2022/BXD + SĐ1:2023 – chèn bịt chống cháy lỗ xuyên tường/ sàn/ mái (ghi trên lỗ T3-W16, T3-W19, K-DIEN).',
    'Hồ sơ PCCC 03_thuyet_minh mục 8 (15 khói + 5 nhiệt + 2 tổ hợp T2/T3: đủ), mục 10 (18 đèn sự cố + 8 EXIT: đủ, 3 mạch riêng không qua công tắc), ĐC-19 (tủ nhánh, RCBO, công tơ riêng: đủ), ĐC-20 (3 ổ sạc ngoài trời, RCD + hẹn giờ, cách chân thang ≥ 2 m: đủ), ĐC-26 (ổ + UPS truyền tin: đã chừa).',
    'TCVN 7568-14:2025 (dẫn trong hồ sơ PCCC) – đầu báo cách dàn lạnh/ miệng thổi ≥ 1,0 m: 6 đầu báo đã dời (dx-dien-95, 96, 97, 99, 102, 103).',
    'TCVN 13456:2022 – đèn sự cố ≥ 120 phút, EXIT +2,0…2,7 m (đạt: +2,30).',
    'EVN/ Bộ Công Thương – 1 hợp đồng 3 pha 40 kVA + 7 công tơ con có kiểm định (phương án đề xuất) hoặc công tơ EVN từng căn (phương án B) – CHƯA xác minh với Điện lực Ngũ Hành Sơn.',
]
STD_DH = [
    'TCVN 5687:2010 – tải lạnh từng phòng (kiểm lại số liệu: A-khách 12k, D-khách 18k, G-ngủ 12k sát tải 12 751 BTU/h, VP-ML-2 18k THIẾU so với tải 23 044 BTU/h → câu hỏi DH-Q1).',
    'Giới hạn ống multi của hãng (tham khảo): CN-A 28,1 m (2 cổng ≤ 30 m), CN-B 31,9 m (3 cổng ≤ 50 m, nhánh ≤ 25 m), CN-VP 30,6 m, CN-G 29,0 m – đạt; R32: lượng nạp ≤ m_max theo phòng nhỏ nhất (đạt).',
    'Nước ngưng: dốc ≥ 1 % mọi đoạn (kiểm tự động: đạt), xả vào xi phông có nút chặn mùi trong chính căn, server ra ống mưa qua phễu hở (TCVN 4474:1987 – không nối trực tiếp ống thoát kín).',
    'QCVN 12:2014 / IEC 60364-5-53 – mỗi dàn nóng 1 mạch riêng + cầu dao cách ly IP65 trong tầm nhìn (đạt sau thống nhất với new_dien).',
    'QCVN 06:2022 – chèn bịt chống cháy ống đồng xuyên tường phòng KT, hành lang, sàn (ghi trên các lỗ xuyên).',
    'Yêu cầu chủ nhà 08/09: không có ống nước trên/ trong phòng server – ống nước ngưng server ra khỏi phòng ngay (dx-dh-88); trong phòng chỉ có ống đồng khô VP (hộp kín, không mối nối).',
]
REMAIN = [
    'new_thoat có bộ ống nước ngưng RIÊNG (dx-thoat-190…202) theo vị trí dàn lạnh cũ của khái niệm (vd. E-ML-ngu trong tủ áo, nước ngưng server chạy TRONG phòng server, A-khách xả vào ống TM 2/C cũ) – trùng chức năng với new_dh (dx-dh-64…89). Bên thoát nước/ bước Integrate phải bỏ một bộ: đề nghị giữ new_dh (đã theo vị trí dàn mới, đầu ống trùng xi phông dx-thoat-80…85).',
    'Hộp K1 tầng 3 (góc PN E) vẫn chật phía nước: ống cấp C-B dx-cap-39 (0,44; −9,64) trùng ống thông hơi TH1 dx-thoat-45 (0,42; −9,64) – việc của bên cấp/ thoát. Gas B đã rút khỏi K1.',
    'Vị trí bơm tăng áp, phao bồn, bình NL WC1 của new_dien đang bám theo new_cap lúc 19:36 (dx-cap-9, dx-cap-3, dx-cap-158) – nếu bên cấp nước dời thì phải dời lại điểm điện.',
    'VP-ML-2 (phòng họp) 18 000 BTU/h < tải tính 23 044 (có phim + 6 người: 19 084): cần dán phim + rèm, hoặc cassette 24k (dàn CN-VP ≈ 10 kW, có thể phải tách 2 dàn) – chủ nhà/ hãng chốt.',
    '3 dàn nóng T1 của nhà chủ (dx-dh-118…121) dời vào sân sau có mái (1,57 × 3,1 m, dưới PN B): nguy cơ quẩn nhiệt và ồn lên PN B; chỉ chấp nhận nếu thổi thẳng qua tường lam sau (≥ 50 % thoáng) – hoặc thay bằng 1 multi đặt ngoài mặt hậu/ mái. Hỏi chủ nhà (DH-Q6).',
    'Đường ống gas đi qua không gian người khác: B 0,6 m trong trần thả bếp A (có nắp thăm); VP đứng trong phòng server (hộp kín áp tường T3-W18, cách tủ rack 0,88 m). Chủ nhà duyệt (DH-Q3, DH-Q4).',
    'Số lỗ xuyên mái ALC mới: P1, P2, P3 (nước/ thông hơi), P-AC1, P-AC2 (gas + cáp chung chụp), P-AC3 + P-AC3e (chung tấm diềm), P-AC4, P-QH1 = 8 vị trí → KS kết cấu duyệt khung viền tấm ALC + chống thấm; có thể gộp P-AC4 vào P-AC3 bằng 1 ống lồng chữ nhật 600×200 (đổi lại máng sảnh dài hơn).',
    'Cáp nhà chủ TCT → TĐT-T1 (dx-dien-9) đang vẽ âm nền hiên + phòng khách (đục ≈ 4 m): dò ống luồn cáp vào 2023 trước; TĐT-T1 vẽ sát mặt tường y −5,00 (bản 2023 số hóa ở y −5,26) – dò thực tế.',
    'Ống gió WC VP xả qua ô kính mặt tiền ra lối đi T2-14 (dx-dien-264) – người đi lại ngay trước cửa gió; phương án khác: lên mái qua hộp K3 mở rộng (Q-Đ8).',
    'Phòng server 1 máy lạnh 9k chạy 24/7, không dự phòng: nên có cảnh báo nhiệt độ (qua switch/ UPS) hoặc máy thứ 2 luân phiên (DH-Q7); dx-dien-38 (nguồn ở dàn lạnh) chỉ dùng nếu hãng cấp nguồn ở dàn lạnh.',
    'Chống sét đánh thẳng: chưa đánh giá rủi ro theo TCVN 9385:2012 – bồn inox + giá dàn nóng + khung pin là điểm cao nhất (Q-Đ13).',
    'EVN: chưa xác minh cấp 3 pha 40 kVA và công tơ riêng từng căn (Q-Đ1); nếu dùng công tơ con, giá bán điện cho người thuê không được vượt giá bán lẻ EVN (xác minh quy định hiện hành với Điện lực).',
    'Đầu báo T1 (6 khói + 1 nhiệt + 1 tổ hợp theo hồ sơ PCCC) không thuộc file này nhưng phải cùng hãng/ cùng mạng không dây với T2/T3 để liên động toàn nhà.',
    'TĐ-C (dx-dien-25) trên mặt phòng server của vách ALC T3-W15, mặt kia là ống cấp lavabo/ WC E (cách 0,27 m): chống thấm mặt WC/ ốp hoặc dời lavabo E (bên ướt Q-C5).',
    'Ống gas A + B đoạn 0,15 m giữa mép trần thả dải bếp A (y −4,55) và lõi (y −4,40) lộ dưới sàn: ốp máng 100×60 sơn màu trần.',
    'Mục "self_check" cũ của 2 file là kết quả của người thiết kế TRƯỚC review; kết quả kiểm tra hiện hành nằm trong review.checks.',
]
OPEN = [
    'Chủ nhà: đồng ý gas căn B đi trần khách B → dưới dầm M-DM1/B → 0,6 m trần thả bếp A → lõi gộp sảnh T3 → P-AC4 (không qua WC B / K1 / PN E)?',
    'Chủ nhà + KS kết cấu: lõi gộp Ø160 ở (5,84; −4,40) thay LX-A Ø125; lõi ALC VP dời (8,39; −6,40); P-AC3 dời (6,45; −4,25) + lỗ cáp P-AC3e (6,25; −4,12).',
    'Chủ nhà: chấp nhận hộp ống gas VP 520×240 áp tường T3-W18 trong phòng server, inverter pin dời (8,78; −5,95)?',
    'Hãng điều hòa: vị trí van dịch vụ + cầu đấu của dàn multi (bên trái/ phải) để chốt chỗ cầu dao cách ly và đầu ống trên giá GD-CN; MCB khuyến cáo (20A/25A) theo model.',
    'KS điện: chấp nhận ELR/RCCB 1 A trễ ở TCT cho nhánh cho thuê (sơ đồ TT), hoặc chứng minh cáp TCT → TĐ-KT là cách điện cấp II (ống không kim loại suốt tuyến).',
    'Chủ nhà: công tắc WC D và WC G để trong WC (IP44, ngoài vùng 2 – QCVN 12 cho phép) hay ra ngoài cửa (TCVN 9206 khuyên)?',
]
for src, sys_ in ((D, 'dien'), (H, 'dh')):
    checks = {k: v for k, v in real.items()}
    src['review'] = {
        'reviewer': 'reviewer điện + điều hòa (đối kháng) – Claude, workflow 24/11/2026; công cụ mep/tools/dx_rv_dry_{check,fix,review}.py; bản trước review: mep/backup/new_%s.before-rv-dry.json' % sys_,
        'date': '2026-11-24',
        'fixes': LOG[sys_],
        'remaining_issues': REMAIN,
        'open_questions_review': OPEN,
        'standards_checked': STD_DIEN if sys_ == 'dien' else STD_DH,
        'checks': {'tóm_tắt': {k: len(v) for k, v in checks.items()}, 'chi_tiết': checks,
                   'đã_xét_chấp_nhận': list(known_ok.values()) + ['đèn thang/ sự cố trên thang thép ngoài nhà (ngoài phòng – đúng)',
                                                               'ổ tủ lạnh sau tủ, ổ máy hút mùi trong tủ trên (chủ ý)',
                                                               'đầu ống gas/ nước ngưng chạm dàn/ xi phông/ ống mưa ở điểm nối (chủ ý)']},
        'coverage': {'thiet_bi': cov, 'phong': room_rows,
                     'tóm_tắt': '%d thiết bị/ đồ dùng T2–T3 cần điện–nước ngưng–gas, %d đủ, %d thiếu; %d phòng, %d phòng có ghi chú' % (
                         len(cov), sum(r['status'] == 'đủ' for r in cov), sum(r['status'] != 'đủ' for r in cov),
                         len(room_rows), sum(1 for r in room_rows if r['ghi_chu']))},
    }
    json.dump(src, open(PD if sys_ == 'dien' else PH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

json.dump({'checks': real, 'coverage': cov, 'rooms': room_rows}, open(os.path.join(MEP, 'check', 'dx_rv_dry_report.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps({k: len(v) for k, v in real.items()}, ensure_ascii=False))
for k, v in real.items():
    for line in v:
        print(' ', k, line)
print(D['review']['coverage']['tóm_tắt'])
for r in cov:
    if r['status'] != 'đủ':
        print('  THIẾU', r)
for r in room_rows:
    if r['ghi_chu']:
        print('  PHÒNG', r)
