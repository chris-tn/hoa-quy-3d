"""(dien) Vector helpers for the electrical sheets 55-57: load paths, cluster small symbol
primitives, render contact sheets. Imported by dien_build.py."""
import pymupdf, math, json, sys
from PIL import Image, ImageDraw, ImageFont
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
DOC=pymupdf.open(PDF)
PLAN=(240,220,890,565)   # plan window (pt) on sheets 56/57

def paths(pn):
    return DOC[pn-1].get_drawings()

def cand(pn, win=PLAN, maxdim=14.0):
    out=[]
    for i,p in enumerate(paths(pn)):
        r=p['rect']
        if not (win[0]<r.x0 and r.x1<win[2] and win[1]<r.y0 and r.y1<win[3]): continue
        if max(r.width,r.height)>maxdim: continue
        w=p.get('width') or 0
        if p['type']=='s' and w<0.5: continue
        if p['type']=='fs': continue          # glyph outlines (text)
        out.append((i,p))
    return out

def cluster(items, gap=0.8):
    n=len(items); par=list(range(n))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    R=[it[1]['rect'] for it in items]
    for a in range(n):
        for b in range(a+1,n):
            ra,rb=R[a],R[b]
            if ra.x0-gap<=rb.x1 and rb.x0-gap<=ra.x1 and ra.y0-gap<=rb.y1 and rb.y0-gap<=ra.y1:
                pa,pb=f(a),f(b)
                if pa!=pb: par[pa]=pb
    groups={}
    for a in range(n): groups.setdefault(f(a),[]).append(items[a])
    res=[]
    for g in groups.values():
        r=pymupdf.Rect(g[0][1]['rect'])
        for _,p in g[1:]: r|=p['rect']
        res.append({'rect':[r.x0,r.y0,r.x1,r.y1],'n':len(g),'idx':[i for i,_ in g],
                    'w':sorted(set(round(p.get('width') or 0,2) for _,p in g)),
                    'types':''.join(sorted(set(p['type'] for _,p in g)))})
    res.sort(key=lambda c:(round(c['rect'][1]/40),c['rect'][0]))
    return res

