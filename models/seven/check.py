import json,csv,os
from pathlib import Path
os.chdir(Path(__file__).parent)
data=json.load(open('cases.json'));r=list(csv.DictReader(open('paths.csv')))[:10000]
# independent min cut: source-side set must expand as cash can be carried forward
def solve(series,force=0):
 dp=[1e20]*128;dp[force]=0
 out=[]
 for t,(a,o) in enumerate(series):
  for bit in (1,2,4,8,16,32,64):
   for i in range(128):
    if i&bit:dp[i]=min(dp[i],dp[i^bit])
  for i in range(128):
   dp[i]+=sum(v+(0 if t else data['initial'][j]) for j,v in enumerate(a) if not i>>j&1)+sum(v for j,k,v in o if i>>j&1 and not i>>k&1)
  out.append(-min(dp))
 return out
for x in data['sample']:
 a=r[x['id']-1];g=solve(x['series'])
 assert next((i+1 for i,v in enumerate(g) if v>1e-5),0)==int(a['first'])
 assert abs(g[-1]-float(a['deficit24']))<.0001
 if max(g)>=100:
  b=[solve(x['series'],1<<i) for i in range(7)]
  assert next((i+1 for i,v in enumerate(g) if v>=100 and min(s[i] for s in b)>1e-5),0)==int(a['multi'])
print(len(data['sample']),'verified')
