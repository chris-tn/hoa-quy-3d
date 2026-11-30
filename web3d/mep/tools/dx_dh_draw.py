#!/usr/bin/env python3
"""dx_dh_draw.py - self-check plans of the AIR-CON proposal mep/new_dh.json over site/scene.json.
Output: mep/check/dx_dh_{T1,T2,T3,MAI}.png  (rooms, walls, columns, steel/beams above, scene fixtures,
concept shafts/boards in grey, every dh item with its number).  Read-only on scene / concept / new_dh."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dx_concept_draw as CD                       # noqa: E402  (helpers only; its main is guarded)
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrow   # noqa: E402
from matplotlib.lines import Line2D                # noqa: E402

MEP = os.path.dirname(HERE)
DH = json.load(open(os.path.join(MEP, 'new_dh.json'), encoding='utf-8'))
S, C = CD.S, CD.C
ITEMS = DH['items']

GASC, NGC, CABC = '#8E44AD', '#0E9AA7', '#D62728'
STY = {'ong_dan_ga': dict(color=GASC, lw=2.0, ls=(0, (5, 2))),
       'ong_nuoc_ngung': dict(color=NGC, lw=1.6, ls=(0, (1.5, 1.2))),
       'tuyen_day': dict(color=CABC, lw=1.0, ls=(0, (7, 2, 1.5, 2)))}


def num(it):
    return it['id'].split('-')[-1]


def lab(ax, x, y, text, color, dx=0.0, dy=0.0, fs=5.6):
    ax.text(x + dx, y + dy, text, fontsize=fs, color=color, ha='center', va='center', zorder=20,
            bbox=dict(fc='white', ec=color, lw=0.4, alpha=0.88, pad=0.25, boxstyle='round,pad=0.15'))


def draw_items(ax, fl, faint=()):
    seen_lab = []

    def free(x, y):
        for (a, b) in seen_lab:
            if abs(a - x) < 0.32 and abs(b - y) < 0.16:
                return False
        return True

    def place(x, y, text, color, fs=5.6):
        for dx, dy in ((0, 0), (0, 0.22), (0, -0.22), (0.38, 0), (-0.38, 0), (0.38, 0.22), (-0.38, -0.22),
                       (0, 0.44), (0, -0.44), (0.7, 0), (-0.7, 0)):
            if free(x + dx, y + dy):
                seen_lab.append((x + dx, y + dy))
                lab(ax, x, y, text, color, dx, dy, fs)
                return
        lab(ax, x, y, text, color, 0, 0.6, fs)

    for it in ITEMS:
        if it['fl'] != fl:
            continue
        t, k = it['type'], it['kind']
        pts = it['pts']
        n = '#' + num(it)
        if k in ('pipe', 'riser') and t in STY:
            st = STY[t]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            ax.plot(xs, ys, zorder=14, solid_capstyle='round', alpha=0.95, **st)
            if k == 'riser' or (len(pts) >= 2 and abs(pts[0][0] - pts[-1][0]) < 1e-3 and abs(pts[0][1] - pts[-1][1]) < 1e-3):
                ax.add_patch(Circle((pts[0][0], pts[0][1]), 0.07, fc='white', ec=st['color'], lw=1.3, zorder=15))
                ax.plot([pts[0][0]], [pts[0][1]], marker='x', ms=4, color=st['color'], zorder=16)
            # label at the middle of the longest horizontal segment
            best, bi = -1, 0
            for i in range(len(pts) - 1):
                d = ((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
                if d > best:
                    best, bi = d, i
            mx, my = (pts[bi][0] + pts[bi + 1][0]) / 2, (pts[bi][1] + pts[bi + 1][1]) / 2
            place(mx, my, n, st['color'])
        elif t == 'dieu_hoa_dan_lanh':
            (x0, y0, _), (x1, y1, _) = pts
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#D5F5E3', ec='#196F3D', lw=1.2, zorder=16))
            note = it['note']
            face = note.split('thổi ')[1].split(';')[0] if 'thổi ' in note else ''
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            vec = {'+x': (0.35, 0), '−x': (-0.35, 0), '+y': (0, 0.35), '−y': (0, -0.35)}.get(face)
            if vec:
                ax.add_patch(FancyArrow(cx, cy, vec[0], vec[1], width=0.03, head_width=0.13, head_length=0.1,
                                        color='#196F3D', zorder=17))
            ax.text(cx, cy - (0.30 if face in ('+x', '−x', 'xuống') else 0), f'{n}\n{it["label"].split(" –")[0]}\n{it["btu"] // 1000}k',
                    fontsize=5.6, color='#145A32', ha='center', va='center', zorder=21, weight='bold',
                    bbox=dict(fc='white', ec='#196F3D', lw=0.4, alpha=0.85, pad=0.2))
        elif t in ('dieu_hoa_dan_nong',):
            (x0, y0, _), (x1, y1, _) = pts
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#FAD7A0', ec='#A04000', lw=1.2, zorder=16))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, f'{n} {it["label"].split(" –")[0]}', fontsize=5.8, ha='center', va='center',
                    zorder=21, color='#6E2C00', weight='bold')
        elif t in ('gia_do_cuc_nong',):
            (x0, y0, _), (x1, y1, _) = pts
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec='#A04000', lw=1.0, ls='--', zorder=15))
            place(x1 + 0.2, y0 - 0.1, n, '#A04000')
        elif t == 'hop_ong_ga':
            (x0, y0, _), (x1, y1, _) = pts
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#F4D03F', ec='black', lw=1.0, zorder=15))
            place(x0 - 0.25, y1 + 0.15, n, '#7D6608')
        elif t == 'thao_do':
            if k == 'box':
                (x0, y0, _), (x1, y1, _) = pts
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#D5D8DC', ec='#566573', lw=0.8, hatch='xxxx',
                                       alpha=0.7, zorder=13))
                place((x0 + x1) / 2, (y0 + y1) / 2, n + ' tháo', '#566573')
            else:
                ax.plot(pts[0][0], pts[0][1], marker='X', ms=7, color='#566573', zorder=17)
                place(pts[0][0], pts[0][1] + 0.25, n + ' cắt bịt', '#566573')
        elif t in ('lo_xuyen_san', 'lo_xuyen_mai'):
            p = pts[0]
            ax.add_patch(Rectangle((p[0] - 0.09, p[1] - 0.09), 0.18, 0.18, fc='white', ec='black', lw=1.4, zorder=18))
            ax.plot([p[0] - 0.09, p[0] + 0.09], [p[1] - 0.09, p[1] + 0.09], color='black', lw=0.8, zorder=19)
            place(p[0] + 0.3, p[1] + 0.25, n + ' ' + it['label'].split(' –')[0][:10], 'black', 5.4)
        elif t == 'lo_xuyen_tuong':
            p = pts[0]
            ax.plot(p[0], p[1], marker='s', ms=4.2, mfc='#F7DC6F', mec='black', mew=0.7, zorder=19)
            place(p[0], p[1] - 0.2, n, '#7D6608', 5.0)
        elif t in ('xi_phong_nuoc_ngung', 'pheu_nuoc_ngung'):
            p = pts[0]
            ax.plot(p[0], p[1], marker='o', ms=6, mfc=NGC, mec='black', zorder=19)
            place(p[0], p[1] - 0.25, n + ' XP', NGC)
        elif t in ('cau_dao_cach_ly', 'cb_dieu_hoa'):
            p = pts[0]
            ax.plot(p[0], p[1], marker='s', ms=5, mfc=CABC, mec='black', zorder=19)
            place(p[0], p[1] + 0.22, n, CABC, 5.2)


def concept_context(ax, fl):
    """grey: concept shafts / boards / roof penetrations / existing 2023 dh items on this floor."""
    for s in C['shafts']:
        bx = s['boxes'].get(fl, {}).get('box') if s.get('boxes') else None
        if bx:
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc='#FCF3CF', ec='#7F8C8D', lw=0.8, ls='--',
                                   zorder=9))
            ax.text(bx[2] + 0.04, bx[1] - 0.12, s['id'], fontsize=6, color='#7F8C8D', zorder=10)
    for b in C['electrical']['boards']:
        if b['fl'] == fl:
            x, y = b['pos'][:2]
            ax.add_patch(Rectangle((x - 0.12, y - 0.08), 0.24, 0.16, fc='#F5B7B1', ec='#922B21', lw=0.6, zorder=12))
            ax.text(x, y + 0.2, b['id'], fontsize=5.5, color='#922B21', ha='center', zorder=12)
    for it in CD.json.load(open(os.path.join(MEP, 'dh.json'), encoding='utf-8'))['items']:
        if it['fl'] != fl:
            continue
        if it['kind'] == 'box':
            (x0, y0, _), (x1, y1, _) = it['pts']
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec='#99A3A4', lw=0.8, ls=':', zorder=8))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, it['id'], fontsize=5, color='#7F8C8D', ha='center', va='center', zorder=8)
        else:
            ax.plot([p[0] for p in it['pts']], [p[1] for p in it['pts']], color='#AAB7B8', lw=0.8, ls=':', zorder=8)


def item_list(tx, fl, y0):
    tx.text(0.0, y0, 'Hạng mục trên mặt bằng (#số = dx-dh-số)', fontsize=9, weight='bold', va='top', transform=tx.transAxes)
    y = y0 - 0.022
    its = [i for i in ITEMS if i['fl'] == fl and i['type'] != 'lo_xuyen_tuong']
    sl = [i for i in ITEMS if i['fl'] == fl and i['type'] == 'lo_xuyen_tuong']
    for it in its:
        u = ' (?)' if it.get('uncertain') else ''
        tx.text(0.0, y, f'#{num(it):<4} {it["label"][:88]}{u}', fontsize=5.6, va='top', transform=tx.transAxes,
                family='DejaVu Sans')
        y -= 0.0128
        if y < 0.02:
            break
    if sl and y > 0.04:
        tx.text(0.0, y, 'Lỗ xuyên tường (ô vàng): ' + ', '.join('#' + num(i) + ' ' + i['label'].split('tường ')[1].split(' –')[0]
                                                                   for i in sl)[:420],
                fontsize=5.4, va='top', transform=tx.transAxes, wrap=True)


def legend(tx, y):
    tx.text(0.0, y, 'Chú giải', fontsize=9.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.024
    for kind, text in (('gas', 'ống đồng gas (cặp lỏng/hơi) + cáp tín hiệu'), ('ng', 'ống nước ngưng uPVC D21/D27'),
                       ('cab', 'cáp nguồn dàn nóng (từ tủ căn)'), ('iu', 'dàn lạnh (mũi tên = hướng thổi)'),
                       ('ou', 'dàn nóng'), ('core', 'lỗ khoan sàn / xuyên mái'), ('sl', 'lỗ xuyên tường (ống lồng)'),
                       ('xp', 'xi phông 2 ngả / phễu nước ngưng'), ('box', 'hộp ống gas'), ('ctx', 'xám: trục/tủ khái niệm, đồ 2023')):
        if kind in ('gas', 'ng', 'cab'):
            st = STY[{'gas': 'ong_dan_ga', 'ng': 'ong_nuoc_ngung', 'cab': 'tuyen_day'}[kind]]
            tx.add_line(Line2D([0.0, 0.06], [y, y], transform=tx.transAxes, **st))
        elif kind == 'iu':
            tx.add_patch(Rectangle((0.0, y - 0.006), 0.06, 0.012, fc='#D5F5E3', ec='#196F3D', transform=tx.transAxes))
        elif kind == 'ou':
            tx.add_patch(Rectangle((0.0, y - 0.006), 0.06, 0.012, fc='#FAD7A0', ec='#A04000', transform=tx.transAxes))
        elif kind == 'core':
            tx.add_patch(Rectangle((0.02, y - 0.006), 0.02, 0.012, fc='white', ec='black', transform=tx.transAxes))
        elif kind == 'sl':
            tx.plot([0.03], [y], marker='s', ms=4, mfc='#F7DC6F', mec='black', transform=tx.transAxes)
        elif kind == 'xp':
            tx.plot([0.03], [y], marker='o', ms=5, mfc=NGC, mec='black', transform=tx.transAxes)
        elif kind == 'box':
            tx.add_patch(Rectangle((0.0, y - 0.006), 0.06, 0.012, fc='#F4D03F', ec='black', transform=tx.transAxes))
        else:
            tx.add_patch(Rectangle((0.0, y - 0.006), 0.06, 0.012, fc='#FCF3CF', ec='#7F8C8D', ls='--', transform=tx.transAxes))
        tx.text(0.075, y, text, fontsize=7, va='center', transform=tx.transAxes)
        y -= 0.019
    return y


def mai_layers(ax, bz):
    for r in S['roof']:
        if r.get('p'):
            ax.add_patch(Polygon(r['p']['o'], closed=True, fc='#F2F3F4', ec='#AAB7B8', lw=0.7, zorder=1))
    CD.walls(ax, 'T3', 9.0, color='#D5D8DC')
    CD.beams_above(ax, *bz)
    for e in S['equipment']:
        if e['ref'] == 'BON-1500L':
            c = e['c'][0]
            ax.add_patch(Circle((c[0], c[1]), c[4], fc='#D6EAF8', ec='#1F77B4', lw=1.0, zorder=6))
            ax.text(c[0], c[1], 'BỒN 1500 L', fontsize=6, ha='center', va='center', color='#1F77B4', zorder=7)
        if e['ref'] == 'GD-CN':
            for b in e['b']:
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#5D6D7E', ec='none', alpha=0.6, zorder=7))
    for pnt in C['roof_penetrations']:
        x, y = pnt['xy']
        ax.add_patch(Circle((x, y), 0.08, fc='none', ec='#7F8C8D', lw=0.8, ls='--', zorder=9))
        ax.text(x - 0.12, y + 0.16, pnt['id'] + ' (KN)', fontsize=5.2, color='#7F8C8D', zorder=9, ha='right')
    CD.columns(ax, 'T3')


def base(fl, title, sub, zcut, bz):
    fig, ax, tx = CD.new_ax(title, sub)
    CD.grids(ax)
    if fl == 'MAI':
        mai_layers(ax, bz)
    else:
        CD.rooms(ax, fl)
        CD.beams_above(ax, *bz)
        CD.walls(ax, fl, zcut)
        CD.columns(ax, fl)
        CD.stairs(ax, fl)
        CD.fixtures(ax, fl)
        for f in S['furniture']:
            if f['fl'] == fl and f.get('type') in ('bed', 'wardrobe', 'upper_cabinet', 'fridge', 'counter', 'kitchen_counter'):
                for b in f.get('b', []):
                    ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='none', ec='#B2BABB', lw=0.6, zorder=5))
                    if f['type'] in ('bed', 'wardrobe'):
                        ax.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, 'giường' if f['type'] == 'bed' else 'tủ áo',
                                fontsize=5.2, color='#A6ACAF', ha='center', va='center', zorder=5)
    concept_context(ax, fl)
    return fig, ax, tx


def finish(fig, tx, fl, notes):
    y = 0.995
    for h, t in notes:
        if h:
            tx.text(0.0, y, t, fontsize=9.5, weight='bold', va='top', transform=tx.transAxes)
            y -= 0.022
        else:
            tx.text(0.0, y, t, fontsize=6.6, va='top', transform=tx.transAxes, linespacing=1.2)
            y -= 0.0118 * (t.count('\n') + 1) + 0.006
    y = legend(tx, y - 0.005)
    item_list(tx, fl, y - 0.006)
    CD.save(fig, f'dx_dh_{fl}.png')


def main():
    fig, ax, tx = base('T1', 'MẶT BẰNG T1 – ĐIỀU HÒA: dời 3 cục nóng nhà chủ (2023) xuống tường lam sân sau (đề xuất kèm, chờ chủ nhà chọn)',
                       'Đề xuất 24/11/2026. Mái BTCT cũ thành sàn T3 → 4 cục nóng 2023 mất chỗ; giá GD-CN 6 ô đã đủ cho 6 căn. '
                       'Ống ngưng T1 2023 (dh-9…dh-14) giữ. Ống mới chạy dưới dầm (+3,25), qua dải trần thả khái niệm.', 1.0, (3.20, 3.55))
    for it in json.load(open(os.path.join(MEP, 'dh.json'), encoding='utf-8'))['items']:
        if it['fl'] == 'T1' and it['type'] == 'dieu_hoa_dan_lanh':
            (x0, y0, _), (x1, y1, _) = it['pts']
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#D5F5E3', ec='#196F3D', lw=1.0, zorder=12))
            ax.text(x1 + 0.1, (y0 + y1) / 2, f'{it["id"]} {it["label"]}\n(giữ)', fontsize=5.6, color='#145A32', zorder=12)
    for c in C['drainage']['collectors']:
        if 'trần T1' in c['level']:
            ax.plot([p[0] for p in c['pts']], [p[1] for p in c['pts']], color='#E59866', lw=1.2, alpha=0.6, zorder=7)
    ax.add_patch(Rectangle((-0.05, -8.0), 0.2, 2.9, fc='none', ec='#1F618D', lw=1.0, hatch='||', zorder=6))
    ax.text(-0.35, -6.55, 'lam LAM-SS\n(tường hậu)', fontsize=5.5, rotation=90, va='center', ha='center', color='#1F618D')
    draw_items(ax, 'T1')
    finish(fig, tx, 'T1', [(1, 'Tầng 1 (nhà chủ) – chỉ phần bị ảnh hưởng'),
                           (0, '• 3 dàn lạnh 2023 GIỮ: dh-1 PN1 12k, dh-2 phòng ăn 18k, dh-3 PN2 12k.\n'
                               '• 3 cục nóng cũ treo giá V50 trên tường lam sân sau, đáy +1,95,\n  thổi ra lam, cách nhau 0,15 m; ống mới 5–13 m (nạp thêm gas).\n'
                               '• Ống chui dưới dầm +3,25, hạ +2,92 ở dải trần thả hành lang (dưới ống\n  BR-BEP-A) và +2,75 trong sân sau (dưới ống góp C-1).\n'
                               '• Phương án khác: 1 dàn multi 1 nóng – 3 lạnh (thay dàn lạnh).\n'
                               '• Đường cam mờ = ống góp thoát nước trần T1 của khái niệm.')])

    fig, ax, tx = base('T2', 'MẶT BẰNG T2 – ĐIỀU HÒA: 4 dàn treo tường A/B + 2 cassette VP; gas A + B lên lõi gộp sảnh T3, VP lên phòng server',
                       'Đề xuất 24/11/2026. Nền: site/scene.json. Ống gas trần +6,75 (dưới đáy dầm +6,85 / dầm thép VP +6,90); nước ngưng về xi phông '
                       'lavabo trong chính căn; dàn lạnh đáy +6,00.', 4.6, (6.80, 7.20))
    draw_items(ax, 'T2')
    finish(fig, tx, 'T2', [(1, 'Tầng 2'),
                           (0, '• Vị trí dàn A, B, VP giữ như mô hình; nâng đáy dàn lên +2,40 so sàn.\n'
                               '• Khách A 12k (thay 9k); phòng họp 18k (kính 2 mặt ≈ 25 m²).\n'
                               '• Gas A: tường T2-W06 → trần lối đi bếp A → lõi gộp Ø160 (5,84; −4,40) → hộp\n  ống sảnh T3 → P-AC4. Không qua WC A/WC D (S-AD).\n'
                               '• Gas B (review 24/11): trần PN B/khách B → dưới dầm M-DM1/B → trần thả bếp A\n  → lõi gộp A+B → P-AC4. KHÔNG qua WC B/K1 (K1 kín ống nước).\n'
                               '• Gas VP: trần thả VP → lỗ ALC (8,39; −6,40) → hộp áp T3-W18 phòng server\n  (review: lõi cũ (8,39; −8,05) đè tủ rack)\n  (vách kính T2-W22 cao tới dầm DS-B1: không ra hành lang T2 được).\n'
                               '• Nước ngưng: A → lavabo A, B → lavabo B, VP (bơm sẵn) → lavabo WC VP.')])

    fig, ax, tx = base('T3', 'MẶT BẰNG T3 – ĐIỀU HÒA: 6 dàn lạnh D/E/G + máy server; gas dưới mái (+10,15…+10,45) ra P-AC1/2/3/4',
                       'Đề xuất 24/11/2026. Không có trần (dưới mái ALC); WC trần +9,80; dàn lạnh đáy +9,60. Máng gas hành lang y −4,75 +10,15 '
                       '(máng cáp điện khái niệm y −4,40 +10,30…+10,40).', 8.2, (10.45, 11.30))
    draw_items(ax, 'T3')
    finish(fig, tx, 'T3', [(1, 'Tầng 3'),
                           (0, '• DỜI so với khái niệm: PN D, PN E (vị trí cũ nằm trong tủ áo cao +9,90),\n  PN G (vị trí cũ ngay trên giường), khách E ra đầu hồi (phòng dài 6,5 m).\n'
                               '• Khách D 18k (vách kính nam 10,8 m²).\n'
                               '• Gas D → P-AC1, E → P-AC2 (dời ra khỏi dưới dàn CN-B), G + VP + server\n  → máng hành lang → P-AC3 (6,45; −4,25); A + B đứng trong hộp sảnh → P-AC4.\n'
                               '• Phòng server chỉ có ống đồng KHÔ (VP) + dàn SV-ML; nước ngưng SV xả\n  ngay ra hành lang → ống mưa DP-TRUOC-2.\n'
                               '• Nước ngưng: D → lavabo D, E → lavabo E, G → chậu bếp G.')])

    fig, ax, tx = base('MAI', 'MẶT BẰNG MÁI – ĐIỀU HÒA: 7 dàn nóng trên giá GD-CN (+1 ô CN-SV), 4 lỗ gas (P-AC1…4), cầu dao cách ly',
                       'Đề xuất 24/11/2026. Mặt mái ALC: sau +10,95…+11,35 (nóc x 6,80). Ống/cáp trên mặt mái kê giá đỡ + máng che UV, '
                       'không kẹp xuyên tấm ALC.', 9.0, (10.55, 11.40))
    draw_items(ax, 'MAI')
    ins = fig.add_axes([0.372, 0.585, 0.345, 0.295])
    ins.set_aspect('equal')
    ins.set_xlim(1.9, 6.9)
    ins.set_ylim(-6.05, -3.95)
    ins.set_xticks([])
    ins.set_yticks([])
    for sp in ins.spines.values():
        sp.set_edgecolor('#A04000')
    mai_layers(ins, (10.55, 11.40))
    concept_context(ins, 'MAI')
    draw_items(ins, 'MAI')
    for t in ins.texts:
        t.set_clip_on(True)
    ins.set_title('Phóng to giá GD-CN (x 1,9–6,9; y −6,05…−3,95)', fontsize=8, color='#A04000')
    finish(fig, tx, 'MAI', [(1, 'Mái'),
                            (0, '• 6 ô GD-CN theo chủ nhà chốt 09/11 + ô nối dài x 5,40–6,40 (CN-SV).\n'
                                '• Lỗ xuyên mái gas (review 24/11): P-AC1 (D), P-AC2 (E, ra khỏi dưới CN-B),\n  P-AC3 (6,45; −4,25: G+VP+SV, tránh giằng GM1), P-AC4 (A + B – B không qua K1/P1).\n'
                                '• Mỗi dàn nóng 1 cầu dao cách ly IP65 ngay cạnh.\n'
                                '• Xám đứt = lỗ xuyên mái của khái niệm (cấp nước, thông hơi).')])


if __name__ == '__main__':
    main()
