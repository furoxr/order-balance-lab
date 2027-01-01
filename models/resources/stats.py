import json,csv,statistics as st,os,collections
from pathlib import Path
os.chdir(Path(__file__).parent)
names=['固定货币＋等额分红','可结转额度','到期清零额度','免费按申请顺序','基本品免费＋其余竞价','无货币、基本品优先按比例']
scenarios=['如实申报','仅免费申领多报','电力、算力与设备扩容55%','铜回收率90%','硬件参照规模','初始货币按流动资产分布','基本品出价权重翻倍','铜回收率30%','全部申报都放大','回收30%并保留未来开采份额','无货币优先级对照']
def read(n):
 with open(n+'.csv') as f:
  for d in csv.DictReader(f):yield {k:float(v) for k,v in d.items()}
Y=collections.defaultdict(list);S={};A={}
for r in read('years'):
 k=int(r['scenario']),int(r['mode']);Y[k].append(r)
assert len(Y)==54
def calc(k,rows):
 assert len(rows)==10000 and len(Y[k])==100
 assert all(x['id']==i+1 for i,x in enumerate(rows))
 z={j:st.fmean(x[j] for x in rows) for j in rows[0] if j not in ['id','stress','exhaust']}
 for f in ['stress','exhaust']:
  d=[r[f] for r in rows if r[f]]
  z[f]=len(d)/len(rows);z['med'+f]=st.median(d) if d else None
 for j in ['total','basic','extras','waste','urgency','low','high','power','land','copper','compute','machines']:
  assert abs(z[j]-st.fmean(v[j] for v in Y[k]))<2e-6,(k,j,z[j],st.fmean(v[j] for v in Y[k]))
 for j in ['bindE','bindL','bindM','bindC','bindR','food','home','care','transport','digital','leisure']:z[j]=st.fmean(v[j] for v in Y[k])
 z['remain']=Y[k][-1]['ore']
 for j in ['total','basic']:
  a=sorted(x[j] for x in rows)
  z[j+'10']=a[999];z[j+'90']=a[8999]
 S[k]=z
 if k[0]==0:A[k[1]]={j:[x[j] for x in rows] for j in ['total','basic','urgent' if 'urgent' in rows[0] else 'urgency','bad']}
prev=None
for r in read('paths'):
 k=int(r['scenario']),int(r['mode'])
 if prev!=k:
  if prev!=None:calc(prev,rows)
  rows=[];prev=k
 rows.append(r)
calc(prev,rows)
assert len(S)==54
for j in range(3):assert S[0,j]['total']==S[1,j]['total']
pairs=[]
for i in [0,1,2,3,4]:
 for key,a in A[5].items():
  diff=[x-y for x,y in zip(a,A[i][key])];mid=st.fmean(diff);se=st.stdev(diff)/100
  pairs.append([i,key,mid,se,sum(v>0 for v in diff)/len(diff)])
with open('paired.csv','w') as f:
 w=csv.writer(f);w.writerow('comparison,metric,mode5_minus_other,mc_se,share_mode5_greater'.split(','));w.writerows(pairs)
with open('summary.csv','w',encoding='utf-8-sig') as f:
 writer=csv.DictWriter(f,fieldnames=['scenarioName','name']+list(S[0,0]));writer.writeheader()
 for (s,i),v in sorted(S.items()):writer.writerow(dict(scenarioName=scenarios[s],name=names[i],**v))
for k in S:
 if k[0] in [0,1,2,3,4,7,8]:print(k,*[round(S[k][j]*100,2) for j in ['total','basic','extras','bad','urgency','waste','exhaust','stress','endtotal']])
Path('data.json').write_text(json.dumps(dict(names=names,scenarios=scenarios,rows=[dict(s=s,m=m,v=v,y=Y[s,m]) for (s,m),v in sorted(S.items())]),ensure_ascii=False))
