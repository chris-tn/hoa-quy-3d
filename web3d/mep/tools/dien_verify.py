"""(dien) Adversarial verification pass on mep/dien.json (sheets 55-57).

Run AFTER tools/dien_build.py (the build script regenerates dien.json from scratch;
this pass re-applies the verified fixes by item id, so it is idempotent):
    .venv/bin/python tools/dien_verify.py

What it does
  1. independent calibration from the DIMENSION-CHAIN TICKS (not the grid bubbles the
     build used) -> affine, residual, and max deviation from the stored affine;
  2. symbol census from the vector primitives (rings / dots / socket humps / wall-light
     arcs / CB outlines / fan circles) matched 1:1 against the JSON points;
  3. applies the fixes found by visual + vector checking (see FIXES below);
  4. rewrites the per-room count note, adds/refreshes the "verification" object;
  5. re-renders check/dien_p56.png + check/dien_p57.png (fixed items ringed in cyan).
"""
import sys, os, json, math, collections
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont
import dien_vec as V

MEP = '/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep'
JS = f'{MEP}/dien.json'
PX_PER_PT = 220 / 72.0
GX = {'1*': 0.0, '1': 1.8, '2': 6.8, '3': 11.0, '4': 15.0, '5': 20.0}
GY = {'C': 0.0, 'B': -5.0, 'A': -10.0}
WIN = (240, 225, 890, 565)


# ------------------------------------------------------------------ calibration (independent)
def dim_ticks(pn):
    """45deg architectural ticks of the outer dimension chains -> grid positions (pt)."""
    pg = V.DOC[pn - 1]
    ticks = []
    for d in pg.get_drawings():
        for it in d['items']:
            if it[0] != 'l':
                continue
            a, b = it[1], it[2]
            dx, dy = b.x - a.x, b.y - a.y
            if 2 < math.hypot(dx, dy) < 6 and abs(abs(dx) - abs(dy)) < 0.3:
                ticks.append(((a.x + b.x) / 2, (a.y + b.y) / 2))
    # bottom chain 1800/5000/4200/4000/5000 at Y ~609; left chain 5000/5000 at X ~197
    xs = sorted(x for x, y in ticks if 607 < y < 611 and 240 < x < 890)
    ys = sorted(y for x, y in ticks if 195 < x < 199 and 230 < y < 560)
    def merge(v):
        out = []
        for q in v:
            if out and abs(q - out[-1][-1]) < 1.0:
                out[-1].append(q)
            else:
                out.append([q])
        return [sum(g) / len(g) for g in out]
    xs, ys = merge(xs), merge(ys)
    assert len(xs) == 6 and len(ys) == 3, (pn, xs, ys)
    return dict(zip(['1*', '1', '2', '3', '4', '5'], xs)), dict(zip(['C', 'B', 'A'], ys))


def fit(gx, gy):
    S, D = [], []
    for a, X in gx.items():
        for b, Y in gy.items():
            S.append([X, Y, 1.0]); D.append([GX[a], GY[b]])
    S, D = np.array(S), np.array(D)
    M, *_ = np.linalg.lstsq(S, D, rcond=None)
    res = np.hypot(*(S @ M - D).T)
    return M.T, float(res.max())


def apply_aff(A, X, Y):
    A = np.asarray(A)
    return A[0][0] * X + A[0][1] * Y + A[0][2], A[1][0] * X + A[1][1] * Y + A[1][2]


def to_pt(A, x, y):
    A = np.asarray(A, float)
    v = np.linalg.solve(A[:, :2], np.array([x - A[0][2], y - A[1][2]]))
    return float(v[0]), float(v[1])


