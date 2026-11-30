# -*- coding: utf-8 -*-
"""
wc_layout.py – bố trí thiết bị FOTARI + gạch terrazzo 300×600 (sàn + tường) cho 4 WC căn hộ A, D, E, G.

R4 26/11 (chủ nhà 11:55 "wc ốp cao 2m7 thôi nhé"; 11:56–11:58 "wc b là nvs cũ, ko ốp, dùng lại" + chọn (a)):
  * gạch ốp tường cao 2,7 m từ ±0 sàn WC; trần thả thấp hơn (T3: D, E, G) → ốp tới trần.
  * WC B (T2-08, căn B) GIỮ NGUYÊN – WC cũ dùng lại: không lát/ốp mới, không thiết bị FOTARI, giữ vách kính T2-G08a/b,
    phễu + nền cũ, không hộp ốp, không đổi hộp gen / sàn / MEP. B không còn trong "wcs" (không dựng) – chỉ ghi ở
    "kept_wcs"; gói cải tạo = 4 WC A, D, E, G (+ WC văn phòng T2-11 làm riêng trong 3d/work/p2611).
    Bản R3 (5 WC) trong web3d/mep/backup/wc_layout.before-dropB.py / .json.

R3 26/11 (chủ nhà 09:40 "ốp tường + nền nhà vệ sinh + bỏ kính"): gạch terrazzo trắng 30×60 porcelain mờ cho SÀN và TƯỜNG
(ốp tới trần thả), bỏ toàn bộ vách kính tắm 5 WC. R2 (25/11): gạch nền 60415 600×600 + vách kính – bản cũ trong
web3d/mep/backup/wc_layout.before-terrazzo2611.py.

Đầu vào (chỉ đọc):  3d/work/wc5/wc_site.json (hiện trạng + đề xuất MEP 24/11), 3d/work/wc5/spec.json,
                    3d/work/web3d/mep/new_thoat.json (chỉ để tra ống nối với lõi bị dời)
Đầu ra:             3d/work/wc5/wc_layout.json  (vẽ bằng tools/wc_draw.py)

Toạ độ m theo mô hình (x → mặt tiền, y → trục C, z tuyệt đối). Kích thước báo cáo mm.
Chạy:  python3 tools/wc_layout.py      (cần shapely)

Quy ước thiết kế (đều ghi lại trong json):
  * Lớp ốp tường WC (keo + gạch terrazzo porcelain) FIN = 20 mm.
  * Bồn cầu FOTARI 1 khối: tâm xả 300 tới mặt tường HOÀN THIỆN. Thiết kế lõi xả 310 tới mặt ốp 20
    → còn ≥ 300 nếu lớp ốp thực tới 30 mm (bồn cầu hở tường ≤ 10).
  * Gạch sàn 300×600, ron 2 mm (module 602 × 302), lát thẳng hàng (không so le). Phễu điểm, dốc "phong bì" 4 mặt phẳng,
    đường gãy 45° qua tâm phễu. Mỗi WC thử 2 hướng viên × 4 vị trí phễu (góc 4 viên / giữa cạnh dài / giữa cạnh ngắn / tâm viên)
    → chọn phương án ít mảnh hẹp < 100–150 và ít tam giác vụn. Phễu ở góc 4 viên hoặc giữa cạnh dài thì tia 45° đi qua
    góc viên cách 2 hàng một lần. Mảnh sát tường cắt hụt 4 mm (khe giãn chân tường, gạch ốp che).
  * Gạch tường 300×600 nằm ngang (rộng 600 × cao 300), thẳng hàng, ron 2; ốp cao 2,7 m từ ±0 (R4), tối đa tới trần thả
    (T2 +6,500 → dừng ở ±0 + 2,700; T3 +9,800 thấp hơn → tới trần);
    hàng dưới từ điểm sàn thấp nhất, hàng trên cùng cắt dưới trần; đầu tường mảnh < 150 thì chia đều 2 đầu.
  * Không còn vách kính: khu tắm mở, cả WC là vùng ướt → chống thấm mọi chân tường ≥ 300, tường trong bán kính 1 m quanh
    bát sen ≥ 1,8 m.
  * Cao độ: ±0 = mặt gạch sàn WC tại tim cửa; mọi cao độ sàn ghi mm so với ±0.
    ±0 tuyệt đối phụ thuộc mặt BTCT đo khi bóc nền (bảng levels.zero_cases).
"""
import json, math, os, datetime
from shapely.geometry import box, Polygon, LineString, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                   # 3d/work/wc5
SITE = json.load(open(os.path.join(ROOT, 'wc_site.json'), encoding='utf-8'))
SPEC = json.load(open(os.path.join(ROOT, 'spec.json'), encoding='utf-8'))
THOAT = json.load(open(os.path.join(os.path.dirname(ROOT), 'web3d', 'mep', 'new_thoat.json'), encoding='utf-8'))['items']
OUT = os.path.join(ROOT, 'wc_layout.json')
WALL_TILE_H = 2.70     # chủ nhà 26/11 11:55: "wc ốp cao 2m7 thôi nhé" – từ ±0 sàn WC; trần thả thấp hơn (T3) → tới trần
WCS = ['A', 'D', 'E', 'G']      # R4: gói cải tạo 4 WC căn hộ (WC B giữ nguyên – không dựng, xem KEPT)
KEPT = {        # chủ nhà 26/11 11:56–11:58: WC B là WC cũ, dùng lại nguyên trạng (chọn (a))
 'B': dict(key='B', flat='Căn B', room='T2-08', fl='T2', status='giữ nguyên – WC cũ dùng lại (chủ nhà 26/11)',
           owner='Telegram 26/11 11:56–11:58 chủ nhà: "tôi nhầm: wc b là nvs cũ, ko ốp, dùng lại" + chọn (a) giữ nguyên toàn bộ',
           keeps=['thiết bị cũ (bồn cầu, sen, lavabo, bình nóng lạnh)', 'gạch sàn + gạch ốp tường cũ, phễu thu + cao độ sàn cũ',
                  'vách kính tắm T2-G08a + T2-G08b', 'ống cấp / thoát / điện riêng của WC B hiện có'],
           # đề xuất MEP 24/11: trục đứng CHUNG cả nhà đi qua góc WC B (hộp K1) – không bỏ được theo WC B → chờ MEP, không hứa "không đổi"
           pending=['góc WC B (hộp gen HG-BE 300×200, trục K1): theo đề xuất MEP 24/11, ống thông hơi CHUNG TH1 uPVC Ø90 (đỉnh ống đứng xí S1 +3,12 → '
                    'chụp P1 trên mái, dx-thoat-45 – phục vụ cả nhà) xuyên sàn T2 + trần WC B, cạnh đó ống cấp C-B xuống trần WC B (dx-cap-39/40); '
                    'TH1 (x 0,375–0,465 × y −9,69…−9,60) nằm phần lớn ngoài HG-BE cũ → MEP chốt: xếp vừa HG-BE cũ, hoặc vẫn mở hộp gen trong WC B '
                    'lên 450×300 (dx-thoat-130) + 2 lõi khoan (sàn T2 dưới WC B, sàn mái cũ phía trên) – khi đó đục, chống thấm, ốp vá góc WC B '
                    'bằng gạch cũ/tương tự'],
           pending_short='góc WC B: ống thông hơi chung TH1 Ø90 (cả nhà) + ống cấp C-B đi qua – MEP chốt giữ hộp gen HG-BE cũ hay mở 450×300 '
                         '+ 2 lõi sàn trong WC B',
           not_in_package=['combo FOTARI', 'gạch terrazzo sàn + tường', 'phễu CH 9, xi phông, van góc, gioăng, ke, ngạch đá', 'chống thấm, cán dốc',
                           'hộp ốp sau bồn cầu (R3)', 'dời lõi xả LK2-07 / phễu PT-B / đầu chờ (R3)', 'bỏ kính G08a + G08b (R3)', 'nâng bình nóng lạnh (R3)'],
           mep_note='Đề xuất MEP 24/11 có làm lại WC B (lõi LK2-07/08/09, bịt BIT-24…28, đầu chờ mới, nước ngưng 2 dàn B dx-dh-70 vào xi phông '
                    'lavabo B dx-thoat-81, bình NL dx-cap-81 dời) – MEP phải rà lại theo "WC B giữ nguyên" (giữ ống cũ; nước ngưng căn B đi đường khác). '
                    'RIÊNG trục đứng chung qua góc WC B (ống thông hơi TH1 Ø90 S1 → mái P1 dx-thoat-45, phục vụ cả nhà; ống cấp C-B dx-cap-39/40; '
                    'hộp K1 450×300 dx-thoat-130) không bỏ theo WC B: MEP chốt xếp vừa HG-BE cũ 300×200 hay vẫn mở rộng hộp trong WC B '
                    '+ 2 lõi sàn (sàn T2, sàn mái cũ) ở góc WC B.'),
}

FIN = 0.020                 # lớp ốp tường (keo + gạch terrazzo porcelain)
ROUGH = 0.310               # tâm xả thiết kế tới mặt ốp 20 (bồn cầu 300 + dư 10)
TL, TS, G = 0.600, 0.300, 0.002     # gạch 300×600: cạnh dài, cạnh ngắn, ron
T = TL                      # (giữ tên cũ – cạnh dài)
KERF = 0.003                # mạch cắt khi tận dụng mẩu
MIN_OFFCUT = 0.050          # mẩu thừa < 50 mm bỏ (dải hẹp sát khuôn cửa/cột cắt từ mẩu ≥ 50)
PERIM = 0.004               # mảnh sát tường cắt hụt (khe giãn chân tường)
WASTE = 0.10
TILE_PER_BOX, M2_PER_BOX = 8, 1.44          # GIẢ ĐỊNH – chưa có thông số hộp
TILE_PRICE = None                           # chưa có báo giá
TILE_NAME = 'Gạch terrazzo trắng 30×60 porcelain mờ (ảnh chủ nhà 26/11)'
TILE_CODE = TILE_NAME + ', ron 2 mm'
MAT_FLOOR, MAT_WALL = 'gach_terrazzo_san_3060', 'gach_terrazzo_tuong_3060'
SLIP_TXT = 'chưa có hệ số chống trơn (gạch mờ) – thử ướt có xà phòng tại cửa hàng trước khi mua cho sàn khu tắm'
WP_LOW, WP_SHOWER, WP_R = 0.30, 1.80, 1.00  # chống thấm: chân tường 300; tường trong bán kính 1 m quanh bát sen tới 1,8 m
DROP_MAX_MM = 25.0
SLOPE_MAX = 1.5
THRESH_MM = 10              # ngạch cao hơn sàn WC tại cửa
BUILD = dict(std=dict(wp=3, screed=20, adh=8, tile=10), thin=dict(wp=2, screed=12, adh=6, tile=10))
H_STD = sum(BUILD['std'].values())       # 41 mm tại phễu
H_THIN = sum(BUILD['thin'].values())     # 30 mm tại phễu
H_THINBED = 21                           # trên tấm ALC không cán: chống thấm 3 + keo 8 + gạch 10

# ---------------------------------------------------------------- thiết bị (spec.json + giả định)
P = dict(
    bon_cau=dict(name='Bồn cầu 1 khối', model='FOTARI 1330 650×360×740 (bao 740×410 nếu mẫu khác)', L=0.650, W=0.360, H=0.740,
                 Lenv=0.740, Wenv=0.410, rough=0.300),
    van_t=dict(name='Van T + vòi xịt', model='Van T-01 + VX-20'),
    sen_cay=dict(name='Sen cây inox 304', model='F-1026 (kích thước theo A-SC11)', mixer_w=0.250, mixer_d=0.155,
                 cc=0.150, z_mixer=1.10, z_top=2.25, z_head=2.15, head_off=0.42, head_d=0.220, col_off=0.07, z_jog=1.30, jog=0.150),
    pheu=dict(name='Phễu thu sàn 120×120', model='FOTARI CH 9 (lõi chống mùi, cổ Ø60) – mua thêm', a=0.120),
    ban_da=dict(name='Bàn đá treo + xi phông', model='BĐ-019T 700×440×150', L=0.700, D=0.440, z_top=0.78, t=0.150),
    lavabo=dict(name='Lavabo sứ đặt bàn', model='H871 490×370×140', L=0.490, D=0.370, H=0.140, back=0.040),
    voi=dict(name='Vòi lavabo nóng lạnh inox 304', model='F-3001-PRO', H=0.18),
    guong=dict(name='Gương tròn treo dây da', model='GS-12 Ø600', D=0.600, z_c=1.55, z_hook=2.05),
    mang_khan=dict(name='Máng treo khăn 2 tầng', model='MK22 600×200', L=0.600, D=0.200, z_top=1.75, H=0.15),
    binh_nl=dict(name='Bình nóng lạnh 20–30 L (theo MEP)', model='không thuộc combo'),
)
NUM = dict(bon_cau=1, van_t=2, sen_cay=3, pheu=4, ban_da=5, lavabo=6, voi=7, guong=8, mang_khan=9, binh_nl=10)
SEAT_H = 0.41


def r3(v):
    return round(float(v), 4)


def mm(v):
    return int(round(v * 1000))


def vn(v, nd=2):
    return (('%.' + str(nd) + 'f') % v).replace('.', ',').replace('-', '−')


def vxy(p, nd=3):
    return '(%s; %s)' % (vn(p[0], nd), vn(p[1], nd))


def bxz(x0, y0, x1, y1, z0, z1):
    return [r3(min(x0, x1)), r3(min(y0, y1)), r3(z0), r3(max(x0, x1)), r3(max(y0, y1)), r3(z1)]


def wall_box(face, s0, s1, depth, z0, z1, zf):
    """face = (axis, value, inward): axis 'x' → mặt x = value (tường chạy theo y); 'y' → mặt y = value"""
    ax, v, n = face
    if ax == 'x':
        return bxz(v, s0, v + n * depth, s1, zf + z0, zf + z1)
    return bxz(s0, v, s1, v + n * depth, zf + z0, zf + z1)


def wall_pt(face, s, off, z, zf):
    ax, v, n = face
    return [r3(v + n * off), r3(s), r3(zf + z)] if ax == 'x' else [r3(s), r3(v + n * off), r3(zf + z)]


def right_s(face):
    """thành phần dọc tường của vector TAY PHẢI khi đứng nhìn vào mặt tường"""
    ax, v, n = face
    f = (-n, 0) if ax == 'x' else (0, -n)
    right = (f[1], -f[0])
    return right[0] if ax == 'y' else right[1]


