"""Render a clip of a PDF page at high zoom (for visual reading of SHX-stroked labels).
usage: dh_crop.py PAGE x0 y0 x1 y1 zoom out.png   (coords in PDF pt)"""
import sys, pymupdf
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
pn,x0,y0,x1,y1,z,out=sys.argv[1:8]
doc=pymupdf.open(PDF); p=doc[int(pn)-1]
pix=p.get_pixmap(matrix=pymupdf.Matrix(float(z),float(z)),clip=pymupdf.Rect(float(x0),float(y0),float(x1),float(y1)))
pix.save(out)
