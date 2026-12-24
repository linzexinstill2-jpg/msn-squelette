from pathlib import Path
from shapely import Polygon
from shapely.affinity import rotate
from math import hypot
import json
root=Path(__file__).resolve().parent
p=json.loads((root/'movement_profiles.json').read_text(encoding='utf8'))
m=json.loads((root/'movement_motion.json').read_text(encoding='utf8'))
gear={k:Polygon(v['xy']) for k,v in p.items()}
assert all(g.is_valid for g in gear.values())
samples=[]
n=120
for i in range(n+1):
 w={k:rotate(g,360*i/n/m['gear_teeth_signed'][k],origin=p[k]['center']) for k,g in gear.items()}
 samples.append({a+' / '+b:w[a].distance(w[b]) for a,b in m['trial_pairs']})
summary=dict(source=m['source'],method='Distances on evaluated tooth perimeters, sampled at the vertical shoulder in the common full-width engagement region. 120 intervals, one pitch. mm.',minimum_mm={k:min(d[k] for d in samples) for k in samples[0]},samples=samples)
print(summary['minimum_mm'])
assert min(summary['minimum_mm'].values())>0
(root/'movement_clearance.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
