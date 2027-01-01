from pathlib import Path
import csv,json,os
os.chdir(Path(__file__).parent)
def read(k):
 with open(k+'.csv') as f:
  return [{j:round(float(v),6) if j!='axis' else v for j,v in x.items()} for x in csv.DictReader(f)]
a=read('results');b=read('breakdown')
assert len(a)==150 and len(b)==1650
names=['主情景','AI 单位成本 10%','AI 单位成本 50%','续贷不随收入缩减','一半节省额按户返还','优先消费降至 45%','用工不随销售额缩减','企业劳动买价降低 5%','不能变现股票基金']
s=[{k:x[k] for k in ['share','mode','real','nominal','unpaidShare','wagePrice','goodsPrice','equityPrice','idle','first','soft','hard','turnover','labor','endLate','ever','wageBill']} for x in a]
data=[[x for x in s if x['mode']==i or i==0 and x['mode']==9 and x['share']!=0] for i in range(9)]
for r in data:r.sort(key=lambda v:v['share'])
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>AI 替代、消费与家庭偿债｜美国</title>
<style>body{background:#f5f3ed;color:#172f3c;font:16px/1.8 system-ui;max-width:1060px;margin:4vw auto;padding:0 4%}header{border-top:4px solid #007665;padding-top:15px}h1{font-size:clamp(27px,4vw,44px);line-height:1.25;margin:16px 0}h2{font-size:21px;line-height:1.55;margin-top:0}b,a{color:#006f62}small{color:#506472}strong{color:#b4441b}section{background:white;padding:3.5%;border-radius:15px;margin:25px 0}div{overflow:auto}table{width:100%;font-size:14px;white-space:nowrap;text-align:right;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #e0e6e3}td:first-child,th:first-child{text-align:left}select{font:inherit;padding:6px;max-width:100%;background:#e7f5f0;border:none}svg{width:100%;min-width:655px;display:block}aside{padding:13px;background:#eff5f2}summary{cursor:pointer}</style>
<header><b>美国　/　2027—2028　/　40 组家庭 × 10,000 条配对路径</b><h1>家庭还款先吃紧，总消费随后才下降</h1>主情景中，AI 替代 50% 的计划劳动量时，第二年消费量仍比零替代组高 1.76%，但期末到期债务的未付比例达到 15.15%。模拟中没有一个适用于所有分配和报价规则的临界点。</header>
<section><h2>01　替代率与联合压力</h2><select id=mode>'''+''.join('<option value="'+str(i)+'">'+x+'</option>' for i,x in enumerate(names))+'''</select>　<select id=level><option value=first>消费少 10% · 未付 5%</option><option value=soft>消费少 5% · 未付 2%</option><option value=hard>消费少 15% · 未付 10%</option></select>
<p><b>● 触发联合压力的路径占比</b>　<strong>● 期末到期债务未付比例均值</strong></p><div id=graph></div><aside id=note></aside>
<p>每月比较同一路径的零替代组。消费量降幅与债务未付比例连续三个月同时达到所选标准，即计一次。横轴为目标替代率，纵轴为百分比。绿色线过半只是便于比较的情景分界，橙色线为另一个指标，包含积欠款。各情景分别与自己的零替代组比较。</p>
<div id=grid></div><small>消费量、消费支付、工资单价及价格为第二年相对对照组的变化。股票基金无成交时沿用最近价格，不能变现情景没有可用价格。工资单价按成交报价，工资到账受实际清偿影响。</small></section>
<section><h2>02　不同家庭的体验　<select id=share>'''+''.join('<option '+('selected' if i==50 else '')+'>'+str(i)+'</option>' for i in [0,10,30,50,70,90])+'''</select>% 替代</h2>
<p>跟随上方的成本、信贷或分配设置。各分类内部按调查权重汇总。每一行是单独的切分角度，不可相加。</p><div id=house></div>
<small>“曾欠付”是两年内所在模拟组至少一次未足额偿债的加权比例，不能当作真实家庭违约率。单个家庭的就业和债务差异仍会被组内平均。少于三个月流动资金指 LIQ 不足三个月非住房开支、房租和月供总额。</small></section>
<section><h2>03　临界点为什么会移动？</h2><div id=sens></div>
<p>各列给出第一次有至少一半路径触发相应压力的受测档位。主情景在部分区域加测到 1 个百分点间隔，其他组以较粗档位比较。价格和行为参数未经历史 AI 冲击校准，50% 以上的大幅替代是极端压力测试。</p>
<p>主情景没有额外再分配，工资以外的基础收入按初始结构分配，AI 收入不自动回流家庭。返还实验将企业节省工资并扣掉 AI 费用后的正余额的一半，按家庭权重返还。零替代本身存在供需错配。降低企业劳动买价会压低该情景的对照消费，因此相对下降不显著也可能对应非常严重的债务压力。</p></section>
<section><h2>04　三类市场与数据边界</h2>
<p>企业按订单购买标准化劳动，家庭按储蓄缓冲和历史行情卖出。商品卖价随工资、AI 费用和上期成交价调整，家庭按预算竞价。股票基金由有余钱的组向现金紧张组购买。三类市场均按价格优先，买卖限价交叉时取中价，按成交量加权。没有预先写死成交价。住房和退休资产不用于即期交易。</p>
<p>2025 年美联储 SCF 公开样本 4,360 户，五次插补共 21,800 行，使用已调整权重。按收入五等分、流动资金、偿债率和可交易股权分为 40 个独立账户。每年工资、消费和偿债按 2026 年美国总量分配。模拟保留七部门账本，资产交易先交割，其他付款月末结算。家庭先缴税，再支付已成交商品，最后偿债。主情景中收入损失会降低新信贷额度。</p>
<p>一个商品篮子和一类股权不能覆盖实际消费结构。模拟未单独建模新增产业、技能再培训、住房交易、个人破产或自动政策响应。股权价格与消费量均是模型指数。压力档位不是美国经济的实证预测。</p>
<a href="https://www.federalreserve.gov/econres/scfindex.htm">美联储家庭财务调查</a> · <a href="https://www.bea.gov/news/2026/personal-income-and-outlays-november-2026">BEA 收入支出</a> · <a href="https://fred.stlouisfed.org/series/A576RC1">工资</a> · <a href="https://fred.stlouisfed.org/series/TDSP">偿债率</a></section>
<script>const D='''+json.dumps(data)+',N='+json.dumps(names,ensure_ascii=False)+',B='+json.dumps([x for x in b if x['mode']<9 and x['share'] in [0,10,30,50,70,90]])+'''
const el=x=>document.getElementById(x),pct=x=>(Math.abs(x)<.005?0:x).toFixed(2)+'%',tbl=(cols,rows)=>'<table><tr><th>'+cols.split(' ').join('</th><th>')+'</th></tr>'+rows.map(r=>'<tr><td>'+r.join('</td><td>')+'</td></tr>').join('')+'</table>'
function draw(){
let m=+el('mode').value,d=D[m],k=el('level').value,x=v=>55+8.8*v,y=v=>269-2.4*v,g='<svg viewBox="0 0 880 318">'
for(let i=0;i<=100;i+=25)g+='<path stroke="'+(i==50?'#7d9095':'#d6dedd')+'" d="M55 '+y(i)+'H850"/><text x="5" y="'+(y(i)+5)+'">'+i+'%</text>'
for(let i=0;i<=90;i+=10)g+='<text text-anchor="middle" x="'+x(i)+'" y="300">'+i+'%</text>'
for(let [key,color] of [[k,'#007463'],['unpaidShare','#bc4d23']]){
g+='<polyline fill="none" stroke="'+color+'" stroke-width="3" points="'+d.map(v=>x(v.share)+','+y(v[key])).join(' ')+'"/>'
for(let a of d)g+='<circle fill="'+color+'" cx="'+x(a.share)+'" cy="'+y(a[key])+'" r="3.2"><title>替代 '+a.share+'% · '+pct(a[key])+'</title></circle>'
}el('graph').innerHTML=g+'</svg>'
let z=d.findIndex(a=>a[k]>=50);el('note').textContent=z<0?'测试到 90% 仍未有半数路径达到这一标准。':'从替代 '+d[z-1].share+'% 到 '+d[z].share+'%，触发比例从 '+pct(d[z-1][k])+' 上升到 '+pct(d[z][k])+'。'
el('grid').innerHTML=tbl('替代 消费量 消费支付 工资单价 商品价格 股权价格 未付比 联合压力',d.filter(a=>[0,10,30,50,70,90].includes(a.share)).map(a=>[a.share+'%',pct(a.real),pct(a.nominal),pct(a.wagePrice),pct(a.goodsPrice),m==8?'—':pct(a.equityPrice),pct(a.unpaidShare),pct(a[k])]))
el('house').innerHTML=tbl('分组 家庭权重 消费量变化 工资到账变化 两年曾欠付',B.filter(a=>a.mode==m&&a.share==el('share').value).map(a=>[a.axis=='quintile'?'收入第 '+a.level+' 组（从低到高）':({thin:['流动资金 ≥3 个月','流动资金 <3 个月'],highDSR:['偿债率 <20%','偿债率 ≥20%'],stocks:['未持有股票基金','持有股票基金']})[a.axis][a.level],pct(100*a.weight),pct(a.units),pct(a.payroll),pct(a.ever)]))
el('sens').innerHTML=tbl('条件 5%及2% 10%及5% 15%及10%',D.map((d,i)=>[N[i],...['soft','first','hard'].map(k=>{let a=d.find(r=>r[k]>=50);return a?a.share+'%':'未达到'})]))
}
el('mode').onchange=el('level').onchange=el('share').onchange=draw;draw()</script></html>'''
Path('index.html').write_text(page)
