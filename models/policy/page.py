from pathlib import Path
import os,csv,json
os.chdir(Path(__file__).parent)
def load(n):
 with open(n+'.csv') as f:return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
r=sum((load(n) for n in ['grid','fine','combo','extra']),[])
assert len(r)==865 and len({(x['policy'],x['ai'],x['rate']) for x in r})==865
for x in r:
 assert x['n']==10000 and x['strict']<=x['stable']<=x['all']<=x['loose']
 assert x['all']<=min(x['CH'],x['E'],x['G']) and x['CH']<=min(x['C'],x['H'])
 assert x['budget']+x['levy']<=x['pool']*x['rate']/100+.001
 assert x['delivered']<=x['budget']+.001
names=['每月按户返还','按工资缺口补贴','全民等额收益权 · 按季','按到期额抵月供','缩短工时与工时补贴','商品结账折扣','旧口径复核','补财政 → 按户返还','补财政 → 抵月供','补财政 → 抵月供 → 余款按户']
ps=[0,1,2,3,4,5,7,8,9]
levels=[10,30,50,70,90]
s={}
with open('thresholds.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['政策','替代率','家庭过半','四项过半','四项八成','严格过半','最高四项通过率','对应预算率'])
 for i in ps:
  s[i]={}
  for a in levels:
   b=sorted([x for x in r if x['ai']==a and (x['policy']==i or x['rate']==0)],key=lambda x:x['rate'])
   assert all(any(x['rate']==k for x in b) for k in range(0,101,10))
   s[i][a]=b
   peak=max(b,key=lambda x:x['all'])
   w.writerow([names[i],a]+[next((int(x['rate']) for x in b if x[k]>=v),'未达') for k,v in [('CH',50),('all',50),('all',80),('strict',50)]]+[peak['all'],int(peak['rate'])])
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>AI 收益该如何分配？</title>
<style>body{background:#f4f3ed;color:#15333d;font:16px/1.78 system-ui;margin:4vw auto;max-width:1060px;padding:0 4%}header{border-top:4px solid #007467;padding-top:15px}h1{font-size:clamp(27px,4vw,44px);line-height:1.26;margin:12px 0}h2{font-size:21px;margin-top:0;line-height:1.5}b,a{color:#006d63}strong{color:#a94b24}small{color:#48616a}section{padding:3.4%;background:white;border-radius:14px;margin:24px 0}select{font:inherit;padding:6px;background:#e6f3ed;border:none;max-width:100%}div{overflow:auto}table{font-size:14px;white-space:nowrap;border-collapse:collapse;text-align:right;width:100%;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #e0e5e3}td:first-child,th:first-child{text-align:left}aside{padding:15px;background:#eff5f2;margin:14px 0}summary{cursor:pointer}svg{min-width:610px;width:100%}button{font:inherit;color:inherit;border:0;padding:7px;background:transparent;cursor:pointer}#matrix td{padding:2px}#matrix button:focus{outline:2px solid #ae4627}</style>
<header><b>美国 · 2027—2028　/　40 组家庭　/　每格 10,000 条路径</b><h1>同样一笔 AI 节省额，先补哪张账单？</h1>在高替代情景中，直接给家庭现金能提高消费，但工资税基缩小仍可能让政府资金吃紧。把资金分给财政和还贷家庭，在本次规则下更容易让四项同时达标。比例都是预算占企业直接净节省额的上限。</header>
<section><h2>01　各方案首次达标的受测预算比例</h2><select id=goal><option value=all>四项同时达标</option><option value=CH>仅看家庭消费和偿债</option><option value=stable>较严 · 消费95%和两个月</option><option value=strict>严格 · 消费不降且不欠付</option><option value=loose>宽松 · 消费85%和六个月</option></select>　<select id=bar><option value=50>至少 50% 路径</option><option value=80>至少 80% 路径</option><option value=90>至少 90% 路径</option></select><div id=threshold></div>
<small>列为目标劳动替代率。0% 表示不追加政策即达到所选条件。“—”表示已测比例没有达标。没有假设单调性，预算更高也可能让企业无法履约。严格口径下，新政策还要弥补原模型本来就有的缺口。</small></section>
<section><h2>02　切换方案，点击格子看各部门</h2><select id=policy>'''+''.join('<option value="'+str(i)+'" '+('selected' if i==8 else '')+'>'+names[i]+'</option>' for i in ps)+'''</select>
<p>行是替代率，列是预算比例。格中为达到上方所选条件的路径百分比。颜色越深，达标路径越多。</p><div id=matrix></div><aside id=details></aside><div id=checks></div>
<p><b>家庭同时达标</b>　<strong>四项同时达标</strong>　灰线为上方选定的通过率门槛。</p><div id=chart></div><small>曲线横轴为政策预算上限。圆点是实际测试值，连线仅供阅读。实际发放可能低于预算，例如债务补贴受当月欠款限制。财政部分为应缴金额，企业发生欠付时政府可少收。</small></section>
<section><h2>03　如何理解 90% 替代情景</h2>
<p>若只按户发钱，预算 60% 时消费量比零替代组高 8.27%，家庭两项同时达标的路径占 53.53%。政府只有 2.07% 达标，四项同时过关的仅 1.45%。</p>
<p>先补财政再抵月供，预算 38% 时四项通过率为 56.26%，但低收入 40% 的消费量仍比零替代组少 7.91%。把预算提高到 50%，四项通过率为 87.75%，低收入 40% 消费仍少 1.47%。</p>
<p>若抵完月供还把余款按户平分，预算 53% 时低收入 40% 的消费量比对照高 1.49%，四项通过率 87.39%。收益在家庭之间的分布需要单独检查。</p></section>
<section><h2>04　实验口径和限制</h2>
<p>每条路径单独判定。主口径要求第二年实际消费量不低于同种子零替代组的 90%。家庭、企业、政府各自不得连续三个月有至少 5% 到期金额未付。企业按普通企业和科技企业中当月较差者判断。家庭按全部家庭债务金额计算，不能保证每户都能履约。财政看联邦政府所有账单，包含一般支出。零替代无政策时四项通过率为 28.75%，绝对水平对政府筹资和企业支出假设敏感。</p>
<p>主预算按实际 AI 替代量乘基准人工单价，再扣 25% 服务成本。没有把普通市场中未成交的劳动全算作 AI 收益。替代率首年逐步上升，第二年维持。组合方案先从同一预算中向政府划拨工资订单缩减额的 12.24%，不超过预算。按户基本收入和全民收益权分别简化为月付与季付等额权益，债务补贴直接用于偿还，缩短工时方案按成交工时补贴，商品折扣只对已购商品生效。</p>
<p>工资、商品及股票基金按限价订单成交。未模拟完整税法、央行救助、企业破产退出、股权控制或新产业创造。新增贷款在两年后还本。路径频率不是美国现实经济概率，也不能用来确定法定税率。</p>
<a href="https://www.federalreserve.gov/econres/scfindex.htm">美联储家庭财务调查</a> · <a href="https://www.bea.gov/news/2026/personal-income-and-outlays-november-2026">个人收入和消费</a> · <a href="https://fred.stlouisfed.org/series/TDSP">家庭偿债</a></section>
<script>const S='''+json.dumps(s)+',N='+json.dumps(names,ensure_ascii=False)+',P='+json.dumps(ps)+'''
const el=k=>document.getElementById(k),A=[10,30,50,70,90],R=Array.from({length:11},(_,i)=>i*10),pct=v=>v.toFixed(2)+'%',tbl=(cols,rows)=>'<table><tr>'+cols.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</table>'
let ai=90,rate=40;
function inspect(a,r){
ai=a;rate=r;let d=S[el('policy').value][a],x=d.find(z=>z.rate===r),k=el('goal').value,bar=+el('bar').value
el('details').innerHTML='<b>替代 '+a+'% · 预算 '+r+'% · 所选通过率 '+pct(x[k])+'</b><br>第二年消费量变化 '+pct(x.consumption)+'，收入最低 40% 家庭变化 '+pct(x.bottom40)+'。期末家庭未付比例均值 '+pct(x.unpaid)+'。<br>两年每条路径平均净节省 '+(x.pool/1000).toFixed(2)+' 万亿美元，追加企业税单 '+(x.levy/1000).toFixed(2)+' 万亿，家庭实收或抵扣 '+(x.delivered/1000).toFixed(2)+' 万亿。'
el('checks').innerHTML=tbl(['消费','偿债','企业','政府','家庭两项','四项'],[['C','H','E','G','CH','all'].map(i=>pct(x[i]))])
let g='<svg viewBox="0 0 880 296">',X=v=>52+7.8*v,Y=v=>250-2.25*v
for(let i=0;i<=100;i+=20)g+='<path stroke="#dde4e1" d="M52 '+Y(i)+'H832"/><text x="4" y="'+(Y(i)+5)+'">'+i+'%</text><text x="'+X(i)+'" y="279" text-anchor="middle">'+i+'%</text>'
g+='<path stroke="#909aa1" stroke-dasharray="4 4" d="M52 '+Y(bar)+'H832"/><path stroke="#627379" d="M'+X(r)+' 25V250"/>'
for(let [key,c] of [['CH','#007366'],['all','#b44c24']]){
g+='<polyline stroke="'+c+'" stroke-width="3" fill="none" points="'+d.map(t=>X(t.rate)+','+Y(t[key])).join(' ')+'"/>'
for(let t of d)g+='<circle cx="'+X(t.rate)+'" cy="'+Y(t[key])+'" fill="'+c+'" r="3"><title>预算 '+t.rate+'% · '+pct(t[key])+'</title></circle>'}
el('chart').innerHTML=g+'</svg>'}
function draw(){
let k=el('goal').value,b=+el('bar').value,p=el('policy').value
el('threshold').innerHTML=tbl(['方案',...A.map(x=>x+'%')],P.map(i=>[N[i],...A.map(a=>{let t=S[i][a].find(x=>x[k]>=b);return t?t.rate+'%':'—'})]))
el('matrix').innerHTML=tbl(['替代率',...R.map(v=>v+'%')],A.map(a=>[a+'%',...R.map(r=>{let v=S[p][a].find(t=>t.rate===r)[k];return '<button style="width:100%;background:rgba(0,111,96,'+(.04+v*.0095)+');color:'+(v>55?'white':'#15333d')+'" onclick="inspect('+a+','+r+')">'+v.toFixed(1)+'</button>'})]));inspect(ai,rate)}
el('policy').onchange=el('goal').onchange=el('bar').onchange=draw;draw()</script></html>'''
Path('index.html').write_text(page)
