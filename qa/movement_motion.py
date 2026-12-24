import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector,Matrix 
from math import pi
import json
from pathlib import Path
root=Path(__file__).resolve().parent
sc=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
objects={o.name:o.evaluated_get(dg) for o in bpy.data.objects if o.name.startswith('MV.') and o.type=='MESH'}
def points(o):
 return [o.matrix_world@v.co for v in o.data.vertices]
def faces(o):return [tuple(f.vertices) for f in o.data.polygons]
def tree(name):
 o=objects[name]
 return BVHTree.FromPolygons(points(o),faces(o))
def box(o):
 p=[o.matrix_world@Vector(v) for v in o.bound_box]
 return [[f(x[i] for x in p) for i in range(3)] for f in (min,max)]
trees={k:tree(k) for k in objects}
bound={k:box(o) for k,o in objects.items()}
def overlaps(a,b):
 return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>1e-5 for i in range(3))
intersections=[]
for a in objects:
 for b in objects:
  if a>=b or not overlaps(bound[a],bound[b]): continue
  hits=len(trees[a].overlap(trees[b]))
  if hits: intersections.append([a,b,hits])
def category(a,b):
 if a.endswith('.Arbor') and b.startswith(a[:-5]):return 'press fit of fixed axle and collar'
 if set([a,b])==set(['MV.Barrel.Bed','MV.Barrel.Drum']):return 'bed to drum press fit'
 if 'MV.Barrel.Mainspring' in (a,b) and ('MV.Barrel.Drum' in (a,b) or 'MV.Barrel.Ratchet' in (a,b)):return 'spring anchor'
 if a=='MV.Casing' and b in ('MV.Front.Bridge','MV.Rear.Bridge','MV.Front.Sill','MV.Rear.Sill'):return 'retaining sleeve'
 if a=='MV.Front.Sill' and b.startswith('MV.Lattice.'): return 'lattice rim seat'
 return 'inspect'
unexpected=[(a,b,n) for a,b,n in intersections if category(a,b)=='inspect']
print('Unclassified contacts',unexpected)
context_hits=[]
for o in bpy.data.objects:
 if o.type!='MESH' or o.name in objects:continue
 ev=o.evaluated_get(dg)
 candidates=[k for k in objects if overlaps(bound[k],box(ev))]
 if not candidates: continue
 t=BVHTree.FromPolygons(points(ev),faces(ev))
 for k in candidates:
  hits=len(t.overlap(trees[k]))
  if hits:context_hits.append([o.name,k,hits])
print('External MV contact(s)',context_hits)
if bpy.data.objects.get('Cage.Barrel'):
 objects['Cage.Barrel']=bpy.data.objects['Cage.Barrel'].evaluated_get(dg)
 trees['Cage.Barrel']=tree('Cage.Barrel')
train={'Centre':34,'Barrel':-92,'WestIdle':-20,'West':80,'EastIdle':-18,'East':46}
pairs=[('Centre','Barrel'),('Centre','EastIdle'),('EastIdle','East'),('Centre','WestIdle'),('WestIdle','West')]
wheels={k:objects['MV.'+k+'.Wheel'] for k in train}
v={k:points(o) for k,o in wheels.items()}
f={k:faces(o) for k,o in wheels.items()}
profiles={}
for k in train:
 n=abs(train[k])*24
 p=wheels[k].matrix_world.translation
 profiles[k]=dict(center=list(p)[:2],xy=[[q.x,q.y] for q in v[k][n:n*2]])
(root/'movement_profiles.json').write_text(json.dumps(profiles),encoding='utf8')
sweep=[]
for step in range(31):
 t=step/30
 moving={}
 for k,z in train.items():
  c=wheels[k].matrix_world.translation
  mx=Matrix.Translation(c)@Matrix.Rotation(2*pi*t/z,4,'Z')@Matrix.Translation(-c)
  moving[k]=BVHTree.FromPolygons([mx@q for q in v[k]],f[k])
 collision=[]
 for a,b in pairs:
  hits=len(moving[a].overlap(moving[b]))
  if hits: collision.append([a,b,hits])
 for k in train:
  for p in ('MV.Lattice.0','MV.Lattice.1','MV.Lattice.2','MV.BridgeSeat.0','MV.BridgeSeat.1','MV.Front.Sill','Cage.Barrel','MV.ArcSeat.L.Shaft','MV.YokeSeat.Shaft'):
   if p not in trees:continue
   hits=len(moving[k].overlap(trees[p]))
   if hits:collision.append([k,p,hits])
 sweep.append(dict(tooth_fraction=t,intersections=collision))
report=dict(source=Path(bpy.data.filepath).name,scope='BVH on evaluated wheel solids at 31 poses per tooth. Static table excludes axial seating; radial contacts classified explicitly. Rear and auxiliary wheels are display stages.',evaluated_parts=len(objects),static_contacts=[(a,b,n,category(a,b)) for a,b,n in intersections],unclassified=unexpected,external_contacts=context_hits,gear_teeth_signed=train,trial_pairs=pairs,mesh_sweep=sweep,sweep_ok=all(not s['intersections'] for s in sweep))
print('Sweep result',report['sweep_ok'])
(root/'movement_motion.json').write_text(json.dumps(report,indent=2),encoding='utf8')
