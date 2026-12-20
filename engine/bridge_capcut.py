"""Use only under the official CapCut plugin's desktop editing workflow.
Input on stdin: one approved VID and a path to its prepared Cá Đuối folder.
This file contains no account, credential lookup, network calls or plugin code.
"""
import sys, os, json, re, math, hashlib, textwrap
from pathlib import Path
import unicodedata
# CapCut catalog reference, Montserrat ExtraBold. Tested with Vietnamese accents.
VI_FONT='vimo://7202893635614937601'
def checked(x,label):
    if not x:raise ValueError(label)
def splitline(s,length):
    words=s.split()
    if len(s)<=length:return s
    from caption_groups import PAIRS,LIGHT,JOIN,clean
    def cost(i):
        x=' '.join(words[:i]);y=' '.join(words[i:])
        a=clean(words[i-1]);b=clean(words[i])
        return abs(len(x)-len(y))+16*(a+' '+b in PAIRS)+8*(a in LIGHT)+6*(b in JOIN)-5*bool(re.search(r'[.,!?]$',x))
    if len(words)==1:return s
    k=min(range(1,len(words)),key=cost)
    return ' '.join(words[:k])+'\n'+' '.join(words[k:])
def build(doc):
    folder=Path(doc['folder']).resolve()
    plugin=Path(doc['builder']).resolve()
    if plugin.name!='capcut-stdraft-builder' or not (plugin/'scripts/apply_materials.py').is_file():raise ValueError('Cần builder trong plugin CapCut đang cài.')
    sys.path.insert(0,str(plugin/'scripts'))
    from apply_materials import apply_video,apply_text
    from manage_materials import update_material,update_placement
    d=json.loads((folder/'dung.json').read_text())
    vid=doc['vid'];checked(re.fullmatch(r'[A-Za-z0-9._-]+',vid),'VID')
    checked(d['visual'] in ('hinh-sach.mp4','the-threads.mp4'),'Tên tư liệu')
    f=folder/d['visual']
    checked(f.is_file() and not f.is_symlink() and f.resolve().parent==folder,'Đường dẫn')
    sha=hashlib.sha256()
    with f.open('rb') as inp:
        for part in iter(lambda:inp.read(1<<20),b''):sha.update(part)
    checked(sha.hexdigest()==d['cleanHash'],'Cần đúng video đã chuẩn bị.')
    media=d['media'];ms=round(1000*media['video_s'])
    checked(d['cutsMs'][0]==0 and d['cutsMs'][-1]==ms,'Mốc đầu và cuối')
    # The only literal is the documented initial DRAFT root for a new session.
    draft={'version':'0.1.0','segments':[dict(id='draft',type='DRAFT',attributes={'width':media['width'],'height':media['height'],'ratio_type':'custom'})]}
    events=[]
    def add(fn,*args,**kw):
        nonlocal draft
        r=fn(draft,*args,**kw);draft=r['draft']
        events.append({k:r.get(k,[]) for k in ('added_segment_ids','updated_segment_ids','removed_segment_ids','warnings','check_result')})
        return r.get('added_segment_ids',[])
    for x,y in zip(d['cutsMs'],d['cutsMs'][1:]):
        checked(0<=x<y<=ms,'Phạm vi tư liệu')
        add(apply_video,source='vid://'+vid,start_ms=x,duration_ms=y-x,source_start_ms=x,volume=1.0)
    moments=[]
    if doc.get('direction') and not d['embeddedCards']:
        f=folder/'chi-dao.json'
        checked(f.is_file() and not f.is_symlink() and f.stat().st_size<=32000,'Thiếu chỉ đạo trên máy')
        plan=json.loads(f.read_text())
        checked(plan['job']==d['job'] and plan['cleanHash']==d['cleanHash'] and plan['version']==1,'Sai nguồn của lớp nhấn')
        last=0
        checked(0<len(plan['events'])<=8,'Số đoạn nhấn')
        for row in plan['events']:
            a=row['startMs'];u=row['durationMs'];b=row['sourceMs'];z=row['scale']
            i,j=row['shot'],row['fromShot']
            checked(all(type(k) is int for k in (a,u,b,i,j)) and 1<=j<=i<len(d['cutsMs']),'Mã cảnh')
            checked(last<=a and 800<=u<=2500 and d['cutsMs'][i-1]<=a<a+u<=d['cutsMs'][i] and d['cutsMs'][j-1]<=b<b+u<=d['cutsMs'][j],'Thời gian nhấn')
            checked((row['kind']=='CAN' and a==b and i==j and 1.0<z<=1.24) or (row['kind']=='NHAC' and j<i and b<a and z==1.0),'Loại hình nhấn')
            ident=add(apply_video,source='vid://'+vid,start_ms=a,duration_ms=u,source_start_ms=b,volume=0.0,layer=1)[0]
            if z>1.0:add(update_placement,ident,layout={'scale_x':z,'scale_y':z})
            moments.append((ident,a,u,b,z))
            last=a+u
    expected=[]
    def title(text,start,end,top=False,strong=False):
        content=splitline(text,19 if top else 22)
        color='#FFE37A' if strong else '#FAFFFE' if not top else '#9CFFE0'
        size=(9.5 if top else (8.4 if strong else 7.6))*doc.get('type_scale',1.14)
        pos=.72 if top else -.47
        style={'font_size':round(size,2),'text_color':color,'alignment':1,'border_width':.07,'border_alpha':1.0,'border_color':'#111A22'}
        style['font']=doc.get('font') or VI_FONT
        ident=add(apply_text,content=content,start_ms=start,duration_ms=end-start,layout={**({'layer':3 if top else 2} if moments else {}),'position_x':-.025,'position_y':pos,'scale_x':1.0,'scale_y':1.0},text_style=style)[0]
        expected.append((ident,start,end,content,pos))
    if not d['embeddedCards']:
        title(d['title'],0,min(4350,ms),True)
        words=d.get('phraseCues') or d['cues']
        last=0
        for i,c in enumerate(words):
            begin=max(last,round(1000*c['start']));end=min(ms,round(c['end']*1000));last=end
            checked(end>begin,'Thời lượng chữ')
            title(c['text'],begin,end,False,bool(c.get('accent') or (i in (0,len(words)-1))))
    vidrows=[s for s in draft['segments'] if s['type']=='VIDEO']
    checked(len(vidrows)==len(moments)+len(d['cutsMs'])-1,'Số lớp hình')
    for ident,a,u,b,z in moments:
        q=next(v for v in vidrows if v['id']==ident)
        checked(q['parent_id']=='draft' and q['layout']['layer']==1 and q['layout'].get('scale_x',1.0)==z and q['layout'].get('scale_y',1.0)==z,'Vị trí hình nhấn')
        checked(q['attributes']['source']=='vid://'+vid and q['attributes']['volume']==0 and q['attributes'].get('start.ms',0)==b,'Tắt tiếng hình nhấn')
        checked(q['timeline']['start.ms']==a and q['timeline']['duration.ms']==u,'Thời lượng hình nhấn')
    v=[s for s in vidrows if s['layout'].get('layer',0)==0];t=[s for s in draft['segments'] if s['type']=='TEXT']
    checked(len(v)==len(d['cutsMs'])-1 and len(t)==len(expected),'Số lớp')
    v.sort(key=lambda a:a['timeline'].get('start.ms',0))
    t=sorted(t,key=lambda a:next(i for i,e in enumerate(expected) if e[0]==a['id']))
    for a,st,ed in zip(v,d['cutsMs'],d['cutsMs'][1:]):
        checked(a['parent_id']=='draft' and a['attributes']['source']=='vid://'+vid,'Liên kết hình')
        checked(a['attributes'].get('start.ms',0)==st and a['attributes'].get('volume')==1.0 and a['timeline']['start.ms']==st and a['timeline']['duration.ms']==ed-st,str(('Khoảng hình',a['timeline'],a['attributes'].get('start.ms'),a['attributes'].get('volume'),st,ed)))
    for a,(ident,st,ed,con,pos) in zip(t,expected):
        checked(a['id']==ident and a['parent_id']=='draft' and a['attributes']['content']==con and a['attributes'].get('font')==(doc.get('font') or VI_FONT) and a['timeline']['start.ms']==st and a['timeline']['duration.ms']==ed-st and a['layout']['position_y']==pos,'Phạm vi chữ')
    return dict(draft=draft,operations=events,summary=dict(videos=len(v),accents=len(moments),texts=len(t),duration=ms))
if __name__=='__main__':
    print(json.dumps(build(json.load(sys.stdin)),ensure_ascii=False,separators=(',',':')))
