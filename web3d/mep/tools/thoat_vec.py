"""Helpers: extract line segments from a PDF page (pymupdf) for the drainage digitisation."""
import pymupdf, math, collections
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
def segs(pn, types=('s','fs')):
    doc=pymupdf.open(PDF); pg=doc[pn-1]
    out=[]
    for i,d in enumerate(pg.get_drawings()):
        if d['type'] not in types: continue
        w=round(d.get('width') or 0,2)
        for it in d['items']:
            if it[0]=='l':
                p,q=it[1],it[2]; out.append(dict(i=i,w=w,t=d['type'],x0=p.x,y0=p.y,x1=q.x,y1=q.y,k='l'))
            elif it[0]=='re':
                r=it[1]; out.append(dict(i=i,w=w,t=d['type'],x0=r.x0,y0=r.y0,x1=r.x1,y1=r.y1,k='re'))
            elif it[0]=='c':
                p,q=it[1],it[4]; out.append(dict(i=i,w=w,t=d['type'],x0=p.x,y0=p.y,x1=q.x,y1=q.y,k='c'))
            elif it[0]=='qu':
                qd=it[1]; out.append(dict(i=i,w=w,t=d['type'],x0=qd.ul.x,y0=qd.ul.y,x1=qd.lr.x,y1=qd.lr.y,k='qu'))
    return out
def L(s): return math.hypot(s['x1']-s['x0'],s['y1']-s['y0'])
