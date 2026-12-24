"""MSN | Ice-grey fluted fluorosilicone loop and deployant. Units in mm.
The two ruled skins terminate on true circular contact profiles. Pins, bushings,
cover, return blades and release keys are kept as independent solids.
"""
from math import sin,cos,pi,hypot,sqrt
from collections import defaultdict

def smooth(x):
    t=max(0,min(1,x))
    return t*t*(3-2*t)

def drift(z,side):
    # A relaxed closed display pose. Heel and buckle are rigid, only the strap bends.
    lead=.56 if side>0 else 0
    return lead*smooth((-z-9)/14)-(lead+3.4)*smooth((-z-21)/31)
def section(d,u):
    # Piecewise tangent-matched design centreline, measured outwards from the lugs.
    sy=d['side']; Y=d['lug'][1]*sy; Z=d['lug'][2]
    F=d['joint'][1]*sy; K=d['joint'][2]; A=d['apex']
    T=(4.25,-4.5)
    if u<=1:
        y,z=Y+T[0]*u,Z+T[1]*u
        ty,tz=T
    elif u>=3:
        y,z=F+4.0*(4-u),K
        ty,tz=-4.0,0
    else:
        if u<2:
            points=((Y+T[0],Z+T[1]),(Y+T[0]*2,Z+T[1]*2),(A,-18.3),(A,-26.6))
            t=u-1
        else:
            points=((A,-26.6),(A,-42.3),(F+12.3,K),(F+4,K))
            t=u-2
        q=1-t
        def vals(i):
            a,b,c,e=[pt[i] for pt in points]
            return (a*q**3+3*b*q*q*t+3*c*q*t*t+e*t**3,3*((b-a)*q*q+2*(c-b)*q*t+(e-c)*t*t))
        y,ty=vals(0)
        z,tz=vals(1)
    l=hypot(ty,tz)
    width=d['widths'][0]+(d['widths'][1]-d['widths'][0])*smooth((u-.895)/.54)+(d['widths'][2]-d['widths'][1])*smooth((u-1.435)/.73)
    return y,z,ty/l,tz/l,width/2

def contour(d,u):
    # Elliptical corners, 12 continuous flutes on each face, eased into lands.
    y,z,ty,tz,w=section(d,u)
    ft=smooth((u-.25)/.32)*smooth((3.55-u)/.74)
    nx=d['flutes']*16
    h=d['half']
    for sign in [1,-1]:
        for j in range(nx+1):
            q=2*j/nx-1
            v=(1-cos(2*pi*d['flutes']*j/nx))*.5
            rib=(v**.91)*smooth((1-abs(q))/.060)
            yield sign*(w-.99)*q,sign*(h+rib*ft*(.255 if sign>0 else .135))
        for j in range(1,5):
            yield sign*(w-.99+.47*j/4),sign*h
        for j in range(1,10):
            a=pi*j/18
            yield sign*(w-.52+.52*sin(a)),sign*(h-.52+.52*cos(a))
        for j in range(1,72): yield sign*w,sign*(h-.52)*(1-j/36)
        for j in range(10):
            a=pi*j/18
            yield sign*(w-.52+.52*cos(a)),sign*(-h+.52-.52*sin(a))
        for j in range(1,4):
            yield sign*(w-.52-.47*j/4),-sign*h

def spin(d,u,x,y,z,z_mid):
    # Section-based sweep: every fluted profile keeps a single local frame.
    # The very first and last sections retain rigid circular socket seats.
    if 'display_angle' not in d:
        return x+drift(z,d['side']),y,z
    from math import radians
    k=smooth((-z_mid-10.7)/43.95)
    a=radians(d['display_angle'])*k
    dx=d['display_x']*k+(7.75 if d['side']>0 else 1.8)*sin(pi*k)
    return dx+x*cos(a)+(z-z_mid)*sin(a),y,z_mid+(z-z_mid)*cos(a)-x*sin(a)

def web(d):
    # Both ends are concave, fitting the socket and clasp trunnion respectively.
    sides=d['side']
    for j in range(179):
        if j<10:
            u=0 if j==0 else .362+j*.037
        elif j<166:
            u=.732+(3.36-.732)*(j-10)/156
        else:
            u=3.36+.0172*(j-166) if j!=178 else 4.
        y,z,ty,tz,w=section(d,u)
        out=[]
        for x,e in contour(d,u):
            t=(sqrt((d['radius']+.003)**2-e*e) if u==0 else (-sqrt((d['end_radius']+.003)**2-e*e) if u==4 else 0))
            out.append(spin(d,u,x,sides*(y+ty*t-tz*e),z+tz*t+ty*e,z))
        yield out

