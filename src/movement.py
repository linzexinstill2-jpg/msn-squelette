"""MSN open calibre, mm. plan() needs shapely>=2.1. build() consumes the expanded drawing directly.
Under-plate transfer wheels are illustrative. Front six gears share one pitch system and phased involutes.
"""
from math import pi, sin, cos, atan2, acos, asin, tan, hypot, sqrt, radians, ceil
T=2*pi
M=17.6/126
def pt(r,a,x=0,y=0): return x+r*cos(a),y+r*sin(a)
def circ(r,n=96,x=0,y=0): return [pt(r,T*i/n,x,y) for i in range(n)]
def unit(x,y):
    r=hypot(x,y)
    return x/r,y/r
def rnd(poly):
    return [(round(x,6),round(y,6)) for x,y in poly]
def orient(p,positive=True):
    s=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))
    return p if (s>0)==positive else p[::-1]

def train():
    wheels={'Centre':(0.,0.,34,0.)}
    def mesh(name,x,y,z,source):
        ax,ay,az,aph=wheels[source]
        a=atan2(y-ay,x-ax)
        assert abs(hypot(y-ay,x-ax)-M*(az+z)/2)<1e-7
        phase=a+pi-T/z*(.5-(a-aph)*az/T)
        wheels[name]=(x,y,z,phase%(T/z))
    mesh('Barrel',0,8.8,92,'Centre')
    for x,y,n,l,key,side in [(-10.6,0,80,20,'West',1),(7.85,.65,46,18,'East',-1)]:
        d=hypot(x,y)
        a=M/2*(34+l); b=M/2*(n+l)
        c=(d*d+a*a-b*b)/(2*d)
        h=sqrt(a*a-c*c)*side
        mesh(key+'Idle',(c*x-h*y)/d,(c*y+h*x)/d,l,'Centre')
        mesh(key,x,y,n,key+'Idle')
    return wheels

def involute(z,phase,m=M):
    # 20-degree, 0.88 m addendum, running clearance in tooth thickness.
    pitch=T/z; rp=m*z/2; rb=rp*cos(radians(20)); top=rp+m*.88; bot=rp-m*1.22
    def inv(r):
        a=acos(min(1,rb/r))
        return tan(a)-a
    flank=[]
    for j in range(8):
        r=max(rb,bot+.09*m)+(top-max(rb,bot+.09*m))*j/7
        off=.228*pitch+inv(rp)-inv(r)
        flank.append((r,off))
    h=flank[0][1]
    path=[(bot,.43*pitch),(bot,h+.055*pitch),(bot+.032*m,h+.018*pitch)]
    path += flank+[(top,flank[-1][1]/2)]
    return [pt(r,phase+i*pitch+a) for i in range(z) for r,a in ([(r,-a) for r,a in path]+path[::-1])]

def window(r1,r2,a,span,web):
    # Rounded sector with two nearly parallel radial flanks.
    bx=web*.5
    s=min((r2-r1)*.15,web*.42,(r1*sin(span/2)-bx)*.55)
    assert s>0
    def arc(r,b):
        t=span/2-asin((bx+s)/b)
        return [pt(r,a+t*(i/7-1)) for i in range(15)]
    def corner(r,b,outer):
        t=span/2-asin((bx+s)/b)
        x,y=pt(b,a+t)
        aa=(a+t if outer else a+t+pi)
        ab=a+span/2+pi/2
        return [pt(s,aa+(ab-aa)*i/6,x,y) for i in range(1,7)]
    def flip(arr):
        return [pt(hypot(x,y),2*a-atan2(y,x)) for x,y in arr]
    c1=corner(r1,r1+s,False);c2=corner(r2,r2-s,True)
    return arc(r2,r2-s)+c2+c1[::-1]+arc(r1,r1+s)[::-1]+flip(c1)+flip(c2)[::-1]

