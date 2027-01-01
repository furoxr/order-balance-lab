// Create an isolated copy in memory with only the indicated assumptions changed.
const fs=require('fs');process.chdir(__dirname)
let code=fs.readFileSync('model.cjs','utf8').split('const chosen=')[0]
code=code.replace("['base','double','foreign','capex','open','calm']","['smooth','roll','flat','low']")
.replace('const tax=receipts','if(scenario==="smooth"){receipts=449.07285244;outlays=625.86803478}\n const tax=receipts')
.replace('const face=prin*privateShare','const face=prin*privateShare+(scenario==="roll"&&t>=3?months.slice(0,t).reduce((v,r,i)=>v+((t-i)%3===0?+r[1]*privateShare*.3:0),0):0)')
.replace('const plan=m<3?800/3:150','const plan=scenario==="flat"?2150/12:m<3?800/3:150')
.replace('w=clip(1.06','w=clip((scenario==="low"?1.0:1.06)')
.replace("write('paths',rows);write('summary',stat);write('ledger',['month,payer,payee,order,bn,type',...records])","write('sensitivity',stat);write('timing',stat.slice(1).map(([s])=>[s,...months.map((_,m)=>rows.slice(1).filter(r=>r[0]===s&&r[2]===m+1).length)]))")
new Function('require','__dirname',code)(require,__dirname)
