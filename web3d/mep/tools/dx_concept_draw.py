#!/usr/bin/env python3
"""dx_concept_draw.py - plans T1 / T2 / T3 / MAI of the MEP concept (mep/new_concept.json)
over the current model (site/scene.json). Output: mep/check/dx_concept_{T1,T2,T3,MAI}.png
Read-only on scene / concept."""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle, FancyBboxPatch  # noqa: E402
from matplotlib.lines import Line2D                  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
OUTD = os.path.join(MEP, 'check')
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(os.path.join(MEP, 'new_concept.json'), encoding='utf-8'))
THOAT = json.load(open(os.path.join(MEP, 'thoat.json'), encoding='utf-8'))
CAP = json.load(open(os.path.join(MEP, 'cap.json'), encoding='utf-8'))

COL = {'xi': '#8B4513', 'xam': '#E67E22', 'th': '#2E8B57', 'cap': '#1F77B4', 'cb': '#0B3C8C',
       'dien': '#D62728', 'gas': '#8E44AD', 'ngung': '#17BECF', 'mua': '#3498DB', 'old': '#7F7F7F',
       'shaft': '#F4D03F', 'ceil': '#F5CBA7', 'ceil2': '#D6EAF8'}
WET = {'toilet': 'X', 'basin': 'L', 'vanity': 'L', 'shower': 'S', 'shower_area': 'S', 'water_heater': 'NL',
       'sink': 'C', 'washer': 'G', 'ac_indoor': 'ĐH', 'ac_cassette': 'ĐH', 'hob': 'B'}
ZF = {'T1': 0.0, 'T2': 3.6, 'T3': 7.2}


def fmt(v):
    return f'{v:+.2f}'.replace('.', ',')


def new_ax(title, sub):
    fig = plt.figure(figsize=(26, 12.6), dpi=130)
    ax = fig.add_axes([0.015, 0.05, 0.705, 0.86])
    tx = fig.add_axes([0.725, 0.03, 0.27, 0.94])
    tx.axis('off')
    ax.set_aspect('equal')
    ax.set_xlim(-2.7, 21.7)
    ax.set_ylim(-12.0, 1.7)
    ax.axis('off')
    fig.text(0.015, 0.965, title, fontsize=17, weight='bold')
    fig.text(0.015, 0.935, sub, fontsize=10.5, color='#333')
    return fig, ax, tx


def grids(ax):
    for name, v in S['meta']['coords']['grids_x'].items():
        ax.plot([v, v], [-11.2, 1.0], color='#B0B0B0', lw=0.6, ls=(0, (6, 4)), zorder=0)
        ax.add_patch(Circle((v, 1.3), 0.28, fc='white', ec='#666', lw=0.8, zorder=1))
        ax.text(v, 1.3, name, ha='center', va='center', fontsize=8.5, zorder=2)
    for name, v in S['meta']['coords']['grids_y'].items():
        ax.plot([-2.2, 21.0], [v, v], color='#B0B0B0', lw=0.6, ls=(0, (6, 4)), zorder=0)
        ax.add_patch(Circle((-2.45, v), 0.28, fc='white', ec='#666', lw=0.8, zorder=1))
        ax.text(-2.45, v, name, ha='center', va='center', fontsize=8.5, zorder=2)
    ax.annotate('', xy=(20.9, -11.6), xytext=(19.9, -11.6), arrowprops=dict(arrowstyle='->', lw=1.2))
    ax.text(20.0, -11.35, 'ra đường (Nam)', fontsize=7.5)
    ax.text(-2.2, -11.75, 'x: trục 1* → 5 (m) · y: trục C → A · cao độ tuyệt đối (T1 ±0,00)', fontsize=7.5, color='#555')


def rooms(ax, fl, label=True, alpha=0.30):
    for r in S['rooms']:
        if r['fl'] != fl:
            continue
        ax.add_patch(Polygon(r['poly'], closed=True, fc=r.get('col', '#eee'), ec='none', alpha=alpha, zorder=1))
        if label:
            lp = r.get('lp') or [sum(p[0] for p in r['poly']) / len(r['poly']), sum(p[1] for p in r['poly']) / len(r['poly'])]
            nm = r['name'].split('–')[0].split('(')[0].strip()
            ax.text(lp[0], lp[1], f"{r['ref']}\n{nm[:22]}", ha='center', va='center', fontsize=6.2, color='#555', zorder=3)


def walls(ax, fl, zcut, color='#4D4D4D', alpha=1.0):
    for w in S['walls']:
        if w['fl'] != fl:
            continue
        glass = w.get('mat', '').startswith('glass')
        for h in w.get('h', []):
            a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
            if not (min(zb0, zb1) - 0.01 <= zcut <= max(zt0, zt1) + 0.01):
                continue
            if a == 0:
                x0, x1, y0, y1 = s0, s1, p0, p1
            else:
                x0, x1, y0, y1 = p0, p1, s0, s1
            fc = '#9FD4EA' if glass else ('#C8B88A' if w.get('mat') == 'pipe_box' else color)
            ax.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0), fc=fc, ec='none',
                                   alpha=alpha, zorder=4))


def columns(ax, fl):
    for c in S['columns']:
        if c['fl'] != fl:
            continue
        for b in c.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#222', ec='none', zorder=5))
    for m in S['steel']:
        if m['fl'] == fl and m.get('role') == 'column':
            s = m['start']
            w = (m.get('bh') or [100, 100])[0] / 2000.0
            ax.add_patch(Rectangle((s[0] - w, s[1] - w), 2 * w, 2 * w, fc='#2C3E66', ec='none', zorder=5))


def beams_above(ax, zlo, zhi, label=False):
    for b in S['beams']:
        for bb in b.get('b', []):
            if bb[5] > zlo and bb[2] < zhi:
                ax.add_patch(Rectangle((bb[0], bb[1]), bb[3] - bb[0], bb[4] - bb[1], fc='none', ec='#9A9A9A', lw=0.7,
                                       ls=(0, (3, 2)), zorder=2))
                if label:
                    ax.text((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, b['ref'].split('-', 1)[-1], fontsize=5, color='#999',
                            ha='center', va='center', zorder=2)
    for m in S['steel']:
        if m.get('role') == 'column':
            continue
        s, e = m['start'], m['end']
        zc = (s[2] + e[2]) / 2
        if zlo - 0.15 < zc < zhi + 0.15:
            ax.plot([s[0], e[0]], [s[1], e[1]], color='#7D8CA3', lw=1.0, ls=(0, (2, 2)), zorder=2)


def fixtures(ax, fl, hollow=False):
    for f in S['furniture']:
        if f['fl'] != fl or f.get('type') not in WET:
            continue
        for b in f.get('b', []):
            if hollow:
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='none', ec='#7F8C8D', lw=0.7, ls=':', zorder=6))
            else:
                fc = '#D5F5E3' if f['type'].startswith('ac') else '#FDFEFE'
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=fc, ec='#566573', lw=0.6, zorder=6))
                ax.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, WET[f['type']], fontsize=5.2, ha='center', va='center',
                        color='#2C3E50', zorder=7)


def stairs(ax, fl):
    for st in S['stairs']:
        if st['fl'] != fl:
            continue
        for pr in st.get('ps', []):
            ax.add_patch(Polygon(pr['o'], closed=True, fc='#EAEDED', ec='#AAB7B8', lw=0.5, zorder=3))


