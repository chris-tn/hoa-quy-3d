# -*- coding: utf-8 -*-
"""
plot_site.py – ảnh kiểm tra mặt bằng hiện trạng + điểm MEP đề xuất cho 5 WC → wc5/check/site_<A|B|D|E|G>.png
Đọc wc5/wc_site.json (extract_site.py) + web3d/site/scene.json (chỉ đọc, để vẽ tường xung quanh).
"""
import json, math, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MPoly, Circle, Arc, FancyBboxPatch
from matplotlib.lines import Line2D

ROOT = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work'
D = json.load(open(f'{ROOT}/wc5/wc_site.json'))
S = json.load(open(f'{ROOT}/web3d/site/scene.json'))
plt.rcParams['font.family'] = 'DejaVu Sans'

def n(v, nd=2):
    t = f'{abs(v):.{nd}f}'.replace('.', ',')
    return ('−' if v < 0 else '') + t

MATC = {'existing_brick': ('#d9a58a', '////'), 'alc_new': ('#e9e9e9', '....'), 'pipe_box': ('#f6c28b', 'xx'),
        'glass': ('#8fd0ff', None)}


def wall_pieces_at(w, zcut):
    """footprints (rects) of solid pieces of wall w that are cut by plane z = zcut"""
    out = []
    for h in w.get('h', []):
        a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
        if min(zb0, zb1) <= zcut <= max(zt0, zt1):
            out.append([s0, p0, s1, p1] if a == 0 else [p0, s0, p1, s1])
    return out