# ---------------------------------------------------------------- cấu hình từng WC (quyết định thiết kế)
# risers: (mặt, s, z dưới, z trên | None = trần, loại, nhãn) – ống cấp/ngưng âm tường SAU khi sửa theo đề nghị
CFG = {
 'A': dict(
    floor=[box(0.15, -4.975, 2.75, -3.89)], minus=[box(0.15, -4.24, 0.60, -3.89)],
    shaft=dict(ref='HG-K2-T2 (dx-thoat-132)', rect=[0.15, -4.24, 0.60, -3.89], note='đề nghị kéo hộp sát tường T2-W07a (bỏ khe 100 mm y −3,99…−3,89); mặt bằng gạch chỉ đúng khi chấp nhận'),
    walls=dict(back=('x', 0.15 + FIN, +1), S=('y', -4.975 + FIN, +1), N=('y', -3.89 - FIN, -1), door=('x', 2.75 - FIN, -1)),
    door=dict(axis='x', val=2.75, span=(-4.80, -4.05), out=True),
    toilet=dict(face='back', s=-4.56, facing=(1, 0), core_old=(0.45, -4.42), core_ref='LK2-01 (dx-thoat-91)', core_id='dx-thoat-91', model_face=0.15),
    valve=dict(face='S', s=0.25, old=(0.16, -4.78), ref='dx-cap-63 / nhánh dx-cap-55'),
    holder=dict(face='S', s=0.62, z=0.70),
    shower=dict(face='N', s=1.25, old=dict(cold=1.20, hot=1.30), ref='dx-cap-57 / dx-cap-61', wallname='T2-W07a (gạch cũ)'),
    drain=dict(xy=(1.25, -4.45), mode='center', ref='PT-A (dx-thoat-70) / lõi LK2-02 Ø90', core_id='dx-thoat-92'),
    counter=dict(face='N', s0=1.725, s1=2.425, wallname='T2-W07a', basin_ids=('dx-cap-58', 'dx-cap-62')),
    rack=dict(face='back', s0=-4.87, s1=-4.27, note='trên két bồn cầu, dưới ô thoáng OT-A-WC (bệ +1,95)'),
    heater=dict(box=[0.39, -4.955, 0.85, -4.705], z=(1.80, 2.42), ref='dx-cap-64 (giữ)', face='S', stub=1.60, stub_old=1.76, stub_ids='dx-cap-56 / dx-cap-60'),
    risers=[('S', 0.25, 0.20, None, 'lạnh', 'van T (dx-cap-55 dời)'), ('S', 0.52, 1.60, None, 'lạnh', 'vào bình NL'), ('S', 0.72, 1.60, None, 'nóng', 'ra bình NL')],
    elev=[dict(faces=['N'], title='MẶT ĐỨNG TƯỜNG T2-W07a (sen cây + lavabo)'), dict(faces=['back'], title='MẶT ĐỨNG TƯỜNG SAU T2-W01 (bồn cầu)')],
    glass=[], glass_ref=[], glass_old=[[(1.65, -3.91), (1.65, -4.41)]], glass_removed=['T2-G04'],
    waste=dict(lines=[[(2.075, -4.135), (2.075, -3.95), (2.07, -3.89), (1.55, -3.89), (1.55, -4.06)]], cores=[(1.55, -4.06, 0.060, 'LK2-03')],
               boxes=[], label='ống lavabo Ø42 (MEP dx-thoat-14) qua lớp cán 170 mm',
               trap='xi phông chai có cổ phụ, ra tường (rãnh T2-W07a)'),
 ),
 'B': dict(
    floor=[box(0.15, -9.85, 1.80, -8.00)], minus=[box(0.15, -9.85, 0.60, -9.55), box(1.03, -9.85, 1.80, -9.78)],
    shaft=dict(ref='HG-K1-T2 (dx-thoat-130)', rect=[0.15, -9.85, 0.60, -9.55], note='theo đề xuất MEP 450×300'),
    falsewall=dict(rect=[1.03, -9.85, 1.80, -9.78], z=(0.0, 1.00), note='HỘP ỐP sau bồn cầu dày 70 (+ốp 20) cao 1,00, mặt đá làm kệ → tâm xả 310; đầu hộp x 1,03; che góc cột 1/A'),
    walls=dict(A=('y', -9.85 + FIN, +1), FW=('y', -9.78 + FIN, +1), rear=('x', 0.15 + FIN, +1), N=('y', -8.00 - FIN, -1), door=('x', 1.80 - FIN, -1)),
    door=dict(axis='x', val=1.80, span=(-8.75, -8.05), out=False),
    toilet=dict(face='FW', s=1.39, facing=(0, 1), core_old=(1.40, -9.45), core_ref='LK2-07 (dx-thoat-97)', core_id='dx-thoat-97', model_face=-9.85),
    valve=dict(face='FW', s=1.66, old=(1.12, -9.84), ref='dx-cap-83 / nhánh dx-cap-74'),
    holder=dict(face='door', s=-9.25, z=0.70),
    shower=dict(face='A', s=0.80, old=dict(cold=0.75, hot=0.85), ref='dx-cap-73 / dx-cap-78', wallname='T2-W03 trục A (gạch cũ)'),
    drain=dict(xy=(0.597, -9.378), mode='corner', old=(0.60, -9.42), ref='PT-B (dx-thoat-71) / lõi LK2-08 Ø90', core_id='dx-thoat-98'),
    counter=dict(face='rear', s0=-8.77, s1=-8.07, wallname='T2-W01 (tường sau)', basin_ids=('dx-cap-72', 'dx-cap-79')),
    mirror=dict(z_c=1.48),
    rack=dict(face='A', s0=1.07, s1=1.67, note='trên hộp ốp sau bồn cầu, tim máng ≈ tim bồn cầu; đầu đông cách mặt ốp cột 1/A'),
    heater=dict(box=[0.17, -9.53, 0.42, -9.07], z=(2.00, 2.62), ref='dx-cap-81 (đề nghị nâng đáy +2,00, IPX4)', face='rear', stub=1.76, stub_old=1.76, raise_from=1.80),
    risers=[('A', 1.40, 0.95, None, 'lạnh', 'van T: xuống tường A tại tim bồn cầu'), ('FW', 1.66, 0.20, 0.95, 'lạnh', 'van T trong hộp ốp'),
            ('rear', -9.42, 1.76, None, 'lạnh', 'vào bình NL'), ('rear', -9.18, 1.76, None, 'nóng', 'ra bình NL')],
    elev=[dict(faces=['rear'], title='MẶT ĐỨNG TƯỜNG SAU T2-W01 (lavabo)'), dict(faces=['A', 'FW'], title='MẶT ĐỨNG TƯỜNG TRỤC A (sen cây + bồn cầu)')],
    glass=[], glass_ref=[], glass_old=[[(0.17, -9.0), (0.72, -9.0)], [(1.0, -9.83), (1.0, -9.45)]], glass_removed=['T2-G08a', 'T2-G08b'],
    vent=dict(face='rear', s0=-8.65, s1=-8.05, sill=1.95),
    waste=dict(lines=[], cores=[(0.45, -8.40, 0.060, 'LK2-09')], boxes=[], label='xi phông ra sàn thẳng xuống LK2-09',
               trap='xi phông chai có cổ phụ, ra sàn (LK2-09 ngay dưới chậu)'),
 ),
 'D': dict(
    floor=[box(0.20, -4.95, 2.37, -3.55)], minus=[box(0.20, -4.95, 0.38, -4.70)],
    shaft=dict(ref='S-AD / HG-K2-T3 (dx-thoat-133)', rect=[0.125, -4.95, 0.38, -4.70], note='theo đề xuất MEP'),
    parapet=dict(rect=[0.125, -4.95, 0.20, -3.55], top=1.00, ref='T3-P01'),
    walls=dict(rear=('x', 0.125 + FIN, +1), par=('x', 0.20 + FIN, +1), S=('y', -4.95 + FIN, +1), N=('y', -3.55 - FIN, -1), door=('x', 2.37 - FIN, -1)),
    door=dict(axis='x', val=2.37, span=(-4.35, -3.65), out=False),
    toilet=dict(face='S', s=0.62, facing=(0, 1), core_old=(0.56, -4.645), core_ref='LK3-01 (dx-thoat-109)', core_id='dx-thoat-109', model_face=-4.95),
    valve=dict(face='S', s=0.86, old=(0.86, -4.94), ref='dx-cap-112 (giữ)'),
    holder=dict(face='S', s=1.00, z=0.75),
    shower=dict(face='N', s=0.58, old=dict(cold=0.50, hot=0.66), ref='dx-cap-104 / dx-cap-109', wallname='T3-W27 (ALC 100)'),
    drain=dict(xy=(0.565, -4.10), mode='corner', old=(0.55, -4.05), ref='PT-D (dx-thoat-73) / lõi LK3-02 Ø90', core_id='dx-thoat-110'),
    counter=dict(face='S', s0=1.20, s1=1.90, wallname='T3-W10 (ALC 100, tường chung D|E)', brackets=[1.25, 1.80], basin_ids=('dx-cap-105', 'dx-cap-110'),
                 moved_from=(1.525, 2.225)),
    rack=dict(face='N', s0=0.99, s1=1.59, note='trên vách PN D (T3-W27), ngoài cung cánh cửa'),
    heater=dict(box=[0.40, -4.93, 0.86, -4.68], z=(1.80, 2.30), ref='dx-cap-111 (giữ)', face='S', stub=1.60, stub_old=1.76, stub_ids='dx-cap-102 / dx-cap-108'),
    risers=[('S', 0.86, 0.20, None, 'lạnh', 'van T'), ('S', 0.53, 1.60, None, 'lạnh', 'vào bình NL'), ('S', 0.73, 1.60, None, 'nóng', 'ra bình NL'),
            ('S', 1.33, 0.50, None, 'ngưng', 'nước ngưng (đề nghị dời)')],
    elev=[dict(faces=['S'], title='MẶT ĐỨNG VÁCH T3-W10 (bồn cầu + lavabo)'), dict(faces=['N'], title='MẶT ĐỨNG VÁCH T3-W27 (sen cây + máng khăn)')],
    glass=[], glass_ref=[], glass_old=[[(0.95, -4.05), (0.95, -3.57)]], glass_removed=['KT-WC-D'],
    waste=dict(lines=[], cores=[(1.55, -4.70, 0.060, 'LK3-03')], boxes=[], label='xi phông ra sàn thẳng xuống LK3-03 (chậu dời đúng trên lõi)',
               trap='xi phông chai có cổ phụ, ra sàn thẳng (LK3-03)'),
 ),
 'E': dict(
    floor=[box(5.26, -9.80, 6.66, -7.35)], minus=[],
    parapet=dict(rect=[5.26, -9.875, 6.66, -9.80], top=1.00, ref='T3-P03'),
    walls=dict(R=('x', 6.66 - FIN, -1), L=('x', 5.26 + FIN, +1), A=('y', -9.875 + FIN, +1), par=('y', -9.80 + FIN, +1), door=('y', -7.35 - FIN, -1)),
    door=dict(axis='y', val=-7.35, span=(5.31, 6.11), out=False),
    toilet=dict(face='R', s=-8.60, facing=(-1, 0), core_old=(6.31, -8.60), core_ref='LK3-07 (dx-thoat-115)', core_id='dx-thoat-115', model_face=6.66),
    valve=dict(face='R', s=-8.32, old=(6.65, -8.92), ref='dx-cap-130 / nhánh dx-cap-121'),
    holder=dict(face='R', s=-8.20, z=0.75),
    shower=dict(face='R', s=-9.36, old=dict(cold=-9.30, hot=-9.42), ref='dx-cap-120 / dx-cap-126', wallname='T3-W14 (ALC 100)'),
    drain=dict(xy=(5.60, -9.50), mode='corner', ref='PT-E (dx-thoat-74) / lõi LK3-08 Ø90', core_id='dx-thoat-116'),
    counter=dict(face='R', s0=-8.16, s1=-7.46, wallname='T3-W15 (ALC 100, sau là phòng server)', brackets=[-8.06, -7.60], basin_ids=('dx-cap-122', 'dx-cap-125'),
                 moved_from=(-8.13, -7.43)),
    rack=dict(face='L', s0=-8.85, s1=-8.25, note='tường bếp E (x 5,26), cách đầu cánh cửa mở 100; chân máng cách ống bếp ≥ 120'),
    heater=dict(box=[5.30, -9.855, 5.85, -9.605], z=(1.95, 2.45), ref='dx-cap-128 (đề nghị nâng đáy +1,95)', face='A', stub=1.76, stub_old=1.76, raise_from=1.80),
    risers=[('R', -8.32, 0.20, None, 'lạnh', 'van T (dx-cap-121 dời)'), ('A', 5.45, 1.76, None, 'lạnh', 'vào bình NL'), ('A', 5.70, 1.76, None, 'nóng', 'ra bình NL'),
            ('L', -8.60, 0.26, None, 'lạnh', 'chậu bếp E (mặt WC)'), ('L', -8.70, 0.16, None, 'nóng', 'chậu bếp E (mặt WC)'),
            ('R', -7.42, 0.55, 2.33, 'ngưng', 'nước ngưng dx-dh-82 (nổi, ốp hộp góc)')],
    elev=[dict(faces=['R'], title='MẶT ĐỨNG VÁCH x 6,66 (lavabo + bồn cầu + sen cây cùng 1 vách)')],
    glass=[], glass_ref=[], glass_old=[[(5.96, -9.0), (6.64, -9.0)]], glass_removed=['KT-WC-E'],
    waste=dict(lines=[[(6.43, -7.81), (6.60, -7.81), (6.60, -8.385)]], cores=[(6.60, -8.385, 0.060, 'LK3-09 mới')],
               boxes=[[6.56, -8.42, 6.66, -7.75]], label='hộp ốp chân tường 100×100 (ống lavabo Ø42) → lõi LK3-09 dời (6,60; −8,385)',
               trap='xi phông chai có cổ phụ, ra tường vào hộp ốp chân tường'),
 ),
 'G': dict(
    floor=[box(6.76, -9.80, 8.80, -8.30)], minus=[box(7.44, -9.875, 7.68, -9.58)],
    shaft=dict(ref='HG-K3-T3 (dx-thoat-136)', rect=[7.44, -9.875, 7.68, -9.58], note='theo đề xuất MEP'),
    parapet=dict(rect=[6.76, -9.875, 8.10, -9.80], top=1.00, ref='T3-P03', infill=[8.10, -9.875, 8.80, -9.80]),
    walls=dict(A=('y', -9.875 + FIN, +1), par=('y', -9.80 + FIN, +1), L=('x', 6.76 + FIN, +1), N=('y', -8.30 - FIN, -1), door=('x', 8.80 - FIN, -1)),
    door=dict(axis='x', val=8.80, span=(-9.10, -8.40), out=False),
    toilet=dict(face='par', s=7.20, facing=(0, 1), core_old=(7.20, -9.45), core_ref='LK3-14 (dx-thoat-122)', core_id='dx-thoat-122', model_face=-9.80),
    valve=dict(face='par', s=6.90, old=(6.90, -9.86), ref='dx-cap-148 (giữ)'),
    holder=dict(face='L', s=-9.35, z=0.70),
    shower=dict(face='L', s=-8.62, old=dict(cold=-8.56, hot=-8.68), ref='dx-cap-137 / dx-cap-144', wallname='T3-W14 (ALC 100)'),
    drain=dict(xy=(7.078, -8.70), mode='corner', old=(7.15, -8.70), ref='PT-G (dx-thoat-75) / lõi LK3-15 Ø90', core_id='dx-thoat-123'),
    counter=dict(face='par', s0=7.70, s1=8.40, wallname='trục A (gờ chắn mái T3-P03 + xây bù)', basin_ids=('dx-cap-140', 'dx-cap-145'), basin_face='A'),
    mirror=dict(face='A'),
    rack=dict(face='door', s0=-9.77, s1=-9.17, note='vách cửa T3-W31; công tắc + ổ cắm dưới máng đề nghị dời (MEP)'),
    heater=dict(box=[6.97, -9.855, 7.41, -9.605], z=(1.80, 2.30), ref='dx-cap-146 – bình rộng ≤ 440, tâm x 7,19', face='A', stub=1.60, stub_old=1.76, stub_ids='dx-cap-139 / dx-cap-143'),
    risers=[('A', 6.90, 0.20, None, 'lạnh', 'van T'), ('A', 7.10, 1.60, None, 'lạnh', 'vào bình NL'), ('A', 7.30, 1.60, None, 'nóng', 'ra bình NL')],
    elev=[dict(faces=['A', 'par'], title='MẶT ĐỨNG TƯỜNG TRỤC A (bồn cầu + lavabo)'), dict(faces=['L'], title='MẶT ĐỨNG VÁCH T3-W14 (sen cây)')],
    glass=[], glass_ref=[], glass_old=[[(7.50, -8.92), (7.50, -8.32)]], glass_removed=['KT-WC-G', 'cửa kính mở 600 (đề xuất R2, không làm)'],
    alc_strip=dict(x0=8.10, x1=8.80, top=7.200, note='sàn tấm ALC mới (đỉnh thép +7,10 + ALC 100 = +7,200)'),
    waste=dict(lines=[[(8.05, -9.62), (7.85, -9.62), (7.65, -9.55)]], cores=[(7.65, -9.55, 0.060, 'LK3-16')], boxes=[],
               label='xi phông ra sàn tại x 7,85 (tây dầm D5), ống Ø42 đi trong lớp lấp sê nô tới LK3-16',
               trap='xi phông ra sàn (ống mềm) xuống lớp lấp sê nô tại (7,85; −9,62)'),
 ),
}


# ---------------------------------------------------------------- tiện ích hình học
def floor_poly(c):
    g = unary_union(c['floor'])
    for m in c['minus']:
        g = g.difference(m)
    return g


def poly_coords(g):
    gs = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    out = []
    for p in gs:
        if p.geom_type != 'Polygon' or p.area < 1e-7:
            continue
        out.append([[r3(x), r3(y)] for x, y in list(p.exterior.coords)[:-1]])
    return out


def cheb(p, d):
    return max(abs(p[0] - d[0]), abs(p[1] - d[1]))


def wedges(d, R=10.0):
    x, y = d
    return {
        'E': Polygon([(x, y), (x + R, y - R), (x + R, y + R)]),
        'W': Polygon([(x, y), (x - R, y + R), (x - R, y - R)]),
        'N': Polygon([(x, y), (x + R, y + R), (x - R, y + R)]),
        'S': Polygon([(x, y), (x - R, y - R), (x + R, y - R)]),
    }


DOWN = {'E': '−x', 'W': '+x', 'N': '−y', 'S': '+y'}


def is_thin(p, w=0.150):
    """True nếu mảnh có phần hẹp < w (dải, chân chữ L)"""
    core = p.buffer(-w / 2 + 1e-4, join_style=2)
    if core.is_empty:
        return True
    back = core.buffer(w / 2 - 1e-4, join_style=2)
    return p.difference(back).area > 0.0004


# ---------------------------------------------------------------- tận dụng mẩu (guillotine, cho xoay)
def pack(pieces):
    """pieces: list (w, h) m – kích thước cắt THỰC (đã trừ khe chân tường). Viên 600×300 (xoay tự do).
    trả số viên phải mở + gán viên cho từng mảnh"""
    bins = []
    order = sorted(range(len(pieces)), key=lambda i: -pieces[i][0] * pieces[i][1])
    res = [None] * len(pieces)
    for i in order:
        w, h = pieces[i]
        best = None
        for bi, frees in enumerate(bins):
            for fi, (fw, fh) in enumerate(frees):
                for (a, b) in ((w, h), (h, w)):
                    if a <= fw + 1e-6 and b <= fh + 1e-6:
                        waste = fw * fh - a * b
                        if best is None or waste < best[0]:
                            best = (waste, bi, fi, a, b)
        if best is None:
            bins.append([(TL, TS)])
            a, b = (w, h) if (w <= TL + 1e-6 and h <= TS + 1e-6) else (h, w)
            bi, fi, a, b = len(bins) - 1, 0, min(a, TL), min(b, TS)
        else:
            _, bi, fi, a, b = best
        fw, fh = bins[bi].pop(fi)
        for r in ((fw - a - KERF, b), (fw, fh - b - KERF)):
            if min(r) >= MIN_OFFCUT:
                bins[bi].append(r)
        res[i] = bi
    return len(bins), res


def cut_size(c_):
    """kích thước cắt thực: cạnh nhỏ hơn cạnh viên (theo tile_rect của ô) nằm sát tường → hụt PERIM"""
    w, h = c_['w_mm'] / 1000.0, c_['h_mm'] / 1000.0
    tr = c_.get('tile_rect')
    tw, th = (tr[2] - tr[0], tr[3] - tr[1]) if tr else (TL, TL)
    return (w - PERIM if w < tw - 1e-3 else w, h - PERIM if h < th - 1e-3 else h)


# ---------------------------------------------------------------- gạch sàn 300×600: 1 phương án (hướng viên + vị trí phễu)
MODES = ('corner', 'edge_long', 'edge_short', 'center')
# vị trí phễu theo (trục dài, trục ngắn): 'joint' = phễu nằm trên mạch, 'mid' = phễu ở giữa viên theo trục đó
MODE_POS = {'corner': ('joint', 'joint'), 'edge_long': ('mid', 'joint'), 'edge_short': ('joint', 'mid'), 'center': ('mid', 'mid')}
MODE_TEXT = {
    'corner': 'phễu tại GÓC chung 4 viên 300×600 – mỗi viên kề phễu khấc góc 60×60; 4 tia gãy dốc 45° đi qua góc viên cứ 2 hàng 300 một lần '
              '→ viên trên tia cắt 1 tam giác 300×300 + 1 hình thang',
    'edge_long': 'phễu tại GIỮA MẠCH CẠNH DÀI của 2 viên (2 viên ghép thành ô 600×600, phễu ở tâm ô) – mỗi viên khấc 120×60 và cắt 3 tam giác; '
                 '4 tia gãy dốc 45° đi qua góc viên cứ 2 hàng một lần',
    'edge_short': 'phễu tại giữa mạch cạnh ngắn của 2 viên nối đầu – mỗi viên khấc 60×120; tia gãy dốc 45° cắt lệch góc viên',
    'center': 'phễu tại TÂM 1 viên – khoét lỗ phễu 120 (viên chỉ còn 90 mỗi bên), 4 tia 45° cắt lệch góc viên',
}
START_TEXT = {'corner': '4 viên đầu chụm góc tại tâm phễu (ron 2)', 'edge_long': '2 viên đầu đặt cạnh dài sát nhau, tâm phễu ở giữa mạch dài',
              'edge_short': '2 viên đầu nối đầu, tâm phễu ở giữa mạch ngắn', 'center': 'viên đầu tiên đặt tâm trùng tâm phễu'}