def route(ax, pts, sys, lw=None, ls='-', z=8, label=None, lab_at=0.5, fs=6.5, arrow=False):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    style = {'xi': dict(lw=2.6), 'xam': dict(lw=2.0), 'th': dict(lw=1.4, ls=(0, (4, 2))), 'cap': dict(lw=1.6),
             'cb': dict(lw=1.6, ls=(0, (6, 2))), 'dien': dict(lw=1.6, ls=(0, (8, 2, 2, 2))), 'gas': dict(lw=1.5, ls=(0, (5, 2))),
             'ngung': dict(lw=1.1, ls=':'), 'mua': dict(lw=1.8, ls=(0, (7, 2, 1, 2))), 'old': dict(lw=1.0, ls=':')}[sys]
    if lw:
        style['lw'] = lw
    if ls != '-':
        style['ls'] = ls
    ax.plot(xs, ys, color=COL[sys], zorder=z, solid_capstyle='round', **style)
    if arrow and len(pts) > 1:
        ax.annotate('', xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
                    arrowprops=dict(arrowstyle='-|>', color=COL[sys], lw=1.2, mutation_scale=9), zorder=z)
    if label:
        i = max(0, min(len(pts) - 2, int((len(pts) - 1) * lab_at)))
        mx, my = (xs[i] + xs[i + 1]) / 2, (ys[i] + ys[i + 1]) / 2
        ax.text(mx, my, label, fontsize=fs, color=COL[sys], zorder=z + 1, ha='center', va='center',
                bbox=dict(fc='white', ec='none', alpha=0.85, pad=0.4))


def tag(ax, x, y, text, color='#111', fs=6.8, dx=0.0, dy=0.0, z=12, ha='center', weight='normal', box=True):
    ax.text(x + dx, y + dy, text, fontsize=fs, color=color, ha=ha, va='center', zorder=z, weight=weight,
            bbox=dict(fc='white', ec=color if box else 'none', lw=0.5, alpha=0.9, pad=0.6, boxstyle='round,pad=0.25') if box else None)


def shaft_box(ax, b, sid, sub='', dx=0.0, dy=0.0, fc=None):
    ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc=fc or COL['shaft'], ec='black', lw=1.1, zorder=9))
    tag(ax, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, sid + (('\n' + sub) if sub else ''), color='black', fs=7.2,
        dx=dx, dy=dy, weight='bold')


def zone(ax, poly, fc, text=None, fs=6.0, hatch='////', tx=None):
    ax.add_patch(Polygon(poly, closed=True, fc=fc, ec='#D4AC0D', lw=0.5, alpha=0.30, hatch=hatch, zorder=2))
    if text:
        cx = sum(p[0] for p in poly) / len(poly) if tx is None else tx[0]
        cy = sum(p[1] for p in poly) / len(poly) if tx is None else tx[1]
        ax.text(cx, cy, text, fontsize=fs, color='#935116', ha='center', va='center', zorder=3, style='italic')


