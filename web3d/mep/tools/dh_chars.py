"""Cluster the AutoCAD complex-linetype glyphs (VnAvantH 'D' = drain/condensate, 'R' = refrigerant)
into ordered chains. usage: dh_chars.py PAGE"""
import sys, json, math, pymupdf
PDF='/Users/tuongnm7/tmux-cc-workspace-amy/c0d0a51f19026395/inbox/HO SO THI CONG 20.5.2023.pdf'
def glyphs(page):
    out=[]
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                if s['font']=='VnAvantH' and s['text'].strip() in ('D','R'):
                    x0,y0,x1,y1=s['bbox']
                    out.append(dict(ch=s['text'].strip(),x=(x0+x1)/2,y=(y0+y1)/2,dir=l['dir']))
    return out
def chains(gs,gap=5.0):
    rest=gs[:]; res=[]
    while rest:
        ch=[rest.pop(0)]
        grown=True
        while grown:
            grown=False
            for end in (0,-1):
                e=ch[end]
                best=None;bd=gap
                for g in rest:
                    if g['ch']!=e['ch']: continue
                    d=math.hypot(g['x']-e['x'],g['y']-e['y'])
                    if d<bd: bd=d;best=g
                if best:
                    rest.remove(best)
                    if end==0: ch.insert(0,best)
                    else: ch.append(best)
                    grown=True
        res.append(ch)
    return res
if __name__=='__main__':
    pn=int(sys.argv[1]); doc=pymupdf.open(PDF); p=doc[pn-1]
    for c in chains(glyphs(p)):
        # simplify: print corners (direction changes)
        pts=[(round(g['x'],1),round(g['y'],1)) for g in c]
        corners=[pts[0]]
        for i in range(1,len(pts)-1):
            a,b,cc=pts[i-1],pts[i],pts[i+1]
            v1=(b[0]-a[0],b[1]-a[1]);v2=(cc[0]-b[0],cc[1]-b[1])
            cr=v1[0]*v2[1]-v1[1]*v2[0]
            if abs(cr)>2: corners.append(b)
        corners.append(pts[-1])
        print(c[0]['ch'],len(c),corners)
