"""(dien) Render a region of a PDF page (pt coords) at a zoom, optional pt grid ticks.
usage: dien_crop.py PAGE x0 y0 x1 y1 zoom out.png [gridstep]"""
import sys, math, pymupdf
from PIL import Image, ImageDraw
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
pn=int(sys.argv[1]); x0,y0,x1,y1,z=map(float,sys.argv[2:7])
out=sys.argv[7]; step=float(sys.argv[8]) if len(sys.argv)>8 else 0
doc=pymupdf.open(PDF); pg=doc[pn-1]
pix=pg.get_pixmap(matrix=pymupdf.Matrix(z,z),clip=pymupdf.Rect(x0,y0,x1,y1))
im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
if step:
    d=ImageDraw.Draw(im)
    gx=math.ceil(x0/step)*step
    while gx<x1:
        X=(gx-x0)*z; d.line([(X,0),(X,im.height)],fill=(255,190,190)); d.text((X+2,2),str(int(gx)),fill=(220,0,0)); gx+=step
    gy=math.ceil(y0/step)*step
    while gy<y1:
        Y=(gy-y0)*z; d.line([(0,Y),(im.width,Y)],fill=(190,190,255)); d.text((2,Y+2),str(int(gy)),fill=(0,0,220)); gy+=step
im.save(out)
print(im.size)