def rect_poly(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def core(ax, xy, d, color, lab=None, fs=5.5):
    ax.add_patch(Circle(xy, max(d / 2000.0, 0.05), fc='white', ec=color, lw=1.2, zorder=11))
    ax.plot([xy[0] - 0.04, xy[0] + 0.04], [xy[1] - 0.04, xy[1] + 0.04], color=color, lw=0.8, zorder=12)
    if lab:
        ax.text(xy[0] + 0.09, xy[1] + 0.09, lab, fontsize=fs, color=color, zorder=12)


def board(ax, b, fs=6.8, dx=0.0, dy=0.32):
    x, y = b['pos'][0], b['pos'][1]
    ax.add_patch(Rectangle((x - 0.13, y - 0.09), 0.26, 0.18, fc=COL['dien'], ec='black', lw=0.6, zorder=13))
    tag(ax, x, y, b['id'], color=COL['dien'], fs=fs, dx=dx, dy=dy, weight='bold')


def el_sym(ax, pts, kind):
    for p in pts:
        if kind == 'EL':
            ax.add_patch(Circle(p, 0.11, fc='#FDEBD0', ec='#C0392B', lw=0.8, zorder=12))
            ax.plot([p[0] - 0.08, p[0] + 0.08], [p[1], p[1]], color='#C0392B', lw=0.7, zorder=13)
        else:
            ax.add_patch(Rectangle((p[0] - 0.17, p[1] - 0.08), 0.34, 0.16, fc='#27AE60', ec='black', lw=0.5, zorder=12))
            ax.text(p[0], p[1], 'EXIT', fontsize=4.3, color='white', ha='center', va='center', zorder=13, weight='bold')


def panel(tx, blocks):
    y = 0.995
    for kind, text in blocks:
        if kind == 'h':
            tx.text(0.0, y, text, fontsize=10.5, weight='bold', va='top', transform=tx.transAxes)
            y -= 0.026
        elif kind == 'p':
            lines = text.split('\n')
            tx.text(0.0, y, text, fontsize=8.2, va='top', transform=tx.transAxes, linespacing=1.25)
            y -= 0.0142 * len(lines) + 0.010
        elif kind == 'gap':
            y -= 0.01
    return y


def legend(tx, y, items):
    tx.text(0.0, y, 'Chú giải', fontsize=10.5, weight='bold', va='top', transform=tx.transAxes)
    y -= 0.027
    for it in items:
        sys, text = it
        if sys == 'shaft':
            tx.add_patch(Rectangle((0.0, y - 0.008), 0.07, 0.014, fc=COL['shaft'], ec='black', lw=0.8, transform=tx.transAxes))
        elif sys == 'ceil':
            tx.add_patch(Rectangle((0.0, y - 0.008), 0.07, 0.014, fc=COL['ceil'], ec='#B9770E', hatch='////', lw=0.5,
                                   transform=tx.transAxes, alpha=0.6))
        elif sys == 'core':
            tx.add_patch(Circle((0.035, y), 0.006, fc='white', ec='#8B4513', lw=1.0, transform=tx.transAxes))
        elif sys == 'board':
            tx.add_patch(Rectangle((0.02, y - 0.006), 0.03, 0.012, fc=COL['dien'], ec='black', lw=0.5, transform=tx.transAxes))
        elif sys == 'EL':
            tx.add_patch(Circle((0.035, y), 0.006, fc='#FDEBD0', ec='#C0392B', lw=0.8, transform=tx.transAxes))
        elif sys == 'EXIT':
            tx.add_patch(Rectangle((0.015, y - 0.006), 0.04, 0.012, fc='#27AE60', ec='black', lw=0.5, transform=tx.transAxes))
        elif sys == 'meter':
            tx.plot([0.035], [y], marker='D', ms=5, color=COL['cap'], transform=tx.transAxes)
        else:
            st = {'xi': dict(lw=2.6), 'xam': dict(lw=2.0), 'th': dict(lw=1.4, ls=(0, (4, 2))), 'cap': dict(lw=1.6),
                  'cb': dict(lw=1.6, ls=(0, (6, 2))), 'dien': dict(lw=1.6, ls=(0, (8, 2, 2, 2))), 'gas': dict(lw=1.5, ls=(0, (5, 2))),
                  'ngung': dict(lw=1.1, ls=':'), 'mua': dict(lw=1.8, ls=(0, (7, 2, 1, 2))), 'old': dict(lw=1.0, ls=':')}[sys]
            tx.add_line(Line2D([0.0, 0.07], [y, y], color=COL[sys], transform=tx.transAxes, **st))
        tx.text(0.085, y, text, fontsize=8, va='center', transform=tx.transAxes)
        y -= 0.0205
    return y


def coll(cid):
    return next(c for c in C['drainage']['collectors'] if c['id'] == cid)


def endz(ax, c, which=-1, dx=0.1, dy=0.12):
    p = c['pts'][which]
    ax.text(p[0] + dx, p[1] + dy, fmt(p[2]), fontsize=5.6, color=COL['xi' if c['sys'] == 'xi' else 'xam'], zorder=12)


def shaft(sid):
    return next(s for s in C['shafts'] if s['id'] == sid)


def board_by(bid):
    return next(b for b in C['electrical']['boards'] if b['id'] == bid)


def save(fig, name):
    p = os.path.join(OUTD, name)
    fig.savefig(p, dpi=130)
    plt.close(fig)
    print('wrote', p)


SC = {c['id']: c for c in C['electrical']['pccc']['emergency_lights']['circuits']}
ER = {r['id']: r for r in C['electrical']['risers_routes']}
GR = {r['id']: r for r in C['aircon']['routes']}


# =========================================================================== T1
def draw_T1():
    fig, ax, tx = new_ax('MẶT BẰNG T1 – khái niệm MEP mới: ống góp trần T1 về trục K1 (góc 1*/A, WC1), ống ngầm, tủ điện cổng',
                         'Đề xuất 24/11/2026 – chủ nhà chốt: toàn bộ thoát nước T2 xuống trục chỗ WC1. Nền: site/scene.json (17/11). Trần T1 = sàn T2 (+3,50), đáy dầm +3,25.')
    grids(ax)
    # site context
    lot = S['site_info']['lot']
    ax.add_patch(Polygon(lot, closed=True, fc='none', ec='#27AE60', lw=1.0, ls='--', zorder=1))
    for g in S['site_info']['gates']:
        ax.plot([g['x'], g['x']], g['y'], color='#6E2C00', lw=3.2, zorder=6)
        ax.text(g['x'] + 0.15, sum(g['y']) / 2, g['id'], fontsize=6, rotation=90, va='center', color='#6E2C00')
    rooms(ax, 'T1')
    beams_above(ax, 3.20, 3.55)
    walls(ax, 'T1', 1.0)
    columns(ax, 'T1')
    stairs(ax, 'T1')
    fixtures(ax, 'T1')
    fixtures(ax, 'T2', hollow=True)
    # existing 2023 drainage objects
    for it in THOAT['items']:
        if it['kind'] == 'box' and it['fl'] in ('MONG', 'SITE'):
            (x0, y0, _), (x1, y1, _) = it['pts']
            fc = {'MONG': '#D7DBDD', 'SITE': '#AED6F1'}[it['fl']]
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec='#566573', lw=0.8, alpha=0.6, zorder=2))
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, it['label'].replace(' – SL: 01CK', '').replace('M.B ', ''), fontsize=5.8,
                    ha='center', va='center', color='#34495E', zorder=3, rotation=90 if (y1 - y0) > 1.8 * (x1 - x0) else 0)
    for it in THOAT['items']:
        if it['kind'] == 'pipe' and it['id'] in ('thoat-13', 'thoat-14'):
            route(ax, it['pts'], 'old')
    ax.text(-1.45, -3.1, 'D140 / ø90 ra mương\n(hiện hữu, giữ)', fontsize=5.6, color='#566573', ha='center')
    # water tank + pump (existing)
    for it in CAP['items']:
        if it['id'] == 'cap-11':
            (x0, y0, _), (x1, y1, _) = it['pts']
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='#D6EAF8', ec='#1F77B4', lw=0.8, alpha=0.7, zorder=2))
            ax.text((x0 + x1) / 2, y0 + 0.25, 'bể nước ngầm (giữ)\nlòng 1,7×1,4×1,2', fontsize=5.5, ha='center', color='#1F77B4', zorder=3)
        if it['id'] in ('cap-4',):
            route(ax, it['pts'], 'cap', lw=1.0, ls=':')
    pmp = C['water_supply']['pump']['pos']
    ax.plot(pmp[0], pmp[1], marker='o', ms=7, mfc='white', mec=COL['cb'], zorder=12)
    tag(ax, pmp[0], pmp[1], 'BƠM cấp (giữ)\nH ≥ 20 m', color=COL['cb'], fs=5.8, dx=1.05, dy=0.32)
    route(ax, C['water_supply']['risers']['CB']['pts'][:3], 'cb')
    ax.plot(20.775, -9.66, marker='D', ms=5, color=COL['cap'], zorder=12)
    tag(ax, 20.775, -9.66, 'ĐH tổng\nDAWACO', color=COL['cap'], fs=5.6, dx=0.0, dy=-0.55)
    # service ceilings +2,80
    zone(ax, rect_poly(2.87, -9.80, 6.875, -9.15), COL['ceil'])
    zone(ax, rect_poly(6.40, -8.20, 6.875, -4.00), COL['ceil'])
    zone(ax, rect_poly(6.875, -9.80, 7.60, -7.40), COL['ceil'])
    zone(ax, rect_poly(0.15, -8.10, 0.80, -5.00), COL['ceil'])
    for ref in ('T1-07', 'T1-09'):
        r = next(r for r in S['rooms'] if r['ref'] == ref)
        zone(ax, r['poly'], COL['ceil'])
    tag(ax, 4.6, -10.55, 'trần thả +2,80 (khu dịch vụ, không trên phòng ngủ)', color='#935116', fs=6.3, box=False)
    # T2 slab cores
    for c in C['drainage']['slab_cores']['T2_slab_into_T1_ceiling']:
        core(ax, c['xy'], c['d'], COL['xi'] if c['d'] >= 110 else COL['xam'])
    # collectors
    for cid, lab, la in (('C-A-XI', 'C-A xí Ø110', 0.62), ('C-A-RUA', 'C-A xám Ø90', 0.30), ('BR-BEP-A', 'nhánh bếp A Ø60', 0.45),
                         ('C-1-XI', 'C-1* xí Ø110', 0.92), ('C-1-RUA', 'C-1* xám Ø90', 0.25)):
        c = coll(cid)
        route(ax, c['pts'], c['sys'], label=lab, lab_at=la, arrow=True)
        endz(ax, c, 0, dx=0.1, dy=0.14)
    endz(ax, coll('C-A-XI'), -1, dx=0.25, dy=0.22)
    endz(ax, coll('C-1-RUA'), -1, dx=0.25, dy=0.45)
    for cid in ('NGAM-XI', 'NGAM-RUA'):
        c = coll(cid)
        route(ax, c['pts'], c['sys'], ls=(0, (2, 1.5)), lw=1.8, arrow=True)
    tag(ax, 1.25, -6.75, 'ngầm Ø110\n→ hầm tự hoại', color=COL['xi'], fs=5.6)
    tag(ax, 2.18, -8.45, 'ngầm Ø90\n→ hố ga', color=COL['xam'], fs=5.6)
    # shafts
    k1 = shaft('K1')
    shaft_box(ax, k1['boxes']['T1']['box'], 'K1', 'TP Ø110 · TB Ø90\nTH Ø90 · CB · C', dx=-1.15, dy=-0.85)
    k3 = shaft('K3')
    b = k3['boxes']['T1']['box']
    ax.add_patch(Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc='none', ec='black', lw=1.1, ls='--', hatch='xx', zorder=9))
    tag(ax, (b[0] + b[2]) / 2, b[1], 'K3 – ống rơi E, G\n(chỉ hộp trần, không xuống đất)', color='black', fs=6.2, dy=-0.55)
    k2 = shaft('K2')
    ax.add_patch(Rectangle((0.15, -4.24), 0.45, 0.25, fc='none', ec='black', lw=1.1, ls='--', hatch='xx', zorder=9))
    tag(ax, 0.38, -3.65, 'K2 – ống rơi D (từ WC A)\nrẽ ngang ở trần +3,1 – BỎ hộp T1-N08', color='black', fs=6.2, dx=1.65, dy=0.2)
    # electrical
    for bid in ('TCT', 'TĐT-T1'):
        board(ax, board_by(bid), dy=0.36)
    route(ax, ER['E-SUB']['pts'][:4], 'dien', label='cáp 3P 4×25+E16 ngầm → trục ngoài', lab_at=0.55)
    route(ax, ER['E-T1']['pts'], 'dien', label='cáp nhà chủ 2×16+E16', lab_at=0.3)
    route(ax, ER['E-SAC']['pts'], 'dien')
    tag(ax, 15.6, -5.6, 'ổ sạc xe ĐC-20\n(vị trí chờ chốt)', color=COL['dien'], fs=5.6, dx=0.0, dy=-0.5)
    rn = shaft('R-NGOAI')
    ax.add_patch(Circle((rn['x'], rn['y']), 0.13, fc=COL['dien'], ec='black', zorder=12))
    tag(ax, rn['x'], rn['y'], 'R-NGOAI\ntrục cáp ngoài ↑ T2, T3', color=COL['dien'], fs=6, dx=1.35, dy=0.45)
    el_sym(ax, SC['SC-THANG']['EL'], 'EL')
    el_sym(ax, SC['SC-THANG']['EXIT'], 'EXIT')
    # rain at ground
    for rf in C['rain']['roofs']:
        for dp in rf['downpipes']:
            ax.add_patch(Circle(dp['pos'], 0.12, fc=COL['mua'], ec='black', lw=0.6, zorder=12))
            ax.text(dp['pos'][0] + 0.18, dp['pos'][1] - 0.18, dp['id'], fontsize=5.6, color=COL['mua'], zorder=12)
    route(ax, [[-0.30, -0.40], [-0.85, -0.95]], 'mua', arrow=True)
    route(ax, [[-0.30, -9.60], [-0.55, -9.60], [-0.85, -8.30]], 'mua', arrow=True)
    route(ax, [[9.31, -0.30], [11.30, -0.25], [11.40, -0.60]], 'mua', arrow=True, label='DP-D nối dài trên mái kính', lab_at=0.3, fs=5.5)
    route(ax, [[16.325, -9.805], [16.6, -10.3], [20.4, -10.3]], 'mua', arrow=True)
    route(ax, [[16.325, -4.05], [16.6, -4.6], [16.6, -10.3]], 'mua')
    tag(ax, 19.0, -10.75, 'mưa sân trước → hố thu → cống khu đô thị (xin đấu nối)', color=COL['mua'], fs=5.8, box=False)
    tm4a = [15.161, -9.904]
    ax.add_patch(Circle(tm4a, 0.07, fc='white', ec=COL['mua'], lw=1.0, zorder=12))
    ax.text(14.2, -10.45, 'TM 4/A cũ: giữ (lối đi T2 + ban công T3)', fontsize=5.6, color=COL['mua'])
    # panel
    kh = C['key_heights']
    y = panel(tx, [
        ('h', 'Quyết định ở tầng 1'),
        ('p', '• Chỉ 1 điểm xuống đất: trục K1 (góc 1*/A trong WC1).\n'
              '  Hộp K1 0,60 × 0,30 ở góc khu sen WC1.\n'
              '• Thay ống trong K1: TP1 D90 → Ø110, TB1 D60 → Ø90,\n'
              '  TH D42 → Ø90 (lên mái mới). Ống ngầm: xí Ø110 → hầm\n'
              '  tự hoại (≈ 1,9 m), xám Ø90 → hố ga (≈ 4,6 m).\n'
              '• 2 ống góp trần T1 (xí + xám, dốc 2 %):\n'
              '  C-A dọc trục A từ hộp K3 (góc 2/A) ≈ 6,6 m;\n'
              '  C-1* dọc trục 1* từ ống rơi K2 (giặt–sấy) ≈ 5,6 m;\n'
              '  nhánh bếp A Ø60 dọc hành lang sát tường trục 2.\n'
              '• Ống luồn DƯỚI dầm (đỉnh ống < +3,25), không khoan\n'
              '  dầm; trần thả +2,80 chỉ ở WC1, bếp, giặt–sấy, sân sau,\n'
              '  dải hành lang + dải phòng ăn sát tường trục 2.\n'
              '  KHÔNG đi trên PN1, PN2, PN3.\n'
              '• Bỏ hộp T1-N08 (ống đứng A+D qua giặt–sấy).\n'
              '• Bể ngầm + bơm giữ; ống CB Ø32 lên bồn qua K1.\n'
              '• Tủ TCT ở trụ cổng: công tơ EVN 3 pha, MCCB 3P 100A,\n'
              '  ra T1 (2P 63A) + cáp 3 pha cho thuê lên TĐ-KT (T3)\n'
              '  qua trục ngoài R-NGOAI ở góc mép sàn (15,95; −4,20).'),
        ('h', 'Cao độ chính'),
        ('p', f'sàn T1 ±0,00 · đáy dầm T2 +3,25 · mặt dưới sàn +3,50\n'
              f'ống góp: đáy ống đầu +3,06…+3,13 → tại K1 +2,93…+3,01\n'
              f'trần thả khu ống +2,80 · ống ngầm −0,35…−0,45\n'
              f'hầm tự hoại: x 0,20–1,70 × y −8,40…−5,20 (giữ, ≈ 2,7 m³)'),
    ])
    legend(tx, y - 0.01, [('xi', 'nước đen (xí) – trần T1'), ('xam', 'nước xám – trần T1'), ('old', 'ống hiện hữu giữ'),
                          ('core', 'lỗ khoan sàn T2 (thiết bị T2 nét chấm)'), ('shaft', 'trục / hộp kỹ thuật'),
                          ('ceil', 'trần thả +2,80'), ('cb', 'ống bơm lên bồn (CB)'), ('cap', 'cấp nước'),
                          ('dien', 'cáp điện'), ('board', 'tủ điện'), ('mua', 'thoát mưa (ống đứng ●)'),
                          ('EL', 'đèn sự cố (PCCC ĐC-12)'), ('EXIT', 'biển EXIT')])
    save(fig, 'dx_concept_T1.png')