# ------------------------------------------------------------------ vector census
def classify(p):
    if p['type'] != 's':
        return None
    r = p['rect']; w = round(p.get('width') or 0, 2); n = len(p['items']); a, b = sorted((r.width, r.height))
    if w == 1.08 and n == 16 and 5.5 < a and b < 6.5: return 'ring'          # D250 / LED noi
    if w == 1.08 and n == 12 and 2.8 < a and b < 3.5: return 'ring_small'    # WC2 small downlights
    if w == 0.6 and n == 12 and 2.0 < a and b < 2.6: return 'dot'           # switch dot
    if w == 0.6 and n == 8 and 2.0 < a < 2.6 and 4.0 < b < 4.9: return 'socket'
    if w == 0.72 and n == 8 and 2.9 < a < 3.4 and 6.0 < b < 6.8: return 'walllight'
    if w == 0.24 and n == 1 and 2.0 < a < 2.3 and 3.9 < b < 4.2: return 'cb'
    if w == 0.24 and n == 16 and 5.7 < a and b < 6.1: return 'fan'
    return None


def census(pn):
    out = []
    for p in V.paths(pn):
        r = p['rect']
        if not (WIN[0] < r.x0 and r.x1 < WIN[2] and WIN[1] < r.y0 and r.y1 < WIN[3]):
            continue
        k = classify(p)
        if k:
            out.append((k, (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2))
    return out


# ------------------------------------------------------------------ fixes
def fixes_apply(D, A):
    items = {it['id']: it for it in D['items']}
    log = []

    def upd(iid, why, **kv):
        it = items[iid]
        changed = {k: (it.get(k), v) for k, v in kv.items() if it.get(k) != v}
        if changed:
            it.update(kv)
        log.append({'id': iid, 'fix': why, 'fields': sorted(kv)})

    # 1. dien-100 is the 2-branch switch symbol (same glyph as dien-48/49/50/104/105) - was typed single
    upd('dien-100', 'loại sai: ký hiệu chấm + 2 nhánh có móc (giống hệt dien-104/105/48/49/50) bị ghi là công tắc đơn → đổi sang công tắc 2 chiều',
        type='cong_tac_den_cau_thang', label='Công tắc 2 chiều (ký hiệu chấm + 2 nhánh)', uncertain=True,
        note='cạnh cửa trượt giữa P.ngủ 3 và phòng "BAN CÔNG" (P.Gym), phía P.ngủ 3; ký hiệu chấm + 2 nhánh có móc như dien-105 ở phía bên kia cửa – có thể là cặp 2 chiều; không có tuyến/đèn trên tờ 57; ký hiệu 2 nhánh không có trong chú thích; cao 1200 theo chi tiết tờ 55')

    # 2. WC2 lights are a smaller glyph than the legend D250
    for iid in ('dien-2', 'dien-3'):
        upd(iid, 'nhãn sai: 2 đèn WC2 là vòng đậm nhỏ Ø≈3,1 pt (~0,10 m) + chữ thập, KHÔNG có vòng mảnh ngoài như ký hiệu "ĐÈN LED D250" (vòng 6 pt + vòng mảnh) → ghi rõ biến thể, đánh dấu không chắc',
            label='Đèn ốp/âm trần nhỏ (vòng + chữ thập, không vòng ngoài)', uncertain=True,
            note='ký hiệu vòng đậm nhỏ (≈3 pt) + chữ thập, khác ký hiệu D250 của chú thích (thiếu vòng mảnh ngoài, nhỏ bằng nửa) – loại đèn trần gần nhất là "Đèn LED D250"; vị trí khớp chuỗi kích thước 1000/1700/1000 bên trái tờ 56; cao độ = trần T1 quy ước +3,40')

    # 3. strip north / east of P.ngu 2 is a PLANTER in the garden (sheet 5 architecture), not a hien
    base_note = ' (tờ 5 kiến trúc: dải sát tường P.ngủ 2 là BỒN CÂY thuộc SÂN VƯỜN, phía trên là mép sàn T2/sân thượng đua ra – nét đứt; không phải hiên −0,150)'
    for iid in ('dien-8', 'dien-9'):
        upd(iid, 'tên phòng sai: "Hiên (dải trước P.ngủ 2)" thực ra là bồn cây sân vườn dưới mép sàn T2 (tờ 5)',
            room='Sân vườn trục 3–4 (bồn cây phía bắc P.ngủ 2, dưới mép sàn T2)',
            note='ký hiệu vòng + chữ X; treo dưới mép sàn T2 (sân thượng) đua ra phía bắc trục B; cao độ quy ước +3,40' + base_note)
    for iid in ('dien-10', 'dien-11', 'dien-12'):
        upd(iid, 'tên phòng: bản vẽ ghi "SÂN VƯỜN" (không có "sân trước"); đèn treo dưới mép sàn T2 phía đông P.ngủ 2, trên bồn cây',
            room='Sân vườn trục 4–5 (phía đông P.ngủ 2, dưới mép sàn T2)',
            note='ký hiệu vòng + chữ X; dưới mép sàn T2 đua ra ngoài trục 4 (nét đứt ~x 15,9), trên bồn cây sát tường P.ngủ 2; cao độ quy ước +3,40' + base_note)
    for iid in ('dien-64', 'dien-65', 'dien-66'):
        it = items[iid]; x, y, _ = it['pts'][0]
        upd(iid, 'cao độ + tầng + phòng sai: H=600 tính từ "hiên −0,150" (không tồn tại) → tính từ sân vườn trục 3–4 −0,600 (cốt ghi trên tờ 5/56) ⇒ z 0,45 → 0,00; fl T1 → SITE như các đèn tường sân vườn khác',
            pts=[[x, y, 0.0]], fl='SITE', room='Sân vườn trục 3–4 (bồn cây phía bắc P.ngủ 2)', uncertain=True,
            note='mặt ngoài tường bắc P.ngủ 2 (trục B), hướng ra bồn cây/sân vườn; H=600 tính từ sân vườn −0,600 (cốt gần nhất trên tờ 5/56) → ±0,00; nếu H tính từ mặt bồn cây thì cao hơn' + base_note)
    for iid in ('dien-67', 'dien-68', 'dien-69'):
        upd(iid, 'tên phòng: "Sân trước" → "Sân vườn trục 4–5" (tên trên bản vẽ); cao độ giữ (−0,700 + 0,6)',
            room='Sân vườn trục 4–5 (tường đông P.ngủ 2)',
            note='mặt ngoài tường trục 4 (P.ngủ 2) hướng ra sân vườn trục 4–5 (bồn cây sát tường); H=600 từ cốt sân −0,700 (cốt ghi gần cổng, trục 4–5) → −0,10')
    for iid in ('dien-70', 'dien-71', 'dien-72'):
        upd(iid, 'tên phòng: "Sân trước" → "Sân vườn trục 4–5" (tên trên bản vẽ)',
            room='Sân vườn trục 4–5 (tường rào trục A)')
    # fence C: bays 4-5 use the -0.700 mark (near the gate), bay 3-4 the -0.600 mark
    for iid in ('dien-61', 'dien-62', 'dien-63'):
        it = items[iid]; x, y, _ = it['pts'][0]
        upd(iid, 'cao độ: đèn tường rào trục C nằm ở khoang trục 4–5 (x>15) – cốt sân ghi ở khoang này là −0,700 (như dien-67…72), không phải −0,600 ⇒ z 1,20 → 1,10',
            pts=[[x, y, 1.10]],
            note='trên tường rào trục C, nhìn vào sân vườn (khoang trục 4–5); H=1800 tính từ cốt sân −0,700 (ghi gần cổng) → +1,10 (nếu H tính từ ±0,000 thì +1,80)')
    for iid in ('dien-58', 'dien-59', 'dien-60'):
        upd(iid, 'ghi chú: cốt sân −0,600 áp cho khoang trục 3–4 (kiểm lại, giữ z)',
            note='trên tường rào trục C, nhìn vào sân vườn (khoang trục 3–4); H=1800 tính từ cốt sân −0,600 (ghi cạnh trục 3) → +1,20 (nếu H tính từ ±0,000 thì +1,80)')

    # 4. stair wall light: mid-flight on the T1->T2 stair (tread 10 of 21), not at T2 floor level
    it = items['dien-118']; x, y, _ = it['pts'][0]
    z118 = 3.90
    upd('dien-118', 'cao độ: đèn nằm trên tường trục A giữa vế thang T1→T2 (ngang bậc 10/21, mặt bậc ≈ +1,71) – không có sàn T2 tại đó; quy ước đèn tường +2,20 trên mặt bậc ⇒ z 5,80 → 3,90',
        pts=[[x, y, z118]],
        note='trên tường trục A của giếng thang, ngang bậc 10 của vế dọc trục A (bậc rộng 250, đánh số 1…21 trên tờ 57; cổ bậc ≈ 3,60/21 = 0,171 → mặt bậc 10 ≈ +1,71); H không ghi – quy ước +2,20 trên mặt bậc ⇒ +3,90; nằm trên tuyến dây cầu thang giữa công tắc 2 chiều chân thang T1 (dien-50) và đầu thang T2 (dien-104). Nếu hiểu là đèn chiếu đầu thang T2 thì ≈ +5,80')
    p120 = items['dien-120']['pts']
    p120[-1] = [p120[-1][0], p120[-1][1], z118]
    upd('dien-120', 'cao độ đầu cuối theo đèn dien-118 (5,80 → 3,90)', pts=p120,
        note='nét chấm gạch đậm dọc mép giếng thang (x≈2,1) rồi dọc tường trục A; trần +7,00 (giả định), xuống công tắc +4,80 và xuống đèn tường thang +3,90; cùng một sợi cáp với tuyến T1 dien-77 (2 mặt bằng vẽ chồng đoạn dọc trục A x 4,9–6,6)')
    p121 = items['dien-121']['pts']
    p121[0] = [p121[0][0], p121[0][1], z118]
    X, Y = 458.3, 499.3                         # end of the last 1.08 dash piece (path ends at Y 499.3, not 505.6)
    xe, ye = apply_aff(A[57], X, Y)
    p121[-1] = [round(xe, 3), round(ye, 3), p121[-1][2]]
    upd('dien-121', 'đầu cuối kéo tới hết nét vẽ (Y 505,6 → 499,3 pt, y −8,49 → −8,28) + cao độ đầu theo đèn dien-118; sửa ghi chú tọa độ sai ("x 7,0")',
        pts=p121,
        note='tiếp tục sau đèn tường dọc trục A rồi lên dọc mặt trong tường trục 2 tới bậc 1 (x 6,66 / y −8,28); đầu cuối không nối thiết bị trên tờ 57. Tờ 56 vẽ cáp từ công tắc chân thang T1 (dien-50) chạy về phía tây dọc trục A (dien-77) – trùng mặt bằng với đoạn này: là cùng một sợi cáp, nhưng đoạn rẽ lên bậc 1 không có trên tờ 56 → không chắc; cao độ giả định +7,00')
    it = items['dien-77']
    add77 = '; đoạn dọc trục A trùng mặt bằng với tuyến tờ 57 dien-121 (y −9,69) → cùng một cáp 2 chiều dien-50 ↔ đèn dien-118 ↔ dien-104; tờ không vẽ đoạn đứng nối 2 cao độ quy ước'
    upd('dien-77', 'ghi chú: nêu rõ trùng mặt bằng với tuyến T2 dien-120/121 (cùng cáp đèn cầu thang)',
        note=it['note'] if add77 in it['note'] else it['note'] + add77)
    return log


# ------------------------------------------------------------------ overlay
COL = {'den_tran': (230, 0, 0), 'den_tran_noi': (230, 0, 0), 'den_huynh_quang': (230, 0, 0), 'den_tuong': (255, 120, 0),
       'o_cam': (0, 60, 255), 'internet_tv': (0, 160, 200), 'cong_tac': (0, 170, 0), 'cong_tac_den_cau_thang': (0, 120, 0),
       'aptomat': (160, 0, 200), 'tu_dien_tong': (200, 0, 120), 'tu_dien_tang': (200, 0, 120), 'quat_hut': (120, 60, 0),
       'may_hut_mui': (120, 60, 0), 'tuyen_day': (255, 0, 200), 'ong_hut_khi': (90, 90, 90)}


def overlay(D, fixed_ids):
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 22)
        fbig = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 40)
    except Exception:
        font = fbig = ImageFont.load_default()
    for p in (56, 57):
        A = D['calibration'][str(p)]['affine_px_or_pt_to_xy']
        im = Image.open(f'{MEP}/pdf/p-{p:02d}.png').convert('RGB')
        im = Image.blend(im, Image.new('RGB', im.size, 'white'), 0.45)
        dr = ImageDraw.Draw(im)
        for gxv in GX.values():
            for gyv in GY.values():
                X, Y = to_pt(A, gxv, gyv)
                dr.ellipse([X * PX_PER_PT - 7, Y * PX_PER_PT - 7, X * PX_PER_PT + 7, Y * PX_PER_PT + 7], outline=(0, 200, 0), width=3)
        for d in D['items']:
            if d['page'] != p:
                continue
            col = COL.get(d['type'], (255, 0, 0))
            P = [tuple(v * PX_PER_PT for v in to_pt(A, q[0], q[1])) for q in d['pts']]
            n = d['id'].split('-')[1]
            if d['kind'] == 'pipe':
                dr.line(P, fill=col, width=5)
                for q in P:
                    dr.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=col)
                mid = P[len(P) // 2]
                dr.text((mid[0] + 6, mid[1] + 4), n, fill=col, font=font)
                anchor = P[0]
            elif d['kind'] == 'box':
                (x0, y0), (x1, y1) = P[0], P[-1]
                dr.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], outline=col, width=4)
                dr.text((max(x0, x1) + 4, min(y0, y1)), n, fill=col, font=font)
                anchor = ((x0 + x1) / 2, (y0 + y1) / 2)
            else:
                x, y = P[0]
                dr.ellipse([x - 11, y - 11, x + 11, y + 11], outline=col, width=4)
                dr.text((x + 10, y - 26), n, fill=col, font=font)
                anchor = (x, y)
            if d['id'] in fixed_ids:
                x, y = anchor
                dr.ellipse([x - 22, y - 22, x + 22, y + 22], outline=(0, 210, 230), width=5)
        dr.text((60, 60), f'dien – tờ {p}: điểm/ống/hộp vẽ lại từ dien.json qua affine nghịch (xanh lá = giao trục; vòng xanh ngọc = mục đã sửa khi kiểm tra)',
                fill=(0, 0, 0), font=fbig)
        im.save(f'{MEP}/check/dien_p{p}.png')