def plan():
    rows=[]
    pairs=[]
    def add(name,kind,pivot,mt,rc,ctr,sz,notes='Fixed seating',ax='X'):
        rows.append(dict(id=name,center_mm=list(ctr),size_mm=list(sz),pivot_mm=list(pivot),material=mt,parent='Bracelet',shape=kind,design=rc,axis=ax,connection=notes))
    def surf(a,b):
        pairs.append(dict(a=a,b=b,mode='surface'))
    def rot(name,center,mt,profile,notes):
        # cylindrical radial section (axial x, r), local radial centre in y,z
        rad=max(t[1] for t in profile)
        xa,xb=min(t[0] for t in profile),max(t[0] for t in profile)
        ctr=[(xa+xb)*.5,*center]
        add(name,'turn',ctr,mt,dict(profile=profile),ctr,[xb-xa,2*rad,2*rad],notes)
    def box(name,mt,center,dims,bev,notes='Interlock',pivot=None):
        add('Clasp.'+name,'block',pivot or center,mt,dict(bevel=bev),center,dims,notes)
    def tube(name,mt,yz,a,b,r,hole,bevel,notes):
        b1=bevel
        rot(name,yz,mt,[(a,hole),(a,r-b1),(a+b1*.33,r-b1*.33),(a+b1,r),(b-b1,r),(b-b1*.33,r-b1*.33),(b,r-b1),(b,hole)],notes)
    for s,end,side in ((1,7.70,'N'),(-1,-15.7,'S')):
        p='Band.'+side+'.'
        y,z=24.2*s,-5.6
        kz=-54.65
        d=dict(side=s,lug=[0,y,z],joint=[0,end,kz],apex=34.09,widths=[20.35,22.95,18.92],flutes=12,half=1.255,radius=2.04,end_radius=1.74)
        # Analytic envelope using the circular terminals, not post-build mesh bounds.
        a,b=4.25/hypot(4.25,4.5),4.5/hypot(4.25,4.5)
        nearest=24.2+a*sqrt(2.043**2-1.255**2)-b*1.255
        ztop=z-b*sqrt(2.043**2-1.255**2)+a*1.255
        yl=end*s+sqrt(1.743**2-1.255**2)
        yh=34.09+1.255+.255
        zb=kz-1.255-.2125
        add(p+'Web','web',d['lug'],'Frost',d,[0,s*(yl+yh)/2,(ztop+zb)/2],[24.5,yh-yl,ztop-zb],'Concave seat on socket / hinge, 0.003 radial bond line')
        profile=[(-10.30,.95),(-10.30,1.90),(-10.25,2.),(-10.16,2.04),(10.16,2.04),(10.25,2.),(10.30,1.90),(10.30,.95),(8.48,.95),(8.48,1.44),(5.75,1.44),(5.75,.95),(-5.75,.95),(-5.75,1.44),(-8.48,1.44),(-8.48,.95)]
        rot(p+'Socket',(y,z),'Crystal',profile,'Bond to band at R2.04, bore R0.95 around pin')
        for t,lr in [(-1,'L'),(1,'R')]:
            prof=[(5.76,.95),(5.76,1.32),(5.86,1.426),(6.04,1.426),(6.15,1.31),(8.02,1.31),(8.13,1.426),(8.36,1.426),(8.47,1.32),(8.47,.95)]
            rot(p+'Liner.'+lr,(y,z),'Silver',[(t*x,r) for x,r in prof],'Bush press-fit clearance 0.014')
            tube(p+'Collar.'+lr,'Graphite',(y,z),*sorted((t*6.17,t*8.00)),1.42,1.31,.052,'Seat on liner')
            surf(p+'Socket',p+'Liner.'+lr)
        surf(p+'Socket',p+'Web')
        tube(p+'Barrel','Silver',(end,kz),-9.50,9.50,1.74,.81,.039,'Band termination')
        surf(p+'Web',p+'Barrel')
        tube(p+'Axle','Graphite',(end,kz),-10.47,10.47,.79,0,.014,'Slip fit R0.81')
        surf(p+'Axle',p+'Barrel')
        for t,lr in [(-1,'L'),(1,'R')]:
            tube(p+'Knuckle.'+lr,'Satin',(end,kz),*sorted([t*9.56,t*10.47]),1.53,.81,.077,'Deployant bearing')
            tube(p+'Endcap.'+lr,'Silver',(end,kz),*sorted([t*10.47,t*10.68]),1.13,0,.09,'Pin capture')
            tube(p+'Center.'+lr,'Graphite',(end,kz),*sorted([t*10.68,t*10.709]),.34,0,.012,'Pin end')
            pairs.append(dict(a=p+'Barrel' if t>0 else p+'Knuckle.'+lr,b=p+'Knuckle.'+lr if t>0 else p+'Barrel',mode='gap',axis='X',min_mm=.04,max_mm=.08))
    # Deployant cover has a brushed spine, flanking rails and tucked double leaves.
    box('Spine','Satin',(0,-4,-56.64),(18.85,19.75,1.72),.61,'Outer clasp lid')
    box('Claw','Pearl',(0,-4,-55.53),(17.80,18.8,.5),.15,'Return plate')
    box('Tongue','Satin',(0,-4,-54.95),(6.55,19.55,.66),.21,'Lock leaf')
    for t,lr in [(-1,'L'),(1,'R')]:
        box('Rail.'+lr,'Silver',(t*10.015,-4,-54.65),(.91,20.34,2.04),.104,'Knuckle roots, tangent seam on both y ends')
        box('Return.'+lr,'Pearl',(t*7.79,-4,-54.72),(2.14,19.60,1.12),.37,'Folding leaf')
        box('Cheek.'+lr,'Graphite',(t*9.6025,-4,-56.315),(.355,17.32,1.29),.060,'Side rail to lid, flush X and Z joints')
        box('Catch.'+lr,'Silver',(t*10.775,-4,-54.66),(.61,4.68,1.58),.24,'Opposed release')
        box('Blade.'+lr,'Satin',(t*5.02,-4,-54.98),(2.18,17.13,.60),.17,'Inner leaf')
        for k in (-1,1):
            y=-4+k*8.35
            tube('Clasp.Peg.'+lr+str(k),'Silver',(y,-54.65),*sorted([10.47*t,10.585*t]),.5,0,.05,'Rivet')
    box('Keeper','Silver',(0,-4,-57.95),(20.48,6.1,.90),.222,'Raised locking cover')
    for t,lr in [(-1,'L'),(1,'R')]:
        box('Hook.'+lr,'Silver',(t*10.03,-4,-56.585),(.42,6.10,1.83),.123,'Lid retaining clips, seated on keeper')
        def contact(a,b,axis,point):
            pairs.append(dict(a='Clasp.'+a,b='Clasp.'+b,axis=axis,probe_mm=point,mode='seat',max_mm=.005))
        contact('Cheek.'+lr,'Rail.'+lr,'Z',[t*9.69,-6])
        contact('Keeper','Hook.'+lr,'Z',[t*9.99,-4])
        contact('Hook.'+lr,'Rail.'+lr,'Z',[t*10.03,-4])
        contact('Claw','Return.'+lr,'Z',[t*7.75,-6])
        contact('Claw','Blade.'+lr,'Z',[t*5.04,-6])
    contact('Keeper','Spine','Z',[0,-4])
    contact('Spine','Claw','Z',[0,-4])
    contact('Claw','Tongue','Z',[0,-4])
    box('InsideKeeper','Pearl',(0,-2.54,-53.765),(18.36,5.77,.79),.25,'Brushed safety overfold')
    box('InsidePost','Steel',(0,-2.54,-54.39),(5.92,4.34,.46),.085,'Overfold seat')
    contact('Tongue','InsidePost','Z',[0,-2.54])
    contact('InsidePost','InsideKeeper','Z',[0,-2.54])
    for row in rows:
        if row['shape']=='web':
            d=row['design']
            d['joint'][1]+=4.0
            d['apex']=33.86 if d['side']>0 else 34.32
            if d['side']>0:d['widths']=[20.35,21.65,18.92]
            def lateral(u,sign):
                y,z,ty,tz,w=section(d,u)
                return drift(z,d['side'])+sign*w
            low=min(lateral(i/1000,-1) for i in range(4001))
            high=max(lateral(i/1000,1) for i in range(4001))
            row['center_mm'][0]=(low+high)/2;row['size_mm'][0]=high-low
            row['design']['rear_x']=-3.4
        elif row['center_mm'][2]<-45:
            row['center_mm'][0]-=3.4;row['pivot_mm'][0]-=3.4
            row['center_mm'][1]+=4.0;row['pivot_mm'][1]+=4.0
            if row['shape']=='turn':
                row['design']['profile']=[(x-3.4,r) for x,r in row['design']['profile']]
    for pr in pairs:
        if pr.get('mode')=='seat':pr['probe_mm'][0]-=3.4;pr['probe_mm'][1]+=4.0
    return rows,pairs

