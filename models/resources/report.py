import os,json,math
from pathlib import Path
os.chdir(Path(__file__).parent)
d=json.loads(Path('data.json').read_text())
for z in d['rows']:
 assert all(math.isfinite(v) for r in z['y'] for v in r.values())
 assert all(0<=r['total']<=1.00001 and 0<=r['basic']<=1.00001 for r in z['y'])
 assert all(z['y'][i]['ore']<=z['y'][i-1]['ore']+1e-7 for i in range(1,100))
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>自动化百年实验｜资源与分配</title><style>
body{background:#f4f3eb;color:#19333f;font:16px/1.8 system-ui;max-width:1080px;margin:4vw auto;padding:0 4%}header{border-top:4px solid #047667;padding-top:14px}h1{font-size:clamp(27px,4vw,46px);line-height:1.27;margin:12px 0}h2{font-size:21px;line-height:1.5;margin-top:0}b,a,summary{color:#027463}strong{color:#af4d26}small{color:#526674}section{padding:3%;background:white;border-radius:14px;margin:25px 0}div{overflow:auto}table{border-collapse:collapse;white-space:nowrap;text-align:right;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:8px;border-bottom:1px solid #dce4df}td:first-child,th:first-child{text-align:left}select{font:inherit;padding:6px;background:#e7f3ee;border:0;max-width:100%}aside{background:#edf5f1;padding:12px;margin:14px 0}input{width:100%;accent-color:#007565}svg{min-width:650px;width:100%}summary{cursor:pointer}button{font:inherit;border:none;cursor:pointer;padding:8px;margin:3px;background:#ebede6;color:#173749}</style>
<header><b>100 年　/　40 个家庭群体　/　六种分配机制　/　每组 10,000 条路径</b><h1>没有货币，稀缺资源怎么分？</h1>在如实申报和预设资源条件下，按需调度与固定货币的总需求满足率相差约 0.02 个百分点。短缺由谁承担、如何表达紧急程度、是否给未来留足铜矿，才是拉开差距的地方。</header>
<section><h2>01　改变实验条件</h2><select id=sc></select><p id=desc></p><div id=matrix></div>
<small>总满足率为六类有效交付量按权重汇总后除以需求总量。基本品为食物、居住能源及设施、医疗照护。“低于八成”是基本需求满足不足 80% 的家庭组权重，按年份及路径平均。紧急度一列对急需订单给予更高权重。超领只统计超过设定需求的交付。所有百分比都是模拟结果。</small></section>
<section><h2>02　沿百年时间线比较</h2><button id=low>铜回收率降至 30%</button><button id=plan>提前限制每年采矿量</button><button id=base>固定货币与无货币</button>
<p><b>●</b> <select id=a></select>　<strong>●</strong> <select id=b></select></p>
<select id=k><option value=total>总需求满足率</option><option value=basic>基本需求满足率</option><option value=extras>其他需求满足率</option><option value=ore>地下剩余铜储量（百万吨）</option><option value=mine>当年新采铜（百万吨）</option><option value=bad>基本需求低于八成的家庭组权重</option><option value=urgency>紧急度加权满足率</option><option value=waste>超领率</option></select>
<div id=fig></div><input id=t type=range min=1 max=100 value=95 aria-label="选择年份"><aside id=point></aside><small>每个点是该年跨 10,000 条路径的均值。曲线重合时只看到上层。两条线均采用上方选择的实验条件。</small></section>
<section><h2>03　哪些资源先用完？</h2><p>各项资源在当年被分完的频率。剩余某种资源并不表示它能独立生产其他商品。多种资源可同时耗尽。</p><div id=bind></div><div id=goods></div>
<p>在低回收情景，无货币组开采完 4,700 万吨的中位时间为第 78 年。把每年开采上限改为剩余储量除以剩余年份，最后十年的总需求满足率从 15.50% 提高至 71.57%。百年末仍可能耗尽，不能据此推断永久可持续。</p></section>
<section><h2>04　为什么免费排队与按需调度不同？</h2>
<p>免费排队打乱订单到达次序，先到先得。无货币调度把基本需求放在前面，同时提高每笔申请的满足比例；某种资源用完后，停止依赖它的订单，继续处理其他品类。两者都不检查家庭支付能力。</p>
<p>在另一个对照中，先按比例保障基本申请的 80%，余量仍优先基本品，同时让申报紧急的订单排在前面。假设紧急程度可如实申报，紧急度加权满足率升到 79.46%，总满足率为 77.83%。这不代表制度可以防止虚报。</p>
<details><summary>展开机制、数据与物理上限</summary>
<p>固定货币总量为 1，初始按户均分，生产方当年收入下一年全部按户分回。两种额度均每年按户发放，支付后销毁，余额分别留存或年终清零。竞价按订单报价与资源用量排序，按报价支付；基本品出价权重提高到 1.65 倍。混合制优先免费保障基本需求，其他品竞价。直接调度没有支付、货币或可积累的消费额度。</p>
<p>以美国现有资源作为量级参考。电力取公用规模年发电 4,425 TWh 的 92%，土地以 3.77 亿英亩耕地的 90% 为上限。铜年矿产量上限 100 万吨，初始储量 4,700 万吨，报废铜按 5 至 20 年滞后回收。基准回收率设为 60%。假设有 400 万张等效 GPU，每年每卡 6,500 小时；787.4 万台机器人，每年每台 6,000 小时。每卡时额外耗电 0.91 kWh，每机时 3 kWh。上述扩容倍数、开工时长、回收率和商品投入配方均为情景设定。设备能力按净可用量给定，没有单独模拟重建设备。未纳入水、化石燃料、其他矿产和调度延迟。</p>
<p>模型从完全自动化开始，假设旧债结清。没有储蓄利息、借贷、跨境合同、企业投资竞赛或独立的知识发现过程。需求不随制度自然演化，申报偏差来自实验设置。由此只能研究最终消费品分配中的货币作用。</p></details>
<a href="https://www.eia.gov/electricity/annual/table.php?t=epa_01_02.html">EIA 电力</a> · <a href="https://www.ers.usda.gov/data-products/major-land-uses">USDA 土地</a> · <a href="https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-copper.pdf">USGS 铜</a> · <a href="https://ifr.org/downloads/press_docs/2025-09-25-IFR_press_release_Americas_in_English.pdf">IFR 机器人</a> · <a href="https://www.nvidia.com/en-us/data-center/h100/">GPU 规格</a></section>
<script>const D='''+json.dumps(d,ensure_ascii=False)+'''
const g=id=>document.getElementById(id),pct=x=>(x*100).toFixed(2)+'%',opts=a=>a.map(([v,n])=>'<option value="'+v+'">'+n+'</option>').join('')
g('sc').innerHTML=opts(D.scenarios.map((s,i)=>[i,s]))
let M
const descr=['所有组如实申报，实际需求由同一随机序列生成。','仅免费部分的申报量增加 10% 至 50%。这是人为设置的偏差。','土地和矿产上限不变。','更多铜循环使用，不扩大其他产能。','一个 10 万卡集群和 39.37 万台机器人作为压力测试，非全美总算力。','只测试两种货币机制，期初按家庭流动资金占比分配。','只测试前三种，基本品出价权重再翻倍。','可回收铜流量减少，观察后期产能。','所有机制申报量都增加 10% 至 50%。','铜回收率仍为 30%，每年优先留足未来开采份额。','只测试直接调度，优先满足 80% 基本申请，再考虑紧急度。']
function tab(label,keys){return '<table><tr><th>分配机制</th>'+label.split(' ').map(k=>'<th>'+k+'</th>').join('')+'</tr>'+M.map(o=>'<tr><td>'+D.names[o.m]+'</td>'+keys.split(' ').map(k=>'<td>'+pct(o.v[k])+'</td>').join('')+'</tr>').join('')+'</table>'}
function change(){
let s=+g('sc').value;M=D.rows.filter(x=>x.s==s);g('desc').innerText=descr[s]
g('matrix').innerHTML=tab('总满足率 基本品 其他品 低于八成 紧急度 超领','total basic extras bad urgency waste')
g('bind').innerHTML=tab('电力 土地 铜 算力 设备','bindE bindL bindM bindC bindR')
g('goods').innerHTML=tab('食物 居住 医疗 出行 数字服务 其他','food home care transport digital leisure')
g('a').innerHTML=g('b').innerHTML=opts(M.map((x,i)=>[i,D.names[x.m]]));g('a').value=0;g('b').value=M.length-1;plot()}
function plot(){let k=g('k').value,t=+g('t').value-1,ys=[g('a').value,g('b').value].map(j=>M[j].y.map(x=>x[k])),mx=k=='ore'?47:1,fmt=v=>['ore','mine'].includes(k)?v.toFixed(2):pct(v),X=i=>79+i*8,Y=x=>251-223*x/mx,z='<svg viewBox="0 0 900 295">'
for(let i=0;i<=4;i++)z+='<path d="M79 '+Y(mx*i/4)+'H872" stroke="#dce4e1"/><text x="70" y="'+(Y(mx*i/4)+5)+'" text-anchor="end">'+fmt(mx*i/4)+'</text>'
for(let i of [0,19,39,59,79,99])z+='<text x="'+X(i)+'" y="278" text-anchor="middle">'+(i+1)+' 年</text>'
z+='<path d="M'+X(t)+' 21V251" stroke="#687a84" stroke-dasharray="3 3"/>'
ys.forEach((a,i)=>{let c=i?'#af4d26':'#027463';z+='<polyline fill="none" stroke="'+c+'" stroke-width="2.5" points="'+a.map((v,j)=>X(j)+','+Y(v)).join(' ')+'"/><circle cx="'+X(t)+'" cy="'+Y(a[t])+'" r="5" fill="'+c+'"/>'})
g('fig').innerHTML=z+'</svg>';g('point').innerHTML='第 '+(t+1)+' 年　<b>'+fmt(ys[0][t])+'</b>　对比　<strong>'+fmt(ys[1][t])+'</strong>'}
for(let k of ['a','b','k','t'])g(k).oninput=plot;g('sc').onchange=change
for(let [i,s] of [['base',0],['low',7],['plan',9]])g(i).onclick=()=>{g('sc').value=s;g('k').value='total';change()}
change()</script></html>'''
Path('index.html').write_text(page)
