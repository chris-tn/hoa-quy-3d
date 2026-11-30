#!/usr/bin/env python3
"""dx_owner2411_patch.py - apply the OWNER DECISIONS of 24/11/2026 to the T2+T3 MEP proposal.

Decisions (Telegram, times UTC as already used in the files, e.g. "12:43Z"):
  10:59Z  all T2 drainage down the single WC1 stack (1*/A)                          (already in the proposal)
  12:43Z  "tầng 3 xuống theo tầng 2" – T3 drainage also to WC1 via K2/K3              (already in the proposal)
  14:57Z  1 "đập nền wc ok"            – break WC1 floor + kitchen/hall strip; T1 dropped ceilings +2,80 kept
          2 "ok" (2 or 3 persons/flat)  – AMBIGUOUS, asked again -> keep 2 persons, 2,7 m3 tank, yearly emptying
          3 "công tơ con ở phòng kỹ thuật" – 7 sub-meters in TĐ-KT (option A); gate meter cluster (option B) dropped
          4 "bơm tăng áp trên mái cho toàn nhà" – ONE roof booster for ALL 7 meter branches  <- the design change
          5 "ok" – owner's 3 T1 outdoor AC units to the rear-courtyard louvre wall (new_dh dx-dh-118…121)
          6 "ok" – DP-SAU-1/2 on the outer face of the back wall -> rear ditch

What it does (pure function of the backups -> idempotent, running it twice gives identical files):
  reads   mep/backup/new_{concept,cap,thoat,dien,dh}.before-owner2411.json  (+ site/scene.json, read-only)
  writes  mep/new_{concept,cap,thoat,dien,dh}.json   atomically (.tmp + os.replace)
  A  new_cap   : roof plant re-designed (1 inverter booster + 1 pressurised header + gravity bypass, PRV on T1,
                 dry-run float, pump cover), TCVN 4513 whole-house flow, pump selection, pressure tables
                 (pumping / gravity / static / fault), roof-fit clearances, labels + notes, questions, decisions
  B  new_dien  : booster circuit TĐ-C/10 (RCBO, cable, isolator, ΔU), CHUNG load + phase balance, cable /
                 float wiring moved to the new pump, option B (gate meter cluster) removed, questions as objects
  C  all five  : top-level "owner_decisions" + matching open_questions -> status da_chot / cho_chu_nha_xac_nhan
Guard: a target file is only overwritten if it still equals its backup, this script's own output, or carries this
script's stamp "dx_owner2411_patch" whose sha1 still matches its content (all ignoring calc.self_check, which the
checkers rewrite) – so a later edit by someone else is never clobbered silently (use --force to override).

Independent review 24/11 ("[soát 24/11]" in the code) corrected: TĐ-C/10 cable rating without the grouping factor of the
shared roof conduit dx-dien-52 (now 2×4+E4 + RCBO C10); pump base frame below the ALC roof surface (pump raised 0.08 m);
"outside the CN-B discharge" claim (the cover is IN it – north face closed); concept route E-BTA / risers.pipe_material
still on the old pump / Ø25; dh dx-dh-35 note + dx-dh-118…121 still "uncertain"; DP-SAU notes; ward part of Q9 / TN-Q8;
real 10:59 quote; MCCB / EVN kVA texts; guard stamp.

Chain after this script:  tools/dx_cap_check.py, tools/dx_thoat_check.py (both rewrite calc.self_check),
tools/dx_wet_review_check.py, tools/dx_rv_dry_check.py, tools/dx_concept_check.py (read-only),
tools/dx_cap_draw.py, tools/dx_dien_draw.py, dx_concept_draw.draw_MAI(), then tools/dx_integrate.py.
Do NOT re-run dx_rv_dry_fix.py on the patched new_dien.json (its open_questions are objects now).

Run:  .venv/bin/python tools/dx_owner2411_patch.py [--dry-run] [--force]
"""
import copy
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
BK = os.path.join(MEP, 'backup')
NAMES = ('new_concept', 'new_cap', 'new_thoat', 'new_dien', 'new_dh')
SFX = '.before-owner2411.json'
TAG = '[chủ nhà 24/11]'
# [soát 24/11] TĐ-C/10: cáp bơm đi chung ống mái Ø40 dx-dien-52 với 6 mạch khác (DB-A/8, DB-B/8, DB-VP/8, DB-G/8, TĐ-C/9, 11) ở
# ≈ 50 °C → Iz phải tính cả hệ số nhóm (như các cáp nhánh căn của new_dien: "3 mạch chung ống ×0,8"). 2×2,5 chỉ còn
# 24 × 0,71 × 0,54 = 9,2 A < In 16 A → cáp 2×4+E4 (Iz 12,3 A) + RCBO C10 (Ib 6,8 A ≤ 10 A ≤ 12,3 A).
RCBO_IN = 10
RCBO_TXT = 'RCBO 1P+N C10 30 mA loại F (hoặc A theo hãng; không dùng loại AC)'
RCBO_SHORT = 'RCBO C10 30 mA loại F/A'
CABLE_MAIN = 'Cu/PVC/PVC 2×4+E4'
CABLE_TAIL = 'Cu 2×2,5+E2,5'


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


SRC = {n: jload(os.path.join(BK, n + SFX)) for n in NAMES}
OUT = {n: copy.deepcopy(SRC[n]) for n in NAMES}
SCENE = jload(os.path.join(WEB, 'site', 'scene.json'))
CAP, DIEN, CON, THO, DH = OUT['new_cap'], OUT['new_dien'], OUT['new_concept'], OUT['new_thoat'], OUT['new_dh']
CB = {i['id']: i for i in CAP['items']}
DB = {i['id']: i for i in DIEN['items']}


def vn(v, d=2):
    return f'{v:.{d}f}'.replace('.', ',')


def r3(v):
    return round(float(v), 3)


def P(*pts):
    return [[r3(a), r3(b), r3(c)] for a, b, c in pts]


def plen(p):
    return sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))


def roof_top(x):
    """mặt trên tấm ALC mái sau (như dx_cap_build.roof_top)"""
    x = max(-0.2, min(6.8, x))
    return 10.9498 + 0.05886 * x


def set_pts(it, pts):
    """geometry change: keep the pre-decision geometry once in pts_truoc_2411"""
    if 'pts_truoc_2411' not in it:
        it['pts_truoc_2411'] = copy.deepcopy(it['pts'])
    it['pts'] = pts


def add_note(it, txt):
    n = (it.get('note') or '').strip()
    s = f'{TAG} {txt}'
    if s not in n:
        it['note'] = (n + ' ' + s).strip()


KEYS = ['id', 'kind', 'type', 'fl', 'flat', 'pts', 'd_mm', 'label', 'connects_to', 'circuit', 'note', 'uncertain']


def append_item(D, by, iid, **kw):
    assert iid not in by, iid
    it = {k: kw.get(k) for k in KEYS}
    it['id'] = iid
    it['note'] = kw.get('note', '')
    it['connects_to'] = list(kw.get('connects_to', []))
    it['uncertain'] = bool(kw.get('uncertain', False))
    D['items'].append(it)
    by[iid] = it
    return it


# =====================================================================================================
# 0. OWNER DECISIONS 24/11 (master list; each file gets the relevant ones)
# =====================================================================================================
DEC = {
    'D1059': {'date': '2026-11-24', 'time': '10:59Z', 'quote': 'tất cả tầng 2 là xuống trục chỗ nvs 1 luôn',
              'quote_note': 'nguyên văn theo drainage.owner_decision của khái niệm; tóm tắt: toàn bộ thoát nước T2 xuống trục chỗ WC1 (góc 1*/A)',
              'question': 'Thoát nước T2 (A, B, VP) đi về đâu?',
              'meaning': 'Mọi ống thoát T2 về 1 trục K1 ở góc 1*/A (WC1) – đã làm trong đề xuất.', 'status': 'da_chot'},
    'D1243': {'date': '2026-11-24', 'time': '12:43Z', 'quote': 'tầng 3 xuống theo tầng 2',
              'question': 'T3 (D, E, G) cũng về trục WC1 hay ống đứng riêng ở góc 2/A?',
              'meaning': 'Thoát T3 cũng về trục WC1 (K1) qua ống rơi K2/K3, đi ngang trần T1 – đã làm (Q1 / TN-Q1 đã chốt).',
              'status': 'da_chot'},
    'D1457_1': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'đập nền wc ok',
                'question': '(1) Đập nền WC1 + dải bếp/hành lang T1 để thay ống ngầm? (kèm: trần thả T1 +2,80 bắt buộc với phương án 1 trục)',
                'meaning': 'Đồng ý đập nền WC1 + dải bếp/hành lang T1 để thay ống ngầm (xí Ø110, xám Ø90) và mở hầm tự hoại đo thực tế. '
                           'Trần thả T1 +2,80 (WC1, bếp, hành lang, giặt–sấy, sân sau, dải phòng ăn) GIỮ – đã báo chủ nhà là bắt buộc '
                           'với phương án 1 trục WC1, chủ nhà không phản đối → coi như chấp nhận.', 'status': 'da_chot'},
    'D1457_2': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'ok',
                'question': '(2) Mỗi căn 2 hay 3 người? (3 người → thêm bể ≈ 2 m³ hoặc hút bùn 6 tháng/lần)',
                'meaning': 'CHƯA RÕ chủ nhà chọn 2 hay 3 người – đã hỏi lại. Giữ đề xuất hiện tại: 2 người/căn, hầm tự hoại 2,7 m³ '
                           'hiện hữu, hút bùn 12 tháng/lần; KHÔNG thiết kế bể thêm cho tới khi chủ nhà xác nhận.',
                'status': 'cho_chu_nha_xac_nhan'},
    'D1457_3': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'công tơ con ở phòng kỹ thuật',
                'question': '(3) Công tơ điện con đặt trong phòng kỹ thuật T3 (phương án A) hay cụm công tơ ở cổng (phương án B)?',
                'meaning': 'Phương án A: 1 công tơ EVN 3 pha tại cổng (TCT) + 7 công tơ con (A, B, VP, D, E, G, CHUNG) trong tủ TĐ-KT '
                           'phòng kỹ thuật T3. Bỏ hẳn phương án cụm công tơ ở cổng (không còn là lựa chọn).', 'status': 'da_chot'},
    'D1457_4': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'bơm tăng áp trên mái cho toàn nhà',
                'question': '(4) Bơm tăng áp chỉ cho T3 (D, E, G) hay cho cả nhà; đặt ở đâu?',
                'meaning': '1 cụm bơm tăng áp trên mái cạnh bồn cấp cả 7 nhánh đồng hồ (T1, A, B, VP, D, E, G) qua 1 ống góp có áp; '
                           'giữ ống bypass tự chảy (van 1 chiều) để mất điện / bơm hỏng vẫn có nước. Thay phương án cũ (bơm chỉ cho '
                           'D, E, G; T1, A, B, VP tự chảy).', 'status': 'da_chot'},
    'D1457_5': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'ok',
                'question': '(5) Dời 3 dàn nóng điều hòa T1 của chủ nhà xuống tường lam sân sau (new_dh dx-dh-118…121)?',
                'meaning': 'Đồng ý dời 3 dàn nóng T1 cũ xuống giá treo trên tường lam sân sau như đề xuất (dx-dh-118…121); '
                           'mạch nguồn T1 giữ.', 'status': 'da_chot'},
    'D1457_6': {'date': '2026-11-24', 'time': '14:57Z', 'quote': 'ok',
                'question': '(6) Ống xả mưa mái sau DP-SAU-1/2 bắt mặt ngoài tường hậu, xả ra mương sau?',
                'meaning': 'Đồng ý DP-SAU-1/2 bắt ở mặt ngoài tường hậu (ngoài ranh x 0 như diềm/máng mái), xả ra mương sau.',
                'status': 'da_chot'},
}


def decisions(keys, applied, questions):
    out = []
    for k in keys:
        d = dict(DEC[k])
        d['id'] = 'CN-2411-' + k[1:].replace('_', '-')
        d['applied_here'] = applied.get(k, '')
        d['questions'] = questions.get(k, [])
        out.append({kk: d[kk] for kk in ('id', 'date', 'time', 'quote', 'quote_note', 'question', 'meaning', 'status',
                                         'applied_here', 'questions') if kk in d})
    return out


def ans(key, text):
    d = DEC[key]
    pre = 'ĐÃ CHỐT' if d['status'] == 'da_chot' else 'CHỜ CHỦ NHÀ XÁC NHẬN'
    return f'{pre} {d["date"][8:10]}/{d["date"][5:7]}/{d["date"][:4]} {d["time"]} – chủ nhà: "{d["quote"]}" → {text}'


def set_q(lst, qid, status, answer, **extra):
    for q in lst:
        if isinstance(q, dict) and q.get('id') == qid:
            q['status'] = status
            q['answer'] = answer
            q.update(extra)
            return q
    raise KeyError(qid)


def add_q(lst, qid, to, text, **extra):
    if any(isinstance(q, dict) and q.get('id') == qid for q in lst):
        raise KeyError('duplicate ' + qid)
    q = {'id': qid, 'to': to, 'q': text}
    q.update(extra)
    lst.append(q)
    return q


# =====================================================================================================
# A. WATER SUPPLY (new_cap.json) – geometry of the roof plant
# =====================================================================================================
Z_HDR, Y_HDR = 11.30, -6.45            # ống góp có áp (giữ cao độ / vị trí cũ: 7 đồng hồ không đổi)
Y_SUC, Z_SUC = -6.82, 11.56            # ống ra bồn → tê chia, giữa thành bồn (y −6,925) và dầm GB5 (y −6,75)
X_T0 = 1.98                            # tê chia hút bơm / bypass (cách cột GB2 / dầm GB8 x 1,85 ≥ 0,09)
# [soát 24/11] bơm nâng 0,08 m: đáy bơm +11,25 để khung □50 + gối cao su (≈ 0,09) nằm TRÊN mặt tấm (+11,085…+11,11 ở
# x 2,30–2,70) với khe ≥ 0,05 – bản trước đáy bơm +11,17 thì khung + gối phải lún vào mặt tấm ALC.
PUMP = (2.50, -6.82, 11.40)            # tâm bơm (thân ≈ 0,40 × 0,25 × 0,30)
PUMP_BOX = (2.30, -6.945, 11.25, 2.70, -6.695, 11.55)
X_DIS = 2.40                           # ống đẩy lên Z_DIS_TOP rồi về đầu ống góp
Z_DIS_TOP = 11.75                      # đoạn ngang đầu đẩy (van 1 chiều + van khóa dx-cap-165)
Z_SENSOR = PUMP_BOX[5]                 # cảm biến áp ở đầu đẩy bơm (mặt trên thân bơm)
PTANK = (2.65, -6.52, 11.44)
COVER = (2.15, -7.05, 11.12, 2.85, -6.38, 11.85)     # hộp che bơm
CAGE = (0.25, -6.62, 11.08, 2.15, -6.05, 11.80)      # cụm đồng hồ CDH
PRV = (0.36, -6.51, 11.45)
FLOAT_DRY = (1.26, -7.80, 13.18)
FRAME_H = 0.05 + 0.035                 # khung □50 + gối cao su dưới đáy bơm

c = CB
set_pts(c['dx-cap-4'], P((0.62, -7.00, Z_SUC), (0.62, Y_SUC, Z_SUC), (X_T0, Y_SUC, Z_SUC)))
c['dx-cap-4'].update(
    label='Ống ra bồn PPR Ø50 PN10 → tê chia hút bơm / bypass',
    connects_to=['dx-cap-1', 'dx-cap-5', 'dx-cap-8', 'dx-cap-12'],
    note='Từ cổ ra (0,62; −7,00; +11,56) ra ngoài giá bồn tới y −6,82 (giữa thành bồn y −6,925 và dầm GB5 y −6,75; vượt trên dầm '
         'GB8 0,07 m) rồi theo y −6,82 tới tê chia (1,98; −6,82): nhánh hút bơm dx-cap-8 + nhánh bypass dx-cap-12. Không còn nối '
         f'thẳng vào ống góp (ống góp nay có áp sau bơm). {TAG}')
