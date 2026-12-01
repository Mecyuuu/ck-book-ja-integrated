"""Use empty horizontal room inside unchanged closed diagram nodes."""
from collections import defaultdict
import fitz
from label_rule_geometry import pdf_rules


def label_layouts(units,pdf_path):
    bypage=defaultdict(list)
    for u in units:
        if u.get('figure_id') and u.get('bbox'):bypage[u['page']].append(u)
    layouts={}
    with fitz.open(pdf_path) as document:
        for page,members in bypage.items():
            containers=[]
            barriers=pdf_rules(document[page-1])
            for index,drawing in enumerate(document[page-1].get_drawings()):
                items=drawing['items'];ellipse=False
                if len(items)==1 and items[0][0] in ['re','qu']:
                    if items[0][0]=='qu':
                        rectangle=drawing['rect']
                        if any(min(abs(point.x-rectangle.x0),abs(point.x-rectangle.x1))>.1
                               or min(abs(point.y-rectangle.y0),abs(point.y-rectangle.y1))>.1 for point in items[0][1]):continue
                elif len(items)==4 and all(item[0]=='c' for item in items) and abs(items[0][1]-items[-1][-1])<.1:
                    rectangle=drawing['rect'];cx=(rectangle.x0+rectangle.x1)/2;cy=(rectangle.y0+rectangle.y1)/2
                    endpoints=[fitz.Point(cx,rectangle.y0),fitz.Point(rectangle.x1,cy),fitz.Point(cx,rectangle.y1),fitz.Point(rectangle.x0,cy)]
                    if any(min(abs(item[1]-point) for point in endpoints)>.1 for item in items):continue
                    ellipse=True
                else:continue
                box=fitz.Rect(drawing['rect'])
                if box.width<8 or box.height<8:continue
                if ellipse:box=fitz.Rect(box.x0+box.width*.1,box.y0+box.height*.2,box.x1-box.width*.1,box.y1-box.height*.2)
                else:box=fitz.Rect(box.x0+1.5,box.y0+1.5,box.x1-1.5,box.y1-1.5)
                containers.append((box.get_area(),index,box,tuple(drawing['rect']),ellipse))
            containers.sort()
            for unit in members:
                if unit.get('protected') or unit.get('display_as_prose') or unit['ja']==unit['en'] or unit['kind']=='code':continue
                box=fitz.Rect(unit['bbox']);center=(box.x0+box.x1)/2
                for _,index,interior,original,ellipse in containers:
                    if not interior.contains(box):continue
                    left=max(interior.x0,center-box.width*2,box.x0-24)
                    right=min(interior.x1,center+box.width*2,box.x1+24)
                    blocked=False
                    for rule in barriers:
                        r=rule['bbox']
                        if r[3]<box.y0-.4 or r[1]>box.y1+.4:continue
                        if r[2]<=box.x0:left=max(left,r[2]+.4)
                        elif r[0]>=box.x1:right=min(right,r[0]-.4)
                        else:blocked=True;break
                    if blocked:break
                    for other in members:
                        if other['id']==unit['id']:continue
                        other_box=fitz.Rect(other['bbox'])
                        if other_box.y1<box.y0-.4 or other_box.y0>box.y1+.4:continue
                        if other_box.intersects(box):blocked=True;break
                        if other_box.x1<=box.x0:left=max(left,other_box.x1+1.5)
                        elif other_box.x0>=box.x1:right=min(right,other_box.x0-1.5)
                    if blocked:break
                    half=min(center-left,right-center)
                    if half*2>box.width+1:
                        target=[center-half,box.y0,center+half,box.y1]
                        layouts[unit['id']]={'bbox':[round(v,5) for v in target],'source_bbox':unit['bbox'],
                                            'container_pdf_drawing':index,'container_bbox':list(original),
                                            'container_shape':'closed_curve' if ellipse else 'rectangle',
                                            'rule':'Horizontal expansion inside the same closed shape, retaining original text center and vertical extent; other text boxes limit expansion.'}
                    break
    return layouts
