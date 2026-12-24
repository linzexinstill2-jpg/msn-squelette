"""Procedural metal finishing, sapphire and elastomer. Scene scale 1 mm."""
import bpy
from math import *
def finish(m,b,name):
    nodes=m.node_tree.nodes;link=m.node_tree.links.new
    def nd(id,x,y):
        a=nodes.new('ShaderNode'+id);a.location=(x,y);return a
    def setin(k,v):
        if k in b.inputs:b.inputs[k].default_value=v
    def base(c):
        if isinstance(c,(int,float)):c=(c,c,c)
        m.diffuse_color=(*c,1);setin('Base Color',(*c,1))
    out=nodes.get('Material Output')
    if name in ('Glass','Crystal'):
        base((.992,.996,1));setin('Roughness',.016 if name=='Crystal' else .001)
        setin('IOR',1.515 if name=='Crystal' else 1.149);setin('Transmission Weight',1)
        if name=='Glass':
            # Broadband AR coated synthetic sapphire: suppress double images with a single refraction lobe.
            setin('Specular IOR Level',.14)
            setin('IOR',1.063)
        return
    if name=='Frost':
        base((.32,.326,.34))
        setin('Transmission Weight',.49);setin('Roughness',.215);setin('IOR',1.415)
        setin('Subsurface Weight',.055);setin('Subsurface Scale',.35)
        setin('Coat Weight',.38);setin('Coat Roughness',.17)
        return
    if name=='Ruby':
        base((.48,.004,.122));setin('Transmission Weight',1.0);setin('Roughness',.018);setin('IOR',1.762)
        setin('Coat Weight',0);setin('Metallic',.23);setin('Specular IOR Level',.32)
        setin('Emission Color',(.28,.001,.043,1));setin('Emission Strength',.018)
        return
    if name in ('Ceramic','Opal'):
        base(.915 if name=='Ceramic' else .82);setin('Roughness',.205);setin('IOR',1.48)
        setin('Coat Weight',.25);setin('Coat Roughness',.115)
        setin('Emission Color',(.9,.91,.95,1));setin('Emission Strength',.17)
        return
    col,rough,aniso,grain={
       'Ink':(.028,.248,.09,''),
       'Steel':(.30,.21,.28,'circle'),
       'Pearl':(.46,.265,.42,'X'),
       'Satin':(.645,.31,.44,'X'),
       'Pale':((.852,.661,.476),.213,.27,'circle'),
       'Turned':(.79,.216,.64,'turn'),
       'AxialTurn':(.648,.254,.68,'turn'),
       'Graphite':(.058,.253,.26,'circle'),
       'Silver':(.851,.124,.13,''),
       'Chapter':(.081,.325,.57,'circle'),
       'Grain.X':(.088,.317,.43,'X'),
       'Grain.Y':(.105,.315,.53,'Y'),
       'Grain.Arc.R':(.173,.333,.47,'A'),
       'Grain.Arc.L':(.173,.333,.47,'A'),
       'BlackBrush':(.039,.29,.34,'X'),
    }[name]
    base(col);m.metallic=1;m.roughness=rough;setin('Metallic',1);setin('Roughness',rough);setin('Anisotropic',aniso)
    if not grain:return
    coord=nd('TexCoord',-1580,240).outputs['Object']
    scale=nd('VectorMath',-1150,245);scale.operation='MULTIPLY'
    if grain in ('circle','turn'):
        tan=nd('Tangent',-631,-437);tan.direction_type='RADIAL';tan.axis='X' if name=='AxialTurn' else 'Z'
        link(tan.outputs[0],b.inputs['Tangent'])
        scale.inputs[1].default_value=(0,1,1) if name=='AxialTurn' else (1,1,0)
        link(coord,scale.inputs[0])
        rad=nd('VectorMath',-946,260);rad.operation='LENGTH';link(scale.outputs[0],rad.inputs[0])
        val=rad.outputs[1];freq=44 if grain=='turn' else 32
    else:
        if grain=='A':
            # Curve the brush strokes around both wings using the local tangent.
            seg=nd('SeparateXYZ',-1390,525);link(coord,seg.inputs[0])
            def calc(op,arg,other,x,y):
                r=nd('Math',x,y);r.operation=op;link(arg,r.inputs[0])
                if isinstance(other,(int,float)):r.inputs[1].default_value=other
                else:link(other,r.inputs[1])
                return r.outputs[0]
            seg.location=(-2450,340)
            x=calc('MULTIPLY',seg.outputs[0],1 if name.endswith('R') else -1,-2250,330)
            q=calc('ADD',x,2.4,-2070,295)
            t=calc('MINIMUM',q,0,-1910,290)
            bend=calc('MULTIPLY',calc('MULTIPLY',t,t,-1740,369),.246,-1575,366)
            straight=calc('MULTIPLY',x,.4,-2060,10)
            y=calc('ADD',calc('SUBTRACT',seg.outputs[1],straight,-1770,32),bend,-1560,99)
            cr=nd('CombineXYZ',-1350,215);link(x,cr.inputs[0]);link(y,cr.inputs[1]);val=cr.outputs[0]
            coord.node.location=(-2680,385)
        else:val=coord
        scale.inputs[1].default_value=(.52,56,2) if grain!='Y' else (58,.5,2)
        link(val,scale.inputs[0]);val=scale.outputs[0];freq=1
        setin('Tangent',(0,1,0) if grain=='Y' else (1,0,0))
    n=nd('TexNoise',-731,221);n.inputs['Scale'].default_value=freq;n.inputs['Detail'].default_value=2.4
    link(val,n.inputs['Vector'])
    rng=nd('MapRange',-419,194);rng.inputs[3].default_value=rough-.154;rng.inputs[4].default_value=rough+.147
    link(n.outputs['Fac'],rng.inputs[0]);link(rng.outputs[0],b.inputs['Roughness'])
    bump=nd('Bump',-411,-105);bump.inputs['Distance'].default_value=.0056;bump.inputs['Strength'].default_value=.425
    link(n.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],b.inputs['Normal'])
