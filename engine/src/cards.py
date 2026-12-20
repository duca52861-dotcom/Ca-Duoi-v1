"""Frame-accurate text layout and transitions. Build all type from source tokens, no copied UI."""
from pathlib import Path
from functools import lru_cache
import math,random
import numpy as np,cv2 as cv
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
ROOT=Path(__file__).resolve().parent.parent
W,H=1080,1920
CW=900
CX=516
LEFT=CX-CW//2
MID=915
FPS=30
GOLD='#FFDD53'
DARK='#17202C'
GRAY='#68707F'
@lru_cache(maxsize=128)
def font(size,weight='Regular'):
    return ImageFont.truetype(str(ROOT/'fonts'/f'BeVietnamPro-{weight}.ttf'),size)
def center(d,x,y,s,f,fill,shadow=False):
    bb=d.textbbox((0,0),s,font=f);x=round(x-(bb[0]+bb[2])/2);y=round(y-(bb[1]+bb[3])/2)
    if shadow:d.text((x+1,y+5),s,font=f,fill=(0,0,0,120),stroke_width=2,stroke_fill=(0,0,0,55))
    d.text((x,y),s,font=f,fill=fill)
def fit(s,limit,start,lo=28,style='ExtraBold'):
    for sz in range(start,lo-1,-1):
        f=font(sz,style)
        if f.getlength(s)<=limit:return f
    raise ValueError('Dòng tiêu đề quá dài. Hãy rút gọn: '+s)
def wrap(text,f,width):
    rows=[];current=[];start=0
    for i,w in enumerate(text.split()):
        if f.getlength(w)>width:raise ValueError('Một từ quá dài: '+w)
        if current and f.getlength(' '.join(current+[w]))>width:
            rows.append([start,i,' '.join(current)]);current=[];start=i
        current.append(w)
    if current:rows.append([start,start+len(current),' '.join(current)])
    # Keep the last line from holding a single orphan word.
    if len(rows)>1 and rows[-1][1]-rows[-1][0]==1:
        a,b=rows[-2:];pre=a[2].split();last=' '.join([pre[-1],b[2]])
        if len(pre)>=3 and f.getlength(last)<width:
            a[2]=' '.join(pre[:-1]);a[1]-=1;b[2]=last;b[0]-=1
    return rows
def portrait(idx,kind):
    # Simple unique illustrated faces, never the users' avatars.
    bg=['#F4CC63','#98DACB','#FFB69A','#BCD4FF','#E7CDF2','#F6CA7A','#AED6DE']
    skin=['#FBD4A6','#EAB484','#FFD9AE','#EAB68F','#FFC58C']; ink='#273143'
    j=(idx*2+(1 if kind=='reply' else 0))%7;n=3
    im=Image.new('RGBA',(96*n,96*n));d=ImageDraw.Draw(im)
    def box(x,y,a,b):return (x*n,y*n,a*n,b*n)
    d.ellipse(box(0,0,95,95),fill=bg[j])
    if kind in ('open','take'):
        d.rounded_rectangle(box(20,23,75,64),radius=13*n,fill=ink)
        d.polygon([(32*n,60*n),(32*n,77*n),(51*n,62*n)],fill=ink)
        for x in [33,47,61]:d.ellipse(box(x-3,41,x+3,47),fill=bg[j])
    else:
        hair=['#512E32','#242D47','#5B3630','#222D35','#442927'][j%5]
        d.rounded_rectangle(box(23,15,72,78 if j in [1,3,6] else 55),radius=20*n,fill=hair)
        d.ellipse(box(9,72,86,148),fill=['#305070','#11675E','#CB5F48','#5A5785'][j%4])
        d.rounded_rectangle(box(41,57,55,79),radius=6*n,fill=skin[j%5])
        d.rounded_rectangle(box(28,23,68,68),radius=19*n,fill=skin[j%5])
        d.pieslice(box(22,12,73,49),start=174,end=354,fill=hair)
        d.ellipse(box(25,17,46,38),fill=hair)
        for x in [39,57]:d.ellipse(box(x-1.6,42,x+1.6,46),fill=ink)
        d.arc(box(41,47,54,58),start=15,end=162,fill=ink,width=2*n)
        if j in (0,4):
            for x in [39,57]:d.ellipse(box(x-7,37,x+7,51),outline=ink,width=2*n)
            d.line((46*n,43*n,50*n,43*n),fill=ink,width=2*n)
    mask=Image.new('L',im.size);ImageDraw.Draw(mask).ellipse(box(0,0,95,95),fill=255)
    im.putalpha(mask);return im.resize((78,78),Image.Resampling.LANCZOS)
