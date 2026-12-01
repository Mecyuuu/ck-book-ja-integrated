"""Extract axis-aligned original rules, including one-pixel PDF image masks."""
import math


def pdf_rules(page):
    rules=[]
    def add(box,source,eligible=True):
        x0,y0,x1,y1=map(float,box);x0,x1=sorted((x0,x1));y0,y1=sorted((y0,y1))
        width,height=x1-x0,y1-y0
        if min(width,height)>3 or max(width,height)<2 or max(width,height)<min(width,height)*3:return
        rules.append({'id':f'rule-{len(rules):05}','bbox':[x0,y0,x1,y1],
                      'orientation':'horizontal' if width>=height else 'vertical',
                      'source_info':source,'boundary_eligible':eligible})
    for index,drawing in enumerate(page.get_drawings()):
        width=float(drawing.get('width') or 0);stroke=drawing.get('color')
        dashed=(drawing.get('dashes') or '[] 0').strip() not in ['[] 0','[] 0.0']
        source={'kind':'vector','drawing':index,'seqno':drawing.get('seqno'),'width':width,'dashes':drawing.get('dashes')}
        if stroke is not None and max(stroke)<.95:
            for n,item in enumerate(drawing['items']):
                edges=[]
                if item[0]=='l':edges=[(item[1],item[2])]
                elif item[0]=='re':
                    r=item[1];edges=[(r.tl,r.tr),(r.tr,r.br),(r.br,r.bl),(r.bl,r.tl)]
                elif item[0]=='qu':
                    q=item[1];edges=[(q.ul,q.ur),(q.ur,q.lr),(q.lr,q.ll),(q.ll,q.ul)]
                for j,(a,b) in enumerate(edges):
                    if min(abs(a.x-b.x),abs(a.y-b.y))>.02:continue
                    half=max(width,.08)/2
                    add([min(a.x,b.x)-half,min(a.y,b.y)-half,max(a.x,b.x)+half,max(a.y,b.y)+half],
                        {**source,'item':n,'edge':j},not dashed and width>0)
        fill=drawing.get('fill')
        if fill is not None and max(fill)<.95:
            for n,item in enumerate(drawing['items']):
                if item[0]=='re':add(item[1],{**source,'kind':'filled_rectangle','item':n})
                elif item[0]=='qu':
                    q=item[1];r=q.rect
                    if all(min(abs(p.x-r.x0),abs(p.x-r.x1))<.02 and min(abs(p.y-r.y0),abs(p.y-r.y1))<.02 for p in q):
                        add(r,{**source,'kind':'filled_rectangle','item':n})
    for n,info in enumerate(page.get_image_info(xrefs=True)):
        if info['width']==info['height']==1 and info.get('bpc')==1:
            add(info['bbox'],{'kind':'one_pixel_bilevel_image','image':n,'xref':info.get('xref'),'transform':list(info['transform'])})
    return rules
