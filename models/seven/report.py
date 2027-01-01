from pathlib import Path
import csv,os,json
os.chdir(Path(__file__).parent)
def read(k):
 with open(k+'.csv') as f:return list(csv.DictReader(f))
a=read('paths');b=a[:10000];s=read('summary')[:-1]+read('sensitivity')
d=[r['month'] for r in read('monthly')]
def date(v):return d[int(v)-1] if int(v) else '—'
def table(h,r):
 return '<div class="scroll"><table><tr>'+''.join('<th>'+k+'</th>' for k in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(k)+'</td>' for k in row)+'</tr>' for row in r)+'</table></div>'
scen=['基准','行为扰动翻倍','海外认购额度减少25%','科技资本开支增加30%','私人融资额度翻倍','财政收支均摊','三成到期债按季续作','净发行计划均摊','认购基准从106%降至100%']
dist={k:[sum(int(x[k])==t for x in b) for t in range(1,25)] for k in ['first','multi','large2']}
dist['smooth']=list(map(int,Path('timing.csv').read_text().splitlines()[0].split(',')[1:]))
with open('distribution.csv','w') as f:
 w=csv.writer(f);w.writerow(['month',*dist]);w.writerows([[v,*[r[i] for r in dist.values()]] for i,v in enumerate(d)])
