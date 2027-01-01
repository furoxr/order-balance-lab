from pathlib import Path
import csv,statistics as st,os,collections
os.chdir(Path(__file__).parent)
def save(k,a):
 with open(k+'.csv','w') as f:csv.writer(f).writerows(a)
def read(k):return list(csv.DictReader(open(k+'.csv')))
ref=read('reference')
ev=[0]+[int(x['first']) for x in ref];multi=[0]+[int(x['multi']) for x in ref]
old=[0]+[int(x['warning']) for x in ref]
D=[[] for _ in ev];earliest=[0]*len(D)
with open('indicators.csv') as f:
 for x in csv.DictReader(f):
  i,t,fail=map(int,[x['id'],x['t'],x['fail']])
  if fail<0:earliest[i]=t;continue
  D[i].append((t,fail,*[float(x[j]) for j in ['peak','lossRatio','hhi','channelHHI','share','count','links']]))
assert ev==earliest and len(ref)==10000
assert all(old[i]==next((x[0] for x in D[i] if x[1]),0) and len(D[i])==min(21,(ev[i] or 25)-1) for i in range(1,len(D)))
train=range(1,5001);test=range(5001,10001);ids=range(1,10001)
def pressure(x):
 _,_,u,l,h,c,*_=x
 return (u*(1+.2*h)+l*(1+.2*c))/2
def features(i):
 last=pressure(D[0][0]);out=[]
 for t,f,p,l,h,c,*_ in D[i]:
  if f:out.append((0,0,0,0,0,2));last=None;continue
  r=pressure(D[i][t-1]);speed=r-last if last!=None else 0
  out.append((p,l,(p+l)/2,r,r+.3*speed,r+.3*speed))
  last=r
 return out
S=[[]]+[features(i) for i in ids]
def metrics(group,a,w):
 tp=fp=late=silent=0;leads=[]
 for i in group:
  d=ev[i]-a[i]
  if a[i] and 0<d<=w:tp+=1;leads.append(d)
  elif a[i]:fp+=1;late+=int(ev[i]>0)
  elif ev[i]:silent+=1
 return [tp,fp,late,silent,round(100*tp/(tp+fp),2) if tp+fp else '',round(100*tp/(tp+silent+late),2),round(st.mean(leads),3) if leads else '']
def tune(j,cap,w):
 # Sort only changes in each path's record high.
 changes=[]
 for i in train:
  b=0
  for t,x in enumerate(S[i],1):
   if x[j]>b:changes.append((-x[j],i,t));b=x[j]
 changes.sort();a=[0]*len(D);tp=fp=0;best=(-1,0,3.)
 for q,(v,i,t) in enumerate(changes):
  if a[i]:
   if 0<ev[i]-a[i]<=w:tp-=1
   else:fp-=1
  a[i]=t
  if 0<ev[i]-t<=w:tp+=1
  else:fp+=1
  if q+1<len(changes) and changes[q+1][0]==v:continue
  if fp>cap:break
  best=max(best,(tp,-fp,-v))
 return best[2]
names=['必要单笔','渠道损失','两者均值','纳入集中度','加入变化速度','联合预警','联合预警宽松','原预警']
table=[['window','method','cut','set','hit','outside','later','silent','precision','recall','lead','pairedEarlier','severeBeforeFirst']]
signals=[]
for w in [3,6]:
 cap=metrics(train,old,w)[1]
 for j,name in enumerate(names):
  k=min(5,j)
  c=tune(k,cap*(1.25 if j==6 else 1),w) if j<7 else 2
  a=[next((t for t,x in enumerate(u,1) if x[k]>=c),0) for u in S] if j<7 else old
  if w==3:signals.append(a)
  for tag,group in [('train',train),('test',test),('all',ids)]:
   row=[w,name,c,tag,*metrics(group,a,w),sum(0<a[i]<old[i] and 0<ev[i]-a[i]<=w for i in group),sum(bool(multi[i] and a[i]) for i in group)]
   table.append(row)
   if tag=='test':print(row)
save('metrics',table)
save('alerts',[['id','first','multi']+names]+[[i,ev[i],multi[i]]+[a[i] for a in signals] for i in ids])
print('counts',sum(bool(multi[i]) for i in test))
print('cases',[(i,ev[i],multi[i],signals[4][i],old[i]) for i in ids if multi[i]])
print('examples',[(i,ev[i],signals[4][i],old[i]) for i in test if 0<signals[4][i]<old[i] and 0<ev[i]-signals[4][i]<=3][:5])
groups=collections.defaultdict(list)
for x in read('stress'):
 i,f,n,t,m=map(int,x.values())
 if not f:assert t==ev[i] and m==multi[i]
 groups[f,n].append((t,m))
