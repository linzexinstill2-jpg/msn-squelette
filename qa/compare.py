"""Aggregate independent reopen tests. Scope-specific, not a kinematic or machining certificate."""
from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent
def read(name):return json.loads((r/(name+'.json')).read_text(encoding='utf8'))
files='plan layout_check mesh mesh_clay model model_clay geometry_silver geometry_clay survey hinge clasp movement_motion movement_clearance support'.split()
q={k:read(k) for k in files}
gs=q['geometry_silver'];gc=q['geometry_clay']
a,b=gs['signatures'],gc['signatures']
divergent=[id for id in sorted(a.keys()|b.keys()) if a.get(id)!=b.get(id)]
sv=q['survey'];h=q['hinge'];cl=q['clasp']['checks'][0]
mm=q['movement_motion'];mc=q['movement_clearance']
errors=[n for n,rec in q.items() if rec.get('errors') or not rec.get('passed',True)]
if divergent or len(a)!=505 or len(b)!=505 or gs['cameras']!=gc['cameras']:errors.append('same geometry and framing')
if not mm['sweep_ok'] or mm['unclassified'] or mm['external_contacts'] or min(mc['minimum_mm'].values())<=0:errors.append('gear motion')
if len(mm['mesh_sweep'])!=31 or len(mc['samples'])!=121:errors.append('motion samples')
if not (.838<gs['cameras']['Hero']['height']<.84):errors.append('hero framing')
boxes=q['mesh']['checks'][0]['parts']
def centre(name,i):
 lo,hi=boxes[name]['box'];return (lo[i]+hi[i])/2
def width(name):
 lo,hi=boxes[name]['box'];return hi[0]-lo[0]
scale=width('Carrure')
ratios={'ruby_offset':-centre('Ruby',1)/scale,'msn_offset':centre('Signature.MSN',1)/scale,'msn_width':width('Signature.MSN')/scale}
pairs={}
def contact(x,y,label):pairs[frozenset((x,y))]=label
for s in ('R','L'):
 contact('Arc.'+s,'Cage','Arc terminal on R6.98 annulus')
 for end in ('N','S'):
  k='Band.'+end+'.'
  contact('Horn.'+end+s,'Carrure','Lug shoulder, see four directed ray probes')
  for x,y in [('Endcap.'+s,'Axle'),('Endcap.'+s,'Center.'+s),('Knuckle.'+s,'Endcap.'+s),('Liner.'+s,'Collar.'+s)]:
   contact(k+x,k+y,'Coaxial trunnion cap or liner seat')
 for left,right in [('Rail.'+s,'Catch.'+s),('Rail.'+s,'Hook.'+s),('Rail.'+s,'Cheek.'+s),('Keeper','Hook.'+s),('Spine','Cheek.'+s),('Claw','Return.'+s),('InsideKeeper','Return.'+s),('Claw','Blade.'+s),('Rail.'+s,'Peg.'+s+'1'),('Rail.'+s,'Peg.'+s+'-1')]:
  contact('Clasp.'+left,'Clasp.'+right,'Flush fastener / return seat in local clasp frame')
for left,right in [('Spine','Keeper'),('Spine','Claw'),('Tongue','Claw'),('Tongue','InsidePost'),('InsidePost','InsideKeeper')]:
 contact('Clasp.'+left,'Clasp.'+right,'Flush plate seating')
for part in ('Hour','Minute'):contact(part,part+'.Ceramic','Ceramic core in hand cutout')
for part in ('Cabochon','Canon','Canon.Lower','Canon.Spacer','Canon.Step'):contact('Canon.Neck',part,'Shared-radius central sleeve')
for part in ('Cage.Deep','Cage.Reverse','Cage.Seal'):contact('Cage.Barrel',part,'Annular shoulder / seal')
for part in ('Stud','Balance.Collet'):contact('Hairspring',part,'Inner or outer spring anchor')
for x,y in [('Balance','Balance.Hub'),('Balance.Collet','Balance.Staff'),('Balance.Hub','Balance.Staff')]:contact(x,y,'Shared-radius balance shaft and hub')
contact('Ruby.Set','Spider','Jewel flange and R1.17 socket')
contact('Rehaut','Rehaut.Inner','Shared R16.62 inner lip')
contacts=[]
for kind,rows in [('Band',gs['assembly_bvh_contacts']),('Assembly',sv['positive_bounds_contacts'])]:
 for x,y,n in rows:
  lab=pairs.get(frozenset((x,y)))
  contacts.append(dict(group=kind,a=x,b=y,triangles=n,design_contact=lab))
  if lab is None:errors.append([x,y,'needs review'])
summary=dict(passed=not errors,errors=errors,scope='Static closed display model and named numerical samples only. Contacts are identified against design interfaces, not a blanket assertion of zero coincident polygons. No flexible-body dynamics, clasp opening, hairspring simulation, continuous timing, or manufacturing claim.',source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((r.parent).glob('*.blend'))},reports=files,evaluated_parts=len(a),geometry_mismatch=divergent,same_cameras=gs['cameras']==gc['cameras'],hero_height=gs['cameras']['Hero']['height'],size_mm=[x*1000 for x in q['model']['size_m']],case_width_mm=scale,ratios=ratios,pairs=len(q['mesh']['checks'][0]['pairs']),dial=q['layout_check']['groups'],hands=sv['dial_degrees'],axial_mm=sv['axial_mm'],pose_counts={n:len(v) for n,v in sv['poses'].items()},lug_minimum_radial_mm=min(s['clearance']['min_mm'] for s in h['radial']),lug_minimum_lateral_mm=min(s['gap_mm'] for s in h['lateral']),strap_minimum_vertex_sample_mm=min(c['sample_min_mm'] for pose in h['temporary_poses'] for c in pose['checks']),strap_end_poses=len(h['temporary_poses']),clasp_parts=len(cl['parts']),clasp_pairs=len(cl['pairs']),clasp_max_abs_seat_error_mm=max(abs(p['probe_gap_mm']) for p in cl['pairs'] if 'probe_gap_mm' in p),gear_pairs=len(mm['trial_pairs']),gear_poses=len(mm['mesh_sweep']),gear_planar_samples=len(mc['samples']),gear_minimum_mm=min(mc['minimum_mm'].values()),movement_contacts_classified=len(mm['static_contacts']),support_components=q['support']['connected_components'],contacts=contacts)
(r/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('contacts','source_sha256')},ensure_ascii=False,indent=2))
if errors:raise SystemExit(1)
