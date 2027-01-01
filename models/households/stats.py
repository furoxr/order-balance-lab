import csv,json,statistics,collections,os,sys,math
from pathlib import Path
os.chdir(Path(__file__).parent)
def read(n):
 with open(n+'.csv') as f:
  for r in csv.DictReader(f):yield {k:float(v) for k,v in r.items()}
def save(n,r):
 with open(n+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def series(k,partial=False):
 gs=collections.defaultdict(lambda:collections.Counter())
 dist=collections.defaultdict(list);events=collections.defaultdict(list)
 for x in read('paths'+str(k)):
  s=int(x['share']);g=gs[s]
  if s==0:b=x
  assert b['id']==x['id']
  g['n']+=1
  for v in ['real','nominal','labor','wageBill','wagePrice','goodsPrice','equityPrice','turnover','ever','endLate','arrears','unpaidShare','idle']:g[v]+=x[v]
  for v in ['first','soft','hard']:g[v]+=x[v]>0
  dist[s].append(100*(x['real']/b['real']-1))
  if x['first']:events[s].append(x['first'])
 rows=[]
 for s,g in gs.items():
  n=g['n']
  if not partial:assert n==10000
  r=dict(mode=k,share=s)
  for v in ['real','nominal','labor','wageBill','wagePrice','goodsPrice','equityPrice','turnover']:
   r[v]=100*(g[v]/n*gs[0]['n']/gs[0][v]-1) if gs[0][v] else 0
  for v in ['ever','endLate','first','soft','hard','unpaidShare']:r[v]=100*g[v]/n
  r['idle']=100*g['idle']/n/12;r['arrears']=g['arrears']/n
  r['medianMonth']=statistics.median(events[s]) if events[s] else 0
  d=sorted(dist[s]);r['p10']=d[n//10];r['p90']=d[9*n//10]
  rows.append(r)
 return rows
if __name__=='__main__':
 rows=series(int(sys.argv[1]),len(sys.argv)>2)
 for r in rows:print(*[round(r[v],2) for v in 'share real nominal wageBill goodsPrice equityPrice endLate unpaidShare first soft hard idle'.split()])
