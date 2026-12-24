"""Full-scene evaluated mesh/seat and temporary mechanism survey. Mesh data never written back."""
import bpy,bmesh,math,sys,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
R=Path(__file__).resolve().parents[1]
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
args=sys.argv[sys.argv.index('--')+1:]
full='full' in args
parts=json.loads((R/'parts.json').read_text(encoding='utf8'))['parts']
O={o.name:o.evaluated_get(dg) for o in bpy.data.objects['MSN'].children_recursive if o.type=='MESH'}
def pt(n):
    o=O[n]
    return [o.matrix_world@v.co for v in o.data.vertices]
def faces(n):return [tuple(f.vertices) for f in O[n].data.polygons]
def bounds(o):
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    return [[f(p[i] for p in pts) for i in range(3)] for f in (min,max)]
boxes={n:bounds(o) for n,o in O.items()}
def overlap(a,b):
    return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>1e-4 for i in range(3))
C={}
def get(n):
    if n not in C:C[n]=BVHTree.FromPolygons(pt(n),faces(n))
    return C[n]
contacts=[];issues=[];meshstats={}
for n,o in O.items():
    if n.startswith(('MV.','Band.','Clasp.')) and not full:continue
    bm=bmesh.new();bm.from_mesh(o.data)
    bad=sum(not e.is_manifold for e in bm.edges)
    norm=sum(not e.is_contiguous for e in bm.edges)
    vol=bm.calc_volume(signed=True)
    bm.free()
    if bad or norm or vol<=0:issues.append([n,bad,norm,round(vol,6)])
    meshstats[n]=[len(o.data.vertices),len(o.data.polygons),bad,norm,vol]
for i,a in enumerate(O):
    for b in list(O)[i+1:]:
        if a.startswith('MV.') and b.startswith('MV.'):continue
        if a.startswith(('Band.','Clasp.')) and b.startswith(('Band.','Clasp.')):continue
        if overlap(boxes[a],boxes[b]):
            hits=get(a).overlap(get(b))
            if hits:contacts.append([a,b,len(hits)])
print('Intersections requiring classification',contacts)
print('Topology:',issues)
def rotate(n,c,deg):
    m=Matrix.Translation(c)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-c)
    points=[m@v for v in pt(n)]
    return BVHTree.FromPolygons(points,faces(n))
def zsep(a,b):return boxes[b][0][2]-boxes[a][1][2]
batons=[p for p in O if p.startswith(('Baton.','Core.Baton.','Tick.'))]
obstacles=batons+['Signature.MSN','Plaque','Spider','Ruby','Lens','Arc.R','Arc.L','Rehaut','Brand.R.Lock','Brand.L.Lock']
check={'hands':[],'balance':[]}
if full:
    for theta in range(0,360,3):
        # Independent index alignment plus superposition, worst-case projected overlap.
        hit=[];trees={}
        for name,d in [('Hour',304.5),('Minute',54)]:
            for n in (name,name+'.Ceramic'):
                trees[n]=rotate(n,Vector((0,0,0)),d-theta)
                for other in obstacles:
                    if trees[n].overlap(get(other)):hit.append([n,other])
        for a in ['Hour','Hour.Ceramic']:
            for b in ['Minute','Minute.Ceramic']:
                if trees[a].overlap(trees[b]):hit.append([a,b])
        check['hands'].append([theta,hit])
    centre=Vector((0,-9.55,-3.43))
    for deg in range(-240,241,10):
        hits=[]
        for a in ['Balance','Balance.Inlay','Balance.Hub']+[k for k in O if k.startswith('Poise.')]:
            ev=rotate(a,centre,deg)
            for b in ['Cage','Cage.Deep','Cage.Barrel','Arc.R','Arc.L','Spider','Hairspring','Stud','MV.Front.Bridge']:
                if ev.overlap(get(b)):hits.append([a,b])
        check['balance'].append([deg,hits])
    print('Virtual sweep errors',[(a,t) for a,q in check.items() for t,hit in q if hit][:10])
mats={k:[x.material.name for x in o.material_slots if x.material] for k,o in O.items()}
design_ids={p['id'] for p in parts}
files=[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.filepath]
report=dict(source=bpy.data.filepath,units=s.unit_settings.system,mm_per_bu=s.unit_settings.scale_length*1000,objects=len(O),catalogue_missing=sorted(design_ids-set(O)),surplus=sorted(set(O)-design_ids),unpacked_external=files,links=[l.filepath for l in bpy.data.libraries],actions=len(bpy.data.actions),material_assignments=mats,topology_exception=issues,mesh_summary=meshstats,
    scope='All positive AABB overlap pairs tested on evaluated triangles, excluding internal MV and internal bracelet pairs surveyed separately. Counts include intentional mating and do not test complete containment. Independent test poses do not represent physically linked clock time. Hairspring deformation not simulated.',
    positive_bounds_contacts=contacts,poses=check,axial_mm=dict(hour_to_minute=zsep('Hour','Minute'),marker_to_hour=min(zsep(n,'Hour') for n in batons),marker_to_minute=min(zsep(n,'Minute') for n in batons),logo_to_hour=zsep('Signature.MSN','Hour'),logo_to_minute=zsep('Signature.MSN','Minute'),hub_to_lens=zsep('Cabochon.Center','Lens'),minute_to_lens=zsep('Minute','Lens'),wheel_to_cradle=zsep('Balance','Cage'),inlay_to_hairspring=zsep('Balance.Inlay','Hairspring'),hairspring_to_spider=zsep('Hairspring','Spider')))
(R/'qa'/(args[0]+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')


if full:
    seats=[]
    for p in parts:
        if 'seat_probe_xz_mm' not in p:continue
        x,z=p['seat_probe_xz_mm']
        sign=1 if p['center_mm'][1]>0 else -1
        o=Vector((x,19*sign,z));d=Vector((0,sign,0))
        u=get('Carrure').ray_cast(o,d)[0];v=get(p['id']).ray_cast(o,d)[0]
        seats.append(dict(ear=p['id'],point=[x,z],clearance_mm=sign*(v.y-u.y)))
    report['lug_joints']=seats
    print('Lug joints',seats)
    # Exact kinematic envelope, including the two ceramic inlays; minimum Z separation whenever paths coincide.
    report['dial_degrees']={}
    for n in ['Hour','Minute']:
        tip=max(pt(n),key=lambda p:p.x*p.x+p.y*p.y)
        report['dial_degrees'][n]=math.degrees(math.atan2(tip.x,tip.y))%360
    ids=batons
    collisions=[]
    for i,a in enumerate(ids):
        for b in ids[:i]:
            if a.endswith(b) or b.endswith(a):continue
            if get(a).overlap(get(b)):collisions.append([a,b])
    report['dial_actual_overlaps']=collisions
    report['passed']=all([not issues,not files,not report['links'],not report['actions'],not collisions,not report['catalogue_missing'],not report['surplus'],
        all(not h for q in check.values() for t,h in q),all(abs(a['clearance_mm'])<.002 for a in seats),all(d>0 for d in report['axial_mm'].values()),
        abs(report['dial_degrees']['Hour']-304.5)<.02,abs(report['dial_degrees']['Minute']-54)<.02])
    (R/'qa'/(args[0]+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print('Survey',report['passed'],report['dial_degrees'])
    if not report['passed']:raise ValueError('See survey details')

