"""MSN watch | mm. Run with Python 3.11, shapely>=2.1. Parametric design, before Blender."""
import sys,json,math,re
from math import *
from pathlib import Path
import shapely as S
from shapely import Polygon,Point,box,LineString
from shapely.affinity import rotate,translate,scale
from surface import profile
R=Path(__file__).resolve().parents[1]
ps=[]; pairs=[]; layout=[]; contours={}
def row(id,m,parent,lo,hi,piv,why='',**kw):
    ps.append(dict(id=id,parent=parent,material=m,center_mm=[(a+b)/2 for a,b in zip(lo,hi)],size_mm=[b-a for a,b in zip(lo,hi)],pivot_mm=list(piv),interface=why or parent,**kw))
def pair(a,b,mode='surface',v=None,xy=None,axis='Z'):
    c=dict(a=a,b=b,mode=mode)
    if mode!='surface':
        c['axis']=axis
        c['max_mm' if mode=='seat' else 'min_mm']=v
        if xy:c['probe_mm']=xy
    pairs.append(c)
def gap(a,b,v,xy=None):pair(a,b,'gap',v,xy)
def seat(a,b,xy):pair(a,b,'seat',.004,xy)
def circle(x,y,r,n=24):return Point(x,y).buffer(r,quad_segs=n)
def rounded(x,y,w,h,r):return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=10)
def place(g,xy,d):return translate(rotate(g,-d,origin=(0,0)),*xy)
def flip(pt,axis):return [pt[2],pt[0],pt[1]] if axis=='X' else list(pt)
def prism(id,m,p,g,z,t,b=.02,piv=None,axis='Z',**extra):
    assert g.is_valid and not g.is_empty,id
    x,y,X,Y=g.bounds
    lo=flip((x,y,z),axis); hi=flip((X,Y,t),axis)
    piv=piv or [(a+c)/2 for a,c in zip(lo,hi)]
    g=S.orient_polygons(S.remove_repeated_points(g,.00001))
    contours[id]=[ [list(f.exterior.coords)[:-1]]+[list(i.coords)[:-1] for i in f.interiors] for f in S.get_parts(g)]
    row(id,m,p,lo,hi,piv,kind='prism',section_mm=[z,t],bevel=b,axis=axis,**extra)
def spin(id,m,p,xy,path,b=.01,n=160,axis='Z',piv=None,**extra):
    x,y=xy;r=max(a for a,z in path);z=min(v for u,v in path);t=max(v for u,v in path)
    row(id,m,p,flip((x-r,y-r,z),axis),flip((x+r,y+r,t),axis),piv or flip((x,y,(z+t)/2),axis),kind='turn',axis=axis,profile_mm=path,xy=xy,segments=n,bevel=b,**extra)
def ring(id,m,p,xy,a,r,z,t,b=.012,**kw):spin(id,m,p,xy,[(a,z),(r,z),(r,t),(a,t)],b,**kw)
def screw(id,p,x,y,r,z,t,d,axis='Z'):
    # Head with a full-width milled slot and a recessed, oxide-dark floor.
    u=z+.53*(t-z)
    ring(id+'.Seat','Steel',p,(x,y),0,r,z,u, min(.022,.032*r),n=80,axis=axis)
    g=circle(0,0,r,24)-box(-2*r,-.113*r,2*r,.113*r)
    prism(id,'Turned',p,place(g,(x,y),d),u,t,min(.026,.046*r),axis=axis)
    prism(id+'.Kerf','Ink',p,place(box(-.98*r,-.108*r,.98*r,.108*r),(x,y),d),u,u+.009,0,axis=axis)
def rad(d,r):return r*sin(radians(d)),r*cos(radians(d))
def bez(a,b,c,d,n=32):
    return [tuple((1-u)**3*i+3*u*(1-u)**2*j+3*u*u*(1-u)*k+u**3*l for i,j,k,l in zip(a,b,c,d)) for u in [i/n for i in range(n+1)]]
