import json,os
from pathlib import Path
os.chdir(Path(__file__).parent)
d=json.loads(Path('data.json').read_text())
s=d['s'];t=d['y']
assert len(s)==26 and len(t)==26 and all(len(a)==110 for a in t)
for i in (1,3,5,6,8,9,11,14,16,20,22,23,24,25):
 assert abs(t[i][0]['ownership']-.19993695)<1e-6 or i in (1,16,25)
assert all(abs(t[22][i]['ownership']-.19993695)<1e-6 for i in range(10))
assert all(abs(t[3][i]['cons']-t[10][i]['cons'])<1e-6 for i in range(110))
opts=lambda k:''.join('<option value="'+str(i)+'" '+('selected' if i==k else '')+'>'+r['name']+'</option>' for i,r in enumerate(s))
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>工资归零后的 100 年</title><style>
body{max-width:1060px;margin:4vw auto;padding:0 4%;font:16px/1.8 system-ui;background:#f3f2eb;color:#172f40}header{border-top:4px solid #057667;padding-top:16px}h1{font-size:clamp(29px,4vw,47px);line-height:1.3;margin:14px 0}section{padding:3.3%;background:white;border-radius:14px;margin:24px 0}h2{font-size:21px;line-height:1.45;margin-top:0}b,a,summary{color:#007465}strong{color:#b14820}small{color:#536a78}div{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font:14px/1.75 system-ui;font-variant-numeric:tabular-nums}th,td{padding:8px;border-bottom:1px solid #dce6e5}th:first-child,td:first-child{text-align:left}select{font:inherit;border:0;max-width:97%;background:#e3f3f0;padding:5px}svg{width:100%;min-width:680px;display:block}input{width:99%;accent-color:#007465}aside{padding:12px;background:#eff5f2}summary{cursor:pointer}</style>
<header><b>40 组家庭　/　10 年过渡 + 100 年无工资　/　26 个情景各 10,000 条路径</b><h1>工资归零后，谁还有钱购买商品？</h1>模型允许收入通过股权、转移支付和其他既有收益回到家庭。初始均分 AI 份额后立即允许转让，份额很快重新集中。等额不可转让收益权能维持更高消费，但也经历旧债压力。模型没有找到百年每年都通过压力检验的路径。</header>
<section><h2>01　对比两种制度</h2>
<b>●</b> <select id=a>'''+opts(1)+'''</select>　<strong>●</strong> <select id=b>'''+opts(22)+'''</select>
<p><select id=field><option value=ownership>初始高收入 20% 持有的 AI 份额</option><option value=cons>全社会商品成交量 / 参照量</option><option value=low>初始低收入 40% 户均消费 / 全体参照</option><option value=cash>初始高收入 20% 持有的家庭现金份额</option><option value=price>商品价格指数（初始报价为 1）</option><option value=capacity>可售量 / 参照量</option><option value=hdebt>家庭积欠（十亿美元）</option><option value=gdebt>政府积欠（十亿美元）</option><option value=turnover>AI 权利年成交额（十亿美元）</option><option value=wages>工资总额（十亿美元）</option></select></p><div id=fig></div>
<input id=yr type=range min=1 max=110 value=10 aria-label="选择年份"><aside id=detail></aside><small>前 10 年为过渡期。拖动滑块查看各年跨路径均值。固定初始收入分组，持有份额不代表全部净财富。保留劳动的参照组不进入无工资状态。</small></section>
<section><h2>02　哪些情景能在末期保持消费和偿债？</h2><select id=rule><option value=pass80>总量 80% · 低收入户均 60%</option><option value=pass70>总量 70% · 低收入户均 50%</option><option value=pass90>总量 90% · 低收入户均 70%</option></select>
<p>用最后 10 年平均消费做判断，另要求终点家庭、政府各自积欠不超过 100 万美元。政府滚续组只检查欠息。下表列出最后 10 年均值与满足所选条件的路径占比。</p>
<div id=ranking></div>
<small>参照量为年成交额 22.63 万亿美元按初始报价 1 换算的数量。低收入组与全体户均参照相比。模型初期消费本身低于该参照，不能把缺口全部归因于自动化。“末期通过”不要求整个 100 年无中断。</small></section>
<section><h2>03　过渡期改变了长期持有结构</h2>
<p>立即均分并放开交易时，收入最高一组的 AI 份额从约 20% 增至过渡期末的 86.3%。若过渡期先均分却禁止出售，之后开放，初始高收入组的份额一度超过 50%，最后十年平均为 43.2%。若一直到工资归零才均分再开放，最后十年已接近 100%。</p>
<p>低现金组要先支付旧债，低于目标储备时可以出售权利。现金充裕组能够买入，接着获得更多分红。按户均分一次不能保证每期仍然均分。卖出规则、收入口径和没有新增信贷的条件都会影响结果。</p></section>
<section><h2>04　税收、分红与商品降价</h2>
<p>全部 AI 分配额由政府代收再立即按户发放，与每期不可转让等额分红产生相同现金流，数值核对通过。这里没有征管成本，也没有税收对投资的反馈。税基为模拟中的 AI 分配额，完全自动化后占商品销售收入的 60%。</p>
<p>不可转让情景下，低成本竞争提高末期消费，但家庭积欠清零的中位时间从无工资第 10 年延后到第 40 年。名义旧债不随报价下降，不能用最后一年的结果替代对过渡成本的评估。</p>
<p>若 AI 企业留存每期分配额的 15% 且永久不支出，模型中的商品成交最终近乎停止。把同样一笔钱用于采购则仍有交易。该对照只检验封闭系统持续抽离资金的后果，留存在账上的资金始终计入现金总量。</p></section>
<section><h2>05　账本、假设与局限</h2>美国 2025 年家庭财务调查决定初始分布，2026 年收入与消费数据决定规模。每期检查现金及股权守恒，禁止新货币和新增净政府债务。既有家庭债务 18.58 万亿美元、政府部分旧债 26.22 万亿美元，分别按假设的十年和四十年等额还本，滚续组除外。家庭和企业不能新增借款，旧欠不核销。<p>本次重建了长期资金循环，使用相同的家庭分组和买卖撮合方法，但没有把上轮两年交易规则机械复制到一百年。没有人口结构更替、资源耗竭、增长趋势或政策反应。供需及报价规则均为假设。频率是同一模型中的结果，不能当作社会制度的现实成功率。</p>
<a href="https://www.federalreserve.gov/econres/scfindex.htm">美联储家庭财务调查</a> · <a href="https://fred.stlouisfed.org/series/PCE">美国个人消费</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F3_2_s.htm">国债持仓</a></section>
<script>const d='''+json.dumps(d,ensure_ascii=False)+'''
const g=id=>document.getElementById(id),pct=x=>(x*100).toFixed(1)+'%',tab=(h,a)=>'<table><tr>'+h.split(' ').map(k=>'<th>'+k+'</th>').join('')+'</tr>'+a.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</table>'
function draw(){
let k=g('field').value,t=g('yr').value-1,idx=[+g('a').value,+g('b').value],S=idx.map(i=>d.y[i].map(r=>r[k])),mx=Math.max(1,...S.flat()),X=i=>72+7.4*i,Y=v=>260-227*v/mx,fmt=v=>['price','hdebt','gdebt','wages','turnover'].includes(k)?v.toLocaleString('zh-CN',{maximumFractionDigits:3}):pct(v)
let svg='<svg viewBox="0 0 910 307"><rect x="72" y="25" width="71" height="235" fill="#eae9e2"/>'
for(let i=0;i<=4;i++)svg+='<path d="M72 '+Y(mx*i/4)+'H880" stroke="#dfe3e4"/><text x="65" y="'+(Y(mx*i/4)+5)+'" text-anchor="end" font-size="12">'+fmt(mx*i/4)+'</text>'
for(let j of [0,9,29,49,69,89,109])svg+='<text x="'+X(j)+'" y="285" text-anchor="middle" font-size="13">'+(j==0?'过渡开始':j==9?'过渡结束':(j-9)+'年')+'</text>'
svg+='<path d="M'+X(t)+' 25V260" stroke="#577084" stroke-dasharray="4 4"/>'
S.forEach((a,i)=>{let c=i?'#b14820':'#007467';svg+='<polyline fill="none" stroke-width="2.7" stroke="'+c+'" points="'+a.map((v,j)=>X(j)+','+Y(v)).join(' ')+'"/><circle cx="'+X(t)+'" cy="'+Y(a[t])+'" r="5" fill="'+c+'"/>'})
g('fig').innerHTML=svg+'</svg>';g('detail').innerHTML=(t<10?'过渡第 '+(t+1)+' 年':'过渡结束后第 '+(t-9)+' 年')+'　<b>'+fmt(S[0][t])+'</b>　对比　<strong>'+fmt(S[1][t])+'</strong>'
}
function show(){g('ranking').innerHTML=tab('情景 总消费 低收入户均 AI份额归前20% 末期通过',[0,1,3,21,22,16,15,12,2,17,18,19,10,4,5,6,7,9,20,8,14,11,23,24,25,13].map(i=>{let x=d.s[i];return [x.name,...[x.cons,x.low,x.ownership,x[g('rule').value]].map(pct)]}))}
for(let k of ['a','b','field','yr'])g(k).oninput=draw;g('rule').onchange=show;draw();show()</script></html>'''
Path('index.html').write_text(page)