set_pts(c['dx-cap-5'], P((0.95, Y_SUC, Z_SUC)))
c['dx-cap-5'].update(label='Van tổng ra bồn + Y lọc Ø50 (trước tê chia – lọc cho cả bơm và bypass)', connects_to=['dx-cap-4'])
set_pts(c['dx-cap-6'], P((0.30, Y_HDR, Z_HDR), (1.15, Y_HDR, Z_HDR)))
c['dx-cap-6'].update(
    label='Ống góp có áp Ø50 cấp TOÀN NHÀ – đoạn ĐH T1 · B · A · VP', d_mm=50, connects_to=['dx-cap-7'],
    note='Chủ nhà 24/11 14:57Z "bơm tăng áp trên mái cho toàn nhà": bỏ ống góp 2 khoang (tự chảy / sau bơm) → 1 ống góp liền '
         '(dx-cap-6 + dx-cap-7, không van ngăn) nhận nước sau bơm (dx-cap-11), khi bơm dừng / mất điện nhận nước qua bypass '
         '(dx-cap-12); 7 đồng hồ cùng 1 áp. Vòi rửa mái dx-cap-36 lấy ở đầu ống góp.')
set_pts(c['dx-cap-7'], P((1.15, Y_HDR, Z_HDR), (X_DIS, Y_HDR, Z_HDR)))
c['dx-cap-7'].update(
    label='Ống góp có áp Ø50 cấp TOÀN NHÀ – đoạn ĐH D · E · G, nhận nước bơm + bypass', d_mm=50,
    connects_to=['dx-cap-6', 'dx-cap-11', 'dx-cap-12'],
    note='Đầu đông (2,40) nhận ống đẩy bơm dx-cap-11; tê (1,98) nhận bypass dx-cap-12. Trước 24/11 đây là "ống góp sau bơm Ø40 '
         f'(D · E · G)" – nay là phần nối liền của 1 ống góp duy nhất. {TAG}')
set_pts(c['dx-cap-8'], P((X_T0, Y_SUC, Z_SUC), (2.18, Y_SUC, Z_SUC), (2.18, Y_SUC, PUMP[2]), (PUMP_BOX[0], Y_SUC, PUMP[2])))
c['dx-cap-8'].update(label='Ống hút bơm tăng áp PPR Ø50 + van khóa + khớp nối mềm (hút dương từ bồn)', d_mm=50,
                     connects_to=['dx-cap-4', 'dx-cap-9'])
set_pts(c['dx-cap-9'], P(PUMP))
set_pts(c['dx-cap-10'], P(PTANK))
c['dx-cap-10'].update(label='Bình tích áp màng 24 L PN10 (nạp khí 1,4 bar) + đồng hồ áp', connects_to=['dx-cap-11', 'dx-cap-9'])
set_pts(c['dx-cap-11'], P((X_DIS, Y_SUC, PUMP_BOX[5]), (X_DIS, Y_SUC, Z_DIS_TOP), (X_DIS, Y_HDR, Z_DIS_TOP), (X_DIS, Y_HDR, Z_HDR)))
c['dx-cap-11'].update(label='Ống đẩy bơm PPR Ø50 + khớp mềm + van 1 chiều + van khóa → ống góp có áp', d_mm=50,
                      connects_to=['dx-cap-9', 'dx-cap-7', 'dx-cap-165', 'dx-cap-10'])
set_pts(c['dx-cap-12'], P((X_T0, Y_SUC, Z_SUC), (X_T0, Y_SUC, Z_HDR), (X_T0, Y_HDR, Z_HDR)))
c['dx-cap-12'].update(label='Ống bypass tự chảy Ø50 + van 1 chiều lá lật (bồn → ống góp khi bơm dừng / mất điện)', d_mm=50,
                      connects_to=['dx-cap-4', 'dx-cap-7', 'dx-cap-13'])
set_pts(c['dx-cap-13'], P((X_T0, -6.64, Z_HDR)))
c['dx-cap-13'].update(label='Van 1 chiều lá lật DN40 trên bypass (lắp ngang, áp mở ≤ 0,01 bar)', connects_to=['dx-cap-12'])
set_pts(c['dx-cap-14'], P(CAGE[:3], CAGE[3:]))
c['dx-cap-14'].update(
    label='Cụm đồng hồ nước CDH – 7 đồng hồ trên 1 ống góp có áp (khung + mái che)', connects_to=['dx-cap-6', 'dx-cap-7'],
    note='Khung thép mạ kẽm bắt vào cột giá bồn GB1–GB2 (không bắt xuyên tấm ALC); mái che tôn; mặt đọc số quay về phía y −6,05 – '
         'chừa dải đứng thao tác 0,6 m (x 0,25–2,15; y −6,05…−5,45; ống C-A, C-D nằm sát mặt mái – lát ván đi bộ che); bơm + bình '
         f'tích áp ở hộp che riêng dx-cap-164 phía đông. Cần thang leo mái cố định (Q-C1). {TAG}')
set_pts(c['dx-cap-22'], P((0.36, -6.45, 11.45), (0.36, -6.56, 11.45), (0.32, -6.62, 11.069), (0.32, -9.84, 11.069),
                          (0.25, -9.84, 11.065)))
c['dx-cap-22']['label'] = 'C-T1 PPR Ø32 trên mái, sau van giảm áp (bọc cách nhiệt + máng che UV) → P1'
c['dx-cap-22']['connects_to'] = ['dx-cap-15', 'dx-cap-162', 'dx-cap-29']
add_note(c['dx-cap-22'], 'Đoạn đầu ngang 0,11 m sau ĐH-T1 để lắp van giảm áp dx-cap-162 (bơm tăng áp toàn nhà).')

# new items (ids appended after dx-cap-161)
append_item(CAP, c, 'dx-cap-162', kind='point', type='van_giam_ap', fl='MAI', flat='Nhà chủ', pts=P(PRV), d_mm=32,
            label='Van giảm áp DN25 nhánh T1 (đặt 1,0 bar) + đồng hồ áp 2 phía', connects_to=['dx-cap-15', 'dx-cap-22'])
append_item(CAP, c, 'dx-cap-163', kind='point', type='phao_dien', fl='MAI', flat='Khu chung', pts=P(FLOAT_DRY),
            label='Phao chống cạn (chống chạy khô) bơm tăng áp – cắt +11,70 / chạy lại +11,90',
            connects_to=['dx-cap-1', 'dx-cap-9'], circuit='TĐ-C/10 – tín hiệu về biến tần bơm tăng áp')
append_item(CAP, c, 'dx-cap-164', kind='box', type='hop_che_bom', fl='MAI', flat='Khu chung', pts=P(COVER[:3], COVER[3:]),
            label='Hộp che bơm tăng áp toàn nhà (cách âm, thoáng gió, mái che) + khung đỡ chống rung',
            connects_to=['dx-cap-9', 'dx-cap-10'])
append_item(CAP, c, 'dx-cap-165', kind='point', type='van_mot_chieu', fl='MAI', flat='Khu chung', pts=P((X_DIS, -6.66, Z_DIS_TOP)),
            label='Van 1 chiều lò xo + van khóa DN40 đầu đẩy bơm (sau khớp nối mềm)', connects_to=['dx-cap-11'])
append_item(CAP, c, 'dx-cap-166', kind='point', type='van', fl='MAI', flat='Khu chung', pts=P((2.18, Y_SUC, (Z_SUC + PUMP[2]) / 2)),
            label='Van khóa + khớp nối mềm DN40 đầu hút bơm', connects_to=['dx-cap-8'])

# =====================================================================================================
# A2. HYDRAULICS – TCVN 4513:1988, whole house through ONE booster
# =====================================================================================================
ID = {('PN10', 20): 16.2, ('PN10', 25): 20.4, ('PN10', 32): 26.2, ('PN10', 40): 32.6, ('PN10', 50): 40.8,
      ('PN16', 32): 23.2, ('PN20', 20): 13.2, ('PN20', 25): 16.6, ('PVC', 27): 23.4, ('PVC', 34): 30.0}
CHW, KLOC, G = 140.0, 1.30, 9.81
A_EXP, K_N = 2.14, 0.002
S_MTR = {'DN15': 14.4, 'DN20': 5.2, 'DN25': 2.64}
H_HEATER, H_CV, H_YLOC, H_YLOC_DIRTY = 1.0, 0.3, 0.3, 1.0
H_GATE, H_FLEX, H_SWING, H_DIS_FIT = 0.05, 0.05, 0.2, 0.5      # van khóa, khớp mềm, van 1 chiều lá lật (bypass), cụm đầu đẩy
Q_HOT = 0.15
P_SET = 20.0              # m – áp đặt biến tần tại cảm biến đầu đẩy (Z_SENSOR) = 2,0 bar
DP_STOP, DP_RESTART = 3.0, 5.0   # dừng khi hết lưu lượng ≈ +0,3 bar; chạy lại ở −0,5 bar
H0_MAX = 38.0             # cột áp đóng van ở tốc độ tối đa (yêu cầu khi chọn bơm) – trường hợp biến tần lỗi
P_PRV, Z_PRV, PRV_FALL, PRV_LOCK, PRV_KVS = 10.0, 11.45, 2.0, 2.0, 6.0
Z_LOWCUT, Z_ON, Z_FULL = 11.70, 12.20, 13.00
LIM_TCVN, LIM_DESIGN, LIM_T1_OLD, LIM_HEATER = 60.0, 35.0, 25.0, 60.0
ETA_PUMP = 0.45


def q_res(N):
    return 0.2 * N ** (1.0 / A_EXP) + K_N * N if N > 0 else 0.0


def hw(q_ls, d_mm, L):
    if q_ls <= 0 or L <= 0:
        return 0.0
    Q, D = q_ls / 1000.0, d_mm / 1000.0
    return 10.67 * Q ** 1.852 / (CHW ** 1.852 * D ** 4.87) * L


def vel(q_ls, d_mm):
    return q_ls / 1000.0 / (math.pi * (d_mm / 1000.0) ** 2 / 4)


FC = SRC['new_cap']['calc']['luu_luong_tung_can']
N_RES = sum(FC[k]['N'] for k in ('T1', 'A', 'B', 'D', 'E', 'G'))
Q_TOT = q_res(N_RES) + FC['VP']['q_tt_ls']
V50 = vel(Q_TOT, ID[('PN10', 50)])
H_EXIT = 0.5 * V50 ** 2 / (2 * G)
L_OUT = plen(c['dx-cap-4']['pts'])
L_SUCP = plen(c['dx-cap-8']['pts'])
L_DIS = plen(c['dx-cap-11']['pts'])
L_BYP = plen(c['dx-cap-12']['pts'])
L_HDR = plen(c['dx-cap-6']['pts']) + plen(c['dx-cap-7']['pts'])
h50 = lambda L: hw(Q_TOT, ID[('PN10', 50)], L) * KLOC   # noqa: E731
H_SUC = H_EXIT + h50(L_OUT + L_SUCP) + H_YLOC + H_GATE + H_FLEX
H_PUMP_COMMON = H_DIS_FIT + h50(L_DIS) + h50(L_HDR)                       # sau cảm biến → đồng hồ xa nhất
H_GRAV_COMMON = H_EXIT + h50(L_OUT) + H_YLOC + H_GATE + h50(L_BYP) + H_SWING + h50(L_HDR)

SUP = {'T1': ['dx-cap-22', 'dx-cap-38'], 'B': ['dx-cap-23', 'dx-cap-39', 'dx-cap-40'], 'A': ['dx-cap-24', 'dx-cap-42', 'dx-cap-43'],
       'VP': ['dx-cap-26', 'dx-cap-46', 'dx-cap-47', 'dx-cap-48', 'dx-cap-49'], 'D': ['dx-cap-25', 'dx-cap-45'],
       'E': ['dx-cap-27', 'dx-cap-51'], 'G': ['dx-cap-28', 'dx-cap-52', 'dx-cap-134']}
CRIT = {'A': (0.26, 'dx-cap-56', ['dx-cap-60', 'dx-cap-61']), 'B': (0.22, 'dx-cap-71', ['dx-cap-77', 'dx-cap-78']),
        'VP': (0.0, 'dx-cap-89', ['dx-cap-93', 'dx-cap-94']), 'D': (0.18, 'dx-cap-102', ['dx-cap-108', 'dx-cap-109']),
        'E': (0.28, 'dx-cap-119', ['dx-cap-125', 'dx-cap-126']), 'G': (0.98, 'dx-cap-139', ['dx-cap-143', 'dx-cap-144'])}
MTR = {'T1': 'DN25', 'A': 'DN25', 'B': 'DN25', 'VP': 'DN25', 'D': 'DN20', 'E': 'DN20', 'G': 'DN20'}
Z_SEN = {'T1': 2.00, 'A': 5.60, 'B': 5.60, 'VP': 5.60, 'D': 9.20, 'E': 9.20, 'G': 9.20}
Z_LOWFIX = {'T1': 0.20, 'A': 3.80, 'B': 3.80, 'VP': 3.80, 'D': 7.40, 'E': 7.40, 'G': 7.40}
Z_HEAT = {'T1': 1.98, 'A': 5.36, 'B': 5.36, 'VP': 5.36, 'D': 8.96, 'E': 8.96, 'G': 8.96}
FLOOR = {'T1': 'T1', 'A': 'T2', 'B': 'T2', 'VP': 'T2', 'D': 'T3', 'E': 'T3', 'G': 'T3'}
T1_OLD_HOT_L = 3.0         # ống nóng cũ từ bình WC1 tới sen WC1 (giả định)
T1_PVC_L = 7.2             # C1-D34 cũ từ +7,20 xuống T1


def in_flat(k, q):
    if k == 'T1':
        Lc = plen(c['dx-cap-156']['pts'])
        Lh = plen(c['dx-cap-157']['pts']) + T1_OLD_HOT_L
        return (hw(min(q, 0.2), ID[('PN10', 20)], Lc) * KLOC, hw(Q_HOT, ID[('PN20', 20)], Lh) * KLOC, Lc + Lh)
    trunkL, ck, hk = CRIT[k]
    Lc = trunkL + plen(c[ck]['pts'])
    hot_main, br = c[hk[0]]['pts'], c[hk[1]]['pts']
    tee, acc, Lh_main = br[0], 0.0, None
    for i in range(len(hot_main) - 1):
        a, b = hot_main[i], hot_main[i + 1]
        acc += math.dist(a, b)
        if abs(math.dist(a, tee) + math.dist(tee, b) - math.dist(a, b)) < 1e-3:
            Lh_main = acc - math.dist(tee, b)
            break
    if Lh_main is None:
        Lh_main = acc
    Lh = Lh_main + plen(br)
    h_in = hw(q, ID[('PN10', 25)], trunkL) * KLOC + hw(min(q, 0.2), ID[('PN10', 20)], Lc - trunkL) * KLOC
    h_hot = hw(Q_HOT, ID[('PN20', 25)], Lh_main) * KLOC + hw(Q_HOT, ID[('PN20', 20)], Lh - Lh_main) * KLOC
    return h_in, h_hot, Lc + Lh


def branch(k, dn=None, mtr=None):
    """losses downstream of the header for flat k (m) – dn / mtr override for the size comparison"""
    q = FC[k]['q_tt_ls']
    dn = dn or c[SUP[k][0]]['d_mm']
    mtr = mtr or MTR[k]
    Ls = sum(plen(c[i]['pts']) for i in SUP[k])
    h_mtr = S_MTR[mtr] * q * q
    h_sup = hw(q, ID[('PN10', dn)], Ls) * KLOC
    h_pvc = hw(q, ID[('PVC', 34)], T1_PVC_L) * KLOC if k == 'T1' else 0.0
    h_in, h_hot, L_in = in_flat(k, q)
    after_prv = h_sup + h_pvc + h_in + H_HEATER + h_hot
    return {'q': q, 'Ls': Ls, 'dn': dn, 'v': vel(q, ID[('PN10', dn)]), 'mtr': mtr, 'h_mtr': h_mtr, 'h_sup': h_sup,
            'h_pvc': h_pvc, 'h_in': h_in, 'h_hot': h_hot, 'L_in': L_in, 'after_prv': after_prv,
            'tot': h_mtr + H_CV + after_prv}