def tile_option(K, fp, dxy, a, orient, mode, lvl, u=None):
    """u = khoảng từ đầu viên tới tâm phễu dọc cạnh dài (chỉ khi phễu nằm giữa viên theo trục dài: edge_long / center); mặc định 300"""
    TX, TY = (TL, TS) if orient == 'x' else (TS, TL)
    MX, MY = TX + G, TY + G
    pl_, ps_ = MODE_POS[mode]
    u = TL / 2 if (u is None or pl_ != 'mid') else u
    if orient == 'x':
        ox = dxy[0] + G / 2 if pl_ == 'joint' else dxy[0] - u
        oy = dxy[1] + G / 2 if ps_ == 'joint' else dxy[1] - TY / 2
    else:
        ox = dxy[0] + G / 2 if ps_ == 'joint' else dxy[0] - TX / 2
        oy = dxy[1] + G / 2 if pl_ == 'joint' else dxy[1] - u
    grate = box(dxy[0] - a / 2, dxy[1] - a / 2, dxy[0] + a / 2, dxy[1] + a / 2)
    x0, y0, x1, y1 = fp.bounds
    i0 = math.floor((x0 - ox) / MX) - 1
    i1 = math.ceil((x1 - ox) / MX) + 1
    j0 = math.floor((y0 - oy) / MY) - 1
    j1 = math.ceil((y1 - oy) / MY) + 1
    wd = wedges(dxy)
    cells, pieces = [], []
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            tile = box(ox + i * MX, oy + j * MY, ox + i * MX + TX, oy + j * MY + TY)
            cell = tile.intersection(fp)
            if cell.is_empty or cell.area < 1e-6:
                continue
            parts = [cell] if cell.geom_type == 'Polygon' else [g for g in cell.geoms if g.geom_type == 'Polygon' and g.area > 1e-6]
            for part in parts:
                full = abs(part.area - TX * TY) < 1e-7
                bx = part.bounds
                w_, h_ = bx[2] - bx[0], bx[3] - bx[1]
                rect = abs(part.area - w_ * h_) < 1e-7
                cid = '%s%02d' % (K, len(cells) + 1)
                notch = part.intersects(grate.buffer(-1e-4))
                partg = part.difference(grate) if notch else part
                ntxt = None
                if notch:
                    gi = part.intersection(grate)
                    gb = gi.bounds
                    if abs(gi.area - a * a) < 1e-6:
                        ntxt = 'khoét lỗ phễu 120'
                    else:
                        ntxt = 'khấc %d×%d' % (5 * round((gb[2] - gb[0]) * 200), 5 * round((gb[3] - gb[1]) * 200))
                sub = []
                for pl, wg in wd.items():
                    q = partg.intersection(wg)
                    if q.is_empty or q.area < 1e-8:
                        continue
                    qs = [q] if q.geom_type == 'Polygon' else [g for g in q.geoms if g.geom_type == 'Polygon' and g.area > 1e-8]
                    for qq in qs:
                        sub.append([pl, qq])
                if len(sub) > 1:          # mảnh vụn < 5 cm² hoặc hẹp < 10 mm do lệch ron 2 → gộp vào mảnh kề (đường gãy lệch ≤ 30 mm)
                    big = [sb for sb in sub if sb[1].area >= 5e-4 and not sb[1].buffer(-0.005, join_style=2).is_empty]
                    small = [sb for sb in sub if sb not in big]
                    if big:
                        for pl, q in small:
                            k_ = max(range(len(big)), key=lambda kk: big[kk][1].buffer(1e-5).intersection(q).area)
                            un_ = unary_union([big[k_][1], q.buffer(1e-9, join_style=2)])
                            if un_.geom_type != 'Polygon':
                                un_ = max(un_.geoms, key=lambda g_: g_.area)
                            big[k_][1] = un_.simplify(1e-6)
                        sub = big
                diag = len(sub) > 1
                thin = is_thin(part)
                cells.append(dict(id=cid, cell=[i, j], kind='full' if (full and not diag and not notch) else 'cut', whole_tile=full, w_mm=mm(w_), h_mm=mm(h_),
                                  shape='rect' if rect else 'khấc', drain_notch=ntxt,
                                  diag=diag, thin=thin, area=round(partg.area, 5), poly=poly_coords(part)[0],
                                  tile_rect=[r3(tile.bounds[0]), r3(tile.bounds[1]), r3(tile.bounds[2]), r3(tile.bounds[3])]))
                for pl, qq in sub:
                    qb = qq.bounds
                    pc = qq.representative_point()
                    zs = [round(lvl(v_), 1) for v_ in list(qq.exterior.coords)[:-1]]
                    pieces.append(dict(id='%s-%d' % (cid, len([p_ for p_ in pieces if p_['cell'] == cid]) + 1), cell=cid, plane=pl,
                                       kind='full' if (full and not diag) else 'cut', diag_cut=diag,
                                       size_mm=[mm(qb[2] - qb[0]), mm(qb[3] - qb[1])], area_m2=round(qq.area, 5),
                                       poly=poly_coords(qq)[0], label_xy=[r3(pc.x), r3(pc.y)], z_mm=zs))
    small_tri = [p_ for p_ in pieces if p_['diag_cut'] and p_['area_m2'] < 0.006]
    sliv = [c_ for c_ in cells if c_['kind'] == 'cut' and (min(c_['w_mm'], c_['h_mm']) < 150 or c_['thin'])]
    sliv100 = [c_ for c_ in cells if c_['kind'] == 'cut' and min(c_['w_mm'], c_['h_mm']) < 100]
    cut_cells = [c_ for c_ in cells if c_['kind'] == 'cut' and not c_['whole_tile']]
    whole_cut = [c_ for c_ in cells if c_['kind'] == 'cut' and c_['whole_tile']]
    nb, assign = pack([cut_size(c_) for c_ in cut_cells])
    for c_, a_ in zip(cut_cells, assign):
        c_['from_tile'] = 'M%d' % (a_ + 1)
    for c_ in whole_cut:
        c_['from_tile'] = 'nguyên viên (cắt chéo/khấc tại chỗ)'
    n_full = len([c_ for c_ in cells if c_['kind'] == 'full'])
    tiles_net = n_full + len(whole_cut) + nb
    n_cut = len(cells) - n_full
    n_diag = len([c_ for c_ in cells if c_['diag']])
    min_cut = min([min(c_['w_mm'], c_['h_mm']) for c_ in cells if c_['kind'] == 'cut'] or [0])
    score = (100 * len(sliv100) + 40 * len(sliv) + 25 * len(small_tri) + 4 * tiles_net + n_cut + n_diag + (30 if mode == 'center' else 0)
             + (10 if mode == 'edge_short' else 0) + (8 if abs(u - TL / 2) > 1e-6 else 0))
    return dict(orient=orient, mode=mode, u=u if pl_ == 'mid' else None, TX=TX, TY=TY, origin=(ox, oy), cells=cells, pieces=pieces, sliv=sliv, sliv100=sliv100, small_tri=small_tri,
                n_full=n_full, nb=nb, whole_cut=whole_cut, tiles_net=tiles_net, n_cut=n_cut, n_diag=n_diag, min_cut=min_cut, score=score)


def drain_search(K, fp, d, a, tbox, cbox, R=0.10, step=0.01):
    """phễu chưa khoan: thử dời quanh vị trí MEP (d['old']) ±100 mm, mỗi vị trí thử 2 hướng × 4 kiểu phễu (viên chưa dời dọc);
    điểm = điểm gạch + 0,5/mm dời so với MEP. Phễu phải cách mặt ốp ≥ 50 (mép lưới), cách bồn cầu ≥ 100, không dưới bàn đá."""
    old = d['old']
    room_fin = fp.buffer(-FIN, join_style=2)
    zero = lambda p_: 0.0
    best = None
    n = int(round(R / step))
    tried = 0
    for ix in range(-n, n + 1):
        for iy in range(-n, n + 1):
            q = (round(old[0] + ix * step, 4), round(old[1] + iy * step, 4))
            gr = box(q[0] - a / 2 - 0.05, q[1] - a / 2 - 0.05, q[0] + a / 2 + 0.05, q[1] + a / 2 + 0.05)
            if not room_fin.contains(gr) or Point(q).distance(tbox) < 0.10 + a / 2 or Point(q).distance(cbox) < 0.05 + a / 2:
                continue
            pen = 0.5 * 1000 * max(abs(ix * step), abs(iy * step))
            for orient in ('x', 'y'):
                for mode in MODES:
                    o_ = tile_option(K, fp, q, a, orient, mode, zero)
                    tried += 1
                    sc = o_['score'] + pen
                    if best is None or sc < best[0] - 1e-9:
                        best = (sc, q, orient, mode, o_['score'])
    keep = tuple(d['xy'])
    return [best[1][0], best[1][1]], dict(tried=tried, score=round(best[0], 1), tile_score=round(best[4], 1), orient=best[2], mode=best[3],
                                         note='dò ±%d mm bước %d quanh đề xuất MEP %s; R2 đặt %s' % (mm(R), mm(step), vxy(old), vxy(keep)))


def face_same(fa, fb):
    return fa[0] == fb[0] and abs(fa[1] - fb[1]) <= 0.10


