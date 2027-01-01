from stats import *
from concurrent.futures import ProcessPoolExecutor
def build():
 with ProcessPoolExecutor(max_workers=5) as pool:
  runs=list(pool.map(series,range(10)))
 assert all(len(a)==15 for a in runs)
 for a in runs:
  for r in a:assert r['soft']>=r['first']>=r['hard']
 assert all(abs(runs[-1][0][k]-runs[0][0][k])<1e-6 for k in runs[0][0] if k!='mode')
 save('results',sum(runs,[]))
 for a in runs:
  print(a[0]['mode'],[next((r['share'] for r in a if r[k]>=50),'-') for k in ['soft','first','hard']],[(r['share'],round(r['real'],2),round(r['first'],2),round(r['unpaidShare'],2)) for r in a if r['share'] in [10,50,70,90] or r['mode']==9])
 g=list(read('groups'));assert len(g)==40 and abs(sum(a['weight'] for a in g)-1)<1e-9
 allrows=[]
 for i in range(10):
  a=list(read('cohorts'+str(i)))
  mon=list(read('monthly'+str(i)))
  assert len(a)==600 and len(mon)==360
  for s in sorted(set(v['share'] for v in a)):
   grp=[v for v in a if v['share']==s];assert len(grp)==40
   assert abs(sum(v['units'] for v in grp)-sum(v['quantity'] for v in mon if v['share']==s and v['month']>12))<.001
   for k,vals in [('quintile',range(1,6)),('thin',[0,1]),('highDSR',[0,1]),('stocks',[0,1])]:
    for v in vals:
     ids=[j for j,x in enumerate(g) if x[k]==v]
     w=sum(g[j]['weight'] for j in ids)
     def total(z,x):return sum(z[j][x] for j in ids)
     row=dict(mode=i,share=int(s),axis=k,level=v,weight=w,ever=100*sum(grp[j]['ever']*g[j]['weight'] for j in ids)/w)
     for x in ['units','payroll','endCash']:
      row[x]=100*(total(grp,x)/total(a,x)-1) if total(a,x)>0 else 0
     allrows.append(row)
     if i==0 and (s in [50,70,90] and k=='quintile' or s==50):print(k,v,s,round(row['ever'],2),round(row['units'],2))
 save('breakdown',allrows)
if __name__=='__main__':build()
