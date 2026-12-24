"""Measure the saved clasp in its own mounting coordinate frame, no changes persisted."""
import bpy,sys,json
from mathutils import Matrix,Vector
from math import radians
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'src'))
import check_parts,fit
sp=json.loads((R/'parts.json').read_text(encoding='utf8'))
local=sp['clasp_local']
rows={p['id']:p for p in sp['parts']}
root=Vector((-3.4,0,-54.65))
for p in local['parts']:
    o=bpy.data.objects[p['id']]
    angle=rows[p['id']]['rotation_y_deg']
    o.matrix_world=Matrix.Translation(root)@Matrix.Rotation(-radians(angle),4,'Y')@Matrix.Translation(-root)@Matrix.Translation((-fit.SHIFT,0,0))@o.matrix_world
bpy.context.view_layer.update()
test=check_parts.run(local,True)
test.update(frame='Inverse rigid transform of the evaluated, closed clasp. Measured in axle-local mm. No animation.',file=Path(bpy.data.filepath).name)
print('Clasp',len(test['checks'][0]['pairs']),test['errors'])
(R/'qa'/(sys.argv[-1]+'.json' if '--' in sys.argv else 'clasp.json')).write_text(json.dumps(test,indent=2),encoding='utf8')
if not test['passed']:raise ValueError('Review clasp')