def prv_open_loss(q):
    return (q * 3.6 / PRV_KVS) ** 2 * 10.0


def pumped(k, br=None):
    br = br or branch(k)
    if k == 'T1':
        p_up = P_SET + Z_SENSOR - Z_PRV - (H_PUMP_COMMON + br['h_mtr'] + H_CV)
        p_out = min(p_up, P_PRV - PRV_FALL)
        return p_out + Z_PRV - Z_SEN[k] - br['after_prv'], p_up
    return P_SET + Z_SENSOR - Z_SEN[k] - (H_PUMP_COMMON + br['tot']), None


def gravity(k, zt, br=None):
    br = br or branch(k)
    extra = prv_open_loss(br['q']) if k == 'T1' else 0.0
    return zt - Z_SEN[k] - (H_GRAV_COMMON + br['tot'] + extra)


def static_normal(k, z):
    if k == 'T1':
        return P_PRV + PRV_LOCK + Z_PRV - z
    return P_SET + DP_STOP + Z_SENSOR - z


def static_fault(k, z):
    if k == 'T1':
        return P_PRV + PRV_LOCK + Z_PRV - z
    return H0_MAX + Z_FULL - z


BR = {k: branch(k) for k in ('T1', 'A', 'B', 'VP', 'D', 'E', 'G')}
TABLE = {}
for k in ('T1', 'B', 'A', 'VP', 'D', 'E', 'G'):
    br = BR[k]
    pp, p_up = pumped(k, br)
    row = {
        'tang': FLOOR[k], 'q_ls': br['q'], 'ong_cap': f'PPR Ø{br["dn"]}', 'dong_ho': br['mtr'],
        'L_cap_m': round(br['Ls'], 2), 'v_ong_cap_ms': round(br['v'], 2),
        'ton_that_sau_ong_gop_m': {'dong_ho': round(br['h_mtr'], 2), 'van_1_chieu': H_CV, 'ong_cap_can': round(br['h_sup'], 2),
                                   **({'ong_C1_D34_cu': round(br['h_pvc'], 2)} if k == 'T1' else {}),
                                   'trong_can_lanh': round(br['h_in'], 2), 'binh_NL': H_HEATER, 'ong_nong_toi_sen': round(br['h_hot'], 2)},
        'z_dau_sen': Z_SEN[k],
        'sen_bom_chay_m': round(pp, 2),
        'sen_tu_chay_m': {'bồn +11,70': round(gravity(k, Z_LOWCUT, br), 2), 'bồn +12,20': round(gravity(k, Z_ON, br), 2),
                          'bồn +13,00': round(gravity(k, Z_FULL, br), 2)},
        'z_thiet_bi_thap_nhat': Z_LOWFIX[k],
        'tinh_thap_nhat_bom_dung_m': round(static_normal(k, Z_LOWFIX[k]), 1),
        'tinh_thap_nhat_bien_tan_loi_m': round(static_fault(k, Z_LOWFIX[k]), 1),
        'tinh_thap_nhat_tu_chay_bon_day_m': round(Z_FULL - Z_LOWFIX[k], 1),
        'z_dau_vao_binh_NL': Z_HEAT[k],
        'tinh_binh_NL_bom_dung_m': round(static_normal(k, Z_HEAT[k]), 1),
        'tinh_binh_NL_bien_tan_loi_m': round(static_fault(k, Z_HEAT[k]), 1),
    }
    if k == 'T1':
        row['van_giam_ap'] = {'dat_bar': P_PRV / 10, 'z': Z_PRV, 'ap_truoc_van_khi_bom_chay_m': round(p_up, 2),
                              'ton_that_khi_mo_hoan_toan_m (mất điện)': round(prv_open_loss(br['q']), 2),
                              'khong_co_van: tinh_thap_nhat_bom_dung_m': round(P_SET + DP_STOP + Z_SENSOR - Z_LOWFIX[k], 1),
                              'khong_co_van: tinh_thap_nhat_bien_tan_loi_m': round(H0_MAX + Z_FULL - Z_LOWFIX[k], 1),
                              'khong_co_van: tinh_binh_NL_bien_tan_loi_m': round(H0_MAX + Z_FULL - Z_HEAT[k], 1)}
    ok_pump = pp >= (10.0 if k in ('D', 'E', 'G') else 3.0)
    lim_n = LIM_T1_OLD if k == 'T1' else LIM_DESIGN
    ok_static = row['tinh_thap_nhat_bom_dung_m'] <= lim_n and row['tinh_thap_nhat_bien_tan_loi_m'] <= LIM_TCVN
    ok_heater = row['tinh_binh_NL_bien_tan_loi_m'] <= LIM_HEATER
    row['ket_luan'] = ('ĐẠT' if ok_pump and ok_static and ok_heater else 'XEM') + \
        f' – bơm chạy sen {vn(pp, 1)} m (≥ {"10" if k in ("D", "E", "G") else "3"} m); tĩnh thấp nhất {vn(row["tinh_thap_nhat_bom_dung_m"], 1)} m ' \
        f'(≤ {vn(lim_n, 0)} m), khi biến tần lỗi {vn(row["tinh_thap_nhat_bien_tan_loi_m"], 1)} m (≤ 60 m TCVN), bình NL ≤ ' \
        f'{vn(row["tinh_binh_NL_bien_tan_loi_m"] / 100, 2)} MPa (≤ 0,6 MPa)' + (' – nhờ van giảm áp dx-cap-162' if k == 'T1' else '')
    TABLE[k] = row

# minimum set pressures (info)
need10 = max(Z_SEN[k] + 10.0 + H_PUMP_COMMON + BR[k]['tot'] - Z_SENSOR for k in ('D', 'E', 'G'))
need3 = max(Z_SEN[k] + 3.0 + H_PUMP_COMMON + BR[k]['tot'] - Z_SENSOR for k in ('D', 'E', 'G'))
H_DUTY = P_SET + Z_SENSOR - (Z_LOWCUT - H_SUC)
H_SEL = math.ceil(H_DUTY + (H_YLOC_DIRTY - H_YLOC))
P_HYD = 1000 * G * Q_TOT / 1000 * H_SEL
P2_CALC = P_HYD / ETA_PUMP / 1000
NPSHA = 10.2 + (Z_LOWCUT - PUMP[2]) - H_SUC - 0.43
T3_PUMP = [TABLE[k]['sen_bom_chay_m'] for k in ('D', 'E', 'G')]
T2_PUMP = [TABLE[k]['sen_bom_chay_m'] for k in ('A', 'B', 'VP')]
T2_G12 = [TABLE[k]['sen_tu_chay_m']['bồn +12,20'] for k in ('A', 'B', 'VP')]
T2_G117 = [TABLE[k]['sen_tu_chay_m']['bồn +11,70'] for k in ('A', 'B', 'VP')]
T3_G13 = [TABLE[k]['sen_tu_chay_m']['bồn +13,00'] for k in ('D', 'E', 'G')]
T1_PUMP = TABLE['T1']['sen_bom_chay_m']
T1_G = TABLE['T1']['sen_tu_chay_m']
T3_WC_GRAV = [round(Z_LOWCUT - Z_LOWFIX[k], 1) for k in ('D',)][0]
rng = lambda v, d=1: f'{vn(min(v), d)}–{vn(max(v), d)}'   # noqa: E731

# T2 size check (Ø32 + DN25 kept vs Ø25 + DN20)
SIZE = {}
for k in ('A', 'B', 'VP'):
    b25 = branch(k, 25, 'DN20')
    SIZE[k] = {'Ø32 + ĐH DN25 (giữ)': {'bom_chay_m': round(pumped(k)[0], 2), 'tu_chay_bon_12_20_m': round(gravity(k, Z_ON), 2),
                                       'v_ms': round(BR[k]['v'], 2)},
               'Ø25 + ĐH DN20': {'bom_chay_m': round(pumped(k, b25)[0], 2), 'tu_chay_bon_12_20_m': round(gravity(k, Z_ON, b25), 2),
                                 'v_ms': round(b25['v'], 2)}}
SIZE['ket_luan'] = ('GIỮ Ø32 + ĐH DN25 cho A, B, VP (không đổi hình học): khi bơm chạy Ø25 + DN20 cũng đủ, nhưng khi mất điện '
                    f'(bypass tự chảy, bồn +12,20) sen T2 chỉ còn {rng([SIZE[k]["Ø25 + ĐH DN20"]["tu_chay_bon_12_20_m"] for k in ("A", "B", "VP")], 2)} m '
                    f'thay vì {rng([SIZE[k]["Ø32 + ĐH DN25 (giữ)"]["tu_chay_bon_12_20_m"] for k in ("A", "B", "VP")], 2)} m; '
                    'v ống Ø32 0,65–0,82 m/s – không thừa. D, E, G giữ Ø25 + DN20; T1 giữ Ø32 + DN25.')


def seg(name, q, dn, L, local=KLOC):
    d = ID[('PN10', dn)]
    return {'doan': name, 'q_ls': round(q, 3), 'ong': f'PPR Ø{dn} PN10', 'ID_mm': d, 'v_ms': round(vel(q, d), 2),
            'L_m': round(L, 2), 'h_m': round(hw(q, d, L) * local, 3)}


MAINS = [seg('ra bồn → tê chia (dx-cap-4)', Q_TOT, 50, L_OUT), seg('hút bơm (dx-cap-8)', Q_TOT, 50, L_SUCP),
         seg('đẩy bơm → ống góp (dx-cap-11)', Q_TOT, 50, L_DIS), seg('ống góp có áp (dx-cap-6 + 7)', Q_TOT, 50, L_HDR),
         seg('bypass tự chảy khi bơm dừng (dx-cap-12)', Q_TOT, 50, L_BYP)]



# notes that quote computed numbers
c['dx-cap-9'].update(
    label=f'Bơm tăng áp TOÀN NHÀ – biến tần áp không đổi 0,75 kW (Q {vn(Q_TOT * 3.6, 1)} m³/h, H ≥ {H_SEL} m, đặt {vn(P_SET / 10, 1)} bar)',
    connects_to=['dx-cap-8', 'dx-cap-11', 'dx-cap-10', 'dx-cap-163'],
    circuit=f'TĐ-C/10 – bơm tăng áp toàn nhà ({RCBO_SHORT}, cầu dao cách ly IP65)',
    note='Chủ nhà 24/11 14:57Z "bơm tăng áp trên mái cho toàn nhà": 1 bơm cấp cả 7 nhánh T1, A, B, VP, D, E, G (trước: BTA-T3 0,25–0,37 kW '
         'chỉ D, E, G). Loại đa tầng cánh trục ngang inox, biến tần tích hợp (cảm biến áp, van 1 chiều, chống chạy khô), 1 pha 230 V, '
         'P2 0,75 kW (P1 ≤ 1,1 kW), cột áp đóng van H0 ≤ 38 m, ồn ≤ 55 dB(A) @ 1 m, biến tần làm việc ở ≥ 50 °C. Đặt 2,0 bar tại đầu đẩy '
         f'(+{vn(Z_SENSOR)}); dừng khi hết '
         'lưu lượng ≈ 2,3 bar, chạy lại 1,5 bar; phao chống cạn dx-cap-163. Đế khung □50 trên 4 gối cao su chống rung, khớp nối mềm '
         '2 đầu, hộp che cách âm dx-cap-164; khung tựa cột giá bồn GB2 + 2 chân trên thanh đan DAN-08 (không đặt lên tấm ALC, dưới '
         f'là phòng khách E); đáy bơm +{vn(PUMP_BOX[2])}, khung + gối ≈ {vn(FRAME_H)} m, mặt tấm +{vn(roof_top(PUMP_BOX[3]), 3)} → khung cách tấm '
         f'≥ {vn(PUMP_BOX[2] - FRAME_H - roof_top(PUMP_BOX[3]))} m. Điện: TĐ-C/10 (công tơ CHUNG) – {RCBO_SHORT}, cáp {CABLE_MAIN} + cầu dao cách ly '
         'cạnh bơm (new_dien dx-dien-366).')
c['dx-cap-10']['note'] = ('Nối tê trên ống đẩy (sau van 1 chiều) qua ống mềm; giữ ≈ 5,6 L giữa 2,3 bar (dừng) và 1,5 bar (chạy lại) → 1 lần xả '
                          'bồn cầu / rò nhỏ không làm bơm khởi động lại. Màng EPDM nước sạch, áp làm việc 10 bar.')
c['dx-cap-8']['note'] = (f'Hút dương: mực thấp nhất cho bơm chạy +{vn(Z_LOWCUT)} (phao chống cạn) cao hơn tâm bơm +{vn(PUMP[2])} là '
                         f'{vn(Z_LOWCUT - PUMP[2])} m; v = {vn(V50)} m/s; '
                         f'NPSH sẵn có ≈ {vn(NPSHA, 1)} m. {TAG}')
c['dx-cap-11']['note'] = (f'v = {vn(V50)} m/s ở {vn(Q_TOT * 3.6, 1)} m³/h; lên +{vn(Z_DIS_TOP)} (van 1 chiều + van khóa dx-cap-165, tê bình tích áp) rồi '
                          f'xuống đầu đông ống góp (2,40; −6,45). {TAG}')
c['dx-cap-12']['note'] = (f'Bơm chạy: áp ống góp ≈ 2,0 bar > cột nước bồn (≤ 1,7 m) → van 1 chiều đóng. Mất điện / bơm hỏng: nước tự chảy từ '
                          f'bồn vào ống góp → cả nhà vẫn có nước: sen T1 {vn(T1_G["bồn +11,70"], 1)}–{vn(T1_G["bồn +13,00"], 1)} m, sen T2 '
                          f'{rng(T2_G117)} m (bồn +11,70) / {rng(T2_G12)} m (bồn +12,20), T3 chỉ vòi thấp (bồn cầu, lavabo), sen T3 '
                          f'gần như không chảy. Van 1 chiều LÁ LẬT (áp mở thấp) để mất ít cột nước. {TAG}')
c['dx-cap-13']['note'] = f'Lắp đoạn ngang (y −6,82 → −6,45), mũi tên về ống góp; kiểm tra đóng kín khi bơm chạy (không đẩy ngược về bồn). {TAG}'
c['dx-cap-162']['note'] = (f'Kvs ≥ {vn(PRV_KVS, 0)} m³/h. Không có van: T1 thấp nhất (+0,20) tĩnh '
                           f'{vn(TABLE["T1"]["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bom_dung_m"], 1)} m khi bơm dừng và '
                           f'{vn(TABLE["T1"]["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bien_tan_loi_m"], 1)} m nếu biến tần lỗi (H0 38 m) – '
                           'mạng PVC 2023 + thiết bị cũ T1 vốn chạy ≈ 10–11 m. Có van: T1 thấp nhất ≤ '
                           f'{vn(TABLE["T1"]["tinh_thap_nhat_bom_dung_m"], 1)} m; sen WC1 ≈ {vn(T1_PUMP, 1)} m khi bơm chạy; mất điện: van mở '
                           f'hoàn toàn (mất ≈ {vn(TABLE["T1"]["van_giam_ap"]["ton_that_khi_mo_hoan_toan_m (mất điện)"], 1)} m). Lắp sau ĐH-T1, '
                           'có van khóa 2 đầu + lọc Y nhỏ (hoặc lọc tích hợp) để thay không phải xả ống góp.')
c['dx-cap-163']['note'] = ('Phao cáp treo qua nắp bồn, quả phao ở +11,70 (cổ ra Ø50 tâm +11,56): bồn cạn → ngắt bơm tăng áp (ngõ vào biến tần, '
                           'dây dx-dien-368) trước khi hút khí; biến tần còn tự ngắt khi chạy khô. Không thay phao bơm cấp T1 (dx-cap-3).')
