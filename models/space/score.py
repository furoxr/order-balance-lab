import csv,os,math,statistics as st,json
from pathlib import Path
os.chdir(Path(__file__).parent)
def read(k):
 with open(k+'.csv') as f:return list(csv.DictReader(f))
def save(k,a):
 with open(k+'.csv','w') as f:
  w=csv.writer(f);w.writerows(a)
ref=read('reference')
assert len(ref)==10000
def load(k):
 D=[[] for i in range(10001)];event=[0]*10001
 with open(k+'.csv') as f:
  for x in csv.DictReader(f):
   i,t,n,h,h2,fail=[int(x[j]) for j in ('id','t','n','hits','half','fail')]
   if fail<0:event[i]=t;continue
   D[i].append((t,h/n,2*h2/n,float(x['buffer']),fail))
 return D,event
D,evt=load('space')
for i,r in enumerate(ref,1):
 assert int(r['first'])==evt[i],(i,evt[i],r)
 assert int(r['warning'])==next((x[0] for x in D[i] if x[-1]),0),i
 assert len(D[i])==min(21,(evt[i] or 25)-1)
anchor=load('anchor')[0][0]
print(anchor[:4])
print('zero but feasible',sum(x[1]==0 and not x[4] for a in D for x in a),sum(len(a) for a in D))
def scores(i,idx=1):
 v=[D[0][0][idx]]+[x[idx] for x in D[i]]
 out=[]
 for t,x,y,h,f in D[i]:
  a=v[t]-2*v[t-1]+v[t-2] if t>=2 else 0
  u=v[t]-v[t-1]
  # Downward projection of the sampled feasibility share. Lower is worse.
  out.append((0 if f else 9,v[t],v[t]+.25*u,v[t]+.25*u+.125*a,h,h+v[t]+.25*u+.125*a))
 return out
S=[scores(i) if i else [] for i in range(10001)]
def stats(ids,times):
 tp=fp=late=fn=0;leads=[]
 for i in ids:
  t=times[i];e=evt[i]
  if t and 0<e-t<=3:tp+=1;leads.append(e-t)
  elif t:
   fp+=1;late+=int(e>0)
  elif e:fn+=1
 return [tp,fp,late,fn,round(100*tp/max(1,tp+fp),2),round(100*tp/max(1,tp+fn+late),2),round(st.mean(leads),3) if leads else 0]
train=range(1,5001);test=range(5001,10001);allid=range(1,10001)
def baseline():return [0]+[int(r['warning']) for r in ref]
def tune(j,limit):
 changes=[]
 for i in train:
  best=math.inf
  for t,x in enumerate(S[i],1):
   if x[j]<best:changes.append((x[j],i,t));best=x[j]
 times=[0]*10001;tp=fp=0;choice=(-1,0,-10)
 changes.sort()
 for k,(s,i,t) in enumerate(changes):
  if times[i]:
   if 0<evt[i]-times[i]<=3:tp-=1
   else:fp-=1
  times[i]=t
  if 0<evt[i]-t<=3:tp+=1
  else:fp+=1
  if k+1<len(changes) and changes[k+1][0]==s:continue
  if fp>limit:break
  choice=max(choice,(tp,-fp,s))
 return choice[2]
def pred(j,c,src=S):return [next((t for t,x in enumerate(a,1) if x[j]<=c),0) for a in src]
names=['前版精确无解预报','空间','空间与速度','空间与速度及加速度','额度缓冲','空间动态与缓冲']
metrics=[['method','threshold','set','hit','miss3','later','silent','precision','recall','meanLead']]
times=[baseline()];limit=stats(train,times[0])[1]
for j in range(6):
 c=0 if j==0 else tune(j,limit)
 if j:times.append(pred(j,c))
 for tag,ids in [('train',train),('test',test),('all',allid)]:
  metrics.append([names[j],c,tag]+stats(ids,times[j]))
  if tag=='test':print(metrics[-1])
save('metrics',metrics)
def extra(src):
 for r in src:
  for j,x in enumerate(r):
   r[j]=x+((-10 if x[0]==0 else (x[5] if j>0 else 10)),)
extra(S)
c=tune(6,limit*1.25)
times.append(pred(6,c))
for tag,ids in [('train',train),('test',test),('all',allid)]:
 metrics.append(['保留前版并增报',c,tag]+stats(ids,times[6]))
 print(metrics[-1])
