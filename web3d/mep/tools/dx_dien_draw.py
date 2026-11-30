#!/usr/bin/env python3
"""dx_dien_draw.py - mặt bằng tự kiểm tra cho đề xuất điện (mep/new_dien.json) trên nền site/scene.json.
Ghi mep/check/dx_dien_{T1,T2,T3,MAI}.png (T1 gồm cả SITE). Chỉ đọc scene / new_dien / new_concept."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib                                          # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle, Arc   # noqa: E402
from matplotlib.lines import Line2D                        # noqa: E402
from dx_concept_draw import new_ax, grids, rooms, walls, columns, beams_above, fixtures, stairs, tag  # noqa: E402
from dx_dien_geom import S, MEP, door_swings                # noqa: E402

D = json.load(open(os.path.join(MEP, 'new_dien.json'), encoding='utf-8'))
OUTD = os.path.join(MEP, 'check')
ITEMS = D['items']
NUM = {it['id']: it['id'].split('-')[-1] for it in ITEMS}

PSTYLE = {  # point types: (marker, face, edge, size, legend text)
    'den_tran': ('o', '#FFF3B0', '#B9770E', 7, 'đèn trần / ốp / panel'),
    'den_tuong': ('h', '#FFF3B0', '#B9770E', 7, 'đèn ốp tường'),
    'den_su_co': ('o', '#FDEBD0', '#C0392B', 8, 'đèn sự cố (pin ≥ 120′)'),
    'den_exit': ('s', '#27AE60', 'black', 8, 'đèn EXIT'),
    'cong_tac': ('^', '#2C3E50', '#2C3E50', 5.5, 'công tắc +1,25'),
    'cong_tac_2_cuc': ('^', '#E74C3C', '#2C3E50', 5.5, 'công tắc 2 cực bình NL'),
    'cam_bien': ('*', '#7F8C8D', '#2C3E50', 8, 'cảm biến chuyển động / quang'),
    'o_cam': ('D', '#5DADE2', '#1B4F72', 4.6, 'ổ cắm'),
    'o_cam_san': ('s', 'white', '#1B4F72', 6, 'hộp ổ cắm âm sàn'),
    'internet_tv': ('p', '#BB8FCE', '#512E5F', 6, 'ổ RJ45 / TV'),
    'hop_mang': ('P', '#8E44AD', '#4A235A', 7, 'hộp mạng + router'),
    'wifi_ap': ('P', '#D2B4DE', '#4A235A', 7, 'Wi-Fi AP'),
    'dau_cho_bep_tu': ('h', '#A04000', 'black', 7, 'đầu chờ bếp từ 32A'),
    'dau_noi_binh_nl': ('v', '#E74C3C', 'black', 6.5, 'đầu nối bình NL'),
    'dau_cho_dieu_hoa': ('>', '#A569BD', 'black', 6.5, 'đầu chờ dàn lạnh'),
    'quat_hut': ('X', '#1ABC9C', 'black', 7, 'quạt hút WC'),
    'dau_bao_khoi': ('o', 'white', '#E74C3C', 6, 'đầu báo khói (pin)'),
    'dau_bao_nhiet': ('o', '#F5B7B1', '#E74C3C', 6, 'đầu báo nhiệt (pin)'),
    'to_hop_bao_chay': ('s', '#F1948A', '#922B21', 7, 'chuông–đèn–nút (pin)'),
    'camera': ('d', '#17202A', '#17202A', 6, 'camera PoE'),
    'cong_to': ('o', '#922B21', 'black', 5, 'công tơ'),
    'cau_dao_cach_ly': ('x', '#C0392B', '#C0392B', 7, 'cầu dao cách ly'),
    'bom_tang_ap': ('o', '#3498DB', 'black', 10, 'bơm tăng áp'),
    'phao_dien': ('v', '#3498DB', 'black', 7, 'phao điện bồn'),
    'o_cam_ups': ('s', '#1B4F72', 'black', 6, 'ổ UPS server'),
    'o_cam_sac_xe': ('s', '#58D68D', 'black', 7, 'ổ sạc xe ngoài trời'),
    'coc_tiep_dia': (r'$\perp$', '#1E8449', '#1E8449', 11, 'cọc tiếp địa'),
    'chong_set_lan_truyen': ('^', '#F39C12', 'black', 6, 'SPD'),
    'tu_dieu_khien_bom': ('s', '#3498DB', 'black', 7, 'hộp điều khiển bơm'),
    'dau_cho_pv': ('s', '#F7DC6F', 'black', 7, 'chỗ inverter PV (dự phòng)'),
}
LSTYLE = {  # pipe types
    'tuyen_day': dict(color='#D62728', lw=1.4, ls=(0, (8, 2, 2, 2))),
    'cap_ngam': dict(color='#7B241C', lw=1.8, ls=(0, (6, 3))),
    'mang_cap': dict(color='#D62728', lw=4.0, ls='-', alpha=0.45),
    'ong_hut_khi': dict(color='#1ABC9C', lw=2.6, ls='-', alpha=0.8),
    'day_tiep_dia': dict(color='#1E8449', lw=1.4, ls=':'),
    'cap_vao_evn': dict(color='black', lw=1.6, ls=(0, (3, 2))),
    'ong_cho': dict(color='#B7950B', lw=1.4, ls=(0, (2, 2))),
}
BOXC = {'tu_dien_can': '#E74C3C', 'hop_cong_to': '#922B21', 'tu_dien_chung': '#E67E22', 'tu_dien_tong': '#C0392B',
        'tu_rack': '#5D6D7E', 'hop_ky_thuat_dien': '#F4D03F'}
BAND = {'T1': (-0.9, 3.55), 'T2': (3.55, 7.15), 'T3': (7.15, 10.6), 'MAI': (10.6, 14.0)}


def on_sheet(it, fl):
    if it['kind'] == 'riser':
        z0, z1 = sorted([it['pts'][0][2], it['pts'][-1][2]])
        lo, hi = BAND[fl]
        return z0 < hi and z1 > lo
    if fl == 'T1':
        return it['fl'] in ('T1', 'SITE')
    return it['fl'] == fl


def furniture_outline(ax, fl):
    for f in S['furniture']:
        if f['fl'] != fl:
            continue
        for b in f.get('b', []) or []:
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='none', ec='#C8C8C8', lw=0.4, zorder=3))
        for c in f.get('c', []) or []:
            ax.add_patch(Circle((c[0], c[1]), c[4], fc='none', ec='#C8C8C8', lw=0.4, zorder=3))


def swings(ax, fl):
    for ref, f_, (hx, hy), L, a0, a1, zt in door_swings():
        if f_ != fl:
            continue
        t0, t1 = sorted([math.degrees(a0), math.degrees(a1)])
        ax.add_patch(Arc((hx, hy), 2 * L, 2 * L, theta1=t0, theta2=t1, color='#95A5A6', lw=0.6, ls='--', zorder=4))
        ax.plot([hx, hx + L * math.cos(a1)], [hy, hy + L * math.sin(a1)], color='#95A5A6', lw=0.6, zorder=4)


def draw_items(ax, fl, lab=True):
    counts = {}
    for it in ITEMS:
        if not on_sheet(it, fl):
            continue
        t = it['type']
        counts[t] = counts.get(t, 0) + 1
        n = NUM[it['id']]
        unc = it['uncertain']
        if it['kind'] == 'box':
            (x0, y0, z0), (x1, y1, z1) = it['pts']
            fc = BOXC.get(t, '#E74C3C')
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec='black', lw=0.7, alpha=0.85, zorder=13,
                                   ls='--' if unc else '-'))
            name = it['label'].split(' – ')[0].split(' ')[0] if t != 'tu_dien_can' else it['label'].split(' ')[3]
            short = {'tu_dien_can': None}.get(t, name)
            if t == 'tu_dien_can':
                short = [w for w in it['label'].split() if w.startswith('DB-')][0]
            tag(ax, (x0 + x1) / 2, (y0 + y1) / 2, f'{short} #{n}', color=fc, fs=5.6, dy=0.28, weight='bold')
        elif it['kind'] == 'pipe':
            st = LSTYLE.get(t, LSTYLE['tuyen_day'])
            xs = [p[0] for p in it['pts']]
            ys = [p[1] for p in it['pts']]
            ax.plot(xs, ys, zorder=9, solid_capstyle='round', **st)
            if lab:
                i = max(0, (len(xs) - 1) // 2)
                mx = (xs[i] + xs[min(i + 1, len(xs) - 1)]) / 2
                my = (ys[i] + ys[min(i + 1, len(ys) - 1)]) / 2
                ax.text(mx, my, n, fontsize=4.6, color=st['color'], zorder=10, ha='center', va='center',
                        bbox=dict(fc='white', ec='none', alpha=0.8, pad=0.2))
        elif it['kind'] == 'riser':
            x, y = it['pts'][0][0], it['pts'][0][1]
            ax.add_patch(Circle((x, y), 0.09, fc='white', ec='#B7950B', lw=1.3, zorder=14))
            ax.plot([x - 0.06, x + 0.06], [y - 0.06, y + 0.06], color='#B7950B', lw=0.9, zorder=15)
            ax.plot([x - 0.06, x + 0.06], [y + 0.06, y - 0.06], color='#B7950B', lw=0.9, zorder=15)
            ax.text(x + 0.12, y + 0.12, f'{it["label"].split(":")[0].split(" ")[0]} #{n}', fontsize=5.4, color='#7D6608',
                    zorder=15, weight='bold')
        else:
            x, y, z = it['pts'][0]
            mk, fc, ec, ms, _ = PSTYLE.get(t, ('o', 'white', 'black', 5, t))
            if t == 'den_exit':
                ax.add_patch(Rectangle((x - 0.15, y - 0.07), 0.30, 0.14, fc='#27AE60', ec='black', lw=0.5, zorder=12))
                ax.text(x, y, 'EXIT', fontsize=3.6, color='white', ha='center', va='center', zorder=13, weight='bold')
            elif t == 'den_su_co':
                ax.add_patch(Circle((x, y), 0.10, fc='#FDEBD0', ec='#C0392B', lw=0.8, zorder=12))
                ax.plot([x - 0.07, x + 0.07], [y, y], color='#C0392B', lw=0.7, zorder=13)
            else:
                ax.plot([x], [y], marker=mk, ms=ms, mfc=fc, mec=ec, mew=0.6, ls='none', zorder=12,
                        alpha=0.65 if unc else 1.0)
            if lab:
                ax.text(x + 0.06, y + 0.06, n, fontsize=4.2, color='#34495E', zorder=13)
    return counts


def legend_panel(tx, counts, notes, title2='Chú giải (số trên hình = id dx-dien-#)'):
    y = 0.995
    tx.text(0.0, y, title2, fontsize=10.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.03
    for t, (mk, fc, ec, ms, txt) in PSTYLE.items():
        if t not in counts:
            continue
        if t == 'den_exit':
            tx.add_patch(Rectangle((0.01, y - 0.006), 0.05, 0.012, fc='#27AE60', ec='black', lw=0.5, transform=tx.transAxes))
        elif t == 'den_su_co':
            tx.add_patch(Circle((0.035, y), 0.007, fc='#FDEBD0', ec='#C0392B', lw=0.8, transform=tx.transAxes))
        else:
            tx.plot([0.035], [y], marker=mk, ms=ms, mfc=fc, mec=ec, mew=0.6, transform=tx.transAxes, ls='none')
        tx.text(0.085, y, f'{txt}  ×{counts[t]}', fontsize=7.6, va='center', transform=tx.transAxes)
        y -= 0.0185
    for t, st in LSTYLE.items():
        if t not in counts:
            continue
        tx.add_line(Line2D([0.0, 0.07], [y, y], transform=tx.transAxes, **st))
        txt = {'tuyen_day': 'tuyến cáp/ ống luồn', 'cap_ngam': 'cáp ngầm (HDPE)', 'mang_cap': 'máng cáp',
               'ong_hut_khi': 'ống gió quạt hút', 'day_tiep_dia': 'dây tiếp địa', 'cap_vao_evn': 'cáp vào EVN',
               'ong_cho': 'ống chờ / xuyên mái'}[t]
        tx.text(0.085, y, f'{txt}  ×{counts[t]}', fontsize=7.6, va='center', transform=tx.transAxes)
        y -= 0.0185
    for t, c in BOXC.items():
        if t not in counts:
            continue
        tx.add_patch(Rectangle((0.01, y - 0.007), 0.05, 0.014, fc=c, ec='black', lw=0.5, transform=tx.transAxes))
        txt = {'tu_dien_can': 'tủ điện căn', 'hop_cong_to': 'tủ công tơ', 'tu_dien_chung': 'tủ dùng chung TĐ-C',
               'tu_dien_tong': 'tủ tổng (hiện hữu)', 'tu_rack': 'tủ rack', 'hop_ky_thuat_dien': 'hộp gen điện'}[t]
        tx.text(0.085, y, f'{txt}  ×{counts[t]}', fontsize=7.6, va='center', transform=tx.transAxes)
        y -= 0.0185
    tx.add_patch(Circle((0.035, y), 0.007, fc='white', ec='#B7950B', lw=1.2, transform=tx.transAxes))
    tx.text(0.085, y, 'trục đứng / lỗ xuyên sàn, mái (×)', fontsize=7.6, va='center', transform=tx.transAxes)
    y -= 0.0185
    tx.add_line(Line2D([0.0, 0.07], [y, y], color='#95A5A6', lw=0.6, ls='--', transform=tx.transAxes))
    tx.text(0.085, y, 'vùng quét cánh cửa (kiểm tra)', fontsize=7.6, va='center', transform=tx.transAxes)
    y -= 0.03
    tx.text(0.0, y, 'Ghi chú', fontsize=10.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.026
    for n_ in notes:
        tx.text(0.0, y, n_, fontsize=7.4, va='top', transform=tx.transAxes, linespacing=1.22, wrap=True)
        y -= 0.0135 * (n_.count('\n') + 1) + 0.008
    return y


def save(fig, name):
    p = os.path.join(OUTD, name)
    fig.savefig(p, dpi=130)
    plt.close(fig)
    print('wrote', p)


SC = D['calc']['self_check']
NOK = sum(len(v) for v in SC['kết_quả'].values())
CHK = (f'Tự kiểm tra (tools/dx_dien_build.py): {NOK} va chạm còn lại với cột, dầm BTCT, thép (kể cả xà gồ dốc, giằng), '
       f'ô cửa, vùng quét cánh cửa, đồ nội thất cao; thiết bị gắn tường đều trên tường/cột; mọi thiết bị ướt, dàn lạnh,\n'
       f'phòng T2/T3 có điểm điện ({len(SC["phục_vụ_thiết_bị_phòng"]["đạt"])} mục đạt, '
       f'{len(SC["phục_vụ_thiết_bị_phòng"]["không_đạt"])} không đạt). Số # = id dx-dien-#.')


def draw_T1():
    fig, ax, tx = new_ax('ĐIỆN – T1 + SÂN: tủ công tơ cổng (TCT), cáp ngầm, trục ngoài R-NGOAI, đấu nối nhà chủ, ổ sạc, đèn thang',
                         'Đề xuất 24/11/2026 (new_dien.json). Nền site/scene.json; cắt tường +1,20. T1 = nhà chủ: chỉ vẽ phần đấu nối.')
    grids(ax)
    rooms(ax, 'T1')
    walls(ax, 'T1', 1.2)
    columns(ax, 'T1')
    beams_above(ax, 3.2, 3.6)
    stairs(ax, 'T1')
    stairs(ax, 'T2')
    fixtures(ax, 'T1', hollow=True)
    furniture_outline(ax, 'T1')
    swings(ax, 'T1')
    for s_ in S['site']:
        for b in s_.get('b', []) or []:
            if b[2] < 3:
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#D5DBDB', ec='#7F8C8D', lw=0.5, zorder=2))
    ax.add_patch(Rectangle((15.6, -2.62), 4.0, 1.62, fc='#FADBD8', ec='#C0392B', lw=0.6, ls='--', alpha=0.4, zorder=2))
    ax.text(17.6, -2.45, 'khu xe FX20 (PCCC ĐC-20)', fontsize=6, ha='center', color='#922B21')
    counts = draw_items(ax, 'T1')
    tag(ax, 20.6, -5.55, 'TCT\ntrụ cổng', color='#922B21', fs=6.5)
    legend_panel(tx, counts, [
        'Nguồn: EVN 3 pha 40 kVA → TCT trên trụ cổng TRU-GRANITE-2 (công tơ EVN\n'
        'đọc từ vỉa hè; MCCB 3P 100A, SPD, 2P 63A + RCCB 300 mA S → nhà chủ,\n3P 80A → cho thuê, RCBO 25A + timer → sạc xe; cọc tiếp địa ≤ 4 Ω).',
        'Cáp cho thuê 4×25+E16 ngầm sân (HDPE Ø65, sâu 0,6) → R-NGOAI x 16,00\n(khái niệm 15,95 chạm dầm thép DB2) → máng hành lang T3 → TĐ-KT.',
        'Cáp nhà chủ 2×16+E16: chung mương tới hiên → âm nền vào TĐT-T1 (dien-56,\ngiữ). Nếu dò được ống cáp vào cũ thì luồn lại, không đục nền.',
        'T1: bình NL mới WC1 (dùng CB dien-53); hộp điều khiển bơm (cap-14) nhận phao\nbồn mái qua bộ thu KHÔNG DÂY (không thêm ống vào K1); 2 đèn sự cố nhà chủ.',
        'Đèn thang + sự cố thang: ống thép từ R-NGOAI theo mép DB2 xuống trụ TH1,\nngầm sân tới trụ TH2/ cổng. Ổ sạc: khu xe FX20, cách chân thang ≥ 2 m.',
        CHK])
    save(fig, 'dx_dien_T1.png')


def draw_T2():
    fig, ax, tx = new_ax('ĐIỆN – T2: tủ căn A, B, VP; ổ cắm, đèn, công tắc, quạt hút, đầu chờ dàn lạnh; đèn sự cố/ EXIT; đầu báo không dây',
                         'Đề xuất 24/11/2026. Nền site/scene.json; cắt tường +4,80 (công tắc +1,25). Nét đứt xám: dầm sàn T3 phía trên.')
    grids(ax)
    rooms(ax, 'T2')
    walls(ax, 'T2', 4.8)
    columns(ax, 'T2')
    beams_above(ax, 6.8, 7.2)
    stairs(ax, 'T2')
    fixtures(ax, 'T2')
    furniture_outline(ax, 'T2')
    swings(ax, 'T2')
    counts = draw_items(ax, 'T2')
    legend_panel(tx, counts, [
        'Cáp 3 căn (2×10+E10) từ TĐ-KT xuống qua K-DIEN (7,76; −5,45) – DỜI khỏi\nvùng quét cửa phòng KT – vào trần lối vào căn B, chui dưới dầm DM1/B.',
        'DB-A: tường đông (quanh cửa D-T2-01 chỉ có đầu tường 0,2 m, cửa sổ CS-A2\nbệ 1,2 m). DB-B: y −6,25 (ngoài vùng quét cửa D-T2-05). DB-VP: tường ALC\nT2-W16a (vị trí khái niệm là vách kính).',
        'Mỗi căn: CS 10A · WC RCBO 16A · ổ cắm RCBO 20A · bếp RCBO 20A · bếp từ\n32A (6 mm²) · bình NL RCBO 20A (4 mm²) · máy giặt RCBO 16A · điều hòa\nmulti 2P 20A/25A (4 mm²) lên dàn nóng mái – cáp A, B, VP ngược K-DIEN → P-AC3e.',
        'WC A, B: quạt gắn ô thoáng tường sau. WC VP: quạt âm trần + ống Ø100 trong\ntrần VP ra cửa gió mặt tiền (cách ống thoát bếp G 0,35 m).',
        'Hành lang/ lối đi: đèn + cảm biến dưới dầm thép sàn T3 (+6,78…6,88);\n4 đèn sự cố + 3 EXIT mạch SC-T2 (TĐ-C/4) + 2 đèn chiếu tới (SC-THANG).',
        CHK])
    save(fig, 'dx_dien_T2.png')


def draw_T3():
    fig, ax, tx = new_ax('ĐIỆN – T3: TĐ-KT + 7 công tơ con, TĐ-C, rack; tủ căn D, E, G; điểm điện; máng hành lang; đèn sự cố/ EXIT',
                         'Đề xuất 24/11/2026. Nền site/scene.json; cắt tường +8,45. Nét đứt xám: thép mái phía trên (trần T3 là mái lộ).')
    grids(ax)
    rooms(ax, 'T3')
    walls(ax, 'T3', 8.45)
    columns(ax, 'T3')
    beams_above(ax, 10.55, 11.4)
    stairs(ax, 'T2')
    fixtures(ax, 'T3')
    furniture_outline(ax, 'T3')
    swings(ax, 'T3')
    for k, (x, y) in {'D-ML-ngu (khái niệm)': (3.76, -1.8), 'E-ML-ngu (khái niệm)': (3.41, -8.6)}.items():
        ax.plot([x], [y], marker='x', ms=8, color='#8E44AD', zorder=12)
        ax.text(x + 0.08, y - 0.18, k + '\ntrong tủ áo → dời', fontsize=5, color='#8E44AD', zorder=12)
    counts = draw_items(ax, 'T3')
    legend_panel(tx, counts, [
        'Phòng KT: cửa mở vào quét 0,84 m → TĐ-KT (6,86; −6,40), TĐ-C (6,85; −7,20)\nvà K-DIEN (7,76; −5,45) đặt NGOÀI vùng quét (khái niệm đặt trong vùng).\nRack trên dầm x 8,10; không có ống nước/ ống gió trong phòng.',
        'TĐ-KT: MCCB 3P 80A, 7 công tơ con 10(60)A, 6 × RCBO 2P 40A 300 mA S → tủ\ncăn, RCBO 2P 32A 300 mA S → TĐ-C. Cáp vào xuyên T3-W16 trên cửa (+10,40).',
        'DB-D giữ vị trí khái niệm nhưng đè kệ TV (Q-Đ4); DB-G dời 0,10 m tránh\ncột C11, cụm công tắc cửa G ngay dưới tủ. Công tắc PN D: phía khách\n(tường trong PN bị tủ áo che).',
        'Dàn lạnh PN D, PN E của khái niệm nằm trong tủ áo cao +9,90 → đầu chờ ở\ntường T3-W27 / T3-W23. Cáp điều hòa D, E theo máng ống gas tới P-AC1/2;\nG theo máng hành lang tới lỗ cáp P-AC3e (6,25; −4,12).',
        'WC E, G: quạt âm trần + ống Ø100 lên chụp mái MỚI P-QH1 (5,95; −8,85);\nWC D: quạt gắn ô thoáng WD-WC. Hút mùi tuần hoàn (không ống).',
        CHK])
    save(fig, 'dx_dien_T3.png')


def draw_MAI():
    fig, ax, tx = new_ax('ĐIỆN – MÁI: cầu dao cách ly 7 dàn nóng, tuyến cáp trên mái, bơm tăng áp, ổ cắm bảo trì, phao bồn, lỗ xuyên mái',
                         'Đề xuất 24/11/2026. Nền site/scene.json (mái ALC, thép mái nét xám). Nét mờ: tường T3.')
    grids(ax)
    walls(ax, 'T3', 8.4, color='#C9C9C9', alpha=0.8)
    for r in S['roof']:
        if r['ref'] in ('R-REAR', 'R-FRONT'):
            ax.add_patch(Polygon(r['p']['o'], closed=True, fc='#ECF0F1', ec='#7F8C8D', lw=1.0, alpha=0.55, zorder=1))
    for m in S['steel']:
        if m['fl'] == 'MAI':
            ax.plot([m['start'][0], m['end'][0]], [m['start'][1], m['end'][1]], color='#AAB7C4',
                    lw=0.5 if m.get('role') in ('lattice', 'bracing') else 0.9, zorder=2,
                    ls=':' if m.get('role') == 'bracing' else '-')
    for e in S['equipment']:
        for b in e.get('b', []) or []:
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#FAD7A0' if e['ref'].startswith('CN') else '#5D6D7E',
                                   ec='#7E5109', lw=0.5, zorder=4, alpha=0.8))
            if e['ref'].startswith('CN') and 'QUAT' not in e['ref']:
                ax.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, e['ref'], fontsize=5.5, ha='center', va='center', zorder=5)
        for c in e.get('c', []) or []:
            ax.add_patch(Circle((c[0], c[1]), c[4], fc='#D6EAF8', ec='#1B4F72', lw=0.8, zorder=4))
            ax.text(c[0], c[1], 'BỒN\n1 500 L', fontsize=6, ha='center', va='center', zorder=5)
        if e['ref'] == 'PIN-MT':
            for h in e['h']:
                ax.add_patch(Rectangle((h[1], h[3]), h[2] - h[1], h[4] - h[3], fc='#D6DBDF', ec='#5D6D7E', lw=0.4,
                                       hatch='--', alpha=0.5, zorder=3))
    ax.add_patch(Rectangle((5.5, -4.95), 0.8, 0.30, fc='#FDEDEC', ec='#8E44AD', lw=0.8, ls='--', zorder=4))
    ax.text(5.9, -4.8, 'CN-SV', fontsize=5.5, ha='center', va='center', zorder=5)
    counts = draw_items(ax, 'MAI')
    legend_panel(tx, counts, [
        'Điều hòa multi: nguồn vào dàn nóng → 7 cầu dao cách ly IP65 (20A; 25A cho dàn\n≥ 6,8 kW D/VP/G) bắt khung giá. Cáp A, B, VP, G, SV + bơm + ổ mái lên qua P-AC3e và đi\ntrong khe 0,30 m giữa 2 hàng dàn (y −5,10); D, E qua P-AC1 / P-AC2.',
        'Review 24/11: P-AC3 gas (6,45; −4,25) + lỗ cáp P-AC3e (6,25; −4,12) thay vị trí khái niệm\n(6,20; −4,45) sát giằng GM1. P-AC2 (3,25; −5,68) theo new_dh (cũ nằm dưới CN-B).',
        'P-QH1 (5,95; −8,85) MỚI: chụp thông gió quạt WC E + WC G (lỗ mái thứ 7).',
        'Chủ nhà 24/11: bơm tăng áp TOÀN NHÀ 0,75 kW (P1 1,1 kW) tại (2,50; −6,82) – TĐ-C/10 RCBO C10 30 mA\nloại F/A, cáp 2×4+E4 (ống mái chung 7 mạch), cầu dao cách ly IP65 cạnh bơm, dây phao chống cạn; ổ cắm IP66 bảo trì (TĐ-C/11);\nphao bồn + bộ phát không dây (nguồn TĐ-C/11, rẽ từ ổ mái) → bộ thu ở bơm T1. Ống chờ DC pin mặt trời\n(dự phòng) mái G → P-AC3e → phòng KT. Liên kết đẳng thế giá bồn/ khung bơm/ giá dàn nóng về PE.',
        CHK])
    save(fig, 'dx_dien_MAI.png')


if __name__ == '__main__':
    draw_T1()
    draw_T2()
    draw_T3()
    draw_MAI()
