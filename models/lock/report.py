from pathlib import Path
import os,csv,json
os.chdir(Path(__file__).parent)
def rows(k):
 with open(k+'.csv') as f:return list(csv.DictReader(f))
def table(h,a):
 return '<div><table><tr>'+''.join('<th>'+x+'</th>' for x in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>' for r in a)+'</table></div>'
names=['基准 · 窗口外还本','一年期 · 100% 追加额度','一年期 · 90% 追加额度','仅私人融资一年期','三个月期 · 100% 追加额度']
timing=[[int(x[k]) for k in ['first','system','fin']] for x in rows('timing')]
locks=[x for x in rows('locked') if x['kind']=='2']
assert len(locks)==63
ids=['569','341','5016','5035','1','0']
examples={i:[] for i in ids}
for x in rows('examples'):
 if x['id'] in examples and int(x['serial']):examples[x['id']].append([int(x[k]) for k in ['t','serial','edge']]+[round(float(x[k]),7) for k in ['bn']+[z+h for z in 'pqab' for h in ['1','3','12','24']]])
start=next(x for x in examples['569'] if x[:2]==[5,13])
print(start)
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>美国七部门｜哪笔交易用尽了履约余量？</title><style>
body{background:#f5f4ee;color:#172f3c;font:16px/1.8 system-ui;max-width:1020px;margin:4vw auto;padding:0 4%}section{background:white;padding:3.4%;border-radius:14px;margin:24px 0}header{border-top:4px solid #047469;padding-top:14px}h1{font-size:clamp(26px,4vw,44px);line-height:1.3;margin:12px 0}h2{font-size:21px;line-height:1.55;margin-top:0}b,a,summary{color:#007568}small{color:#4a6270}strong{color:#ac4326}summary{cursor:pointer}div{overflow:auto}table{border-collapse:collapse;white-space:nowrap;text-align:right;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #dee5e2}td:first-child,th:first-child{text-align:left}figure{display:flex;align-items:end;margin:0;min-width:740px;height:192px;font-size:12px;text-align:center}span{width:4.166%}i{display:block;margin:auto;width:78%;background:#057967}span:nth-child(n+13) i{background:#305c79}select{background:#edf5f2;font:inherit;border:none;padding:5px}input{width:100%;accent-color:#027366}aside{padding:12px;background:#f4f7f6}</style>
<header><b>美国　/　2026 年 12 月 30 日　/　10,000 条配对路径</b>
<h1>哪笔交易用尽了履约余量？</h1>固定未来订单回看，63 条路径在一笔融资成交时失去全体履约可能，4,288 条在未用融资额度失效时越界。成交当时的条件预测没有准确识别那 63 笔交易。模型无法据此确定美国的危机日期。</header>
<section><h2>01　逐笔查看　<select id=path>'''+''.join('<option>'+i+'</option>' for i in ids)+'''</select>　<select id=view><option value=4>当时可用信息</option><option value=12>事后完整路径</option></select></h2>
<aside id=desc></aside><input type=range id=ix min=0 value=0><div id=grid></div>
<small>单位为十亿美元。拖动滑块切换融资成交。正数为单次付款落到最脆弱部门时还能承受的金额，负数为最低资金缺口。上限按当前及未来可用授信、同月净额结算求得；实际自主撮合可能更早失败。</small>
<p>569 号路径，2027 年 5 月第 13 笔融资为普通企业认购国债，金额 31.12 亿美元。固定到 2028 年底并用后来实现的订单复盘，余量从 +17.70 亿美元降到 −13.43 亿美元。首次逾期在 2028 年 4 月，持续欠付在 12 月。上表采用滚动期限，与固定终点有区别。0 号为无扰动参照。</p></section>
<section><h2>02　什么使原有计划第一次无解？</h2>'''
page+=table('固定到2028年12月 路径数 其中持续欠付',[
['从起点就无解',533,260],['融资成交锁定',63,12],['未使用的当月额度到期',4288,721],['始终可行',5116,0]])
page+='''<p>当月额度失效既可能是未借到足够资金，也可能是没有提前储备资金。并非每笔过期额度都是当事人能够拿到的报价。最有利安排允许市场自由协调，交易者无法看到这种全局计算。</p>
<p>在 63 次成交越界中，62 次是普通企业认购美债，一次是普通企业为科技企业融资。62 次的集中性受七组账户划分与额度设定影响，不能推出真实企业正在引发危机。最早越界至首次逾期的中位间隔为 11 个月，这段时间来自回看。</p></section>
<section><h2>03　四个滚动期限</h2>每条基准路径的每个月都检查 18 笔经营及财政账单和当月每次融资成交。后者合计 4,794,465 笔。下表只列融资，统计值是交易笔数，同一条路径可出现多次。'''
eff=rows('effect_summary')
page+=table('期限 当时预计余量下降 当时预计转负 事后按实际订单转负',[[label,eff[2*i]['lower'],eff[2*i]['cross'],eff[8+2*i]['cross']] for i,label in enumerate(['30 天','90 天','一年','两年'])])
page+='''<p>两年滚动窗口的 42 次预测越界，与事后 139 次越界没有一笔相同。短期限可能无变化，是因为另一组账户仍是最紧的约束。签约之前融资是可用选项，签约以后不得撤销，因此在相同订单上，全局最优余量只能维持或下降。经营账单逐笔移除再放回，可以产生正负两种变化。</p>
<p>月初放入已知订单，28 日结算。30 天、90 天、一年和两年对应 1、3、12 和 24 次月末结算。2028 年末发起的两年检查用到 2030 年的延伸假设。季节性财政收支重复，未发行国债的未来到期明细未知。</p></section>
<section><h2>04　当时能否预警？</h2>后 5,000 条路径中有 2,468 条首次逾期、507 条达到持续欠付标准。只在尚无逾期时报警，首次预警后 1 至 3 个月内发生才算命中。'''
page+=table('预警规则 报警 首次逾期命中 持续欠付命中',[[n,x['alarms'],x['hit'],y['hit']] for n,j in [('90天 · 融资前无解',0),('90天 · 融资后无解',2),('两年 · 仅成交转负',16)] for x,y in [rows('alerts')[j:j+2]]])
page+='''<p>90 天余量指标在首次逾期上命中 1,710 次，平均提前 1.59 个月。融资前后的命中次数相同。对跨部门持续欠付仅命中 31 次。条件预测不等于实际仍会按该方向交易，统计为模型内部测试。</p></section>
<section><h2>05　改变新增融资的还本约定</h2>
<select id=sc>'''+''.join('<option value="'+str(i)+'">'+n+'</option>' for i,n in enumerate(names))+'''</select>　<select id=ev><option value=1>跨部门持续欠付</option><option value=2>金融部门也持续欠付</option><option value=0>首次逾期</option></select><div><figure id=bars></figure></div><aside id=result></aside><small>各月首次触发路径数，绿为 2027 年，蓝为 2028 年。纵轴随情景改变。</small>'''
page+=table('新增融资情景 两年首次逾期 两年持续欠付 金融部门参与',[[names[i]]+['%.2f%%'%(int(x[k])/100) for k in ('first24','sys24','fin24')] for i,x in enumerate(rows('scenarios'))])
page+='''<p>跨部门持续欠付指连续两个月至少两组均有未付款且各月合计至少 1,000 亿美元。金融参与口径还要求两个月各有银行或非银组未付。对照组按实际放款、4.22% 年化单利和设定期限登记未来本息；追加额度按到期本金计算，仍需自主报价才能成交。借款人、成交时点和实际续作比例都可能变化。</p>
<p>基准在 2028 年第四季度集中出现 700 次持续欠付，但没有一次达到金融参与标准。不同期限下风险差异很大，不能把集中月份当作真实金融危机预测。</p></section>
<section><h2>06　数据和复核</h2>交易双方依自身余额、应收应付、历史及可见报价作决定。全局求解器不参与撮合。预测把当前订单相对基准的偏差按月保留 82%，回看才允许读取未来模拟订单。基础余额、到期表来自公开资料，逐笔成交、政府授信和账期是假设。跨部门聚合掩盖单体风险，不含政策救助、日内错配与抵押物价格传染。<p>
<a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">美国财政部到期表</a> · <a href="https://home.treasury.gov/news/press-releases/sb0675">净借款计划</a> · <a href="https://fred.stlouisfed.org/series/WDTGAL">财政账户</a> · <a href="https://www.federalreserve.gov/releases/z1/20261210/html/F3_2_s.htm">持仓</a> · <a href="https://fred.stlouisfed.org/series/SOFR">隔夜融资利率</a></p></section>
<script>const e='''+json.dumps(examples)+',M='+json.dumps(timing)+'''
const g=id=>document.getElementById(id),names=['政府','科技企业','其他企业','居民','银行','非银','海外'],pair=['20','30','40','50','60','41','51','61','21','42','52','62','43','53','54','45','64','65','35','34','24','56','46']
function draw(reset){const a=e[g('path').value],i=g('ix');i.max=a.length-1;if(reset)i.value=g('path').value==569?a.findIndex(x=>x[0]==5&&x[1]==13):0;const x=a[i.value],q=pair[x[2]],j=+g('view').value;g('desc').textContent=(2027+Math.floor((x[0]-1)/12))+'年'+((x[0]-1)%12+1)+'月 · 第'+x[1]+'笔　'+names[q[0]]+' → '+names[q[1]]+'　'+(x[3]*10).toFixed(2)+' 亿美元';g('grid').innerHTML='<table><tr><th>期限</th><th>成交前</th><th>成交后</th><th>变化</th></tr>'+['30天','90天','一年','两年'].map((k,l)=>'<tr><td>'+k+'</td><td>'+x[j+l].toFixed(3)+'</td><td>'+x[j+4+l].toFixed(3)+'</td><td>'+(x[j+4+l]-x[j+l]).toFixed(3)+'</td></tr>').join('')+'</table>'}
function chart(){let t=24*g('sc').value,a=M.slice(t,t+24).map(x=>x[g('ev').value]);g('bars').innerHTML=a.map((v,i)=>'<span>'+v+'<i style="height:'+140*v/Math.max(...a,1)+'px"></i>'+(i%12+1)+'月</span>').join('');g('result').textContent='一年内 '+a.slice(0,12).reduce((x,y)=>x+y)+' 条　/　两年内 '+a.reduce((x,y)=>x+y)+' 条'}
g('path').onchange=()=>draw(true);g('view').onchange=g('ix').oninput=()=>draw(false);g('sc').onchange=g('ev').onchange=chart;draw(true);chart()</script></html>'''
Path('index.html').write_text(page)
