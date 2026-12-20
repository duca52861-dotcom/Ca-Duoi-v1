'use strict'
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s))
const paths={
 compass:'<circle cx="12" cy="12" r="9"/><path d="m16 8-2.5 5.5L8 16l2.5-5.5Z"/>',
 cut:'<path d="m9.5 9 10-6m-10 12 10 6M10 8l4 2.5M9 16l4-3m3-1.5 4-3"/><circle cx="6" cy="6.5" r="3"/><circle cx="6" cy="17.5" r="3"/>',
 library:'<rect x="3" y="4" width="5" height="16" rx="1"/><path d="M12 4v16M16 5l4 14"/>',
 sliders:'<path d="M4 6h8m4 0h4M4 12h2m4 0h10M4 18h11m4 0h1"/><circle cx="14" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
 folder:'<path d="M3 7V5a1 1 0 0 1 1-1h6l2 3h8a1 1 0 0 1 1 1v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7ZM3 10h18"/>',
 help:'<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 0 1 6 0c0 2-3 2-3 4M12 17h.01"/>',
 arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>',back:'<path d="M20 12H4m6-6-6 6 6 6"/>',down:'<path d="m6 9 6 6 6-6"/>',
 play:'<path fill="currentColor" stroke="none" d="M7 4.8Q7 3 8.6 4L20 11q1.5 1 0 2L8.6 20Q7 21 7 19.2Z"/>',
 spark:'<path d="m10.5 3 1.8 5.7 5.7 1.8-5.7 1.8-1.8 5.7-1.8-5.7L3 10.5l5.7-1.8ZM18.5 2v4M16.5 4h4M19 15v6M16 18h6"/>',
 layers:'<path d="m12 3 9 4.5-9 4.5-9-4.5L12 3ZM3 12l9 4.5 9-4.5M3 16.5l9 4.5 9-4.5"/>',
 mic:'<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3m-3 0h6"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 ratio:'<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
 refresh:'<path d="M20 10a8.5 8.5 0 0 0-15-3l-2 3m0-5v5h5M4 14a8.5 8.5 0 0 0 15 3l2-3m0 5v-5h-5"/>',
 search:'<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>',
 film:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16m10-16v16M3 9h4m10 0h4M3 15h4m10 0h4M7 12h10"/>',
 ocean:'<path d="M2 6q3-3 6 0t6 0 6 0M2 12q3-3 6 0t6 0 6 0M2 18q3-3 6 0t6 0 6 0"/>',
 wild:'<path d="M4 12c5-7 10-7 16-1q1 1 0 2c-6 6-11 6-16-1ZM7 9 3 7v10l4-2m9-4h.01M10 7l3-3 3 4"/>',
 food:'<path d="M4 3v5a3 3 0 0 0 6 0V3M7 3v18M19 3c-3 0-5 5-5 10h5M19 3v18"/>',
 anime:'<path d="m12 2 2.7 6.5L22 10l-5.3 4.6.8 7L12 18l-5.5 3.6.8-7L2 10l7.3-1.5Z"/>',
 comic:'<path d="M12 6Q7 3 3 5v14q4-2 9 1 5-3 9-1V5q-4-2-9 1Zm0 0v14"/>',
 threads:'<path d="M20 8C18 2 7 1 4 7c-2 5-1 13 6 14 7 1 11-5 8-9-2-3-10-3-10 1s6 4 7-1c1-5-3-7-6-4"/>',
 vn:'<path d="m3 17 6-6 4 4 8-9M15 6h6v6"/>',
 upload:'<path d="M12 16V3M7 8l5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
 close:'<path d="M6 6l12 12M6 18 18 6"/>',check:'<path d="m4 12 5 5L20 6"/>',
 out:'<path d="M14 4h6v6M20 4 10 14M9 5H5a1 1 0 0 0-1 1v13a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-5"/>',
 more:'<path d="M5 12h.1M12 12h.1M19 12h.1" stroke-width="3.5"/>',
 copy:'<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
 file:'<path d="M6 3h8l5 5v13H6ZM14 3v6h5M9 13h7m-7 4h5"/>',edit:'<path d="M4 20l4-1L21 6l-3-3L5 16l-1 4ZM15 6l3 3"/>',
 audio:'<path d="M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4"/>',
 stop:'<rect x="5" y="5" width="14" height="14" rx="2" fill="currentColor"/>',
 monitor:'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 17v3m-5 0h10"/>'
}
function icon(n,z=18,c=''){return `<svg width="${z}" height="${z}" class="${c}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[n]||paths.layers}</svg>`}
$$('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon,19))
const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
const fmt=(x)=>Number.isFinite(+x)?(+x).toLocaleString('vi-VN'):''
const when=(v,day=true)=>{if(!v)return '';const d=new Date(v);if(isNaN(+d))return '';return d.toLocaleString('vi-VN',day?{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'}:{hour:'2-digit',minute:'2-digit'})}
const duration=n=>`${Math.floor(n/60)}:${String(Math.floor(n)%60).padStart(2,'0')}`
const size=n=>n>=1e9?`${(n/1e9).toFixed(1)} GB`:`${Math.round(n/1e6)} MB`
const last=x=>String(x||'').split('/').pop()
const labels={mixed:'Tất cả',film:'Phim',anime:'Anime',ocean:'Biển sâu',food:'Ẩm thực',wild:'Động vật',threads:'Threads',vn:'Việt Nam',comic:'Truyện tranh',search:'Theo từ khóa',local:'Trên máy'}
const titles={review:'So sánh A/B',radar:'Bắt xu hướng',local:'Dựng từ nguồn',library:'Thư viện',settings:'Thiết lập',detail:'Chi tiết bản dựng'}
const styleNames={auto:'Tự chọn',yellow:'Vàng',clean:'Trắng',cinema:'Điện ảnh',comic:'Truyện'}
const defaults={useLessons:true,storyMode:'auto',rhythm:'auto',guides:true,coach:true,seconds:75,voice:'Trúc Ly',speed:1.04,music:true,transcribe:true,channel:'',order:'balanced',count:4,style:'auto',framing:'auto',writer:'auto',motionOnly:false,requireReplies:false,original:false}
const db={page:'radar',filter:'mixed',feeds:[],snapshot:{},opts:{...defaults},mode:'story',inbox:{files:[],topic:'',focus:'',url:'',background:'',subtitle:'',kind:'public'},voices:[],token:false,settings:null,list:[],job:null,render:null,scan:false,scanError:'',libFilter:'all',libPage:0,libTerm:'',view:'story',key:'',nshow:12,voiceIndex:-1,editing:false}
let batch=null
const pending=new Map()
let seq=1,noticeTimer,activeSound
function call(action,args={},onprogress){
 const request='cd-'+seq++
 let task=new Promise((resolve,reject)=>{
   pending.set(request,{resolve,reject,onprogress})
   try{window.webkit.messageHandlers.caDuoi.postMessage({action,...args,request})}catch(e){pending.delete(request);reject(e)}
 })
 task.id=request;return task
}
window.receive=function(msg){
 const p=pending.get(msg.request);if(!p)return
 if(['result','error','cancelled'].includes(msg.event)){
   pending.delete(msg.request)
   if(msg.event==='result')p.resolve(msg.data)
   else{const err=new Error(msg.event==='cancelled'?'Đã dừng lượt dựng.':msg.message);err.cancelled=msg.event==='cancelled';p.reject(err)}
 }else p.onprogress?.(msg)
}
function note(text,wait=3700){let el=$('#notice');el.textContent=text;el.hidden=false;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>el.hidden=true,wait)}
function btn(act,text,ico='',cls='ghost',data=''){return `<button class="${cls}" data-act="${act}" ${data}>${ico?icon(ico,cls.includes('big')?20:16):''}${esc(text)}</button>`}
function iconbutton(act,ic,hint,data=''){return `<button class="iconbtn" data-act="${act}" aria-label="${esc(hint)}" title="${esc(hint)}" ${data}>${icon(ic,17)}</button>`}
function dataId(x){return `data-id="${esc(x)}"`}
function dataKey(x){return `data-key="${esc(x)}"`}
function empty(title,body,ic='folder',action=''){return `<div class="empty panel"><i class="big">${icon(ic,29)}</i><h3>${esc(title)}</h3><p>${esc(body)}</p>${action}</div>`}
function modal(title,body){
 const d=$('#dialog');d.innerHTML=`<div class="dialoghead"><h2>${esc(title)}</h2>${iconbutton('close','close','Đóng')}</div><div class="dialogbody">${body}</div>`
 if(!d.open)d.showModal();d.scrollTop=0
}
function closeDialog(){const d=$('#dialog');if(d.open)d.close();d.innerHTML='';activeSound?.pause()}
function showError(e,jobId=''){
 modal(e.cancelled?'Đã dừng':'Chưa thể hoàn tất',`<div class="hint ${e.cancelled?'':'error'} selectable">${esc(e.message)}</div><div class="dialogfoot">${jobId?btn('show','Xem thư mục','folder','ghost',dataId(jobId)):''}${btn('close','Đã hiểu','','solid')}</div>`)
}
function optsSelect(name,items,x){
 return `<select data-opt="${name}">${Object.entries(items).map(([v,t])=>`<option value="${esc(v)}" ${String(x)===String(v)?'selected':''}>${esc(t)}</option>`).join('')}</select>`
}
const chk=(k,t,o)=>`<label class="row check">${t}<input type="checkbox" data-opt="${k}" ${o[k]?'checked':''}></label>`
function rhythmOptions(o){
 const rows=(db.settings?.rhythms||[]).filter(v=>v.layout!=='cards')
 const list=Object.fromEntries(rows.map(v=>[v.id,v.name+' · '+String(v.pace).replace('.',',')+' giây']))
 return `<label class="input">Nhịp từ video mẫu${optsSelect('rhythm',{auto:'Theo nội dung',...list},o.rhythm||'auto')}<span>Ước tính theo chuyển cảnh và giọng đọc. Chọn kiểu phụ đề Tự chọn để lấy màu từ mẫu.</span></label>`
}
function refInfo(q){
 const count=q.panels?.samples||0
 const hits=q.layout==='cards'?q.panels?.cards:q.style==='yellow'?q.panels?.yellow:q.style==='clean'?q.panels?.white:0
 return q.layout==='cards'?'Nhận diện thẻ ở '+hits+'/'+count+' hình. Mở Dựng từ nguồn → Threads để dùng bố cục thẻ.':(q.median?Number(q.changes)+' lần hình đổi rõ, trung vị '+Number(q.median).toLocaleString('vi-VN')+' giây.':'Ít lần đổi hình. Giữ nhịp theo lời.')+' '+(hits?'Nền '+(q.style==='yellow'?'vàng':'trắng')+' ở '+hits+'/'+count+' hình.':'Chưa thấy dải màu ổn định.')+(q.pace<2?' Khi dựng sẽ chừa thời gian đọc.':'')
}
async function studyVideo(){
 if(db.render||batch)return note('Đợi lượt đang chạy hoàn tất trước khi đo mẫu.')
 const files=await call('pick',{kind:'reference'});if(!files.length)return
 const pending=inputOpts($('#main'),db.opts)
 let busy=db.render={label:'Đang đo video mẫu',value:1,since:Date.now(),job:''};refreshRunner()
 const task=call('study',{files},e=>{if(e.event==='progress'&&db.render===busy){busy.label=e.label;busy.value=e.progress;refreshRunner()}});busy.request=task.id
 try{
  const result=await task
  const q=result.measured
  db.settings.rhythms=result.profiles
  if(db.page==='settings'){
   const old=db.opts;db.opts=pending;go('settings',false);db.opts=old
   modal('Đã đo video mẫu',`<div class="stack"><h3>${esc(q.name)}</h3><p>${esc(refInfo(q))}</p><div class="hint">Chỉ lưu thông số và tên mẫu trên máy. Tệp gốc được giữ nguyên.</div>${q.layout==='cards'?'':btn('useRef','Chọn cho lần dựng sau','check','solid',dataKey(q.id))}${btn('close','Đóng','','quiet')}</div>`)
  }else note('Đã đo xong. Xem nhịp mẫu trong Thiết lập.')
 }finally{db.render=null;refreshRunner()}
}
function options(o=db.opts,thread=false){
 const voiceItems=Object.fromEntries((db.voices.length?db.voices:[o.voice]).map(x=>[x,x]))
 return `<div class="stack options" data-options>
  <div class="row"><h3>Nhịp dựng và giọng đọc</h3>${btn('listen','Nghe thử','audio','link')}</div>
  <div class="pair"><label class="input">Giọng kể${optsSelect('voice',voiceItems,o.voice)}</label><label class="input">${thread?'Số ý kiến tối đa':'Độ dài dự kiến'}${thread?optsSelect('count',Object.fromEntries(Array.from({length:8},(_,n)=>[n+1,(n+1)+' ý'])),o.count):optsSelect('seconds',{60:'1 phút',75:'1 phút 15',90:'1 phút 30',120:'2 phút',150:'2 phút 30',165:'2 phút 45'},o.seconds)}</label></div>
  <label class="input">Tốc độ đọc<div class="range"><input type="range" min="0.85" max="1.3" step="0.01" data-opt="speed" value="${o.speed}"><span>${Number(o.speed).toFixed(2)}×</span></div></label>
  ${thread?`<label class="input">Chọn bình luận${optsSelect('order',{balanced:'AI chọn ý đa dạng',likes:'Ưu tiên nhiều tim',source:'Theo thứ tự nguồn'},o.order)}<span>Thứ tự theo tim cần có số tim trên ảnh hoặc trong JSON. Độ dài tùy vào thẻ đã chọn.</span></label>`:`<div class="input">Kiểu phụ đề<div class="styleChoices">${Object.entries(styleNames).map(([k,v])=>`<button data-act="style" ${dataKey(k)} class="${o.style===k?'active':''}"><span class="chipart ${k}">${k==='auto'?icon('spark',21):'<b>Aa</b>'}</span>${v}</button>`).join('')}</div></div>
  <label class="input">Khung hình${optsSelect('framing',{auto:'Tự cân theo cảnh',fit:'Giữ trọn hình',fill:'Phủ đầy khung dọc'},o.framing)}</label>`}
  ${thread&&db.page==='radar'?chk('requireReplies','Khi tự chọn, chỉ dựng bài đọc được phản hồi thật qua Meta',o):''}
  ${!thread&&((db.page==='local'&&db.mode==='story')||db.page==='settings')?`<label class="input">Cách kể với clip trên máy${optsSelect('storyMode',{auto:'Tự chọn theo tư liệu',sequence:'Theo diễn biến',summary:'Tóm tắt và bình luận'},o.storyMode||'auto')}<span>Với một video, Qwen 35B chọn mốc gốc theo thứ tự và đối chiếu lại. Có thể rút ngắn khi ít cảnh.</span></label>`:''}
  ${thread?'':rhythmOptions(o)}
  ${chk('music','Nhạc nền nhẹ',o)}
  ${chk('useLessons','Áp dụng cách kể đã lưu cho kênh',o)}
  ${thread?'':chk('guides','Cho phép lời biên tập khớp với tác phẩm hoặc diễn biến',o)}
  ${thread?'':chk('coach','Dùng Qwen 4B đã học để gợi ý khung hình',o)}
  ${!thread&&(db.page==='radar'||db.page==='settings')?chk('motionOnly','Chỉ tìm video, bỏ qua ảnh kho',o):''}
  ${!thread&&(db.page==='radar'||db.page==='settings')?chk('original','Ưu tiên clip gốc từ Internet Archive, tối đa 1 GB',o):''}
  ${thread?'':chk('transcribe','Đọc lời thoại bằng Whisper',o)}
  <label class="input">Tên kênh <small class="muted">· tùy chọn</small><input data-opt="channel" maxlength="32" placeholder="Ví dụ  Chuyện dưới biển" value="${esc(o.channel)}"></label>
  </div>`
}
const inputOpts=(root,orig=db.opts)=>{
 const o={...orig};if(!root)return o
 root.querySelectorAll('[data-opt]').forEach(n=>o[n.dataset.opt]=n.type==='checkbox'?n.checked:['count','speed','seconds'].includes(n.dataset.opt)?Number(n.value):n.value)
 if(root.querySelector('.styleChoices .active'))o.style=root.querySelector('.styleChoices .active').dataset.key
 return o
}
function refreshSide(){
 const ready=db.settings?.checks||{}
 let essential=Object.entries(ready).filter(([k])=>!['Bộ viết Qwen 35B','Qwen 9B','Whisper Turbo','So khớp hình SigLIP 2'].includes(k))
 let missing=essential.filter(([k,v])=>!v)
 $('#modelstatus').textContent=missing.length?'Cần kiểm tra':'AI trên máy'
 $('.liveDot').classList.toggle('bad',!!missing.length)
 $('#modeldetail').textContent=missing.length?missing.map(x=>x[0]).join(', '):(db.opts.writer==='auto'?'Ưu tiên SSD  ·  VieNeu':'Qwen  ·  VieNeu  ·  Whisper')
 const docs=db.list.filter(x=>x.script||x.video)
 $('#libcount').textContent=docs.length||''
 $('#sideRecent').innerHTML=docs.length?`<div class="kicker section">GẦN ĐÂY</div>${docs.slice(0,3).map(x=>`<button class="recent" data-act="detail" ${dataId(x.id)}>${x.cover?`<img src="${x.cover}" alt="">`:`<i class="kindicon placeholder">${icon('file',15)}</i>`}<div><span>${esc(x.title)}</span><small>${x.video?duration(x.seconds):'Kịch bản'} · ${when(x.date,false)}</small></div></button>`).join('')}`:''
}
function configLine(){
 let o=db.opts,thread=db.filter==='threads'
 return `<div class="configLine">${icon('ratio',16)} 9∶16 <span class="dot"></span> 1080p <span class="dot"></span> ${icon('clock',15)} ${thread?'Theo lời đọc':o.seconds+' giây'} <span class="dot"></span> ${icon('mic',15)} ${esc(o.voice)} <span class="dot"></span> ${thread?'Thẻ nổi':styleNames[o.style]} ${btn('options','Tùy chỉnh','sliders','link')}</div>`
}
function go(page,top=true){
 if(db.page==='local')capture()
 if(db.page==='detail'&&page!=='detail')saveEdits()
 db.page=page
 $('#crumb').innerHTML=page==='detail'?`<button class="link" data-page="library">${icon('back',16)} Thư viện</button> <span class="muted"> / </span> <strong>Bản dựng</strong>`:`<strong>${titles[page]}</strong>`
 $('#sideRecent').hidden=page==='review'
 $$('.side [data-page]').forEach(b=>b.classList.toggle('selected',b.dataset.page===(page==='detail'?'library':page)))
 $('#main').innerHTML=({radar:radarPage,local:localPage,settings:settingsPage,review:reviewPage,library:libraryPage,detail:detailPage})[page]()
 if(top)$('#scroll').scrollTop=0
}
function dashboardData(){
 let rows=db.feeds.filter(v=>db.filter==='mixed'||v.kind===db.filter)
 return rows
}
function radarPage(){
 let src=db.filter,thread=src==='threads'
 const text=src==='mixed'?'Từ xu hướng đến video':({threads:'Kể chuyện từ Threads',comic:'Từ trang truyện đến video',film:'Chọn phim, kể một chuyện',anime:'Bình anime bằng giọng Việt',ocean:'Chuyện dưới đáy biển',vn:'Bám sát chủ đề Việt Nam',food:'Kể chuyện qua món ăn',wild:'Khám phá thế giới động vật'})[src]
 return `<section class="hero"><div><div class="kicker">${icon('spark',15)} DỰNG TỰ ĐỘNG</div>
 <h1>${text}</h1><p>${thread?'Chọn bài, tìm ý đáng bàn và dựng thẻ có giọng đọc. Bản bình luận riêng luôn được ghi rõ.':src==='comic'?'Chọn một tập truyện mở, tải tranh, tách khung rồi kể lại bằng giọng Việt.':'Cá Đuối chọn chủ đề, tìm tư liệu, viết lời kể và dựng video dọc ngay trên Mac.'}</p>
 <div class="actions">${btn('auto',src==='mixed'?'Tự làm một video':'Tự chọn và dựng','spark','highlight') }<button class="link" data-act="autoPlan">Duyệt lời trước ${icon('arrow',15)}</button></div></div></section>
 ${configLine()}
 <div class="row groupTitle"><div><h2>Khám phá chủ đề</h2></div><div class="actions"><form class="search" id="topicSearch">${icon('search',17)}<input name="term" aria-label="Từ khóa tìm tư liệu" placeholder="${thread?'Tìm bài Threads':'Tìm tư liệu theo từ khóa'}" value="${esc(db.key)}" maxlength="90"><button title="Tìm kiếm" type="submit">${icon('arrow',16)}</button></form>
 ${btn('startBatch','Dựng loạt','layers','ghost')}${iconbutton('scan','refresh','Cập nhật đề tài')}</div></div>
 <div class="tabs" id="feedTabs">${['mixed','film','anime','threads','food','wild','ocean','comic','vn'].map(k=>`<button data-act="filter" ${dataKey(k)} class="${k===src?'active':''}">${labels[k]}</button>`).join('')}</div>
 ${src==='food'?'<div class="actions takeoff"><span class="muted">Thử cảnh bếp có sẵn nguồn</span>'+['Gói hoành thánh','Mì kéo tay','Bánh trứng đường phố'].map(v=>btn('findExample',v,'search','quiet',dataKey(v))).join('')+'</div>':''}
 ${src==='wild'?'<div class="actions takeoff"><span class="muted">Thử cảnh chuyển động</span>'+['Quăng chài','Diệc bắt cá'].map(v=>btn('findExample',v,'search','quiet',dataKey(v))).join('')+'</div>':''}
 <div id="results">${feedHTML()}</div>`
}
function feedHTML(){
 const rows=dashboardData(),d=db.snapshot
 let head=db.scan?`<div class="statusLine">${icon('refresh',14,'spinning')} Đang cập nhật nguồn công khai…</div>`:d.at?`<div class="statusLine">${icon('clock',14)} Cập nhật ${when(d.at)} · ${rows.length} chủ đề ${db.filter==='comic'?'· Danh mục theo tập':db.filter==='threads'?'· Thứ tự theo nguồn, không suy ra lượt tim':''}</div>`:''
 if(db.filter==='ocean')head+=`<div class="hint" style="margin-bottom:13px">Cảnh quay thám hiểm của NOAA, xếp theo ngày đăng. Gõ tên sinh vật như “bạch tuộc” để tìm thêm.</div>`
 if(db.filter==='anime')head+='<div class="hint" style="margin-bottom:13px">Morevna cho phép chuyển thể theo CC BY-SA 4.0. Kiểm tra ghi công và điều kiện chia sẻ cùng giấy phép. Anime có sẵn trên máy dùng mục Dựng từ nguồn.</div>'
 if(db.filter==='threads')head+=`<div class="row hint" style="margin-bottom:13px"><span>${db.token?'Đã nhập token. Để trống từ khóa để tự chọn hai chủ đề và tìm TOP 7 ngày qua Meta. Thứ hạng bài không phải số tim của bình luận.':'Bài mở có thể chỉ có tiêu đề. Để chọn bình luận thật, dùng ảnh, JSON hoặc quyền Meta.'}</span>${btn('threadsInput','Nhập bài','threads','link')}</div>`
 if(db.scanError)head+=`<div class="hint warn" style="margin-bottom:13px">${esc(db.scanError)}</div>`
 if(db.key&&db.filter!=='threads')head+=`<div class="row banner" style="margin-bottom:14px"><div><strong>${esc(db.key)}</strong><p>Tìm video hoặc ảnh phù hợp trên các kho mở</p></div>${btn('query','Tìm và dựng','search','solid')}</div>`
 if(!rows.length)return head+(db.scan?'<div class="panel">'+('<div class="skeleton"></div>'.repeat(4))+'</div>':empty('Chưa có đề tài phù hợp','Cập nhật danh sách hoặc nhập tên chủ đề để tìm tư liệu.','compass',btn('scan','Tìm chủ đề','refresh','solid')))
 let seen=new Set(db.list.filter(r=>r.video||r.script).map(r=>r.topicId))
 return head+`<div class="panel">${rows.slice(0,db.nshow).map((x,i)=>`<div class="listItem"><span class="ordinal">${String(i+1).padStart(2,'0')}</span><span class="kindicon ${esc(x.kind)}">${icon(x.kind,22)}</span><button class="name" data-act="inspectTopic" ${dataId(x.id)}><strong>${esc(x.title)}</strong><span>${esc(x.source)} <i class="dot"></i> ${esc(x.metric)} ${x.archiveCount?'<span class="tag small">Có clip trong danh mục</span>':''}${x.topicType==='headline'?'<span class="flag">Tiêu đề</span>':''}${seen.has(x.id)?'<span class="tag small">Đã dùng</span>':''}</span></button>
 ${btn('topic','Dựng','play','ghost',dataId(x.id))}${iconbutton('inspectTopic','more','Chi tiết và nguồn',dataId(x.id))}</div>`).join('')}</div>
 ${rows.length>db.nshow?`<div class="row" style="justify-content:center;margin-top:12px">${btn('more','Xem thêm','down','quiet')}</div>`:''}
 <p class="tips" style="margin-top:13px">Mỗi nguồn có thước đo riêng. Danh sách tổng hợp xen kẽ các nguồn. Tư liệu chỉ được tải khi bắt đầu dựng.</p>`
}


function capture(){
 if(db.page!=='local')return
 document.querySelectorAll('#main [data-field]').forEach(el=>db.inbox[el.dataset.field]=el.value)
 if($('#main [data-options]'))db.opts=inputOpts($('#main [data-options]'))
}
function localPage(){
 let v=db.inbox,t=db.mode==='threads',comic=db.mode==='comic',url=t&&v.kind==='public'
 let missing=v.files.length===0
 const dropName=missing? t?'Chọn bản ghi, thư mục ảnh hoặc tệp thảo luận':comic?'Chọn tranh hoặc tệp CBZ':'Chọn video, ảnh hoặc thư mục':v.files.length>1?v.files.length+' tệp đã chọn':last(v.files[0])
 const instructions=t?'Video dọc hiện từng thẻ trắng, thư mục ảnh 00, 01, 01-1, 02… hoặc tệp JSON, TXT.':comic?'Ảnh được xếp theo số trang. Hỗ trợ cả thư mục ảnh và CBZ.':'MP4, MOV, MKV, WebM, JPG, PNG… Chọn nhiều tệp cùng lúc.'
 return `<div class="pageHead"><h1>Kể chuyện từ tư liệu của bạn</h1><p>Chọn nguồn rồi để AI tìm đoạn đáng chú ý, viết lời và ghép cảnh.</p></div>
 <div class="split"><div class="stack">
   <div class="panel box stack"><h3>Nguồn nội dung</h3>
   <div class="segment">${[['story','Phim & clip'],['comic','Truyện tranh'],['threads','Threads']].map(([k,title])=>btn('mode',title,'',k===db.mode?'active':'',dataKey(k))).join('')}</div>
   ${t?`<div class="row"><div class="inline">${btn('threadKind','Dán liên kết','',url?'subtle mini':'quiet mini',dataKey('public'))}${btn('threadKind','Video, ảnh, JSON, TXT','',!url?'subtle mini':'quiet mini',dataKey('file'))}</div>${btn('guide','Mẫu đầu vào','help','link')}</div>`:''}
   ${url?`<label class="input">Đường dẫn bài Threads<input data-field="url" maxlength="900" placeholder="https://www.threads.com/@ten/post/…" value="${esc(v.url)}"></label><div class="hint">App đọc phần chữ công khai và viết lời bình riêng. Muốn dựng đúng từng bình luận, chọn ảnh hoặc JSON có phản hồi.</div>`:
   `<button class="drop" data-act="pick" ${dataKey(t?'threads':comic?'comic':'media')}><i>${icon(missing?'upload':'check',24)}</i><strong style="max-width:100%;overflow-wrap:anywhere">${esc(dropName)}</strong><span>${esc(missing?instructions:'Bấm để thay đổi lựa chọn')}</span></button>`}
   ${t?`<div class="file">${btn('pick','Chọn nền video','film','link',dataKey('background'))}<span>${esc(last(v.background)||'Mặc định · Phố mưa')}</span>${v.background?iconbutton('unpick','close','Bỏ nền',dataKey('background')):''}</div>`:comic?'':`<div class="file">${btn('pick','Thêm phụ đề SRT','file','link',dataKey('subtitle'))}<span>${esc(last(v.subtitle)||'Tùy chọn · video đầu tiên')}</span>${v.subtitle?iconbutton('unpick','close','Bỏ phụ đề',dataKey('subtitle')):''}</div>`}
   <label class="input">Chủ đề <small class="muted">· có thể bỏ trống</small><input data-field="topic" placeholder="${t?'Một chủ đề ngắn cho bài viết':comic?'Tên bộ truyện, tập hoặc nhân vật':'Ví dụ  Vì sao đoạn kết gây bất ngờ?'}" value="${esc(v.topic)}" maxlength="120"></label>
   ${t&&!url?'':`<label class="input">Góc kể <small class="muted">· tùy chọn</small><textarea data-field="focus" rows="3" maxlength="240" placeholder="Nhấn vào chi tiết dễ bỏ lỡ ở đoạn kết. Kể như nói chuyện với bạn bè.">${esc(v.focus)}</textarea></label>`}
   <div class="actions">${btn('localRun','Bắt đầu dựng','spark','solid big')}${btn('localPlan','Duyệt lời trước','file','ghost')}</div>
   </div>
   <p class="tips">Tư liệu trên máy được phân tích cục bộ. Nếu dùng tác phẩm của người khác, hãy kiểm tra quyền sử dụng và bổ sung ghi công trước khi đăng.</p>
 </div><section class="panel box">${options(db.opts,t&&!url)}</section></div>`
}
let shelfRequest=0,shelfTimer
function shelfKey(value){
 return String(value||'').toLocaleLowerCase('vi').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/[^a-z0-9]+/g,' ').trim()
}
function pageRows(){
 const term=shelfKey(db.libTerm),words=term.split(' ').filter(Boolean)
 const matches=db.list.filter(x=>{
   const ok=db.libFilter==='all'||(db.libFilter==='done'?x.video:db.libFilter==='planned'?x.script&&!x.video:!x.video&&!x.script)
   if(!ok||!words.length)return ok
   const key=shelfKey([x.title,x.topicLabel,x.edition,x.source,x.id,labels[x.topicType],labels[x.kind],when(x.date)].join(' '))
   return words.every(w=>key.includes(w))
 })
 const count=matches.length,pages=Math.max(1,Math.ceil(count/20))
 db.libPage=Math.min(pages-1,Math.max(0,db.libPage))
 return {items:matches.slice(db.libPage*20,db.libPage*20+20),count,pages}
}
function pageCards(){
 const {items,count,pages}=pageRows(),page=db.libPage
 const paging=(pages>1?'Bản '+(1+page*20)+'–'+(page*20+items.length)+' trong '+count:count+' bản dựng')
 const nav='<div class="row shelfNav"><span class="sub" role="status">'+paging+'</span><div class="actions">'+(page>0?btn('libPrev','Trước','back','ghost mini'):'')+(page+1<pages?btn('libNext','Tiếp','arrow','ghost mini'):'')+'</div></div>'
 if(!items.length)return !db.list.length?empty('Chưa có bản dựng ở đây','Bắt đầu từ một chủ đề đang được chú ý hoặc chọn tệp bạn đã có.','library',btn('goRadar','Khám phá chủ đề','compass','solid')):empty('Không có bản dựng phù hợp','Thử đổi từ khóa hoặc bỏ bộ lọc.','search',btn('libClear','Xem tất cả','refresh','ghost'))
 return nav+'<div class="library">'+items.map(x=>`<button data-act="detail" ${dataId(x.id)} class="libcard panel"><div class="cover"><i class="shelfThumb" data-cover="${esc(x.id)}">${x.cover?`<img alt="" src="${esc(x.cover)}">`:icon(x.script?'file':'clock',47)}</i>${x.video?'':`<span class="flag">${x.script?'Kịch bản':x.status==='running'?'Đang dựng':x.status==='cancelled'?'Đã dừng':'Cần kiểm tra'}</span>`}${x.video?`<span class="play">${icon('play',16)}</span><span class="time">${duration(x.seconds)}</span>`:''}</div><div class="libtext"><h3 title="${esc(x.title)}">${esc(x.title)}</h3><div class="meta">${esc(labels[x.topicType]||labels[x.kind]||'Video')} · ${when(x.date)}</div></div></button>`).join('')+'</div>'+(pages>1?nav:'')
}
function requestCovers(delay=0){
 clearTimeout(shelfTimer)
 const revision=++shelfRequest
 shelfTimer=setTimeout(async()=>{
  if(db.page!=='library'||revision!==shelfRequest)return
  const names=pageRows().items.filter(x=>!x.cover).map(x=>x.id)
  if(!names.length)return
  try{
   const data=await call('library',{thumbnails:names})
   if(db.page!=='library'||revision!==shelfRequest)return
   for(const target of $$('[data-cover]')){
     const src=data[target.dataset.cover]
     if(typeof src!=='string'||!src.startsWith('data:image/jpeg;base64,'))continue
     const img=document.createElement('img');img.src=src;img.alt='';target.replaceChildren(img)
   }
  }catch(e){if(db.page==='library'&&revision===shelfRequest)note('Chưa tải được ảnh bìa cho trang này.')}
 },delay)
}
function libraryPage(){
 requestCovers()
 return `<div class="row pageHead"><div><h1>Video và kịch bản</h1><p>Giữ riêng từng phiên bản trên máy.</p></div><div class="actions">${db.settings?.gallery?btn('openSamples','Phòng xem mẫu','play','ghost'):''}${btn('reload','Làm mới','refresh','ghost')}</div></div>
 <div class="row shelfTools"><div class="tabs">${Object.entries({all:'Tất cả',done:'Đã xuất',planned:'Chờ duyệt',other:'Chưa hoàn tất'}).map(([k,t])=>btn('libFilter',t,'',db.libFilter===k?'active':'',dataKey(k))).join('')}</div>
 <label class="search">${icon('search',17)}<input type="search" id="shelfSearch" maxlength="100" aria-label="Tìm trong thư viện" placeholder="Tìm video, chủ đề, nguồn…" value="${esc(db.libTerm)}"></label></div>
 <div id="shelfCards">${pageCards()}</div>`
}
function settingsPage(){
 const s=db.settings||{},check=s.checks||{}
 return `<div class="pageHead"><h1>Thiết lập trên Mac</h1><p>Ghi nhớ tùy chọn cho các lượt dựng mới.</p></div>
 <div class="split"><div class="panel box stack">${options()}
 <label class="input">Bộ viết lời${optsSelect('writer',{auto:'Tự chọn · ưu tiên SSD',fast:'Qwen 4B · gọn nhẹ',large:'Qwen 35B · Hebrus trên SSD',quality:'Qwen 9B · khi đủ RAM'},db.opts.writer)}<span>35B đọc trọng số từ SSD, có thể chậm hoặc chuyển về 4B khi thiếu RAM.</span></label>
 <div class="pair"><label class="input">Bình luận Threads${optsSelect('order',{balanced:'AI chọn ý',likes:'Nhiều tim',source:'Theo nguồn'},db.opts.order)}</label><label class="input">Số ý tối đa${optsSelect('count',Object.fromEntries(Array.from({length:8},(_,n)=>[n+1,(n+1)+' ý'])),db.opts.count)}</label></div>
 <div class="actions">${btn('saveOpts','Lưu thiết lập','check','solid')}${btn('resetOpts','Mặc định','','quiet')}</div></div>
 <div class="stack">
 <section class="panel box stack"><div class="row"><h3>Học nhịp từ mẫu</h3>${btn('studyVideo','Đo video','film','ghost')}</div>
 <p class="sub">Phân tích video từ 3 giây đến 10 phút trên Mac. Bạn có thể dùng nhịp và màu chữ của mẫu cho bản dựng mới.</p>
 ${(s.rhythms||[]).length?'<details class="sourceCheck"><summary>Xem '+s.rhythms.length+' mẫu đã đo</summary><div>'+(s.rhythms||[]).map(q=>'<p>'+esc(q.name)+'</p><span>'+esc(refInfo(q))+'</span>').join('')+'</div></details>':''}
 </section>
 <section class="panel box stack"><h3>Cách kể của kênh</h3><p class="sub">Lưu một ghi chú riêng cho từng nhóm nội dung. Lần sau Qwen đọc lại trước khi viết, kể cả khi dựng loạt.</p>${btn('channelLesson','Xem và sửa cách kể','file','ghost')}</section>
 <section class="panel box stack modelLearn"><div class="row"><h3>Học cách dựng</h3><span class="tag">${s.coach?'Sẵn sàng':'Chưa có'}</span></div>
 <p class="sub">Bộ tinh chỉnh Qwen 4B xem mô tả để đề xuất lấy cận, giữ rộng hoặc kiểm tra lại cảnh trống. Có thể tắt cho từng lượt.</p>
 ${s.training?.holdout?`<div class="hint">Trên ${s.training.holdout.candidate.count} khung hình từ 4 nguồn để riêng, số lần khớp với nhãn thử nghiệm do Codex gán là <b>${s.training.holdout.base.correct} ở bản gốc, ${s.training.holdout.first.correct} sau lượt 1 và ${s.training.holdout.candidate.correct} sau lượt 2.</b> Chỉ đo lựa chọn khung hình. Bạn có thể chấm chất lượng video ở phần So sánh A/B.</div>`:''}
 ${s.transfer?.bySource?.length?`<details class="sourceCheck"><summary>Thử tiếp trên ${s.transfer.count} khung hình từ ${s.transfer.bySource.length} video mới</summary><div><p>Tổng số lần khớp nhãn do Codex gán trước khi xem dự đoán là <b>${s.transfer.scores.base} ở bản gốc, ${s.transfer.scores.first} sau lượt 1 và ${s.transfer.scores.current} sau lượt 2.</b> Nếu luôn chọn cảnh rộng thì khớp ${s.transfer.allWide} lần.</p><table class="scoreGrid"><thead><tr><th>Nguồn</th><th>Gốc</th><th>Lượt 1</th><th>Lượt 2</th></tr></thead><tbody>${s.transfer.bySource.map(x=>'<tr><th>'+esc(x.name)+'</th>'+x.scores.map(v=>'<td>'+v+'/'+x.n+'</td>').join('')+'</tr>').join('')}</tbody></table><p class="tips">App dùng lượt 2. Lượt này tiến bộ ở cảnh tô cơm nhưng lùi ở cảnh bắt cá và mì kéo tay so với lượt 1. Đây là điểm gợi ý lấy khung, trước khi áp dụng kiểm tra chuyển động.</p></div></details>`:''}
 ${s.nli?'<p class="tips">Đã có mDeBERTa để gợi ý những câu nên đọc lại với nguồn tiếng Việt.</p>':''}
 <button class="ghost" data-page="review">Mở phòng so sánh</button></section>
 <section class="panel box stack"><div class="row"><h3>Máy & mô hình</h3>${iconbutton('checkSystem','refresh','Kiểm tra lại')}</div><div class="statusGrid">${Object.entries(check).map(([k,v])=>`<div class="${v?'':'fail'}">${icon(v?'check':'close',16)} ${esc(k)}</div>`).join('')}</div><div class="hint">Dùng mạng để tìm và tải tư liệu. Khi AI xem, viết, đọc và dựng, tiến trình bị chặn mạng.</div></section>
 <section class="panel box stack"><h3>Threads API</h3><p class="sub">${db.token?'Đã nhập token cho phiên này. Chọn Threads rồi quét để kiểm tra quyền. Nếu ô tìm kiếm trống, app dùng tối đa hai từ khóa từ Google Trends VN và danh sách luân phiên.':'Không cần đăng nhập để dùng bài công khai, ảnh và JSON. Tìm theo từ khóa và lấy phản hồi qua Meta phụ thuộc quyền đã cấp.'}</p><div class="actions">${btn(db.token?'forget':'auth',db.token?'Ngắt kết nối':'Nhập token cho phiên này','threads','ghost')}</div></section>
 <section class="panel box stack"><h3>Tải máy và dung lượng</h3>${s.memory?.total?`<div class="row sub"><span>Bộ nhớ khả dụng ước tính</span><strong>${s.memory.available.toFixed(1)} / ${s.memory.total} GiB</strong></div><div class="hint">Chạy lần lượt với Cá Mập V4. Tư liệu và tiến độ lưu trên SSD. Giảm cỡ mô hình hoặc dừng nếu áp lực bộ nhớ tăng.</div>`:''}<div class="row sub"><span>Tư liệu đã tải</span><strong>${size(s.cacheBytes||0)}</strong></div><div class="row sub"><span>Còn trống</span><strong>${size(s.free||0)}</strong></div><p class="tips selectable" style="overflow-wrap:anywhere">${esc(s.library)}</p><div class="actions">${btn('openLibrary','Mở thư mục xuất','folder','ghost')}</div></section>
 </div></div>`
}
let replacingScene=null
async function chooseFrame(scene){
 saveEdits()
 let d=db.job
 if(!d.frames)d.frames=await call('shots',{job:d.id})
 if(db.job!==d||db.page!=='detail')return
 const current=d.beats.find(b=>b.id===scene)
 if(!current||!d.frames?.length){note('Chưa có ảnh đã phân tích cho bản này.');return}
 replacingScene=scene
 const selected=current.replaceWith||current.id
 const cards=d.frames.map((f,i)=>{
    const used=d.beats.find(x=>(x.replaceWith||x.id)===f.id)
    let label=used&&used.id!==scene?'Đổi với cảnh '+(d.beats.indexOf(used)+1):f.id===selected?'Đang dùng':'Chọn cảnh'
    const when=f.kind==='video'?duration(f.at):'Ảnh '+(f.asset+1)
    return '<button class="shotOption '+(selected===f.id?'on':'')+'" data-act="replaceFrame" data-id="'+f.id+'" title="'+esc(f.seen)+'"><img alt="Hình '+(i+1)+'" src="'+f.image+'"><span><b>'+esc(when)+'</b> '+esc(label)+'</span></button>'
 }).join('')
 modal('Chọn hình cho cảnh '+(d.beats.indexOf(current)+1),'<div class="stack"><div class="hint">'+esc(current.text)+'</div><p class="tips">Chọn một mốc đã xem. Chọn hình đang dùng ở cảnh khác để đổi chỗ hai hình, giữ nguyên lời kể.</p><div class="shotList">'+cards+'</div></div><div class="dialogfoot">'+btn('close','Hủy','','quiet')+'</div>')
}
function setFrame(id){
 const d=db.job,scene=replacingScene,b=d?.beats.find(z=>z.id===scene)
 if(!b||!d.frames.some(z=>z.id===id))return
 const old=b.replaceWith||b.id,other=d.beats.find(z=>z!==b&&(z.replaceWith||z.id)===id)
 function set(v,i){
   const shot=d.frames.find(z=>z.id===i)
   if(!shot)return
   if((d.method==='local'||d.kitchen||d.actionStudy)&&v.id!==shot.id)v.passage=''
   v.replaceWith=shot.id;v.image=shot.image;v.at=shot.at;v.source=shot.source;v.seen=shot.seen;v.heard=shot.heard||'';v.screen=shot.screen||'';v.screenAt=shot.screenAt;v.videoSource=shot.kind==='video';v.agreement=shot.agreement||0
 }
 if(other)set(other,old)
 set(b,id);replacingScene=null
 closeDialog();go('detail',false);note('Đã đổi hình trong bản nháp. Khi xuất, app sẽ giữ nguyên bản gốc.')
}
function saveEdits(){
 if(db.page!=='detail'||!db.job||!$('#editTitle'))return
 db.job.title=$('#editTitle').value
 $$('.beat textarea').forEach(el=>{const b=db.job.beats.find(x=>x.id===Number(el.dataset.scene));if(b)b.text=el.value})
}
function cardEvidence(x){
 const p=x.proof
 if(!p)return ''
 const title=(p.image?'Đối chiếu ảnh gốc':'Đối chiếu chữ nhận dạng')+(p.like!=null?' · ♡ '+fmt(p.like):'')
 const img=p.image?'<img class="proofShot" alt="Thẻ nguồn để so với chữ nhận dạng" src="'+p.image+'">':''
 return '<details class="sourceCheck cardCheck"><summary>'+esc(title)+'</summary><div>'+img+
   '<p class="selectable">'+esc(p.ocr)+'</p>'+p.notes.map(t=>'<p class="proofNote">'+esc(t)+'</p>').join('')+
   '<p class="tips">'+esc(p.file)+' · Lưu riêng trên máy. Khi sửa lời, thẻ xuất sẽ ghi là diễn ý.</p></div></details>'
}
function comparisonNote(d,x){
 if(x.passage&&x.readingNote&&d.method==='ocean')return '<details class="sourceCheck"><summary>Đối chiếu ghi chú và đoạn gốc</summary><div><p class="selectable">'+esc(x.readingNote)+'</p><p class="selectable">'+esc(x.passage)+'</p><p class="tips">Ghi chú tiếng Việt được soạn theo bài gốc. Ứng dụng kiểm tra các chi tiết chính trước khi xuất. Hãy xem lại lời kể và hình ảnh.</p>'+(d.references?.[0]?.url?btn('sourceLink','Xem nguồn gốc','out','link',dataKey(d.references[0].url)):'')+'</div></details>'
 if(x.passage&&d.method==='film'&&d.evidence==='fieldnotes')return '<details class="sourceCheck"><summary>Đối chiếu mốc phim</summary><div><p class="selectable">'+esc(x.passage)+'</p><p class="tips">Ghi chú theo bản phim đã nhận diện. Lời bình có thể liên hệ nhiều cảnh. Xem cảnh gốc để kiểm tra.</p></div></details>'
 if(x.passage&&d.actionStudy)return '<details class="sourceCheck"><summary>Đối chiếu động tác</summary><div><p class="selectable">'+esc(x.passage)+'</p><p class="tips">Ghi chú từ đúng bản đã xem. Chọn Xem cảnh gốc để kiểm tra thời điểm và thứ tự.</p></div></details>'
 if(x.passage&&d.kitchen)return '<details class="sourceCheck"><summary>Đối chiếu ghi chú cảnh bếp</summary><div><p class="selectable">'+esc(x.passage)+'</p><p class="tips">Ghi chú từ bản nguồn đã xem. Bấm Xem cảnh gốc để kiểm tra với hình.</p></div></details>'
 if(x.passage&&d.method!=='local')return '<details class="sourceCheck"><summary>Đối chiếu đoạn gốc</summary><div><p class="selectable">'+esc(x.passage)+'</p><p class="tips">AI gắn đoạn tham khảo cho lời trước khi sửa. Cùng một mô hình đã đọc lại. Hãy kiểm tra ý nghĩa và con số.</p>'+(d.references?.[0]?.url?btn('sourceLink','Xem nguồn gốc','out','link',dataKey(d.references[0].url)):'')+'</div></details>'
 if(d.method==='local'&&d.kind==='story'&&(x.seen||x.heard||x.screen))return '<details class="sourceCheck"><summary>Xem lại mô tả và lời gốc</summary><div>'+(x.passage?'<p class="selectable">'+esc(x.passage)+'</p>':'')+(x.screen?'<p class="selectable"><b>Chữ trên hình'+(x.screenAt!=null?' lúc '+esc(duration(x.screenAt)):'')+'</b> · '+esc(x.screen)+'</p>'+(x.agreement>=.57?'<p class="tips">Có cụm từ trùng với phần nghe gần mốc này.</p>':''):'')+(x.heard?'<p class="selectable"><b>Lời nghe hoặc SRT</b> · '+esc(x.heard)+'</p>':'')+(x.seen?'<p class="selectable">'+esc(x.seen)+'</p>':'')+'<p class="tips">Phụ đề hoặc lời nghe gần mốc này và mô tả do máy tạo. Có thể nhận dạng nhầm.</p></div></details>'
 const rows=d.checked?.items?.filter(a=>a.id===x.id)||[]
 if(!rows.length)return ''
 const ask=rows.some(r=>r.review)
 return '<details class="sourceCheck '+(ask?'unsure':'')+'"><summary>'+(ask?'Cần đối chiếu với nguồn':'Xem ghi chú liên quan')+'</summary><div>'+rows.map(r=>'<p>'+esc(r.claim)+'</p><span>'+esc(d.checked.reference?.[r.match]||'')+'</span>').join('')+'<p class="tips">'+esc(d.checked.scope)+'. Gợi ý có thể nhầm. Mở mục Nguồn để đọc bản gốc.</p></div></details>'
}
function detailPage(){
 let d=db.job;if(!d)return ''
 let overview=`<div class="detailInfo">${d.video?`<button class="poster" data-act="play" ${dataId(d.id)} title="Xem video"><img src="${d.cover}" alt="Ảnh bìa"><span class="play">${icon('play',32)}</span></button>`:d.cover?`<div class="poster"><img src="${d.cover}" alt=""></div>`:`<div class="posterAlt">${icon('file',46)}</div>`}
 <h2>${esc(d.title)}</h2><div class="meta">${d.video?`<span class="tag">${icon('check',13)} ${duration(d.seconds)} · 1080p</span> 30 fps`:d.script?'Kịch bản đã lưu':when(d.date)}</div>
 <div class="row">${d.video?btn('play','Xem','play','solid',dataId(d.id)):''}${btn('show','Thư mục','folder','ghost',dataId(d.id))}</div>
 ${d.scriptHistory?btn('storyDiff','So lời AI và bản lưu','layers','ghost'):''}${d.script?btn('jobLesson','Dạy cách kể','file','link'):''}${d.model?`<p class="tips">${esc(({vlm9:'Qwen 3.5 · 9B',vlm4:'Qwen 3.5 · 4B',vlm2:'Qwen 3.5 · 2B'})[d.model]||d.model)} · ${esc(d.options.voice)}${d.edited?' · Đã chỉnh sửa':''}</p>${d.guided?'<p class="tips">Có lời biên tập theo tư liệu</p>':d.writing?'<p class="tips">'+esc(d.writing)+'</p>':''}`:''}</div>`
 let body=''
 if(!d.script)body=`<div class="stack"><h3>${d.canRetry?'Đã lưu tư liệu trên máy':'Chưa có kịch bản'}</h3><p class="sub">${d.canRetry?'Tạo một bản mới với chính nguồn cũ. Các hình và lượt phân tích hoàn tất sẽ được dùng lại.':'Kiểm tra thông báo và chọn lại nguồn phù hợp.'}</p>${d.canRetry?btn('retry','Thử lại từ tư liệu đã lưu','refresh','solid'):btn('backRadar','Tìm chủ đề khác','radar','ghost')}</div>`
 else if(db.view==='review')body=transferPage(d)
 else if(db.view==='story')body=`<div class="stack"><label class="input">Tiêu đề<input id="editTitle" maxlength="${d.kind==='threads'?41:51}" value="${esc(d.title)}"></label><div><div class="row"><h3>Lời kể · ${d.total} đoạn</h3><div class="actions">${btn('newAngle','Viết góc khác','spark','link')}${btn('copyStory','Sao chép','copy','link')}</div></div><p class="tips">Sửa lời trực tiếp. Để trống một đoạn để bỏ cảnh tương ứng. Bản cũ được giữ nguyên.</p>
 <div class="beats">${d.beats.map((x,i)=>`<div class="beat"><div class="scene">${x.image?`<img src="${x.image}" alt="Cảnh ${i+1}">`:''}<strong>${d.kind==='threads'?({open:'Mở đầu',main:'Ý chính',reply:'Phản hồi',take:'Kết'})[x.kind]:'Cảnh '+(i+1)}</strong>${x.at>0?`<br>${duration(x.at)} gốc`:''}${x.image&&d.kind!=='threads'?btn('pickFrame','Đổi hình','','link shotPick',dataId(x.id)):''}${x.likes!=null?`<br>♡ ${fmt(x.likes)}`:''}</div>
 <div class="text"><textarea rows="${Math.min(7,Math.max(2,Math.ceil(x.text.length/46)))}" data-scene="${x.id}" aria-label="Lời kể đoạn ${i+1}" maxlength="${d.kind==='threads'?420:270}">${esc(x.text)}</textarea>${cardEvidence(x)}${x.videoSource&&d.kind==='story'?btn('watchOriginal','Xem cảnh gốc · '+duration(x.at),'play','link',dataId(x.replaceWith||x.id)):''}${comparisonNote(d,x)}${x.source?`<div class="meta"><span class="truncate" title="${esc(x.source)}">${esc(x.source)}</span></div>`:''}</div></div>`).join('')}</div></div>
 <div class="row">${btn('editOpts','Giọng & kiểu dựng','sliders','ghost')}${btn('savePlan','Lưu nháp','file','ghost')}${btn('revise',d.video?'Xuất bản mới':'Dựng video','spark','solid big')}</div></div>`
 else if(db.view==='caption')body=`<div class="stack"><h3>Mô tả để đăng</h3><p class="sub">Kiểm tra các nguồn bên dưới trước khi đưa lên kênh. Thao tác sao chép chỉ lưu nội dung vào bộ nhớ tạm của Mac.</p><textarea class="postText" id="captionText">${esc(d.caption)}</textarea><div class="actions">${btn('copyCaption','Sao chép mô tả','copy','solid')}${btn('show','Lấy MP4 & SRT','folder','ghost',dataId(d.id))}</div></div>`
 else body=`<div class="stack"><h3>Nguồn và quyền sử dụng</h3><div><strong>${esc(d.topic.title)}</strong><p class="sub">${esc(d.topic.source)} · ${esc(d.topic.metric)} · ${when(d.topic.observed)}</p>${d.link?btn('sourceLink','Xem nguồn đề tài','out','link',dataKey(d.link)):''}</div>
 ${d.credits.map(x=>`<div class="sourceBox"><strong>${esc(x.name)}</strong><p>${esc(x.author)} · ${size(x.bytes)}</p><div class="inline"><span class="tag">${esc(x.license)}</span>${x.url?btn('sourceLink','Nguồn','out','link',dataKey(x.url)):''}${x.licenseURL?btn('sourceLink','Giấy phép','out','link',dataKey(x.licenseURL)):''}</div></div>`).join('')}
 ${(d.references||[]).map(r=>`<div class="sourceBox"><strong>${esc(r.title)} · ${esc(r.source)}</strong><p>${esc((r.facts||[])[0]||'')}</p>${btn('sourceLink','Đọc tài liệu','out','link',dataKey(r.url))}</div>`).join('')}
 ${d.resources?.peakMiB?`<div class="hint">AI trên máy · Đỉnh bộ nhớ một tiến trình ${(d.resources.peakMiB/1024).toFixed(2)} GiB. ${d.resources.usedSSD?'Đã dùng Hebrus để đọc trọng số từ SSD.':''} Các mô hình chạy lần lượt.${d.resources.minAvailableGiB!=null?` Bộ nhớ khả dụng thấp nhất ghi nhận trên toàn máy ${d.resources.minAvailableGiB.toFixed(1)} GiB. Swap tăng nhiều nhất trong một lượt AI ${fmt(d.resources.swapGrowthMiB)} MiB.`:''}</div>`:''}
 ${Number.isInteger(d.alignment)&&!d.edited?`<div class="hint">SigLIP 2 đã so khớp lời với hình trên Mac. ${d.alignment?'Đổi '+d.alignment+' cảnh trong đề xuất ban đầu.':'Giữ các cảnh đã chọn.'}</div>`:''}
 ${d.cameraCount?`<div class="hint">Đã xét ${d.cameraCount} mô tả bằng Qwen 4B tinh chỉnh. Khung cận tự động còn cần bộ theo dõi xác nhận.</div>`:''}
 ${d.composed?'<div class="hint">Qwen nhận ra các mốc rồi chọn và nối câu từ mẫu biên tập. Tắt lời biên tập để thử bản tự viết. Hãy kiểm tra diễn biến với cảnh gốc.</div>':''}
 ${d.guided?`<div class="hint">Lời bình đã soạn cho đúng bản phim, truyện hoặc video gốc. ${d.noAIDraft?'AI đã xem hình nhưng chưa viết đủ lời. Xem hai lượt trả lời thô trong thư mục decisions của bản đầu.':'AI xem hình và gợi ý cảnh. Lời AI trước biên tập có trong ai-original.json.'} Tắt tùy chọn lời biên tập hoặc nhập góc kể riêng để AI tự viết.</div>`:''}
 ${d.evidence==='fieldnotes'?`<div class="hint">Có dùng ghi chú biên tập theo cảnh của bản ${esc(d.edition)}. Đối chiếu hình và lời trước khi đăng.</div>`:''}
 ${d.look?.rhythm?`<div class="hint">Theo mẫu ${esc(d.look.rhythm.name)} · ${Number(d.look.accents||0)} lần nhấn cận theo lời.</div>`:''}
 ${d.video?`<div class="hint">Đã giải mã ${fmt(d.check.frames)} khung hình. Âm thanh AAC 48 kHz · chênh lệch hình và tiếng ${Math.round(1000*d.check.av_delta_s)} ms.${d.timing?.matched?'<br>Whisper nhận ra '+Number(d.timing.matched)+'/'+Number(d.timing.total)+' từ để căn lời. Các mốc còn lại dựa vào nhịp giọng đọc.':''}</div>`:''}
 <p class="tips">Đã lưu nguồn, lời kể, lựa chọn của AI và kết quả kiểm tra trong thư mục. Cá Đuối không tự đăng lên nền tảng.</p></div>`
 return `<div class="detailGrid">${overview}<div class="stack">
 ${d.script?`<div class="segment">${Object.entries({story:'Kịch bản',caption:'Mô tả đăng',sources:'Nguồn',...(d.video?{review:'So sánh'}:{})}).map(([k,t])=>btn('view',t,'',db.view===k?'active':'',dataKey(k))).join('')}</div>`:''}
 ${d.lesson?.text?'<div class="hint"><b>Ghi chú cho bản lời AI</b><br>'+esc(d.lesson.text)+(d.lesson.unless?'<br>Ngoại lệ · '+esc(d.lesson.unless):'')+'</div>':''}
 ${d.status==='review'?'<div class="hint warn"><strong>Hãy sửa những câu được cảnh báo trước khi dựng.</strong> Lời sửa sẽ được lưu thành bản mới. '+(d.canRetry?btn('retry','Viết lại bằng AI','refresh','link'):'')+'</div>':''}
 ${d.error?`<div class="hint error">${esc(d.error)}</div>`:''}
 ${d.warnings?.length?`<div class="hint warn">${d.warnings.map(esc).join('<br>')}</div>`:''}
 <div class="panel box">${body}</div></div></div>`
}


async function reloadList(){
 db.list=await call('library',{catalog:true});refreshSide();if(db.page==='library')go('library',false)
}
async function detail(id){
 saveEdits();db.job=await call('detail',{job:id});db.view='story';go('detail')
}
async function scan(kind=db.filter,keyword=''){
 if(db.scan)return
 db.scan=true;db.scanError='';const previous=db.feeds
 if($('#results'))$('#results').innerHTML=feedHTML()
 try{
   let s=await call('scan',{kind,keyword,useMeta:kind==='threads'&&db.token})
   if(kind==='mixed'){db.feeds=s.items}else{
     let kept=previous.filter(x=>x.kind!==kind)
     db.feeds=[...s.items,...kept]
   }
   db.snapshot=s;db.nshow=12
   let issues=Object.keys(s.problems||{})
   if(issues.length)db.scanError='Chưa cập nhật được '+issues.map(k=>labels[k]||k).join(', ')+'. Các nguồn khác vẫn dùng được.'
 }catch(e){db.scanError=e.message+(previous.length?' Đang giữ kết quả cũ.':'')}
 finally{db.scan=false;if($('#results'))$('#results').innerHTML=feedHTML()}
}
function inspectTopic(id){
 const t=db.feeds.find(x=>x.id===id);if(!t)return
 let intro={ocean:'Bản ghi của đoàn thám hiểm NOAA, sắp theo ngày đăng. Dùng mô tả của đoàn làm tư liệu viết lời và ghi nguồn cho từng cảnh.',anime:'Tải tập phim mở Morevna, đọc lời thoại, tìm cảnh đáng bàn và dựng bản bình luận. Nếu chia sẻ bản chuyển thể, cần giữ ghi công và cùng giấy phép CC BY-SA 4.0.',film:'Tải bản phim mở, xem các cảnh trên máy rồi viết lời bình riêng.',comic:'Lấy tranh trực tiếp từ tác giả. Ưu tiên trang tiếng Việt nếu có.',food:'Tìm video món ăn trên Commons, bổ sung ảnh có ghi công nếu thiếu phim.',wild:'Tìm video trong kho mở. Khi thiếu cảnh, sử dụng ảnh có giấy phép và chuyển động máy quay.',threads:t.topicType==='headline'?'Nguồn này chỉ có tiêu đề được lập chỉ mục. AI viết bài bình luận của kênh. Không có số tim hay phản hồi thật.':t.topicType==='meta'?'Yêu cầu phản hồi qua API bằng quyền trong phiên hiện tại.':'App đọc phần công khai của bài và viết lời bình riêng. Điểm HN thuộc về lượt chia sẻ trên Hacker News.',vn:'Tìm tư liệu minh họa đúng chủ thể qua kho mở. Không dùng ảnh minh họa để khẳng định diễn biến thời sự.'}[t.kind]
 modal('Chi tiết chủ đề',`<div class="stack"><div class="inline"><span class="kindicon ${t.kind}">${icon(t.kind,23)}</span><div><h3>${esc(t.source)}</h3><div class="meta">${esc(t.metric)}</div></div></div>
 <h2 class="selectable">${esc(t.postText||t.title)}</h2>
 ${t.topicType==='meta'?'<div class="tips">Từ khóa · '+esc(t.searchTerm||'')+' · '+esc(t.seedSource||'')+'<br>'+(t.hasReplies?'Meta cho biết bài có phản hồi. Quyền đọc được kiểm tra lúc lấy bài.':'Chưa có xác nhận về phản hồi.')+' TOP là thứ hạng bài theo từ khóa.</div>':''}
 ${t.headlines?.length?`<p>${t.headlines.map(esc).join('<br>')}</p>`:''}
 <div class="hint">${esc(intro)}${t.park?'<br>Ưu tiên kho Yellowstone. Chỉ lấy video do National Park Service ghi công và xác nhận thuộc phạm vi công cộng.':''}${t.archiveCount?'<br>'+Number(t.archiveCount)+' clip phù hợp trong danh mục Internet Archive. App kiểm tra lại tập tin và giấy phép khi tải.':''}</div>
 <div class="row"><span class="tips">Cập nhật ${when(t.observed)}</span>${btn('sourceLink','Mở nguồn','out','link',dataKey(t.link))}</div>
 <label class="input">Góc kể <small class="muted">· tùy chọn</small><textarea id="angle" maxlength="240" rows="2" placeholder="AI tự chọn điểm đáng kể"></textarea></label></div>
 <div class="dialogfoot">${btn('topicPlan','Duyệt lời trước','file','ghost',dataId(id))}${btn('topic','Dựng video','spark','solid',dataId(id))}</div>`)
}
function refreshRunner(){
 let r=db.render,slot=$('#runner');slot.hidden=!r;$('.workspace').classList.toggle('busy',!!r)
 if(!r){slot.innerHTML='';return}
 let pct=Math.max(1,Math.min(100,r.value||1))
 const stage=pct<17?'01  /  Tìm tư liệu':pct<30?'02  /  Phân tích nguồn':pct<66?'03  /  Chọn cảnh & viết lời':pct<76?'04  /  Tạo giọng Việt':'05  /  Dựng & kiểm tra'
 slot.innerHTML=`<div class="runrow"><span class="kindicon">${icon('refresh',21,'spinning')}</span><div class="runbody"><strong>${batch?'Bản '+batch.at+'/'+batch.total+'  ·  ':''}${esc(r.label)}</strong><p class="sub">${stage} · ${duration((Date.now()-r.since)/1000)} đã trôi qua</p><div class="meter"><div style="width:${pct}%"></div></div></div><span class="percent">${pct}%</span>${btn('stop',r.stopping?'Đang dừng':'Dừng','stop','red mini')}</div>`
}
setInterval(()=>{if(db.render){let n=$('#runner .sub');if(n)n.textContent=n.textContent.split(' · ')[0]+' · '+duration((Date.now()-db.render.since)/1000)+' đã trôi qua'}},1000)
function askBatch(){
 if(batch||db.render){note('Máy đang dựng một bản.');return}
 const name=db.filter==='mixed'?'Nhiều chủ đề':labels[db.filter]
 modal('Dựng một loạt video',`<div class="stack">
 <div><h3>${esc(name)}</h3><p class="sub">Tự chọn đề tài mới và tìm tư liệu cho từng video. Dựng lần lượt trên Mac, không đăng bài.</p></div>
 <label class="input">Số video<select id="batchNumber">${[2,3,4,5].map(n=>`<option value="${n}">${n} video</option>`).join('')}</select></label>
 <label class="row check">Chỉ tạo kịch bản để duyệt<input id="batchDraft" type="checkbox"></label>
 <div class="hint">Giữ ứng dụng mở khi dựng. Nút Dừng sẽ hủy lượt đang chạy và phần còn lại, giữ các bản đã xong.</div>
 </div><div class="dialogfoot">${btn('close','Đóng','','quiet')}${btn('runBatch','Bắt đầu','spark','solid')}</div>`)
}
async function runBatch(){
 if(batch||db.render)return
 const total=Math.min(5,Math.max(2,Number($('#batchNumber').value)||2)),plan=$('#batchDraft').checked
 const args={kind:db.filter,keyword:db.filter==='threads'?db.key:'',useMeta:db.token&&db.filter==='threads',options:{...db.opts}}
 closeDialog()
 const state={at:0,total,done:[],errors:[],stop:false};batch=state
 try{
   for(let n=1;n<=total&&!state.stop;n++){
      state.at=n
      const r=await create('auto',args,plan,true)
      if(r?.id)state.done.push(r)
      else break
   }
 }finally{batch=null;await reloadList();db.libFilter='all';db.libPage=0;db.libTerm='';go('library')}
 const finished=state.done.filter(x=>plan||x.video).length
 modal(state.stop?'Đã dừng loạt dựng':'Kết quả dựng loạt',`<div class="stack">
 <h3>${finished}/${total} ${plan?'kịch bản':'video'} đã lưu</h3>
 ${state.done.map(x=>`<button class="ghost batchResult" data-act="batchDetail" ${dataId(x.id)}>${icon(x.video?'play':'file')} ${esc(x.title)}${x.status==='review'?' · Cần duyệt lời':''}</button>`).join('')}
 ${state.errors.length?`<div class="hint warn">${state.errors.map(esc).join('<br>')}</div>`:''}</div>
 <div class="dialogfoot">${btn('close','Xem thư viện','','solid')}</div>`)
}
async function create(action,args={},plan=false,inBatch=false){
 if(batch&&!inBatch){note('Máy đang chạy một loạt video.');return}
 if(db.render){note('Đã có một bản đang dựng. Có thể xem Thư viện trong lúc chờ.');return}
 if(db.page==='local')capture()
 const focus=$('#angle')?.value||args.options?.focus||''
 let opts={...db.opts,...(args.options||{}),focus,planOnly:plan}
 closeDialog()
 db.render={label:'Chuẩn bị tư liệu trên máy…',value:1,since:Date.now(),job:''};refreshRunner()
 let current=db.render
 const task=call(action,{...args,options:opts},event=>{
    if(current!==db.render)return
    if(event.event==='job')current.job=event.id
    if(event.event==='script')current.label='Đã có lời kể · '+event.title
    if(event.event==='progress'){current.label=event.label;current.value=Math.max(current.value,event.progress)}
    refreshRunner()
 })
 current.request=task.id
 try{
   const result=await task;db.render=null;refreshRunner()
   if(inBatch){await reloadList();return result}
   if($('#dialog').open)closeDialog()
   saveEdits();db.job=result;db.view='story';go('detail');await reloadList()
   note(result.status==='review'?'Đã giữ bản nháp có cảnh báo. Xem lại lời trước khi xuất.':result.video?'Đã kiểm tra xong MP4. Bấm Xem để duyệt video.':'Đã lưu kịch bản. Sửa lời rồi bấm Dựng video.')
 }catch(e){db.render=null;refreshRunner();if(inBatch){if(e.cancelled)batch.stop=true;else batch.errors.push(e.message);return null}if(e.cancelled)note(e.message);else showError(e,current.job);await reloadList()}
}
async function localRun(plan){
 capture();const v=db.inbox;const args={options:{...db.opts,focus:v.focus,topic:v.topic}}
 if(v.background&&db.mode==='threads')args.background=v.background
 if(db.mode==='threads'&&v.kind==='public'){
    if(!v.url.trim()){note('Dán đường dẫn của một bài Threads công khai.');$('[data-field="url"]').focus();return}
    return create('link',{...args,url:v.url.trim()},plan)
 }
 if(!v.files.length){note('Chọn tệp hoặc thư mục nguồn trước khi dựng.');return}
 if(v.subtitle&&db.mode==='story')args.subtitle=v.subtitle
 return create('local',{...args,mode:db.mode,files:v.files},plan)
}
function revise(plan=false){
 saveEdits();let d=db.job
 if(!d.title.trim()||!d.beats.some(v=>v.text.trim())){note('Cần tiêu đề và ít nhất một câu đọc.');return}
 create('revise',{job:d.id,options:d.options,edits:{title:d.title,beats:d.beats.map(v=>({id:v.id,text:v.text,replaceWith:v.replaceWith||v.id}))}},plan)
}
async function handle(el){
 if(el.dataset.page==='review')return loadReviews()
 if(el.dataset.page){go(el.dataset.page);if(db.page==='library')await reloadList();return}
 const {act:a,key:k,id}=el.dataset
 if(['channelLesson','jobLesson','pairLesson','lessonCopy','lessonClear','lessonSave','confirmClearLesson'].includes(a))return lessonAction(a)
 if(['reloadPairs','sourceJob','switchPair','showPack','pack','bridgeDraft','bridgeCopy','importPair','alternate','trainedPair','handPair','pairPlay','rate','vote','unvote','showVote'].includes(a))return reviewAction(a,el)
 switch(a){
 case 'close':return closeDialog()
 case 'storyDiff':return storyDifference(db.job)
 case 'storyJump':{
    const idx=Number(id)-1
    if(!Number.isInteger(idx)||idx<0||idx>=db.job.beats.length)return
    closeDialog()
    if(db.view!=='story'){
       if($('#captionText'))db.job.caption=$('#captionText').value
       db.view='story';go('detail',false)
    }
    const row=$$('.beat textarea')[idx]
    if(row){row.focus({preventScroll:true});row.scrollIntoView({block:'center'})}
    return
 }
 case 'guide':case 'openLibrary':case 'openSamples':return call(a)
 case 'studyVideo':return studyVideo()
 case 'useRef':{
    const saved={...inputOpts($('#main'),db.opts),rhythm:k,style:'auto'}
    await call('save',{settings:saved});db.opts=saved;closeDialog();go('settings',false);note('Đã chọn nhịp và màu chữ từ mẫu.');return
 }
 case 'sourceLink':return call(a,{url:k})
 case 'play':case 'show':return call(a,{job:id})
 case 'filter':
    db.filter=k;db.nshow=12;db.key='';db.scanError=''
    go('radar',false);if(k==='threads'&&db.token||!dashboardData().length||k==='mixed'&&db.snapshot.kind!=='mixed')await scan(k);return
 case 'mode':
    capture();if(db.mode!==k)db.inbox.files=[];db.mode=k;go('local',false);return
 case 'threadsInput':db.mode='threads';db.inbox.kind='public';db.inbox.files=[];go('local');return
 case 'threadKind':capture();db.inbox.kind=k;go('local',false);return
 case 'pick':{
    capture();const out=await call('pick',{kind:k});if(!out.length)return
    if(k==='background'||k==='subtitle')db.inbox[k]=out[0];else db.inbox.files=out
    go('local',false);return
 }
 case 'unpick':capture();db.inbox[k]='';go('local',false);return
 case 'scan':if(db.filter==='threads')return scan('threads',db.key);db.key='';if($('#topicSearch'))$('#topicSearch input').value='';return scan(db.filter)
 case 'more':db.nshow+=12;$('#results').innerHTML=feedHTML();return
 case 'goRadar':return go('radar')
 case 'reload':return reloadList()
 case 'libClear':db.libFilter='all';db.libTerm='';db.libPage=0;return go('library')
 case 'libPrev':case 'libNext':db.libPage+=a==='libPrev'?-1:1;return go('library')
 case 'libFilter':db.libFilter=k;db.libPage=0;return go('library',false)
 case 'detail':return detail(id)
 case 'view':{
    saveEdits();if($('#captionText'))db.job.caption=$('#captionText').value;db.view=k;go('detail',false);return
 }
 case 'copyCaption':await call('copy',{text:$('#captionText').value});note('Đã chép phần mô tả và ghi nguồn.');return
 case 'copyStory':saveEdits();await call('copy',{text:db.job.title+'\n\n'+db.job.beats.map(b=>b.text).join('\n')});note('Đã chép lời kể.');return
 case 'localRun':case 'localPlan':return localRun(a==='localPlan')
 case 'inspectTopic':return inspectTopic(id)
 case 'topic':case 'topicPlan':{
   let t=db.feeds.find(v=>v.id===id)
   return create('topic',{topicId:id,useMeta:t?.topicType==='meta'},a==='topicPlan')
 }
 case 'auto':case 'autoPlan':return create('auto',{kind:db.filter,keyword:db.filter==='threads'?db.key:'',useMeta:db.token&&db.filter==='threads'},a==='autoPlan')
 case 'findExample':
    db.key=k
    $('#topicSearch input').value=k
    $('#results').innerHTML=feedHTML()
    return
 case 'query':return create('query',{keyword:db.key})
 case 'startBatch':return askBatch()
 case 'runBatch':return runBatch()
 case 'batchDetail':closeDialog();return detail(id)
 case 'stop':
   if(batch)batch.stop=true
   if(db.render&&!db.render.stopping){db.render.stopping=true;refreshRunner();await call('cancel',{target:db.render.request})}return
 case 'retry':return create('retry',{job:db.job.id,options:{...db.job.options,writer:db.opts.writer}},!!db.job.options?.planOnly)
 case 'backRadar':go('radar');return
 case 'pickFrame':return chooseFrame(Number(id))
 case 'watchOriginal':{
   const job=db.job.id
   if(db.peeking){note('Đang mở một cảnh gốc.');return}
   db.peeking=true
   const prev=el.innerHTML
   el.disabled=true;el.textContent='Đang lấy cảnh gốc…'
   try {
     const part=await call('previewSource',{job,scene:Number(id)})
     if(db.job?.id===job&&db.page==='detail')await call('playSource',part)
   } finally {db.peeking=false;el.disabled=false;el.innerHTML=prev}
   return
 }
 case 'replaceFrame':return setFrame(Number(id))
 case 'savePlan':return revise(true)
 case 'newAngle':{
    saveEdits()
    modal('Kể lại từ cùng tư liệu',`<div class="stack"><div class="hint">AI dùng lại tư liệu và những hình đã xem, rồi viết một bản mới. Các sửa đổi chưa lưu ở màn hình hiện tại sẽ không được đưa vào bản mới.</div><label class="input">Điều muốn nhấn mạnh<textarea id="angle" maxlength="240" rows="3" placeholder="Ví dụ  Giấu lời giải cho đến cảnh cuối, tập trung chi tiết màu đỏ">${esc(db.job.options?.focus||'')}</textarea></label><p class="tips">Để trống để dùng cách kể của kênh nếu đã lưu và đang bật. Lượt này tắt lời biên tập sẵn.</p></div><div class="dialogfoot">${btn('freshPlan','Duyệt lời trước','file','ghost')}${btn('freshVideo','Dựng bản mới','spark','solid')}</div>`)
    return
 }
 case 'freshPlan':case 'freshVideo':return create('retry',{job:db.job.id,options:{...db.job.options,guides:false,focus:$('#angle').value.trim(),writer:db.opts.writer}},a==='freshPlan')
 case 'revise':return revise()
 case 'style':
   el.closest('.styleChoices').querySelectorAll('button').forEach(b=>b.classList.toggle('active',b===el));return
 case 'options':case 'editOpts':{
   if(db.page==='local')capture()
   if(db.page==='detail')saveEdits()
   const edit=a==='editOpts'||db.page==='detail',o=edit?db.job.options:db.opts
   let isT=edit?db.job.kind==='threads':db.page==='local'?db.mode==='threads':db.filter==='threads'
   modal('Tùy chỉnh bản dựng',options(o,isT)+`<div class="dialogfoot">${btn('close','Hủy','','quiet')}${btn(edit?'applyEdit':'saveOpts','Áp dụng','check','solid')}</div>`);return
 }
 case 'listen':{
   let selected=el.closest('[data-options]').querySelector('[data-opt=voice]').value
   let n=db.voices.indexOf(selected);if(n<0)return
   activeSound?.pause();activeSound=new Audio('voices/'+n+'.m4a');await activeSound.play();return
 }
 case 'applyEdit':db.job.options=inputOpts($('#dialog'),db.job.options);closeDialog();note('Đã áp dụng cho lần xuất mới.');return
 case 'saveOpts':{
    if(db.page==='local')capture()
    db.opts=inputOpts($('#dialog').open?$('#dialog'):$('#main'),db.opts)
    await call('save',{settings:db.opts});closeDialog()
    if(db.page==='local')$('#main').innerHTML=localPage();else go(db.page,false)
    note('Đã lưu tùy chọn trên máy.');return
 }
 case 'resetOpts':db.opts={...defaults};await call('save',{settings:db.opts});go('settings',false);return
 case 'auth':case 'forget':
    db.token=await call(a);go('settings',false);return
 case 'checkSystem':db.settings=await call('setup');refreshSide();go('settings',false);note('Đã kiểm tra lại môi trường dựng.');return
 }
}
document.addEventListener('click',e=>{
 let b=e.target.closest('[data-act],[data-page]');if(!b)return;e.preventDefault()
 handle(b).catch(showError)
})
document.addEventListener('input',e=>{
 const el=e.target
 if(el.type==='range')el.nextElementSibling.textContent=Number(el.value).toFixed(2)+'×'
 if(el.dataset.field)db.inbox[el.dataset.field]=el.value
 if(el.closest('#topicSearch'))db.key=el.value.trim()
 if(el.id==='shelfSearch'){
   db.libTerm=el.value;db.libPage=0;$('#shelfCards').innerHTML=pageCards();requestCovers(175)
 }
})
document.addEventListener('submit',e=>{
 e.preventDefault()
 if(e.target.id==='topicSearch'){
   db.key=e.target.elements.term.value.trim()
   if(!db.key){scan(db.filter);return}
   if(db.filter==='threads'){scan('threads',db.key);return}
   $('#results').innerHTML=feedHTML()
   $('#results').scrollIntoView({block:'nearest',behavior:'smooth'})
 }
})
$('#dialog').addEventListener('click',e=>{if(e.target===$('#dialog')){const r=e.currentTarget.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeDialog()}})
$('#dialog').addEventListener('close',()=>activeSound?.pause())
async function init(){
 go('radar')
 try{
   const ready=await call('ready')
   db.token=ready.token;db.opts={...defaults,...ready.settings}
   const [conf,cache,list]=await Promise.all([call('setup'),call('cached'),call('library',{catalog:true})])
   db.settings=conf;db.voices=conf.voices||[];db.list=list;db.feeds=cache.items||[];db.snapshot=cache
   refreshSide();if(db.page==='radar')go('radar')
   if(!cache.at||cache.kind!=='mixed'||Date.now()-Date.parse(cache.at)>45*60*1000)await scan('mixed')
 }catch(e){showError(e)}
}
init()

