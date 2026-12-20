"""Vertical safe-area captions in Vietnamese. Small static layers, precise voice timing."""
from __future__ import annotations
from core import *
sys.path.insert(0,str(HERE/'src'))
from cards import font,fit,wrap,center,makelayer,paste,smooth
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,cv2 as cv
W,H=1080,1920
WHITE='#FCFCF7'; CYAN='#98F2D0'; INK='#121D22'; GOLD='#FFE23D'
def stamp(t):
    ms=max(0,round(t*1000))
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def captions(plan,style):
    parts=[]
    for beat in plan:
        words=beat['words'];pos=0
        from caption_groups import groups
        for n in groups(words,style):
            text=' '.join(x[0] for x in words[pos:n])
            parts.append(dict(start=words[pos][1],end=words[n-1][2],text=text,words=words[pos:n],scene=beat['id']))
            pos=n
    for j,v in enumerate(parts):
        nxt=parts[j+1]['start'] if j+1<len(parts) else plan[-1]['frame_out']/30
        v['end']=round(min(nxt,v['end']+.21),4)
    return parts
def write_srt(job,cues):
    write(job/'subtitles.srt','\n'.join(f"{i}\n{stamp(v['start'])} --> {stamp(v['end'])}\n{v['text']}\n" for i,v in enumerate(cues,1)))
    write(job/'captions.json',cues)
def lines_for(s,width,sz,minimum,rows=2,weight='ExtraBold'):
    for size in range(sz,minimum-1,-1):
        f=font(size,weight)
        try:result=wrap(s,f,width)
        except ValueError:continue
        if len(result)<=rows:
            lines=[t[2] for t in result]
            if len(lines)==2:
                ws=s.split()
                valid=[(abs(f.getlength(' '.join(ws[:i]))-f.getlength(' '.join(ws[i:]))),i) for i in range(1,len(ws)) if max(f.getlength(' '.join(ws[:i])),f.getlength(' '.join(ws[i:])))<=width]
                if valid:
                    i=min(valid)[1];lines=[' '.join(ws[:i]),' '.join(ws[i:])]
            return f,lines
    raise Problem('Có một dòng quá dài trên màn hình. Hãy tách cụm “'+plain(s,60)+'”.')
def cropped_layer(im,dx=0,dy=0):
    box=im.getbbox()
    if not box:return None
    return (makelayer(im.crop(box)),box[0]+dx,box[1]+dy)
def put(frame,lay,opacity=1,offset=0):
    if lay:paste(frame,lay[0],lay[1],lay[2]+offset,opacity)