# ---------------------------------------------------------------- tính từng WC
def build(K):
    c = CFG[K]
    s = SITE['wcs'][K]
    zf = SITE['meta']['levels']['T2_ffl'] if s['fl'] == 'T2' else SITE['meta']['levels']['T3_ffl']
    ceil = SITE['meta']['levels']['T2_wc_ceiling'] - 3.6 if s['fl'] == 'T2' else SITE['meta']['levels']['T3_wc_ceiling'] - 7.2
    W = c['walls']
    fp = floor_poly(c)
    fx = []

    # ---------------- bồn cầu (lưng cách mặt ốp ROUGH − 300)
    t = c['toilet']
    face = W[t['face']]
    fxv, fyv = t['facing']
    back = face[1] + face[2] * (ROUGH - P['bon_cau']['rough'])
    L, Wd = P['bon_cau']['L'], P['bon_cau']['W']
    if face[0] == 'x':
        tb = bxz(back, t['s'] - Wd / 2, back + face[2] * L, t['s'] + Wd / 2, zf, zf + P['bon_cau']['H'])
        drain_new = (r3(face[1] + face[2] * ROUGH), t['s'])
        env = bxz(back, t['s'] - P['bon_cau']['Wenv'] / 2, back + face[2] * P['bon_cau']['Lenv'], t['s'] + P['bon_cau']['Wenv'] / 2, zf, zf + 0.74)
    else:
        tb = bxz(t['s'] - Wd / 2, back, t['s'] + Wd / 2, back + face[2] * L, zf, zf + P['bon_cau']['H'])
        drain_new = (t['s'], r3(face[1] + face[2] * ROUGH))
        env = bxz(t['s'] - P['bon_cau']['Wenv'] / 2, back, t['s'] + P['bon_cau']['Wenv'] / 2, back + face[2] * P['bon_cau']['Lenv'], zf, zf + 0.74)
    old = t['core_old']
    perp = 0 if face[0] == 'x' else 1
    r_poly = abs(old[perp] - t['model_face'])
    r_fin = abs(old[perp] - face[1])
    shift = (r3(drain_new[0] - old[0]), r3(drain_new[1] - old[1]))
    rough = dict(core_ref=t['core_ref'], core_id=t['core_id'], core_old=list(old), core_new=list(drain_new),
                 rough_in_model_mm=mm(r_poly), rough_in_finished_mm=mm(r_fin), fotari_mm=300, design_mm=mm(ROUGH),
                 diff_mm=mm(r_fin - ROUGH), shift_mm=[mm(shift[0]), mm(shift[1])])
    if K == 'G':
        rough['note'] = 'đo tới mặt gờ chắn mái T3-P03 đã ốp (bồn cầu tựa gờ; két cao 740 < gờ +1,00)'
    if K == 'B':
        rough['note'] = 'đo tới mặt hộp ốp sau bồn cầu (70 + ốp 20) – tới tường thô trục A là 400'
    fx.append(dict(no=1, face=t['face'], key='bon_cau', name=P['bon_cau']['name'], model=P['bon_cau']['model'], kind='floor',
                   box=tb, envelope=env, center=[r3((tb[0] + tb[3]) / 2), r3((tb[1] + tb[4]) / 2)], facing=[fxv, fyv],
                   drain=list(drain_new), mount={'mặt ngồi': SEAT_H, 'đỉnh két': 0.74},
                   status='giữ lõi' if max(abs(shift[0]), abs(shift[1])) < 1e-6 else 'chỉnh lõi xả %+d / %+d mm' % (mm(shift[0]), mm(shift[1]))))

    # ---------------- van T + vòi xịt
    v = c['valve']
    vf = W[v['face']]
    vp = wall_pt(vf, v['s'], 0.0, 0.20, zf)
    h = c['holder']
    hp = wall_pt(W[h['face']], h['s'], 0.0, h['z'], zf)
    moved_v = abs((vp[1] - v['old'][1]) if vf[0] == 'x' else (vp[0] - v['old'][0])) > 0.03   # so dọc tường (mặt gờ/ốp lệch không tính)
    fx.append(dict(no=2, face=v['face'], holder_face=h['face'], key='van_t', name=P['van_t']['name'], model=P['van_t']['model'], kind='point',
                   point=vp, holder=hp, mount={'van T': 0.20, 'móc vòi xịt': h['z']}, status='dời van' if moved_v else 'giữ'))

    # ---------------- sen cây
    sh = c['shower']
    sf = W[sh['face']]
    S = P['sen_cay']
    mb = wall_box(sf, sh['s'] - S['mixer_w'] / 2, sh['s'] + S['mixer_w'] / 2, S['mixer_d'], S['z_mixer'] - 0.05, S['z_mixer'] + 0.05, zf)
    head = wall_pt(sf, sh['s'], S['head_off'], S['z_head'], zf)
    col = wall_pt(sf, sh['s'], S['col_off'], S['z_top'], zf)
    rs = right_s(sf)
    hot_s = r3(sh['s'] - rs * S['cc'] / 2)
    cold_s = r3(sh['s'] + rs * S['cc'] / 2)
    old_hot, old_cold = sh['old']['hot'], sh['old']['cold']
    old_cc = abs(old_hot - old_cold)
    old_hot_left = (old_hot - sh['s']) * rs < 0
    fx.append(dict(no=3, face=sh['face'], key='sen_cay', name=S['name'], model=S['model'], kind='wall', box=mb, head=head, column_top=col,
                   wall=sh['wallname'], outlets=dict(hot=wall_pt(sf, hot_s, 0, S['z_mixer'], zf), cold=wall_pt(sf, cold_s, 0, S['z_mixer'], zf)),
                   mount={'củ sen (2 đầu chờ)': S['z_mixer'], 'bát sen (mặt dưới)': S['z_head'], 'đỉnh cần': S['z_top']},
                   old=dict(cc_mm=mm(old_cc), hot_left=old_hot_left, hot=old_hot, cold=old_cold),
                   status='giữ vị trí, sửa đầu chờ' if (mm(old_cc) != 150 or not old_hot_left) else 'giữ'))

    # ---------------- phễu (mặt phễu = cao độ phễu)
    d = c['drain']
    a = P['pheu']['a']
    if 'old' in d and 'xy_r2' not in d:         # phễu chưa khoan (đề xuất MEP 'old') → R3 chọn lại vị trí cho gạch 300×600
        d['xy_r2'] = tuple(d['xy'])
        cn_ = c['counter']
        cb_ = wall_box(W[cn_['face']], cn_['s0'], cn_['s1'], P['ban_da']['D'], 0, 1, 0)
        d['xy'], d['search'] = drain_search(K, fp, d, a, box(tb[0], tb[1], tb[3], tb[4]), box(cb_[0], cb_[1], cb_[3], cb_[4]))
    dxy = d['xy']
    fx.append(dict(no=4, face='floor', key='pheu', name=P['pheu']['name'], model=P['pheu']['model'], kind='floor',
                   box=bxz(dxy[0] - a / 2, dxy[1] - a / 2, dxy[0] + a / 2, dxy[1] + a / 2, zf - 0.03, zf), center=list(dxy),
                   mount={'mặt phễu': 0.0}, status='giữ' if 'old' not in d else 'dời %+d / %+d mm' % (mm(dxy[0] - d['old'][0]), mm(dxy[1] - d['old'][1]))))

    # ---------------- bàn đá + lavabo + vòi + gương
    cn = c['counter']
    cf = W[cn['face']]
    B = P['ban_da']
    cb = wall_box(cf, cn['s0'], cn['s1'], B['D'], B['z_top'] - B['t'], B['z_top'], zf)
    sc = (cn['s0'] + cn['s1']) / 2
    Lv = P['lavabo']
    if cf[0] == 'x':
        lb = bxz(cf[1] + cf[2] * Lv['back'], sc - Lv['L'] / 2, cf[1] + cf[2] * (Lv['back'] + Lv['D']), sc + Lv['L'] / 2, zf + B['z_top'], zf + B['z_top'] + Lv['H'])
    else:
        lb = bxz(sc - Lv['L'] / 2, cf[1] + cf[2] * Lv['back'], sc + Lv['L'] / 2, cf[1] + cf[2] * (Lv['back'] + Lv['D']), zf + B['z_top'], zf + B['z_top'] + Lv['H'])
    tap = wall_pt(cf, sc, Lv['back'] + 0.035, B['z_top'] + Lv['H'], zf)
    Gm = dict(P['guong'])
    Gm.update(c.get('mirror', {}))
    gface_key = Gm.get('face', cn['face'])
    gf = W[gface_key]
    gb = wall_box(gf, sc - Gm['D'] / 2, sc + Gm['D'] / 2, 0.03, Gm['z_c'] - Gm['D'] / 2, Gm['z_c'] + Gm['D'] / 2, zf)
    hook = Gm['z_hook']
    if 'vent' in c and c['vent']['face'] == cn['face']:
        hook = min(hook, c['vent']['sill'] - 0.05)
    brackets = cn.get('brackets') or [r3(cn['s0'] + 0.10), r3(cn['s1'] - 0.10)]
    # đầu chờ lavabo: tâm chậu ±100, nóng bên TRÁI khi nhìn vào tường
    bfk = cn.get('basin_face', cn['face'])
    bf = W[bfk]
    rsb = right_s(bf)
    b_hot, b_cold = r3(sc - rsb * 0.10), r3(sc + rsb * 0.10)
    bs = s['facts']['basin_services']
    mep_hot = [o for o in bs['outlets'] if o['hot']][0]
    mep_cold = [o for o in bs['outlets'] if not o['hot']][0]
    sidx = 1 if bf[0] == 'x' else 0
    mh, mc = mep_hot['xyz'][sidx], mep_cold['xyz'][sidx]
    basin_out = dict(hot=wall_pt(bf, b_hot, 0, 0.55, zf), cold=wall_pt(bf, b_cold, 0, 0.55, zf), face=bfk,
                     mep=dict(hot=dict(id=mep_hot['id'], s=mh), cold=dict(id=mep_cold['id'], s=mc)),
                     mep_hot_left=(mh - sc) * rsb < 0, change=(abs(mh - b_hot) > 0.015 or abs(mc - b_cold) > 0.015))
    fx.append(dict(no=5, face=cn['face'], key='ban_da', name=B['name'], model=B['model'], kind='wall', box=cb, wall=cn['wallname'],
                   brackets=brackets, basin_outlets=basin_out,
                   mount={'mặt bàn': B['z_top'], 'đáy diềm': r3(B['z_top'] - B['t']), 'xi phông': 0.45, 'van góc': 0.55},
                   status='bàn 700 chuẩn – lọt' + (' (dời %+d mm để chậu nằm trên lõi thoát)' % mm(cn['s0'] - cn['moved_from'][0]) if 'moved_from' in cn and K == 'D' else '')))
    fx.append(dict(no=6, face=cn['face'], key='lavabo', name=Lv['name'], model=Lv['model'], kind='wall', box=lb, center=[r3((lb[0] + lb[3]) / 2), r3((lb[1] + lb[4]) / 2)],
                   mount={'miệng chậu': r3(B['z_top'] + Lv['H'])}, status='tâm chậu = tâm bàn đá'))
    fx.append(dict(no=7, face=cn['face'], key='voi', name=P['voi']['name'], model=P['voi']['model'], kind='point', point=tap,
                   mount={'chân vòi': r3(B['z_top'] + Lv['H']), 'đỉnh vòi ≈': r3(B['z_top'] + Lv['H'] + P['voi']['H'])}, status='lắp trên lỗ vòi chậu'))
    fx.append(dict(no=8, face=gface_key, key='guong', name=Gm['name'], model=Gm['model'], kind='wall', box=gb,
                   mount={'tâm gương': Gm['z_c'], 'mép dưới': r3(Gm['z_c'] - 0.30), 'mép trên': r3(Gm['z_c'] + 0.30), 'móc treo': r3(hook)},
                   status='tâm gương = tâm chậu'))

    # ---------------- máng khăn
    rk = c['rack']
    Mk = P['mang_khan']
    rb = wall_box(W[rk['face']], rk['s0'], rk['s1'], Mk['D'], Mk['z_top'] - Mk['H'], Mk['z_top'], zf)
    fx.append(dict(no=9, face=rk['face'], key='mang_khan', name=Mk['name'], model=Mk['model'], kind='wall', box=rb,
                   mount={'mép trên': Mk['z_top']}, status=rk['note']))

    # ---------------- bình nóng lạnh
    hc = c['heater']
    hb = hc['box']
    fx.append(dict(no=10, face=hc['face'], key='binh_nl', name=P['binh_nl']['name'], model=P['binh_nl']['model'], kind='wall',
                   box=bxz(hb[0], hb[1], hb[2], hb[3], zf + hc['z'][0], zf + hc['z'][1]),
                   mount={'đáy bình': hc['z'][0], 'đỉnh bình': hc['z'][1], 'đầu chờ': hc['stub']}, status=hc['ref']))

    def fxbox(key):
        for f in fx:
            if f['key'] == key:
                return f['box']

    # ---------------------------------------------------------------- ống âm tường (sau khi sửa) + vít bắt tường
    risers = []
    top = ceil
    for (fk, sv, z0, z1, kind, lab) in c['risers']:
        risers.append(dict(face=fk, s=r3(sv), z=[r3(z0), r3(z1 if z1 is not None else top)], kind=kind, label=lab))
    jog = S['jog']
    for kk, sv in (('nóng', hot_s), ('lạnh', cold_s)):
        far = r3(sh['s'] + (sv - sh['s']) / abs(sv - sh['s']) * jog)
        risers.append(dict(face=sh['face'], s=far, z=[S['z_jog'], r3(top)], kind=kk, label='sen (xuống lệch ±150)'))
        risers.append(dict(face=sh['face'], s=sv, z=[S['z_mixer'], S['z_jog']], kind=kk, label='sen (bẻ vào ±75 dưới +1,30)', jog_from=far))
    for kk, sv in (('nóng', b_hot), ('lạnh', b_cold)):
        risers.append(dict(face=bfk, s=sv, z=[0.55, r3(top)], kind=kk, label='lavabo'))
    fixings = []
    fixings.append(dict(item='móc treo gương', face=gface_key, s=r3(sc), z=r3(hook)))
    fixings.append(dict(item='chân máng khăn (trái)', face=rk['face'], s=r3(rk['s0'] + 0.03), z=1.68))
    fixings.append(dict(item='chân máng khăn (phải)', face=rk['face'], s=r3(rk['s1'] - 0.03), z=1.68))
    fixings.append(dict(item='móc vòi xịt', face=h['face'], s=r3(h['s']), z=h['z']))
    fixings.append(dict(item='giá đỡ đỉnh cần sen', face=sh['face'], s=r3(sh['s']), z=S['z_top']))
    for i_, bk in enumerate(brackets):
        fixings.append(dict(item='ke bàn đá %d' % (i_ + 1), face=cn['face'], s=r3(bk), z=0.70))
    for fxg in fixings:
        best = (9.0, None)
        for rr in risers:
            if not face_same(W[fxg['face']], W[rr['face']]):
                continue
            if not (rr['z'][0] - 0.03 <= fxg['z'] <= rr['z'][1] + 0.03):
                continue
            dd = abs(fxg['s'] - rr['s'])
            if dd < best[0]:
                best = (dd, rr['label'])
        fxg['nearest_mm'] = None if best[1] is None else mm(best[0])
        fxg['nearest'] = best[1]
        fxg['ok'] = best[1] is None or best[0] >= 0.075

    # ---------------------------------------------------------------- kiểm tra khoảng hở
    room_fin = fp.buffer(-FIN, join_style=2)
    obst = {'tường/hộp': box(-5, -15, 20, 5).difference(room_fin)}
    for i, gl in enumerate(c['glass']):
        obst['kính %d' % (i + 1) if len(c['glass']) > 1 else 'kính'] = LineString(gl).buffer(0.004)
    cbx = fxbox('ban_da')
    obst['bàn đá'] = box(cbx[0], cbx[1], cbx[3], cbx[4])
    obst['củ sen'] = box(mb[0], mb[1], mb[3], mb[4])
    if 'falsewall' in c:
        pass
    tbx = fxbox('bon_cau')
    obst_t = dict(obst)
    obst_c = dict(obst)
    obst_c['bồn cầu'] = box(tbx[0], tbx[1], tbx[3], tbx[4])

    def ray(p, dirv, obs, maxd=4.0):
        ln = LineString([p, (p[0] + dirv[0] * maxd, p[1] + dirv[1] * maxd)])
        best = (maxd, None)
        for name, g in obs.items():
            it = ln.intersection(g)
            if it.is_empty:
                continue
            dd = Point(p).distance(it)
            if dd < best[0]:
                best = (dd, name)
        return best

    checks = []
    tc = fx[0]['center']
    fdir = t['facing']
    side = (fdir[1], -fdir[0])
    for sgn, nm in ((1, 'bên phải người ngồi'), (-1, 'bên trái người ngồi')):
        sd = (side[0] * sgn, side[1] * sgn)
        vals = []
        for k in range(0, 13):
            dep = 0.05 + k * 0.05
            if dep > L:
                break
            p0 = (back if face[0] == 'x' else tc[0], tc[1] if face[0] == 'x' else back)
            p = (p0[0] + fdir[0] * dep, p0[1] + fdir[1] * dep)
            dd, who = ray(p, sd, obst_t)
            vals.append((dd, who, dep))
        mn = min(vals)
        seat = min(v_ for v_ in vals if v_[2] >= 0.30)
        checks.append(dict(item='Tim bồn cầu → ' + nm + ' (vùng bệ ngồi)', value_mm=mm(seat[0]), at=seat[1], min_mm=mm(mn[0]), min_at=mn[1], min_depth_mm=mm(mn[2]),
                           limit_mm=381, rec_mm=400, ok=mm(seat[0]) >= 381,
                           note=('nhỏ nhất %d tại sâu %d (%s)' % (mm(mn[0]), mm(mn[2]), mn[1])) if mm(mn[0]) < mm(seat[0]) else ''))
    # trống trước bồn cầu (mặt trước bồn 650 và bao 740)
    def front_clear(depth):
        if face[0] == 'x':
            pf = (back + fdir[0] * depth, tc[1])
        else:
            pf = (tc[0], back + fdir[1] * depth)
        return min(ray((pf[0] + side[0] * o, pf[1] + side[1] * o), fdir, obst_t) for o in (-0.17, 0, 0.17))
    fr = front_clear(L)
    checks.append(dict(item='Trống trước bồn cầu', value_mm=mm(fr[0]), at=fr[1], limit_mm=533, rec_mm=600, ok=mm(fr[0]) >= 533))
    fr2 = front_clear(P['bon_cau']['Lenv'])
    checks.append(dict(item='Trống trước bồn cầu nếu bồn sâu 740 (mẫu khác)', value_mm=mm(fr2[0]), at=fr2[1], limit_mm=533, ok=mm(fr2[0]) >= 533,
                       note='bồn cầu tối đa sâu %d để còn 533' % (mm(L + fr[0] - 0.533))))
    # cửa
    dr = s['doors'][0]
    dc = c['door']
    door_sweep = None
    if not dc['out']:
        hinge = dr['hinge']
        R_ = dr['leaf_len_mm'] / 1000.0
        door_sweep = Point(hinge).buffer(R_, resolution=64).intersection(box(*dr['sweep_bbox']))
        # trống trước bồn cầu tới cung cánh cửa
        frd = None
        if face[0] == 'x':
            pf = (back + fdir[0] * L, tc[1])
        else:
            pf = (tc[0], back + fdir[1] * L)
        for o in (-0.17, 0, 0.17):
            dd_, _w = ray((pf[0] + side[0] * o, pf[1] + side[1] * o), fdir, {'cung cánh cửa': door_sweep})
            frd = dd_ if frd is None else min(frd, dd_)
        if frd < fr[0] - 0.005:
            checks.append(dict(item='Trống trước bồn cầu tới cung cánh cửa (cửa mở vào)', value_mm=mm(frd), at='cánh cửa mở trong WC', limit_mm=533, ok=mm(frd) >= 533))
    # lavabo – quét theo chiều sâu bàn đá (từ tường tới mép trước)
    lc = fx[5]['center']
    cdir = (cf[2], 0) if cf[0] == 'x' else (0, cf[2])
    cside = (cdir[1], -cdir[0])
    obs_l = {k: g for k, g in obst_c.items() if k not in ('bàn đá',)}
    for sgn in (1, -1):
        sd = (cside[0] * sgn, cside[1] * sgn)
        vals = []
        for k in range(0, 9):
            dep = 0.02 + k * 0.05
            if dep > B['D']:
                break
            if cf[0] == 'x':
                p = (cf[1] + cf[2] * dep, lc[1])
            else:
                p = (lc[0], cf[1] + cf[2] * dep)
            dd, who = ray(p, sd, obs_l)
            vals.append((dd, who, dep))
        front = vals[-1]
        mn = min(vals)
        side_name = 'phía ' + (('+x' if sd[0] > 0 else '−x') if cf[0] == 'y' else ('+y' if sd[1] > 0 else '−y'))
        checks.append(dict(item='Tim lavabo → vật cản bên (%s)' % side_name, value_mm=mm(mn[0]), at=mn[1], front_mm=mm(front[0]),
                           limit_mm=381, rec_mm=400, ok=mm(mn[0]) >= 381,
                           note=('ở mép trước bàn còn %d' % mm(front[0])) if mm(front[0]) > mm(mn[0]) + 5 else ''))
    if cf[0] == 'x':
        pf = (cbx[3] if cdir[0] > 0 else cbx[0], lc[1])
    else:
        pf = (lc[0], cbx[4] if cdir[1] > 0 else cbx[1])
    dd, who = min(ray((pf[0] + cside[0] * o, pf[1] + cside[1] * o), cdir, obs_l) for o in (-0.2, 0, 0.2))
    checks.append(dict(item='Trống trước bàn đá/lavabo', value_mm=mm(dd), at=who, limit_mm=533, rec_mm=600, ok=mm(dd) >= 533))
    if door_sweep is not None:
        cbox = box(cbx[0], cbx[1], cbx[3], cbx[4])
        mins = []
        for f in fx:
            if 'box' not in f or f['key'] in ('binh_nl', 'guong', 'pheu', 'lavabo'):
                continue
            b = f['box']
            if b[2] - zf > 2.2:
                continue
            mins.append((door_sweep.distance(box(b[0], b[1], b[3], b[4])), f['name']))
        dd_, who = min(mins)
        checks.append(dict(item='Cánh cửa quét → thiết bị gần nhất', value_mm=mm(dd_), at=who, limit_mm=50, ok=mm(dd_) >= 50))
    else:
        checks.append(dict(item='Cánh cửa', value_mm=None, at='cửa mở RA ngoài – không quét trong WC', limit_mm=50, ok=True))
    # khu tắm – R3 26/11: BỎ vách kính → khu tắm mở, cả WC ướt. Chỗ đứng tắm = sàn trống (trừ bồn cầu, bàn đá, hộp ốp,
    # khe hẹp < 300) trong ô 1 200 (dọc tường sen) × 1 200 (từ tường sen) quanh sen; đo cạnh hình vuông lớn nhất nằm lọt.
    sfx, sfv, sfn = sf
    if sfx == 'x':
        zrect = box(min(sfv, sfv + sfn * 1.20), sh['s'] - 0.60, max(sfv, sfv + sfn * 1.20), sh['s'] + 0.60)
    else:
        zrect = box(sh['s'] - 0.60, min(sfv, sfv + sfn * 1.20), sh['s'] + 0.60, max(sfv, sfv + sfn * 1.20))
    hard = [box(tbx[0], tbx[1], tbx[3], tbx[4]), box(cbx[0], cbx[1], cbx[3], cbx[4])] + [box(*b_) for b_ in c['waste'].get('boxes', [])]
    free = room_fin.difference(unary_union(hard))
    zfree = free.intersection(zrect)
    zfree = zfree.buffer(-0.15, join_style=2).buffer(0.15, join_style=2).intersection(zfree)
    hp_ = Point(head[0], head[1])
    zparts = [g for g in ([zfree] if zfree.geom_type == 'Polygon' else getattr(zfree, 'geoms', [])) if g.geom_type == 'Polygon' and g.area > 1e-4]
    z = min(zparts, key=lambda g: g.distance(hp_)) if zparts else zrect
    c['zone'] = z
    zb = z.bounds
    zw, zh = zb[2] - zb[0], zb[3] - zb[1]
    lo, hi = 0.0, 1.5
    for _ in range(30):
        mid = (lo + hi) / 2
        if z.buffer(-mid / 2, join_style=2).is_empty:
            hi = mid
        else:
            lo = mid
    # vật cản giới hạn chỗ đứng (gần bát sen nhất)
    lim_by = []
    for nm_, g_ in (('bồn cầu', hard[0]), ('bàn đá', hard[1]), ('tường/hộp', box(-5, -15, 20, 5).difference(room_fin))):
        if g_.distance(z) < 0.005:
            lim_by.append((g_.distance(hp_), nm_))
    lim_by = [n_ for _d, n_ in sorted(lim_by)]
    short_ = 762 - mm(lo)
    zbb, sub_ = box(*zb), []      # what is cut out of the bounding frame of the free zone (its m² is the NET free floor)
    for nm_, g_ in [('bồn cầu', hard[0]), ('bàn đá', hard[1])] + [('hộp ống lavabo', box(*b_)) for b_ in c['waste'].get('boxes', [])] + \
                   [('góc tường/hộp', box(-5, -15, 20, 5).difference(room_fin))]:
        if g_.intersection(zbb).area > 2e-3 and nm_ not in sub_:
            sub_.append(nm_)
    if zw * zh - z.area < 0.005:
        z_txt = '%d × %d = %s m²' % (mm(zw), mm(zh), vn(z.area))
    else:
        z_txt = 'khung %d × %d, sàn trống còn %s m² sau khi trừ %s' % (mm(zw), mm(zh), vn(z.area), ' + '.join(sub_) if sub_ else 'khe hẹp < 300')
    checks.append(dict(item='Khu tắm không vách kính – chỗ đứng trống quanh sen', value_mm=mm(lo), zone_txt=z_txt,
                       at='%s (xét ô 1 200 × 1 200 quanh sen); toàn WC là vùng ướt' % z_txt,
                       limit_mm=762, ok=short_ <= 10 and z.area >= 0.58, area=round(z.area, 3), by=lim_by,
                       note=('thiếu %d mm so với 762 – trong sai số thi công, coi như đạt; ' % short_ if 0 < short_ <= 10 else '') +
                            'không kính: nước văng ra cả WC – rèm tắm (tuỳ chọn) + chống thấm 1,8 m quanh sen'))
    # lối từ cửa tới chỗ tắm (thông thủy giữa thiết bị, không còn kính chắn)
    dfx = W['door']
    dmid = sum(dc['span']) / 2
    pd = (dfx[1] + dfx[2] * 0.30, dmid) if dfx[0] == 'x' else (dmid, dfx[1] + dfx[2] * 0.30)
    ps = (head[0], head[1])
    lo2, hi2 = 0.0, 1.2
    for _ in range(25):
        mid = (lo2 + hi2) / 2
        er = free.buffer(-mid / 2)
        comps = [g for g in ([er] if er.geom_type == 'Polygon' else getattr(er, 'geoms', [])) if g.geom_type == 'Polygon' and not g.is_empty]
        okp = False
        for g in comps:
            if g.distance(Point(pd)) <= 0.25 and g.distance(Point(ps)) <= 0.25:
                okp = True
                break
        if okp:
            lo2 = mid
        else:
            hi2 = mid
    checks.append(dict(item='Lối từ cửa tới chỗ tắm (thông thủy giữa thiết bị)', value_mm=mm(lo2), at='không còn vách kính – đi thẳng từ cửa tới sen',
                       limit_mm=500, rec_mm=600, ok=mm(lo2) >= 500))
    # hộp/lõi ống lavabo ↔ bồn cầu
    wsb = [box(*b_) for b_ in c['waste'].get('boxes', [])] + [Point(x_, y_).buffer(d_ / 2) for (x_, y_, d_, r_) in c['waste'].get('cores', [])]
    if c['waste'].get('boxes'):
        tpl = box(tbx[0], tbx[1], tbx[3], tbx[4])
        dw = min(tpl.distance(g_) for g_ in wsb)
        checks.append(dict(item='Hộp/lõi ống lavabo ↔ thân bồn cầu (ở chân)', value_mm=mm(dw), at='hộp chân tường cao 100 chạm góc sau bồn – chân 1330 thót, chờ người bán xác nhận',
                           limit_mm=20, ok=mm(dw) >= 20))
    # nước văng (không kính): bát sen ↔ bồn cầu / bàn đá
    hd0 = Point(head[0], head[1]).buffer(S['head_d'] / 2)
    sp_t = hd0.distance(hard[0])
    sp_c = hd0.distance(hard[1])
    checks.append(dict(item='Bát sen ↔ bồn cầu / bàn đá (nước văng, không kính)', value_mm=mm(min(sp_t, sp_c)),
                       at='bồn cầu %d, bàn đá %d' % (mm(sp_t), mm(sp_c)), limit_mm=None, ok=True, info=True,
                       note='thông tin – < 600 thì bồn cầu/bàn đá ướt khi tắm; rèm tắm (tuỳ chọn) nếu muốn khô'))
    # bát sen ↔ bình nóng lạnh ; bình ↔ khu tắm (độ cao)
    hd = Point(head[0], head[1]).buffer(S['head_d'] / 2)
    hbx = box(hb[0], hb[1], hb[2], hb[3])
    dd = hd.distance(hbx)
    checks.append(dict(item='Bát sen ↔ bình nóng lạnh (mặt bằng)', value_mm=mm(dd), at='bình đáy +%s, bát +%s' % (vn(hc['z'][0]), vn(S['z_head'])), limit_mm=150, ok=mm(dd) >= 150))
    ov = hbx.intersection(z).area / hbx.area if hbx.area else 0
    if ov > 0.20:
        checks.append(dict(item='Bình nóng lạnh treo trên khu tắm – đáy bình', value_mm=mm(hc['z'][0]), at='%d %% bình nằm trên khu tắm' % round(ov * 100),
                           limit_mm=1950, ok=hc['z'][0] >= 1.945, note='đáy bình đề nghị ≥ +1,95 (người đứng tắm)'))
    if 'shaft' in c:
        shb = box(*c['shaft']['rect']).buffer(FIN, join_style=2)
        gap = hbx.distance(shb) if not hbx.intersects(shb) else -hbx.intersection(shb).bounds[2] + hbx.intersection(shb).bounds[0]
        checks.append(dict(item='Bình nóng lạnh ↔ hộp gen đã ốp', value_mm=mm(gap), at='mặt bằng', limit_mm=0, ok=gap >= 0))
    # gương ↔ bình NL / ô thoáng
    gbx = fxbox('guong')
    gd = box(gbx[0], gbx[1], gbx[3], gbx[4]).distance(hbx)
    same = face_same(W[gface_key], W[hc['face']])
    txt = ('cùng tường, cách %d' % mm(gd)) if same else 'khác tường'
    if 'vent' in c and c['vent']['face'] == cn['face']:
        txt += '; ô thoáng bệ +%s ngay trên → mép gương +%s, móc +%s' % (vn(c['vent']['sill']), vn(Gm['z_c'] + 0.3), vn(hook))
    checks.append(dict(item='Gương ↔ bình nóng lạnh', value_mm=mm(gd), at=txt, limit_mm=100, ok=mm(gd) >= 100))
    # vít bắt tường ↔ ống âm tường
    worst = min([f_ for f_ in fixings if f_['nearest_mm'] is not None], key=lambda f_: f_['nearest_mm'], default=None)
    if worst:
        checks.append(dict(item='Vít bắt tường ↔ ống âm tường (gần nhất)', value_mm=worst['nearest_mm'], at='%s ↔ ống %s' % (worst['item'], worst['nearest']),
                           limit_mm=75, ok=worst['nearest_mm'] >= 75))

    # ---------------------------------------------------------------- gạch sàn 300×600 – thử 2 hướng × 4 vị trí phễu
    x0, y0, x1, y1 = fp.bounds
    verts = []
    for g in ([fp] if fp.geom_type == 'Polygon' else fp.geoms):
        verts += list(g.exterior.coords)
    Lmax = max(cheb(p, dxy) for p in verts)
    slope = min(SLOPE_MAX, math.floor(DROP_MAX_MM / (Lmax * 1000) * 100 / 0.05) * 0.05)
    slope = round(slope, 2)
    si = slope / 100.0
    door_c = (dc['val'], sum(dc['span']) / 2) if dc['axis'] == 'x' else (sum(dc['span']) / 2, dc['val'])
    Ld = cheb(door_c, dxy)

    def lvl(p):                  # mm so với ±0 (sàn WC tại tim cửa)
        return (cheb(p, dxy) - Ld) * si * 1000

    opts = []
    for orient in ('x', 'y'):
        for mode in MODES:
            if MODE_POS[mode][0] == 'mid':        # phễu nằm trong chiều dài viên: dời viên dọc cạnh dài 160…440 (bước 20)
                for uu in range(160, 441, 20):
                    opts.append(tile_option(K, fp, dxy, a, orient, mode, lvl, uu / 1000.0))
            else:
                opts.append(tile_option(K, fp, dxy, a, orient, mode, lvl))
    opts.sort(key=lambda o_: o_['score'])
    force = d.get('tile')                      # (orient, mode) ép tay nếu cần
    best = next((o_ for o_ in opts if (o_['orient'], o_['mode'], o_['u']) == tuple(force)), opts[0]) if force else opts[0]
    cells, pieces = best['cells'], best['pieces']
    orient, mode = best['orient'], best['mode']
    ox, oy = best['origin']
    n_full, nb, whole_cut = best['n_full'], best['nb'], best['whole_cut']
    tiles_net = best['tiles_net']
    tiles_buy = math.ceil(tiles_net * (1 + WASTE) - 1e-9)
    area = fp.area
    n_diag = len([c_ for c_ in cells if c_['diag']])
    tile_area = sum(p_['area_m2'] for p_ in pieces)
    sliv, small_tri = best['sliv'], best['small_tri']

    # cao độ điểm: góc + điểm đường gãy chạm tường + phễu + cửa
    spots = []
    def addspot(name, p):
        for sp in spots:
            if math.dist(sp['xy'], p) < 0.04:
                return
        spots.append(dict(name=name, xy=[r3(p[0]), r3(p[1])], rel_mm=round(lvl(p), 1)))
    addspot('tim cửa (ngạch trong)', door_c)
    addspot('phễu', dxy)
    bnd = fp.boundary
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        ln = LineString([dxy, (dxy[0] + sx * 6, dxy[1] + sy * 6)])
        it = ln.intersection(bnd)
        pts_ = [it] if it.geom_type == 'Point' else [g for g in getattr(it, 'geoms', []) if g.geom_type == 'Point']
        if pts_:
            q = min(pts_, key=lambda g: Point(dxy).distance(g))
            addspot('gãy dốc', (q.x, q.y))
    for p in verts[:-1]:
        addspot('góc', p)

    # ---------------------------------------------------------------- cao độ tuyệt đối theo mặt BTCT (các trường hợp)
    drop = max(lvl(p_) for p_ in verts) - lvl(dxy)
    drain_rel = lvl(dxy)
    H_door = H_STD - drain_rel          # lớp tổng tại cửa (mm) với lớp chuẩn
    H_door_thin = H_THIN - drain_rel
    cases = []
    if s['fl'] == 'T2':
        slab_flush = zf - H_door / 1000
        cases.append(dict(name='mặt BTCT ≤ %s (lớp cũ ≥ %d)' % (vn(slab_flush, 3), round(H_door)), slab=r3(slab_flush), zero=zf, step_mm=0))
        for old_mm in (50, 40, 30):
            slab = zf - old_mm / 1000
            z0 = max(zf, slab + H_door / 1000)
            z0t = max(zf, slab + H_door_thin / 1000)
            cases.append(dict(name='lớp cũ %d (BTCT %s)' % (old_mm, vn(slab, 3)), slab=r3(slab), zero=r3(z0), step_mm=round((z0 - zf) * 1000),
                              zero_thin=r3(z0t), step_thin_mm=round((z0t - zf) * 1000)))
        design_zero = zf
        design_note = '±0 = %s nếu mặt BTCT ≤ %s; cao hơn thì sàn WC nâng theo bảng (ngạch vát)' % (vn(zf, 3), vn(slab_flush, 3))
    else:
        slab_flush = zf - H_door / 1000
        if 'alc_strip' in c:
            st = c['alc_strip']
            lv_min = min(lvl((xx, yy)) for xx in (st['x0'], st['x1']) for yy in (y0, y1, dxy[1]) if fp.buffer(0.01).contains(Point(xx, yy)))
            need = st['top'] + (H_THINBED - lv_min) / 1000
            need = math.ceil(round(need * 1000, 6)) / 1000     # ±0 làm tròn LÊN tới mm (lớp dán ≥ 21) → ±0, bậc, ngạch ghi cùng 1 số
            cases.append(dict(name='tấm ALC x %s–%s đỉnh %s (dán mỏng 21, không cán)' % (vn(st['x0']), vn(st['x1']), vn(st['top'], 3)), slab=st['top'],
                              zero=r3(max(zf, need)), step_mm=round((max(zf, need) - zf) * 1000), governs=True))
            cases.append(dict(name='phần sê nô lấp (x < 8,10): đổ lớp lấp tới ≤ %s' % vn(zf + (max(zf, need) - zf) - H_door / 1000, 3), slab=None,
                              zero=r3(max(zf, need)), step_mm=round((max(zf, need) - zf) * 1000)))
            cases.append(dict(name='nếu hạ tấm ALC dưới WC G ≥ %d mm (hỏi KC thép)' % round((need - zf) * 1000), slab=None, zero=zf, step_mm=0))
            design_zero = r3(max(zf, need))
            design_note = 'WC G: phần cửa (x 8,10–8,80) là tấm ALC mới đỉnh +7,200 → ±0 = %s (cao hơn sàn phòng %d)' % (vn(design_zero, 3), round((design_zero - zf) * 1000))
        else:
            for slab, nm in ((7.200, 'mô hình'), (7.180, 'bóc vữa cũ 20'), (7.160, 'bóc 40')):
                z0 = max(zf, slab + H_door / 1000)
                z0t = max(zf, slab + H_door_thin / 1000)
                cases.append(dict(name='BTCT %s (%s)' % (vn(slab, 3), nm), slab=slab, zero=r3(z0), step_mm=round((z0 - zf) * 1000),
                                  zero_thin=r3(z0t), step_thin_mm=round((z0t - zf) * 1000)))
            cases.append(dict(name='mặt BTCT ≤ %s → bằng sàn phòng' % vn(slab_flush, 3), slab=r3(slab_flush), zero=zf, step_mm=0))
            design_zero = cases[0]['zero']
            design_note = 'mặt BTCT mái cũ theo mô hình +7,200 → ±0 = %s (cao hơn sàn phòng %d); đo lại sau khi bóc' % (vn(design_zero, 3), cases[0]['step_mm'])
    for sp in spots:
        sp['abs_m'] = round(design_zero + sp['rel_mm'] / 1000.0, 4)
    levels = dict(datum='±0 = mặt gạch sàn WC tại tim cửa; cao độ tuyệt đối theo mặt BTCT đo khi bóc nền', ffl=zf, design_zero=design_zero, design_note=design_note,
                  slope_pct=slope, Lmax_m=round(Lmax, 3), L_door_m=round(Ld, 3), drain_rel_mm=round(drain_rel, 1), drain_abs=round(design_zero + drain_rel / 1000, 4),
                  high_rel_mm=round(max(lvl(p_) for p_ in verts), 1), drop_max_mm=round(drop, 1),
                  screed_mm=dict(at_drain=BUILD['std']['screed'], at_high=round(BUILD['std']['screed'] + drop)),
                  build_up=dict(std=BUILD['std'], thin=BUILD['thin'], at_drain_std=H_STD, at_drain_thin=H_THIN, at_door_std=round(H_door, 1), at_door_thin=round(H_door_thin, 1)),
                  slab_max_flush=r3(slab_flush), zero_cases=cases,
                  threshold=dict(type='ngạch đá granite dày 20, vát 2 cạnh', top_rel_mm=THRESH_MM, top_abs=round(design_zero + THRESH_MM / 1000, 3),
                                 note='mặt ngạch = ±0 + %d (gờ chặn nước) và ≥ sàn phòng ngoài + 3; đáy cánh cửa ≥ mặt ngạch + 8 (cắt chân cánh)' % THRESH_MM),
                  planes={k_: dict(down=DOWN[k_]) for k_ in 'NSEW'}, spots=spots,
                  check_build_up='Lớp tại phễu: chống thấm 3 + vữa 20 + keo 8 + gạch 10 = %d (mỏng: 2 + 12 + 6 + 10 = %d) → tại cửa %d (%d)' % (H_STD, H_THIN, round(H_door), round(H_door_thin)))
    dwall = 'x' if dc['axis'] == 'x' else 'y'          # tường cửa là đường x = const (chạy theo y) hoặc y = const
    long_par = (orient == 'y') == (dwall == 'x')
    orient_txt = 'cạnh dài 600 theo phương %s (%s) – %s tường cửa' % (orient, 'ngang bản vẽ' if orient == 'x' else 'dọc bản vẽ',
                                                                    'song song' if long_par else 'vuông góc')
    tile = dict(code=TILE_CODE, name=TILE_NAME, vl=MAT_FLOOR, size_mm=[mm(best['TX']), mm(best['TY'])], orient=orient, orient_text=orient_txt,
                tile_u_mm=None if best['u'] is None else mm(best['u']), drain_search=d.get('search'),
                layout='lát thẳng hàng (không so le), ron 2', mode=mode, mode_text=MODE_TEXT[mode] if (best['u'] is None or abs(best['u'] - TL / 2) < 1e-6) else (MODE_TEXT[mode].replace(' (2 viên ghép thành ô 600×600, phễu ở tâm ô)', '').replace('đi qua góc viên cứ 2 hàng một lần', 'cắt lệch góc viên') + '; tâm phễu cách đầu viên %d dọc cạnh dài' % mm(best['u'])),
                drain_type='phễu điểm vuông 120 (CH 9) + cắt phong bì 45°',
                grid_origin=[r3(ox), r3(oy)], start_point=list(dxy),
                start_text='Bắt đầu lát từ phễu: %s; %s; tim phễu cách mép tường thô %s' % (
                    START_TEXT[mode], orient_txt, '; '.join('%s %d' % (k_, v_) for k_, v_ in drain_wall_dists(fp, dxy))),
                cells=cells, pieces=pieces,
                counts=dict(cells=len(cells), full=n_full, cut=len(cells) - n_full, diag_cells=n_diag, pieces=len(pieces),
                            slivers_lt150=len(sliv), sliver_ids=[c_['id'] for c_ in sliv], slivers_lt100=len(best['sliv100']),
                            small_triangles=len(small_tri),
                            min_cut_mm=best['min_cut'],
                            tiles_new_for_cuts=nb + len(whole_cut), tiles_net=tiles_net, waste_pct=int(WASTE * 100), tiles_buy=tiles_buy,
                            m2_buy=round(tiles_buy * TL * TS, 2), boxes_if_alone=math.ceil(tiles_buy / TILE_PER_BOX), floor_m2=round(area, 3),
                            tile_m2=round(tile_area, 4), grout_grate_m2=round(area - tile_area, 4)),
                options=[dict(orient=o_['orient'], mode=o_['mode'], u_mm=None if o_['u'] is None else mm(o_['u']), tiles_net=o_['tiles_net'], slivers_lt150=len(o_['sliv']), slivers_lt100=len(o_['sliv100']),
                              small_triangles=len(o_['small_tri']), min_cut_mm=o_['min_cut'], cut_cells=o_['n_cut'], diag_cells=o_['n_diag'],
                              score=round(o_['score'], 1), chosen=o_ is best) for o_ in opts[:12]],
                door_row=door_row(cells, dc, fp))
    zd = design_zero + drain_rel / 1000.0
    levels['plane_eq'] = {
        'E': 'z = %.4f + %.4f·(x − %.3f)  khi x − %.3f ≥ |y − (%.3f)|' % (zd, si, dxy[0], dxy[0], dxy[1]),
        'W': 'z = %.4f + %.4f·(%.3f − x)  khi %.3f − x ≥ |y − (%.3f)|' % (zd, si, dxy[0], dxy[0], dxy[1]),
        'N': 'z = %.4f + %.4f·(y − (%.3f))  khi y − (%.3f) ≥ |x − %.3f|' % (zd, si, dxy[1], dxy[1], dxy[0]),
        'S': 'z = %.4f + %.4f·((%.3f) − y)  khi (%.3f) − y ≥ |x − %.3f|' % (zd, si, dxy[1], dxy[1], dxy[0]),
        'note': 'z tuyệt đối (m) mặt gạch theo ±0 thiết kế %s; 4 mặt phẳng gãy theo 2 đường chéo 45° qua tâm phễu' % vn(design_zero, 3)}
    fx[3]['mount'] = {'mặt phễu': r3(drain_rel / 1000.0)}
    # bồn cầu trên mặt dốc
    tpoly = box(tbx[0], tbx[1], tbx[3], tbx[4])
    tz = [lvl(p_) for p_ in list(tpoly.exterior.coords)[:-1]]
    fx[0]['floor_warp_mm'] = round(max(tz) - min(tz), 1)
    fx[0]['mount']['nền dốc dưới bồn (kê phẳng)'] = '%s mm' % vn(max(tz) - min(tz), 1)

    drains = [
        dict(kind='phễu thu sàn', product='FOTARI CH 9 120×120 lõi chống mùi, cổ Ø60', ref=d['ref'], xy=list(dxy),
             proposal_xy=list(d.get('old', dxy)), shift_mm=[mm(dxy[0] - d.get('old', dxy)[0]), mm(dxy[1] - d.get('old', dxy)[1])],
             level_rel_mm=round(drain_rel, 1), level_abs=round(zd, 4)),
        dict(kind='xả bồn cầu Ø110', ref=t['core_ref'], xy=list(drain_new), proposal_xy=list(old), shift_mm=[mm(shift[0]), mm(shift[1])],
             rough_in_finished_mm=mm(ROUGH)),
        dict(kind='thoát lavabo', ref=bs['trap']['ref'], trap=c['waste']['trap'], route=c['waste']['label']),
    ]
    ceil_abs = SITE['meta']['levels']['T2_wc_ceiling'] if s['fl'] == 'T2' else SITE['meta']['levels']['T3_wc_ceiling']
    top_abs = min(ceil_abs, design_zero + WALL_TILE_H)
    wt = wall_tiles(K, c, s, fp, zf, design_zero, lvl, (head[0], head[1]), top_abs)
    wt['ceiling_abs'] = round(ceil_abs, 3)
    wt['height_rule'] = 'ốp cao %s m từ ±0 (chủ nhà 26/11)%s' % (vn(WALL_TILE_H), '' if top_abs < ceil_abs - 1e-6 else '; trần thả %s thấp hơn → ốp tới trần' % vn(ceil_abs, 3))
    out = dict(key=K, flat=s['flat'], room=s['room'], fl=s['fl'], ffl=zf, info_old=s['info'], drains=drains,
               floor_poly=poly_coords(fp), room_poly=s['poly'], fin_mm=int(FIN * 1000),
               context=context(K, c, s, ceil), fixtures=fx, rough_in=rough, checks=checks, tile=tile, wall_tile=wt, levels=levels,
               waterproof=wt.pop('_wp'), risers=risers, fixings=fixings, waste=c['waste'])
    return out


