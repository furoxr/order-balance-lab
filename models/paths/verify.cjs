const fs=require('fs'),assert=require('assert/strict')
const src=fs.readFileSync('simulate.cjs','utf8').split('const fs=require')[0]
const run=new Function(src+';return run')()
const snap=run({}),saved=JSON.stringify(snap)
assert.equal(snap.accounts.length,301)
function read(name){
 const [head,...rest]=fs.readFileSync(name+'.csv','utf8').trim().split(/\r?\n/)
 const keys=head.split(',')
 return rest.map(x=>Object.fromEntries(x.split(',').map((v,i)=>[keys[i],v])))
}
let n=0
for(const name of ['paths','test0.5_','test1.5_']){
 const a=read(name)
 for(const row of a.filter((r,i)=>i%389===0||+r.id===a.length||[1,31,1495,1735,3377].includes(+r.id))){
  const r=run({snap,seed:+row.seed,amp:+row.amp})
  for(let [k,v] of Object.entries(r))assert.equal(String(v),row[k])
  n++
 }
}
assert.equal(saved,JSON.stringify(snap))
console.log('Matched replay:',n,'snapshot balances:',snap.accounts.length,'cash:',snap.accounts.reduce((a,b)=>a+b.c,0))