def plate(centres,back):
    import shapely as sh
    # Rounded openwork milled as one component. Keep both pivot seats and through openings.
    def disc(x,y,r): return sh.Point(x,y).buffer(r,quad_segs=max(12,int(r*4)))
    rim=disc(0,0,18.08)-disc(0,0,15.86 if back else 16.15)
    bore=sh.Point(0,-9.55).buffer(7.02,quad_segs=90)
    stock=[rim,disc(0,-9.55,7.72)]
    stock.extend(disc(x,y,1.1 if back else 1.2) for x,y in centres)
    paths=[[(0,0),(0,-2.55)],
        [(-17,-1),(-10.6,0),(-8.7,6.1),(-7.42,8.8),(-6.6,15.3)],
        [(16.8,-2),(13.1,0),(7.85,.65),(10.3,6.4),(7.42,8.8),(5.8,15.7)],
        [(-11.1,-12.9),(-10.2,-6.45),(-10.6,0),(-3.67,-.87),(0,0),(3.57,-.65),(7.85,.65),(9.65,-5.9),(12.2,-11.7)],
        [(-7.42,8.8),(0,8.8),(7.42,8.8)],[(0,8.8),(0,16.8)],
        [(-4.9,-4.18),(-3.67,-.87),(-3.4,4.7),(0,8.8),(3.6,4.8),(3.57,-.65),(5,-4.17)],
        [(-10.2,-6.45),(-6.5,-8.1)],[(9.65,-5.9),(6.45,-7.7)],
        [(-14.2,9.2),(-8.7,6.1)],[(14.2,9.2),(10.3,6.4)]]
    if not back:
        paths.extend([[(-8.7,6.1),(-3.4,4.7),(0,0),(3.6,4.8),(10.3,6.4)],[(0,0),(0,-2.5)]])
        stock.append(disc(0,8.8,7.15)-disc(0,8.8,6.5))
    for path in paths:
        stock.append(sh.LineString(path).buffer(.58 if back else .72))
    out=(sh.union_all(stock).buffer(.4,quad_segs=10).buffer(-.4,quad_segs=10)-bore)
    assert out.geom_type=='Polygon'
    out=out.simplify(.004,preserve_topology=True)
    if not back:
        for i,(x,y) in enumerate(centres):
            if 6<=i<8:continue
            r=[.50,.45,.24,.50,.24,.42][i] if i<6 else .24
            out-=disc(x,y,r+.034)
    return [rnd(list(p.coords)[:-1]) for p in [out.exterior,*out.interiors] if sh.Polygon(p).area>.04]

def lattice(cw,posts,tether):
    import shapely as sh
    def disc(p,r): return sh.Point(p).buffer(r,quad_segs=max(12,int(r*6)))
    # A pierced front chassis nests around the working wheel train.
    form=sh.Polygon(circ(16.55,320))-disc((0,-9.55),7.11)
    for name,(x,y,z,phase) in cw.items():
        form-=disc((x,y),M*(z/2+.88)+.10)
    for p in posts:
        form-=disc(p,.82)
    for key,p in tether.items():
        form-=disc(p,{'Se':2.26,'Ne':1.84,'Nw':1.46,'Winding':1.53,'Sw':1.61}[key])
    # Pierced slots cut on a common pitch circle.
    feet=[(-14.55,-4.81),(14.55,-4.81),(11.49,-1.23)]
    for i in range(24):
        a=T*i/24
        sector=sh.LineString([pt(15.31,a+T/24*(.19+.62*j/16)) for j in range(17)]).buffer(.54)
        if min(sector.distance(sh.Point(p)) for p in feet)>.62:
            form-=sector
    for i in range(14):
        x,y=pt(8.33,pi*(i+.5)/14,0,-9.55)
        r=.195
        if 1<i<12 and form.contains(disc((x,y),r+.24)):
            form-=disc((x,y),r)
    for i in range(9):
        a=T*(i+.29)/9
        pts=[pt(7.47,a+j*.041,0,8.8) for j in range(10)]
        if min(sh.LineString(pts).distance(sh.Point(p)) for p in feet)>.86:
            form-=sh.LineString(pts).buffer(.485)
    form=form.buffer(-.173).buffer(.173).buffer(.084).buffer(-.084)
    panels=[g.simplify(.004,preserve_topology=True) for g in sh.get_parts(form) if g.area>20]
    form=sh.union_all(panels)
    assert all(form.contains(disc(p,.23)) for p in feet)
    bolts=[]
    for i in range(24):
        p=pt(15.31,T*(i+.02)/24)
        if form.contains(disc(p,.426)) and min(hypot(x-p[0],y-p[1]) for x,y in feet)>.98:bolts.append(p)
    return [[rnd(list(p.coords)[:-1]) for p in [g.exterior,*g.interiors] if sh.Polygon(p).area>.03] for g in panels],bolts

