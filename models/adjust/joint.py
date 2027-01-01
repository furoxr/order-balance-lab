# Independent fixed cancellation min-cost circulation via shortest augmenting paths.
import csv,struct,subprocess,os
from pathlib import Path
os.chdir(Path(__file__).parent)
v=struct.unpack('<3185d',subprocess.check_output(['node','base.cjs','0']))
pair=[(int(u),int(w)) for u,w in zip(v[7:53:2],v[8:53:2])]+[(0,2),(3,2),(2,6),(2,1),(1,2)]
rows=[v[53+j*36:89+j*36] for j in range(3)]
def run(d,cancel):
 rem=list(v[:7]);q=0;graph=[[] for _ in range(24)]
 def add(i,j,vol,cost=0):
  if vol<1e-8:return
  graph[i].append([j,len(graph[j]),vol,cost])
  graph[j].append([i,len(graph[i])-1,0,-cost])
 for k,row in enumerate(rows):
  rem=[a+b for a,b in zip(rem,row)]
  for j,(u,w) in enumerate(pair):
   x=d.get((k,j),0);i=u+7*k;l=w+7*k
   if j<23:rem[u]-=x;rem[w]+=x
   if (k,j) in cancel:
    y=x*cancel[k,j];q+=y;add(22,i,y);add(l,23,y)
   elif j<23:
    add(i,l,row[13+j]-x,1);add(l,i,x,1)
  for i,b in enumerate(rem):
   assert b>-1e-5
   j=i+7*k;l=j+7 if k<2 else 21;add(j,l,1e6);add(l,j,b)
 cost=sent=0
 while q-sent>1e-7:
  dist=[1e9]*24;dist[22]=0;pr={}
  for _ in range(23):
   changed=False
   for i,a in enumerate(graph):
    for e in a:
     j,_,z,c=e
     if z>1e-8 and dist[i]+c<dist[j] and dist[i]<1e8:
      dist[j]=dist[i]+c;pr[j]=(i,e);changed=True
   if not changed:break
  if 23 not in pr:break
  delta=q-sent;j=23;path=[]
  while j!=22:
   i,e=pr[j];path.append(e);delta=min(delta,e[2]);j=i
  for e in path:
   e[2]-=delta;graph[e[0]][e[1]][2]+=delta
  sent+=delta;cost+=delta*dist[23]
 return q, max(0,q-sent),cost/q if q-sent<1e-6 else -1
data=[['plan','pct','canceled_bn','missing_bn','other_per_dollar']]
for plan in [1,0]:
 items=[x for x in csv.DictReader(open('detail%d.csv'%plan)) if x['id']=='0' and x['t']=='0']
 d={(int(x['offset'])-1,int(x['order'])):float(x['volume']) for x in items}
 for x in items:
  a=int(x['offset'])-1,int(x['order'])
  for f,k in [(1e-5,'C1'),(.1,'C10'),(1,'C100')]:
   assert abs(run(d,{a:f})[-1]-float(x[k]))<.0001,(x,f)
 for p in range(1,101):
  data.append([plan,p,*run(d,{(t,j):p/100 for t in range(3) for j in [3,4]})])
csv.writer(open('joint.csv','w')).writerows(data)
if True:
 d={(int(x['offset'])-1,int(x['order'])):float(x['volume']) for x in csv.DictReader(open('detail1.csv')) if x['id']=='0' and x['t']=='0'}
 lo,hi=0,1
 for _ in range(30):
  mid=(lo+hi)/2
  if run(d,{(t,j):mid for t in range(3) for j in [3,4]})[1]>1e-6:hi=mid
  else:lo=mid
 print('joint limit',lo)
