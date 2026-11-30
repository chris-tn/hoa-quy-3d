"""Dump vector paths intersecting a clip window. usage: dh_dump.py PAGE x0 y0 x1 y1 [maxsize]"""
import sys, pymupdf
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
pn=int(sys.argv[1]); x0,y0,x1,y1=map(float,sys.argv[2:6]); mx=float(sys.argv[6]) if len(sys.argv)>6 else 1e9
p=pymupdf.open(PDF)[pn-1]; clip=pymupdf.Rect(x0,y0,x1,y1)
for d in p.get_drawings():
    r=d['rect']
    if not r.intersects(clip) or max(r.width,r.height)>mx: continue
    its=[]
    for it in d['items']:
        if it[0]=='l': its.append('l(%.2f,%.2f)-(%.2f,%.2f)'%(it[1].x,it[1].y,it[2].x,it[2].y))
        elif it[0]=='re': its.append('re'+str([round(v,2) for v in it[1]]))
        elif it[0]=='qu': q=it[1]; its.append('qu(%.2f,%.2f,%.2f,%.2f)'%(q.rect.x0,q.rect.y0,q.rect.x1,q.rect.y1))
        else: its.append(it[0])
    print(d['type'],round(d.get('width') or 0,2),'[%.2f %.2f %.2f %.2f]'%tuple(r),' '.join(its[:8]),('...%d'%len(its) if len(its)>8 else ''))