def heart(d,x,y,color):
    points=[]
    for t in np.linspace(0,2*math.pi,80):
        px=16*math.sin(t)**3;py=13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
        points.append((x+round(px),y-round(py)-2))
    d.line(points,fill=color,width=3,joint='curve')
def bubble(d,x,y,color):
    d.rounded_rectangle((x-16,y-13,x+16,y+10),11,outline=color,width=3)
    d.line([(x-7,y+8),(x-10,y+16),(x+1,y+9)],fill=color,width=3)
def bookmark(d,x,y,color):
    d.line([(x-11,y+15),(x-11,y-15),(x+11,y-15),(x+11,y+15),(x,y+7),(x-11,y+15)],fill=color,width=3,joint='curve')
def makelayer(im):
    a=np.asarray(im)
    return cv.cvtColor(a,cv.COLOR_RGBA2BGR),a[:,:,3].copy()
def paste(dst,src,x,y,alpha=1):
    pic,mask=src;h,w=mask.shape
    x,y=int(round(x)),int(round(y));l=max(0,x);u=max(0,y);r=min(dst.shape[1],x+w);b=min(dst.shape[0],y+h)
    if r<=l or b<=u or alpha<=.001:return
    sel=np.s_[u-y:b-y,l-x:r-x];p=pic[sel];a=mask[sel];roi=dst[u:b,l:r]
    if alpha<.999:a=cv.convertScaleAbs(a,alpha=alpha)
    if alpha>=.999 and np.all(a==255):roi[:]=p;return
    m=cv.cvtColor(a,cv.COLOR_GRAY2BGR)
    roi[:]=cv.add(cv.multiply(p,m,scale=1/255.),cv.multiply(roi,cv.bitwise_not(m),scale=1/255.))