save('metrics',metrics)
rows=[['id','first','multi','baseline','dynamic','combo','overlay']]
for i in allid:rows.append([i,evt[i],ref[i-1]['multi'],*[times[j][i] for j in [0,3,5,6]]])
save('results',rows)
print('multi',[(i,*rows[i][1:]) for i in allid if int(ref[i-1]['multi'])])
print('changed',sum(times[6][i]!=times[0][i] for i in test))
print('early paired',sum(0<times[6][i]<times[0][i] and evt[i] and evt[i]-times[6][i]<=3 for i in test))
print('histo',[[sum(1 for r in ref if j*3<int(r[k])<=j*3+3) for j in range(8)] for k in ['first','large2','multi']])
ids=[5055,6143,9961,8306,5830,10000]
monthly=[['month','first','large2','multi','comboAlarm','baseAlarm']]
for t in range(1,25):
 monthly.append(['%04d-%02d'%(2027+(t-1)//12,(t-1)%12+1),*[sum(int(r[k])==t for r in ref) for k in ['first','large2','multi']],*[times[j].count(t) for j in [5,0]]])
save('events',monthly)
examples={}
for i in ids:
 v0=D[0][0][1];v1=None;rr=[]
 for t,v,_,h,f in D[i]:
  rr.append([monthly[t][0],round(100*v,2),round(100*(v-v0),2),round(100*(v-2*v0+v1),2) if v1!=None else '—',round(100*h,2),f or '—'])
  v1,v0=v0,v
 examples[i]=[rr,[monthly[k][0] if k else '无' for k in [times[5][i],times[0][i],evt[i],int(ref[i-1]['multi'])]]]
def table(h,rr):
 return '<div><table><tr>'+''.join('<th>'+k+'</th>' for k in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(k)+'</td>' for k in row)+'</tr>' for row in rr)+'</table></div>'
page='''<!DOCTYPE html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>美国七部门｜履约空间</title><style>
body{background:#f2f2ed;color:#192e3d;font:16px/1.8 system-ui;max-width:1040px;margin:4vw auto;padding:0 4%}section{background:white;border-radius:14px;padding:3%;margin:26px 0}h1{font-size:clamp(25px,4vw,44px);line-height:1.3;margin:12px 0}h2{font-size:21px;margin-top:0}b,a,summary{color:#007465}small{color:#526675}strong{color:#ac492e}summary{cursor:pointer}div{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:7px;border-bottom:1px solid #dee5e3}td:first-child,th:first-child{text-align:left}select{font:inherit;padding:4px;background:#e7f4f0;border:0}figure{display:flex;align-items:end;min-width:690px;height:190px;margin:0;text-align:center;font-size:12px}span{width:4.16%}i{background:#027967;display:block;width:77%;margin:auto}span:nth-child(n+13) i{background:#365779}header{border-top:4px solid #047464;padding-top:16px}</style>
<header><b>美国七部门　/　信息截至 2026 年 12 月 30 日　/　10,000 条路径</b>
<h1>可行交易空间先缩后扩，危机日期仍难确定</h1>基准计划下仍有可行解。两年内 533 条路径出现首次缺口，其中 15 条达到跨部门严重压力标准。新增预警指标在部分路径上更早发现风险，但整体表现弱于上一版。</header>
<section><h2>01　可行空间怎样变化？</h2>固定私人部门的起始状态及行为假设，替换各期财政账户余额、当时上月底已发行国债的到期安排，按同月收支和借款计划推三个月。只比较财政日历的影响。'''
page+=table('财政账户日期 覆盖期 可行组合占比 月变化（百分点） 额度缓冲',[
['2026-10-28','11月至次年1月','5.41%','—','34.57%'],['2026-11-25','12月至次年2月','1.43%','−3.98','28.91%'],['2026-12-23','次年1月至3月','1.99%','+0.56','30.18%']])
page+='''<p>二阶差分为 +4.54 个百分点/月²。只有三期，一次二阶差分不能判定趋势。各月使用同一组 262,144 个随机组合。额度缓冲是未来三个月所有可选融资上限能同时削减的最大比例，其他订单固定，仍允许重配融资。</p><p><strong>1.99% 不代表另外 98.01% 的未来都会出事。</strong> 它指 69 笔可选融资各自按上限的 0 至 100% 独立均匀成交时，可行组合的比例。如果改为 80% 至 100%，本次三期抽样全可行。资金调度有协调，现实订单不会等概率出现。</p></section>
<section><h2>02　未来两年的时间分布　<select onchange="chart(+this.value)"><option value=1>首次履约无解</option><option value=2>连续大额缺口</option><option value=3>跨部门严重压力</option></select></h2><div><figure id=fig></figure></div><p id=total></p><small>每根柱为当月首次触发的路径数，绿为 2027 年，蓝为 2028 年。纵轴随选项缩放。连续大额指最低累计外援连续两个月各增加至少 500 亿美元。跨部门要求累计至少 1,000 亿美元且任一单部门获得无限注资仍不足以清偿。后者仅为假设标准。</small>
<p>2028 年第三季度出现 9 条跨部门压力路径。如此稀少的模拟事件不足以确定真实高风险季度。指标只用于观察，未改变任何参与者行为，事件分布沿用相同路径。</p></section>
<section><h2>03　速度和加速度能否提早预警？</h2>前 5,000 条用于定阈值，后 5,000 条用来比较。后半有 283 条路径出现首次缺口。每条只计第一次报警，随后 1 至 3 个月首次无解才算命中。'''
page+=table('方法 命中 未在3个月兑现 预警兑现率 缺口捕获率 平均提前月数',[[r[0],r[3],r[4],str(r[7])+'%',str(r[8])+'%',r[9]] for r in metrics if r[2]=='test' and r[0] in [names[x] for x in [0,2,3,5]]])
page+='''<p>综合指标比原方法早且及时命中的有 19 条。两种方法命中的样本不同，不能直接用平均提前月数相减。加入加速度后，误报由 56 次降到 45 次，及时命中仍为 28 次。保留原预警并给新指标额外 25% 的训练误报预算后，训练集选出的规则仍只报原信号。</p>
<p>这是模型内部留出检验。空间和额度缓冲单独使用时，最低档分数并列太多，在相同误报预算下找不到可触发的阈值。新指标无法替代精确求解。</p></section>
<section><h2>04　查看单条路径　<select onchange="example(this.value)">'''+''.join('<option>'+str(i)+'</option>' for i in ids)+'''</select></h2>
<p id=msg></p><div id=example></div><small>显示首次缺口前、仍有完整三个月预测期的月份。变化为百分点/月，加速度为百分点/月²。最后一列为条件预测中第几个月首次无解。路径 5055 是提前命中的例子，6143 出现严重压力但综合指标没有预警。</small></section>
<section><h2>05　计算边界</h2><p>部门为联邦政府、四家科技企业、其余企业、居民、银行、非银行金融机构、海外。每月 23 条可选融资边，其余为路径内承诺付款。每个观察点用过去的行为偏差按月保留 82%，不读取未来随机创新。每次在未来三个月的额度范围内抽 1,024 套融资方案，用相同的随机数比较不同月份。可行性要求每月末各部门余额非负。未抽中可行组合时另算 128 种部门切分的最小割，精确检查有无解。</p>
<p>历史融资允许重排，是乐观的可行性上界。新增融资在窗口外还本，未模拟日内挤兑、政策反应、违约传染和后续利息。四家科技公司包括非 AI 业务。模型未在真实金融危机上校准。</p>
<a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">国债余额</a> · <a href="https://fred.stlouisfed.org/series/WDTGAL">财政账户</a> · <a href="https://home.treasury.gov/news/press-releases/sb0675/">净借款计划</a> · <a href="https://www.federalreserve.gov/releases/z1/current/html/F2_2_s.htm">部门资金</a></section>
<script>const months='''+json.dumps(monthly[1:])+',ex='+json.dumps(examples)+'''
function chart(j){let a=months.map(x=>x[j]);document.getElementById('fig').innerHTML=a.map((v,i)=>'<span>'+v+'<i style="height:'+v/Math.max(...a)*140+'px"></i>'+(i%12+1)+'月</span>').join('');document.getElementById('total').textContent='一年内 '+a.slice(0,12).reduce((x,y)=>x+y)+' 条　/　两年内 '+a.reduce((x,y)=>x+y)+' 条'}
function example(i){let [a,b]=ex[i];document.getElementById('msg').textContent=['综合预警','原预警','首次缺口','跨部门压力'].map((x,j)=>x+' '+b[j]).join('　');document.getElementById('example').innerHTML='<table><tr><th>月份</th><th>空间 %</th><th>变化</th><th>加速度</th><th>缓冲 %</th><th>预计无解月序</th></tr>'+a.map(x=>'<tr><td>'+x.join('</td><td>')+'</td></tr>').join('')+'</table>'}chart(1);example(5055)</script></html>'''
Path('index.html').write_text(page)
half=[scores(i,2) if i else [] for i in range(10001)]
c=metrics[1+5*3][1]
hp=pred(5,c,half)
save('sampling',[['plans','hit','miss3','later','silent','precision','recall','meanLead'],[512]+stats(test,hp),[1024]+stats(test,times[5])])
assert sum(0<times[5][i]<times[0][i] and 0<evt[i]-times[5][i]<=3 for i in test)==19
assert all(monthly[i+1][1]==sum(x==i+1 for x in evt) for i in range(24))