c['dx-cap-165']['note'] = 'Van 1 chiều lò xo (chống chảy ngược khi bơm dừng) + van khóa để tháo bơm không xả ống góp.'
c['dx-cap-166']['note'] = 'Khớp nối mềm cao su/inox DN40 2 đầu bơm: cắt rung truyền vào ống và mái; ống gần bơm kẹp đai lót cao su.'
c['dx-cap-1']['note'] = ('Đáy +11,50, miệng +13,18; phao điện bơm cấp T1 (dx-cap-3) BẬT ở +12,20, TẮT ở ≈ +13,00; phao chống cạn bơm tăng áp '
                         '(dx-cap-163) cắt ở +11,70. Cổ ra Ø50 → van tổng + Y lọc → tê chia: hút bơm tăng áp toàn nhà / bypass tự chảy '
                         '(chủ nhà 24/11); cổ vào trên nắp, cổ tràn Ø42 sát miệng, cổ xả cặn Ø27 ở đáy; ống thông hơi nắp có lưới chắn côn '
                         'trùng. Không đặt trên phòng server (yêu cầu 08/09 – đạt).')
c['dx-cap-3']['note'] = ('Phao điện 2 mức của bơm cấp lên bồn (T1): BẬT ở +12,20 (khái niệm +11,70 – giữ +12,20 để lúc mất điện bồn còn '
                         '≥ 0,7 m³ và cột nước tự chảy qua bypass cao hơn), TẮT ở +13,00; điều khiển bơm cấp ở tủ T1 (new_dien: bộ phát '
                         'không dây dx-dien-58). Phao chống cạn của bơm tăng áp là phao riêng dx-cap-163.')
for iid, k in (('dx-cap-15', 'T1'), ('dx-cap-16', 'B'), ('dx-cap-17', 'A'), ('dx-cap-18', 'VP'), ('dx-cap-19', 'D'),
               ('dx-cap-20', 'E'), ('dx-cap-21', 'G')):
    tail = {'T1': 'tùy chọn – chủ nhà có thể chỉ để ống nối (đo tổng = ĐH DAWACO); ngay sau đồng hồ có van giảm áp dx-cap-162 '
                  '(T1 thấp nhất, mạng cũ 2023).',
            'B': 'nhánh T2 trên ống góp có áp (bơm toàn nhà); giữ DN25 + ống Ø32 để lúc mất điện (bypass tự chảy) sen T2 vẫn ≈ 3 m.'}
    tail['A'] = tail['VP'] = tail['B']
    tail['D'] = tail['E'] = tail['G'] = 'nhánh T3 trên ống góp có áp (bơm toàn nhà).'
    c[iid]['note'] = 'Đồng hồ cơ cấp B/C có kiểm định, PN16; tùy chọn loại phát xung đọc từ xa. ' + tail[k]

# ---------------------------------------------------------------- cap calc
calc = CAP['calc']
calc['nhu_cau_ngay']['ghi_chu_so_nguoi'] = ('2 người/căn (tối đa 3) – chủ nhà trả lời "ok" 24/11 14:57Z chưa rõ 2 hay 3 người, đã hỏi lại '
                                           '(cho_chu_nha_xac_nhan); số liệu giữ 2 người/căn. Lưu lượng tính toán theo đương lượng thiết bị '
                                           'không phụ thuộc số người.')
calc['luu_luong_nhom'] = {
    'phuong_an': 'chủ nhà 24/11 14:57Z: 1 bơm tăng áp trên mái cho TOÀN NHÀ – cả 7 nhánh qua 1 ống góp có áp',
    'N_nha_o_T1_A_B_D_E_G': round(N_RES, 2), 'q_nha_o_ls (0,2·N^(1/a) + K·N)': round(q_res(N_RES), 3),
    'q_VP_ls (0,2·α·√N, ≤ Σq)': FC['VP']['q_tt_ls'], 'q_toan_nha_qua_bom_ls': round(Q_TOT, 3), 'Q_bom_m3h': round(Q_TOT * 3.6, 2),
    'truoc_24_11': {'tu_chay_T1_A_B_VP_ls': SRC['new_cap']['calc']['luu_luong_nhom']['tu_chay_T1_A_B_VP_ls'],
                    'sau_bom_D_E_G_ls': SRC['new_cap']['calc']['luu_luong_nhom']['sau_bom_D_E_G_ls']},
}
calc['ong_chinh'] = MAINS
calc.pop('chon_ong_dung_T2_tu_chay', None)
calc['chon_ong_nhanh'] = SIZE
calc['kiem_tra_ap_luc'] = {
    'gia_thiet': {
        'ap_dat_bien_tan': f'{vn(P_SET / 10, 1)} bar tại cảm biến đầu đẩy +{vn(Z_SENSOR)}; dừng khi hết lưu lượng ≈ +0,3 bar; chạy lại −0,5 bar',
        'bien_tan_loi': f'bơm chạy tốc độ tối đa, đóng van: cột áp đóng van H0 ≤ {vn(H0_MAX, 0)} m (yêu cầu khi chọn bơm) + bồn đầy +13,00',
        'tu_chay': 'mất điện / bơm hỏng: bồn → van tổng + Y lọc → bypass (van 1 chiều lá lật) → ống góp; tổn thất chung '
                   f'{vn(H_GRAV_COMMON)} m ở {vn(Q_TOT, 2)} l/s (toàn nhà dùng như lúc có điện – thiên an toàn)',
        'ton_that_chung_khi_bom_chay_m (đầu đẩy → ống góp)': round(H_PUMP_COMMON, 2),
        'sen': 'đầu sen = sàn + 2,00; nhánh tới hạn: bình NL (1 m) + ống nóng tới vòi trộn; T1 qua van giảm áp dx-cap-162 đặt 1,0 bar (+11,45)',
        'thap_nhat': 'van bồn cầu = sàn + 0,20 (T1 +0,20)',
    },
    'gioi_han': {
        'TCVN 4513:1988 – áp lực làm việc lớn nhất mạng sinh hoạt': '60 m',
        'TCVN 4513:1988 – áp lực tự do tối thiểu ở vòi sen': '3 m (mục tiêu khi bơm chạy: sen T3 ≥ 10 m)',
        'thiết kế (tự đặt) – áp tĩnh ở thiết bị khi bơm dừng': '≤ 35 m (chống ồn, va đập, hao van phao / vòi trộn)',
        'thiết kế (tự đặt) – T1 mạng PVC 2023 + thiết bị cũ (thiết kế cho bồn cũ ≈ 10–11 m)': '≤ 25 m',
        'bình nóng lạnh đầu vào lạnh': '0,6–0,8 MPa (lấy 0,6 MPa) – van an toàn 0,7 MPa',
        'ống PPR': 'PN10 lạnh 1,0 MPa (20 °C); PN20 nóng ≥ 0,8 MPa (70 °C, thận trọng)',
        'đồng hồ nước': 'PN16 (1,6 MPa)',
    },
    'bang': TABLE,
    'ap_dat_toi_thieu_bar': {'sen T3 ≥ 10 m': round(need10 / 10, 2), 'sen T3 ≥ 3 m': round(need3 / 10, 2),
                             'chon': f'{vn(P_SET / 10, 1)} bar – sen T3 {rng(T3_PUMP)} m, T2 {rng(T2_PUMP)} m, T1 {vn(T1_PUMP, 1)} m; '
                                     'biến tần cho phép chỉnh 1,6–2,4 bar nếu chủ nhà thấy mạnh/yếu'},
    'ket_luan': (f'ĐẠT: bơm chạy sen T3 {rng(T3_PUMP)} m, T2 {rng(T2_PUMP)} m, T1 {vn(T1_PUMP, 1)} m (≥ 3 m; T3 ≥ 10 m). Áp tĩnh lớn nhất khi bơm '
                 f'dừng: T3 {vn(TABLE["D"]["tinh_thap_nhat_bom_dung_m"], 1)} m, T2 {vn(TABLE["A"]["tinh_thap_nhat_bom_dung_m"], 1)} m (≤ 35 m); '
                 f'khi biến tần lỗi T2 {vn(TABLE["A"]["tinh_thap_nhat_bien_tan_loi_m"], 1)} m (≤ 60 m TCVN, bình NL T2 '
                 f'{vn(TABLE["A"]["tinh_binh_NL_bien_tan_loi_m"] / 100, 2)} MPa ≤ 0,6). T1 KHÔNG có van giảm áp sẽ là '
                 f'{vn(TABLE["T1"]["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bom_dung_m"], 1)} m / '
                 f'{vn(TABLE["T1"]["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bien_tan_loi_m"], 1)} m > 25 m cho mạng cũ → THÊM van giảm áp '
                 f'dx-cap-162 (1,0 bar) → T1 ≤ {vn(TABLE["T1"]["tinh_thap_nhat_bom_dung_m"], 1)} m. Mất điện (bypass): T1 '
                 f'{vn(T1_G["bồn +11,70"], 1)}–{vn(T1_G["bồn +13,00"], 1)} m, T2 {vn(min(T2_G117), 1)}–{vn(max(T2_G12), 1)} m (sát 3 m), T3 sen '
                 f'không đạt ({rng(T3_G13)} m khi bồn đầy) – chỉ vòi thấp (bồn cầu T3 tĩnh {vn(T3_WC_GRAV, 1)} m).'),
}
calc['bom_tang_ap'] = {
    'phuc_vu': 'TOÀN NHÀ – 7 nhánh đồng hồ T1 (qua van giảm áp), B, A, VP, D, E, G (chủ nhà 24/11 14:57Z)',
    'N_nha_o': round(N_RES, 2), 'q_VP_ls': FC['VP']['q_tt_ls'], 'q_tt_ls': round(Q_TOT, 3), 'Q_m3h': round(Q_TOT * 3.6, 2),
    'ap_dat_bar': P_SET / 10, 'z_cam_bien': Z_SENSOR, 'ap_dung_bar (hết lưu lượng)': (P_SET + DP_STOP) / 10,
    'ap_chay_lai_bar': (P_SET - DP_RESTART) / 10,
    'ap_dat_toi_thieu_bar (sen T3 ≥ 10 m)': round(need10 / 10, 2),
    'ton_that_hut_m': round(H_SUC, 2),
    f'cot_nuoc_hut_thap_nhat_m (phao chống cạn +{vn(Z_LOWCUT)} – tâm bơm +{vn(PUMP[2])})': round(Z_LOWCUT - PUMP[2], 2),
    'H_bom_tai_Q_m': round(H_DUTY, 2), 'H_chon_m (+0,7 m Y lọc bẩn)': H_SEL,
    'NPSH_san_co_m': round(NPSHA, 1),
    'P_thuy_luc_W': round(P_HYD), 'hieu_suat_bom_gia_dinh': ETA_PUMP, 'P2_tinh_kW': round(P2_CALC, 2), 'P2_chon_kW': 0.75,
    'P1_toi_da_kW': 1.1, 'H0_dong_van_toi_da_m': H0_MAX,
    'chon': (f'Bơm tăng áp BIẾN TẦN ÁP KHÔNG ĐỔI (êm vì đặt trên phòng T3), đa tầng cánh trục ngang inox, biến tần tích hợp (cảm biến áp, '
             f'van 1 chiều, chống chạy khô, bảo vệ quá dòng), 1 pha 230 V: Q {vn(Q_TOT * 3.6, 1)} m³/h tại H ≥ {H_SEL} m, P2 0,75 kW '
             f'(P1 ≤ 1,1 kW), H0 ≤ {vn(H0_MAX, 0)} m, ồn ≤ 55 dB(A) @ 1 m, IP55; đặt {vn(P_SET / 10, 1)} bar.'),
    'binh_tich_ap': ('24 L màng EPDM, PN10, nạp khí 1,4 bar (≈ 0,7 × áp đặt): nước giữ giữa 2,3 bar (dừng) và 1,5 bar (chạy lại) ≈ 5,6 L '
                     '(Boyle) → 1 lần xả bồn cầu / rò nhỏ không khởi động bơm'),
    'chong_chay_kho': 'phao chống cạn dx-cap-163 trong bồn (cắt ≤ +11,70, chạy lại ≥ +11,90) nối ngõ vào biến tần + chức năng chạy khô của biến tần',
    'chong_rung_on': ('khung □50 mạ kẽm trên 4 gối cao su (lò xo) chống rung, khớp nối mềm DN40 hút + đẩy, kẹp ống lót cao su; hộp che cách âm '
                      'thoáng gió dx-cap-164; khung tựa cột GB2 + chân trên DAN-08 – không bắt vào tấm ALC (dưới là phòng khách E)'),
    'bypass': f'Ø50 + van 1 chiều lá lật DN40 từ tê chia sau van tổng vào ống góp: tổn thất chung tự chảy {vn(H_GRAV_COMMON)} m',
    'dien': f'TĐ-C/10 (công tơ CHUNG): {RCBO_TXT}, cáp {CABLE_MAIN} (đi chung ống mái Ø40 với 6 mạch – tính hệ số nhóm), cầu dao '
            'cách ly 2P 16A IP65 cạnh bơm – new_dien',
    'truoc_24_11': SRC['new_cap']['calc']['bom_tang_ap']['chon'] + ' – chỉ D, E, G',
}
t1 = TABLE['T1']
calc['T1_ap_luc'] = {
    'z_dau_sen_WC1': Z_SEN['T1'], 'q_T1_ls': FC['T1']['q_tt_ls'],
    'van_giam_ap': f'dx-cap-162 sau ĐH-T1 trên mái (+11,45), đặt {vn(P_PRV / 10, 1)} bar, Kvs ≥ {vn(PRV_KVS, 0)} m³/h',
    'sen_bom_chay_m': t1['sen_bom_chay_m'], 'sen_tu_chay_m': t1['sen_tu_chay_m'],
    'tinh_thap_nhat_m (bơm dừng / biến tần lỗi – van giảm áp giữ)': t1['tinh_thap_nhat_bom_dung_m'],
    'ket_luan': (f'T1 (mạng 2023) nhận ≤ {vn(t1["tinh_thap_nhat_bom_dung_m"], 1)} m tĩnh nhờ van giảm áp (không van: '
                 f'{vn(t1["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bom_dung_m"], 1)}–'
                 f'{vn(t1["van_giam_ap"]["khong_co_van: tinh_thap_nhat_bien_tan_loi_m"], 1)} m); sen WC1 {vn(T1_PUMP, 1)} m khi bơm chạy (bồn cũ ≈ 6–8 m). '
                 'Ống C1-D34 cũ thử áp ≥ 6 bar trước khi giữ (Q-C9).'),
}
calc['bon_mai']['phao_bat_bom_de_xuat'] = (calc['bon_mai']['phao_bat_bom_de_xuat'] +
                                           '. Giữ +12,20 sau 24/11: T2 không còn cần cho áp lực khi có điện (đã qua bơm) nhưng tăng dự trữ và cột nước tự chảy khi mất điện.')
calc['bon_mai']['phao_chong_can_bom_tang_ap'] = '+11,70 cắt / +11,90 chạy lại (dx-cap-163); dưới +11,70 còn ≈ 0,21 m³ không bơm (chống hút khí ở cổ ra Ø50 +11,56)'
lk = calc['lech_khai_niem']
for e in lk:
    if e['muc'] == 'Áp lực T2 tự chảy':
        e['de_xuat'] = (e['de_xuat'] + f' {TAG} Nay T2 qua bơm tăng áp toàn nhà (sen T2 {rng(T2_PUMP)} m); Ø32 + DN25 giữ cho lúc mất điện.')
    if e['muc'] == 'Vị trí bơm tăng áp':
        e['de_xuat'] = (f'{TAG} Bơm toàn nhà ({vn(PUMP[0])}; {vn(PUMP[1])}; +{vn(PUMP[2])}) trong hộp che x 2,15–2,85 × y −7,05…−6,38 ở góc '
                        'đông-nam giá bồn, ngoài lối đọc đồng hồ; mặt bắc hộp NẰM TRƯỚC mặt thổi dàn CN-B (cách ≈ 0,82 m, ≥ 0,5 m) → '
                        'mặt bắc kín + tấm chắn gió nóng, lam thông gió ở mặt đông/nam; trước đó (2,05; −6,30) trong cụm CDH.')
    if e['muc'] == 'Cao độ ống góp CDH':
        e['de_xuat'] = e['de_xuat'] + f' {TAG} Nay 1 ống góp có áp Ø50 x 0,30–2,40.'