def housing():
    p='Housing';o=(0,0)
    outline=[(0,21.9),(5.65,21.3),(9.8,20.05),(14.2,20.05),(15.65,16.65),(19.1,12.75),(22.27,7.35),(23,1.95),(23,0)]
    side=outline+[(x,-y) for x,y in outline[-2::-1]]
    hull=Polygon(side+[(-x,y) for x,y in side[-2:0:-1]]).buffer(-.62,join_style='mitre').buffer(.62,quad_segs=6)
    holes=[rad(i,20.36) for i in (0,63,117,180,243,297)]
    block=hull-circle(0,0,18.44,128)
    bz=circle(0,0,21.78,128)-circle(0,0,19.02,128)
    base=circle(0,0,21.3,120)-circle(0,0,16.9,120)
    for i,(x,y) in enumerate(holes):
        block-=circle(x,y,.656)
        bz-=circle(x,y,1.182)
        base-=circle(x,y,.656)
        q='Casebolt.%02d'%i
        ring(q+'.Stem','Steel',p,(x,y),0,.623,-8.12,.34,.02,n=80)
        ring(q+'.Lip','Silver',p,(x,y),.69,1.14,.18,.34,.02,n=96)
        ring(q+'.Liner','Ink',p,(x,y),1.038,1.129,.34,1.635,.016,n=96)
        screw(q,p,x,y,1.0,.34,1.79,(-53,-50,-48,-54,-54,44)[i])
        pair(q+'.Stem','Carrure');pair(q,'Bezel')
    prism('Carrure','Crystal',p,block,-7.4,.18,.194,(0,0,-3.61),cut='tube')
    prism('Bezel','Crystal','CrystalStack',bz,.18,1.76,.069,(0,0,.97))
    prism('Caseback','Steel','Reverse',base,-8.16,-7.4,.115,(0,0,-7.78))
    spin('Backlight','Glass','Reverse',o,[(0,-8.21),(16.64,-8.21),(16.875,-7.94),(16.875,-7.4),(0,-7.4)],.016,384)
    ring('Backlip','Silver','Reverse',o,16.8,18.43,-7.4,-7.2,.04,n=384)
    ring('BackEngrave','Ink','Reverse',o,17.32,17.46,-8.204,-8.16,.012,n=384)
    ring('BackAnglage','Silver','Reverse',o,19.27,19.38,-8.202,-8.16,.014,n=384)
    ring('Bezel.Cove','Silver','CrystalStack',o,18.32,18.99,.18,1.40,.06,n=384)
    spin('Lens','Glass','CrystalStack',o,[(0,1.4),(18.77,1.4),(18.94,1.55),(18.94,1.99),(18.55,2.34),(17.85,2.4),(0,2.4)],.026,512)
    ring('Seat.Rim','Graphite',p,o,18.03,18.429,-.94,.18,.045,n=384)
    ring('Seat.Anglage','Silver',p,o,17.97,18.08,.18,.28,.022,n=384)
    ring('Rehaut','Chapter','Dial',o,16.62,18.402,-2.36,-.94,.055,n=384)
    ring('Rehaut.Fillet','Silver','Dial',o,17.887,17.986,-.94,-.89,.016,n=384)
    ring('Rehaut.Inner','Ink','Dial',o,16.567,16.62,-2.22,-1.02,.014,n=384)
    spin('Bezel.Roll','Crystal','CrystalStack',o,[(19.075,1.76),(19.165,1.76),(19.165,1.86),(19.114,1.895),(19.075,1.857)],.021,384)
    seat('Bezel.Cove','Lens',[18.6,0]);seat('Carrure','Bezel',[20,0]);seat('Rehaut','Seat.Rim',[18.23,0])
    for k,sgn in [('N',1),('S',-1)]:
        y=sgn*24.2
        ring('Bar.'+k,'Steel','Hinges',(y,-5.6),0,.92,-14.27,14.27,.07,axis='X')
        for h,a in [('R',1),('L',-1)]:
            lug='Horn.'+k+h
            pts=[(20.05,-7.27),(23.7,-7.93),(25.42,-7.86),(26.45,-7.16),(26.45,-4.15),(24.5,-2.55),(20.72,-.51),(20.05,-.51)]
            g=Polygon([(sgn*u,v) for u,v in pts])-circle(y,-5.6,.963)
            prism(lug,'Crystal','Hinges',g,min(a*10.4,a*14.2),max(a*10.4,a*14.2),.29,axis='X')
            pair('Bar.'+k,lug)
            # Carrure is wider at X=0; local Y seat is ray-tested in qa/survey.py
            ps[-1]['seat_probe_xz_mm']=[12.21*a,-4.4]
            ring(lug+'.Boss','Silver','Hinges',(y,-5.6),.96,1.357,*sorted([14.20*a,14.33*a]),.034,axis='X')
            ring(lug+'.Collar','Ink','Hinges',(y,-5.6), .816,.953,*sorted([14.27*a,14.33*a]),.008,axis='X')
            ring(lug+'.Cap','Turned','Hinges',(y,-5.6),0,.813,*sorted([14.27*a,14.346*a]),.024,axis='X')
    c=(0,-3.55);p='Crown'
    ring('Stem','Silver',p,c,0,1.08,18.4,24.0,.04,axis='X')
    ring('Tube','Graphite',p,c,1.11,1.377,18.62,23.01,.06,axis='X')
    ring('Crown.Flange','Silver',p,c,1.11,4.21,23.01,23.41,.1,axis='X')
    ring('Crown.Seal','Ink',p,c,1.11,3.89,23.41,23.68,.066,axis='X')
    ring('Crown.Fillet','Silver',p,c,1.11,4.36,23.68,24.0,.068,axis='X')
    k=Polygon([rad((i+u)*360/32,r) for i in range(32) for u,r in [(-.5,4.64),(-.29,5.08),(.29,5.08)]])-circle(0,0,3.88,56)
    prism('Knurl','Ink',p,translate(k,*c),24,27.05,.106,(25.525,0,-3.55),'X')
    ring('Crown.Core','Steel',p,c,0,3.879,24,27,.06,axis='X')
    spin('Cap','Silver',p,c,[(0,27),(3.72,27),(3.82,27.10),(4.19,27.14),(4.29,27.23),(4.29,27.48),(4.17,27.59),(3.55,27.835),(3.35,27.885),(0,27.885)],.026,288,axis='X')
    path=[(0,27.885),(3.333,27.885)]+[(3.33-i*.037,27.909+i*.0025+.0037*(i%2)) for i in range(90)]+[(0,28.136)]
    spin('Cap.Lathe','AxialTurn',p,c,path,0,256,axis='X',facets='grooves')
    pair('Stem','Carrure');pair('MV.Casing','Stem','seat',.003,[0,-3.55],'X');pair('Tube','Carrure');pair('Knurl','Carrure')

