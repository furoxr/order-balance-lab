import csv,os,statistics as st,json,math,collections
from pathlib import Path
os.chdir(Path(__file__).parent)
names=['原有股权分布，可交易','起初按户均分，可交易','AI 分配额征收 75% 后按户发放','等额不可转让收益权','原有股权＋低成本竞争','不可转让＋低成本竞争','不可转让＋国债滚续','原有股权＋国债滚续','不可转让＋季度结算','不可转让＋留存 15% 不再支出','AI 分配额全部转给家庭','各类收益都按户均分','AI 分配额征收 50% 后按户发放','不自动化的参照组','不可转让＋每月两次结算','原有股权冻结不交易','初始均分＋每月限售 0.1%','AI 分配额征收 85% 后按户发放','AI 分配额征收 90% 后按户发放','AI 分配额征收 95% 后按户发放','不可转让＋留存 15% 全再投资']
names+=['工资归零时才均分，可交易','起初均分，过渡后才准交易','不可转让 · 45% 收入池','不可转让 · 75% 收入池','可交易 · 两期现金目标']
def load(k):
 with open(k+'.csv') as f:
  for r in csv.DictReader(f):yield {j:float(v) for j,v in r.items()}
T=[[] for _ in names]
for r in load('years'):T[int(r['mode'])].append(r)
def summarize():
 by=collections.defaultdict(list)
 for r in load('paths'):by[int(r['mode'])].append(r)
 S=[]
 for k in range(len(names)):
  a=by[k]
  assert len(a)==10000 and len(T[k])==110 and (k==13 or all(r['wages']==0 for r in T[k][10:]))
  assert all(int(x['id'])==j+1 for j,x in enumerate(a))
  z={j:round(sum(x[j] for x in a)/len(a),7) for j in ['q10','q50','cons','low','price','ownership','cash','turnover','hLate','gLate','shortfall','startC','startL','bad','aiCash']}
  z['top']=sum(x['top'] for x in T[k][-10:])/10
  assert abs(z['cons']-sum(x['cons'] for x in T[k][-10:])/10)<1e-5
  z['first50']=next((i-9 for i,x in enumerate(T[k]) if x['ownership']>.5),None)
  z['first80']=next((i-9 for i,x in enumerate(T[k]) if x['ownership']>.8),None)
  for f in ['clearH','clearG']:
   d=[x[f]-1 for x in a if x[f]]
   z[f]=len(d)/len(a);z['median'+f]=st.median(d) if d else None
  y=sorted(x['cons'] for x in a)
  z['p10'],z['p90']=y[999],y[8999]
  for q,l in [(.7,.5),(.8,.6),(.9,.7)]:
   z['pass'+str(int(q*100))]=sum(x['cons']>=q and x['low']>=l and x['hLate']<=.001 and x['gLate']<=.001 for x in a)/len(a)
  z['all10']=sum(x['lastBad']==0 for x in a)/len(a)
  z['full']=sum(x['bad']==0 for x in a)/len(a)
  S.append(dict(mode=k,name=names[k],**z))
  print(k,*[round(z[j],3) if z[j]!=None else '-' for j in ['cons','low','price','ownership','cash','hLate','gLate','pass80','all10','full','first50','first80','medianclearH','medianclearG']])
 assert max(abs(x['cons']-y['cons']) for x,y in zip(by[3],by[10]))<.0001
 with open('summary.csv','w',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=S[0]);w.writeheader();w.writerows(S)
 Path('data.json').write_text(json.dumps(dict(s=S,y=T),ensure_ascii=False))
if __name__=='__main__':summarize()
