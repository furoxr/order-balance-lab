import csv,os,collections,statistics as st,json,math
from pathlib import Path
os.chdir(Path(__file__).parent)
def get(k):
 with open(k+'.csv') as f:yield from csv.reader(f)
def read(k):
 with open(k+'.csv') as f:yield from csv.DictReader(f)
def save(k,a):
 with open(k+'.csv','w') as f:csv.writer(f).writerows(a)
ev=[tuple(map(int,r.values())) for r in read('outcomes')]
assert ev[1:]==[tuple(map(int,r.values())) for r in read('control')] and len(ev)==10001
D=[[] for _ in ev]
g=get('panel');next(g)
for r in g:
 i,t,n=map(int,r[:3]);x=list(map(float,r[3:]))
 assert t==len(D[i])+1 and all(x[j+1]<=x[j]+1e-5 for j in range(16) if j%4!=3)
 assert all(x[j+4]<=x[j]+1e-5 for j in [0,1,2,3,8,9,10,11])
 D[i].append(x)
I=range(1,10001);assert all(len(a)==24 for a in D)
H=[1,3,12,24];E=list(read('effects'))
agg=[['replay','months','type','n','lower','higher','cross','heal','loss','gain']]
for y in [0,1]:
 for h in H:
  for kind in [0,1]:
   r=[x for x in E if int(x['replay'])==y and int(x['months'])==h and (int(x['edge'])>=23)==kind]
   agg.append([y,h,kind]+[sum(int(x[k]) for x in r) for k in ['n','lower','higher','cross','heal']]+[sum(float(x[k]) for x in r) for k in ['damage','gain']])
save('effect_summary',agg)
print(agg[1::2])
def stats(a):
 return [round(a[int((len(a)-1)*p)],2) for p in [.1,.5,.9]]
overview=[['horizon','open10','open50','open90','close10','close50','close90','predict0','real0']]
for h,d in enumerate(H):
 x=[D[i][0][h] for i in I];y=[D[i][0][h+4] for i in I]
 overview.append([d,*stats(sorted(x)),*stats(sorted(y)),sum(v<0 for v in y),sum(D[i][0][12+h]<0 for i in I)])
print(overview)
save('buffers',overview)
def first(i,j,trade=False):
 end=(ev[i][1] or 25)-1
 return next((t for t,x in enumerate(D[i][:end],1) if x[j]<-1e-5 and (not trade or x[j-4]>=-1e-5)),0)
def metrics(signal,target,group,w=3):
 a=[signal[i] for i in group];L=[ev[i][target]-signal[i] for i in group if 0<signal[i]<ev[i][target] and ev[i][target]-signal[i]<=w]
 return [sum(t>0 for t in a),len(L),sum(ev[i][target]>0 for i in group),round(st.mean(L),2) if L else None]
def alerts(j,tr):return [0]+[first(i,j,tr) for i in I]
group=range(5001,10001)
for j in [5,6,7,13,14,15]:
 for tr in [0,1]:
  r=alerts(j,tr)
  print(j,tr,sum(x>0 for x in r),sum(0<r[i]<ev[i][1] for i in I),sum(0<r[i]<ev[i][2] for i in I),metrics(r,1,group),metrics(r,2,group,6))
print('trigger',collections.Counter(x['edge'] for x in (list(read('crossings'))+list(read('examples'))) if int(x['serial'])>0 and int(x['id'])>0 and int(x['t'])<(ev[int(x['id'])][1] or 25) and float(x['a24'])>=0>float(x['b24'])))
locks=list(read('locked'))
assert len(locks)==10000
for i,x in enumerate(locks,1):assert ev[i][:3]==tuple(map(int,[x['id'],x['first'],x['system']]))
terms=collections.defaultdict(list)
for x in read('terms'):
 i=int(x['id'])
 if not i:continue
 a=tuple(int(x[k]) for k in ('first','system','fin'))
 if x['tenor']=='0':assert ev[i][1:]==a
 terms[(x['tenor'],x['offer'],x['scope'])].append(a)
scenario=[['tenor','renewal','scope','first12','first24','sys12','sys24','fin12','fin24']]
timing=[['scenario','t','first','system','fin']]
for n,(k,a) in enumerate(terms.items()):
 assert len(a)==10000
 scenario.append([*k,*[sum(0<r[j]<=h for r in a) for j in range(3) for h in [12,24]]])
 for t in range(1,25):timing.append([n,t,*[sum(r[j]==t for r in a) for j in range(3)]])
save('scenarios',scenario);save('timing',timing)
print('financial hits',[[sum(x[4] for x in timing[1:] if x[0]==k and i*3<x[1]<=3*(i+1)) for i in range(8)] for k in range(5)])
# Restrict observations to months with successful settlement; no look-ahead past the observation.
def sig(i,j,m):
 for t,x in enumerate(D[i][:min(21,(ev[i][1] or 25)-1)],1):
  if m==0 and x[j]<-1e-5 or m==1 and x[j+4]<-1e-5 or m==2 and x[j]>=-1e-5 and x[j+4]<-1e-5:return t
 return 0
tab=[['months','rule','target','alarms','hit','positive','lead']]
for j in [1,2,3]:
 for m in range(3):
  a=[0]+[sig(i,j,m) for i in I]
  for y in [1,2]:tab.append([H[j],m,y,*metrics(a,y,group)])
save('alerts',tab);print(tab)
print(scenario)
