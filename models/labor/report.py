import os,csv,statistics as st,collections,json
from pathlib import Path
os.chdir(Path(__file__).parent)
def read(k):
 with open(k+'.csv') as f:yield from csv.DictReader(f)
def save(k,rows):
 with open(k+'.csv','w') as f:csv.writer(f).writerows(rows)
ctrl=list(read('control'))
stats=collections.defaultdict(lambda:collections.defaultdict(float))
shocks=collections.defaultdict(list)
events=['first','system','fin','hh','g','firm']
nums=['Hcash','Ecash','Acash','Gcash','paid1','paid2','orders2','loss2','fee2','tax2','margin2']
for x in read('paths'):
 i,mode,share=[int(x[k]) for k in ['id','mode','share']]
 if share==0:
  assert all(x[k]==ctrl[i-1][k] for k in ['id','first','system','fin'])
  base=x
 assert i==int(base['id'])
 z=stats[mode,share];z['n']+=1
 for k in events:z[k]+=int(x[k])>0
 for k in nums:z[k]+=float(x[k])/10000
 for k in ['g','system','firm']:
  z[k+'New']+=int(x[k])>0 and int(base[k])==0
  z[k+'Avoided']+=int(x[k])==0 and int(base[k])>0
 shocks[mode,share].append(100*(float(x['paid2'])/float(base['paid2'])-1))
assert len(stats)==34
for key,z in stats.items():
 assert z['n']==10000
 for h in [1,2]:z['change'+str(h)]=100*(z['paid'+str(h)]/stats[0,0]['paid'+str(h)]-1)
 z['p10'],z['p90']=[sorted(shocks[key])[j] for j in [999,8999]]
 for k in ['g','system','firm']:assert z[k]-stats[0,0][k]==z[k+'New']-z[k+'Avoided']
header=list(stats[0,0])
save('summary',[['mode','share']+header]+[[*k,*[round(v[x],6) for x in header]] for k,v in stats.items()])
for k,z in stats.items():
 if k[0]==0 or k[1]==50:print(k,[round(z[x],3) for x in ['change1','change2','p10','p90','Hcash','loss2','fee2','tax2','margin2','first','system','g','firm','hh','fin']])
names=['主情景','半年后恢复一半工资','AI 成本 10%','AI 成本 50%','少消费税后损失的 50%','少消费税后损失的 100%','个人税单固定','一半净节省返还居民','两年逐步替代','净节省的 15% 缴税','消费缩减带来第二轮工资削减']
M=list(read('monthly_mean'));assert len(M)==34*24
def table(h,a):
 return '<div><table><tr>'+''.join('<th>'+i+'</th>' for i in h.split())+'</tr>'+''.join('<tr>'+''.join('<td>'+str(i)+'</td>' for i in row)+'</tr>' for row in a)+'</table></div>'
