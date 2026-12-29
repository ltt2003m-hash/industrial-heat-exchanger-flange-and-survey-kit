import csv,math,itertools,collections
from pathlib import Path
root=Path(__file__).resolve().parent
def save(name,header,rows):
 with (root/name).open('w',newline='',encoding='utf8') as f:
  w=csv.writer(f,lineterminator="\n");w.writerow(header.split());w.writerows(rows)
rows=list(csv.DictReader((root/'inputs.csv').open()))
assert len(rows)==40
pairs=[]
for dn,group in itertools.groupby(rows,key=lambda x:x['dn']):
 g=list(group);assert len(set(r['series'] for r in g))==5
 for a,b in itertools.combinations(g,2):
  delta=round(abs(float(a['pcd_mm'])-float(b['pcd_mm'])),3)
  status='count' if a['holes']!=b['holes'] else 'circle' if delta else 'diameter' if a['hole_mm']!=b['hole_mm'] else 'same'
  pairs.append([dn,a['series'],b['series'],status,delta,round(delta/2,3) if status!='count' else 'NA'])
save('pairs.csv','dn series_a series_b first_difference abs_pcd_delta_mm radial_delta_if_aligned_mm',pairs)
print(collections.Counter(p[3] for p in pairs))
checks=[]
for r in csv.DictReader((root/'observations.csv').open()):
 s=int(r['spacing_mm']);gap=s-220;minimum=gap-3
 expected='BLOCKED_CONFLICT' if gap<0 else 'REVIEW_TOLERANCE_OR_WARNING' if minimum<=0 else 'PRELIMINARY_GEOMETRY_COMPATIBLE'
 assert expected==r['decision'] and all(int(r[t])==int(gap>=0) for t in ('step','stl','dxf'))
 checks.append([s,gap,minimum,expected])
assert [r[0] for r in checks]==list(range(215,226))
save('clearance.csv','spacing_mm nominal_gap_mm lower_bound_mm calculated_bin',checks)
metal=[]
for D,t in [(5,.30),(7,.35),(9.52,.35),(9.52,.45),(12.7,.50)]:
 A=math.pi*t*(D-t)
 for length in [50,100,125,150,165,200]:
  mass=A*length*0.00893
  assert math.isclose(mass,math.pi*(D*D-(D-2*t)**2)/4*length*0.00893)
  metal.append([D,t,length,round(A,5),round(mass,4),round(100*0.35*(7-0.35)/(t*(D-t)),4)])
save('tube.csv','od_mm wall_mm length_m area_mm2 tube_kg length_m_matching_100m_7x035',metal)
print(len(pairs),len(checks),len(metal))