def logo():
    svg=(R/'src/MSN.svg').read_text()
    tok=iter(re.findall('[A-Z]|[0-9]+',re.search(' d="([^"]+)"',svg)[1]))
    def num():return int(next(tok))
    paths=[]
    for i in tok:
        if i=='M':q=[(num(),num())]
        if i=='L':q.append((num(),num()))
        if i=='V':q.append((q[-1][0],num()))
        if i=='H':q.append((num(),q[-1][1]))
        if i=='C':q.extend(bez(q[-1],(num(),num()),(num(),num()),(num(),num()),32)[1:])
        if i=='Z':paths.append(Polygon([((x-787)*7.82/1574,8.8-(y-202)*7.82/1574) for x,y in q]))
    return S.union_all(paths)
def dial():
    o=(0,0)
    for j in range(60):
        d=j*6
        for k in ([-1,1] if j==0 else [0]):
            hour=j%5==0
            w,h=(.774,3.22 if j==0 else 2.88) if hour else (.105,.784)
            x=k*.537;y=17.79-h*.5 if hour else 17.29
            id=('Baton.' if hour else 'Tick.')+('%02d'%j)+('L' if k<0 else 'R' if k else '')
            a=place(box(x-w/2,y-h/2,x+w/2,y+h/2),o,d)
            prism(id,'Silver','Dial',a,-.94,-.415 if hour else -.864,.115 if hour else .018,degree=d,width=w,length=h)
            if hour:
                prism('Core.'+id,'Opal','Dial',place(rounded(x,y,w*.52,h-.37,.043),o,d),-.415,-.385,.014)
                seat('Rehaut',id,rad(d,17.15) if j else (x,17.14))
                gap('Core.'+id,'Hour',.18)
                gap('Core.'+id,'Minute',.67)
            xy=place(box(x-w/2,y-.29,x+w/2,y+.29),o,d)
            l,b,r,t=xy.bounds
            layout.append(dict(id=id,name='hour' if hour else 'minute',group='H' if hour else 'M',x=l+20,y=20-t,w=r-l,h=t-b,deg=d))
    # Straight metal appliqué; every Bézier comes from the project vector.
    bridge=rounded(0,8.8,17.14,3.20,.274)
    for i in (-1,1):
        x=i*7.42;nm='Brand.'+('L' if i<0 else 'R')
        bridge=bridge-circle(x,8.8,.825)
        ring(nm+'.Post','Steel','Brand',(x,8.8),0,.74,-2.36,-1.81,.04)
        ring(nm+'.Flange','Ink','Brand',(x,8.8),0,.97,-1.81,-1.65,.036)
        screw(nm+'.Lock','Brand',x,8.8,.742,-1.65,-.987,-44)
        seat(nm+'.Flange','Plaque',(x,9.695))
    prism('Plaque','Grain.X','Brand',bridge,-1.65,-1.0,.046)
    prism('Signature.MSN','Satin','Brand',logo(),-1,-.583,.032,(0,8.8,-1))
    seat('Plaque','Signature.MSN',(-3.64,9.21))
    for name,ang,L,W,z in [('Hour',304.5,10.72,1.88,-.16),('Minute',54,15.90,1.49,.355)]:
        xy=(0,0,z+.136)
        h=Polygon([(-.37,.3),(-.46,1.78),(-W/2,2.86),(-W*.30,L-1.18),(0,L),(W*.30,L-1.18),(W/2,2.86),(.46,1.78),(.37,.3)])
        h=(h|circle(0,0,1.215,44))-circle(0,0,.612,32)
        core=Polygon([(-.29,2.38),(-W*.298,2.88),(-W*.161,L-1.35),(0,L-.954),(W*.161,L-1.35),(W*.298,2.88),(.29,2.38)])
        prism(name,'Silver',name+'Axis',place(h-core,o,ang),z,z+.294,.05,xy,angle_clockwise=ang)
        prism(name+'.Ceramic','Ceramic',name+'Axis',place(core,o,ang),z+.024,z+.28,.033,xy)
        gap('Signature.MSN',name,.38);gap('Plaque',name,.76)
    ring('Canon','Steel','Hands',o,0,.518,-2.36,.97,.02)
    ring('Canon.Neck','Silver','Hands',o,.518,.594,-1.97,.90,.015)
    ring('Canon.Lower','Ink','Hands',o,.594,1.39,-1.6,-.76,.069)
    ring('Canon.Step','Turned','Hands',o, .594,1.09,-.76,-.16,.047)
    ring('Canon.Spacer','Steel','Hands',o,.594,1.107,.134,.355,.026)
    spin('Cabochon','Turned','Hands',o,[(.594,.649),(1.19,.649),(1.19,.82),(1.06,.963),(.594,.963)],.019)
    spin('Cabochon.Center','Silver','Hands',o,[(0,1.03),(.37,1.02),(.5,.97),(0,.97)],.008)
    gap('Hour','Minute',.20,[.93,0]);pair('Hour','Canon.Neck');pair('Minute','Canon.Neck');gap('Cabochon.Center','Lens',.35,[0,0]);gap('Minute','Lens',.73)
