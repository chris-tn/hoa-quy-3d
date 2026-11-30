#!/usr/bin/env python3
"""dx_wet_review_fix.py - wet reviewer (cấp + thoát) fixes, applied IN PLACE to
mep/new_cap.json and mep/new_thoat.json.  Idempotent: every change SETS target values
(original geometry kept once in item['pts_truoc_soat']), new items are appended only
if their ref/label is not there yet, and the 'review' object is rebuilt each run.
If dx_cap_build.py / dx_thoat_build.py are re-run, re-run this script afterwards.

Run:  .venv/bin/python tools/dx_wet_review_fix.py
"""
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MEP = os.path.dirname(HERE)
WEB = os.path.dirname(MEP)
PC, PT = os.path.join(MEP, 'new_cap.json'), os.path.join(MEP, 'new_thoat.json')
S = json.load(open(os.path.join(WEB, 'site', 'scene.json'), encoding='utf-8'))
C = json.load(open(PC, encoding='utf-8'))
T = json.load(open(PT, encoding='utf-8'))
DH = json.load(open(os.path.join(MEP, 'new_dh.json'), encoding='utf-8'))
TAG = '[soát ướt 24/11]'
BC = {i['id']: i for i in C['items']}
BT = {i['id']: i for i in T['items']}
FIX_C, FIX_T = [], []

for src, name in ((PC, 'new_cap.before-wet-review.json'), (PT, 'new_thoat.before-wet-review.json')):
    dst = os.path.join(MEP, 'backup', name)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)


def note(it, text):
    n = it.get('note') or ''
    s = f'{TAG} {text}'
    if s not in n:
        it['note'] = (n + ' ' + s).strip()


def setpts(it, pts, why=None):
    if 'pts_truoc_soat' not in it:
        it['pts_truoc_soat'] = it['pts']
    it['pts'] = [[round(v, 4) for v in p] for p in pts]
    if why:
        note(it, why)


def add_item(D, by, item, prefix):
    for it in D['items']:
        if it.get('ref') == item.get('ref') and it.get('label') == item.get('label'):
            it.update({k: v for k, v in item.items() if k != 'id'})
            return it
    n = max(int(i['id'].split('-')[-1]) for i in D['items']) + 1
    item = dict(item, id=f'{prefix}-{n}')
    keys = ['id', 'ref', 'kind', 'type', 'fl', 'flat', 'pts', 'd_mm', 'label', 'connects_to', 'circuit', 'note', 'uncertain']
    item = {k: item.get(k) for k in keys if k in item or k in ('circuit', 'uncertain')}
    D['items'].append(item)
    by[item['id']] = item
    return item


# =====================================================================================
# 1. K1 corner (WC B T2 / PN E T3): C-B riser sat INSIDE vent TH1 (0,44;−9,64) vs (0,42;−9,645)
# =====================================================================================
CB_XY = (0.38, -9.52)
setpts(BC['dx-cap-23'], [[0.48, -6.45, 11.45], [0.44, -6.62, 11.076], [0.44, -9.46, 11.076], [CB_XY[0], CB_XY[1], 11.076]],
       'C-B đổi điểm xuống (0,44; −9,64) → (0,38; −9,52): chỗ cũ nằm TRONG ống thông hơi TH1 Ø90 (0,42; −9,645) – cách tâm 0,02 m.')
setpts(BC['dx-cap-39'], [[*CB_XY, 7.1], [*CB_XY, 11.076]], 'Ống đứng C-B dời về (0,38; −9,52) – cách TH1 0,07, cách ống cấp T1 (x 0,32 trên mái) 0,03.')
BC['dx-cap-39']['note'] = BC['dx-cap-39']['note'].replace('Lõi khoan mới Ø40 sàn mái cũ tại (0,44; −9,64): cách dầm D5/1* 0,22, DM1/A 0,14.',
                                                          'Lõi khoan mới Ø40 sàn mái cũ tại (0,38; −9,52): cách dầm D5/1* 0,16, DM1/A 0,26, lõi TH1 0,06.')
setpts(BC['dx-cap-40'], [[*CB_XY, 6.55], [*CB_XY, 7.1]], 'Dời theo C-B (0,38; −9,52).')
setpts(BC['dx-cap-41'], [[*CB_XY, 7.15]], 'Lõi Ø40 dời về (0,38; −9,52).')
setpts(BC['dx-cap-69'], [[0.41, -9.50, 6.55]], 'Van tổng B dời theo ống đứng C-B.')
setpts(BC['dx-cap-70'], [[*CB_XY, 6.55], [0.44, -9.48, 6.55], [1.6, -9.48, 6.55], [1.6, -9.7, 6.55], [4.55, -9.7, 6.55]],
       'Đầu ống chính B đổi theo ống đứng C-B (0,38; −9,52).')
setpts(BC['dx-cap-71'], [[0.44, -9.48, 6.55], [0.44, -9.42, 6.55], [0.13, -9.42, 6.55], [0.13, -9.42, 5.36]],
       'Đầu nhánh bình NL B đặt đúng trên ống chính B (trước lệch 0,06 m).')
FIX_C.append('C-B (dx-cap-23/39/40/41/69/70/71): ống đứng C-B Ø32 trùng ống thông hơi TH1 Ø90 (tâm cách 0,02 m) suốt T2 trần → T3 → mái → dời về (0,38; −9,52), lõi Ø40 mới cách dầm ≥ 0,16 và cách lõi TH1 0,06.')

# CB riser on T3 / roof: x 0,20 cắt vào tường chắn mái cũ T3-P01 (x 0–0,20) → x 0,235
setpts(BC['dx-cap-37'], [[0.3, -9.725, 7.25], [0.235, -9.70, 7.25], [0.235, -9.70, 11.062]],
       'Ống đứng CB T3 dời x 0,20 → 0,235: x 0,20 ăn 16 mm vào tường chắn mái cũ T3-P01 (x 0–0,20) dưới +8,20.')
setpts(BC['dx-cap-32'], [[0.235, -9.70, 11.062], [0.235, -7.5, 11.062], [0.235, -7.5, 13.32], [0.62, -7.5, 13.32], [0.62, -7.5, 13.2]],
       'Tuyến CB trên mái theo x 0,235 (cách bồn 0,07; cách C-T1 x 0,32 0,05).')
