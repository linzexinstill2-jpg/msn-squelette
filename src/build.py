"""Background Blender 5.2. One unit per mm. All files relative to the project version."""
import bpy,bmesh,json,sys,os
from pathlib import Path
from math import *
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'src'))
import movement,fit,studio
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
clay='clay' in args
spec=json.loads((R/'parts.json').read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.001;sc.unit_settings.length_unit='MILLIMETERS'
sc.frame_start=sc.frame_end=1
bpy.context.preferences.filepaths.save_version=0
def coll(name,pc):
    c=bpy.data.collections.new(name)
    pc.children.link(c)
    return c
def empty(name,col,p=None,pos=(0,0,0)):
    a=bpy.data.objects.new(name,None);col.objects.link(a)
    a.empty_display_type='PLAIN_AXES';a.empty_display_size=1.1
    a.parent=p;a.location=pos
    return a
main=coll('MSN   /   SQUELETTE',sc.collection)
root=empty('MSN',main)
origin={'Crown':(25.525,0,-3.55),'Oscillator':(0,-9.55,-3.43),'HourAxis':(0,0,-.024),'MinuteAxis':(0,0,.491)}
for i,k in enumerate(('Housing','Hinges','Bracelet','Crown','Reverse','Calibre','Escapement','Oscillator','Bridges','Brand','Dial','Hands','HourAxis','MinuteAxis','CrystalStack')):
    empty(k,coll('%02d    %s'%(i+1,k),main),root,origin.get(k,(0,0,0)))
studio.materials(set(p['material'] for p in spec['parts']),clay)
def map_pt(pt,axis):
    return (pt[2],pt[0],pt[1]) if axis=='X' else pt
def geometry(p):
    v=[];f=[];ax=p['axis'];k=p['kind']
    if k=='prism':
        pts,tri,edges,offset=spec['shapes'][p['id']]
        n=len(pts)
        z0,z1=p['section_mm'];w=p['edge_break']
        levels=[(z0,offset),(z0+w,pts),(z1-w,pts),(z1,offset)] if w else [(z0,pts),(z1,pts)]
        v=[map_pt((x,y,z),ax) for z,section in levels for x,y in section]
        kmax=len(levels)-1
        f=[t[::-1] for t in tri]+[[i+kmax*n for i in t] for t in tri]
        for j in range(kmax):
            for a,b in edges:f.append((a+j*n,b+j*n,b+(j+1)*n,a+(j+1)*n))
    if k=='turn':
        x,y=p['xy'];n=p['segments'];inds=[]
        for r,z in p['profile_mm']:
            if r==0:v.append(map_pt((x,y,z),ax));inds.append([len(v)-1]*n)
            else:
                inds.append(list(range(len(v),len(v)+n)))
                v.extend(map_pt((x+r*cos(tau*i/n),y+r*sin(tau*i/n),z),ax) for i in range(n))
        for a,b in zip(inds,inds[1:]+inds[:1]):
            for j in range(n):
                face=list(dict.fromkeys([a[j-1],a[j],b[j],b[j-1]]))
                if len(face)>2:f.append(face)
    if k=='coil':
        x,y,_=p['pivot_mm'];z=p['center_mm'][2];h=p['size_mm'][2]/2
        n=p['turns']*180
        for i in range(n+1):
            u=i/n;a=tau*p['turns']*u;r=(1-u)*p['radii'][0]+u*p['radii'][1]
            for s,t in ((-1,-1),(1,-1),(1,1),(-1,1)):
                w=r+s*p['thickness']/2
                v.append((x+w*sin(a),y+w*cos(a),z+t*h))
            if i:
                for j in range(4):
                    a=4*i+j;b=4*i+(j+1)%4
                    f.append((a-4,b-4,b,a))
        f.extend([(3,2,1,0),tuple(range(4*n,4*n+4))])
    if k=='gem':
        x,y,_=p['pivot_mm'];n=16
        for h,r,off in [(-1.235,.125,0),(-.872,.756,.5),(-.771,.998,0),(-.714,.998,0),(-.524,.743,.5),(-.398,.412,0)]:
            v.extend((x+r*cos(tau*(i+off)/n),y+r*sin(tau*(i+off)/n),h+(.066*(-1)**i if off else 0)) for i in range(n))
        for i in range(5):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n
                if i==2:f.append([a,b,b+n,a+n])
                elif i in (0,3):f.extend([[a,b,a+n],[a+n,b,b+n]])
                else:f.extend([[a,b,b+n],[b+n,a+n,a]])
        f.extend([list(reversed(range(n))),list(range(5*n,6*n))])
    return v,f
def make(p):
    name=p['id']
    v,f=geometry(p)
    po=Vector(p['pivot_mm'])
    m=bpy.data.meshes.new(name);m.from_pydata([Vector(a)-po for a in v],[],f)
    ob=bpy.data.objects.new(name,m)
    par=bpy.data.objects[p['parent']];par.users_collection[0].objects.link(ob)
    ob.parent=par;ob.location=po-par.location
    ob.data.materials.append(bpy.data.materials[p['material']])
    ob['mm • axis']=p['axis']
    if p['kind']!='gem':
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if p.get('facets')=='grooves':
            for e in bm.edges:
                if abs(e.verts[0].co.x-e.verts[1].co.x)<.000001:e.smooth=False
        else:
            for e in bm.edges:
                if e.calc_face_angle(0)>.40:e.smooth=False
        for a in bm.faces:a.smooth=True
        bm.to_mesh(m);bm.free()
    m.update()
    if p.get('cut')=='tube':
        # Applied through bore with stem clearance and no hidden operands
        bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=1.416,depth=7,location=(21,0,-3.55),rotation=(0,pi/2,0))
        o=bpy.context.object
        md=ob.modifiers.new('Winding bore','BOOLEAN');md.operation='DIFFERENCE';md.object=o;md.solver='EXACT'
        bpy.context.view_layer.objects.active=ob
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(o,do_unlink=True)
    if p.get('bevel',0)>0 and p['kind']!='prism':
        md=ob.modifiers.new('Anglage   /   %.3f mm'%p['bevel'],'BEVEL')
        md.width=p['bevel'];md.segments=4 if p['bevel']>=.035 else 3;md.limit_method='ANGLE';md.angle_limit=.4;md.harden_normals=True
        md.use_clamp_overlap=False
        if name=='Carrure':md.width=.204
        wn=ob.modifiers.new('Face weighting','WEIGHTED_NORMAL');wn.keep_sharp=True;wn.weight=55
    return ob
