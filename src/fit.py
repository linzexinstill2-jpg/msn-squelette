"""Closed display pose of supple links. The clasp transforms as a rigid assembly.
All interface tests on it are repeated in the local axle frame after re-opening.
"""
from math import *
from copy import deepcopy
import band
ANGLE=46
SHIFT=-8.8
DX=-3.4
Z=-54.65
def bend(x,y,z,degrees):
    a=radians(degrees)
    return (DX+SHIFT+(x-DX)*cos(a)+(z-Z)*sin(a),y,Z+(z-Z)*cos(a)-(x-DX)*sin(a))
def plan():
    pieces,checks=band.plan()
    local=dict(units='mm',rest_frame=1,sample_frames=[],parts=[deepcopy(p) for p in pieces if p['center_mm'][2]<-45],
        pairs=[q for q in checks if q['mode']!='surface'],tolerance_mm=.013)
    by_id={p['id']:p for p in local['parts']}
    for p in pieces:
        if p['shape']=='web':
            p['design'].update(display_angle=ANGLE,display_x=DX+SHIFT,rear_x=DX+SHIFT)
            pts=[pt for ring in band.web(p['design']) for pt in ring]
            bounds=[(min(vals),max(vals)) for vals in zip(*pts)]
            p['center_mm']=[(a+b)*.5 for a,b in bounds]
            p['size_mm']=[b-a for a,b in bounds]
            p['relaxation_deg']=ANGLE
        if p['id'] not in by_id:continue
        q=by_id[p['id']]
        p['pivot_mm']=list(bend(*q['pivot_mm'],ANGLE))
        p['center_mm']=list(bend(*q['center_mm'],ANGLE))
        c=cos(radians(ANGLE));s=sin(radians(ANGLE))
        if q['shape']=='block':
            w,h,d=q['size_mm'];r=q['design']['bevel']
            p['size_mm']=[(w-2*r)*c+(d-2*r)*s+2*r,h,(d-2*r)*c+(w-2*r)*s+2*r]
        else:
            bounds=[(min(vals),max(vals)) for vals in zip(*(bend(x,q['center_mm'][1]+t*r,q['center_mm'][2]+u*r,ANGLE) for x,r in q['design']['profile'] for t in (-1,1) for u in (-1,1)))]
            p['center_mm']=[(a+b)*.5 for a,b in bounds];p['size_mm']=[b-a for a,b in bounds]
        p['rotation_y_deg']=ANGLE;p['axis_vector']=[c,0,-s]
    return pieces,[q for q in checks if q['mode']=='surface'],local
def build(spec):
    import bpy
    from mathutils import Vector
    local={p['id']:p for p in spec['clasp_local']['parts']}
    band.build({'parts':[local.get(p['id'],p) for p in spec['parts']]})
    for p in spec['parts']:
        if 'rotation_y_deg' in p:
            o=bpy.data.objects[p['id']]
            o.location=p['pivot_mm'];o.rotation_euler[1]=radians(p['rotation_y_deg'])

