from pathlib import Path
import csv,statistics as st,os,collections,json
os.chdir(Path(__file__).parent)
def save(k,a):
 with open(k+'.csv','w') as f:csv.writer(f).writerows(a)
ref=list(csv.DictReader(open('reference.csv')))
ev=[0]+[int(x['first']) for x in ref];multi=[0]+[int(x['multi']) for x in ref]
old=[0]+[int(x['warning']) for x in ref]
train=range(1,5001);test=range(5001,10001);ids=range(1,10001)
def load(s):
 D=[[] for _ in ev];first=[0]*len(D)
 with open('cost'+s+'.csv') as f:
  next(f)
  for x in csv.reader(f):
   i,t,q=map(int,x[:3])
   if q==-1:first[i]=t;continue
   D[i].append([q]+([float(x[j]) for j in [5,6,8,9,11,12,7,13]] if not q else [0]*8))
 assert first==ev and len(ref)==10000
 assert all(old[i]==next((t for t,x in enumerate(D[i],1) if x[0]),0) and len(D[i])==min(21,(ev[i] or 25)-1) for i in ids)
 return D
def features(i):
 out=[];l=D[0][0][1];v=None
 for f,c,u,c10,u10,b,r,p,m in D[i]:
  if f:
   out.append((0,0,0,0,0,0,100));l=v=None;continue
  delta=c-l if l!=None else 0
  acc=delta-v if v!=None else 0
  dynamic=c+.5*delta+.25*acc
  comb=dynamic+u+u10+r
  out.append((c,c+.5*delta,dynamic,u10,r,comb,comb))
  v=delta if l!=None else None;l=c
 return out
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
 changes.sort();a=[0]*len(D);tp=fp=0;best=(-1,0,101.)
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
names=['首美元成本','成本与速度','成本与速度及加速度','撤10%无解权重','整单无解权重','成本动态与不可替代','联合','原规则']
out=[['plan','method','threshold','group','hit','outside','later','silent','precision','recall','meanLead','earlier','beforeSevere']]
for plan in ['0','1']:
 D=load(plan);S=[[]]+[features(i) for i in ids]
 preds=[]
 for j,name in enumerate(names):
  threshold=tune(j,metrics(train,old,3)[1],3) if j<7 else 100
  a=[next((k for k,x in enumerate(s,1) if x[j]>=threshold),0) for s in S] if j<7 else old
  preds.append(a)
  for group,g in [('train',train),('test',test),('all',ids)]:
   row=[plan,name,threshold,group,*metrics(g,a,3),sum(0<a[i]<old[i] and 0<ev[i]-a[i]<=3 for i in g),sum(bool(multi[i] and a[i]) for i in g)]
   out.append(row)
   if group=='test':print(row)
 save('alerts'+plan,[['id','first','multi']+names]+[[i,ev[i],multi[i]]+[a[i] for a in preds] for i in ids])
save('metrics',out)
print('bad cases',[(i,ev[i],multi[i],preds[2][i],preds[5][i],old[i]) for i in ids if multi[i]])
for j in [2,5]:
 print('early',[(i,ev[i],preds[j][i],old[i]) for i in test if 0<preds[j][i]<old[i] and 0<ev[i]-preds[j][i]<=3][:6])
groups=collections.defaultdict(list)
for x in csv.DictReader(open('stress.csv')):
 i,f,n,t,m=map(int,x.values())
 if not f:assert t==ev[i] and m==multi[i]
 groups[f].append((t,m))
report=[['cancel','first3','first12','first24','multi3','multi12','multi24']]
months=[['cancel','month','first','multi']]
for f,a in groups.items():
 assert len(a)==10000
 report.append([f]+[sum(0<x[j]<=t for x in a) for j in [0,1] for t in [3,12,24]])
 for t in range(1,25):months.append([f,t]+[sum(x[j]==t for x in a) for j in [0,1]])
save('scenarios',report);save('timing',months);print(report)
for j in [1,2,3,4,5,6]:
 a=[next((k for k,x in enumerate(d,1) if not x[0] and x[j]>0),0) for d in D]
 print(j,metrics(test,a,3),sum(bool(a[i]) for i in ids))
