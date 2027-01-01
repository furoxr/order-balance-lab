from datetime import date,timedelta
import math,csv,collections,statistics
start=date(2008,1,30)
end=date(2010,12,31)
keys=['freeze','miss','first5','confirm','strict']
def read(n):
 with open(n+'.csv') as f:return list(csv.DictReader(f))
def save(n,a):
 with open(n+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=a[0]);w.writeheader();w.writerows(a)
def limits(c,n):
 z=1.959964;p=c/n;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));y=p+z*z/(2*n);t=1+z*z/n
 return max(0,(y-h)/t),min(1,(y+h)/t)
def summarize(a):
 n=len(a);out=[];quant=[];counts=[]
 for k in keys:
  x=sorted(t[k] for t in a if t[k]!='-')
  for d in [30,90,366,(end-start).days]:
   day=(start+timedelta(days=d)).isoformat()
   c=sum(t<=day for t in x)
   l,u=limits(c,n)
   out.append(dict(event=k,days=d,end=day,count=c,total=n,percent=100*c/n,mcLow=100*l,mcHigh=100*u))
   quant.append(dict(event=k,days=d,count=c,**{'p'+str(q):x[math.ceil(q*c/100)-1] if c else '-' for q in [5,10,25,50,75,90,95]}))
  hist=collections.Counter(t[:7] for t in x)
  cumulative=0
  for i in range(36):
   mo='%d-%02d'%(2008+i//12,i%12+1)
   b=hist[mo];old=cumulative;cumulative+=b
   counts.append(dict(event=k,month=mo,count=b,percent=100*b/n,cumulative=cumulative,cumulativePercent=100*cumulative/n,remaining=n-cumulative,hazardPercent=100*b/(n-old) if n>old else ''))
 return out,quant,counts
def main():
 a=read('paths')
 assert [int(r['id']) for r in a]==list(range(1,10001)) and len(set(r['seed'] for r in a))==10000
 for r in a:
  for k in keys:assert r[k]=='-' or start<date.fromisoformat(r[k])<=end
  assert (r['miss']!='-' and r['freeze']>=r['miss']) or r['freeze']=='-'
  assert (int(r['peak'])>=5)==(r['freeze']!='-')
  assert r['halt']==r['confirm'][:7]
  assert 0<=float(r['defaults'])<=1.00000001
 out,q,c=summarize(a);save('windows',out);save('quantiles',q);save('monthly',c)
 daily=[]
 for k in keys:
  hist=collections.Counter(t[k] for t in a)
  cum=0
  for d in range(1,(end-start).days+1):
   day=(start+timedelta(days=d)).isoformat()
   cum+=hist[day]
   daily.append(dict(event=k,day=day,elapsed=d,count=hist[day],cumulative=cum,percent=cum/100))
 save('daily',daily)
 grouped=[]
 for field in ['common','spending','hiring','housing','mortgage','liquidity','lending']:
  b=sorted(a,key=lambda r:float(r[field]))
  for j in range(5):
   g=b[2000*j:2000*(j+1)]
   for item in summarize(g)[0]:grouped.append(dict(factor=field,fifth=j+1,**item))
 save('groups',grouped)
 sens=[]
 for amp,name in [(.5,'test0.5_'),(1,'paths'),(1.5,'test1.5_')]:
  b=read(name)[:1000]
  assert len(b)==1000 and all(x['seed']==y['seed'] and float(y['amp'])==amp for x,y in zip(a,b))
  for item in summarize(b)[0]:sens.append(dict(amp=amp,**item))
 save('sensitivity',sens)
 for r in out: print(r['event'],r['days'],r['count'])
if __name__=='__main__':main()
