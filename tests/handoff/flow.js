'use strict'
// Exercise the actual review UI with a stub transport. No system app can open.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const review=fs.readFileSync('ui/review.js','utf8')
const app=fs.readFileSync('ui/app.js','utf8')
assert(app.includes("'bridgeDraft','bridgeCopy'"))
function scenario(input={}) {
  const job={id:'20260101-132359-12cc',packed:false,video:true,kind:'story',options:{},...input}
  const db={job,page:'detail',view:'review',render:null},calls=[],notes=[],el={disabled:false,isConnected:true}
  const tick={checked:false,disabled:false}
  const hooks={}
  const ctx=vm.createContext({window:{},db,batch:null,btn:(a,t)=>a+'='+t,esc:String,styleNames:{auto:'Tự chọn'},saveEdits(){},refreshRunner(){},go(){},
    note(s){notes.push(s)},$(){return tick},
    call:async(action,params)=>{
      calls.push({action,...params})
      if(hooks[action])await hooks[action]()
      return {id:params.job,events:action==='direction'?[{startMs:1000,reason:'Mốc duyệt'}]:[],returnName:'capcut-chu-12345678.mp4'}
    }})
  vm.runInContext(review,ctx)
  return {ctx,job,db,calls,notes,el,tick,hooks,render:()=>ctx.transferPage(job),run:(act='bridgeDraft')=>ctx.reviewAction(act,el),names:()=>calls.map(c=>c.action)}
}
async function check(){
  let x=scenario()
  assert.match(x.render(),/Soạn yêu cầu CapCut/)
  assert.match(x.render(),/Tạo gói tách lớp/)
  await x.run()
  assert.deepEqual(x.names(),['pack','capCutDraft'])
  assert.equal(x.calls[1].direction,false)
  assert.equal(x.job.packed,true)
  assert.equal(x.db.render,null)
  assert.match(x.render(),/Chép lệnh cho Codex/)
  x=scenario()
  x.tick.checked=true
  await x.run()
  assert.deepEqual(x.names(),['pack','direction','capCutDraft'])
  assert.equal(x.calls[2].direction,true)
  assert.equal(x.job.accents.length,1)
  assert.match(x.render(),/1 chỗ nhấn/)
  x.tick.checked=false
  await x.run('bridgeCopy')
  assert.deepEqual(x.names().slice(3),['capCutCopy'])
  assert.equal(x.calls[3].direction,false)
  x.tick.checked=true
  await x.run()
  assert.equal(x.names().filter(k=>k==='direction').length,1)
  assert.equal(x.calls.at(-1).direction,true)
  x=scenario({kind:'threads'})
  assert.doesNotMatch(x.render(),/bridgeAccents/)
  x.tick.checked=true
  await x.run()
  assert.deepEqual(x.names(),['pack','capCutDraft'])
  assert.equal(x.calls[1].direction,false)
  x=scenario()
  x.hooks.pack=()=>{x.db.job={id:'unrelated'}}
  await x.run()
  assert.deepEqual(x.names(),['pack'])
  x=scenario()
  x.hooks.pack=()=>{x.db.render.stopping=true}
  await x.run()
  assert.deepEqual(x.names(),['pack'])
  x=scenario()
  x.tick.checked=true
  x.hooks.direction=()=>{throw new Error('Không thấy điểm cắt.')}
  await assert.rejects(x.run(),/so riêng chữ/)
  assert.deepEqual(x.names(),['pack','direction'])
  assert.equal(x.el.disabled,false)
  assert.equal(x.tick.checked,false)
  await x.run()
  assert.deepEqual(x.names(),['pack','direction','capCutDraft'])
  assert.equal(x.calls[2].direction,false)
  x=scenario()
  x.hooks.pack=()=>{throw new Error('Hết chỗ trống.')}
  await assert.rejects(x.run(),/Hết chỗ/)
  assert.deepEqual(x.names(),['pack'])
  assert.equal(x.db.render,null)
  assert.equal(x.el.disabled,false)
  x=scenario()
  x.hooks.direction=()=>{x.el.isConnected=false}
  x.tick.checked=true
  await x.run()
  assert.deepEqual(x.names(),['pack','direction'])
  x=scenario({packed:true})
  await Promise.all([x.run(),x.run()])
  assert.deepEqual(x.names(),['capCutDraft'])
  assert.equal(x.calls[0].job,x.job.id)
  assert.deepEqual(Object.keys(x.calls[0]).sort(),['action','direction','job'])
  console.log('PASS · Local packaging, optional direction, existing plans, copy, cancellation, navigation, error recovery and double click.')
}
check().catch(err=>{console.error(err);process.exitCode=1})
