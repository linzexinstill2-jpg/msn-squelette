"""Isolated, temporary wrist-pin tests on evaluated assembly meshes, no scene changes.
blender -b project.blend --python-exit-code 1 -P qa/band_section.py -- qa/band_section.json
"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from functools import lru_cache

dg=bpy.context.evaluated_depsgraph_get()
mm=bpy.context.scene.unit_settings.scale_length*1000

@lru_cache(None)
def geom(name):
    ev=bpy.data.objects[name].evaluated_get(dg)
    me=ev.to_mesh()
    try:
        points=[(ev.matrix_world@v.co)*mm for v in me.vertices]
        triangles=[tuple(f.vertices) for f in me.polygons]
        return points,triangles,BVHTree.FromPolygons(points,triangles)
    finally:ev.to_mesh_clear()

def hit(object_name,origin,direction):
    r=geom(object_name)[2].ray_cast(origin,direction)[3]
    if r is None:raise ValueError(f'Probe missed {object_name} {tuple(origin)} {tuple(direction)}')
    return r

def extent(seq):
    return dict(min_mm=min(seq),max_mm=max(seq),n=len(seq))

def trial_shape(name,pivot,degrees):
    src,faces,_=geom(name)
    tr=Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees),4,'X') @ Matrix.Translation(-pivot)
    moved=[tr@v for v in src]
    return moved,BVHTree.FromPolygons(moved,faces)

data=dict(mm_per_BU=mm,passed=True,radial=[],lateral=[],temporary_poses=[],errors=[],
          scope='Rigid isolated band-end hinge sweep only. BVH surfaces against left/right horns and case. The clasp is excluded from the sweep. No flexural or continuous motion claims.',
          radial_method='Evaluated pin and bore, rays from the pin axis at a pitch of one degree per section. Polygon sag and bevels are included.',
          lateral_method='Axial rays in the annular seating lands.',
          web_method='Measured vertex-to-surface sample minimum in first 11 mm below pin; no continuous distance bound.')
def check(test,error):
    if not test:data['errors'].append(error)

for k,s in [('N',1),('S',-1)]:
    p='Band.'+k+'.'; pin='Bar.'+k
    pivot=bpy.data.objects[pin].evaluated_get(dg).matrix_world.translation*mm
    for lr,a in [('L',-1),('R',1)]:
        horn='Horn.'+k+lr
        for obj,distances in [(p+'Socket',(.5,4.8,9.55)),(p+'Liner.'+lr,(6.28,7.14,7.90)),(horn,(11.12,12.30,13.67))]:
            for dx in distances:
                origin=pivot+Vector((a*dx,0,0))
                gaps=[];shaft=[];bore=[]
                for deg in range(360):
                    theta=math.radians(deg+.17)
                    dr=Vector((0,math.cos(theta),math.sin(theta)))
                    r0=hit(pin,origin,dr);r1=hit(obj,origin,dr)
                    shaft.append(r0);bore.append(r1);gaps.append(r1-r0)
                data['radial'].append(dict(pin=pin,target=obj,x_mm=origin.x,clearance=extent(gaps),shaft_R=extent(shaft),bore_R=extent(bore)))
                check(min(gaps)>.019 and max(gaps)<.060,'Radial '+obj+' x='+str(origin.x))
        origin=pivot+Vector((8.90*a,1.47*s,0))
        dr=Vector((a,0,0))
        gap=hit(horn,origin,dr)-hit(p+'Socket',origin,dr)
        data['lateral'].append(dict(target=horn,probe_mm=list(origin),gap_mm=gap))
        check(.085<gap<.115,'Lateral gap '+horn)
    web=p+'Web'
    for angle in (-5,-2.5,0,2.5,5):
        pts,tree=trial_shape(web,pivot,angle*s)
        sample=[v for v in pts if v.z>pivot.z-11]
        constraints=[]
        for other in ['Horn.'+k+'L','Horn.'+k+'R','Carrure']:
            target=geom(other)[2]
            hits=tree.overlap(target)
            dist=min(target.find_nearest(v)[3] for v in sample)
            constraints.append(dict(target=other,bvh_triangle_hits=len(hits),sample_count=len(sample),sample_min_mm=dist))
            check(not hits and dist>.025,'Interference at '+str(angle)+' '+web+' '+other)
        data['temporary_poses'].append(dict(part=web,pivot_mm=list(pivot),rotation_X_deg=angle*s,checks=constraints))
    geom.cache_clear()
data['passed']=not data['errors']
dest=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else Path(__file__).with_suffix('.json')
with dest.open('x',encoding='utf-8') as out:json.dump(data,out,ensure_ascii=False,indent=2)
print('Hinge test',data['passed'],'shaft gap min',min(o['clearance']['min_mm'] for o in data['radial']),'axial min',min(o['gap_mm'] for o in data['lateral']),'web min sample',min(c['sample_min_mm'] for pose in data['temporary_poses'] for c in pose['checks']))
if data['errors']:raise RuntimeError(str(data['errors']))