# =========================================================================== T2
def draw_T2():
    fig, ax, tx = new_ax('MẶT BẰNG T2 – thiết bị T2 xả xuống trần T1; ống rơi T3 qua hộp K2 (WC A), K3 (WC VP); tủ căn A, B, VP',
                         'Đề xuất 24/11/2026. Nền: site/scene.json. Trần T2 = sàn mái cũ +7,10 (đáy dầm +6,85); trần thả +6,50 chỉ nơi có ống T3; trần VP +6,60.')
    grids(ax)
    rooms(ax, 'T2')
    beams_above(ax, 6.80, 7.15)
    walls(ax, 'T2', 4.6)
    columns(ax, 'T2')
    stairs(ax, 'T2')
    fixtures(ax, 'T2')
    fixtures(ax, 'T3', hollow=True)
    zone(ax, next(r for r in S['rooms'] if r['ref'] == 'T2-04')['poly'], COL['ceil'])
    zone(ax, rect_poly(2.85, -4.97, 6.67, -4.55), COL['ceil'])
    zone(ax, rect_poly(3.60, -9.80, 6.70, -8.30), COL['ceil'])
    zone(ax, next(r for r in S['rooms'] if r['ref'] == 'T2-11')['poly'], COL['ceil'])
    tag(ax, 4.6, -10.55, 'trần thả +6,50 (ống T3) – WC A, dải bếp A, bếp B, WC VP', color='#935116', fs=6.3, box=False)
    for c in C['drainage']['slab_cores']['T3_slab_into_T2_ceiling']:
        col = COL['xi'] if c['d'] >= 110 and 'điện' not in c['fix'] else COL['xam']
        if 'điện' in c['fix']:
            col = COL['dien']
        if 'gas' in c['fix']:
            col = COL['gas']
        if 'cấp' in c['fix']:
            col = COL['cap']
        if 'thông hơi' in c['fix']:
            col = COL['th']
        core(ax, c['xy'], c['d'], col)
    for c in C['drainage']['slab_cores']['T2_slab_into_T1_ceiling']:
        ax.plot(c['xy'][0], c['xy'][1], marker='v', ms=4.5, color=COL['xi'] if c['d'] >= 110 else COL['xam'], zorder=12)
    for cid, lab, la in (('T3D-XI', '', 0.5), ('T3D-RUA', 'xám D Ø90 (trần +6,50)', 0.35), ('T3E-XI', 'xí E', 0.3),
                         ('T3E-RUA', 'xám E Ø90', 0.4), ('T3G-BEP', 'xám bếp G Ø90 (trần VP)', 0.4), ('T3G-XI', '', 0.5),
                         ('T3G-RUA', '', 0.5), ('T3G-LAV', '', 0.5)):
        c = coll(cid)
        route(ax, c['pts'], c['sys'], label=lab or None, lab_at=la, arrow=True)
    # vent K3 offset to G WC
    route(ax, [[7.10, -9.63], [7.50, -9.64]], 'th')
    route(ax, [[0.37, -4.12], [0.25, -4.80]], 'th')
    k1, k2, k3 = shaft('K1'), shaft('K2'), shaft('K3')
    shaft_box(ax, k1['boxes']['T2']['box'], 'K1', 'TH · CB · C-T1\nC-B · gas B', dx=-1.0, dy=-0.95)
    shaft_box(ax, k2['boxes']['T2']['box'], 'K2', 'rơi D: xí + xám\nTH · C-A · gas A', dx=-1.05, dy=0.75)
    shaft_box(ax, k3['boxes']['T2']['box'], 'K3', 'rơi E+G: xí + xám\nTH', dx=0.0, dy=-0.95)
    kd = shaft('K-DIEN')
    ax.add_patch(Circle((kd['x'], kd['y']), 0.09, fc=COL['dien'], ec='black', zorder=12))
    tag(ax, kd['x'], kd['y'], 'K-DIEN ↓ từ TĐ-KT', color=COL['dien'], fs=6, dx=-1.1, dy=-0.35)
    for bid in ('DB-A', 'DB-B', 'DB-VP'):
        board(ax, board_by(bid))
    for rid in ('E-T2', 'E-T2b', 'E-T2c'):
        route(ax, ER[rid]['pts'], 'dien')
    rn = shaft('R-NGOAI')
    ax.add_patch(Circle((rn['x'], rn['y']), 0.13, fc=COL['dien'], ec='black', zorder=12))
    tag(ax, rn['x'], rn['y'], 'R-NGOAI\n(cáp 3P lên T3)', color=COL['dien'], fs=6, dx=1.25, dy=0.35)
    # AC
    for u in C['aircon']['indoor']:
        if 5.0 < u['pos'][2] < 7.0:
            tag(ax, u['pos'][0], u['pos'][1], f"{u['id'].replace('-ML', '')}\n{u['btu'] // 1000}k", color=COL['gas'], fs=5.6,
                dx=0.0, dy=0.42 if 'ngu' in u['id'] else -0.42)
    for rid, lab in (('G-A', 'gas A → K2'), ('G-B', 'gas B → K1'), ('G-VP', 'gas VP → hành lang T3')):
        pts = [p for p in GR[rid]['pts'] if p[2] < 7.2]
        route(ax, pts, 'gas', label=lab, lab_at=0.5, fs=5.8)
    # water risers into units
    for (x, y, lab) in ((0.30, -9.62, 'C-B'), (0.48, -4.05, 'C-A'), (7.63, -9.66, 'C-VP')):
        ax.plot(x, y, marker='o', ms=4, color=COL['cap'], zorder=13)
    tag(ax, 7.63, -9.66, 'C-VP ↓ từ WC G', color=COL['cap'], fs=5.6, dx=0.9, dy=-0.35)
    el_sym(ax, SC['SC-T2']['EL'], 'EL')
    el_sym(ax, SC['SC-T2']['EXIT'], 'EXIT')
    ax.add_patch(Circle((15.161, -9.904), 0.08, fc=COL['mua'], ec='black', lw=0.5, zorder=12))
    tag(ax, 15.161, -9.904, 'phễu + TM 4/A cũ', color=COL['mua'], fs=5.6, dx=0.0, dy=-0.4)
    y = panel(tx, [
        ('h', 'Quyết định ở tầng 2'),
        ('p', '• Thiết bị T2 (WC A, B, VP; bếp A, B; máy giặt B):\n'
              '  khoan sàn ngay dưới thiết bị (▼), ống chạy trần T1\n'
              '  về K1. KHÔNG có ống đứng T2 nào khác xuống đất.\n'
              '• Lavabo A dời lỗ về x ≤ 1,60 (không trên PN3 T1);\n'
              '  bếp B, máy giặt B khoan tấm ALC lấp ô thang cũ\n'
              '  (theo NSX, tránh OT1/OT2/OT3).\n'
              '• K2 = hộp HG-AD trong WC A (mở 0,45 × 0,25):\n'
              '  ống rơi xí + xám của căn D, TH, cấp A, gas A.\n'
              '• K3 = hộp mới 0,50 × 0,32 góc 2/A trong WC VP\n'
              '  (chỗ ống C1-D34 + TM-D60 cũ): ống rơi E + G.\n'
              '• K1 = HG-BE mở 0,45 × 0,30 (dời bình NL B ≈ 0,1 m).\n'
              '• Ống T3 chạy trong trần thả +6,50, luồn dưới dầm\n'
              '  (đáy +6,85) – không qua PN A, PN B.\n'
              '• Điện: DB-A, DB-B, DB-VP cạnh cửa (h 1,5 m), cáp từ\n'
              '  TĐ-KT (T3) xuống qua ống chờ K-DIEN.\n'
              '• Gas: A → K2, B → K1 (lên mái), VP → hành lang T3.\n'
              '• Nước ngưng: về phễu/xi phông trong chính căn.'),
        ('h', 'Cao độ chính'),
        ('p', 'sàn T2 +3,60 · đáy dầm T3 +6,85 · mặt dưới sàn T3 +7,10\n'
              'trần thả +6,50 (nơi có ống T3) · trần VP +6,60\n'
              'ống T3 trong trần: đáy +6,63…+6,80 · đầu sen T2 +5,60'),
    ])
    legend(tx, y - 0.01, [('xi', 'xí T3 trong trần T2'), ('xam', 'xám T3 trong trần T2'), ('th', 'thông hơi'),
                          ('core', 'lỗ khoan sàn T3 (thiết bị T3 nét chấm)'), ('shaft', 'hộp kỹ thuật'),
                          ('ceil', 'trần thả +6,50'), ('dien', 'cáp điện'), ('board', 'tủ điện căn'), ('gas', 'ống gas điều hòa'),
                          ('cap', 'cấp nước xuống từ mái'), ('EL', 'đèn sự cố'), ('EXIT', 'biển EXIT')])
    ax.plot([], [])
    save(fig, 'dx_concept_T2.png')


