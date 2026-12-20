"""Read single-card screenshots offline with Apple Vision and keep evidence with the draft."""
import json,subprocess as sp,sys,re,unicodedata,statistics
from pathlib import Path
from shorts import ROOT,BASE,save
def body_from_ocr(result):
    items=result['items'];marks=[]
    if not items:raise ValueError('Ảnh không có chữ đọc được. '+result['file'])
    # Work with a tightly cropped card. The first line is a handle and relative age.
    # Small glyphs in counters and attached screenshots should not become narration.
    lead=items[0]; header=lead['top']<=.20 and (lead['left']>.075 or re.search(r'\b(ngày|giờ|phút|tuần|hôm qua|h|ng|ph|tháng|năm|vừa xong)\b',lead['text'].lower()))
    candidates=items[1:] if header else items
    if header:candidates=[q for q in candidates if q['top']>lead['top']+lead['h']*.55]
    rows=[q for q in candidates if len(q['text'].strip())>4 and q['w']>.26 and q['left']<.28 and q['top']<.86]
    if not rows:rows=[q for q in candidates if q['w']>.2 and q['top']<.80]
    if not rows:raise ValueError('Không phân biệt được thân bài và chỉ số. '+result['file'])
    typical=statistics.median(q['h'] for q in rows[:5])
    kept=[];groups=[]
    for q in candidates:
        if q['h']<typical*.67 or q['top']>.9 or q['left']>.64:continue
        if q['confidence']<.50:marks.append('Có chữ độ tin cậy thấp')
        if q['top']>.7 and len(q['text'])<9 and not re.search(r'[a-zA-Z]{3}',q['text']):continue
        if kept and q['top']>kept[-1]['top']+typical*3.2:
            marks.append('Bỏ vùng có thể là ảnh đính kèm hoặc chỉ số');break
        if q['left']>.35 and (not kept or q['top']-kept[-1]['top']>.5*typical):continue
        kept.append(q)
        if groups and abs(q['top']-groups[-1][0]['top'])<typical*.6:groups[-1].append(q)
        else:groups.append([q])
    body=' '.join(' '.join(z['text'].strip() for z in sorted(line,key=lambda o:o['left'])) for line in groups)
    body=unicodedata.normalize('NFC',re.sub(r'\s+([,.?!:])',r'\1',body.strip()))
    if re.search(r'(?<!\w)Al(?!\w)',body):
        if re.search(r'(?i)\b(?:vibe|code|coding|chatgpt|gpt|thuật toán|mô hình|lập trình|trí tuệ nhân tạo|claude|gemini|openai|codex)\b',body):
            body=re.sub(r'(?<!\w)Al(?!\w)','AI',body);marks.append('Nhận dạng Al trong ngữ cảnh công nghệ, đề xuất AI. Kiểm tra lại.')
        else:marks.append('Chữ Al có thể là AI. Xem lại ảnh gốc.')
    typos={'sản phấm':'sản phẩm','bật báo thứ':'bật báo thức','hình ánh':'hình ảnh','phản hổi':'phản hồi','sản phầm':'sản phẩm','phầm mềm':'phần mềm','thời kì đâu':'thời kì đầu','to đừng':'to đùng','măc gì':'mắc gì'}
    for a,b in typos.items():
        pat=r'(?<!\w)'+re.escape(a)+r'(?!\w)'
        def change(m):
            marks.append('Sửa nhận dạng “'+m[0]+'” thành “'+b+'”. Kiểm tra với ảnh.')
            return b.capitalize() if m[0][0].isupper() else b
        body=re.sub(pat,change,body,flags=re.I)
    if re.search(r'(?<!\w)[A-Z]$',body):marks.append('Kiểm tra ký tự lẻ cuối câu.')
    if re.search(r'\d+%|\d+[,.]\d+|\d{3,}',body):marks.append('Đối chiếu con số với ảnh. Tách ý kiến khỏi số liệu thực chứng.')
    if not body:raise ValueError("Không có lời hợp lệ trong "+result['file'])
    return body,marks
def like_hint(items):
    """Conservative guess for a conventional left-most count below a cropped Threads card.
    Leave ambiguous, missing, negative and abbreviated (K/M) values unknown.
    """
    found=[]
    for q in items:
        if q['confidence']<.8 or not .775<=q['top']<.99 or not .015<=q['left']<=.125:continue
        if q['w']>.255 or (q['left']+q['w']<.073):continue
        part=q['text'].strip()
        match=re.fullmatch(r'(?:[•♡♥❤○Oo/]\s*)?([0-9]{1,7})(?:\s+[Qq]\s*[0-9]{0,6}[|!]?)?',part)
        if match and (q['left']>=.065 or not part[0].isdigit()) and not (part.startswith('/') and q['left']<.065):
            found.append(int(match.group(1)))
    return found[0] if len(found)==1 else None