def skin(d):
    loops=list(web(d)); n=len(loops[0])
    vertices=[v for loop in loops for v in loop]
    faces=[(i,j,j+n,i+n) for i in range((len(loops)-1)*n) for j in (i+1 if (i+1)%n else i+1-n,)]
    for u,k in [(0,0),(4,n*(len(loops)-1))]:
        y,z,ty,tz,w=section(d,u)
        data=defaultdict(list)
        for index,(x,e) in enumerate(contour(d,u)):
            data[round(x,7)].append((e,k+index))
        last=None
        for col in sorted(data):
            vals=sorted(data[col])
            if len(vals)==2:
                (elo,low),(ehi,high)=vals
                row=[low]
                x=col
                for j in range(1,72):
                    e=elo+(ehi-elo)*j/72
                    t=sqrt((d['radius']+.003)**2-e*e) if u==0 else -sqrt((d['end_radius']+.003)**2-e*e)
                    row.append(len(vertices))
                    vertices.append(spin(d,u,x,d['side']*(y+ty*t-tz*e),z+tz*t+ty*e,z))
                row.append(high)
            else:
                row=[idx for e,idx in vals]
            assert len(row)==73
            if last is not None:
                faces.extend((row[i],row[i+1],last[i+1],last[i]) for i in range(72))
            last=row
    return vertices,faces

