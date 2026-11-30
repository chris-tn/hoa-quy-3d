#!/usr/bin/env python3
"""Merge the digitised 2023 MEP layout (điện, cấp nước, thoát nước, điều hòa) into a viewer scene.json,
plus (MEP-DX, 24/11/2026) the PROPOSED layout for the new T2 + T3 from mep/new_{dien,cap,thoat,dh}.json.

Usage:  mep_merge.py <scene.json> [--dry-run] [--only-2023]

--only-2023 writes the 2023 part only (byte-identical to the result before MEP-DX existed). Without it, the proposal is
added as a SEPARATE top-level list "mep_dx" (sys dien_dx | cap_dx | thoat_dx | dh_dx, ids from the next thousand above the
2023 range, materials "mep_<sys>_dx*", layer entry "mep_dx", meta.mep_dx) – the 2023 list "mep", its materials, layer entry
and meta.mep are not changed by it. See the MEP-DX section below.

Reads dien.json, cap.json, thoat.json, dh.json (next to this script) and writes into the scene:
  * a top-level list "mep" – one scene object per digitised item:
      id (int, unique, above every non-MEP id), fl, cat "mep", sys (dien|cap|thoat|dh), mat, ref (= item id),
      name, info (Vietnamese tap text, parts joined by " | "), type, kind, d (Ø mm or null), unc, page, src_fl,
      z [lowest, highest] level of the digitised points
      + geometry:  seg  [[x0,y0,z0,x1,y1,z1,r], ...]   pipes (one tube per polyline segment)
                   c    [[x,y,z0,z1,r], ...] + cfl [floor per cylinder]   risers, split at the floor levels
                   b    [[x0,y0,z0,x1,y1,z1], ...]     boxes, point markers
  * materials "mep_*" (colour c, optional opacity o) in scene.materials
  * a layer entry {"id": "mep", ...} in scene.layers
  * meta.mep (source, date, disclaimer, counts, conventions)

Idempotent: everything it adds is removed first and rebuilt, so running it twice gives the same bytes.
The file is written compactly (separators ',' ':', ensure_ascii False) like build_scene.py, via a .tmp + os.replace.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SYSTEMS = ['dien', 'cap', 'thoat', 'dh']
MEP_DATE = '24/11/2026'
DISCLAIMER = 'Vị trí theo bản vẽ 2023 – phải dò thực tế trước khi khoan, đục'
SRC_TXT = 'Hiện trạng theo hồ sơ thi công 20/5/2023, trang {p}'

SYS_VI = {'dien': 'Điện 2023', 'cap': 'Cấp nước 2023', 'thoat': 'Thoát nước 2023', 'dh': 'Điều hòa 2023'}

# colours: layer colours fixed by the owner brief; lighter / darker variants inside a system
MATERIALS = {
    'mep_dien':       {'c': '#D93A2B', 'name': 'Điện 2023 – thiết bị, đèn, ổ cắm, tuyến dây'},
    'mep_dien_ong':   {'c': '#E58A7F', 'name': 'Điện 2023 – ống thoát khí (quạt hút WC, máy hút mùi)'},
    'mep_cap':        {'c': '#1F6FD1', 'name': 'Cấp nước lạnh 2023 (ống, điểm dùng nước)'},
    'mep_cap_nong':   {'c': '#6A4BC8', 'name': 'Cấp nước nóng 2023 (D25)'},
    'mep_cap_bom':    {'c': '#58A6EE', 'name': 'Ống bơm lên bồn / ống hút bơm 2023 (CB)'},
    'mep_cap_be':     {'c': '#8DB8EC', 'o': 0.5, 'name': 'Bể nước ngầm, lỗ thăm, bồn nước mái 2023'},
    'mep_thoat':      {'c': '#8A5A2B', 'name': 'Thoát nước 2023 – xí, rửa, ống chính'},
    'mep_thoat_mua':  {'c': '#C08A4E', 'name': 'Thoát nước mưa 2023 (TM, phễu thu mái)'},
    'mep_thoat_th':   {'c': '#D6B283', 'name': 'Ống thông hơi 2023 (TH)'},
    'mep_thoat_be':   {'c': '#A9784A', 'o': 0.45, 'name': 'Hầm tự hoại, hố ga, mương thoát 2023'},
    'mep_thoat_gen':  {'c': '#C9B79C', 'o': 0.22, 'name': 'Hộp gen kỹ thuật 2023'},
    'mep_dh':         {'c': '#149C8E', 'name': 'Điều hòa 2023 – dàn lạnh, cục nóng, ống ga'},
    'mep_dh_ngung':   {'c': '#62C3B7', 'name': 'Ống nước ngưng điều hòa 2023'},
    'mep_dh_day':     {'c': '#0E6B62', 'name': 'Dây nguồn điều hòa 2023'},
    'mep_dh_gia':     {'c': '#6F8F8B', 'name': 'Bệ / giá đỡ cục nóng 2023'},
}

TYPE_VI = {
    # điện
    'den_tran': 'Đèn LED ốp trần', 'den_tran_noi': 'Đèn LED nổi', 'den_tuong': 'Đèn ốp tường',
    'den_huynh_quang': 'Đèn huỳnh quang 1,2 m', 'o_cam': 'Ổ cắm điện', 'internet_tv': 'Ổ cắm anten TV',
    'cong_tac': 'Công tắc', 'cong_tac_den_cau_thang': 'Công tắc 2 chiều', 'aptomat': 'CB (aptomat)',
    'tu_dien_tong': 'Tủ điện tổng', 'tu_dien_tang': 'Tủ / hộp điện', 'quat_hut': 'Quạt hút WC',
    'may_hut_mui': 'Máy hút mùi', 'ong_hut_khi': 'Ống thoát khí', 'tuyen_day': 'Tuyến dây điện',
    # cấp nước
    'ong_cap_chinh': 'Ống cấp nước chính', 'ong_cap_nhanh': 'Ống cấp nước lạnh', 'ong_cap_nong': 'Ống cấp nước nóng',
    'ong_bom_len_bon': 'Ống bơm lên bồn', 'ong_hut_bom': 'Ống hút máy bơm', 'be_nuoc_ngam': 'Bể nước ngầm',
    'lo_tham': 'Lỗ thăm bể nước', 'bon_nuoc': 'Bồn nước mái', 'van': 'Van khoá', 'dong_ho_nuoc': 'Đồng hồ nước',
    'may_bom': 'Máy bơm', 'voi': 'Vòi nước', 'lavabo': 'Lavabo – điểm cấp nước', 'bon_cau': 'Bồn cầu – điểm cấp nước',
    'sen_tam': 'Sen tắm – điểm cấp nước', 'bon_tam': 'Bồn tắm – điểm cấp nước', 'chau_rua_bep': 'Chậu rửa bếp – điểm cấp nước',
    'may_giat': 'Máy giặt – điểm cấp nước', 'may_say': 'Máy sấy – điểm cấp nước', 'may_nuoc_nong': 'Bình nước nóng',
    'binh_loc_nuoc': 'Bình lọc nước',
    # thoát nước
    'ong_thoat_rua': 'Ống thoát nước rửa (TB)', 'ong_thoat_xi': 'Ống thoát phân (TP)', 'ong_thoat_chinh': 'Ống thoát chính',
    'ong_thoat_mua': 'Ống thoát nước mưa (TM)', 'ong_thong_hoi': 'Ống thông hơi (TH)', 'phieu_thu_san': 'Phễu thu sàn',
    'cau_thu_mai': 'Cầu chắn rác / phễu thu nước mưa', 'ham_tu_hoai': 'Hầm tự hoại', 'ho_ga': 'Hố ga',
    'muong_thoat_nuoc': 'Mương thoát nước sau nhà', 'diem_xa': 'Điểm xả ra mương', 'hop_gen': 'Hộp gen kỹ thuật',
    # điều hòa
    'dieu_hoa_dan_lanh': 'Dàn lạnh điều hòa', 'dieu_hoa_dan_nong': 'Cục nóng điều hòa', 'gia_do_cuc_nong': 'Bệ đỡ cục nóng',
    'ong_nuoc_ngung': 'Ống nước ngưng điều hòa', 'ong_dan_ga': 'Ống ga điều hòa',
}


def mat_of(sysn, it):
    t = it['type']
    if sysn == 'dien':
        return 'mep_dien_ong' if t == 'ong_hut_khi' else 'mep_dien'
    if sysn == 'cap':
        if t == 'ong_cap_nong':
            return 'mep_cap_nong'
        if t in ('ong_bom_len_bon', 'ong_hut_bom'):
            return 'mep_cap_bom'
        if it['kind'] == 'box':
            return 'mep_cap_be'
        return 'mep_cap'
    if sysn == 'thoat':
        if t in ('ong_thoat_mua', 'cau_thu_mai'):
            return 'mep_thoat_mua'
        if t == 'ong_thong_hoi':
            return 'mep_thoat_th'
        if t == 'hop_gen':
            return 'mep_thoat_gen'
        if it['kind'] == 'box':
            return 'mep_thoat_be'
        return 'mep_thoat'
    if t == 'ong_nuoc_ngung':
        return 'mep_dh_ngung'
    if t == 'tuyen_day':
        return 'mep_dh_day'
    if t == 'gia_do_cuc_nong':
        return 'mep_dh_gia'
    return 'mep_dh'


# ---------------- floors ----------------
# The viewer's floor groups follow the 2026 scene: T1 < +3,60 ≤ T2 < +7,20 ≤ T3. The 2023 roof slab (+7,20) is the T3 floor
# now, so items on the 2023 roof ("MAI" in the digitised files) go to T3; underground items ("MONG") sit under the T1 floor
# and go to T1 (the viewer hides the MONG group unless the foundation layer is on).
FL_MAP = {'MONG': 'T1', 'MAI': 'T3'}
LEVELS = [(3.6, 'T2'), (7.2, 'T3')]


def band(z):
    fl = 'T1'
    for zl, name in LEVELS:
        if z >= zl - 1e-6:
            fl = name
    return fl


def split_riser(z0, z1):
    """[z0, z1] → [(za, zb, floor)] cut at +3,60 / +7,20 (pieces < 1 cm merged into the neighbour)."""
    lo, hi = min(z0, z1), max(z0, z1)
    cuts = [lo] + [zl for zl, _ in LEVELS if lo + 0.01 < zl < hi - 0.01] + [hi]
    return [(cuts[i], cuts[i + 1], band((cuts[i] + cuts[i + 1]) / 2)) for i in range(len(cuts) - 1)]


# ---------------- sizes ----------------
R_MIN = 0.012          # pipes thinner than Ø24 are drawn at r 12 mm so they stay visible
R_CABLE = 0.008        # electrical cable routes
R_UNKNOWN = {'ong_hut_khi': 0.025, 'ong_dan_ga': 0.015, 'ong_nuoc_ngung': R_MIN}

# point markers: (shape, w along the wall, t across the wall, h, anchor)   cyl: (shape, r, None, h, anchor)
# anchor: c = centred on z · top = top at z (ceiling) · bot = bottom at z · floor = from z up (floor drain, above the floor tint)
PT = {
    'o_cam': ('box', .08, .02, .08, 'c'), 'internet_tv': ('box', .08, .02, .08, 'c'),
    'cong_tac': ('box', .08, .02, .08, 'c'), 'cong_tac_den_cau_thang': ('box', .08, .02, .08, 'c'),
    'aptomat': ('box', .08, .05, .12, 'c'), 'tu_dien_tong': ('box', .40, .12, .50, 'c'), 'tu_dien_tang': ('box', .40, .12, .50, 'c'),
    'den_tuong': ('box', .14, .07, .10, 'c'), 'den_tran': ('cyl', .12, None, .03, 'top'), 'den_tran_noi': ('cyl', .12, None, .04, 'top'),
    'quat_hut': ('box', .25, .25, .05, 'top'),
    'van': ('box', .09, .09, .09, 'c'), 'dong_ho_nuoc': ('box', .20, .12, .12, 'c'), 'may_bom': ('box', .40, .25, .30, 'c'),
    'voi': ('box', .08, .08, .12, 'c'), 'lavabo': ('box', .40, .25, .12, 'c'), 'bon_cau': ('box', .36, .25, .30, 'c'),
    'sen_tam': ('box', .12, .06, .12, 'c'), 'bon_tam': ('box', .15, .06, .08, 'c'), 'chau_rua_bep': ('box', .40, .25, .12, 'c'),
    'may_giat': ('box', .12, .06, .12, 'c'), 'may_say': ('box', .12, .06, .12, 'c'), 'may_nuoc_nong': ('box', .70, .40, .40, 'c'),
    'binh_loc_nuoc': ('cyl', .06, None, .30, 'c'),
    'phieu_thu_san': ('box', .12, .12, .02, 'floor'), 'cau_thu_mai': ('cyl', .08, None, .08, 'bot'), 'diem_xa': ('box', .16, .16, .16, 'c'),
}
PT_DEFAULT = ('box', .10, .10, .10, 'c')


def r3(v):
    return round(v + 0.0, 3)


def wall_pieces(S):
    """thin vertical things a wall-mounted marker can sit on: (x0, x1, y0, y1, z0, z1)"""
    out = []
    for w in S.get('walls') or []:
        ax, run, acr = w.get('ax'), w.get('run'), w.get('across')
        hs = w.get('h') or []
        if not (ax and run and acr and hs):
            continue
        z0 = min(min(q[5], q[6]) for q in hs)
        z1 = max(max(q[7], q[8]) for q in hs)
        s0, s1, p0, p1 = min(run), max(run), min(acr), max(acr)
        out.append((s0, s1, p0, p1, z0, z1) if ax == 'x' else (p0, p1, s0, s1, z0, z1))
    for key in ('site', 'railings'):
        for o in S.get(key) or []:
            for q in o.get('b') or []:
                out.append((q[0], q[3], q[1], q[4], q[2], q[5]))
            for q in o.get('h') or []:
                a, s0, s1, p0, p1 = q[:5]
                z0, z1 = min(q[5], q[6]), max(q[7], q[8])
                out.append((s0, s1, p0, p1, z0, z1) if a == 0 else (p0, p1, s0, s1, z0, z1))
    lot = (S.get('site_info') or {}).get('lot') or []
    for a, b in zip(lot, lot[1:] + lot[:1]):        # lot boundary = fence / party walls (not always modelled)
        if abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6:
            out.append((min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), -2.0, 15.0))
    return [p for p in out if min(p[1] - p[0], p[3] - p[2]) <= 0.35 and max(p[1] - p[0], p[3] - p[2]) >= 0.3]


def wall_axis(pieces, x, y, z):
    """'x' if the nearest wall runs along x (marker thin along y), 'y' if along y, None if no wall within 0.4 m"""
    best, ax = 0.4, None
    for x0, x1, y0, y1, z0, z1 in pieces:
        if z < z0 - 0.3 or z > z1 + 0.3:
            continue
        dx = max(x0 - x, 0.0, x - x1)
        dy = max(y0 - y, 0.0, y - y1)
        d = math.hypot(dx, dy)
        if d < best - 1e-9:
            best, ax = d, ('x' if (x1 - x0) >= (y1 - y0) else 'y')
    return ax


def point_geo(it, pieces):
    x, y, z = it['pts'][0]
    shape, a, b, h, anchor = PT.get(it['type'], PT_DEFAULT)
    if it['type'] == 'tu_dien_tang' and 'HỘP' in (it.get('label') or '').upper():
        shape, a, b, h, anchor = 'box', .25, .10, .30, 'c'      # hộp đấu nối chờ cổng (small)
    if anchor == 'c':
        za, zb = z - h / 2, z + h / 2
    elif anchor == 'top':
        za, zb = z - h, z
    elif anchor == 'bot':
        za, zb = z, z + h
    else:                       # floor drain: just above the room floor tint (+12 mm)
        za, zb = z, z + h
    if shape == 'cyl':
        return {'c': [[r3(x), r3(y), r3(za), r3(zb), a]]}
    ax = wall_axis(pieces, x, y, z) if abs(a - b) > 1e-9 else 'x'
    hx, hy = (a / 2, b / 2) if ax in ('x', None) else (b / 2, a / 2)
    return {'b': [[r3(x - hx), r3(y - hy), r3(za), r3(x + hx), r3(y + hy), r3(zb)]]}


def pipe_r(it):
    if it['type'] == 'tuyen_day':
        return R_CABLE
    if it.get('d_mm'):
        return round(max(it['d_mm'] / 2000.0, R_MIN), 4)
    return R_UNKNOWN.get(it['type'], R_MIN)


# ---------------- text ----------------
def clean_label(s):
    s = re.sub(r'\s*\(ký hiệu[^)]*\)', '', s or '').strip()
    return s


REDUNDANT = {'VÒI RỬA', 'NN', 'SẤY', 'GIẶT', 'ĐỒNG HỒ NƯỚC', 'MÁY BƠM', 'BÌNH LỌC NƯỚC', 'ỐNG THOÁT NƯỚC NGƯNG', 'ỐNG DẪN GA',
             'CỤC NÓNG H=200', 'H=200'}


def item_name(sysn, it):
    t, lab, d = it['type'], clean_label(it.get('label')), it.get('d_mm')
    base = 'Dây nguồn điều hòa' if (sysn, t) == ('dh', 'tuyen_day') else TYPE_VI.get(t, t.replace('_', ' '))
    room = it.get('room') or ''
    lab = re.sub(r'^M\.B\s+', '', lab)
    if d:
        lab = re.sub(r'\s*D%d\s*$' % d, '', lab)
        lab = re.sub(r'^D%d\s*[–-]\s*' % d, '', lab)
    stack = re.fullmatch(r'([A-Z]+\d*)\s*-\s*D(\d+)\s*PVC', lab)
    if sysn == 'dien' and lab and t != 'ong_hut_khi':
        name = lab[0].upper() + lab[1:]
    elif stack:                                    # stack code from the shaft table: C1-D34PVC, TP1-D90PVC …
        name = re.sub(r'\s*\([A-Z]+\)$', '', base) + ' ' + stack.group(1) + ' – D' + stack.group(2) + ' PVC'
    else:
        name = base
        if d and it['kind'] in ('pipe', 'riser') and t != 'tuyen_day':
            name += ' D%d' % d
        if re.fullmatch(r'WC\d', lab):
            room = room or lab
        elif lab and lab.upper() not in REDUNDANT and len(lab) <= 40 and not re.fullmatch(r'D\d+', lab):
            if base.lower() in lab.lower():
                name = lab
            elif lab.lower() not in name.lower():
                name += ' – ' + lab
    if room and room.lower() not in name.lower():
        name += ' · ' + room
    return name


def lv(z):
    return '±0,000' if abs(z) < 5e-4 else ('+' if z > 0 else '−') + ('%.3f' % abs(z)).replace('.', ',')


def item_info(sysn, it, name, src_fl):
    parts = [name, SRC_TXT.format(p=it['page'])]
    d, t, k = it.get('d_mm'), it['type'], it['kind']
    if d:
        if t == 'tuyen_day':
            parts.append('Ø%d mm (ống luồn dây)' % d)
        elif k in ('pipe', 'riser'):
            parts.append('Ø%d mm' % d)
        else:
            parts.append('Ø%d mm (ống nối)' % d)
    elif k in ('pipe', 'riser'):
        parts.append('Ø không ghi trên bản vẽ – vẽ tượng trưng')
    if it.get('uncertain'):
        parts.append('(chưa chắc chắn)')
    lab = (it.get('label') or '').strip()
    if lab and clean_label(lab).lower() not in name.lower():
        parts.append('Ký hiệu / chữ trên bản vẽ: "' + lab + '"')
    if k == 'riser':
        zs = [p[2] for p in it['pts']]
        parts.append('Ống đứng %s → %s, chia đoạn theo tầng' % (lv(min(zs)), lv(max(zs))))
    elif src_fl == 'MAI':
        parts.append('Trên sàn mái 2023 (+7,20) – nay là sàn tầng 3')
    elif src_fl == 'MONG':
        parts.append('Ngầm dưới sàn tầng 1')
    note = (it.get('note') or '').strip()
    if note:
        parts.append(note.replace(' | ', '; '))
    parts.append(DISCLAIMER)
    return ' | '.join(p.replace(' | ', '; ') for p in parts)


# ---------------- merge ----------------
def build_objects(S, data):
    pieces = wall_pieces(S)
    objs = []
    for sysn in SYSTEMS:
        for it in data[sysn]['items']:
            src_fl = it['fl']
            fl = FL_MAP.get(src_fl, src_fl)
            name = item_name(sysn, it)
            o = {'id': None, 'fl': fl, 'cat': 'mep', 'sys': sysn, 'mat': mat_of(sysn, it), 'ref': it['id'], 'name': name,
                 'info': item_info(sysn, it, name, src_fl), 'type': it['type'], 'kind': it['kind'], 'd': it.get('d_mm'),
                 'unc': bool(it.get('uncertain')), 'page': it['page'], 'src_fl': src_fl}
            pts = it['pts']
            o['z'] = [r3(min(p[2] for p in pts)), r3(max(p[2] for p in pts))]
            if it['kind'] == 'pipe':
                r = pipe_r(it)
                seg = []
                for p, q in zip(pts, pts[1:]):
                    if math.dist(p, q) < 1e-4:
                        continue
                    seg.append([r3(p[0]), r3(p[1]), r3(p[2]), r3(q[0]), r3(q[1]), r3(q[2]), r])
                o['seg'] = seg
            elif it['kind'] == 'riser':
                r = pipe_r(it)
                (x, y, za), (_, _, zb) = pts[0], pts[-1]
                parts = split_riser(za, zb)
                o['c'] = [[r3(x), r3(y), r3(a), r3(b), r] for a, b, _ in parts]
                o['cfl'] = [f for _, _, f in parts]
                o['fl'] = parts[0][2] if src_fl not in ('SITE',) else 'SITE'
            elif it['kind'] == 'box':
                (x0, y0, z0), (x1, y1, z1) = pts[0], pts[-1]
                o['b'] = [[r3(min(x0, x1)), r3(min(y0, y1)), r3(min(z0, z1)), r3(max(x0, x1)), r3(max(y0, y1)), r3(max(z0, z1))]]
            else:
                o.update(point_geo(it, pieces))
            objs.append(o)
    return objs


def strip_mep(S):
    S.pop('mep', None)
    S.pop('mep_dx', None)                       # MEP-DX (proposal) is rebuilt too
    if isinstance(S.get('layers'), list):
        S['layers'] = [l for l in S['layers'] if not (isinstance(l, dict) and l.get('id') in ('mep', 'mep_dx'))]
    if isinstance(S.get('materials'), dict):
        for k in [k for k in S['materials'] if k.startswith('mep_')]:
            del S['materials'][k]
    if isinstance(S.get('meta'), dict):
        S['meta'].pop('mep', None)
        S['meta'].pop('mep_dx', None)


def max_int_id(S):
    m = 0
    for k, v in S.items():
        if k in ('mep', 'mep_dx') or not isinstance(v, list):
            continue
        for o in v:
            if isinstance(o, dict) and isinstance(o.get('id'), int) and not isinstance(o.get('id'), bool):
                m = max(m, o['id'])
    return m


def merge(S, data):
    strip_mep(S)
    base = (max_int_id(S) // 1000 + 1) * 1000
    objs = build_objects(S, data)
    for i, o in enumerate(objs):
        o['id'] = base + 1 + i
    S.setdefault('materials', {}).update(MATERIALS)
    S.setdefault('layers', []).append({'id': 'mep', 'name': 'Điện nước hiện trạng (2023)', 'default': False,
                                       'sub': [{'id': 'mep_' + s, 'name': SYS_VI[s], 'sys': s} for s in SYSTEMS]})
    counts = {}
    for o in objs:
        c = counts.setdefault(o['sys'], {'n': 0, 'pipe': 0, 'riser': 0, 'point': 0, 'box': 0, 'unc': 0})
        c['n'] += 1
        c[o['kind']] += 1
        c['unc'] += int(o['unc'])
    S.setdefault('meta', {})['mep'] = {
        'title': 'Điện nước hiện trạng (2023)',
        'source': 'HO SO THI CONG 20.5.2023.pdf (APE workshop) – trang 55–69: điện 55–57, điều hòa 58–60, cấp nước 61–63 + 67, 69, thoát nước 64–68',
        'date': MEP_DATE,
        'disclaimer': DISCLAIMER,
        'note': 'Điện nước theo hồ sơ 2023 – vị trí cần dò thực tế',
        'files': ['mep/' + s + '.json' for s in SYSTEMS],
        'generator': '3d/work/web3d/mep/mep_merge.py',
        'ids': [base + 1, base + len(objs)],
        'counts': counts,
        'floors': 'fl theo nhóm tầng của mô hình 2026: mục "MAI" (mái 2023 +7,20) → T3; mục "MONG" (ngầm dưới sàn T1) → T1; '
                  'ống đứng tách tại +3,60 / +7,20, tầng từng đoạn trong cfl; src_fl = tầng ghi trong file số hoá',
        'heights': 'cao độ theo bản vẽ khi có ghi; còn lại theo quy ước: thoát T1 −0,35 dưới nền, thoát T2 trong trần T1 +3,30, '
                   'cấp T1 +0,30 / +3,30, cấp T2 +3,90 / +6,90, ổ cắm +0,40, công tắc +1,20–1,30, đèn trần T1 +3,40 / T2 +7,00, '
                   'đèn tường +2,20, tủ điện +1,50, dàn lạnh sàn +2,80, cục nóng trên mái 2023 +7,20 (xem note từng mục)',
        'geometry': 'seg = ống [x0,y0,z0,x1,y1,z1,r] (r = Ø/2, tối thiểu 0,012 m; tuyến dây 0,008 m); c = ống đứng; '
                    'b = hộp (thiết bị, bể) – ký hiệu điểm vẽ thành khối nhỏ tượng trưng, không theo kích thước thật',
    }
    S['mep'] = objs
    return objs


# =====================================================================================================================
# MEP-DX: proposed điện – cấp nước – thoát nước – điều hòa for the NEW T2 + T3 layout (24/11/2026)
#   source  mep/new_{dien,cap,thoat,dh}.json (items: id, kind, type, fl, flat, pts, d_mm, label, connects_to, circuit, note,
#           uncertain [+ thoat: ref; dh: dup_of, btu, room])
#   output  S["mep_dx"] – same object schema as S["mep"] (+ dx 1, src, flat, circuit, code, dup) so the viewer draws and taps it
#           with the MEP-2023 machinery; sys "<s>_dx" → viewer layer "mep_<s>_dx"; ids from the next thousand above the 2023 ids.
#   floors  item "fl" as written by the designers (T1 / T2 / T3 / MAI = new roof / SITE); risers split at +3,60 / +7,20 / +10,80
#           (the viewer's MAI group starts at +10,80), each piece in the bucket of its floor ("cfl").
# =====================================================================================================================
DX_SYSTEMS = ['dien', 'cap', 'thoat', 'dh']
DX_DATE = '24/11/2026'
DX_HEAD = 'ĐỀ XUẤT 24/11/2026 – KS M&E phải kiểm tra'
DX_DISCLAIMER = ('Đề xuất cho mặt bằng mới T2–T3 để chủ nhà bàn với KS M&E – chưa phải bản vẽ thi công; '
                 'thiết bị, ống ngầm, hầm, bể hiện trạng 2023 phải dò thực tế trước khi khoan, đục')
DX_SYS_VI = {'dien': 'Điện đề xuất', 'cap': 'Cấp nước đề xuất', 'thoat': 'Thoát nước đề xuất', 'dh': 'Điều hòa đề xuất'}
DX_LAYER_COL = {'dien': '#E0218A', 'cap': '#00A6D6', 'thoat': '#E8890C', 'dh': '#2FAE4E'}     # fixed by the brief
DX_MATERIALS = {
    'mep_dien_dx':       {'c': '#E0218A', 'name': 'Điện đề xuất – đèn, ổ cắm, công tắc, thiết bị'},
    'mep_dien_dx_day':   {'c': '#F27DBC', 'name': 'Điện đề xuất – tuyến cáp, ống luồn, máng cáp, tiếp địa'},
    'mep_dien_dx_pccc':  {'c': '#9B1260', 'name': 'Điện đề xuất – PCCC: đèn sự cố, EXIT, đầu báo, tổ hợp chuông–đèn–nút'},
    'mep_dien_dx_tu':    {'c': '#B0186E', 'name': 'Điện đề xuất – tủ điện, công tơ, cầu dao'},
    'mep_dien_dx_ong':   {'c': '#F6B3D7', 'name': 'Điện đề xuất – ống gió quạt hút'},
    'mep_dien_dx_gen':   {'c': '#E0218A', 'o': 0.25, 'name': 'Điện đề xuất – hộp gen điện K-DIEN, tủ rack (mờ)'},
    'mep_cap_dx':        {'c': '#00A6D6', 'name': 'Cấp nước lạnh đề xuất – ống, điểm dùng nước, van, đồng hồ'},
    'mep_cap_dx_nong':   {'c': '#0B6E8E', 'name': 'Cấp nước nóng đề xuất (PPR PN20)'},
    'mep_cap_dx_bom':    {'c': '#6FD6F2', 'name': 'Bơm, ống bơm lên bồn, ống góp, tràn, xả cặn – đề xuất'},
    'mep_cap_dx_be':     {'c': '#7FD3EA', 'o': 0.45, 'name': 'Bồn nước mái 1 500 L, cụm đồng hồ (mờ) – đề xuất'},
    'mep_thoat_dx':      {'c': '#E8890C', 'name': 'Thoát nước đề xuất – xí, rửa, ống góp, phễu, xi phông'},
    'mep_thoat_dx_mua':  {'c': '#FFC04D', 'name': 'Thoát nước mưa đề xuất – máng, ống đứng, phễu'},
    'mep_thoat_dx_th':   {'c': '#F7D7A6', 'name': 'Ống thông hơi đề xuất'},
    'mep_thoat_dx_lo':   {'c': '#9A4F00', 'name': 'Lõi khoan sàn, cửa thông tắc, điểm cắt bịt ống cũ – đề xuất'},
    'mep_thoat_dx_gen':  {'c': '#E8890C', 'o': 0.22, 'name': 'Hộp gen K1, K2, K3, hố thu, giếng thấm (mờ) – đề xuất'},
    'mep_thoat_dx_tran': {'c': '#F2B66A', 'o': 0.16, 'name': 'Trần thả, nắp thăm trần (mờ) – đề xuất'},
    'mep_dh_dx':         {'c': '#2FAE4E', 'name': 'Điều hòa đề xuất – dàn lạnh, dàn nóng, ống gas'},
    'mep_dh_dx_ngung':   {'c': '#8EDC9F', 'name': 'Ống nước ngưng đề xuất'},
    'mep_dh_dx_day':     {'c': '#1D6E33', 'name': 'Dây nguồn dàn nóng, CB, cầu dao cách ly – đề xuất'},
    'mep_dh_dx_lo':      {'c': '#4F8A5B', 'name': 'Lỗ xuyên tường / sàn / mái cho ống gas – đề xuất'},
    'mep_dh_dx_gia':     {'c': '#2FAE4E', 'o': 0.3, 'name': 'Giá đỡ dàn nóng, hộp ống gas (mờ) – đề xuất'},
    'mep_dh_dx_bo':      {'c': '#9AA5A0', 'o': 0.45, 'name': 'Tháo dỡ điều hòa 2023 (mờ) – đề xuất'},
}
DX_TYPE_VI = {
    'den_su_co': 'Đèn chiếu sáng sự cố', 'den_exit': 'Đèn EXIT', 'dau_bao_khoi': 'Đầu báo khói', 'dau_bao_nhiet': 'Đầu báo nhiệt',
    'to_hop_bao_chay': 'Tổ hợp chuông – đèn – nút báo cháy', 'cam_bien': 'Cảm biến chuyển động', 'camera': 'Camera',
    'wifi_ap': 'Wi-Fi AP', 'cong_to': 'Công tơ', 'hop_cong_to': 'Tủ công tơ', 'tu_dien_can': 'Tủ điện căn',
    'tu_dien_chung': 'Tủ điện dùng chung', 'tu_rack': 'Tủ rack', 'cau_dao_cach_ly': 'Cầu dao cách ly', 'cb_dieu_hoa': 'CB điều hòa',
    'dau_cho_dieu_hoa': 'Đầu chờ điều hòa', 'dau_cho_bep_tu': 'Đầu chờ bếp từ', 'dau_noi_binh_nl': 'Đầu nối bình nóng lạnh',
    'cong_tac_2_cuc': 'Công tắc 2 cực', 'o_cam_san': 'Hộp ổ cắm âm sàn', 'o_cam_sac_xe': 'Ổ cắm sạc xe', 'o_cam_ups': 'Ổ cắm UPS',
    'hop_mang': 'Hộp mạng', 'tu_dieu_khien_bom': 'Hộp điều khiển bơm', 'bom_tang_ap': 'Bơm tăng áp', 'phao_dien': 'Phao điện',
    'coc_tiep_dia': 'Cọc tiếp địa', 'day_tiep_dia': 'Dây tiếp địa', 'chong_set_lan_truyen': 'Chống sét lan truyền',
    'cap_ngam': 'Cáp ngầm', 'cap_vao_evn': 'Cáp vào EVN', 'truc_cap': 'Trục cáp', 'mang_cap': 'Máng cáp', 'ong_cho': 'Ống chờ',
    'hop_ky_thuat_dien': 'Hộp gen điện', 'dau_cho_pv': 'Chỗ chờ inverter PV', 'van_khoa_tong': 'Van khóa tổng',
    'van_mot_chieu': 'Van 1 chiều', 'van_cho': 'Tê chờ + van', 'bit_ong': 'Cắt, bịt ống cũ', 'lo_xuyen_mai': 'Lỗ xuyên mái',
    'lo_xuyen_san': 'Lỗ xuyên sàn', 'lo_xuyen_tuong': 'Lỗ xuyên tường', 'lo_khoan_san': 'Lõi khoan sàn', 'lo_thong_tac': 'Cửa thông tắc',
    'binh_tich_ap': 'Bình tích áp', 'hop_dong_ho': 'Cụm đồng hồ nước', 'ong_gop': 'Ống góp', 'ong_tran': 'Ống tràn bồn',
    'ong_xa_can': 'Ống xả cặn', 'mang_xoi': 'Máng xối', 'tran_tha': 'Trần thả', 'nap_tham_tran': 'Nắp thăm trần',
    'ho_thu': 'Hố thu', 'gieng_tham': 'Giếng thấm', 'bay_mo': 'Bẫy mỡ', 'xi_phong': 'Xi phông', 'van_thong_hoi': 'Van thông hơi',
    'dau_thong_hoi': 'Chụp thông hơi', 'phieu_thu_may_giat': 'Phễu thu máy giặt', 'dau_ra_nuoc_ngung': 'Đầu ra nước ngưng',
    'diem_nhan_nuoc_ngung': 'Điểm nhận nước ngưng', 'diem_nhan_tran_bon': 'Điểm nhận ống tràn bồn',
    'xi_phong_nuoc_ngung': 'Xi phông nước ngưng', 'pheu_nuoc_ngung': 'Phễu nước ngưng', 'hop_ong_ga': 'Hộp ống gas',
    'thao_do': 'Tháo dỡ',
}
DX_LEVELS = [(3.6, 'T2'), (7.2, 'T3'), (10.8, 'MAI')]
PCCC_T = {'den_su_co', 'den_exit', 'dau_bao_khoi', 'dau_bao_nhiet', 'to_hop_bao_chay'}
CONDUIT_T = {'tuyen_day', 'cap_ngam', 'cap_vao_evn', 'truc_cap', 'ong_cho', 'day_tiep_dia'}

# extra point markers for the proposal types (same tuple form as PT; 'd' in place of a size = from the item's Ø)
DX_PT = {
    'den_su_co': ('box', .24, .06, .08, 'c'), 'den_exit': ('box', .32, .04, .16, 'c'),
    'dau_bao_khoi': ('cyl', .055, None, .045, 'top'), 'dau_bao_nhiet': ('cyl', .05, None, .045, 'top'),
    'cam_bien': ('cyl', .045, None, .03, 'top'), 'wifi_ap': ('cyl', .10, None, .035, 'top'), 'camera': ('box', .10, .12, .09, 'c'),
    'to_hop_bao_chay': ('box', .12, .05, .28, 'c'), 'cong_to': ('box', .16, .08, .26, 'c'), 'cau_dao_cach_ly': ('box', .12, .09, .18, 'c'),
    'cb_dieu_hoa': ('box', .036, .07, .09, 'c'), 'chong_set_lan_truyen': ('box', .10, .07, .12, 'c'),
    'dau_cho_dieu_hoa': ('box', .08, .03, .08, 'c'), 'dau_cho_bep_tu': ('box', .10, .03, .10, 'c'), 'dau_noi_binh_nl': ('box', .08, .03, .08, 'c'),
    'cong_tac_2_cuc': ('box', .08, .02, .12, 'c'), 'o_cam_san': ('box', .14, .14, .02, 'floor'), 'o_cam_sac_xe': ('box', .10, .05, .14, 'c'),
    'o_cam_ups': ('box', .08, .02, .08, 'c'), 'hop_mang': ('box', .25, .08, .30, 'c'), 'tu_dieu_khien_bom': ('box', .25, .12, .30, 'c'),
    'bom_tang_ap': ('box', .40, .25, .30, 'c'), 'phao_dien': ('cyl', .04, None, .10, 'c'), 'coc_tiep_dia': ('cyl', .03, None, .40, 'c'),
    'dau_cho_pv': ('box', .45, .15, .55, 'c'), 'binh_tich_ap': ('cyl', .13, None, .35, 'c'), 'may_nuoc_nong': ('box', .45, .42, .45, 'c'),
    'van_khoa_tong': ('box', .10, .10, .10, 'c'), 'van_mot_chieu': ('box', .09, .09, .09, 'c'), 'van_cho': ('box', .07, .07, .07, 'c'),
    'bit_ong': ('box', .07, .07, .07, 'c'), 'bay_mo': ('box', .30, .22, .20, 'c'), 'xi_phong': ('box', .07, .07, .14, 'c'),
    'xi_phong_nuoc_ngung': ('box', .07, .07, .14, 'c'), 'dau_ra_nuoc_ngung': ('box', .05, .05, .05, 'c'),
    'diem_nhan_nuoc_ngung': ('box', .06, .06, .06, 'c'), 'diem_nhan_tran_bon': ('box', .08, .08, .08, 'c'),
    'van_thong_hoi': ('cyl', .03, None, .10, 'c'), 'phieu_thu_may_giat': ('box', .14, .14, .02, 'floor'),
    'phieu_thu_san': ('box', .12, .12, .02, 'floor'), 'pheu_nuoc_ngung': ('cyl', .05, None, .10, 'c'), 'thao_do': ('box', .12, .12, .12, 'c'),
    # holes / cores / caps: radius from the item's Ø (+ margin), drawn as a short ring through the slab / roof
    'lo_khoan_san': ('cyl', 'd', .005, .14, 'c'), 'lo_xuyen_san': ('cyl', 'd', .01, .16, 'c'), 'lo_xuyen_mai': ('cyl', 'd', .02, .16, 'c'),
    'lo_thong_tac': ('cyl', 'd', .01, .06, 'c'), 'dau_thong_hoi': ('cyl', 'd', .02, .18, 'bot'),
}


def dx_band(z):
    fl = 'T1'
    for zl, name in DX_LEVELS:
        if z >= zl - 1e-6:
            fl = name
    return fl


def dx_split_riser(z0, z1):
    """like split_riser, at +3,60 / +7,20 / +10,80; a stub < 0,10 m (slab core, pipe end in the slab) joins its neighbour"""
    lo, hi = min(z0, z1), max(z0, z1)
    cuts = [lo] + [zl for zl, _ in DX_LEVELS if lo + 0.10 < zl < hi - 0.10] + [hi]
    return [(cuts[i], cuts[i + 1], dx_band((cuts[i] + cuts[i + 1]) / 2)) for i in range(len(cuts) - 1)]


def dx_mat_of(sysn, it):
    t, k = it['type'], it['kind']
    if sysn == 'dien':
        if t in PCCC_T:
            return 'mep_dien_dx_pccc'
        if t == 'ong_hut_khi':
            return 'mep_dien_dx_ong'
        if t in ('hop_ky_thuat_dien', 'tu_rack'):
            return 'mep_dien_dx_gen'
        if t in ('hop_cong_to', 'tu_dien_can', 'tu_dien_chung', 'tu_dien_tong', 'cong_to', 'cau_dao_cach_ly', 'chong_set_lan_truyen'):
            return 'mep_dien_dx_tu'
        if k in ('pipe', 'riser') or t in ('coc_tiep_dia',):
            return 'mep_dien_dx_day'
        return 'mep_dien_dx'
    if sysn == 'cap':
        if k == 'box':
            return 'mep_cap_dx_be'
        if t == 'ong_cap_nong':
            return 'mep_cap_dx_nong'
        if t in ('ong_bom_len_bon', 'ong_gop', 'ong_tran', 'ong_xa_can', 'may_bom', 'bom_tang_ap', 'binh_tich_ap', 'phao_dien',
                 'van_mot_chieu'):
            return 'mep_cap_dx_bom'
        if t in ('lo_xuyen_mai', 'lo_xuyen_san', 'bit_ong'):
            return 'mep_cap_dx_bom'
        return 'mep_cap_dx'
    if sysn == 'thoat':
        if t in ('ong_thoat_mua', 'cau_thu_mai', 'mang_xoi'):
            return 'mep_thoat_dx_mua'
        if t in ('ong_thong_hoi', 'dau_thong_hoi', 'van_thong_hoi'):
            return 'mep_thoat_dx_th'
        if t in ('tran_tha', 'nap_tham_tran'):
            return 'mep_thoat_dx_tran'
        if k == 'box':
            return 'mep_thoat_dx_gen'
        if t in ('lo_khoan_san', 'lo_thong_tac', 'bit_ong'):
            return 'mep_thoat_dx_lo'
        return 'mep_thoat_dx'
    # dh
    if t == 'thao_do':
        return 'mep_dh_dx_bo'
    if t == 'ong_nuoc_ngung' or t in ('xi_phong_nuoc_ngung', 'pheu_nuoc_ngung'):
        return 'mep_dh_dx_ngung'
    if t in ('tuyen_day', 'cau_dao_cach_ly', 'cb_dieu_hoa'):
        return 'mep_dh_dx_day'
    if t in ('lo_xuyen_tuong', 'lo_xuyen_san', 'lo_xuyen_mai'):
        return 'mep_dh_dx_lo'
    if t in ('gia_do_cuc_nong', 'hop_ong_ga'):
        return 'mep_dh_dx_gia'
    return 'mep_dh_dx'


def dx_dup(sysn, it):
    """dh items that copy a new_dien route / isolator (drawn slightly thinner inside it, so no z-fighting when both layers are on)"""
    if sysn != 'dh':
        return []
    d = it.get('dup_of')
    if d:
        return list(d) if isinstance(d, list) else [d]
    m = re.search(r'\(=\s*(dx-dien-\d+)\)', it.get('label') or '')
    return [m.group(1)] if m else []


def dx_pipe_r(it):
    t, d = it['type'], it.get('d_mm')
    if t == 'tuyen_day':
        return R_CABLE
    if t == 'mang_cap':
        return 0.04
    if t == 'mang_xoi':
        return 0.06
    if t == 'ong_dan_ga':
        return 0.015            # copper pair + insulation, shown thicker than the bare Ø
    if d:
        return round(max(d / 2000.0, R_MIN), 4)
    return R_MIN


def dx_point_geo(it, pieces):
    x, y, z = it['pts'][0]
    t, d = it['type'], it.get('d_mm')
    spec = DX_PT.get(t) or PT.get(t, PT_DEFAULT)
    shape, a, b, h, anchor = spec
    if a == 'd':                                     # ring sized from the Ø
        a, b = (d / 2000.0 if d else 0.04) + b, None
    if t == 'lo_xuyen_tuong':                        # wall sleeve: square Ø+2 cm on the wall face, through the wall (0,16)
        s = (d or 50) / 1000.0 + 0.02
        shape, a, b, h, anchor = 'box', s, .16, s, 'c'
    if anchor == 'c':
        za, zb = z - h / 2, z + h / 2
    elif anchor == 'top':
        za, zb = z - h, z
    elif anchor == 'bot':
        za, zb = z, z + h
    else:                                            # on the floor, just above the room floor tint (+12 mm)
        za, zb = z + 0.002, z + 0.002 + h
    if shape == 'cyl':
        return {'c': [[r3(x), r3(y), r3(za), r3(zb), round(a, 4)]]}
    ax = wall_axis(pieces, x, y, z) if abs(a - b) > 1e-9 else 'x'
    hx, hy = (a / 2, b / 2) if ax in ('x', None) else (b / 2, a / 2)
    return {'b': [[r3(x - hx), r3(y - hy), r3(za), r3(x + hx), r3(y + hy), r3(zb)]]}


def fmt_d(d):
    if d is None:
        return ''
    return ('%d' % d) if abs(d - round(d)) < 1e-9 else ('%g' % d).replace('.', ',')


def short(s, n=44):
    s = re.sub(r'\s+', ' ', (s or '').strip())
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(' ', 1)[0]
    return (cut if len(cut) > n * 0.6 else s[:n]).rstrip(' ,;–-') + '…'


def dx_lookup(data23, data_dx):
    look = {}
    for sysn in SYSTEMS:
        for it in data23[sysn]['items']:
            look[it['id']] = '2023: ' + short(item_name(sysn, it), 38)
    for sysn in DX_SYSTEMS:
        for it in data_dx[sysn]['items']:
            look[it['id']] = short(it.get('label') or DX_TYPE_VI.get(it['type'], it['type']), 40)
    return look


def dx_conn(c, look):
    c = str(c).strip()
    if c.startswith('scene:'):
        return 'mô hình ' + c[6:].strip()
    if c.startswith('concept:'):
        return 'khái niệm ' + c[8:].strip()
    lab = look.get(c)
    return c + ' (' + lab + ')' if lab else c


def dx_name(it):
    lab = re.sub(r'\s+', ' ', (it.get('label') or '').strip())
    if not lab:
        lab = DX_TYPE_VI.get(it['type']) or TYPE_VI.get(it['type'], it['type'].replace('_', ' '))
        if it.get('flat'):
            lab += ' · ' + it['flat']
    return lab


def dx_info(sysn, it, name, look, dup):
    parts = [DX_HEAD, name]
    t, k, d = it['type'], it['kind'], it.get('d_mm')
    if t == 'mang_cap':
        parts.append('Máng cáp 100 × 50 mm có nắp')
    elif d:
        parts.append('Ø%s mm' % fmt_d(d) + (' (ống luồn dây)' if t in CONDUIT_T else ' (ống đồng, ống lớn của cặp)' if t == 'ong_dan_ga' else
                                           '' if k in ('pipe', 'riser') else ' (ống nối / lỗ)'))
    if it.get('circuit'):
        parts.append('Mạch: ' + str(it['circuit']))
    if it.get('flat'):
        parts.append('Căn / khu: ' + it['flat'])
    if it.get('btu'):
        parts.append('Công suất %s BTU/h' % format(int(it['btu']), ',').replace(',', ' '))
    conn = [dx_conn(c, look) for c in (it.get('connects_to') or [])]
    if conn:
        parts.append('Nối với: ' + '; '.join(conn[:8]) + (' … (+%d)' % (len(conn) - 8) if len(conn) > 8 else ''))
    if dup:
        parts.append('Bản chép của ' + ', '.join(dup) + ' ở lớp Điện đề xuất – chỉ làm một lần')
    if it.get('uncertain'):
        parts.append('(chưa chắc chắn)')
    if k == 'riser':
        zs = [p[2] for p in it['pts']]
        parts.append('Ống đứng %s → %s, chia đoạn theo tầng' % (lv(min(zs)), lv(max(zs))))
    note = re.sub(r'\s+', ' ', (it.get('note') or '').strip())
    if note:
        parts.append(note if len(note) <= 450 else note[:450].rsplit(' ', 1)[0] + ' … (xem đủ trong file nguồn)')
    parts.append('Nguồn: mep/new_%s.json · %s' % (sysn, it['id']))
    return ' | '.join(p.replace(' | ', '; ') for p in parts)


def build_dx_objects(S, data23, data_dx):
    pieces = wall_pieces(S)
    look = dx_lookup(data23, data_dx)
    objs = []
    for sysn in DX_SYSTEMS:
        for it in data_dx[sysn]['items']:
            src_fl = it['fl']
            name = dx_name(it)
            dup = dx_dup(sysn, it)
            d = it.get('d_mm')
            o = {'id': None, 'fl': src_fl, 'cat': 'mep', 'sys': sysn + '_dx', 'mat': dx_mat_of(sysn, it), 'ref': it['id'], 'name': name,
                 'info': dx_info(sysn, it, name, look, dup), 'type': it['type'], 'kind': it['kind'],
                 'd': None if (d is None or it['type'] == 'mang_cap') else (int(round(d)) if abs(d - round(d)) < 1e-9 else d),
                 'unc': bool(it.get('uncertain')), 'dx': 1, 'src': 'new_%s.json' % sysn}
            if it.get('flat'):
                o['flat'] = it['flat']
            if it.get('circuit'):
                o['circuit'] = str(it['circuit'])
            if it.get('ref') and it['ref'] != it['id']:
                o['code'] = it['ref']
            if dup:
                o['dup'] = dup
            pts = it['pts']
            o['z'] = [r3(min(p[2] for p in pts)), r3(max(p[2] for p in pts))]
            k = 0.7 if dup else 1.0
            if it['kind'] == 'pipe':
                r = round(dx_pipe_r(it) * k, 4)
                o['seg'] = [[r3(p[0]), r3(p[1]), r3(p[2]), r3(q[0]), r3(q[1]), r3(q[2]), r]
                            for p, q in zip(pts, pts[1:]) if math.dist(p, q) >= 1e-4]
            elif it['kind'] == 'riser':
                r = round(dx_pipe_r(it) * k, 4)
                (x, y, za), (_, _, zb) = pts[0], pts[-1]
                parts = dx_split_riser(za, zb)
                o['c'] = [[r3(x), r3(y), r3(a), r3(b), r] for a, b, _ in parts]
                o['cfl'] = [f for _, _, f in parts]
                o['fl'] = parts[0][2] if src_fl != 'SITE' else 'SITE'
            elif it['kind'] == 'box':
                (x0, y0, z0), (x1, y1, z1) = pts[0], pts[-1]
                q = [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)]
                if it['type'] in ('dieu_hoa_dan_lanh', 'dieu_hoa_dan_nong'):      # same place as the model's AC units → 8 mm larger
                    q = [q[0] - .008, q[1] - .008, q[2] - .008, q[3] + .008, q[4] + .008, q[5] + .008]
                o['b'] = [[r3(v) for v in q]]
            else:
                o.update(dx_point_geo(it, pieces))
            if dup and it['kind'] in ('point', 'box'):                           # copy inside the original: 15 % smaller
                for key in ('b',):
                    for q in o.get(key) or []:
                        cx, cy, cz = (q[0] + q[3]) / 2, (q[1] + q[4]) / 2, (q[2] + q[5]) / 2
                        q[:] = [r3(cx + (q[0] - cx) * .85), r3(cy + (q[1] - cy) * .85), r3(cz + (q[2] - cz) * .85),
                                r3(cx + (q[3] - cx) * .85), r3(cy + (q[4] - cy) * .85), r3(cz + (q[5] - cz) * .85)]
                for q in o.get('c') or []:
                    q[4] = round(q[4] * .85, 4)
            objs.append(o)
    return objs


def merge_dx(S, data23, data_dx, last_id):
    base = (last_id // 1000 + 1) * 1000
    objs = build_dx_objects(S, data23, data_dx)
    for i, o in enumerate(objs):
        o['id'] = base + 1 + i
    S.setdefault('materials', {}).update(DX_MATERIALS)
    S.setdefault('layers', []).append({'id': 'mep_dx', 'name': 'Điện nước đề xuất (T2–T3)', 'default': False,
                                       'sub': [{'id': 'mep_%s_dx' % s, 'name': DX_SYS_VI[s], 'sys': s + '_dx', 'c': DX_LAYER_COL[s]}
                                               for s in DX_SYSTEMS]})
    counts = {}
    for o in objs:
        c = counts.setdefault(o['sys'], {'n': 0, 'pipe': 0, 'riser': 0, 'point': 0, 'box': 0, 'unc': 0, 'dup': 0, 'fl': {}})
        c['n'] += 1
        c[o['kind']] += 1
        c['unc'] += int(o['unc'])
        c['dup'] += int(bool(o.get('dup')))
        c['fl'][o['fl']] = c['fl'].get(o['fl'], 0) + 1
    S.setdefault('meta', {})['mep_dx'] = {
        'title': 'Điện nước đề xuất (T2–T3)',
        'status': 'đề xuất – KS M&E phải kiểm tra',
        'date': DX_DATE,
        'head': DX_HEAD,
        'disclaimer': DX_DISCLAIMER,
        'note': 'Đề xuất – cần KS M&E kiểm tra',
        'files': ['mep/new_%s.json' % s for s in DX_SYSTEMS],
        'summary': 'mep/de_xuat_T2T3.md',
        'generator': '3d/work/web3d/mep/mep_merge.py (MEP-DX)',
        'ids': [base + 1, base + len(objs)],
        'counts': counts,
        'layer_colors': {'mep_%s_dx' % s: DX_LAYER_COL[s] for s in DX_SYSTEMS},
        'floors': 'fl theo file đề xuất (T1 / T2 / T3 / MAI = mái mới / SITE); ống đứng tách tại +3,60 / +7,20 / +10,80, tầng từng '
                  'đoạn trong cfl',
        'duplicates': 'mục dh có dup = bản chép tuyến cáp / cầu dao của lớp Điện đề xuất: vẽ nhỏ hơn 30 % (ống) / 15 % (khối) '
                      'nằm trong bản gốc – thi công một lần',
        'geometry': 'như meta.mep: seg = ống [x0,y0,z0,x1,y1,z1,r]; c = ống đứng / lỗ khoan (vòng tròn); b = hộp – ký hiệu điểm '
                    'vẽ thành khối nhỏ tượng trưng; ống gas vẽ r 15 mm (cặp ống + bảo ôn), máng cáp r 40 mm, máng xối r 60 mm',
    }
    S['mep_dx'] = objs
    return objs


def dump(S):
    return json.dumps(S, ensure_ascii=False, separators=(',', ':'))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    path = args[0]
    with open(path, encoding='utf-8') as f:
        S = json.load(f)
    data = {}
    for s in SYSTEMS:
        with open(os.path.join(HERE, s + '.json'), encoding='utf-8') as f:
            data[s] = json.load(f)
    objs = merge(S, data)
    dx = []
    if '--only-2023' not in sys.argv:
        data_dx = {}
        for s in DX_SYSTEMS:
            with open(os.path.join(HERE, 'new_' + s + '.json'), encoding='utf-8') as f:
                data_dx[s] = json.load(f)
        dx = merge_dx(S, data, data_dx, objs[-1]['id'] if objs else max_int_id(S))
    out = dump(S)
    json.loads(out)
    ids = [o['id'] for k, v in S.items() if isinstance(v, list) for o in v if isinstance(o, dict) and isinstance(o.get('id'), int)]
    if len(ids) != len(set(ids)):
        sys.exit('duplicate integer ids after merge')
    if '--dry-run' in sys.argv:
        print('dry run: %d MEP objects + %d proposal objects, %d bytes' % (len(objs), len(dx), len(out.encode())))
        return
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(out)
    os.replace(tmp, path)
    for lst in (objs, dx):
        if not lst:
            continue
        by = {}
        for o in lst:
            by[o['sys']] = by.get(o['sys'], 0) + 1
        print('%s: %d MEP objects (%s), ids %d–%d' % (path, len(lst), ', '.join('%s %d' % kv for kv in by.items()), lst[0]['id'], lst[-1]['id']))


if __name__ == '__main__':
    main()
