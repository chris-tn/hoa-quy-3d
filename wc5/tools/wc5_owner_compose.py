#!/usr/bin/env python3
"""WC5 – compose the owner screenshots (1080×1350, phone portrait) from the raw captures of wc5_owner_shots.cjs.

Usage: wc5_owner_compose.py <raw-dir> <out-dir> <scene.json> <tile.jpg>
  WC_<X>_3d.png : header (WC, căn, cao độ sàn / ngạch) + the WC view in Vật liệu + inset "ngạch cửa nhìn từ ngoài"
  WC_tong_3d.png: the 5 WC views side by side + tile sample + the open points
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
FONT_B = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
INK, MUTE, TAGC, BG = (32, 36, 40), (88, 94, 100), (176, 58, 46), (246, 245, 241)


def f(sz, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, sz)
    except OSError:
        return ImageFont.truetype(FONT, sz)


def text(d, xy, s, sz, col=INK, bold=False, maxw=None):
    maxw = maxw or (1080 - 2 * xy[0])
    while sz > 12 and d.textlength(s, font=f(sz, bold)) > maxw:
        sz -= 1
    d.text(xy, s, font=f(sz, bold), fill=col)


def main():
    raw, out, scene, tile = sys.argv[1:5]
    S = json.load(open(scene, encoding='utf-8'))
    V = {v['id']: v for v in S['views']}
    rooms = {r['ref']: r for r in S['rooms']}
    thumbs = []
    for k in 'abdeg':
        v = V['wc-' + k]
        r = rooms[v['room']]
        W = Image.new('RGB', (1080, 1350), BG)
        d = ImageDraw.Draw(W)
        text(d, (40, 26), 'WC %s · %s (%s) · %s m²' % (k.upper(), r.get('flat') or '', v['room'], ('%.2f' % r['area']).replace('.', ',')), 46, bold=True)
        text(d, (40, 88), 'Bồn cầu 1 khối FOTARI · sen cây inox · bàn đá + lavabo đặt bàn · gạch 60415', 25, MUTE)
        text(d, (40, 122), v.get('note', '')[0].upper() + v.get('note', '')[1:] + '  ·  ĐỀ XUẤT – chờ chủ nhà duyệt', 25, TAGC)
        m = Image.open(os.path.join(raw, 'raw_%s_main.png' % k)).convert('RGB')
        W.paste(m, (0, 1350 - m.height))
        n = Image.open(os.path.join(raw, 'raw_%s_nguong.png' % k)).convert('RGB').resize((420, 315), Image.LANCZOS)
        x0, y0 = (24 if k == 'a' else 1080 - 420 - 24), 1350 - 315 - 24     # WC A: the basin sits bottom-right
        d.rectangle([x0 - 6, y0 - 46, x0 + 420 + 6, y0 + 315 + 6], fill=(255, 255, 255), outline=(150, 150, 150), width=2)
        W.paste(n, (x0, y0))
        text(d, (x0 + 6, y0 - 40), 'Ngạch đá ở cửa – nhìn từ ngoài, cửa mở', 23, INK, True, 408)
        W.save(os.path.join(out, 'WC_%s_3d.png' % k.upper()), optimize=True)
        thumbs.append((k, m))
    # overview: 5 views + tile sample
    T = Image.new('RGB', (1080, 1350), BG)
    d = ImageDraw.Draw(T)
    text(d, (40, 26), '5 WC căn hộ – bố trí mới 25/11 (đề xuất)', 46, bold=True)
    text(d, (40, 88), 'Tầng 2: WC A, B (sàn bằng sàn phòng) · Tầng 3: WC D, E, G (sàn nâng 31–66 mm)', 25, MUTE)
    cw, ch = 344, 375
    for i, (k, m) in enumerate(thumbs):
        cx, cy = 20 + (i % 3) * (cw + 8), 140 + (i // 3) * (ch + 52)
        T.paste(m.resize((cw, int(m.height * cw / m.width)), Image.LANCZOS).crop((0, 0, cw, ch)), (cx, cy + 40))
        v = V['wc-' + k]
        text(d, (cx + 4, cy + 4), 'WC %s · %s' % (k.upper(), 'tầng ' + ('2' if v['show_up_to'] == 'T2' else '3')), 28, INK, True, cw - 8)
    cx, cy = 20 + 2 * (cw + 8), 140 + (ch + 52)
    tl = Image.open(tile).convert('RGB')
    if tl.width > 700:      # the owner's photo (photo_2438): crop the tile itself
        tl = tl.crop((180, 200, 620, 640))
    tl = tl.resize((200, 200), Image.LANCZOS)
    T.paste(tl, (cx + 4, cy + 44))
    text(d, (cx + 4, cy + 4), 'Gạch nền 60415 (ảnh mẫu)', 28, INK, True, cw - 8)
    lines = ['KIS KS60415-Y 600×600', 'granito xám nhạt, mờ', 'ron 2 mm xám nhạt', '5 WC: 47 viên + 10 %', '= 13 hộp, nên mua 14', 'Khu tắm cần chống trơn R10', '(thử ướt tại cửa hàng)']
    for i, s in enumerate(lines):
        text(d, (cx + 4, cy + 256 + i * 30), s, 22, TAGC if i >= 5 else MUTE, False, cw - 8)
    text(d, (40, 1300), 'Xem 3D: link nhà → #wc-a … #wc-g, #wc-moi (thêm -vat-lieu để xem vật liệu)', 24, MUTE)
    T.save(os.path.join(out, 'WC_tong_3d.png'), optimize=True)
    print('written', out)


if __name__ == '__main__':
    main()