page='''<!DOCTYPE html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>七部门履约实验｜美国</title><style>
body{background:#f3f2ed;color:#1b3543;font:16px/1.8 system-ui;margin:4vw auto;padding:0 4%;max-width:1000px}section{padding:3.4%;background:white;margin:2em 0;border-radius:12px}h1{font-size:clamp(28px,4vw,46px);line-height:1.3;margin:14px 0}h2{font-size:21px;margin-top:0}a,b,summary{color:#007565}summary{cursor:pointer}small{color:#50626c}strong{color:#ad4c30}table{border-collapse:collapse;width:100%;text-align:right;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}td,th{padding:7px;border-bottom:1px solid #ddd}td:first-child,th:first-child{text-align:left}.scroll{overflow:auto}select{background:#ebf5f0;border:none;font:inherit;padding:6px}figure{margin:12px 0;display:flex;align-items:end;min-width:700px;height:210px;text-align:center;font-size:12px}figure span{width:4.16%}i{display:block;width:80%;margin:auto;background:#068777}span:nth-child(n+13) i{background:#326184}header{border-top:4px solid #007565;padding-top:16px}</style>
<header><b>美国　/　2026.12.30　/　七部门月度结算</b><h1>哪些月份，所有账单无法同时付清？</h1>10,000 条基准路径中，533 条出现履约缺口，15 条进一步达到跨部门压力标准。公开数据不足以锁定美国下一场危机的时间。</header>
<section><h2>01　首次触发月份　<select onchange="draw(this.value)"><option value="first">任一部门出现缺口</option><option value="multi">跨部门严重压力</option><option value="large2">连续两月新增大额缺口</option><option value="smooth">财政均摊后的任一缺口</option></select></h2><div class=scroll><figure id=plot></figure></div><div id=msg></div><small>每根柱为当月首次触发的路径数，绿色 2027 年，蓝色 2028 年。切换后纵轴缩放。</small>
<p>两年里各有 76 条路径在 10 月首次缺钱。均摊财政收入和支出后分别降至 37 和 41 条。财政月度分布只重复了一年的样本，含节假日错位等影响，不能由此推断危机月份。</p>
<script>const dist='''+json.dumps(dist)+'''
function draw(k){let a=dist[k],n=a.reduce((x,y)=>x+y);document.getElementById('plot').innerHTML=a.map((v,i)=>'<span>'+v+'<i style="height:'+v*163/Math.max(...a)+'px"></i>'+(i%12+1)+'月</span>').join('');document.getElementById('msg').innerText='两年内触发 '+n+' 条，未触发 '+(10000-n)+' 条。'}draw('first')</script></section>
<section><h2>02　临界点有三个层次</h2>
<p><b>计划无解</b>　即使提前知道该路径上的买卖计划，允许重排此前所有可选融资，也无法在每个月末让七个账户余额同时非负。只在给定订单、额度与期限内成立。每月净额结算掩盖月内错配；已下单的消费与投资视为不可撤销。</p>
<p><b>连续大额缺口</b>　补足所有付款所需的最低累计外援，连续两个月各增加至少 500 亿美元。</p>
<p><b>跨部门严重压力</b>　最低累计外援超过或等于 1,000 亿美元，即使从起点向任意一个部门无限补充现金，其他交易额度保持不变，仍无解。这是人为设定的压力测试，不能等同于银行冻结或现实金融危机。</p>'''
page+=table('情景 3个月缺口 一年缺口 两年缺口 两年连续大额 两年跨部门',[[n]+['%.2f%%'%(int(r[k])/100) for k in ['m3','m12','m24','large24','multi24']] for n,r in zip(scen,s)])
page+='''<p>各行 10,000 次，使用相同随机种子，不对情景赋予现实概率。无扰动路径 24 个月可行。基准两年首个缺口的当月最小割涉及政府 324 次、科技企业 129 次、普通企业 79 次、政府与普通企业共同 1 次。最小割可能不唯一。</p></section>
<section><h2>03　能提前多久看见？</h2>
每月底只将当时的行为偏差按月保留 82%，向前推三个月，不读后续随机数。此前融资允许重排，得到乐观的可行性界限。只统计首次报警，保留完整三个月验证期。'''
page+=table('首次报警 1个月后 2个月后 3个月后 超过3个月才发生 两年内未发生',[[567,90,167,165,63,82]])
page+='''<p>422 / 567 条预警在三个月内出现首次缺口。533 条出现缺口的路径中有 48 条没有提前报警。以上为同一模型内部验证，未在现实危机上校准。</p><details><summary>查看全部 15 条跨部门压力路径</summary>'''
page+=table('路径编号 首次报警 首次无解 跨部门压力 首个受限方',[[r['id'],date(r['warning']),date(r['first']),date(r['multi']),r['cut']] for r in b if int(r['multi'])])
page+='''</details><small>G 为联邦政府，A 为四家科技公司代理组。跨部门压力可能比首次缺口晚数月，缺口出现后只是计算维持原计划所需的外援，不模拟违约后的真实行为。</small></section>
<section><h2>04　从谁的账户付给谁</h2>'''
page+=table('部门 起点（十亿美元） 主要付款',[[n,round(v,2),k] for n,v,k in zip(['联邦政府 G','科技企业 A','其他企业 E','居民 H','银行 B','非银 N','海外 F'],json.load(open('cases.json'))['initial'],['转移、采购、利息、本金','设备与建设','工资、其他收入、进口、科技服务、税','消费、税、还贷','放款、购债','放款、购债','购债、跨境融资'])])
page+='''<p>科技组为微软、Alphabet、亚马逊、Meta 的合并业务代理，含海外业务。其现金从美国非金融企业汇总中扣除是近似处理。居民与企业用支票存款及现金，银行使用准备金和库存现金，非银用国内金融部门扣除央行硬币和银行库存现金，海外使用境外部门美元活期资金代理。不同统计层次不能相加作为美国可支配财富。</p>
<p>国债按 2026 年 11 月未偿额汇总，2027 年约 8.30 万亿美元，2028 年约 3.95 万亿美元。按三季度持仓比例分摊，剔除美联储及州和地方政府部分，分母使用持有端总额。未含之后新增发行。2027 年第一季度净借款参考财政部 8,000 亿美元估计，往后发行和续作仅为假设。</p>
<p><a href="https://fiscaldata.treasury.gov/datasets/monthly-statement-public-debt/mspd-table-3-marketable">美国财政部到期表</a>　<a href="https://home.treasury.gov/news/press-releases/sb0675/">借款估计</a>　<a href="https://www.federalreserve.gov/releases/z1/current/html/F2_2_s.htm">美联储现金</a>　<a href="https://www.federalreserve.gov/releases/z1/current/html/F3_2_s.htm">美联储持仓</a>　<a href="https://bea.gov/news/2026/personal-income-and-outlays-november-2026">个人收入与支出</a></p></section></html>'''
Path('index.html').write_text(page)
