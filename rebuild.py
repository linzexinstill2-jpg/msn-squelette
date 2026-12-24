"""MSN Squelette / reproducible model, stills and tests. Python 3.11 + Shapely >=2.1, Blender 5.2.
Default creates a fresh, time-stamped child folder; source and existing reports never touched.
"""
from pathlib import Path
from datetime import datetime
import shutil,subprocess,os,sys,argparse
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--blender',required=True,help='Path to Blender executable')
p.add_argument('--skill',type=Path,help='optional: original MSN skill directory; use bundled identical audit scripts otherwise')
p.add_argument('--models-only',action='store_true')
a=p.parse_args()
blender=Path(a.blender)
if not blender.is_file(): raise FileNotFoundError(blender)
d=ROOT/('Rebuild_'+datetime.now().strftime('%Y%m%d_%H%M%S'))
d.mkdir()
for f in ['qa','src','clay','stills']:(d/f).mkdir()
for pat in ['src/*.py','src/*.svg','qa/*.py','rebuild.py']:
 for fp in ROOT.glob(pat):shutil.copy2(fp,d/fp.relative_to(ROOT))
skill=(a.skill/'scripts' if a.skill else d/'src')
env={**os.environ,'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1'}
def call(name,*cmd):
 print(datetime.now().strftime('%H:%M:%S'),name,flush=True)
 with (d/'qa'/(name+'.log')).open('xb') as f:
  subprocess.run([str(arg) for arg in cmd],cwd=d,env=env,check=True,stdout=f,stderr=subprocess.STDOUT)
def blender_run(name,model,script,*args):
 call(name,blender,'-b','--factory-startup','--disable-autoexec',*([model] if model else []),'--python-exit-code','1','-P',script,'--',*args)
call('design',sys.executable,'src/design.py')
call('plan',sys.executable,skill/'check_parts.py','parts.json','qa/plan.json')
call('layout',sys.executable,skill/'check_layout.py','qa/layout.json','--count','61','--group','H=13','--group','M=48','--out','qa/layout_check.json')
silver='MSN_Silver.blend'
clay='MSN_Clay.blend'
for mode in ['clay','silver']:
 blender_run('build_'+mode,None,'src/build.py',mode)
for model,sfx,version in [(silver,'','silver'),(clay,'_clay','clay')]:
 blender_run('mesh'+sfx,model,skill/'check_parts.py','parts.json','qa/mesh'+sfx+'.json')
 blender_run('model'+sfx,model,skill/'check_model.py','targets.json','qa/model'+sfx+'.json')
 blender_run('geometry_'+version,model,'qa/geometry.py','qa/geometry_'+version+'.json')
blender_run('survey',silver,'qa/survey.py','survey','full')
blender_run('clasp',silver,'qa/clasp.py','clasp')
blender_run('hinge',silver,'qa/band_section.py','qa/hinge.json')
blender_run('movement',silver,'qa/movement_motion.py')
call('movement_clearance',sys.executable,'qa/movement_clearance.py')
blender_run('support',silver,'qa/support.py','qa/support.json')
call('compare',sys.executable,'qa/compare.py')
if not a.models_only:
 blender_run('render_clay',clay,'src/studio.py','clay',1600,16,'Hero','Front','Side','Back','Bare')
 blender_run('render_hero',silver,'src/studio.py','stills',2560,56,'Hero')
 blender_run('render_detail',silver,'src/studio.py','stills',1920,32,'Front','Side','Back','Bare','Balance','Crown','Dial','Reveal','RearDetail','Fastener')
print(d)
