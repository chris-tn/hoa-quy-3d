#!/usr/bin/env python3
"""plot_check.py – quick top views of scene.json (check_T1/T2/T3/MAI.png) to eyeball against the plan sheets
ban_ve_2d/png/KT-01 (T1), KT-03 (T2), KT-04 (T3), KT-07 (mái), KC-01-3 (khung mái).
Plan orientation as the sheets: x → right (mặt tiền bên phải), y ↑ (trục C trên, A dưới)."""
import json
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle, Arc

D = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(D, 'scene.json'), encoding='utf-8'))
MAT = S['materials']
CUT = {'T1': 1.2, 'T2': 4.8, 'T3': 8.4}


def col(m):
    return MAT.get(m, {}).get('c', '#888888')


def hexa_rect(h):
    a, s0, s1, p0, p1 = h[:5]
    return (s0, p0, s1 - s0, p1 - p0) if a == 0 else (p0, s0, p1 - p0, s1 - s0)


def hexa_z(h):
    return min(h[5], h[6]), max(h[7], h[8])


def draw_floor(fl):
    fig, ax = plt.subplots(figsize=(17, 9.6), dpi=110)
    cut = CUT[fl]
    # rooms
    for r in S['rooms']:
        if r['fl'] != fl:
            continue
        ax.add_patch(MPoly(r['poly'], closed=True, fc=r['col'], ec='#999999', lw=0.4, alpha=0.75, zorder=1))
        if r.get('lp'):
            ax.text(r['lp'][0], r['lp'][1], f"{r['name']}\n{r['area']} m²", ha='center', va='center', fontsize=6.2,
                    color='#333333', zorder=9)
    # slabs outline (light)
    for s in S['slabs']:
        if s['fl'] != fl or 'p' not in s:
            continue
        ax.add_patch(MPoly(s['p']['o'], closed=True, fill=False, ec='#bbbbbb', lw=0.5, ls=':', zorder=0))
    # walls
    for w in S['walls']:
        if w['fl'] != fl:
            continue
        for h in w['h']:
            z0, z1 = hexa_z(h)
            x, y, dx, dy = hexa_rect(h)
            iscut = z0 <= cut <= z1
            if w['mat'] == 'glass':
                ax.add_patch(Rectangle((x, y), dx, dy, fc='#7cc6e6', ec='#3a8fb5', lw=0.4, zorder=4))
            elif iscut:
                ax.add_patch(Rectangle((x, y), dx, dy, fc=col(w['mat']), ec='black', lw=0.6, zorder=5,
                                       hatch='////' if w['mat'] == 'alc_new' else None))
            else:
                ax.add_patch(Rectangle((x, y), dx, dy, fc='none', ec='#777777', lw=0.35, zorder=3))
    # windows (glass panes)
    for w in S['windows']:
        if w['fl'] != fl or w.get('kind') == 'frame':
            continue
        for b in w.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#21a1d6' if w['mat'] != 'grille' else '#111111',
                                   ec='#21a1d6', lw=0.8, zorder=6))
    # doors
    for d in S['doors']:
        if d['fl'] != fl:
            continue
        if d.get('kind') == 'frame':
            for b in d['b']:
                ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#4a4038', ec='none', zorder=6))
            continue
        b = d['b'][0]
        ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=col(d['mat']), ec='#5a3a20', lw=0.8, zorder=7))
        if d.get('hinge') and d.get('swing'):
            hx, hy = d['hinge']
            L = max(b[3] - b[0], b[4] - b[1])
            # closed direction
            if (b[3] - b[0]) > (b[4] - b[1]):
                ang0 = 0 if abs(b[0] - hx) < abs(b[3] - hx) else 180
            else:
                ang0 = 90 if abs(b[1] - hy) < abs(b[4] - hy) else 270
            ang1 = ang0 + 90 * d['swing']
            t0, t1 = sorted([ang0, ang1])
            ax.add_patch(Arc((hx, hy), 2 * L, 2 * L, theta1=t0, theta2=t1, color='#8a5a35', lw=0.6, zorder=7))
            ax.plot([hx, hx + L * math.cos(math.radians(ang1))], [hy, hy + L * math.sin(math.radians(ang1))],
                    color='#8a5a35', lw=0.6, zorder=7)
    # furniture
    for f in S['furniture']:
        if f['fl'] != fl:
            continue
        fc = col(f['mat'])
        for b in f.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=fc, ec='#444444', lw=0.4, alpha=0.8, zorder=6))
        for c in f.get('c', []):
            ax.add_patch(Circle((c[0], c[1]), c[4], fc=fc, ec='#444444', lw=0.4, alpha=0.8, zorder=6))
        if 'p' in f:
            ax.add_patch(MPoly(f['p']['o'], closed=True, fc=fc, ec='#444444', lw=0.4, alpha=0.8, zorder=6))
    # columns + steel posts
    for c in S['columns']:
        if c['fl'] != fl:
            continue
        for b in c['b']:
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#222222', ec='black', lw=0.4, zorder=8))
    for m in S['steel']:
        if m['fl'] != fl:
            continue
        (x0, y0, z0), (x1, y1, z1) = m['start'], m['end']
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
            bb, hh = m['bh'][0] / 1000, m['bh'][1] / 1000
            ax.add_patch(Rectangle((x0 - hh / 2, y0 - bb / 2), hh, bb, fc='#1d3a8a', ec='black', lw=0.4, zorder=8))
            ax.text(x0 + 0.08, y0 + 0.08, m['tag'], fontsize=5.5, color='#1d3a8a', zorder=9)
        else:
            ax.plot([x0, x1], [y0, y1], color='#1d3a8a', lw=0.5, ls='--', alpha=0.6, zorder=2)
    # stairs / railings
    for s in S['stairs'] + S['railings']:
        if s['fl'] != fl:
            continue
        for b in s.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='none', ec='#333333', lw=0.4, zorder=6))
        for h in s.get('h', []):
            x, y, dx, dy = hexa_rect(h)
            ax.add_patch(Rectangle((x, y), dx, dy, fc='#333333', ec='#333333', lw=0.3, zorder=6))
        for pp in s.get('ps', []):          # 09/11: stair tread slats (winders = clipped triangles)
            ax.add_patch(MPoly(pp['o'], closed=True, fc='#3e6a80' if s['mat'] == 'stair_new' else '#4b5357', ec='none',
                               alpha=0.8, zorder=6))
    # flat names (09/11)
    for f in S.get('flats', []):
        if f['fl'] == fl and f.get('lbl'):
            ax.text(f['lbl']['xy'][0], f['lbl']['xy'][1], f"{f['lbl']['t']}\n{f['lbl']['a']}", ha='center', va='center', fontsize=9,
                    fontweight='bold', color='#7a1f1f', zorder=11)
    # grids
    for g in S['site_info']['grids']:
        (ax_, ay), (bx_, by) = g['a'], g['b']
        ax.plot([ax_, bx_], [ay, by], color='#cc3333', lw=0.4, ls='-.', zorder=0)
        ax.text(ax_, ay + (0.25 if g['axis'] == 'x' else 0), g['name'], color='#cc3333', fontsize=8, ha='center')
    ax.set_xlim(-2.0, 21.5)
    ax.set_ylim(-11.6, 1.8)
    ax.set_aspect('equal')
    ax.grid(False)
    nw = sum(1 for w in S['walls'] if w['fl'] == fl)
    nf = sum(1 for f in S['furniture'] if f['fl'] == fl)
    nd = sum(1 for d in S['doors'] if d['fl'] == fl and d.get('kind') != 'frame')
    ax.set_title(f"scene.json – {fl} top view (mặt cắt +{cut:.2f}): {nw} tường, {nd} cánh cửa, {nf} nội thất | "
                 f"đậm = tường bị cắt, gạch chéo = ALC mới, xanh = kính", fontsize=10)
    fig.tight_layout()
    out = os.path.join(D, f'check_{fl}.png')
    fig.savefig(out)
    plt.close(fig)
    return out