def render_card(item,meta):
    kind=item['kind'];idx=item['group'];txt=item['text']
    for sz in range(48,32,-1):
        f=font(sz);line=round(sz*1.4)
        rows=wrap(txt,f,CW-98)
        if len(rows)*line<=706:break
    else:raise ValueError('Thẻ quá dài. Tách thành một ý và câu đáp ngắn hơn.')
    h=232+line*len(rows);im=Image.new('RGBA',(CW,h))
    d=ImageDraw.Draw(im);d.rounded_rectangle((0,0,CW-1,h-1),38,fill='white')
    im.alpha_composite(portrait(idx,'take' if item.get('original') else kind),dest=(41,34))
    heading={'open':'Bài mở đầu','main':f'Ý kiến {idx}','reply':f'Phản hồi {idx}','take':'Góc nhìn của mình'}[kind]
    sub=meta['NGUON'] if kind!='take' else 'Nhận xét cuối'
    if item.get('paraphrase'):
        sub='Diễn ý từ bài gốc' if kind=='open' else 'Diễn ý từ phản hồi gốc'
    if item.get('original'):
        heading='Chuyện được kể lại' if kind=='open' else 'Góc nhìn của mình' if kind=='main' else 'Đến lượt bạn'
        if item.get('quoted'):heading='Trích dòng chia sẻ' if 'tiêu đề' in sub else 'Trích bài đăng'
        if kind!='open':sub='Lời bình của kênh'
    d.text((137,30),heading,font=font(34,'SemiBold'),fill=DARK)
    d.text((138,78),sub,font=fit(sub,620,25,18,'Regular'),fill=GRAY)
    for col in range(3):d.ellipse((CW-89+col*15,65,CW-81+col*15,73),fill=GRAY)
    token=txt.split();layout=[]
    for j,(start,end,s) in enumerate(rows):
        top=136+j*line;w=f.getlength(s);bb=d.textbbox((0,0),s,font=f)
        coords=(46,round(top+(line-bb[1]-bb[3])*.5))
        d.text(coords,s,font=f,fill='#15191F')
        boundaries=[0]+[round(f.getlength(' '.join(token[start:k]))+f.getlength(' ')*.45) for k in range(start+1,end)]+[math.ceil(w)]
        layout.append((start,end,top+1,top+line-1,boundaries))
    base=h-52
    if kind=='main' and item.get('likes') is not None:
        heart(d,61,base,GRAY);d.text((93,base-19),f"{item['likes']} tim trên bình luận gốc",font=font(27),fill=GRAY)
    elif kind=='reply':
        d.line([(50,base-12),(50,base+4),(73,base+4)],fill=GRAY,width=3)
        d.line([(63,base-6),(73,base+4),(63,base+14)],fill=GRAY,width=3)
        d.text((92,base-19),'Cùng mạch thảo luận',font=font(27),fill=GRAY)
    elif kind=='take':
        bubble(d,62,base,GRAY);d.text((94,base-19),'Bạn thấy sao?',font=font(27),fill=GRAY)
    else:
        bubble(d,62,base,GRAY);d.text((94,base-19),'Câu hỏi mở' if kind=='open' else 'Góc nhìn',font=font(27),fill=GRAY)
    bookmark(d,CW-62,base,GRAY)
    normal,alpha=makelayer(im)
    bright=cv.multiply(normal,np.full_like(normal,(102,232,255)),scale=1/255.)
    shadow=Image.new('L',(CW+112,h+112));ImageDraw.Draw(shadow).rounded_rectangle((56,68,CW+55,h+67),38,fill=105)
    shadow=np.asarray(shadow.filter(ImageFilter.GaussianBlur(22)))
    return dict(h=h,normal=normal,alpha=alpha,bright=bright,rows=layout,shadow=(np.zeros((h+112,CW+112,3),np.uint8),shadow))
def smooth(x):
    x=min(1.,max(0.,x));return x*x*(3-2*x)
def highlight(data,words,t):
    buf=data['normal'].copy();marked=data['bright']
    for a,b,y0,y1,boundaries in data['rows']:
        if t<words[a][1] or t>words[b-1][2]+.19:continue
        x0=39;x1=x0
        for j in range(a,b):
            w,st,en=words[j]
            if t<st:break
            u=min(1,(t-st)/max(.001,en-st))
            u=.68*u+.32*smooth(u)
            x1=46+round(boundaries[j-a]*(1-u)+boundaries[j-a+1]*u)+6
        if x1>x0:
            opacity=1-smooth((t-words[b-1][2])/.19)
            roi=buf[y0:y1,x0:x1]
            cv.addWeighted(marked[y0:y1,x0:x1],opacity,roi,1-opacity,0,dst=roi)
    return (buf,data['alpha'])
def title(meta):
    img=Image.new('RGBA',(1080,360));d=ImageDraw.Draw(img)
    tag=meta['CHU_DE'].upper()
    ft=fit(tag,610,33,23,'SemiBold');tw=ft.getlength(tag)
    for s in (-1,1):
        x=540+s*(tw/2+24)
        d.line([(x,176),(x+s*52,176)],fill=(247,222,125,196),width=3)
    center(d,540,174,tag,ft,GOLD,True)
    center(d,540,246,meta['TIEU_DE'],fit(meta['TIEU_DE'],914,62,33),'#FFFFFF',True)
    return makelayer(img)