def plan():
    parts,pairs=[],[]
    def add(name,xy,lo,hi,mat,kind,shape,parent='Calibre',bevel=.025):
        if kind in ('profile','gear','spiral'):
            if kind=='profile': outline=shape[0]
            elif kind=='gear':outline=involute(*shape[1:4])
            else:outline=mainspring(*shape)
            xx,yy=zip(*outline); x1=min(xx);x2=max(xx);y1=min(yy);y2=max(yy)
        else:
            r=shape[0]
            x1=y1=-r;x2=y2=r
        x,y=xy;z=(lo+hi)/2
        row=dict(id=name,center_mm=[x+(x1+x2)/2,y+(y1+y2)/2,z],size_mm=[x2-x1,y2-y1,hi-lo],pivot_mm=[x,y,z],parent=parent,material=mat,kind=kind,shape=shape,edge_mm=bevel,axis='Z')
        if kind=='profile':
            import shapely as sh
            caps=[bevel_loop(orient(poly,j==0),bevel) for j,poly in enumerate(shape)]
            contour=sh.Polygon(caps[0],caps[1:])
            assert contour.is_valid,sh.is_valid_reason(contour)
            indices={q:i for i,q in enumerate(q for poly in caps for q in poly)}
            row['cap_triangles']=[[indices[q] for q in list(t.exterior.coords)[:3]] for t in sh.constrained_delaunay_triangles(contour).geoms]
        parts.append(row)
        return name
    def ring(name,xy,lo,hi,mat,r,ri=0,parent='Calibre',bevel=.025,n=112):
        return add(name,xy,lo,hi,mat,'ring',[r,ri,n],parent,bevel)
    def slot(name,xy,lo,hi,r,parent,phase,down=False):
        return add(name,xy,lo,hi,'Turned','screw',[r,phase,down],parent,.012)
    def pair(a,b,g=.03):
        pairs.append(dict(a=a,b=b,mode='gap',axis='Z',min_mm=g) if g else dict(a=a,b=b,mode='surface'))
    def pin(key,xy,lo,hi,r,parent='Calibre'):
        return ring('MV.'+key+'.Arbor',xy,lo,hi,'Silver',r,0,parent,.016)
    def gear(key,xy,z,phase,lo,hi,mat,arbor,spokes,hub,web,m=M,cap=True):
        name='MV.'+key+'.Wheel'
        r=m*z/2; outer=r-1.22*m
        holes=[circ(arbor+.016)]
        if spokes:
            for i in range(spokes):
                a=T*i/spokes+phase+.23
                holes.append(window(hub,outer-min(.34,outer*.13),a+pi/spokes,T/spokes,web))
                if r>2.9:
                    dx,dy=pt(outer-.60,a)
                    holes.append(circ(.098,24,dx,dy))
        if cap and r>2.25:
            ring('MV.'+key+'.Lip',xy,hi,hi+.035,'Silver',outer-.035,outer-.125,name,.009,192)
        return add(name,xy,lo,hi,mat,'gear',[r+.88*m,z,phase,m,holes],'Calibre',min(.014,m*.083))
    cw=train()
    xy={k:v[:2] for k,v in cw.items()}
    posts=[(-7.42,8.8),(7.42,8.8)]
    tether={'Nw':(-8.7,6.1),'Se':(9.65,-5.9),'Ne':(10.3,6.4),'Sw':(-10.2,-6.45),'Winding':(13.1,0)}
    centres=list(xy.values())+posts+list(tether.values())
    for rear,base in [(True,-6.81),(False,-5.18)]:
        add('MV.Rear.Bridge' if rear else 'MV.Front.Bridge',(0,0),base,base+.49,'Steel' if rear else 'Graphite','profile',plate(centres,rear),bevel=.039)
    ring('MV.Rear.Flange',(0,0),-7.2,-6.81,'Satin',18.4,16.68,n=320,bevel=.055)
    ring('MV.Casing',(0,0),-6.81,-2.36,'Ink',18.4,18.08,n=320,bevel=.03)
    ring('MV.Rear.Sill',(0,0),-6.32,-5.18,'Graphite',18.08,16.62,n=320)
    ring('MV.Front.Sill',(0,0),-4.69,-2.36,'Graphite',18.08,16.55,n=320)
    profile,bolts=lattice(cw,posts,tether)
    for i,panel in enumerate(profile):
        name='MV.Lattice.%d'%i
        add(name,(0,0),-3.82,-2.87,'Graphite','profile',panel,bevel=.024)
        for k in cw: pair('MV.'+k+'.Wheel',name,0)
    for key,p,r,b in [('ArcSeat.L',(-14.55,-4.81),.605,.345),('ArcSeat.R',(14.55,-4.81),.605,.42),('YokeSeat',(11.49,-1.23),.83,.465)]:
        ring('MV.'+key+'.Shaft',p,-2.87,-2.64,'Steel',b)
        ring('MV.'+key,p,-2.64,-2.36,'Graphite',r)
    for i,p in enumerate(bolts):
        ring('MV.Setting.Race.%02d'%i,p,-2.87,-2.804,'Ink',.318,.230,n=48,bevel=.009)
        slot('MV.Setting.Bolt.%02d'%i,p,-2.87,-2.784,.212,'Calibre',.712*i)

    for i,p in enumerate(posts):
        ring('MV.BridgeSeat.'+str(i),p,-4.69,-2.36,'Steel',.75)
    for i in range(12):
        a=T*(i+.5)/12
        p=pt(16.32,a)
        # underside screws in peripheral plate
        if hypot(p[0],p[1]+9.55)<7.65:continue
        ring('MV.BackSeat.%02d'%i,p,-6.915,-6.81,'Ink',.314,.23,n=48,bevel=.009)
        slot('MV.BackScrew.%02d'%i,p,-6.955,-6.81,.22,'Calibre',a*.8,True)
    # Lower wheels and auxiliary pinions from the hinge side of the calibre
    for i,(key,p) in enumerate(list(xy.items())+list(tether.items())):
        rad={'Centre':.50,'West':.50,'East':.42,'Barrel':.45}.get(key,.24)
        h= -2.36 if key in ('West','Centre') else (-2.56 if key in xy else -3.94)
        ax=pin(key,p,-6.32,h,rad)
        ring('MV.'+key+'.LowerSeat',p,-6.99,-6.81,'Silver',rad+.21,0,ax,.022)
        ring('MV.'+key+'.Gasket',p,-7.02,-6.99,'Ink',rad+.14,0,ax,.01)
        slot('MV.'+key+'.BackSlot',p,-7.085,-7.02,rad+.065,ax,i*.71,True)
        ring('MV.'+key+'.RearCollar',p,-6.32,-6.135,'Ink',rad+.27,rad,ax,.018)
        ring('MV.'+key+'.RearBearing',p,-6.135,-6.05,'Turned',rad+.16,rad,ax,.008)
        ring('MV.'+key+'.RearBoss',p,-5.52,-5.18,'Steel',rad+.16,rad,ax,.018)
        ring('MV.'+key+'.FrontBearing',p,-4.69,-4.61,'Silver',rad+.27,rad,ax,.016)
        ring('MV.'+key+'.FrontBush',p,-4.61,-4.52,'Ink',rad+.19,rad,ax,.009)
        if key in tether:
            ring('MV.'+key+'.UpperSeat',p,-4.08,-3.94,'Turned',rad+.18,rad,ax)
            slot('MV.'+key+'.Pin',p,-3.94,-3.88,rad+.04,ax,i*.77)
    for layer,lo,hi,mapping in [('Rear',-6.05,-5.55,{'West':(56,6),'Barrel':(66,8),'East':(44,6),'Centre':(28,5),'Nw':(26,4),'Ne':(26,4),'Sw':(36,5),'Se':(32,5),'Winding':(26,4)}),
                                ('Deep',-4.52,-4.13,{'West':(36,5),'Barrel':(42,5),'East':(24,4),'Centre':(24,4),'Nw':(27,4),'Ne':(34,5),'Sw':(48,7),'Se':(44,6),'Winding':(31,5)})]:
        for i,(key,(z,s)) in enumerate(mapping.items()):
            p=(xy|tether)[key]
            rad={'Centre':.50,'West':.50,'East':.42,'Barrel':.45}.get(key,.24)
            # bay next to the pillar restricts Nw/Ne and next to the balance restricts Sw/Se.
            if key=='Nw':z=min(z,27)
            if key=='Sw' and layer=='Rear':z=32
            if key=='Ne':z=min(z,32)
            if key=='Se':z=min(z,38)
            obj=gear(layer+'.'+key,p,z,i*.42,lo,hi,['Steel','Satin','Steel'][i%3],rad,s,rad+.39,.32,cap=False)
            if key in xy:pair(obj,'MV.'+key+'.Wheel')
            if key=='Sw' and layer=='Rear':pair(obj,'MV.Rear.West.Wheel',0)
    for k,(x,y,z,phase) in cw.items():
        p=(x,y);name='MV.'+k;idle='Idle' in k
        rad={'Centre':.50,'West':.50,'East':.42,'Barrel':.45}.get(k,.24)
        ring(name+'.Clutch',p,-4.095,-3.81,'Graphite',rad+.28,rad,name+'.Arbor')
        ring(name+'.Washer',p,-3.81,-3.72,'Silver',rad+.25,rad,name+'.Arbor',.009)
        hi=-3.30 if k=='Barrel' else -3.03
        obj=gear(k,p,z,phase,-3.72,hi,'Satin' if not idle else 'Steel',rad,{'West':7,'East':6,'Centre':6,'Barrel':0}.get(k,5),{'West':1.66,'East':1.14,'Centre':.95}.get(k,.54),{'West':.70,'East':.47,'Centre':.34}.get(k,.23),cap=k!='Barrel')
        if idle:
            pair(obj,'MV.Centre.Wheel',0);pair(obj,'MV.'+k[:-4]+'.Wheel',0)
        if k=='Barrel':
            pair(obj,'MV.Centre.Wheel',0)
            ring(name+'.Drum',p,hi,-2.58,'Turned',6.20,5.55,obj,.046,288)
            ring(name+'.Rim',p,-2.58,-2.525,'Silver',6.155,5.94,obj,.013,288)
            ring(name+'.Bed',p,hi,-3.22,'Ink',5.55,.47,obj,.012,288)
            ring(name+'.Ratchet',p,-3.22,-2.63,'Turned',1.01,.47,obj,.025)
            # A rectangular spring with a continuous Archimedean helix. Height, not a surface line.
            add(name+'.Mainspring',p,-3.22,-2.60,'Silver','spiral',[5.55,1.01,16,.112],obj,.014)
            ring(name+'.Hub',p,-2.63,-2.52,'Silver',.89,.47,obj,.02)
        else:
            r=.5 if idle else {'Centre':.93,'West':1.55,'East':1.18}[k]
            ring(name+'.Hub',p,hi,-2.78,'Turned',r,rad+.015,obj,.024)
            ring(name+'.UpperRace',p,-2.78,-2.73,'Ink',r*.78,rad+.012,obj,.009)
            ring(name+'.Cap',p,-2.73,-2.61,'Silver',r*.725,rad+.014,obj,.023)
            if idle or k=='East':
                ring(name+'.Spot',p,-2.56,-2.48,'Turned',rad*.90,0,name+'.Arbor',.015)
                ring(name+'.Dimple',p,-2.48,-2.46,'Ink',rad*.22,0,name+'.Arbor',.005,n=32)
    pair('MV.Front.Bridge','MV.West.Wheel')
    pair('MV.Rear.Bridge','MV.Rear.Centre.Wheel')
    pair('MV.Barrel.Wheel','MV.BridgeSeat.0',0)
    pair('MV.Barrel.Wheel','MV.BridgeSeat.1',0)
    return parts,pairs