def get_images(folder,where,use_likes=False):
    files=sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.heic','.webp')],key=lambda p:p.name)
    if not 2<=len(files)<=40:raise ValueError('Cần từ 2 đến 40 ảnh đã cắt riêng từng thẻ, gồm bài gốc và phản hồi.')
    spec={}
    for p in files:
        m=re.fullmatch(r'(\d{1,3})(?:[-_.](\d{1,2}))?',p.stem)
        if not m:raise ValueError('Tên ảnh cần có dạng 00.png, 01.png hoặc 01-1.png. Sai ở '+p.name)
        k=(int(m.group(1)),int(m.group(2) or 0))
        if k in spec:raise ValueError('Hai ảnh trùng số thứ tự.')
        spec[k]=p
    if (0,0) not in spec:raise ValueError('Thiếu ảnh 00 của bài gốc.')
    if any((k[0],0) not in spec or (k[0]==0 and k[1]) for k in spec):raise ValueError('Thiếu thẻ cha của ảnh phản hồi.')
    app=ROOT/'bin/scan-cards'
    if not app.exists():raise FileNotFoundError('Thiếu bộ nhận dạng chữ. Đọc README.md để biên dịch lại.')
    with (where/'ocr.log').open('w') as log:
        rows=sp.check_output([app]+[p for k,p in sorted(spec.items())],text=True,stderr=log,timeout=155)
    (where/'ocr.jsonl').write_text(rows)
    items=[json.loads(x) for x in rows.splitlines()]
    if len(items)!=len(spec):raise ValueError('Số ảnh và số kết quả nhận dạng không khớp.')
    draft=[];marks=[]
    for key,item in zip(sorted(spec),items):
        body,issues=body_from_ocr(item);kind='MO' if key==(0,0) else ('Y' if key[1]==0 else 'DAP')
        if '|' in body:issues.append('Bỏ dấu gạch đứng để bảo vệ định dạng');body=body.replace('|',' ')
        hint=like_hint(item['items']) if kind!='MO' else None
        record=dict(kind=kind,file=item['file'],text=body,warnings=issues,group=key[0],like_hint=hint)
        if use_likes and kind=='Y':record['likes']=hint
        draft.append(record)
    save(where/'ocr-body.json',draft)
    (where/'tim-tren-anh.txt').write_text('Ước lượng từ cột số ngoài cùng bên trái, có thể sai. Kiểm tra với ảnh gốc.\n'+
            ''.join(f"{z['file']} · {z['like_hint'] if z['like_hint'] is not None else 'không rõ'}\n" for z in draft if z['kind']!='MO'))
    (where/'soat-chu.txt').write_text('Đọc lại cả các dòng không được đánh dấu, nhất là chữ viết tắt và tên riêng.\n\n'+'\n'.join(z['file']+' · '+(' '.join(z['warnings']) or 'Chưa thấy dấu hiệu rõ. Cần kiểm tra.')+'\n'+z['text']+'\n' for z in draft))
    return draft
def one_line(s):
    if not isinstance(s,str):raise ValueError('Trường văn bản trong JSON phải là chuỗi.')
    return ' '.join(unicodedata.normalize('NFC',s).replace('|',' ').split())
