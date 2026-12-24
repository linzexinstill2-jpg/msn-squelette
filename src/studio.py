from pathlib import Path
from math import *
import bpy,json,sys
from mathutils import Matrix,Vector
import numpy as np
if str(Path(__file__).resolve().parent) not in sys.path:sys.path.insert(0,str(Path(__file__).resolve().parent))
from finishes import finish,lighting
R=Path(__file__).resolve().parents[1]
def engine(s):
    s.render.engine='CYCLES'
    pref=bpy.context.preferences.addons['cycles'].preferences
    for dev in ['OPTIX','CUDA']:
        try:
            pref.compute_device_type=dev;pref.refresh_devices()
            if any(d.type==dev for d in pref.devices):
                for d in pref.devices:d.use=d.type==dev
                s.cycles.device='GPU';break
        except Exception:pass
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.samples=80
    s.render.threads_mode='FIXED';s.render.threads=8
    s.cycles.use_auto_tile=True;s.cycles.tile_size=1536
    s.cycles.max_bounces=15;s.cycles.transmission_bounces=12;s.cycles.glossy_bounces=6;s.cycles.transparent_max_bounces=12
    s.cycles.diffuse_bounces=3;s.cycles.sample_clamp_indirect=5.0
    s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.013
    s.cycles.caustics_reflective=False;s.cycles.caustics_refractive=False
    s.render.resolution_x=2560;s.render.resolution_y=1440;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='16';s.render.image_settings.color_mode='RGB'
    s.render.film_transparent=False;s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.render.fps=60;s.cycles.pixel_filter_type='BLACKMAN_HARRIS';s.cycles.filter_width=1.17
def materials(names,clay):
    for name in sorted(names):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        b=m.node_tree.nodes.get('Principled BSDF')
        if clay:
            col=.464 if name!='Glass' else .997
            b.inputs['Base Color'].default_value=(col,col,col,1)
            b.inputs['Roughness'].default_value=.37
            if name=='Glass':
                b.inputs['Transmission Weight'].default_value=1
                b.inputs['Roughness'].default_value=.008
                b.inputs['IOR'].default_value=1.09
            m.diffuse_color=(col,col,col,1)
        else:finish(m,b,name)
