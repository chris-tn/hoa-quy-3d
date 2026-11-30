#!/usr/bin/env python3
"""dx_thoat_draw.py - self-check plans of the drainage proposal mep/new_thoat.json over site/scene.json.
Output: mep/check/dx_thoat_{T1,T2,T3,MAI}.png  (rooms, walls, columns, steel, beams above, fixtures, items with refs).
Each plan shows the items physically inside that storey band (T1 band includes underground + yard)."""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dx_concept_draw as B          # noqa: E402  (helpers only; module is read-only on scene/concept)
from matplotlib.patches import Polygon, Rectangle, Circle, RegularPolygon  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import matplotlib.pyplot as plt      # noqa: E402

MEP = os.path.dirname(HERE)
S = B.S
D = json.load(open(os.path.join(MEP, 'new_thoat.json'), encoding='utf-8'))
OLD = json.load(open(os.path.join(MEP, 'thoat.json'), encoding='utf-8'))['items']
IT = D['items']
SC = D['calc'].get('self_check', {}).get('ket_qua', {})

BAND = {'T1': (-1.6, 3.55), 'T2': (3.55, 7.12), 'T3': (7.12, 10.75), 'MAI': (10.3, 14.0)}
STY = {'ong_thoat_xi': ('#8B4513', 2.6, '-'), 'ong_thoat_rua': ('#E67E22', 2.0, '-'), 'ong_thong_hoi': ('#2E8B57', 1.5, (0, (4, 2))),
       'ong_thoat_mua': ('#2E86C1', 1.8, (0, (7, 2, 1, 2))), 'ong_nuoc_ngung': ('#17BECF', 1.3, (0, (1.5, 1.5))),
       'mang_xoi': ('#1B4F72', 3.5, '-'), 'ong_tran_bon': ('#5DADE2', 1.2, (0, (3, 1)))}


def fmt(v):
    return f'{v:+.2f}'.replace('.', ',')


def in_band(z0, z1, fl):
    lo, hi = BAND[fl]
    return max(z0, z1) > lo and min(z0, z1) < hi


