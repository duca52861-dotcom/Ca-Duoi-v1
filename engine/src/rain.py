"""Original rainy night backdrop, drawn offline. All colors here use OpenCV's BGR order."""
import cv2 as cv, numpy as np, math, random
cv.setNumThreads(2)
def add_glow(frame,x,y,r,color,opacity=1):
    H,W=frame.shape[:2];x,y,r=int(x),int(y),int(r)
    l=max(0,x-r);t=max(0,y-r);b=min(H,y+r+1);rr=min(W,x+r+1)
    if rr<=l or b<=t:return
    yy,xx=np.ogrid[t:b,l:rr]
    m=np.exp(-5*((xx-x)**2+(yy-y)**2)/r**2)
    tile=frame[t:b,l:rr]
    tile[:]=np.minimum(255,tile.astype('float32')+m[:,:,None]*np.array(color)*opacity)
class Rain:
    def __init__(self):
        W,H=540,960
        r=random.Random(4491);gen=np.random.default_rng(666)
        y,x=np.mgrid[0:H,0:W]
        horizon=508;sky=np.clip((y/horizon)**1.8,0,1)
        world=np.stack([38+sky*127,22+sky*103,10+sky*77],axis=-1).astype('uint8')
        for k in range(4):
            color=(79-11*k,56-8*k,36-6*k)
            x0=-28
            while x0<W:
                w=r.randint(20,62);h=r.randint(45,205)+int(abs(x0-W/2)*r.uniform(.5,1.4))-k*34
                cv.rectangle(world,(x0,horizon-h),(x0+w,horizon),color,-1)
                if r.random()<.6:cv.rectangle(world,(x0+w//4,horizon-h-10),(x0+w*3//4,horizon-h+8),color,-1)
                for j in range(4,w,7):
                    for i in range(9,h,9):
                        if r.random()<.21:cv.rectangle(world,(x0+j,horizon-h+i),(x0+j+3,horizon-h+i+2),r.choice([(114,101,75),(105,84,61),(113,137,160)]),-1)
                x0+=w
        # shop fronts and receding kerbs
        for side in (-1,1):
            def pt(z,h=0):return (round(270+side*z),round(498+z*(.47-h)))
            for j in range(15):
                a=round(27*1.20**j);b=round(27*1.20**(j+1));height=r.uniform(2.2,3.9)
                def quad(coords,col):cv.fillConvexPoly(world,np.array([pt(z,h) for z,h in coords],'int32'),col,lineType=cv.LINE_AA)
                color=r.choice([(44,30,19),(37,28,26),(46,39,38),(53,43,34),(36,28,22)])
                quad([(a,0),(a,height),(b,height),(b,0)],color)
                for k in np.arange(.65,height,.54):
                    quad([(a,k),(b,k),(b,k+.025),(a,k+.025)],(23,18,14))
                    for h in [0,.48]:
                        m=a+(b-a)*(.12+h);n=m+(b-a)*.31
                        quad([(m,k+.1),(m,k+.31),(n,k+.31),(n,k+.1)],r.choice([(53,39,19),(22,18,15),(117,99,67),(108,143,166)]))
                pane=r.choice([(34,56,78),(30,36,47),(60,39,22),(66,73,78)])
                quad([(a,.04),(a,.46),(b,.46),(b,.04)],pane)
                quad([(a,.46),(a,.54),(b,.54),(b,.46)],r.choice([(99,178,253),(156,132,75),(62,52,42),(58,59,150)]))
                cv.line(world,pt(a),pt(a,.55),(21,20,19),max(1,int(a*.019)),cv.LINE_AA)
                if j in (5,8,11,13):
                    u,v=pt(a,.85);ww=max(4,int(a*.105));hh=int(a*.48)
                    z=r.choice([(71,176,244),(243,198,65),(147,104,243)])
                    cv.rectangle(world,(u-ww,v-hh),(u+ww,v),z,-1)
                    for k in range(1,5):cv.line(world,(u-ww//2,v-k*hh//5),(u+ww//2,v-k*hh//5),(50,56,64),max(1,ww//4))
                    add_glow(world,u,v-hh/2,1.4*hh,z,.38)
            for z in [80,151,247]:
                u,v=pt(z,.1);ztop=int(498-z*1.9)
                cv.line(world,(u,v),(u,ztop),(22,23,26),max(2,z//48))
                cv.line(world,(u,ztop+8),(u-side*42,ztop-10),(20,22,27),max(2,z//85))
                cv.line(world,(u-side*42,ztop-10),(u-side*67,ztop-10),(28,35,48),3)
                for d in [0,9]:
                    pts=[(int(u-side*i*5),int(ztop+d+75*math.sin(i*.036)+i*1.38)) for i in range(100)]
                    cv.polylines(world,[np.array(pts,'int32')],False,(33,28,22),1,cv.LINE_AA)
                add_glow(world,u-side*56,ztop-9,z*.56,(42,120,213),.69)
                cv.ellipse(world,(u-side*56,ztop-9),(max(4,z//13),max(1,z//43)),0,0,360,(183,234,255),-1)
        self.shore=493;bottom=H-self.shore
        yy,xx=np.mgrid[0:bottom,:W].astype('float32');self.y=yy;self.x=xx
        self.warp1=cv.resize(gen.normal(0,1,(340,41)).astype('float32'),(W,bottom),interpolation=cv.INTER_CUBIC)
        self.warp2=cv.resize(gen.normal(0,1,(288,30)).astype('float32'),(W,bottom),interpolation=cv.INTER_CUBIC)
        refl=np.zeros((bottom,W,3),'float32')
        for xx0,depth,d,col,factor in [(130,1.22,27,(45,136,213),.9),(183,.48,10,(153,146,84),.74),(389,1.28,25,(166,136,59),.72),(472,.89,20,(59,101,218),1.04),(63,.33,26,(122,100,68),.6),(270,.38,14,(52,88,206),.69),(221,.84,7,(187,150,132),.49),(334,.97,13,(35,48,184),.9)]:
            width=d*(.47+yy/400)
            a=np.exp(-.5*((xx-(xx0+(xx0-270)*yy*.0008))/width)**2)*np.exp(-.67*(yy/(350*depth))**2)
            refl+=a[:,:,None]*np.array(col)*factor
        self.refl=np.clip(refl,0,255).astype('uint8')
        base=world[self.shore:]
        dist=yy/bottom
        base[:]=np.stack([50-dist*25,37-dist*25,27-dist*19],axis=-1)
        for side in (-1,1):
            for z in (1.0,1.11):
                cv.line(base,(270+side*30,0),(270+side*int(590*z),bottom),(78,77,69),2,cv.LINE_AA)
        for i in range(8):
            x0=65*i-8;z0=137+int(r.uniform(-3,3))
            cv.fillConvexPoly(base,np.array([[x0,z0],[x0+36,z0],[x0+36+(i-3)*16,z0+35],[x0+(i-3)*16,z0+35]],'int32'),(75,73,69))
        self.world=cv.GaussianBlur(world,(9,9),2.36)
        self.drops=[(r.uniform(-18,W+35),r.uniform(-40,H),r.uniform(175,630),r.uniform(2.5,16),r.randrange(7,34)) for _ in range(490)]
        self.vignette=np.repeat(np.clip((.53+.47*np.sin(np.pi*(y+15)/970))*(1-.21*((x-270)/270)**2),0,1)[:,:,None],3,axis=-1).astype('float32')
        self.lens=[(r.randint(1,W),r.randint(20,H),r.uniform(1,4),r.random()*6.28) for _ in range(85)]
    def frame(self,t):
        frame=self.world.copy()
        xmap=self.x+(self.warp1*math.cos(.83*t)+self.warp2*math.sin(.83*t))*(1+self.y*.064)
        ymap=self.y+self.warp2*15+np.sin(self.y*.30+t*2)*5
        light=cv.remap(self.refl,xmap,ymap,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
        light=cv.GaussianBlur(light,(9,3),2.7,.6)
        frame[self.shore:]=cv.addWeighted(frame[self.shore:],1,light,.78,0)
        mat=cv.getRotationMatrix2D((270,475),.24*math.sin(.36*t),1.10+.034*math.sin(.37*t))
        mat[:,2]+=[10*math.sin(.23*t),9*math.cos(.49*t)]
        frame=cv.warpAffine(frame,mat,(540,960),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
        streaks=np.zeros((960,540),'uint8')
        for x,y,s,d,col in self.drops:
            yp=int((y+t*s)%990-20);xp=int((x-t*s*.105)%570-10)
            cv.line(streaks,(xp,yp),(int(xp-.12*d),int(yp+d)),col,1,cv.LINE_AA)
        for x,y,r,a in self.lens:
            yy=y+int(math.sin(a+t*.38)*r*2)
            cv.ellipse(streaks,(x,yy),(round(r),round(r*1.45)),24,16,126,int(37+16*math.sin(a+t)),1,cv.LINE_AA)
        frame=cv.add(frame,cv.cvtColor(cv.GaussianBlur(streaks,(3,3),.55),cv.COLOR_GRAY2BGR))
        return cv.multiply(frame,self.vignette,dtype=cv.CV_8U)