lk.append({'muc': 'Bơm tăng áp toàn nhà (chủ nhà 24/11 14:57Z)', 'khai_niem': 'BTA-T3 0,25–0,37 kW chỉ cho D, E, G; ống góp 2 khoang (tự chảy / sau bơm)',
           'de_xuat': (f'1 bơm biến tần 0,75 kW (Q {vn(Q_TOT * 3.6, 1)} m³/h, H {H_SEL} m, đặt 2,0 bar) cấp 7 nhánh qua 1 ống góp có áp Ø50 + bypass '
                       'Ø50 van 1 chiều lá lật; van giảm áp 1,0 bar nhánh T1; phao chống cạn; hộp che cách âm.')})

# ---------------------------------------------------------------- cap assumptions / questions / review
A = CAP['assumptions']
A[0] = ('Theo khái niệm MEP 24/11 (new_concept.json): bồn 1 500 L giữ; cụm đồng hồ CDH trên mái cạnh bồn; ống cấp xuống qua 3 lỗ mái '
        'P1 (T1, B), P2 (A, D), P3 (E, G, VP); mỗi WC một bình nóng lạnh riêng. THEO CHỦ NHÀ 24/11 14:57Z ("bơm tăng áp trên mái cho toàn '
        'nhà"): 1 bơm tăng áp biến tần trên mái cạnh bồn cấp TOÀN NHÀ (7 nhánh T1, B, A, VP, D, E, G) qua 1 ống góp có áp; bypass tự chảy '
        'có van 1 chiều để mất điện / bơm hỏng vẫn có nước.')
A[1] = ('Trước 24/11 T2 tự chảy: tính đủ chuỗi tổn thất (đồng hồ, van 1 chiều, bình NL + van an toàn, ống nóng tới sen) thì Ø25 + ĐH DN20 '
        'chỉ còn 0,5–2,3 m ở đầu sen T2 → đã đổi ống C-A, C-B, C-VP Ø32 + ĐH DN25 và phao bật bơm cấp +12,20. Nay T2 qua bơm '
        f'(sen {rng(T2_PUMP)} m); GIỮ Ø32 + DN25 để lúc mất điện (bypass) sen T2 còn {vn(min(T2_G117), 1)}–{vn(max(T2_G12), 1)} m. D, E, G giữ Ø25 + DN20.')
A[9] = ('Mỗi căn 2 người (tối đa 3), VP ≤ 11 người – như khái niệm; nhu cầu ngày 2,66 m³ lấy từ khái niệm. Chủ nhà trả lời "ok" 24/11 '
        '14:57Z cho câu 2 hay 3 người – chưa rõ, đã hỏi lại: GIỮ 2 người/căn (cho_chu_nha_xac_nhan); lưu lượng tính toán theo đương lượng '
        'thiết bị không đổi.')
A.append(f'Áp lực sau bơm: đặt {vn(P_SET / 10, 1)} bar tại đầu đẩy +{vn(Z_SENSOR)}; giới hạn tự đặt ≤ 35 m tĩnh ở thiết bị khi bơm dừng, ≤ 25 m cho '
         'mạng cũ T1 (→ van giảm áp 1,0 bar nhánh T1), ≤ 60 m (TCVN 4513) và ≤ 0,6 MPa ở bình NL khi biến tần lỗi (H0 ≤ 38 m).')
OQ = CAP['open_questions']
set_q(OQ, 'Q-C10', 'da_chot',
      ans('D1457_4', f'cả 7 nhánh qua 1 bơm biến tần trên mái: sen T2 {rng(T2_PUMP)} m, T3 {rng(T3_PUMP)} m, T1 {vn(T1_PUMP, 1)} m khi bơm chạy '
                     f'(bơm 0,75 kW, Q {vn(Q_TOT * 3.6, 1)} m³/h, H {H_SEL} m – lớn hơn mức ≈ 0,55 kW ước lúc hỏi vì tính đủ T1 + nhánh T1 có van '
                     'giảm áp). Mất điện: bypass tự chảy.'))
for q in OQ:
    if q['id'] == 'Q-C1':
        q['ghi_chu'] = ('24/11: chủ nhà chốt bơm tăng áp trên mái cho toàn nhà → cụm đồng hồ CDH giữ trên mái cạnh bồn + bơm; câu hỏi '
                        'còn lại: thang leo mái cố định + loại đồng hồ phát xung.')
add_q(OQ, 'Q-C11', 'KS kết cấu',
      'Khung đỡ bơm tăng áp toàn nhà + bình tích áp 24 L (≈ 80 kg) tựa cột giá bồn GB2 và 2 chân trên thanh đan DAN-08 (y −7,20) qua mạch '
      'tấm ALC (chụp chống thấm như chân giá GD-CN), gối cao su chống rung – duyệt? (dưới là phòng khách E)')
rv = CAP['review']
rv['remaining_issues'] = [
    (f'{TAG} Bơm tăng áp toàn nhà: khi mất điện (bypass tự chảy) sen T2 chỉ {vn(min(T2_G117), 1)}–{vn(max(T2_G12), 1)} m (sát 3 m), sen T3 không '
     'đạt (chỉ vòi thấp) – chấp nhận như chế độ dự phòng; có điện thì mọi nhánh đạt.'
     if s.startswith('T2 tự chảy chỉ 3,1–3,6 m') else s) for s in rv['remaining_issues']]
rv['standards_checked'] = [
    (f'TCVN 4513:1988 – q tính toán (Bảng 13 đương lượng; toàn nhà {vn(Q_TOT, 2)} l/s qua 1 bơm), áp lực tự do ≥ 3 m ở sen (bơm chạy: '
     f'T1 {vn(T1_PUMP, 1)} m, T2 {rng(T2_PUMP)} m, T3 {rng(T3_PUMP)} m), áp làm việc ≤ 60 m (lớn nhất '
     f'{vn(TABLE["A"]["tinh_thap_nhat_bien_tan_loi_m"], 1)} m khi biến tần lỗi), vận tốc ≤ 1,5 m/s (≤ {vn(V50)} m/s), dung tích két + '
     f'trạm bơm {TAG}' if s.startswith('TCVN 4513:1988') else s) for s in rv['standards_checked']]
rv['cap_nhat_chu_nha_2411'] = ('dx_owner2411_patch.py: cụm mái làm lại theo quyết định 4 (dx-cap-4…14, 22 đổi hình học/nhãn, thêm dx-cap-162…166); '
                               'calc.kiem_tra_ap_luc / bom_tang_ap / kiem_tra_mat_bang_mai tính lại; kiểm lại bằng dx_cap_check, '
                               'dx_wet_review_check, dx_rv_dry_check.')
CAP['owner_decisions'] = decisions(
    ['D1457_4', 'D1457_2', 'D1457_3'],
    {'D1457_4': 'Cụm mái làm lại: 1 bơm biến tần 0,75 kW + 1 ống góp có áp Ø50 + bypass tự chảy; van giảm áp nhánh T1; phao chống cạn; '
                'hộp che bơm (dx-cap-4…14, 22, 162…166); calc tính lại cho toàn nhà.',
     'D1457_2': 'Nhu cầu nước giữ 2 người/căn (chờ xác nhận); lưu lượng tính toán theo đương lượng thiết bị không đổi.',
     'D1457_3': 'Điện bơm tăng áp đo qua công tơ CHUNG trong TĐ-KT (new_dien TĐ-C/10).'},
    {'D1457_4': ['Q-C10'], 'D1457_2': [], 'D1457_3': []})

# =====================================================================================================
# B. ELECTRICAL (new_dien.json)
# =====================================================================================================
ISO = (2.90, -6.70, 11.62)            # [soát 24/11] +0,07 theo bơm nâng 0,08
Z_TERM = PUMP_BOX[5] - 0.07           # hộp đấu dây trên thân bơm
d = DB
set_pts(d['dx-dien-55'], P((2.45, -5.10, 11.40), (2.45, -5.85, 11.30), (2.90, -6.20, 11.25), (2.90, -6.70, 11.25),
                          (2.90, -6.70, ISO[2] - 0.09)))
d['dx-dien-55'].update(label=f'Cáp bơm tăng áp toàn nhà {CABLE_MAIN} (ống chống UV Ø25) → cầu dao cách ly cạnh bơm', d_mm=25,
                       connects_to=['dx-dien-52', 'dx-dien-366'], circuit='TĐ-C/10',
                       note=f'Bơm dời theo new_cap (chủ nhà 24/11: bơm toàn nhà (2,50; −6,82)); đi sát mặt mái ngoài hộp che, phía đông. {TAG}')
set_pts(d['dx-dien-56'], P(PUMP))
d['dx-dien-56'].update(
    label='Bơm tăng áp TOÀN NHÀ 0,75 kW (P1 ≤ 1,1 kW) biến tần áp không đổi – hộp đấu nguồn IP55 trên bơm',
    connects_to=['dx-dien-367', 'dx-cap-9', 'dx-dien-368'], circuit='TĐ-C/10 – bơm tăng áp toàn nhà',
    note=f'Chủ nhà 24/11 14:57Z: 1 bơm cấp cả 7 nhánh (T1, A, B, VP, D, E, G) – thay bơm T3 0,25–0,37 kW. {RCBO_TXT} – biến tần 1 pha '
         f'– tại TĐ-C, cáp {CABLE_MAIN} (ống mái chung 7 mạch); cầu dao cách ly 2P 16A IP65 dx-dien-366 cạnh bơm; '
         'tín hiệu phao chống cạn dx-dien-368 vào ngõ vào biến tần; chống chạy khô + quá dòng có sẵn trong biến tần. Khung bơm nối '
         'đẳng thế về PE cùng giá bồn.')
set_pts(d['dx-dien-59'], P((2.35, -5.45, 11.65), (2.35, -5.45, 11.90), (2.10, -7.00, 11.90), (1.34, -7.01, 11.90), (1.34, -7.01, 13.26),
                          (1.15, -7.35, 13.26), (1.15, -7.35, 13.22)))
d['dx-dien-59'].update(label='Dây nguồn bộ phát phao (2×1,5, ống chống UV Ø20) rẽ từ ổ cắm bảo trì mái (TĐ-C/11), vượt dầm giá bồn, men thân bồn',
                       connects_to=['dx-dien-57', 'dx-dien-58'],
                       note=f'Trước đây rẽ từ đầu bơm tăng áp (2,05; −6,30) – bơm đã dời; nay rẽ từ hộp ổ cắm dx-dien-57 cùng mạch TĐ-C/11 '
                            f'(mạch ghi trên dây vốn là TĐ-C/11). {TAG}')
NEW_D = 366   # dx-dien-364/365 are referenced (wrongly) by dx-dien-10 – skipped so they are not aliased
append_item(DIEN, d, 'dx-dien-366', kind='point', type='cau_dao_cach_ly', fl='MAI', flat='Khu chung', pts=P(ISO),
            label='Cầu dao cách ly 2P 16A IP65 cạnh bơm tăng áp toàn nhà (khóa được ở OFF)', connects_to=['dx-dien-55', 'dx-dien-367'],
            circuit='TĐ-C/10 – bơm tăng áp toàn nhà',
            note='Gắn khung hộp che bơm mặt đông, nhìn thấy bơm; chỉ thao tác khi bơm đã dừng (nút STOP biến tần) hoặc chọn loại AC-23A. '
                 f'{TAG}')
append_item(DIEN, d, 'dx-dien-367', kind='pipe', type='tuyen_day', fl='MAI', flat='Khu chung',
            pts=P(ISO, (2.90, -6.82, ISO[2]), (2.60, -6.82, ISO[2]), (2.60, -6.82, Z_TERM)), d_mm=20,
            label=f'Cáp cầu dao cách ly → hộp đấu biến tần bơm {CABLE_TAIL} (ống mềm chống UV Ø20, đầu cosse IP55)',
            connects_to=['dx-dien-366', 'dx-dien-56'], circuit='TĐ-C/10',
            note=f'Ống mềm cho phép bơm rung trên gối cao su; đoạn ngắn 1 mạch riêng: Iz 24 × 0,71 = 17,0 A ≥ In {RCBO_IN} A (hộp đấu bơm '
                 f'nhỏ thường chỉ nhận ≤ 2,5 mm²). {TAG}')
append_item(DIEN, d, 'dx-dien-368', kind='pipe', type='tuyen_day', fl='MAI', flat='Khu chung',
            pts=P((2.58, -6.88, Z_TERM), (2.58, -6.88, 11.95), (1.26, -6.99, 11.95), (1.26, -6.99, 13.32), (1.26, -7.80, 13.32),
                  (1.26, -7.80, 13.22)), d_mm=16,
            label='Dây tín hiệu phao chống cạn 2×0,75 (ống chống UV Ø16 riêng) biến tần bơm → nắp bồn',
            connects_to=['dx-dien-56', 'dx-cap-163'], circuit='TĐ-C/10 – tín hiệu chống chạy khô',
            note=f'Đi song song (cách ≥ 0,05 m) dây nguồn bộ phát phao dx-dien-59, ống riêng (tín hiệu điện áp thấp của biến tần). {TAG}')

# ---- circuit numbers (TĐ-C/10)
RHO, U1 = 0.0225, 230.0
P1_W, LAMBDA = 1100.0, 0.70
IB = P1_W / (U1 * LAMBDA)
IZ_B1 = {2.5: 24.0, 4.0: 32.0}          # Cu/PVC B1 (ống), 2 dây mang tải, 30 °C – IEC 60364-5-52 B.52.4
K_T50 = 0.71                            # PVC, ống trên mái nắng ≈ 50 °C (B.52.14)
K_GRP_TAB = {1: 1.0, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60, 6: 0.57, 7: 0.54, 8: 0.52, 9: 0.50}   # B.52.17 bó / trong ống
N_GRP = len([x for x in d['dx-dien-52']['circuit'].split(',') if x.strip()])     # mạch trong ống mái Ø40 dx-dien-52
K_GRP = K_GRP_TAB[N_GRP]
IZ_ROOF = IZ_B1[4.0] * K_T50 * K_GRP    # 2×4 trong ống mái chung
IZ_ROOF_25 = IZ_B1[2.5] * K_T50 * K_GRP  # 2×2,5 nếu giữ như bản trước (để ghi lý do đổi)
IZ_TAIL = IZ_B1[2.5] * K_T50            # đoạn cầu dao → bơm, 1 mạch
pt = lambda iid: d[iid]['pts']           # noqa: E731
L_IN = 1.65 + 2.95 + 0.60 + 1.05        # TĐ-C → máng trần hành lang → P-AC3e → lên mái (theo tuyến TĐ-C/9 của new_dien)
L_4 = (L_IN + plen(pt('dx-dien-52')) + plen(pt('dx-dien-55'))) * 1.15
L_25 = plen(pt('dx-dien-367')) * 1.15
L_C10 = L_4 + L_25
DU_C10 = 200.0 * IB * (RHO / 4.0 * L_4 + RHO / 2.5 * L_25) * 1.0 / U1
OK_C10 = IB <= RCBO_IN <= min(IZ_ROOF, IZ_TAIL)
CH_OLD = SRC['new_concept']['electrical']['loads'][6]
assert CH_OLD['id'] == 'CHUNG'
CH_ITEMS = dict(CH_OLD['items_kW'], bom_tang_ap=1.1)
CH_INST = round(sum(CH_ITEMS.values()), 2)
CH_DEM = round(sum(v * (0.2 if k == 'o_cam_mai_bao_tri' else 1.0) for k, v in CH_ITEMS.items()), 1)
IB_TDC = round(CH_DEM * 1000 / (230 * 0.9), 1)
DU_TDC = 200.0 * 1.0 * IB_TDC * (RHO / 6.0) * 0.9 / U1
DU_SUB = SRC['new_dien']['calc']['cap_tong']['TCT → TĐ-KT (cho thuê)']['ΔU_%']
DU_TOT = round(DU_SUB + DU_TDC + DU_C10, 2)
# loads / phases (same formulas as dx_concept_build.py)
LOADS = copy.deepcopy(SRC['new_concept']['electrical']['loads'])
for l in LOADS:
    if l['id'] == 'CHUNG':
        l['items_kW'] = CH_ITEMS
        l['P_installed_kW'] = CH_INST
        l['P_demand_kW'] = CH_DEM
        l['I_A_1ph'] = round(CH_DEM * 1000 / (220 * 0.9), 1)
        l['name'] = ('Dùng chung (TĐ-C): đèn hành lang/sảnh/thang, đèn sự cố + EXIT, server + máy lạnh server 24/7, bơm tăng áp TOÀN NHÀ '
                     '(mái, 0,75 kW – P1 1,1 kW), ổ cắm mái')