def type_main(title,style,framed,channel,source_title):
    im=Image.new('RGBA',(1080,610));d=ImageDraw.Draw(im)
    if style=='yellow':
        f,lines=lines_for(title,794,49,34,2,'SemiBold');line=int(f.size*1.31);h=line*len(lines)+39;w=int(max(624,max(f.getlength(l) for l in lines)+99))
        y=118;d.rounded_rectangle((522-w//2,y,522+w//2,y+h),10,fill='#C9FFF4')
        for j,v in enumerate(lines):center(d,522,y+round(h/2+line*(j-(len(lines)-1)/2)),v,f,INK)
    elif style=='clean' and not framed:
        f,lines=lines_for(title,830,53,35,2);line=round(f.size*1.28)
        for j,v in enumerate(lines):center(d,525,172+line*j,v,f,'white',True)
    else:
        tag=channel.strip() or (source_title if source_title else ('TRUYỆN TRANH' if style=='comic' else 'GÓC NHÌN'))
        base=round((195 if style=='comic' else 282) if framed else 147);tag=plain(tag,43)
        tf=fit(tag.upper(),810,28,18,'SemiBold');tw=round(tf.getlength(tag.upper()))
        center(d,523,base,tag.upper(),tf,CYAN if style!='comic' else '#FFD586',True)
        for side in (-1,1):
            k=523+side*(tw//2+22);d.line((k,base,k+side*46,base),fill=(255,255,255,122),width=2)
        f,lines=lines_for(title,900,75 if framed else 64,42,2)
        for j,v in enumerate(lines):center(d,523,base+84+j*round(f.size*1.26),v,f,'white',True)
    return cropped_layer(im)
def bar_caption(s,style,framed=False):
    filled=style in ('yellow','clean')
    if filled:
        f,lines=lines_for(s,803,46 if style=='clean' else 43,32,2,'SemiBold')
        line=round(f.size*1.27);w=min(914,round(max(f.getlength(t) for t in lines))+70);h=line*len(lines)+37
        img=Image.new('RGBA',(w+38,h+40));d=ImageDraw.Draw(img)
        radius=21 if style=='clean' else 7
        d.rounded_rectangle((18,22,w+18,h+22),radius,fill=(0,0,0,114))
        img=img.filter(ImageFilter.GaussianBlur(8));d=ImageDraw.Draw(img)
        d.rounded_rectangle((17,15,w+17,h+15),radius,fill=WHITE if style=='clean' else '#FFE237')
        for j,v in enumerate(lines):center(d,17+w//2,15+h//2+round(line*(j-(len(lines)-1)/2)),v,f,'#14181F')
        return cropped_layer(img,509-w//2-17,(1416 if not framed else 1395)-h//2-15)
    f,lines=lines_for(s,864,58,40,2);line=round(f.size*1.29);img=Image.new('RGBA',(1050,225));d=ImageDraw.Draw(img)
    for j,v in enumerate(lines):
        y=106+round(line*(j-(len(lines)-1)/2));bb=d.textbbox((0,0),v,font=f)
        x=round(510-(bb[0]+bb[2])/2);y=round(y-(bb[1]+bb[3])/2)
        d.text((x+1,y+4),v,font=f,fill=(3,9,16,158),stroke_width=6,stroke_fill=(3,9,16,158))
        d.text((x,y),v,font=f,fill=(CYAN if style!='comic' else '#FFD889') if (j==1 or len(lines)==1) else WHITE,stroke_width=2,stroke_fill=(7,14,18,136))
    return cropped_layer(img,0,(1360 if style=='comic' else 1298) if framed else 1303)
def tiny_channel(channel):
    if not channel:return None
    im=Image.new('RGBA',(1080,95));d=ImageDraw.Draw(im)
    f=fit(channel,614,29,17,'SemiBold')
    center(d,520,39,channel,f,(255,255,255,215),True)
    return cropped_layer(im,0,1527)
def source_title(s):
    # A vertical clip may already have two baked-in caption bands. Keep the
    # incoming video intact; put the new headline and commentary outside it.
    im=Image.new('RGBA',(1080,204));d=ImageDraw.Draw(im)
    f,lines=lines_for(s,898,50,34,2)
    line=round(f.size*1.20)
    for i,text in enumerate(lines):
        center(d,519,125+round(line*(i-(len(lines)-1)/2)),text,f,WHITE,True)
    return cropped_layer(im)
class Type:
    def __init__(self,script,plan,style,channel,tag):
        self.script=script;self.plan=plan;self.style=style;self.channel=channel;self.tag=tag
        self.cues=captions(plan,style);self.index=0
        self.titles={b:type_main(script['title'],style,b,channel,tag) for b in (True,False)}
        self.label=tiny_channel(channel) if style in ('clean','yellow') else None
        self.cue_key=None;self.layer=None
        self.sameOpening=bool(plan and script.get('beats') and fold(script['title']) and fold(script['title'])==fold(script['beats'][0]['text']))
    def paint(self,img,frame,framed):
        t=frame/30
        top=getattr(self,'topCaption',False) and not framed
        inset=getattr(self,'insetText',False)
        if inset:
            if not hasattr(self,'originalTop'):self.originalTop=source_title(self.script['title'])
            put(img,self.originalTop)
        elif not top and (framed or self.style=='yellow' or t<4.65):
            reveal=1 if framed or self.style=='yellow' else 1-smooth((t-4.2)/.45)
            if getattr(self,'openWater',False):
                reveal*=1-smooth((frame-self.plan[0]['frame_out']+8)/8)
            if getattr(self,'kitchen',False) and framed and self.style!='yellow':
                # The picture can begin at y=393. Centre the entire stacked title
                # in the band above, regardless of whether the title wraps.
                layer=self.titles[framed]
                size=layer[0][0].shape[0]
                put(img,layer,reveal,round(236-size/2)-layer[2])
            else:put(img,self.titles[framed],reveal)
        while self.index+1<len(self.cues) and t>=self.cues[self.index+1]['start']-.045:self.index+=1
        cue=self.cues[self.index]
        if cue['start']-.07<=t<cue['end']+.035:
            key=(self.index,framed)
            if self.cue_key!=key:
                self.layer=bar_caption(cue['text'],self.style,framed);self.cue_key=key
            p=smooth((t-cue['start']+.065)/.14)
            offset= (95 if self.style in ('clean','yellow') else 80) if inset else -1170 if top else 0
            if getattr(self,'kitchen',False):offset=96
            # A question already displayed in full as a title must not repeat
            # word for word below the picture. Keep its SRT/audio unchanged.
            title_only=(self.sameOpening and cue['scene']==self.plan[0]['id'] and not top and
                        (framed or self.style=='yellow' or self.plan[0]['frame_out']<=123))
            if not title_only:put(img,self.layer,.9+.1*p,round(8*(1-p))+offset)
        if not inset and self.label:
            if not getattr(self,'kitchen',False):put(img,self.label)
            elif self.style=='yellow':put(img,self.label,1,72)
        return img