# ---------------------------------------------------------------- gạch ốp tường 300×600 nằm ngang, tới trần thả
def _iv_union(iv):
    out = []
    for a_, b_ in sorted(iv):
        if out and a_ <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], b_)
        else:
            out.append([a_, b_])
    return [tuple(x) for x in out if x[1] - x[0] > 1e-4]


def _iv_inter(A, B):
    out = []
    for a0, a1 in A:
        for b0, b1 in B:
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo > 1e-4:
                out.append((lo, hi))
    return _iv_union(out)


def _iv_minus(A, B):
    out = []
    for a0, a1 in A:
        cur = [(a0, a1)]
        for b0, b1 in B:
            nxt = []
            for c0, c1 in cur:
                if b1 <= c0 or b0 >= c1:
                    nxt.append((c0, c1))
                else:
                    if b0 > c0:
                        nxt.append((c0, b0))
                    if b1 < c1:
                        nxt.append((b1, c1))
            cur = nxt
        out += cur
    return _iv_union(out)


def _edges(g):
    """cạnh thẳng trục của đa giác: {(trục mặt, toạ độ, phía trong): [(s0, s1)]}"""
    E = {}
    for pg in ([g] if g.geom_type == 'Polygon' else list(g.geoms)):
        if pg.geom_type != 'Polygon':
            continue
        for ring in [pg.exterior] + list(pg.interiors):
            cs = list(ring.coords)
            for (xa, ya), (xb, yb) in zip(cs[:-1], cs[1:]):
                if abs(xa - xb) < 1e-6 and abs(ya - yb) > 1e-4:
                    ax_, cc, s0, s1 = 'x', xa, min(ya, yb), max(ya, yb)
                    side = 1 if pg.contains(Point(xa + 0.002, (ya + yb) / 2)) else -1
                elif abs(ya - yb) < 1e-6 and abs(xa - xb) > 1e-4:
                    ax_, cc, s0, s1 = 'y', ya, min(xa, xb), max(xa, xb)
                    side = 1 if pg.contains(Point((xa + xb) / 2, ya + 0.002)) else -1
                else:
                    continue
                E.setdefault((ax_, round(cc, 4), side), []).append((s0, s1))
    return {k: _iv_union(v) for k, v in E.items()}


def _spread(L, M_, T_, min_end=0.15):
    """gốc lưới 1 chiều trên đoạn [0, L]: bắt đầu từ đầu đoạn, hoặc chia đều 2 đầu (viên/ron ở giữa) nếu mảnh cuối < min_end"""
    best = None
    for o in (0.0, L / 2 - T_ / 2, L / 2 + G / 2):
        o = o - math.floor(o / M_) * M_ - M_ if o > 0 else o
        ends = []
        k = 0
        while o + k * M_ < L - 1e-6:
            a_, b_ = max(0.0, o + k * M_), min(L, o + k * M_ + T_)
            if b_ - a_ > 1e-4 and b_ - a_ < T_ - 1e-4:
                ends.append(b_ - a_)
            k += 1
        m_ = min(ends) if ends else T_
        if best is None or (m_ >= min_end and best[1] < min_end) or (m_ > best[1] + 0.03 and best[1] < min_end):
            best = (o, m_)
        if o == 0.0 and m_ >= min_end:
            break
    return best[0]