FIX_C.append('CB (dx-cap-32/37): ống bơm lên bồn ở T3 đặt x 0,20 ăn vào tường chắn mái T3-P01 → x 0,235.')
c29 = BC['dx-cap-29']
c29['label'] = 'Lỗ xuyên mái P1 (chụp chống thấm) – CB Ø32, C-T1 Ø32 (dùng lại lỗ cũ) + C-B Ø32 lỗ riêng (+ TH1 Ø90, gas B)'
c29['note'] = ('Ống cấp: CB (0,235; −9,70), C-T1 (0,25; −9,84) qua lỗ sàn mái cũ của CB-D27 / C1-D34 (dò); C-B (0,38; −9,52) lõi Ø40 mới; '
               'TH1 (0,42; −9,645) lõi Ø110 riêng; giữa DAN-10 (y −9,40) và DM-A1/DAN-11 (y −10,0). ' + TAG +
               ' gas B của hệ ĐH (dx-dh-32/34/35) đang đặt tại (0,40; −9,645) = TRÙNG TH1 → hệ ĐH phải dời (xem review).')

# T3 K1 box must not cut into the owner-approved wall-hung desk of PN E (x ≥ 0,45) more than needed
b131 = BT['dx-thoat-131']
setpts(b131, [[0.125, -9.875, 7.2], [0.48, -9.49, 10.85]],
       'Hộp K1 T3 đổi x 0,125–0,55 × y −9,875…−9,60 → x 0,125–0,48 × y −9,875…−9,49: bàn treo PN E (x 0,45–0,99, chủ nhà chốt PN-9) – hộp cũ ăn 0,10 vào bàn, nay 0,03 (cắt ngắn bàn 3 cm); nới về phía y+ trên bục gỗ "hộp ống" (y −9,65…−9,40) để chứa C-B (0,38; −9,52).')
b131['label'] = 'Hộp gen K1 T3 0,36×0,39 (góc PN E)'
b131['note'] = b131['note'].replace('Hộp dùng chung với hệ cấp nước / gas (khái niệm).',
                                    'Chứa: TH1 Ø90 (0,42; −9,645), CB Ø32 (0,235; −9,70), C-T1 Ø32 (0,25; −9,84), C-B Ø32 (0,38; −9,52); gas B (hệ ĐH) chưa có chỗ – xem review.')
FIX_T.append('HG-K1-T3 (dx-thoat-131): hộp K1 T3 ăn 0,10 m vào bàn treo PN E (x ≥ 0,45, layout chủ nhà chốt) → x ≤ 0,48 (TH1 Ø90 mép x 0,465), nới y tới −9,49 trên bục gỗ hộp ống để đặt ống C-B.')
note(BT['dx-thoat-45'], 'Ống cấp C-B (hệ cấp) trước đặt (0,44; −9,64) nằm trong TH1 → đã dời (0,38; −9,52). Gas B hệ ĐH (0,40; −9,645) vẫn trùng TH1 – hệ ĐH phải dời. Ở T3 TH1 mép x 0,465 > mép bàn treo PN E x 0,45: hộp K1 T3 tới x 0,48 (cắt ngắn bàn 3 cm).')

# =====================================================================================
# 2. S-AD box (WC D T3 / WC A ceiling): C-A riser + its core overlapped vent TH2 + its core; TH2 core 0,04 from beam
# =====================================================================================
CA = (0.34, -4.83)
TH2 = (0.34, -4.735)
c24 = BC['dx-cap-24']
setpts(c24, [[0.76, -6.45, 11.45], [0.76, -6.36, 11.45], [0.76, -6.36, 11.095], [0.76, -6.1, 11.095], [CA[0], -6.1, 11.069], [CA[0], CA[1], 11.069]],
       'Điểm xuống C-A (0,318; −4,80) → (0,34; −4,83).')
setpts(BC['dx-cap-42'], [[*CA, 7.1], [*CA, 11.069]], 'Ống đứng C-A dời (0,34; −4,83): chỗ cũ cách TH2 Ø60 (0,28; −4,83) 0,002 m và 2 lõi khoan chồng nhau; chỗ mới cách TH2 0,05, lõi cách dầm D5/1* 0,12, DM1/B 0,15.')
setpts(BC['dx-cap-43'], [[*CA, 6.55], [*CA, 7.1]], 'Dời theo C-A (0,34; −4,83).')
setpts(BC['dx-cap-44'], [[*CA, 7.15]], 'Lõi Ø40 dời (0,34; −4,83): cách mép lõi TH2 0,04.')
BC['dx-cap-44']['uncertain'] = False
setpts(BC['dx-cap-53'], [[*CA, 6.75]], 'Dời theo C-A.')
setpts(BC['dx-cap-54'], [[*CA, 6.55], [CA[0], -4.86, 6.55], [6.655, -4.86, 6.55]], 'Đầu ống chính A theo C-A mới.')
setpts(BC['dx-cap-55'], [[*CA, 6.55], [CA[0], -4.80, 6.55], [0.13, -4.80, 6.55], [0.13, -4.80, 3.8]], 'Đầu nhánh bồn cầu A theo C-A mới.')
c30 = BC['dx-cap-30']
setpts(c30, [[0.36, -4.78, 10.97]], 'Tâm nhóm P2 dời theo C-A / TH2 mới.')
c30['label'] = 'Lỗ xuyên mái P2 – C-A Ø32, C-D Ø25 + thông hơi TH2 Ø60'
c30['note'] = 'Ống: C-A (0,34; −4,83), TH2 (0,34; −4,735), C-D (0,42; −4,72) chỉ xuống trần WC D; cách DAN-06/DM-B1 (y −5,0) ≥ 0,10. Gas A đã được hệ ĐH chuyển sang P-AC4. ' + TAG
FIX_C.append('C-A (dx-cap-24/42/43/44/53/54/55, P2 dx-cap-30): ống đứng C-A Ø32 (0,318; −4,80) gần như chạm TH2 Ø60 (khe 2 mm) và lõi Ø40 chồng lên lõi Ø75 của TH2 → C-A (0,34; −4,83), TH2 (0,34; −4,735): 2 lõi cách nhau 0,04, cả hai cách dầm ≥ 0,10.')

t47 = BT['dx-thoat-47']
setpts(t47, [[0.37, -4.12, 6.95], [0.28, -4.22, 6.99], [0.28, -4.70, 6.995], [TH2[0], TH2[1], 7.0], [TH2[0], TH2[1], 11.675]],
       'TH2 lên tại (0,34; −4,735) thay (0,28; −4,83): lõi cũ chỉ cách dầm D5/1* 0,04 (< 0,10) và chồng lõi ống cấp C-A; lõi mới cách D5/1* 0,10, DM1/B 0,23; đi thẳng lên mái (bỏ đoạn lệch +10,55…+10,70), đầu ống +11,675 (mặt mái ≈ +10,97 → 0,70).')