def badge(item,n):
    i=item['group'];kind=item['kind']
    label={'open':'BÀI GỐC','take':'LỜI KẾT','main':f'Ý KIẾN {i}/{n}','reply':f'Ý KIẾN {i}/{n}'}[kind]
    if item.get('original'):label='CHUYỆN GỐC' if kind=='open' else 'CÂU HỎI' if kind=='take' else f'GÓC NHÌN {i}/{n}'
    layer=Image.new('RGBA',(410,130));d=ImageDraw.Draw(layer)
    f=font(27,'SemiBold');tw=f.getlength(label);w=round(tw+64);x=(410-w)//2
    d.rounded_rectangle((x,10,x+w,72),31,fill=(7,16,29,199),outline=(240,246,255,116),width=2)
    center(d,205,40,label,f,'white')
    for j in range(n):
        xx=205+(j-(n-1)/2)*39
        d.rounded_rectangle((xx-15,93,xx+15,99),3,fill=GOLD if j<i else (255,255,255,104))
    return makelayer(layer)
def feature(text):
    layer=Image.new('RGBA',(1080,240));d=ImageDraw.Draw(layer)
    for size in range(74,35,-1):
        f=font(size,'ExtraBold');lines=wrap(text,f,890)
        if len(lines)<=2:break
    if len(lines)>2:raise ValueError('Câu nhấn hoặc câu kết quá dài.')
    for j,(_,_,s) in enumerate(lines):center(d,526,116+round((j-(len(lines)-1)/2)*size*1.23),s,f,GOLD if j==len(lines)-1 else '#FFFFFF',True)
    return makelayer(layer)
class Cards:
    def __init__(self,meta,plan):
        self.plan=plan;self.data=[render_card(it,meta) for it in plan];self.title=title(meta)
        n=sum(c['kind']=='main' for c in plan)
        self.badges=[badge(it,n) for it in plan];self.hook=feature(meta.get('NHAN',''));self.cta=feature(meta['HOI'])
        self.hooktext=meta.get('NHAN','')
    def frame(self,background,k):
        t=k/FPS;item_index=next(j for j,z in enumerate(self.plan) if z['frame_in']<=k<z['frame_out'])
        i=item_index;card=self.data[i];item=self.plan[i]
        change=smooth((k-item['frame_in'])/16) if i else 1
        move=1-(1-change)**1.38
        y=round(MID-card['h']/2)
        frame=cv.resize(background,(W,H),interpolation=cv.INTER_LINEAR)
        if i:
            prev=self.data[i-1];prior=round(MID-prev['h']/2)
            stop=y-61-prev['h']
            py=prior+(stop-prior)*move
            opacity=1-smooth(change)
            if change>.82:
                ytop=np.arange(prev['h'],dtype='float32')+py
                shade=np.clip((ytop-268)/180,.0,1).reshape(-1,1)
                shade=1-(1-shade)*smooth((change-.82)/.15)
                fade=(prev['alpha']*shade).astype('uint8')
                paste(frame,(prev['normal'],fade),LEFT,py,opacity)
            else:
                paste(frame,(prev['normal'],prev['alpha']),LEFT,py,opacity)
        py=y+(1-move)*max((self.data[i-1]['h']+card['h'])//2+90 if i else 0,0)
        paste(frame,card['shadow'],LEFT-56,py-56,change)
        paste(frame,highlight(card,item['words'],t),LEFT,py,min(1,.02+change*1.42))
        paste(frame,self.title,0,0)
        kind=item['kind']
        if kind=='open' and self.hooktext:paste(frame,self.hook,0,min(1490,max(y+card['h']+20,1180)),1)
        if kind in ('main','reply'):
            paste(frame,self.badges[i],CX-205,1484,smooth((change-.72)/.28))
        if kind=='take':
            opacity=smooth((t-item['voice_out']+1.3)/.43)
            paste(frame,self.cta,0,max(y+card['h']+24,1220)+36*(1-opacity),opacity)
        return frame
