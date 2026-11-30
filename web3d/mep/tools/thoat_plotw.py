import sys; sys.path.insert(0,'/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/3d/work/web3d/mep/tools')
from thoat_vec import *
from PIL import Image, ImageDraw
pn=int(sys.argv[1]); X0,Y0,X1,Y1=map(float,sys.argv[2:6]); sc=float(sys.argv[6]); out=sys.argv[7]
S=segs(pn,types=('s','fs','f'))
im=Image.new('RGB',(int((X1-X0)*sc),int((Y1-Y0)*sc)),'white'); dr=ImageDraw.Draw(im)
col={0.12:(0,170,0),0.24:(205,205,205),0.36:(255,140,0),0.6:(160,0,160),0.72:(0,150,150),0.84:(255,0,0),1.08:(0,0,255)}
for s in sorted(S,key=lambda s:s['w']==0.24 and 0 or 1):
    c=col.get(s['w'],(255,0,255))
    if s['t']=='f': c=(235,225,160)
    p=((s['x0']-X0)*sc,(s['y0']-Y0)*sc); q=((s['x1']-X0)*sc,(s['y1']-Y0)*sc)
    if s['k']=='re': dr.rectangle([min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1])],outline=c)
    else: dr.line([p,q],fill=c,width=2 if s['w']>=0.8 else 1)
# grid ticks every 10pt
for gx in range(int(X0)//10*10,int(X1),10):
    dr.text(((gx-X0)*sc,0),str(gx) if gx%50==0 else '',fill=(0,0,0))
for gy in range(int(Y0)//10*10,int(Y1),10):
    dr.text((0,(gy-Y0)*sc),str(gy) if gy%50==0 else '',fill=(0,0,0))
im.save(out)
