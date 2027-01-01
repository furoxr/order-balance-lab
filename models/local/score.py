import os,csv,collections,statistics as st,json
from pathlib import Path
os.chdir(Path(__file__).parent)
def write(k,rows):
 with open(k+'.csv','w') as f:csv.writer(f).writerows(rows)
def read(k):
 with open(k+'.csv') as f:
  for r in csv.DictReader(f):yield r
ps=[[] for _ in range(14)]
for r in read('paths'):ps[int(r['mode'])].append([int(r[k]) for k in ['first','system','resolved','recovery','mask','fin','bank']])
ref=[int(x['first']) for x in read('reference')]
def count(a,j,t):return sum(0<x[j]<=t for x in a)
stats=[['mode','first3','first12','first24','system3','system12','system24','fin3','fin12','fin24','recovered']]
timing=[['mode','month','first','system','fin']]
for k,a in enumerate(ps):
 assert len(a)==10000
 stats.append([k]+[count(a,j,t) for j in (0,1,5) for t in (3,12,24)]+[sum(x[3]>0 for x in a)])
 for t in range(1,25):timing.append([k,t,sum(x[0]==t for x in a),sum(x[1]==t for x in a),sum(x[5]==t for x in a)])
print(stats);print([r[3] for r in timing[1:25]])
write('scenarios',stats);write('timing',timing)
a=ps[0];print('late',collections.Counter(x[2] for x in a if x[2]),'who',collections.Counter(x[4] for x in a).most_common(12))
pairs=[(i,0) for i in range(2,7)]+[(4,1),(5,1),(6,1),(2,1),(4,2),(5,2),(6,2),(4,3),(5,3),(5,4),(4,5),(6,4),(6,5),(3,5),(3,4),(2,4),(5,6),(4,6)]
# With starting balances fixed, each negative-net subset must have enough incoming limits.
cuts=[([i for i in range(7) if s>>i&1],[e for e,(i,j) in enumerate(pairs) if s>>j&1 and not s>>i&1]) for s in range(1,128)]
def gap(v,lim):
 return max(0,max(-sum(v[i] for i in I)-sum(lim[j] for j in E) for I,E in cuts))
cl=[['id','first','type','additional_rounds','opening_gap','remaining_gap','oldFirst','severe']]
for row in csv.reader(open('audit.csv')):
 i,t=map(int,row[:2]);v=list(map(float,row[2:]));assert len(v)==60
 prior,post=gap(v[:7],v[14:37]),gap(v[7:14],v[37:])
 assert abs(sum(v[:7])-sum(v[7:14]))<1e-4 and prior<post+1e-4
 first,sev,extra,rec,who,fin,bank=a[i-1];old=ref[i-1];assert first==t
 if extra:
  assert post<1e-4;k=1
 elif post<1e-4:k=2
 elif prior<1e-4:k=3
 elif not old or old>first:k=4
 else:k=5
 cl.append([i,t,k,extra-10 if extra else '',round(prior,5),round(post,5),old,sev])
print('categories',collections.Counter(x[2] for x in cl[1:]))
print('severe categories',collections.Counter(x[2] for x in cl[1:] if x[-1]))
write('diagnosis',cl)
hist=[[] for _ in a]
for r in read('monthly_results'):
 i=int(r['id'])-1
 hist[i].append([int(r['find']),float(r['start']),float(r['mid']),float(r['estRound']),float(r['unpaid']),int(r['bad']),float(r['volume']),int(r['mask'])])
for h,x in zip(hist,a):
 assert len(h)==24
 assert next((j+1 for j,r in enumerate(h) if r[4]>1e-6),0)==x[0]
 assert next((j+1 for j in range(1,24) if all(r[4]>=100 and r[5]>=2 for r in h[j-1:j+1])),0)==x[1]
train=range(5000);test=range(5000,10000)
def metrics(times,event,group,window=3):
 leads=[];fp=0;tp=0;positive=0
 for i in group:
  t=times[i];e=a[i][event];positive+=bool(e)
  if t:
   if 0<e-t<=window:leads.append(e-t);tp+=1
   else:fp+=1
 return [tp,fp,positive,round(100*tp/(tp+fp),2) if tp+fp else None,round(100*tp/positive,2),round(st.mean(leads),2) if leads else None]