def plain_story(rows,where,notes=None,custom=None):
    if not rows or rows[0].get('kind')!='MO' or not any(z.get('kind')=='Y' for z in rows):
        raise ValueError('Cần bài mở đầu và ít nhất một bình luận dạng chữ.')
    meta={'CHU_DE':'ĐANG TRANH LUẬN','TIEU_DE':'Cộng đồng nói gì?',
          'NGUON':'Đọc từ ảnh · bản nháp','KET':'Đây chỉ là một vài ý kiến trong cuộc thảo luận. Bạn thấy lập luận nào thuyết phục nhất, và vì sao?',
          'HOI':'Bạn đồng tình với ý nào?', 'GHI_CHU':'Bản nháp nhận dạng tự động. Đối chiếu với ảnh, bổ sung phân tích của kênh và xác nhận quyền sử dụng trước khi công bố.'}
    if custom:meta.update({k:one_line(v) for k,v in custom.items() if k in set(meta)|{'NHAN'}})
    if notes and notes.is_file():
        for line in notes.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.lstrip().startswith('#'):continue
            key,_,v=line.partition('|');key=key.strip()
            if key not in set(meta)|{'NHAN'} or not v.strip():raise ValueError('Nhãn ghi chú không hợp lệ. '+key)
            meta[key]=one_line(v)
    result=[k+' | '+one_line(v) for k,v in meta.items() if v.strip()]
    for row in rows:
        kind=row['kind']
        if kind not in {'MO','Y','DAP'}:raise ValueError('Loại thẻ không hợp lệ.')
        score=row.get('likes')
        likes=str(score)+' | ' if kind=='Y' and type(score) is int and score>=0 else ''
        text=one_line(row['text'])
        if not text:raise ValueError('Thiếu nội dung thẻ.')
        result.append(f'{kind} | {likes}{text}')
    src=where/'read-back.txt';src.write_text('\n'.join(result)+'\n')
    return src
def json_story(src,where,prefer_likes=False):
    from collections import defaultdict
    from shortlist import shortlist
    obj=json.loads(src.read_text(encoding='utf-8-sig'))
    if not isinstance(obj,dict) or not isinstance(obj.get('post'),dict):
        raise ValueError('Cần JSON có bài gốc trong post và phản hồi trong replies.')
    post=obj['post'];rid=str(post.get('id','root'));lead=one_line(post.get('text',''))
    if not lead:raise ValueError('Bài gốc không có nội dung chữ.')
    replies=obj.get('replies',[])
    if isinstance(replies,dict):replies=replies.get('data',[])
    if not isinstance(replies,list) or len(replies)>5000:raise ValueError('Danh sách trả lời cần có tối đa 5.000 mục.')
    def ref(p):
        return p.get('id') if isinstance(p,dict) else p
    seen={rid};good=[];issues=[]
    for i,r in enumerate(replies):
        if not isinstance(r,dict):
            issues.append([f'row{i}','dữ liệu không hợp lệ']);continue
        code=str(r.get('id') or f'row{i}')
        if code in seen or not isinstance(r.get('text'),str) or not one_line(r['text']):
            issues.append([code,'trùng ID hoặc thiếu chữ']);continue
        root=ref(r.get('root_post'))
        if root is not None and str(root)!=rid:
            issues.append([code,'khác bài gốc']);continue
        if 'parent_id' in r or 'replied_to' in r:
            parent=ref(r.get('parent_id') or r.get('replied_to'))
            if parent is None or not str(parent).strip():
                issues.append([code,'thiếu mã cha']);continue
        else:parent=rid
        seen.add(code)
        good.append(dict(id=code,parent=str(parent),likes=r.get('likes',r.get('like_count')),text=one_line(r['text'])))
    roots=[q for q in good if q['parent']==rid];parents={q['id'] for q in roots}
    children=defaultdict(list)
    for q in good:
        if q['parent'] in parents:children[q['parent']].append(q)
        elif q['parent']!=rid:issues.append([q['id'],'phản hồi sâu hơn một cấp hoặc thiếu cha'])
    original=len(roots)
    roots,children,filtered=shortlist(lead,roots,children,issues,prefer_likes=prefer_likes)
    result=[dict(kind='MO',text=lead,id=rid)]
    for q in roots:
        result.append(dict(q,kind='Y'))
        result.extend(dict(c,kind='DAP') for c in children[q['id']])
    save(where/'source-map.json',dict(ids=[q['id'] for q in result],permalink=post.get('permalink'),
          input_replies=len(replies),source_partial=bool(obj.get('partial')),api_skipped=obj.get('skipped',0),
          source_branches=original,shortlisted=filtered,kept_branches=len(roots),kept_children=len(result)-1-len(roots),
          omissions=issues))
    if filtered:print(f'Sơ lọc {len(replies)} phản hồi, giữ {len(roots)}/{original} nhánh và {len(result)-1-len(roots)} câu đáp. Xem source-map.json.')
    meta=obj.get('meta') or {}
    if not isinstance(meta,dict):raise ValueError('Trường meta phải là một đối tượng JSON.')
    return plain_story(result,where,custom={'NGUON':'Trích thảo luận · bản nháp','GHI_CHU':'Nguồn JSON. Kiểm tra quyền và ngữ cảnh trước khi dùng.',**meta})
