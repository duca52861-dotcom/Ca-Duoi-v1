'use strict'
let reviews={pairs:[],totals:{}}, activePair='', draftRating={}, draftSide='', timestamp=null
const questions={open:'Ba giây đầu cuốn hơn',pace:'Nhịp cắt tự nhiên hơn',picture:'Nhìn rõ chủ thể hơn',text:'Chữ dễ đọc hơn',ending:'Muốn xem tới cuối hơn'}
const choices={A:'A',tie:'Ngang',B:'B'}
const reviewKinds={hands:'Giữ thao tác tay trong khung',punch:'Chỉ đổi chỗ cắt cận',capcut:'Local và CapCut',training:'Trước và sau tinh chỉnh',variant:'Kiểu chữ trên Mac'}
let draftingCapCut=false
const newEditIntro='Dùng video đã xuất, giữ cùng lời và giọng để so phần hình. Những sửa đổi chưa xuất sẽ không đưa vào gói.'
function selectedPair(){return reviews.pairs.find(p=>p.id===activePair)||reviews.pairs[0]}
async function loadReviews(pair=''){
 reviews=await call('comparisons')
 if(!pair&&!db.render&&!batch&&reviews.pending?.length){
    let task=db.render={label:'Đang kiểm tra bản xuất CapCut…',value:1,since:Date.now(),job:''};refreshRunner()
    try{
      for(const row of reviews.pending.slice(0,5)){
        const request=call('compare',{job:row.job,returned:true,returnName:row.returnName||'ban-doi-chieu.mp4'},evt=>{if(evt.event==='progress'){task.value=evt.progress;task.label=evt.label;refreshRunner()}})
        task.request=request.id
        try{const got=await request;pair=got.id}catch(e){if(e.cancelled)break;note(row.title+' · '+e.message)}
      }
      reviews=await call('comparisons')
    }finally{db.render=null;refreshRunner()}
 }
 activePair=pair||reviews.pairs.find(r=>r.type==='capcut'&&!r.voted)?.id||reviews.pairs[0]?.id||''
 draftRating={};draftSide='';timestamp=null;go('review')
}
function setMark(pair,at){
 if(db.page!=='review'||selectedPair()?.id!==pair)return
 timestamp=+at;let holder=$('#rateMoment')
 if(holder)holder.textContent='Mốc vừa dừng '+duration(at)
 $('#rating-area')?.scrollIntoView({block:'nearest',behavior:'smooth'})
}
window.reviewMark=setMark
const ratingLetters=(group,v,readOnly=false)=>`<div class="ratePicks">${Object.entries(choices).map(([code,label])=>`<button type="button" data-act="rate" data-key="${group}" data-code="${code}" class="${v===code?'on':''}" aria-pressed="${v===code}" ${readOnly?'disabled':''}>${label}</button>`).join('')}</div>`
function reviewPage(){
 const a=selectedPair(),s=a?.stats
 const head=`<div class="pageHead"><h1>So sánh A/B</h1><p>Nghe một bên, xem hai bản cùng lúc. A hoặc B để xem riêng, S để xem cả hai. Phím cách dừng hoặc phát cùng lúc. Chốt phiếu mới hiện tên.</p></div>`
 if(!a)return head+empty('Chưa có cặp để chấm','Chọn một video trong Thư viện rồi mở mục So sánh. Bạn có thể đổi kiểu chữ trên máy hoặc chọn MP4 đã xuất từ CapCut.','layers','<button class="solid" data-page="library">Chọn video</button>')
 const vote=a.vote||{},winner=vote.choice,scored=a.voted
 const menu=reviews.pairs.map(p=>`<button data-act="switchPair" data-id="${p.id}" class="pairItem ${p.id===a.id?'active':''}"><span class="pairIcon">${icon(p.voted?'check':'layers',16)}</span><span><b>${esc(p.title)}</b><small>${esc(p.name)} · ${duration(p.stats.duration)}</small></span></button>`).join('')
 const countByItem=v=>Object.keys(questions).filter(k=>v.criteria?.[k]).map(k=>`<div class="scoreItem"><span>${esc(questions[k])}</span><small>${Object.entries(v.criteria[k]).map(([t,n])=>esc(t)+' · '+n).join(' / ')}</small></div>`).join('')
 const summarize=(name,v)=>`<div class="summaryGroup"><strong>${esc(name)}</strong><p class="tips">${v.count} cặp · ${v.projects} dự án · ${v.sources} bộ tư liệu</p>${Object.entries(v.wins).map(([lab,n])=>`<div class="row"><span>${esc(lab)}</span><b>${n}</b></div>`).join('')}${v.ties?`<div class="row"><span>Ngang nhau</span><b>${v.ties}</b></div>`:''}${countByItem(v)}</div>`
 const metrics=Object.entries(reviews.totals).filter(([k,v])=>v.count).map(([k,v])=>k==='capcut'&&v.byScope?Object.entries(v.byScope).map(([topic,val])=>summarize('Local và CapCut · '+topic,val)).join(''):summarize(reviewKinds[k],v)).join('')
 const lab=scored?`<div class="identity"><span><b>A</b>${esc(a.labels.A)}</span><span><b>B</b>${esc(a.labels.B)}</span></div>`:''
 const explanation=a.type==='hands'?'Cùng lời đọc, thời điểm và tư liệu. So xem tay và vật đang cầm có bị cắt mất, hoặc hình có quá nhỏ không.':a.type==='punch'?'Hai bản CapCut có cùng lời, chữ và tiếng. Chỉ khác ba đoạn cắt cận.':a.scope==='Chữ'?'So độ rõ, vị trí và nhịp chữ trên cùng cảnh.':a.scope==='Chữ và hình'?'So nhịp cắt cận, tiêu đề và phụ đề. Để ý hình có giúp bạn theo kịp lời kể không.':a.type==='training'?'So cách cân khung gốc với gợi ý từ Qwen đã học. Cùng mốc cắt, lời đọc và nhạc.':a.type==='capcut'?'Một bản dựng trên máy và một bản kết hợp CapCut.':'Hai cách đặt tiêu đề và phụ đề trên cùng cảnh.'
 const timing=s.aligned?`Tiếng khớp ở ${s.audioMatches}/${s.audioSamples} mẫu · lệch tối đa ${fmt(s.maxDelayMs)} ms`:'Hai bản có tiếng hoặc thời lượng khác nhau. Nên chấm tổng thể.'
 const pics=s.sameShots?'Hình trung tâm tương đồng ở các mốc đã kiểm tra.':'Cách lấy khung hoặc thứ tự hình có thay đổi.'
 return head+`<div class="reviewGrid"><div class="stack">
  <div class="panel box stack reviewDetail">
    <div class="row"><span class="tag">${esc(a.name)}</span><span class="muted">${when(a.at)}</span></div>
    <div><h2>${esc(a.title)}</h2><p class="sub">${esc(explanation)}</p></div>
    <button class="duoScreen" data-act="pairPlay" aria-label="Xem song song hai bản"><span class="duoCell">A</span><span class="duoCell">B</span><span class="playDuo">${icon('play',20)} Xem song song · ${duration(s.duration)}</span></button>
    ${lab}<div class="hint ${s.aligned?'':'warn'}">${esc(timing)}<br>${esc(pics)}</div>
    ${scored?`<p class="sub">${esc(a.audit)}</p>`:''}
  </div>
  <div class="panel box stack" id="rating-area">
    <div class="row"><h3>${scored?'Phiếu đã chấm':'Bạn thích bản nào hơn?'}</h3><span class="muted" id="rateMoment"></span></div>
    <div class="rateRow verdict"><b>Chọn tổng thể</b>${ratingLetters('choice',winner||draftSide,scored)}</div>
    <p class="tips">Có thể chấm thêm từng mục. Một phiếu chỉ tính một lần.</p>
    ${Object.entries(questions).map(([id,label])=>`<div class="rateRow"><span>${esc(label)}</span>${ratingLetters(id,(vote.ratings||draftRating)[id],scored)}</div>`).join('')}
    ${scored?`<div class="hint">${winner==='tie'?'Hai bản ngang nhau':`Bạn chọn ${winner} · ${esc(a.labels[winner])}`}${vote.note?'<p>'+esc(vote.note)+'</p>':''}${vote.learn?'<p>Đã tính lựa chọn kiểu chữ cho các video cùng nhóm.</p>':''}</div>
       <div class="actions">${winner!=='tie'?btn('showVote','Lấy bản đã chọn','folder','solid'):''}${btn('pairLesson','Dạy cách kể','file','ghost')}${btn('unvote','Bỏ phiếu cũ','','quiet')}</div>`:
      `<label class="input">Ghi chú riêng<textarea id="ratingNote" rows="2" maxlength="288" placeholder="Ví dụ, giữ câu cuối lâu hơn để đọc hết…"></textarea></label>
       ${a.type==='variant'?'<label class="row check">Dùng kiểu chữ mình thích khi tự chọn cho nhóm này<input id="applyTaste" type="checkbox"></label>':'<p class="tips">Phiếu này lưu trên Mac. App không tự gửi tư liệu đi hay huấn luyện lại từ ghi chú.</p>'}
       <div class="row">${btn('vote','Chốt và xem tên','check','solid big')}${btn('pairPlay','Xem lại','play','ghost')}</div>`}
  </div></div>
  <aside class="stack"><div class="panel box stack"><div class="row"><h3>Các cặp · ${reviews.pairs.length}</h3>${iconbutton('reloadPairs','refresh','Tải lại')}</div><div class="pairMenu">${menu}</div>
   ${scored?btn('sourceJob','Bản gốc và tư liệu','film','ghost'):''}</div>
   <div class="panel box stack"><h3>Kết quả của bạn</h3>${metrics||'<p class="sub">Chưa có phiếu. Tốc độ dựng và độ khớp tiếng không quyết định bên thắng.</p>'}<p class="tips">Nhiều bản dùng cùng bộ tư liệu vẫn chỉ là một nguồn thử. Nên chấm thêm chủ đề khác trước khi chọn cách dựng mặc định.</p></div>
  </aside></div>`
}
function transferPage(d){
 if(!d.video)return '<p>Hãy xuất MP4 để tạo cặp.</p>'
 return `<div class="stack"><h3>Thử hai cách dựng</h3>
 ${(d.comparisons||[]).map(p=>`<button class="pairItem active" data-act="switchPair" data-id="${p.id}"><span class="pairIcon">${icon('layers',17)}</span><span><b>${esc(p.name)}</b><small>${duration(p.stats.duration)} · ${p.voted?'Đã chấm':'Chưa chấm'}</small></span></button>`).join('')}
 <div class="sourceBox stack"><strong>Local và CapCut</strong><p class="sub">${esc(newEditIntro)}</p>
 ${d.kind==='threads'?'':`<label class="row check"><span>${d.accents?.length?'Dùng '+d.accents.length+' chỗ nhấn Qwen đã chọn':'Để Qwen chọn chỗ cắt cận'}</span><input id="bridgeAccents" type="checkbox" ${d.accents?.length?'checked':''}></label>
 ${d.accents?.length?`<details class="proofInfo"><summary>Xem các mốc nhấn hình</summary>${d.accents.map(v=>`<p class="tips"><b>${(v.startMs/1000).toLocaleString('vi-VN',{maximumFractionDigits:2})} giây · ${v.kind==='CAN'?'Cận cảnh':'Xem lại hình'}</b> ${esc(v.reason)}</p>`).join('')}</details>`:'<p class="tips">Bỏ chọn để so riêng chữ. Nếu bật, Qwen 35B sẽ tìm lúc lấy cận hoặc nhắc lại cảnh trên Mac.</p>'}`}
 <div class="actions">${btn('bridgeDraft','Soạn yêu cầu CapCut','out','solid')}${d.packed?btn('showPack','Mở gói','folder','ghost'):btn('pack','Tạo gói tách lớp','layers','ghost')}${d.packed?btn('bridgeCopy','Chép lệnh cho Codex','copy','ghost'):''}</div>
 <p class="tips">Ứng dụng tự tách lớp nếu cần và mở bản nháp trong Codex. Khi bạn gửi lệnh, plugin mới nhận yêu cầu tải video có tiếng và dữ liệu dựng lên CapCut.</p>
 <p class="tips">Sau khi xuất, mở So sánh A/B để tự ghép các bản có tên ghi trong lệnh. Với tên khác, chọn tệp bên dưới.</p>
 ${btn('importPair','Chọn bản xuất từ CapCut','upload','ghost')}
 <p class="tips">Hỗ trợ MP4, MOV và M4V dọc. Bản gốc luôn được giữ.</p></div>
 ${d.kind==='threads'?'<div class="hint">Thẻ và tên mục có sẵn trong hình. Nếu dựng lại trong CapCut, hãy giữ chữ gốc.</div>':`
 <div class="sourceBox stack"><strong>So sánh ngay trên Mac</strong><p class="sub">Không tổng hợp lại giọng. Hai bản giữ nguyên câu kể và độ dài.</p>
 <div class="row"><label class="input">Kiểu chữ thứ hai<select id="alternateStyle">${Object.entries(styleNames).filter(([k])=>k!=='auto'&&k!==(d.look?.style||d.options.style)).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></label>${btn('alternate','Dựng bản đối chiếu','cut','ghost')}</div>
 ${d.canReframe&&d.options.framing==='auto'?btn('trainedPair','So khung trước và sau học','ratio','ghost'):''}
 ${d.handCheck&&d.options.framing==='auto'?btn('handPair','So khung có thao tác tay','ratio','ghost'):''}</div>`}
 </div>`
}
async function renderExtra(action,params,preparing=false){
 if(db.render||batch){note('Máy đang dựng, hãy đợi lượt hiện tại.');return}
 let current=db.render={label:'Đang chuẩn bị cặp video…',value:1,since:Date.now(),job:''};refreshRunner()
 const task=call(action,{job:db.job.id,...params},ev=>{if(current===db.render&&ev.event==='progress'){current.label=ev.label;current.value=Math.max(current.value,ev.progress);refreshRunner()}})
 current.request=task.id
 try{
    const res=await task
    if(preparing&&current.stopping)return
    if(action==='pack'||action==='direction'){
      const same=db.job?.id===res.id
      if(same){
         if(action==='pack')db.job.packed=true
         else db.job.accents=res.events
      }
      if(!preparing&&same&&db.page==='detail'&&db.view==='review'){
        const selected=$('#bridgeAccents')?.checked
        saveEdits();go('detail',false)
        if($('#bridgeAccents')&&selected!=null)$('#bridgeAccents').checked=selected
        if(action==='pack'){note('Đã tách lớp trên máy.');await call('showPack',{job:res.id})}
        else note('Đã lưu '+res.events.length+' chỗ nhấn trên Mac.')
      }
      return res
    }else await loadReviews(res.id)
 }finally{db.render=null;refreshRunner()}
}
async function reviewAction(a,el){
 const p=selectedPair(),d=db.job
 const bind=p?{job:p.job,pair:p.id}:{}
 switch(a){
 case 'reloadPairs':return loadReviews(activePair)
 case 'sourceJob':await detail(p.job);db.view='review';return go('detail')
 case 'switchPair':return loadReviews(el.dataset.id)
 case 'showPack':return call('showPack',{job:d.id})
 case 'pack':saveEdits();return renderExtra('pack',{})
 case 'bridgeDraft':
 case 'bridgeCopy':{
   if(el.disabled||draftingCapCut)return
   if(db.render||batch){note('Máy đang dựng, hãy đợi lượt hiện tại.');return}
   const copy=a==='bridgeCopy', direction=d.kind!=='threads'&&!!$('#bridgeAccents')?.checked
   const here=()=>db.page==='detail'&&db.view==='review'&&db.job===d&&el.isConnected!==false
   let changed=false
   draftingCapCut=true;el.disabled=true;saveEdits()
   const tick=$('#bridgeAccents')
   if(tick)tick.disabled=true
   try{
      if(!d.packed){
         const packed=await renderExtra('pack',{},true)
         if(!packed||packed.id!==d.id||!here())return
         changed=true
      }
      if(direction&&!d.accents?.length){
         let data
         try{data=await renderExtra('direction',{},true)}
         catch(e){
            if(!here()||e.cancelled)return
            throw new Error(e.message+' Bỏ chọn phần nhấn hình để so riêng chữ.')
         }
         if(!data||data.id!==d.id||!data.events?.length||!here())return
         changed=true
      }
      if(!here())return
      const result=await call(copy?'capCutCopy':'capCutDraft',{job:d.id,direction})
      note((copy?'Đã chép lệnh. Dán vào Codex khi muốn dùng CapCut.':'Đã mở bản nháp trong Codex. Hãy đọc lại trước khi gửi.')+(result.returnName?' Tệp nhận về là '+result.returnName+'.':''),5800)
   }finally{
      draftingCapCut=false;el.disabled=false
      if(tick)tick.disabled=false
      if(changed&&here()){
        saveEdits();go('detail',false)
        if($('#bridgeAccents'))$('#bridgeAccents').checked=direction&&(d.accents?.length||0)>0
      }
   }
   return
 }
 case 'importPair':{const files=await call('pick',{kind:'review'});if(files.length)return renderExtra('compare',{files});return}
 case 'alternate':return renderExtra('alternative',{mode:'variant',style:$('#alternateStyle')?.value})
 case 'handPair':return renderExtra('alternative',{mode:'hands'})
 case 'trainedPair':return renderExtra('alternative',{mode:'training'})
 case 'pairPlay':return call('pairPlay',{...bind,seconds:p.stats.duration})
 case 'rate':{let {key,code}=el.dataset;if(key==='choice')draftSide=code;else draftRating[key]=code
   el.closest('.ratePicks').querySelectorAll('button').forEach(q=>{q.classList.toggle('on',q===el);q.setAttribute('aria-pressed',String(q===el))});return}
 case 'vote':{
   if(!draftSide){note('Chọn A, B hoặc Ngang ở dòng tổng thể.');return}
   let message=$('#ratingNote').value.trim();if(message&&timestamp!=null)message='['+duration(timestamp)+'] '+message
   await call('vote',{...bind,ratings:draftRating,choice:draftSide,note:message,learn:!!$('#applyTaste')?.checked})
   await loadReviews(p.id);return
 }
 case 'unvote':await call('unvote',bind);return loadReviews(p.id)
 case 'showVote':return call('showVote',{...bind,pick:p.vote.choice})
 }
}

// This is a read-only comparison of two saved scripts. Unsaved text remains
// exactly as the user left it. Raw model instructions are never rendered.
function storyDifference(job){
 const h=job?.scriptHistory
 if(!h)return
 const kinds={same:'Giữ nguyên',wording:'Đổi lời',moved:'Đổi cảnh',added:'Chỉ có ở bản lưu',removed:'Chỉ có ở bản AI'}
 const stamp=x=>{
    let track=h.multi?' · Nguồn '+x.asset:''
    let t=x.at===null?'':' · '+duration(x.at)
    return 'Câu '+x.seq+track+t
 }
 const cell=(x,right)=>!x?'<div class="difMissing">Không có câu tương ứng</div>':
    '<div><small>'+esc(stamp(x))+'</small><p class="selectable">'+esc(x.text)+'</p>'+
    (right?btn('storyJump','Đến câu '+x.seq,'arrow','link',dataId(x.seq)):'')+'</div>'
 const rows=h.rows.map(r=>'<article class="difUnit"><b>'+kinds[r.kind]+'</b><div class="difCols">'+
   cell(r.before,false)+cell(r.after,true)+'</div></article>').join('')
 const count=Object.entries(kinds).filter(([k])=>h.counts[k]).map(([k,title])=>'<span>'+esc(title)+' <b>'+h.counts[k]+'</b></span>').join('')
 const warn=h.flagged?'<p class="hint warn">Lời AI từng bị đánh dấu cần kiểm tra. Những câu này chỉ dùng để đối chiếu.</p>':''
 const intro='Ứng dụng ghép các câu trùng nguyên văn, rồi ghép theo cùng mốc hình gốc. Bản lưu chưa tính phần bạn đang gõ.'+(h.reordered?' Có câu đã đổi thứ tự.':'')
 modal('So lời AI và bản lưu','<div class="draftCompare"><p class="sub">'+intro+'</p><div class="difCount">'+count+'</div>'+warn+
    '<div class="difCols difHead"><div><small>AI đề xuất</small><strong class="selectable">'+esc(h.beforeTitle)+'</strong></div>'+
    '<div><small>'+(job.guided?'Bản lưu có biên tập':'Bản đã lưu')+'</small><strong class="selectable">'+esc(h.afterTitle)+'</strong></div></div>'+
    rows+'<div class="dialogfoot">'+btn('close','Đóng đối chiếu','','solid')+'</div></div>')
}
