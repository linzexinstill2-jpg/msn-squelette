"""Check a placement table for repeated rectangular parts before modelling."""
import argparse
from collections import Counter
from itertools import combinations
import json
import math
from pathlib import Path

EPS = 1e-7

def finite(x):
    return type(x) in (int, float) and math.isfinite(x)

def rect(values):
    return (isinstance(values, list) and len(values)==4 and all(map(finite,values))
            and min(values[:2])>=0 and min(values[2:])>0)

def check(d,a):
    errors=[]
    parts=d.get('keys') if isinstance(d,dict) else None
    if not isinstance(parts,list) or not parts:
        return dict(passed=False, errors=['keys must be a non-empty array'])
    groups=Counter()
    cells={}
    boxes=[]
    for i,k in enumerate(parts):
        if not isinstance(k,dict) or not all(isinstance(k.get(f),str) and k[f].strip() for f in ('id','name','group')):
            errors.append(f'bad identity at index {i}')
            continue
        obj=k['id']
        groups[k['group']]+=1
        if obj in cells:
            errors.append('duplicate id '+obj)
        box=[k.get(f) for f in ('x','y','w','h')]
        if not rect(box):
            errors.append('bad rectangle '+obj)
            continue
        cells[obj]=k
        boxes.append((obj,box))
    if 'screen' in d:
        if rect(d['screen']):
            boxes.append(('screen',d['screen']))
        else:
            errors.append('bad screen rectangle')
    for (id1,(x,y,w,h)),(id2,(u,v,s,t)) in combinations(boxes,2):
        if min(x+w,u+s)-max(x,u)>EPS and min(y+h,v+t)-max(y,v)>EPS:
            errors.append(f'overlap {id1} {id2}')
    if a.bounds:
        for obj,(x,y,w,h) in boxes:
            if x+w>a.bounds[0]+EPS or y+h>a.bounds[1]+EPS:
                errors.append('outside '+obj)
    if a.count!=len(parts) or d.get('count',a.count)!=a.count:
        errors.append(f'expected {a.count} parts, found {len(parts)}, declared {d.get("count")}')
    for label in a.group:
        name,_,num=label.rpartition('=')
        if not name or not num.isdigit() or groups[name]!=int(num):
            errors.append(f'group expected {label}, found {groups[name]}')
    lift=a.lift or d.get('lift')
    adjacent=[]
    if lift is not None:
        k=cells.get(lift) if isinstance(lift,str) else None
        if not k or d.get('lift',lift)!=lift:
            errors.append('missing or inconsistent lift id')
        else:
            if sum((j['group'],j['name'])==(k['group'],k['name']) for j in cells.values())!=1:
                errors.append('ambiguous lift legend within group')
            if a.legend and k['name']!=a.legend:
                errors.append('wrong lift legend')
            if a.slot and any(abs(k[f]-v)>EPS for f,v in zip(('x','y','w','h'),a.slot)):
                errors.append('wrong lift position or size')
            row=sorted((j for j in cells.values() if j['y']<=k['y']+k['h']/2<j['y']+j['h']),key=lambda j:j['x'])
            idx=row.index(k)
            adjacent=[row[idx-1]['id'] if idx else None,row[idx+1]['id'] if idx+1<len(row) else None]
            if a.neighbors and adjacent!=a.neighbors:
                errors.append('wrong lift neighbors')
    elif a.neighbors or a.legend or a.slot:
        errors.append('specify the lift id')
    return dict(passed=not errors,count=len(parts),groups=dict(groups),lift=lift,neighbors=adjacent,errors=errors)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--count',type=int,required=True)
    p.add_argument('--group',action='append',default=[],metavar='GROUP=N')
    p.add_argument('--bounds',type=float,nargs=2,metavar=('WIDTH','HEIGHT'))
    p.add_argument('--lift')
    p.add_argument('--legend')
    p.add_argument('--slot',type=float,nargs=4,metavar=('X','Y','WIDTH','HEIGHT'))
    p.add_argument('--neighbors',nargs=2,metavar=('LEFT','RIGHT'))
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if (a.bounds and (not all(map(finite,a.bounds)) or min(a.bounds)<=0)) or (a.slot and not rect(a.slot)):
        p.error('invalid bounds or slot')
    try:
        report=check(json.loads(a.source.read_text(encoding='utf-8-sig')),a)
    except (ValueError,OSError,OverflowError) as exc:
        report=dict(passed=False, errors=[str(exc)])
    result=json.dumps(report,ensure_ascii=False)
    print(result)
    if a.out:
        if a.out.exists():
            p.error('choose a fresh report path')
        with a.out.open('x',encoding='utf8') as output:
            output.write(result+'\n')
    raise SystemExit(0 if report['passed'] else 1)

