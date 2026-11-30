"""Render a PDF page clip given in SCENE metres, with a light scene-grid overlay (every 0.5 m, labels every 1 m).
usage: scrop.py page x0 x1 y0 y1 out.png [zoom]"""
import sys, math
import pymupdf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import *
from calib import calibrate
p = int(sys.argv[1]); X0, X1, Y0, Y1 = map(float, sys.argv[2:6]); out = sys.argv[6]
zoom = float(sys.argv[7]) if len(sys.argv) > 7 else 6
step = float(sys.argv[8]) if len(sys.argv) > 8 else 0.5
M, *_ = calibrate(p)
Mi = inverse(M)
pa = apply(Mi, X0, Y1); pb = apply(Mi, X1, Y0)
r = pymupdf.Rect(min(pa[0], pb[0]), min(pa[1], pb[1]), max(pa[0], pb[0]), max(pa[1], pb[1]))
doc = pymupdf.open(PDF)
pix = doc[p - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=r)
im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
dr = ImageDraw.Draw(im)
try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 14)
except Exception:
    font = ImageFont.load_default()
def topx(x, y):
    u, v = apply(Mi, x, y)
    return ((u - r.x0) * zoom, (v - r.y0) * zoom)
x = math.ceil(X0 / step) * step
while x <= X1 + 1e-9:
    a = topx(x, Y0); b = topx(x, Y1)
    dr.line([a, b], fill=(0, 160, 255) if abs(x - round(x)) < 1e-6 else (170, 220, 255), width=1)
    if abs(x / 0.5 - round(x / 0.5)) < 1e-6:
        dr.text((a[0] + 2, im.height - 16), f'{x:g}', fill=(0, 90, 200), font=font)
    x += step
y = math.ceil(Y0 / step) * step
while y <= Y1 + 1e-9:
    a = topx(X0, y); b = topx(X1, y)
    dr.line([a, b], fill=(0, 160, 255) if abs(y - round(y)) < 1e-6 else (170, 220, 255), width=1)
    if abs(y / 0.5 - round(y / 0.5)) < 1e-6:
        dr.text((2, a[1] + 1), f'{y:g}', fill=(0, 90, 200), font=font)
    y += step
im.save(out)
print(im.size)