t47['uncertain'] = False
t47['note'] = t47['note'].replace('Lõi chỉ cách mặt dầm D5/1* 0,04 m (< 0,10 quy tắc khái niệm): KS kết cấu duyệt, nếu không → van thông hơi AAV DN50 ở đầu S2 (trần WC A).', '')
setpts(BT['dx-thoat-114'], [[TH2[0], TH2[1], 7.15]], 'Lõi Ø75 dời (0,34; −4,735): mép lõi cách dầm D5/1* 0,10, cách lõi C-A 0,04.')
BT['dx-thoat-114']['label'] = 'Lõi khoan sàn Ø75 – thông hơi TH2 (hộp S-AD)'
BT['dx-thoat-114']['uncertain'] = False
setpts(BT['dx-thoat-52'], [[TH2[0], TH2[1], 11.675]], 'Đầu thông hơi TH2 theo vị trí mới, +11,675 (≥ 0,70 trên mặt mái).')
b133 = BT['dx-thoat-133']
setpts(b133, [[0.125, -4.95, 7.2], [0.38, -4.70, 10.85]], 'Hộp S-AD x 0,33 → 0,38 để chứa TH2 + C-A (mép ống x 0,37).')
b133['label'] = 'Hộp S-AD 0,25×0,25 (WC D)'
b133['note'] = ('Chứa TH2 Ø60 (0,34; −4,735) + C-A Ø32 (0,34; −4,83); gas A đã chuyển sang khu chung (hệ ĐH); C-D chỉ ở trên trần WC D. '
                'Mép hộp x 0,38 = mép bồn cầu D (x 0,38): dời bồn cầu D 0,02–0,03 hoặc dùng hộp ốp mỏng. ' + TAG +
                ' bình nóng lạnh D (x 0,33–0,79) phải dời +0,07 (x 0,40–0,86) – chạm TH2/C-A.')
FIX_T.append('TH2 + S-AD (dx-thoat-47/52/114/133): lõi thông hơi K2 cách dầm 0,04 m (tự kiểm [E] đã báo XEM) và chồng lõi ống cấp C-A → TH2 lên tại (0,34; −4,735), lõi Ø75 cách dầm 0,10; hộp S-AD rộng tới x 0,38.')

# D heater must move +0,07 (TH2 / C-A in S-AD)
d111 = BC['dx-cap-111']
setpts(d111, [[0.63, -4.805, 9.0]], 'Bình NL D dời +0,07 (x 0,40–0,86) – mô hình x 0,33–0,79 chạm TH2 Ø60 / C-A Ø32 trong hộp S-AD.')
d111['label'] = 'Bình nóng lạnh D 20–30 L (dời +0,07 → x 0,40–0,86)'
d111['uncertain'] = True
setpts(BC['dx-cap-102'], [[0.53, -4.86, 10.0], [0.53, -4.97, 10.0], [0.53, -4.97, 8.96]], 'Theo bình NL D dời +0,07.')
c108 = BC['dx-cap-108']
p = c108.get('pts_truoc_soat', c108['pts'])
setpts(c108, [[0.73, -4.97, 8.96], [0.73, -4.97, 10.06], [0.73, -4.91, 10.06]] + [q for q in p[3:]], 'Theo bình NL D dời +0,07.')
setpts(BC['dx-cap-109'], [[0.73, -4.91, 10.06], [0.66, -4.85, 10.06], [0.66, -3.53, 10.06], [0.66, -3.53, 8.3]], 'Đầu nhánh nóng sen D theo ống nóng chính mới.')
FIX_C.append('Bình nóng lạnh D (dx-cap-102/108/109/111): bình (x 0,33–0,79) chạm TH2/C-A trong hộp S-AD → dời +0,07 m (điểm đấu điện bình D của hệ điện dời theo).')

# XI-D off the toilet centre line
t24 = BT['dx-thoat-24']
setpts(t24, [[0.56, -4.645, 7.2], [0.56, -4.645, 6.96], [0.45, -4.30, 6.955], [0.37, -4.12, 6.95]],
       'Lỗ xả bồn cầu D dời (0,43; −4,55) → (0,56; −4,645) = trục bồn cầu D (x 0,38–0,74 → tâm 0,56), tâm xả 305 mm từ mặt tường T3-W10; chỗ cũ lệch tâm 0,13 m (phải dùng cút lệch tâm).')
t24['note'] = t24['note'].replace('Khoan rút lõi sàn mái cũ (0,43; −4,55)', 'Khoan rút lõi sàn mái cũ (0,56; −4,645)')
setpts(BT['dx-thoat-109'], [[0.56, -4.645, 7.15]], 'Lõi Ø110 theo tâm bồn cầu D.')
FIX_T.append('XI-D + LK3-01 (dx-thoat-24/109): ống xả bồn cầu D lệch trục bồn cầu 0,13 m → (0,56; −4,645), dốc ngang 1,4 % (≥ 1,2 %).')

# =====================================================================================
# 3. TH3 horizontal at +10,00 crossed the G cold/hot branches (+10,00/+10,06) in the WC G ceiling
# =====================================================================================
t49 = BT['dx-thoat-49']
setpts(t49, [[7.1, -9.68, 6.775], [7.1, -9.735, 6.775], [7.5, -9.735, 6.779], [7.5, -9.64, 6.78], [7.5, -9.64, 10.12], [6.25, -9.65, 10.132], [6.25, -9.65, 12.018]],
       'Đoạn ngang trên trần WC G/E nâng +10,00 → +10,12: cũ cắt 3 ống cấp G (nhánh bồn cầu +10,00, bình NL +10,00, ống nóng +10,06); dốc ngược về S3 1 %.')
t49['note'] = t49['note'].replace('trên trần WC G (+10,0) sang WC E', 'trên trần WC G (+10,12, trên lớp ống cấp +10,00/+10,06) sang WC E')
FIX_T.append('TH3 (dx-thoat-49): đoạn ngang ở +10,00 cắt nhánh cấp G (dx-cap-138/139/143) → +10,12 (trên lớp ống cấp, dưới đáy thép mái ≥ +10,6).')