def draw_roof():
    fig, ax = plt.subplots(figsize=(17, 9.6), dpi=110)
    for r in S['roof']:
        if r['fl'] != 'MAI':
            continue
        if 'p' in r:
            ax.add_patch(MPoly(r['p']['o'], closed=True, fc=col(r['mat']), ec='black', lw=0.8, alpha=0.5, zorder=1))
            a, bx, by = r['p']['pl']
            for x, y in r['p']['o']:
                ax.text(x, y, f"{a + bx * x + r['p']['t']:.2f}", fontsize=6, color='#333333')
        for b in r.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=col(r['mat']), ec='black', lw=0.4, zorder=3))
        for c in r.get('c', []):
            ax.add_patch(Circle((c[0], c[1]), max(c[4], 0.06), fc='#5a6470', ec='black', lw=0.4, zorder=3))
    for rp in S['roof_panels']:
        for h in rp['h']:
            x, y, dx, dy = hexa_rect(h)
            ax.add_patch(Rectangle((x, y), dx, dy, fc='none', ec='#8a8f94', lw=0.25, zorder=2))
    colors = {'box': '#1d3a8a', 'I': '#b0302a', 'C': '#2a8a3a', 'L': '#8a6a1d', 'rod': '#555555'}
    for m in S['steel']:
        (x0, y0, z0), (x1, y1, z1) = m['start'], m['end']
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
            if m['fl'] in ('T3', 'MAI'):
                ax.add_patch(Rectangle((x0 - 0.06, y0 - 0.06), 0.12, 0.12, fc='black', zorder=6))
                ax.text(x0 + 0.1, y0 + 0.1, m['tag'], fontsize=5.5, zorder=7)
            continue
        if m['fl'] != 'MAI':
            continue
        ax.plot([x0, x1], [y0, y1], color=colors.get(m['kind'], 'k'), lw=1.6 if m['kind'] != 'rod' else 0.6, zorder=5)
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, m['tag'], fontsize=5, color=colors.get(m['kind'], 'k'), zorder=7)
    for e in S['equipment']:
        for b in e.get('b', []):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=col(e['mat']), ec='black', lw=0.4, zorder=4))
        for h in e.get('h', []):
            x, y, dx, dy = hexa_rect(h)
            ax.add_patch(Rectangle((x, y), dx, dy, fc=col(e['mat']), ec='white', lw=0.3, alpha=0.6, zorder=4))
        for c in e.get('c', []):
            ax.add_patch(Circle((c[0], c[1]), c[4], fc=col(e['mat']), ec='black', lw=0.6, zorder=4))
    for g in S['site_info']['grids']:
        (ax_, ay), (bx_, by) = g['a'], g['b']
        ax.plot([ax_, bx_], [ay, by], color='#cc3333', lw=0.4, ls='-.', zorder=0)
        ax.text(ax_, ay + (0.25 if g['axis'] == 'x' else 0), g['name'], color='#cc3333', fontsize=8, ha='center')
    ax.set_xlim(-2.0, 21.5)
    ax.set_ylim(-11.6, 1.8)
    ax.set_aspect('equal')
    n = sum(1 for m in S['steel'] if m['fl'] == 'MAI')
    npn = sum(len(rp['h']) for rp in S['roof_panels'])
    ax.set_title(f"scene.json – MÁI: 2 mặt mái + {npn} tấm ALC 1100×600 + {n} cấu kiện thép mái incl. đan DAN (xanh hộp, đỏ I, lục C, xám giằng) – số = cao độ mặt mái", fontsize=10)
    fig.tight_layout()
    out = os.path.join(D, 'check_MAI.png')
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == '__main__':
    for fl in ('T1', 'T2', 'T3'):
        print(draw_floor(fl))
    print(draw_roof())