def lighting(lamp,s):
    # Gradient sweep in the camera background. Physical strip lights for the case and movement.
    tree=s.world.node_tree;nodes=tree.nodes;link=tree.links.new
    bg=nodes.get('Background');bg.inputs[0].default_value=(.19,.193,.21,1)
    def nd(kind,x,y):
        a=nodes.new('ShaderNode'+kind);a.location=x,y;return a
    tc=nd('TexCoord',-1300,-330)
    sub=nd('VectorMath',-1110,-290);sub.operation='SUBTRACT';sub.inputs[1].default_value=(.525,.185,0)
    link(tc.outputs['Window'],sub.inputs[0])
    scale=nd('VectorMath',-910,-290);scale.operation='MULTIPLY';scale.inputs[1].default_value=(1.415,1.235,0);link(sub.outputs[0],scale.inputs[0])
    length=nd('VectorMath',-720,-290);length.operation='LENGTH';link(scale.outputs[0],length.inputs[0])
    ramp=nd('ValToRGB',-507,-279);r=ramp.color_ramp;r.interpolation='B_SPLINE'
    r.elements[0].color=(.94,.93,1,1);r.elements[1].color=(.00054,.00054,.00056,1)
    for p,v in [(.153,1.49),(.294,.57),(.46,.166),(.66,.036),(.88,.008)]:r.elements.new(p).color=(v/12,v/12,1.08*v/12,1)
    link(length.outputs[1],ramp.inputs[0])
    path=nd('LightPath',-458,153)
    mix=nd('MixRGB',-118,100);link(path.outputs[0],mix.inputs[0]);mix.inputs[1].default_value=(.011,.011,.0114,1);link(ramp.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=12
    lamp('01 | Long silk',(-50,18,49),48600,16,83,(.988,.988,1))
    lamp('02 | Overhead',(5,56,24),32700,82,14)
    lamp('03 | Blade',(52,-6,17),34700,12,74,(1,.982,.975))
    lamp('04 | Strip back',(-55,-12,-22),30400,12,80)
    lamp('15 | Clasp', (43,18,-69),1280,40,7, target=(-12,0,-55))
    soft=lamp('05 | Rim',(22,27,-63),18000,54,20);soft.visible_transmission=False;soft.visible_glossy=False
    lamp('06 | Narrow line',(-11,-51,10),13300,76,5.8)
    lamp('07 | Through the loop',(-8,-13,-111),26200,67,32).visible_transmission=False
    lamp('08 | Ceiling',(1,-39,75),5700,72,28)
    lamp('09 | Dial edge',(51,34,68),6180,12,53)
    lamp('16 | Step', (24,-7,62),4975,4,28)
    lamp('14 | Lift',(-29,33,82),8400,14,45)
    lamp('10 | Knurl',(43,-28,-7),2640,6,38)
    lamp('11 | Rail',(-71,-15,5),15500,8,63)
    soft=lamp('12 | Upper rim',(36,43,-41),5050,8,52);soft.visible_transmission=False;soft.visible_glossy=True
    lamp('13 | Hinge',(35,-31,-32),5670,8,51).visible_transmission=False