for p in spec['parts']:
    if p['parent'] in ['Housing','Hinges','Reverse','CrystalStack','Crown']:make(p)
fit.build(spec)
movement.build(spec)
for c in list(sc.collection.children):
    if c.name.startswith('M  '):
        bpy.data.objects['Calibre'].users_collection[0].children.link(c);sc.collection.children.unlink(c)
for p in spec['parts']:
    if p['parent'] in ['Dial','Escapement','Oscillator','Bridges','Brand','Hands','HourAxis','MinuteAxis']:make(p)
for p in spec['parts']:
    ob=bpy.data.objects[p['id']]
    ob['BOM']=p['id'];ob['Group']=p['parent']
    if p.get('angle_clockwise'):ob['Dial / Clockwise']=p['angle_clockwise']
    if p['material'] in ('Glass','Crystal'):ob.visible_shadow=False
    if p['material']=='Glass':ob.display_type='WIRE'
for ob in bpy.data.objects:ob.select_set(False)
bpy.context.view_layer.objects.active=root
bpy.context.view_layer.update()
studio.setup(sc,clay)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.overlay.show_overlays=False;v.clip_start=.02;v.clip_end=4000;v.region_3d.view_distance=120
            v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=13
            v.shading.light='STUDIO';v.shading.color_type='MATERIAL'
sc.render.filepath='//clay/' if clay else '//stills/'
bpy.ops.wm.save_as_mainfile(filepath=str(R/('MSN_Clay.blend' if clay else 'MSN_Silver.blend')),compress=True)
if 'test' in args:
    import check_parts
    rep=check_parts.run(spec,True)
    print('ERRORS:',rep['errors'])
    (R/'qa/assembly_test.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8')

