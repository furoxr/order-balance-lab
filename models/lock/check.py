from pathlib import Path
import csv,os
os.chdir(Path(__file__).parent)
pairs=[(i,0) for i in range(2,7)]+[(4,1),(5,1),(6,1),(2,1),(4,2),(5,2),(6,2),(4,3),(5,3),(5,4),(4,5),(6,4),(6,5),(3,5),(3,4),(2,4),(5,6),(4,6)]
def shortage(a):
 g=[{} for _ in range(2+7*len(a)//30)]
 def add(i,j,c):
  g[i][j]=g[i].get(j,0)+c;g[j].setdefault(i,0)
 q=0
 for t in range(len(a)//30):
  k=2+7*t
  for i,b in enumerate(a[30*t:30*t+7]):
   if t:add(k+i-7,k+i,1e7)
   if b>0:add(0,k+i,b)
   else:add(k+i,1,-b);q-=b
  for e,(u,v) in enumerate(pairs):add(k+u,k+v,a[30*t+7+e])
 while True:
  queue=[0];prev={0:-1}
  for i in queue:
   for j,c in g[i].items():
    if c>1e-8 and j not in prev:prev[j]=i;queue.append(j)
   if 1 in prev:break
  if 1 not in prev:return max(q,0)
  j=1;path=[];v=1e10
  while j!=0:
   i=prev[j];path.append((i,j));v=min(v,g[i][j]);j=i
  for i,j in path:g[i][j]-=v;g[j][i]+=v
  q-=v
r={int(x['id']):x for x in csv.DictReader(open('locked.csv')) if x['kind']=='2'}
n=len(r)
for row in csv.reader(open('verification.csv')):
 i,t,e=map(int,row[:3]);x=r.pop(i);size=float(row[3]);a=list(map(float,row[4:]));assert len(a)==30*(25-t)
 assert shortage(a)<1e-5
 u,v=pairs[e]
 a[u]-=size;a[v]+=size;a[7+e]-=size
 assert abs(shortage(a)+float(x['after']))<1e-5
assert not r
print('verified',n)