def bridges():
    # Arched cradle calibrated to the balance's outside diameter, cut to the chapter wall.
    q=(0,-9.55)
    edge=circle(0,0,16.566,128)
    inner=circle(*q,6.98,80)
    outer=Polygon(bez((5.93,-10.5),(6.36,-3.4),(10.14,-5.52),(17.14,-1.58))+bez((17.25,-4.48),(10.41,-8.16),(8.55,-5.19),(6.23,-13.74))+[(5.85,-11.35)])
    arm=(outer-inner)&edge
    for s in (1,-1):
        sign='L' if s<0 else 'R'
        g=scale(arm,xfact=s,origin=(0,0))
        prism('Arc.'+sign,'Grain.Arc.'+sign,'Bridges',g,-2.01,-1.075,.074)
        x=s*14.55;y=-4.81
        ring('ArcFoot.'+sign,'Graphite','Bridges',(x,y),0,.645,-2.36,-2.01,.046)
        seat('ArcFoot.'+sign,'Arc.'+sign,[x,y])
    l=circle(-10.6,0,1.908)|LineString([(-17,0),(-10.6,0),(-11.06,5.9),(-12.83,8.82),(-15,10)]).buffer(.749)|LineString([(-10.6,0),(-9.01,-6.12)]).buffer(.69)
    rr=circle(11.49,-1.23,1.56)|LineString([(10.06,-5.42),(11.49,-1.23),(15.6,0),(17.1,0)]).buffer(.716)
    for sign,g,x,y,r in [('L',l,-10.6,0,1.908),('R',rr,11.49,-1.23,1.56)]:
        g=(g & edge)-circle(x,y,.96)
        prism('Yoke.'+sign,'Grain.Y','Bridges',g,-2.35,-2.01,.069)
        ring('Yoke.'+sign+'.Rim','Graphite','Bridges',(x,y),.976,r,-2.01,-1.62,.049)
        ring('Yoke.'+sign+'.Foot','Ink','Bridges',(x,y),0,1.07,-2.36,-2.35,0)
        screw('Yoke.'+sign+'.Pin','Bridges',x,y,.894,-2.35,-1.589,31 if sign=='L' else 44)