signals=[['method','target','split','hit','outside','totalEvents','precision','recall','lead']]
X=[];near=[]
for i,h in enumerate(hist):
 rows=[];q=0;u=0
 for t,(r,g,m,f,b,n,vol,mask) in enumerate(h[:21],1):
  if b>1e-6:break
  rows.append([r,r-q,r+.5*(r-q)+.25*(r-2*q+u),g,m,f])
  u,q=q,r
 X.append(rows)
 near.append(next((k+1 for k,r in enumerate(rows) if r[0]>=8),0))
for k in [0,1]:
 for tag,I in [('train',train),('test',test)]:signals.append(['slack2',k,tag,*metrics(near,k,I)])
def tune(j):
 changes=[]
 for i in train:
  best=0
  for t,x in enumerate(X[i],1):
   if x[j]>best:best=x[j];changes.append((-best,i,t))
 changes.sort();times=[0]*10000;fp=tp=0;opt=(-1,0,1e8)
 for h,(v,i,t) in enumerate(changes):
  if times[i]:
   if 0<a[i][0]-times[i]<=3:tp-=1
   else:fp-=1
  times[i]=t
  if 0<a[i][0]-t<=3:tp+=1
  else:fp+=1
  if h+1<len(changes) and v==changes[h+1][0]:continue
  if fp>250:break
  opt=max(opt,(tp,-fp,-v))
 return opt[-1]
preds=[near]
for j,name in enumerate(['duration','increase','dynamics','opening','mid','eta']):
 c=tune(j);p=[next((k+1 for k,r in enumerate(rows) if r[j]>=c),0) for rows in X];preds.append(p)
 for k in [0,1]:
  for tag,I in [('train',train),('test',test)]:signals.append([name+' >= '+str(c),k,tag,*metrics(p,k,I)])
for tag,I in [('train',train),('test',test)]:
 signals.append(['firstMiss',1,tag,*metrics([r[0] for r in a],1,I)])
 # Estimate search time from the first five rounds, stop on first deadline miss.
 tp=fp=fn=tn=0
 for i in I:
  for x in hist[i]:
   alert=x[3]>10;miss=x[4]>1e-6
   if alert and miss:tp+=1
   if alert and not miss:fp+=1
   if not alert and miss:fn+=1
   if not alert and not miss:tn+=1
   if miss:break
 print('intra',tag,tp,fp,fn,tn)
 signals.append(['round5',0,tag,tp,fp,tp+fn,round(100*tp/(tp+fp),2),round(100*tp/(tp+fn),2),'5 rounds'])
