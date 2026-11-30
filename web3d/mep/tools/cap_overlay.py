"""Re-render the check overlays check/cap_pNN.png straight from mep/cap.json (no rebuild).

Written by the verify pass (24/11): cap.json was corrected in place, so re-running build_cap.py would
throw the corrections away. Use this script to refresh the overlays after any manual edit of cap.json.
Usage: .venv/bin/python tools/cap_overlay.py
"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import MEP, PX_PER_PT, apply, inverse

J = json.load(open(f'{MEP}/cap.json'))
items = J['items']
cal = J['calibration']
PAGE_FL = {61: ('T1', 'SITE', 'MONG'), 62: ('T2',), 63: ('MAI',)}
COL = {'pipe': (230, 0, 40), 'riser': (0, 150, 0), 'point': (0, 60, 230), 'box': (200, 0, 200)}
try:
    FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 22)
except Exception:
    FONT = ImageFont.load_default()


def show(it, p):
    if p == 69:
        return it['type'] in ('be_nuoc_ngam', 'lo_tham')
    if p == 67:
        return it['fl'] == 'MONG' or (it['type'] in ('ong_cap_chinh', 'ong_hut_bom') and it['fl'] in ('T1', 'SITE') and
                                      any(3.0 < q[0] < 5.5 and -9.9 < q[1] < -7.9 for q in it['pts']))
    return it['fl'] in PAGE_FL[p]


for p in (61, 62, 63, 67, 69):
    Mi = inverse(np.array(cal[str(p)]['affine_px_or_pt_to_xy']))
    im = Image.open(f'{MEP}/pdf/p-{p:02d}.png').convert('RGB')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    def px(x, y):
        u, v = apply(Mi, x, y)
        return (u * PX_PER_PT, v * PX_PER_PT)

    n = 0
    for it in items:
        if not show(it, p):
            continue
        n += 1
        c = COL[it['kind']] + (235,)
        P = [px(q[0], q[1]) for q in it['pts']]
        if it['kind'] == 'pipe':
            w = 7 if it['type'] == 'ong_cap_chinh' else 5
            dr.line(P, fill=c, width=w, joint='curve')
            if it['type'] in ('ong_bom_len_bon', 'ong_hut_bom'):
                dr.line(P, fill=(255, 255, 255, 255), width=1)
            if it['type'] == 'ong_cap_nong':
                dr.line(P, fill=(255, 170, 0, 255), width=2)
            tx, ty = P[len(P) // 2] if len(P) > 2 else ((P[0][0] + P[-1][0]) / 2, (P[0][1] + P[-1][1]) / 2)
        elif it['kind'] == 'riser':
            x, y = P[0]
            dr.ellipse([x - 13, y - 13, x + 13, y + 13], outline=c, width=5)
            tx, ty = x + 14, y + 8 + 22 * (it['fl'] != 'T1')
        elif it['kind'] == 'point':
            x, y = P[0]
            dr.ellipse([x - 11, y - 11, x + 11, y + 11], fill=c)
            tx, ty = x + 12, y - 26
        else:
            xs = [q[0] for q in P]; ys = [q[1] for q in P]
            dr.rectangle([min(xs), min(ys), max(xs), max(ys)], outline=c, width=6)
            tx, ty = min(xs) + 4, min(ys) + 4
        dr.text((tx, ty), it['id'], fill=c[:3] + (255,), font=FONT, stroke_width=3, stroke_fill=(255, 255, 255, 255))
    out = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    hdr = ImageDraw.Draw(out)
    res = J.get('verification', {}).get('residual_m', {}).get(str(p), cal[str(p)]['residual_m'])
    hdr.text((40, 30), f'cap p{p}: {n} items (red pipe / green riser / blue point / magenta box) - verified 24/11; '
                       f'calib residual {res} m', fill=(230, 0, 40), font=FONT)
    path = f'{MEP}/check/cap_p{p:02d}.png'
    out.save(path)
    print('overlay', path, n)
