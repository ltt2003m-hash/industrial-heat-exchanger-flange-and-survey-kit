"""Exact equality within one reference table, never an interchangeability test."""
import csv
from collections import Counter
from itertools import combinations
from pathlib import Path
from decimal import Decimal

ROOT=Path(__file__).resolve().parent
source=ROOT.parent/'2026-12'/'inputs.csv'
with source.open(encoding='utf-8-sig') as f:
    data=list(csv.DictReader(f))
assert len(data)==40 and len({(r['dn'],r['series']) for r in data})==40
assert {r['dn'] for r in data}==set('25 32 40 50 80 100 250 300'.split())
assert Counter(r['series'] for r in data)==dict.fromkeys('EN ASME HG JIS GOST'.split(),8)
keys=['holes','pcd_mm','hole_mm','od_mm']
def signature(row,fields):
    return tuple(Decimal(row[k]) for k in fields)
def label(r):
    return r['series']+'-'+r['dn']
def wt(name,header,records):
    with (ROOT/name).open('w',newline='',encoding='utf8') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(header)
        out.writerows(records)
pairs=[]
for a,b in combinations(data,2):
    deltas=[abs(Decimal(a[k])-Decimal(b[k])) for k in keys]
    pairs.append([label(a),label(b),int(a['dn']==b['dn']),*deltas,
                  next((k for k,d in zip(keys,deltas) if d),'unresolved_by_four_fields')])
wt('pairs.csv',['left','right','same_nominal','count_delta','pcd_delta_mm','hole_delta_mm','od_delta_mm','first_difference'],pairs)
summary=[]
for count in range(1,5):
    for fields in combinations(keys,count):
        counts=Counter(signature(r,fields) for r in data)
        ties=sum(n*(n-1)//2 for n in counts.values())
        assert ties==sum(all(p[3+keys.index(k)]==0 for k in fields) for p in pairs)
        summary.append(['+'.join(fields),len(counts),sum(v==1 for v in counts.values()),ties,max(counts.values())])
wt('field-sets.csv',['fields','distinct_signatures','unique_rows','unresolved_pairs','largest_tie'],summary)
wt('lookup.csv',['row_id','pcd_and_count_candidates','all_four_candidates'],[
    [label(a)]+[' | '.join(label(b) for b in data if signature(b,s)==signature(a,s)) for s in (keys[:2],keys)]
    for a in data])
print('Signatures / unique rows / unresolved pairs / largest tie')
for row in summary:print(*row)
print('Same nominal:',Counter(p[-1] for p in pairs if p[2]))