# =====================================================================================
# 4. Duplicate tank overflow: thoat TRAN-BON Ø34 vs cap dx-cap-33 Ø42 (+ it cut CB and C-T1 on the roof)
# =====================================================================================
t189 = BT['dx-thoat-189']
if t189['kind'] != 'point':
    t189['pts_truoc_soat'] = t189['pts']
t189.update({'kind': 'point', 'type': 'diem_nhan_tran_bon', 'pts': [[-0.3, -8.45, 10.54]], 'd_mm': 42,
             'label': 'Điểm nhận ống tràn + xả cặn bồn (ống dx-cap-33 Ø42 của hệ cấp) – máng sau',
             'connects_to': ['dx-cap-33', 'dx-thoat-158', 'BON-1500L'], 'uncertain': False})
note(t189, 'Bỏ tuyến TRAN-BON Ø34 cũ: trùng ống tràn dx-cap-33 Ø42 của hệ cấp (1 bồn 2 ống tràn, Ø34 lại nhỏ hơn quy tắc ống tràn ≥ ống vào Ø32 + 1 cỡ) và cắt ống CB dx-cap-32 (0,20; −7,50) + ống C-T1 dx-cap-22 trên mái. Hệ thoát chỉ nhận vào máng sau tại y −8,45 (khe khí ≥ 0,10).')
c33 = BC['dx-cap-33']
setpts(c33, [[0.7, -8.06, 13.0], [0.7, -8.45, 13.0], [0.7, -8.45, 11.2], [-0.3, -8.45, 11.2], [-0.3, -8.45, 10.85]],
       'Thêm đoạn thả xuống tới +10,85 (miệng cách đáy máng ≈ 0,3, trên mép máng – khe khí ≥ 0,10) thay vì xả rơi tự do 0,65 m (bắn ra ngoài khi gió).')
FIX_T.append('TRAN-BON (dx-thoat-189): ống tràn bồn vẽ 2 lần (thoát Ø34 + cấp Ø42), bản thoát còn cắt ống CB và C-T1 trên mái → đổi thành điểm nhận ở máng sau; giữ ống Ø42 của hệ cấp.')
FIX_C.append('Ống tràn bồn dx-cap-33: thả xuống +10,85 sát miệng máng (trước xả rơi 0,65 m); hệ thoát bỏ ống tràn trùng (dx-thoat-189).')

# =====================================================================================
# 5. Condensate drawn twice (thoat NN-* from concept positions vs dh with relocated units)
# =====================================================================================
DHB = {i['id']: i for i in DH['items']}


def dh_start(i):
    return DHB[i]['pts'][0] if i in DHB else None


NN = {
    'dx-thoat-190': ('recv', 'A', [2.07, -3.95, 4.05], ['dx-thoat-80', 'A-ML-khach', 'A-ML-ngu', 'dx-dh-64', 'dx-dh-65', 'dx-dh-66', 'dx-dh-67'], 'xi phông lavabo A', 'dx-dh-66 kết thúc (2,28; −4,02) – lệch 0,22 m'),
    'dx-thoat-192': ('recv', 'B', [0.45, -8.40, 4.05], ['dx-thoat-81', 'B-ML-khach', 'B-ML-ngu', 'dx-dh-68', 'dx-dh-69', 'dx-dh-70', 'dx-dh-71'], 'xi phông lavabo B', 'dx-dh-70 kết thúc (0,55; −8,20) – lệch 0,22 m'),
    'dx-thoat-194': ('recv', 'VP', [7.05, -7.75, 4.05], ['dx-thoat-82', 'VP-ML-1', 'VP-ML-2', 'dx-dh-72', 'dx-dh-73', 'dx-dh-74', 'dx-dh-75'], 'xi phông lavabo VP', 'khớp (0,08 m)'),
    'dx-thoat-196': ('recv', 'D', [1.88, -4.75, 7.65], ['dx-thoat-83', 'D-ML-khach', 'D-ML-ngu', 'dx-dh-76', 'dx-dh-77', 'dx-dh-78', 'dx-dh-79'], 'xi phông lavabo D', 'dx-dh-78 kết thúc (2,18; −4,62) – lệch 0,33 m'),
    'dx-thoat-198': ('recv', 'E', [6.43, -7.75, 7.65], ['dx-thoat-84', 'E-ML-khach', 'E-ML-ngu', 'dx-dh-80', 'dx-dh-81', 'dx-dh-82', 'dx-dh-83'], 'xi phông lavabo E', 'khớp (0,06 m); khái niệm thoát cũ đưa về chậu bếp E'),
    'dx-thoat-200': ('recv', 'G', [10.6, -9.53, 7.65], ['dx-thoat-90', 'G-ML-khach', 'G-ML-ngu', 'dx-dh-84', 'dx-dh-85', 'dx-dh-86', 'dx-dh-87'], 'xi phông/bẫy mỡ chậu bếp G', 'dx-dh-86 kết thúc (10,60; −9,65) – lệch 0,12 m'),
    'dx-thoat-202': ('recv', 'server', [16.325, -4.05, 9.40], ['dx-thoat-170', 'SV-ML', 'dx-dh-88', 'dx-dh-89'], 'phễu hở trên ống mưa DP-TRUOC-2', 'khớp'),
    'dx-thoat-191': ('src', 'A-ML-ngu', 'dx-dh-65', ['A-ML-ngu', 'dx-dh-65', 'dx-thoat-190']),
    'dx-thoat-193': ('src', 'B-ML-khach', 'dx-dh-68', ['B-ML-khach', 'dx-dh-68', 'dx-thoat-192']),
    'dx-thoat-195': ('src', 'VP-ML-1', 'dx-dh-73', ['VP-ML-1', 'dx-dh-73', 'dx-thoat-194']),
    'dx-thoat-197': ('src', 'D-ML-ngu', 'dx-dh-76', ['D-ML-ngu', 'dx-dh-76', 'dx-thoat-196']),
    'dx-thoat-199': ('src', 'E-ML-ngu', 'dx-dh-80', ['E-ML-ngu', 'dx-dh-80', 'dx-thoat-198']),
    'dx-thoat-201': ('src', 'G-ML-ngu', 'dx-dh-84', ['G-ML-ngu', 'dx-dh-84', 'dx-thoat-200']),
}
for iid, spec in NN.items():
    it = BT[iid]
    if it['kind'] != 'point':
        it['pts_truoc_soat'] = it['pts']
    if spec[0] == 'recv':
        _, flat, xyz, conn, where, dev = spec
        ends_dh = [DHB[c]['pts'][-1] for c in conn if c in DHB and DHB[c]['kind'] == 'pipe' and DHB[c]['type'] == 'ong_nuoc_ngung']
        dmin = min((sum((a - b) ** 2 for a, b in zip(e, xyz)) ** 0.5 for e in ends_dh), default=None)
        dev = 'khớp' if dmin is not None and dmin <= 0.08 else (f'lệch {dmin:.2f} m – hệ ĐH nối lại đúng điểm này' if dmin is not None else 'chưa thấy ống ĐH')
        it['note'] = re.sub(r'\s*\[soát ướt 24/11\][^\[]*', '', it.get('note') or '').strip()
        it.update({'kind': 'point', 'type': 'diem_nhan_nuoc_ngung', 'pts': [xyz], 'd_mm': 27, 'connects_to': conn, 'uncertain': False,
                   'label': f'Điểm nhận nước ngưng {flat} vào {where} (ống do hệ ĐH vẽ)'})
        note(it, f'Ống nước ngưng thoát cũ vẽ từ vị trí dàn lạnh của khái niệm; hệ ĐH đã dời dàn lạnh và vẽ lại ống (new_dh.json {", ".join(c for c in conn if c.startswith("dx-dh"))}) → bỏ ống trùng ở hệ thoát, chỉ giữ điểm nhận. Đầu ống ĐH: {dev}.')
    else:
        _, unit, dhid, conn = spec
        st = dh_start(dhid) or it['pts'][0]
        it.update({'kind': 'point', 'type': 'dau_ra_nuoc_ngung', 'pts': [st], 'd_mm': 21, 'connects_to': conn, 'uncertain': False,
                   'label': f'Đầu ra nước ngưng dàn {unit} (ống {dhid} – hệ ĐH)'})
        note(it, f'Đoạn ống cũ bỏ (trùng hệ ĐH, vị trí dàn lạnh đã đổi); điểm lấy theo đầu ống {dhid}.')
