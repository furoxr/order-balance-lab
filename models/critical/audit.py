import csv,struct,subprocess,os
from pathlib import Path
os.chdir(Path(__file__).parent)
def raw(s):
 v=struct.unpack('<2663d',subprocess.check_output(['node','base.cjs','0','0',str(s)]))
 return v[:7],[(int(i),int(j)) for i,j in zip(v[7:53:2],v[8:53:2])],[v[53+30*i:83+30*i] for i in range(3)]
def calc(f,n,block=None):
 g=[{} for _ in range(2+7*len(series))]
 def add(i,j,x):
  g[i][j]=g[i].get(j,0)+x;g[j].setdefault(i,0.)
 req=0
 for k,row in enumerate(series):
  y=2+7*k
  for i,b in enumerate(row[:7]):
   if k:add(y-7+i,y+i,1e9)
   else:add(0,y+i,init[i])
   if b>0:add(0,y+i,b)
   else:add(y+i,1,-b);req-=b
  for e,(i,j) in enumerate(pairs):
   v=row[7+e]*(1-(f if e==4 else n if e==3 else 0))
   if block==(k,e):v=0
   add(y+i,y+j,v)
 while True:
  prev={0:None};q=[0]
  for i in q:
   for j,v in g[i].items():
    if v>1e-8 and j not in prev:prev[j]=i;q.append(j)
   if 1 in prev:break
  if 1 not in prev:break
  j=1;path=[];v=1e10
  while j:
   i=prev[j];v=min(v,g[i][j]);path.append((i,j));j=i
  for i,j in path:g[i][j]-=v;g[j][i]+=v
  req-=v
 return max(0,req)
def limit(f,n):
 lo=0;hi=1
 for _ in range(30):
  mid=(lo+hi)/2
  if calc(f*mid,n*mid)>1e-6:hi=mid
  else:lo=mid
 return lo
out=[['period','foreign','nonbank','joint','joint25gap','joint40gap','Fgap','Ngap']]
data=list(csv.reader(open('calendar_orders.csv')))
for s in range(1,4):
 init,pairs,series=raw(s)
 for j in range(23):
  for k in range(3):assert abs(calc(0,0,(k,j))-float(data[(s-1)*69+j*3+k][6]))<1e-5
 for e in (3,4):assert abs(calc(e==4,e==3)-float(data[(s-1)*69+e*3][7]))<1e-5
 out.append([s,limit(1,0),limit(0,1),limit(1,1),calc(.25,.25),calc(.4,.4),calc(1,0),calc(0,1)])
 print(out[-1])
csv.writer(open('audit.csv','w')).writerows(out)
grid=[['F_reduction','N_reduction','gap_bn']]+[[f,n,round(calc(f/100,n/100),4)] for f in range(0,101,5) for n in range(0,101,5)]
csv.writer(open('grid.csv','w')).writerows(grid)
# Rebuild the historical prefix and the conditional next three months for an alert case.
v=struct.unpack('<2663d',subprocess.check_output(['node','base.cjs','6143','6143']))
init=v[:7]
series=[v[53+j*30:83+j*30] for j in [0,4,8,12,16,20,24,25,26,27]]
test=[x for x in csv.DictReader(open('orders.csv')) if x['id']=='6143' and x['t']=='7']
assert len(test)==69
for x in test:
 assert abs(calc(0,0,(6+int(x['offset']),pairs.index((int(x['from']),int(x['to'])))))-float(x['min_bn']))<1e-5
print('69 additional edge checks passed')