def revolve(prof,center,n=128):
    vert=[]; faces=[]; rows=[]
    for x,r in prof:
        row=[]
        if r==0:
            row=[len(vert)]*n
            vert.append((x,*center))
        else:
            for k in range(n):
                a=k*2*pi/n
                row.append(len(vert))
                vert.append((x,center[0]+r*cos(a),center[1]+r*sin(a)))
        rows.append(row)
    for top,bot in zip(rows,rows[1:]+[rows[0]]):
        for k in range(n):
            face=tuple(dict.fromkeys((top[k-1],bot[k-1],bot[k],top[k])))
            if len(face)>=3:faces.append(face)
    return vert,faces

def build(spec):
    import bpy,bmesh
    parent=bpy.data.objects['Bracelet']
    groups={}
    for n in ['Band.N','Band.S','Clasp']:
        c=bpy.data.collections.new({'Band.N':'12 • Ice | Upper strap','Band.S':'06 • Ice | Lower strap','Clasp':'Deployant • Double leaf'}[n])
        parent.users_collection[0].children.link(c)
        groups[n]=c
    for row in spec['parts']:
        name=row['id']
        group=next((c for n,c in groups.items() if name.startswith(n+'.')),None)
        if group is None:continue
        x,y,z=row['center_mm']; px,py,pz=row['pivot_mm']
        d=row['design']
        block=row['shape']=='block'
        if block:
            a,b,c=row['size_mm']
            v=[(x+sx*a/2,y+sy*b/2,z+sz*c/2) for sz in (-1,1) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            f=[(0,1,2,3),(4,5,6,7)]+[(k,(k+1)%4,(k+1)%4+4,k+4) for k in range(4)]
        elif row['shape']=='web': v,f=skin(d)
        else: v,f=revolve(d['profile'],(y,z))
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([(a-px,b-py,c-pz) for a,b,c in v],[],f)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        for edge in bm.edges:
            if edge.calc_face_angle(0)>.56:edge.smooth=False
        for face in bm.faces:face.smooth=not block
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        group.objects.link(obj)
        obj.parent=parent
        obj.location=(px,py,pz)
        obj['fit']=row['connection']
        mesh.materials.append(bpy.data.materials[row['material']])
        if block:
            bev=obj.modifiers.new('Edge break | satin radius','BEVEL')
            bev.width=d['bevel'];bev.segments=7
            bev.harden_normals=True
            normals=obj.modifiers.new('Face weighting','WEIGHTED_NORMAL')
            normals.keep_sharp=True
        if row['shape']=='web':
            obj['longitudinal flutes']=d['flutes']