SUM_DEM = round(sum(l['P_demand_kW'] for l in LOADS), 1)
P_TT = round(SUM_DEM * 0.70, 1)
S_TT = round(P_TT / 0.9, 1)
I3 = round(S_TT * 1000 / (math.sqrt(3) * 380), 1)
I1 = round(S_TT * 1000 / 220, 1)
PH, SPH = {}, {}
for l in LOADS:
    PH[l['phase']] = round(PH.get(l['phase'], 0) + l['P_demand_kW'], 1)
    if l['id'] in ('A', 'B', 'VP', 'D', 'E', 'G', 'CHUNG'):
        SPH[l['phase']] = round(SPH.get(l['phase'], 0) + l['P_demand_kW'], 1)
SUB_DEM = round(sum(SPH.values()), 1)
SUB_IMAX = round(max(SPH.values()) * 0.85 * 1000 / (220 * 0.9), 1)
avg = sum(PH.values()) / 3
UNBAL = round((max(PH.values()) - min(PH.values())) / avg * 100, 1)
PH_ALT = dict(PH, L1=round(PH['L1'] + 1.9, 1), L3=round(PH['L3'] - 1.9, 1))
UNBAL_ALT = round((max(PH_ALT.values()) - min(PH_ALT.values())) / avg * 100, 1)

dc = DIEN['calc']
for row in dc['bang_mach_TĐ-C']:
    if row['mạch'].startswith('TĐ-C/10'):
        row.clear()
        row.update({
            'mạch': 'TĐ-C/10 – bơm tăng áp TOÀN NHÀ (mái; cấp T1, A, B, VP, D, E, G)',
            'thiết bị': RCBO_TXT + ' + cầu dao cách ly 2P 16A IP65 cạnh bơm',
            'cáp': (f'{CABLE_MAIN} (TĐ-C → máng hành lang → P-AC3e → ống mái Ø40 dx-dien-52 chung {N_GRP} mạch → ống chống UV Ø25) + '
                    f'đoạn cầu dao → bơm {CABLE_TAIL} ống mềm'),
            'số điểm': 1, 'P_đặt_W': int(P1_W), 'Ib_A': round(IB, 2), 'In_A': RCBO_IN,
            f'Iz_A (ống mái chung {N_GRP} mạch, 50 °C)': round(IZ_ROOF, 1), 'Iz_A (đoạn cầu dao → bơm, 1 mạch)': round(IZ_TAIL, 1),
            'Ib≤In≤Iz': 'đạt' if OK_C10 else 'XEM', 'L_m': round(L_C10, 1), 'ΔU_mạch_%': round(DU_C10, 2),
            'ΔU_tổng_%': DU_TOT, 'pha': 'L3',
            'ghi_chú': ('bơm P2 0,75 kW, P1 ≤ 1,1 kW, hệ số công suất biến tần 1 pha λ ≈ 0,7 (không PFC); khởi động mềm (không có dòng '
                        'khởi động trực tiếp); TT: R_A·IΔn = 4 × 0,03 = 0,12 V ≤ 50 V; '
                        f'Iz = {vn(IZ_B1[4.0], 0)} A (B1, 2×4) × {vn(K_T50)} (50 °C) × {vn(K_GRP)} ({N_GRP} mạch chung ống mái Ø40) = '
                        f'{vn(IZ_ROOF, 1)} A ≥ In {RCBO_IN} A; [soát 24/11] bản trước 2×2,5 + C16 ghi Iz 17,0 A là bỏ sót hệ số nhóm – '
                        f'thực tế {vn(IZ_ROOF_25, 1)} A < 16 A. Chọn bơm: kiểm CB/cầu chì hãng cho phép ≥ {RCBO_IN} A; '
                        'trước 24/11: bơm T3 370 W, RCBO 16A, Ib 1,79 A'),
        })
dc['phu_tai']['P_tt_kW']['CHUNG'] = CH_DEM
dc['phu_tai']['tổng_kW'] = SUM_DEM
dc['phu_tai']['P_tt_nhà_kW'] = P_TT
dc['phu_tai']['S_kVA (cosφ 0,9)'] = S_TT
dc['phu_tai']['I_nếu_1_pha_A'] = I1
dc['phu_tai']['I_3_pha_A'] = I3
dc['phu_tai']['chia_pha_kW (tổng, chưa k_đt)'] = PH
dc['phu_tai']['lệch_pha_%'] = UNBAL
dc['phu_tai']['kết luận'] = (f'phải nâng 3 pha 380/220 V (1 pha hiện hữu MCB 50 A ≈ 11 kVA không đủ); S_tt ≈ {vn(S_TT, 1)} kVA'
                             + (' – vượt 40 kVA → đăng ký EVN ≈ 45 kVA (hoặc KS điện chốt lại k_đt)' if S_TT > 40 else ' – đăng ký EVN 40 kVA')
                             + '; công tơ 10(100) A, MCCB 3P 100A đủ')
dc['cap_tong']['MCCB_tổng_TCT'] = f'3P 100A (≥ 1,25 × {vn(I3, 1)} A; chọn lọc với 80A + 63A phía dưới); công tơ EVN trực tiếp 10(100) A'
dc['phu_tai']['cập_nhật_24_11'] = (f'chủ nhà 24/11: bơm tăng áp toàn nhà 1,1 kW (P1) thay 0,37 kW → CHUNG {CH_OLD["P_demand_kW"]} → {CH_DEM} kW, '
                                   f'tổng {SRC["new_dien"]["calc"]["phu_tai"]["tổng_kW"]} → {SUM_DEM} kW; lệch pha '
                                   f'{SRC["new_dien"]["calc"]["phu_tai"]["lệch_pha_%"]} → {vn(UNBAL, 1)} % (< 15 %, chấp nhận). Muốn < 10 %: chuyển ổ sạc '
                                   f'TCT/3 (1,9 kW) từ L3 sang L1 → {vn(UNBAL_ALT, 1)} % (chưa đổi – chờ KS điện chốt).')
tdc = dc['cap_tong']['TĐ-KT → TĐ-C (dùng chung)']
tdc['Ib_A'] = IB_TDC
tdc['ΔU_%'] = round(DU_TDC, 2)
tdc['ghi_chú'] = f'Ib theo P_tt CHUNG {CH_DEM} kW (bơm tăng áp toàn nhà 1,1 kW) ≤ RCBO 32A ≤ Iz 38,5 A – đạt {TAG}'
dc['sut_ap']['TĐ-C/10 bơm tăng áp toàn nhà'] = {'L_m': round(L_C10, 1), 'Ib_A': round(IB, 2), 'ΔU_mạch_%': round(DU_C10, 2),
                                                 'ΔU_từ_EVN_%': DU_TOT, 'giới_hạn_%': 5, 'kết_luận': 'đạt'}
dc['TĐ-KT']['quyết_định_chủ_nhà'] = ('24/11/2026 14:57Z "công tơ con ở phòng kỹ thuật": 7 công tơ con (A, B, VP, D, E, G, CHUNG) trong TĐ-KT '
                                      'phòng kỹ thuật T3 – phương án A; bỏ phương án cụm công tơ ở cổng.')
mai = dc['diem_dien_theo_tang'].get('MAI') if isinstance(dc.get('diem_dien_theo_tang'), dict) else None
if isinstance(mai, dict):
    mai['cau_dao_cach_ly'] = mai.get('cau_dao_cach_ly', 0) + 1
    mai['tuyen_day'] = mai.get('tuyen_day', 0) + 2
dc['lech_khai_niem'].append(f'{TAG} Bơm tăng áp: khái niệm BTA-T3 0,37 kW (1,55; −6,45) chỉ D, E, G → bơm toàn nhà 0,75 kW (P1 1,1 kW) tại '
                            f'(2,50; −6,82) theo new_cap: TĐ-C/10 {RCBO_SHORT}, cáp {CABLE_MAIN}, cầu dao cách ly cạnh bơm, dây phao '
                            'chống cạn; dây bộ phát phao bồn rẽ từ ổ cắm mái.')
DIEN['review']['remaining_issues'].append(
    f'[soát 24/11] Ống mái Ø40 dx-dien-52 chứa {N_GRP} mạch ({d["dx-dien-52"]["circuit"]}) ở ≈ 50 °C: hệ số nhóm {vn(K_GRP)} × nhiệt '
    f'{vn(K_T50)} → cáp 2×4 chỉ còn Iz ≈ {vn(IZ_ROOF, 1)} A, 2×2,5 ≈ {vn(IZ_ROOF_25, 1)} A – nhỏ hơn MCB 20/25 A của cáp điều hòa '
    'DB-*/8 và 16 A của TĐ-C/9, TĐ-C/11; ống Ø40 cũng quá đầy cho 7 cáp. KS điện: tách 2–3 ống (hoặc máng cáp có nắp, che nắng) '
    'trên mái và tính lại Iz từng mạch. TĐ-C/10 (bơm) đã tính theo nhóm: 2×4 + C10.')
DIEN['assumptions'][12] = (DIEN['assumptions'][12] + f' {TAG} Sau khi bơm tăng áp toàn nhà (1,1 kW) vào nhóm CHUNG (L3): lệch pha '
                           f'≈ {vn(UNBAL, 1)} % (< 15 %); chuyển ổ sạc sang L1 → {vn(UNBAL_ALT, 1)} %.')
DIEN['standards'] = [s.replace('– nếu EVN Đà Nẵng đồng ý lắp công tơ riêng từng căn thì dùng phương án B. Cần xác minh với Điện lực Ngũ Hành Sơn.',
                               '– chủ nhà chốt 24/11: 7 công tơ con trong TĐ-KT phòng kỹ thuật (bỏ phương án cụm công tơ ở cổng). Cần xác minh '
                               'việc cấp 3 pha với Điện lực Ngũ Hành Sơn.') for s in DIEN['standards']]

# ---- dien open questions -> objects
OQD = []
for s in SRC['new_dien']['open_questions']:
    m = re.match(r'^(Q-Đ\d+) \(([^)]*)\): (.*)$', s)
    assert m, s
    OQD.append({'id': m.group(1), 'to': m.group(2), 'q': m.group(3)})
DIEN['open_questions'] = OQD
q1 = set_q(OQD, 'Q-Đ1', 'da_chot',
           ans('D1457_3', '1 công tơ EVN 3 pha tại TCT + 7 công tơ con (A, B, VP, D, E, G, CHUNG) trong TĐ-KT phòng kỹ thuật T3. Phương án '
                          'công tơ EVN riêng từng căn / cụm công tơ ở cổng đã BỎ. Phần xin cấp 3 pha tách sang Q-Đ18.'))
q1['q'] = 'Đo đếm điện khu cho thuê: công tơ EVN riêng từng căn hay 1 công tơ EVN 3 pha + 7 công tơ con trong TĐ-KT?'
set_q(OQD, 'Q-Đ2', 'da_chot',
      ans('D1457_3', 'công tơ con đặt trong TĐ-KT phòng kỹ thuật T3 (khóa). Cách đọc chỉ số: mặc định qua ô kính cửa tủ + ảnh hằng tháng; '
                     'đọc từ xa là tùy chọn – hỏi tiếp ở Q-Đ19.'))
set_q(OQD, 'Q-Đ11', 'da_chot',
      ans('D1457_5', '3 dàn nóng T1 cũ dời xuống giá treo trên tường lam sân sau (new_dh dx-dh-118…121); mạch nguồn T1 giữ. Câu hỏi RCBO '
                     '30 mA cho tủ TĐT-T1 tách sang Q-Đ20.'))
for q in OQD:
    if q['id'] == 'Q-Đ17':
        q['q'] = ('Bơm tăng áp TOÀN NHÀ trên mái (0,75 kW, cấp cả T1 nhà chủ – chủ nhà chốt 24/11) tính vào công tơ CHUNG; bơm cấp lên bồn '
                  '(T1) vẫn ở tủ nhà chủ (công tơ EVN) – chia tiền điện 2 bơm vào giá nước?')
add_q(OQD, 'Q-Đ18', 'EVN', f'Điện lực Ngũ Hành Sơn có cấp 3 pha cho nhà không – đăng ký ≈ 40–45 kVA (S_tt ≈ {vn(S_TT, 1)} kVA sau khi tính bơm tăng áp '
                           'toàn nhà)? (tách từ Q-Đ1)')
add_q(OQD, 'Q-Đ19', 'chủ nhà', 'Công tơ con trong TĐ-KT: đọc qua ô kính cửa tủ + ảnh hằng tháng (mặc định) hay lắp loại đọc từ xa RS485/ Wi-Fi '
                               '(+≈ 0,5–1 triệu/công tơ)? (tách từ Q-Đ2)')
add_q(OQD, 'Q-Đ20', 'chủ nhà', 'Tủ TĐT-T1 2023 chưa có RCD → có muốn thêm RCBO 30 mA cho ổ cắm/ WC nhà chủ không? (tách từ Q-Đ11)')


def fix_review(R):
    def f(s):
        if s.startswith('Vị trí bơm tăng áp, phao bồn, bình NL WC1 của new_dien'):
            return (f'{TAG} Bơm tăng áp toàn nhà dời (2,05; −6,30) → (2,50; −6,82) theo new_cap dx-cap-9: new_dien dx-dien-55/56 dời theo, '
                    'thêm cầu dao cách ly dx-dien-366, cáp dx-dien-367, dây phao chống cạn dx-dien-368; dây bộ phát phao dx-dien-59 rẽ từ ổ '
                    'cắm mái. Phao bồn (dx-cap-3) và bình NL WC1 (dx-cap-158) không đổi.')
        if s.startswith('3 dàn nóng T1 của nhà chủ (dx-dh-118…121)'):
            return (s.replace('Hỏi chủ nhà (DH-Q6).', '') + f' {TAG} Chủ nhà đồng ý dời xuống tường lam sân sau (DH-Q6 đã chốt) – giữ '
                    'điều kiện thổi thẳng qua lam ≥ 50 % thoáng.').replace('  ', ' ')
        if s.startswith('EVN: chưa xác minh cấp 3 pha 40 kVA và công tơ riêng từng căn (Q-Đ1)'):
            return ('EVN: chưa xác minh cấp 3 pha ≈ 40–45 kVA (Q-Đ18); công tơ con trong TĐ-KT đã chốt 24/11 (Q-Đ1); giá bán điện cho người '
                    'thuê không được vượt giá bán lẻ EVN (xác minh quy định hiện hành với Điện lực).')
        if s.startswith('EVN/ Bộ Công Thương – 1 hợp đồng 3 pha 40 kVA + 7 công tơ con'):
            return ('EVN/ Bộ Công Thương – 1 hợp đồng 3 pha ≈ 40–45 kVA + 7 công tơ con có kiểm định trong TĐ-KT (chủ nhà chốt 24/11) – cấp 3 pha '
                    'CHƯA xác minh với Điện lực Ngũ Hành Sơn.')
        return s
    for k in ('remaining_issues', 'standards_checked'):
        if isinstance(R.get(k), list):
            R[k] = [f(s) if isinstance(s, str) else s for s in R[k]]


fix_review(DIEN['review'])
fix_review(DH['review'])
DIEN['owner_decisions'] = decisions(
    ['D1457_3', 'D1457_4', 'D1457_5'],
    {'D1457_3': 'Giữ TĐ-KT với 7 công tơ con ở phòng kỹ thuật; xóa phương án cụm công tơ ở cổng (Q-Đ1, tiêu chuẩn, review).',
     'D1457_4': (f'TĐ-C/10 làm lại cho bơm toàn nhà 1,1 kW: {RCBO_SHORT}, cáp {CABLE_MAIN} (Iz {vn(IZ_ROOF, 1)} A ở 50 °C, '
                 f'{N_GRP} mạch chung ống mái), L ≈ '
                 f'{vn(L_C10, 1)} m, ΔU {vn(DU_C10, 2)} % (tổng {vn(DU_TOT, 2)} %), cầu dao cách ly dx-dien-366, dây phao chống cạn dx-dien-368; '
                 f'tải CHUNG {CH_DEM} kW, lệch pha {vn(UNBAL, 1)} %.'),
     'D1457_5': 'Q-Đ11 chốt phần dàn nóng T1 (mạch nguồn T1 giữ); RCBO tủ TĐT-T1 tách Q-Đ20.'},
    {'D1457_3': ['Q-Đ1', 'Q-Đ2'], 'D1457_4': ['Q-Đ17'], 'D1457_5': ['Q-Đ11']})