def mainspring(r_outer,r_inner,turns,width):
    n=turns*192
    return [pt(r_inner+(r_outer-r_inner-width)*i/n+w,T*i*turns/n) for w,seq in [(width,range(n+1)),(0,range(n,-1,-1))] for i in seq]

def screw(r,phase):
    th=asin(.117)
    return [[pt(r,phase+a+th+(pi-2*th)*i/48) for i in range(49)] for a in (0,pi)]

def bevel_loop(loop,b):
    out=[]
    for a,(x,y),c in zip(loop[-1:]+loop[:-1],loop,loop[1:]+loop[:1]):
        ux,uy=unit(x-a[0],y-a[1]);vx,vy=unit(c[0]-x,c[1]-y)
        s=b/max(.40,1+ux*vx+uy*vy)
        out.append((x-s*(uy+vy),y+s*(ux+vx)))
    return out

def build(spec):
    import bpy
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    data=bpy.data
    indexed={row['id']:row for row in spec['parts'] if row['id'].startswith('MV.')}
    cols={}
    for k in ('Carrier','Reverse','Auxiliary','Barrel','West','East','Centre'):
        col=cols[k]=data.collections.new('M  ·  '+k)
        bpy.context.scene.collection.children.link(col)
    objects={}
    for name,row in indexed.items():
        k=name.split('.')[1]
        col=cols[('Reverse' if k.startswith(('Rear','Back')) or name.endswith(('.BackSlot','.LowerSeat','.Gasket','.RearCollar','.RearBearing','.RearBoss')) else
            'Auxiliary' if k=='Deep' or k in ['Nw','Ne','Sw','Se','Winding'] else k.replace('Idle','') if k.replace('Idle','') in cols else 'Carrier')]
        me=data.meshes.new(name)
        o=objects[name]=data.objects.new(name,me)
        col.objects.link(o)
        o.data.materials.append(data.materials[row['material']])
        o['interface']='Calibre · mm · Z'
        shape=row['shape'];kind=row['kind'];b=row['edge_mm']
        h=row['size_mm'][2]/2
        vv=[];ff=[];ss=[]
        def face(f,s=False):
            ff.append(f);ss.append(s)
        def loft(loopstack,smooth=False):
            last=None
            for j,(poly,z) in enumerate(loopstack):
                off=len(vv);n=len(poly)
                vv.extend((x,y,z) for x,y in poly)
                if last is not None:
                    for i in range(n):
                        ii=(i+1)%n
                        face((last+i,last+ii,off+ii,off+i),smooth)
                last=off
        def extrude(loops,lo,hi,bev,smoothset=()):
            bottom=[];top=[];caps=[];q=0
            for j,l in enumerate(loops):
                l=orient(l,j==0)
                bd=bevel_loop(l,bev) if bev else l
                n=len(l)
                bottom.extend(range(len(vv),len(vv)+n))
                if bev:
                    loft([(bd,lo),(l,lo+bev),(l,hi-bev),(bd,hi)],j in smoothset)
                else:
                    loft([(l,lo),(l,hi)],j in smoothset)
                top.extend(range(len(vv)-n,len(vv)))
                caps.append([Vector(v) for v in bd]);q+=n
            pts=[v for lp in caps for v in lp]
            for a,c,d in (row.get('cap_triangles') or tessellate_polygon(caps)):
                if (pts[c]-pts[a]).cross(pts[d]-pts[a])<0:c,d=d,c
                face((top[a],top[c],top[d]))
                face((bottom[d],bottom[c],bottom[a]))
        def lathe(r,inner,n,lo,hi,bevel):
            bev=min((hi-lo)*.4,(r-inner)*.35,bevel)
            prof=[(inner+bev if inner else 0,lo),(r-bev,lo),(r,lo+bev),(r,hi-bev),(r-bev,hi),(inner+bev if inner else 0,hi)]
            if inner:prof+=[(inner,hi-bev),(inner,lo+bev)]
            starts=[]
            for R,z in prof:
                starts.append(len(vv))
                if R:vv.extend((x,y,z) for x,y in circ(R,n))
                else:vv.append((0,0,z))
            for j in range(len(prof)-(0 if inner else 1)):
                j2=(j+1)%len(prof);u=starts[j];v=starts[j2]
                for i in range(n):
                    ii=(i+1)%n
                    if prof[j][0]==0:face((u,v+ii,v+i))
                    elif prof[j2][0]==0:face((u+i,u+ii,v))
                    else:face((u+i,u+ii,v+ii,v+i),prof[j][0]==prof[j2][0])
        if kind=='profile':
            extrude(shape,-h,h,b)
        elif kind=='ring':
            lathe(*shape,-h,h,b)
        elif kind=='gear':
            r,z,phase,m,holes=shape
            tooth=involute(z,phase,m)
            extrude([tooth,*holes],-h,h,b)
        elif kind=='spiral':
            extrude([mainspring(*shape)],-h,h,b,{0})
        elif kind=='screw':
            r,phase,down=shape
            zz=-.04*h
            lathe(r,0,96,-h,zz,b)
            for p in screw(r,phase):extrude([p],zz,h,min(h*.32,b,r*.036))
            if down:
                vv[:]=[(x,y,-z) for x,y,z in vv];ff[:]=[f[::-1] for f in ff]
        me.from_pydata(vv,[],ff)
        me.polygons.foreach_set('use_smooth',ss)
        me.update()
    for name,row in indexed.items():
        o=objects[name]
        p=row['parent']
        o.parent=data.objects[p]
        o.location=Vector(row['pivot_mm'])-(Vector(indexed[p]['pivot_mm']) if p in indexed else Vector())
    return objects