for xp, dhid in (('dx-thoat-80', 'dx-dh-66'), ('dx-thoat-81', 'dx-dh-70'), ('dx-thoat-82', 'dx-dh-74'), ('dx-thoat-83', 'dx-dh-78'),
                 ('dx-thoat-84', 'dx-dh-82'), ('dx-thoat-90', 'dx-dh-86')):
    it = BT[xp]
    if dhid not in it['connects_to']:
        it['connects_to'].append(dhid)
    note(it, f'Cổ phụ Ø21/Ø27 nhận ống nước ngưng {dhid} (hệ ĐH), có nút nước chặn mùi.')
T['calc']['thong_hoi']['TH2'] = 'Ø60, lên tại (0,34; −4,735), đầu ống +11,675 (mặt mái ≈ +10,97) [soát 24/11]'
T['calc']['thong_hoi']['TH3'] = 'Ø60, đoạn ngang trên trần WC G/E +10,12, đầu ống +12,02 (mặt mái tại P3 +11,32) [soát 24/11]'
T['calc']['nuoc_ngung'] = ('[soát 24/11] Ống nước ngưng do hệ ĐH vẽ (new_dh.json dx-dh-64…89, dàn lạnh đã dời); hệ thoát chỉ giữ điểm nhận '
                           '(dx-thoat-190/192/194/196/198/200/202 = cổ phụ xi phông lavabo A, B, VP, D, E, chậu bếp G, phễu hở DP-TRUOC-2) và điểm đầu dàn. '
                           '9 000–18 000 BTU ≈ 1–2,2 L/h/dàn → Ø21 nhánh, Ø27 trục căn, dốc ≥ 1 %; luôn qua xi phông có nước (không nối thẳng ống thoát không bẫy).')
ph = T.get('phoi_hop_he_khac') or []
ph = [x for x in ph if not x.startswith('Nước ngưng (ong_nuoc_ngung) thuộc đề xuất này') and not x.startswith('[soát 24/11]')]
ph.append('[soát 24/11] Nước ngưng: hệ ĐH là bản vẽ chính (dàn lạnh đã dời so với khái niệm); new_thoat bỏ 13 ống NN-* trùng, chỉ giữ điểm nhận / điểm đầu dàn. Hệ ĐH nối đầu ống A, B, D, G đúng tâm xi phông (đang lệch 0,12–0,33 m).')
T['phoi_hop_he_khac'] = ph
FIX_T.append('Nước ngưng (dx-thoat-190…202): 13 ống NN-* vẽ từ vị trí dàn lạnh của khái niệm, trùng 19 ống nước ngưng hệ ĐH và xuyên qua 5 dàn lạnh đã dời (B-khách, VP-1/2, D-khách, G-khách, server) → đổi thành điểm nhận tại xi phông / phễu + điểm đầu dàn, tham chiếu id hệ ĐH.')

# =====================================================================================
# 6. Small slope violations (TCVN 4474: Ø60 ≥ 2,5 %, Ø110 ≥ 1,2 %)
# =====================================================================================
setpts(BT['dx-thoat-11'], [[6.4, -4.15, 3.6], [6.4, -4.15, 3.181], [6.55, -4.3, 3.175], [6.55, -9.42, 3.047]], 'Đoạn chuyển hướng đầu nâng 1 mm → dốc 2,8 % (trước 2,36 %).')
setpts(BT['dx-thoat-13'], [[1.25, -4.45, 3.6], [1.25, -4.45, 3.237], [1.1, -4.55, 3.2325], [0.65, -4.55, 3.22], [0.548, -4.55, 3.15]], 'Nâng 1,5 mm → các đoạn ≥ 2,5 % (trước 2,44 %).')
setpts(BT['dx-thoat-22'], [[7.05, -7.75, 4.05], [7.05, -7.75, 3.2875], [7.36, -8.05, 3.276], [7.36, -9.4, 3.2415], [7.27, -9.63, 3.235]], 'Nâng 1–2 mm → các đoạn ≥ 2,5 % (trước 2,43 %).')
setpts(BT['dx-thoat-37'], [[6.4, -8.4, 7.255], [6.4, -8.4, 6.666], [6.47, -8.5, 6.662], [6.47, -9.2, 6.644], [6.47, -9.3, 6.614]], 'Nâng 1 mm → 3,3 % (trước 2,46 %).')
setpts(BT['dx-thoat-181'], [[16.45, -9.62, -0.853], [19.4, -9.62, -0.889], [19.6, -7.0, -0.921], [20.4, -6.75, -0.932]], 'Hạ đầu hạ lưu 1 mm → ≥ 1,2 % (trước 1,19 %).')
FIX_T.append('Độ dốc (dx-thoat-11/13/22/37/181): 4 đoạn chuyển hướng Ø60 dốc 2,36–2,46 % (< 2,5 % TCVN 4474) và FM-1 Ø110 1,19 % (< 1,2 %) → chỉnh cao độ 1–2 mm.')