print('n',sum(len(d) for d in D[1:]), sum(not x[0] for d in D[1:] for x in d))
def grid(labels,rows):
 return '<div><table><tr>'+''.join('<th>'+k+'</th>' for k in labels.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</table></div>'
def fmt(v):return '%.2f%%'%(v/100)
def date(i):return '%d-%02d'%(2027+(i-1)//12,(i-1)%12+1) if i else '未触发'
def path(i):
 tab=[];last=D[0][0][1];dv=None
 for t,x in enumerate(D[i],1):
  f,c,u=x[0:3]
  if f:
   tab.append([date(t),'预计无解','—','—','—','—']);last=dv=None;continue
  dc=c-last if last!=None else None
  fmt3=lambda v:'%.4f'%v if v!=None else '—'
  tab.append([date(t),fmt3(c),fmt3(dc),fmt3(dc-dv if dc!=None and dv!=None else None),'%.2f%%'%(u*100),'%.2f%%'%(100*x[6])]);last=c;dv=dc
 return [date(preds[5][i]),date(old[i]),date(ev[i]),date(multi[i]),tab]
paths={i:path(i) for i in [6288,6143,9108,5055,9961]}
j=[[float(x[k]) for k in ['canceled_bn','missing_bn','other_per_dollar']] for x in csv.DictReader(open('joint.csv')) if x['plan']=='1']
page='''<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>撤单后，谁能补位？｜美国七部门</title>
<style>body{margin:4vw auto;background:#f1f3f1;color:#17313a;font:16px/1.8 system-ui;max-width:1000px;padding:0 4%}section{padding:3.5%;background:white;border-radius:14px;margin:26px 0}h1{font-size:clamp(28px,4vw,46px);line-height:1.24;margin:16px 0}h2{font-size:21px;line-height:1.5;margin-top:0}b,a,summary{color:#007261}small{color:#4d6571}strong{color:#ae4722}summary{cursor:pointer}div{overflow:auto}table{border-collapse:collapse;white-space:nowrap;text-align:right;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid #dce3e1;padding:7px}td:first-child,th:first-child{text-align:left}header{border-top:4px solid #007261;padding-top:16px}select{font:inherit;padding:5px;border:none;background:#e7f4f0}figure{display:flex;align-items:end;height:185px;min-width:760px;margin:0;font-size:12px;text-align:center}span{width:4.16%}i{display:block;margin:auto;width:75%;background:#087866}span:nth-child(n+13) i{background:#305c7b}input{width:100%;accent-color:#007261}aside{padding:12px;background:#f4f7f6}</style>
<header><b>美国七部门　/　截至 2026 年 12 月 30 日　/　10,000 条配对路径</b>
<h1>撤掉一美元买单，其他订单要改多少？</h1>单笔撤单的调整成本没有稳定预警危机。同步撤单时，即使此前补位成本很低，也可能很快耗尽可用额度。</header>
<section><h2>01　海外与非银机构同时撤回美债买单</h2>2027 年第一季度，两类机构每月各撤回相同比例的原定认购。其余买家可以补位。以下固定其他经济行为，按原计划起算。
<p><label>撤单比例　<b id=pct></b><input id=p type=range min=1 max=100 value=35></label></p><aside id=ans></aside>
<p>撤 33% 时可以用账户余额应对；撤 35% 时每 1 美元需改动约 0.045 美元的其他订单；撤 36% 时无法全额补位。临界比例约 <b>35.13%</b>。它取决于发债、买家额度、资金和不可延期支出的假设。前版 38.80% 以更大的认购上限为分母，两个数字不能用于判断风险的升降。</p>
<small>按成交额改动的绝对值计量，每笔只计一次，不计原撤单、余额变化或手续费。补位失败时显示无法覆盖的缺口。此处允许使用现金直到余额为零。</small></section>
<section><h2>02　相同撤单冲击，不同未来买卖行为</h2>各行使用完全相同的 10,000 组随机行为，冲击只持续第一季度。第一列是两组买家的撤单比例，其他为模拟路径累计占比。'''
page+=grid('撤单 首季首次缺口 一年缺口 两年缺口 一年跨部门 两年跨部门',[[str(r[0])+'%']+[fmt(r[k]) for k in [1,2,3,5,6]] for r in report[1:]])
page+='<p><select id="sc">'+''.join('<option value="'+str(i)+'">'+('基准' if not x[0] else '撤单 '+str(x[0])+'%')+'</option>' for i,x in enumerate(report[1:]))+'''</select>　<select id=what><option value=2>首次无解</option><option value=3>跨部门严重压力</option></select></p>
<div><figure id=fig></figure></div><small>柱高为每月首次触发的路径数，绿色 2027 年，蓝色 2028 年。各图独立缩放。四组压力情景未赋现实权重。</small>
<p>首次无解指即使提前知道订单并重排融资，仍无法每月全部支付。跨部门标准另要求累计最低外援至少 1,000 亿美元，且向任一单独部门无限补充现金仍无解。基准下 15 条符合，9 条集中在 2028 年第三季度。它们来自模拟，无法给美国下一场危机定时。</p></section>
<section><h2>03　成本的变化能否提前预警？</h2>前 5,000 条选门槛，后 5,000 条检验，验证集中有 283 条路径出现首次缺口。第一次报警后 1 至 3 个月出现缺口才计入命中。'''
page+=grid('方法 命中 未及时兑现 兑现率 缺口捕获率',[[x[1],x[4],x[5],str(x[8])+'%',str(x[9])+'%'] for x in out if x[0]=='1' and x[3]=='test' and x[1]!='联合'])
page+='''<p>“原规则”按当前偏差衰减外推三个月，直接检查有无履约方案。允许同时使用原规则和新分数，训练集选出的门槛只触发原规则。成本变化不适合替代付款可行性检查。</p>
<p><b>起始方案影响很大。</b> 基准按计划发行并按额度分配，30 笔正金额订单逐笔单独撤去首美元或整笔，余额均可吸收。若只为避免余额为负才融资，首美元的加权平均改动升至 0.317 美元。两者都用模拟下单，没有观察到真实逐笔承诺。</p></section>
<section><h2>04　逐月看一条路径　<select id=case>'''+''.join('<option>'+str(i)+'</option>' for i in paths)+'''</select></h2><p id=result></p>
<div id=detail style="max-height:390px"></div>
<small>成本为可补位订单按金额加权的边际改动，单位为美元/美元。速度为月差，加速度为二阶月差。不可补位权重单列，不纳入有限成本平均。6288 是综合指标提前命中的例子，6143 属于漏报。只显示可评估的预警时点。</small></section>
<section><h2>05　哪些订单能改？</h2>
<p>每次选定一笔正金额的国债认购、其他可选融资、消费、政府采购、净进口、科技服务净付款或设备采购进行撤单。其余经营付款、税、工资、已约定还本等保持不变。允许其余 23 条月度融资方向在限额内调整。按月净额结算，未来三个月偿付能力以七部门账户非负为准。</p>
<p>时间网络中，每一美元融资增减计 1，跨月留存和动用现金计 0。用最小费用流寻找改动最少的补位方案。初始账本允许重排已有融资，测撤单成本时锁定该账本的过去。新融资在窗口外到期。模型未覆盖央行紧急响应、逐行挤兑、利差重定价和违约连锁反馈。各部门的真实数据用于初始化，行为与额度是假设。</p>
<a href="https://home.treasury.gov/news/press-releases/sb0675/">财政部借款计划</a> · <a href="https://fred.stlouisfed.org/series/WDTGAL">政府账户</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F3_2_s.htm">国债持仓</a> · <a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">到期表</a></section>
<script>const J='''+json.dumps(j)+',M='+json.dumps(months[1:])+',P='+json.dumps(paths)+'''
const el=k=>document.getElementById(k)
function gap(){let x=+el("p").value,[a,b,c]=J[x-1];el("pct").textContent=x+"%";el("ans").innerHTML="撤回 "+(a*10).toFixed(1)+" 亿美元。"+(c<0?"<strong>无法全额补位，最低缺口 "+(b*10).toFixed(1)+" 亿美元。</strong>":"<b>每 1 美元需改动 "+c.toFixed(4)+" 美元，合计 "+(a*c*10).toFixed(1)+" 亿美元。</b>")}
function graph(){let t=24*el("sc").value,a=M.slice(t,t+24).map(x=>x[el("what").value]);el("fig").innerHTML=a.map((v,i)=>'<span>'+v+'<i style="height:'+v/Math.max(...a)*138+'px"></i>'+(i%12+1)+'月</span>').join('')}
function detail(){let a=P[el("case").value];el("result").textContent=["综合预警","原预警","首次缺口","跨部门压力"].map((x,j)=>x+" "+a[j]).join("　");el("detail").innerHTML="<table><tr><th>月份</th><th>首美元成本</th><th>速度</th><th>加速度</th><th>首美元无解权重</th><th>整单无解权重</th></tr>"+a[4].map(r=>"<tr><td>"+r.join("</td><td>")+"</td></tr>").join("")+"</table>"}
el('case').onchange=detail;el('p').oninput=gap;el('sc').onchange=el('what').onchange=graph;detail();gap();graph()</script></html>'''
Path('index.html').write_text(page)