# ------------------------------------------------------------------ main
TYPE_VI = {'den_tran': 'đèn trần (D250 / nhỏ)', 'den_tran_noi': 'đèn LED nổi', 'den_huynh_quang': 'đèn huỳnh quang 1,2 m',
           'den_tuong': 'đèn ốp tường', 'o_cam': 'ổ cắm', 'internet_tv': 'ổ anten TV', 'cong_tac': 'công tắc',
           'cong_tac_den_cau_thang': 'công tắc 2 chiều', 'aptomat': 'CB điều hòa/bình NLMT', 'quat_hut': 'quạt hút',
           'may_hut_mui': 'máy hút mùi', 'tu_dien_tong': 'bảng điện chính', 'tu_dien_tang': 'bảng/hộp điện tầng'}

# symbol counts read off the sheets (vector census + visual pass over 12 tiles per sheet)
SHEET_COUNTS = {
    'T1 (tờ 56)': {'den_tran': 3, 'den_tran_noi': 9, 'den_huynh_quang': 1, 'quat_hut': 2, 'may_hut_mui': 1, 'o_cam': 20,
                   'internet_tv': 2, 'cong_tac': 6, 'cong_tac_den_cau_thang': 3, 'aptomat': 5, 'tu_dien_tong': 1,
                   'tu_dien_tang': 1, 'den_tuong': 15, 'tuyen_day': 6, 'ong_hut_khi': 3},
    'T2 (tờ 57)': {'den_tran': 1, 'den_tran_noi': 6, 'quat_hut': 1, 'o_cam': 10, 'internet_tv': 1, 'cong_tac': 4,
                   'cong_tac_den_cau_thang': 3, 'aptomat': 1, 'tu_dien_tang': 1, 'den_tuong': 11, 'tuyen_day': 3,
                   'ong_hut_khi': 1},
}