def draw_items(ax, fl, sc=1.0):
    labels = []
    for it in IT:
        k, t, pts = it['kind'], it['type'], it['pts']
        if k in ('pipe', 'riser'):
            col, lw, ls = STY.get(t, ('#555', 1.2, '-'))
            drew = False
            for a, b in zip(pts, pts[1:]):
                if not in_band(a[2], b[2], fl):
                    continue
                if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.01:          # vertical part → ring
                    r = max((it['d_mm'] or 40) / 2000.0, 0.035)
                    ax.add_patch(Circle(a[:2], r, fc='white', ec=col, lw=1.4, zorder=14))
                    ax.add_patch(Circle(a[:2], r * 0.45, fc=col, ec='none', zorder=15))
                else:
                    ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, ls=ls, zorder=12, solid_capstyle='round')
                drew = True
            if drew:
                inb = [p for p in pts if BAND[fl][0] - 0.1 < p[2] < BAND[fl][1] + 0.1] or pts
                mid = inb[len(inb) // 2]
                labels.append((mid[0], mid[1], it['ref'], col))
                if k == 'pipe' and t in ('ong_thoat_xi', 'ong_thoat_rua', 'ong_thoat_mua') and len(pts) >= 3 and \
                        it['ref'] in ('C-A-XI', 'C-A-RUA', 'C-1-XI', 'C-1-RUA', 'BR-BEP-A', 'T3D-RUA', 'T3E-RUA', 'T3G-BEP', 'XI-E',
                                      'NGAM-XI', 'NGAM-RUA', 'FM-1', 'FM-2', 'XI-VP', 'RUA-VP-LAV'):
                    for p in (pts[1] if abs(pts[0][2] - pts[1][2]) > 0.2 else pts[0], pts[-1]):
                        ax.text(p[0] + 0.05, p[1] + 0.1, fmt(p[2]), fontsize=5.3, color=col, zorder=16,
                                bbox=dict(fc='white', ec='none', alpha=0.7, pad=0.2))
        elif k == 'point':
            x, y, z = pts[0]
            if t == 'lo_khoan_san':
                show = {'T1': ('T2',), 'T2': ('T2', 'T3'), 'T3': ('T3',)}.get(fl, ())
                if it['fl'] not in show:
                    continue
            elif not (BAND[fl][0] - 0.06 <= z < BAND[fl][1]):
                continue
            if t == 'lo_khoan_san':
                ax.add_patch(Circle((x, y), max(it['d_mm'] / 2000.0, 0.04), fc='none', ec='#7D3C98', lw=0.9, ls='--', zorder=13))
                continue
            mk = {'phieu_thu_san': ('s', '#E67E22', 7), 'phieu_thu_may_giat': ('s', '#CA6F1E', 6), 'xi_phong': ('o', '#E67E22', 4),
                  'bay_mo': ('D', '#B9770E', 5), 'lo_thong_tac': ('^', '#C0392B', 6), 'cau_thu_mai': ('s', '#2E86C1', 7),
                  'dau_thong_hoi': ('o', '#2E8B57', 8), 'van_thong_hoi': ('D', '#2E8B57', 6), 'bit_ong': ('X', '#E74C3C', 7)}.get(t, ('o', '#333', 4))
            ax.plot([x], [y], marker=mk[0], color=mk[1], ms=mk[2], mec='black', mew=0.4, zorder=17, ls='none')
            if t in ('phieu_thu_san', 'phieu_thu_may_giat', 'cau_thu_mai', 'dau_thong_hoi', 'van_thong_hoi', 'bit_ong', 'lo_thong_tac', 'bay_mo'):
                labels.append((x, y, it['ref'], mk[1]))
        elif k == 'box':
            (x0, y0, z0), (x1, y1, z1) = pts
            if not in_band(z0, z1, fl):
                continue
            if t == 'hop_gen':
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#F4D03F', ec='black', lw=0.9, alpha=0.55, zorder=10))
            elif t == 'tran_tha':
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#F5CBA7', ec='#B9770E', lw=0.5, alpha=0.30, hatch='////', zorder=2))
            elif t == 'nap_tham_tran':
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec='#7B241C', lw=0.8, zorder=11))
                ax.plot([x0, x1], [y0, y1], color='#7B241C', lw=0.5, zorder=11)
            else:
                ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#AED6F1', ec='#1B4F72', lw=0.8, zorder=10))
                labels.append(((x0 + x1) / 2, (y0 + y1) / 2, it['ref'], '#1B4F72'))
    # labels (small, slight offset to reduce overlap)
    seen = []
    for x, y, txt, col in labels:
        dy = 0.13 * sc
        while any(abs(x - sx) < 0.55 * sc and abs(y + dy - sy) < 0.12 * sc for sx, sy in seen):
            dy += 0.13 * sc
        seen.append((x, y + dy))
        ax.text(x, y + dy, txt, fontsize=4.8 if sc == 1.0 else 5.2, color=col, ha='center', va='center', zorder=18,
                bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.15))


def old_2023(ax, fl):
    for it in OLD:
        if it['kind'] == 'pipe' and it['fl'] == 'T1' and fl == 'T1':
            xs = [p[0] for p in it['pts']]
            ys = [p[1] for p in it['pts']]
            ax.plot(xs, ys, color='#999', lw=0.9, ls=':', zorder=3)
        if it['kind'] == 'box' and it['type'] in ('ham_tu_hoai', 'ho_ga', 'muong_thoat_nuoc') and fl == 'T1':
            (x0, y0, _), (x1, y1, _) = it['pts']
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#D5D8DC', ec='#566573', lw=0.9, ls='--', alpha=0.6, zorder=3))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, {'ham_tu_hoai': 'HẦM TỰ HOẠI\n(thoat-19) ≈2,7 m³', 'ho_ga': 'HỐ GA\n(thoat-20)',
                                                   'muong_thoat_nuoc': 'MƯƠNG SAU\n(thoat-21)'}[it['type']],
                    fontsize=5.5, ha='center', va='center', color='#34495E', zorder=4, rotation=90 if it['type'] == 'muong_thoat_nuoc' else 0)


def steel_fl(ax, fl):
    for m in S['steel']:
        if m['fl'] != fl or m.get('role') == 'column':
            continue
        ax.plot([m['start'][0], m['end'][0]], [m['start'][1], m['end'][1]], color='#7D8CA3', lw=0.9, ls=(0, (2, 2)), zorder=2)