def contact(pn, clusters, out, z=9, pad=6, cols=8, cell=170):
    pg=DOC[pn-1]
    rows=math.ceil(len(clusters)/cols)
    sheet=Image.new('RGB',(cols*cell,rows*(cell+14)),'white')
    d=ImageDraw.Draw(sheet)
    for k,c in enumerate(clusters):
        x0,y0,x1,y1=c['rect']; cx,cy=(x0+x1)/2,(y0+y1)/2
        h=cell/z/2
        pix=pg.get_pixmap(matrix=pymupdf.Matrix(z,z),clip=pymupdf.Rect(cx-h,cy-h,cx+h,cy+h))
        im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        X,Y=(k%cols)*cell,(k//cols)*(cell+14)
        sheet.paste(im,(X,Y+14))
        dd=ImageDraw.Draw(sheet)
        bx0=X+(x0-(cx-h))*z; by0=Y+14+(y0-(cy-h))*z
        dd.rectangle([bx0,by0,bx0+(x1-x0)*z,by0+(y1-y0)*z],outline=(255,0,0))
        d.text((X+2,Y),f"{c.get('id',k)} {cx:.0f},{cy:.0f}",fill=(0,0,200))
        d.rectangle([X,Y,X+cell-1,Y+cell+13],outline=(180,180,180))
    sheet.save(out)

def describe(P, c):
    return [(P[i]['type'], round(P[i].get('width') or 0,2), round(P[i]['rect'].width,1), round(P[i]['rect'].height,1), len(P[i]['items'])) for i in c['idx']]

def is_noise(P, c):
    d=describe(P,c)
    x0,y0,x1,y1=c['rect']
    if any(t=='s' and w==1.08 and k==1 and a>=5.5 and b>=5.5 for t,w,a,b,k in d): return 'column'
    if all(t=='f' for t,*_ in d) and max(x1-x0,y1-y0)<5.5: return 'tick/glyph'
    return ''

def symbols(pn):
    P=paths(pn)
    cs=cluster(cand(pn))
    out=[]
    for c in cs:
        if c['n']<2 and 'f' not in c['types']: continue
        if is_noise(P,c): continue
        out.append(c)
    for k,c in enumerate(out): c['id']=k
    return out

def anchors(pn, win=PLAN):
    """Typed anchor primitives: ring (1.08 16-seg circle ~6pt), dot (0.6 12-seg ~2.3pt),
    hump06 (0.6 8-seg semicircle ~4.4x2.3 = socket), hump072 (0.72 8-seg ~6.4x3.2 = wall-light outer arc)"""
    res=[]
    for i,p in enumerate(paths(pn)):
        r=p['rect']
        if not (win[0]<r.x0 and r.x1<win[2] and win[1]<r.y0 and r.y1<win[3]): continue
        if p['type']!='s': continue
        w=round(p.get('width') or 0,2); n=len(p['items']); a,b=sorted((r.width,r.height))
        kind=None
        if w==1.08 and n==16 and 5.5<a and b<6.5: kind='ring'
        elif w==0.6 and n==12 and 2.0<a and b<2.6: kind='dot'
        elif w==0.6 and n==8 and 2.0<a<2.6 and 4.0<b<4.9: kind='hump06'
        elif w==0.72 and n==8 and 2.9<a<3.4 and 6.2<b<6.7: kind='hump072'
        if kind: res.append({'k':kind,'i':i,'c':[(r.x0+r.x1)/2,(r.y0+r.y1)/2],'r':[r.x0,r.y0,r.x1,r.y1]})
    return res

def route_pieces(pn, win=PLAN):
    """1.08-wide stroke pieces that are not symbol parts -> list of (i, [pts])"""
    A=anchors(pn)
    P=paths(pn)
    out=[]
    for i,p in enumerate(P):
        r=p['rect']
        if not (win[0]<r.x0 and r.x1<win[2] and win[1]<r.y0 and r.y1<win[3]): continue
        if p['type']!='s' or round(p.get('width') or 0,2)!=1.08: continue
        if any(it[0]!='l' for it in p['items']): continue
        n=len(p['items'])
        a,b=sorted((r.width,r.height))
        if n in (12,16) and 3<a and b<6.5: continue            # light rings
        if n==8 and 2.0<a<2.8 and 4.3<b<5.0: continue          # wall-light inner arc
        pts=[]
        for it in p['items']:
            for q in (it[1],it[2]):
                if not pts or abs(pts[-1][0]-q.x)+abs(pts[-1][1]-q.y)>1e-3: pts.append((q.x,q.y))
        out.append((i,pts))
    return out

def chain(pieces, gap=2.8):
    """group pieces whose end points are within gap"""
    n=len(pieces); par=list(range(n))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    ends=[(pc[1][0],pc[1][-1]) for pc in pieces]
    allp=[pc[1] for pc in pieces]
    for a in range(n):
        for b in range(a+1,n):
            ok=False
            for p in (allp[a][0],allp[a][-1]):
                for q in (allp[b][0],allp[b][-1]):
                    if math.hypot(p[0]-q[0],p[1]-q[1])<gap: ok=True
            if ok:
                pa,pb=f(a),f(b)
                if pa!=pb: par[pa]=pb
    g={}
    for a in range(n): g.setdefault(f(a),[]).append(pieces[a])
    return list(g.values())

def order_chain(group):
    """order pieces into one polyline by greedy nearest-end walk"""
    segs=[pc[1] for pc in group]
    # start from the piece end that is farthest from the others' ends
    def nearest_other(pt, k):
        best=1e9
        for j,s in enumerate(segs):
            if j==k: continue
            for q in (s[0],s[-1]):
                best=min(best,math.hypot(pt[0]-q[0],pt[1]-q[1]))
        return best
    start=None; bd=-1
    for k,s in enumerate(segs):
        for e,pt in ((0,s[0]),(1,s[-1])):
            d=nearest_other(pt,k)
            if d>bd: bd=d; start=(k,e)
    used={start[0]}
    k,e=start
    line=list(segs[k] if e==0 else segs[k][::-1])
    while len(used)<len(segs):
        cur=line[-1]; best=None; bd=1e9
        for j,s in enumerate(segs):
            if j in used: continue
            for rev,q in ((False,s[0]),(True,s[-1])):
                d=math.hypot(cur[0]-q[0],cur[1]-q[1])
                if d<bd: bd=d; best=(j,rev)
        j,rev=best; used.add(j)
        line+= (segs[j][::-1] if rev else segs[j])
    return line

def rdp(pts, eps=0.8):
    if len(pts)<3: return pts
    (x0,y0),(x1,y1)=pts[0],pts[-1]
    L=math.hypot(x1-x0,y1-y0) or 1e-9
    dmax=-1; k=0
    for i in range(1,len(pts)-1):
        x,y=pts[i]
        d=abs((y1-y0)*x-(x1-x0)*y+x1*y0-y1*x0)/L
        if d>dmax: dmax=d; k=i
    if dmax>eps:
        return rdp(pts[:k+1],eps)[:-1]+rdp(pts[k:],eps)
    return [pts[0],pts[-1]]