def oscillator():
    x,y=q=(0,-9.55);p='Escapement'
    ring('Cage','Graphite',p,q,5.936,6.98,-2.34,-1.24,.061,n=320)
    ring('Cage.Light','Silver',p,q,5.973,6.33,-1.24,-1.19,.014,n=320)
    ring('Cage.Barrel','Steel',p,q,6.32,6.99,-7.2,-2.34,.046,n=320)
    ring('Cage.Deep','Silver',p,q,5.42,6.32,-4.65,-4.31,.044,n=256)
    ring('Stud.Support','Steel',p,(0,y+5.76),0,.144,-2.04,-1.19,.012)
    ring('Cage.Seal','Ink',p,q,6.99,7,-6.85,-5.9,0,n=320)
    back=circle(*q,6.32,88)-circle(*q,5.46,88)
    for i in range(3):
        back|=place(Polygon([(-.6,0),(-.355,5.82),(.355,5.82),(.6,0)]),q,i*120+60)
    prism('Cage.Reverse','Satin',p,(back|circle(*q,1.64))-circle(*q,.48),-6.82,-6.21,.057)
    screw('Cage.Cap',p,0,y,1.08,-6.21,-5.76,-39)
    ring('Balance.Staff','Turned','Oscillator',q,0,.421,-5.76,-1.24,.029)
    ring('Balance.Hub','Steel','Oscillator',q,.421,1.18,-4.254,-2.502,.021)
    ring('Balance.Collet','Pale','Oscillator',q,.421,.83,-2.502,-1.68,.026)
    wheel=circle(*q,5.58,96)-circle(*q,5.17,96)
    for d in [60,180,300]:
        wheel|=place(Polygon([(-.37,.4),(-.219,4.87),(-.37,5.34),(.37,5.34),(.219,4.87),(.37,.4)]),q,d)
    prism('Balance','Silver','Oscillator',(wheel|circle(*q,1.43))-circle(*q,1.18),-3.78,-3.08,.041,(0,y,-3.43))
    ring('Balance.Inlay','Pale','Oscillator',q,4.586,4.82,-3.08,-2.74,.032,n=256)
    for i in range(6):
        a,b=rad(30+i*60,5.374)
        screw('Poise.%02d'%i,'Oscillator',a,b+y,.162,-3.08,-2.91,47+i*60)
    # 13 thin turns of a single ribbon, coil to collet, stud to fixed annulus.
    a,b=.861,4.336
    pts=[rad(13*360*i/9000,a+(b-a)*i/9000+.034) for i in range(9001)]
    bx,by,tx,ty=LineString(pts).bounds
    row('Hairspring','Silver',p,[bx,y+by,-2.366],[tx,y+ty,-2.216],[0,y,-2.29],kind='coil',bevel=.013,radii=[a,b],turns=13,thickness=.068,axis='Z')
    stud=rounded(0,5.117,.445,1.54,.092)
    prism('Stud','Pale',p,place(stud,q,0),-2.54,-2.04,.023)
    cage=circle(*q,1.72,52)
    for i,d in enumerate((0,120,240)):
        a,b=rad(d,6.061);b+=y
        slot=rounded(0,3.41,.512,3.188,.23)
        limb=Polygon([(-.84,.4),(-.68,5.86),(.68,5.86),(.84,.4)])|circle(0,6.061,.816)
        cage|=place(limb-slot-circle(0,6.061,.543),q,d)
        ring('Spider.Boss%d'%i,'Ink',p,(a,b),0,.698,-1.19,-1.125,.014,n=80)
        screw('Spider.Lock%d'%i,p,a,b,.489,-1.125,-.71,44+d)
    prism('Spider','BlackBrush',p,cage-circle(*q,1.17),-1.125,-.724,.042,(0,y,-.924))
    ring('Ruby.Collet','Steel',p,q,0,1.457,-1.24,-1.235,.001,n=128)
    ring('Ruby.Sleeve','Ink',p,q, .645,1.457,-1.235,-1.125,.017,n=128)
    seat('Ruby.Collet','Ruby',[0,y])
    seat('Ruby.Collet','Ruby.Sleeve',[.921,y])
    spin('Ruby.Set','Pale',p,q,[(1.005,-1.125),(1.17,-1.125),(1.17,-.724),(1.312,-.724),(1.312,-.607),(1.202,-.53),(1.038,-.53),(1.005,-.61)],.014)
    row('Ruby','Ruby',p,[-.998,y-.998,-1.235],[.998,y+.998,-.398],[0,y,-.67],kind='gem',axis='Z')
    gap('Balance','Cage',.62);gap('Hairspring','Spider',.94);gap('Ruby','Hour',.22)
    pair('Balance','Cage.Barrel');pair('Balance','Cage.Deep');pair('Balance','Arc.L');pair('Balance','Arc.R')
    gap('Balance.Inlay','Hairspring',.32)