def legend(tx, y):
    tx.text(0.0, y, 'Chú giải', fontsize=10, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.026
    rows = [('l', 'ong_thoat_xi', 'ống xí (nước đen) uPVC Ø110 → hầm tự hoại'), ('l', 'ong_thoat_rua', 'ống nước xám Ø60/Ø90 → hố ga'),
            ('l', 'ong_thong_hoi', 'ống thông hơi Ø60/Ø90'), ('l', 'ong_thoat_mua', 'ống thoát mưa Ø60/Ø90/Ø110'),
            ('l', 'ong_nuoc_ngung', 'ống nước ngưng điều hòa Ø16–27'), ('l', 'mang_xoi', 'máng xối (mái)'),
            ('ring', '#8B4513', 'ống đứng / đoạn rơi thẳng (vòng tròn)'), ('core', '', 'lõi khoan sàn (nét đứt tím)'),
            ('m', ('s', '#E67E22'), 'phễu thu sàn / máy giặt'), ('m', ('o', '#E67E22'), 'xi phông lavabo'),
            ('m', ('D', '#B9770E'), 'bẫy mỡ dưới chậu bếp'), ('m', ('^', '#C0392B'), 'thông tắc'),
            ('m', ('s', '#2E86C1'), 'phễu thu mưa / cầu chắn rác'), ('m', ('o', '#2E8B57'), 'chụp thông hơi'),
            ('m', ('X', '#E74C3C'), 'bịt / bỏ ống 2023'), ('box', '#F4D03F', 'hộp gen K1/K2/K3'), ('box', '#F5CBA7', 'trần thả che ống'),
            ('old', '', 'ống 2023 hiện hữu (chấm xám)')]
    y0 = y
    for n, (kind, a, text) in enumerate(rows):
        X = 0.0 if n < 9 else 0.5
        if n == 9:
            y = y0
        if kind == 'l':
            col, lw, ls = STY[a]
            tx.add_line(Line2D([X, X + 0.06], [y, y], color=col, lw=lw, ls=ls, transform=tx.transAxes))
        elif kind == 'ring':
            tx.add_patch(Circle((X + 0.03, y), 0.006, fc='white', ec=a, lw=1.2, transform=tx.transAxes))
        elif kind == 'core':
            tx.add_patch(Circle((X + 0.03, y), 0.006, fc='none', ec='#7D3C98', lw=0.9, ls='--', transform=tx.transAxes))
        elif kind == 'm':
            tx.plot([X + 0.03], [y], marker=a[0], color=a[1], ms=5, mec='black', mew=0.4, transform=tx.transAxes)
        elif kind == 'box':
            tx.add_patch(Rectangle((X, y - 0.006), 0.06, 0.011, fc=a, ec='black', lw=0.5, alpha=0.6, transform=tx.transAxes))
        else:
            tx.add_line(Line2D([X, X + 0.06], [y, y], color='#999', lw=0.9, ls=':', transform=tx.transAxes))
        tx.text(X + 0.07, y, text, fontsize=6.6, va='center', transform=tx.transAxes)
        y -= 0.0165
    return y0 - 9 * 0.0165


def check_panel(tx, y, fl):
    tx.text(0.0, y, 'Tự kiểm (dx_thoat_check.py)', fontsize=10, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.024
    lines = []
    A = SC.get('A_va_cham_ket_cau_cua', [])
    lines.append(f'• Va chạm cột/dầm/thép/cửa/kính/thang: {len(A)} ' + ('(' + '; '.join(A) + ' – có chủ ý, xem ghi chú)' if A else ''))
    lines.append(f"• Ống chồng ống: {len(SC.get('C_ong_chong_ong', []))} · tuyến qua phòng ngủ/server: {len(SC.get('G_phong_ngu_server', []))}")
    lines.append(f"• Độ dốc dưới mức TCVN 4474: {len(SC.get('H_do_doc', []))} · xuyên mái sát thép: {len(SC.get('F_xuyen_mai', []))}")
    E = SC.get('E_xuyen_san', [])
    lines.append('• Lõi sàn sát dầm < 0,10: ' + ('; '.join(E) if E else 'không'))
    I = SC.get('I_thiet_bi', {})
    lines.append(f"• Thiết bị T2+T3 có ống: {I.get('da_noi')}/{I.get('can_noi')}")
    import textwrap
    for ln in lines:
        w = textwrap.fill(ln, 70)
        tx.text(0.0, y, w, fontsize=7.4, va='top', transform=tx.transAxes)
        y -= 0.0135 * (w.count('\n') + 1) + 0.004
    return y


def notes(tx, y, title, text):
    import textwrap
    tx.text(0.0, y, title, fontsize=10, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.024
    for para in text:
        w = textwrap.fill(para, 72)
        tx.text(0.0, y, w, fontsize=7.4, va='top', transform=tx.transAxes, linespacing=1.15)
        y -= 0.0128 * (w.count('\n') + 1) + 0.005
    return y


def plan(fl):
    titles = {
        'T1': ('MẶT BẰNG T1 – THOÁT NƯỚC: ống góp trần T1 (thiết bị T2 + ống rơi T3) về trục K1 góc 1*/A, ống ngầm, mưa sân',
               'Đề xuất 24/11/2026 (theo khái niệm MEP + quyết định chủ nhà 24/11: T2 xuống trục WC1). Vẽ mọi item có cao độ −1,6…+3,55 (ngầm, sàn, trần T1). Cao độ = đáy ống.'),
        'T2': ('MẶT BẰNG T2 – THOÁT NƯỚC: thiết bị T2 (lõi khoan sàn), ống T3 trong trần T2, ống rơi K2/K3, nước ngưng',
               'Vẽ mọi item cao độ +3,55…+7,12: phễu, xi phông, lõi sàn T2 (dưới) và T3 (trên), ống trong trần thả +6,50 / trần VP +6,60, hộp gen.'),
        'T3': ('MẶT BẰNG T3 – THOÁT NƯỚC: thiết bị T3 (WC không nâng sàn), thông hơi, nước ngưng, phễu hành lang/ban công',
               'Vẽ mọi item cao độ +7,12…+10,75. Lõi khoan sàn mái cũ / đáy sê nô / tấm ALC ngay dưới thiết bị; không có ống nước trong phòng server T3-15.'),
        'MAI': ('MẶT BẰNG MÁI – THOÁT NƯỚC MƯA + THÔNG HƠI: máng 0,5 %, 5 ống đứng Ø90, 3 chụp thông hơi, ống tràn bồn',
                'Vẽ mọi item cao độ ≥ +10,3. Mái ALC: sau 70,7 m² → MANG-SAU; trước 57,8 m² → MANG-TRUOC; mái D 9,5 m² → MANG-D.')}
    fig, ax, tx = B.new_ax(*titles[fl])
    B.grids(ax)
    base(ax, fl)
    draw_items(ax, fl)
    for i, (title, (x0, x1, y0, y1)) in enumerate(INSETS.get(fl, [])):
        ia = fig.add_axes([0.727 + i * 0.136, 0.02, 0.13, 0.31])
        ia.set_aspect('equal')
        ia.set_xlim(x0, x1)
        ia.set_ylim(y0, y1)
        ia.set_xticks([])
        ia.set_yticks([])
        base(ia, fl)
        draw_items(ia, fl, sc=(x1 - x0) / 24.0)
        ia.set_title(title, fontsize=7.5)
        for t in ia.texts:
            t.set_clip_on(True)
    finish(fig, tx, fl)


INSETS = {'T1': [('Phóng to K1 – góc 1*/A (WC1)', (-0.5, 3.0, -10.15, -7.9)), ('Phóng to chân K3 – phòng ăn', (5.9, 8.3, -10.15, -7.3))],
          'T2': [('Phóng to K2 – WC A / bếp A', (-0.1, 2.9, -5.2, -3.5)), ('Phóng to K3 – WC VP / bếp B', (5.7, 8.3, -10.15, -7.2))],
          'T3': [('Phóng to WC D (S-AD, TH2)', (-0.1, 2.6, -5.1, -3.4)), ('Phóng to WC E / WC G', (4.4, 8.9, -10.1, -7.2))],
          'MAI': [('Phóng to P1 / bồn / máng sau', (-0.6, 2.2, -10.2, -6.6)), ('Phóng to DP-TRUOC-1 / P3', (5.6, 8.0, -10.2, -8.6))]}


def base(ax, fl):
    if fl == 'T1':
        lot = S['site_info']['lot']
        ax.add_patch(Polygon(lot, closed=True, fc='none', ec='#27AE60', lw=1.0, ls='--', zorder=1))
        B.rooms(ax, 'T1')
        B.beams_above(ax, 3.20, 3.55, label=True)
        steel_fl(ax, 'T2')
        B.walls(ax, 'T1', 1.0)
        B.columns(ax, 'T1')
        B.stairs(ax, 'T1')
        B.fixtures(ax, 'T1')
        B.fixtures(ax, 'T2', hollow=True)
        old_2023(ax, 'T1')
    elif fl == 'T2':
        B.rooms(ax, 'T2')
        B.beams_above(ax, 6.80, 7.15, label=True)
        steel_fl(ax, 'T3')
        B.walls(ax, 'T2', 4.6)
        B.columns(ax, 'T2')
        B.stairs(ax, 'T2')
        B.fixtures(ax, 'T2')
        B.fixtures(ax, 'T3', hollow=True)
    elif fl == 'T3':
        B.rooms(ax, 'T3')
        srv = next(r for r in S['rooms'] if r['ref'] == 'T3-15')['poly']
        ax.add_patch(Polygon(srv, closed=True, fc='none', ec='#C0392B', lw=1.2, hatch='\\\\', alpha=0.6, zorder=2))
        B.walls(ax, 'T3', 8.4)
        B.columns(ax, 'T3')
        B.fixtures(ax, 'T3')
        for u in B.C['aircon']['indoor']:
            if not u.get('existing_in_scene'):
                ax.add_patch(Rectangle((u['pos'][0] - 0.1, u['pos'][1] - 0.4), 0.2, 0.8, fc='#D5F5E3', ec='#1E8449', lw=0.6, zorder=6))
                ax.text(u['pos'][0], u['pos'][1], u['id'], fontsize=4.2, rotation=90, ha='center', va='center', color='#1E8449', zorder=7)
    else:
        B.walls(ax, 'T3', 8.4, color='#C9C9C9', alpha=0.8)
        for r in S['roof']:
            if r['ref'] in ('R-REAR', 'R-FRONT'):
                ax.add_patch(Polygon(r['p']['o'], closed=True, fc='#ECF0F1', ec='#7F8C8D', lw=1.0, alpha=0.55, zorder=1))
            if 'b' in r and r['ref'].startswith('MANG'):
                b = r['b'][0]
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#D6EAF8', ec='#1B4F72', lw=0.6, zorder=5))
        for m in S['steel']:
            if m['fl'] == 'MAI' and m.get('role') in ('rafter', 'main beam (roof)', 'purlin', 'lattice', 'equipment stand'):
                ax.plot([m['start'][0], m['end'][0]], [m['start'][1], m['end'][1]], color='#AAB7C4', lw=0.6, zorder=2)
        for e in S['equipment']:
            for b in e.get('b', []):
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#FAD7A0', ec='#935116', lw=0.5, zorder=4))
            for c in e.get('c', []):
                ax.add_patch(Circle((c[0], c[1]), c[4], fc='#D6EAF8', ec='#1F618D', lw=0.8, zorder=4))
                ax.text(c[0], c[1], 'BỒN 1500 L', fontsize=5.5, ha='center', va='center', zorder=5)
        for p in B.C['roof_penetrations']:
            ax.plot([p['xy'][0]], [p['xy'][1]], marker='s', ms=5, mfc='none', mec='#6C3483', zorder=9)
            ax.text(p['xy'][0] + 0.12, p['xy'][1] - 0.15, p['id'], fontsize=5.5, color='#6C3483', zorder=9)
        ax.annotate('', xy=(2.2, -2.2), xytext=(3.4, -2.2), arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=1.2))
        ax.annotate('', xy=(14.0, -2.6), xytext=(12.8, -2.6), arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=1.2))
        ax.text(2.0, -1.95, 'mái sau dốc 5,9 % → máng sau', fontsize=6, color='#555')
        ax.text(12.6, -2.35, 'mái trước dốc 4,9 % → máng trước', fontsize=6, color='#555')


def finish(fig, tx, fl):

    NOTE = {
        'T1': ['K1 (góc 1*/A trong WC1) là điểm DUY NHẤT xuống đất: S1 xí Ø110 (0,42; −9,645) thay TP1 D90; G1 xám Ø90 (0,62; −9,555) thay TB1 D60; '
               'thông hơi TH1 Ø90 thay TH D42, đi thẳng lên mái.',
               'Ống góp trần T1 (đáy ống): C-A-XI +3,11 → +2,98, C-A-RUA +3,06 → +2,92 dọc trục A; C-1-XI +3,12 → +3,01, C-1-RUA +3,13 → +3,02 dọc trục 1*; '
               'nhánh bếp A Ø60 2,5 % dọc dải hành lang. Mọi chỗ qua dầm: đỉnh ống ≤ +3,22 < đáy dầm +3,25. Không đi trên trần PN1/PN2/PN3.',
               'Ngầm: NGAM-XI Ø110 → hầm tự hoại (thay thoat-12), NGAM-RUA Ø90 → hố ga (thay thoat-9) – đập nền WC1 + dải bếp/hành lang; '
               'ống thoát sàn WC1 cũ (thoat-8) cắt tuyến mới → đặt lại.',
               'Sân trước: DP-TRUOC-1 (dời y −9,90, ngoài thang) → HT-1 → FM-1 qua cửa ngõ; DP-TRUOC-2 → HT-2 → FM-2 dưới cổng chính (không cắt cáp 3 pha E-SUB); '
               'DP-D nối dài trên dầm D2/C → giếng thấm GT-D. Sau nhà: DP-SAU-1/2 ra mương sau.'],
        'T2': ['Mọi thiết bị T2 khoan lõi sàn NGAY DƯỚI thiết bị (vòng tím) rồi đi trong trần T1; không có ống đứng T2 nào khác xuống đất (quyết định 24/11).',
               'Lõi chậu + máy giặt B dời về y −9,42 (rơi thẳng vào C-A-RUA; chỗ cũ y −9,60 nằm trên ống xí). Lavabo A: ống Ø42 trong rãnh tường T2-W07a rồi 0,16 m trong lớp cán sàn tắm về lõi (1,55; −4,06) – không trên PN3 T1, không chui dưới vách kính (soát 24/11).',
               'Trần T2 (dưới sàn T3): T3D-RUA (D) trong trần thả bếp A/WC A → K2; XI-E + T3E-RUA (E) trong trần bếp B → K3; T3G-BEP (G) trong trần VP +6,60 → K3. '
               'Đỉnh ống ≤ +6,85 (đáy dầm cũ/đáy sê nô), dưới dầm thép ≥ +6,90.',
               'Nước ngưng (soát 24/11): ống do hệ ĐH vẽ (new_dh.json, dàn lạnh đã dời); hệ thoát chỉ giữ điểm nhận ở cổ phụ xi phông lavabo A, B, VP. Trần thả +6,50 thêm ở WC B và dải trên tủ bếp B (x 1,90–3,60) cho ống cấp.'],
        'T3': ['WC D, E, G KHÔNG nâng sàn: lõi khoan sàn mái cũ (D, E), đáy sê nô (G) và tấm ALC (bếp + máy giặt G) ngay dưới thiết bị.',
               'Thông hơi: TH1 Ø90 trong hộp K1 góc PN E; TH2 Ø60 lên tại (0,34; −4,735) trong hộp S-AD rộng tới x 0,38 (lõi cách dầm 0,10; ống cấp C-A cạnh (0,34; −4,83)); '
               'TH3 Ø60 lên trong hộp WC G, chạy trên trần WC G/WC E ở +10,12 (trên lớp ống cấp +10,00/+10,06) ra lỗ P3. Bồn cầu D xả tại tâm bồn (0,56; −4,645).',
               'Nước ngưng T3 (soát 24/11): ống do hệ ĐH vẽ; điểm nhận: xi phông lavabo D, lavabo E, chậu bếp G; máy server → phễu hở DP-TRUOC-2 (không đi trong phòng server). Hộp K1 T3 x 0,125–0,48 × y −9,875…−9,49 (bàn treo PN E cắt 3 cm).',
               'Phễu ban công dời (15,60; −9,55) ra khỏi console CS-A → TM 4/A cũ; thêm phễu hành lang (15,55; −4,45) → DP-TRUOC-2.'],
        'MAI': ['Mưa q ≈ 500 l/s·ha: mái sau 3,54 l/s / 2 ống Ø90; mái trước 2,89 l/s / 2 ống Ø90; mái D 0,47 l/s / 1 ống. ' + D['calc']['mua']['ket_luan'],
                'Máng dốc 0,5 % về ống: MANG-SAU điểm cao giữa (y −4,91), MANG-TRUOC giữa (y −6,98), MANG-D về đầu C.',
                'Chụp thông hơi ≥ 0,7 m trên mặt mái: ' + '; '.join(f"{k} {v}" for k, v in D['calc']['thong_hoi'].items() if k.startswith('TH')) + '.',
                'Ống tràn + xả cặn bồn: dùng ống Ø42 của hệ cấp (dx-cap-33) thả tới +10,85 vào máng sau – hệ thoát chỉ có điểm nhận (soát 24/11). Dàn nóng trên giá chỉ làm lạnh → không có nước ngưng.']}
    y = B.panel(tx, [('h', 'Thoát nước – ' + fl)])
    y = notes(tx, y, '', NOTE[fl])
    y -= 0.01
    y = legend(tx, y)
    y -= 0.01
    check_panel(tx, y, fl)
    B.save(fig, f'dx_thoat_{fl}.png')


if __name__ == '__main__':
    for f in ('T1', 'T2', 'T3', 'MAI'):
        plan(f)
