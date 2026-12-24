"""Positive evidence of near contact on every evaluated component (not load analysis)."""
import bpy,sys,itertools,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
obs={o.name:o.evaluated_get(dg) for o in bpy.data.objects['MSN'].children_recursive if o.type=='MESH'}
root={o:o for o in obs}
def leader(o):
 while root[o]!=o:
  root[o]=root[root[o]]
  o=root[o]
 return o
def bounds(o):
 vs=[o.matrix_world@Vector(a) for a in o.bound_box]
 return [[f(v[i] for v in vs) for i in range(3)] for f in (min,max)]
boxes={k:bounds(o) for k,o in obs.items()}
def gap(a,b):
 return math.sqrt(sum(max(0,a[0][i]-b[1][i],b[0][i]-a[1][i])**2 for i in range(3)))
trees={};vertices={}
for k,o in obs.items():
 v=[o.matrix_world@q.co for q in o.data.vertices]
 vertices[k]=v
 trees[k]=BVHTree.FromPolygons(v,[tuple(f.vertices) for f in o.data.polygons])
tol=.060
candidates=[]
for a,b in itertools.combinations(obs,2):
 d=gap(boxes[a],boxes[b])
 if d>tol:continue
 candidates.append((d,sum(len(vertices[k]) for k in (a,b)),a,b))
links=[]
def nearest(a,b,step):
 va=vertices[a]
 for v in va[::max(1,len(va)//step) if step else 1]:
  hit=trees[b].find_nearest(v,tol)
  if hit[0] is not None:return hit[3]
 return None
for step in (24,512,0):
 for d,n,a,b in sorted(candidates):
  if leader(a)==leader(b):continue
  g=nearest(a,b,step);method='vertex to surface'
  if g is None:g=nearest(b,a,step)
  if g is None and not step and trees[a].overlap(trees[b]):
   g=0;method='surface contact'
  if g is not None:
   root[leader(a)]=leader(b)
   links.append(dict(first=a,second=b,distance_upper_bound_mm=g,method=method))
 if len(set(leader(o) for o in root))==1:break
groups={}
for o in obs:groups.setdefault(leader(o),[]).append(o)
groups=sorted(groups.values(),key=len,reverse=True)
result=dict(method='Evaluated geometry, linked by at least one vertex-to-surface witness at or below threshold or an actual triangle contact. These samples give distance upper bounds, not global minima. This is a proximity graph, not an attachment, load or rigidity proof.',source=Path(bpy.data.filepath).name,tolerance_mm=tol,connected_components=len(groups),largest_group=len(groups[0]),other_components=groups[1:],witness_links=links,passed=len(groups)==1)
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2),encoding='utf8')
print('Components',len(groups),'largest',len(groups[0]),'other',groups[1:14])