def wall_tiles(K, c, s, fp, zf, zero, lvl, head_xy, top_abs):
    """mọi mặt tường của sàn WC (tường, hộp gen, hộp ốp B, gờ chắn mái + xây bù, cột) từ sàn tới trần thả, trừ cửa + ô thoáng;
    gạch 300×600 nằm ngang (rộng 600 × cao 300), thẳng hàng; trả cả khối lượng chống thấm (_wp)"""
    room = Polygon(s['poly'])
    ceil_rel = top_abs - zero
    lows = []
    if 'falsewall' in c:
        fw = c['falsewall']
        lows.append(dict(g=box(*fw['rect']).intersection(room), top=fw['z'][1], tiled=False, name='hộp ốp sau bồn cầu (mặt đá +%s)' % vn(fw['z'][1])))
    if 'parapet' in c:
        pr = c['parapet']
        g = box(*pr['rect'])
        if 'infill' in pr:
            g = g.union(box(*pr['infill']))
        lows.append(dict(g=g.intersection(room), top=r3(zf + pr['top'] - zero), tiled=True,
                         name='gờ chắn mái %s%s' % (pr['ref'], ' + xây bù' if 'infill' in pr else '')))
    upper = unary_union([fp] + [lw['g'] for lw in lows])
    if 'shaft' in c:
        upper = upper.difference(box(*c['shaft']['rect']))
    lo_fin = fp.buffer(-FIN, join_style=2)
    up_fin = upper.buffer(-FIN, join_style=2)
    EL, EU = _edges(lo_fin), _edges(up_fin)
    zs_floor = []

    def floor_z(ax_, cc, s0, s1):
        pts = [(cc, s0 + (s1 - s0) * t_ / 10) if ax_ == 'x' else (s0 + (s1 - s0) * t_ / 10, cc) for t_ in range(11)]
        v_ = [lvl(p_) / 1000.0 for p_ in pts]
        zs_floor.extend(v_)
        return sum(v_) / len(v_)

    def low_at(ax_, cc, s0, s1):
        ln = LineString([(cc, s0), (cc, s1)]) if ax_ == 'x' else LineString([(s0, cc), (s1, cc)])
        for lw in lows:
            if lw['g'].buffer(FIN + 0.006, join_style=2).intersects(ln):
                return lw
        return None

    def label(ax_, cc, side, s0=None, s1=None):
        raw = cc - side * FIN
        for k_, f_ in c['walls'].items():
            if f_[0] == ax_ and abs(f_[1] - cc) < 0.006 and f_[2] == side:
                nm = None
                for w_ in s['walls']:
                    r_ = w_['across'] if w_['axis'] == ('y' if ax_ == 'x' else 'x') else None
                    if r_ and min(abs(r_[0] - raw), abs(r_[1] - raw)) < 0.006:
                        nm = w_['ref']
                        break
                if nm is None and k_ == 'par' and 'parapet' in c:
                    nm = 'gờ chắn mái ' + c['parapet']['ref']
                if nm is None and k_ == 'FW':
                    nm = 'hộp ốp sau bồn cầu'
                return k_, nm or k_
        for k_, nm in (('shaft', 'hộp gen'), ('falsewall', 'hộp ốp sau bồn cầu'), ('parapet', 'gờ chắn mái')):
            if k_ in c:
                rr = c[k_]['rect']
                cand = [rr[0], rr[2]] if ax_ == 'x' else [rr[1], rr[3]]
                if 'infill' in c[k_]:
                    cand += [c[k_]['infill'][0], c[k_]['infill'][2]] if ax_ == 'x' else [c[k_]['infill'][1], c[k_]['infill'][3]]
                if any(abs(v_ - raw) < 0.006 for v_ in cand):
                    return k_, nm
        for cl in s['columns']:
            if cl['level'].startswith('cùng tầng'):
                b_ = cl['box']
                cand = [b_[0], b_[3]] if ax_ == 'x' else [b_[1], b_[4]]
                rng = (b_[1], b_[4]) if ax_ == 'x' else (b_[0], b_[3])
                if s0 is not None and (min(s1, rng[1]) - max(s0, rng[0]) < 0.004):
                    continue
                if any(abs(v_ - raw) < 0.006 for v_ in cand):
                    return 'cột', 'cột ' + cl['ref']
        return '%s=%s' % (ax_, vn(raw, 3)), 'mặt %s = %s' % (ax_, vn(raw, 3))

    # lỗ mở: cửa (tới đầu cửa) + ô thoáng/cửa sổ
    ops = []
    dc = c['door']
    dr = s['doors'][0]
    head_aff = (dr.get('wall_opening') or {}).get('head_aff', dr.get('head_aff', 2.2))
    ops.append(dict(id=dr['ref'], kind='cửa', axis=dc['axis'], at=dc['val'], s=tuple(sorted(dc['span'])), z=(-0.1, zf + head_aff - zero), t=0.0))
    for wn in s['windows']:
        b_ = wn['box']
        ax_ = 'x' if (b_[3] - b_[0]) < (b_[4] - b_[1]) else 'y'
        at_ = (b_[0] + b_[3]) / 2 if ax_ == 'x' else (b_[1] + b_[4]) / 2
        sv = (b_[1], b_[4]) if ax_ == 'x' else (b_[0], b_[3])
        t_ = next((w_['t_mm'] / 1000.0 for w_ in s['walls'] if w_['ref'] == wn.get('wall')), 0.15)
        ops.append(dict(id=wn['ref'], kind='ô thoáng', axis=ax_, at=at_, s=sv, z=(b_[2] - zero, b_[5] - zero), t=t_))

    faces, cuts = [], []
    n_full = 0
    z_base = None
    keys = set(EL) | set(EU)
    segs = []
    for key in sorted(keys, key=lambda k_: (k_[0], k_[1], k_[2])):
        ax_, cc, side = key
        Lv, Uv = EL.get(key, []), EU.get(key, [])
        for kind, ivs in (('full', _iv_inter(Lv, Uv)), ('dưới', _iv_minus(Lv, Uv)), ('trên', _iv_minus(Uv, Lv))):
            for s0, s1 in ivs:
                if s1 - s0 < 0.005:
                    continue
                lw = low_at(ax_, cc, s0, s1) if kind != 'full' else None
                fz = floor_z(ax_, cc, s0, s1)
                if kind == 'full':
                    z0, z1 = fz, ceil_rel
                elif kind == 'dưới':
                    z0, z1 = fz, (lw['top'] if lw else ceil_rel)
                else:
                    z0, z1 = (lw['top'] if lw else fz), ceil_rel
                segs.append((ax_, cc, side, s0, s1, z0, z1, kind, lw))
    z_base = min(zs_floor) if zs_floor else 0.0
    MXw, MZw = TL + G, TS + G
    extras = []
    for (ax_, cc, side, s0, s1, z0, z1, kind, lw) in segs:
        L = s1 - s0
        fk, nm = label(ax_, cc, side, s0, s1)
        fg = box(s0, z0, s1, z1)
        op_area = 0.0
        op_ids = []
        for op in ops:
            if op['axis'] != ax_ or abs((op['at'] - cc)) > (0.03 if op['kind'] == 'cửa' else op['t'] + 0.05):
                continue
            og = box(op['s'][0], op['z'][0], op['s'][1], op['z'][1])
            it = fg.intersection(og)
            if it.area > 1e-6:
                op_area += it.area
                op_ids.append(op['id'])
                fg = fg.difference(og)
                if op['kind'] != 'cửa':        # má ô thoáng ốp gạch (từ mặt tường tới khung ở giữa tường)
                    ib = it.bounds
                    dep = op['t'] / 2 + FIN
                    for (lw_, hw_) in ((ib[2] - ib[0], dep), (ib[2] - ib[0], dep), (ib[3] - ib[1], dep), (ib[3] - ib[1], dep)):
                        extras.append(dict(item='má %s' % op['id'], area_m2=round(lw_ * hw_, 4)))
                        cuts.append((min(lw_, TL), hw_))
        # lưới: cột theo chiều dài (chia đều 2 đầu nếu mảnh cuối < 150), hàng theo cao độ chung của WC (từ điểm sàn thấp nhất)
        o = _spread(L, MXw, TL)
        r0 = z_base
        k = 0
        while s0 + o + k * MXw < s1 - 1e-6:
            ta, tb_ = s0 + o + k * MXw, s0 + o + k * MXw + TL
            j = math.floor((z0 - r0) / MZw)
            while r0 + j * MZw < z1 - 1e-6:
                za, zb_ = r0 + j * MZw, r0 + j * MZw + TS
                q = fg.intersection(box(ta, za, tb_, zb_))
                if q.area > 1e-6:
                    if abs(q.area - TL * TS) < 1e-6:
                        n_full += 1
                    else:
                        qb = q.bounds
                        cuts.append((qb[2] - qb[0], qb[3] - qb[1]))
                j += 1
            k += 1
        faces.append(dict(face=fk, name=nm, part={'full': 'sàn → trần', 'dưới': 'sàn → đỉnh ' + (lw['name'] if lw else ''), 'trên': 'trên ' + (lw['name'] if lw else '') + ' → trần'}[kind],
                          axis=ax_, at=r3(cc), s0=r3(s0), s1=r3(s1), len_m=round(L, 3), z0=r3(z0), z1=r3(z1), h_m=round(z1 - z0, 3),
                          area_m2=round(fg.area, 3), openings_m2=round(op_area, 3), openings=op_ids))
    # mặt đỉnh gờ chắn mái (ốp dốc vào phòng) – mặt hộp ốp B là đá, không ốp gạch
    for lw in lows:
        if not lw['tiled']:
            continue
        tg = up_fin.difference(lo_fin).intersection(lw['g'].buffer(FIN + 0.001, join_style=2))
        if tg.area > 1e-5:
            b_ = tg.bounds
            ln_, dp_ = max(b_[2] - b_[0], b_[3] - b_[1]), min(b_[2] - b_[0], b_[3] - b_[1])
            extras.append(dict(item='mặt đỉnh ' + lw['name'] + ' (dốc ≥ 5 % vào phòng)', area_m2=round(tg.area, 4)))
            nseg = math.ceil(ln_ / TL - 1e-6)
            for i_ in range(nseg):
                cuts.append((min(TL, ln_ - i_ * MXw), dp_))
    for bx_ in c['waste'].get('boxes', []):        # hộp ốp chân tường ống lavabo (E): mặt + đỉnh cao 100
        ln_ = max(bx_[2] - bx_[0], bx_[3] - bx_[1])
        extras.append(dict(item='hộp ốp chân tường ống lavabo (mặt + đỉnh)', area_m2=round(2 * ln_ * 0.10, 4)))
        for i_ in range(math.ceil(ln_ / TL - 1e-6)):
            cuts.append((min(TL, ln_ - i_ * MXw), 0.10))
            cuts.append((min(TL, ln_ - i_ * MXw), 0.10))
    area_faces = sum(f_['area_m2'] for f_ in faces)
    area_ex = sum(e_['area_m2'] for e_ in extras)
    area = area_faces + area_ex
    nb, _ = pack([(max(0.0, w_), max(0.0, h_)) for (w_, h_) in cuts])
    net = n_full + nb
    buy = math.ceil(net * (1 + WASTE) - 1e-9)
    top_piece = (ceil_rel - z_base) - math.floor((ceil_rel - z_base) / MZw) * MZw
    # chống thấm (không kính → cả WC ướt): sàn + chân tường 300 + tường trong bán kính 1 m quanh bát sen tới 1,8 m + đỉnh gờ
    hp_ = Point(head_xy)
    circ = hp_.buffer(WP_R, resolution=64)
    wp_low = wp_sh = 0.0
    for (ax_, cc, side, s0, s1, z0, z1, kind, lw) in segs:
        L = s1 - s0
        ln = LineString([(cc, s0), (cc, s1)]) if ax_ == 'x' else LineString([(s0, cc), (s1, cc)])
        door_w = 0.0
        if ax_ == dc['axis'] and abs(dc['val'] - cc) < 0.03:
            door_w = max(0.0, min(s1, max(dc['span'])) - max(s0, min(dc['span'])))
        wp_low += max(0.0, L - door_w) * max(0.0, min(z1, WP_LOW) - z0)
        lin = ln.intersection(circ).length
        wp_sh += max(0.0, lin - door_w) * max(0.0, min(z1, WP_SHOWER) - max(z0, WP_LOW))
    wp_top = sum(e_['area_m2'] for e_ in extras if e_['item'].startswith('mặt đỉnh'))
    wp = dict(floor_m2=round(fp.area, 2), walls_300_m2=round(wp_low, 2), shower_1800_m2=round(wp_sh, 2), tops_m2=round(wp_top, 2),
              total_m2=round(fp.area + wp_low + wp_sh + wp_top, 2),
              note='không vách kính → cả WC là vùng ướt: chống thấm toàn sàn + mọi chân tường cao 300 + tường trong bán kính 1 m quanh bát sen cao 1,8 m'
                   + (' + mặt/đỉnh gờ chắn mái' if wp_top else '') + '; góc tường–sàn dán băng cản nước, cổ ống xuyên sàn/tường bọc mặt bích')
    return dict(code=TILE_CODE, name=TILE_NAME, vl=MAT_WALL, orient='ngang 600×300', layout='nằm ngang (rộng 600 × cao 300), thẳng hàng (không so le), ron 2 mm',
                top_abs=round(top_abs, 3), height_m=round(ceil_rel, 3), height_above_ffl_m=round(top_abs - zf, 3),
                row_base_rel_mm=round(z_base * 1000, 1), top_row_mm=round(top_piece * 1000),
                faces=faces, extras=extras, faces_m2=round(area_faces, 2), extras_m2=round(area_ex, 2), area_m2=round(area, 2),
                openings_m2=round(sum(f_['openings_m2'] for f_ in faces), 2), tiles_area=math.ceil(area / (TL * TS) - 1e-9),
                tiles_full=n_full, cut_pieces=len(cuts), tiles_for_cuts=nb, tiles_net=net,
                cut_allow_pct=round((net * TL * TS / area - 1) * 100, 1) if area else 0, waste_pct=int(WASTE * 100), tiles_buy=buy,
                m2_buy=round(buy * TL * TS, 2), boxes_if_alone=math.ceil(buy / TILE_PER_BOX),
                cuts_mm=[[mm(w_), mm(h_)] for (w_, h_) in cuts],
                note='ốp từ sàn (hàng dưới từ điểm sàn thấp nhất %s mm, cắt theo dốc) tới %s (hàng trên cùng cắt %d mm; trên đó sơn chống ẩm tới trần nếu trần cao hơn); '
                     'trừ cửa tới đầu cửa và ô thoáng; ốp cả mặt hộp gen, hộp ốp, gờ chắn mái, má ô thoáng' % (
                         ('%+.0f' % (z_base * 1000)).replace('-', '−'), vn(top_abs, 3), round(top_piece * 1000)),
                _wp=wp)


def drain_wall_dists(fp, d):
    b = fp.bounds
    return [('trái(x−)', mm(d[0] - b[0])), ('phải(x+)', mm(b[2] - d[0])), ('dưới(y−)', mm(d[1] - b[1])), ('trên(y+)', mm(b[3] - d[1]))]


def door_row(cells, dc, fp):
    seg = LineString([(dc['val'], dc['span'][0]), (dc['val'], dc['span'][1])]) if dc['axis'] == 'x' else LineString([(dc['span'][0], dc['val']), (dc['span'][1], dc['val'])])
    return [dict(id=c_['id'], w_mm=c_['w_mm'], h_mm=c_['h_mm'], kind=c_['kind']) for c_ in cells if Polygon(c_['poly']).buffer(1e-4).intersects(seg)]


def context(K, c, s, ceil):
    """hình học phụ để vẽ: tường, cột, cửa, kính, hộp gen, gờ chắn mái, ô thoáng, điểm MEP"""
    walls = []
    for w in s['walls']:
        if w['kind'] in ('kính cường lực',):
            continue
        if w['axis'] == 'x':
            r = [w['run'][0], w['across'][0], w['run'][1], w['across'][1]]
        else:
            r = [w['across'][0], w['run'][0], w['across'][1], w['run'][1]]
        ops = []
        for o in w['openings']:
            if o['cls'] == 'D':
                ops.append(dict(id=o['id'], s=o['s'], cls='D'))
            elif o['in_room_span'] > 0:
                ops.append(dict(id=o['id'], s=o['s'], cls=o['cls'], sill=o['sill_aff'], head=o['head_aff']))
        walls.append(dict(ref=w['ref'], kind=w['kind'], rect=[r3(v) for v in r], axis=w['axis'], openings=ops, t_mm=w['t_mm']))
    cols = [dict(ref=cl['ref'], box=cl['box'][:2] + cl['box'][3:5]) for cl in s['columns'] if cl['level'].startswith('cùng tầng')]
    dr = s['doors'][0]
    door = dict(ref=dr['ref'], hinge=dr['hinge'], leaf=dr['leaf_len_mm'], closed_dir=dr['closed_dir'], open_dir=dr['open_dir'],
                opens=dr['opens'], nominal=dr['nominal_mm'], arc=dr.get('swing_arc_poly'))
    gtop = {g_['ref']: round(g_['z'][1] - g_['z'][0], 2) for g_ in s['fixtures_now'] if g_.get('type') == 'glass_screen'}
    ctx = dict(walls=walls, columns=cols, door=door, glass=c['glass'], glass_ref=c.get('glass_ref', []),
               glass_h=[gtop.get(r_, 2.0) for r_ in c.get('glass_ref', [])], faces={k: list(v) for k, v in c['walls'].items()},
               elev=c['elev'], ceiling=round(ceil, 3))
    for k in ('shaft', 'parapet', 'falsewall', 'vent', 'glass_door', 'glass_old', 'glass_removed', 'alc_strip'):
        if k in c:
            ctx[k] = c[k]
    ctx['zone'] = poly_coords(c['zone'])
    ctx['windows'] = [dict(ref=wn['ref'], box=wn['box'], sill=wn['sill_aff']) for wn in s['windows']]
    return ctx


# ---------------------------------------------------------------- danh sách đổi MEP / 3D (theo kết quả tính)
def pipes_from(xy, types=('ong_thoat_xi', 'ong_thoat_rua')):
    out = []
    for it in THOAT:
        if it.get('kind') == 'pipe' and it.get('type') in types and it.get('pts'):
            p0 = it['pts'][0]
            if math.dist(p0[:2], xy) < 0.02:
                out.append(it)
    return out


def item_by_id(i_):
    for it in THOAT:
        if it.get('id') == i_:
            return it


MODE_SHORT = {'corner': 'phễu ở góc 4 viên', 'edge_long': 'phễu giữa mạch cạnh dài 2 viên', 'edge_short': 'phễu giữa mạch cạnh ngắn 2 viên',
              'center': 'phễu ở giữa 1 viên (khoét lỗ)'}