print([x for x in signals if x[2]=='test'])
write('signals',signals)
write('alerts',[['id','first','severe','slack2','duration','increase','dynamics','opening','mid','eta']]+[[i+1,*a[i][:2],*[p[i] for p in preds]] for i in range(10000)])
print('sensitive',[[sum(bool(x[1] and not y[1]) for x,y in zip(a,aa)),sum(bool(y[1] and not x[1]) for x,y in zip(a,aa))] for aa in ps])
def table(h,rows):
 return '<div><table><tr>'+''.join('<th>'+x+'</th>' for x in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</table></div>'
def pct(n):return '%.2f%%'%(n/100)
def date(t):return '%d-%02d'%(2027+(t-1)//12,(t-1)%12+1) if t else '未出现'
names=['基准 · 10 轮','6 轮','15 轮','20 轮','全部报价可见','较低可见度','增大单次成交上限','非政府现金目标降到 10%','政府额外预筹半月付款','政府现金目标降至 60%','财政收支均摊','短期续作 25% 假设','短期续作 50% 假设','短期续作 75% 假设']
cases={}
for i in [1,5009,5016,5035,5070]:
 f,s,e,recover,*_=a[i-1]
 cases[i]=[date(f),date(s),e,date(recover),[[date(j),round(g,1),round(m,1),t if t>=0 else '超时',10-t if t>=0 else '—',round(b,2),n] for j,(t,g,m,eta,b,n,v,mask) in enumerate(hist[i-1],1)]]
labels=['增加撮合时间就能补足','还有额度，但原规则没用上','需要撤回本月已成交订单','必须调整更早的资金安排','原七部门网络截至当月也无解']
def counts(k):
 return [[labels[j-1],sum(x[2]==j and bool(x[7] or not k) for x in cl[1:])] for j in range(1,6)]
assert len(cl)-1==count(a,0,24)
assert all(x[0]==0 or x[1]==0 or x[1]>x[0] for x in a)
for h,x in zip(hist,a):
 assert next((j+1 for j in range(1,24) if all(r[4]>=100 and r[5]>=2 and r[7]&48 for r in h[j-1:j+1])),0)==x[5]
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name=viewport content="width=device-width,initial-scale=1"><title>谁能在付款前找到资金？</title>
<style>body{background:#f1f3ef;color:#162e3a;font:16px/1.8 system-ui;margin:4vw auto;max-width:1050px;padding:0 4%}section{background:white;border-radius:15px;padding:3.5%;margin:24px 0}header{border-top:4px solid #027367;padding-top:15px}h1{font-size:clamp(30px,4vw,46px);line-height:1.3;margin:12px 0}h2{font-size:21px;line-height:1.5;margin-top:0}a,b{color:#007368}small{color:#486373}strong{color:#ac4326}div{overflow:auto}table{border-collapse:collapse;white-space:nowrap;text-align:right;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #dee4e1}td:first-child,th:first-child{text-align:left}figure{margin:0;display:flex;align-items:end;height:190px;min-width:790px;font-size:12px;text-align:center}span{width:4.16%}i{display:block;margin:auto;width:77%;background:#027967}span:nth-child(n+13) i{background:#325c79}select{font:inherit;background:#e8f4f2;border:none;padding:6px}summary{cursor:pointer;color:#007267}aside{background:#f5f7f6;padding:12px}</style>
<header><b>美国七部门　/　截至 2026 年 12 月 30 日　/　10,000 条配对路径</b><h1>资金来得及到位吗？</h1>每组只凭自己的余额、已知收付款、历史成交与能看到的订单决策。基准中，4,884 条路径出现首次逾期。锁定已有成交后，多给 50 轮撮合只让 37 条赶上。模型无法据此确定美国下一次金融危机的日期。</header>
<section><h2>01　改变交易条件，查看首次事件分布</h2><select id="mode">'''+''.join('<option value="'+str(i)+'">'+x+'</option>' for i,x in enumerate(names))+'''</select>　<select id=event><option value=3>跨部门持续欠付</option><option value=2>任一组首次逾期</option><option value=4>金融机构也连续欠付</option></select><div><figure id=plot></figure></div><aside id=msg></aside><small>柱为当月首次触发条数，绿为 2027 年，蓝为 2028 年，纵轴按场景缩放。空白表示没有触发。次数来自模拟，不是校准概率。</small>
<p>跨部门持续欠付要求连续两个月各有至少两组拖欠，且每月末未付总额达到 1,000 亿美元。严格口径还要求每个月都有银行或非银组欠付。基准中前者 993 条，后者 0 条。七组内部净额相抵，可能掩盖单家机构的倒闭。严格口径零触发不表示现实风险为零。</p></section>
<section><h2>02　第一次没付清，问题出在哪里？</h2>只在交易结束后运行可行性检查。先锁定所有已成交订单，再依次放宽月内撮合限制和历史资金安排。'''
page+=table('最先能解决问题的条件 首次逾期路径 其中随后持续欠付',[[x,y,z[1]] for (x,y),z in zip(counts(0),counts(1))])
page+='''<p>4,184 条路径在进入当月时已经没有补救方案，但若事先知道未来、允许重排此前融资，依旧可行。不能推断当时的交易者有能力预知并避免。111 条在同一时间范围内连全局重排也无解。全局检查只用于归因，结果不回传。</p></section>
<section><h2>03　用时间余量预警</h2>
<p>每月开始时，先登记本月已知账单。首次所有部门的预计月末余额都不为负，记为找到方案。基准每月给 10 轮，完成时剩余轮数就是时间余量。不存在轮次与自然日的固定换算。</p>
<p><b>当月第 5 轮。</b> 各缺款组按自身缺口消除速度估算所需总轮数，任一组预计超过 10 轮即报警。留出样本中 826 个报警月有 720 个当月首次逾期，兑现率 87.17%，但 2,468 个逾期月中漏掉 1,748 个。只观察各路径首次逾期前至当月。</p>
<p><b>提前 1 至 3 个月。</b> 前 5,000 条路径挑选阈值，后 5,000 条验证。每条只取仍在按期交易时的第一次预警，最后三个月不再发新预警。</p>'''
page+=table('规则 目标 命中 未及时兑现 兑现率 捕获率',[[name,target,s[3],s[4],str(s[6])+'%',str(s[7])+'%'] for name,target,key,q in [('剩余 ≤3 轮','首次逾期','duration',0),('剩余 ≤2 轮','首次逾期','slack2',0),('时长、速度、加速度','首次逾期','dynamics',0),('剩余 ≤3 轮','持续欠付','duration',1)] for s in signals if s[0].startswith(key) and s[1]==q and s[2]=='test'])
page+='''<p>仅剩 3 轮或更少时，提前报警捕获 311 条首次逾期路径。对于更严重的持续欠付只命中 7 条。这个指标对当期结算更有用。</p></section>
<section><h2>04　哪些选择会改变结果？</h2>'''
page+=table('条件 一年首次逾期 两年首次逾期 一年持续欠付 两年持续欠付 两年金融参与',[ [names[r[0]]]+[pct(r[j]) for j in (2,3,5,6,9)] for r in stats[1:]])
page+='''<small>各行使用相同随机路径，每次改一项。延长所有月份的轮数会改变未来资金分布，与仅在首次逾期月补时的试验不同。三档短期续作是新增假设账期的敏感性测试，未取得真实双边合同。</small>
<p>基准在 2028 年 11、12 月共 623 条首次持续欠付。均摊基准财政收支后降到 255 条。越靠近窗口终点，重复财政日历、持续累积的欠款和窗口外还本假设越重要。</p></section>
<section><h2>05　单条路径　<select id=path>'''+''.join('<option>'+str(i)+'</option>' for i in cases)+'''</select></h2><aside id=caption></aside><div id=detail style="max-height:390px"></div><small>单位为十亿美元。0 轮表示初始无需额外撮合即可覆盖本月付款。第 1 号在 2027 年 12 月付不清，额外 1 轮可补足。5016 号需要改变更早安排。5035 号在首次逾期时全局重排也不够。</small></section>
<section><h2>06　边界和来源</h2>每类参与者合成一个账户，月初账单与额度来自原模型。交易双方本地报量和报价，报价每轮更新，未成交部分下轮重报。分组资金缓冲、可见度、轮数和再融资条件都是实验假设，未校准历史交易速度。报价利息不在两年窗口内结算。没有政策干预、保证金追缴和逐家银行挤兑。结果只说明给定行为的后果。<p>
<a href="https://home.treasury.gov/news/press-releases/sb0675">借款计划</a> · <a href="https://fred.stlouisfed.org/series/WDTGAL">财政账户</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F4_1_s.htm">联邦基金及回购</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F3_2_s.htm">国债持仓</a> · <a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">到期明细</a></p></section>
<script>const rows='''+json.dumps(timing[1:])+',cases='+json.dumps(cases)+'''
const el=id=>document.getElementById(id)
function chart(){let k=24*el('mode').value,d=rows.slice(k,k+24).map(r=>r[+el('event').value]),mx=Math.max(1,...d);el('plot').innerHTML=d.map((v,i)=>'<span>'+v+'<i style="height:'+140*v/mx+'px"></i>'+(i%12+1)+'月</span>').join('');el('msg').textContent='一年内 '+d.slice(0,12).reduce((x,y)=>x+y)+' 条　/　两年内 '+d.reduce((x,y)=>x+y)+' 条'}
function example(){let [t,s,e,r,a]=cases[el('path').value];el('caption').textContent='初次逾期 '+t+'　持续欠付 '+s+'　实际路径首次清欠 '+r+'　延时对照 '+(e?'第 '+e+' 轮补齐':'60 轮仍不足');el('detail').innerHTML='<table><tr><th>月份</th><th>初始缺口</th><th>第5轮缺口</th><th>找到方案</th><th>余量</th><th>期末未付</th><th>欠付组数</th></tr>'+a.map(r=>'<tr><td>'+r.join('</td><td>')+'</td></tr>').join('')+'</table>'}
el('mode').onchange=el('event').onchange=chart;el('path').onchange=example;chart();example()</script></html>'''
Path('index.html').write_text(page)
