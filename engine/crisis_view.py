"""Export a standalone browser view from the published CSV tables, without external JS."""
import csv
import json
import sys
from pathlib import Path


def export(dst):
    series = {}
    for name in ('monthly', 'annual', 'summary', 'paired'):
        path = dst/(name+'.csv')
        if path.exists():
            with path.open() as f:
                series[name] = list(csv.DictReader(f))
    series['checks'] = json.loads((dst/'checks.json').read_text())
    data = json.dumps(series, ensure_ascii=False).replace('<', r'\u003c')
    (dst/'index.html').write_text(PAGE.replace('__DATA__', data), encoding='utf-8')


PAGE = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>美国次贷模拟 · 2006–2010</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f5ee;color:#172f35;font:16px/1.65 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{margin:auto;max-width:1050px;padding:4vw 20px}header{border-top:5px solid #174e52;padding-top:16px}
h1{font-size:clamp(26px,4.4vw,45px);line-height:1.2;margin:16px 0}h2{font-size:21px;margin:30px 0 10px}
small,p{color:#4a6267}section{background:white;border:1px solid #d7dedb;padding:18px;border-radius:10px;margin-top:16px}
nav{display:flex;gap:8px;flex-wrap:wrap}button{cursor:pointer;color:inherit;border:1px solid #aec7c3;background:none;padding:7px 10px;border-radius:5px}
button[aria-pressed=true]{background:#155c5a;color:white}figure{margin:10px 0 0}
#chart{display:grid;grid-template-columns:repeat(60,1fr);height:210px;border-bottom:1px solid #7f9896;align-items:end}
#chart div{background:#197670;margin:0 1px;pointer-events:none}#chart div.on{background:#c4542f}
#years{display:grid;grid-template-columns:repeat(5,1fr);color:#536969;text-align:center;font-size:13px}
input{width:100%;accent-color:#b64c28}output{display:block;min-height:2em;margin:8px 0;font-size:18px;font-weight:bold}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px}
th,td{padding:9px;border-bottom:1px solid #d7dedb;text-align:right}th:first-child,td:first-child{text-align:left}
#lead{font-size:18px}strong{color:#a94624}
</style>
<main><header><small>ORDER BALANCE LAB　/　2005 年发放批次</small>
<h1>隔夜市场何时出现冻结？</h1><div id="lead"></div></header>
<h2>逐月查看路径</h2><section>
<nav id="choices"></nav><figure><div id="chart"></div><div id="years"></div></figure>
<input aria-label="观察月" id="month" type="range" min="0" max="59" value="32">
<output id="value" aria-live="polite"></output>
<small>移动滑块或在图上定位月份。各项纵轴独立缩放。2006 年只估计基线，灰色区间不判定冻结。每月观察连续五个模拟结算日。</small></section>
<h2>改变一项假设</h2><section class="scroll"><table>
<thead><tr><th>场景</th><th>路径数</th><th>房贷欠付</th><th>主冻结</th><th>严格冻结</th><th>2008 首冻</th><th>有售房</th></tr></thead>
<tbody id="cases"></tbody></table><small>表中均为路径数。配对主样本与对照组使用相同种子。主样本全量单独列示。</small></section>
<h2>如何读这些数字</h2>
<p>主判据要求连续五个观察日都有资金需求、至少两家银行欠付，且隔夜成交低于 2006 年该路径日均的一半。严格判据还要求每天都有到期隔夜本息，且新成交不足其一半。</p>
<p>2006 年起仅外生输入上月六个月美债收益率。模拟采用合成账户和抽样结算窗口。频率只描述模型，不能用于预测现实危机概率或确认整套金融系统停摆。</p>
</main>
<script>
const data=__DATA__, $=id=>document.getElementById(id), rows=data.monthly, s=data.summary[0];
const labels={freeze:'首次冻结',active_freeze:'当月冻结',strict:'首次严格冻结',mortgage_late:'首次房贷欠付',bank_late:'首次银行欠付',first_multi:'首次多家欠付'};
const names={history:'主样本全量',paired_history:'配对主样本',flat:'短端固定',retain:'银行留存盈余',legacy_cash:'旧版初始现金',fixed_cost:'固定资金成本',essentials:'生活消费优先'};
let key='freeze';
$('lead').textContent=s.n+' 条主路径中，'+s.freeze+' 条至少一次符合主判据。2008 年首次触发 '+s.freeze08+' 条，计入复发与延续后共有 '+data.checks.distinct_active_2008+' 条。';
for(const k of Object.keys(labels)){
 const btn=document.createElement('button');btn.textContent=labels[k];btn.onclick=()=>{key=k;show()};btn.dataset.metric=k;$('choices').append(btn);
}
for(let y=2006;y<=2010;y++){const el=document.createElement('span');el.textContent=y;$('years').append(el)}
function show(){
 const idx=Number($('month').value), r=rows[idx], max=Math.max(1,...rows.map(v=>Number(v[key])));
 const missing=i=>i<12&&['freeze','strict','active_freeze'].includes(key);
 for(const b of $('choices').children)b.setAttribute('aria-pressed',b.dataset.metric===key);
 $('chart').replaceChildren();
 rows.forEach((v,i)=>{const bar=document.createElement('div');bar.style.height=Math.max(1,200*Number(v[key])/max)+'px';
 if(missing(i)){bar.style.background='#edf0ee';bar.style.height='100%'}
 if(i===idx){bar.className='on';bar.style.outline='1px solid #b54a27'}$('chart').append(bar)});
 $('value').textContent=r.month+'　'+labels[key]+'　'+(missing(idx)?'基线期':r[key]+' 条 / '+s.n+' 条')+'　 ·　月峰值 '+(max===1&&!rows.some(v=>Number(v[key]))?0:max);
}
$('month').oninput=show;
$('chart').onpointermove=e=>{const rect=$('chart').getBoundingClientRect();$('month').value=Math.floor(60*(e.clientX-rect.left)/rect.width);show()};
for(const v of data.summary){const tr=$('cases').insertRow();for(const x of [names[v.case],v.n,v.mortgage_late,v.freeze,v.strict,v.freeze08,v.sales_paths])tr.insertCell().textContent=x}
show();
</script></html>
"""


if __name__ == '__main__':
    export(Path(sys.argv[1]))