def plot(key):
    w = D['wcs'][key]
    fl = w['fl']; ffl = 3.6 if fl == 'T2' else 7.2
    zcut = ffl + 1.2
    x0, y0, x1, y1 = w['bbox']
    M = 0.55
    vx0, vx1, vy0, vy1 = x0 - M, x1 + M, y0 - M, y1 + M
    SC = 3.3                      # inch per metre on the PNG
    pw, ph = (vx1 - vx0) * SC, (vy1 - vy0) * SC
    TW = 7.8                      # side panel width (in)
    FW = pw + TW + 0.9
    FH = max(ph + 1.0, 10.5)
    fig = plt.figure(figsize=(FW, FH), dpi=130)
    ax = fig.add_axes([0.5 / FW, (FH - ph - 0.55) / FH, pw / FW, ph / FH])
    tx = fig.add_axes([(pw + 0.8) / FW, 0.02, TW / FW, 0.96]); tx.axis('off')
    ax.set_aspect('equal')
    ax.set_xlim(vx0, vx1); ax.set_ylim(vy0, vy1)
    ax.grid(True, color='#eeeeee', lw=0.5, zorder=0)
    ax.set_xticks([round(vx0 + i * 0.1, 1) for i in range(int((vx1 - vx0) / 0.1) + 2)][::5])
    ax.tick_params(labelsize=7)

    # room floor
    ax.add_patch(MPoly(w['poly'], closed=True, fc='#fbfbf2', ec='none', zorder=1))

    # no-core zones (beams under floor)
    for sl in w['slabs_under']:
        if sl['ref'] == 'F-T3':
            r = sl['part_in_room']
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc='#d8d8f0', ec='#6060a0', lw=0.8, ls='--',
                                   hatch='\\\\', zorder=1.5))
            ax.text((r[0] + r[2]) / 2, r[3] - 0.03, 'sàn mới ALC 100\ntrên thép (x ≥ 8,10)', fontsize=6.5, color='#40407a',
                    ha='center', va='top', zorder=3, bbox=dict(fc='white', ec='none', alpha=0.7, pad=0.4))
    for b in w['beams_below_floor']:
        z = b.get('no_core_zone')
        fp = b.get('footprint_in_room')
        if 'start' in b:          # steel floor member → line
            st, en = list(b['start']), list(b['end'])
            if abs(st[0] - en[0]) < 1e-6:      # along y → clip to room bbox
                st[1] = max(min(st[1], y1), y0); en[1] = max(min(en[1], y1), y0)
            elif abs(st[1] - en[1]) < 1e-6:    # along x
                st[0] = max(min(st[0], x1), x0); en[0] = max(min(en[0], x1), x0)
            ax.plot([st[0], en[0]], [st[1], en[1]], color='#c02020' if z else '#d07070', lw=2.2 if z else 0.8,
                    ls='-' if z else ':', alpha=0.6, zorder=2.2, clip_on=True)
            if z and fp:
                cx = (fp[0] + fp[2]) / 2; cy = (fp[1] + fp[3]) / 2
                rot = 90 if (fp[3] - fp[1]) > (fp[2] - fp[0]) else 0
                ax.text(cx + (0.03 if rot == 90 else 0), cy + (0 if rot == 90 else 0.03), 'thép sàn ' + b['ref'],
                        color='#c02020', fontsize=6, rotation=rot, ha='center', va='center', zorder=3)
            continue
        if b['ref'] == 'SE-NO' and fp:
            ax.add_patch(Rectangle((fp[0], fp[1]), fp[2] - fp[0], fp[3] - fp[1], fc='#a0522d10', ec='#a0522d', lw=1.0,
                                   ls=(0, (6, 3)), zorder=2))
            ax.text((fp[0] + fp[2]) / 2 - 0.15, fp[3] - 0.72, 'sê nô cũ dưới sàn x 6,80–8,10 (đáy ≈ +6,95, lấp tới +7,20)',
                    color='#a0522d', fontsize=6, ha='center', va='center', zorder=3,
                    bbox=dict(fc='white', ec='none', alpha=0.6, pad=0.3))
            continue
        if fp and fp[2] > fp[0] and fp[3] > fp[1]:
            ax.add_patch(Rectangle((fp[0], fp[1]), fp[2] - fp[0], fp[3] - fp[1], fc='#ff000018', ec='#d03030',
                                   lw=0.8, ls=':', zorder=2))
            lab = b['ref'] + (' (sê nô)' if b['ref'] == 'SE-NO' else '')
            cx = (fp[0] + fp[2]) / 2; cy = (fp[1] + fp[3]) / 2
            rot = 90 if (fp[3] - fp[1]) > (fp[2] - fp[0]) else 0
            if b['ref'] not in ('GS1', 'GS2'):
                ax.text(cx, cy, 'dưới sàn: ' + lab, color='#c02020', fontsize=6.5, rotation=rot, ha='center', va='center',
                        zorder=3, alpha=0.9)

    # beams above (only RC at T2 / main steel at T3), dash-dot blue outline
    for b in w['beams_above']:
        fp = b['footprint_in_room']
        if fp[2] - fp[0] < 0.005 or fp[3] - fp[1] < 0.005:
            continue
        if b['ref'].startswith('GM') or b['ref'].startswith('GXG'):
            continue
        ax.add_patch(Rectangle((fp[0], fp[1]), fp[2] - fp[0], fp[3] - fp[1], fc='none', ec='#3060c0', lw=0.7,
                               ls='-.', zorder=4))

    # walls of this floor in view, cut at zcut
    for sw in S['walls']:
        if sw['fl'] != fl:
            continue
        col, hat = MATC.get(sw['mat'], ('#cccccc', None))
        for r in wall_pieces_at(sw, zcut):
            if r[2] < vx0 or r[0] > vx1 or r[3] < vy0 or r[1] > vy1:
                continue
            if sw['mat'] == 'glass':
                ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc=col, ec='#1f78b4', lw=1.6, zorder=6))
            else:
                ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc=col, ec='#333333', lw=0.8,
                                       hatch=hat, zorder=5))
        # parapet below cut (T3-P*) → dashed brown
        if sw['ref'].startswith('T3-P'):
            for h in sw['h']:
                a, s0, s1, p0, p1, zb0, zb1, zt0, zt1 = h
                r = [s0, p0, s1, p1] if a == 0 else [p0, s0, p1, s1]
                if r[2] < vx0 or r[0] > vx1 or r[3] < vy0 or r[1] > vy1:
                    continue
                ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc='#b5651d30', ec='#8b4513', lw=0.8,
                                       ls='--', hatch='xx', zorder=4.5))
    # glass screens from the WC (incl. those whose plan cut misses)
    # parapet ledge label
    for L in w['parapet_ledges']:
        r = L['rect_in_room']
        cx = (r[0] + r[2]) / 2; cy = (r[1] + r[3]) / 2
        rot = 90 if (r[3] - r[1]) > (r[2] - r[0]) else 0
        off = (0.07, 0) if rot == 90 else (0, 0.07)
        ax.text(cx + off[0], cy + off[1], f"gờ chắn mái {L['ref']} {L['depth_mm']} mm cao +{n(L['top_aff'])}",
                fontsize=6.5, color='#8b4513', rotation=rot, ha='center', va='center', zorder=9)

    # columns at this level
    for c in w['columns']:
        b = c['box']
        if c['level'].startswith('dưới'):
            continue
        ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#555555' if 'thép' not in c['name'] else '#111111',
                               ec='k', lw=0.6, zorder=7, alpha=0.85))
        ax.text(b[3] + 0.01, b[1] - 0.03, c['ref'], fontsize=6, zorder=9)

    # windows (above cut) dashed
    for wi in w['windows']:
        b = wi['box']
        ax.add_patch(Rectangle((b[0] - 0.03, b[1]), max(b[3] - b[0], 0.01) + 0.06, b[4] - b[1], fc='none', ec='#1f78b4',
                               lw=1.0, ls='--', zorder=8))
        ax.text(b[0] - 0.06, (b[1] + b[4]) / 2, f"{wi['ref']} {wi['width_mm']} bệ +{n(wi['sill_aff'])}", rotation=90,
                fontsize=6.5, color='#1f78b4', ha='right', va='center', zorder=9)

    # shafts
    for sh in w['shafts']:
        r = sh['rect']
        if sh['src'] == 'new_thoat':
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc='#ff9f4060', ec='#d06000', lw=1.2,
                                   hatch='xx', zorder=6.5))
            ax.text((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, f"{sh['ref']}\n{sh['id']}", fontsize=5.5, ha='center', va='center',
                    zorder=10, color='#7a3a00', bbox=dict(fc='white', ec='none', alpha=0.6, pad=0.5))
        elif sh['src'] == 'scene':
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc='none', ec='#7a3a00', lw=0.8, ls=':',
                                   zorder=6.6))

    # fixtures now
    FXC = {'toilet': '#ffffff', 'basin': '#ffffff', 'vanity': '#ffffff', 'shower_area': '#cfe8ff', 'shower': '#cfe8ff',
           'water_heater': 'none', 'shower_head': 'none'}
    for f in w['fixtures_now']:
        if f['type'] == 'glass_screen':
            (gx0, gx1), (gy0, gy1) = f['line']
            ax.plot([gx0, gx1] if f['axis'] == 'x' else [(gx0 + gx1) / 2] * 2,
                    [(gy0 + gy1) / 2] * 2 if f['axis'] == 'x' else [gy0, gy1], color='#1f78b4', lw=2.4, zorder=8)
            continue
        b = f['box']
        t = f['type']
        if t in ('shower_area', 'shower'):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='#cfe8ff90', ec='#5fa8e8', lw=0.6,
                                   ls='--', zorder=2.5))
            ax.text(b[0] + 0.02, b[4] - 0.03, f"{f['ref']} (vùng tắm hiện tại)", fontsize=6, color='#2060a0', va='top',
                    zorder=9)
            continue
        if t in ('water_heater', 'shower_head'):
            ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc='none', ec='#888888', lw=0.8, ls=(0, (4, 2)),
                                   zorder=8))
            ax.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, f"{f['ref']}\n+{n(f['z_aff'][0])}…{n(f['z_aff'][1])}",
                    fontsize=5.5, color='#666666', ha='center', va='center', zorder=8)
            continue
        ax.add_patch(Rectangle((b[0], b[1]), b[3] - b[0], b[4] - b[1], fc=FXC.get(t, '#ffffff'), ec='#222222', lw=1.0,
                               zorder=7.5))
        if t == 'toilet':
            # bowl ellipse at the front part
            fc = f['facing']; bw = f['back_wall_face']
            from matplotlib.patches import Ellipse
            if bw['axis'] == 'x':
                L = b[3] - b[0]; Wd = b[4] - b[1]
                cx = (b[0] + 0.6 * L) if fc.startswith('+') else (b[3] - 0.6 * L); cy = (b[1] + b[4]) / 2
                ax.add_patch(Ellipse((cx, cy), 0.62 * L, 0.85 * Wd, fc='none', ec='#222222', lw=0.8, zorder=7.6))
            else:
                L = b[4] - b[1]; Wd = b[3] - b[0]
                cy = (b[1] + 0.6 * L) if fc.startswith('+') else (b[4] - 0.6 * L); cx = (b[0] + b[3]) / 2
                ax.add_patch(Ellipse((cx, cy), 0.85 * Wd, 0.62 * L, fc='none', ec='#222222', lw=0.8, zorder=7.6))
        ax.text((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, f['ref'], fontsize=6.5, ha='center', va='center', zorder=9,
                bbox=dict(fc='white', ec='none', alpha=0.7, pad=0.4))

    # doors
    for dr in w['doors']:
        hx, hy = dr['hinge']; L = dr['leaf_len_mm'] / 1000
        od = dr['open_dir']; cd = dr['closed_dir']
        ax.plot([hx, hx + L * od[0]], [hy, hy + L * od[1]], color='#222222', lw=2.0, zorder=9)
        arc = dr['swing_arc_poly']
        ax.plot([p[0] for p in arc[1:-1]], [p[1] for p in arc[1:-1]], color='#555555', lw=0.8, ls='--', zorder=9)
        ax.add_patch(MPoly(arc, closed=True, fc='#ffe08a40', ec='none', zorder=2.8))
        mx = hx + L * 0.5 * (od[0] + cd[0]); my = hy + L * 0.5 * (od[1] + cd[1])
        ax.text(mx, my, f"{dr['ref']} {dr['nominal_mm']}\nmở {dr['opens']}", fontsize=6.5, ha='center', va='center',
                zorder=10, bbox=dict(fc='#fff6d0', ec='#c8a000', lw=0.5, pad=0.6))

    # ---- MEP
    rows = []
    def mark(x, y, kind, label, row):
        rows.append(row)
        k = len(rows)
        st = dict(zorder=12)
        if kind == 'core_xi':
            ax.add_patch(Circle((x, y), 0.055, fc='#7b4a12', ec='k', lw=0.8, **st))
        elif kind == 'core':
            ax.add_patch(Circle((x, y), 0.04, fc='none', ec='#7b4a12', lw=1.0, **st))
        elif kind == 'pt':
            ax.add_patch(Rectangle((x - 0.05, y - 0.05), 0.1, 0.1, fc='#b0e0b0', ec='#206020', lw=1.0, **st))
            ax.plot([x - 0.05, x + 0.05], [y - 0.05, y + 0.05], color='#206020', lw=0.6, zorder=12.1)
            ax.plot([x - 0.05, x + 0.05], [y + 0.05, y - 0.05], color='#206020', lw=0.6, zorder=12.1)
        elif kind == 'trap':
            ax.plot([x], [y], marker='v', ms=7, mfc='#9b59b6', mec='k', zorder=12)
        elif kind == 'cold':
            ax.plot([x], [y], marker='o', ms=6, mfc='#1f77ff', mec='k', zorder=12)
        elif kind == 'hot':
            ax.plot([x], [y], marker='o', ms=6, mfc='#ff3b30', mec='k', zorder=12)
        elif kind == 'heater':
            ax.plot([x], [y], marker='s', ms=6, mfc='#ffb000', mec='k', zorder=12)
        elif kind == 'elec':
            ax.plot([x], [y], marker='D', ms=5, mfc='#ffe600', mec='k', zorder=12)
        elif kind == 'light':
            ax.plot([x], [y], marker='X', ms=8, mfc='#ffe600', mec='k', zorder=12)
        elif kind == 'fan':
            ax.plot([x], [y], marker='P', ms=8, mfc='#bbbbbb', mec='k', zorder=12)
        elif kind == 'cond':
            ax.plot([x], [y], marker='^', ms=6, mfc='#2ca02c', mec='k', zorder=12)
        ax.annotate(f"{k}", (x, y), xytext=(5, 4), textcoords='offset points', fontsize=7, fontweight='bold',
                    color='#000000', zorder=13, bbox=dict(fc='white', ec='#888888', lw=0.4, pad=0.3, alpha=0.85))

    m = w['mep']; ffl_ = ffl
    for c in m['cores']:
        p = c['pts'][0]
        kind = 'core_xi' if 'bồn cầu' in c['label'] else 'core'
        mark(p[0], p[1], kind, c.get('ref'), f"{c['id']}  {c.get('ref','')}  lõi khoan Ø{c.get('d_mm')} – {c['label'].split('–')[-1].strip()}  {('(' + n(p[0]) + '; ' + n(p[1]) + ')')}")
    for d in m['drain']:
        p = d['pts'][0]
        if d['type'] == 'phieu_thu_san':
            mark(p[0], p[1], 'pt', d.get('ref'), f"{d['id']}  {d.get('ref','')}  phễu thu sàn Ø{d.get('d_mm')}  ({n(p[0])}; {n(p[1])})")
        elif d['type'] == 'xi_phong':
            mark(p[0], p[1], 'trap', d.get('ref'), f"{d['id']}  {d.get('ref','')}  xi phông lavabo +{n(d['aff'])}  ({n(p[0])}; {n(p[1])})")
    for o in m['supply_outlets']:
        p = o['outlet']
        if o.get('pass_through'):
            mark(p[0], p[1], 'hot' if o['hot'] else 'cold', '', f"{o['id']}  ống {'NÓNG' if o['hot'] else 'LẠNH'} đi qua góc WC sang bếp ({n(p[0])}; {n(p[1])})")
            continue
        lab = o['label'].replace('Nhánh ', '').replace(' Ø20', '').replace(' PN20', '')
        mark(p[0], p[1], 'hot' if o['hot'] else 'cold', '',
             f"{o['id']}  đầu chờ {lab} +{n(o['outlet_aff'])}  ({n(p[0])}; {n(p[1])})" + (f"  [{o['in_wall']['ref']}]" if o.get('in_wall') else ''))
    for h in m['heater']:
        if 'outlet' in h:
            p = h['outlet']
            mark(p[0], p[1], 'hot', '', f"{h['id']}  ống ra NÓNG từ bình NL +{n(h['outlet_aff'])}  ({n(p[0])}; {n(p[1])})")
        elif h['type'] == 'may_nuoc_nong':
            p = h['pts'][0]
            mark(p[0], p[1], 'heater', '', f"{h['id']}  bình nóng lạnh (tâm) +{n(h['aff'])}  ({n(p[0])}; {n(p[1])})")
    for e in m['electrical']:
        p = e['pts'][0]; t = e['type']
        kind = {'den_tran': 'light', 'quat_hut': 'fan'}.get(t, 'elec')
        lab = e['label'][:95]
        mark(p[0], p[1], kind, '', f"{e['id']}  {lab}  +{n(e['aff'])}" + ('' if e.get('inside_room') else '  [ngoài WC]'))
    for cnd in m['condensate']:
        if cnd['kind'] == 'pipe':
            p = cnd['pts'][-1]
            if cnd['sys'] == 'dh':
                # vertical drop point inside the WC
                pp = [q for q in cnd['pts'] if q[2] < ffl + 1.5]
                q = pp[0] if pp else p
                mark(q[0], q[1], 'cond', '', f"{cnd['id']}  ống nước ngưng ĐH rơi xuống xi phông ({n(q[0])}; {n(q[1])})")
    for c in m['ceiling']:
        if c['type'] == 'nap_tham_tran':
            r = c['rect']
            ax.add_patch(Rectangle((r[0], r[1]), r[2] - r[0], r[3] - r[1], fc='none', ec='#606060', lw=0.8, ls=(0, (1, 2)),
                                   zorder=8))
            ax.text(r[2], r[1] - 0.01, f"nắp thăm trần {c.get('ref','')}", fontsize=5.5, color='#606060', zorder=8, ha='right', va='top')

    # ---- dimensions
    f = w['facts']
    cx0, cx1 = f['clear']['x_range']; cy0, cy1 = f['clear']['y_range']
    def dim(p0, p1, off, txt, horiz=True, color='#000000'):
        if horiz:
            y = off
            ax.annotate('', (p0, y), (p1, y), arrowprops=dict(arrowstyle='<->', lw=0.8, color=color), zorder=11)
            ax.text((p0 + p1) / 2, y + 0.02, txt, ha='center', va='bottom', fontsize=7.5, color=color, zorder=11)
        else:
            x = off
            ax.annotate('', (x, p0), (x, p1), arrowprops=dict(arrowstyle='<->', lw=0.8, color=color), zorder=11)
            ax.text(x - 0.02, (p0 + p1) / 2, txt, ha='right', va='center', fontsize=7.5, rotation=90, color=color, zorder=11)
    dim(cx0, cx1, y1 + 0.28, f"{f['clear']['x_mm']}", True)
    dim(cy0, cy1, x0 - 0.3, f"{f['clear']['y_mm']}", False)
    if 'x_mm_below_ledge' in f['clear']:
        dim(cx1 - f['clear']['x_mm_below_ledge'] / 1000, cx1, y1 + 0.16, f"{f['clear']['x_mm_below_ledge']} (dưới gờ +1,00)", True, '#8b4513')
    if 'y_mm_below_ledge' in f['clear']:
        dim(cy1 - f['clear']['y_mm_below_ledge'] / 1000, cy1, x0 - 0.18, f"{f['clear']['y_mm_below_ledge']} (dưới gờ)", False, '#8b4513')
    t = f.get('toilet')
    if t:
        dr = t['drain']; bf = t['back_face']
        if t['facing'].endswith('x'):
            ax.annotate('', (bf, dr[1] - 0.12), (dr[0], dr[1] - 0.12), arrowprops=dict(arrowstyle='<->', lw=0.8, color='#7b4a12'), zorder=11)
            ax.text((bf + dr[0]) / 2, dr[1] - 0.14, f"{t['rough_in_mm']}", ha='center', va='top', fontsize=7, color='#7b4a12', zorder=11)
        else:
            ax.annotate('', (dr[0] + 0.12, bf), (dr[0] + 0.12, dr[1]), arrowprops=dict(arrowstyle='<->', lw=0.8, color='#7b4a12'), zorder=11)
            ax.text(dr[0] + 0.14, (bf + dr[1]) / 2, f"{t['rough_in_mm']}" + (f" ({t['rough_in_from_parapet_mm']} tới gờ)" if t.get('rough_in_from_parapet_mm') else ''),
                    ha='left', va='center', fontsize=7, color='#7b4a12', zorder=11)

    # north arrow-ish note
    ax.set_title(f"WC {key} – {w['flat']} – phòng {w['room']} ({fl}, sàn +{n(ffl,3)})  ·  hiện trạng mô hình + điểm MEP đề xuất 24/11",
                 fontsize=11, loc='left')
    ax.text(vx0 + 0.02, vy0 + 0.02, "x → mặt tiền (Nam) · y → trục C (Đông) · toạ độ m · kích thước mm · cắt mặt bằng +1,20",
            fontsize=7, color='#555555')

    # ---- side table
    lines = []
    lines.append((f"WC {key} – {w['flat']} ({w['room']}) – ảnh kiểm tra, KHÔNG phải bản vẽ", 'b', 10))
    lines.append((f"Thông thủy {f['clear']['x_mm']} × {f['clear']['y_mm']} mm · DT {w['area_m2_scene']} m² · trần thả +{n((6.5 if fl=='T2' else 9.8) - ffl)} m so với sàn", '', 8))
    for dr in w['doors']:
        lines.append((f"Cửa {dr['ref']} {dr['nominal_mm']} (cánh {dr['leaf_len_mm']}), bản lề ({n(dr['hinge'][0])}; {n(dr['hinge'][1])}), mở {dr['opens']}", '', 8))
    if t:
        lines.append((f"Bồn cầu: lưng {t['back_face']} ({t['facing']}), tim {t['axis_lateral']} {n(t['axis_value'])}, rough-in {t['rough_in_mm']} mm"
                      + (f" / {t['rough_in_from_parapet_mm']} tới gờ" if t.get('rough_in_from_parapet_mm') else '')
                      + f"; hai bên {t['side_neg_mm']['d'] if t['side_neg_mm'] else '?'} / {t['side_pos_mm']['d'] if t['side_pos_mm'] else '?'} mm", '', 8))
    sm = f.get('shower_mixer')
    if sm:
        lines.append((f"Vòi sen: 2 đầu chờ cách {sm.get('spacing_mm')} mm, +{n(sm['cold']['aff'])} – {sm.get('fit_sen_cay')}", '', 8))
    lines.append(("", '', 4))
    lines.append(("Điểm MEP (id đề xuất 24/11 – chỉ đọc):", 'b', 8.5))
    for i, r in enumerate(rows, 1):
        lines.append((f"{i:>2}. {r}", '', 6.6))
    lines.append(("", '', 4))
    lines.append(("Ký hiệu: ● nâu = lõi xả bồn cầu Ø110 · ○ = lõi khoan khác · ⊠ xanh = phễu thu · ▼ tím = xi phông lavabo · ● xanh/đỏ = đầu chờ lạnh/nóng", '', 6.5))
    lines.append(("■ cam = bình NL · ◆ vàng = công tắc/ổ cắm/đầu nối · ✕ = đèn · ✚ = quạt hút · ▲ = nước ngưng ĐH · ô cam gạch chéo = hộp gen đề xuất", '', 6.5))
    lines.append(("ô đỏ chấm = dầm dưới sàn (không khoan) · nét xanh gạch chấm = dầm trên trần · nâu nét đứt = tường chắn mái cũ (dưới mặt cắt)", '', 6.5))
    import textwrap
    yy = 0.995
    hin = 0.96 * FH * 72          # panel height in points
    for txt, sty, fs in lines:
        maxc = int(TW * 72 / (0.56 * fs))
        chunks = textwrap.wrap(txt, maxc, subsequent_indent='     ') or ['']
        for ch in chunks:
            tx.text(0.0, yy, ch, fontsize=fs, fontweight='bold' if sty == 'b' else 'normal', va='top', transform=tx.transAxes)
            yy -= (fs * 1.32) / hin
    out = f'{ROOT}/wc5/check/site_{key}.png'
    fig.savefig(out, dpi=130)
    plt.close(fig)
    print('wrote', out)


if __name__ == '__main__':
    keys = sys.argv[1:] or ['A', 'B', 'D', 'E', 'G']
    for k in keys:
        plot(k)
