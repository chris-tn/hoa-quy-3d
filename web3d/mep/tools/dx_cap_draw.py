#!/usr/bin/env python3
"""dx_cap_draw.py - self-check plans of the water-supply proposal (mep/new_cap.json) per floor
over site/scene.json: rooms, walls (cut), columns (RC + steel), beams / steel above (dashed),
wet fixtures, concept shafts K1/K2/K3, and every new_cap item with its id number.
Output: mep/check/dx_cap_{T1,T2,T3,MAI}.png.  Read-only on scene / concept / cap files."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dx_concept_draw as cd                       # noqa: E402  (shared base-plan helpers, read-only)
import matplotlib.pyplot as plt                    # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle, FancyBboxPatch  # noqa: E402
from matplotlib.lines import Line2D                # noqa: E402

MEP = os.path.dirname(HERE)
OUTD = os.path.join(MEP, 'check')
D = json.load(open(os.path.join(MEP, 'new_cap.json'), encoding='utf-8'))
S, C, CAP23 = cd.S, cd.C, cd.CAP

COLD, HOT, CB, OVF, OLD = '#1F77B4', '#D35400', '#0B3C8C', '#17A589', '#9E9E9E'
PT_STYLE = {   # type: (marker, color, size)
    'bon_cau': ('s', COLD, 5), 'lavabo': ('o', COLD, 5), 'sen_tam': ('^', COLD, 6), 'chau_rua_bep': ('P', COLD, 6),
    'may_giat': ('X', COLD, 6), 'may_nuoc_nong': ('h', HOT, 8), 'van_khoa_tong': ('D', '#000000', 5),
    'van': ('D', '#555555', 4), 'van_mot_chieu': ('>', '#555555', 5), 'dong_ho_nuoc': ('D', '#1A5276', 6),
    'bom_tang_ap': ('*', '#8E44AD', 11), 'binh_tich_ap': ('o', '#8E44AD', 6), 'may_bom': ('*', CB, 11),
    'phao_dien': ('v', '#C0392B', 6), 'lo_xuyen_mai': ('o', '#000000', 9), 'lo_xuyen_san': ('o', '#8B4513', 8),
    'bit_ong': ('x', '#7B241C', 7), 'van_cho': ('d', '#7F8C8D', 6), 'voi': ('1', '#1A5276', 9),
    'van_giam_ap': ('d', '#B9770E', 7),       # chủ nhà 24/11: van giảm áp nhánh T1
}
FL_RANGE = {'T1': (-0.5, 3.6), 'T2': (3.55, 7.15), 'T3': (7.15, 10.9), 'MAI': (10.85, 14)}


def num(iid):
    return iid.split('-')[-1]


def items_on(fl):
    return [i for i in D['items'] if i['fl'] == fl]


def pipe_color(it):
    t = it['type']
    if t == 'ong_cap_nong':
        return HOT, '-'
    if t == 'ong_bom_len_bon':
        return CB, (0, (6, 2))
    if t in ('ong_tran', 'ong_xa_can'):
        return OVF, (0, (4, 2))
    return COLD, '-'


def lw_of(it):
    d = it.get('d_mm') or 20
    return 0.9 + (d - 20) / 12.0


def draw_items(ax, fl, lab=True, fs=5.2, sep=(0.20, 0.10)):
    placed = []
    for it in items_on(fl):
        k = it['kind']
        if k == 'pipe':
            col, ls = pipe_color(it)
            xs = [p[0] for p in it['pts']]
            ys = [p[1] for p in it['pts']]
            ax.plot(xs, ys, color=col, lw=lw_of(it), ls=ls, zorder=9, solid_capstyle='round')
            # vertical drops: small ring where z changes a lot
            for a, b in zip(it['pts'][:-1], it['pts'][1:]):
                if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6 and abs(a[2] - b[2]) > 0.3:
                    ax.plot(a[0], a[1], marker='o', ms=3.2, mfc='white', mec=col, mew=0.9, zorder=10)
            if lab:
                segs = [(abs(b[0] - a[0]) + abs(b[1] - a[1]), a, b) for a, b in zip(it['pts'][:-1], it['pts'][1:])]
                L, a, b = max(segs, key=lambda s: s[0])
                if L < 0.02:
                    a = b = it['pts'][-1]
                placed.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, num(it['id']), col))
        elif k == 'riser':
            p0, p1 = it['pts']
            ax.add_patch(Circle((p0[0], p0[1]), max((it['d_mm'] or 25) / 2000.0, 0.035), fc='white', ec=COLD, lw=1.4, zorder=11))
            ax.plot(p0[0], p0[1], marker='.', ms=3, color=COLD, zorder=12)
            if lab:
                z0, z1 = sorted([p0[2], p1[2]])
                placed.append((p0[0], p0[1], f'{num(it["id"])}↕{z0:+.2f}…{z1:+.2f}'.replace('.', ','), COLD))
        elif k == 'point':
            p = it['pts'][0]
            m, c, s = PT_STYLE.get(it['type'], ('o', '#333', 5))
            ax.plot(p[0], p[1], marker=m, ms=s, color=c, mec='black' if m not in ('x', '1') else c, mew=0.4, zorder=13)
            if lab:
                placed.append((p[0], p[1], num(it['id']), c))
        elif k == 'box':
            b0, b1 = it['pts']
            ax.add_patch(Rectangle((min(b0[0], b1[0]), min(b0[1], b1[1])), abs(b1[0] - b0[0]), abs(b1[1] - b0[1]),
                                   fc='none', ec='#1A5276', lw=1.0, ls=(0, (3, 2)), zorder=8))
            if lab:
                placed.append((max(b0[0], b1[0]), max(b0[1], b1[1]), num(it['id']), '#1A5276'))
    # labels with simple repulsion
    used = []
    for x, y, t, c in placed:
        dx, dy = 0.07, 0.07
        for k in range(12):
            ok = all(abs(x + dx - ux) > sep[0] or abs(y + dy - uy) > sep[1] for ux, uy in used)
            if ok:
                break
            dy += sep[1] * 1.1 if k % 2 == 0 else 0
            dx = -dx if k % 2 else dx
        used.append((x + dx, y + dy))
        ax.text(x + dx, y + dy, t, fontsize=fs, color=c, zorder=15, ha='left', va='bottom', clip_on=True,
                bbox=dict(fc='white', ec='none', alpha=0.75, pad=0.1))


def shafts(ax, fl):
    for sh in C['shafts']:
        bx = sh['boxes'].get(fl)
        if bx and bx.get('box'):
            b = bx['box']
            ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc=cd.COL['shaft'], ec='black', lw=0.8,
                                   alpha=0.55, zorder=7))
            ax.text(b[2] + 0.03, b[3] + 0.02, sh['id'] if not (sh['id'] == 'K2' and fl == 'T3') else 'S-AD',
                    fontsize=6, weight='bold', zorder=8)


def item_list(tx, fl, y0=0.985, fs=5.6, ncol=2):
    its = items_on(fl)
    tx.text(0.0, y0, f'Hạng mục cấp nước tầng {fl} ({len(its)})', fontsize=9.5, weight='bold', va='top', transform=tx.transAxes)
    y0 -= 0.022
    per = (len(its) + ncol - 1) // ncol
    step = min(0.0125, (y0 - 0.30) / max(per, 1))
    for i, it in enumerate(its):
        c, r = divmod(i, per)
        d = f' Ø{it["d_mm"]}' if it.get('d_mm') and it['kind'] in ('pipe', 'riser') and f'Ø{it["d_mm"]}' not in it['label'] else ''
        txt = f'{num(it["id"])} {it["label"][:58]}{d}' + (' (?)' if it.get('uncertain') else '')
        tx.text(c * 0.52, y0 - r * step, txt, fontsize=fs, va='top', transform=tx.transAxes,
                color='#7B241C' if it.get('uncertain') else '#111')
    return y0 - per * step - 0.01


def legend(tx, y):
    tx.text(0.0, y, 'Chú giải', fontsize=9.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.022
    rows = [('l', COLD, '-', 'ống lạnh PPR PN10 (nét đậm = Ø lớn)'), ('l', HOT, '-', 'ống nóng PPR PN20 (bọc cách nhiệt)'),
            ('l', CB, (0, (6, 2)), 'ống bơm lên bồn CB'), ('l', OVF, (0, (4, 2)), 'ống tràn / xả cặn bồn'),
            ('m', COLD, 'o', 'ống đứng (↕ cao độ) / ○ điểm xuống tường'),
            ('m', '#000', 'D', 'van khóa tổng căn'), ('m', '#1A5276', 'D', 'đồng hồ nước con'),
            ('m', '#8E44AD', '*', 'bơm tăng áp toàn nhà ★ · bình tích áp ●'), ('m', '#B9770E', 'd', 'van giảm áp (nhánh T1)'),
            ('m', COLD, 's', 'bồn cầu ■ · lavabo ● · sen ▲ · chậu bếp ✚ · máy giặt ✖'), ('m', HOT, 'h', 'bình nóng lạnh'),
            ('m', '#8B4513', 'o', 'lõi khoan sàn / ● lỗ xuyên mái'), ('m', '#7B241C', 'x', 'cắt + bịt ống cũ 2023'),
            ('r', cd.COL['shaft'], None, 'hộp trục K1 / K2 (S-AD) / K3 (khái niệm)'),
            ('l', OLD, ':', 'ống cấp hiện trạng 2023 (tham khảo)'), ('t', '#7B241C', None, 'nhãn đỏ (?) = cần xác nhận / dò hiện trường')]
    for kind, c, st, text in rows:
        if kind == 'l':
            tx.add_line(Line2D([0.0, 0.06], [y, y], color=c, lw=1.6, ls=st, transform=tx.transAxes))
        elif kind == 'm':
            tx.plot([0.03], [y], marker=st, ms=5, color=c, mec='black', mew=0.3, transform=tx.transAxes)
        elif kind == 'r':
            tx.add_patch(Rectangle((0.0, y - 0.006), 0.06, 0.012, fc=c, ec='black', lw=0.6, transform=tx.transAxes))
        tx.text(0.075, y, text, fontsize=7.2, va='center', transform=tx.transAxes, color=c if kind == 't' else '#111')
        y -= 0.0175
    return y


def base(fl, title, sub, xlim, ylim, zcut, beam_band):
    fig = plt.figure(figsize=(26, 19.5), dpi=120)
    ax = fig.add_axes([0.01, 0.33, 0.62, 0.61])
    tx = fig.add_axes([0.635, 0.33, 0.36, 0.64])
    tx.axis('off')
    ax.set_aspect('equal')
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis('off')
    fig.text(0.01, 0.977, title, fontsize=16, weight='bold')
    fig.text(0.01, 0.960, sub, fontsize=10, color='#333')
    for name, v in S['meta']['coords']['grids_x'].items():
        if xlim[0] <= v <= xlim[1]:
            ax.plot([v, v], [ylim[0] + 0.3, ylim[1] - 0.35], color='#B0B0B0', lw=0.6, ls=(0, (6, 4)), zorder=0)
            ax.add_patch(Circle((v, ylim[1] - 0.2), 0.16, fc='white', ec='#666', lw=0.8, zorder=1))
            ax.text(v, ylim[1] - 0.2, name, ha='center', va='center', fontsize=8, zorder=2)
    for name, v in S['meta']['coords']['grids_y'].items():
        if ylim[0] <= v <= ylim[1]:
            ax.plot([xlim[0] + 0.35, xlim[1]], [v, v], color='#B0B0B0', lw=0.6, ls=(0, (6, 4)), zorder=0)
            ax.add_patch(Circle((xlim[0] + 0.2, v), 0.16, fc='white', ec='#666', lw=0.8, zorder=1))
            ax.text(xlim[0] + 0.2, v, name, ha='center', va='center', fontsize=8, zorder=2)
    if fl != 'MAI':
        cd.rooms(ax, fl)
        cd.walls(ax, fl, zcut)
        cd.columns(ax, fl)
        cd.stairs(ax, fl)
        cd.fixtures(ax, fl, hollow=True)
    cd.beams_above(ax, *beam_band)
    shafts(ax, fl)
    return fig, ax, tx


def old_cap(ax, fls):
    for it in CAP23['items']:
        if it.get('fl') in fls and it['kind'] in ('pipe', 'riser'):
            xs = [p[0] for p in it['pts']]
            ys = [p[1] for p in it['pts']]
            ax.plot(xs, ys, color=OLD, lw=0.9, ls=':', zorder=6)
            if it['id'] in ('cap-24', 'cap-16', 'cap-39', 'cap-13', 'cap-15', 'cap-44', 'cap-54', 'cap-61'):
                ax.text(xs[0] + 0.05, ys[0] - 0.12, it['id'], fontsize=5, color='#777', zorder=6)
        if it.get('fl') in fls and it['kind'] == 'box':
            b0, b1 = it['pts']
            ax.add_patch(Rectangle((b0[0], b0[1]), b1[0] - b0[0], b1[1] - b0[1], fc='none', ec=OLD, lw=0.8, ls=':', zorder=5))
            ax.text(b0[0] + 0.05, b0[1] + 0.05, it['label'][:20], fontsize=5, color='#777')


def inset(fig, rect, fl, xlim, ylim, title, zcut, beam_band, extra=None):
    ax = fig.add_axes(rect)
    ax.set_aspect('equal')
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color('#999')
    if fl != 'MAI':
        cd.rooms(ax, fl)
        cd.walls(ax, fl, zcut)
        cd.columns(ax, fl)
        cd.fixtures(ax, fl, hollow=True)
    cd.beams_above(ax, *beam_band)
    shafts(ax, fl)
    if extra:
        extra(ax)
    draw_items(ax, fl, fs=7.0, sep=(0.09, 0.055))
    ax.set_title(title, fontsize=9.5, loc='left')
    for t in ax.texts:
        t.set_clip_on(True)
    return ax


def save(fig, name):
    for a in fig.axes:
        for t in a.texts:
            if a.get_xlim() != (0.0, 1.0):
                t.set_clip_on(True)
    p = os.path.join(OUTD, name)
    fig.savefig(p, dpi=120)
    plt.close(fig)
    print('wrote', p)


def notes(tx, y, lines):
    tx.text(0.0, y, 'Ghi chú tầng', fontsize=9.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.022
    txt = '\n'.join('• ' + l for l in lines)
    tx.text(0.0, y, txt, fontsize=7.2, va='top', transform=tx.transAxes, linespacing=1.3)
    return y - 0.0145 * (txt.count('\n') + 1)


def draw_T2():
    fig, ax, tx = base('T2', 'CẤP NƯỚC T2 (đề xuất 24/11/2026) – căn A, căn B, văn phòng: ống chạy trong trần thả +6,50, xuống tường tới thiết bị',
                       'Nền site/scene.json. Ống lạnh +6,55 / nóng +6,60 (dưới đáy dầm +6,85 và dưới ống thoát T3 của khái niệm). '
                       'Nguồn: A qua S-AD (P2), B qua hộp K1 (P1), VP qua hộp K3 (P3) – từ ống góp có áp sau bơm tăng áp toàn nhà (chủ nhà 24/11).',
                       (-0.6, 9.2), (-10.6, 0.5), 4.5, (6.80, 7.15))
    draw_items(ax, 'T2')
    y = item_list(tx, 'T2')
    y = legend(tx, y)
    notes(tx, y, ['Bát sen B (mô hình) nằm trong hộp K1 mở rộng → vòi trộn dời sang tường trục A x 0,80 (Q-C3).',
                  'Bát sen VP nằm trong hộp K3 + dưới bình NL → dời sang vách x 8,0 (Q-C3).',
                  'Bình NL B dời +0,10 (y −9,53…−9,07) – khái niệm Q3.',
                  'Căn A: chậu bếp chỉ lạnh; chưa có máy giặt → tê chờ (?) trong trần WC A.',
                  'Lỗ xuống từ T3: C-A (0,34; −4,83), C-B (0,38; −9,52), C-VP (7,63; −9,66) (soát 24/11: C-B cũ nằm trong ống thông hơi TH1, C-A cũ chạm TH2). Ống nóng WC VP đi y −9,20 (không cắt T3E-RUA).'])
    inset(fig, [0.01, 0.02, 0.44, 0.28], 'T2', (-0.15, 6.85), (-5.15, -3.65), 'Phóng to: WC A + dải trần bếp A', 4.5, (6.80, 7.15))
    inset(fig, [0.46, 0.02, 0.33, 0.28], 'T2', (-0.15, 4.75), (-10.0, -7.85), 'Phóng to: WC B + bếp B', 4.5, (6.80, 7.15))
    inset(fig, [0.80, 0.02, 0.19, 0.28], 'T2', (6.55, 8.35), (-10.0, -7.15), 'Phóng to: WC VP', 4.5, (6.80, 7.15))
    save(fig, 'dx_cap_T2.png')


def draw_T3():
    fig, ax, tx = base('T3', 'CẤP NƯỚC T3 (đề xuất 24/11/2026) – căn D, E, G (bơm tăng áp toàn nhà trên mái); ống từ mái vào trần WC +9,80; bếp đi nổi sau tủ',
                       'Nền site/scene.json. Ống lạnh +10,00 / nóng +10,06 trong trần WC (đáy thép mái ≥ +10,59); đường đứt = thép / dầm trên. '
                       'Không ống nước trong hoặc trên phòng server T3-15. Vách ALC: chỉ rãnh đứng ≤ 30 mm.',
                       (-0.6, 11.6), (-10.6, 0.5), 8.6, (9.9, 11.4))
    srv = [r for r in S['rooms'] if r['ref'] == 'T3-15'][0]['poly']
    ax.add_patch(Polygon(srv, closed=True, fc='none', ec='#C0392B', hatch='\\\\', lw=0.8, alpha=0.5, zorder=3))
    ax.text(7.78, -6.6, 'SERVER\nkhông có ống nước', fontsize=7, color='#C0392B', ha='center', zorder=4)
    draw_items(ax, 'T3')
    y = item_list(tx, 'T3')
    y = legend(tx, y)
    notes(tx, y, ['C-E, C-G, C-VP xuống chung lỗ P3 vào trần WC E; C-G, C-VP xuyên vách T3-W14 sang WC G (Q-C6).',
                  'C-VP xuống hộp K3 (WC G) qua lõi đáy sê nô (7,63; −9,66) tới trần WC VP.',
                  'Hộp K1 góc PN E: CB Ø32, C-T1 Ø32, C-B Ø32 (+ TH Ø90, gas B của hệ khác).',
                  'S-AD (WC D, rộng tới x 0,38): C-A Ø32 (0,34; −4,83) xuống WC A + TH2 Ø60 (0,34; −4,735); C-D chỉ vào trần WC D; bình NL D dời +0,07 (soát 24/11).',
                  'Lavabo E trên vách giáp server: ống chỉ ở mặt vách phía WC (Q-C5).'])

    def srv_hatch(a):
        a.add_patch(Polygon(srv, closed=True, fc='none', ec='#C0392B', hatch='\\\\', lw=0.8, alpha=0.5, zorder=3))
    inset(fig, [0.01, 0.02, 0.40, 0.28], 'T3', (-0.15, 5.75), (-5.10, -3.35), 'Phóng to: WC D + bếp D (S-AD, P2)', 8.6, (9.9, 11.4))
    inset(fig, [0.42, 0.02, 0.57, 0.28], 'T3', (3.45, 11.05), (-10.0, -7.15), 'Phóng to: WC E + bếp E + WC G + bếp G (P3, K3)', 8.6,
          (9.9, 11.4), srv_hatch)
    save(fig, 'dx_cap_T3.png')


def draw_T1():
    fig, ax, tx = base('T1', 'CẤP NƯỚC – PHẦN NỐI Ở T1 (đề xuất 24/11/2026): bơm, ống CB / C1 cũ trong hộp K1, bình nóng lạnh WC1 mới',
                       'Nền site/scene.json. Nét chấm xám = ống cấp hiện trạng 2023 (mep/cap.json) giữ lại. Ống T1 nhà chủ không đổi, chỉ nối thêm.',
                       (-0.8, 9.0), (-10.6, 0.5), 1.0, (3.2, 3.55))
    old_cap(ax, ('T1', 'MONG'))
    draw_items(ax, 'T1')
    y = item_list(tx, 'T1')
    y = legend(tx, y)
    notes(tx, y, ['Giữ CB-D27 (cap-15/16/17) và C1-D34 (cap-24/25) nếu thử áp đạt; vị trí thực trong góc 1*/A phải dò.',
                  'Chủ nhà 24/11: T1 cũng qua bơm tăng áp toàn nhà – van giảm áp 1,0 bar trên mái sau ĐH-T1\n  (dx-cap-162) giữ mạng T1 ≤ 25 m.',
                  'Bơm 2023 phải đẩy ≥ 20 m @ 2 m³/h lên miệng bồn +13,30 (Q-C2).',
                  'Ống nóng cũ cap-39 (từ bình WC3 tầng 2) cắt ở +2,60, nối bình WC1 mới.',
                  'Van tổng T1 trên C1 ở trần WC1 (nắp thăm).'])
    inset(fig, [0.01, 0.02, 0.45, 0.28], 'T1', (-0.4, 4.6), (-10.0, -7.4), 'Phóng to: góc 1*/A – WC1, hộp K1, bơm, bể ngầm', 1.0,
          (3.2, 3.55), lambda a: old_cap(a, ('T1', 'MONG')))
    save(fig, 'dx_cap_T1.png')


def draw_MAI():
    fig, ax, tx = base('MAI', 'CẤP NƯỚC TRÊN MÁI (đề xuất 24/11/2026, chủ nhà chốt bơm toàn nhà) – bồn 1 500 L, bơm tăng áp TOÀN NHÀ + 1 ống góp có áp, 7 đồng hồ, ống tới P1 / P2 / P3',
                       'Nền site/scene.json: thép mái (nét đứt), giá bồn GB, giá dàn nóng GD-CN. Ống chạy trên mặt tấm (+0,10), kẹp vào thanh đan qua mạch tấm. '
                       'Mặt mái +10,95 (trục 1*) → +11,35 (trục 2).',
                       (-1.0, 7.6), (-10.5, -3.2), 11.0, (10.4, 11.5))
    # rack / equipment / tank outline
    for e in S['equipment']:
        for b in e.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#FAD7A0', ec='#935116', lw=0.4, alpha=0.6, zorder=3))
        if e.get('c'):
            cx, cy, z0, z1, r = e['c'][0]
            ax.add_patch(Circle((cx, cy), r, fc='#D6EAF8', ec='#1A5276', lw=1.0, alpha=0.7, zorder=4))
            ax.text(cx, cy + 0.15, 'BỒN 1 500 L\nđáy +11,50', fontsize=6.5, ha='center', zorder=5)
    for m in S['steel']:
        if m['fl'] == 'MAI' and m.get('role') == 'equipment stand':
            s, e = m['start'], m['end']
            if abs(s[0] - e[0]) < 1e-6 and abs(s[1] - e[1]) < 1e-6:
                ax.add_patch(Rectangle((s[0] - 0.05, s[1] - 0.05), 0.1, 0.1, fc='#2C3E66', zorder=6))
            else:
                ax.plot([s[0], e[0]], [s[1], e[1]], color='#2C3E66', lw=2.2, alpha=0.6, zorder=6)
    ax.add_patch(Rectangle((-0.40, -10.0), 0.20, 10.0, fc='#AED6F1', ec='#2E86C1', lw=0.6, zorder=2))
    ax.text(-0.52, -8.9, 'MANG-SAU', fontsize=6, rotation=90, color='#2E86C1')
    for p in C['roof_penetrations']:
        ax.add_patch(Circle(p['xy'], 0.09, fc='none', ec='#555', lw=0.6, ls=':', zorder=7))
        ax.text(p['xy'][0] - 0.25, p['xy'][1] - 0.22, p['id'] + ' (KN)', fontsize=5.5, color='#555', zorder=7)
    draw_items(ax, 'MAI')
    y = item_list(tx, 'MAI')
    y = legend(tx, y)
    cb_ = D['calc']['bom_tang_ap']
    kt_ = D['calc']['kiem_tra_ap_luc']['bang']
    vn_ = lambda v: f'{v:.1f}'.replace('.', ',')  # noqa: E731
    notes(tx, y, ['Chủ nhà 24/11 14:57Z "bơm tăng áp trên mái cho toàn nhà": bồn → van tổng + Y lọc → tê chia →\n  bơm biến tần 0,75 kW '
                  f'(Q {vn_(cb_["Q_m3h"])} m³/h, H ≥ {cb_["H_chon_m (+0,7 m Y lọc bẩn)"]} m, đặt 2,0 bar) → 1 ống góp có áp Ø50 → 7 đồng hồ\n  '
                  '(T1, B, A, VP DN25 + Ø32; D, E, G DN20 + Ø25).',
                  f'Bơm chạy: sen T3 {vn_(min(kt_[k]["sen_bom_chay_m"] for k in "DEG"))}–{vn_(max(kt_[k]["sen_bom_chay_m"] for k in "DEG"))} m, '
                  f'T2 {vn_(min(kt_[k]["sen_bom_chay_m"] for k in ("A", "B", "VP")))}–{vn_(max(kt_[k]["sen_bom_chay_m"] for k in ("A", "B", "VP")))} m, '
                  f'T1 {vn_(kt_["T1"]["sen_bom_chay_m"])} m (qua van giảm áp 1,0 bar dx-cap-162).',
                  'Bypass Ø50 + van 1 chiều lá lật: mất điện / bơm hỏng vẫn có nước tự chảy\n  (T1 đủ, T2 sát 3 m, T3 chỉ vòi thấp).',
                  'Hộp che bơm cách âm dx-cap-164 (x 2,15–2,85; y −7,05…−6,38), đế chống rung + khớp mềm;\n  phao chống cạn dx-cap-163 (+11,70). '
                  'Phao bơm cấp bật +12,20 (dự trữ khi mất điện).',
                  'Ống tràn Ø42 + xả cặn ra máng sau, đi ngang +11,20 vượt trên 3 ống cấp, thả tới +10,85 vào máng\n  (soát 24/11: bỏ ống tràn trùng của hệ thoát). CB trên mái x 0,235.',
                  'Cần thang leo mái cố định để đọc đồng hồ (Q-C1).'])

    def mai_ctx(a):
        for e in S['equipment']:
            for b in e.get('b', []):
                a.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#FAD7A0', ec='#935116', lw=0.4, alpha=0.6, zorder=3))
            if e.get('c'):
                cx, cy, z0, z1, r = e['c'][0]
                a.add_patch(Circle((cx, cy), r, fc='#D6EAF8', ec='#1A5276', lw=1.0, alpha=0.7, zorder=4))
        for m in S['steel']:
            if m['fl'] == 'MAI' and m.get('role') == 'equipment stand':
                s0, e0 = m['start'], m['end']
                if abs(s0[0] - e0[0]) < 1e-6 and abs(s0[1] - e0[1]) < 1e-6:
                    a.add_patch(Rectangle((s0[0] - 0.05, s0[1] - 0.05), 0.1, 0.1, fc='#2C3E66', zorder=6))
                else:
                    a.plot([s0[0], e0[0]], [s0[1], e0[1]], color='#2C3E66', lw=2.2, alpha=0.6, zorder=6)
        a.add_patch(Rectangle((-0.40, -10.0), 0.20, 10.0, fc='#AED6F1', ec='#2E86C1', lw=0.6, zorder=2))
    inset(fig, [0.01, 0.02, 0.40, 0.28], 'MAI', (-0.5, 3.05), (-8.8, -5.9), 'Phóng to: bồn + cụm đồng hồ CDH + bơm tăng áp toàn nhà + ống tràn',
          11.0, (10.4, 11.5), mai_ctx)
    inset(fig, [0.42, 0.02, 0.27, 0.28], 'MAI', (-0.5, 1.2), (-10.0, -8.6), 'Phóng to: P1 (góc 1*/A)', 11.0, (10.4, 11.5), mai_ctx)
    inset(fig, [0.70, 0.02, 0.29, 0.28], 'MAI', (5.6, 6.9), (-10.0, -9.1), 'Phóng to: P3 (trên WC E)', 11.0, (10.4, 11.5), mai_ctx)
    save(fig, 'dx_cap_MAI.png')


if __name__ == '__main__':
    os.makedirs(OUTD, exist_ok=True)
    draw_T1()
    draw_T2()
    draw_T3()
    draw_MAI()