def mep_changes(W):
    ch = []

    def stp(k):        # bậc sàn WC so với sàn phòng (mm) – cùng cách làm tròn với levels.zero_cases / thẻ 3D
        return round((W[k]['levels']['design_zero'] - W[k]['levels']['ffl']) * 1000)

    def add(wc, item, frm, to, why, kind='MEP'):
        ch.append(dict(wc=wc, kind=kind, item=item, frm=frm, to=to, why=why))
    for K, w in W.items():
        r = w['rough_in']
        if r['shift_mm'] != [0, 0]:
            pp = pipes_from(r['core_old'], ('ong_thoat_xi',))
            add(K, 'Lõi xả bồn cầu %s%s' % (r['core_ref'], (' + điểm đầu ống ' + ', '.join('%s %s' % (p_['ref'], p_['id']) for p_ in pp)) if pp else ''),
                vxy(r['core_old']), vxy(r['core_new']),
                'tâm xả 310 tới mặt ốp 20 (còn ≥ 300 nếu ốp tới 30); hiện %d' % r['rough_in_finished_mm'] +
                {'A': '; tim bồn cầu cách đều hộp K2 (300) và tường T2-W05a (395); dời về nam cũng giúp điểm nối XI-A xa chân ống rơi K2',
                 'D': '; né hộp S-AD'}.get(K, ''))
        d = CFG[K]['drain']
        if 'old' in d:
            core = item_by_id(d['core_id'])
            pp = pipes_from(d['old'], ('ong_thoat_rua',))
            add(K, 'Phễu thu %s + lõi %s%s' % (d['ref'].split(' / ')[0], core['ref'] if core else '', (' + điểm đầu ống ' + ', '.join('%s %s' % (p_['ref'], p_['id']) for p_ in pp)) if pp else ''),
                vxy(d['old']), vxy(d['xy']), 'R3 26/11 gạch 300×600: %s – mảnh nhỏ nhất %d, không mảnh < 100 (R2 đặt %s cho gạch 600; chưa khoan → khoan theo toạ độ mới)' % (
                    MODE_SHORT[w['tile']['mode']], w['tile']['counts']['min_cut_mm'], vxy(d.get('xy_r2', d['xy']))))
        sh = [f for f in w['fixtures'] if f['key'] == 'sen_cay'][0]
        o = sh['old']
        if o['cc_mm'] != 150 or not o['hot_left']:
            ax = CFG[K]['walls'][CFG[K]['shower']['face']][0]
            si_ = 1 if ax == 'x' else 0
            why = []
            if o['cc_mm'] != 150:
                why.append('tâm %d → 150 (củ sen cây)' % o['cc_mm'])
            if not o['hot_left']:
                why.append('nóng đang bên PHẢI khi nhìn vào tường → đảo')
            add(K, 'Đầu chờ củ sen ' + CFG[K]['shower']['ref'], 'lạnh %s / nóng %s' % (vn(o['cold']), vn(o['hot'])),
                'nóng %s / lạnh %s, +1,10' % (vn(sh['outlets']['hot'][si_], 3), vn(sh['outlets']['cold'][si_], 3)), '; '.join(why))
        cb = [f for f in w['fixtures'] if f['key'] == 'ban_da'][0]['basin_outlets']
        if cb['change'] or not cb['mep_hot_left']:
            si_ = 1 if CFG[K]['walls'][cb['face']][0] == 'x' else 0
            add(K, 'Đầu chờ lavabo %s / %s' % (cb['mep']['cold']['id'], cb['mep']['hot']['id']),
                'lạnh %s / nóng %s' % (vn(cb['mep']['cold']['s']), vn(cb['mep']['hot']['s'])),
                'nóng %s / lạnh %s, +0,55; ống đi đứng thẳng từ trần' % (vn(cb['hot'][si_], 3), vn(cb['cold'][si_], 3)),
                '; '.join(x for x in ['tâm chậu ±100 → móc gương ở giữa cách ống 100'] + ([] if cb['mep_hot_left'] else ['nóng đang bên PHẢI → đảo']) +
                          (['bàn đá dời → chậu ở x 1,55'] if K == 'D' else []) + (['bàn đá dời −30 → chậu ở y −7,81'] if K == 'E' else []) if x))
        v = [f for f in w['fixtures'] if f['key'] == 'van_t'][0]
        if v['status'] == 'dời van':
            add(K, 'Van T bồn cầu + vòi xịt ' + CFG[K]['valve']['ref'], vxy(CFG[K]['valve']['old'], 2), vxy(v['point'][:2], 2) + ' +0,20',
                {'A': 'sang tường T2-W05a (tay phải người ngồi), ống không đi trong tường sau → chân máng khăn không khoan trúng ống',
                 'E': 'tay phải người ngồi; móc vòi xịt y −8,20 cách ống 120'}.get(K, 'tay phải người ngồi'))
    add('A, D, E, G', 'Đầu chờ củ sen (cả 4 WC)', 'ống đứng xuống thẳng tại ±75', 'xuống lệch ±150 tới +1,30 rồi bẻ vào ±75',
        'giá đỡ đỉnh cần sen (+2,25) bắt vít đúng tim – không trúng ống')
    for K, ids, extra in (('A', 'dx-cap-56 / dx-cap-60', ''), ('D', 'dx-cap-102 / dx-cap-108', ''), ('G', 'dx-cap-139 / dx-cap-143', '; bình rộng ≤ 440, tâm x 7,19 (không chạm hộp K3 đã ốp)')):
        add(K, 'Đầu chờ bình nóng lạnh ' + ids, '+1,76 (đáy bình +1,80)', '+1,60' + extra, 'chừa ≥ 200 dưới đáy bình cho van an toàn + rắc co')
    add('E', 'Bình nóng lạnh dx-cap-128', 'đáy +1,80 (trên khu tắm)', 'đáy +1,95, đỉnh +2,45', 'người đứng tắm cạnh phễu không chạm bình (trần +2,60)')
    # thoát lavabo / xi phông / nước ngưng
    add('A', 'Ống lavabo RUA-A-LAV-S dx-thoat-14 (đoạn 170 mm trong lớp cán khu tắm)', 'đỉnh ống +0,061 so với ±0', 'giữ tuyến nếu mặt BTCT dải x 1,50–1,60, y −3,89…−4,10 ≤ ±0 − 85',
        'ống Ø42 + phủ cần ≥ 71 mm lớp sàn; nếu BTCT cao hơn: (a) bệ góc khu tắm 160×200 cao 70 che ống, (b) ống Ø34, (c) nâng sàn WC A – MEP + chủ nhà chọn khi bóc nền')
    add('D', 'Ống lavabo RUA-D-LAV-S dx-thoat-29', 'ngang 330 trên sàn (trong tủ cũ)', 'bỏ đoạn ngang: chậu dời tới x 1,55, xi phông xuống thẳng LK3-03',
        'bàn đá treo hở gầm, lớp cán 33–38 không chôn được Ø42; dầm D3/1 cấm khoan dưới chậu cũ')
    add('E', 'Ống lavabo RUA-E-LAV-S dx-thoat-36 + lõi LK3-09 (dx-thoat-117)', 'lõi (6,40; −8,40) chồng bồn cầu 10 mm', 'lõi (6,60; −8,385) quét thép trước; hộp ốp chân tường 100×100 x 6,56–6,66, y −7,75…−8,42',
        'tránh dải cấm M-D7 (y > −8,35) và thân bồn cầu; chân bồn 1330 thót phía sau – hỏi người bán; phương án khác: hộp ốp 80 sau bồn cầu, lõi về (6,60; −8,86), lõi xả bồn cầu x 6,25')
    add('G', 'Ống lavabo RUA-G-LAV-S dx-thoat-43 / lõi LK3-16', 'ngang trên sàn trong tủ cũ, xuyên sàn ở góc hộp K3', 'xi phông xuống sàn tại (7,85; −9,62) (tây dầm D5), Ø42 đi trong lớp lấp sê nô tới LK3-16 (giữ) hoặc LK3-16 vào trong hộp K3 (7,58; −9,78)',
        'bàn đá hở gầm; không ống chạy nổi trên sàn')
    add('A, D, E', 'Xi phông lavabo (dx-thoat-80/83/84)', 'XLB-55 của combo (không có cổ phụ)', 'xi phông chai inox có cổ phụ Ø21/Ø27: A, E ra tường; D ra sàn thẳng',
        'nhận nước ngưng điều hòa theo MEP; cao độ +0,45')
    add('G', 'Xi phông lavabo dx-thoat-85', 'XLB-55 ra tường', 'XLB-55 + ống mềm ra sàn (7,85; −9,62)', 'G không nhận nước ngưng')
    add('A, D, E', 'Đoạn cuối ống nước ngưng (dx-dh-66 / 78 / 82)', 'đi chéo/ngang hở dưới bàn đá', 'xuống âm tường ngay sau xi phông rồi vào cổ phụ +0,50: D âm vách T3-W10 x 1,33; A, E sát mặt tường dưới bàn đá / tủ lavabo',
        'bàn đá treo hở gầm – ống phải gọn/âm')
    add('D', 'Công tắc + ổ cắm WC D dx-dien-291/292', 'y −4,42 (cách khuôn cửa 70)', 'y −4,47', 'mặt công tắc không đè nẹp khuôn cửa')
    add('G', 'Công tắc WC G dx-dien-348/349 + ổ cắm dx-dien-352', 'trên vách cửa trong WC, dưới máng khăn', 'công tắc ra mặt phòng khách G cạnh khuôn cửa (8,90; −9,20) +1,25/+1,45; ổ cắm IP44 lên tường A x 8,47 +1,25',
        'khăn treo trên máng không che công tắc/ổ cắm')
    add('A', 'Hộp gen HG-K2-T2 (dx-thoat-132)', 'y −4,24…−3,99', 'y −4,24…−3,89 (sát tường T2-W07a)', 'bỏ khe 100 mm sau hộp – không lát/lau được; mặt bằng gạch A dựa trên phương án này')
    add('A', 'Ô thoáng OT-A-WC (3D)', 'y −4,70…−4,10 (hộp gen che 140)', 'y −4,70…−4,25 (rộng 450)', 'hộp HG-K2-T2 cao tới trần chiếm y −4,24…−4,10; quạt dx-dien-194 (y −4,40) vẫn lọt', kind='3D')
    for K_, frm_ in (('A', 'kính T2-G04 x 1,65, y −4,41…−3,91'),
                     ('D', 'kính KT-WC-D x 0,95 (R2: rút còn 200)'), ('E', 'kính KT-WC-E y −9,00 (x 5,96–6,64)'),
                     ('G', 'kính KT-WC-G x 7,50 (R2: cửa kính mở 600 + phụ kiện)')):
        add(K_, 'Bỏ vách kính tắm (3D)', frm_, 'không kính (bỏ cả kính R2/cửa kính mới); rèm tắm tuỳ chọn – không vẽ', 'chủ nhà 26/11 "bỏ kính" – khu tắm mở, cả WC ướt', kind='3D')
    add('G', 'Xây bù chân tường trục A (mới)', 'x 8,10–8,80: mặt ALC −9,875 (gờ cũ đã phá)', 'xây bù 75 mm tới −9,80, cao +1,00', 'bàn đá G tựa phẳng; sàn chữ nhật', kind='3D')
    add('D, E, G', 'Cao độ sàn WC T3 (new_concept T3_WC_floor_finish +7,2 "không nâng sàn")', '±0 = +7,200', 'D/E: ±0 ≈ BTCT + %d / %d (BTCT +7,200 → +%s / +%s); G: ±0 = ALC +7,200 + %d = +%s' % (
            stp('D'), stp('E'), vn(W['D']['levels']['design_zero'], 3), vn(W['E']['levels']['design_zero'], 3), stp('G'), vn(W['G']['levels']['design_zero'], 3)),
        'lớp chống thấm + cán dốc + gạch tối thiểu 41 tại phễu; đo mặt BTCT sau khi bóc rồi chốt – bậc cửa ngạch vát', kind='cao độ')
    add('A', 'Cao độ sàn WC T2', '±0 = +3,600', 'giữ +3,600 nếu mặt BTCT ≤ %s; cao hơn thì nâng sàn WC theo bảng trên bản vẽ' % ('+' + vn(W['A']['levels']['slab_max_flush'], 3)),
        'lớp cũ HS2023 30–50 mm – đo khi bóc nền', kind='cao độ')
    add('A, D, E, G', 'Cánh cửa WC', 'đáy cánh = sàn +0,01', 'đáy cánh ≥ mặt ngạch + 8 (cắt chân cánh)', 'ngạch đá +10 chặn nước', kind='3D')
    add('A, D, E, G', 'Ghi chú sàn WC trong room info', 'gạch 300×300 chống trơn (R2: 60415 600×600)', 'gạch terrazzo trắng 30×60 porcelain mờ lát sàn + ốp tường cao 2,7 m (T3 tới trần), phễu CH 9, dốc phong bì 1,15–1,5 %, không vách kính',
        'chủ nhà 26/11 "ốp tường + nền nhà vệ sinh + bỏ kính"', kind='3D')
    add('A, D, E, G', 'Gạch ốp tường WC (3D, chế độ Vật liệu)', 'gach_wc_tuong_300x600 (giữ chỗ)', 'gach_terrazzo_tuong_3060 nằm ngang, cao 2,7 m từ sàn WC (T3: tới trần +9,800)',
        'chủ nhà 26/11 chọn gạch theo ảnh', kind='3D')
    add('A, D, E, G', 'Gạch sàn WC (3D)', 'wc_tile_60415 600×600', 'wc_tile_terrazzo / gach_terrazzo_san_3060 300×600 theo tile.pieces R3/R4', 'chủ nhà 26/11', kind='3D')
    for K_, k_ in KEPT.items():       # R4: WC giữ nguyên – không đổi gì trong WC; chỉ ghi để MEP rà lại đề xuất 24/11
        add(K_, 'WC %s (%s) – GIỮ NGUYÊN, WC cũ dùng lại' % (K_, k_['room']), 'R3: FOTARI + gạch terrazzo + hộp ốp sau bồn cầu + dời lõi xả/phễu/đầu chờ + bỏ kính G08a/G08b + nâng bình NL',
            'không lát/ốp, không thiết bị mới; giữ ' + '; '.join(k_['keeps']) + ''.join(' | CHỜ MEP: ' + p_ for p_ in k_.get('pending', [])),
            k_['owner'] + '. ' + k_['mep_note'], kind='giữ nguyên')
    return ch


NOTES = {      # {zone} {tile} {wall} {sp} {path} {lr} {slope} {step} được điền sau khi tính (fill_notes)
 'A': [
  'Giữ vị trí thiết bị chính theo mô hình/MEP: bồn cầu lưng tường sau, khu tắm giữa, lavabo gần cửa, bình NL trên tường chung A/B.',
  'Bồn cầu: tim dời y −4,42 → −4,56 để cách đều hộp K2 (300) và tường T2-W05a (395); lõi xả (0,48; −4,56) = tâm xả 310 tới mặt ốp. Hộp K2 chạy dọc két + nửa sau bệ (tới x 0,62).',
  'Van T sang tường T2-W05a x 0,25 (tay phải người ngồi), móc vòi xịt x 0,62 +0,70; ống van T không còn trong tường sau → máng khăn khoan an toàn.',
  'Bàn đá 700 x 1,725–2,425 (tâm chậu x 2,075), giữ như R2.',
  'Ống lavabo MEP (Ø42) ra khỏi tường ở x 1,55 rồi chạy 170 mm trong lớp cán khu tắm tới lõi LK2-03 → cần mặt BTCT dải đó ≤ ±0 − 85; đo khi bóc nền (xem bảng cao độ).',
  'Bỏ kính T2-G04 (chủ nhà 26/11): khu tắm mở, cả WC ướt; chỗ đứng tắm {zone}; {sp} – nước văng sang bồn cầu, rèm tắm tuỳ chọn.',
  'Máng khăn trên két y −4,87…−4,27, dưới ô thoáng; ô thoáng OT-A-WC đề nghị thu về y −4,70…−4,25 vì hộp K2 che 140.',
  '{tile} Chỉ đúng khi hộp K2 kéo sát tường T2-W07a (nếu không: dải 100 sau hộp).',
  '{wall}'],
 'B': [          # R4: WC B giữ nguyên (KEPT) – không dựng; giữ lại để tham khảo nếu chủ nhà đổi ý
  'Giữ lõi LK2-07 (khoan mở rộng đúng lỗ phễu WC3 cũ BIT-28) → xây HỘP ỐP sau bồn cầu dày 70 (+ốp 20) cao 1,00, mặt đá làm kệ → tâm xả 310. Phương án khác: dời lõi (1,40; −9,53) bỏ hộp ốp – lõi mới chồng mép lỗ cũ, ống xả dưới sàn cách C-A-RUA ≈ 10.',
  'Bồn cầu tim x 1,39: {lr}.',
  'Van T x 1,66 trên mặt hộp ốp (tay phải), ống xuống tường A tại x 1,40 rồi đi trong hộp; móc vòi xịt tường cửa y −9,25 +0,70.',
  'Bàn đá 700 trên tường sau y −8,77…−8,07 (tâm chậu −8,42 cách tường PN B 400); khe 50 tới tường bắc: chèn đá cùng mặt bàn.',
  'Gương tâm +1,48 (dưới ô thoáng bệ +1,95), móc treo +1,90.',
  'Bỏ kính T2-G08a + T2-G08b (chủ nhà 26/11): khu tắm mở, chỗ đứng tắm {zone}; {sp}.',
  'Bình NL trên khu tắm → đề nghị nâng đáy +2,00, IPX4.',
  '{tile}',
  '{wall}'],
 'D': [
  'Bồn cầu: tim x 0,62, lõi xả (0,62; −4,62) = tâm xả 310 tới mặt ốp, né hộp S-AD. Tay trái tới gờ chắn mái 400.',
  'Bàn đá dời 325 về phía bồn cầu (x 1,20–1,90): chậu nằm ĐÚNG trên lõi LK3-03 → xi phông xuống thẳng, không ống chạy trên sàn (lớp cán 33–38 không chôn được Ø42, dầm D3/1 cấm khoan dưới chỗ cũ). Ke phía đông bắt vào cột thép C5. (26/11: chủ nhà chọn tủ lavabo treo 80×47 thay bàn đá + chậu + gương – xem 3D.)',
  'Trống trước bồn cầu 545 tới củ sen đối diện (đạt 533, dưới 600 khuyến nghị) → WC D cần bồn cầu sâu ≤ 660 (1330 = 650).',
  'Bỏ kính KT-WC-D (chủ nhà 26/11): chỗ đứng tắm {zone} – bồn cầu chặn; {sp} → nước văng vào bồn cầu, nên có rèm tắm.',
  'Đầu chờ sen tâm 160 → 150 và đảo nóng/lạnh. Móc vòi xịt x 1,00 (cách ống van T 140).',
  'Gờ chắn mái cũ T3-P01 trong khu tắm: chống thấm lên ≥ 1,8 m, mặt gờ ốp dốc ≥ 5 % vào phòng, khe gạch/ALC dán lưới.',
  'Bàn đá trên vách chung D|E (ALC): nở hoá chất từ phía WC D + ke vào C5 – không bu lông xuyên sang E.',
  'Cửa gỗ cũ cu_1 mở vào – nên thay cửa nhựa/nhôm chịu nước, cắt chân cánh ≥ ngạch + 8; thêm chặn cửa sàn ≈ (1,75; −3,62) để tay nắm không đập gạch.',
  '{tile}',
  '{wall}'],
 'E': [
  'Bồn cầu giữ tim y −8,60; lõi xả x 6,31 → 6,33 (tâm xả 310 tới mặt ốp).',
  'Bàn đá dời −30 (y −8,16…−7,46) để không chạm ống nước ngưng nổi ở góc (6,58; −7,42). Bắt bu lông xuyên M10 + bản đệm 100×100×6 phía phòng server tại y −8,06 / −7,60 (tủ TĐ-C ở y −7,45…−6,95, +1,25 trở lên – cách ≥ 150). (26/11: chủ nhà chọn tủ lavabo treo 60×47 thay bàn đá + chậu + gương – xem 3D.)',
  'Ống lavabo: hộp ốp chân tường 100×100 x 6,56–6,66 tới lõi LK3-09 dời (6,60; −8,385) – sát góc sau bồn cầu, chờ người bán xác nhận chân 1330 lọt; hộp ốp cùng gạch terrazzo.',
  'Van T y −8,32 (tay phải người ngồi), móc vòi xịt y −8,20 +0,75 (cách ống 120).',
  'Đầu chờ sen tâm 120 → 150, đảo nóng/lạnh (nóng y −9,285).',
  'Bỏ kính KT-WC-E (chủ nhà 26/11): chỗ đứng tắm {zone}; dốc {slope} % (phòng dài 2,45 m). Bình NL đề nghị nâng đáy +1,95.',
  'Máng khăn tường bếp E y −8,85…−8,25 (cách đầu cánh cửa 100); bồn cầu đặt trên đường gãy dốc → kê phẳng.',
  '{tile}',
  '{wall}'],
 'G': [
  'Bồn cầu giữ tim x 7,20, lưng tựa gờ chắn mái; lõi xả y −9,45 → −9,47 (tâm xả 310). Khe bồn cầu – hộp K3 đã ốp 40.',
  'Van T giữ bên trái (x 6,90) vì bên phải là hộp K3 → móc vòi xịt trên tường T3-W14.',
  'Bàn đá 700 x 7,70–8,40 sát mặt hộp K3 (không khe bẩn); gương trên tường ALC trục A (trên gờ +1,00). Ở x 8,10–8,80 xây bù 75 cho phẳng gờ cũ.',
  'Bỏ kính KT-WC-G, không làm cửa kính mở 600 như R2 (chủ nhà 26/11): chỗ đứng tắm {zone}; lối từ cửa tới sen {path}; {sp}.',
  'Máng khăn trên vách cửa T3-W31 → công tắc/ổ cắm dưới máng đề nghị dời (MEP).',
  'Bình NL rộng ≤ 440, tâm x 7,19 (bình 460 chạm hộp K3 đã ốp).',
  'Sàn x > 8,10 là tấm ALC mới đỉnh +7,200: dán gạch mỏng không cán → ±0 WC G cao hơn sàn phòng {step} mm; nối sàn cũ/ALC ở x 8,10 dán lưới chống thấm.',
  '{tile}',
  '{wall}'],
}


def ck(w, prefix):
    return next((c_ for c_ in w['checks'] if c_['item'].startswith(prefix)), None)


def fill_notes(K, w):
    t = w['tile']
    tc = t['counts']
    d = CFG[K]['drain']
    z = ck(w, 'Khu tắm')
    sp = ck(w, 'Bát sen ↔ bồn cầu')
    pa = ck(w, 'Lối từ cửa')
    wt = w['wall_tile']
    wp = w['waterproof']
    shift = ''
    if 'old' in d:
        shift = ' (dời %+d / %+d mm so với đề xuất MEP; R2 %s)' % (mm(d['xy'][0] - d['old'][0]), mm(d['xy'][1] - d['old'][1]), vxy(d['xy_r2']))
        shift = shift.replace('-', '−')
    tile_txt = ('Gạch sàn terrazzo 300×600: %s; %s tại %s%s; %d viên nguyên + %d ô cắt (%d cắt chéo); mảnh hẹp nhất %d; < 150: %d; cần %d viên.' % (
        t['orient_text'], MODE_SHORT[t['mode']] + ('' if t['tile_u_mm'] in (None, 300) else ' (cách đầu viên %d)' % t['tile_u_mm']),
        vxy(t['start_point']), shift, tc['full'], tc['cut'], tc['diag_cells'], tc['min_cut_mm'], tc['slivers_lt150'], tc['tiles_net']))
    wall_txt = ('Ốp tường terrazzo 300×600 nằm ngang tới +%s (cao %s trên ±0 – %s): %s m² (đã trừ cửa/ô thoáng %s m²), %d viên (mua riêng %d viên = %d hộp); '
                'chống thấm %s m² (sàn + chân tường 300 + quanh sen 1,8 m).' % (
                    vn(wt['top_abs'], 3), vn(wt['height_m']), wt.get('height_rule', ''), vn(wt['area_m2']), vn(wt['openings_m2']), wt['tiles_net'], wt['tiles_buy'], wt['boxes_if_alone'], vn(wp['total_m2'], 1)))
    lr = ', '.join('%s %d (%s)' % ('tay phải' if 'phải' in c_['item'] else 'tay trái', c_['value_mm'], c_['at']) for c_ in w['checks'] if c_['item'].startswith('Tim bồn cầu'))
    rep = {'{zone}': '%d (%s)' % (z['value_mm'], z.get('zone_txt') or z['at'].split(' (')[0]) if z else '',
           '{step}': '%d' % round((w['levels']['design_zero'] - w['levels']['ffl']) * 1000),
           '{sp}': 'bát sen cách bồn cầu %s' % sp['at'].split(',')[0].replace('bồn cầu ', '') if sp else '',
           '{path}': '%d' % pa['value_mm'] if pa else '', '{tile}': tile_txt, '{wall}': wall_txt, '{lr}': lr,
           '{slope}': vn(w['levels']['slope_pct'])}
    out = []
    for n_ in NOTES[K]:
        for k_, v_ in rep.items():
            n_ = n_.replace(k_, v_)
        out.append(n_)
    return out