report=[['foreign','nonbank','first3','first12','first24','multi3','multi12','multi24']]
months=[['foreign','nonbank','month','first','multi']]
for (f,n),a in groups.items():
 assert len(a)==10000
 report.append([f,n]+[sum(0<x[j]<=t for x in a) for j in [0,1] for t in [3,12,24]])
 for t in range(1,25):months.append([f,n,t]+[sum(x[j]==t for x in a) for j in [0,1]])
save('scenarios',report);save('timing',months);print(report)
import json
tableMetrics=table
trace=[r for r in read("indicators") if r["id"]=="6143"]
def table(h,a):
 return '<div><table><tr>'+''.join('<th>'+x+'</th>' for x in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in r)+'</tr>' for r in a)+'</table></div>'
scenarios=['基准','海外 −25%','两方各 −25%','两方各 −40%']
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>美国七部门｜必要融资与替代能力</title><style>
body{background:#f6f4ee;color:#152e3a;font:16px/1.8 system-ui;max-width:1000px;margin:4vw auto;padding:0 4%}section{background:white;border-radius:14px;padding:3.5%;margin:24px 0}h1{font-size:clamp(25px,4vw,44px);line-height:1.25;margin:12px 0}h2{font-size:21px;line-height:1.5;margin-top:0}b,a,summary{color:#076f67}small{color:#526675}strong{color:#ad4427}summary{cursor:pointer}div{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:7px;border-bottom:1px solid #dee5e3}td:first-child,th:first-child{text-align:left}select{font:inherit;padding:4px;background:#e7f4f0;border:0}figure{display:flex;align-items:end;min-width:690px;height:190px;margin:0;text-align:center;font-size:12px}span{width:4.16%}i{background:#027967;display:block;width:77%;margin:auto}span:nth-child(n+13) i{background:#365779}header{border-top:4px solid #047464;padding-top:16px}input{width:100%;accent-color:#00796c}aside{padding:14px;background:#f5f6f4;border-radius:10px}output{font-weight:bold;color:#00796c}</style>
<header><b>2026.12.30　/　美国七部门　/　每个情景 10,000 条路径</b>
<h1>单月买单都有替代，跨月认购却有两个缺口</h1>按基准订单，未来三个月内任意一笔融资都可以单独取消。若海外或非银机构有一方整个季度退出美债认购，七部门便无法同时按原计划付款。模型没有给出可信的危机日期。</header>
<section><h2>01　第一季度还能少买多少美债？</h2>
固定其他订单，自行调整两方 2027 年 1 至 3 月每月认购额度的削减比例。允许其他渠道在各自上限内补位。<p>
<label>海外认购额度减少　<output id=fo></output><input type=range id=forg min=0 max=100 step=5 value=40></label>
<label>非银认购额度减少　<output id=no></output><input type=range id=nb min=0 max=100 step=5 value=40></label></p>
<aside id=answer></aside><small>逐点求解 441 种组合，零缺口表示至少有一组可行方案。下方为二分搜索得到的临界削减比例。固定私人部门输入，对比三期财政日历，并非实时历史回测。</small>'''
page+=table('财政余额日 仅海外 仅非银 两方同步',[['2026-'+d]+[f'{100*float(x[k]):.2f}%' for k in ['foreign','nonbank','joint']] for d,x in zip(['10-28','11-25','12-23'],read('audit'))])
page+='''<p>两方同步削减的缓冲先降 7.27 个百分点，随后恢复 1.67 个百分点。三期对比中买方构成和其他参数固定，变化不能归因于投资者真实意愿。若两方分别完全退出，单独造成的缺口约为 4,132 亿美元和 3,723 亿美元，不能相加。</p></section>
<section><h2>02　改变首季认购上限，重新计算两年</h2>'''
page+=table('情景 首季无解 一年无解 两年无解 一年跨部门 两年跨部门',[[n]+['%.2f%%'%(r[j]/100) for j in [2,3,4,6,7]] for n,r in zip(scenarios,report[1:])])
page+='<p><select id=sc>'+''.join('<option value="'+str(i)+'">'+n+'</option>' for i,n in enumerate(scenarios))+'''</select>　<select id=event><option value=3>首次无解</option><option value=4>跨部门严重压力</option></select></p><div><figure id=bars></figure></div><small>各月首次触发条数，绿色 2027 年，蓝色 2028 年。各图纵轴独立。2 年中有 15 条基准路径达到跨部门标准，9 条在 2028 年第三季度。样本过少，无法据此定位下一次金融危机。</small>
<p>首次无解表示即使优化全部可选融资也无法每月足额付款。跨部门严重压力要求最低累计外援达到 1,000 亿美元，且单独向任一个部门无限注资都无解。缺口出现后仍按原付款计划计量外援需求。冲击只持续第一季度，后续恢复原额度规则。</p></section>
<section><h2>03　新指标能否在无解之前预警？</h2>前 5,000 条路径选择门槛，后 5,000 条有 283 条出现首次缺口。按第一次预警后三个月内出现首次缺口计命中。'''
page+=table('指标 命中 未及时兑现 兑现率 捕获率 命中平均提前月数',[[x[1],x[4],x[5],str(x[8])+'%',str(x[9])+'%',x[10]] for x in tableMetrics if x[0]==3 and x[3]=='test' and x[1] in names[:5]+[names[-1]]])
page+='''<p>综合指标在 41 条路径上比原方法早且及时命中，但总体漏报多。加上集中度没有提高命中数。纳入变化速度后，命中数从 55 减至 47。留出集中 8 条跨部门严重压力路径，综合指标只在其中 1 条的首次缺口前报警。预警对象是首次缺口，非危机日期。</p>
<details open><summary>查看 6143 号路径，提前一个月报警的案例</summary>
<p>2027 年 7 月，必要订单由 4 笔增至 12 笔，最难替代的一笔必须成交至少 87.55%。综合指标当月报警，原预报 8 月报警。9 月首次无解，10 月跨部门压力。必要融资方集中度同期下降，说明更多渠道可能同时变得不可缺少。</p>'''
page+=table('2027年 必要笔数 必要金额下界（亿美元） 最大必需比例 出资方HHI',[[x[0],int(x[7]),round(float(r['min_bn'])*10),f'{x[2]*100:.1f}%',round(x[4],3) if x[7] else '—'] for x,r in zip(D[6143][:7],trace)])
page+='''</details></section><section><h2>04　如何验证不可替代性</h2><p>每月 23 条可选融资边，三个月共 69 笔。对给定路径每笔单独求全局最小成交额，正值表示所有可行方案都需要该笔。另按资金方向同时撤掉连续三个月的订单，检验能否替代。渠道集中度按撤单缺口份额的平方和计算；单笔集中度按必要金额份额的平方和计算。无必要交易时不定义集中度。当前渠道缺口集中度约 0.501，接近两个方向均分。</p>
<p>每条路径只用当时可见的偏差按 82% 月度持续率外推三个月，允许重排历史融资。七部门以现金、订单、账期为状态。限额、配对及冲击过程为假设，月内净额结算，新融资在预测期外还本。未包含政策干预、挤兑和违约后的行为反馈。所有频率都只适用于模型内部。</p>
<a href="https://home.treasury.gov/news/press-releases/sb0675">财政部借款计划</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F3_2_s.htm">持仓</a> · <a href="https://fred.stlouisfed.org/series/WDTGAL">财政账户</a> · <a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">到期明细</a></section>
<script>const grid='''+json.dumps([float(x['gap_bn']) for x in read('grid')])+',months='+json.dumps(months[1:])+'''
const el=k=>document.getElementById(k)
function gap(){let x=+el('forg').value,y=+el('nb').value,v=grid[x/5*21+y/5];el('fo').textContent=x+'%';el('no').textContent=y+'%';el('answer').innerHTML=v>0?'<strong>无法同时履约　最低资金缺口 '+(10*v).toFixed(1)+' 亿美元</strong>':'<b>存在同时履约方案　最低资金缺口为零</b>'}
function plot(){let t=24*el('sc').value,a=months.slice(t,t+24).map(r=>r[el('event').value]);el('bars').innerHTML=a.map((v,i)=>'<span>'+v+'<i style="height:'+v/Math.max(...a)*140+'px"></i>'+(i%12+1)+'月</span>').join('')}
el('nb').oninput=el('forg').oninput=gap;el('sc').onchange=el('event').onchange=plot;gap();plot()</script></html>'''
Path('index.html').write_text(page)
