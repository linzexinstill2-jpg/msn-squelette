"""Read-only audit of the current view layer's evaluated asset. See references/model.md."""
import argparse, bpy, json, sys, fnmatch, math
from pathlib import Path
from mathutils import Vector

def audit(cfg):
    sc=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    unit=sc.unit_settings.scale_length
    root=bpy.context.view_layer.objects.get(cfg['root'])
    if root is None: raise ValueError("Missing root: "+cfg['root'])
    tol=cfg.get('tolerance',0.001)
    if tol<0 or not math.isfinite(tol): raise ValueError("Bad tolerance")
    errors=[]
    parts={}
    origins={}
    def check(label, actual, intended):
        if len(intended)!=len(actual) or any(not math.isclose(x,y,rel_tol=0,abs_tol=tol) for x,y in zip(actual,intended)):
            errors.append(f"{label} measured {actual} expected {intended}")
    def bounds(rows):
        return [[f(r[k][j] for r in rows) for j in range(3)] for k,f in enumerate((min,max))]
    for o in [root,*root.children_recursive]:
        if o.name not in bpy.context.view_layer.objects or o.hide_render: continue
        ev=o.evaluated_get(dg)
        mx=ev.matrix_world
        origins[o.name]=list(mx.translation*unit)
        if o.type not in {'MESH','CURVE','FONT','SURFACE'}:continue
        me=ev.to_mesh()
        try:
            if not me or not me.polygons:
                errors.append("No faces: "+o.name)
                continue
            lo=[math.inf]*3
            hi=[-math.inf]*3
            if abs(mx.to_3x3().determinant())<1e-18: errors.append('Singular: '+o.name)
            for v in me.vertices:
                xyz=mx@v.co
                if not all(map(math.isfinite,xyz)):
                    errors.append('Invalid vertex: '+o.name)
                    break
                for j,c in enumerate(xyz):
                    lo[j]=min(lo[j],c*unit)
                    hi[j]=max(hi[j],c*unit)
            if cfg.get('materials'):
                slots=ev.material_slots
                for idx in {p.material_index for p in me.polygons}:
                    if idx>=len(slots) or not slots[idx].material:
                        errors.append('Unbound material: '+o.name)
            parts[o.name]=(lo,hi,len(me.polygons))
        finally: ev.to_mesh_clear()
    if not parts: errors.append('No geometry')
    size=[]
    if parts:
        low,high=bounds(parts.values())
        size=[b-a for a,b in zip(low,high)]
        if 'size' in cfg: check('size',size,cfg['size'])
    for key,pos in cfg.get('origins',{}).items():
        if key not in origins:errors.append('Missing pivot: '+key)
        else: check(key,origins[key],pos)
    groups=[]
    for g in cfg.get('groups',[]):
        mask=g['match']
        hits={k:v for k,v in parts.items() if fnmatch.fnmatchcase(k,mask)}
        if len(hits)!=g['count']:errors.append(f"{mask} found {len(hits)} expected {g['count']}")
        groups.append(dict(match=mask,names=list(hits)))
        if 'bottom' in g:
            for name,(lo,hi,n) in hits.items():check(name+' bottom',[lo[2]],[g['bottom']])
    return dict(root=root.name,size_m=size,groups=groups,objects=len(parts),faces=sum(v[2] for v in parts.values()),errors=errors)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('spec',type=Path)
    p.add_argument('report',type=Path)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    result=audit(json.loads(a.spec.read_text(encoding='utf-8-sig')))
    a.report.parent.mkdir(exist_ok=True,parents=True)
    with a.report.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
    print("Model audit",result['objects'],result['faces'],result['size_m'],result['errors'][:10])
    if result['errors']:raise ValueError('Model audit failed')