# =========================================================================== T3
def draw_T3():
    fig, ax, tx = new_ax('MẶT BẰNG T3 – WC không nâng sàn, xả xuyên sàn mái cũ; tủ TĐ-KT + công tơ con ở phòng kỹ thuật; điều hòa T3 đề xuất',
                         'Đề xuất 24/11/2026. Nền: site/scene.json. Sàn T3 = sàn mái BTCT cũ +7,20 (x 0–8,10) + sàn ALC trên thép (x 8,10–15,90). Trên = mái ALC.')
    grids(ax)
    rooms(ax, 'T3')
    walls(ax, 'T3', 8.4)
    columns(ax, 'T3')
    stairs(ax, 'T3')
    fixtures(ax, 'T3')
    srv = next(r for r in S['rooms'] if r['ref'] == 'T3-15')['poly']
    ax.add_patch(Polygon(srv, closed=True, fc='none', ec='#C0392B', lw=1.2, hatch='\\\\', alpha=0.5, zorder=2))
    tag(ax, 7.78, -7.55, 'SERVER: không ống nước\ntrong/trên phòng', color='#C0392B', fs=5.8)
    for ref in ('T3-04', 'T3-08', 'T3-11'):
        r = next(r for r in S['rooms'] if r['ref'] == ref)
        zone(ax, r['poly'], COL['ceil2'], hatch='..')
    tag(ax, 4.6, -10.55, 'WC T3: sàn +7,20 không nâng, cán dốc 1 % về phễu; trần thả +9,80; ống cấp vào từ mái', color='#1A5276', fs=6.3, box=False)
    for c in C['drainage']['slab_cores']['T3_slab_into_T2_ceiling']:
        col = COL['xi'] if c['d'] >= 110 else COL['xam']
        for k, v in (('điện', 'dien'), ('gas', 'gas'), ('cấp', 'cap'), ('thông hơi', 'th')):
            if k in c['fix']:
                col = COL[v]
        core(ax, c['xy'], c['d'], col)
    k1, k2, k3 = shaft('K1'), shaft('K2'), shaft('K3')
    shaft_box(ax, k1['boxes']['T3']['box'], 'K1', 'TH Ø90 · CB · C-T1\nC-B · gas B (khô)', dx=1.25, dy=0.55)
    shaft_box(ax, k2['boxes']['T3']['box'], 'S-AD (K2)', 'TH · C-A · gas A', dx=1.2, dy=-0.15)
    shaft_box(ax, k3['boxes']['T3']['box'], 'K3', 'TH · C-VP', dx=0.55, dy=0.7)
    kd = shaft('K-DIEN')
    ax.add_patch(Rectangle((kd['boxes']['T3']['box'][0], kd['boxes']['T3']['box'][1]), 0.16, 0.16, fc=COL['dien'], ec='black', zorder=12))
    tag(ax, kd['x'], kd['y'], 'K-DIEN ↓', color=COL['dien'], fs=5.8, dx=0.75, dy=-0.3)
    route(ax, [[7.50, -9.64], [7.50, -9.30], [6.70, -9.30], [6.25, -9.65]], 'th', label='TH K3 → P3 (trần WC)', lab_at=0.3, fs=5.5)
    for p in C['roof_penetrations']:
        if p['id'] in ('P1', 'P2', 'P3'):
            ax.plot(p['xy'][0], p['xy'][1], marker='s', ms=7, mfc='none', mec='black', mew=1.2, zorder=13)
            tag(ax, p['xy'][0], p['xy'][1], p['id'] + ' (mái)', color='black', fs=5.8, dx={'P1': 0.0, 'P2': -0.05, 'P3': 0.0}[p['id']],
                dy={'P1': -0.42, 'P2': 0.32, 'P3': -0.35}[p['id']])
    for bid in ('TĐ-KT', 'TĐ-C', 'DB-D', 'DB-E', 'DB-G'):
        b = board_by(bid)
        dx = {'TĐ-KT': 0.75, 'TĐ-C': 0.75}.get(bid, 0.0)
        dy = {'TĐ-KT': 0.0, 'TĐ-C': 0.0, 'DB-D': 0.3, 'DB-E': -0.33, 'DB-G': -0.33}[bid]
        board(ax, b, dx=dx, dy=dy)
    route(ax, ER['E-SUB']['pts'][3:], 'dien', label='cáp 3P 4×25+E16 (máng hành lang +10,4)', lab_at=0.3, fs=5.8)
    for rid in ('E-T3', 'E-T3b', 'E-T3c'):
        route(ax, ER[rid]['pts'], 'dien')
    rn = shaft('R-NGOAI')
    ax.add_patch(Circle((rn['x'], rn['y']), 0.13, fc=COL['dien'], ec='black', zorder=12))
    for u in C['aircon']['indoor']:
        if u['pos'][2] > 9.0:
            tag(ax, u['pos'][0], u['pos'][1], f"{u['id'].replace('-ML', '')} {u['btu'] // 1000}k\n(mới)", color=COL['gas'], fs=5.5,
                dy=0.38 if u['id'] not in ('E-ML-ngu', 'G-ML-ngu') else -0.38)
    for rid in ('G-D', 'G-E', 'G-G', 'G-SV', 'G-VP'):
        pts = [p for p in GR[rid]['pts'] if 7.2 < p[2] < 11.0]
        if len(pts) > 1:
            route(ax, pts, 'gas')
    for p in C['roof_penetrations']:
        if p['id'].startswith('P-AC'):
            ax.plot(p['xy'][0], p['xy'][1], marker='s', ms=6, mfc='none', mec=COL['gas'], mew=1.2, zorder=13)
            tag(ax, p['xy'][0], p['xy'][1], p['id'], color=COL['gas'], fs=5.6, dx=0.0, dy=-0.3 if p['id'] != 'P-AC1' else 0.3)
    # water arriving from roof
    for (x, y) in ((0.25, -4.78), (6.25, -9.65), (0.32, -9.72)):
        ax.plot(x, y, marker='o', ms=4, color=COL['cap'], zorder=13)
    route(ax, [[6.25, -9.65], [6.25, -9.40], [7.63, -9.40], [7.63, -9.66]], 'cap', label='C-G, C-VP (trần WC)', lab_at=0.5, fs=5.5)
    el_sym(ax, SC['SC-T3']['EL'], 'EL')
    el_sym(ax, SC['SC-T3']['EXIT'], 'EXIT')
    ax.add_patch(Circle((15.70, -9.70), 0.08, fc=COL['mua'], ec='black', lw=0.5, zorder=12))
    tag(ax, 15.70, -9.70, 'phễu ban công → TM 4/A', color=COL['mua'], fs=5.6, dx=-1.0, dy=-0.38)
    y = panel(tx, [
        ('h', 'Quyết định ở tầng 3'),
        ('p', '• WC D, E: KHÔNG nâng sàn (không thêm tải lên móng\n'
              '  yếu). Khoan rút lõi sàn mái cũ ngay dưới bồn cầu,\n'
              '  phễu, lavabo, chậu, máy giặt → ống trong trần thả\n'
              '  +6,50 của WC/bếp T2 bên dưới → K2 (D) / K3 (E).\n'
              '• WC G nằm trên sê nô cũ (đáy ≈ +6,95): lớp lấp cho\n'
              '  dốc sàn; xả xuyên đáy sê nô xuống trần WC VP → K3.\n'
              '• Bếp G (sàn ALC trên thép): lỗ giữa DP5–DP7, ống\n'
              '  trong trần thả VP, dưới đáy dầm thép → K3.\n'
              '• Trục ở T3 chỉ chứa ống khô + thông hơi: K1 trong\n'
              '  góc PN E (0,43 × 0,28), S-AD góc WC D, K3 giữa bồn\n'
              '  cầu và lavabo G (KHÔNG ở góc 2/A – ngay trên dầm).\n'
              '• Cấp nước xuống từ mái vào trần WC (+9,80) tại P1, P2, P3.\n'
              '• Phòng kỹ thuật: TĐ-KT (7 công tơ con) + TĐ-C (dùng\n'
              '  chung) trên tường tây; máy lạnh server trên tường\n'
              '  T3-W19, xả ngưng ra hành lang → DP-TRUOC-2.\n'
              '• Điều hòa: thêm 6 dàn lạnh (PN + khách D, E, G) +\n'
              '  1 server; gas D, E dưới mái → P-AC1/2; G, VP, server\n'
              '  theo máng hành lang → sảnh → P-AC3.'),
        ('h', 'Cao độ chính'),
        ('p', 'sàn T3 +7,20 · WC +7,20 (dốc 1 %) · trần WC +9,80\n'
              'bình NL +9,00…+9,50 · đầu sen +9,20 · dàn lạnh ≈ +9,75\n'
              'mặt dưới mái +10,79 (mép) … +11,25 (nóc, trục 2)'),
    ])
    legend(tx, y - 0.01, [('core', 'lỗ khoan sàn cũ / sàn ALC'), ('shaft', 'hộp kỹ thuật (ống khô)'), ('th', 'thông hơi trong trần WC'),
                          ('cap', 'cấp nước từ mái'), ('dien', 'cáp điện'), ('board', 'tủ điện'), ('gas', 'ống gas (dưới mái)'),
                          ('EL', 'đèn sự cố'), ('EXIT', 'biển EXIT')])
    save(fig, 'dx_concept_T3.png')