DECIDED = [      # R4 – chủ nhà đã chốt 26/11 (không hỏi lại)
  'Gói cải tạo = 4 WC căn hộ A, D, E, G (+ WC văn phòng T2-11 làm riêng). WC B (T2-08) giữ nguyên – WC cũ dùng lại: không lát/ốp, không thiết bị mới, giữ vách kính cũ (11:56–11:58, chọn (a)).',
  'Ốp tường cao 2,7 m từ sàn WC (11:55 "wc ốp cao 2m7 thôi nhé"): T2 (A, WC văn phòng) dừng ở ±0 + 2,70, phía trên sơn chống ẩm tới trần; T3 (D, E, G) trần thả thấp hơn → ốp tới trần.',
]
QUESTIONS = [
  'Gạch terrazzo trắng 30×60 (ảnh 26/11): tên/mã gạch, 1 hộp mấy viên (đang giả định 8 viên = 1,44 m²), giá 1 m² hoặc 1 hộp? Cùng 1 mã cho sàn và tường, mua chung 1 lô màu.',
  'Gạch mờ nhưng chưa rõ chống trơn: nhờ thử ướt có xà phòng tại cửa hàng (hoặc hỏi hệ số R10/R11). Sàn WC không còn kính → cả sàn là vùng ướt; nếu trơn thì đổi gạch sàn nhám cùng tông.',
  'Bỏ kính cả 4 WC: có muốn thanh rèm tắm (rèm thẳng/chữ L) không? Không rèm thì nước văng sang bồn cầu (D gần nhất ≈ 0,2 m) – chống thấm đã tính cả sàn + chân tường 300 + tường quanh sen 1,8 m.',
  'Cao độ: WC tầng 3 (D, E) theo mô hình sẽ cao hơn sàn phòng ≈ 6,5 cm, WC G ≈ 3 cm (bậc ngạch vát) – vì sàn mái cũ +7,200 không đủ dày cho chống thấm + cán dốc. WC A (tầng 2) 0–3,5 cm tuỳ lớp nền cũ. Đồng ý? Sẽ đo mặt bê tông khi bóc nền rồi chốt.',
  'Vòi xịt bên tay phải: A (tường T2-W05a), E dời van T; G để tay trái (bên phải là hộp gen) – đồng ý?',
  'WC D: dời bàn đá + lavabo 325 mm về phía bồn cầu để chậu nằm trên lỗ thoát (không phải chạy ống trên sàn) – đồng ý? WC D chỉ lắp được bồn cầu sâu ≤ 660 (FOTARI 1330 = 650).',
  'WC E: ống lavabo đi hộp ốp chân tường 100×100 cạnh bồn cầu – được không? (cách khác: hộp ốp 80 sau bồn cầu, bồn cầu ra trước 80).',
  'Cửa gỗ cũ WC D, G: thay cửa nhựa/nhôm chịu nước? Mọi cửa WC mới cắt chân cánh ≥ ngạch + 8; cửa D, E, G mở vào – có muốn đổi mở ra/cửa trượt?',
  'Hỏi người bán (mua 4 combo): mã từng món trong combo 5,69 tr; bồn cầu tâm xả 300, đầu cấp két bên nào, chân bồn 1330 thót bao nhiêu phía sau; bàn đá kèm ke gì; giá gồm VAT, ship Đà Nẵng, lắp đặt chưa; bảo hành (men 20 năm, phụ kiện 12 tháng); xuất xứ (hợp quy ghi nhà máy Trung Quốc).',
]


def costs(totals, W):
    n = len(W)                       # R4: 4 WC (A, D, E, G) – WC B giữ nguyên, không tính
    lst = ', '.join(W)
    fl_m2, wl_m2 = totals['floor_m2'], totals['wall_m2']
    wp_m2 = round(sum(w['waterproof']['total_m2'] for w in W.values()), 1)
    TF, TW = totals['floor'], totals['wall']
    it = [
     dict(item='Combo FOTARI (8 món/bộ) – giá ảnh chủ nhà gửi', qty=n, unit='bộ', price=5690000, total=5690000 * n, src='ảnh 25/11 (chưa rõ VAT/ship/lắp)'),
     dict(item='Gạch terrazzo trắng 30×60 porcelain mờ – lát SÀN %d WC (%d viên)' % (n, TF['tiles_buy']), qty=round(TF['tiles_buy'] * TL * TS, 1), unit='m²', price=None, total=None,
          src='chờ báo giá; mua chung với gạch tường: %d hộp (giả định 8 viên = 1,44 m²/hộp)' % totals['boxes']),
     dict(item='Gạch terrazzo trắng 30×60 porcelain mờ – ỐP TƯỜNG %d WC cao 2,7 m (T3 tới trần) (%d viên)' % (n, TW['tiles_buy']), qty=round(TW['tiles_buy'] * TL * TS, 1), unit='m²', price=None, total=None,
          src='chờ báo giá (cùng mã gạch sàn)'),
     dict(item='Phễu thu FOTARI CH 9 120×120 lõi chống mùi', qty=n, unit='cái', price=155000, total=155000 * n, src='catalogue 2026 (chưa VAT)'),
     dict(item='Xi phông chai inox có cổ phụ nước ngưng (thay XLB-55) – A, D, E', qty=3, unit='cái', price=300000, total=900000, src='ước tính'),
     dict(item='Van góc + dây cấp mềm lavabo (2 bộ/WC)', qty=2 * n, unit='bộ', price=180000, total=180000 * 2 * n, src='ước tính – hỏi combo có kèm không'),
     dict(item='Gioăng chống hôi chân bồn cầu', qty=n, unit='cái', price=100000, total=100000 * n, src='FOTARI "Chống hôi" 100.000đ'),
     dict(item='Ke/khung thép đỡ bàn đá / tủ lavabo treo + nở/bu lông (ALC ở D, E, G)', qty=n, unit='bộ', price=250000, total=250000 * n, src='ước tính'),
     dict(item='Ngạch đá granite cửa WC (dày 20, vát 2 cạnh)', qty=n, unit='cái', price=250000, total=250000 * n, src='ước tính'),
     dict(item='Chống thấm sàn + chân tường 300 + tường quanh sen cao 1,8 m (không kính, ≈ %s m²)' % vn(wp_m2, 1), qty=wp_m2, unit='m²', price=180000,
          total=int(180000 * wp_m2), src='ước tính vật tư + công'),
     dict(item='Vữa cán dốc + keo dán C2 + ron epoxy sàn', qty=round(fl_m2, 1), unit='m² sàn', price=120000, total=int(120000 * fl_m2), src='ước tính'),
     dict(item='Công lát sàn gạch 300×600 + cắt chéo phong bì về phễu', qty=round(fl_m2, 1), unit='m² sàn', price=200000, total=int(200000 * fl_m2), src='ước tính'),
     dict(item='Keo dán gạch tường C1 + ron', qty=round(wl_m2, 1), unit='m² tường', price=60000, total=int(60000 * wl_m2), src='ước tính'),
     dict(item='Công ốp tường gạch 300×600 cao 2,7 m (cắt góc, lỗ ống, má ô thoáng)', qty=round(wl_m2, 1), unit='m² tường', price=160000, total=int(160000 * wl_m2), src='ước tính'),
     dict(item='Hộp ốp chân tường ống lavabo WC E (100×100, dài 0,7 m)', qty=1, unit='cái', price=300000, total=300000, src='ước tính'),
     dict(item='Bình nóng lạnh 20–30 L (theo MEP, không thuộc combo) – %s' % lst, qty=n, unit='cái', price=2500000, total=2500000 * n, src='ước tính – nếu chưa tính ở MEP'),
    ]
    core_n = len(it) - 1
    tot = lambda xs: sum(x['total'] for x in xs if x['total'] is not None)
    core = tot(it[:core_n])
    alls = tot(it)
    pending = [x['item'] for x in it if x['total'] is None]
    return dict(items=it, core_items=core_n, sum_core=[core, core], sum_without_glass_heater=[core, core], sum_all=[alls, alls], glass_m2=0.0,
                pending=pending, waterproof_m2=wp_m2, wcs=list(W), kept=sorted(KEPT),
                note='Tính cho %d WC %s; WC B giữ nguyên (WC cũ dùng lại, chủ nhà 26/11) – không tính. Tổng CHƯA gồm tiền gạch terrazzo (chờ báo giá: %d hộp ≈ %s m² cho sàn + tường %d WC), '
                     '2 bộ tủ lavabo treo D/E (chưa có giá), điện, ống cấp/thoát (hạng mục MEP), bậc/ngạch nâng sàn T3 nếu phải nâng. '
                     'Đã bỏ vách kính tắm + cửa kính G (chủ nhà 26/11). Đơn giá "ước tính" là mức thị trường Đà Nẵng tham khảo – cần báo giá thực.' % (n, lst, totals['boxes'], vn(totals['m2_boxes']), n))


def main():
    W = {}
    for K in WCS:                  # R4: WC B giữ nguyên → không dựng (KEPT)
        W[K] = build(K)
    nW = len(W)
    # ---------------- gạch sàn
    WF = W
    fl_sep = sum(w['tile']['counts']['tiles_net'] for w in WF.values())
    fl_buy_sum = sum(w['tile']['counts']['tiles_buy'] for w in WF.values())
    allcells = [c_ for w in WF.values() for c_ in w['tile']['cells']]
    fl_cuts = [cut_size(c_) for c_ in allcells if c_['kind'] == 'cut' and not c_['whole_tile']]
    n_whole = len([c_ for c_ in allcells if c_['kind'] != 'cut' or c_['whole_tile']])
    nb_fl, _ = pack(fl_cuts)
    fl_net = n_whole + nb_fl
    # ---------------- gạch tường
    wl_cuts = [(a_ / 1000.0, b_ / 1000.0) for w in W.values() for (a_, b_) in w['wall_tile']['cuts_mm']]
    wl_full = sum(w['wall_tile']['tiles_full'] for w in W.values())
    nb_wl, _ = pack(wl_cuts)
    wl_net = wl_full + nb_wl
    wl_sep = sum(w['wall_tile']['tiles_net'] for w in W.values())
    wl_buy_sum = sum(w['wall_tile']['tiles_buy'] for w in W.values())
    # ---------------- mua chung sàn + tường 4 WC (mẩu sàn/tường dùng chéo)
    nb_all, _ = pack(fl_cuts + wl_cuts)
    tot_net = n_whole + wl_full + nb_all
    tot_buy = math.ceil(tot_net * (1 + WASTE) - 1e-9)
    boxes_min = math.ceil(tot_buy / TILE_PER_BOX)
    boxes = boxes_min + 1 if boxes_min * TILE_PER_BOX - tot_buy < 2 else boxes_min
    m2 = boxes * M2_PER_BOX
    floor = sum(w['tile']['counts']['floor_m2'] for w in WF.values())
    wall = sum(w['wall_tile']['area_m2'] for w in W.values())
    fl_buy = math.ceil(fl_net * (1 + WASTE) - 1e-9)
    wl_buy = math.ceil(wl_net * (1 + WASTE) - 1e-9)
    totals = dict(tile=TILE_CODE, tile_per_box=TILE_PER_BOX, m2_per_box=M2_PER_BOX, box_note='GIẢ ĐỊNH 8 viên = 1,44 m²/hộp – chưa có thông số hộp',
                  floor_m2=round(floor, 2), wall_m2=round(wall, 2), area_m2=round(floor + wall, 2),
                  tiles_full=sum(w['tile']['counts']['full'] for w in W.values()), cut_cells=len([c_ for c_ in allcells if c_['kind'] == 'cut']),
                  diag_cells=sum(w['tile']['counts']['diag_cells'] for w in W.values()),
                  slivers=sum(w['tile']['counts']['slivers_lt150'] for w in W.values()),
                  floor=dict(m2=round(floor, 2), tiles_net=fl_net, tiles_net_if_separate=fl_sep, tiles_buy=fl_buy, tiles_buy_sum_per_wc=fl_buy_sum,
                             boxes_if_alone=math.ceil(fl_buy / TILE_PER_BOX)),
                  wall=dict(m2=round(wall, 2), tiles_full=wl_full, tiles_net=wl_net, tiles_net_if_separate=wl_sep, tiles_buy=wl_buy, tiles_buy_sum_per_wc=wl_buy_sum,
                            boxes_if_alone=math.ceil(wl_buy / TILE_PER_BOX)),
                  tiles_net=tot_net, tiles_net_if_separate=fl_sep + wl_sep,
                  tiles_buy=tot_buy, tiles_buy_sum_per_wc=fl_buy_sum + wl_buy_sum, boxes_min=boxes_min, boxes=boxes, m2_boxes=round(m2, 2),
                  wcs=list(W), kept=sorted(KEPT),
                  boxes_note='sàn + tường %d WC mua chung: %d viên + 10 %% = %d viên = %d hộp%s; đề nghị %d hộp (%d viên, %s m²) để dự phòng vỡ khi cắt và giữ 3–4 viên cùng lô màu để thay sau này' % (
                      nW, tot_net, tot_buy, boxes_min, '' if boxes_min * TILE_PER_BOX == tot_buy else ' (dư %d)' % (boxes_min * TILE_PER_BOX - tot_buy), boxes, boxes * TILE_PER_BOX, vn(m2)),
                  note='Mua chung sàn + tường %d WC %s (cùng 1 mã gạch, 1 thợ): mẩu thừa dùng chéo → %d viên; tính riêng sàn %d + tường %d = %d viên; tính riêng từng WC %d viên. WC B giữ nguyên – không tính.' % (
                      nW, ', '.join(W), tot_net, fl_net, wl_net, fl_net + wl_net, fl_sep + wl_sep),
                  tile_cost_vnd=None, price_note='chờ báo giá')
    for K in W:
        W[K]['notes'] = fill_notes(K, W[K])
    data = dict(meta=dict(title='Bố trí thiết bị FOTARI + gạch terrazzo 300×600 sàn + tường cao 2,7 m, bỏ kính – 4 WC căn hộ (A, D, E, G); WC B giữ nguyên',
                          generated=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), generator='3d/work/wc5/tools/wc_layout.py',
                          revision='R4 26/11 – WC B giữ nguyên, ốp tường 2,7 m',
                          owner_request='Telegram 26/11 09:40 chủ nhà (ảnh gạch terrazzo 30×60 mờ): "ốp tường + nền nhà vệ sinh + bỏ kính"; '
                                        '11:55 "wc ốp cao 2m7 thôi nhé"; 11:56–11:58 "wc b là nvs cũ, ko ốp, dùng lại" + chọn (a)',
                          changes_r4=['WC B (T2-08) GIỮ NGUYÊN – WC cũ dùng lại (chủ nhà 26/11 11:56–11:58, chọn (a)): bỏ khỏi gói cải tạo (wcs chỉ còn A, D, E, G; B ở kept_wcs) – '
                                      'không gạch, không FOTARI, giữ kính T2-G08a/b, phễu + nền cũ, không hộp ốp, không đổi ống riêng của WC B; trục đứng chung qua góc WC B '
                                      '(ống thông hơi chung TH1 Ø90 + ống cấp C-B, hộp K1) chờ MEP – kept_wcs.B.pending',
                                      'Gạch ốp tường cao 2,7 m từ ±0 sàn WC (chủ nhà 26/11 11:55): A dừng ở ±0 + 2,700 (trần +6,500 cao hơn); D, E, G trần thả thấp hơn → ốp tới trần',
                                      'Khối lượng gạch, chống thấm, chi phí tính cho 4 WC (combo FOTARI 4 bộ, phễu 4, xi phông A/D/E, van góc 8, gioăng/ke/ngạch 4, bình NL 4); bỏ dòng hộp ốp WC B',
                                      'mep_changes: bỏ mọi mục WC B (lõi xả, phễu, đầu chờ, van T, bình NL, xi phông/nước ngưng B, hộp ốp, kính B, cao độ B); thêm mục "giữ nguyên" B để MEP rà lại đề xuất 24/11',
                                      'Câu hỏi: bỏ câu WC B (hộp ốp) và câu ốp tới trần – đã chốt (meta.decided)'],
                          decided=DECIDED,
                          changes_r3=['Gạch sàn 60415 600×600 → terrazzo trắng 30×60 porcelain mờ, lát 300×600 ron 2; mỗi WC chọn hướng viên + vị trí phễu ít mảnh hẹp nhất',
                                      'Phễu B, D, G (chưa khoan) dò lại ±100 mm quanh đề xuất MEP cho gạch 300×600; A, E giữ phễu (R4: B giữ nguyên)',
                                      'Gạch ốp tường cùng mã, nằm ngang 600×300 – mục wall_tile',
                                      'Bỏ toàn bộ vách kính tắm (kể cả cửa kính mở 600 WC G) – kiểm tra khu tắm/lối đi tính lại không kính (R4: kính WC B giữ)',
                                      'Chống thấm: không kính → cả WC ướt: sàn + chân tường 300 + tường quanh sen 1,8 m',
                                      'Chi phí: dòng gạch sàn + tường (chờ báo giá), công lát/ốp; bỏ dòng vách kính + phụ kiện cửa kính G'],
                          inputs=['3d/work/wc5/wc_site.json', '3d/work/wc5/spec.json', '3d/work/web3d/mep/new_thoat.json (chỉ đọc)'],
                          assumptions=[
                              'Lớp ốp tường WC (keo + gạch terrazzo porcelain ≈ 9–10 mm) 20 mm mọi mặt tường/hộp gen.',
                              'Bồn cầu FOTARI 1 khối 1330 650×360×740, tâm xả 300 tới mặt tường hoàn thiện; thiết kế lõi 310 tới mặt ốp 20 (dư 10); kiểm thêm bao 740×410.',
                              'Sen cây theo kích thước A-SC11: củ sen rộng 250, nhô 155, bát Ø220 cách tường ≈ 420; củ sen +1,10, bát +2,15, đỉnh cần +2,25.',
                              'Bàn đá BĐ-019T 700×440, mặt +0,78; lavabo H871 490×370 cách tường 40; gương GS-12 Ø600 tâm +1,55; máng MK22 mép trên +1,75; móc vòi xịt +0,70–0,75; van T +0,20.',
                              'Đầu chờ lavabo tâm chậu ±100, sen ±75; nóng bên TRÁI khi đứng nhìn vào tường.',
                              TILE_NAME + ': 300×600, ron 2 mm, GIẢ ĐỊNH 8 viên = 1,44 m²/hộp, giá chưa có; ' + SLIP_TXT + '.',
                              'Gạch sàn lát thẳng hàng; mảnh sát tường cắt hụt 4 mm; gạch tường nằm ngang thẳng hàng, hàng dưới từ điểm sàn thấp nhất, đầu tường mảnh < 150 thì chia đều 2 đầu; '
                              'hao hụt 10 % trên số viên sau khi tận dụng mẩu (mạch cắt 3 mm, mẩu < 50 mm bỏ).',
                              'Không vách kính: khu tắm = chỗ đứng trống trong ô 1 200 × 1 200 quanh sen (trừ bồn cầu, bàn đá, khe < 300); cả WC là vùng ướt.',
                              'Cao độ: ±0 = sàn WC tại tim cửa; lớp tại phễu 41 mm (mỏng 30); ngạch đá +10; dốc phong bì 4 phía, chênh lớn nhất ≤ 25 mm.',
                              'Toạ độ m theo scene.json; z tuyệt đối; mount = cao độ so với sàn WC tại chỗ (m).'],
                          fixture_numbers={str(v): P[k]['name'] for k, v in NUM.items()},
                          materials=dict(floor_vl=MAT_FLOOR, wall_vl=MAT_WALL, scene_default='wc_tile_terrazzo'),
                          constants=dict(FIN=FIN, ROUGH=ROUGH, tile=[TL, TS], grout=G, perim=PERIM, tile_per_box=TILE_PER_BOX, m2_per_box=M2_PER_BOX)),
                wcs=W, kept_wcs=KEPT, totals=totals, costs=costs(totals, W), mep_changes=mep_changes(W), questions=QUESTIONS)
    json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for K, w in W.items():
        tc = w['tile']['counts']
        lv = w['levels']
        wt = w['wall_tile']
        print(K, 'drain', w['tile']['start_point'], w['tile']['orient'], w['tile']['mode'], w['tile']['tile_u_mm'], 'slope', lv['slope_pct'], 'drop', lv['drop_max_mm'],
              'drain', lv['drain_rel_mm'], 'zero', lv['design_zero'],
              '| cells', tc['cells'], 'full', tc['full'], 'cut', tc['cut'], 'diag', tc['diag_cells'], 'sliv', tc['slivers_lt150'], tc['sliver_ids'], 'smalltri', tc['small_triangles'],
              'minc', tc['min_cut_mm'], '| net', tc['tiles_net'], 'buy', tc['tiles_buy'], 'm2', tc['floor_m2'])
        print('   WALL area', wt['area_m2'], 'open', wt['openings_m2'], 'full', wt['tiles_full'], 'cuts', wt['cut_pieces'], 'net', wt['tiles_net'], 'buy', wt['tiles_buy'],
              'allow%', wt['cut_allow_pct'], 'top', wt['top_row_mm'], '| WP', w['waterproof'])
        for ck_ in w['checks']:
            print('   ', 'OK ' if ck_['ok'] else '!! ', ck_['item'], ck_.get('value_mm'), ck_.get('at'), ck_.get('note', ''))
    print('TOTAL', {k: v for k, v in totals.items()})


if __name__ == '__main__':
    main()
