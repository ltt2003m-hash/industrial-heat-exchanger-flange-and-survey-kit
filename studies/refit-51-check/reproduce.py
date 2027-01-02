"""Audit archived software observations using an independent 2D distance calculation."""
from pathlib import Path
from collections import Counter
from itertools import product
from math import cos,sin,radians,hypot
import csv
D=Path(__file__).resolve().parent
def records(file):
    with (D/file).open(encoding='utf8') as f:return list(csv.DictReader(f))
def nearest(d,n,a,b):
    def xy(t):
        return d/2*cos(radians(t)),d/2*sin(radians(t))
    x,y=xy(a)
    return min(hypot(x-u,y-v) for u,v in (xy(b+360*i/n) for i in range(n)))
def inside(d,n,mm):
    # one degree chord limit plus absolute offset limit, with numerical slack only
    return mm<=min(1.5,d*sin(radians(.5)))+1e-10
def check(ok,msg):
    if not ok:raise ValueError(msg)
cases=records('phase.csv')
angles=[0,.4,.5,.75,1,1.01,'half','pitch',-1,'next']
expected={(d,n,15,15+{'half':180/n,'pitch':360/n,'next':360/n+1}.get(a,a)) for d,n,a in product([100,160,200,250,315,400],[4,6,8,10,12,16],angles)}
errors=[]
for row in cases:
    d,n,a,b=int(row['pcd_mm']),int(row['holes']),float(row['old_deg']),float(row['new_deg'])
    expected.remove((d,n,a,b))
    mm=nearest(d,n,a,b)
    err=abs(mm-float(row['reported_offset_mm']))
    check(err<=.000500001 and row['inside_demo_window']==str(int(inside(d,n,mm))),row)
    errors.append(err)
check(not expected,'missing phase combinations')
replays=records('replay.csv')
expected=set(product(['inlet','outlet'],[0,.5,1,1.01,5,22.5,45,-.5,-1.01,-22.5,45.5,46.01],['confirmed','inferred']))
for r in replays:
    a=float(r['relative_deg'])
    expected.remove((r['port'],a,r['hole_source']))
    fail=not inside(160,8,nearest(160,8,22.5,22.5+a))
    gate='BLOCKED_CONFLICT' if fail else ('BLOCKED_UNCONFIRMED' if r['hole_source']=='inferred' else 'REVIEW_TOLERANCE_OR_WARNING')
    check((r['release_gate'],r['phase_flag'],r['dxf'],r['step'],r['stl'],r['signoff'])==
          (gate,str(int(fail)),str(int(gate.startswith('REVIEW'))),'0','0','0'),r)
check(not expected,'missing replay combinations')
print(len(cases),'math rows. Max absolute difference from rounded display (mm)',round(max(errors),9))
print('Inside software window',sum(int(r['inside_demo_window']) for r in cases))
print(len(replays),'replays',Counter(r['release_gate'] for r in replays))
print('Reference DXFs',sum(int(r['dxf']) for r in replays))
