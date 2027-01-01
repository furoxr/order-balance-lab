const fs=require('fs');process.chdir(__dirname)
const months=fs.readFileSync('monthly.csv','utf8').trim().split(/\r?\n/).slice(1).map(s=>s.split(','))
// G federal, A tech, E other business, H households, B banks, N nonbanks, F offshore. $bn
const G=0,A=1,E=2,H=3,B=4,N=5,F=6,names=['G','A','E','H','B','N','F']
const tech=20.281+56.334+55.783+11.222
const cf=(58+42.422+32.786)/3+127.149/9,capex=(39.367+77.259+33.942)/3+131.953/9
const initial=[872.525,tech,3472.564-tech,5687.653,2950.373+76.5,876.942-76.5-1.3,1379.213]
const holdings=[0,0,344.6,2735.1,2083.5,28930.7-3995.5-1596.9-344.6-2735.1-2083.5-9193.3,9193.3]
const total=a=>a.reduce((a,b)=>a+b,0),share=holdings.map(v=>v/total(holdings)),privateShare=total(holdings)/28930.7
// Incremental max flow over dated nodes. Fixed transfers cancel to required net debits.
// Any old path may be rerouted by reverse edges; earlier obligations remain saturated.
const head=new Int32Array(200),to=new Int32Array(4000),link=new Int32Array(4000),c=new Float64Array(4000),seen=new Int32Array(200),queue=new Int32Array(200)
const eps=1e-7,inf=1e7
let ne=0
function reset(){head.fill(-1);ne=0}
function edge(i,j,x){to[ne]=j;link[ne]=head[i];head[i]=ne;c[ne++]=x;to[ne]=i;link[ne]=head[j];head[j]=ne;c[ne++]=0}
function flow(){
 let amt=0
 for(;;){
  seen.fill(-1);seen[0]=-2;queue[0]=0;let size=1
  for(let k=0;k<size&&seen[1]<0;k++){
   let i=queue[k]
   for(let e=head[i];e>=0;e=link[e])if(c[e]>eps&&seen[to[e]]===-1){
    seen[to[e]]=e;queue[size++]=to[e];if(to[e]===1)break
   }
  }
  if(seen[1]<0)return amt
  let p=inf
  for(let i=1;i!==0;){let e=seen[i];p=Math.min(p,c[e]);i=to[e^1]}
  for(let i=1;i!==0;){let e=seen[i];c[e]-=p;c[e^1]+=p;i=to[e^1]}
  amt+=p
 }
}
let seed
const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const noise=()=>2*(rand()+rand()+rand()-1.5)
const clip=(x,l,h)=>Math.min(h,Math.max(l,x))
let records=[]
function orders(t,z,scenario,save=false){
 let [date,prin,ref,receipts,outlays]=months[t],m=t%12
 let a=new Float64Array(7),offers=[]
 function pay(i,j,x,key){
  if(x<0)throw Error('negative')
  a[i]-=x;a[j]+=x
  if(save)records.push([date,names[i],names[j],key,x,'fixed'])
 }
 function lend(i,j,x){offers.push([i,j,x]);if(save)records.push([date,names[i],names[j],'fundingLimit',x,'optional'])}
 const shock=scenario==='calm'?0:scenario==='double'?2:1
 let [risk,cons,income,build,foreign,fiscal,credit,ai,...local]=z.map(v=>v*shock)
 const inc=clip(1+.026*income-.02*risk,.65,1.4)
 const buy=clip(1+.031*cons-.023*risk,.65,1.35)
 const tax=receipts*inc,spend=outlays*clip(1+.035*fiscal+.015*risk,.75,1.3)
 const wage=13699.1/12*inc,div=(28017.8-13699.1-5186.3)/12*inc
 const taxH=(28017.8-24587.2)/12/449.073
 pay(H,G,tax*taxH,'personalTax');pay(E,G,tax*(1-taxH),'otherTax')
 pay(G,H,spend*.65,'transfer');pay(G,E,spend*.21,'purchase')
 const face=prin*privateShare
 for(let i=2;i<7;i++){
  pay(G,i,(face+spend*.14)*share[i],'principalAndInterest')
 }
 pay(H,E,22632.8/12*buy,'consumption');pay(E,F,120.267*buy,'netImports')
 pay(E,H,wage+div,'wagesAndOtherIncome')
 const service=24587.2/12*.1106767
 for(let i of [B,N]){
  let frac=i===B?.6:.4
  pay(H,i,service*frac,'debtService')
  pay(i,H,service*frac*.85*clip(1+.06*credit-.05*risk,.45,1.4),'loanDraw')
 }
 pay(E,A,cf*clip(1+.13*ai-.07*risk,.35,1.65),'netOperations')
 pay(A,E,capex*clip(1+.13*build-.03*risk,.4,1.8)*(scenario==='capex'?1.3:1),'equipment')
 const plan=m<3?800/3:150
 for(let i=2;i<7;i++){
  let w=clip(1.06-.065*risk+.04*local[i]+(i===F?.085*foreign:0),.25,1.65)
  if(i===F&&scenario==='foreign')w*=.75
  lend(i,G,share[i]*(face+plan)*w)
 }
 for(let [i,j,base] of [[B,A,6],[N,A,7],[F,A,3],[E,A,2],[B,E,68],[N,E,40],[F,E,20],[B,H,35],[N,H,16],[N,B,65],[B,N,65],[F,B,38],[F,N,32],[H,N,55],[H,B,38],[E,B,40],[N,F,20],[B,F,25]]){
  let mult=clip(1-.15*risk+.10*credit+.08*local[i],.1,1.9)
  lend(i,j,base*mult*(scenario==='open'?2:1))
 }
 if(Math.abs(total(a))>1e-6)throw Error('unpaired')
 return [a,offers]
}
function step(t,order){
 const k=2+t*7,[a,offers]=order
 let need=0
 for(let i=0;i<7;i++){
  if(t)edge(k+i-7,k+i,inf);else edge(0,k+i,initial[i])
  if(a[i]>0)edge(0,k+i,a[i]);else {edge(k+i,1,-a[i]);need-=a[i]}
 }
 for(let [i,j,x] of offers)edge(k+i,k+j,x)
 return Math.max(0,need-flow())
}
const saveHead=head.slice(),saveC=c.slice()
function forecast(t,z,scenario){
 saveHead.set(head);saveC.set(c.subarray(0,ne));let n=ne,warning=0
 for(let j=1;j<=3&&t+j<24;j++){
  if(step(t+j,orders(t+j,z.map(v=>v*.82**j),scenario))>1e-5){warning=t+1+j;break}
 }
 ne=n;head.set(saveHead);c.set(saveC.subarray(0,n))
 return warning
}
// Additional cash made available at t=0 to one group can be carried forward.
// Maximum extra flow over the current residual network tests a single-group rescue.
function multiple(loss){
 let n=ne
 saveHead.set(head);saveC.set(c.subarray(0,n))
 for(let i=0;i<7;i++){
  edge(0,2+i,inf)
  let gain=flow()
  ne=n;head.set(saveHead);c.set(saveC.subarray(0,n))
  if(gain+1e-5>=loss)return false
 }
 return true
}
const write=(name,rows)=>fs.writeFileSync(name+'.csv',rows.join('\n')+'\n')
let rows=['scenario,id,first,cut,shortfall,large2,warning,projected,deficit12,deficit24,multi'],stat=['scenario,n,m1,m3,m6,m12,m24,large12,large24,warn,hit,early,false,multi12,multi24']
for(let s of ['base','double','foreign','capex','open','calm']){
 let count=s==='calm'?1:+process.argv[2]||10000,stats=Array(13).fill(0)
 for(let id=1;id<=count;id++){
  seed=Math.imul(245987,id)>>>0
  let z=Array.from({length:15},noise)
  let first=0,big=0,cut='',gap=0,warn=0,project=0,loss=0,l12=0,prev=0,multi=0
  reset()
  for(let t=0;t<24;t++){
   z=z.map(v=>.82*v+Math.sqrt(1-.82**2)*noise())
   let g=step(t,orders(t,z,s,s==='calm'))
   if(g>1e-5&&!first){
    first=t+1;gap=g
    cut=names.filter((_,i)=>seen[2+t*7+i]===-1).join('+')
   }
   if(!first&&!warn&&s==='base'&&t<21){
    let f=forecast(t,z,s)
    if(f){warn=t+1;project=f}
   }
   loss+=g;if(t===11)l12=loss
   if(g>=50&&prev>=50&&!big)big=t+1
   if(!multi&&loss>=100&&g>1e-5&&multiple(loss))multi=t+1
   prev=g
  }
  rows.push([s,id,first,cut,gap.toFixed(5),big,warn,project,l12.toFixed(4),loss.toFixed(4),multi])
  let flags=[...[1,3,6,12,24].map(k=>first>0&&first<=k),big>0&&big<=12,big>0,!!warn,!!warn&&first>warn&&first<=warn+3,!!warn&&first>warn+3,!!warn&&!first,multi>0&&multi<=12,multi>0]
  stats=stats.map((v,i)=>v+Number(flags[i]))
 }
 console.log(s,count,stats);stat.push([s,count,...stats])
}
write('paths',rows);write('summary',stat);write('ledger',['month,payer,payee,order,bn,type',...records])
const chosen=new Set()
for(let i=1;i<rows.length;i++){
 const [s,id,first,,,,,,, ,multi]=rows[i]
 if(s==='base'&&(id<=20||multi||first&&chosen.size<40))chosen.add(id)
}
let sample=[]
for(const id of chosen){
 seed=Math.imul(245987,id)>>>0
 let z=Array.from({length:15},noise),series=[]
 for(let t=0;t<24;t++){
  z=z.map(v=>.82*v+Math.sqrt(1-.82**2)*noise())
  const [a,o]=orders(t,z,'base')
  series.push([Array.from(a),o])
 }
 sample.push({id,series})
}
fs.writeFileSync('cases.json',JSON.stringify({initial,sample}))
