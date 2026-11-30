"""Render a clip of a PDF page at a given zoom (for visual reading). usage: crop.py page x0 y0 x1 y1 out.png [zoom]"""
import sys
import pymupdf
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from mepcommon import PDF
p, x0, y0, x1, y1, out = int(sys.argv[1]), *map(float, sys.argv[2:6]), sys.argv[6]
zoom = float(sys.argv[7]) if len(sys.argv) > 7 else 6.0
doc = pymupdf.open(PDF)
pix = doc[p - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=pymupdf.Rect(x0, y0, x1, y1))
pix.save(out)
print(pix.width, pix.height)
