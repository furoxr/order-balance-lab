const fs=require('fs');process.chdir(__dirname)
const months=fs.readFileSync('monthly.csv','utf8').trim().split(/\r?\n/).slice(1).map(s=>s.split(','))
// G federal, A tech, E other business, H households, B banks, N nonbanks, F offshore. $bn
const G=0,A=1,E=2,H=3,B=4,N=5,F=6,names=['G','A','E','H','B','N','F']
const tech=20.281+56.334+55.783+11.222
const cf=(58+42.422+32.786)/3+127.149/9,capex=(39.367+77.259+33.942)/3+131.953/9
const initial=[872.525,tech,3472.564-tech,5687.653,2950.373+76.5,876.942-76.5-1.3,1379.213]
const holdings=[0,0,344.6,2735.1,2083.5,28930.7-3995.5-1596.9-344.6-2735.1-2083.5-9193.3,9193.3]
const total=a=>a.reduce((a,b)=>a+b,0),share=holdings.map(v=>v/total(holdings)),privateShare=total(holdings)/28930.7
let seed
const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const noise=()=>2*(rand()+rand()+rand()-1.5)
const clip=(x,l,h)=>Math.min(h,Math.max(l,x))
let records=[]
function orders(t,z,scenario,save=false){
 let [date,prin,ref,receipts,outlays]=months[t],m=t%12
 let a=new Float64Array(7),offers=[],extra=[]
 function pay(i,j,x,key){
  if(x<0)throw Error('negative')
  a[i]-=x;a[j]+=x
  if(['purchase','consumption','netImports','netOperations','equipment'].includes(key))extra.push(x)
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
 const plan=months[t][5]?+months[t][5]:m<3?800/3:150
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
 return [a,offers,extra,face+plan]
}
// Stream each observed month and its conditional forecast, never future innovations.
const count=Number(process.argv[2]||10000)
const pack=Buffer.alloc(97*36*8)
let off
function put([a,o,ex,plan]){
 for(const v of a){pack.writeDoubleLE(v,off);off+=8}
 for(const v of [...ex,plan]){pack.writeDoubleLE(v,off);off+=8}
 for(const [i,j,v] of o){pack.writeDoubleLE(v,off);off+=8}
}
let zeros=Array(15).fill(0)
if(process.argv[4]){
 const j=+process.argv[4]-1
 const rows=fs.readFileSync('calendar.csv','utf8').trim().split(/\r?\n/).slice(1+j*3,4+j*3).map(r=>r.split(','))
 initial[0]=+rows[0][1]
 rows.forEach(([d,g,src,m,p,r,o,n],i)=>{months[i]=[m,p,src,r,o,n]})
}
const pairs=orders(0,zeros,'base')[1].flatMap(x=>x.slice(0,2))
const start=Buffer.from(new Float64Array([...initial,...pairs]).buffer)
fs.writeSync(1,start)
for(let id=+(process.argv[3]||0);id<=count;id++){
 seed=Math.imul(245987,id)>>>0
 let z=Array.from({length:15},noise);off=0
 for(let t=0;t<24;t++){
  z=id?z.map(v=>.82*v+Math.sqrt(1-.82**2)*noise()):zeros
  put(orders(t,z,'base'))
  if(t<21)for(let j=1;j<=3;j++)put(orders(t+j,z.map(v=>v*.82**j),'base'))
 }
 fs.writeSync(1,pack,0,off)
}
