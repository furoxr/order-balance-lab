// Monthly GS6M (%), Jan 2005 to Dec 2010. No realized loss, price or default series.
const rates=[2.68,2.85,3.09,3.14,3.17,3.22,3.53,3.78,3.79,4.13,4.30,4.33,
4.47,4.69,4.79,4.90,5.01,5.17,5.27,5.17,5.08,5.12,5.15,5.07,
5.15,5.16,5.10,5.07,4.98,4.95,5.04,4.55,4.20,4.16,3.58,3.34,
2.84,2.10,1.51,1.58,1.86,2.19,1.98,1.97,1.64,1.23,.74,.26,
.30,.46,.43,.35,.30,.31,.28,.27,.21,.16,.15,.17,
.15,.18,.23,.24,.22,.19,.20,.19,.19,.18,.18,.19]
rates.length=37 // last rate observable at simulated close
const date=t=>(2005+Math.floor(t/12))+'-'+String(t%12+1).padStart(2,'0')
const pmt=(p,r,n)=>p*r/(1-(1+r)**(-n))
const sum=a=>a.reduce((s,x)=>s+x,0),eps=1e-10,assert=x=>{if(!x)throw Error('accounting check')}
// Independent augmenting path check on the six-bank daily network.
function residual(values,caps){
 const g=new Float64Array(64)
 let need=0
 for(let i=0;i<6;i++){
  if(values[i]>0)g[48+i]=values[i]
  else{need-=values[i];g[8*i+7]=-values[i]}
  for(let j=0;j<6;j++)g[8*i+j]=caps[i*6+j]
 }
 const prev=new Int8Array(8)
 while(need>1e-11){
  prev.fill(-1);prev[6]=6
  const queue=[6]
  for(const i of queue)for(let j=0;j<8;j++)if(g[i*8+j]>1e-12&&prev[j]<0){queue.push(j);prev[j]=i}
  if(prev[7]<0)break
  let x=Infinity
  for(let j=7;j!==6;j=prev[j])x=Math.min(x,g[8*prev[j]+j])
  for(let j=7;j!==6;j=prev[j]){g[8*prev[j]+j]-=x;g[8*j+prev[j]]+=x}
  need-=x
 }
 return need
}