# =====================================================================================
# 7. Lavabo A waste crossed under the fixed shower glass T2-G04 at floor level
# =====================================================================================
setpts(BT['dx-thoat-14'], [[2.07, -3.95, 4.05], [2.07, -3.95, 3.70], [2.07, -3.84, 3.69], [1.55, -3.84, 3.665], [1.55, -3.90, 3.64], [1.55, -4.06, 3.615]],
       'Đi trong rãnh tường T2-W07a (y −3,84, sau mép vách kính) tới x 1,55 rồi xuống lõi (1,55; −4,06): không còn chui dưới chân vách kính T2-G04; đoạn trong lớp cán sàn khu tắm chỉ 0,16 m (trước 0,56 m chéo qua chân kính).')
BT['dx-thoat-14']['label'] = 'Ống lavabo A Ø42 trong rãnh tường T2-W07a + 0,16 m trong lớp cán sàn tắm'
setpts(BT['dx-thoat-15'], [[1.55, -4.06, 3.615], [1.55, -4.06, 3.30], [1.1, -4.55, 3.241]], 'Theo lõi mới (1,55; −4,06).')
setpts(BT['dx-thoat-93'], [[1.55, -4.06, 3.55]], 'Lõi dời (1,55; −4,15) → (1,55; −4,06): vẫn trên giặt–sấy T1 (mép lõi cách tường T1 y −4,0 0,02), cách dầm D3/1 0,11.')
FIX_T.append('Lavabo A (dx-thoat-14/15/93): ống Ø42 chạy chéo 0,56 m trên sàn, chui dưới chân vách kính tắm cố định T2-G04 (va chạm) → đi trong rãnh tường T2-W07a tới x 1,55, lõi dời (1,55; −4,06).')

# =====================================================================================
# 8. (withdrawn) RUA-HL-T3 vs dx-dien-157: the dry side lowered the conduit to +6,70 – the drain keeps its
#    original level (lowering it would now hit dx-dien-32 at +6,78).  Restore if an earlier run changed it.
# =====================================================================================


def restore(it):
    if 'pts_truoc_soat' in it:
        it['pts'] = it.pop('pts_truoc_soat')
    it['note'] = re.sub(r'\s*\[soát ướt 24/11\][^\[]*', '', it.get('note') or '').strip()


restore(BT['dx-thoat-186'])

# =====================================================================================
# 9. Cap pipes vs drainage / ducts in ceilings
# =====================================================================================
setpts(BC['dx-cap-93'], [[7.88, -9.865, 5.36], [7.88, -9.865, 6.6], [7.88, -9.2, 6.6], [6.95, -9.2, 6.6], [6.95, -7.88, 6.6]],
       'Đổi tuyến: đi theo x 7,88 lên y −9,20 rồi sang x 6,95 – tuyến cũ (y −9,40) cắt ống rửa T3E-RUA Ø90 2 lần (tại x 7,33 và x 6,95, cùng cao độ +6,60).')
FIX_C.append('Ống nóng WC VP dx-cap-93: cắt ống thoát T3E-RUA Ø90 (dx-thoat-32) 2 chỗ trong trần WC VP → đổi tuyến về y −9,20 (không còn giao).')
restore(BC['dx-cap-137'])
restore(BC['dx-cap-147'])

# =====================================================================================
# 10. Ceilings needed by wet pipes (WC B; strip over the B kitchen counter)
# =====================================================================================
add_item(T, BT, {'ref': 'TT-T2-WCB', 'kind': 'box', 'type': 'tran_tha', 'fl': 'T2', 'flat': 'Căn B',
                 'pts': [[0.15, -9.85, 6.48], [1.8, -8.0, 6.5]], 'd_mm': None, 'label': 'Trần thả +6,50 WC B',
                 'connects_to': [], 'circuit': None, 'uncertain': False,
                 'note': f'{TAG} Ống cấp B (lạnh +6,55 / nóng +6,60), C-B, TH1 đi trong trần WC B → trần thả phải ≤ +6,50 (hệ điện đang giả định +6,60, hệ ĐH +6,17: thống nhất +6,50 hoặc thấp hơn).'}, 'dx-thoat')
add_item(T, BT, {'ref': 'TT-T2-BEPB2', 'kind': 'box', 'type': 'tran_tha', 'fl': 'T2', 'flat': 'Căn B',
                 'pts': [[1.9, -9.85, 6.48], [3.6, -9.25, 6.5]], 'd_mm': None, 'label': 'Trần thả +6,50 dải trên tủ bếp B (x 1,90–3,60)',
                 'connects_to': [], 'circuit': None, 'uncertain': False,
                 'note': f'{TAG} Nối dài dải trần bếp B (dx-thoat-145) về x 1,90 theo giả định hệ cấp: giấu ống chính B Ø25 +6,55 và ống nóng +6,60.'}, 'dx-thoat')
FIX_T.append('Thêm 2 vùng trần thả (TT-T2-WCB, TT-T2-BEPB2): hệ cấp giả định có trần +6,50 ở WC B và dải trên tủ bếp B nhưng hệ thoát chưa vẽ; hệ điện ghi WC B +6,60 (sẽ đè lên ống).')

# =====================================================================================
# 11. Fitting notes (no geometry change)
# =====================================================================================
note(BT['dx-thoat-1'], 'Đỉnh S1: C-A-XI và C-1-XI vào ống đứng gần cùng cao độ (+2,98/+3,01) từ 2 phía đối nhau → dùng chạc Y kép Ø110 (2 nhánh 45° đối xứng), không dùng 2 chạc rời.')
note(BT['dx-thoat-5'], 'Đỉnh S3: XI-E (+6,70) và XI-G (+6,705) vào cùng cao độ từ 2 phía + thông hơi TH3 ra ngang ở +6,78 → chạc Y kép Ø110 + tê thông hơi Ø110×60 đặt ngay dưới đáy sê nô (khoảng trống +6,50…+6,85 = 0,35 m – vừa đủ, KS M&E kiểm chiều cao phụ kiện).')
note(BT['dx-thoat-12'], 'XI-A nối vào C-1-XI chỉ cách chân ống rơi K2 ≈ 0,3 m (vùng áp dư khi bồn cầu D xả) → KS M&E cân nhắc dời điểm nối ≥ 0,75 m hạ lưu (y ≈ −4,85, đi trên C-1-RUA) hoặc dùng ống thông hơi nhánh.')
for i in ('dx-thoat-1', 'dx-thoat-2', 'dx-thoat-45'):
    note(BT[i], 'connects_to thoat-38/39/40 (HS2023) = ống bị THAY, vị trí mới lệch 0,19–0,44 m; điểm nối thật với hiện trạng là hầm tự hoại / hố ga qua NGAM-XI / NGAM-RUA mới.')