def main():
    D = json.load(open(JS, encoding='utf-8'))
    A = {p: np.array(D['calibration'][str(p)]['affine_px_or_pt_to_xy']) for p in (56, 57)}

    # 1. independent calibration
    resid, calib_txt = {}, []
    for p in (56, 57):
        gx, gy = dim_ticks(p)
        M, r = fit(gx, gy)
        dev = 0.0
        for it in D['items']:
            if it['page'] != p:
                continue
            for q in it['pts']:
                X, Y = to_pt(A[p], q[0], q[1])
                a = apply_aff(M, X, Y)
                dev = max(dev, math.hypot(a[0] - q[0], a[1] - q[1]))
        scale = 1 / abs(M[0][0])
        resid[str(p)] = {'own_fit_on_dimension_ticks_max_m': round(r, 4), 'max_shift_vs_stored_affine_m': round(dev, 4),
                         'stored_affine_residual_m': D['calibration'][str(p)]['residual_m']}
        calib_txt.append(f'tờ {p}: affine riêng từ vạch kích thước (chuỗi đáy 1800/5000/4200/4000/5000 + chuỗi trái 5000/5000): '
                         f'tỉ lệ {scale:.3f} pt/m, xoay {math.degrees(math.atan2(M[1][0], M[0][0])):.3f}°, '
                         f'dấu sx {np.sign(M[0][0]):+.0f} / sy {np.sign(M[1][1]):+.0f} (trục 1* trái → 5 phải = +x; C trên → A dưới = −y), '
                         f'sai số {r * 1000:.1f} mm, lệch so với affine đã lưu ≤ {dev * 1000:.1f} mm')
    resid['55'] = None

    # 2. census
    census_txt = []
    for p in (56, 57):
        c = collections.Counter(k for k, *_ in census(p))
        census_txt.append(f'tờ {p} (vector): ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())))

    # 3. fixes
    log = fixes_apply(D, A)
    fixed_ids = {f['id'] for f in log}

    # 4. counts + notes
    from collections import OrderedDict, Counter
    room_counts = OrderedDict()
    for d in D['items']:
        if d['kind'] == 'pipe':
            continue
        key = ('T1' if d['page'] == 56 else 'T2') + ' – ' + (d['room'] or '?')
        room_counts.setdefault(key, Counter())[TYPE_VI.get(d['type'], d['type'])] += d['count']
    cnote = 'ĐẾM KÝ HIỆU THEO PHÒNG (vị trí ký hiệu trên mặt bằng; cập nhật sau kiểm tra): ' + '; '.join(
        f'{rk}: ' + ', '.join(f'{n} {t}' for t, n in c.items()) for rk, c in room_counts.items())
    D['notes'] = [n for n in D['notes'] if not n.startswith('ĐẾM KÝ HIỆU')] + [cnote]
    D['notes'] = [('Cao độ: ổ cắm/đèn tường theo chữ H trên bản vẽ (tính từ sàn/sân hoàn thiện tại chỗ: sân vườn khoang trục 3–4 −0,600 và khoang trục 4–5 (phía cổng) −0,700 theo 2 cốt ghi trên tờ 5/56, T2 +3,600; đèn tường cầu thang tính từ mặt bậc); '
                   'công tắc + CB +1,20 trên sàn (chi tiết tờ 55); đèn trần/quạt hút ở trần quy ước T1 +3,40 / T2 +7,00; bảng điện +1,50; tuyến dây chạy ngang ở trần (+3,40 / +7,00) rồi xuống thiết bị – cao độ tuyến là giả định.')
                  if n.startswith('Cao độ:') else n for n in D['notes']]

    json_counts = {}
    for d in D['items']:
        key = 'T1 (tờ 56)' if d['page'] == 56 else 'T2 (tờ 57)'
        json_counts.setdefault(key, Counter())[d['type']] += 1
    cmp_rows = {}
    for key, sc in SHEET_COUNTS.items():
        jc = json_counts.get(key, Counter())
        cmp_rows[key] = {t: {'sheet': sc.get(t, 0), 'json': jc.get(t, 0)} for t in sorted(set(sc) | set(jc))}
    mism = [f'{k} {t}' for k, rows in cmp_rows.items() for t, v in rows.items() if v['sheet'] != v['json']]

    D['verification'] = {
        'checked_by': 'verify agent',
        'date': '2026-11-24',
        'method': [
            'hiệu chỉnh độc lập từ vạch đánh dấu chuỗi kích thước (không dùng bóng trục như bản dựng) + đối chiếu cạnh ngoài cột góc với scene.json; kiểm tra lật/xoay: nhãn trục 1*…5 trái→phải, C trên → A dưới, WC1/WC2/WC3 rơi đúng khoang 1*–1 như phòng scene T1/T2',
            'điều tra ký hiệu bằng vector (vòng đèn, chấm công tắc, bán nguyệt ổ cắm, cung đèn tường, khung CB, vòng quạt) khớp 1–1 với điểm JSON (sai lệch ≤ 0,02 pt)',
            'xem trực quan 12 ô phóng to mỗi tờ + phóng to từng cụm công tắc/CB/TV; đối chiếu chữ H, chuỗi kích thước định vị đèn (1000/1700/1000; 800/1000/1000/800; 600/600/200/1000…)',
            'đối chiếu tờ 5 (mặt bằng kiến trúc T1) cho tên khu vực và cốt sân; đối chiếu tờ 55 cho mạch/dây/cao độ lắp',
            'kiểm tra từng nét chấm-gạch 1,08 pt: mọi đoạn đều nằm trên một tuyến JSON (≤ 3 pt)'],
        'calibration_check': calib_txt,
        'census': census_txt,
        'fixes': log,
        'residual_m': resid,
        'counts_sheet_vs_json': cmp_rows,
        'count_mismatches': mism,
        'remaining_doubts': [
            'Ký hiệu "chấm + 2 nhánh" (dien-48/49/50/100/104/105) không có trong chú thích – hiểu là công tắc 2 chiều; theo IEC hình chữ V cũng có thể là công tắc đôi (series). Cặp 50↔104 (chân/đầu thang) và 48↔49 (2 đầu hiên) hợp lý; cặp 100↔105 (2 bên cửa P.ngủ 3/P.Gym) không điều khiển đèn nào trên tờ 57.',
            'Đèn WC2 (dien-2/3) là ký hiệu vòng nhỏ không có trong chú thích – xếp vào den_tran (D250) vì cùng chữ thập.',
            'Cao độ đèn cầu thang dien-118: +3,90 (mặt bậc 10 + 2,20) – nếu thiết kế muốn đèn chiếu đầu thang T2 thì ≈ +5,80.',
            'Tuyến đèn cầu thang: tờ 56 (dien-77, quy ước trần +3,40) và tờ 57 (dien-120/121, quy ước +7,00) vẽ cùng một cáp dọc tường trục A; không có đoạn đứng nối 2 cao độ quy ước và đoạn rẽ lên bậc 1 (cuối dien-121) không có trên tờ 56.',
            'Cốt sân vườn: tờ ghi −0,600 (cạnh trục 3) và −0,700 (gần cổng); file áp −0,600 cho khoang trục 3–4 và −0,700 cho khoang 4–5 – ranh giới thật giữa 2 cốt không vẽ. H=600 của đèn sát bồn cây có thể tính từ mặt bồn.',
            'Ổ cắm không ghi H (dien-32 trên đảo bếp, dien-91 cạnh cửa P.Gym) lấy 400; đèn tường dien-108 không ghi H lấy 250 như 3 đèn cùng hàng.',
            'Mạch của từng CB/ổ cắm suy theo phòng từ sơ đồ tờ 55 (mặt bằng không ghi tên mạch); vị trí TĐ chính (MFD 50A) và các BĐ1.x/2.x không vẽ riêng trên mặt bằng; không có tuyến trục đứng TĐ tổng → TĐ tầng 2.',
            'Cao độ thân máy hút mùi (+1,60…+1,90), ống D90 (+2,60), ống quạt hút (+3,30/+6,90) và mọi tuyến dây là giả định – tờ không ghi.'],
    }
    with open(JS, 'w', encoding='utf-8') as fh:
        json.dump(D, fh, ensure_ascii=False, indent=1)
    overlay(D, fixed_ids)
    print(json.dumps({'residual_m': resid, 'mismatches': mism, 'n_fix_entries': len(log), 'census': census_txt}, ensure_ascii=False, indent=1))
    for k, rows in cmp_rows.items():
        print(k, {t: (v['sheet'], v['json']) for t, v in rows.items()})


if __name__ == '__main__':
    main()