if __name__=='__main__':
    import sys,json
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'qa'/'movement.json'
    if 'bpy' not in sys.modules:
        p,q=plan()
        path.write_text(json.dumps(dict(parts=p,pairs=q,units='mm',tolerance_mm=.01),ensure_ascii=False),encoding='utf-8')
    else:
        import bpy,bmesh
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.system='METRIC';bpy.context.scene.unit_settings.scale_length=.001
        e=bpy.data.objects.new('Calibre',None);bpy.context.scene.collection.objects.link(e)
        for name,v in zip(('Silver','Satin','Turned','Steel','Graphite','Ink'),(.9,.66,.58,.28,.13,.045)):
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=(v,v,v,1.)
        sp=json.loads(path.read_text(encoding='utf-8'))
        objs=build(sp)
        for n,o in objs.items():
            bm=bmesh.new();bm.from_mesh(o.data)
            bad=sum(1 for e in bm.edges if not e.is_contiguous)
            if bad: print('Mesh issue',n,bad)
            bm.free()
        sys.path.insert(0,str(path.parent.parent/'src'))
        import check_parts
        report=check_parts.run(sp,True)
        (path.parent/'movement_mesh.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('audit',report['errors'])
        bpy.ops.wm.save_as_mainfile(filepath=str(path.with_suffix('.blend')))

