'use strict'
// Rules are written only when the maker presses Save. A comparison alone never creates one.
let lessonState=null
async function openLesson(source){
 let job=null,noteText=''
 if(source==='pairLesson'){
    const pair=selectedPair()
    if(!pair?.voted)return
    job=await call('detail',{job:pair.job})
    noteText=String(pair.vote.note||'').replace(/^\[[\d:.]+\]\s*/,'').trim()
 }else if(source==='jobLesson'){
    saveEdits()
    job=db.job
 }
 const channel=job?.options?.channel??$('#main [data-opt=channel]')?.value??db.opts.channel
 const d=await call('lessons',{channel})
 lessonState={...d,kind:job?.category||Object.keys(d.notes)[0]||'film',candidate:noteText}
 lessonForm()
}
function lessonForm(){
 const d=lessonState,row=d.notes[d.kind]
 const all=Object.entries(d.groups).map(([key,name])=>'<option value="'+esc(key)+'" '+(key===d.kind?'selected':'')+'>'+esc(name)+(d.notes[key]?'  ·  đã lưu':'')+'</option>').join('')
 const stored=Object.keys(d.notes).length
 modal('Cách kể của kênh',`<div class="stack">
    <div class="row"><strong>${esc(d.channel||'Kênh chưa đặt tên')}</strong><span class="tag">${stored} ghi chú</span></div>
    <label class="input">Dùng khi dựng nội dung về<select id="lessonKind">${all}</select></label>
    <label class="input">Muốn AI kể thế nào?<textarea maxlength="122" rows="3" id="lessonText" placeholder="Ví dụ  Chỉ ra một chi tiết ở đầu phim. Đến cảnh cuối mới giải thích vì sao nó quan trọng.">${esc(row?.text||'')}</textarea></label>
    ${d.candidate?'<p class="tips">Góp ý khi chấm A/B · '+esc(d.candidate)+'</p>'+btn('lessonCopy','Dùng góp ý làm bản nháp','copy','ghost'):''}
    <label class="input">Ngoại lệ <small class="muted">· tùy chọn</small><input id="lessonUnless" value="${esc(row?.unless||'')}" maxlength="45" placeholder="Ví dụ  Khi câu mở đã cho biết đáp án"></label>
    <div class="hint">Chỉ dùng cho kênh và nhóm này khi AI viết lời mới. Góc kể riêng được ưu tiên. Mẫu lời soạn sẵn sẽ tắt khi dùng ghi chú. Lời đã sửa tay được giữ nguyên.</div>
    <p class="tips">Ghi chú nằm trên Mac. AI sẽ đọc ở lượt viết tiếp theo. Thao tác này không cập nhật trọng số. Ghi cách kể, tránh đưa dữ kiện của video cũ vào video mới.</p>
    <span id="lessonError" role="status"></span>
    <div class="dialogfoot">${row?btn('lessonClear','Bỏ ghi chú','','quiet'):''}${btn('close','Hủy','','ghost')}${btn('lessonSave','Lưu cách kể','check','solid')}</div>
 </div>`)
 $('#lessonKind').addEventListener('change',e=>{d.kind=e.target.value;lessonForm()})
}
async function lessonAction(act){
 const d=lessonState
 if(act==='lessonCopy'){
    $('#lessonText').value=d.candidate.slice(0,122)
    $('#lessonText').focus()
    return
 }
 if(!['lessonSave','lessonClear','confirmClearLesson'].includes(act))return openLesson(act)
 if(act==='lessonClear'){
    const b=$('[data-act=lessonClear]')
    b.textContent='Bấm lại để bỏ';b.dataset.act='confirmClearLesson'
    return
 }
 const args={channel:d.channel,category:d.kind,text:$('#lessonText').value.trim(),unless:$('#lessonUnless').value.trim(),version:d.notes[d.kind]?.id||'',clear:act==='confirmClearLesson'}
 try{
    await call('saveLesson',args)
    closeDialog();lessonState=null
    note(args.clear?'Đã bỏ ghi chú.':'Đã lưu cách kể cho những lần viết mới cùng nhóm.')
 }catch(e){const el=$('#lessonError');if(el){el.className='hint warn';el.textContent=e.message}}
}
