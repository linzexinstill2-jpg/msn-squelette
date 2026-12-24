"""Read-only QA on independently reopened blend. SHA-256 identity for physical parts."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[-1])
sc=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
obs={o.name:o.evaluated_get(dg) for o in bpy.data.objects['MSN'].children_recursive if o.type=='MESH'}
spec=json.loads((root/'parts.json').read_text(encoding='utf8'))
expected={p['id']:p for p in spec['parts']}
sources={};mismatch=[];unknown=[];points=[]
def bvh(n):
    o=obs[n]; return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
def row_hash(name,o):
    me=o.data
    v=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',v)
    x=np.asarray(o.matrix_world)
    xyz=v.reshape((-1,3))@x[:3,:3].T+x[:3,3]
    points.append(xyz)
    a=np.rint(xyz*1e5).astype(np.int64)
    a=a[np.lexsort((a[:,2],a[:,1],a[:,0]))]
    sizes=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',sizes);sizes.sort()
    fp=hashlib.sha256(a.tobytes()+sizes.tobytes()).hexdigest()
    src=expected[name]
    if not o.data.materials or o.data.materials[0].name!=src['material']:mismatch.append([name,'Material'])
    if (o.matrix_world.translation-Vector(src['pivot_mm'])).length>.0002:mismatch.append([name,'pivot'])
    return dict(sha256=fp,vertices=len(v)//3,polygons=len(sizes),origin=[round(float(z),6) for z in x[:3,3]],parent=o.parent.name,material=o.data.materials[0].name)
for k in sorted(obs):sources[k]=row_hash(k,obs[k])
def camera(n):
    cam=bpy.data.objects['Camera.'+n]
    p=(np.concatenate(points)-np.asarray(cam.location))@np.asarray(cam.matrix_world.to_3x3())
    a=cam.data
    xy=p[:,:2]/(a.ortho_scale if a.type=='ORTHO' else (-p[:,2:3]*a.sensor_width/a.lens))
    xy=xy-np.array([a.shift_x,a.shift_y])
    xy[:,1]*=16/9
    return dict(left=float(.5+xy[:,0].min()),right=float(.5-xy[:,0].max()),top=float(.5-xy[:,1].max()),bottom=float(.5+xy[:,1].min()),height=float(np.ptp(xy[:,1])))
cams={n:camera(n) for n in ['Hero','Front','Side','Back']}
files=[str(i.filepath) for i in bpy.data.images if i.source=='FILE' and i.filepath and not i.packed_file]
lib=[l.filepath for l in bpy.data.libraries]
checks={};seams={};assembly_contacts=[]
if 'silver' in dest.stem.lower():
    # Test both webs against themselves excluding neighbouring polygons. Independent socket and barrel seats.
    strand={n:bvh(n) for n in obs if n.startswith(('Band.','Clasp.'))}
    for n in ('Band.N.Web','Band.S.Web'):
        t=strand[n];faces=[set(p.vertices) for p in obs[n].data.polygons]
        pairs=t.overlap(t)
        bad=[(i,j) for i,j in pairs if i<j and faces[i].isdisjoint(faces[j])]
        checks[n]=dict(non_adjacent_overlaps=len(bad),examples=bad[:8])
        for p in [n[:-3]+'Socket',n[:-3]+'Barrel']:
            # Contact radius, measured normal to the actual circular terminal from rays at five axial stations.
            is_lug=p.endswith('Socket')
            si=1 if '.N.' in n else -1
            direction=Vector((0,4.25*si,-4.5)).normalized() if is_lug else Vector((0,si,0))
            def pt(x):return obs[p].matrix_world@Vector((x,0,0))
            vals=[]
            for x in [-8,-4,0,4,8]:
                r=pt(x)+direction*1.6
                a=strand[p].ray_cast(r,direction)[0]
                b=t.ray_cast(r,direction)[0]
                vals.append(round((b-a).dot(direction),6) if b is not None and a is not None else None)
            seams[p]=vals
        del pairs,faces
    for i,a in enumerate(strand):
        for b in list(strand)[:i]:
            h=strand[a].overlap(strand[b])
            if h:assembly_contacts.append([a,b,len(h)])
report=dict(source=Path(bpy.data.filepath).name,method='Sorted evaluated world vertices rounded to 0.00001 mm, plus sorted face degree counts; parent, material labels and origins stored separately. Counts are not a machining tolerance.',parts=len(obs),missing=sorted(set(expected)-set(obs)),extra=sorted(set(obs)-set(expected)),mismatch=mismatch,unpacked=files,libraries=lib,actions=len(bpy.data.actions),cameras=cams,web_self_test=checks,axial_samples_mm=[-8,-4,0,4,8],bond_line_mm=seams,assembly_bvh_contacts=assembly_contacts,signatures=sources)
report['passed']=not (mismatch or lib or files or report['missing'] or report['extra'] or report['actions']) and all(v['non_adjacent_overlaps']==0 for v in checks.values()) and all(q is not None and .001<q<.006 for j in seams.values() for q in j) and all(min(v.values())>0 for v in cams.values())
dest.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('Verify',report['passed'],'cameras',cams,'mismatch',mismatch[:5],'self',checks,'seams',seams,'contacts',len(assembly_contacts))
if not report['passed']:raise ValueError('See '+str(dest))