# =====================================================================================
# coverage table + review objects
# =====================================================================================
WET = {'toilet', 'basin', 'vanity', 'shower', 'shower_area', 'shower_head', 'sink', 'washer', 'water_heater', 'ac_indoor', 'ac_cassette', 'dishwasher', 'utility_sink'}
cov = {}
for f in S['furniture']:
    if f['fl'] in ('T2', 'T3') and f.get('type') in WET:
        ref = f['ref']
        capi = [i['id'] for i in C['items'] if any(c in ('scene:' + ref,) or c.startswith('scene:' + ref + ' ') for c in i.get('connects_to') or [])]
        thoi = [i['id'] for i in T['items'] if ref in (i.get('connects_to') or [])]
        dhi = [i['id'] for i in DH['items'] if any(c.startswith('scene:' + ref) or c == 'concept:' + ref for c in i.get('connects_to') or [])]
        need_cap = f['type'] in ('toilet', 'basin', 'vanity', 'shower', 'shower_area', 'shower_head', 'sink', 'washer', 'water_heater')
        need_tho = f['type'] in ('toilet', 'basin', 'vanity', 'shower', 'shower_area', 'sink', 'washer', 'ac_indoor', 'ac_cassette')
        st = 'OK'
        if (need_cap and not capi) or (need_tho and not thoi):
            st = 'THIẾU'
        cov[ref] = {'fl': f['fl'], 'loai': f['type'], 'phong': f.get('room'), 'cap': capi, 'thoat': thoi, 'dh': dhi, 'ket_qua': st}
for ref, txt in (('A-may-giat (chưa có trong mô hình)', 'cấp: tê chờ dx-cap-68 trong trần WC A; thoát: CHƯA có phễu/ống chờ – nếu đặt máy giặt A cần lỗ khoan + PM-A (hỏi chủ nhà)'),
                 ('VP-pantry (chưa có)', 'không cấp / không thoát (mô hình không có chậu pantry)'),
                 ('WC1 T1 – bình NL mới', 'cấp: dx-cap-156/157/158 (T1)')):
    cov[ref] = {'ghi_chu': txt}

STD_C = ['TCVN 4513:1988 – q tính toán (Bảng 13 đương lượng), áp lực tự do ≥ 3 m ở sen (đạt T2 3,1–3,6 m khi phao bật bơm +12,20; T3 sau bơm tăng áp 12,7–13,6 m), vận tốc ≤ 1,5 m/s (≤ 1,31 m/s), dung tích két + trạm bơm',
         'TCVN 4474:1987 – ống tràn ≥ ống vào (Ø42 > Ø32), xả hở có khe khí vào máng',
         'QCVN 06:2022/BXD + hồ sơ PCCC (ĐC-22 thang leo mái dùng chung cho bồn / đồng hồ; chèn kín lỗ xuyên sàn) – hồ sơ không yêu cầu họng nước / sprinkler',
         'QCVN 12:2014/BXD + TCVN 9206:2012 – bơm, bình NL qua RCBO 30 mA (hệ điện); không đặt tủ điện dưới ống nước (kiểm: không có)',
         'Hướng dẫn NSX PPR (PN10 lạnh / PN20 nóng / PN16 ống đẩy) và tấm ALC (chỉ rãnh đứng)']
STD_T = ['TCVN 4474:1987 – Ø nhánh xí ≥ 100, độ dốc tối thiểu (Ø60 2,5 % / Ø90 1,5 % / Ø110 1,2 %, kiểm từng đoạn), thông hơi ≥ 0,7 m trên mái, lỗ thông tắc ở chân ống / chỗ đổi hướng, ống đứng thông hơi (TH1 Ø90 nhỏ hơn S1 Ø110 1 cỡ – xem tồn tại)',
         'EN 12056-2:2000 (tham khảo) – đương lượng DU, K 0,5: S1 2,5 l/s < 4,3; G1 1,86 l/s < 2,6; ống ngang nửa đầy Ø110 2 % 5,2 l/s',
         'TCVN 7957:2008 + TCVN 10334:2014 – thể tích hầm tự hoại W = Wn + Wc (hầm 2,7 m³; cần 2,26–3,04 m³ nước đen) → tách nước xám bắt buộc',
         'QCVN 06:2022/BXD – vòng chặn cháy / chèn kín ống uPVC xuyên sàn giữa các căn (TN-Q16)',
         'Quyết định chủ nhà 24/11 – mọi ống T2 xuống đất qua trục WC1 (K1): kiểm lại – K1 là ống đứng duy nhất xuống đất; K2/K3 là ống rơi T3, dừng ở trần T1']