# =========================================================================== MAI
def draw_MAI():
    fig, ax, tx = new_ax('MẶT BẰNG MÁI – bồn 1 500 L + đồng hồ nước + bơm tăng áp TOÀN NHÀ; giá dàn nóng; lỗ mái; máng + ống mưa',
                         'Đề xuất 24/11/2026. Nền: site/scene.json (mái ALC 1 loại tấm, nóc trục 2 +11,35, mép +10,8). Nét mờ: tường T3.')
    grids(ax)
    walls(ax, 'T3', 8.4, color='#C9C9C9', alpha=0.8)
    for r in S['roof']:
        if r['ref'] in ('R-REAR', 'R-FRONT'):
            ax.add_patch(Polygon(r['p']['o'], closed=True, fc='#ECF0F1', ec='#7F8C8D', lw=1.0, alpha=0.55, zorder=1))
        if 'b' in r and r['ref'].startswith('MANG'):
            b = r['b'][0]
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#85C1E9', ec='#1B4F72', lw=0.8, zorder=6))
            ax.text((b[0] + b[3]) / 2 + (0.0 if b[3] - b[0] > 1 else 0.38), (b[1] + b[4]) / 2, r['ref'], fontsize=6, rotation=90,
                    ha='center', va='center', color='#1B4F72', zorder=7)
    ax.plot([6.8, 6.8], [-10.05, 0.05], color='#7F8C8D', lw=1.4, zorder=3)
    ax.text(6.9, 0.25, 'nóc +11,35', fontsize=6.5, color='#555')
    for (x, y, dx) in ((3.4, -2.2, -0.9), (14.2, -10.3, 0.9), (8.0, -1.9, 0.8)):
        ax.annotate('', xy=(x + dx, y), xytext=(x, y), arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=1.2), zorder=3)
    ax.text(2.2, -1.95, 'dốc 5,9 % → máng sau', fontsize=6, color='#555')
    ax.text(10.6, -10.45, 'mái trước dốc 4,9 % → máng trước (x 16,2)', fontsize=6, color='#555')
    # steel main
    for m in S['steel']:
        if m['fl'] == 'MAI' and m.get('role') in ('rafter', 'main beam (roof)', 'purlin'):
            ax.plot([m['start'][0], m['end'][0]], [m['start'][1], m['end'][1]], color='#AAB7C4', lw=0.6, zorder=2)
    for e in S['equipment']:
        if e['ref'] == 'PIN-MT':
            for h in e['h']:
                ax.add_patch(Rectangle((h[1], h[3]), h[2] - h[1], h[4] - h[3], fc='#D6DBDF', ec='#5D6D7E', lw=0.5, hatch='--',
                                       alpha=0.6, zorder=3))
            ax.text(12.1, -3.55, 'pin mặt trời 15 tấm (chưa chốt) – chừa inverter', fontsize=6.2, ha='center', color='#5D6D7E')
        if e['ref'] == 'GD-CN':
            for b in e['b']:
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#5D6D7E', ec='none', zorder=4))
    for u in C['aircon']['outdoor']:
        x, y = u['pos'][0], u['pos'][1]
        new = u['id'] == 'CN-SV'
        ax.add_patch(Rectangle((x - 0.4, y - 0.15), 0.8, 0.30, fc='#FDEDEC' if new else '#FAD7A0', ec=COL['gas'], lw=1.0,
                               ls='--' if new else '-', zorder=7))
        ax.text(x, y, u['id'], fontsize=5.8, ha='center', va='center', zorder=8, color='#4A235A')
    tag(ax, 4.3, -3.75, 'giá GD-CN (+11,63): 6 dàn multi + CN-SV nối dài 1 ô', color=COL['gas'], fs=6.0)
    # tank
    t = C['water_supply']['roof_tank']
    ax.add_patch(Circle(t['pos'], 0.575, fc='#D6EAF8', ec='#1F618D', lw=1.4, zorder=8))
    ax.text(t['pos'][0], t['pos'][1], 'BỒN\n1 500 L\nđáy +11,50', fontsize=6, ha='center', va='center', zorder=9, color='#1F618D')
    ax.add_patch(Rectangle((0.0, -8.3), 1.8, 1.6, fc='none', ec='#5D6D7E', lw=0.8, ls='--', zorder=5))
    hdr = C['water_supply']['meters']['header']['pos']
    ax.add_patch(FancyBboxPatch((0.25, -6.62), 1.5, 0.34, boxstyle='round,pad=0.02', fc='white', ec=COL['cap'], lw=1.2, zorder=9))
    for i, m in enumerate(C['water_supply']['meters']['items']):
        ax.plot(0.36 + i * 0.21, -6.45, marker='D', ms=4.2, color=COL['cap'], zorder=10)
    tag(ax, 1.0, -6.45, 'CDH – 7 đồng hồ con trên 1 ống góp có áp\nT1 · A · B · VP · D · E · G', color=COL['cap'], fs=6.0, dx=-1.95, dy=0.55)
    bta = C['water_supply']['booster']['pos']
    # chủ nhà 24/11: bơm tăng áp TOÀN NHÀ trên mái – vẽ đúng vị trí new_cap (booster.pos)
    ax.add_patch(Circle((bta[0], bta[1]), 0.14, fc='#AED6F1', ec='black', lw=0.8, zorder=10))
    tag(ax, bta[0], bta[1], 'BTA – bơm tăng áp TOÀN NHÀ\n0,75 kW biến tần + bypass (chủ nhà 24/11)', color=COL['cb'], fs=5.8, dx=1.6, dy=-0.35)
    route(ax, [[0.9, -7.0], [1.0, -6.62]], 'cap', lw=2.4)
    cb = C['water_supply']['risers']['CB']['pts']
    route(ax, [[p[0], p[1]] for p in cb[3:]], 'cb', label='CB Ø32 lên miệng bồn', lab_at=0.3, fs=5.6)
    # roof water runs
    route(ax, [[0.40, -6.62], [0.40, -9.30], [0.32, -9.72]], 'cap', label='C-T1, C-B', lab_at=0.4, fs=5.6)
    route(ax, [[0.60, -6.28], [0.25, -4.78]], 'cap', label='C-A, C-D', lab_at=0.5, fs=5.6)
    route(ax, [[1.70, -6.62], [1.70, -9.55], [6.25, -9.55], [6.25, -9.65]], 'cap', label='C-E, C-G, C-VP (bọc + máng che)', lab_at=0.5, fs=5.6)
    # roof gas runs
    route(ax, [[0.25, -4.78], [2.50, -4.80]], 'gas', label='gas A', lab_at=0.5, fs=5.4)
    route(ax, [[0.32, -9.72], [2.2, -9.2], [2.2, -5.55], [2.5, -5.40]], 'gas', label='gas B', lab_at=0.5, fs=5.4)
    route(ax, [[6.20, -4.45], [5.5, -4.60]], 'gas')
    route(ax, [p[:2] for p in ER['E-BTA']['pts'][3:]], 'dien', label='cáp bơm + ổ cắm mái', lab_at=0.2, fs=5.4)
    for p in C['roof_penetrations']:
        isac = p['id'].startswith('P-AC')
        ax.plot(p['xy'][0], p['xy'][1], marker='s', ms=8, mfc='white', mec=COL['gas'] if isac else 'black', mew=1.4, zorder=12)
        if not isac:
            ax.plot(p['xy'][0], p['xy'][1], marker='o', ms=3.5, color=COL['th'], zorder=13)
        tag(ax, p['xy'][0], p['xy'][1], p['id'], color=COL['gas'] if isac else 'black', fs=6.2,
            dx={'P1': 0.0, 'P2': -0.35, 'P3': 0.0, 'P-AC1': -0.9, 'P-AC2': -0.9, 'P-AC3': 0.75}[p['id']],
            dy={'P1': -0.4, 'P2': 0.35, 'P3': -0.4, 'P-AC1': 0.25, 'P-AC2': -0.25, 'P-AC3': 0.3}[p['id']], weight='bold')
    # rain
    for rf in C['rain']['roofs']:
        for dp in rf['downpipes']:
            ax.add_patch(Circle(dp['pos'], 0.12, fc=COL['mua'], ec='black', lw=0.6, zorder=12))
            ax.text(dp['pos'][0] + 0.2, dp['pos'][1] + (0.25 if dp['pos'][1] > -5 else -0.3), f"{dp['id']} Ø90", fontsize=6,
                    color='#1B4F72', zorder=12)
    ax.text(-0.95, -5.0, 'máng sau → 2 ống Ø90\nxả ra mương sau', fontsize=5.8, rotation=90, ha='center', va='center', color='#1B4F72')
    ax.text(17.1, -7.0, 'máng trước → 2 ống Ø90\n→ hố thu sân → cống', fontsize=5.8, rotation=90, ha='center', va='center', color='#1B4F72')
    for p in ((7.0, -0.152), (6.993, -9.862), (0.372, -9.858)):
        ax.plot(p[0], p[1], marker='x', ms=6, color='#7F7F7F', zorder=11)
    ax.text(7.15, -0.45, 'TM-D60 cũ (mái cũ) hết dùng', fontsize=5.4, color='#7F7F7F')
    rr = C['rain']['roofs']
    vn = lambda v, d=1: f'{v:.{d}f}'.replace('.', ',')
    y = panel(tx, [
        ('h', 'Quyết định ở mái'),
        ('p', '• Giữ bồn inox 1 500 L (≈ 57 % nhu cầu ngày 2,66 m³;\n'
              '  + bể ngầm ≈ 2,4 m³ → dự trữ ≈ 1,5 ngày).\n'
              '• Cụm đồng hồ nước CDH cạnh bồn: 1 ống góp CÓ ÁP sau\n'
              '  bơm tăng áp TOÀN NHÀ BTA (chủ nhà 24/11) cho cả 7 căn;\n'
              '  bypass tự chảy khi mất điện; van giảm áp nhánh T1.\n'
              '  (Tự chảy: sen T3 chỉ 2,5–3,9 m tĩnh, T2 sát 3 m.)\n'
              '• Ống đứng mỗi căn PPR (D, E, G Ø25; A, B, VP, T1 Ø32) trên\n'
              '  mặt mái (bọc cách nhiệt + máng che) tới P1 (K1), P2 (WC D), P3 (WC E).\n'
              '• Cần thang leo mái cố định (bồn, đồng hồ, dàn nóng).\n'
              '• Dàn nóng: 6 dàn multi trên GD-CN như đã chốt 09/11\n'
              '  + CN-SV cho server (nối dài giá 1 ô x 5,50–6,30).\n'
              '• 6 lỗ xuyên mái có chụp chống thấm; ống TH ≥ 0,7 m\n'
              '  trên mái tại P1 (Ø90), P2, P3 (Ø60).\n'
              f'• Mưa: mái sau {vn(rr[0]["area_m2"])} m² ({vn(rr[0]["Q_ls"], 2)} l/s) → máng sau → DP-SAU-1/2;\n'
              f'  mái trước {vn(rr[1]["area_m2"])} m² → DP-TRUOC-1/2; phần D {vn(rr[2]["area_m2"])} m² → DP-D.\n'
              '  Ống TM-D60 cũ của mái BTCT không dùng cho mái mới.'),
        ('h', 'Cao độ chính'),
        ('p', 'mép thép +10,80 · nóc +11,35 · giá bồn +11,35…+11,50\n'
              'bồn +11,50…+13,18 · mức thấp +11,70 · giá CN +11,63'),
    ])
    legend(tx, y - 0.01, [('cap', 'ống cấp trên mái'), ('cb', 'ống bơm lên bồn'), ('meter', 'đồng hồ nước con'),
                          ('gas', 'ống gas điều hòa'), ('dien', 'cáp điện mái'), ('th', 'đầu thông hơi (●)'),
                          ('mua', 'ống xả mưa Ø90 (●)')])
    save(fig, 'dx_concept_MAI.png')


if __name__ == '__main__':
    os.makedirs(OUTD, exist_ok=True)
    draw_T1()
    draw_T2()
    draw_T3()
    draw_MAI()