def setup(s,clay):
    engine(s)
    c=bpy.data.collections.new('PHOTO    /    Studio');s.collection.children.link(c)
    def lamp(name,loc,power,w,h,col=(1,1,1),target=(0,0,-6)):
        light=bpy.data.lights.new(name,'AREA');light.shape='RECTANGLE';light.size=w;light.size_y=h;light.energy=power;light.color=col
        light.spread=pi
        ob=bpy.data.objects.new(name,light);c.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        return ob
    s.world=bpy.data.worlds.new('Seamless / charcoal');s.world.use_nodes=True
    s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.205,.205,.205,1)
    if clay:
        lamp('Silk',(-45,8,65),80000,55,42)
        lamp('Left edge',(38,18,-42),64000,27,48)
        lamp('Rear fill',(-32,-29,-92),98000,77,38)
        lamp('Front bounce',(60,-45,29),30700,53,49)
    else:lighting(lamp,s)
    # Fit with projected design vertices, retaining a constant aspect ratio.
    dg=bpy.context.evaluated_depsgraph_get()
    pts=[]
    for o in bpy.data.objects['MSN'].children_recursive:
        if o.type!='MESH':continue
        me=o.data;v=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',v)
        mx=np.array(o.matrix_world)
        pts.append(v.reshape(-1,3)@mx[:3,:3].T+mx[:3,3])
    coords=np.concatenate(pts)
    def camera(n,yaw,pitch,roll,targ,dist=300,width=None,fill=None,ortho=False,off=(0,0)):
        a=bpy.data.cameras.new(n);ob=bpy.data.objects.new('Camera.'+n,a);c.objects.link(ob)
        m=Matrix.Rotation(radians(yaw),3,'Y') @ Matrix.Rotation(radians(pitch),3,'X') @ Matrix.Rotation(radians(roll),3,'Z')
        ob.rotation_euler=m.to_euler();ob.location=Vector(targ)+m@Vector((0,0,dist))
        a.clip_start=.05;a.clip_end=5000;a.sensor_width=36;a.sensor_fit='HORIZONTAL'
        uv=(coords-np.array(ob.location))@np.array(m)
        p=uv[:,:2] if ortho else -uv[:,:2]*dist/uv[:,2:3]
        lo=p.min(axis=0);hi=p.max(axis=0)
        if fill:
            width=max((hi[1]-lo[1])*16/9,hi[0]-lo[0])/fill
            a.shift_x=(lo[0]+hi[0])*.5/width
            a.shift_y=(lo[1]+hi[1])*.5/width
        if ortho:a.type='ORTHO';a.ortho_scale=width
        else:a.lens=dist*36/width
        a.shift_x+=off[0];a.shift_y+=off[1]
        a.dof.focus_distance=dist-15 if n in ('Hero','Close') else dist
        if not clay and n in ('Crown','Balance','Focus','Fastener','Hero','Close'):
            a.dof.use_dof=True
            a.dof.aperture_fstop={'Hero':.116,'Close':.162,'Crown':.1,'Balance':.113,'Focus':.13,'Fastener':.19}[n]
            a.dof.aperture_blades=9
        return ob
    s.camera=camera('Hero',-21.3,17.9,10.6,(0,0,-17),422,fill=.839)
    camera('Pose',-23.2,20.4,8.8,(0,0,-17),540,fill=.839)
    camera('ThreeQuarter',27,15,14,(0,0,-17),351,fill=.84)
    camera('Alternative',-21.5,14.5,8.7,(0,0,-17),590,fill=.84)
    camera('Front',0,0,0,(0,0,0),fill=.886,ortho=True)
    camera('Side',90,0,0,(0,0,-26),fill=.848,ortho=True)
    camera('Back',180,0,0,(0,0,-24),fill=.855,ortho=True)
    camera('RearDetail',180,0,0,(0,0,-7),width=83,ortho=True)
    camera('Dial',20,21,-14,(0,-1,0),154,width=52)
    camera('Reveal',16,29,12,(0,0,-5.8),185,width=68)
    camera('Balance',0,32,13,(0,-9.55,-.59),95,width=25.55)
    camera('Crown',52,24.8,25,(27.54,0,-3.55),134,width=37.8,off=(-.272,.026))
    camera('Bare',0,0,0,(0,0,0),width=69,ortho=True)
    camera('Close',-21.3,17.9,10.6,(0,0,-17),422,fill=1.047)
    camera('Focus',17,33,11,(0,6.75,-1.2),110,width=29.6)
    camera('Fastener',27,26,-13,(16.61,-8.94,0),94,width=13.48)
    bpy.context.view_layer.update()
def render(out,cameras,width,samples):
    s=bpy.context.scene;engine(s)
    s.cycles.samples=samples
    s.render.resolution_x=width;s.render.resolution_y=width*9//16
    (R/out).mkdir(exist_ok=True,parents=True)
    if samples<=10:s.render.image_settings.color_depth='8'
    base={o.name:o.hide_render for o in bpy.data.objects}
    for n in cameras:
        for o in bpy.data.objects:o.hide_render=base[o.name]
        s.camera=bpy.data.objects['Camera.'+n]
        if n in ('Bare','RearDetail'):
            for g in (['CrystalStack','Crown','Reverse','Housing','Bracelet','Hinges'] if n=='Bare' else ['Bracelet','Hinges']):
                for obj in bpy.data.objects[g].children_recursive:obj.hide_render=True
        s.render.filepath=str(R/out/(n+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    arg=sys.argv[sys.argv.index('--')+1:]
    render(arg[0],arg[3:],int(arg[1]),int(arg[2]))