COMMON_REMAIN = [
    'TỦ ĐIỆN TĐ-C (dx-dien-25) trên mặt phòng server của vách T3-W15, cách ống cấp lavabo E (mặt WC E) 0,27 m – không nằm dưới ống nhưng cùng 1 vách ALC 100: chống thấm kỹ mặt WC hoặc dời lavabo E (Q-C5).',
    'HỆ ĐIỆN: đầu nối bình NL D dời +0,07 theo bình (dx-cap-111); trần thả WC B phải ≤ +6,50 (ống cấp B ở +6,55/+6,60).',
]
C['review'] = {
    'reviewer': 'Soát ướt (cấp + thoát) – phản biện độc lập, 24/11/2026 (tools/dx_wet_review_check.py + dx_wet_review_fix.py)',
    'fixes': FIX_C,
    'remaining_issues': COMMON_REMAIN + [
        'Ống cấp T3 trong tường biên trục A: các ống xuống bình NL / bồn cầu / lavabo E, G (x 5,45–8,82, y −9,895) đục 2–3 cm vào tường ALC ngoài T3-W02 và ~10 cm vào tường chắn mái gạch T3-P03 dưới +8,20 – trái giả định của chính đề xuất ("không đục tường ngoài trục A tầng 3"). Đề nghị đi nổi + ốp hộp mỏng sát mặt tường (y −9,86 trên +8,20; y −9,78 dưới +8,20).',
        'Ống C-T1 (dx-cap-38) và CB dùng lại lỗ sàn mái cũ – tọa độ 2023 rơi vào dầm DM1/A: phải dò (Q-C9). Lõi Ø40 C-B (0,38; −9,52) và C-A (0,34; −4,83) mới, cùng lõi TH1/TH2 – KS kết cấu duyệt.',
        'Bàn treo PN E (x 0,45–0,99) phải cắt ngắn 3 cm (hộp K1 T3 tới x 0,48) – hỏi chủ nhà.',
        'T2 tự chảy chỉ 3,1–3,6 m ở đầu sen (đạt sát mức tối thiểu 3 m của TCVN 4513) – khi mất điện + bồn dưới +12,20 thì dưới 3 m; T3 khi mất điện bypass chỉ 0,5–2 m (Q-C10).',
        'Bơm cấp lên bồn 2023 phải đạt ≥ 21 m ở 2 m³/h (Q-C2) – nhiều khả năng phải thay.',
    ],
    'standards_checked': STD_C,
    'coverage_summary': cov,
}
T['review'] = {
    'reviewer': 'Soát ướt (cấp + thoát) – phản biện độc lập, 24/11/2026 (tools/dx_wet_review_check.py + dx_wet_review_fix.py)',
    'fixes': FIX_T,
    'remaining_issues': COMMON_REMAIN + [
        'TH1 Ø90 nhỏ hơn ống đứng S1 Ø110 1 cỡ, là ống thông hơi mở duy nhất của toàn bộ 6 WC (TCVN 4474 thường lấy bằng ống đứng). Lên Ø110 thì lõi Ø130 chỉ cách dầm D1/A 0,09 – KS M&E + kết cấu quyết.',
        'TH2/TH3 Ø60 cho ống rơi Ø110 (1 và 2 bồn cầu) – chấp nhận như thông hơi phụ; nối thông hơi ngang dưới sàn (dưới mép tràn thiết bị) phải dốc về ống đứng (đã dốc 1 %).',
        'XI-A nối vào C-1-XI cách chân ống rơi K2 ≈ 0,3 m; XI-VP nối vào S3 ngay trên cút chân (+3,28) – vùng áp dư chân ống; KS M&E duyệt hoặc dời điểm nối ≥ 0,75 m (TN-Q3).',
        'Đỉnh S1 và đỉnh S3: 2 nhánh Ø110 vào cùng cao độ → chạc Y kép Ø110; đỉnh S3 còn tê thông hơi trong khoảng 0,35 m dưới đáy sê nô – kiểm chiều cao phụ kiện thực.',
        'Ống lavabo A vẫn có 0,16 m trong lớp cán sàn khu tắm (cần ≥ 50 mm) và chạy trong rãnh tường gạch 100 (sâu ≈ 50) – có thể dùng Ø34 cho lavabo; ống lavabo E đi nổi chân tường x 6,62 trong hộp ốp 80×80 (TN-Q11).',
        'Hầm tự hoại 2,7 m³ < cận trên 3,04 m³ (chỉ nước đen, 2 người/căn) → hút bùn 12 tháng; 3 người/căn → 2,8–3,8 m³: hút 6 tháng hoặc thêm bể 2 m³ (TN-Q7). Nước xám ra hố ga → mương sau như HS2023 (không qua xử lý) – lắp bẫy mỡ 5 bếp (TN-Q12).',
        'Căn A chưa có máy giặt trong mô hình: hệ cấp có tê chờ, hệ thoát chưa có phễu/lõi – nếu đặt máy giặt A thì cần thêm (Q-C4).',
        '38 lõi khoan sàn + 4 lõi đáy sê nô + 6 lỗ ALC: KS kết cấu duyệt (TN-Q5); các lõi mới đều ≥ 0,10 từ mặt dầm, trừ những chỗ ghi XEM trong self_check.',
    ],
    'standards_checked': STD_T,
    'coverage_summary': cov,
}

for D, p in ((C, PC), (T, PT)):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(D, f, ensure_ascii=False, indent=1)
print('fixes cap:', len(FIX_C), ' thoat:', len(FIX_T))
miss = {k: v for k, v in cov.items() if v.get('ket_qua') == 'THIẾU'}
print('coverage:', len(cov), 'missing:', miss or '-')


# ---------------- dynamic cross-system check against the CURRENT dry files (they are edited in parallel)
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location('wchk', os.path.join(HERE, 'dx_wet_review_check.py'))
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)
dyn = []
for a, b in (('cap', 'dien'), ('cap', 'dh'), ('thoat', 'dien'), ('thoat', 'dh')):
    for (ia, ib), (d, m) in sorted(K.cross(K.SYS[a], K.SYS[b]).items(), key=lambda kv: kv[1][0]):
        A_, B_ = K.BY[ia], K.BY[ib]
        dyn.append(f"VA CHẠM với hệ {b.upper()} (kiểm lúc ghi): {ia} {(A_.get('ref') or A_.get('label', ''))[:30]} ↔ {ib} {B_.get('label', '')[:40]} "
                   f"tại ({m[0]:.2f}; {m[1]:.2f}; {m[2]:+.2f}), chồng {abs(d) * 1000:.0f} mm – hệ {b} dời (ống nước đã chốt cao độ theo dốc).")
for a in ('cap', 'thoat'):
    for b in ('dien', 'dh'):
        for ib, lo, hi in K.boxes(K.SYS[b]):
            if ib['type'] in ('thao_do',):
                continue
            for ia, p_, q_, r_ in K.all_segs(K.SYS[a]):
                if K.in_box(K.sample(p_, q_), list(lo) + list(hi), r_).any():
                    dyn.append(f"Ống {ia['id']} đi qua hộp {ib['id']} {ib.get('label', '')[:40]} (hệ {b}).")
                    break
if not dyn:
    dyn.append('Kiểm chéo lúc ghi (dx_wet_review_check.py): ống cấp/thoát không va chạm ống, cáp, ống gió, tủ, dàn lạnh của new_dien.json / new_dh.json hiện hành.')
for D in (C, T):
    D['review']['remaining_issues'] = [x for x in D['review']['remaining_issues'] if not x.startswith(('VA CHẠM với hệ', 'Ống dx-', 'Kiểm chéo lúc ghi'))] + dyn
for D, p in ((C, PC), (T, PT)):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(D, f, ensure_ascii=False, indent=1)
print('cross-system:', dyn)