# =====================================================================================================
# A3. ROOF-FIT CHECK of the new plant (plan clearances, from scene + the PATCHED dien / dh / thoat items)
# =====================================================================================================
def rect_rect(a, b):
    dx = max(b[0] - a[3], a[0] - b[3], 0.0)
    dy = max(b[1] - a[4], a[1] - b[4], 0.0)
    return math.hypot(dx, dy)


def rect_pt(a, p):
    dx = max(a[0] - p[0], 0.0, p[0] - a[3])
    dy = max(a[1] - p[1], 0.0, p[1] - a[4])
    return math.hypot(dx, dy)


def rect_seg3(a, p, q, n=60):
    best = 9e9
    for i in range(n + 1):
        t = i / n
        x, y, z = (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]), p[2] + t * (q[2] - p[2]))
        dx = max(a[0] - x, 0.0, x - a[3])
        dy = max(a[1] - y, 0.0, y - a[4])
        dz = max(a[2] - z, 0.0, z - a[5])
        best = min(best, math.sqrt(dx * dx + dy * dy + dz * dz))
    return best


tank = SCENE['equipment'][0]['c'][0]
PLANT = {'hộp che bơm dx-cap-164': COVER, 'cụm đồng hồ dx-cap-14': CAGE}
fit = {}
for nm, bx in PLANT.items():
    d = {}
    d['bồn BON-1500L (thành)'] = round(max(rect_pt(bx, tank[:2]) - tank[4], 0.0), 3)
    posts = [m for m in SCENE['steel'] if m.get('role') == 'equipment stand' and abs(m['start'][0] - m['end'][0]) < 1e-6
             and abs(m['start'][1] - m['end'][1]) < 1e-6]
    d['cột giá bồn GB1–GB4 (mặt)'] = round(min(rect_rect(bx, (m['start'][0] - 0.05, m['start'][1] - 0.05, 0, m['start'][0] + 0.05,
                                                                 m['start'][1] + 0.05, 0)) for m in posts), 3)
    gd = [e for e in SCENE['equipment'] if e['ref'] == 'GD-CN'][0]['b']
    d['giá dàn nóng GD-CN'] = round(min(rect_rect(bx, b) for b in gd), 3)
    cn = [b for e in SCENE['equipment'] if e['ref'].startswith('CN-') and 'QUAT' not in e['ref'] for b in e['b']]
    d['dàn nóng CN-* (thân)'] = round(min(rect_rect(bx, b) for b in cn), 3)
    pv = [e for e in SCENE['equipment'] if e['ref'] == 'PIN-MT'][0]['h']
    d['vùng pin mặt trời PIN-MT'] = round(min(rect_rect(bx, (h[1], h[3], 0, h[2], h[4], 0)) for h in pv), 3)
    d['mép mái sau x −0,20 (máng sau)'] = round(bx[0] + 0.20, 3)
    d['mép mái trục A y −10,05'] = round(bx[1] + 10.05, 3)
    d['mép mái trục C y +0,05'] = round(0.05 - bx[4], 3)
    pens = {'P1': CB['dx-cap-29']['pts'][0], 'P2': CB['dx-cap-30']['pts'][0], 'P3': CB['dx-cap-31']['pts'][0]}
    for i in SRC['new_dh']['items']:
        if i['type'] == 'lo_xuyen_mai':
            pens[i['label'].split(' –')[0]] = i['pts'][0]
    for i in SRC['new_dien']['items']:
        if i['type'] == 'ong_cho' and i['kind'] == 'riser' and i['fl'] == 'MAI':
            pens[i['id'] + ' (ống luồn cáp xuyên mái)'] = i['pts'][0]
    d['lỗ xuyên mái gần nhất'] = min((round(rect_pt(bx, p), 3), k) for k, p in pens.items())
    fit[nm] = d
# CN-B / CN-E / CN-G blow towards −y from y −5,55: free depth in front of the fans over the cover's x range
fronts = [e for e in SCENE['equipment'] if e['ref'].endswith('-QUAT') and e['b'][0][1] < -5.4]
fr = min(fb[1] - COVER[4] for e in fronts for fb in e['b'] if fb[0] < COVER[3] and fb[3] > COVER[0])
fit['hộp che bơm dx-cap-164']['khoảng trống trước mặt thổi dàn nóng CN-B (y −5,55)'] = round(fr, 3)
# other systems' roof items near the plant (excluding the items that serve it)
OWN = {'dx-dien-55', 'dx-dien-56', 'dx-dien-59', 'dx-dien-366', 'dx-dien-367', 'dx-dien-368'}
near = []
for sysn in ('new_dien', 'new_dh', 'new_thoat'):
    for it in OUT[sysn]['items']:
        if it['id'] in OWN or it['fl'] != 'MAI' or it['kind'] not in ('pipe', 'riser', 'point'):
            continue
        pts = it['pts']
        if max(p[2] for p in pts) < 10.8:
            continue
        dd = min(rect_seg3(COVER, pts[i], pts[i + 1]) for i in range(len(pts) - 1)) if len(pts) > 1 else rect_seg3(COVER, pts[0], pts[0], 1)
        near.append((round(dd, 3), it['id'], it['label'][:60]))
near.sort()
fit['hộp che bơm dx-cap-164']['hạng mục hệ khác gần nhất (3D)'] = near[:3]
# walkway in front of the meters: nothing new may stand in it (C-A / C-D lie on the roof surface → boards over)
WALK = (0.25, -6.05, 10.9, 2.15, -5.45, 12.2)
walk_hits = []
for sysn, D_ in (('new_cap', CAP), ('new_dien', DIEN), ('new_dh', DH)):
    for it in D_['items']:
        if it['fl'] != 'MAI' or it['id'] in ('dx-cap-24', 'dx-cap-25', 'dx-cap-14'):
            continue
        pts = it['pts'] if it['kind'] != 'box' else [it['pts'][0], it['pts'][1]]
        if it['kind'] == 'box':
            b0, b1 = it['pts']
            hit = rect_rect(WALK, (min(b0[0], b1[0]), min(b0[1], b1[1]), 0, max(b0[0], b1[0]), max(b0[1], b1[1]), 0)) < 1e-6
        elif len(pts) > 1:
            hit = any(rect_seg3(WALK, pts[i], pts[i + 1]) < 1e-6 for i in range(len(pts) - 1))
        else:
            hit = rect_seg3(WALK, pts[0], pts[0], 1) < 1e-6
        if hit:
            walk_hits.append(it['id'])
FIT = {
    'phuong_phap': 'khoảng cách mặt bằng (m) từ hộp che bơm / cụm đồng hồ tới thiết bị, giá, lỗ mái, mép mái trong site/scene.json và '
                   'các hạng mục mái của new_dien / new_dh (3D); va chạm ống ↔ thép / bồn / ống khác do tools/dx_cap_check.py kiểm',
    'ket_qua': fit,
    'loi_di_doc_dong_ho (x 0,25–2,15; y −6,05…−5,45)': walk_hits or 'trống (chỉ có ống C-A, C-D nằm sát mặt mái – lát ván đi bộ)',
    'ket_luan': ('VỪA mái: hộp che bơm 0,70 × 0,67 m đặt ngoài giá bồn phía đông-nam (x 2,15–2,85; y −7,05…−6,38), không chạm bồn, '
                 'giá bồn, giá/dàn nóng GD-CN, lỗ mái P1–P3 / P-AC*; cách mặt thổi CN-B '
                 f'{vn(fr, 2)} m (≥ 0,5 m khuyến cáo thường gặp) – hộp NẰM TRONG luồng gió nóng của CN-B (mặt thổi x 2,58–3,00 chồng '
                 'x 2,58–2,85 của hộp) → mặt bắc hộp kín + tấm chắn, lam lấy/thoát gió ở mặt đông/nam, biến tần chịu ≥ 50 °C; cụm đồng '
                 'hồ giữ chỗ cũ (thu x 2,30 → 2,15, áp sát mặt tây hộp che); lối đứng đọc đồng hồ trống.'),
    'khung_bom_tren_mat_tam': {'day_bom_z': PUMP_BOX[2], 'khung_+_goi_m': FRAME_H, 'mat_tam_cao_nhat_duoi_bom_z': r3(roof_top(PUMP_BOX[3])),
                               'khe_khung_mat_tam_m': r3(PUMP_BOX[2] - FRAME_H - roof_top(PUMP_BOX[3])),
                               'ghi_chu': '[soát 24/11] bơm nâng 0,08 m (đáy +11,17 → +11,25) để khung + gối không đè lên tấm ALC'},
}
cov = fit['hộp che bơm dx-cap-164']
c['dx-cap-164']['note'] = ('Vỏ tôn/inox lót bông cách âm, cửa lật để bảo trì, lam thông gió ở mặt đông/nam (biến tần cần tản nhiệt); mặt bắc '
                           '(y −6,38) KÍN + tấm chắn vì hộp nằm ngay trước mặt thổi gió nóng của dàn CN-B; cách mặt thổi dàn nóng '
                           f'CN-B {vn(cov["khoảng trống trước mặt thổi dàn nóng CN-B (y −5,55)"], 2)} m, cách giá GD-CN '
                           f'{vn(cov["giá dàn nóng GD-CN"], 2)} m, cách thành bồn {vn(cov["bồn BON-1500L (thành)"], 2)} m, cách cột giá bồn '
                           f'{vn(cov["cột giá bồn GB1–GB4 (mặt)"], 2)} m; khung □50 tựa cột GB2 + 2 chân trên DAN-08 (y −7,20) qua mạch tấm '
                           '(chụp chống thấm như chân GD-CN); bơm + bình 24 L + khung ≈ 80 kg – KS kết cấu duyệt (Q-C11).')
calc['kiem_tra_mat_bang_mai'] = FIT


# =====================================================================================================
# C. CONCEPT (new_concept.json)
# =====================================================================================================
W = CON['water_supply']
W['source'] = ('Nước thủy cục → đồng hồ tổng DAWACO hiện hữu (vỉa hè x ≈ 20,8; y −9,66) → bể ngầm hiện hữu dưới bếp T1 → bơm hiện hữu (sân sau) '
               '→ bồn mái mới BON-1500L → BƠM TĂNG ÁP TOÀN NHÀ trên mái (chủ nhà chốt 24/11 14:57Z) → 1 ống góp có áp + 7 đồng hồ con → '
               'T1, A, B, VP, D, E, G; mất điện / bơm hỏng: bypass tự chảy (van 1 chiều).')
W['pressure_check']['pumped_design_flow_m'] = {'T1_shower (qua van giảm áp 1,0 bar)': T1_PUMP,
                                               'T2_shower A/B/VP': T2_PUMP, 'T3_shower D/E/G': T3_PUMP}
W['pressure_check']['gravity_bypass_m (bồn +11,70 / +12,20)'] = {'T1': [T1_G['bồn +11,70'], T1_G['bồn +12,20']],
                                                                  'T2': [min(T2_G117), max(T2_G12)], 'T3': 'sen không đạt – chỉ vòi thấp'}
W['pressure_check']['verdict'] = (f'Tự chảy: T3 không đủ (2,5–3,9 m tĩnh ở đầu sen), T2 sát 3 m → chủ nhà chốt 24/11 14:57Z: 1 bơm tăng áp trên mái cho '
                                  f'TOÀN NHÀ. Bơm chạy (đặt 2,0 bar): sen T3 {rng(T3_PUMP)} m, T2 {rng(T2_PUMP)} m, T1 {vn(T1_PUMP, 1)} m (van giảm áp '
                                  '1,0 bar giữ mạng T1 cũ ≤ 25 m). Mất điện: bypass tự chảy – T1 đủ, T2 sát 3 m, T3 chỉ vòi thấp.')
W['booster'] = {
    'id': 'BTA', 'pos': [PUMP[0], PUMP[1], PUMP[2]], 'serves': ['T1', 'A', 'B', 'VP', 'D', 'E', 'G'],
    'decision': 'chủ nhà 24/11/2026 14:57Z: "bơm tăng áp trên mái cho toàn nhà"',
    'spec': (f'bơm tăng áp biến tần áp không đổi (êm) 0,75 kW (P1 ≤ 1,1 kW), Q {vn(Q_TOT * 3.6, 1)} m³/h, H ≥ {H_SEL} m, đặt 2,0 bar, bình tích áp '
             '24 L, phao chống cạn trong bồn, đế khung chống rung + khớp nối mềm, hộp che cách âm; tựa cột giá bồn GB2 + chân trên DAN-08'),
    'bypass': 'Ø50 + van 1 chiều lá lật từ đầu ra bồn vào ống góp: mất điện / bơm hỏng vẫn có nước tự chảy (T1 đủ, T2 sát 3 m, T3 chỉ vòi thấp)',
    'prv': 'van giảm áp 1,0 bar trên nhánh T1 sau ĐH-T1 (mạng 2023)',
    'power': f'TĐ-C/10 (công tơ CHUNG): {RCBO_SHORT}, cáp {CABLE_MAIN} + cầu dao cách ly IP65 cạnh bơm',
    'detail': 'mep/new_cap.json (dx-cap-4…14, 162…166; calc.bom_tang_ap, calc.kiem_tra_ap_luc)',
}
W['meters']['header'] = {'pos': [1.35, Y_HDR], 'z': Z_HDR,
                         'pipe': 'ống ra bồn PPR Ø50 + van tổng + Y lọc → tê chia: hút bơm / bypass; 1 ống góp CÓ ÁP Ø50 (sau bơm) cho cả 7 đồng hồ'}
for m in W['meters']['items']:
    if m['flat'] in ('A', 'B', 'VP'):
        m['size'] = 'DN25 (new_cap – giữ cho lúc mất điện tự chảy)'
        m['riser'] = m['riser'].replace('Ø25', 'Ø32')
    elif m['flat'] in ('D', 'E', 'G'):
        m['size'] = 'DN20'
W['meters']['main_valves'] = list(W['meters']['main_valves']) + ['van giảm áp nhánh T1 sau ĐH-T1 (mái)']
W['risers']['pipe_material'] = ('PPR PN10 nước lạnh, PN20 nước nóng; ống đứng căn D, E, G Ø25, căn A, B, VP Ø32 (new_cap – giữ cho lúc mất '
                                'điện tự chảy), T1 Ø32, CB Ø32, ra bồn / hút / đẩy bơm / ống góp Ø50')
E = CON['electrical']
# [soát 24/11] tuyến cáp bơm của khái niệm (E-BTA) vẫn kết thúc ở bơm cũ (1,55; −6,45) → đi theo tuyến thật của new_dien:
# TĐ-C → máng hành lang → P-AC3e (dx-dien-44) → ống mái Ø40 dx-dien-52 → dx-dien-55 → cầu dao cách ly dx-dien-366 → bơm
for r in E['risers_routes']:
    if r['id'] == 'E-BTA':
        r['desc'] = ('TĐ-C → máng hành lang → P-AC3e → ống mái Ø40 (chung cáp điều hòa) → cầu dao cách ly cạnh bơm → bơm tăng áp TOÀN NHÀ '
                     f'({vn(PUMP[0])}; {vn(PUMP[1])}); ổ cắm mái rẽ tại đầu thanh giá GD-CN (2,35; −5,45) {TAG}')
        r['pts'] = (copy.deepcopy(r['pts'][:2]) + [[6.25, -4.12, 10.0]] + copy.deepcopy(DB['dx-dien-52']['pts'])
                    + copy.deepcopy(DB['dx-dien-55']['pts'][1:]) + [list(ISO), list(PUMP)])
E['metering'].pop('option_B', None)
E['metering']['owner_decision'] = ('24/11/2026 14:57Z "công tơ con ở phòng kỹ thuật" → phương án trên là phương án CHỐT; bỏ phương án cụm '
                                   'công tơ ở cổng.')