def caps():
    # Constrained triangulation, indices reference the original holes so the bevel has a manifold rim.
    out={}
    for name,parts in contours.items():
        from movement import bevel_loop
        part=next(p for p in ps if p['id']==name)
        # Mill the bevel before triangulation. Aperture walls share a vertex ring with both caps.
        v=[];f=[];e=[];offset=[]
        width=part['bevel']
        if name in ('Hour','Minute'):width=.045
        if name.startswith('Horn.'):width=.243
        if name in ('Arc.L','Arc.R'):width=.032
        def valid(d):
            for poly in parts:
                loop=[bevel_loop(p,d) for p in poly]
                prism=Polygon(loop[0],loop[1:])
                if not prism.is_valid:return False
            return True
        while width>.003 and not valid(width):width*=.7
        if width<=.003:width=0
        part['edge_break']=width
        for poly in parts:
            original=poly
            poly=[bevel_loop(p,width) for p in poly]
            g=Polygon(poly[0],poly[1:])
            def key(a):return tuple(round(x,7) for x in a)
            lookup={}
            for loop,bottom in zip(poly,original):
                ids=[]
                for pt,org in zip(loop,bottom):
                    if key(pt) not in lookup:lookup[key(pt)]=len(v);v.append(org);offset.append(pt)
                    ids.append(lookup[key(pt)])
                e.extend([[i,j] for i,j in zip(ids,ids[1:]+ids[:1]) if i!=j])
            for tri in S.get_parts(S.constrained_delaunay_triangles(g)):
                t=[lookup[key(a)] for a in tri.exterior.coords[:-1]]
                if len(set(t))==3:f.append(t if tri.exterior.is_ccw else t[::-1])
        out[name]=[v,f,e,offset]
    return out