page='''<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>美国七部门实验｜AI 与劳动订单</title>
<style>body{background:#f5f4ee;color:#162f3d;font:16px/1.8 system-ui;max-width:1000px;padding:0 4%;margin:4vw auto}h1{font-size:clamp(28px,4vw,46px);line-height:1.3}h2{font-size:21px;margin-top:0}section{padding:3.5%;background:white;border-radius:14px;margin:24px 0}header{border-top:4px solid #007368;padding-top:14px}b,a{color:#007368}strong{color:#b04b24}div{overflow:auto}table{font-size:14px;width:100%;text-align:right;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #dde4e2;padding:8px}th:first-child,td:first-child{text-align:left}select{font:inherit;background:#e9f4ef;border:none;padding:6px;max-width:100%}svg{width:100%;min-width:600px}small{color:#536570}aside{background:#edf4f1;padding:12px}</style>
<header><b>美国 · 2027—2028　/　每组 10,000 条配对路径</b><h1>工资订单减少，消费回款能否跟上？</h1>替代比例按工资金额计算。主情景下，第二年名义消费支付比同路径对照分别少 4.13%、12.40%、20.67%。三个降幅主要由收入与消费假设决定，不能直接推断失业人数、GDP 或福利变化。</header>
<section><h2>01　切换假设，查看两年消费变化</h2><select id=choice>'''+''.join('<option value="'+str(k)+'">'+n+'</option>' for k,n in enumerate(names))+'''</select><div id=chart></div><aside id=note></aside>
<small>曲线为各月新消费账单当月实付额与无替代组之比的变化，纵轴固定。表格使用第二年全年金额。除所选条件外保持主情景假设。</small><div id=grid></div></section>
<section><h2>02　第二年的资金流向</h2>以下为主情景的年度合同金额与无替代组之差，单位万亿美元，正值的“减少”表示流量变小。'''
page+=table('替代 工资减少 AI服务新增 消费减少 个人税减少 普通企业净流量增加',[[str(s)+'%']+[f'{n/1000:.3f}' for n in [z['loss2'],z['fee2'],stats[0,0]['paid2']-z['paid2'],z['tax2'],z['margin2']]] for s in [10,30,50] for z in [stats[0,s]]])
page+='''<p>50% 替代时，普通企业少付工资约 6.85 万亿，新增 AI 支付约 1.71 万亿，消费回款减少约 4.68 万亿，直接净额仍增加约 0.46 万亿。平衡点在原工资成本的约 31.7%。这只是上述几项交易的净流量，未扣其他成本，不能当作利润。</p></section>
<section><h2>03　付款压力转移到哪里？</h2>表格为两年内至少一次触发的模拟路径比例，每列可重叠。'''
page+=table('替代 政府欠付 普通企业欠付 任一组欠付 持续跨部门欠付 金融组也参与',[[str(s)+'%']+[f'{stats[0,s][k]/100:.2f}%' for k in ['g','firm','first','system','fin']] for s in [0,10,30,50]])
page+='''<p>政府的收入下降，支出计划未变。普通企业降低工资支出后更少欠付，两者同时出问题的路径也可能减少。若 50% 替代时把净节省的 15% 作为额外企业税，政府欠付占比从 88.78% 降到 31.52%。这说明结果对财政假设高度敏感，不能解读为美国国债违约概率。</p>
<p>持续跨部门欠付指连续两个月每月至少两组欠付，且未付总额至少 1,000 亿美元。金融参与还要求每个月都有银行或非银欠付。主情景把所有家庭合为一个账户，居民组没有触发欠付，无法评估失去工资的单个家庭。</p></section>
<section><h2>04　方法与限制</h2>沿用七部门、每月十轮自主融资与按余额付款。第一年每月增加目标替代比例的十二分之一，第二年保持。只减少工资部分，其他收入与原定债务账单不动。个人税随净工资损失按约 12.24% 减少，AI 服务按被替代工资的 25% 付给科技组，不自动返还。居民把税后收入损失的 80% 作为目标消费缩减额，每月向目标靠近三分之一。主情景未计再就业或新增补贴。二轮用工情景让普通企业再削减相当于上月消费缩减额 40% 的工资。所有这些行为参数均为假设。</section>
<section><h2>05　数据</h2><a href="https://fred.stlouisfed.org/series/A576RC1">工资</a> · <a href="https://bea.gov/news/2026/personal-income-and-outlays-november-2026">个人收入与消费</a> · <a href="https://fred.stlouisfed.org/series/TDSP">偿债比例</a> · <a href="https://www.federalreserve.gov/releases/z1/current/html/F2_2_s.htm">部门账户</a>。价格、实际产量、AI 生产率与新增行业没有单独建模。十组敏感性实验采用相同随机种子，不能将路径频率当成现实预测。</section>
<script>const M='''+json.dumps(M)+',S='+json.dumps({str(k)+'-'+str(s):z for (k,s),z in stats.items()})+'''
const el=k=>document.getElementById(k),base=M.slice(0,24)
function draw(){
let mode=+el('choice').value,svg='<svg viewBox="0 0 820 320">',tbl='<table><tr><th>替代</th><th>第一年消费</th><th>第二年消费</th><th>普通企业净变化（万亿美元）</th></tr>'
for(let i=0;i<=35;i+=5){let y=42+i*6.7;svg+='<path d="M56 '+y+'H793" stroke="#dfe5e3"/><text x="6" y="'+(y+4)+'">'+(-i)+'%</text>'}
for(let i=0;i<24;i+=3)svg+='<text x="'+(57+32*i)+'" y="307">'+(i<12?'27':'28')+'年'+(i%12+1)+'月</text>'
;[10,30,50].forEach((s,k)=>{let c=['#03766a','#335eb0','#b94d21'][k],r=S[mode+'-'+s],pts=M.filter(x=>x.mode==mode&&x.share==s).map((x,i)=>(57+32*i)+','+(42-670*(x.paidCurrent/base[i].paidCurrent-1))).join(' ')
svg+='<text x="'+(66+180*k)+'" y="22" fill="'+c+'">替代 '+s+'%</text><polyline points="'+pts+'" stroke="'+c+'" fill="none" stroke-width="3"/>'
tbl+='<tr><td>'+s+'%</td><td>'+r.change1.toFixed(2)+'%</td><td>'+r.change2.toFixed(2)+'%</td><td>'+(r.margin2/1000).toFixed(3)+'</td></tr>'})
el('chart').innerHTML=svg+'</svg>';el('grid').innerHTML=tbl+'</table>';el('note').textContent='50% 替代时，第二年消费支付相对基准变化 '+S[mode+'-50'].change2.toFixed(2)+'%。'}
el('choice').onchange=draw;draw()</script></html>'''
Path('index.html').write_text(page)