const durations=[5,21,63,126,252]
function run({snap=null,seed=0,amp=1,stop=36,detail=false,windowSize=63,cash=.01,path='history',service=.85,chunk=.5,trust=true,rounds=4,record=false,rule='mid',forecast=true,step=.008,horizon=0,conservative=false,guard=true,history=true,demand=1,pledge=1}={}){

 let state=seed>>>0
 const rand=()=>{let a=state=(state+0x6D2B79F5)|0;a=Math.imul(a^(a>>>15),a|1);a^=a+Math.imul(a^(a>>>7),a|61);return ((a^(a>>>14))>>>0)/4294967296}
 const noise=()=>rand()*2-1
 const z=seed?amp:0
 const persistent=noise(),bias=Array.from({length:6},noise),mode=Array.from({length:6},()=>0)
 const tilt=i=>.40*persistent+.35*bias[i]+.25*mode[i]
 const nextMonth=()=>{for(let i=0;i<6;i++)mode[i]=.6*mode[i]+.4*noise()}
 const signals={bank:durations.map(()=>[]),all:durations.map(()=>[])},obs=[];let householdFree,buyerFree
 const repoRounds=rounds,floor=false
 const diag=[],warnings={},repoLedger=Array.from({length:1305},()=>[])
 // Direct loans at zero interest net out the next day. Same-date cash cannot be pledged twice.
function checkFlow(v,caps){
 const adj=Float64Array.from(caps,(c,i)=>v[Math.floor(i/6)]>0&&v[i%6]<0?c:0)
 return residual(Array.from(v,x=>x>0?Math.max(0,x-netSize):x),adj)
}
function direct(v,caps,reserve){
 const choices=[],L=[]
 let need=0,able=0
 for(let i=0;i<6;i++){
  if(v[i]<-eps){choices.push(i);need-=v[i]}
  else if(v[i]>eps){L.push(i);able+=v[i]}
 }
 if(!L.length)return need
 // For every subset of borrowers, their total need less available supply.
 let max=0
 for(let mask=1;mask<1<<choices.length;mask++){
  let d=0
  for(let t=0;t<choices.length;t++)if(mask&(1<<t))d-=v[choices[t]]
  for(const l of L){
   let capacity=0
   for(let t=0;t<choices.length;t++)if(mask&(1<<t))capacity+=caps[6*l+choices[t]]
   d-=Math.min(capacity,Math.max(0,v[l]-(reserve?netSize:0)))
  }
  max=Math.max(max,d)
 }
 return max
}

 const methods=['zero','hard','hard5','bankZero','riskZero',...['joint','bank','risk','wage','fresh'].flatMap(k=>[k+'1',k+'5',k+'10'])]
 let bound
 let hardAmount=0,hardCount=0,diagnoses=[],navNow=0,live=new Float64Array(36),quotes=[],edgesLog=[],tol=1e-8,turnover=[],normalDays=0,profile=[],firstHH='-'
 for(const key of methods)warnings[key]=Object.fromEntries(durations.map(h=>[h,{count:0,first:-1,signal:-1,clean:-1}]))
 let profiles=[],fresh=[]
 let last="-"
 const accounts=[],months=[],daily=[],tape=[],books=[],audit=[]
 function agent(id,c){let a={id,c,num:accounts.length};accounts.push(a);return a}
 function pay(a,b,x){assert(x>=-eps&&a.c>=x-eps);a.c-=x;b.c+=x}
 const firm=agent('firm',.12),owner=agent('owner',0),other=agent('other',1),depositors=agent('householdSavings',0)
 const N=6,banks=Array.from({length:N},(_,i)=>Object.assign(agent('B'+i,cash),{i,share:1/N,book:[],gap:0,repaid:1,borrow:0,lend:0}))
 const buyers=[0,1,2].map(i=>Object.assign(agent('D'+i,2/3),{lots:0}))
 const holders=banks,savers=[]
 let U=0,H=[],queue=[],sold=0,normal=.30,defaults=0
 for(let start=0;start<12;start++)for(let [arm,share] of [[true,.81],[false,.19]])
 for(let buffer of [.5,2,6])for(let slack of [0,.05,.10,.20]){
  const w=share/144,r=(arm?7.57:7.45)/1200,u=pmt(1,r,360)*w,lim=buffer*u
  let p=w
  for(let j=start;j<12;j++)p+=p*r-u
  U+=u
  H.push(Object.assign(agent('H'+H.length,lim),{arm,start,w,r,u,p,lim,slack,due:u,late:0}))
 }
 const history11=[],buffers=[],smooth=[],features=[],participants=[]
 const groups={house:H.map(a=>a.num),banks:banks.map(a=>a.num),enterprise:[firm.num],property:[owner.num,...buyers.map(a=>a.num)],rest:[other.num,depositors.num]}
 const weights=[],sector=[],scale=accounts.map(a=>Math.max(a.c,.01))
 for(const [key,arr] of Object.entries(groups))for(const i of arr){weights[i]=1/(5*arr.length);sector[i]=key}
 for(const h of H)scale[h.num]=3*h.u
 for(const b of banks)scale[b.num]=cash
 scale[firm.num]=3*U
 let buyerD11=[]
 let initial=sum(accounts.map(x=>x.c)),stamp='',stock=0,lastGoods=3*U,lastPrice=1,ref=0,n=0,streak=0,alt=0,freeze='-',strict='-',miss='-',peak=0
 let face=1,imp=0,flow=U,wage=1,goodsPx=1,homePx=1,paidRatio=1,avgLoan=.075,cancels=0,reposts=0
 const pass=(a,x)=>{for(const b of holders)pay(a,b,x*b.share)}

 const budget=(a,inc,out,trust=1)=>a.c+(forecast?inc*(history?trust:1)-out:0)
 // A cash gap or a small available buffer increases urgency to sell or refinance.
 function need(a,inc,out,lot,trust=1){
  const bal=budget(a,inc,out,trust)
  return .5-.5*bal/(Math.abs(bal)+lot+eps)
 }
 function ticket(a,q,anchor,urgency,cap=Infinity,why=''){
  return {a,q,anchor,u:urgency,cap,why}
 }
 function auction(name,B,S,settle,limit=null){
  let count=0,value=0,rate=name==='mortgage'||name==='repo'
  B=B.filter(x=>x.q>eps);S=S.filter(x=>x.q>eps)
  const key=name
  const maxRounds=name==='repo'?repoRounds:rounds; for(let k=0;k<maxRounds;k++){
   for(const side of [B,S])for(const o of side){
    let tick=rate?step*.1:o.anchor*step
    const change=(side===B?1:-1)*tick*((.45+o.u)*k-.55+.65*o.u)
    const quote=o.anchor+change
    o.p=Math.max(floor&&name==='repo'&&side===S?o.anchor:eps,Math.min(o.cap,quote))
    o.before=o.q
    if(k)reposts++
   }
   B.sort((a,b)=>b.p-a.p);S.sort((a,b)=>a.p-b.p)
   // For single-buyer labour and single-seller goods, split a scarce fill
   // among eligible participants in proportion to their posted sizes.
   if(name==='repo'){
    for(const b of B)for(const s of S)if(s.a!==b.a&&b.p>=s.p&&b.p>eps&&(!trust||b.a.repaid>=1-eps)){
     const i=s.a.i*6+b.a.i
     live[i]=Math.max(live[i],Math.min(b.q,s.q,s.a.c,b.a.share*navNow))
    }
   }
   let fq=0
   if(name==='labor'||name==='goods'){
    const large=name==='labor'?B[0]:S[0],small=name==='labor'?S:B
    if(large){
     const ok=small.filter(o=>name==='labor'?o.p<=large.p:o.p>=large.p)
     const fraction=Math.min(1,large.q/(sum(ok.map(o=>o.q))||1))
     for(const o of ok)o.allow=o.q*fraction
    }
   }
   for(const b of B)for(const s of S){
    if(b.q<=eps||b.p+1e-12<s.p)break
    if(s.q<=eps)continue
    const p=rule==='bid'?b.p:rule==='ask'?s.p:(b.p+s.p)/2
    const q=Math.min(b.q,s.q,b.allow??Infinity,s.allow??Infinity,limit?limit(b.a,s.a,p):Infinity)
    if(guard&&((name==='repo'&&b.a.end+q< -eps)||(name==='claims'&&s.a.end+q*p< -eps)))continue
    if(q<=eps)continue
    assert(s.p<=p+eps&&p<=b.p+eps)
    // Recheck affordability after the order book clips the proposed sale to actual quantity.
    if(guard&&name==='claims'&&(b.a.end-q*p< -eps||b.a.later-q*p< -eps||s.a.later+q*(p-s.a.futureCost)< -eps))continue
    settle(b.a,s.a,q,p)
    b.q-=q;s.q-=q;count+=q;fq+=q;value+=q*p
    if(record)tape.push({stamp,key,round:k+1,buyer:b.a.id,seller:s.a.id,bid:b.p,ask:s.p,price:p,q})
   }
   if(record&&name==='repo')books.push({stamp,key,round:k+1,bid:B[0]?.p??'',ask:S[0]?.p??'',buy:sum(B.map(o=>o.before)),sell:sum(S.map(o=>o.before)),matched:fq})
   const again=k+1<maxRounds&&B.some(x=>x.q>eps)&&S.some(x=>x.q>eps)
   for(let side of [B,S])for(let x of side){
    if(x.q>eps)cancels++
   }
   if(!again)break
   B=B.filter(o=>o.q>eps);S=S.filter(o=>o.q>eps)
  }
  return {filled:count,vwap:count?value/count:null}
 }
 // Opening contracts. Round-robin pairs reverse their transfer the next day.
 const dates=[],ends=[],starts=[]
 for(let t=12;t<72;t++){
  starts.push(dates.length)
  for(let d=1;d<=new Date(Date.UTC(2005+Math.floor(t/12),t%12+1,0)).getUTCDate();d++)
   if(![0,6].includes(new Date(Date.UTC(2005+Math.floor(t/12),t%12,d)).getUTCDay()))dates.push(date(t)+'-'+String(d).padStart(2,'0'))
  ends.push(dates.length-1)
 }
 const T=dates.length,netSize=chunk*cash,inst=service*U/N
 const transfers=dates.map(()=>[]),fixed=()=>Array.from({length:N},()=>new Float64Array(T)),flows=fixed()
 let perm=[0,1,2,3,4,5]
 for(let k=0;k<T-1;k+=2){
  for(let i=0;i<3;i++){
   let x=perm[i],y=perm[5-i]
   if((Math.floor(k/10)+i)%2)[x,y]=[y,x]
   for(let j=0;j<2;j++){
    transfers[k+j].push([x,y,netSize]);flows[x][k+j]-=netSize;flows[y][k+j]+=netSize;[x,y]=[y,x]
   }
  }
  perm.splice(1,0,perm.pop())
 }
 for(const e of ends)for(const row of flows)row[e]-=inst
 // Build suffix minima from signed cash flows, compressed later within each month.
 const blank=()=>Array.from({length:N},()=>Array(N+1).fill(0))
 let arrears=blank(),notes=blank(),checks=0
 const bill=b=>sum(arrears[b.i])+sum(notes[b.i])
 const net=(A,i)=>sum(A.map(row=>row[i]))-sum(A[i])
 function calendar(m){
  for(const b of banks){
   const newFlow=sum(b.book.map(o=>o.p*(o.rate/12+.001)))
   const due=conservative?0:b.share*flow*(trust?paidRatio:1)
   // For day j embedded future months: performing borrowers pay at current instalment,
   // no prepayments or uncontracted refinancing. Resale-book principal amortizes.
   let v=0
   b.prefix=new Float64Array(T);b.after=new Float64Array(T+1);b.arg=new Int32Array(T+1)
   let x=m+1
   for(let j=starts[m];j<T;j++){
    if(j===starts[x]){v+=due+(conservative?0:newFlow*.999**(x-m-1));x++}
    v+=flows[b.i][j];b.prefix[j]=v
   }
   b.after[T]=Infinity
   for(let j=T-1;j>=starts[m];j--){b.after[j]=Math.min(b.prefix[j],b.after[j+1]);b.arg[j]=b.prefix[j]<=b.after[j+1]?j:b.arg[j+1]}
   if(horizon>0){b.after[starts[m]]=Math.min(...b.prefix.slice(starts[m],starts[m]+1+horizon))}
   b.floor=b.c+net(arrears,b.i)+net(notes,b.i)+Math.min(0,b.after[starts[m]])
  }
 }
 // Same-day proportional clearing, unpaid balances roll forward once.
 function clear(D){
  let bills=D.map(sum),p=bills.slice(),inflow=Array(N)
  const def=[]
  for(let it=0;it<=N;it++){
   const old=def.length
   for(let i=0;i<N;i++){
    let inc=0
    for(let j=0;j<N;j++)if(bills[j]>0)inc+=p[j]*D[j][i]/bills[j]
    if(bills[i]>banks[i].c+inc+1e-12&&!def.includes(i))def.push(i)
   }
   if(old===def.length)break
   const n=def.length
   let A=def.map(i=>{
    let a=def.map(j=>Number(i===j)-D[j][i]/bills[j])
    return [...a,banks[i].c+sum(D.map((r,j)=>def.includes(j)?0:r[i]))]
   })
   for(let h=0;h<n;h++){
    let best=h
    for(let i=h+1;i<n;i++)if(Math.abs(A[i][h])>Math.abs(A[best][h]))best=i
    ;[A[h],A[best]]=[A[best],A[h]]
    const v=A[h][h];assert(Math.abs(v)>1e-14)
    for(let j=h;j<=n;j++)A[h][j]/=v
    for(let i=0;i<n;i++)if(i!==h){
     const f=A[i][h];for(let j=h;j<=n;j++)A[i][j]-=f*A[h][j]
    }
   }
   def.forEach((j,i)=>p[j]=Math.max(0,Math.min(bills[j],A[i][n])))
  }
  for(let i=0;i<N;i++)assert(Math.abs(p[i]-Math.min(bills[i],banks[i].c+sum(D.map((r,j)=>bills[j]?p[j]*r[i]/bills[j]:0))))<1e-9)
  const paid=blank(),late=blank()
  for(let i=0;i<N;i++)for(let j=0;j<=N;j++){
   const q=bills[i]>0?D[i][j]*p[i]/bills[i]:0
   paid[i][j]=q;late[i][j]=Math.max(0,D[i][j]-q);assert(late[i][j]>=-eps)
  }
  for(let i=0;i<N;i++){
   let b=banks[i];b.c+=net(paid,i);b.gap=sum(late[i]);b.repaid=bills[i]>eps?p[i]/bills[i]:1
   assert(b.c>=-eps)
  }
  depositors.c+=sum(paid.map(r=>r[N]));arrears=late
  return {due:sum(bills),paid:sum(p),gap:sum(late.map(sum)),gaps:banks.filter(b=>b.gap>eps).length}
 }
 for(let b of banks)b.repaid=1
 for(let h of H)h.trust=1
 if(snap){
   for(let i=0;i<accounts.length;i++){
    let a=accounts[i],v=snap.accounts[i]
    Object.assign(a,v)
    if(a.book)a.book=v.book.map(l=>({...l,a:accounts[l.a]}))
   }
   ;({stock,lastGoods,lastPrice,ref,n,streak,alt,peak,firstHH,face,imp,flow,wage,goodsPx,homePx,paidRatio,avgLoan,sold,normal,defaults}=snap)
   queue=snap.queue.map(q=>({...q,h:accounts[q.h]}));arrears=snap.arrears;notes=snap.notes
   for(const b of banks)b.style=noise()
   for(const h of H)h.style=noise()
 }
 let halt='-',dryMonth='-',first5='-',quietRun=0,firstFull='-',initialDraw=0
 for(let t=snap?36:12;t<72;t++){
  const mo=date(t),index=(path==='flat'?2.68:rates[Math.min(stop,t)])/100
  stamp=mo
  const m=t-12
  let C=0,late=0,scheduled=0,collected=0,ordinary=0,draw=0,intr=0,inv=0
  if(!snap||t!==36){
  if(snap)nextMonth()
  const incoming=a=>sum(a.book.map(o=>o.p*(o.rate/12+.001)))+flow*a.share
  for(const h of H){
   const age=t-h.start
   if(!h.dead&&h.arm&&age>=24&&age%6===0&&path!=='fixed'){
    const tick=(age===24?3:1)/1200
    h.r=Math.min(h.r+tick,Math.max(h.r-tick,(index+.06)/12))
    h.due=pmt(Math.max(0,h.p-h.late),h.r,360-age)
   }
   h.next=h.dead?h.u:h.due+h.late
  }
  const payroll=3*U,plan=Math.max(0,(.65*lastGoods+.35*payroll-stock*.25)*(1+z*(.12*tilt(1)+.025*noise())))
  const fNeed=need(firm,lastGoods*goodsPx,plan*wage,payroll,firm.trust)
  wage=.8+.2*wage;goodsPx=.8+.2*goodsPx
  for(const a of [...H,other,owner,firm])a.oper=-a.c
  const labor=auction('labor',[ticket(firm,plan,wage,1-fNeed)],H.map(h=>ticket(h,3*h.u,wage*(1+z*.002*(.5*(h.style||0)+.5*noise())),need(h,0,h.next*(history?2-h.trust:1)+(2-h.slack)*h.u,h.u))),
   (a,b,q,p)=>pay(a,b,q*p),(a,b,p)=>a.c/p)
  for(const h of H)h.won=h.c+h.oper
  stock+=labor.filled
  if(labor.filled)wage=labor.vwap
  const shopping=H.map(h=>{
   const hold=forecast?h.next:h.u
   const spend=Math.min(h.c,Math.max((2-h.slack)*h.u*(1+z*(.06*tilt(0)+.015*(h.style||0)+.01*noise())),h.c-h.lim*(1-z*(.55*tilt(0)+.15*(h.style||0)))-hold))
   h.budget=spend
   return ticket(h,spend/goodsPx,goodsPx,1-need(h,0,hold+(history?h.next*(1-h.trust):0),spend))
  })
  other.budget=(U-.001)*(1+z*.07*tilt(1));owner.budget=owner.orders||0
  for(let a of [other,owner])shopping.push(ticket(a,a.budget/goodsPx,goodsPx,1-need(a,0,a.budget,a.budget)))
  const goods=auction('goods',shopping,[ticket(firm,stock,goodsPx,need(firm,0,plan*wage,payroll))],(a,b,q,p)=>{
   pay(a,b,q*p);a.budget-=q*p;if(a.u)C+=q*p;stock-=q
  },(a,b,p)=>Math.min(a.budget,a.c)/p)
  for(const a of [...H,other,owner,firm])a.oper+=a.c
  lastGoods=goods.filled
  if(goods.filled)goodsPx=goods.vwap
  for(const h of H){
   if(h.dead){pay(h,buyers[0],Math.min(h.c,h.u));continue}
   h.late+=h.due
   const v=Math.min(h.c,h.late);scheduled+=h.late;collected+=v
   h.trust=v/h.late;pass(h,v);h.p+=h.p*h.r-v;h.late-=v
   if(h.late>eps)late+=h.w
   if(h.late>=3*h.due-1e-11){h.dead=true;queue.push({id:h.id+'REO',h,q:h.w,age:0});defaults+=h.w}
  }
  if(scheduled>eps)paidRatio=collected/scheduled
  flow=sum(H.map(h=>h.dead?0:h.due))
  for(const a of buyers)a.next=0
  for(const b of banks)for(const loan of b.book){
   pay(loan.a,b,loan.p*(loan.rate/12+.001));loan.p*=.999;loan.a.next+=loan.p*(loan.rate/12+.001)
  }
  // Conditional commitments in principal units. Transfer funds only against a home fill.
  const bids=[],asks=[],limits=[],requests=[]
  for(const [i,a] of buyers.entries()){
   a.want=[.005,.004,.006][i]*demand*(1+z*(.35*tilt(2)+.1*noise()))
   const resources=budget(a,0,a.next)
   const u=1-need(a,0,a.next,a.want)
   a.base=homePx*[1,.97,.92][i]*(1+z*(.06*tilt(2)+.02*noise()));a.left=a.want
   requests.push(ticket(a,Math.max(0,Math.min(a.want*a.base*.8,4*resources)),avgLoan,u))
  }
  calendar(m)
  for(const b of banks){
   const u=need(b,incoming(b),bill(b),.01,paidRatio)
   limits.push(ticket(b,b.gap>eps?0:Math.min(b.c,.005*(1+z*(.45*tilt(3)+.2*(b.style||0))),Math.max(0,b.floor)),avgLoan,1-u))
  }
  auction('mortgage',requests,limits,(a,b,l,r)=>{
   const q=Math.min(a.left,l/(.8*a.base))
   a.left-=q
   bids.push(ticket({id:a.id,a,b,r,l},q,a.base,1-need(a,0,a.next+l*r/12,q)))
  })
  for(const a of buyers)if(a.left>eps)bids.push(ticket({id:a.id,a},a.left,a.base*.8,1-need(a,0,a.next,a.left)))
  asks.push(ticket(owner,Math.min(.005,normal),homePx,need(owner,0,owner.orders||0,.005)))
  for(const x of queue){
   const u=sum(banks.map(b=>need(b,incoming(b),bill(b),.01,paidRatio)*b.share))+sum(savers.map(s=>need(s,flow*s.share,0,.01,paidRatio)*s.share))
   asks.push(ticket(x,x.q,homePx/(1+step*x.age),u))
  }
  const homes=auction('homes',bids,asks,(v,x,q,p)=>{
   if(v.b){
    const l=.8*q*p;v.b.floor-=l;assert(v.b.floor>=-eps);checks++;v.l-=l;pay(v.b,v.a,l);v.b.book.push({a:v.a,p:l,rate:v.r});draw+=l;intr+=l*v.r
   }
   if(x===owner){pay(v.a,x, q*p);normal-=q;ordinary+=q*p}
   else{
    const rec=Math.min(.85*p,x.h.p/x.h.w)
    pay(v.a,owner,.15*q*p);pass(v.a,rec*q);pay(v.a,x.h,Math.max(0,.85*p-rec)*q);x.q-=q
   }
   sold+=q
  },(v,x,p)=>v.b?Math.min(v.l/(.8*p),v.a.c/(.2*p)):v.a.c/p)
  if(draw)avgLoan=.8*.075+.2*intr/draw
  owner.orders=.2*ordinary*(1+z*.3*tilt(2))
  if(homes.filled){lastPrice=homes.vwap;homePx=.9*lastPrice+.1}
  queue=queue.filter(x=>x.q>eps);for(const x of queue)x.age++
  inv=sum(queue.map(x=>x.q))
  face=sum(queue.map(x=>x.q*x.h.p/x.h.w))+sum(H.map(h=>h.dead?0:h.p))
  imp=sum(queue.map(x=>x.q*Math.max(0,x.h.p/x.h.w-.85*lastPrice)))+.25*sum(H.map(h=>!h.dead&&h.late>eps?Math.max(0,h.p-.85*lastPrice*h.w):0))
  const nav=face-imp
  calendar(m)
  for(const b of banks)b.shareOrigin=b.share
  }
  const navDay=face-imp
  let wants=0,lends=0,blocked=0,offers0=0,pos=0,monthVol=[],bad=0,secondary=0,maxGap=0,least=Infinity
  for(let k=snap&&t===36?543:starts[m];k<=ends[m];k++){
   stamp=dates[k]
   if(!snap&&k===543){
    assert(dates[k-1]==='2008-01-30'&&last===dates[k-1]&&miss==='-'&&freeze==='-')
    const snapshot={stock,lastGoods,lastPrice,ref,n,streak,alt,peak,firstHH,face,imp,flow,wage,goodsPx,homePx,paidRatio,avgLoan,sold,normal,defaults,arrears,notes,
      accounts:accounts.map(a=>{const v={...a};if(a.book)v.book=a.book.map(l=>({...l,a:l.a.num}));return v}),
      queue:queue.map(q=>({...q,h:q.h.num}))}
    return snapshot
   }
   const nav=navDay

   const D=blank(),next=blank()
   for(const b of banks){
    let i=b.i
    for(let j=0;j<=N;j++)D[i][j]=arrears[i][j]+notes[i][j]
    if(k===ends[m])D[i][N]+=inst
   }
   for(const [i,j,x] of transfers[k])D[i][j]+=x
   let positive=0,potential=0,failedPlans=0,vol=0,refused=0,needs=0,offered=0,uncovered=0
   const bidsON=[],asksON=[]
   for(const b of banks){
    const i=b.i
    const bal=b.c+net(D,i)
    b.end=bal
    b.later=k===T-1?bal:bal+b.after[k+1]-b.prefix[k]
    b.when=k===T-1?k:b.arg[k+1]
    if(horizon>0){
     b.later=Infinity
     for(let r=k+1;r<=Math.min(T-1,k+horizon);r++)if(b.later>bal+b.prefix[r]-b.prefix[k]){b.later=bal+b.prefix[r]-b.prefix[k];b.when=r}
     if(k===T-1)b.later=bal
    }
    b.plan=b.later
    if(record&&!horizon&&k<T-1){
      let test=Infinity
      for(let z=k+1;z<T;z++)test=Math.min(test,bal+b.prefix[z]-b.prefix[k])
      assert(Math.abs(test-b.plan)<eps)
    }
    b.pledged=0;b.bought=0;b.lent=0
    // Each bank aims to retain one gross transfer as a settlement buffer.
    const target=netSize*(1-z*(.35*tilt(4)+.15*(b.style||0)+.05*noise()))
    const want=Math.max(0,target-bal)
    const lend=Math.max(0,Math.min(b.c,bal-target))
    potential+=lend;if(b.later< -eps)failedPlans++
    // Return of principal at t+1 cancels the outlay. If already short at
    // any later date, do not rely on new interest income to cure the gap.
    const room=Math.max(0,b.later)
    if(bal< -eps)uncovered++
    if(want>eps&&k<T-1){
     needs+=want
     const ceiling=guard?252*room/want:Infinity
     if(ceiling>eps)positive+=want
     bidsON.push(ticket(b,want,index,need(b,0,sum(D[i]),target),ceiling))
    }
    if(lend>eps&&k<T-1){
     const q=guard&&b.later< -eps?0:lend*Math.min(1,1+z*(.35*tilt(5)+.2*(b.style||0)+.1*noise()))
     offered+=q
     asksON.push(ticket(b,q,index-z*.0015*(tilt(5)+.3*noise()),1-need(b,0,sum(D[i]),target)))
    }
   }
   live.fill(0);navNow=nav;const repo=auction('repo',bidsON,asksON,(b,l,q,r)=>{
    repoLedger[k].push([l.i*6+b.i,q]);const due=q*(1+r/252)
    pay(l,b,q);next[b.i][l.i]+=due
    b.end+=q;b.later-=due-q;l.end-=q;l.later+=due-q
    b.pledged+=q;b.bought+=q;l.lent+=q;b.borrow+=q;l.lend+=q;vol+=r*q
    checks++
    if(guard)assert(b.end>=-eps&&b.later>=-eps&&l.end>=-eps&&l.later>=-eps)
   },(b,l,r)=>{
    if(b===l||trust&&b.repaid<1-eps)return 0
    let room=Math.min(l.c,b.share*nav*pledge-b.pledged)
    if(guard)room=Math.min(room,Math.max(0,b.later)*252/r,l.end)
    return room
   })
   // A partial loan leaving a current deficit is not admissible.
   const rolled=repo.filled
   // Assess full asset sale cash flow over the remaining contract calendar.
   // Buyers budget the full price now and conservatively ignore added receipts.
   let sec=0
   if(banks.some(b=>b.end< -eps)){
    const bid=[],ask=[]
    for(const b of banks){
     const free=Math.max(0,Math.min(b.c,b.end,b.later))
     if(free>eps&&nav>eps)bid.push(ticket(b,free/nav,nav,1-need(b,0,sum(D[b.i]),netSize)))
     if(b.end< -eps&&nav>eps)ask.push(ticket(b,Math.max(0,b.share-b.pledged/nav),nav,1))
    }
    const result=auction('claims',bid,ask,(a,b,q,p)=>{
     pay(a,b,q*p);a.share+=q;b.share-=q;a.end-=q*p;b.end+=q*p
     a.later-=q*p;b.later+=q*(p-b.futureCost)
     checks++
     if(guard)assert(a.end>=-eps&&a.later>=-eps&&b.end>=-eps&&b.later>=-eps)
    },(a,b,p)=>{
     const room=Math.min(a.c,a.end,a.later)/p
     const wanted=-b.end/p
     if(wanted<=eps||room+eps<wanted)return 0
     b.futureCost=(conservative?0:flow*(trust?paidRatio:1))*(59-m)
     if(guard&&b.later+wanted*(p-b.futureCost)<-eps)return 0
     return wanted
    })
    sec=result.filled;secondary+=sec
   }
   wants+=needs;lends+=offered;blocked+=failedPlans;pos+=positive
   if(needs>eps&&offered<eps)offers0++
   const {due,paid,gap,gaps}=clear(D)
   const openings=sum(notes.map(sum))
   notes=next
 {
 if(k===starts[m]&&(late>eps||defaults>eps)&&firstHH==='-')firstHH=stamp
 const avg=snap||k<260?0:(turnover.slice(-20).reduce((a,b)=>a+b,0)+rolled)/21
 if(!snap)turnover.push(rolled)
 if(k>=260&&ref>eps&&rolled>eps&&avg>=.80*ref/260&&miss==='-'&&!gaps&&!months.some(x=>x.repo<1e-7&&x.wants>eps))last=stamp
 }
   if(t<24){ref+=rolled;n++}
   if(snap){
     quietRun=rolled<eps?quietRun+1:0
     if(quietRun===5&&first5==='-')first5=stamp
     if(t===37)initialDraw=draw
   }
   const ratio=ref?rolled*n/ref:0
   if(gaps&&miss==='-')miss=stamp
   streak=gaps>=2&&ref>eps&&ratio<.5?streak+1:0
   alt=gaps>=2&&openings>eps&&rolled<openings*.5?alt+1:0
   if(streak===5&&freeze==='-')freeze=stamp
   if(alt===5&&strict==='-')strict=stamp
   peak=Math.max(peak,streak);bad=Math.max(bad,gaps);monthVol.push(ratio);maxGap=Math.max(maxGap,gap)
   let check=0;for(const a of accounts)check+=a.c;assert(Math.abs(check-initial)<1e-7&&Math.abs(due-paid-gap)<1e-8)
   if(record){
    daily.push({stamp,openings,needs,positive,potential,failedPlans,offered,rolled,volume:100*ratio,rate:rolled?vol/rolled:'',due,paid,gap,gaps,uncovered,sec,streak,alt})
    for(const b of banks)audit.push({stamp,id:b.id,receivable:sum(D.map(r=>r[b.i])),payable:sum(D[b.i]),borrow:b.bought,lend:b.lent,end:b.end,minDate:dates[b.when],beforeLater:b.plan,later:b.later,cash:b.c,gap:b.gap})
   }
  }
  assert(Math.abs(sum(holders.map(b=>b.share))-1)<1e-8&&Math.abs(sold+normal+inv-.30-defaults)<1e-7&&accounts.every(a=>a.c>=-eps)&&stock>=-eps)
  months.push({month:mo,labor:0,C:C*50/U,late,defaults,inv,houses:0,valuation:lastPrice,draw,imp,secondary,wants,lends,pos,blocked,offers0,days:monthVol.length,repo:sum(monthVol)/monthVol.length*100,bad,maxGap})
 }

 const silent=months.find(o=>o.month>'2008-01'&&o.repo<1e-7&&o.wants>eps)
 const confirm=silent?dates[ends[months.indexOf(silent)+24]]:'-'
 return {seed,amp:z,common:persistent,spending:bias[0],hiring:bias[1],housing:bias[2],mortgage:bias[3],liquidity:bias[4],lending:bias[5],halt:silent?silent.month:'-',confirm,first5,miss,freeze,strict,peak,initialDraw,defaults}
}
const fs=require('fs')
const snap=run({}),control=run({snap})
console.log(control)
assert(control.halt==='2008-03'&&control.miss==='2009-02-27'&&control.freeze==='2010-02-10')
let id=+process.argv[2]||0,parts=+process.argv[3]||1,count=+process.argv[4]||10000
if(!id&& !process.argv[5])fs.writeFileSync('control.json',JSON.stringify(control,null,2))
const sig=JSON.stringify(snap)
let rows=[]
for(let i=id;i<count;i+=parts){
 let seed=Math.imul(0x9e3779b1,i+1)>>>0
 let o;try{o=run({snap,seed,amp:+process.argv[5]||1})}catch(e){console.error(i+1);throw e}
 rows.push([i+1,...Object.values(o)].join(','))
}
assert(sig===JSON.stringify(snap))
fs.writeFileSync((process.argv[5]?'test'+process.argv[5]+'_':'paths')+(parts>1?id:'')+'.csv',['id,'+Object.keys(control).join(','),...rows].join('\n')+'\n')