if __name__=='__main__':
    import movement,band
    housing();dial();bridges();oscillator()
    import fit
    p,q,local=fit.plan();ps.extend(p);pairs.extend(q)
    for worker in [movement]:
        p,q=worker.plan()
        ps.extend(p);pairs.extend(q)
    for k in ['N','S']:
        pair('Bar.'+k,'Band.'+k+'.Socket')
        for l in 'LR':
            pair('Bar.'+k,'Band.'+k+'.Liner.'+l)
            pair('Horn.'+k+l,'Band.'+k+'.Web')
            pair('Horn.'+k+l,'Band.'+k+'.Socket')
        pair('Carrure','Band.'+k+'.Socket')
    seat('MV.Centre.Arbor','Canon',[.19,0])
    seat('MV.Front.Sill','Rehaut',[17.77,0])
    seat('MV.BridgeSeat.0','Brand.L.Post',[-7.41,8.80])
    seat('MV.BridgeSeat.1','Brand.R.Post',[7.41,8.80])
    seat('MV.ArcSeat.L','ArcFoot.L',[-14.55,-4.81]);seat('MV.ArcSeat.R','ArcFoot.R',[14.55,-4.81]);seat('MV.YokeSeat','Yoke.R.Foot',[11.49,-1.23]);seat('MV.West.Arbor','Yoke.L.Foot',[-10.6,0])
    pair('MV.Front.Bridge','Cage.Barrel')
    for p in ps:
        p.setdefault('qty',1)
        p.setdefault('axis','Z')
        p.setdefault('mount',p.get('connection',p['parent']))
    print('Design rows',len(ps),'pair constraints',len(pairs))
    spec=dict(units='mm',rest_frame=1,sample_frames=[],tolerance_mm=.05,parts=ps,pairs=pairs,
       coordinate_system='轴心为原点，+Y 对准12点，+X 表冠，+Z 表镜。1 BU=1 mm。',
       source='外貌比照全貌、近景、06。除60等分、数量、10:09角度、MSN.svg轮廓外，实体尺寸和背面结构均为推定。壳宽46，孔中心Y -9.55，字标中心Y 8.80、字宽7.82。',
       allowed_contacts=['表桥脚、表盘支承面、壳体叠层、螺钉和端头座面','指针套筒及嵌芯、上下轴承、游丝内外端','表带衬片、折叠扣销和压合面、齿轮轮毂','外圈包边与角部拼接、镶石座、杯圈和胶接层'],
       distribution=dict(hours=13,minutes=48,bezel_screws=6,hands=2,jewel=1),
       shapes=caps(),clasp_local=local)
    (R/'parts.json').write_text(json.dumps(spec,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    (R/'qa/layout.json').write_text(json.dumps(dict(keys=layout,scope='中心装位矩形 0.58mm，角向为实宽。径向全长另在求值网格中复验。'),ensure_ascii=False),encoding='utf8')
    targets=dict(root='MSN',materials=True,tolerance=.0001,size=[.051136,.0712,(2.4-min(p['center_mm'][2]-.5*p['size_mm'][2] for p in ps))/1000],origins={'MSN':[0,0,0],'HourAxis':[0,0,-.000024],'MinuteAxis':[0,0,.000491],'Oscillator':[0,-.00955,-.00343],'Crown':[.025525,0,-.00355]},groups=[{'match':a,'count':b} for a,b in [('Baton.*',13),('Tick.*',48),('Casebolt.??',6),('*.Ceramic',2),('Spider.Lock?',3),('Bar.?',2),('Horn.??',4),('Ruby',1)]])
    (R/'targets.json').write_text(json.dumps(targets,indent=2),encoding='utf8')