for b in E['boards']:
    if b['id'] == 'TĐ-C':
        b['content'] = [(f'bơm tăng áp TOÀN NHÀ 0,75 kW (P1 1,1 kW): {RCBO_SHORT} + cầu dao cách ly IP65 cạnh bơm'
                         if s.startswith('bơm tăng áp') else s) for s in b['content']]
E['loads'] = LOADS
E['totals'].update({'sum_demand_kW': SUM_DEM, 'P_tt_kW': P_TT, 'S_tt_kVA': S_TT, 'I_3ph_A': I3, 'I_if_1ph_A': I1, 'phase_demand_kW': PH,
                    'tenant_submain_demand_kW': SUB_DEM, 'tenant_submain_phase_kW': SPH, 'tenant_submain_Imax_A': SUB_IMAX,
                    'update_2411': f'bơm tăng áp toàn nhà 1,1 kW (P1) thay 0,37 kW; lệch pha {vn(UNBAL, 1)} %'})
E['supply']['why'] = (f'tổng phụ tải yêu cầu ≈ {SUM_DEM} kW × hệ số đồng thời 0.7 ≈ {P_TT} kW ({S_TT} kVA) → {I1} A nếu 1 pha (không cấp được), '
                      f'{I3} A/pha nếu 3 pha. Hiện hữu 1 pha MCB 50 A ≈ 11 kVA.')
CQ = CON['open_questions']
set_q(CQ, 'Q2', 'da_chot', ans('D1457_1', 'trần thả +2,80 ở WC1, bếp T1, dải hành lang, giặt–sấy, sân sau, dải phòng ăn GIỮ (đã báo chủ nhà là bắt '
                                          'buộc với phương án 1 trục WC1, chủ nhà không phản đối → coi như chấp nhận); không nâng sàn WC VP.'))
set_q(CQ, 'Q4', 'da_chot', ans('D1457_1', 'đập nền WC1 + dải bếp/hành lang T1 để thay ống ngầm; mở nắp hầm tự hoại đo thực tế khi đập.'))
q5 = set_q(CQ, 'Q5', 'da_chot', ans('D1457_3', '1 công tơ EVN 3 pha + 7 công tơ con trong TĐ-KT phòng kỹ thuật T3; phương án cụm công tơ ở '
                                               'cổng đã bỏ. Phần xin cấp 3 pha chuyển sang Q13.'))
q5['q'] = 'Cấp 3 pha; đo đếm khu cho thuê bằng công tơ EVN riêng từng căn hay công tơ con trong TĐ-KT?'
set_q(CQ, 'Q6', 'da_chot', ans('D1457_3', 'công tơ điện con trong TĐ-KT phòng kỹ thuật T3 (không gom ở cổng). Đồng hồ nước con: chủ nhà chưa '
                                          'trả lời riêng – giữ cụm CDH trên mái cạnh bồn + bơm tăng áp toàn nhà (Q7); thang leo mái cố định '
                                          'vẫn cần (new_cap Q-C1).'))
set_q(CQ, 'Q7', 'da_chot', ans('D1457_4', f'1 cụm bơm tăng áp trên mái cạnh bồn cấp cả 7 nhánh (T1, A, B, VP, D, E, G); loại biến tần áp không '
                                          f'đổi (êm) 0,75 kW, đặt 2,0 bar, đế chống rung + khớp mềm + hộp che cách âm; bypass tự chảy khi mất '
                                          f'điện; van giảm áp nhánh T1.'))
set_q(CQ, 'Q9', 'da_chot', ans('D1457_6', 'DP-SAU-1/2 bắt mặt ngoài tường hậu, xả ra mương sau. Phần điểm xả mưa sân trước chuyển sang Q14.'),
      con_lai='phần "phường": ống DP-SAU-1/2 nằm ngoài ranh x 0 (như diềm/máng mái) – xác nhận khi xin phép sửa chữa; chủ nhà chỉ chốt phần của mình')
add_q(CQ, 'Q13', 'EVN', f'Xin cấp 3 pha ≈ 40–45 kVA (S_tt ≈ {vn(S_TT, 1)} kVA) – Điện lực Ngũ Hành Sơn đồng ý? (tách từ Q5)')
add_q(CQ, 'Q14', 'chủ nhà + phường', 'Điểm xả mưa sân trước: đấu vào cống khu đô thị (xin đấu nối) hay giếng thấm? (tách từ Q9)')
CON['meta']['owner_decisions'] = list(CON['meta']['owner_decisions']) + [
    '24/11/2026 12:43Z – "tầng 3 xuống theo tầng 2": thoát T3 cũng về trục WC1 qua K2/K3',
    '24/11/2026 14:57Z – (1) "đập nền wc ok"; (2) "ok" 2/3 người – CHỜ XÁC NHẬN (giữ 2 người); (3) "công tơ con ở phòng kỹ thuật"; '
    '(4) "bơm tăng áp trên mái cho toàn nhà"; (5) "ok" dàn nóng T1 xuống tường lam sân sau; (6) "ok" DP-SAU-1/2 ngoài tường hậu']
CON['assumptions'].append('Số người: giữ 2 người/căn (tối đa 3) – câu trả lời "ok" 24/11 14:57Z của chủ nhà chưa rõ 2 hay 3, đang hỏi lại '
                          '(cho_chu_nha_xac_nhan); hầm tự hoại 2,7 m³ hiện hữu + hút bùn 12 tháng/lần; không thiết kế bể thêm.')
CON['owner_decisions'] = decisions(
    ['D1059', 'D1243', 'D1457_1', 'D1457_2', 'D1457_3', 'D1457_4', 'D1457_5', 'D1457_6'],
    {'D1059': 'drainage (K1 duy nhất xuống đất) – đã có', 'D1243': 'drainage (K2/K3 → trần T1 → K1) – Q1 đã chốt',
     'D1457_1': 'Q2, Q4 chốt', 'D1457_2': 'giữ occupancy 2 người/căn (assumptions)', 'D1457_3': 'electrical.metering: bỏ option_B; Q5, Q6 chốt',
     'D1457_4': 'water_supply.source / pressure_check / booster / meters cập nhật (chi tiết new_cap); electrical loads CHUNG + totals; Q7 chốt',
     'D1457_5': 'aircon: theo new_dh dx-dh-118…121', 'D1457_6': 'rain DP-SAU-1/2; Q9 chốt'},
    {'D1243': ['Q1'], 'D1457_1': ['Q2', 'Q4'], 'D1457_3': ['Q5', 'Q6'], 'D1457_4': ['Q7'], 'D1457_6': ['Q9']})

# =====================================================================================================
# D. DRAINAGE (new_thoat.json) + AIRCON (new_dh.json) – decisions only
# =====================================================================================================
TQ = THO['open_questions']
set_q(TQ, 'TN-Q2', 'da_chot', ans('D1457_1', 'trần thả +2,80 (WC1, dải bếp, hành lang, giặt–sấy, sân sau, dải phòng ăn) GIỮ – đã báo chủ nhà là '
                                             'bắt buộc với phương án 1 trục WC1, coi như chấp nhận.'))
set_q(TQ, 'TN-Q6', 'da_chot', ans('D1457_1', 'đập nền WC1 + dải bếp/hành lang T1 để thay 2 ống ngầm (Ø110, Ø90), đặt lại ống thoát sàn WC1; mở '
                                             'nắp hầm tự hoại đo thực tế.'))
set_q(TQ, 'TN-Q7', 'cho_chu_nha_xac_nhan', ans('D1457_2', 'chưa rõ 2 hay 3 người/căn – đã hỏi lại. Giữ thiết kế 2 người/căn + hầm 2,7 m³ hiện hữu '
                                                          '+ hút bùn 12 tháng/lần; KHÔNG thiết kế bể thêm cho tới khi chủ nhà xác nhận.'))
set_q(TQ, 'TN-Q8', 'da_chot', ans('D1457_6', 'DP-SAU-1/2 bắt mặt ngoài tường hậu, xả ra mương sau. Phần mưa sân trước chuyển sang TN-Q17.'),
      con_lai='phần "phường": ống ngoài ranh x 0 – xác nhận khi xin phép sửa chữa; cao độ đất ngoài tường hậu vẫn phải đo (TN-Q15)')
TB = {i['id']: i for i in THO['items']}
for iid in ('dx-thoat-167', 'dx-thoat-168'):
    add_note(TB[iid], 'Chủ nhà đồng ý vị trí mặt ngoài tường hậu, xả ra mương sau (TN-Q8); còn chờ phường (ngoài ranh x 0)'
                      + (' và vị trí y −0,22 (TN-Q9)' if iid == 'dx-thoat-167' else '') + ' → giữ "chưa chắc chắn".')
for q in TQ:
    if q['id'] == 'TN-Q9':
        q['ghi_chu'] = '24/11: chủ nhà đã đồng ý DP-SAU-1/2 ngoài tường hậu (TN-Q8); vị trí y −0,22 của DP-SAU-1 và DP-TRUOC-1 vẫn chờ.'
add_q(TQ, 'TN-Q17', 'Chủ nhà + phường', 'Mưa sân trước: 2 điểm đấu nối cống khu đô thị (dưới cửa ngõ y −6,75 và cổng chính y −3,85) hay làm giếng '
                                        'thấm? (tách từ TN-Q8)')
THO['owner_decisions'] = decisions(
    ['D1059', 'D1243', 'D1457_1', 'D1457_2', 'D1457_6'],
    {'D1059': 'K1 duy nhất xuống đất ở góc 1*/A – đã có', 'D1243': 'T3 qua K2/K3 → trần T1 → K1 (TN-Q1 đã chốt)',
     'D1457_1': 'TN-Q2, TN-Q6 chốt; không đổi hình học', 'D1457_2': 'TN-Q7 chờ xác nhận; giữ hầm 2,7 m³ + hút 12 tháng, không thêm bể',
     'D1457_6': 'TN-Q8 chốt (DP-SAU-1/2 dx-thoat-167/168 giữ như vẽ)'},
    {'D1243': ['TN-Q1'], 'D1457_1': ['TN-Q2', 'TN-Q6'], 'D1457_2': ['TN-Q7'], 'D1457_6': ['TN-Q8']})
HQ = DH['open_questions']
HB = {i['id']: i for i in DH['items']}
for iid in ('dx-dh-118', 'dx-dh-119', 'dx-dh-120', 'dx-dh-121'):
    HB[iid]['uncertain'] = False
    add_note(HB[iid], 'Chủ nhà đồng ý 24/11 14:57Z (DH-Q6) – hết "đề xuất kèm"; điều kiện: thổi thẳng qua tường lam ≥ 50 % thoáng.')
HB['dx-dh-35']['note'] = HB['dx-dh-35']['note'].replace(
    'không đè cụm đồng hồ CDH (1,00; −6,45) và bơm tăng áp (1,55; −6,45)',
    'không đè cụm đồng hồ CDH (x 0,25–2,15; y −6,62…−6,05) và hộp che bơm tăng áp toàn nhà (x 2,15–2,85; y −7,05…−6,38) '
    '– vị trí bơm chủ nhà chốt 24/11')
assert 'bơm tăng áp toàn nhà' in HB['dx-dh-35']['note']
DH['assumptions'] = [s + (f' {TAG} Chủ nhà đồng ý (DH-Q6) – dx-dh-118…121 không còn "uncertain".' if '3 cục nóng cũ ở tường lam sân sau' in s else '')
                     for s in DH['assumptions']]
set_q(HQ, 'DH-Q6', 'da_chot', ans('D1457_5', 'dời 3 dàn nóng T1 cũ xuống giá treo ở tường lam sân sau (dx-dh-118…121, thổi qua lam ra phía mương '
                                             'sau) như đề xuất; không thay bằng multi.'))
DH['owner_decisions'] = decisions(['D1457_5'], {'D1457_5': 'DH-Q6 chốt; dx-dh-118…121 giữ như vẽ'}, {'D1457_5': ['DH-Q6']})

# =====================================================================================================
# WRITE (atomic, guarded)
# =====================================================================================================
def dumps(o):
    return json.dumps(o, ensure_ascii=False, indent=1)


STAMP = 'dx_owner2411_patch'


def norm(o):
    o = copy.deepcopy(o)
    o.pop(STAMP, None)
    if isinstance(o.get('calc'), dict):
        o['calc'].pop('self_check', None)
    return dumps(o)


def sha(o):
    return hashlib.sha1(norm(o).encode('utf-8')).hexdigest()


# [soát 24/11] stamp: the guard can tell "still exactly what this script wrote" from "edited by someone else" even after the
# script itself is corrected (the old guard compared only with the CURRENT script's output → every fix needed --force).
for _n in NAMES:
    OUT[_n].pop(STAMP, None)
    OUT[_n][STAMP] = {'script': 'mep/tools/dx_owner2411_patch.py', 'nguon': 'mep/backup/%s%s' % (_n, SFX),
                      'sha1_noi_dung': sha(OUT[_n]),
                      'ghi_chu': 'sha1 của nội dung (trừ khóa này và calc.self_check) lúc script ghi – script chỉ ghi đè khi file còn '
                                 'nguyên như vậy hoặc còn bằng bản backup'}


def untouched(cur, n):
    if norm(cur) in (norm(SRC[n]), norm(OUT[n])):
        return True
    st = cur.get(STAMP)
    return isinstance(st, dict) and st.get('sha1_noi_dung') == sha(cur)


def main():
    dry = '--dry-run' in sys.argv
    force = '--force' in sys.argv
    bad = []
    for n in NAMES:
        p = os.path.join(MEP, n + '.json')
        cur = jload(p) if os.path.exists(p) else None
        if cur is not None and not force and not untouched(cur, n):
            bad.append(n)
    if bad:
        print('REFUSED – changed by someone else since the before-owner2411 backup (use --force):', bad)
        sys.exit(2)
    for n in NAMES:
        p = os.path.join(MEP, n + '.json')
        txt = dumps(OUT[n])
        if dry:
            print('dry-run', n, len(txt))
            continue
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(txt)
        os.replace(tmp, p)
        print('wrote', p, len(OUT[n].get('items', [])), 'items')
    print(json.dumps({'Q_m3h': round(Q_TOT * 3.6, 2), 'H_duty': round(H_DUTY, 2), 'H_sel': H_SEL, 'P_hyd_W': round(P_HYD),
                      'P2_calc_kW': round(P2_CALC, 2), 'need10_bar': round(need10 / 10, 2), 'NPSHa': round(NPSHA, 1),
                      'h_suc': round(H_SUC, 2), 'h_pump_common': round(H_PUMP_COMMON, 2), 'h_grav_common': round(H_GRAV_COMMON, 2),
                      'Ib_C10': round(IB, 2), 'In_C10': RCBO_IN, 'Iz_roof_2x4': round(IZ_ROOF, 1), 'Iz_roof_2x2.5': round(IZ_ROOF_25, 1),
                      'n_group': N_GRP, 'C10_ok': OK_C10, 'L_C10': round(L_C10, 1), 'dU_C10': round(DU_C10, 2), 'dU_tot': DU_TOT,
                      'pump_z': PUMP[2], 'frame_gap_m': round(PUMP_BOX[2] - FRAME_H - roof_top(PUMP_BOX[3]), 3), 'H_duty_sensor_z': Z_SENSOR,
                      'CHUNG_kW': CH_DEM, 'sum_dem': SUM_DEM, 'S_kVA': S_TT, 'phases': PH, 'unbal_%': UNBAL, 'unbal_alt_%': UNBAL_ALT,
                      'cover_fit': fit['hộp che bơm dx-cap-164'], 'walk': FIT['loi_di_doc_dong_ho (x 0,25–2,15; y −6,05…−5,45)']},
                     ensure_ascii=False, indent=1))
    for k, row in TABLE.items():
        print(k, row['sen_bom_chay_m'], row['sen_tu_chay_m'], row['tinh_thap_nhat_bom_dung_m'], row['tinh_thap_nhat_bien_tan_loi_m'],
              row['tinh_binh_NL_bom_dung_m'], row['tinh_binh_NL_bien_tan_loi_m'], row['ket_luan'][:4])


if __name__ == '__main__':
    main()
